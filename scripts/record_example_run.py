"""Record the sample run the Agent page walks through, so every student sees the same real example without an API key.

It asks Penny "Can I return my kettle?" as Maya in a new chat, with every switch at its default, and writes the trace
to workshop/example_run.json. Two model calls (list_my_orders, then the answer) is the shape the walk-through and
Unit 5's memory lesson ("called the model twice") read; any other shape is refused and nothing is written.
The trace goes to a scratch folder, not traces/, so the store's numbers (Monitor, Traces) don't count it.

Record it again when Penny's tools or agent/prompt.md change: tests/test_site.py fails until you do.

    uv run python scripts/record_example_run.py
"""
import json
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import loop, tools, trace  # noqa: E402
from agent.config import Switches  # noqa: E402

OUT = ROOT / "workshop" / "example_run.json"
CUSTOMER, MESSAGE = "cust_maya", "Can I return my kettle?"
NOTE = ("A recorded run of one real message, for the walk-through on the Agent page, so every student sees the same "
        "example even without an API key. Made by asking Penny 'Can I return my kettle?' as Maya in a new chat "
        "(scripts/record_example_run.py). The data is fictional. Record it again when Penny's tools or prompt change "
        "(tests in tests/test_site.py check).")


def record() -> dict:
    switches = Switches()
    with tempfile.TemporaryDirectory() as scratch:
        trace.TRACE_DIR = Path(scratch)
        result = loop.run_turn(f"conv_{uuid.uuid4().hex[:8]}", CUSTOMER, [], MESSAGE, switches)
        run = trace.get(result["trace_id"])
    if run is None:
        sys.exit("no trace came back")
    context = next(s for s in run["spans"] if s["kind"] == "context")
    today = len(loop.system_prompt(tools.customer(CUSTOMER), switches))
    problems = [p for ok, p in [
        (run["outcome"] == "answered", f"outcome is {run['outcome']}, not answered"),
        (run["tools_called"] == ["list_my_orders"], f"tools called: {run['tools_called']}, not just list_my_orders"),
        (run["llm_calls"] == 2, f"{run['llm_calls']} model calls, not 2"),
        (context["system_prompt_chars"] == today, f"prompt was {context['system_prompt_chars']}, today's is {today}"),
    ] if not ok]
    if problems:
        print(f"Answer: {run['answer']}")
        sys.exit("Not written: " + "; ".join(problems) + ". Run it again.")
    return {"_note": NOTE, **run}


if __name__ == "__main__":
    run = record()
    OUT.write_text(json.dumps(run, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {run['llm_calls']} model calls, {run['input_tokens']:,} tokens in, "
          f"prompt {next(s for s in run['spans'] if s['kind'] == 'context')['system_prompt_chars']:,} characters")
    print(f"Answer: {run['answer']}")
