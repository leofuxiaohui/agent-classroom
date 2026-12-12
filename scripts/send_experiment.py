"""Put two benchmark runs in Phoenix as one dataset and two experiments, to compare there (Unit 23, Lesson 5).

    uv run python scripts/send_experiment.py                      # Skills off vs on, the runs Lesson 5 shows
    uv run python scripts/send_experiment.py RUN_A RUN_B          # any two folders in benchmarks/runs/

The dataset is the eval cases (evals/cases.yaml); each experiment is one run: Penny's answer to each case, 3 times, with
the code checks' pass or fail as its score. It reads the committed answers, so no model is called. Phoenix's REST API does
the rest (PHOENIX_URL, default http://localhost:6006). Running it twice adds two more experiments to the same dataset.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workshop.observe_lab import RUNS, phoenix_url  # noqa: E402

DATASET = "penny-eval-cases"


def _dataset(c: httpx.Client, cases: dict) -> str:
    """The dataset's id: made the first time, found by name after that."""
    for d in c.get("/v1/datasets", params={"name": DATASET}).json().get("data", []):
        if d["name"] == DATASET:
            return d["id"]
    ids = list(cases)
    r = c.post("/v1/datasets/upload", params={"sync": True}, json={
        "action": "create", "name": DATASET, "description": "Penny's eval cases (evals/cases.yaml)",
        "inputs": [{"case": i, "customer": cases[i].get("customer", ""), "turns": cases[i].get("turns", [])} for i in ids],
        "outputs": [{"expect": cases[i].get("expect", {})} for i in ids],
        "metadata": [{"tags": cases[i].get("tags", [])} for i in ids]})
    r.raise_for_status()
    return r.json()["data"]["dataset_id"]


def main() -> int:
    folders = sys.argv[1:3] if len(sys.argv) >= 3 else [RUNS["off"], RUNS["on"]]
    cases = {c["id"]: c for c in yaml.safe_load((ROOT / "evals" / "cases.yaml").read_text(encoding="utf-8"))}
    with httpx.Client(base_url=phoenix_url(), timeout=30) as c:
        try:
            c.get("/arize_phoenix_version").raise_for_status()
        except httpx.HTTPError:
            print(f"Phoenix isn't answering at {phoenix_url()}. Start it first: uvx --from arize-phoenix phoenix serve")
            return 1
        ds = _dataset(c, cases)
        examples = {e["input"]["case"]: e["id"] for e in c.get(f"/v1/datasets/{ds}/examples").json()["data"]["examples"]}
        for folder in folders:
            d = json.loads((ROOT / "benchmarks" / "runs" / folder / "answers.json").read_text(encoding="utf-8"))
            ex = c.post(f"/v1/datasets/{ds}/experiments", json={
                "name": folder, "repetitions": d.get("repeat", 3),
                "metadata": {"models": d.get("models"), "sets": d.get("sets"), "folder": f"benchmarks/runs/{folder}"}})
            ex.raise_for_status()
            exp = ex.json()["data"]["id"]
            sent = 0
            for a in d["answers"]:
                if a["case"] not in examples:
                    continue
                end = datetime.now(timezone.utc)
                start = (end - timedelta(seconds=a.get("model_seconds") or 0)).isoformat()
                run = c.post(f"/v1/experiments/{exp}/runs", json={
                    "dataset_example_id": examples[a["case"]], "repetition_number": int(a["run"]),
                    "output": {"answer": a["answer"], "tools_called": a["tools_called"], "outcome": a["outcome"], "tokens": a["tokens"]},
                    "start_time": start, "end_time": end.isoformat(), "error": "; ".join(a.get("errors") or []) or None})
                run.raise_for_status()
                c.post("/v1/experiment_evaluations", json={
                    "experiment_run_id": run.json()["data"]["id"], "name": "code checks", "annotator_kind": "CODE",
                    "start_time": end.isoformat(), "end_time": end.isoformat(),
                    "result": {"label": "pass" if a["passed"] else "fail", "score": 1.0 if a["passed"] else 0.0,
                               "explanation": "; ".join(a.get("failures") or []) or None}}).raise_for_status()
                sent += 1
            print(f"{folder}: {sent} runs, {sum(a['passed'] for a in d['answers'])} passed")
        print(f"Open {phoenix_url()}/datasets, then {DATASET}, and compare the two experiments.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
