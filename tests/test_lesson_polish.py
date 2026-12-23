"""The lesson screen's small touches, from the course UX review: Penny reacts to your answer, the lesson bar is the
celebration (no toasts), a kind streak note, a study plan when the final check falls short, a Go to the check button,
key words on a short Read, Kai in a phone's header, and a goal card with your name in the sidebar. No browser here,
so these read the code, like tests/test_certificate_goal.py.
Run: uv run pytest -q tests/test_lesson_polish.py
"""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_the_feedback_bar_has_no_picture_and_penny_reads_on_a_miss():
    # The bar after a check is words and buttons only: it stays short and calm. Penny still reads on a missed final check.
    assert "du-pen" not in JS and "du-pen" not in CSS
    assert "reading.webp" in JS and (ROOT / "web" / "art" / "penny" / "reading.webp").exists()


def test_a_level_up_quotes_someone_well_known_about_ai():
    # One short line about AI per level, from someone most students have heard of, with who said it and when.
    says = XP.split("const SAYS = {", 1)[1].split("\n  };", 1)[0]
    rows = re.findall(r'(\d+): \{ text: "([^"]+)", who: "([^"]+)", role: "([^"]+)", when: "(\d{4})" \}', says)
    assert [int(r[0]) for r in rows] == list(range(2, 11)), says
    assert len({r[2] for r in rows}) == 9, "a different person at each level"
    # Four lines are about AI without saying "AI": Turing's work ahead, Karpathy's prompting in plain English, Hinton's
    # next word that takes intelligence to predict, and Hassabis's "solve intelligence" (DeepMind's mission).
    assert all("AI" in r[1] or r[2] in ("Alan Turing", "Andrej Karpathy", "Geoffrey Hinton", "Demis Hassabis") for r in rows)
    assert all(len(r[1]) <= 140 for r in rows), "short enough to read at a glance"
    lv = XP.split("function levelUp(", 1)[1].split("\n  }", 1)[0]
    assert "Kai, your coach" not in lv and 'face("Kai"' not in lv, "the quote stands alone: no Kai face"
    assert '<figure class="lvup-q" id="lvup-say"><blockquote>' in lv and "<figcaption><b>" in lv
    assert "</b> · <span>${esc(q.role)}, ${esc(q.when)}</span>" in lv and ".lvup-q figcaption span { white-space: nowrap; }" in CSS
    assert 'aria-describedby="lvup-say"' in lv
    assert ".lvup-q {" in CSS and ".lvup-kai" not in CSS


def test_the_end_title_goes_with_the_score_and_never_says_so_close_at_zero():
    for title in ("Perfect!", "Unit complete!", "So close!", "Let's go again"):
        assert title in JS
    assert "got === pass - 1" in JS, "So close only when one short of a pass"


def test_a_miss_ends_on_a_study_plan_with_the_lessons_to_look_at_again():
    assert "function lessonFor(q)" in JS
    assert "Review Lesson" in JS and 'class="du-plan"' in JS


def test_xp_lands_in_the_lesson_bar_not_a_toast():
    assert "toast(" not in JS, "nothing covers the lesson"
    assert "function celebrate(" in JS and "gold" in JS
    assert "XP to ${" in JS, "the chip says which level is next"


def test_a_kind_streak_note_once_a_day():
    assert "function greet()" in JS and 'localStorage.getItem("learn.hello")' in JS
    assert "lost" not in JS.split("function greet()", 1)[1].split("\n  }", 1)[0], "never 'you lost your streak'"


def test_go_to_the_check_when_it_is_out_of_view():
    assert "data-tocheck" in JS and "Go to the check" in JS


def test_the_level_up_button_is_in_sentence_case():
    rule = CSS.split(".lvup-go {", 1)[1].split("}", 1)[0]
    assert "uppercase" not in rule


def test_a_phone_has_kai_in_the_header_and_no_sidebar_in_a_lesson():
    assert 'class="du-coach" data-kai-open' in JS
    assert "body.learn:has(.du-card) .side" in CSS


def test_a_short_read_gets_its_key_words_from_the_glossary():
    assert "const keyWords = (html)" in JS and "window.UNIT_WORDS" in JS and 'class="du-keys"' in JS
    page = TestClient(server.app).get("/learn/trace").text
    words = json.JSONDecoder().raw_decode(re.search(r"window\.UNIT_WORDS = (\{.*)", page).group(1))[0]
    assert {"trace", "span"} <= set(words), "the trace unit's two key words are in its glossary"
    # UAT row 141 opens this lesson on a phone: a wording edit that takes its Read to 60 words drops the card.
    src = (ROOT / "web" / "learn" / "trace.html").read_text(encoding="utf-8")
    body = src.split('{ id: "one", short:', 1)[1].split("body: () => `", 1)[1].split("`,", 1)[0]
    assert len(re.sub(r"<[^>]+>", " ", body).split()) < 60, "Inside a trace's Read stays under 60 words"
    assert {"traces", "span"} <= {b.lower() for b in re.findall(r"<b>([^<]+)</b>", body)}


def test_phone_code_scrolls_sideways_and_a_try_it_input_gets_its_own_line():
    assert "scroll-snap-type" in CSS
    assert re.search(r"@media \(max-width: 520px\)[^@]*\.ls-row:has\(input, textarea\)", CSS), "a text box stacks above its button; Back / Next don't"


def test_the_certificate_link_in_the_sidebar_says_how_many_units_are_done():
    # No card under the XP card: one grey line under the Certificate link, like "Copper Pot" under Website.
    body = XP.split("function goal()", 1)[1].split("\n  }", 1)[0]
    assert 'a[href="/certificate"]' in body and ":not([data-optional])" in body, "it counts the required units"
    assert "units done" in body and "Yours: open it to print" in body and "textContent" in body
    assert "side-cert" not in CSS and "sc-paper" not in CSS, "the old card's styles are gone"


def test_the_hello_and_the_fire_chip_say_the_same_day():
    # A day counts once you earn XP, but you're here today: "Day 2 in a row" on top, then 🔥 2 in the chip, not 1.
    body = XP.split("function streak()", 1)[1].split("\n  }", 1)[0]
    assert "n + 1" in body, "today is the run's next day"
    greet = JS.split("function greet()", 1)[1].split("\n  }", 1)[0]
    assert "dayRun()" in greet and "run + 1" not in greet, "the hello doesn't add its own day on top"
    assert "const run = dayRun()" in JS, "the chip uses the same count"


def test_every_rule_has_a_short_name_for_its_pill():
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    block = src.split('"guardrails": [', 1)[1].split("],\n", 1)[0]
    assert block.count('{"rule": ') == block.count('"short": ') == 8


def test_the_intro_foot_keeps_the_minutes_together():
    # A long lesson name on a phone wrapped "min" onto its own line: "3" and "min" stay together.
    assert "` · ${time[i]}&nbsp;min`" in JS and "` · ${quizMins}&nbsp;min`" in JS


def test_end_screen_says_some_when_it_cuts_the_lessons():
    # 2026-12-06, Unit 11's second review: 0 of 6 missed all four lessons, the end screen showed three chips (its cap)
    # and still said "These lessons cover the ones you missed". When the cap cuts one, it says "some of".
    assert "look = all.slice(0, 3)" in JS
    assert "missed.every((q) => lessonFor(q) >= 0) && all.length === look.length" in JS


def test_a_hyphenated_word_in_a_lesson_title_stays_whole():
    # A phone broke "Long-" from "term memory" (the site sweep, UAT row 696): the title keeps such a word in one .nb,
    # and none is so long that keeping it whole could push a 390-wide phone sideways.
    assert "esc(bare(s.title)).replace(/\\S+-\\S+/g, (w) => `<span class=\"nb\">${w}</span>`)" in JS
    words = set()
    for f in (ROOT / "web" / "learn").glob("*.html"):
        for t in re.findall(r'\btitle: "([^"]*)"', f.read_text(encoding="utf-8")):
            words |= set(re.findall(r"\S+-\S+", t))
    assert "Long-term" in words and max(map(len, words)) <= 14, sorted(words, key=len)[-3:]


def test_the_answer_bar_links_take_a_thumb_on_a_phone():
    # Ask Kai and the ★ core path link sat 3 and 8 points from each other and Continue (row 696): a 44-point row each.
    touch = CSS.split("/* ---- touch screens: everything you tap is at least 44 by 44 points ---- */", 1)[1].split("\n}", 1)[0]
    assert touch.lstrip().startswith("@media (pointer: coarse) {")
    assert re.search(r"\.du-fb \.du-ask, \.du-fb \.du-corenext \{[^}]*min-height: 44px", touch)


def test_kai_by_a_trace_row_and_unit_11s_folds_take_a_thumb():
    # The site sweep (row 696) on a phone: Kai's round K by a waterfall row was 38 points, Unit 11's two folds 22 and
    # stacked. The K keeps its look and gets a 44-point tap (an ::after 3 points past it); the folds' summaries grow.
    assert re.search(r"@media \(pointer: coarse\) \{ \.ka-ask\.ka-round \{ --d: 38px;[^}]*\} "
                     r"\.ka-ask\.ka-round::after \{ content: \"\"; position: absolute; inset: -3px; \} \}", CSS)
    touch = CSS.split("/* ---- touch screens: everything you tap is at least 44 by 44 points ---- */", 1)[1].split("\n}", 1)[0]
    assert re.search(r"\.jj-fold > summary[^{]*\{ padding-block: 12px; \}", touch)


def test_a_wrong_answer_never_shakes_the_bar_off_a_phone():
    # The site sweep (row 696): a wrong pick shook the whole answer bar 6 px; on a phone the bar runs edge to edge, so
    # it went past the screen and scrolled the page sideways (Units 11 and 21). Its rule also beat less motion's.
    assert ".du-foot.bad.just { animation: du-up .3s ease-out, du-shake .4s .3s; }" in CSS
    reduce = re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.du-opts button\.just[^}]*\{ animation: none; \} \}", CSS)
    assert reduce and ".du-foot.bad.just," in reduce.group(0)
    phone = CSS.split("/* The Check bar runs edge to edge,", 1)[1].split("\n}", 1)[0]
    assert ".du-foot.bad.just { animation: du-up .3s ease-out; }" in phone
    assert "@media (max-width: 860px) and (prefers-reduced-motion: reduce) { .du-foot.near, .du-foot.bad.just { animation: none; } }" in CSS


def test_unit_13s_cut_lines_take_a_thumb():
    # The site sweep (row 696): each line v2 cut opens when tapped, and on a phone the eight sat 28 points tall, 3 apart.
    assert "@media (pointer: coarse) { .cs-diff.cut li[aria-expanded] { padding-block: 12px; } }" in CSS
    assert 'role="button" aria-expanded="false"' in (ROOT / "web" / "learn" / "change.html").read_text(encoding="utf-8")
