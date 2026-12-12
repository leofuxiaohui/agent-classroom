"""Each switch on the Agent page links the lesson that teaches it, and that lesson links back (both ways).

The map is workshop/learn.py SWITCH_LESSONS. A row says "Learn it: Unit 5 · Loop limit →" (web/switches.js, from
/api/config's "learn"), and the lesson's Takeaway ends with "On the Agent page: the Max steps switch" linking to
/agent#sw-max_steps, which scrolls to that row and lights it. UAT rows 342 to 344 (scripts/uat/switch_lessons.py)
check it in a browser.
Run: uv run pytest -q tests/test_switch_lessons.py
"""
import dataclasses
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from agent.config import Switches
from workshop import coach, learn

WEB = Path(__file__).resolve().parent.parent / "web"
SWITCHES = (WEB / "switches.js").read_text(encoding="utf-8")
LESSON = (WEB / "learn" / "lesson.js").read_text(encoding="utf-8")
CSS = (WEB / "style.css").read_text(encoding="utf-8")
API = TestClient(server.app)


def test_every_switch_has_one_lesson_and_its_name_is_the_rows():
    assert set(learn.SWITCH_LESSONS) == {f.name for f in dataclasses.fields(Switches)}, "every switch, no others"
    help_labels = dict(re.findall(r'^    (\w+): \["([^"]+)"', SWITCHES, re.M))
    for k, (name, _, _) in learn.SWITCH_LESSONS.items():
        assert help_labels[k] == name, k


def test_each_lesson_is_real():
    for k, (_, unit, lesson) in learn.SWITCH_LESSONS.items():
        assert lesson in coach.lesson_ids(unit), f"{k}: {unit}#{lesson}"
        assert coach.lesson_title(unit, lesson), k


def test_the_config_says_where_each_switch_is_taught():
    got = API.get("/api/config").json()["learn"]
    assert set(got) == set(learn.SWITCH_LESSONS)
    assert got["max_steps"] == {"href": "/learn/loop#limit", "unit": 5, "lesson": 5, "title": coach.lesson_title("loop", "limit")}
    assert got["instructions"]["href"] == "/learn/prompt#facts" and got["instructions"]["unit"] == 1
    assert got["page_context"]["href"] == "/learn/prompt#blanks"
    units = [h for _, h, _ in server._units()]
    for k, v in got.items():
        unit = v["href"].split("#")[0]
        assert units.index(unit) == v["unit"], k
        assert coach.lesson_ids(unit.split("/")[-1])[v["lesson"] - 1] == v["href"].split("#")[1], k


def test_the_lesson_page_says_which_of_its_lessons_teach_a_switch():
    html = API.get("/learn/prompt").text
    m = re.search(r"window\.UNIT_SWITCHES = (\{.*?\});</script>", html)
    assert m and m.group(1) == ('{"facts": {"key": "instructions", "name": "Prompt"}, '
                                '"blanks": {"key": "page_context", "name": "Page"}, '
                                '"playground": {"key": "prompt", "name": "Prompt"}}')
    assert "window.UNIT_SWITCHES = {};" in API.get("/learn/plan").text, "a unit with none gets an empty map"


def test_the_takeaway_links_back_to_the_row():
    assert "${swLine(s)}</aside>" in LESSON, "the last line of the Takeaway, never in the Read"
    assert 'href="/agent#sw-${esc(w.key)}"' in LESSON


def test_each_row_has_an_id_and_its_learn_link():
    assert '<div class="sw" id="sw-${k}">' in SWITCHES and 'class="sw-learn"' in SWITCHES
    assert "(Unit 22)" not in SWITCHES, "the link says the unit now"
    assert 'row.closest(".is-later")' in SWITCHES, "not behind the page's later card"
    assert '"(prefers-reduced-motion: reduce)"' in SWITCHES
    assert "@media (prefers-reduced-motion: reduce) { .sw.is-here { animation: none;" in CSS
    assert "text-decoration: underline dotted 1px" in CSS and "inline-block" not in CSS[CSS.index(".sw .sw-learn {"):][:200], \
        "inline: a wrapped name on a phone is underlined line by line (UAT 342)"


def test_the_lessons_own_links_land_on_the_row():
    loop = (WEB / "learn" / "loop.html").read_text(encoding="utf-8")
    assert '<a href="/agent#sw-max_steps">Agent page</a>, set Max steps to 1' in loop


def test_the_link_drops_the_lessons_emoji():
    """A lesson's title starts with its emoji; the switch's link keeps only the words, so the row stays short."""
    js = (Path(__file__).resolve().parent.parent / "web" / "switches.js").read_text(encoding="utf-8")
    assert 'const plain = (t) => t.replace(/^[^\\p{L}\\p{N}]+/u, "");' in js
    assert "Learn it: Unit ${l.unit} · ${esc(plain(l.title))} <span" in js
