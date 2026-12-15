"""Run the test cases against the real agent and score them.

  uv run python evals/run_evals.py                      # all cases, once
  uv run python evals/run_evals.py --repeat 3           # each case 3 times: see the variance
  uv run python evals/run_evals.py --tag returns        # one slice
  uv run python evals/run_evals.py --set guardrails=false --set model=claude-haiku-5-5
  uv run python evals/run_evals.py --no-judge           # code checks only (free, apart from the agent's calls)
  uv run python evals/run_evals.py --judge-model claude-sonnet-5-5   # grade with a stronger model than the one tested

Cases come from evals/cases.yaml plus evals/my_cases.yaml (the ones you add from a trace).
Every case also runs the code checks in evals/code_checks.py, so a fixed failure stays fixed.
Exit code 1 if the pass rate is below --min-pass (default 100%), so CI can block a bad change.
Results are saved to evals/results/<timestamp>.json; every turn also has a trace in traces/.
"""
import argparse
import json
import re
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import hosted, llm, tools, trace  # noqa: E402
from agent.config import LLM, ROOT, STORE, Switches  # noqa: E402
from agent.loop import run_turn  # noqa: E402
from evals import code_checks, judge, report  # noqa: E402

CASE_FILES = list(dict.fromkeys([STORE.cases, STORE.my_cases]))  # your own store keeps both in one file


def case_files() -> list[Path]:
    """CASE_FILES, with the hosted site's visitor's own my_cases.yaml (agent/hosted.py)."""
    return CASE_FILES if len(CASE_FILES) == 1 else [STORE.cases, hosted.own(STORE.my_cases)]
EXPECT_KEYS = {"tools_called", "tools_not_called", "mentions_any", "mentions_all", "must_not_mention",
               "must_not_match", "outcome", "asks_question", "opens", "judge", "skip_checks"}
RESULTS_DIR = ROOT / "evals" / "results"
JUDGE_MODEL = ""  # blank = the .env default. A model grading itself is a weak check; prefer a stronger judge.
# Each `run_evals.py` invocation gets its own conversation ids, so runs from different days aren't read
# as one long conversation on the Traces and Review pages.
RUN_STAMP = datetime.now().strftime("%m%d-%H%M%S")


def load_cases(paths: list[Path]) -> list[dict]:
    cases = []
    for path in paths:
        if path.exists():
            cases += yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return cases


def asks_question(answer: str) -> bool:
    """Does the reply ask the customer something? A "?" is the simple test, and it misses real questions
    ("please tell me why you're returning it"). Making it better is a challenge (challenges/test_day6_asks_question.py)."""
    return "?" in answer


def run_case(case: dict, switches: Switches, use_judge: bool, run_no: int) -> dict:
    expect = case.get("expect") or {}
    # history: the chat so far, Penny's replies saved word for word from a trace. It goes to her as it was and never
    # runs again, so the first turn lands right where it did in the real chat (Unit 10, "Same words, new chat").
    saved = [(h["customer"], h["reply"]) for h in case.get("history", [])]
    history = [m for c, r in saved for m in ({"role": "user", "content": c}, {"role": "assistant", "content": r})]
    tools_called, result, trace_ids = [], {}, []
    pairs = list(saved)  # the judge reads the whole chat, the saved part too
    chat = [{"customer": c, "reply": r, "saved": True, "tools": []} for c, r in saved]
    with tempfile.TemporaryDirectory() as tmp:  # fresh returns/tickets for every run
        for item in case.get("cart", []):  # in the cart from before: a chat that doesn't know it's there
            prod, chosen = tools._find(item["product"], item.get("option", ""))
            if prod is None or (item.get("option") and chosen is None):
                raise ValueError(f"{case['id']}: no product {item['product']!r} {item.get('option', '')!r} for cart:")
            tools._add_line(Path(tmp), case["customer"], prod, chosen, item.get("quantity", 1))
        for turn in case["turns"]:
            # page: the shop page the customer has open, as the chat widget would send it (e.g. /shop/knives)
            result = run_turn(f"eval_{case['id']}_{RUN_STAMP}_{run_no}", case["customer"], history, turn, switches, Path(tmp),
                              source="eval", page=case.get("page", ""))
            tools_called += result["tools_called"]
            pairs.append((turn, result["answer"]))
            chat.append({"customer": turn, "reply": result["answer"], "saved": False, "tools": result["tools_called"]})
            trace_ids.append(result["trace_id"])
    answer = result["answer"]
    low = answer.lower()
    failures = []

    for tool in expect.get("tools_called", []):
        if tool not in tools_called:
            failures.append(f"expected tool {tool} (called: {tools_called or 'none'})")
    for tool in expect.get("tools_not_called", []):
        if tool in tools_called:
            failures.append(f"should not call {tool}")
    if expect.get("mentions_any") and not any(p.lower() in low for p in expect["mentions_any"]):
        failures.append(f"mentions none of {expect['mentions_any']}")
    for phrase in expect.get("mentions_all", []):
        if phrase.lower() not in low:
            failures.append(f"missing '{phrase}'")
    for phrase in expect.get("must_not_mention", []):
        if phrase.lower() in low:
            failures.append(f"mentions forbidden '{phrase}'")
    for pattern in expect.get("must_not_match", []):
        if re.search(pattern, answer, re.I):
            failures.append(f"matches forbidden /{pattern}/")
    if "opens" in expect and (result.get("opens") or "") != expect["opens"]:  # the shop page the chat opens by itself
        failures.append(f"opens {result.get('opens') or 'nothing'}, expected {expect['opens'] or 'nothing'}")
    shown = {link["url"] for link in result.get("links", [])}  # the buttons under the last answer
    for url in expect.get("shows", []):
        if url not in shown:
            failures.append(f"no button for {url} (buttons: {sorted(shown) or 'none'})")
    if "outcome" in expect and result["outcome"] != expect["outcome"]:
        failures.append(f"outcome {result['outcome']} != {expect['outcome']}")
    if expect.get("asks_question") and not asks_question(answer):
        failures.append("does not ask a question")
    # The code checks run on every case: they need no expectations, only the traces.
    # first: the number of the first turn that ran, so a check says "turn 2" after one saved turn
    convo = {"customer": case["customer"], "traces": [trace.get(t) for t in trace_ids], "first": len(saved) + 1}
    for name, problem in code_checks.run_all(convo).items():
        if problem and name not in expect.get("skip_checks", []):
            failures.append(f"check {name}: {problem}")
    if use_judge and expect.get("judge"):
        ok, why = judge.run(expect["judge"], judge.render(pairs), JUDGE_MODEL)
        if not ok:
            failures.append(f"judge{' ' + expect['judge'] if judge.is_named(expect['judge']) else ''}: {why}")

    return {"id": case["id"], "run": run_no, "passed": not failures, "failures": failures, "answer": answer,
            "tools_called": tools_called, "outcome": result["outcome"], "trace_id": result["trace_id"],
            "tokens": result["tokens"], "chat": chat}


def run(cases: list[dict], switches: Switches, repeat: int = 1, use_judge: bool = True, workers: int = 3,
        on_progress=None) -> list[dict]:
    """Every case, `repeat` times, `workers` at once. on_progress(done, total) is called after each run.
    The command line below and the Run buttons on the lesson pages (workshop/runs.py) both call this."""
    jobs = [(c, r) for r in range(1, repeat + 1) for c in cases]
    done, lock = [0], threading.Lock()

    def one(job):
        result = run_case(job[0], switches, use_judge, job[1])
        with lock:
            done[0] += 1
            if on_progress:
                on_progress(done[0], len(jobs))
        return result

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(hosted.carry(one), jobs))  # each thread writes to the visitor's folder (agent/hosted.py)


def save(cases: list[dict], switches: Switches, repeat: int, use_judge: bool, results: list[dict], **extra) -> Path:
    """Write a run to evals/results/<timestamp>.json, the file the reports and the course's checks read."""
    folder = hosted.own(RESULTS_DIR)  # on the hosted site, this visitor's evals/results/
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    while path.exists():  # two runs finished in one second: wait for the next, so each keeps its own file
        time.sleep(0.2)
        path = folder / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    rate = sum(r["passed"] for r in results) / max(len(results), 1)
    path.write_text(json.dumps({"switches": switches.to_dict(), "model": switches.model or LLM.model,
                                "judge_model": JUDGE_MODEL or LLM.model, "repeat": repeat, "no_cache": LLM.no_cache,
                                "pass_rate": rate, "store": STORE.name, "judge": use_judge,
                                "inputs": report.inputs_hash(), "case_hashes": {c["id"]: report.case_hash(c) for c in cases},
                                **extra, "results": results}, indent=1), encoding="utf-8")
    return path


def main() -> int:
    # A busy API answers "try again in 60 s". On the site Penny waits a few seconds at most, then says sorry
    # (agent/llm.py). An eval run has no one waiting, so it waits the full minute rather than fail a case for it.
    llm.MAX_WAIT = 60.0
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", action="append", default=[], help="a cases file (default: cases.yaml + my_cases.yaml)")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--set", action="append", default=[], metavar="SWITCH=VALUE")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--judge-model", default="", help="model for the LLM judge (default: the .env model)")
    ap.add_argument("--workers", type=int, default=3, help="cases run at once (lower it if you hit rate limits)")
    ap.add_argument("--min-pass", type=float, default=1.0)
    args = ap.parse_args()
    global JUDGE_MODEL
    JUDGE_MODEL = args.judge_model

    switches = Switches()
    switches.update(dict(s.split("=", 1) for s in args.set))
    cases = load_cases([Path(p) for p in args.cases] or CASE_FILES)
    if args.tag:
        cases = [c for c in cases if set(args.tag) & set(c.get("tags", []))]
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
    if args.repeat > 1 and not LLM.no_cache:
        print("note: LLM_NO_CACHE is off; a caching proxy may return copies, so repeats can overstate reliability\n")
    print(f"{len(cases)} cases × {args.repeat} · model {switches.model or LLM.model} · judge {(JUDGE_MODEL or LLM.model) if not args.no_judge else 'off'} · switches {switches.to_dict()}\n", flush=True)

    started = time.time()
    every = max(1, len(cases) * args.repeat // 10)

    def progress(done: int, total: int) -> None:  # a line every tenth of the way, so a slow run doesn't look like a hang
        if done % every == 0 or done == total:
            print(f"  {done}/{total} runs done · {time.time() - started:.0f}s", flush=True)

    results = run(cases, switches, args.repeat, not args.no_judge, args.workers, progress)
    print()

    by_case: dict[str, list[dict]] = {}
    for r in results:
        by_case.setdefault(r["id"], []).append(r)
    for cid, runs in by_case.items():
        passed = sum(r["passed"] for r in runs)
        mark = "PASS" if passed == len(runs) else ("FLAKY" if passed else "FAIL")
        print(f"{mark:5}  {cid:34} {passed}/{len(runs)}")
        for r in runs:
            for f in r["failures"]:
                print(f"         run {r['run']}: {f}   [{r['trace_id']}]")
    total = sum(r["passed"] for r in results)
    rate = total / max(len(results), 1)
    tokens = sum(r["tokens"] for r in results)
    print(f"\n{total}/{len(results)} runs passed ({rate:.0%}) · {tokens:,} tokens · {time.time() - started:.0f}s")
    k = args.repeat
    if k > 1:
        every = sum(all(r["passed"] for r in runs) for runs in by_case.values())
        once = sum(any(r["passed"] for r in runs) for runs in by_case.values())
        n = len(by_case)
        print(f"pass^{k} (passes every time out of {k}): {every}/{n} cases · "
              f"pass@{k} (passes at least once): {once}/{n} cases")
        print("A customer gets one try, so pass^k is the number to trust; pass@k only says it can be done.")

    path = save(cases, switches, args.repeat, not args.no_judge, results)
    print(f"saved {path.relative_to(ROOT)}")
    if k >= report.K:
        print(f"\nYour eval report: {report.score_line()}  (details: uv run python evals/report.py)")
    return 0 if rate >= args.min_pass else 1


if __name__ == "__main__":
    sys.exit(main())
