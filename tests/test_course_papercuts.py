"""Papercuts from the course-wide UI review, December 2026 (UAT row 511; scripts/uat/course_papercuts.py checks them
in a browser). Each was seen on the live page: Kai linking you to the page you were on, a check's question ending on
one word on a phone, the Agent page's second heading styled unlike the first and third, a span name broken mid-word
("search_help_cent / er"), counts wrapping in a takeaway table, a sideways table with nothing to say it scrolls,
labels squeezed to three lines, an off-scale font size and a Try it that said its task twice.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
CSS = (WEB / "style.css").read_text(encoding="utf-8")


def read(p):
    return (WEB / p).read_text(encoding="utf-8")


def _rule(text, sel):
    m = re.search(re.escape(sel) + r" \{([^}]*)\}", text)
    assert m, sel
    return m.group(1)


def test_kai_doesnt_send_you_to_the_page_you_are_on():
    kai = read("kai.js")
    same = kai.index('open.href.split("#")[0] === path()')
    pick = kai.index("Pick up where you left off")
    assert same < pick, "the same-page branch must come before the pick-up link"
    assert "You're in **Unit ${open.n}" in kai[same:pick]


def test_a_check_question_has_no_one_word_last_line():
    assert "text-wrap: pretty" in _rule(CSS, ".du-q")


def test_the_agent_page_numbered_headings_match():
    agent = read("agent.html")
    assert '<h3>2. Follow one message through every part</h3>' in agent
    assert "ag-eyebrow" not in agent


def test_a_span_name_breaks_after_an_underscore_not_mid_word():
    assert 'esc(s.name).replace(/([_.])/g, "$1<wbr>")' in read("waterfall.js")
    # Kai's "ask about this row" reads the name back whole, not "search_ help_ center"
    assert '.wf-name").childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(""))' in read("learn/ask.js")


def test_the_model_table_keeps_its_costs_on_one_line():
    # Unit 17's models side by side moved from the Takeaway into the Try it, with your run as a row (web/learn/runs.js)
    assert "compare: {" in read("learn/prove.html") and 'class="sr-cmp"' in read("learn/runs.js")
    assert "white-space: nowrap" in _rule(CSS, ".sr-cmp td:last-child, .sr-cmp th:last-child")


def test_a_lesson_table_that_scrolls_sideways_shows_a_shadow():
    rule = _rule(CSS, ".du-card .mn-scroll")
    assert rule.count("no-repeat local") == 2 and rule.count("no-repeat scroll") == 2


def test_squeezed_labels_get_room():
    assert ".fx-send tbody th { width: 58%; }" in read("learn/prompt.html")
    assert ".jj-abt th[scope=col] { white-space: nowrap; }" in read("learn/judge.html")
    assert "white-space: nowrap" in _rule(read("learn/change.html"), ".cs-kpis div > span")


def test_voice_stats_sit_on_the_type_scale():
    assert "font-size: 14px" in _rule(CSS, ".vo-stats")


def test_the_spoken_turn_says_press_next_once():
    voice = read("learn/voice.html")
    assert "Press Next to follow one spoken turn through all three stages." in voice
    assert "to follow one spoken turn.</p>" not in voice
