"""A unit's end screen doesn't repeat itself. "Now you can" was the Intro's goals ("By the end you can", now Goal), word for word, and
"Monday, in your shop" was a third summary under "What to remember" (in Unit 0, the spec just above it). Both are gone:
the Intro keeps the goals, and "What to remember" is the recap, a line per lesson with a link back. UAT.md row 135.
Run: uv run pytest -q tests/test_end_screen.py
"""
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
END = ENGINE.split("function endHtml()", 1)[1].split("function missionLine()", 1)[0]


def test_the_end_screen_keeps_what_to_remember_and_drops_the_repeats():
    assert "What to remember" in END
    for gone in ("Now you can", "du-can", "Monday, in your shop", "du-monday", "UNIT_MONDAY"):
        assert gone not in END, gone


def test_the_intro_still_lists_the_goals():
    assert 'tag(window.icon("cap"), "Goal")' in ENGINE and "L.can.map" in ENGINE


def test_nothing_is_left_behind():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-can" not in css and ".du-monday" not in css
    assert not hasattr(learn, "MONDAY")
    assert "UNIT_MONDAY" not in TestClient(server.app).get("/learn/errors").text


def test_what_to_remember_is_a_tagged_box_like_the_others():
    """It used to be a gray bar with a bold heading; now it's a box tagged like Try it and Quick check: a pin, in rose."""
    assert '<section class="du-keep">${tag(window.icon("pin"), "What to remember")}' in END
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-keep b {" not in css and ".du-keep > .du-lbl" in css


def test_your_answers_is_one_picture_of_both_scores():
    """There were two scores that didn't match: "10 of 10 right first time" in the old Review my answers (the lessons' checks
    and the final check's) and a "Final check 6 / 6" tile. Now a row each, Lessons and Final check: its name, a dot per
    check and its count on one line (the counts used to sit a line under the dots, apart from them), and a key that always
    says what green means. XP and level are one slim strip; the score tile is gone."""
    review = ENGINE.split("function reviewHtml()", 1)[1].split("function ", 1)[0]
    assert '<span class="du-adots" role="img"' in review and 'class="du-arows"' in review and 'class="du-ar"' in review
    assert 'row("Lessons", les)' in review and 'row("Final check", fin)' in review and '"Green: right first time"' in review
    assert "du-dsep" not in review and "Right first time:" not in review and "du-asum" not in ENGINE
    assert "See each" in review and "Hide" in review
    assert "du-tiles" not in ENGINE and "<small>Final check</small>" not in END
    assert 'class="du-stats"' in END and "levelHtml(lv)" in END
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-tiles" not in css and ".du-adots i.fixed" in css and ".du-adots i.n" in css


def test_the_level_strip_is_drawn_again_once_the_bonus_lands():
    draw = ENGINE.split("if (won && !window.XP.has(`${L.id}:done`))", 1)[1].split("\n      }\n", 1)[0]
    assert 'root.querySelector(".du-lvl")' in draw and "levelHtml(window.XP.level())" in draw


def test_the_answer_dots_and_the_level_strip_fit_a_phone():
    """Two bugs the phone UAT caught: the answer dots shared .du-dots with the phone footer's progress dots (7px and grey
    under 760px), and the level line didn't wrap, so "30 XP to Explorer" pushed a 390-wide page sideways."""
    review = ENGINE.split("function reviewHtml()", 1)[1].split("function ", 1)[0]
    assert 'class="du-dots"' not in review
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    lvl = css.split(".du-lvl {", 1)[1].split("}", 1)[0]
    assert "flex-wrap: wrap" in lvl and "min-width: 0" in lvl
