"""The course map stacks when its column is narrow (UAT row 261), and a lesson's Takeaway waits for its Try it on a
wider screen (UAT row 262). scripts/uat/map_takeaway.py checks both in a browser.

Seen on the live site: with Kai's panel open on a 1280 laptop the map is 600px wide and its five columns clipped most
unit names (a 1000px window clipped Knowledge and Guardrails); and on a laptop the whole lesson shows at once, so the
Takeaway, which says what the Try it is there to show, sat in plain sight before you'd tried anything.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNITS = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_the_map_stacks_by_its_own_width_not_the_window():
    assert ".un { container: un / inline-size; }" in UNITS
    # Only on a wider screen: a phone (860px and under) keeps its own folding layout
    m = re.search(r"@media \(min-width: 861px\) \{\s*@container un \(width < (\d+)px\) \{(.*?)\n    \}\n  \}", UNITS, re.S)
    assert m, "the container query for the stacked map"
    assert int(m.group(1)) >= 800  # five columns clip under about 800px
    rules = m.group(2)
    assert ".un-map { display: block; }" in rules
    assert "border-left: 3px solid" in rules  # the line runs down the left
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in rules  # two units to a row
    assert re.search(r"\.un-stop p \{ display: block;", rules)  # a group's line under its name comes back


def test_the_takeaway_waits_for_the_try_it_on_a_wider_screen():
    # Shut only on a lesson's first visit, out of the phone's focus mode, with a Try it to wait for, and no task done
    assert "if (s && fresh && shown === Infinity && !(s.task && taskState(L, s).done)) shut();" in JS
    shut = re.search(r"function shut\(\) \{.*?\n    \}\n", JS, re.S).group(0)
    assert 'root.querySelector(".du-card .du-try")' in shut
    assert "It opens once you've run the Try it." in shut and "Show it now" in shut and "data-unshut" in shut
    # Touching a Try it, answering the check and Show it now each open it
    touched = re.search(r"function tryTouched\(e\) \{.*?\n    \}\n", JS, re.S).group(0)
    assert "unshut();" in touched
    check = re.search(r"function check\(\) \{.*?\n    \}\n", JS, re.S).group(0)
    assert "unshut();" in check
    assert "else if (b.dataset.unshut !== undefined) unshut(true);" in JS
    # Closed, it keeps only its label and the line; the engine's description says so
    assert ".du-note.du-shut > :not(.du-lbl, .du-shut-bar) { display: none; }" in CSS
    assert "the Takeaway waits for the Try it" in JS[:6000]
