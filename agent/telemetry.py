"""Usage telemetry for the hosted site (agentclassroom.dev): how many people come, from where, how far they get in the
course, how much they use Penny and Kai, and what breaks. Off on a laptop: nothing here runs unless HOSTED=1 and the
site keeps its state in Supabase (agent/cloud.py).

Two sources, both without cookies of their own and with no third-party tracker:
- **Traffic**: Vercel Web Analytics, whose script web/telemetry.js loads on Vercel. It counts page views, referrers,
  countries and devices, without cookies. Page speed is our own event (vitals), for 1 load in 4: Speed Insights is
  billed apart on the Pro plan, so it stays off.
- **What students do**: our own `events` table (agent/hosted.sql). The browser sends a short event to POST /api/e
  (a page, a lesson opened, a check answered, a unit finished, a page error); the server adds its own from the requests
  it answers (a message to Penny, a question to Kai, a Run button, a sign-in, a limit reached, a server error). An event
  keeps the hashed visitor id (hosted.hashed, the same hash the day's counts use), never the id itself, and never
  anything anyone types.

Not counted: the owner (a browser that opened /owner), crawlers and test browsers (navigator.webdriver, in the script;
the Claude app's browser), a request with no visitor cookie, and anything but the production deployment.
The events are kept 90 days; then the sweep folds them into daily totals with no visitor in them (hosted.sql: sweep).
The owner reads it all, with Vercel's numbers, in one report (a private script, like the playbooks).
"""
import contextvars
import hashlib
import logging
import os
import re
import traceback
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from . import cloud, hosted
from .config import ROOT

# What the browser may send, and what each one means. Anything else is dropped.
CLIENT = {
    "page": "a page loaded: its path, and where the visitor came from (a referrer's host, or utm:<source>)",
    "open": "a unit's screen opened: the Intro (lesson 0), a lesson (its number), the final check or the end",
    "check": "a check answered: detail is '<kind> right|wrong <option>' (kind: step, fix or quiz)",
    "task": "a lesson's task done",
    "unit_done": "a unit's final check passed for the first time",
    "quiz": "a free tool's quiz (web/tools/quiz.js): unit is the tool, detail is 'start', 'answer right|wrong <option>' (lesson is the question), 'pass|fail <right>', 'signin' or 'saved'",
    "js_error": "an error in the page's script: the message and where, cut short",
    "vitals": "page speed, for 1 load in 4: lcp=<ms> cls=<score>",
    "person": "a sign of a person on a page, not a bot that only loads it: tap, key, scroll or 10s in view, and the path",
    "home": "the home page: 'press <button>', or 'left <time in view> <furthest section>'; never what anyone typed",
    "ask": "the site asked to save your progress (web/account.js): '<first|back> shown', 'save' or 'later' (Not now)",
    "art": "an action in an Art piece (web/tools/art-track.js): unit is the piece, detail the action's name",
}
# What the server adds by itself, from the request it answered: (method, path pattern, name, which statuses count).
SERVER = [
    ("POST", re.compile(r"/api/chat$"), "penny", "ok"),
    ("POST", re.compile(r"/api/learn/chat$"), "penny", "ok"),
    ("POST", re.compile(r"/api/kai$"), "kai", "ok"),
    ("POST", re.compile(r"/api/learn/(run|evals|ask-enforce)$"), "run", "ok"),
    ("POST", re.compile(r"/api/tools/[a-z]+/(run|answer)$"), "run", "ok"),
    ("POST", re.compile(r"/api/auth/email/verify$"), "signin", "ok"),  # Google's: /auth/google records it
]
NAMES = set(CLIENT) | {name for *_, name, _ in SERVER} | {"limit", "server_error"}

PER_DAY = 600       # events one visitor may add in a day, on one server copy: a runaway script stops there
MAX_BODY = 2000     # bytes in one event from the browser
BOT = re.compile(r"bot|crawl|spider|slurp|headless|playwright|puppeteer|lighthouse|python|curl|wget|httpx|"
                 r"preview|facebookexternalhit|monitor|uptime|scan|testclient|claude", re.I)  # claude: the desktop app's browser
UNIT = re.compile(r"^[a-z0-9-]{1,40}$")
REF = re.compile(r"^(utm:)?[a-z0-9.-]{1,80}$")

# Is this request one we count? Set per request by middleware(), read by the page shells (tags()).
COUNTED: contextvars.ContextVar[bool] = contextvars.ContextVar("counted", default=False)
_per_day: dict[tuple[str, str], int] = {}


def on() -> bool:
    """True on the live site (Vercel production, with Supabase), unless TELEMETRY=0. A laptop running HOSTED=1 against
    the same Supabase counts nothing: its visits are tests (2026-12-19: four of the first nine "visitors" were)."""
    return os.environ.get("TELEMETRY", "1").strip() != "0" and cloud.on() and hosted.live()


def counted(request) -> bool:
    """Not the owner, not a crawler or a test browser."""
    if not on() or hosted.is_owner(request):
        return False
    ua = request.headers.get("user-agent", "")
    return bool(ua) and not BOT.search(ua)


def tags() -> str:
    """What a page's <head> gets: web/telemetry.js, which sends the course's events and, on Vercel, loads Vercel's
    page-view script. Nothing for a page nobody counts (a laptop, the owner, a crawler)."""
    if not COUNTED.get():
        return ""
    vercel = ' data-vercel' if os.environ.get("VERCEL") else ""
    f = ROOT / "web" / "telemetry.js"
    st = f.stat()
    return f'<script src="/static/telemetry.js?v={_sha1(str(f), st.st_mtime_ns, st.st_size)[:10]}"{vercel}></script>'


@lru_cache(maxsize=8)
def _sha1(path: str, _mtime: int, _size: int) -> str:
    """The file's sha1, as server.asset() stamps a file: its time was the same for every file on Vercel (?v=1540000000),
    so the script was never kept and every page asked the function for it again (2026-12-20)."""
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def _who(request) -> str:
    v = hosted.current()
    vid = v.id if v else hosted.verify(request.cookies.get(hosted.COOKIE, ""))
    return hosted.hashed(vid) if vid else ""


def _clean(text, most: int) -> str:
    return re.sub(r"[\x00-\x1f\x7f<>]", " ", str(text or ""))[:most].strip()


def record(name: str, request, *, unit: str = "", lesson: int = 0, detail: str = "", ref: str = "") -> bool:
    """Save one event, if this request is counted. Never raises: telemetry must not break a page. True if saved."""
    if name not in NAMES or not counted(request):
        return False
    who = _who(request)
    if not who:
        return False  # no visitor cookie: not one person we can count (a client that drops cookies, or a www page's beacon)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key = (day, who)
    if _per_day.get(key, 0) >= PER_DAY:
        return False
    if len(_per_day) > 50000:
        _per_day.clear()  # a new day, or a lot of visitors: start over rather than grow without end
    _per_day[key] = _per_day.get(key, 0) + 1
    row = {"day": day, "who": who, "name": name, "unit": unit if UNIT.match(unit or "") else "",
           "lesson": max(0, min(int(lesson or 0), 999)), "detail": _clean(detail, 160),
           "ref": ref if REF.match(ref or "") else ""}
    try:
        cloud.upsert("events", row)
        return True
    except Exception as exc:  # the database, or anything else: a lost event, never a broken page
        print(f"telemetry {name}: {type(exc).__name__}: {exc}")
        return False


def from_browser(body: dict, request) -> bool:
    """POST /api/e: one event from web/telemetry.js. Only the names in CLIENT, with their fields checked."""
    if not isinstance(body, dict) or body.get("n") not in CLIENT:
        return False
    try:
        lesson = int(body.get("l") or 0)
    except (TypeError, ValueError):
        lesson = 0
    return record(body["n"], request, unit=str(body.get("u") or ""), lesson=lesson, detail=str(body.get("d") or ""),
                  ref=str(body.get("r") or "").lower())


def server_event(method: str, path: str, status: int) -> tuple[str, str] | None:
    """The event a request makes by itself, as (name, detail), or None."""
    if status >= 500:
        return "server_error", f"{status} {method} {path}"
    if status == 429:
        return "limit", path
    for m, pattern, name, when in SERVER:
        if method == m and pattern.search(path) and 200 <= status < 300:
            return name, "/".join(path.split("/")[-2:]) if name == "run" else ""
    return None


def where(exc: BaseException) -> str:
    """The last line of the site's own code an error went through ("hosted.py:128 sync"), never its message, which may
    hold a visitor's data. A server error's event names only the error and the page, so without it a crash that happened
    once on Vercel can't be found again (two in December 2026, a FileExistsError and a FileNotFoundError)."""
    here = ""
    for f in traceback.extract_tb(exc.__traceback__):
        path = Path(f.filename).resolve()
        if path.is_relative_to(ROOT) and not {".venv", "site-packages"} & set(path.parts):
            here = f"{path.name}:{f.lineno} {f.name}"
    return here


async def middleware(request, call_next):
    """Mark whether this request is counted (for the page's tags), and save the event it makes by itself."""
    if not on() or request.url.path.startswith("/static/") or request.url.path == "/api/e":
        return await call_next(request)
    from starlette.concurrency import run_in_threadpool
    token = COUNTED.set(counted(request))
    try:
        try:
            response = await call_next(request)
        except Exception as exc:
            at = where(exc)
            await run_in_threadpool(record, "server_error", request,
                                    detail=f"{type(exc).__name__} {request.method} {request.url.path}" + (f" @ {at}" if at else ""))
            logging.getLogger("agent.telemetry").exception("%s %s", request.method, request.url.path)  # the whole traceback, in Vercel's logs
            raise
        made = server_event(request.method, request.url.path, response.status_code)
        if made:
            await run_in_threadpool(record, made[0], request, detail=made[1])
        return response
    finally:
        COUNTED.reset(token)
