"""Send Penny's traces to an OpenTelemetry tool: Phoenix, Langfuse, LangSmith or any other (Unit 23).

Penny's own trace (agent/trace.py) stays the record. This file turns one into OpenTelemetry spans,
with the attribute names of OpenInference (input.value, llm.token_count.prompt, tool.name...) that those
tools read, and sends them over OTLP, OpenTelemetry's wire format. Nothing else in Penny changes.

Off unless the endpoint is set in .env (the OpenTelemetry packages come with uv sync, about 3 MB):
    OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:6006   where to send (Phoenix on this laptop)
    OTEL_EXPORTER_OTLP_HEADERS=Authorization=Basic ...  the tool's key, if it needs one
    TRACE_CONTENT=redacted                               full, redacted or none: what words leave the laptop

A live send never slows a turn or breaks it: Trace.finish() puts the spans in a queue and a background
thread sends them in batches. If the tool is down, that batch is dropped and counted (status()), and
Penny answers as before. scripts/send_traces.py sends saved traces, such as the pilot week, the same way.
"""
import json
import os
import threading
import time
from datetime import datetime
from urllib.parse import unquote, urlsplit

KIND = {"llm": "LLM", "tool": "TOOL", "guardrail": "GUARDRAIL", "context": "CHAIN", "error": "LLM"}
LEVELS = ("full", "redacted", "none")
PROJECT = "penny"   # Phoenix files the spans under this project
LIMIT = 4000        # longest text sent in one attribute

stats = {"sent": 0, "dropped": 0, "last_error": ""}  # the live send's, since the site started
_stats = stats
_live = {"key": None, "provider": None, "tracer": None}
_lock = threading.Lock()


def installed() -> bool:
    try:
        import opentelemetry.sdk.trace  # noqa: F401
        import opentelemetry.exporter.otlp.proto.http.trace_exporter  # noqa: F401
        return True
    except ImportError:
        return False


def settings() -> dict:
    content = os.environ.get("TRACE_CONTENT", "").strip().lower() or "redacted"
    return {"endpoint": os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip(),
            "headers": parse_headers(os.environ.get("OTEL_EXPORTER_OTLP_HEADERS", "")),
            "content": content if content in LEVELS else "redacted"}


def parse_headers(text: str) -> dict:
    """OTLP's header format: key=value pairs split by commas, values URL-encoded (Basic%20abc= or Basic abc=)."""
    out = {}
    for pair in text.split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            if k.strip():
                out[k.strip()] = unquote(v.strip())
    return out


def traces_url(endpoint: str) -> str:
    """The base URL plus /v1/traces, as the OpenTelemetry SDKs do with OTEL_EXPORTER_OTLP_ENDPOINT."""
    e = endpoint.rstrip("/")
    return e if e.endswith("/v1/traces") else e + "/v1/traces"


def _text(value, content: str) -> str | None:
    if content == "none" or value is None:
        return None
    s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    if content == "redacted":
        from .guardrails import redact_personal
        s = redact_personal(s)
    return s[:LIMIT]


def _put(attrs: dict, key: str, value, content: str) -> None:
    text = _text(value, content)
    if text is not None:
        attrs[key] = text


def to_spans(trace: dict, content: str = "full") -> list[dict]:
    """One Penny trace as OpenTelemetry spans: the turn first (the root), then one span per step under it.

    Plain dicts, so the lesson pages can show them without the OpenTelemetry packages. Times are ms from the turn's start.
    content="redacted" masks emails and phone numbers; "none" sends no words at all, only names, times and counts.
    """
    failed = trace.get("outcome") == "llm_error"
    root = {"name": "penny.turn", "kind": "AGENT", "parent": None, "start_ms": 0, "end_ms": trace.get("duration_ms", 0),
            "status": "ERROR" if failed else "OK", "attributes": {
                "openinference.span.kind": "AGENT",
                "session.id": trace.get("conversation_id", ""),
                "user.id": trace.get("customer_id", ""),
                "llm.token_count.prompt": trace.get("input_tokens", 0),
                "llm.token_count.completion": trace.get("output_tokens", 0),
                "llm.token_count.total": trace.get("input_tokens", 0) + trace.get("output_tokens", 0),
                "metadata": json.dumps({"outcome": trace.get("outcome"), "version": trace.get("version"),
                                        "source": trace.get("source"), "channel": trace.get("channel", "text"),
                                        "penny_trace_id": trace.get("trace_id")})}}
    _put(root["attributes"], "input.value", trace.get("input"), content)
    _put(root["attributes"], "output.value", trace.get("answer"), content)
    spans = [root]
    for s in trace.get("spans", []):
        kind = s.get("kind", "")
        a = {"openinference.span.kind": KIND.get(kind, "CHAIN")}
        status = "OK"
        if kind == "llm":
            a.update({"llm.model_name": s.get("model", ""), "llm.token_count.prompt": s.get("input_tokens", 0),
                      "llm.token_count.completion": s.get("output_tokens", 0),
                      "llm.token_count.total": s.get("input_tokens", 0) + s.get("output_tokens", 0)})
            _put(a, "output.value", s.get("text") or s.get("tool_requests") or "", content)
        elif kind == "tool":
            a["tool.name"] = s.get("name", "")
            _put(a, "input.value", s.get("arguments", {}), content)
            _put(a, "output.value", s.get("result", ""), content)
            if s.get("error"):  # a tool that failed (the trace simulator marks its timeout): ERROR, as its red bar says
                status = "ERROR"
        elif kind == "error":
            status = "ERROR"
            _put(a, "output.value", s.get("error", ""), content)
        else:  # guardrail, context: their fields are flags and counts, not the customer's words
            a["output.value"] = json.dumps({k: v for k, v in s.items() if k not in ("kind", "name", "start_ms", "ms", "at_ms")})[:LIMIT]
        start = s.get("start_ms", 0)
        spans.append({"name": f"{kind} {s.get('name', '')}".strip(), "kind": a["openinference.span.kind"], "parent": 0,
                      "start_ms": start, "end_ms": start + max(s.get("ms", 0), 0), "status": status, "attributes": a})
    return spans


# ---- sending (needs the OpenTelemetry packages, which uv sync installs) ----

def _counting(inner, counts: dict | None = None):
    """Wrap the OTLP exporter so status() can say how many spans went out and how many were dropped.
    counts is where they're kept: the live send's stats by default, or one send's own (send())."""
    from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

    stats = _stats if counts is None else counts

    class Counting(SpanExporter):
        def export(self, batch):
            try:
                result = inner.export(batch)
            except Exception as e:  # a broken exporter must not take the background thread with it
                result, stats["last_error"] = SpanExportResult.FAILURE, f"{type(e).__name__}: {e}"[:200]
            with _lock:
                if result == SpanExportResult.SUCCESS:
                    stats["sent"] += len(batch)
                else:
                    stats["dropped"] += len(batch)
                    stats["last_error"] = stats["last_error"] or "the tool didn't take the spans"
            return result

        def shutdown(self):
            inner.shutdown()

        def force_flush(self, timeout_millis: int = 30000):
            return True

    return Counting()


def provider(endpoint: str, headers: dict | None = None, background: bool = True, timeout: float = 10, counts: dict | None = None):
    """A TracerProvider that sends to endpoint. background=False sends each span as it ends, in the caller's thread."""
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

    exporter = _counting(OTLPSpanExporter(endpoint=traces_url(endpoint), headers=headers or {}, timeout=timeout), counts)
    p = TracerProvider(resource=Resource.create({"service.name": "penny", "openinference.project.name": PROJECT}),
                       shutdown_on_exit=True)
    p.add_span_processor(BatchSpanProcessor(exporter) if background else SimpleSpanProcessor(exporter))
    return p


def emit(tracer, trace: dict, content: str = "full", shift_s: float = 0) -> int:
    """Start and end the spans of one trace at the times it recorded (moved shift_s seconds later). Returns how many."""
    from opentelemetry import trace as ot
    from opentelemetry.trace import Status, StatusCode

    t0 = int((datetime.fromisoformat(trace["started_at"]).timestamp() + shift_s) * 1e9)
    ns = lambda ms: t0 + int(ms * 1e6)  # noqa: E731
    spans = to_spans(trace, content)
    head = spans[0]
    root = tracer.start_span(head["name"], start_time=ns(0), attributes=head["attributes"])
    ctx = ot.set_span_in_context(root)
    for s in spans[1:]:
        sp = tracer.start_span(s["name"], context=ctx, start_time=ns(s["start_ms"]), attributes=s["attributes"])
        sp.set_status(Status(StatusCode.ERROR, s["attributes"].get("output.value", "")[:200]) if s["status"] == "ERROR"
                      else Status(StatusCode.OK))
        sp.end(end_time=ns(s["end_ms"]))
    root.set_status(Status(StatusCode.ERROR, "llm_error") if head["status"] == "ERROR" else Status(StatusCode.OK))
    root.end(end_time=ns(head["end_ms"]))
    return len(spans)


def shift_to_now(traces: list[dict]) -> float:
    """Seconds to move a recorded set so its last turn ends now, gaps and order kept: tools like Phoenix open on the last 7 days."""
    last = max(datetime.fromisoformat(t["started_at"]).timestamp() + t.get("duration_ms", 0) / 1000 for t in traces)
    return time.time() - last


def send(traces: list[dict], endpoint: str, headers: dict | None = None, content: str = "redacted", shift_s: float = 0,
         timeout: float = 10) -> dict:
    """Send a set of traces once, to any OTLP tool, and wait until it's done: scripts/send_traces.py and Unit 23's
    Send the week both call this. The same code for every tool; only endpoint (and headers, for a key) change."""
    counts = {"sent": 0, "dropped": 0, "last_error": ""}
    p = provider(endpoint, headers, timeout=timeout, counts=counts)
    tracer = p.get_tracer("copper-pot")
    spans = sum(emit(tracer, t, content, shift_s) for t in traces)
    p.force_flush(int(max(timeout, 1) * 3000))
    p.shutdown()
    return {"traces": len(traces), "spans": spans, "url": traces_url(endpoint), "content": content, **counts}


def _tracer(cfg: dict):
    key = (cfg["endpoint"], tuple(sorted(cfg["headers"].items())))
    with _lock:
        if _live["key"] != key:
            if _live["provider"] is not None:
                _live["provider"].shutdown()
            _live.update(key=key, provider=provider(cfg["endpoint"], cfg["headers"]))
            _live["tracer"] = _live["provider"].get_tracer("copper-pot")
        return _live["tracer"]


def export(trace: dict) -> None:
    """Called by Trace.finish() for every turn. Never raises and never waits on the network."""
    cfg = settings()
    if not cfg["endpoint"]:
        return
    try:
        if not installed():
            stats["last_error"] = "the OpenTelemetry packages aren't installed: run uv sync, then start the site again"
            return
        emit(_tracer(cfg), trace, cfg["content"])
    except Exception as e:  # the trace is already saved on disk; a send that fails must not cost the answer
        stats["last_error"] = f"{type(e).__name__}: {e}"[:200]


def flush(timeout_ms: int = 5000) -> None:
    if _live["provider"] is not None:
        _live["provider"].force_flush(timeout_ms)


def status() -> dict:
    """For the lesson page: is it on, where to (no keys), what level, and the counts so far."""
    cfg = settings()
    url = urlsplit(cfg["endpoint"]) if cfg["endpoint"] else None
    return {"on": bool(cfg["endpoint"]), "installed": installed(),
            "endpoint": f"{url.scheme}://{url.hostname}{':' + str(url.port) if url.port else ''}{url.path}" if url else "",
            "headers": sorted(cfg["headers"]), "content": cfg["content"], **stats}
