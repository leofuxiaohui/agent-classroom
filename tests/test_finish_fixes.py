"""The finish-the-course fixes (UAT rows 182 to 185): the ★ core path's way on from a lesson, "✓ Saved" under the why,
one count of units (the 16 required ones) and one source of minutes, and room between Progress's hint and Continue."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import coach, learn

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
client = TestClient(server.app)


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def test_every_unit_page_carries_the_servers_minutes_per_lesson():
    # The Intro adds these up, and the course map shows coach.unit_minutes: the same count, so the two agree.
    for unit, _ in learn.UNITS:
        page = client.get(f"/learn/{unit}").text
        m = re.search(r"window\.UNIT_MINS = (\[[^\]]*\]);", page)
        assert m, unit
        mins = json.loads(m.group(1))
        assert mins == coach.lesson_minutes(unit), unit
        assert all(isinstance(n, int) and n >= 1 for n in mins), unit
        quiz = coach.unit_minutes(unit) - sum(mins)
        assert 0 < quiz <= 5, unit  # what's left is the final check: a minute for every two questions


def test_the_lesson_engine_uses_the_servers_minutes_and_falls_back_to_its_own():
    js = read("learn/lesson.js")
    assert "window.UNIT_MINS.length === L.steps.length" in js
    assert "given ? given[i] : mins(st)" in js


def test_the_course_map_takes_the_servers_minutes_first():
    html = read("units.html")
    assert "const minsOf = (l) => l.mins || Number(localStorage.getItem(`learn.mins.${l.id}`)) || 0;" in html


def test_the_hero_counts_your_paths_units_and_the_map_heading_says_it_once():
    html = read("units.html")
    line = html[html.index("const of = "):][:120]
    assert "pool.length" in line and "units on your path" in line and "P.lessons.length" not in line
    assert "un-map-sum" not in html  # the map's heading dropped the same count (UAT row 610)
    assert "needed for the Advanced certificate, not for Basic" in html  # the ADVANCED tag's tooltip says it
    assert sum(1 for u, _ in learn.UNITS if u not in learn.OPTIONAL) + 1 == 16  # + the Agent page, Unit 7


def test_learn_counts_the_required_units_then_all_of_them():
    html = read("you.html")  # your card, on Your progress since UAT row 615
    assert "P.lessons.filter((x) => !x.optional)" in html
    assert "Advanced</small>" in html and "core.every((x) => isDone(x.id))" in html
    css = read("style.css")
    assert re.search(r"\.me-tile \.me-opt \{ display: block; white-space: nowrap;", css)  # "+8 Advanced" never splits


def test_a_starred_lesson_offers_the_core_paths_way_on():
    js = read("learn/lesson.js")
    assert "const coreNext = () =>" in js and "const savedLine = () =>" in js
    # A link under the why, not another main button: Continue stays the way on for everyone else.
    assert 'class="du-corenext" data-at="${later}"' in js and '<a class="du-corenext" href=' in js
    assert "${savedLine()}</p>${coreNext()}</div>" in js  # row 385: what's left sits beside Ask Kai →
    assert "✓ Saved" not in js and " done${m > 0 ? ` · ${m} min left` : \"\"}" in js, "a quiet line: no ✓ Saved, no 'about'"
    css = read("style.css")
    assert ".du-corenext {" in css and ".du-saved {" in css


def test_every_core_unit_after_a_partial_one_is_reachable_from_the_sidebar():
    # coreNext reads the sidebar's data-core to find the next unit on the path; each core unit must carry it.
    side = client.get("/learn/knowledge").text
    for unit, core in learn.CORE.items():
        want = "all" if core == "all" else " ".join(map(str, core))
        assert f'data-lesson="{unit}"' in side and f'data-core="{want}"' in side, unit


def test_a_try_it_tag_names_the_model_only_when_it_calls_it():
    # Every page runs in the browser, so "runs in your browser" told the learner nothing; only "asks the real model" stays.
    js = read("learn/lesson.js")
    assert "in your browser" not in js and "on your phone" not in js
    assert '`${esc(lb.kind)}<span class="du-live"> · asks the real model</span>`' in js and '!lb.live ? esc(lb.kind)' in js


def test_a_try_it_whose_button_counts_the_calls_doesnt_also_say_it_asks_the_model():
    # Unit 1's buttons say "· 2 real calls"; the tag's "asks the real model" would say it twice, so the CSS hides it there.
    js, css = read("learn/lesson.js"), read("style.css")
    assert '<span class="du-live du-alone">asks the real model</span>' in js
    assert ".du-try:has(.ls-cost) .du-live, .du-try:has(.ls-cost) .du-lbl em:has(> .du-alone) { display: none; }" in css
    # The hiding keys on .ls-cost, the count Unit 1 puts on a button, so a Try it whose button has none (the playground's
    # Run) keeps the tag. UAT row 226 checks which ones show it.
    assert 'class="ls-cost"' in read("learn/prompt.html")
