"""Usage telemetry on the hosted site (agent/telemetry.py, web/telemetry.js, the events table in agent/hosted.sql).

Never reaches Supabase: cloud.upsert is a list. What must hold: off on a laptop, nothing for the owner or a crawler,
only the named events with their fields checked, the hashed id and never the visitor's own, a usage event never
fetches the visitor's copy, and the sweep keeps daily totals with no visitor in them."""
import json
import re
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import server
from agent import cloud, hosted, telemetry

ROOT = Path(__file__).resolve().parent.parent
BROWSER = {"user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """The hosted site with Supabase, where every event lands in a list, and no copy is fetched or saved."""
    rows: list[dict] = []
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "_switches", {})
    monkeypatch.setattr(hosted, "_seen", {})
    monkeypatch.setattr(hosted, "_last_sweep", [time.time()])
    monkeypatch.setattr(telemetry, "_per_day", {})
    monkeypatch.setattr(cloud, "on", lambda: True)
    monkeypatch.setattr(cloud, "select", lambda table, **f: [])
    monkeypatch.setattr(cloud, "rpc", lambda name, **a: None)
    monkeypatch.setattr(cloud, "upsert", lambda table, row, on_conflict="": rows.append({"table": table, **row}) if table == "events" else None)
    monkeypatch.setattr(hosted, "pull", lambda vid, folder, others=False: False)
    monkeypatch.setattr(hosted, "_push_in_turn", lambda *a: None)
    monkeypatch.delenv("TELEMETRY", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("OWNER_KEY", raising=False)
    return rows


def visit(path="/learn/loop", headers=BROWSER) -> TestClient:
    c = TestClient(server.app)
    c.get(path, headers=headers)
    return c


def send(c: TestClient, body, headers=BROWSER):
    import json
    return c.post("/api/e", content=body if isinstance(body, (bytes, str)) else json.dumps(body), headers=headers)


# ---- where the script goes ----------------------------------------------------------------------------------

def test_a_laptop_has_no_telemetry_at_all(monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", False)
    c = TestClient(server.app)
    assert "telemetry.js" not in c.get("/learn/loop", headers=BROWSER).text
    assert send(c, {"n": "page", "d": "/"}).status_code == 204  # answered, and nothing kept


def test_a_counted_page_loads_the_script_and_vercels_only_on_vercel(saved, monkeypatch):
    c = TestClient(server.app)
    for path in ("/learn/loop", "/", "/blog"):
        page = c.get(path, headers=BROWSER).text
        assert re.search(r'<script src="/static/telemetry\.js\?v=[0-9a-f]{10}"></script>(<script type="speculationrules">[^<]*</script>)?</head>', page), path  # its sha1, as asset() stamps a file (2026-12-20)
    monkeypatch.setenv("VERCEL", "1")
    assert re.search(r'telemetry\.js\?v=[0-9a-f]{10}" data-vercel>', c.get("/learn/loop", headers=BROWSER).text)


def test_the_owner_and_crawlers_get_no_script_and_add_no_events(saved, monkeypatch):
    monkeypatch.setenv("OWNER_KEY", "k")
    owner = TestClient(server.app)
    owner.cookies.set(hosted.OWNER_COOKIE, hosted.owner_token())
    assert "telemetry.js" not in owner.get("/learn/loop", headers=BROWSER).text
    send(owner, {"n": "page", "d": "/learn/loop"})
    bot = {"user-agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"}
    assert "telemetry.js" not in TestClient(server.app).get("/learn/loop", headers=bot).text
    c = visit(headers=bot)
    send(c, {"n": "page", "d": "/"}, headers=bot)
    send(visit(), {"n": "page", "d": "/"}, headers={"user-agent": ""})  # no user agent at all: a script
    assert saved == []


def test_turned_off_with_TELEMETRY_0(saved, monkeypatch):
    monkeypatch.setenv("TELEMETRY", "0")
    c = visit()
    assert "telemetry.js" not in c.get("/learn/loop", headers=BROWSER).text
    send(c, {"n": "page", "d": "/"})
    assert saved == []


# ---- what an event may hold ---------------------------------------------------------------------------------

def test_an_event_keeps_the_hashed_id_never_the_visitors_own(saved):
    c = visit()
    vid = hosted.verify(c.cookies.get(hosted.COOKIE))
    assert send(c, {"n": "check", "u": "loop", "l": 3, "d": "step wrong 1"}).status_code == 204
    [row] = saved
    assert row["who"] == hosted.hashed(vid) and vid not in str(row)
    assert (row["name"], row["unit"], row["lesson"], row["detail"]) == ("check", "loop", 3, "step wrong 1")


def test_only_named_events_with_checked_fields(saved):
    c = visit()
    send(c, {"n": "penny", "d": "made up"})          # a server event, not the browser's to send
    send(c, {"n": "anything"})
    send(c, b"not json")
    send(c, {"n": "page", "d": "x" * 5000})        # over MAX_BODY
    assert saved == []
    send(c, {"n": "page", "u": "../../etc", "l": "abc", "d": "<script>/learn</script>", "r": "https://evil.example/x?q=1"})
    [row] = saved
    assert row["unit"] == "" and row["lesson"] == 0 and "<" not in row["detail"] and row["ref"] == ""
    send(c, {"n": "page", "d": "/", "r": "utm:newsletter"})
    send(c, {"n": "page", "d": "/", "r": "www.google.com"})
    assert [r["ref"] for r in saved[1:]] == ["utm:newsletter", "www.google.com"]


def test_one_visitor_adds_at_most_PER_DAY_events(saved, monkeypatch):
    monkeypatch.setattr(telemetry, "PER_DAY", 3)
    c = visit()
    for _ in range(5):
        send(c, {"n": "page", "d": "/"})
    assert len(saved) == 3


def test_a_usage_event_never_fetches_the_visitors_copy(saved, monkeypatch):
    c = visit()
    pulled = []
    monkeypatch.setattr(hosted, "pull", lambda vid, folder, others=False: pulled.append(vid) or False)
    send(c, {"n": "page", "d": "/"})
    assert pulled == [] and len(saved) == 1
    c.cookies.delete(hosted.HINT)  # a page soon after a check skips the next one (tests/test_cloud.py)
    c.get("/learn/loop", headers=BROWSER)
    assert len(pulled) == 1  # a page still does


def test_a_lost_database_never_breaks_a_page(saved, monkeypatch):
    def down(*a, **k):
        raise cloud.CloudError("down")
    monkeypatch.setattr(cloud, "upsert", down)
    c = visit()
    assert send(c, {"n": "page", "d": "/"}).status_code == 204


# ---- what the server adds by itself -------------------------------------------------------------------------

@pytest.mark.parametrize("method,path,status,want", [
    ("POST", "/api/chat", 200, ("penny", "")),
    ("POST", "/api/learn/chat", 200, ("penny", "")),
    ("POST", "/api/kai", 200, ("kai", "")),
    ("POST", "/api/learn/evals", 202, ("run", "learn/evals")),
    ("POST", "/api/tools/trace/run", 200, ("run", "trace/run")),
    ("POST", "/api/auth/email/verify", 200, ("signin", "")),
    ("GET", "/auth/google", 303, None),  # Google's sign-in records itself (agent/accounts.py)
    ("POST", "/api/kai", 429, ("limit", "/api/kai")),
    ("GET", "/you", 500, ("server_error", "500 GET /you")),
    ("POST", "/api/kai", 422, None),
    ("POST", "/api/auth/email/verify", 401, None),
    ("GET", "/api/chat", 200, None),
])
def test_server_events(method, path, status, want):
    assert telemetry.server_event(method, path, status) == want


def test_the_middleware_saves_server_events_and_errors(saved, monkeypatch):
    monkeypatch.setattr(telemetry, "_who", lambda request: "a" * 16)  # this bare app has no visitor middleware
    app = FastAPI()
    app.middleware("http")(telemetry.middleware)

    @app.post("/api/kai")
    def kai():
        return {"reply": "hi"}

    @app.get("/boom")
    def boom():
        raise ValueError("no")

    c = TestClient(app, raise_server_exceptions=False)
    c.post("/api/kai", headers=BROWSER)
    c.get("/boom", headers=BROWSER)
    line = boom.__code__.co_firstlineno + 2  # the raise
    assert [(r["name"], r["detail"]) for r in saved] == [("kai", ""), ("server_error", f"ValueError GET /boom @ test_telemetry.py:{line} boom")]


def test_a_server_error_names_the_sites_own_line_and_never_its_message():
    """A crash on Vercel left only its name and page (FileExistsError GET /learn/host, 2026-12-18): now the last line
    of the site's code it went through, so it can be found. The message stays out: it may hold a visitor's data."""
    def inner():
        raise KeyError("visitor 7f83 secret")
    try:
        json.loads("{")  # the library's own frames don't count: the line that called it does
    except ValueError as exc:
        assert telemetry.where(exc).startswith("test_telemetry.py:")
    try:
        inner()
    except KeyError as exc:
        at = telemetry.where(exc)
    assert at == f"test_telemetry.py:{inner.__code__.co_firstlineno + 1} inner" and "secret" not in at


def test_a_browser_notice_is_not_a_page_error():
    """The browser rejects a promise when it skips a page-to-page transition (a second click, a resize): 27 of the
    first week's 34 page errors, and nothing broke. A ResizeObserver that finishes in the next frame is a notice too: 14 in
    a day, and Penny kept answering (2026-12-29). Every other message is still sent."""
    js = (ROOT / "web" / "telemetry.js").read_text(encoding="utf-8")
    noise = re.search(r"const NOISE = /(.+)/;", js).group(1)
    assert "if (NOISE.test(String(msg))) return;" in js
    for msg in ["Skipping view transition because skipTransition() was called.",
                "Skipping view transition because viewport size changed.", "Transition was skipped",
                "ResizeObserver loop completed with undelivered notifications.", "ResizeObserver loop limit exceeded"]:
        assert re.search(noise, msg), msg
    for msg in ["Failed to fetch", "ResizeObserver is not defined", "x is not defined"]:
        assert not re.search(noise, msg), msg


# ---- the browser's side and the database's ------------------------------------------------------------------

def test_the_script_stays_quiet_in_a_test_browser_and_keeps_no_id():
    js = (ROOT / "web" / "telemetry.js").read_text(encoding="utf-8")
    assert "if (navigator.webdriver" in js
    # the help desk and the Gesture Tree have an element id="track", which the browser makes window.track (2026-12-20)
    assert 'typeof window.track === "function") return;' in js
    assert "localStorage" not in js and "document.cookie" not in js
    sent = set(re.findall(r'send\("([a-z_]+)"', js))
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    sent |= set(re.findall(r'track(?:\?\.)?\("([a-z_]+)"', lesson))
    assert sent <= set(telemetry.CLIENT) and {"page", "open", "check", "unit_done", "task", "js_error", "vitals", "person", "home"} <= sent
    # On a laptop there is no window.track: every call in the lesson engine must allow for that.
    assert not re.search(r"(?<!window\.)\btrack\(", lesson) and "window.track(" not in lesson.replace(
        'if (window.track && !tracked.has(opened)) { tracked.add(opened); window.track("open"', "")


def test_a_person_is_told_from_a_page_load_and_the_home_page_names_its_buttons():
    """A script's own events don't make a person, scrolling is a wheel or a finger (an address with a #part scrolls by
    itself), and every button and section the home page names is on it."""
    js = (ROOT / "web" / "telemetry.js").read_text(encoding="utf-8")
    assert "if (e.isTrusted) person(" in js and 'scroll: "' not in js
    landing = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    for name in set(re.findall(r'"?#?((?:ld-[a-z-]+))"?', js[js.index("const PRESS"):js.index("let far")])) - {"ld-btn"}:
        assert f'id="{name}"' in landing, name
    for part in ("outcomes", "how-it-works", "curriculum", "paths", "why", "coach", "faq"):
        assert re.search(rf'<section [^>]*id="{part}"', landing), part


def test_the_events_table_is_locked_and_the_sweep_keeps_only_totals():
    sql = (ROOT / "agent" / "hosted.sql").read_text(encoding="utf-8")
    assert "create table if not exists events" in sql
    assert "alter table events        enable row level security" in sql
    assert re.search(r"revoke all on [^;]*\bevents\b[^;]* from anon, authenticated", sql)
    sweep = sql[sql.index("create or replace function sweep"):]
    roll, gone = sweep.index("insert into counts"), sweep.index("delete from events")
    assert roll < gone and "count(distinct who)" in sweep[roll:gone]
    assert "kind not like 'ev:%'" in sweep  # the totals outlive the 90 days


def test_the_privacy_page_says_what_is_counted():
    text = (ROOT / "web" / "legal" / "privacy.md").read_text(encoding="utf-8")
    assert "no ad or analytics trackers" not in text
    assert "Vercel Web Analytics" in text and "without cookies" in text
    assert "whether you tapped, scrolled or stayed a while, and which buttons you pressed on the home page" in text


# ---- only the live site counts (2026-12-19: 4 of the first 9 "visitors" were a laptop running HOSTED=1) ----------

def test_a_laptop_running_hosted_against_production_counts_nothing(saved, monkeypatch):
    monkeypatch.delenv("VERCEL_ENV")  # HOSTED=1 and Supabase, as the "hosted" launch config runs it
    c = visit()
    assert "telemetry.js" not in c.get("/learn/loop", headers=BROWSER).text
    assert send(c, {"n": "page", "d": "/"}).status_code == 204 and saved == []
    monkeypatch.setenv("VERCEL_ENV", "preview")  # a preview deployment isn't the live site either
    send(c, {"n": "page", "d": "/"})
    assert saved == []


def test_its_model_calls_stay_out_of_the_live_cost(saved, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(cloud, "rpc", lambda name, **a: calls.append(name))
    token = hosted.CURRENT.set(hosted.Visitor("a" * 16, "1.2.3.4", tmp_path))
    try:
        hosted.spend(1000, "openai/gpt-6-luna", 0.0004)
        assert calls == ["spend", "bump"]  # the spend, and a guest's share (hosted.signed_in: no account here)
        monkeypatch.delenv("VERCEL_ENV")
        hosted.spend(1000, "openai/gpt-6-luna", 0.0004)
        assert calls == ["spend", "bump"]  # the laptop's call is kept on the laptop, not in the live counts
    finally:
        hosted.CURRENT.reset(token)


def test_an_event_with_no_visitor_cookie_is_not_a_person(saved):
    c = TestClient(server.app)  # no page first, so no visitor cookie: a www page's beacon after the redirect
    assert send(c, {"n": "page", "d": "/"}).status_code == 204
    assert saved == []


def test_the_claude_apps_browser_is_a_test_browser(saved):
    ua = {"user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Claude/19.39161.0 Chrome/156.0.8078.129 Safari/537.36"}
    c = visit(headers=ua)
    send(c, {"n": "page", "d": "/"}, headers=ua)
    assert saved == []


# ---- the Art pieces (web/tools/art-track.js; the owner, 2026-12-20: track the art, visits and actions) ----------

ART = {"/art/gesture-tree": "gesture-tree", "/art/christmas-card": "christmas-card",
       "/art/christmas-card/for-you": "christmas-card", "/art/paper-wonderland": "paper-wonderland"}


@pytest.mark.art
def test_every_art_piece_is_counted_with_its_actions(saved):
    c = TestClient(server.app)
    for path, piece in ART.items():
        page = c.get(path, headers=BROWSER).text
        assert re.search(r'<script src="/static/telemetry\.js\?v=[0-9a-f]{10}"></script>(<script type="speculationrules">[^<]*</script>)?</head>', page), path
        assert re.search(rf'<script src="/static/tools/art-track\.js\?v=\w+" data-piece="{piece}"></script>', page), path
    c = visit("/art/gesture-tree")
    assert send(c, {"n": "art", "u": "gesture-tree", "d": "camera-on"}).status_code == 204
    assert [(r["name"], r["unit"], r["detail"]) for r in saved if r["name"] == "art"] == [("art", "gesture-tree", "camera-on")]


@pytest.mark.art
def test_the_art_script_sends_only_action_names():
    js = (ROOT / "web" / "tools" / "art-track.js").read_text(encoding="utf-8")
    assert "localStorage" not in js and "document.cookie" not in js and "fetch(" not in js
    assert re.findall(r'window\.track\("([a-z_]+)"', js) == ["art"]  # through web/telemetry.js, as one named event
    assert 'typeof window.track === "function"' in js  # the tree has an element id="track", which is window.track too
    assert "location.hash.length" in js and not re.search(r"location\.hash(?!\.length)", js)  # whether, never what
    assert ".value" not in js and "textContent" not in js and "srcObject" not in js  # nothing anyone wrote or filmed
