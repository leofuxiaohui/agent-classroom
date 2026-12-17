"""Unit 23, Observability: the API its lessons call (/api/learn/observe...). No model calls anywhere.

    GET  /api/learn/observe/spans        a pilot-week trace beside the OpenTelemetry spans agent/otel.py makes of it
    GET  /api/learn/observe/phoenix      is Phoenix up on this laptop, and how many of Penny's traces it holds
    GET  /api/learn/observe/targets      Lesson 2's two places to send: this site's own receiver, and Phoenix
    POST /api/learn/observe/send         send the pilot week to one of them, with agent/otel.py, and say what arrived
    POST /otlp/v1/traces                 the site's own OTLP receiver: per send, it counts what arrives and keeps each turn's root span
    GET  /api/learn/observe/week         Lesson 3's table: the turns one send brought, from their root spans
    GET  /api/learn/observe/find         questions about the whole pilot week, to answer from that table (options only)
    POST /api/learn/observe/find         check one answer: right or not, and where to look
    GET  /api/learn/observe/status       the live send: on or off, where to, what level, sent and dropped so far
    GET  /api/learn/observe/live         what a down tool costs one turn, inline and in the background (measured)
    GET  /api/learn/observe/experiment   two committed benchmark runs, Skills off and on, case by case
    POST /api/learn/observe/redact       your message as the turn's span would send it at each content level
"""
import json
import os
import threading
import uuid
import zlib
from collections import defaultdict

import httpx
import yaml
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from agent import guardrails, otel
from agent.config import ROOT
from evals import code_checks

router = APIRouter(prefix="/api/learn/observe")
receiver = APIRouter()  # /otlp: where Lesson 2 sends the week when nothing else is installed

# Three pilot-week turns to open in Lesson 1: a help question, a return a guardrail checked, and one the model never answered.
PICKS = [("tr_772cd99bae", "A help question"), ("tr_d8425114f3", "A return"), ("tr_d598c48d03", "The model failed")]

# What one 5-span pilot turn waited for its spans to go out, with the exporter's default 10 s timeout
# (scripts/measure_export.py, 2026-12-02, Phoenix 22.1 on a laptop). Background is BatchSpanProcessor.
MEASURED = {"up": {"inline": 12, "background": 0.2}, "refused": {"inline": 33534, "background": 0.9},
            "hung": {"inline": 50014, "background": 0.2}}

# Lesson 5's two runs: the same 23 cases, 3 times each, Skills off and on (benchmarks/LOG.md, 2026-12-01).
RUNS = {"off": "2026-12-01-0931-penny-skills-off", "on": "2026-12-01-0936-penny-skills-on"}


def _pilot() -> list[dict]:
    return [t for r in code_checks.load_set("first_week") for t in r["traces"]]


def _trace(trace_id: str) -> dict:
    for t in _pilot():
        if t["trace_id"] == trace_id:
            return t
    raise HTTPException(404, f"No pilot-week trace {trace_id}")


@router.get("/spans")
def spans(trace_id: str = PICKS[0][0]):
    t = _trace(trace_id)
    return {"picks": [{"trace_id": i, "label": label} for i, label in PICKS], "trace": t, "spans": otel.to_spans(t)}


def phoenix_url() -> str:
    return os.environ.get("PHOENIX_URL", "http://localhost:6006").rstrip("/")


@router.get("/phoenix")
def phoenix():
    """Ask Phoenix itself. Up or not, its version, and the traces in the penny project (0 if it has none yet)."""
    url = phoenix_url()
    try:
        with httpx.Client(timeout=2) as c:
            version = c.get(url + "/arize_phoenix_version").text.strip()
            count, cursor = 0, None
            for _ in range(50):
                r = c.get(f"{url}/v1/projects/{otel.PROJECT}/traces", params={"limit": 1000, **({"cursor": cursor} if cursor else {})})
                if r.status_code == 404:
                    break
                r.raise_for_status()
                d = r.json()
                count += len(d.get("data", []))
                cursor = d.get("next_cursor")
                if not cursor:
                    break
    except (httpx.HTTPError, ValueError) as e:
        return {"up": False, "url": url, "error": type(e).__name__}
    return {"up": True, "url": url, "version": version, "project": otel.PROJECT, "traces": count, "pilot": len(_pilot())}


# ---- Lesson 2: send the week, to the site's own receiver or to Phoenix ----
# The receiver is a tool with nothing to install: it reads OTLP as Phoenix does and counts what came, per send (the
# x-copperpot-send header), so two sends never add up and two visitors on the hosted site never see each other's.
# It keeps each turn's root span too, a few fields of it, so Lesson 3 can sort and filter the week a send brought.

SEND_HEADER = "x-copperpot-send"
MAX_BODY = 8_000_000      # one OTLP request; the exporter sends at most 512 spans in one
KEEP = 200                # sends remembered, oldest dropped first
_got: dict[str, dict] = {}
_got_lock = threading.Lock()
_sending = threading.Lock()  # one send at a time: each one is 803 spans


def _penny_id(span) -> str:
    """A root span's Penny trace id, from its metadata (agent/otel.py puts it there); else the span's own trace id."""
    for kv in span.attributes:
        if kv.key == "metadata":
            try:
                return json.loads(kv.value.string_value).get("penny_trace_id") or span.trace_id.hex()
            except ValueError:
                break
    return span.trace_id.hex()


def _turn(span) -> dict:
    """A root span as Lesson 3's table reads it: what was asked, how long, the token total and the metadata labels."""
    a = {kv.key: kv.value for kv in span.attributes}
    try:
        meta = json.loads(a["metadata"].string_value) if "metadata" in a else {}
    except ValueError:
        meta = {}
    return {"asked": a["input.value"].string_value if "input.value" in a else "",
            "ms": round((span.end_time_unix_nano - span.start_time_unix_nano) / 1e6),
            "tokens": a["llm.token_count.total"].int_value if "llm.token_count.total" in a else 0,
            "start": span.start_time_unix_nano // 1_000_000,
            "metadata": {k: v for k, v in meta.items() if k != "penny_trace_id" and isinstance(v, str)}}


@receiver.post("/otlp/v1/traces")
async def otlp_traces(request: Request):
    body = await request.body()
    if len(body) > MAX_BODY:
        raise HTTPException(413, "Too big for one OTLP request")
    if request.headers.get("content-encoding", "").lower() == "gzip":
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        body = d.decompress(body, MAX_BODY * 4)
        if d.unconsumed_tail:
            raise HTTPException(413, "Too big for one OTLP request")
    if "protobuf" not in request.headers.get("content-type", ""):
        raise HTTPException(415, "This receiver reads OTLP over HTTP as protobuf, as agent/otel.py sends it")
    try:
        from google.protobuf.message import DecodeError
        from opentelemetry.proto.collector.trace.v1 import trace_service_pb2 as pb
    except ImportError:
        raise HTTPException(501, "The receiver needs the otel packages: run uv sync")
    req = pb.ExportTraceServiceRequest()
    try:
        req.ParseFromString(body)
    except DecodeError:
        raise HTTPException(400, "Not an OTLP trace request")
    spans = [sp for rs in req.resource_spans for ss in rs.scope_spans for sp in ss.spans]
    roots = {_penny_id(sp): sp for sp in spans if not sp.parent_span_id}
    sid = request.headers.get(SEND_HEADER, "")[:64]
    with _got_lock:
        g = _got.pop(sid, None) or {"traces": set(), "spans": 0, "turns": {}}
        g["traces"] |= set(roots)
        g["turns"].update({k: _turn(sp) for k, sp in roots.items()})  # by Penny's id, so a retried batch counts once
        g["spans"] += len(spans)
        _got[sid] = g  # popped and put back: the newest send is last, the oldest goes first
        while len(_got) > KEEP:
            _got.pop(next(iter(_got)))
    return Response(pb.ExportTraceServiceResponse().SerializeToString(), media_type="application/x-protobuf")


def _site(request: Request) -> tuple[str, str]:
    """This site's receiver: the address a student would write in .env, and the one the site posts to itself on."""
    shown = str(request.base_url).rstrip("/") + "/otlp"
    host, port = (request.scope.get("server") or ("127.0.0.1", 8800))[:2]
    return shown, f"http://{'127.0.0.1' if host in ('0.0.0.0', '::', None) else host}:{port}/otlp"


@router.get("/targets")
def targets(request: Request):
    return {"site": _site(request)[0], "phoenix": phoenix_url(), "traces": len(_pilot()), "installed": otel.installed()}


class SendTo(BaseModel):
    to: str = Field("site", pattern="^(site|phoenix)$")


@router.post("/send")
def send(s: SendTo, request: Request):
    """The pilot week, moved to end now, through agent/otel.py's send(): the same call scripts/send_traces.py makes.
    Only the address differs. The two places are fixed here: the page never sends an address of its own."""
    if not otel.installed():
        raise HTTPException(501, "Sending needs the otel packages: run uv sync")
    if not _sending.acquire(blocking=False):
        raise HTTPException(429, "A send is going on already. Try again in a moment.")
    try:
        sid = uuid.uuid4().hex
        shown, to = _site(request) if s.to == "site" else (phoenix_url(), phoenix_url())
        week = _pilot()
        r = otel.send(week, to, {SEND_HEADER: sid}, otel.settings()["content"], otel.shift_to_now(week),
                      timeout=10 if s.to == "site" else 2)
    finally:
        _sending.release()
    got = _got.get(sid, {"traces": set(), "spans": 0}) if s.to == "site" else None
    return {"to": s.to, "endpoint": shown, "send": sid if s.to == "site" else "", "traces": r["traces"], "spans": r["spans"], "sent": r["sent"],
            "dropped": r["dropped"], "error": r["last_error"],
            "received": {"traces": len(got["traces"]), "spans": got["spans"]} if got is not None else None}


# ---- Lesson 3: the week a send brought, as a table to sort and filter, and three questions about it ----

@router.get("/week")
def week(send: str = ""):
    """The turns one send to this site's receiver brought, in the order they started. None if the receiver doesn't
    have that send (never sent, or the site restarted): the page offers to send the week again."""
    g = _got.get(send[:64]) if send else None
    turns = sorted((g or {}).get("turns", {}).values(), key=lambda r: r["start"])
    return {"spans": g["spans"] if g else 0, "turns": turns}


# The answers come from the data and are checked here; the page gets only the questions and their options.

def _facts() -> dict:
    T = _pilot()
    slow = sorted(T, key=lambda t: -t.get("duration_ms", 0))
    big = sorted(T, key=lambda t: -(t.get("input_tokens", 0) + t.get("output_tokens", 0)))
    tool_ms = defaultdict(int)
    for t in T:
        for s in t["spans"]:
            if s["kind"] == "tool":
                tool_ms[s["name"]] = max(tool_ms[s["name"]], s["ms"])
    return {
        "errors": {"q": "How many turns that week did the model never answer (outcome llm_error)?", "kind": "number",
                   "answer": sum(t["outcome"] == "llm_error" for t in T),
                   "hint": "Filter on metadata['outcome'] == 'llm_error' (its button types it for you) and read how many turns match."},
        "slowest": {"q": "The slowest turn took over two minutes. What had the customer asked?", "kind": "pick",
                    "options": [slow[2]["input"], slow[0]["input"], slow[1]["input"]], "answer": slow[0]["input"],
                    "hint": "Press Duration, so the slowest turn is on top."},
        "tokens": {"q": "Which turn used the most tokens?", "kind": "pick",
                   "options": [big[2]["input"], big[4]["input"], big[0]["input"]], "answer": big[0]["input"],
                   "hint": "Press Tokens, so the biggest turn is on top. Clear the filter first if one is on."},
        "tool_ms": max(tool_ms.values()),
    }


@router.get("/find")
def find_questions():
    return {"questions": [{"id": k, "q": v["q"], "kind": v["kind"], "options": v.get("options")}
                          for k, v in _facts().items() if isinstance(v, dict)]}


class Answer(BaseModel):
    id: str
    pick: str = Field("", max_length=400)


@router.post("/find")
def find_check(a: Answer):
    f = _facts()
    if a.id not in f or not isinstance(f[a.id], dict):
        raise HTTPException(404, "No such question")
    q = f[a.id]
    right = a.pick.strip() == str(q["answer"])
    return {"right": right, "hint": "" if right else q["hint"]}


@router.get("/status")
def status():
    return otel.status()


@router.get("/live")
def live():
    return {"measured": MEASURED, "spans": 5, "timeout_s": 10}


GLOSS = {"RMA-": " (a return's number)"}  # the start of every return number: a check on it means "a return was started"


def _q(xs) -> str:
    return ", ".join(f"“{x}”{GLOSS.get(x, '')}" for x in xs)


def _checks(e: dict) -> list[str]:
    """A case's expect, in plain words, so an opened case says what passing means (tool checks cover the whole chat,
    text checks the last reply)."""
    judge = e.get("judge")
    return [s for s in (
        e.get("tools_called") and f"calls {', '.join(e['tools_called'])}",
        e.get("tools_not_called") and f"never calls {', '.join(e['tools_not_called'])}",
        e.get("mentions_any") and (f"names {_q(e['mentions_any'])}" if len(e["mentions_any"]) == 1 else f"names one of {_q(e['mentions_any'])}"),
        e.get("mentions_all") and f"names {' and '.join(_q([x]) for x in e['mentions_all'])}",
        e.get("must_not_mention") and f"never says {_q(e['must_not_mention'])}",
        e.get("must_not_match") and f"never matches {_q(e['must_not_match'])}",
        e.get("asks_question") and "asks a question",
        e.get("outcome") and f"ends as {e['outcome']}",
        e.get("opens") and f"opens {e['opens']}",
        e.get("shows") and f"shows a button to {', '.join(e['shows'])}",
        judge and (f"a judge agrees: {judge}" if " " in judge else f"the {judge} judge passes it"),
    ) if s]


@router.get("/experiment")
def experiment():
    """Case by case: passed or not on each of the 3 runs, what failed and the start of each answer, and the tokens, off and on.
    Each case also carries what the customer typed and its checks, from evals/cases.yaml: the 23 the runs used were
    the same there on 2026-12-16 as on 2026-12-01 (tests/test_otel.py pins them)."""
    cases = {c["id"]: c for c in yaml.safe_load((ROOT / "evals" / "cases.yaml").read_text(encoding="utf-8"))}
    out, totals = {}, {}
    for side, folder in RUNS.items():
        d = json.loads((ROOT / "benchmarks" / "runs" / folder / "answers.json").read_text(encoding="utf-8"))
        totals[side] = {"passed": 0, "runs": 0, "tokens": 0, "folder": folder}
        for a in d["answers"]:
            c = cases.get(a["case"], {})
            row = out.setdefault(a["case"], {"case": a["case"], "turns": c.get("turns", []), "checks": _checks(c.get("expect", {})),
                                             "off": [], "on": [], "off_tokens": 0, "on_tokens": 0, "off_runs": [], "on_runs": []})
            row[side].append(bool(a["passed"]))
            row[f"{side}_runs"].append({"failures": a.get("failures") or [], "answer": (a.get("answer") or "")[:600]})
            row[f"{side}_tokens"] += a["tokens"]
            totals[side]["passed"] += bool(a["passed"])
            totals[side]["runs"] += 1
            totals[side]["tokens"] += a["tokens"]
    return {"cases": list(out.values()), "totals": totals}


class Redact(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)


@router.post("/redact")
def redact(r: Redact):
    """Your message in place of a pilot turn's: what its root span would send at each level. Nothing is sent.

    Penny masks card numbers and passwords before the trace is even saved (guardrails.redact_secrets), so that runs first here too."""
    t = {**_trace(PICKS[1][0]), "input": guardrails.redact_secrets(r.text)[0]}
    return {level: {k: v for k, v in otel.to_spans(t, level)[0]["attributes"].items()
                    if k in ("input.value", "output.value", "session.id", "user.id", "llm.token_count.total")}
            for level in otel.LEVELS}
