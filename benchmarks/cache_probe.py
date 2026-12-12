"""Does the provider's prompt cache read Penny's prompt back, and what turns that on or off?

Sends the same first call of a Penny turn (her real prompt, for Riley, and her real tool list) a few times in a row,
for each model, four ways: with or without a cache_control marker on the system prompt (Anthropic's opt-in), and
with the API's reply cache on or off (the LLM_NO_CACHE switch in agent/config.py). Each way starts with its own
random first line, so an earlier way's cache entry can't count. Reads what the API's usage says was written to
and read from the prompt cache on every call.

    uv run python benchmarks/cache_probe.py --models gpt-6-luna,claude-haiku-5-5,claude-sonnet-5-5

Writes benchmarks/runs/<date>-cache-probe/answers.json (every call's usage) and summary.md (the table).
"""
import argparse
import json
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from agent import llm, loop, tools  # noqa: E402
from agent.config import Switches  # noqa: E402

QUESTION = "How long do I have to return something?"
REPLY_CACHE_OFF = {"cache": {"no-cache": True, "no-store": True}}  # what LLM_NO_CACHE=1 adds to every call


def one_way(model: str, marker: bool, reply_cache: bool, calls: int, gap: float) -> list[dict]:
    sw = Switches()
    prompt = f"Probe {uuid.uuid4().hex[:8]}.\n" + loop.system_prompt(tools.customer("cust_you"), sw)
    system = ({"role": "system", "content": [{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}]}
              if marker else {"role": "system", "content": prompt})
    extra = {**llm.thinking_off(model), **({} if reply_cache else REPLY_CACHE_OFF)}
    specs = [schema for _, schema in tools.available(sw, "text").values()]
    rows = []
    for n in range(1, calls + 1):
        r = llm.client().chat.completions.create(
            model=model, messages=[system, {"role": "user", "content": QUESTION}], tools=specs, max_tokens=200,
            **({"extra_body": extra} if extra else {}))
        u = r.usage.model_dump()
        d = u.get("prompt_tokens_details") or {}
        rows.append({"model": model, "case": "cache-probe", "marker": marker, "reply_cache": reply_cache, "call": n,
                     "tokens_in": u["prompt_tokens"], "cached": d.get("cached_tokens") or 0,
                     "written": u.get("cache_creation_input_tokens") or d.get("cache_creation_tokens") or 0,
                     "usage": u})
        print(model, "marker" if marker else "no marker", "reply cache on" if reply_cache else "reply cache off",
              f"call {n}: in {rows[-1]['tokens_in']}, read {rows[-1]['cached']}, wrote {rows[-1]['written']}")
        time.sleep(gap)
    return rows


def summary(rows: list[dict], calls: int) -> str:
    out = ["| Model | Reply cache | Marker | Input per call | Written on call 1 | Read on calls 2 to "
           f"{calls} |", "|---|---|---|---|---|---|"]
    ways = dict.fromkeys((r["model"], r["reply_cache"], r["marker"]) for r in rows)
    for model, reply_cache, marker in ways:
        mine = [r for r in rows if (r["model"], r["reply_cache"], r["marker"]) == (model, reply_cache, marker)]
        later = mine[1:]
        read = sum(r["cached"] for r in later) / max(1, sum(r["tokens_in"] for r in later))
        out.append(f"| {model} | {'on' if reply_cache else 'off'} | {'yes' if marker else 'no'} | "
                   f"{mine[0]['tokens_in']:,} | {mine[0]['written']:,} | {read:.0%} |")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--models", default="gpt-6-luna,claude-haiku-5-5,claude-sonnet-5-5")
    ap.add_argument("--calls", type=int, default=4, help="identical calls per way (default 4)")
    ap.add_argument("--gap", type=float, default=2.0, help="seconds between calls (default 2)")
    args = ap.parse_args()
    rows = []
    for model in args.models.split(","):
        for reply_cache in (True, False):
            for marker in (False, True):
                rows += one_way(model.strip(), marker, reply_cache, args.calls, args.gap)
    folder = HERE / "runs" / f"{datetime.now():%Y-%m-%d-%H%M}-cache-probe"
    folder.mkdir(parents=True)
    (folder / "answers.json").write_text(json.dumps(
        {"what": "cache", "models": args.models.split(","), "calls": args.calls, "question": QUESTION,
         "answers": rows}, indent=1), encoding="utf-8")
    table = summary(rows, args.calls)
    (folder / "summary.md").write_text(f"# Prompt cache probe, {datetime.now():%Y-%m-%d %H:%M}\n\n"
                                       f"{args.calls} identical first calls of a Penny turn per way.\n\n{table}",
                                       encoding="utf-8")
    print(table)
    print(f"Saved {folder.relative_to(HERE.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
