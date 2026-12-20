"""The Run buttons and the article editor on the Advanced lessons (workshop/runs.py). No model calls: run_case is stubbed.

The course is hosted and for people who don't code, so the lessons that said "run this in the terminal" or "edit this
file" do it on the page. These tests hold what that must keep: a run is a preset, never a command; one runs at a time;
its file lands where the lesson's check reads it; the prompt line is a switch, so agent/prompt.md never changes; and
your copy of an article is read in place of the shipped one, never written over it.
"""
import json
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent import knowledge
from agent.config import LLM
from evals import run_evals
from workshop import progress, runs

ARTICLE = "damaged-or-missing-items"


@pytest.fixture
def site(tmp_path, monkeypatch):
    import server
    monkeypatch.setattr(run_evals, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(progress, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(LLM, "model", "test-model")
    monkeypatch.setattr(LLM, "base_url", "http://model.test")
    monkeypatch.setattr(LLM, "other_models", "other-model")
    seen = []

    def fake_case(case, switches, use_judge, run_no):
        seen.append((case["id"], switches.to_dict(), use_judge))
        return {"id": case["id"], "run": run_no, "passed": switches.prompt == "", "failures": [] if switches.prompt == "" else ["started a return"],
                "answer": "", "tools_called": [], "outcome": "answered", "trace_id": "tr", "tokens": 10}
    monkeypatch.setattr(run_evals, "run_case", fake_case)
    runs._jobs.clear()
    runs._running.clear()
    client = TestClient(server.app)
    client.seen = seen
    return client


def wait(client, job_id):
    for _ in range(200):
        job = client.get(f"/api/learn/evals/{job_id}").json()
        if job["state"] != "running":
            return job
        time.sleep(0.02)
    raise AssertionError("the run never finished")


def test_each_preset_is_the_lesson_s_command():
    g = runs.plan("guardrails")
    assert g["switches"].guardrails is False and g["repeat"] == 1 and not g["judge"]
    # only the cases a rule in code protects, once each: 8 chats, not every case's 26 (or 16, at 2 each)
    assert g["cases"] and all("guardrail" in c["tags"] for c in g["cases"]) and g["chats"] == len(g["cases"])
    assert f"The {len(g['cases'])} cases a rule protects" in g["label"]
    r = runs.plan("returns", "out")
    # only the case the line protects, 3 times: 3 chats a side, not the 10 two cases at 5 each cost
    assert [c["id"] for c in r["cases"]] == [runs.BREAK_CASE] and r["repeat"] == 3 and r["chats"] == 3
    assert "start_return" in r["cases"][0]["expect"]["tools_not_called"]
    assert "The return case where she must wait for a yes, 3 times" in r["label"]
    assert progress.PROMPT_LINE not in r["switches"].prompt and r["switches"].prompt.strip()
    assert runs.plan("returns", "in")["switches"].prompt == ""  # In is agent/prompt.md as it is
    both = runs.plan("returns", "both")  # the lesson's one press: out, then in, so the two sides show together
    assert [side for side, _ in both["parts"]] == ["out", "in"] and both["chats"] == 6
    assert progress.PROMPT_LINE not in both["parts"][0][1].prompt and both["parts"][1][1].prompt == ""
    b = runs.plan("bosses")
    assert [c["id"] for c in b["cases"]] == progress.boss_ids() and b["repeat"] == 3
    for bad in (("rm -rf",), ("returns", "maybe")):
        with pytest.raises(ValueError):
            runs.plan(*bad)


def test_the_line_out_leaves_the_prompt_file_alone():
    before = progress.PROMPT_FILE.read_text(encoding="utf-8")
    out = runs.plan("returns", "out")["switches"].prompt
    assert progress.PROMPT_FILE.read_text(encoding="utf-8") == before
    assert len(out.splitlines()) == len(before.splitlines()) - 1


def test_no_press_runs_more_than_max_chats(monkeypatch):
    """COURSE_SOP: one press is seconds, not minutes. A preset that grows past MAX_CHATS chats fails here, not on a bill."""
    monkeypatch.setattr(LLM, "other_models", f"{LLM.model},claude-haiku-5-5")
    sizes = {name: runs.plan(name, "both" if name == "returns" else "in")["chats"] for name in ("guardrails", "returns", "model", "bosses")}
    assert all(0 < k <= runs.MAX_CHATS for k in sizes.values()), sizes
    assert runs.MAX_MINE * 3 <= runs.MAX_CHATS  # your own cases run 3 times each


def test_pick_a_model_runs_the_cases_the_models_differed_on(monkeypatch):
    monkeypatch.setattr(LLM, "other_models", f"{LLM.model},claude-haiku-5-5")
    m = runs.plan("model")
    assert sorted(c["id"] for c in m["cases"]) == sorted(runs.MODEL_CASES)  # every id is a real case
    assert m["repeat"] == 1 and m["chats"] == len(runs.MODEL_CASES) == 6
    assert m["label"].startswith("6 cases on claude-haiku-5-5")


def test_mine_runs_your_newest_cases(monkeypatch, tmp_path):
    from evals import review
    monkeypatch.setattr(review, "MY_CASES", tmp_path / "mine.yaml")
    review.MY_CASES.write_text("".join(f'- id: my-{i}\n  customer: cust_jordan\n  turns: ["Hi {i}"]\n' for i in range(5)), encoding="utf-8")
    assert [c["id"] for c in runs.plan("mine")["cases"]] == ["my-2", "my-3", "my-4"]


def test_model_and_mine_say_why_they_cant_run(monkeypatch, tmp_path):
    monkeypatch.setattr(LLM, "other_models", "")
    with pytest.raises(ValueError, match="only one model"):
        runs.plan("model")
    monkeypatch.setattr(LLM, "other_models", f"{LLM.model},claude-haiku-5-5")
    assert runs.plan("model")["switches"].model == "claude-haiku-5-5"  # never "compare" a model with itself
    from evals import review
    monkeypatch.setattr(review, "MY_CASES", tmp_path / "none.yaml")
    with pytest.raises(ValueError, match="Turn into an eval case"):
        runs.plan("mine")
    review.MY_CASES.write_text('- id: my-canada\n  customer: cust_jordan\n  turns: ["Do you ship to Canada?"]\n', encoding="utf-8")
    assert [c["id"] for c in runs.plan("mine")["cases"]] == ["my-canada"]


def test_a_run_saves_a_file_with_the_prompt_it_used(site):
    job = site.post("/api/learn/evals", json={"preset": "returns", "line": "out"})
    assert job.status_code == 202, job.text
    first = wait(site, job.json()["id"])
    assert first["state"] == "done" and first["passed"] == 0 and first["total"] == first["chats"]
    assert first["cases"][0]["mark"] == "FAIL" and first["cases"][0]["why"] == "started a return"
    assert "file" in first and first["when"].startswith("the run on ")
    saved = json.loads((run_evals.RESULTS_DIR / first["file"]).read_text(encoding="utf-8"))
    assert saved["source"] == "site" and saved["preset"] == "returns" and saved["line"] == "out"
    assert progress.PROMPT_LINE not in saved["switches"]["prompt"]
    second = wait(site, site.post("/api/learn/evals", json={"preset": "returns", "line": "in"}).json()["id"])
    assert second["passed"] == second["total"]
    assert site.get("/api/learn/evals").json()["last"]["returns-in"]["state"] == "done"


def test_break_it_runs_both_sides_in_one_press(site):
    """Break it on purpose: one Run shows the line taken out beside the line in, and saves a file a side, as two terminal
    runs would, so each file says which prompt it used."""
    job = wait(site, site.post("/api/learn/evals", json={"preset": "returns", "line": "both"}).json()["id"])
    assert job["state"] == "done" and job["chats"] == job["total"] == 6
    assert job["sides"]["out"]["passed"] == 0 and job["sides"]["in"]["passed"] == job["sides"]["in"]["total"] == 3
    assert job["sides"]["out"]["cases"][0]["why"] == "started a return"
    files = sorted(run_evals.RESULTS_DIR.glob("*.json"))
    lines = [json.loads(f.read_text(encoding="utf-8"))["line"] for f in files]
    assert sorted(lines) == ["in", "out"]
    out = next(json.loads(f.read_text(encoding="utf-8")) for f in files if json.loads(f.read_text(encoding="utf-8"))["line"] == "out")
    assert progress.PROMPT_LINE not in out["switches"]["prompt"]
    st = site.get("/api/learn/evals").json()
    assert st["last"]["returns-both"]["sides"]["in"]["passed"] == 3
    assert st["presets"]["returns"]["chats"] == 6 and "a side" in st["presets"]["returns"]["label"]  # the Run label says what the press runs


def test_one_run_at_a_time(site, monkeypatch):
    # the stand-in run holds until the test lets it go: a 0.3 s sleep finished before the checks on a loaded machine
    # (the pre-push hook, every core busy), so "running" was already None (2026-12-20)
    gate = threading.Event()
    monkeypatch.setattr(run_evals, "run", lambda *a, **k: (gate.wait(10), [])[1])
    first = site.post("/api/learn/evals", json={"preset": "bosses"})
    assert first.status_code == 202
    busy = site.post("/api/learn/evals", json={"preset": "guardrails"})
    assert busy.status_code == 409 and "Another run" in busy.json()["detail"]
    assert site.get("/api/learn/evals").json()["running"]["id"] == first.json()["id"]
    gate.set()
    wait(site, first.json()["id"])
    assert site.post("/api/learn/evals", json={"preset": "bosses"}).status_code == 202


def test_a_failed_run_says_why_and_frees_the_button(site, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("the API said no")
    monkeypatch.setattr(run_evals, "run", boom)
    job = wait(site, site.post("/api/learn/evals", json={"preset": "bosses"}).json()["id"])
    assert job["state"] == "failed" and "API said no" in job["error"]
    assert site.get("/api/learn/evals").json()["running"] is None


def test_no_model_no_run(site, monkeypatch):
    monkeypatch.setattr(LLM, "model", "")
    assert site.post("/api/learn/evals", json={"preset": "bosses"}).status_code == 400
    assert site.post("/api/learn/evals", json={"preset": "nope"}).status_code == 400
    assert site.get("/api/learn/evals/not-a-job").status_code == 404


def test_your_copy_of_an_article_is_what_search_reads(site):
    shipped_file = Path(knowledge.ARTICLES_DIR) / f"{ARTICLE}.md"
    shipped = shipped_file.read_text(encoding="utf-8")
    got = site.get(f"/api/learn/article/{ARTICLE}").json()
    assert got["text"] == shipped and not got["mine"]
    # A solution patch run (tests/test_solutions.py) may ship the section already, so compare with how it started.
    had = progress.mission_2().done
    mine = shipped.rstrip() + ("\n\n## What if I received the wrong item?\nIf we sent you the wrong item, tell us within 7 days "
                                "of delivery with your order number and a photo. We send the right item and a prepaid label.\n")
    saved = site.post(f"/api/learn/article/{ARTICLE}", json={"text": mine})
    assert saved.status_code == 200 and saved.json()["mine"]
    top = knowledge.search("you sent me the wrong item")[0]
    assert top["article"] == ARTICLE and "wrong" in top["section"].lower()
    assert progress.mission_2().done
    assert shipped_file.read_text(encoding="utf-8") == shipped  # the shipped article is never written over
    put_back = site.delete(f"/api/learn/article/{ARTICLE}").json()
    assert put_back["text"] == shipped and not put_back["mine"]
    assert progress.mission_2().done == had


def test_the_editor_only_opens_articles_that_ship(site):
    for slug in ("../../.env", "..%2F..%2F.env", "not-an-article", "UPPER"):
        assert site.get(f"/api/learn/article/{slug}").status_code == 404, slug
        assert site.post(f"/api/learn/article/{slug}", json={"text": "---\ntitle: x\n---\nhi"}).status_code == 404, slug
    assert not any(Path(knowledge.MINE_DIR).glob("*")) if Path(knowledge.MINE_DIR).exists() else True


def test_the_editor_keeps_the_title_and_a_size_cap(site):
    assert site.post(f"/api/learn/article/{ARTICLE}", json={"text": "no front matter"}).status_code == 400
    assert site.post(f"/api/learn/article/{ARTICLE}", json={"text": "x" * (runs.MAX_ARTICLE + 1)}).status_code == 422


def test_your_copy_changes_the_agent_s_version():
    from agent import version
    before = version.version()
    Path(knowledge.MINE_DIR).mkdir(parents=True, exist_ok=True)
    (Path(knowledge.MINE_DIR) / f"{ARTICLE}.md").write_text("---\ntitle: Mine\n---\nHello\n", encoding="utf-8")
    assert version.version() != before


def test_data_mine_is_never_committed():
    assert "data/mine/" in (Path(__file__).resolve().parent.parent / ".gitignore").read_text(encoding="utf-8")


def _mission_labs():
    """Each lesson task (a Try it with work: { day: N }, not a challenge) in Penny's code and Tests and CI."""
    root = Path(__file__).resolve().parent.parent / "web" / "learn"
    import re
    for unit in ("fix", "prove"):
        src = (root / f"{unit}.html").read_text(encoding="utf-8")
        for m in re.finditer(r"work: \{ day: (\d) \}", src):  # the whole lab: { ... }, which may span lines
            yield unit, int(m.group(1)), src[src.rindex("lab: {", 0, m.start()): m.end()]


def test_the_lesson_tasks_happen_on_the_page():
    labs = {day: (unit, line) for unit, day, line in _mission_labs()}
    assert sorted(labs) == [2, 4, 8, 9]  # Sharp eye and Fixer moved to the Pilot units (Units 9 and 10)
    for day, (unit, line) in labs.items():
        assert 'kind: "on the site"' in line, (unit, day)
        assert "uv run" not in line and "terminal" not in line, (unit, day)  # the commands live in the builders fold
        assert ("live: true" in line) == (day != 2), (unit, day)  # every Run calls the model; the article box doesn't
        assert 'html: `<div id="' in line, (unit, day)


def test_the_lesson_page_loads_the_run_buttons(site):
    page = site.get("/learn/prove").text
    assert "learn/runs.js" in page and page.index("learn/lesson.js") < page.index("learn/runs.js")


def test_check_again_is_the_lesson_s_button():
    """The lesson's click handler leaves a Try it's own buttons to its widget (.ls-step), but Your work sits in the Try
    it too: its Check again, which a Save or a Run clicks, must still reach checkWork (it did nothing for a while)."""
    js = (Path(__file__).resolve().parent.parent / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    guard = next(line for line in js.splitlines() if 'b.closest(".ls-step")' in line and "return" in line)
    assert '!b.closest(".du-work")' in guard
    assert 'class="du-work"' in js and "data-recheck" in js and "checkWork(b)" in js
