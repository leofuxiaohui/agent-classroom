"""Papercuts from the Units 0 to 7 sweep, every lesson on a laptop and a phone (UAT rows 368 and 369,
scripts/uat/units07_papercuts.py checks them in a browser).

Each was seen on the site: a lesson title leaving one word alone on a phone, a quick check's badge dropping to a line
of its own, an order number split at its hyphen, a prompt box slicing a line in half, the Test Penny pill covering the
page, the Agent page's welcome tag off centre, loop#walk linking the same lesson twice, and three taps under 44 points.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(*parts: str) -> str:
    return (ROOT / "web" / Path(*parts)).read_text(encoding="utf-8")


CSS = read("style.css")
ENGINE = read("learn", "lesson.js")


def test_a_lesson_title_balances_its_lines():
    rule = re.search(r"\.du-card h2 \{[^}]*\}", CSS).group(0)
    assert "text-wrap: balance" in rule


def test_an_option_s_words_have_their_own_span():
    # The outer span is a grid (so the "why" goes under the answer); a <b> badge straight inside it was a row of its own.
    assert ".du-opts button > span { display: grid; gap: 4px; }" in CSS
    assert "<kbd>${\"ABCD\"[n]}</kbd><span><span>${q.options[j]}</span></span></button>" in ENGINE
    # markCheck still adds the why to the outer span, under the words.
    assert 'b.querySelector("span")' in ENGINE


def test_order_numbers_never_break_at_the_hyphen():
    assert ".nb { white-space: nowrap; }" in CSS
    tidy = ENGINE[ENGINE.index("function tidy(root)"):ENGINE.index("function start(L)")]
    assert "/CP-\\d+/g" in tidy and 'className: "nb"' in tidy
    assert 'closest("textarea, script, style, .nb")' in tidy  # never inside a box you type in, never twice
    assert "new MutationObserver(soon)" in tidy  # whatever the lesson draws, whenever it draws it
    # Not in a flex or grid box (guardrails#approve's "CP-1006 already got a credit" label): there a span is its own item.
    assert "/flex|grid/.test(getComputedStyle(n.parentElement).display)" in tidy
    # What it adds isn't news: the follow never scrolls to it (UAT row 210: connect#fails jumped 147px on a phone).
    assert "bits.forEach((x) => tidied.add(x));" in tidy
    assert "!mine.has(x) && !tidied.has(x)" in ENGINE
    assert ENGINE.index("tidy(root);") > ENGINE.index('const root = document.getElementById("lesson");')


def test_a_prompt_box_grows_to_show_its_prompt():
    tidy = ENGINE[ENGINE.index("function tidy(root)"):ENGINE.index("function start(L)")]
    assert "lh * 12" in tidy  # up to 12 lines, then it scrolls
    assert 'root.querySelectorAll("textarea").forEach(fit)' in tidy
    assert 'addEventListener("input"' in tidy  # and as you type
    # Only when its words or width change, and the scroll stays put (UAT row 210: plan#number jumped up 84px).
    assert "if (t._fit === key) return;" in tidy and "if (scrollY !== y) scrollTo(scrollX, y);" in tidy


def test_the_test_penny_button_is_round_and_keeps_its_name():
    assert ".bench-fab { display: inline-grid; place-items: center;" in CSS
    assert "width: 52px; height: 52px; padding: 0; border: 0; border-radius: 50%;" in CSS
    hidden = re.search(r"\.bench-fab > span:not\(\.face\) \{[^}]*\}", CSS).group(0)
    assert "clip: rect(0 0 0 0)" in hidden and "display: none" not in hidden  # a screen reader still reads it


def test_the_welcome_tag_is_centred():
    # The tag is a <p>, and the card's rule for its p set margin: 0 0 16px, which beat margin: 0 auto.
    assert "main > .later > .later-tag { margin: 12px auto 10px; }" in CSS
    assert "main > .later > p { color: var(--muted); font-size: 15px; line-height: 1.5; margin: 0 0 16px; }" in CSS


def test_loop_walk_links_its_lesson_once():
    loop = read("learn", "loop.html")
    walk = loop[loop.index('{ id: "walk"'):loop.index("kind: \"ask the model\"", loop.index('{ id: "walk"'))]
    body = walk[walk.index("body:"):walk.index("lab:")]
    assert "link(" not in body and "Unit 2" not in body  # the Try it under it links it
    # Its step-through of Unit 2, lesson 2's turn was cut on 2026-12-07 (row 449): it replayed that lesson.
    assert 'link(2, "Unit 2, lesson 2", "tools")' not in walk


def test_small_taps_get_44_points_on_a_touch_screen():
    coarse = CSS[CSS.index("/* On a touch screen three small controls"):]
    coarse = coarse[:coarse.index("\n}\n")]
    assert ".du-task-link { padding: 12px 6px; margin: -12px -6px; }" in coarse
    assert ".du-facts .du-core::after { content: \"\"; position: absolute; inset: -9px -4px; }" in coarse
    assert "@media (pointer: coarse) { .side-look { width: 44px; height: 44px; } }" in read("skins.css")
