"""Record Context Chef's answers (web/tools/chef_answers.json): Penny's real reply for every mix of what each ticket
needs, so the game at /tools/chef plays at once, for free, with no model behind it. Things a ticket doesn't need only
change the pot's size and the cost, so they need no answer of their own.

It builds each request with workshop/chef.py, the code the page's data comes from, and stamps each answer with a
signature of that request: change an article, an order or her prompt, and tests/test_chef.py names the answers to record
again. Then read each new answer and update VERDICTS in workshop/chef.py by hand. Run it with the model in .env:
    uv run python scripts/record_chef_answers.py              # every answer whose request changed, or is missing
    uv run python scripts/record_chef_answers.py --all        # every one again
    uv run python scripts/record_chef_answers.py rust knife   # these tickets only
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import llm  # noqa: E402
from benchmarks import meter  # noqa: E402
from workshop import chef  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tickets", nargs="*", help="ticket ids (default: all)")
    ap.add_argument("--all", action="store_true", help="record every answer again, not only the stale ones")
    args = ap.parse_args()
    out = chef.answers()
    out.pop("_rates", None)
    jobs = [(t, c) for t in chef.TICKETS if not args.tickets or t["id"] in args.tickets for c in chef.subsets(t)
            if args.all or out.get(t["id"], {}).get(chef.key_of(c), {}).get("sig") != chef.sig(t, c)]
    meter.install()

    def one(job):
        t, c = job
        k = chef.key_of(c)
        with meter.tag(f"{t['id']}:{k}"):
            r = llm.chat(chef.messages(t, c), max_tokens=300)
        bill = meter.totals(meter.calls(f"{t['id']}:{k}"))
        return t["id"], k, {"reply": r["content"].strip(), "tokens_in": r["input_tokens"], "tokens_out": r["output_tokens"],
                            "cost": bill["cost"], "model": r["model"], "sig": chef.sig(t, c)}

    with ThreadPoolExecutor(6) as pool:
        for tid, k, r in pool.map(one, jobs):
            out.setdefault(tid, {})[k] = r
            print(f"{tid:8} {k:16} in {r['tokens_in']:5} out {r['tokens_out']:4} ${r['cost']:.6f}  {r['reply'][:90]!r}")
    rows = [r for d in out.values() for r in d.values()]
    tin, tout, cost = (sum(r[f] for r in rows) for f in ("tokens_in", "tokens_out", "cost"))
    # One blended rate per token, from what the calls were billed: the game only needs a fair price per dish.
    out["_rates"] = {"per_token": cost / (tin + tout) if cost else 0.0, "calls": len(rows), "tokens": tin + tout,
                     "cost": cost, "model": rows[0]["model"]}
    chef.ANSWERS.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(jobs)} recorded. Read each new one and update VERDICTS in workshop/chef.py.")


if __name__ == "__main__":
    main()
