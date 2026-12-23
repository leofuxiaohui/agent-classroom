"""Unit 8 opens on What is a trace? (UAT.md row 877): what a trace is and why you'd want one, in one picture, before
the first real trace. COURSE_SOP E25 and D2.
Run: uv run pytest -q tests/test_what_is_a_trace.py
"""
import re
from pathlib import Path

import yaml

from workshop import detective, trace_sim

ROOT = Path(__file__).resolve().parents[1]
TRACE = (ROOT / "web" / "learn" / "trace.html").read_text(encoding="utf-8")
LESSON = TRACE[TRACE.index('{ id: "what", short:'): TRACE.index('{ id: "one", short:')]
DRAW = TRACE[TRACE.index("const STEPS = ["): TRACE.index("  Lesson.start({")]
IDS = re.findall(r'\{ id: "(\w+)", short:', TRACE)


def test_it_comes_first_and_its_read_is_one_short_scene_and_a_question():
    assert IDS[0] == "what"
    body = re.sub(r"<[^>]+>", "", re.search(r"body: \(\) => `(.*?)`,", LESSON, re.S).group(1))
    assert len(body.split()) <= 20 and body.endswith("?"), "a high-level lesson's Read is two lines (the owner, 2026-12-22)"
    assert "trace" not in body and "span" not in body, "the picture brings in the words"


def test_it_never_names_penny_and_says_the_chat_is_made_up():
    assert "Penny" not in LESSON and "Penny" not in DRAW and "Maya" not in LESSON + DRAW
    assert "made-up chat" in LESSON, "every other trace in the unit is real"


def test_its_facts_are_the_stores():
    outside = yaml.safe_load((ROOT / "business.yaml").read_text(encoding="utf-8"))["returns"]["outside_window"]
    assert "1 year on small appliances" in outside and "lifetime on cast iron" in outside
    assert "Wrong: it's 1 year." in DRAW and "the cast iron pan page: “lifetime warranty”" in DRAW


def test_nothing_gives_the_wrong_step_away_before_it_is_opened():
    # The mock marked it red as soon as the trace opened, which answered the Read's question for the student.
    assert '"<em hidden>✗ went wrong</em>"' in DRAW and "const WRONG = 1;" in DRAW
    assert 'if (i === WRONG) { b.parentElement.classList.add("bad");' in DRAW and DRAW.count('"bad"') == 1
    # The press leaves the mouse on span 2: no hover shade until it moves (a cold reader took the shade for a hint).
    assert ".wt-trace:not(.still) .wt-st > button:hover" in TRACE and 'classList.add("new", "still")' in DRAW
    # The Takeaway opens on any press in the Try it, so it can't name the step either.
    note = re.search(r"note: `(.*?)`,", LESSON, re.S).group(1)
    assert "search" not in note and "page" not in note and "span 2" not in note
    assert 'e.kind === "span" && e.right' in LESSON and 'tried("span", { right: i === WRONG })' in DRAW


def test_inside_a_trace_goes_straight_to_a_real_one():
    one = TRACE[TRACE.index('{ id: "one", short:'): TRACE.index('{ id: "time", short:')]
    assert "<p>Now real <b>traces</b> from Penny's pilot week." in one and "That record is a <b>trace</b>" not in one


def test_the_tools_name_unit_8s_lessons_by_their_number_now():
    for mod in (detective, trace_sim):
        rows = [r for r in mod.COURSE if "/learn/trace#" in r[0]]
        assert rows
        for href, name, *_ in rows:
            assert name.startswith(f"Unit 8, lesson {IDS.index(href.split('#')[1]) + 1}:"), name
