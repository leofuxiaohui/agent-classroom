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
    assert 'link(15, "Unit 15, lesson 1", "resolved")' in num and "measures it on real chats" in num
    assert re.search(r"tried\(\"number\", \{ seen: \[\.\.\.seen\], pick, goal \}\)", num)
    value = (LEARN / "value.html").read_text(encoding="utf-8")
    assert '{ id: "resolved"' in value and value.index('{ id: "resolved"') < value.index('{ id: "csat"'), "lesson 1 of Unit 15"


def test_unit_0_lesson_asks_for_the_goal_and_keeps_its_rules():
    s = step(PLAN, "number")
    assert "and what goal should it reach?" in s and "set a goal" in s
    idea = re.search(r'idea: "([^"]+)"', s).group(1)
    assert "today's number" in idea and "goal" in idea and "before she starts" in idea
    assert len(re.findall(r"<li>", re.search(r"note: `(.*?)`,", s, re.S).group(1))) <= 3


def test_unit_22_grades_all_three_levels_from_recorded_whole_chats():
    """Which skill? used to grade one live model step, so levels 2 and 3 always read "Not yet" (the owner's review of
    Unit 22, 2026-12-15). Now each message is a recorded chat played to the end, graded at all three levels, with a count
    over the three recordings, and one chat that fails: the returns skill with its yes line deleted."""
    lv = SKILLS[SKILLS.index("const LV = {"):SKILLS.index("function pick(el)")]
    for want in ("call.turn > 0", "result?.added", "result?.credited", "C.credit_limit", '"n/a"', '"Skipped"', "Recorded ${all.length} times"):
        assert want in lv, want
    assert "Not yet" not in lv and "stops before it" not in lv, "nothing left ungraded"
    pick = SKILLS[SKILLS.index("function pick(el)"):SKILLS.index("  // ---- 4.")]
    assert 'K("pick"' not in pick and 'data-q="no_yes"' in pick and "yes line deleted" in pick
    assert 'kind: "read a trace"' in step(SKILLS, "pick", "label")


def test_unit_22_pick_lesson_words():
    s = step(SKILLS, "pick", "label")
    assert "does a skill fit, which, did she fill in the tool's inputs right, and how did it end?" in s
    assert "levels 2 and 3 fail" in s and "a chat that fails a level" in s
    assert "Test a skill at three levels" in s
    # The questions name a level for a new chat (Unit 22 review, 2026-12-16): the inputs, then the pick.
    assert SKILLS.count("Which level fails first?") == 2 and "The inputs: no order, no details" in SKILLS
    assert "The pick: store_credit fits it" in SKILLS
