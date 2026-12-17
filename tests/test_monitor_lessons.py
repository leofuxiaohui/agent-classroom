"""Monitor and the lessons that teach it link both ways (COURSE_SOP G3, UAT row 682).

Each Monitor panel a lesson explains names that lesson by the title it opens under, and Unit 12's 🔔 Set alerts sends
the line you set on its slider to Monitor, which opens its own chart on it.
Run: uv run pytest -q tests/test_monitor_lessons.py
"""
import re
from pathlib import Path

from test_lesson_deep_links import heading, lessons

WEB = Path(__file__).resolve().parent.parent / "web"
MON = (WEB / "monitor.html").read_text(encoding="utf-8")
WATCH = (WEB / "learn" / "watch.html").read_text(encoding="utf-8")
LEARN = re.compile(r'<span class="mn-learn">Learn it: <a href="/learn/([a-z]+)#([a-z0-9]+)" '
                   r'title="Lesson (\d+) of __UNIT:([a-z]+)__">([^<]+)</a></span>')


def test_monitors_panels_link_the_lesson_that_teaches_each():
    found = LEARN.findall(MON)
    assert [(u, i) for u, i, *_ in found] == [("watch", "three"), ("change", "release"), ("watch", "alerts")]
    for unit, lid, n, named, text in found:
        ids = [x for x, _ in lessons(unit)]
        assert named == unit, f"{lid}'s tooltip names another unit"
        assert ids.index(lid) + 1 == int(n), f"{unit}#{lid} is lesson {ids.index(lid) + 1}, not {n}"
        assert text.split(" ", 1)[1] == heading(unit, lid), f"{unit}#{lid} opens under another title"


def test_monitors_unit_label_links_its_unit():
    assert '<p class="ls-kicker"><a href="/learn/watch">__UNIT:watch__</a></p>' in MON


def test_set_alerts_sends_its_line_to_a_measure_monitor_draws():
    metrics = re.search(r"const METRICS = \{(.*?)\n  \};", WATCH, re.S).group(1)
    measures = re.search(r"const MEASURE = \{(.*?)\n  \};", MON, re.S).group(1)
    keys = lambda block: re.findall(r"^\s+([a-z_]+): \{", block, re.M)
    assert keys(metrics) and set(keys(metrics)) <= set(keys(measures))
    assert "/monitor?alert=${k}:${at}#lines" in WATCH
    # Monitor takes only a measure it has and a line in range: ?alert=__proto__:1 or hand_offs:abc changes nothing.
    assert 'get("alert")' in MON and "Object.hasOwn(MEASURE, ak)" in MON
