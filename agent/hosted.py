"""The hosted site: many students on one server, each with their own copy of the course (ROADMAP item 1).

Off unless HOSTED=1 is in the environment. Off, every function here hands back what it was given, and the app is
the one-person laptop app it always was. On:

- **A visitor id.** The first request sets a random id in a signed, HTTP-only cookie. No accounts: the id is all
  that separates two students. The signature (HMAC, keyed with VISITOR_SECRET) means nobody can type in someone
  else's id and read their copy.
- **A folder per visitor.** Everything a student changes lands under data/visitors/<id>/, laid out like the repo:
  returns, carts, tickets and chats in data/, traces in traces/, eval runs in evals/results/, your copy of a help
  article in data/mine/, your eval cases in evals/my_cases.yaml, and the Agent page's switches. own(path) is the
  one function that does it: the modules that write those files ask it where to write.
- **Limits** on every model call, from agent/guardrails.py (Budget): per visitor, per IP and for the whole site.
  agent/llm.py asks allow() before each call and spend() after it.
- **Expiry.** A visitor's folder goes VISITOR_DAYS after their last visit: a sweep, at most once an hour.
- **The owner's numbers** in data/usage.json: tokens, calls and visitors per day, for the cost view (/owner).

A request knows its visitor through a context variable, set by middleware() for the length of the request.
A thread started inside a request doesn't inherit it, so pass the function through carry() first.
"""
import contextvars
import hashlib
import hmac
import json
import os
import secrets
import shutil
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import guardrails
from .config import LLM, ROOT, Switches

HOSTED = os.environ.get("HOSTED", "").strip().lower() in ("1", "true", "yes", "on")
VISITORS = ROOT / "data" / "visitors"
USAGE = ROOT / "data" / "usage.json"
USAGE_DAYS = 90  # days the owner's numbers keep (the cost view shows 30)
COOKIE = "visitor"
VISITOR_DAYS = 30  # a course you come back to: HOSTED.md's first design kept a day, too short for one
SWEEP_EVERY = 3600  # seconds between sweeps for folders past VISITOR_DAYS

# Without a secret the cookies can't be checked after a restart, so each restart would give every student a new,
# empty copy. A random one keeps the site safe (nobody can forge an id) and says so on the console.
SECRET = os.environ.get("VISITOR_SECRET", "").encode() or secrets.token_bytes(32)
if HOSTED and not os.environ.get("VISITOR_SECRET"):
    print("HOSTED=1 without VISITOR_SECRET: visitor cookies stop working when the server restarts.")


@dataclass(frozen=True)
class Visitor:
    id: str     # 16 hex characters, random
    ip: str     # where the request came from, for the per-IP budget
    folder: Path


CURRENT: contextvars.ContextVar[Visitor | None] = contextvars.ContextVar("visitor", default=None)


def current() -> Visitor | None:
    return CURRENT.get()


# ---- the cookie: an id and its signature --------------------------------------------------------------------

def sign(visitor_id: str) -> str:
    mac = hmac.new(SECRET, visitor_id.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{visitor_id}.{mac}"


def verify(cookie: str) -> str | None:
    """The visitor id in a cookie this server signed, or None for a missing, made-up or changed one."""
    visitor_id, _, _mac = (cookie or "").partition(".")
    if len(visitor_id) != 16 or any(c not in "0123456789abcdef" for c in visitor_id):
        return None
    return visitor_id if hmac.compare_digest(sign(visitor_id), cookie) else None


def new_id() -> str:
    return secrets.token_hex(8)


# ---- the visitor's own copy of a file -------------------------------------------------------------------------

def own(path: Path) -> Path:
    """Where this visitor's copy of a repo file lives: data/visitors/<id>/ plus the path inside the repo. Laptop
    (or no visitor, or a path outside the repo, like a test's temp folder): the path as it was."""
    v = CURRENT.get()
    if v is None:
        return path
    path = Path(path)
    try:
        inside = path.resolve().relative_to(ROOT)
    except ValueError:
        return path
    try:
        path.resolve().relative_to(VISITORS)  # already someone's copy (a sandbox under their folder)
        return path
    except ValueError:
        pass
    mine = v.folder / inside
    # A folder the repo has (data/, traces/, evals/results/) is made in their copy too, so code can write into it.
    (mine if path.is_dir() else mine.parent).mkdir(parents=True, exist_ok=True)
    return mine


def key(name: str) -> str:
    """A name for something kept in memory, per visitor on the hosted site (everyone there signs in as Riley)."""
    v = CURRENT.get()
    return f"{v.id}:{name}" if v else name


# ---- the Agent page's switches, one set per visitor ----------------------------------------------------------

_switches: dict[str, Switches] = {}
_switches_lock = threading.Lock()


def switches(shared: Switches) -> Switches:
    """The switches this request runs with: the visitor's own set (they start as shipped), else the shared one."""
    v = CURRENT.get()
    if v is None:
        return shared
    with _switches_lock:
        if v.id not in _switches:
            s, saved = Switches(), v.folder / "switches.json"
            if saved.exists():
                try:
                    s.update(json.loads(saved.read_text(encoding="utf-8")))
                except (ValueError, KeyError):
                    pass  # a switch was renamed since: start from the defaults
            if not guardrails.model_allowed(s.model, LLM.model, LLM.models):
                s.model = ""  # saved before the check, or the owner took that model off the list since
            _switches[v.id] = s
        return _switches[v.id]


def save_switches(s: Switches) -> None:
    """Keep the visitor's switches in their folder, so a restart doesn't put them back."""
    v = CURRENT.get()
    if v is not None:
        v.folder.mkdir(parents=True, exist_ok=True)
        (v.folder / "switches.json").write_text(json.dumps(s.to_dict()), encoding="utf-8")


class VisitorSwitches:
    """Stands in for the server's one Switches: each read and change goes to this visitor's own set (switches()), so
    one student turning Tools off doesn't turn it off for everyone. On the laptop it is the one set, as before."""

    def __init__(self, shared: Switches):
        object.__setattr__(self, "_shared", shared)

    def __getattr__(self, name):
        return getattr(switches(self._shared), name)

    def __setattr__(self, name, value):
        setattr(switches(self._shared), name, value)

    def update(self, changes: dict) -> None:
        s = switches(self._shared)
        s.update(changes)
        save_switches(s)


# ---- threads ------------------------------------------------------------------------------------------------

def carry(fn):
    """fn, run as the visitor who asked for it: a thread (an eval run, a lesson's parallel chats) starts without the
    request's context, so without this its files would land in the shared folders."""
    v = CURRENT.get()

    def run(*args, **kwargs):
        token = CURRENT.set(v)
        try:
            return fn(*args, **kwargs)
        finally:
            CURRENT.reset(token)
    return run


# ---- limits on the model ---------------------------------------------------------------------------------------

BUDGET = guardrails.Budget()
_budget_lock = threading.Lock()


class OverLimit(Exception):
    """A budget is spent. The message is the friendly sentence the page shows."""


def _day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def allow() -> None:
    """Before a model call: raise OverLimit if this visitor, their IP or the site has spent today's budget."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    day = _day()
    with _budget_lock:
        if BUDGET.day != day:  # the first call today, or since a restart: the site's count goes on from the file
            BUDGET.over("", "", day)
            BUDGET.site = _usage().get(day, {}).get("tokens", 0)
        which = BUDGET.over(v.id, v.ip, day)
    if which:
        raise OverLimit(guardrails.LIMIT_WORDS[which])


def spend(tokens: int, model: str = "", cost: float | None = None) -> None:
    """After a model call: count its tokens against the budgets, and add it to the owner's numbers."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    day = _day()
    with _budget_lock:
        BUDGET.spend(v.id, v.ip, tokens, day)
        _usage_add(day, v.id, tokens=tokens, calls=1, cost=cost or 0.0, model=model)


_sent: dict[str, list[float]] = {}  # when each visitor's recent chat messages came in
_sent_day: dict[str, list[float]] = {}


def messages_ok(now: float | None = None) -> bool:
    """One more chat message from this visitor? 20 in 10 minutes, 200 a day (guardrails.VISITOR_MESSAGES...)."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return True
    now = time.time() if now is None else now
    with _budget_lock:
        recent, today = _sent.setdefault(v.id, []), _sent_day.setdefault(v.id, [])
        if not guardrails.rate_ok(today, now, guardrails.VISITOR_MESSAGES_DAY, 86400):
            return False
        if guardrails.rate_ok(recent, now, guardrails.VISITOR_MESSAGES, guardrails.VISITOR_WINDOW):
            return True
        today.pop()  # turned away by the 10-minute limit: it doesn't count toward the day's
        return False


# ---- the RAG simulator's live answers: a count a day, per visitor and per address (guardrails.RAG_RUNS_DAY) -----
_rag = {"day": "", "visitor": {}, "ip": {}}
_rag_embeds: dict[str, list[float]] = {}


def _rag_today() -> None:
    day = _day()
    if _rag["day"] != day:
        _rag.update(day=day, visitor={}, ip={})


def rag_runs_left() -> int | None:
    """How many live answers this visitor has left today. None on a laptop, where your own key pays and nothing counts."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return None
    with _budget_lock:
        _rag_today()
        return max(0, min(guardrails.RAG_RUNS_DAY - _rag["visitor"].get(v.id, 0),
                          guardrails.RAG_RUNS_IP_DAY - _rag["ip"].get(v.ip, 0)))


def rag_run() -> None:
    """Before a live answer: count it, or raise OverLimit if this visitor or their address has used today's."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    with _budget_lock:
        _rag_today()
        if _rag["visitor"].get(v.id, 0) >= guardrails.RAG_RUNS_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["rag"])
        if _rag["ip"].get(v.ip, 0) >= guardrails.RAG_RUNS_IP_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["rag_ip"])
        _rag["visitor"][v.id] = _rag["visitor"].get(v.id, 0) + 1
        _rag["ip"][v.ip] = _rag["ip"].get(v.ip, 0) + 1


def rag_refund() -> None:
    """The model failed, so the run gave nothing: it doesn't count."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    with _budget_lock:
        for table, who in ((_rag["visitor"], v.id), (_rag["ip"], v.ip)):
            if table.get(who, 0) > 0:
                table[who] -= 1


# ---- the trace simulator's live runs: a count a day, per visitor and per address (guardrails.TRACE_RUNS_DAY) --
_trace = {"day": "", "visitor": {}, "ip": {}}


def _trace_today() -> None:
    day = _day()
    if _trace["day"] != day:
        _trace.update(day=day, visitor={}, ip={})


def trace_runs_left() -> int | None:
    """How many live runs this visitor has left today. None on a laptop, where your own key pays and nothing counts."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return None
    with _budget_lock:
        _trace_today()
        return max(0, min(guardrails.TRACE_RUNS_DAY - _trace["visitor"].get(v.id, 0),
                          guardrails.TRACE_RUNS_IP_DAY - _trace["ip"].get(v.ip, 0)))


def trace_run() -> None:
    """Before a live run: count it, or raise OverLimit if this visitor or their address has used today's."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    with _budget_lock:
        _trace_today()
        if _trace["visitor"].get(v.id, 0) >= guardrails.TRACE_RUNS_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["trace"])
        if _trace["ip"].get(v.ip, 0) >= guardrails.TRACE_RUNS_IP_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["trace_ip"])
        _trace["visitor"][v.id] = _trace["visitor"].get(v.id, 0) + 1
        _trace["ip"][v.ip] = _trace["ip"].get(v.ip, 0) + 1


def trace_refund() -> None:
    """Penny failed, so the run gave nothing: it doesn't count."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    with _budget_lock:
        for table, who in ((_trace["visitor"], v.id), (_trace["ip"], v.ip)):
            if table.get(who, 0) > 0:
                table[who] -= 1


def rag_embed_ok(now: float | None = None) -> bool:
    """One more embedding for this visitor? guardrails.RAG_EMBEDS in any 10 minutes."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return True
    with _budget_lock:
        return guardrails.rate_ok(_rag_embeds.setdefault(v.id, []), time.time() if now is None else now,
                                  guardrails.RAG_EMBEDS, guardrails.VISITOR_WINDOW)


# ---- the owner's numbers: data/usage.json ---------------------------------------------------------------------
# {"2026-12-08": {"tokens": 81234, "calls": 40, "cost": 0.11, "visitors": ["3f2a...", ...], "models": {...}}}
# A visitor is kept as a hash of their id, never the id itself: the id is the key to their copy.

def _usage() -> dict:
    return json.loads(USAGE.read_text(encoding="utf-8")) if USAGE.exists() else {}


def _usage_add(day: str, visitor_id: str, tokens: int = 0, calls: int = 0, cost: float = 0.0, model: str = "") -> None:
    data = _usage()
    d = data.setdefault(day, {"tokens": 0, "calls": 0, "cost": 0.0, "visitors": [], "models": {}})
    d["tokens"] += tokens
    d["calls"] += calls
    d["cost"] = round(d["cost"] + cost, 6)
    if model:
        d["models"][model] = d["models"].get(model, 0) + tokens
    who = hashlib.sha256(visitor_id.encode()).hexdigest()[:12]
    if who not in d["visitors"]:
        d["visitors"].append(who)
    for old in sorted(data)[:-USAGE_DAYS]:  # the file is rewritten on every call: keep it short
        del data[old]
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    tmp = USAGE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    tmp.replace(USAGE)


def usage(days: int = 30) -> list[dict]:
    """Newest day first: tokens, calls, what the API said it cost, and how many visitors came."""
    data = _usage()
    rows = [{"day": day, "tokens": d["tokens"], "calls": d["calls"], "cost": d["cost"], "visitors": len(d["visitors"]),
             "models": d.get("models", {})} for day, d in data.items()]
    return sorted(rows, key=lambda r: r["day"], reverse=True)[:days]


OWNER_COOKIE = "owner"


def owner_ok(given: str) -> bool:
    """The owner's key (OWNER_KEY in the environment) opens the cost view. No key set: nobody, on the hosted site."""
    want = os.environ.get("OWNER_KEY", "")
    return bool(want) and hmac.compare_digest(want.encode(), (given or "").encode())


def owner_token() -> str:
    """What the owner's cookie holds once they've given the key (/owner?key=...): a signature of it, not the key."""
    return hmac.new(SECRET, b"owner:" + os.environ.get("OWNER_KEY", "").encode(), hashlib.sha256).hexdigest()


def is_owner(request) -> bool:
    """May this request see the owner's pages (/owner, /feedback)? On a laptop, yes: it's your machine. On the
    hosted site, only with the owner's cookie, and never when no OWNER_KEY is set."""
    if not HOSTED:
        return True
    return bool(os.environ.get("OWNER_KEY")) and hmac.compare_digest(request.cookies.get(OWNER_COOKIE, ""), owner_token())


def copies() -> int:
    """How many visitors have a copy on disk now: everyone who came in the last VISITOR_DAYS."""
    return sum(1 for f in VISITORS.glob("*") if f.is_dir()) if VISITORS.exists() else 0


# ---- expiry ----------------------------------------------------------------------------------------------------

_last_sweep = [0.0]


def sweep(now: float | None = None) -> list[str]:
    """Delete the folders of visitors who haven't come back in VISITOR_DAYS, and an hour after the last visit any
    folder that holds no file (a crawler that followed a redirect, a page that only read). Returns the ids it removed."""
    now = time.time() if now is None else now
    cutoff = now - VISITOR_DAYS * 86400
    gone = []
    for folder in VISITORS.glob("*") if VISITORS.exists() else []:
        if not folder.is_dir():
            continue
        seen = folder.stat().st_mtime
        if seen < cutoff:
            _switches.pop(folder.name, None)
        elif seen > now - 3600 or any(p.is_file() for p in folder.rglob("*")):
            continue  # an empty copy keeps its switches: they live in memory, not in the folder
        shutil.rmtree(folder, ignore_errors=True)
        gone.append(folder.name)
    return gone


# ---- the middleware: who is asking ---------------------------------------------------------------------------

def client_ip(request) -> str:
    """The visitor's address. Behind the host's proxy that's the first X-Forwarded-For entry (set TRUST_PROXY=1)."""
    if os.environ.get("TRUST_PROXY"):
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else ""


async def middleware(request, call_next):
    """Set the visitor for this request (a new one gets a cookie, every one a renewed cookie), touch their folder,
    and sweep now and then."""
    if not HOSTED:
        return await call_next(request)
    visitor_id = verify(request.cookies.get(COOKIE, ""))
    fresh = visitor_id is None
    if fresh:
        visitor_id = new_id()
    folder = VISITORS / visitor_id
    folder.mkdir(parents=True, exist_ok=True)
    os.utime(folder)  # their last visit: the sweep goes by it
    if time.time() - _last_sweep[0] > SWEEP_EVERY:
        _last_sweep[0] = time.time()
        sweep()
    token = CURRENT.set(Visitor(visitor_id, client_ip(request), folder))
    try:
        response = await call_next(request)
    finally:
        CURRENT.reset(token)
    if fresh and not any(p.is_file() for p in folder.rglob("*")):
        # A first request that wrote nothing (a search engine's crawler) leaves no folder behind, nor the empty
        # data/ that own() makes when a page only reads.
        shutil.rmtree(folder, ignore_errors=True)
    # Every visit renews the cookie, so it lasts VISITOR_DAYS from the last visit, as the folder does, not the first.
    response.set_cookie(COOKIE, sign(visitor_id), max_age=VISITOR_DAYS * 86400, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))
    return response
