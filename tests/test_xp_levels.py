"""The levels (web/xp.js LEVELS) stay in step with the XP the course can pay (web/learn/lesson.js POINTS).

The top level used to open at 900 XP while the units pay about 4,600: a student hit "Top level!" after Unit 5, a
quarter of the way in, and every point after that went nowhere. So: the top level comes with the last units, finishing
Basic lands short of it, and a new unit that adds XP fails here until the levels are spread again.
"""
import re
from pathlib import Path

from workshop.coach import _lesson_blocks

ROOT = Path(__file__).resolve().parent.parent
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
ENGINE = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")


def levels() -> list[tuple[int, str]]:
    src = XP.split("const LEVELS = [", 1)[1].split("];", 1)[0]
    return [(int(at), name) for at, name in re.findall(r'\[(\d+), "(\w+)"\]', src)]


def points() -> dict[str, int]:
    src = ENGINE.split("const POINTS = {", 1)[1].split("}", 1)[0]
    return {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", src)}


def units() -> list[tuple[int, str]]:
    """(number, slug) in course order, from the engine's own list. Unit 7 (the Agent page) has no lesson file."""
    src = ENGINE.split("const LESSONS = {", 1)[1].split("};", 1)[0]
    found = sorted((int(n), slug) for n, slug in re.findall(r'(\d+): \["(\w+)"', src))
    return [(n, s) for n, s in found if (ROOT / "web" / "learn" / f"{s}.html").exists()]


def unit_xp(slug: str) -> int:
    """The most a unit pays: every quick check and final-check question right first time, every task done without
    "Show me", and the unit finished."""
    src = (ROOT / "web" / "learn" / f"{slug}.html").read_text(encoding="utf-8")
    blocks = [b for _, b in _lesson_blocks(src)]
    checks = sum(bool(re.search(r"^\s+check: \{", b, re.M)) for b in blocks)
    tasks = sum(bool(re.search(r"^\s+task: \{", b, re.M)) for b in blocks)
    quiz = len(re.findall(r"\{ q: ", src.split("\n    quiz:", 1)[1]))
    p = points()
    return checks * p["check"] + tasks * p["task"] + quiz * p["check"] + p["done"]


def test_ten_levels_going_up():
    lv = levels()
    assert len(lv) == 10 and lv[0] == (0, "Newcomer") and lv[-1][1] == "Architect", lv
    assert all(a < b for (a, _), (b, _) in zip(lv, lv[1:])), "each level needs more XP than the one before"
    assert len({n for _, n in lv}) == 10, "a different name at each level"


def test_the_unit_count_is_the_course():
    # A unit the parser misses would make every number below wrong: 24 lesson pages, each paying something.
    us = units()
    assert len(us) == 24 and 7 not in dict(us), us
    assert all(unit_xp(s) > 100 for _, s in us)


def test_the_top_level_comes_with_the_last_units():
    us = units()
    total = sum(unit_xp(s) for _, s in us)
    top = levels()[-1][0]
    # Reachable with some misses and a "Show me" or two, but not long before the end.
    assert 0.75 * total <= top <= 0.85 * total, f"top level at {top} XP of {total} the course can pay"
    # Even a perfect run reaches it only in the last four units.
    run, reached = 0, None
    for i, (_, s) in enumerate(us):
        run += unit_xp(s)
        if reached is None and run >= top:
            reached = i
    assert reached is not None and reached >= len(us) - 4, f"top level after unit #{reached + 1} of {len(us)}"


def test_finishing_basic_lands_high_but_not_on_top():
    us = units()
    basic = sum(unit_xp(s) for n, s in us if n <= 15)
    lv = levels()
    at = max(i for i, (need, _) in enumerate(lv) if basic >= need)
    assert basic < lv[-1][0] and at >= 6, f"Basic pays {basic}: level {at + 1}"
