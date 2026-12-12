"""The row of lesson pills shows the one you're on whole (web/learn/lesson.js, inView). UAT row 227 checks it in a
browser: scripts/uat/pill_row.py.

Two ways it used to cut a pill off: the end screen has no pill of its own, so the row stayed where it was and the
Final check pill sat half off the right edge; and a pill scrolled in from the left stopped 40px from the edge, under
the 48px ‹ arrow.
"""
import re
from pathlib import Path

JS = (Path(__file__).resolve().parent.parent / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
CSS = (Path(__file__).resolve().parent.parent / "web" / "style.css").read_text(encoding="utf-8")


def _in_view():
    return re.search(r"function inView\(keep\) \{.*?\n    \}", JS, re.S).group(0)


def test_the_end_screen_shows_the_final_check_pill():
    assert 'kind(at) === "end" ? bar?.querySelector("li.quiz")' in _in_view()
    assert '<li class="quiz ' in JS  # the Final check pill it scrolls to


def test_a_pill_stops_clear_of_the_arrows():
    body = _in_view()
    assert "pad = 40" not in body
    assert 'getComputedStyle(root.querySelector(".du-scroll")).width' in body and "pad = arrow + 6" in body
    widths = [int(w) for w in re.findall(r"\.du-scroll \{[^}]*?width: (\d+)px", CSS)]
    assert widths and max(widths) == 64  # 48px on a laptop, 64 on a phone: the pad follows the real one
