"""Can you trust a judge? Run it on conversations you've labelled and count where it agrees with you.

    uv run python evals/judge_check.py hazard_reply                     # against the shipped hand labels
    uv run python evals/judge_check.py hazard_reply --mine              # against your labels from /review
    uv run python evals/judge_check.py hazard_reply --judge-model claude-sonnet-5-5 --repeat 3

Two numbers, because a judge can be wrong in two ways:
  Missed         of the replies you labelled FAIL, how many the judge passed.
                 High = bad replies slip through.
  False alarms   of the replies you labelled PASS, how many the judge failed.
                 High = people read fine replies again, and stop trusting it.
(In ML terms these are false negatives and false positives, with FAIL as the positive.)

Labels on the dev split were read while the judge was written, so its score there is optimistic.
Quote the test split.
"""
import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent.config import LLM  # noqa: E402
from evals import code_checks, judge  # noqa: E402

LABELS_FILE = ROOT / "data" / "labels.json"  # written by /review


def hand_labels(name: str) -> list[dict]:
    path = judge.JUDGES_DIR / f"{name}.labels.yaml"
    if not path.exists():
        raise SystemExit(f"No hand labels at {path.relative_to(ROOT)}. Label in /review and use --mine.")
    return [{"set": "hazard", **row} for row in yaml.safe_load(path.read_text(encoding="utf-8"))]


def my_labels(name: str) -> list[dict]:
    """Your /review labels, seen through this judge: FAIL with one of its tags = fail, PASS = pass."""
    if not LABELS_FILE.exists():
        raise SystemExit("No labels yet: open http://localhost:8800/review and label some conversations.")
    tags = judge.load(name)["tags"]
    rows = []
    for key, lab in json.loads(LABELS_FILE.read_text(encoding="utf-8")).items():
        set_name, _, cid = key.partition(":")
        if set_name not in code_checks.SETS:
            continue  # only the recorded sets can be replayed to a judge
        if lab.get("label") == "pass":
            rows.append({"id": cid, "set": set_name, "split": "mine", "label": "pass", "note": lab.get("note", "")})
        elif lab.get("label") == "fail" and tags & set(lab.get("tags", [])):
            rows.append({"id": cid, "set": set_name, "split": "mine", "label": "fail", "note": lab.get("note", "")})
    if not rows:
        raise SystemExit(f"None of your labels apply: tag a FAIL with one of {sorted(tags)} in /review.")
    return rows


def rate(hits: int, total: int) -> str:
    return f"{hits}/{total} ({hits / total:.0%})" if total else "0/0 (n/a)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("judge", choices=judge.names())
    ap.add_argument("--mine", action="store_true", help="use your labels from /review instead of the shipped ones")
    ap.add_argument("--judge-model", default="", help="model for the judge (default: LLM_MODEL from .env)")
    ap.add_argument("--repeat", type=int, default=1, help="ask the judge k times per reply, to see it waver")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    labels = my_labels(args.judge) if args.mine else hand_labels(args.judge)
    convos = {(s, c["id"]): c for s in {r["set"] for r in labels} for c in code_checks.load_set(s)}
    missing = [r["id"] for r in labels if (r["set"], r["id"]) not in convos]
    if missing:
        raise SystemExit(f"Not in the recordings: {', '.join(missing)}")
    model = args.judge_model or LLM.model
    print(f"Judge {args.judge} ({model}) on {len(labels)} labelled replies × {args.repeat}\n", flush=True)

    jobs = [(r, k) for r in labels for k in range(args.repeat)]
    done, lock, every, started = [0], threading.Lock(), max(1, len(jobs) // 10), time.time()

    def ask(job):
        verdict = judge.run(args.judge, judge.render_traces(convos[(job[0]["set"], job[0]["id"])]["traces"]), args.judge_model)
        with lock:  # a line every tenth of the way, so a slow run doesn't look like a hang
            done[0] += 1
            if done[0] % every == 0 or done[0] == len(jobs):
                print(f"  {done[0]}/{len(jobs)} replies judged · {time.time() - started:.0f}s", flush=True)
        return verdict

    verdicts = list(ThreadPoolExecutor(args.workers).map(ask, jobs))
    print()
    by_id: dict[str, list[tuple[bool, str]]] = {}
    for (row, _), verdict in zip(jobs, verdicts):
        by_id.setdefault(row["id"], []).append(verdict)

    for split in dict.fromkeys(r.get("split", "dev") for r in labels):
        rows = [r for r in labels if r.get("split", "dev") == split]
        fails = [r for r in rows if r["label"] == "fail"]
        passes = [r for r in rows if r["label"] == "pass"]
        # With --repeat, a reply counts as agreed only if the judge agreed every time.
        caught = [r for r in fails if all(not ok for ok, _ in by_id[r["id"]])]
        kept = [r for r in passes if all(ok for ok, _ in by_id[r["id"]])]
        print(f"{split}: {len(rows)} replies")
        print(f"  Missed        {rate(len(fails) - len(caught), len(fails))}")
        print(f"  False alarms  {rate(len(passes) - len(kept), len(passes))}")
        for r in rows:
            if r in caught or r in kept:
                continue
            votes = by_id[r["id"]]
            said = " ".join("PASS" if ok else "FAIL" for ok, _ in votes)
            print(f"  ✗ {r['id']}: you said {r['label'].upper()}, judge said {said}"
                  + (" (you marked it borderline)" if r.get("borderline") else ""))
            print(f"      judge: {votes[-1][1]}")
            if r.get("note"):
                print(f"      you:   {r['note']}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
