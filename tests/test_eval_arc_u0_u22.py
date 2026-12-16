"""The eval arc's first and last pieces (COURSE_SOP lessons log, 2026-12-10): Unit 0 sets a goal to climb to, and Unit 22
tests a skill at three levels. The page numbers come from the unit's own data and the real reply, never a made-up one.
Run: uv run pytest -q tests/test_eval_arc_u0_u22.py
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parents[1] / "web" / "learn"
PLAN = (LEARN / "plan.html").read_text(encoding="utf-8")
SKILLS = (LEARN / "skills.html").read_text(encoding="utf-8")


def step(src, lid, nxt=None):
    part = src.split(f'{{ id: "{lid}", short:', 1)[1]
    return part.split(f'{{ id: "{nxt}", short:', 1)[0] if nxt else part.split("\n    quiz: [")[0]


def test_unit_0_goal_starts_from_the_pilot_weeks_own_number():
    num = PLAN[PLAN.index("const GOALS"):PLAN.index("Lesson.start(")]
    assert 'NUMBERS.find((x) => x.k === "fixed").n' in num, "today's number is read from NUMBERS, not typed twice"
    assert "GOALS = [65, 75, 95]" in num and "goal = 0" in num, "three goals, none picked on open"
    assert 'link(15, "Unit 15, lesson 1", "resolved")' in num and "toward the goal" in num
    assert re.search(r"tried\(\"number\", \{ seen: \[\.\.\.seen\], pick, goal \}\)", num)
    value = (LEARN / "value.html").read_text(encoding="utf-8")
    assert '{ id: "resolved"' in value and value.index('{ id: "resolved"') < value.index('{ id: "csat"'), "lesson 1 of Unit 15"


def test_unit_0_lesson_asks_for_the_goal_and_keeps_its_rules():
    s = step(PLAN, "number")
    assert "and where should it get to?" in s and "set a goal" in s
    idea = re.search(r'idea: "([^"]+)"', s).group(1)
    assert "today's number" in idea and "goal" in idea and "before she starts" in idea
    assert len(re.findall(r"<li>", re.search(r"note: `(.*?)`,", s, re.S).group(1))) <= 3


def test_unit_22_reads_three_levels_from_the_real_reply_and_says_what_it_cannot_check():
    lv = SKILLS[SKILLS.index("const LV = ["):SKILLS.index("function pick(el)")]
    for want in ("r.picked", "r.asked.find", "start_return", "Not yet", "n/a", "Skipped"):
        assert want in lv, want
    assert lv.count("skill:") == 4 and "stops before it" in lv and "stops short of" in lv
    assert "levels(+b.dataset.q, r)" in SKILLS, "the table is drawn from the reply each send returned"
    assert "a wrong pick makes the rest meaningless" in lv


def test_unit_22_pick_lesson_words():
    s = step(SKILLS, "pick", "enforce")
    assert "does a skill fit, which, and did she fill in the tool's inputs right?" in s
    assert "Test a skill at three levels" in s
    assert "The whole chat" in SKILLS and "Which level fails?" in SKILLS
