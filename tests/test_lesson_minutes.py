"""A lesson's minutes count what it asks (COURSE_SOP A13). The rule in workshop/coach.py's lesson_minutes counts words,
a Try it, a task and a check. A pinned `mins:` replaces it, so the pin says on its own line what the rule can't see: a
live run (about 5 s a chat, three at once, measured 2026-12-09), code to read, or work off the page. Units 16 and 17
kept pins from when their lessons were coding missions (12 to 25 min) long after each became one press or one run.
Run: uv run pytest -q tests/test_lesson_minutes.py
"""
import re
from pathlib import Path

from workshop import coach

WEB = Path(__file__).resolve().parents[1] / "web" / "learn"


def pins():
    for f in sorted(WEB.glob("*.html")):
        for _, block in coach._lesson_blocks(f.read_text(encoding="utf-8")):
            for line in block.splitlines():
                m = re.search(r"\bmins:\s*(\d+),?\s*(?://\s*(.*))?$", line)
                if m:
                    yield f.stem, re.search(r'id: "(\w+)"', block).group(1), int(m.group(1)), m.group(2) or ""


def test_there_are_pins_to_check():
    assert len(list(pins())) >= 10


def test_every_pinned_time_says_why():
    for unit, sid, mins, why in pins():
        assert len(why.split()) >= 4, f"{unit}#{sid}: mins: {mins} needs a // comment saying what the rule can't see (COURSE_SOP A13)"


def test_no_lesson_is_a_mission_again():
    """A lesson is a short read, one Try it and a check: past 12 minutes it's two lessons, or a mission."""
    for unit, sid, mins, _ in pins():
        assert mins <= 12, f"{unit}#{sid}: {mins} min; split it, or re-measure (COURSE_SOP A13)"
    for f in sorted(WEB.glob("*.html")):
        assert all(m <= 12 for m in coach.lesson_minutes(f.stem)), f.stem
