"""Observability: record every step of a turn so you can see why it answered that way.

One trace per customer message, saved as one JSON line in traces/YYYYMMDD.jsonl.
A trace is a list of spans: what went into the model, what came out, which
tools ran with which arguments, and which guardrails fired.

Each span says when it started and how long it took (start_ms, ms, counted from the start of the
trace), so you can draw it as a timeline. at_ms is when it ended. Tool spans carry the step of the
model call that asked for them.
"""
import contextvars
import json
import threading
import time
import uuid
from datetime import datetime, timezone

from . import hosted, otel
from .config import ROOT
from .version import version

TRACE_DIR = ROOT / "traces"
_write_lock = threading.Lock()  # evals run turns in parallel
# Someone watching this turn as it runs: server.py's /api/chat sets it, so the chat can say what Penny is doing
# ("Looking up your orders") before her answer is ready. It gets each span as it's recorded. None: nobody watches.
WATCH: contextvars.ContextVar = contextvars.ContextVar("watch", default=None)


class Trace:
    def __init__(self, conversation_id: str, customer_id: str, message: str, switches: dict, model: str,
                 source: str = "chat", channel: str = "text"):
        self.data = {
            "trace_id": "tr_" + uuid.uuid4().hex[:10],
            "source": source,  # chat (a person in the widget), bench (the Agent page's test bench), eval (evals/run_evals.py)
            # or sim (a message typed into the trace simulator at /tools/trace, workshop/trace_sim.py)
            "channel": channel,  # text (typed), voice (the mic in the chat) or phone (a call): agent/voice.py
            "conversation_id": conversation_id,
            "customer_id": customer_id,
            "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model": model,
            "version": version(),  # changes when the code, prompt or store files change
            "switches": switches,
            "input": message,
            "spans": [],
        }
        self._t0 = time.perf_counter()

    @property
    def id(self) -> str:
        return self.data["trace_id"]

    def clock(self) -> float:
        """Now. Pass it back as span(started=...) for a step that takes time."""
        return time.perf_counter()

    def span(self, kind: str, name: str, started: float | None = None, **data) -> None:
        end = time.perf_counter()
        begin = end if started is None else started
        self.data["spans"].append({"kind": kind, "name": name, "start_ms": self._ms(begin),
                                   "ms": round((end - begin) * 1000), "at_ms": self._ms(end), **data})
        if watch := WATCH.get():
            watch(self.data["spans"][-1])

    def _ms(self, t: float) -> int:
        return round((t - self._t0) * 1000)

    def finish(self, answer: str, outcome: str) -> dict:
        spans = self.data["spans"]
        llm = [s for s in spans if s["kind"] == "llm"]
        self.data.update(
            answer=answer,
            outcome=outcome,
            duration_ms=round((time.perf_counter() - self._t0) * 1000),
            llm_calls=len(llm),
            input_tokens=sum(s.get("input_tokens", 0) for s in llm),
            output_tokens=sum(s.get("output_tokens", 0) for s in llm),
            tools_called=[s["name"] for s in spans if s["kind"] == "tool"],
        )
        folder = hosted.own(TRACE_DIR)  # on the hosted site, this visitor's traces/ (agent/hosted.py)
        folder.mkdir(exist_ok=True)
        day = datetime.now().strftime("%Y%m%d")
        with _write_lock, open(folder / f"{day}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(self.data) + "\n")
        otel.export(self.data)  # to Phoenix, Langfuse... when .env names one (Unit 23); a no-op otherwise
        return self.data


def recent(limit: int = 50, source: str = "") -> list[dict]:
    """Newest first. source="chat", "bench", "eval" or "desk" (Help desk drafts) filters; blank = all."""
    rows = []
    for path in sorted(hosted.own(TRACE_DIR).glob("*.jsonl"), reverse=True):
        for line in reversed(path.read_text(encoding="utf-8").splitlines()):
            row = json.loads(line)
            if source and row.get("source", "chat") != source:
                continue
            rows.append(row)
            if len(rows) >= limit:
                return rows
    return rows


def get(trace_id: str) -> dict | None:
    for path in sorted(hosted.own(TRACE_DIR).glob("*.jsonl"), reverse=True):
        for line in path.read_text(encoding="utf-8").splitlines():
            if f'"{trace_id}"' in line:
                row = json.loads(line)
                if row["trace_id"] == trace_id:
                    return row
    return None
