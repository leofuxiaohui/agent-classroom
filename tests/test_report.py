"""The eval report: "passes X/Y, every time out of 3", counted only from runs of the agent you have now. No model calls."""
import json

import pytest

from agent.config import LLM, Switches
from evals import report

CASES = [{"id": "a", "turns": ["hi"]}, {"id": "b", "turns": ["hello"]}, {"id": "c", "turns": ["hey"]}]


@pytest.fixture
def results(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(report, "load_cases", lambda: [dict(c) for c in CASES])
    monkeypatch.setattr(report, "inputs_hash", lambda: "now")

    def save(stamp: str, runs: dict[str, list[bool]], **over):
        data = {"switches": Switches().to_dict(), "model": LLM.model, "repeat": 3, "store": "", "judge": True,
                "inputs": "now", "case_hashes": {c["id"]: report.case_hash(c) for c in CASES},
                "results": [{"id": cid, "run": i + 1, "passed": ok} for cid, oks in runs.items() for i, ok in enumerate(oks)]}
        data.update(over)
        (tmp_path / f"{stamp}.json").write_text(json.dumps(data), encoding="utf-8")
    return save


def statuses() -> dict[str, str]:
    return {r.id: r.status for r in report.report()["rows"]}


def test_counts_cases_that_pass_every_time(results):
    results("20261101-090000", {"a": [True] * 3, "b": [True, False, True]})
    assert statuses() == {"a": "PASS", "b": "FLAKY", "c": "NOT RUN"}
    assert report.score_line() == "passes 1/3, every time out of 3"


def test_the_latest_run_of_a_case_wins(results):
    results("20261101-090000", {"a": [False] * 3, "b": [True] * 3})
    results("20261102-090000", {"a": [True] * 3})  # a rerun of one case
    assert statuses() == {"a": "PASS", "b": "PASS", "c": "NOT RUN"}


def test_a_change_makes_old_runs_stale(results, monkeypatch):
    results("20261101-090000", {"a": [True] * 3, "b": [True] * 3}, case_hashes={"a": report.case_hash(CASES[0]), "b": "old"})
    assert statuses()["b"] == "STALE"
    monkeypatch.setattr(report, "inputs_hash", lambda: "edited")  # you changed an article, the prompt or the code
    rep = report.report()
    assert {r.status for r in rep["rows"] if r.id != "c"} == {"STALE"} and rep["passing"] == 0
    assert "changed" in rep["rows"][0].why


@pytest.mark.parametrize("over", [
    {"repeat": 1},                                                 # not every time out of 3
    {"judge": False},                                              # the judge didn't grade it
    {"switches": {**Switches().to_dict(), "guardrails": False}},   # an experiment with the switches
    {"model": "some-other-model"},                                 # not the model in .env
    {"store": "stores/my-bakery"},                                 # another store
])
def test_experiments_dont_count(results, over):
    results("20261101-090000", {"a": [True] * 3}, **over)
    assert statuses()["a"] == "NOT RUN"


def test_case_hash_sees_any_change():
    assert report.case_hash({"id": "a", "turns": ["hi"]}) != report.case_hash({"id": "a", "turns": ["hi!"]})
    assert report.case_hash({"id": "a", "x": 1, "y": 2}) == report.case_hash({"y": 2, "id": "a", "x": 1})


def test_learn_and_check_show_the_score(results):
    from fastapi.testclient import TestClient
    import server
    results("20261101-090000", {"a": [True] * 3, "b": [True] * 3, "c": [True] * 3})
    page = TestClient(server.app).get("/units").text
    assert 'id="eval-score"' in page and "3 of 3 pass, every time out of 3" in page and "old or missing" not in page
    assert page.index('id="badges-h"') < page.index('id="eval-score"') < page.index('id="bosses-h"')  # with the badges and bosses, under You


def test_a_run_saved_before_a_switch_existed_still_counts(results):
    old = {k: v for k, v in Switches().to_dict().items() if k != "prompt"}  # saved before the Prompt page's switch
    results("20261101-090000", {"a": [True] * 3}, switches=old)
    assert statuses()["a"] == "PASS"
    results("20261102-090000", {"b": [True] * 3}, switches={**Switches().to_dict(), "prompt": "Be brief."})
    assert statuses()["b"] == "NOT RUN"  # a playground prompt is an experiment
