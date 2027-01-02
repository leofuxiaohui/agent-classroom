# The hosted site: one server, a copy of the course per student

**Status:** live at https://agentclassroom.dev, on Vercel with a Supabase database (section 5). Everything in this repo runs on your own laptop for one person, and with `HOSTED=1` the same app serves many students, each on their own copy. This page says what that switch changes and how to run it. The code is in `agent/hosted.py`, with tests in `tests/test_hosted.py` and `tests/test_cloud.py`. Read it as a worked example of the [GO_LIVE.md](../GO_LIVE.md) questions, asked about a real deployment.

The idea: students open a link and start, with nothing to install and no key to bring. The owner pays for the model with one key, kept on the server.

## Why the laptop version can't go online as it is

Each of these is fine for one learner, and a problem for a crowd:

| On a laptop (one learner) | With many students | What `HOSTED=1` does |
|---|---|---|
| The Agent page's switches are global: one `POST /api/config` changes Penny for everyone | Student A turns guardrails off, and student B's Penny hands out RMA numbers for final-sale items | Each visitor has their own switches |
| One set of carts, returns, tickets, traces and chats | Students read and change each other's work on Traces, Help desk, CRM and Review | Each visitor has their own folder |
| Saving a help article in a lesson changes what search reads | One student's edit reaches every student's Penny | The saved copy is the visitor's own |
| No limits: every message is a model call on your key | One script spends the month's budget in an hour | Limits per visitor, per IP and for the site, on every model call |

## What `HOSTED=1` changes

With the switch off, nothing changes: every function in `agent/hosted.py` hands back what it was given. On:

### 1. A copy per visitor

- **A visitor id.** The first request sets a random id in an HTTP-only cookie, signed with `VISITOR_SECRET`. No accounts and no sign-up: the id is all that separates two students, and the signature means nobody can type in someone else's id. A made-up or changed cookie gets a new id.
- **A folder per visitor**, `data/visitors/<id>/`, laid out like the repo. `hosted.own(path)` is the one function that maps a shared path to the visitor's copy, and the modules that write files ask it where to write:
  - carts, returns, tickets, credits and chats (`data/`);
  - traces (`traces/`);
  - the Run buttons' eval runs (`evals/results/`) and your eval cases;
  - your copy of a help article (`data/mine/articles/`);
  - the Agent page's switches.
- **Everything stays on.** The lessons, Traces, Help desk, CRM, Review and the Agent page all work, each on the student's own copy. A visitor sees only their own eval runs; another visitor's run is a 404.
- **Unit feedback** is kept per student, under a hash of the id, so two students' answers don't overwrite each other. So is the answer to *What do you do?* on Unit 0's end card: one pick, and for *Something else* up to 40 characters, with any email or phone number masked before it's kept.
- **Threads.** A request knows its visitor through a context variable. A thread started inside a request doesn't inherit it, so the eval runs and the lessons' parallel calls go through `hosted.carry(fn)`.

### 2. Limits before every model call

`agent/llm.py` is the one place every model call goes through: the chat, the lessons, the Run buttons' evals and Ask Kai. It asks `hosted.allow()` before each call and records the tokens with `hosted.spend()` after it. The limits are in `agent/guardrails.py`, with tests:

| Limit | Value | When it's hit |
|---|---|---|
| Chat messages per visitor | 20 in 10 minutes, 200 a day | 429: *"You've been chatting a lot. Try again in a few minutes."* |
| Tokens per visitor | 1,000,000 a day (about 5 eval runs and 100 chat answers) | 429, until midnight UTC |
| Tokens per IP address | 3,000,000 a day, so a new cookie doesn't start a new budget (a classroom on one network shares an address) | 429, until midnight UTC |
| Tokens for the whole site | 20,000,000 a day: the most the owner pays in a day | Every model call stops until midnight UTC; the pages still work |
| Tokens for guests together | 14,000,000 a day, so a script that keeps changing its address and cookie can't spend the whole day: the other 6,000,000 are kept for signed-in students (`ANON_TOKENS_DAY`) | A guest's model calls stop until midnight UTC, with *Sign in to keep going*; a signed-in student goes on |
| Natural voice clips | 60 a visitor, 150 an address and 400 for the site a day (`agent/natural_voice.py`, on only with `ELEVENLABS_API_KEY`) | 429; the page reads answers with the browser's free voice until midnight UTC |

The site's limit is checked first: when it's spent, nobody's own budget matters. The laptop's limits stay on too: 20 messages a minute per customer, 4,000 characters a message, and 6 model calls a turn. Eval runs go at most 3 at a time for the whole site, one per visitor.

A page may ask for a model only from the ones you set up: `LLM_MODEL` and `LLM_MODELS`. Any other name gets a 400 (`model_allowed` in `agent/guardrails.py`), because the limits above count tokens, not dollars, and a dearer model would cost you more under the same limit. So keep `LLM_MODELS` to the models you're willing to pay for: the Pick a model Run uses the first one.

Without Supabase the counts live in memory, so **run one worker** (with it, see section 5). After a restart, the site's total for the day is read back from `data/usage.json`, so a restart doesn't hand out a second day's budget.

### 3. Expiry

A visitor's folder is deleted 30 days after their last visit, long enough for a course a student comes back to. A sweep runs at most once an hour. Each visit keeps the folder and renews the cookie. A first visit that saves nothing (a search engine's crawler) leaves no folder, and the sweep removes a folder that holds no file an hour after its last visit.

### 4. The owner's cost view

`/owner` shows tokens today against the site's daily budget, dollars spent today, visitors today, copies kept, and a table by day: visitors, model calls, tokens and cost. The numbers are in `data/usage.json` (90 days), with visitors counted by a hash, never by id. Dollars show only when the API sends a cost with each call (OpenRouter does); otherwise the page says *not sent*.

Only the owner can open it. Open `/owner` and type `OWNER_KEY` in its form once: it sets a cookie that holds a signature of the key, not the key, and each visit renews it for 400 days (the most Chrome keeps a cookie), so a device you use stays out of the counts. A form, not the address, so the key never lands in the host's request logs or the browser's history; a key in the address (`/owner?key=`) opens nothing, and a wrong one waits a second. Without `OWNER_KEY` set, `/owner` is a 404 for everyone. The unit feedback page, `/feedback`, has the same lock. On a laptop both are yours, and `/owner` says nothing is counted there.

### 5. On a host with no lasting disk: Vercel and Supabase

Vercel runs the app as functions: several copies of the server at once, each with its own `/tmp` that can vanish at any time. So with `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` set, what must last moves to a Postgres database (`agent/cloud.py` talks to it; the tables are in `agent/hosted.sql`):

- **The copies.** A visitor's folder is now a cache. Before a request, the server checks the copy's version in the `visitors` table and, if its own is older, fetches the files from `visitor_files`; after it, it saves the files the request changed and moves the version on. A second request of the same visitor on the same server copy, while the first runs, uses the folder as it is.
- **Skipping the check.** The check is a trip to the database, about 50 ms of a page's 205 on the live site, made by each page and each of its API calls. So a response that checked or saved leaves a cookie that says which version this browser saw, and when. For 15 seconds, a GET on a server copy that already holds that version skips the check, and so does one that holds no copy when the cookie says there is none yet (most visitors, until they save). A change made from this browser moves the version on, so it shows at once; one made from another device can take 15 seconds to show. A write always checks, and leaves a second cookie with the version it saved, so a page's call that began before the write and answers after it can't bring the old copy back.
- **A page's calls come together.** The first one to find the copy stale fetches it, and the others wait for it; before 2026-12-23 they read a folder still being filled, and checkout sometimes said a full cart was empty.
- **Turns.** A request saves whole files, so two that changed the same file at once (two tabs, a double click) each saved their own and one change was lost: 3 of 6 tries on the live site. So a request that can change the copy (anything but GET) first takes the visitor's turn in the `turns` table, on whichever server copy it runs, and gives it back once it has saved; the next one waits, then pulls what was saved. A turn ends by itself after 2 minutes, and a request waits at most 30 seconds before it goes ahead. A Run takes no turn, since it lasts minutes: the trace lines it adds are added to the saved log, not written over it.
- **The limits.** Tokens per visitor, per IP and for the site are counted in the `counts` table, by a hash of the id and the IP, so every server copy sees the same day. If the database can't be reached, model calls stop (fail closed). The 10-minute message limit stays in each server copy's memory.
- **The Run buttons.** A run answers when it's done (up to 13 minutes, `vercel.json`) and saves its progress to `eval_runs` every 2 seconds, so the page can follow it from any server copy.
- **Unit feedback** goes to the `feedback` table; the owner's cost view reads `counts`.
- **Short links.** A shared Christmas card, Gesture Tree or ROI calculator link goes out as `/s/<code>`, kept in the `links` table (`workshop/links.py`): the code is the long link's own hash, and only those three kinds are kept.
- **Expiry.** The sweep deletes copies with no account after 30 days, and keeps a signed-in student's copy.

Row-level security is on for every table with no policies, so only the server's key reads them; the browser never sees it.

**Sign in with Google** (`agent/accounts.py`, with `GOOGLE_OAUTH_CLIENT_ID` and `GOOGLE_OAUTH_CLIENT_SECRET` set): the home page's bar opens `/signin`, the sign-in box on a page of its own, and the course's sidebar and *Your progress* offer it too. Signing in ties this browser's copy to the account, and another browser that signs in to the same account gets the same copy. The course's progress, kept in the browser, is saved to the account too (`/api/me/progress`), merged so nothing earned is lost, and so is the face you picked. Google sends the student back to `/auth/google` with a one-time code; the server trades it for Google's token and Supabase checks that. Signed in, *Your progress* shows a chip with the Google photo (loaded from Google with no referrer; the initial if it won't load), the name and *Progress saved*; its menu has **Edit name** (`PUT /api/me/name`, at most 40 characters), one name the Help desk uses too. We keep the email, name, chosen name and photo address only to find the account again and show who's signed in: see `/privacy`.

**Sign in with email** (`EMAIL_SIGNIN=1`): the sign-in box offers *Continue with email* too. Supabase sends one email with a link (`<SITE_URL>/auth/email?t=...`) and a 6-digit code, both good once for 15 minutes; the student uses either. An email sign-in keeps a Google name and photo the account already has. Each visitor can ask for 5 emails a day and the site 400 (`signin_email` in the counts). Supabase's own mailer sends 2 an hour and won't take a template, so set it up first: in Supabase, Authentication, SMTP, send through Resend (`smtp.resend.com`, port 465, user `resend`, the Resend API key as the password, from an address on your domain once Resend has checked its DNS records), set the email OTP length to 6 and its expiry to 900 s, and make the Magic Link and Confirm signup emails `docs/signin-email.html` (it links to `{{ .SiteURL }}/auth/email?t={{ .TokenHash }}`, shows `{{ .Token }}` and wears Kai's mark, `web/art/kai-mark.png`), with the subject `Your Agent Classroom code: {{ .Token }}`, so a phone's notification shows the code (on 2026-12-19 Supabase kept sending the first subject it was given, *Your Agent Classroom sign-in*, after every change to it; the body changes at once). Then set `EMAIL_SIGNIN=1`. Unset, the box offers Google only.

### 6. Abuse and the browser

- **Sign-in by email** (`EMAIL_SIGNIN=1`) sends at most 5 emails a day to one browser, 10 to one address and 400 for the site, and takes at most 10 codes a day for one email and 30 from one address: a 6-digit code can't be guessed, and a script can't use the site to mail strangers (`agent/accounts.py`, tested in `tests/test_cloud.py`).
- **Headers:** every answer says `nosniff`, a short referrer and no camera, place or payment; on the hosted site only the site itself may frame a page (`frame-ancestors 'self'`), except the ROI calculator's embed, which is made for other sites (`security_headers` in `server.py`). The pages run inline scripts, so a full Content-Security-Policy waits for nonces.
- **No API map:** with `HOSTED=1`, `/docs`, `/redoc` and `/openapi.json` are a 404. On a laptop `/docs` stays.

### 7. Usage telemetry

With Supabase on, the site counts how it's used (`agent/telemetry.py`), with no third-party tracker and no cookie of its own:

- **Traffic:** `web/telemetry.js` loads Vercel Web Analytics (on in the Vercel project: `vercel project web-analytics enable agentclassroom`), which counts page views, referrers, countries and devices without cookies. Page speed is our own sampled event, since Speed Insights is billed apart on the Pro plan.
- **What students do:** the same script sends short events to `POST /api/e` (a page and where the visit came from, a lesson opened, a check answered, a task, a unit finished, a page error, speed for 1 load in 4). The server adds its own from the requests it answers: a message to Penny, a question to Kai, a Run button, a sign-in, a limit reached, a server error. They go to the `events` table with the hashed visitor id, never the id or what anyone typed, and the sweep folds them into daily totals after 90 days.
- **People, not bots:** a bot that runs a page's scripts loads it and leaves, so a page sends one `person` event at its first tap, scroll or key press, or after 10 seconds in view, and says which of the four it was.
- **Asked to save your progress:** `ask` events say when the card under a first right answer, or the row for someone back on a later day after 6 hours away, was shown, and whether *Save my progress* or *Not now* was pressed.
- **The home page:** `home` events say which button was pressed (its name, once each) and, as the visitor leaves, how long the page was in view (in steps) and the furthest section they reached.
- **The Art pieces:** `web/tools/art-track.js` sends an `art` event through the same script: the piece, and an action's name (opened on a phone or a laptop and from a shared link, a button pressed, the camera allowed or not, time on the page in steps), once a visit. Never what anyone wrote, a photo or the link's `#hash`.
- **Not counted:** the owner (a browser that opened `/owner`), crawlers, test browsers (`navigator.webdriver`, and the Claude app's browser), a request with no visitor cookie, and anything but the production deployment (`VERCEL_ENV=production`): a laptop running `HOSTED=1` against the same Supabase writes no events, and its model calls stay out of the live cost, so the cost matches what OpenRouter bills the production key. `TELEMETRY=0` turns it all off.

## Run it

Set these in the host's secret settings (they're in `.env.example`):

| Setting | What it's for |
|---|---|
| `HOSTED=1` | Turns all of the above on |
| `VISITOR_SECRET` | Signs the cookies. A long random string; without it, every restart gives every student a new, empty copy |
| `OWNER_KEY` | Opens `/owner` and `/feedback` |
| `TRUST_PROXY=1` | Behind a proxy (most hosts), read the student's IP from `X-Forwarded-For`, and mark cookies secure |
| `SITE_URL` | The public https address, no path. Canonical links, the sitemap, `llms.txt` and the Markdown copies start with it; unset, they take the address the proxy passes on, which can be an internal one. `scripts/doctor.py` warns when it's missing |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | The model, as on a laptop |
| `LLM_MODELS` | The model the Pick a model Run compares with (agentclassroom.dev: Luna answers, Haiku is compared) |
| `RAG_EMBED_MODEL` | The embedding model for a typed question on the RAG simulator, asked through `LLM_BASE_URL`. Unset, it's `openai/text-embedding-3-small`; it must be able to give 384 numbers |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Section 5. Apply `agent/hosted.sql` to the project once |
| `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` | Sign in with Google. The client's redirect is `<SITE_URL>/auth/google`; give the same client to Supabase's Google provider. The server trades Google's one-time code for the sign-in with the secret, so no token ever shows in an address (one did, and Chrome called the site dangerous) |
| `EMAIL_SIGNIN=1` | Sign in with email too, once Supabase sends through your own SMTP (section above) |

Then start one worker:

```bash
HOSTED=1 uv run uvicorn server:app --host 0.0.0.0 --port 8800 --workers 1
```

## On Vercel

`vercel.json` gives the function 800 seconds and sends `www` to the bare domain; `.vercelignore` keeps secrets and local files out of the upload. Vercel finds `server.py` and serves it with no other setup. Set the settings above in the project, then deploy.

After a production deploy, `uv run python scripts/indexnow.py` tells Bing and the other IndexNow engines which pages are new, gone or have new words since the last ping (`--all` sends every page in the sitemap). It keeps what it sent in `data/indexnow.json`, on the machine that deploys. Google reads the sitemap through Search Console instead. The store at `/shop` and its help articles are served with `noindex, follow`, so the made-up shop stays out of search results.

## Still to do

1. **Run the evals on the hosted model**, and re-measure the numbers WORKSHOP.md quotes.

## Not in scope

More than one sign-in provider, and keeping a copy with no account past 30 days. A real store needs passwords, roles and audits (see [GO_LIVE.md](../GO_LIVE.md)). A course doesn't.
