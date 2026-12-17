"""Record the trace simulator's sample runs (web/tools/trace_samples.json): real Penny turns, signed in as Riley, so the
page at /tools/trace replays each one at once and for free. A message the visitor types runs Penny live instead.

Each run is one real call of agent/loop.py's run_turn, in a folder of its own (as the landing's chat runs), with the
switches as shipped and the gateway's reply cache off, so the times are real. Two runs break something on purpose:
    fail   the kettle question again, but the order lookup takes 3 s and answers with an error the first time
    block  a $40 credit, over the $15 a credit may be without a person, so the credit_limit guardrail holds it
Each break is shown beside the run it breaks (pair). The file keeps what the page draws: each span's kind, name, start,
length and the fields its card shows, cut short; never a key or a gateway error (the script stops on an error span).

    uv run python scripts/record_trace_samples.py            # record every run again
    uv run python scripts/record_trace_samples.py kettle     # only these
    uv run python scripts/record_trace_samples.py --retrim   # trim() changed: rebuild from the stored traces, no model
"""
import argparse
import json
import os
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

os.environ["LLM_NO_CACHE"] = "1"  # a cached reply comes back in a few ms: the waterfall would lie about the wait
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import tools  # noqa: E402
from agent.config import Switches  # noqa: E402
from agent.loop import run_turn  # noqa: E402
from agent import trace as traces  # noqa: E402
from workshop import trace_sim  # noqa: E402

OUT = ROOT / "web" / "tools" / "trace_samples.json"
TIMEOUT_S = 3.0


def slow_lookup():
    """list_my_orders as it is, except the first call waits TIMEOUT_S and comes back with an error, as a slow
    order system would. (A tool that raised would stop the turn: agent/loop.py's _run_tool catches only bad arguments.)"""
    real, calls = tools.ACTION_TOOLS["list_my_orders"][0], []

    def lookup(ctx, **kw):
        calls.append(1)
        if len(calls) == 1:
            time.sleep(TIMEOUT_S)
            return {"error": f"timeout: the order system didn't answer in {TIMEOUT_S:.0f} s; try again"}
        return real(ctx, **kw)
    return lookup


def record(key: str) -> dict:
    sample = trace_sim.SAMPLES[key]
    saved = tools.ACTION_TOOLS["list_my_orders"]
    if key == "fail":
        tools.ACTION_TOOLS["list_my_orders"] = (slow_lookup(), saved[1])
    try:
        with tempfile.TemporaryDirectory() as folder:
            result = run_turn(f"conv_sim{key[:4]}", trace_sim.CUSTOMER, [], sample["message"], Switches(), Path(folder),
                              source="sim")
    finally:
        tools.ACTION_TOOLS["list_my_orders"] = saved
    row = traces.get(result["trace_id"])
    if any(s["kind"] == "error" for s in row["spans"]):
        sys.exit(f"{key}: the model call failed; nothing written. Try again in a moment.")
    return trace_sim.trim(row)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*", help="the runs to record again (default: all)")
    ap.add_argument("--retrim", action="store_true", help="rebuild each run from its trace in traces/, with no model call")
    args = ap.parse_args()
    keys = args.keys or list(trace_sim.SAMPLES)
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"runs": {}}
    for key in keys:
        if args.retrim:
            row = traces.get(data["runs"].get(key, {}).get("trace_id", ""))
            if not row:
                sys.exit(f"{key}: its trace isn't in traces/ on this machine; record it again instead.")
            run = trace_sim.trim(row)
        else:
            run = record(key)
        data["runs"][key] = run
        calls = [s for s in run["spans"] if s["kind"] == "llm"]
        print(f"{key:7} {run['duration_ms']:>5} ms  {len(calls)} calls  tools {run['tools_called']}  {run['answer'][:70]!r}")
    data["runs"] = {k: data["runs"][k] for k in trace_sim.SAMPLES if k in data["runs"]}
    if not args.retrim:
        data["recorded"] = date.today().isoformat()
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
