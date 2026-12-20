"""Observability (Unit 23): Penny's traces as OpenTelemetry spans, sent to Phoenix, Langfuse or LangSmith.

agent/otel.py turns a trace into spans (to_spans, plain dicts) and sends them over OTLP; workshop/observe_lab.py is the
API the lessons call. A send must never slow a turn or break it, and the content level decides what words leave the
laptop. The OpenTelemetry packages are in the base install; the sending tests skip in a copy without them.
Run: uv run pytest -q tests/test_otel.py
"""
import base64
import json
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, otel
from evals import code_checks
from workshop import observe_lab

client = TestClient(server.app)
PILOT = [t for r in code_checks.load_set("first_week") for t in r["traces"]]
TURN = next(t for t in PILOT if t["trace_id"] == observe_lab.PICKS[1][0])  # a return: model calls, tools, a guardrail


# ---- the mapping: one trace, one root span and one span per step ----

def test_the_turn_is_the_root_and_each_step_a_child():
    spans = otel.to_spans(TURN)
    root, kids = spans[0], spans[1:]
    assert root["name"] == "penny.turn" and root["kind"] == "AGENT" and root["parent"] is None
    assert len(kids) == len(TURN["spans"]) and all(s["parent"] == 0 for s in kids)
    assert root["end_ms"] == TURN["duration_ms"]
    for s, step in zip(kids, TURN["spans"]):
        assert s["kind"] == otel.KIND[step["kind"]]
        assert s["start_ms"] == step.get("start_ms", 0) and s["end_ms"] >= s["start_ms"]


def test_the_root_carries_what_a_tool_filters_on():
    a = otel.to_spans(TURN)[0]["attributes"]
    assert a["session.id"] == TURN["conversation_id"] and a["user.id"] == TURN["customer_id"]
    assert a["llm.token_count.total"] == TURN["input_tokens"] + TURN["output_tokens"]
    meta = json.loads(a["metadata"])
    assert meta["outcome"] == TURN["outcome"] and meta["penny_trace_id"] == TURN["trace_id"]
    assert a["input.value"] == TURN["input"] and a["output.value"] == TURN["answer"]


def test_model_calls_and_tools_use_openinference_names():
    spans = otel.to_spans(TURN)[1:]
    llm = next(s for s in spans if s["kind"] == "LLM")["attributes"]
    assert {"llm.model_name", "llm.token_count.prompt", "llm.token_count.completion"} <= set(llm)
    tool = next(s for s in spans if s["kind"] == "TOOL")["attributes"]
    assert tool["tool.name"] and "input.value" in tool and "output.value" in tool


def test_a_turn_the_model_never_answered_is_an_error():
    failed = next(t for t in PILOT if t["outcome"] == "llm_error")
    spans = otel.to_spans(failed)
    assert spans[0]["status"] == "ERROR"
    assert any(s["status"] == "ERROR" for s in spans[1:])
    assert otel.to_spans(TURN)[0]["status"] == "OK"


def test_long_text_is_cut():
    spans = otel.to_spans({**TURN, "input": "x" * 10000})
    assert len(spans[0]["attributes"]["input.value"]) == otel.LIMIT


# ---- what words leave the laptop ----

def test_none_sends_no_words_only_names_times_and_counts():
    for s in otel.to_spans(TURN, "none"):
        a = s["attributes"]
        assert "input.value" not in a or s["kind"] in ("GUARDRAIL", "CHAIN")
        if s["kind"] in ("AGENT", "LLM", "TOOL"):
            assert "input.value" not in a and "output.value" not in a, s["name"]
    root = otel.to_spans(TURN, "none")[0]["attributes"]
    assert root["llm.token_count.total"] > 0 and root["session.id"]


def test_guardrail_and_context_spans_hold_no_customer_words():
    """They're sent at every level, so they must carry flags and counts only, never the message."""
    for t in PILOT[:60]:
        for s in otel.to_spans(t, "none"):
            if s["kind"] in ("GUARDRAIL", "CHAIN") and t["input"] and len(t["input"]) > 12:
                assert t["input"] not in s["attributes"].get("output.value", ""), (t["trace_id"], s["name"])


def test_redacted_masks_emails_and_phones_but_not_names():
    text = "I'm Dana Reyes, dana.reyes@example.com or (415) 555-0134, at 12 Oak St."
    out = otel.to_spans({**TURN, "input": text}, "redacted")[0]["attributes"]["input.value"]
    assert "[EMAIL]" in out and "[PHONE]" in out
    assert "dana.reyes@" not in out and "555-0134" not in out
    assert "Dana Reyes" in out and "12 Oak St" in out, "a pattern can't tell a name from a word: Lesson 7 says so"


@pytest.mark.parametrize("text, kind", [
    ("write to me at sam+pans@copper-pot.co.uk", "EMAIL"),
    ("call 415-555-0134", "PHONE"),
    ("call +1 415 555 0134", "PHONE"),
    ("call (415) 555-0134", "PHONE"),
    ("call 415.555.0134", "PHONE"),
])
def test_redact_personal_catches(text, kind):
    assert f"[{kind}]" in guardrails.redact_personal(text)


@pytest.mark.parametrize("text", ["order CP-1001", "it's 2 years old", "12 inch pan, $89.00", "back in 3 weeks"])
def test_redact_personal_leaves_store_words(text):
    assert guardrails.redact_personal(text) == text


def test_the_level_comes_from_env_and_defaults_to_redacted(monkeypatch):
    monkeypatch.delenv("TRACE_CONTENT", raising=False)
    assert otel.settings()["content"] == "redacted"
    monkeypatch.setenv("TRACE_CONTENT", "NONE")
    assert otel.settings()["content"] == "none"
    monkeypatch.setenv("TRACE_CONTENT", "everything")
    assert otel.settings()["content"] == "redacted", "a typo must not send more than the default"


# ---- settings ----

def test_headers_parse_the_otlp_way():
    key = base64.b64encode(b"pk-lf-1:sk-lf-2").decode()
    h = otel.parse_headers(f"Authorization=Basic%20{key},x-langfuse-ingestion-version=4")
    assert h == {"Authorization": f"Basic {key}", "x-langfuse-ingestion-version": "4"}
    assert otel.parse_headers("x-api-key=abc") == {"x-api-key": "abc"}
    assert otel.parse_headers("") == {}


def test_traces_url_adds_v1_traces_once():
    assert otel.traces_url("http://localhost:6006") == "http://localhost:6006/v1/traces"
    assert otel.traces_url("https://cloud.langfuse.com/api/public/otel/") == "https://cloud.langfuse.com/api/public/otel/v1/traces"
    assert otel.traces_url("http://x/v1/traces") == "http://x/v1/traces"


def test_off_by_default_and_status_shows_no_key(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    otel.export(TURN)  # off: nothing happens, nothing raises
    assert otel.status()["on"] is False
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "https://user:pw@cloud.langfuse.com/api/public/otel")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_HEADERS", "Authorization=Basic c2VjcmV0")
    s = otel.status()
    assert s["on"] and s["endpoint"] == "https://cloud.langfuse.com/api/public/otel"
    assert s["headers"] == ["Authorization"] and "c2VjcmV0" not in json.dumps(s) and "pw" not in s["endpoint"]


def test_a_finished_turn_calls_export():
    src = Path(otel.__file__).with_name("trace.py")  # Path, not a "/" split: Windows paths use "\\"
    assert "otel.export(self.data)" in open(src, encoding="utf-8").read()


# ---- sending: never slow, never broken ----

needs_otel = pytest.mark.skipif(not otel.installed(), reason="needs the OpenTelemetry packages: uv sync")


@needs_otel
def test_emit_moves_the_times_by_the_shift():
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    mem = InMemorySpanExporter()
    p = TracerProvider()
    p.add_span_processor(SimpleSpanProcessor(mem))
    assert otel.emit(p.get_tracer("t"), TURN, "full", shift_s=86400) == len(TURN["spans"]) + 1
    got = mem.get_finished_spans()
    root = next(s for s in got if s.name == "penny.turn")
    from datetime import datetime
    want = int((datetime.fromisoformat(TURN["started_at"]).timestamp() + 86400) * 1e9)
    assert abs(root.start_time - want) < 1e6
    assert all(s.parent.span_id == root.context.span_id for s in got if s is not root)
    assert (root.end_time - root.start_time) / 1e6 == pytest.approx(TURN["duration_ms"], abs=1)


@needs_otel
def test_a_hung_tool_does_not_slow_the_turn(monkeypatch):
    """The tool takes the connection and never answers. Inline that costs a turn 50 s (Lesson 4); here it's a queue."""
    hang = socket.socket()
    hang.bind(("127.0.0.1", 0))
    hang.listen(8)
    held = []
    threading.Thread(target=lambda: [held.append(hang.accept()) for _ in range(8)], daemon=True).start()
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", f"http://127.0.0.1:{hang.getsockname()[1]}")
    monkeypatch.setitem(otel._live, "key", None)
    t0 = time.perf_counter()
    for _ in range(5):
        otel.export(TURN)
    # 0.35 s alone; 0.57 s once with every core busy in the pre-push hook (2026-12-16), 2.6 s in the PC's hook while
    # other sessions ran (2026-12-20). Inline it would be 50 s, so 5 s still tells a queue from a wait.
    assert time.perf_counter() - t0 < 5.0
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")


@needs_otel
def test_a_refused_send_is_dropped_and_counted_never_raised(monkeypatch):
    p = otel.provider("http://127.0.0.1:1", background=False, timeout=0.5)
    before = otel.stats["dropped"]
    monkeypatch.setattr("opentelemetry.exporter.otlp.proto.http.trace_exporter._MAX_RETRYS", 0, raising=False)
    otel.emit(p.get_tracer("t"), TURN, "none")
    assert otel.stats["dropped"] > before and otel.stats["last_error"]
    threading.Thread(target=p.shutdown, daemon=True).start()


def test_export_never_raises(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:1")
    monkeypatch.setattr(otel, "emit", lambda *a, **k: 1 / 0)
    monkeypatch.setattr(otel, "_tracer", lambda cfg: None)
    monkeypatch.setattr(otel, "installed", lambda: True)
    otel.export(TURN)
    assert "ZeroDivisionError" in otel.stats["last_error"]


# ---- the lab API ----

def test_spans_endpoint_gives_the_three_picks():
    d = client.get("/api/learn/observe/spans").json()
    assert [p["trace_id"] for p in d["picks"]] == [i for i, _ in observe_lab.PICKS]
    for i, _ in observe_lab.PICKS:
        d = client.get("/api/learn/observe/spans", params={"trace_id": i}).json()
        assert d["trace"]["trace_id"] == i and d["spans"][0]["name"] == "penny.turn"
    assert client.get("/api/learn/observe/spans", params={"trace_id": "tr_nope"}).status_code == 404


def test_the_picks_are_what_their_labels_say():
    by = {t["trace_id"]: t for t in PILOT}
    help_q, ret, failed = (by[i] for i, _ in observe_lab.PICKS)
    assert failed["outcome"] == "llm_error"
    assert any(s["kind"] == "guardrail" for s in ret["spans"]) and any(s["kind"] == "tool" for s in ret["spans"])
    assert help_q["outcome"] != "llm_error"


def test_phoenix_down_says_so(monkeypatch):
    monkeypatch.setenv("PHOENIX_URL", "http://127.0.0.1:1")
    d = client.get("/api/learn/observe/phoenix").json()
    assert d["up"] is False and d["url"] == "http://127.0.0.1:1"


def test_phoenix_up_counts_the_penny_project(monkeypatch):
    def answer(req):
        if req.url.path == "/arize_phoenix_version":
            return httpx.Response(200, text="22.1.0")
        if req.url.params.get("cursor") is None:
            return httpx.Response(200, json={"data": [{}] * 1000, "next_cursor": "c2"})
        return httpx.Response(200, json={"data": [{}] * 5, "next_cursor": None})
    real = httpx.Client
    monkeypatch.setattr(observe_lab.httpx, "Client", lambda **k: real(transport=httpx.MockTransport(answer), **k))
    d = client.get("/api/learn/observe/phoenix").json()
    assert d == {"up": True, "url": observe_lab.phoenix_url(), "version": "22.1.0", "project": "penny",
                 "traces": 1005, "pilot": len(PILOT)}


# ---- Lesson 2: the site's own receiver, and the send to it or to Phoenix ----

@pytest.fixture
def live_site():
    """The lab and the receiver on a real port: the send posts to the site over HTTP, which TestClient can't take."""
    import uvicorn
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(observe_lab.router)
    app.include_router(observe_lab.receiver)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    srv = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    threading.Thread(target=srv.run, kwargs={"sockets": [sock]}, daemon=True).start()
    while not srv.started:
        time.sleep(0.02)
    yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    srv.should_exit = True


@needs_otel
def test_the_week_sent_to_the_site_arrives_whole(live_site):
    want = sum(len(otel.to_spans(t)) for t in observe_lab._pilot())
    for _ in range(2):  # counted per send: a second send is the week again, never twice the week
        r = httpx.post(f"{live_site}/api/learn/observe/send", json={"to": "site"}, timeout=30).json()
        assert r["to"] == "site" and r["traces"] == 202 and r["spans"] == want
        assert r["sent"] == want and r["dropped"] == 0 and r["received"] == {"traces": 202, "spans": want}
    assert r["endpoint"] == f"{live_site}/otlp"


@needs_otel
def test_the_week_comes_back_as_one_row_per_turn(live_site):
    # Find the worst sorts this table: each turn's root span, as the send brought it, under the send's own id
    r = httpx.post(f"{live_site}/api/learn/observe/send", json={"to": "site"}, timeout=30).json()
    assert r["send"]
    w = httpx.get(f"{live_site}/api/learn/observe/week", params={"send": r["send"]}).json()
    rows, pilot = w["turns"], observe_lab._pilot()
    assert w["spans"] == r["spans"] and len(rows) == len(pilot) == 202
    assert sum(x["metadata"]["outcome"] == "llm_error" for x in rows) == 7
    assert max(rows, key=lambda x: x["ms"])["asked"] == "What's the minimum for free shipping?"
    assert max(rows, key=lambda x: x["tokens"])["asked"] == "The kettle lid won't stay closed."
    assert {x["metadata"]["version"] for x in rows} == {"v1", "v2", "v3"}
    assert all("penny_trace_id" not in x["metadata"] for x in rows)
    assert [x["start"] for x in rows] == sorted(x["start"] for x in rows)
    for send in ("", "nope"):  # no send, or one this site never got: an empty table, never someone else's week
        assert httpx.get(f"{live_site}/api/learn/observe/week", params={"send": send}).json() == {"spans": 0, "turns": []}


@needs_otel
def test_a_refused_phoenix_send_is_counted_not_raised(monkeypatch):
    monkeypatch.setenv("PHOENIX_URL", "http://127.0.0.1:1")
    t0 = time.perf_counter()
    r = client.post("/api/learn/observe/send", json={"to": "phoenix"}).json()
    assert time.perf_counter() - t0 < 6  # the page waits on this press: a short timeout, not the live send's 10 s
    assert r["endpoint"] == "http://127.0.0.1:1" and r["sent"] == 0 and r["dropped"] == r["spans"] > 0
    assert r["error"] and r["received"] is None
    assert r["send"] == ""  # only a send to the site has a week to read back


def test_the_send_goes_only_to_the_two_places():
    for to in ("http://169.254.169.254", "localhost:6006", ""):
        assert client.post("/api/learn/observe/send", json={"to": to}).status_code == 422
    t = client.get("/api/learn/observe/targets").json()
    assert t["site"].endswith("/otlp") and t["phoenix"] == observe_lab.phoenix_url() and t["traces"] == 202


def test_one_send_at_a_time():
    assert observe_lab._sending.acquire(blocking=False)
    try:
        r = client.post("/api/learn/observe/send", json={"to": "site"})
        assert r.status_code == 429 and "going on" in r.json()["detail"]
    finally:
        observe_lab._sending.release()


@needs_otel
def test_the_receiver_reads_otlp_and_refuses_the_rest():
    from opentelemetry.proto.collector.trace.v1 import trace_service_pb2 as pb
    pbt = {"content-type": "application/x-protobuf"}
    ok = client.post("/otlp/v1/traces", content=pb.ExportTraceServiceRequest().SerializeToString(), headers=pbt)
    assert ok.status_code == 200 and ok.headers["content-type"] == "application/x-protobuf"
    assert client.post("/otlp/v1/traces", content=b"\xff\xff not otlp", headers=pbt).status_code == 400
    assert client.post("/otlp/v1/traces", json={"resourceSpans": []}).status_code == 415
    assert client.post("/otlp/v1/traces", content=b"0" * (observe_lab.MAX_BODY + 1), headers=pbt).status_code == 413


def test_find_questions_never_send_the_answer():
    qs = client.get("/api/learn/observe/find").json()["questions"]
    assert [q["id"] for q in qs] == ["errors", "slowest", "tokens"]
    facts = observe_lab._facts()
    for q in qs:
        assert "answer" not in q and "hint" not in q
        if q["kind"] == "pick":
            assert len(q["options"]) == 3 and facts[q["id"]]["answer"] in q["options"]
            assert q["options"][0] != facts[q["id"]]["answer"], "the right one isn't first"


def test_find_checks_answers_from_the_week():
    assert sum(t["outcome"] == "llm_error" for t in PILOT) == 7
    r = client.post("/api/learn/observe/find", json={"id": "errors", "pick": "7"}).json()
    assert r == {"right": True, "hint": ""}
    r = client.post("/api/learn/observe/find", json={"id": "errors", "pick": "5"}).json()
    assert r["right"] is False and "llm_error" in r["hint"]
    slow = max(PILOT, key=lambda t: t["duration_ms"])
    assert client.post("/api/learn/observe/find", json={"id": "slowest", "pick": slow["input"]}).json()["right"]
    assert client.post("/api/learn/observe/find", json={"id": "nope", "pick": "x"}).status_code == 404


def test_tools_are_never_the_slow_part():
    """Lesson 3's Note says the tools took a few ms at most: keep it true."""
    assert observe_lab._facts()["tool_ms"] <= 10


def test_live_is_the_measured_numbers():
    d = client.get("/api/learn/observe/live").json()
    m = d["measured"]
    assert set(m) == {"up", "refused", "hung"}
    for case in m.values():
        assert case["background"] < 5 and case["inline"] > case["background"]
    assert m["hung"]["inline"] > 10000 and d["timeout_s"] == 10


def test_experiment_is_the_two_committed_runs():
    d = client.get("/api/learn/observe/experiment").json()
    t = d["totals"]
    assert (t["off"]["passed"], t["off"]["runs"]) == (68, 69) and (t["on"]["passed"], t["on"]["runs"]) == (69, 69)
    assert len(d["cases"]) == 23 and all(len(c["off"]) == 3 and len(c["on"]) == 3 for c in d["cases"])
    flips = [c["case"] for c in d["cases"] if c["off"] != c["on"]]
    assert flips == ["return-outside-window"]
    assert round(100 * (t["on"]["tokens"] / t["off"]["tokens"] - 1)) == 18


def test_an_opened_case_says_what_the_customer_typed_and_what_passing_means():
    # The runs alone read "Just to confirm... shall I start the return?" as good behavior: the page has to show the
    # customer had already said yes, and that the check wants the warranty (found 2026-12-16).
    d = client.get("/api/learn/observe/experiment").json()
    c = next(c for c in d["cases"] if c["case"] == "return-outside-window")
    assert c["turns"][-1] == "Yes, please start the return."
    assert c["checks"] == ["names “warranty”", "never says “RMA-” (a return's number)"]
    assert all(c["turns"] and c["checks"] for c in d["cases"])
    assert all(len(r["answer"]) < 600 for c in d["cases"] for r in c["off_runs"] + c["on_runs"]), "every reply shows whole"


def test_the_cases_the_saved_runs_used_have_not_changed():
    # The page shows today's evals/cases.yaml beside runs saved on 2026-12-01. If one of those 23 cases changes, the
    # page would pair new turns with old replies: show that case's turns from a copy kept with the runs instead.
    import hashlib

    import yaml
    cases = {c["id"]: c for c in yaml.safe_load((Path(server.__file__).parent / "evals" / "cases.yaml").read_text(encoding="utf-8"))}
    ids = sorted(c["case"] for c in client.get("/api/learn/observe/experiment").json()["cases"])
    blob = json.dumps([[i, cases[i]["turns"], cases[i]["expect"]] for i in ids], sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest()[:16] == "71a3a3360746ea8f"


def test_redact_shows_all_three_levels_and_masks_secrets_first():
    msg = "I'm Dana, dana@example.com, card 4111 1111 1111 1111"
    d = client.post("/api/learn/observe/redact", json={"text": msg}).json()
    assert set(d) == set(otel.LEVELS)
    assert "4111" not in json.dumps(d), "the card is masked before any level sees it"
    assert "dana@example.com" in d["full"]["input.value"]
    assert "[EMAIL]" in d["redacted"]["input.value"] and "Dana" in d["redacted"]["input.value"]
    assert "input.value" not in d["none"] and d["none"]["llm.token_count.total"] > 0
    assert client.post("/api/learn/observe/redact", json={"text": ""}).status_code == 422
