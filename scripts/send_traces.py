"""Send saved traces to an OpenTelemetry tool (Unit 23): the pilot week by default, or your own.

    uv run --extra otel python scripts/send_traces.py           # the pilot week, to Phoenix on this laptop
    uv run --extra otel python scripts/send_traces.py --source chat -n 50   # your last 50 store chats
    uv run --extra otel python scripts/send_traces.py --content none        # names, times and counts only, no words

A recorded week (the pilot week) is moved so its last turn ends now, gaps and order kept: tools like Phoenix open on
the last 7 days, and the real dates are older. --keep-dates sends them as recorded.

Where it sends: --endpoint, else OTEL_EXPORTER_OTLP_ENDPOINT in .env, else http://localhost:6006 (Phoenix).
The key, if the tool needs one, comes from OTEL_EXPORTER_OTLP_HEADERS in .env. agent/otel.py does the work.
"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import otel  # noqa: E402
from evals import code_checks, monitor  # noqa: E402

PHOENIX = "http://localhost:6006"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="first_week", help="first_week (the pilot week), chat, bench, eval, desk or all")
    ap.add_argument("-n", type=int, default=1000, help="at most this many traces, newest first")
    ap.add_argument("--endpoint", default="", help="the tool's OTLP address (default: .env, else Phoenix)")
    ap.add_argument("--content", choices=otel.LEVELS, default="", help="what words to send (default: TRACE_CONTENT, else redacted)")
    ap.add_argument("--keep-dates", action="store_true", help="send a recorded week at its real dates, not moved to now")
    args = ap.parse_args()
    if not otel.installed():
        print("Needs the otel extra first: uv run --extra otel python scripts/send_traces.py")
        return 1
    cfg = otel.settings()
    endpoint = args.endpoint or cfg["endpoint"] or PHOENIX
    content = args.content or cfg["content"]
    traces = monitor.traces_for(args.source, args.n)[:args.n]
    if not traces:
        print(f"No {args.source} traces to send.")
        return 1
    shift = 0.0
    if args.source in code_checks.SETS and not args.keep_dates:
        last = max(datetime.fromisoformat(t["started_at"]).timestamp() + t.get("duration_ms", 0) / 1000 for t in traces)
        shift = time.time() - last
    p = otel.provider(endpoint, cfg["headers"])
    tracer = p.get_tracer("copper-pot")
    spans = sum(otel.emit(tracer, t, content, shift) for t in traces)
    p.force_flush(30000)
    p.shutdown()
    s = otel.stats
    print(f"{len(traces)} traces, {spans} spans, to {otel.traces_url(endpoint)} ({content})"
          + (f", moved {shift / 86400:.0f} days later so the week ends now" if shift else ""))
    print(f"sent {s['sent']}, dropped {s['dropped']}" + (f": {s['last_error']}" if s["dropped"] else ""))
    return 0 if s["dropped"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
