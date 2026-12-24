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

On Vercel (agentclassroom.dev) the server runs as several short-lived copies, none with a disk that lasts, so the
same ideas live in Supabase too (agent/cloud.py, agent/hosted.sql): a request pulls the student's folder from it
before it runs (into /tmp, only when another copy changed it since) and pushes what it changed after; the day's counts
are rows every copy adds to; and the owner's numbers are read from those rows. Sign in with Google
(agent/accounts.py) ties a copy to an account, so it follows the student to another browser.

A request knows its visitor through a context variable, set by middleware() for the length of the request.
A thread started inside a request doesn't inherit it, so pass the function through carry() first.
"""
import asyncio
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
from datetime import datetime, timedelta, timezone
from pathlib import Path

from starlette.concurrency import run_in_threadpool

from . import cloud, guardrails
from .config import LLM, ROOT, Switches

HOSTED = os.environ.get("HOSTED", "").strip().lower() in ("1", "true", "yes", "on")


def live() -> bool:
    """The production site on Vercel. A laptop running HOSTED=1 against the same Supabase (to try sign-in or a saved
    copy) is not: its model calls and its visits stay out of the live numbers, so the cost they show is the bill."""
    return os.environ.get("VERCEL_ENV", "") == "production"
# On Vercel the repo is read-only and /tmp is the one place to write: there a folder is only this server copy's cache
# of what Supabase keeps.
VISITORS = Path("/tmp/agentclassroom/visitors") if os.environ.get("VERCEL") else ROOT / "data" / "visitors"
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


def hashed(text: str) -> str:
    """How a visitor id or an address is kept in the day's counts: a keyed hash, so the counts hold neither a key to
    someone's copy nor where they connect from."""
    return hmac.new(SECRET, b"who:" + text.encode(), hashlib.sha256).hexdigest()[:16]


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

_switches: dict[str, tuple[int, Switches]] = {}  # visitor id: (switches.json's mtime when read, the set)
_switches_lock = threading.Lock()


def switches(shared: Switches) -> Switches:
    """The switches this request runs with: the visitor's own set (they start as shipped), else the shared one.
    Read again when switches.json changed under us: on Vercel another server copy may have saved a change."""
    v = CURRENT.get()
    if v is None:
        return shared
    saved = v.folder / "switches.json"
    stamp = saved.stat().st_mtime_ns if saved.exists() else 0
    with _switches_lock:
        if v.id not in _switches or _switches[v.id][0] != stamp:
            s = Switches()
            if saved.exists():
                try:
                    s.update(json.loads(saved.read_text(encoding="utf-8")))
                except (ValueError, KeyError):
                    pass  # a switch was renamed since: start from the defaults
            if not guardrails.model_allowed(s.model, LLM.model, LLM.models):
                s.model = ""  # saved before the check, or the owner took that model off the list since
            _switches[v.id] = (stamp, s)
        return _switches[v.id][1]


def save_switches(s: Switches) -> None:
    """Keep the visitor's switches in their folder, so a restart doesn't put them back."""
    v = CURRENT.get()
    if v is not None:
        v.folder.mkdir(parents=True, exist_ok=True)
        saved = v.folder / "switches.json"
        saved.write_text(json.dumps(s.to_dict()), encoding="utf-8")
        with _switches_lock:
            _switches[v.id] = (saved.stat().st_mtime_ns, s)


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


# ---- the day's counts in Supabase, for every server copy at once (agent/hosted.sql: counts, spend, take_run) -------

def _counts(day: str, *pairs: tuple[str, str]) -> dict[tuple[str, str], int]:
    """Today's counts for these (kind, who) pairs, 0 for one not counted yet."""
    kinds = ",".join(sorted({k for k, _ in pairs}))
    rows = cloud.select("counts", day=f"eq.{day}", kind=f"in.({kinds})", select="kind,who,n")
    got = {(r["kind"], r["who"]): r["n"] for r in rows}
    return {p: got.get(p, 0) for p in pairs}


def _cloud_over(v: Visitor, day: str) -> str:
    try:
        n = _counts(day, ("tokens", ""), ("tokens:ip", hashed(v.ip)), ("tokens:visitor", hashed(v.id)),
                    ("tokens:anon", ""))
        site, ip, visitor, anon = n.values()
        if site >= guardrails.SITE_TOKENS_DAY:
            return "site"
        if anon >= guardrails.ANON_TOKENS_DAY and not signed_in(v):
            return "anon"
    except cloud.CloudError as exc:
        print(f"limits: {exc}")
        return "site"  # can't check what's been spent: no model call, rather than an unbounded one
    if ip >= guardrails.IP_TOKENS_DAY:
        return "ip"
    return "visitor" if visitor >= guardrails.VISITOR_TOKENS_DAY else ""


_signed: dict[str, tuple[float, bool]] = {}  # visitor id: (when looked up, has an account), for a minute
SIGNED_SECONDS = 60


def signed_in(v: Visitor, now: float | None = None) -> bool:
    """Is this copy tied to an account (agent/accounts.py)? Only guests count toward guardrails.ANON_TOKENS_DAY.
    Looked up at most once a minute per visitor; raises CloudError when the database can't say."""
    now = time.time() if now is None else now
    hit = _signed.get(v.id)
    if hit and now - hit[0] < SIGNED_SECONDS:
        return hit[1]
    rows = cloud.select("visitors", id=f"eq.{v.id}", select="user_id")
    yes = bool(rows and rows[0].get("user_id"))
    if len(_signed) > 5000:
        _signed.clear()
    _signed[v.id] = (now, yes)
    return yes


def allow() -> None:
    """Before a model call: raise OverLimit if this visitor, their IP or the site has spent today's budget."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    day = _day()
    if cloud.on():
        which = _cloud_over(v, day)
        if which:
            raise OverLimit(guardrails.LIMIT_WORDS[which])
        return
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
    if cloud.on() and live():
        try:
            cloud.rpc("spend", p_day=day, p_ip=hashed(v.ip), p_visitor=hashed(v.id), p_tokens=int(tokens),
                      p_micro=round((cost or 0.0) * 1_000_000), p_model=model or "")
            if not signed_in(v):
                cloud.rpc("bump", p_day=day, p_kind="tokens:anon", p_who="", p_n=int(tokens))
        except cloud.CloudError as exc:
            print(f"spend: {exc}")
        return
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


def _cloud_left(kind: str, v: Visitor, most_visitor: int, most_ip: int) -> int:
    try:
        n = _counts(_day(), (f"{kind}:visitor", hashed(v.id)), (f"{kind}:ip", hashed(v.ip)))
    except cloud.CloudError:
        return 0
    used_v, used_ip = n.values()
    return max(0, min(most_visitor - used_v, most_ip - used_ip))


def _cloud_take(kind: str, v: Visitor, most_visitor: int, most_ip: int) -> None:
    try:
        hit = cloud.rpc("take_run", p_day=_day(), p_kind=kind, p_visitor=hashed(v.id), p_ip=hashed(v.ip),
                        p_max_visitor=most_visitor, p_max_ip=most_ip)
    except cloud.CloudError as exc:
        print(f"take_run: {exc}")
        hit = "visitor"
    if hit:
        raise OverLimit(guardrails.LIMIT_WORDS[kind if hit == "visitor" else f"{kind}_ip"])


def _cloud_refund(kind: str, v: Visitor) -> None:
    try:
        for who, h in (("visitor", hashed(v.id)), ("ip", hashed(v.ip))):
            cloud.rpc("bump", p_day=_day(), p_kind=f"{kind}:{who}", p_who=h, p_n=-1)
    except cloud.CloudError as exc:
        print(f"refund: {exc}")


def rag_runs_left() -> int | None:
    """How many live answers this visitor has left today. None on a laptop, where your own key pays and nothing counts."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return None
    if cloud.on():
        return _cloud_left("rag", v, guardrails.RAG_RUNS_DAY, guardrails.RAG_RUNS_IP_DAY)
    with _budget_lock:
        _rag_today()
        return max(0, min(guardrails.RAG_RUNS_DAY - _rag["visitor"].get(v.id, 0),
                          guardrails.RAG_RUNS_IP_DAY - _rag["ip"].get(v.ip, 0)))


def rag_run() -> None:
    """Before a live answer: count it, or raise OverLimit if this visitor or their address has used today's."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    if cloud.on():
        return _cloud_take("rag", v, guardrails.RAG_RUNS_DAY, guardrails.RAG_RUNS_IP_DAY)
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
    if cloud.on():
        return _cloud_refund("rag", v)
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
    if cloud.on():
        return _cloud_left("trace", v, guardrails.TRACE_RUNS_DAY, guardrails.TRACE_RUNS_IP_DAY)
    with _budget_lock:
        _trace_today()
        return max(0, min(guardrails.TRACE_RUNS_DAY - _trace["visitor"].get(v.id, 0),
                          guardrails.TRACE_RUNS_IP_DAY - _trace["ip"].get(v.ip, 0)))


def trace_run() -> None:
    """Before a live run: count it, or raise OverLimit if this visitor or their address has used today's."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    if cloud.on():
        return _cloud_take("trace", v, guardrails.TRACE_RUNS_DAY, guardrails.TRACE_RUNS_IP_DAY)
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
    if cloud.on():
        return _cloud_refund("trace", v)
    with _budget_lock:
        for table, who in ((_trace["visitor"], v.id), (_trace["ip"], v.ip)):
            if table.get(who, 0) > 0:
                table[who] -= 1


# ---- natural voice clips: a count a day, per visitor, per address and for the site (guardrails.VOICE_CLIPS_DAY) --
_voice = {"day": "", "visitor": {}, "ip": {}, "site": 0}


def voice_clip() -> None:
    """Before an ElevenLabs clip: count it, or raise OverLimit if this visitor, their address or the site has used
    today's. Off the hosted site nothing counts: your own key pays, and its credit cap is yours."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    if cloud.on():
        _cloud_take("voice", v, guardrails.VOICE_CLIPS_DAY, guardrails.VOICE_CLIPS_IP_DAY)
        try:
            hit = cloud.rpc("take_run", p_day=_day(), p_kind="voice_site", p_visitor="all", p_ip="all",
                            p_max_visitor=guardrails.VOICE_CLIPS_SITE_DAY, p_max_ip=guardrails.VOICE_CLIPS_SITE_DAY)
        except cloud.CloudError as exc:
            print(f"take_run: {exc}")
            hit = "visitor"  # can't count the site's clips: none, rather than an uncounted one
        if hit:
            _cloud_refund("voice", v)
            raise OverLimit(guardrails.LIMIT_WORDS["voice_site"])
        return
    with _budget_lock:
        day = _day()
        if _voice["day"] != day:
            _voice.update(day=day, visitor={}, ip={}, site=0)
        if _voice["visitor"].get(v.id, 0) >= guardrails.VOICE_CLIPS_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["voice"])
        if _voice["ip"].get(v.ip, 0) >= guardrails.VOICE_CLIPS_IP_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["voice_ip"])
        if _voice["site"] >= guardrails.VOICE_CLIPS_SITE_DAY:
            raise OverLimit(guardrails.LIMIT_WORDS["voice_site"])
        _voice["visitor"][v.id] = _voice["visitor"].get(v.id, 0) + 1
        _voice["ip"][v.ip] = _voice["ip"].get(v.ip, 0) + 1
        _voice["site"] += 1


def voice_refund() -> None:
    """ElevenLabs gave no clip, so it doesn't count."""
    v = CURRENT.get()
    if not HOSTED or v is None:
        return
    if cloud.on():
        _cloud_refund("voice", v)
        try:
            for who in ("visitor", "ip"):
                cloud.rpc("bump", p_day=_day(), p_kind=f"voice_site:{who}", p_who="all", p_n=-1)
        except cloud.CloudError as exc:
            print(f"refund: {exc}")
        return
    with _budget_lock:
        for table, who in ((_voice["visitor"], v.id), (_voice["ip"], v.ip)):
            if table.get(who, 0) > 0:
                table[who] -= 1
        _voice["site"] = max(0, _voice["site"] - 1)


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


def _cloud_usage(days: int) -> list[dict]:
    since = (datetime.now(timezone.utc).date() - timedelta(days=days - 1)).isoformat()
    by_day: dict[str, dict] = {}
    for r in cloud.select("counts", day=f"gte.{since}", kind="in.(tokens,calls,cost,model,tokens:visitor)", select="day,kind,who,n"):
        d = by_day.setdefault(r["day"], {"day": r["day"], "tokens": 0, "calls": 0, "cost": 0.0, "visitors": 0, "models": {}})
        if r["kind"] == "tokens":
            d["tokens"] = r["n"]
        elif r["kind"] == "calls":
            d["calls"] = r["n"]
        elif r["kind"] == "cost":
            d["cost"] = round(r["n"] / 1_000_000, 6)
        elif r["kind"] == "model":
            d["models"][r["who"]] = r["n"]
        else:
            d["visitors"] += 1
    return sorted(by_day.values(), key=lambda r: r["day"], reverse=True)


def usage(days: int = 30) -> list[dict]:
    """Newest day first: tokens, calls, what the API said it cost, and how many visitors came."""
    if cloud.on():
        return _cloud_usage(days)
    data = _usage()
    rows = [{"day": day, "tokens": d["tokens"], "calls": d["calls"], "cost": d["cost"], "visitors": len(d["visitors"]),
             "models": d.get("models", {})} for day, d in data.items()]
    return sorted(rows, key=lambda r: r["day"], reverse=True)[:days]


OWNER_COOKIE = "owner"
OWNER_DAYS = 400  # from the last visit, not from the key: every page renews it (middleware), so a device stays uncounted.
# 400 is the most Chrome keeps any cookie (the owner, 2026-12-20: "increase that 30 day limit").


def set_owner_cookie(request, response) -> None:
    """The owner's cookie, for OWNER_DAYS more. The key form sets it; each later visit renews it (the owner, 2026-12-20:
    it ran out 30 days after the key, so their computer, phone and tablet would be counted again)."""
    response.set_cookie(OWNER_COOKIE, owner_token(), max_age=OWNER_DAYS * 86400, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))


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
    if cloud.on():
        return len(cloud.select("visitors", select="id"))
    return sum(1 for f in VISITORS.glob("*") if f.is_dir()) if VISITORS.exists() else 0


# ---- expiry ----------------------------------------------------------------------------------------------------

_last_sweep = [0.0]


def sweep(now: float | None = None) -> list[str]:
    """Delete the folders of visitors who haven't come back in VISITOR_DAYS, and an hour after the last visit any
    folder that holds no file (a crawler that followed a redirect, a page that only read). Returns the ids it removed."""
    now = time.time() if now is None else now
    cutoff = now - VISITOR_DAYS * 86400
    if cloud.on():
        try:
            cloud.rpc("sweep", p_days=VISITOR_DAYS)  # the saved copies; below, this server copy's cache of them
        except cloud.CloudError as exc:
            print(f"sweep: {exc}")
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


# ---- a copy kept in Supabase: pulled before a request, pushed after it (on Vercel) ------------------------------
# The folder on this server copy is a cache. MARK, inside it, says which version of the copy it holds; the visitors
# row says the latest. A request that finds them different fetches the whole copy again before it runs.

MARK = ".version"
SEEN_EVERY = 3600  # seconds between "still here" writes for a visitor who only reads
# The version check costs a trip to Supabase, 50 ms of a page's 205 (2026-12-20), and a page asks it for itself and
# each of its API calls. So a response that checked or saved leaves HINT, "this browser saw version N at time T": for
# HINT_SECS, a GET on a server copy that already holds N skips the check. A change made from this browser moves N
# on, so it shows on any server copy at once; only one from another device can take HINT_SECS to show. Writes check.
HINT = "seen"
NONE = "0"  # the hint's version for a visitor with no saved copy yet (a version starts at 1): most visitors, until they save
HINT_SECS = 15
# A GET that began before a change can answer after it, and its old HINT then replaces the change's. So a change also
# leaves WROTE, the version it saved, which no GET ever sets: a hint that names another version doesn't count. A streamed
# chat saves after its headers have gone, so it leaves UNSURE, for as long as a turn may take: every GET checks.
WROTE = "wrote"
UNSURE = "?"
_seen: dict[str, float] = {}
# A visitor's requests running on this server copy now. While one runs, another must not fetch the copy again: that
# empties the folder the first one is writing in. One that finds the copy stale waits for them, up to DRAIN_SECS
# (_catch_up); it doesn't wait for a Run (_long), which takes half a minute. Their pushes take turns.
_inflight: dict[str, int] = {}
_long: dict[str, int] = {}
DRAIN_SECS = 3
_catching: dict[str, list] = {}  # visitor -> [an asyncio.Lock, how many hold it or wait for it]
_push_locks: dict[str, threading.Lock] = {}


def snapshot(folder: Path) -> dict[str, tuple[int, int]]:
    """Each file in a copy, by its path inside it: (when it last changed, its size). What a request changed is what differs."""
    if not folder.exists():
        return {}
    out = {}
    for p in folder.rglob("*"):
        if p.is_file() and p.name != MARK:
            st = p.stat()
            out[p.relative_to(folder).as_posix()] = (st.st_mtime_ns, st.st_size)
    return out


def hinted(request, visitor_id: str, folder: Path, now: float | None = None) -> str:
    """May this GET skip pull()? Yes while its HINT is under HINT_SECS old, is this visitor's, and names the version
    this server copy's folder holds, or NONE where it holds no saved copy. Returns that version, or "" for no."""
    if request.method not in ("GET", "HEAD"):
        return ""
    try:
        version, at, who = request.cookies.get(HINT, "").split(".")
        fresh = 0 <= (time.time() if now is None else now) - int(at) <= HINT_SECS
    except ValueError:
        return ""
    if not (fresh and version and who == visitor_id[:8]) or request.cookies.get(WROTE, version) != version:
        return ""
    mark = folder / MARK
    held = mark.read_text(encoding="utf-8") if mark.exists() else NONE
    return version if held == version else ""


def pull(visitor_id: str, folder: Path, others: bool = False) -> bool | None:
    """Bring this server copy's folder up to the saved copy. Returns True if there is a saved copy. With others (their
    requests are running in this folder) a stale folder is left alone, and None says so."""
    rows = cloud.select("visitors", id=f"eq.{visitor_id}", select="version")
    mark = folder / MARK
    if rows and mark.exists() and mark.read_text(encoding="utf-8") == str(rows[0]["version"]):
        return True  # up to date: the usual case
    if others:
        return None if rows else False  # nothing saved yet: what's running here may be about to save the first copy
    # Fetched before the old folder goes, so a database that's down leaves what was here, not an empty store.
    files = cloud.select("visitor_files", visitor=f"eq.{visitor_id}", select="path,body", order="path") if rows else []
    shutil.rmtree(folder, ignore_errors=True)  # stale, or the saved copy is gone (expired): start from what's saved
    if not rows:
        return False
    for f in files:
        dest = (folder / f["path"]).resolve()
        if folder.resolve() not in dest.parents:
            continue  # a path that would leave the folder: never written
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(f["body"].encode("utf-8"))
    folder.mkdir(parents=True, exist_ok=True)
    mark.write_text(str(rows[0]["version"]), encoding="utf-8")
    return True


async def _catch_up(request, visitor_id: str, folder: Path) -> tuple[str, bool]:
    """Bring the folder up to date and count this request as running in it, one request at a time: a page's calls come
    together, and one that didn't wait for the first one's fetch read a folder still empty (checkout said the cart was
    empty, 2026-12-23). Returns (the hint that skipped the check, or ""; is there a saved copy)."""
    mine = _catching.setdefault(visitor_id, [asyncio.Lock(), 0])
    mine[1] += 1
    try:
        async with mine[0]:
            skip, saved = hinted(request, visitor_id, folder), False
            try:
                if skip:
                    saved = skip != NONE  # the hint names a saved version, or says there is none
                else:
                    saved = await run_in_threadpool(pull, visitor_id, folder, visitor_id in _inflight)
                    until = time.monotonic() + DRAIN_SECS
                    while saved is None and visitor_id in _inflight and visitor_id not in _long and time.monotonic() < until:
                        await asyncio.sleep(0.02)
                    if saved is None:  # stale: fetch it, unless they're still at it
                        saved = await run_in_threadpool(pull, visitor_id, folder, visitor_id in _inflight) is not False
            except (cloud.CloudError, OSError) as exc:
                print(f"pull {visitor_id[:4]}: {exc}")  # the page still answers, from what this server copy has
            _inflight[visitor_id] = _inflight.get(visitor_id, 0) + 1
            return skip, bool(saved)
    finally:
        mine[1] -= 1
        if not mine[1]:
            _catching.pop(visitor_id, None)


def push(visitor_id: str, folder: Path, before: dict, saved: bool) -> None:
    """Save what this request changed in the copy, and move its version on. `saved`: pull() found a saved copy."""
    after = snapshot(folder)
    changed = [p for p, stamp in after.items() if before.get(p) != stamp]
    gone = [p for p in before if p not in after]
    if not changed and not gone:
        if saved and time.time() - _seen.get(visitor_id, 0) > SEEN_EVERY:  # a visit that only read keeps the copy too
            _seen[visitor_id] = time.time()
            cloud.update("visitors", {"seen_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{visitor_id}")
        return
    if not saved:
        cloud.upsert("visitors", {"id": visitor_id}, on_conflict="id")  # its files need the row first
    bodies = {p: (folder / p).read_bytes().decode("utf-8", "replace") for p in changed}
    if saved and any(p.endswith(".jsonl") for p in changed):
        bodies.update(_merge_logs(visitor_id, folder, before, [p for p in changed if p.endswith(".jsonl")]))
    if changed:
        cloud.upsert("visitor_files", [{"visitor": visitor_id, "path": p, "body": bodies[p]} for p in changed],
                     on_conflict="visitor,path")
    for p in gone:
        cloud.delete("visitor_files", visitor=f"eq.{visitor_id}", path=f"eq.{p}")
    row = cloud.rpc("next_version", p_id=visitor_id)[0]
    mark = folder / MARK
    had = mark.read_text(encoding="utf-8") if mark.exists() else "0"
    # Nobody else changed it since we pulled: our folder is the new version. Else fetch it all next time.
    mark.write_text(str(row["version"]) if had == str(row["was"]) else "", encoding="utf-8")


def _merge_logs(visitor_id: str, folder: Path, before: dict, logs: list[str]) -> dict[str, str]:
    """A log (.jsonl: traces, lesson runs) only grows. If another request saved the copy since this one pulled it (a Run
    takes its turn with nobody, so a chat may save meanwhile), keep the saved log and add the lines this request wrote."""
    mark = folder / MARK
    rows = cloud.select("visitors", id=f"eq.{visitor_id}", select="version")
    if not rows or (mark.exists() and mark.read_text(encoding="utf-8") == str(rows[0]["version"])):
        return {}  # nobody saved since: this folder's logs are the newest
    out = {}
    for p in logs:
        saved = cloud.select("visitor_files", visitor=f"eq.{visitor_id}", path=f"eq.{p}", select="body")
        if not saved:
            continue
        mine = (folder / p).read_bytes()
        start = before[p][1] if p in before and before[p][1] <= len(mine) else 0  # its size when this request began
        added = mine[start:].decode("utf-8", "replace")
        if added and not saved[0]["body"].endswith(added):
            out[p] = saved[0]["body"] + ("" if not saved[0]["body"] or saved[0]["body"].endswith("\n") else "\n") + added
    return out


# ---- turns: a visitor's requests that change their copy go one at a time, across every server copy -----------------
# push() saves whole files, so two requests that changed the same file at once (two tabs, a double click) each saved
# their own and one change was lost: 3 of 6 tries on the live site (2026-12-18). Each takes the visitor's turn first
# (take_turn in agent/hosted.sql): the second waits until the first has saved, then pulls what it saved.

TURN_SECS = 120  # a turn ends by itself after this, if its server copy went away mid-request
TURN_WAIT = 30   # seconds a request waits for its turn before it goes ahead anyway: the page answers, at the old risk
NO_TURN = ("/api/learn/evals",)  # a Run takes minutes; it writes its own result file and trace lines (_merge_logs)


def takes_turn(request) -> bool:
    return request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path not in NO_TURN


async def take_turn(visitor_id: str) -> str:
    """Wait for this visitor's turn; return its holder id, or "" when the database didn't answer or the wait ran out."""
    holder, deadline, pause = secrets.token_hex(8), time.monotonic() + TURN_WAIT, 0.1
    while True:
        try:
            if await run_in_threadpool(cloud.rpc, "take_turn", p_visitor=visitor_id, p_holder=holder, p_secs=TURN_SECS):
                return holder
        except cloud.CloudError as exc:
            print(f"turn {visitor_id[:4]}: {exc}")
            return ""
        if time.monotonic() > deadline:
            print(f"turn {visitor_id[:4]}: still taken after {TURN_WAIT} s, going ahead")
            return ""
        await asyncio.sleep(pause)
        pause = min(pause * 1.5, 0.5)


def end_turn(visitor_id: str, holder: str) -> None:
    try:
        cloud.rpc("end_turn", p_visitor=visitor_id, p_holder=holder)
    except cloud.CloudError as exc:
        print(f"end turn {visitor_id[:4]}: {exc}")  # it ends by itself after TURN_SECS


def _push_in_turn(visitor_id: str, folder: Path, before: dict, saved: bool) -> None:
    lock = _push_locks.setdefault(visitor_id, threading.Lock())
    with lock:
        push(visitor_id, folder, before, saved)
    if len(_push_locks) > 1000:  # forget the locks of visitors long gone
        _push_locks.clear()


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
    # A script, a picture, the looks' CSS (/skin/), a usage event, an MCP call or a short link (workshop/links.py): no
    # cookie, nobody's copy. A file that set a cookie was never kept by Vercel's CDN: /skin/dark.css came from the
    # function on every page (2026-12-18).
    if request.url.path.startswith(("/static/", "/skin/", "/s/")) or request.url.path in ("/api/e", "/mcp", "/api/link"):
        return await call_next(request)
    visitor_id = verify(request.cookies.get(COOKIE, ""))
    fresh = visitor_id is None
    if fresh:
        visitor_id = new_id()
    folder = VISITORS / visitor_id
    synced = cloud.on()
    turn = await take_turn(visitor_id) if synced and not fresh and takes_turn(request) else ""
    try:
        return await _serve(request, call_next, visitor_id, fresh, folder, synced, turn)
    except BaseException:
        if turn:
            await run_in_threadpool(end_turn, visitor_id, turn)
        raise


async def _then(body, after):
    """A streamed answer (server.py's live()) is still being made when its first line goes out, so the work after
    the request waits for its end: after() runs, then the last line (the answer) goes, as it would have after the save."""
    held, whole = None, False
    try:
        async for chunk in body:
            if held is not None:
                yield held
            held = chunk
        whole = True
    finally:
        await after()
    if whole and held is not None:
        yield held


async def _serve(request, call_next, visitor_id: str, fresh: bool, folder: Path, synced: bool, turn: str = ""):
    """The request in this visitor's copy: pull it, answer, push what changed, renew the cookie, and free their turn."""
    if synced and not fresh:
        skip, saved = await _catch_up(request, visitor_id, folder)
        _hint_hits[0] += bool(skip)
    else:
        skip, saved = "", False
        _inflight[visitor_id] = _inflight.get(visitor_id, 0) + 1
    long = request.url.path in NO_TURN and request.method == "POST"
    if long:
        _long[visitor_id] = _long.get(visitor_id, 0) + 1

    def out():  # this request no longer runs here
        for running in (_inflight, *([_long] if long else [])):
            running[visitor_id] -= 1
            if not running[visitor_id]:
                del running[visitor_id]
    try:
        folder.mkdir(parents=True, exist_ok=True)
        os.utime(folder)  # their last visit: the sweep goes by it
        if time.time() - _last_sweep[0] > SWEEP_EVERY:
            _last_sweep[0] = time.time()
            await run_in_threadpool(sweep)
        before = snapshot(folder) if synced else {}
        token = CURRENT.set(Visitor(visitor_id, client_ip(request), folder))
        try:
            response = await call_next(request)
        finally:
            CURRENT.reset(token)
    except BaseException:
        out()
        raise

    unsure = []  # the save failed: what is saved is unknown here

    async def after():  # once the answer is made: save what changed, then free the turn
        try:
            if synced:
                try:
                    await run_in_threadpool(_push_in_turn, visitor_id, folder, before, saved)
                except (cloud.CloudError, OSError) as exc:
                    print(f"push {visitor_id[:4]}: {exc}")
                    (folder / MARK).unlink(missing_ok=True)  # not saved: fetch the saved copy again next time
                    unsure.append(1)
            if fresh and not any(p.is_file() for p in folder.rglob("*") if p.name != MARK):
                # A first request that wrote nothing (a search engine's crawler) leaves no folder behind, nor the empty
                # data/ that own() makes when a page only reads.
                shutil.rmtree(folder, ignore_errors=True)
        finally:
            out()  # only now: a fetch while it saves would empty the folder under it
            if turn:
                await run_in_threadpool(end_turn, visitor_id, turn)
    # Signing in can hand this browser another copy: the account's own (agent/accounts.py sets it on request.state).
    cookie_id = getattr(request.state, "visitor_id", visitor_id)
    # Every visit renews the cookie, so it lasts VISITOR_DAYS from the last visit, as the folder does, not the first.
    response.set_cookie(COOKIE, sign(cookie_id), max_age=VISITOR_DAYS * 86400, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))
    if is_owner(request) and not any(c.startswith(OWNER_COOKIE + "=") for c in response.headers.getlist("set-cookie")):
        set_owner_cookie(request, response)
    if response.headers.get("content-type", "").startswith("application/x-ndjson"):
        response.body_iterator = _then(response.body_iterator, after)  # Penny or Kai, still answering
        if synced:  # it saves once its headers are gone: the next request checks
            response.delete_cookie(HINT)
            _set_wrote(request, response, UNSURE, TURN_SECS)
    else:
        mark = folder / MARK
        await after()
        if synced and (unsure or not skip or (mark.read_text(encoding="utf-8") if mark.exists() else NONE) != skip):
            _set_hint(request, response, visitor_id, cookie_id, mark, bool(unsure))  # checked or saved: what it saw, and when
    return response


_hint_hits = [0]  # GETs that skipped the check on this server copy (for a test, and a look in the logs)


def _set_wrote(request, response, version: str, secs: int) -> None:
    response.set_cookie(WROTE, version, max_age=secs, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))


def _set_hint(request, response, visitor_id: str, cookie_id: str, mark: Path, unsure: bool = False) -> None:
    version = mark.read_text(encoding="utf-8") if mark.exists() else NONE
    # A save that failed or met another's (an empty mark), or signing in handed this browser another copy: no hint.
    lost = unsure or not version or cookie_id != visitor_id
    if request.method not in ("GET", "HEAD"):
        _set_wrote(request, response, UNSURE if lost else version, HINT_SECS)
    if lost:
        response.delete_cookie(HINT)
        return
    response.set_cookie(HINT, f"{version}.{int(time.time())}.{visitor_id[:8]}", max_age=HINT_SECS, httponly=True,
                        samesite="lax", secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))
