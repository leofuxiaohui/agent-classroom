"""Units 0 and 10 open on the idea (UAT.md rows 886 and 887): What is an agent? and What is an eval?, each one picture on
a made-up case, before the real work. COURSE_SOP E25 and D2.
Run: uv run pytest -q tests/test_what_is_agent_eval.py
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLAN, TESTS = ((ROOT / "web" / "learn" / f"{u}.html").read_text(encoding="utf-8") for u in ("plan", "tests"))
AGENT = PLAN[PLAN.index('{ id: "what", short:'): PLAN.index('{ id: "job", short:')]
AGENT_JS = PLAN[PLAN.index("const LOOKS = ["): PLAN.index("  // ---- 2. the job")]
EVAL = TESTS[TESTS.index('{ id: "what", short:'): TESTS.index('{ id: "draft", short:')]
EVAL_JS = TESTS[TESTS.index("const ASKED = ["): TESTS.index("  Lesson.start({")]


def read(lesson: str) -> str:
    return re.sub(r"<[^>]+>", "", re.search(r"body: \(\) => `(.*?)`,", lesson, re.S).group(1))


def test_each_opens_its_unit_on_one_short_scene_and_a_question():
    for page, lesson in ((PLAN, AGENT), (TESTS, EVAL)):
        assert re.findall(r'\{ id: "(\w+)", short:', page)[0] == "what"
        assert len(read(lesson).split()) <= 24 and read(lesson).endswith("?"), "a high-level lesson's Read is two lines (the owner, 2026-12-22)"


def test_neither_names_penny_and_each_says_it_is_made_up():
    for text in (AGENT, AGENT_JS, EVAL, EVAL_JS):
        assert "Penny" not in text.split("so it isn't Penny's")[-1] and "esc(bot)" not in text
    assert "made-up chat" in AGENT and "made-up agent" in EVAL


def test_the_loop_is_drawn_only_after_you_have_gone_around_it():
    # Drawn from the start, it answered the question before a press (the mock's cold read), and a filled button marked the right one.
    assert '<div class="wa-loop" hidden>' in AGENT_JS and AGENT_JS.count('$(".wa-loop").hidden = false') == 1
    assert "ls-btn main" not in AGENT_JS, "both buttons look the same"
    assert "loop" not in re.search(r"do: \"(.*?)\", html", AGENT).group(1)


def test_the_evals_facts_are_the_stores():
    b = yaml.safe_load((ROOT / "business.yaml").read_text(encoding="utf-8"))
    assert "Express $14.95" in b["shipping"] and "Standard $6.95" in b["shipping"] and b["returns"]["window_days"] == 30
    assert "1-year limited warranty on small appliances" in b["warranty"]
    for fact in ('"1 year"', '"$14.95"', '"30 days"', '"Shipping is $6.95."'):
        assert fact in EVAL_JS, fact


def test_the_edit_is_on_the_page():
    assert "Tuesday's edit:" in EVAL_JS and "Keep shipping answers short." in EVAL_JS


def test_the_next_lesson_no_longer_defines_the_word():
    assert "An agent is a model that picks its next step" not in PLAN and "will be an agent like that one." in PLAN
    assert "</b>, a test Penny's replies must pass" not in TESTS and "<p>Now a real one. Review can turn" in TESTS


def test_every_link_to_these_units_has_its_lessons_number():
    ids = {0: re.findall(r'\{ id: "(\w+)", short:', PLAN), 10: re.findall(r'\{ id: "(\w+)", short:', TESTS)}
    seen = 0
    for f in (ROOT / "web" / "learn").glob("*.html"):
        for u, n, sid in re.findall(r'link\((0|10), "Unit \d+, lesson (\d+)", "(\w+)"\)', f.read_text(encoding="utf-8")):
            assert ids[int(u)].index(sid) + 1 == int(n), f"{f.name}: Unit {u}, lesson {n} is #{sid}"; seen += 1
    assert seen >= 8
