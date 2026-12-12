"""Eval report: does every case pass, every time out of 3, on the agent you have now? No model calls.

    uv run python evals/report.py

It reads the runs saved in evals/results/ and, for each case in your store, takes the latest run of the
case that counts:
- run 3 times or more (--repeat 3), with the judge on
- with every switch at its default, on the model in .env (an experiment with the switches isn't your agent)
- for this store (STORE in .env), saved by this version of run_evals.py

A run is STALE when the case, your store's files (business.yaml, articles, orders) or the agent's code
changed after it. Stale runs don't count: run the case again.

The score is "passes X/Y, every time out of 3": X cases passed all their runs, on the agent you have now.
"""
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from agent import hosted  # noqa: E402
from agent.config import LLM, STORE, Switches  # noqa: E402
from agent.version import version  # noqa: E402

RESULTS_DIR = ROOT / "evals" / "results"
BOSSES = ROOT / "evals" / "bosses.yaml"  # Copper Pot's launch bar
K = 3  # every time out of 3


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def case_hash(case: dict) -> str:
    """Changes when anything in the case changes (its turns, its checks, its customer)."""
    return _hash(json.dumps(case, sort_keys=True, default=str).encode())


def inputs_hash() -> str:
    """Changes when anything the agent reads changes: its code, its prompt, and your store's files."""
    return version()


def load_cases() -> list[dict]:
    """Your store's cases. For Copper Pot, the bosses too: beating them is the launch bar."""
    from evals.run_evals import case_files, load_cases as load
    return load(case_files() + ([] if STORE.name else [BOSSES]))


def _counts(result: dict) -> bool:
    """Is this run evidence about the agent as configured, rather than an experiment with the switches?"""
    switches = dict(result.get("switches", {}))
    model = switches.pop("model", "") or result.get("model", "")
    defaults = Switches().to_dict()
    defaults.pop("model")
    switches = {**defaults, **switches}  # a result saved before a switch existed had it at its default
    return ("inputs" in result and result.get("store", "") == STORE.name and result.get("repeat", 1) >= K
            and result.get("judge", True) and switches == defaults and model == LLM.model)


@dataclass
class Row:
    id: str
    status: str          # PASS, FLAKY, FAIL, STALE or NOT RUN
    passed: int = 0
    runs: int = 0
    when: str = ""       # the results file's time stamp
    why: str = ""        # for STALE: what changed


def report() -> dict:
    """{"rows": [Row], "passing": n, "total": n, ...}. passing counts fresh PASS rows only."""
    cases = load_cases()
    now_inputs = inputs_hash()
    latest: dict[str, tuple[str, dict, list[dict]]] = {}  # case id -> (file stamp, results file, its runs)
    for path in sorted(hosted.own(RESULTS_DIR).glob("*.json")) if hosted.own(RESULTS_DIR).exists() else []:
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not _counts(result):
            continue
        by_case: dict[str, list[dict]] = {}
        for r in result.get("results", []):
            by_case.setdefault(r["id"], []).append(r)
        for cid, runs in by_case.items():
            latest[cid] = (path.stem, result, runs)  # files sort oldest first, so the last one wins
    rows, used = [], []
    for case in cases:
        cid = case["id"]
        if cid not in latest:
            rows.append(Row(cid, "NOT RUN"))
            continue
        stamp, result, runs = latest[cid]
        used.append((result, runs))
        passed = sum(r["passed"] for r in runs)
        when = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}"
        why = ""
        if result.get("case_hashes", {}).get(cid) != case_hash(case):
            why = "the case changed"
        elif result.get("inputs") != now_inputs:
            why = "the agent or your store's files changed"
        status = "STALE" if why else ("PASS" if passed == len(runs) else "FLAKY" if passed else "FAIL")
        rows.append(Row(cid, status, passed, len(runs), when, why))
    passing = sum(r.status == "PASS" for r in rows)
    all_runs = [r for _, runs in used for r in runs]
    return {"rows": rows, "passing": passing, "total": len(rows),
            "fresh": all(r.status not in ("STALE", "NOT RUN") for r in rows),
            "cache_off": all(result.get("no_cache") for result, _ in used),  # else repeats may be copies
            "tokens_per_run": sum(r.get("tokens", 0) for r in all_runs) // max(len(all_runs), 1)}


def score_line(rep: dict | None = None) -> str:
    rep = rep or report()
    return f"passes {rep['passing']}/{rep['total']}, every time out of {K}"


def rerun_commands(redo: list[str], every: list[str]) -> list[str]:
    """The run_evals commands that rerun these cases. The bosses live in their own file."""
    from evals.run_evals import load_cases as load
    bosses = {c["id"] for c in load([BOSSES])} if not STORE.name else set()
    out = []
    for ids, all_ids, extra in (([i for i in redo if i not in bosses], [i for i in every if i not in bosses], ""),
                                ([i for i in redo if i in bosses], [i for i in every if i in bosses], " --cases evals/bosses.yaml")):
        if not ids:
            continue
        only = "" if len(ids) == len(all_ids) else " " + " ".join(f"--only {i}" for i in ids)
        out.append(f"  uv run python evals/run_evals.py{extra} --repeat {K}{only}")
    return ["Run them:"] + out


def sources() -> str:
    """Where the Y in X/Y comes from: each case file and how many cases it adds."""
    from evals.run_evals import case_files, load_cases as load
    files = case_files() + ([] if STORE.name else [BOSSES])
    parts = []
    for f in files:
        n = len(load([f])) if Path(f).exists() else 0
        if n:
            parts.append(f"{n} in {Path(f).resolve().relative_to(ROOT) if Path(f).resolve().is_relative_to(ROOT) else f}")
    return ", ".join(parts)


def main() -> int:
    rep = report()
    name = STORE.name or "Copper Pot"
    print(f"Eval report for {name}, on {LLM.model or 'the .env model'}: {score_line(rep)}")
    print(f"The {rep['total']} cases: {sources()}.\n")
    for r in rep["rows"]:
        runs = f"{r.passed}/{r.runs}" if r.runs else ""
        print(f"  {r.status:8} {r.id:36} {runs:5} {r.when}{f'  ({r.why})' if r.why else ''}")
    redo = [r.id for r in rep["rows"] if r.status != "PASS"]
    print()
    if not redo:
        print(f"Every case passed {K} times out of {K} on the agent you have now.")
        return 0
    for line in rerun_commands(redo, [r.id for r in rep["rows"]]):
        print(line)
    mins = max(1, round(rep["total"] / 4))  # measured: about 15 s a case for 3 runs, 3 workers
    print(f"Running all {rep['total']} cases takes about {mins} minutes (about {mins * 3} with --workers 1).")
    print("FAIL and FLAKY: open the trace on the Traces page and fix the cause (MAKE_IT_YOURS.md has a table). "
          "STALE and NOT RUN: just run them.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
