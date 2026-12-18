"""Record the trace simulator's sample runs (web/tools/trace_samples.json): real Penny turns, signed in as Riley, so the
page at /tools/trace replays each one at once and for free. A message the visitor types runs Penny live instead.

Each run is one real call of agent/loop.py's run_turn, in a folder of its own (as the landing's chat runs), with the
switches as shipped and the provider's reply cache off (LLM_NO_CACHE), so the times are real. Five runs break something on purpose:
    fail   the kettle question again, but the order lookup takes 3 s and answers with an error the first time
    block  a $40 credit, over the $15 a credit may be without a person, so the credit_limit guardrail holds it
    loop   the kettle question, but the lookup always says it's still loading: Penny asks again until max_steps stops her
    slow   the kettle question, but the lookup takes 4 s and then answers right: nothing is red
    wrong  the kettle question, but a bug in the lookup sends back only the first order: every span is green, the answer wrong
Each break is shown beside the run it breaks (pair). The file keeps what the page draws: each span's kind, name, start,
length and the fields its card shows, cut short; never a key or a provider error (the script stops on an error span).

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
SLOW_S = 4.0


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


def loading_lookup():
    """list_my_orders never finishes: every call says the orders are still loading and to call again."""
    def lookup(ctx, **kw):
        return {"status": "loading", "orders": [],
                "note": "The order system is still loading this customer's orders. Call list_my_orders again to get them."}
    return lookup


def late_lookup():
    """list_my_orders as it is, but it waits SLOW_S first, as an order system under load would."""
    real = tools.ACTION_TOOLS["list_my_orders"][0]

    def lookup(ctx, **kw):
        time.sleep(SLOW_S)
        return real(ctx, **kw)
    return lookup


def first_only_lookup():
    """list_my_orders with a bug: it sends back only the first order (a page size of 1), so the kettle is missing."""
    real = tools.ACTION_TOOLS["list_my_orders"][0]

    def lookup(ctx, **kw):
        out = real(ctx, **kw)
        return {**out, "orders": out["orders"][:1]}
    return lookup


BROKEN = {"fail": slow_lookup, "loop": loading_lookup, "slow": late_lookup, "wrong": first_only_lookup}


def record(key: str) -> dict:
    sample = trace_sim.SAMPLES[key]
    saved = tools.ACTION_TOOLS["list_my_orders"]
    if key in BROKEN:
        tools.ACTION_TOOLS["list_my_orders"] = (BROKEN[key](), saved[1])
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
