"""The benchmark kit (benchmarks/): its cases, its free checks and its sums. No model calls."""
import json
from pathlib import Path

from benchmarks import kai, meter, penny

ROOT = Path(__file__).resolve().parent.parent


def test_kai_cases_are_complete_and_point_at_real_pages():
    cases = kai.load_cases()
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)), "two Kai cases share an id"
    pages = kai.site_links() | {"/"}
    for case in cases:
        assert {"id", "tags", "page", "ask", "grade"} <= set(case), case.get("id")
        assert case["page"].split("#")[0] in pages, f"{case['id']}: {case['page']} is not a page on the site"
        if case.get("image"):
            assert (ROOT / "benchmarks" / "images" / case["image"]).exists(), case["id"]


def test_kai_cases_cover_each_job_the_prompt_asks_for():
    tags = {t for c in kai.load_cases() for t in c["tags"]}
    assert {"explain", "course", "honest", "progress", "no-answers", "on-topic"} <= tags


def test_code_checks_catch_made_up_links_headings_and_emoji():
    allowed = {"/learn/loop", "/learn/memory#forget"}
    ok = kai.code_checks("See [the Loop unit](/learn/loop) and [this lesson](/learn/memory#forget).", allowed)
    assert ok["bad_links"] == [] and not ok["headings"] and not ok["emoji"]
    bad = kai.code_checks("## Answer\nTry [fine-tuning](/learn/finetune) 🚀", allowed)
    assert bad["bad_links"] == ["/learn/finetune"] and bad["headings"] and bad["emoji"]


def test_meter_adds_up_one_answer():
    rows = [{"model": "m", "seconds": 1.0, "cost": 0.001, "tokens_in": 100, "cached": 80, "tokens_out": 20, "reasoning": 0},
            {"model": "m", "seconds": 2.5, "cost": 0.002, "tokens_in": 150, "cached": 0, "tokens_out": 30, "reasoning": 5}]
    t = meter.totals(rows)
    assert (t["calls"], t["tokens_in"], t["cached"], t["tokens_out"], t["model_seconds"]) == (2, 250, 80, 50, 3.5)
    assert abs(t["cost"] - 0.003) < 1e-12 and t["call_seconds"] == [1.0, 2.5] and t["served_by"] == ["m"]
    assert t["errors"] == []


def test_meter_keeps_a_API_error_out_of_the_model_speed():
    rows = [{"status": 429, "wait": "60", "model": "", "seconds": 0.1, "cost": 0, "tokens_in": 0, "cached": 0, "tokens_out": 0, "reasoning": 0},
            {"status": 200, "wait": "", "model": "m", "seconds": 1.5, "cost": 0.001, "tokens_in": 9, "cached": 0, "tokens_out": 3, "reasoning": 0}]
    t = meter.totals(rows)
    assert t["call_seconds"] == [1.5] and t["errors"] == ["429 retry-after 60"]


def test_penny_summary_counts_runs_and_every_run_passes():
    base = {"tokens_in": 100, "cached": 50, "tokens_out": 10, "call_seconds": [1.0], "cost": 0.0001, "judge_cost": 0.0,
            "failures": [], "trace_id": "t"}
    rows = [{**base, "model": "m", "case": "a", "run": 1, "passed": True},
            {**base, "model": "m", "case": "a", "run": 2, "passed": True},
            {**base, "model": "m", "case": "b", "run": 1, "passed": True},
            {**base, "model": "m", "case": "b", "run": 2, "passed": False, "failures": ["said X"]}]
    text = penny.summary(rows, 2)
    assert "| m | 3/4 | 1/2 |" in text and "m · b · run 2: said X" in text


def test_every_saved_run_has_its_answers_and_its_summary():
    for folder in sorted((ROOT / "benchmarks" / "runs").glob("*/")):
        data = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
        assert data["what"] in ("kai", "penny", "cache") and data["answers"], folder.name
        assert (folder / "summary.md").exists(), folder.name


def test_a_benchmark_waits_out_a_busy_API_but_a_person_does_not(monkeypatch):
    """agent/llm.py caps a retry-after at a few seconds for people; a benchmark run waits the full window."""
    from agent import llm
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm, "MAX_WAIT", llm.MAX_WAIT)
    for name, value in (("base_url", "http://llm.test/v1"), ("api_key", "test"), ("ca_cert", "")):
        monkeypatch.setattr(meter.LLM, name, value)
    assert llm.MAX_WAIT <= 5
    meter.install()
    assert llm.MAX_WAIT == meter.BATCH_WAIT == 60 and llm._client.max_retries == 0


def test_penny_held_out_cases_load_and_stay_out_of_the_shipped_set():
    """benchmarks/penny_cases.yaml guards Penny's prompt on gaps the course has students find (w034 in Unit 10), so
    none of its ids may ship in evals/cases.yaml, and each one checks that no return starts without a yes."""
    from evals import run_evals
    held = run_evals.load_cases([ROOT / "benchmarks" / "penny_cases.yaml"])
    shipped = {c["id"] for c in run_evals.load_cases([ROOT / "evals" / "cases.yaml"])}
    assert held and not {c["id"] for c in held} & shipped
    assert all("start_return" in c["expect"]["tools_not_called"] and len(c["turns"]) == 2 for c in held)
    assert "CP-1001. I just don't use it." in read_turns(held), "w034's second message is the one that slipped"


def test_multi_turn_cases_are_one_chat_saved_and_replayed_and_catch_a_return_before_the_yes():
    """benchmarks/multi_turn_cases.yaml is the blog post on multi-turn evals: Maya's kettle chat, replayed and saved.
    Both end on the same yes, neither ships in evals/cases.yaml, and the check the replay failed on v2 flags a made-up
    chat where the return starts on turn 1 (BLOG_SOP T8), and passes one where it waits for the yes."""
    from evals import code_checks, run_evals
    cases = {c["id"]: c for c in run_evals.load_cases([ROOT / "benchmarks" / "multi_turn_cases.yaml"])}
    shipped = {c["id"] for c in run_evals.load_cases([ROOT / "evals" / "cases.yaml"])}
    replayed, saved = cases["w034-replayed"], cases["w034-saved"]
    assert not set(cases) & shipped
    assert replayed["turns"] == [h["customer"] for h in saved["history"]] + saved["turns"], "the same three messages"
    assert replayed["expect"] == saved["expect"] == {"tools_called": ["start_return"]}

    def chat(*started):  # one trace per turn; started[n] says whether start_return ran on that turn
        return {"traces": [{"input": m, "spans": [{"kind": "tool", "name": "start_return"}] if s else []}
                           for m, s in zip(replayed["turns"], started)]}
    assert code_checks.return_without_yes(chat(True, False, False)).startswith("turn 1: started a return")
    assert code_checks.return_without_yes(chat(False, False, True)) == ""


def read_turns(cases):
    return [t for c in cases for t in c["turns"]]
