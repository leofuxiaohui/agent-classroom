-- The hosted site's database (docs/HOSTED.md): Supabase Postgres, reached only from the server with the service key
-- (agent/cloud.py). Every table has row level security on and no policy, so the browser's public key reads nothing.
-- Run it once per project, and again after a change: every statement is safe to repeat.

-- A visitor: the id in their signed cookie, the version of their copy, and the Google account they signed in with.
create table if not exists visitors (
  id         text primary key,
  version    bigint not null default 0,          -- goes up each time a request changes their copy
  seen_at    timestamptz not null default now(), -- the sweep deletes a copy VISITOR_DAYS after this, unless signed in
  user_id    uuid unique,                        -- Supabase Auth's id for their Google account, once they sign in
  email      text,
  name       text,                               -- the name Google gives
  picture    text,                               -- the address of their Google photo (loaded from Google)
  display_name text                              -- the name they chose (Edit name); wins over Google's
);
alter table visitors add column if not exists picture text;       -- for a database made before these two
alter table visitors add column if not exists display_name text;

-- Their copy: every file under data/visitors/<id>/ on a server, as text (all of them are JSON, JSONL, YAML or Markdown).
create table if not exists visitor_files (
  visitor text not null references visitors(id) on delete cascade,
  path    text not null,
  body    text not null,
  primary key (visitor, path)
);

-- Counts per day: tokens per visitor, per address and for the site, model calls and cost, the simulators' live runs.
-- `who` is a hash of the visitor id or the address (hosted.hashed), never the id itself: the id is the key to a copy.
create table if not exists counts (
  day  date   not null,
  kind text   not null,
  who  text   not null default '',
  n    bigint not null default 0,
  primary key (day, kind, who)
);

-- The Run buttons' runs, so the page can follow one from whichever server instance answers it.
create table if not exists eval_runs (
  id         text primary key,
  owner      text not null,
  state      text not null,
  data       jsonb not null,
  updated_at timestamptz not null default now()
);

-- What the end-of-unit card saved (workshop/feedback.py), one row per answer.
create table if not exists feedback (
  key    text primary key,
  answer jsonb not null
);

-- Usage events (agent/telemetry.py): a page, a lesson opened, a check answered, a message to Penny... `who` is the same
-- hash as in counts, never the visitor id, and no event holds what anyone typed. Kept 90 days; then the sweep folds
-- them into counts as daily totals with no visitor in them (kind 'ev:<name>', who '<unit>/<lesson>').
create table if not exists events (
  id     bigint generated always as identity primary key,
  at     timestamptz not null default now(),
  day    date not null default current_date,
  who    text not null default '',
  name   text not null,
  unit   text not null default '',
  lesson smallint not null default 0,
  detail text not null default '',
  ref    text not null default ''
);
create index if not exists events_day_name on events (day, name);

-- Chats: each message to Penny or Kai and the reply (agent/chatlog.py), for the owner to read and improve the course
-- (scripts/chat_report.py; the privacy page says so). Never shown to a student or another visitor. The hashed id, as in
-- events, never the visitor's own; a card number or password is masked first. Kept 30 days: the sweep deletes older ones.
create table if not exists chats (
  id    bigint generated always as identity primary key,
  at    timestamptz not null default now(),
  who   text not null default '',
  bot   text not null,             -- penny, kai, or lesson (a lesson's playground call)
  place text not null default '',  -- the page it was asked on: shop, home, bench, or a path
  convo text not null default '',  -- Penny's conversation id, so one chat's turns read together
  said  text not null,
  reply text not null default ''
);
create index if not exists chats_at on chats (at);

alter table visitors      enable row level security;
alter table visitor_files enable row level security;
alter table counts        enable row level security;
alter table eval_runs     enable row level security;
alter table feedback      enable row level security;
alter table events        enable row level security;
alter table chats         enable row level security;
revoke all on visitors, visitor_files, counts, eval_runs, feedback, events, chats from anon, authenticated;

-- Add n to a count and return the new total, in one step, so two servers counting at once never lose one.
create or replace function bump(p_day date, p_kind text, p_who text, p_n bigint) returns bigint
language sql as $$
  insert into counts (day, kind, who, n) values (p_day, p_kind, p_who, p_n)
  on conflict (day, kind, who) do update set n = counts.n + excluded.n
  returning n;
$$;

-- One model call's spend: tokens for the site, the address and the visitor, a call, its cost in micro-dollars, the model.
create or replace function spend(p_day date, p_ip text, p_visitor text, p_tokens bigint, p_micro bigint, p_model text)
returns void language sql as $$
  select bump(p_day, 'tokens', '', p_tokens);
  select bump(p_day, 'tokens:ip', p_ip, p_tokens);
  select bump(p_day, 'tokens:visitor', p_visitor, p_tokens);
  select bump(p_day, 'calls', '', 1);
  select bump(p_day, 'cost', '', p_micro);
  select bump(p_day, 'model', p_model, p_tokens) where p_model <> '';
$$;

-- Take one live run if both the visitor and the address have some left today: '' when taken, else which limit was hit.
create or replace function take_run(p_day date, p_kind text, p_visitor text, p_ip text, p_max_visitor bigint, p_max_ip bigint)
returns text language plpgsql as $$
declare v bigint; i bigint;
begin
  perform pg_advisory_xact_lock(hashtext(p_kind || p_visitor || p_ip));
  select coalesce(sum(n) filter (where kind = p_kind || ':visitor' and who = p_visitor), 0),
         coalesce(sum(n) filter (where kind = p_kind || ':ip' and who = p_ip), 0)
    into v, i from counts where day = p_day;
  if v >= p_max_visitor then return 'visitor'; end if;
  if i >= p_max_ip then return 'ip'; end if;
  perform bump(p_day, p_kind || ':visitor', p_visitor, 1);
  perform bump(p_day, p_kind || ':ip', p_ip, 1);
  return '';
end $$;

-- After a request changed a copy: the new version, and the one it replaced (the caller compares it with what it had).
create or replace function next_version(p_id text) returns table (version bigint, was bigint)
language sql as $$
  insert into visitors (id, version) values (p_id, 1)
  on conflict (id) do update set version = visitors.version + 1, seen_at = now()
  returning visitors.version, visitors.version - 1;
$$;

-- The sweep: copies nobody opened in p_days, except a signed-in student's, and runs older than a day.
create or replace function sweep(p_days int) returns int language plpgsql as $$
declare gone int;
begin
  delete from visitors where user_id is null and seen_at < now() - make_interval(days => p_days);
  get diagnostics gone = row_count;
  delete from eval_runs where updated_at < now() - interval '1 day';
  delete from counts where day < current_date - 90 and kind not like 'ev:%';
  -- Events past 90 days become the day's totals, then go: how many of each, and how many visitors that day.
  insert into counts (day, kind, who, n)
    select day, 'ev:' || name, unit || '/' || lesson, count(*) from events where day < current_date - 90 group by 1, 2, 3
    union all
    select day, 'ev:visitors', '', count(distinct who) from events where day < current_date - 90 group by 1
  on conflict (day, kind, who) do update set n = counts.n + excluded.n;
  delete from events where day < current_date - 90;
  delete from chats where at < now() - interval '30 days';
  return gone;
end $$;

revoke all on function bump, spend, take_run, next_version, sweep from anon, authenticated, public;

-- Turns: a visitor's requests that change their copy go one at a time, across every server copy (agent/hosted.py,
-- take_turn). Each saves the whole files it changed, so two at once lost one change (3 of 6 tries on the live site,
-- 2026-12-18). A turn ends with its request, or by itself after p_secs if that server copy went away.
create table if not exists turns (
  visitor text primary key,
  holder  text not null,
  until   timestamptz not null
);
alter table turns enable row level security;
revoke all on turns from anon, authenticated;

-- True if p_holder now has the visitor's turn: nobody had it, theirs ran out, or p_holder had it already.
create or replace function take_turn(p_visitor text, p_holder text, p_secs int) returns boolean
language sql as $$
  with got as (
    insert into turns (visitor, holder, until) values (p_visitor, p_holder, now() + make_interval(secs => p_secs))
    on conflict (visitor) do update set holder = excluded.holder, until = excluded.until
      where turns.until < now() or turns.holder = excluded.holder
    returning 1)
  select exists (select 1 from got);
$$;

create or replace function end_turn(p_visitor text, p_holder text) returns void
language sql as $$
  delete from turns where visitor = p_visitor and holder = p_holder;
$$;

-- Short links (workshop/links.py): /s/<code> opens the long address a Share made (a Christmas card, a Gesture Tree, the
-- ROI calculator's numbers). The code is the address's own hash, so the same card always gets the same short link.
-- It holds what the long link held, and nothing about who made it.
create table if not exists links (
  code text primary key,
  path text not null,
  made date not null default current_date
);
-- Made from a browser with the owner cookie (workshop/links.py): the Art numbers leave the owner's own cards out.
alter table links add column if not exists owner boolean not null default false;
alter table links enable row level security;
revoke all on links from anon, authenticated;

-- Photos from a phone for the Gesture Tree (workshop/starlight_drop.py): row 0 opens a drop for 10 minutes, and each photo
-- the phone sends waits in its own row until the tree picks it up, which deletes it. A new drop deletes the old ones.
create table if not exists drops (
  code text not null,
  n bigint not null,
  photo text not null default '',
  made timestamptz not null default now(),
  primary key (code, n)
);
alter table drops enable row level security;
revoke all on drops from anon, authenticated;
