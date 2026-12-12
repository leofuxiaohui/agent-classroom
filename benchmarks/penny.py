"""Benchmark Penny on one or more models: the course's eval cases, with what each model costs and how long it makes
the customer wait.

  uv run python benchmarks/penny.py --models gpt-6-luna,claude-haiku-5-5            # evals/cases.yaml, 3 times each
  uv run python benchmarks/penny.py --models gpt-6-luna --cases evals/catalog_cases.yaml
  uv run python benchmarks/penny.py --models gpt-6-luna --set guardrails=false --label no-guardrails
  uv run python benchmarks/penny.py --tag knowledge --describe "search_help_center=Search articles." --label reworded

It runs each case the way evals/run_evals.py does (same checks, same judge rubrics; it calls its run_case), and
adds, per model: billed cost per 1,000 conversations, tokens, the share of input read from the cache, and the
median and slowest wait for one model call. The judge's own calls are metered apart, so they don't count as Penny's.

Writes benchmarks/runs/<date>-penny-<label>/answers.json (every run: answer, failures, cost, trace id) and summary.md.
"""
import argparse
import json
import statistics
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent.config import LLM, Switches  # noqa: E402
from benchmarks import meter  # noqa: E402
from evals import run_evals  # noqa: E402

HERE = Path(__file__).resolve().parent
JUDGE = "claude-sonnet-5-5"  # what the WORKSHOP.md model table was measured with; use another if Sonnet is tested


def run(models: list[str], cases: list[dict], repeat: int, judge: str, sets: dict, workers: int = 3) -> list[dict]:
    run_evals.JUDGE_MODEL = judge
    real_judge = run_evals.judge.run
    local = threading.local()

    def metered_judge(*args, **kwargs):  # the judge's calls go under their own key
        with meter.tag(local.key + "|judge"):
            return real_judge(*args, **kwargs)
    run_evals.judge.run = metered_judge

    jobs = [(m, c, r) for r in range(1, repeat + 1) for c in cases for m in models]
    done, lock = [0], threading.Lock()

    def one(job):
        model, case, run_no = job
        switches = Switches()
        switches.update({**sets, "model": model})
        local.key = f"{model}|{case['id']}|{run_no}"
        with meter.tag(local.key):
            result = run_evals.run_case(case, switches, bool(judge), run_no)
        row = {"model": model, "case": case["id"], **result, **meter.totals(meter.calls(local.key)),
               "judge_cost": meter.totals(meter.calls(local.key + "|judge"))["cost"]}
        with lock:
            done[0] += 1
            print(f"  {done[0]}/{len(jobs)}  {model:<18} {case['id']:<34} {'PASS' if row['passed'] else 'FAIL'}", flush=True)
        return row

    try:
        with ThreadPoolExecutor(workers * len(models)) as pool:
            return list(pool.map(one, jobs))
    finally:
        run_evals.judge.run = real_judge


def summary(rows: list[dict], repeat: int) -> str:
    lines = ["| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |",
             "|---|---|---|---|---|---|---|---|"]
    for model in dict.fromkeys(r["model"] for r in rows):
        mine = [r for r in rows if r["model"] == model]
        ids = list(dict.fromkeys(r["case"] for r in mine))
        every = sum(all(r["passed"] for r in mine if r["case"] == c) for c in ids)
        waits = sorted(s for r in mine for s in r["call_seconds"]) or [0]
        tin = sum(r["tokens_in"] for r in mine)
        lines.append(f"| {model} | {sum(r['passed'] for r in mine)}/{len(mine)} | {every}/{len(ids)} | "
                     f"{statistics.mean(r['tokens_in'] + r['tokens_out'] for r in mine):,.0f} | "
                     f"{sum(r['cached'] for r in mine) / max(tin, 1):.0%} | {statistics.median(waits):.1f} s | "
                     f"{waits[max(0, round(len(waits) * 0.9) - 1)]:.1f} s | ${statistics.mean(r['cost'] for r in mine) * 1000:.2f} |")
    judge_cost = sum(r["judge_cost"] for r in rows)
    retried = [r for r in rows if r.get("errors")]
    lines += ["", f"Each case × {repeat}. The judge cost ${judge_cost:.4f} on top. {len(retried)} conversations hit an API "
              f"error and a retry ({', '.join(sorted({e for r in retried for e in r['errors']})) or 'none'}). Failures:", ""]
    for r in sorted(rows, key=lambda r: (r["model"], r["case"], r["run"])):
        for f in r["failures"]:
            lines.append(f"- {r['model']} · {r['case']} · run {r['run']}: {f} [{r['trace_id']}]")
    return "\n".join(lines) + "\n"


def describe(texts: dict) -> None:
    """Send another description for some tools, for this run only; agent/tools.py is untouched."""
    if not texts:
        return
    from agent import tools
    real = tools.available
    unknown = set(texts) - set(real(Switches()))
    if unknown:
        raise SystemExit(f"--describe: no tool named {', '.join(sorted(unknown))}")

    def available(switches, channel="text"):
        out = real(switches, channel)
        for name, text in texts.items():
            if name in out:
                fn, schema = out[name]
                out[name] = (fn, {**schema, "function": {**schema["function"], "description": text}})
        return out
    tools.available = available


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="", help="comma-separated (default: LLM_MODEL)")
    ap.add_argument("--cases", action="append", default=[], help="a cases file (default: evals/cases.yaml)")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--set", action="append", default=[], metavar="SWITCH=VALUE", help="as in run_evals.py")
    ap.add_argument("--describe", action="append", default=[], metavar="TOOL=TEXT",
                    help="send this description for the tool instead of its own, as a tool server could reword it")
    ap.add_argument("--judge", default=JUDGE, help="model for the judge rubrics; 'none' for code checks only")
    ap.add_argument("--label", default="")
    ap.add_argument("--workers", type=int, default=3, help="cases at once, per model")
    args = ap.parse_args()
    models = [m.strip() for m in args.models.split(",") if m.strip()] or [LLM.model]
    judge = "" if args.judge == "none" else args.judge
    cases = run_evals.load_cases([Path(p) for p in args.cases] or [ROOT / "evals" / "cases.yaml"])
    if args.tag:
        cases = [c for c in cases if set(args.tag) & set(c.get("tags", []))]
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
    if judge in models:
        print(f"note: {judge} judges its own answers here; pick another --judge for a fair comparison\n")
    if not LLM.no_cache:
        print("note: LLM_NO_CACHE is off, so a caching proxy may return copies and repeats can overstate reliability\n")
    sets = dict(s.split("=", 1) for s in args.set)
    described = dict(d.split("=", 1) for d in args.describe)
    describe(described)
    meter.install()
    print(f"Penny · {len(cases)} cases × {args.repeat} · models {', '.join(models)} · judge {judge or 'off'}\n", flush=True)
    rows = run(models, cases, args.repeat, judge, sets, args.workers)
    text = summary(rows, args.repeat)
    folder = HERE / "runs" / f"{datetime.now():%Y-%m-%d-%H%M}-penny{'-' + args.label if args.label else ''}"
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"what": "penny", "models": models, "judge": judge, "repeat": args.repeat, "sets": sets,
            **({"described": described} if described else {}),
            "cases_files": args.cases or ["evals/cases.yaml"], "cases": [c["id"] for c in cases]}
    (folder / "answers.json").write_text(json.dumps({**meta, "answers": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "summary.md").write_text(f"# Penny benchmark, {datetime.now():%Y-%m-%d %H:%M}\n\n"
                                       f"Models {', '.join(models)} · judge {judge or 'off'} · cases "
                                       f"{', '.join(meta['cases_files'])}\n\n{text}", encoding="utf-8")
    print("\n" + text + f"\nsaved {folder.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
