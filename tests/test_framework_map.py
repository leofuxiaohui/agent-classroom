"""The framework map in /learn/beyond#names opens on The loop (UAT row 168).

It used to open on six chips and "Pick a part of Penny.", so no framework name showed until you tapped one, and people
missed that the map was there. It now shows The loop's three cards on load; only your own taps count as tried.
"""
import re
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "web" / "learn" / "beyond.html"


def fw_map():
    js = PAGE.read_text(encoding="utf-8")
    return js[js.index("function fwMap(el)"):js.index("Lesson.start(")]


def test_the_map_shows_the_loop_before_a_tap():
    src = fw_map()
    assert re.search(r"^\s*show\(PARTS\[0\]\.id\);", src, re.M)
    assert "Pick a part of" not in src
    js = PAGE.read_text(encoding="utf-8")
    assert re.search(r'const PARTS = \[\s*\{ id: "loop"', js)  # the first part is The loop


def test_only_a_tap_counts_as_tried():
    src = fw_map()
    before_click = src[:src.index('addEventListener("click"')]
    assert "seen.add" not in before_click and "tried(" not in before_click
