"""The ★ core path (workshop/learn.py's CORE): the course's big ideas in about 2 hours, for someone short on time.
The docs say "about 2 hours" and "about 10½ hours" for the whole course, so these time it by the same rule as each unit's Intro.
UAT.md row 130 walks through the stars by hand.
Run: uv run pytest -q tests/test_core_path.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import coach, learn

ROOT = Path(__file__).resolve().parents[1]
AGENT_PAGE = 10  # minutes: the Agent page has no lessons to count; one message through every part, and its quiz


def core_minutes() -> int:
    total = 0
    for unit, which in learn.CORE.items():
        if unit == "agent":
            total += AGENT_PAGE
        elif which == "all":
            total += coach.unit_minutes(unit)
        else:
            mins = coach.lesson_minutes(unit)
            total += sum(mins[n - 1] for n in which)
    return total


def test_the_core_path_is_about_two_hours_and_the_course_about_ten():
    assert 90 <= core_minutes() <= 150, f"the docs say about 2 hours; it's {core_minutes()} min"
    units = sum(coach.unit_minutes(k) for k, _ in learn.UNITS)
    # "about 11 hours" is the nearest hour: 638 min since the 2026-12-11 review folded three lessons into their neighbors
    # (656 after six lessons came in on 2026-12-10, 625 after the 2026-12-09 audit)
    assert 10.5 * 60 <= units < 11.5 * 60, f"README and WORKSHOP say the units take about 11 hours; they take {units} min"
    basic = sum(coach.unit_minutes(k) for k, _ in learn.UNITS if k not in learn.OPTIONAL)
    assert 5.25 * 60 <= basic <= 5.75 * 60, f"WORKSHOP says about 5½ hours for Units 0 to 15; it's {basic} min"
    for doc in ("README.md", "WORKSHOP.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        assert "core path" in text and "about 2 hours" in text and "about 11 hours" in text, doc


def test_every_core_unit_and_lesson_is_real_and_none_is_advanced():
    ids = {h.rsplit("/", 1)[-1] for _, h, _ in server._units()}
    assert set(learn.CORE) <= ids and not set(learn.CORE) & learn.OPTIONAL
    for unit, which in learn.CORE.items():
        if which != "all":
            assert all(1 <= n <= len(coach.lesson_minutes(unit)) for n in which), unit


def test_the_sidebar_carries_it_and_the_pages_star_it():
    side = TestClient(server.app).get("/learn/memory").text
    assert 'data-lesson="memory" data-core="1"' in side and 'data-lesson="errors" data-core="all"' in side
    assert len(re.findall(r" data-core=", side)) == len(learn.CORE)
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "dataset.core" in lesson and 'class="du-star"' in lesson and 'class="du-core"' in lesson
    # On a unit's Intro it's one amber pill beside the unit's time, not a box of its own.
    assert "${corePill()}</p>" in lesson and "<b>★</b> Core path" in lesson and '<p class="du-core"' not in lesson
    assert 'href="/glossary#core-path"' in lesson
    units = TestClient(server.app).get("/units").text
    assert '"core": "all"' in units and "un-star" in units


def test_the_glossary_explains_it():
    word = next(w for w in server._glossary() if w["id"] == "core-path")
    assert "2 hours" in word["meaning"]
