"""UAT row 210, the fixes of 2026-12-07: what you press stays where you pressed it (scripts/uat/still_page.py sweeps it)."""
import re
from pathlib import Path

W = Path(__file__).resolve().parents[1] / "web"
read = lambda p: (W / p).read_text(encoding="utf-8")


def test_follow_takes_only_what_the_latest_press_asked_for():
    # An older fetch landing late (the lesson's own load, or a press before) scrolled a laptop's page 250px under a
    # press that fetched nothing (Unit 18's keys, Unit 4's break). lesson.js counts presses, tags each fetch with the
    # press it started under, and the follow skips content from a stale one.
    js = read("learn/lesson.js")
    assert re.search(r'lastTouch = Date\.now\(\); presses\+\+;', js), "each press is counted"
    assert "let presses = 0, asked = -1, staleUntil = 0;" in js
    assert "if (!window.__duFetch)" in js, "fetch is wrapped once"
    obs = js[js.index("let presses = 0"):]
    obs = obs[obs.index("new MutationObserver"):][:400]
    assert "if (asked !== presses && Date.now() < staleUntil) return;" in obs


def test_unit_11_live_run_keeps_its_box():
    # A live run swapped the whole source box for its waiting line, which pulled a phone's page past the button.
    # running() disables the button and swaps only the note beside it.
    j = read("learn/judge.html")
    assert j.count("const running = (btn, html) =>") == 1
    assert 'btn.closest(".jj-src").querySelector(".ls-note").outerHTML = html' in j
    assert j.count("running(") == 2, "its two live runs"
    assert "box.innerHTML = waiting(TEST)" not in j


def test_pressed_tabs_keep_their_width():
    # A pressed tab drew bolder and grew, so the tabs after it slid 3 to 9px (Unit 9's messages, Unit 10's chats).
    # Both are .ls-pick pills now: every pill is bold, pressed is a border.
    css = read("style.css")
    pick = re.search(r"\.ls-pick button \{[^}]*\}", css).group(0)
    assert "font-weight: 600" in pick
    pressed = re.search(r'\.ls-pick button\[aria-pressed="true"\][^{]*\{[^}]*\}', css).group(0)
    assert "font-weight" not in pressed
    assert not re.search(r'\.rt-tab\[aria-pressed="true"\][^{]*\{[^}]*font-weight', css)
    assert 'class="gd-tabs ls-pick"' in read("learn/tests.html")


def test_dotted_words_and_step_buttons_are_not_news():
    # ask.js marks a lesson's new words with a dotted span and adds a step's Ask Kai a frame after a press: the follow
    # took them for an answer and scrolled a phone 110px (Unit 21's How hybrid search merges). Both files share one WeakSet.
    js, ak = read("learn/lesson.js"), read("learn/ask.js")
    assert "const tidied = (window.__duTidied ||= new WeakSet());" in js
    assert "const tidied = (window.__duTidied ||= new WeakSet());" in ak
    assert "tidied.add(node); tidied.add(rest); tidied.add(btn);" in ak
    assert "tidied.add(el.nextElementSibling)" in ak
    assert '(tidied.has(m.target) ? [] : [m.target.parentElement])' in js, "a tidied text node's change isn't news"


def test_a_quick_check_pick_holds_the_page_height():
    # Picking an answer redraws the bar under the check, shorter: at the bottom of a phone's page the browser pulled
    # the scroll up 37px and the pick dropped under the finger (Unit 5's Loop limit). A pick and a Check hold the height.
    js = read("learn/lesson.js")
    assert js.count("function hold() {") == 1
    choose = js[js.index("function choose(j)"):][:200]
    check = js[js.index("function check()"):][:200]
    assert "hold();" in choose and "hold();" in check
    touched = js[js.index("function tryTouched(e)"):js.index("function hold()")]
    assert "hold();" in touched and "root.style.minHeight = `" not in touched
