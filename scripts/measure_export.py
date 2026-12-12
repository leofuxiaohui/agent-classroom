"""How long one turn waits for its spans to go out, when the tool is up, refuses, or hangs (Unit 23, Lesson 4).

    uv run --extra otel python scripts/measure_export.py            # Phoenix at http://localhost:6006 is the "up" case
    uv run --extra otel python scripts/measure_export.py --up URL   # another tool for "up"

Each case sends one 5-span pilot-week turn twice: inline (SimpleSpanProcessor, the turn waits for the send) and in the
background (BatchSpanProcessor, the turn only puts the spans in a queue). "refused" is a port nothing listens on; "hung"
is a socket that takes the connection and never answers, like a tool that's overloaded. The exporter's timeout is its
default, 10 s, and it retries. The numbers in workshop/observe_lab.py (MEASURED) come from this script.
"""
import argparse
import json
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import otel  # noqa: E402
from evals import code_checks  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--up", default="http://localhost:6006", help="a tool that's up (default: Phoenix on this laptop)")
    args = ap.parse_args()
    if not otel.installed():
        print("Needs the otel extra first: uv run --extra otel python scripts/measure_export.py")
        return 1
    turn = code_checks.load_set("first_week")[5]["traces"][0]
    hang = socket.socket()
    hang.bind(("127.0.0.1", 0))
    hang.listen(50)
    held = []  # keep the accepted sockets open, so the exporter waits on them
    threading.Thread(target=lambda: [held.append(hang.accept()) for _ in range(100)], daemon=True).start()
    cases = {"up": args.up, "refused": "http://127.0.0.1:1", "hung": f"http://127.0.0.1:{hang.getsockname()[1]}"}
    out = {}
    for name, endpoint in cases.items():
        out[name] = {}
        for background in (False, True):
            p = otel.provider(endpoint, background=background)
            t0 = time.perf_counter()
            otel.emit(p.get_tracer("measure"), turn, "full")
            out[name]["background" if background else "inline"] = round((time.perf_counter() - t0) * 1000, 1)
            threading.Thread(target=p.shutdown, daemon=True).start()  # don't wait for a dead tool on the way out
        print(f"{name:8} inline {out[name]['inline']:>9,.1f} ms   background {out[name]['background']:>5,.1f} ms", flush=True)
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
