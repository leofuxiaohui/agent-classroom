"""Penny's message box grows with what's in it (web/widget.js fit, UAT row 356). Typing fires an input event, but
words put in from code (a ?chat= link, the mic, a starter, the Help desk) don't, so each of those calls fit() too."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDGET = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_every_place_that_sets_the_box_sizes_it():
    sets = re.findall(r"input\.value = [^;]+;( fit\(\);)?", WIDGET)
    assert sets and all(sets), "an input.value = ... with no fit() after it leaves the box the wrong height"


def test_it_grows_on_typing_and_on_opening_up_to_a_cap():
    assert 'input.addEventListener("input", () => {\n    fit();' in WIDGET
    assert "if (open) { hello(false); wake(); fit(); }" in WIDGET
    assert 'input.style.height = "";' in WIDGET and "input.style.height = `${input.scrollHeight}px`" in WIDGET
    assert re.search(r"\.cl-form textarea \{[^}]*height: 34px; max-height: 120px;", CSS)
