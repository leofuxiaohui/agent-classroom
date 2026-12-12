"""Papercuts on five workshop pages: Glossary, Certificate, Review, Traces and Monitor (UAT row 524,
scripts/uat/workshop_papercuts.py checks them in a browser).

Two were bugs: on a phone a Review deep link (?id=) scrolled the locked page under its lock card, so only the blur
showed; and the Glossary missed Unit 24, so its words wore a Setup tag and kept "(Unit 24)" in the sentence.
Run: uv run pytest -q tests/test_workshop_papercuts.py
"""
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent


def read(*parts: str) -> str:
    return (ROOT / "web" / Path(*parts)).read_text(encoding="utf-8")


def test_the_last_unit_gets_its_glossary_chip():
    units = server._units()
    last = len(units) - 1
    words = {w["word"]: w for w in server._glossary()}
    tagged = [w for w in words.values() if w["unit"] and w["unit"]["n"] == last]
    assert tagged, f"no glossary word links Unit {last}, the course's last unit"
    for w in tagged:
        assert f"(Unit {last})" not in w["meaning"]


def test_inline_code_before_a_stop_gets_no_gap():
    tight = [w for w in server._glossary() if 'class="gl-tight"' in w["meaning"]]
    assert tight, "some meaning ends a sentence on inline code"
    assert all(re.search(r'<code class="gl-tight">[^<]*</code>[.,;:!?)]', w["meaning"]) for w in tight)
    assert re.search(r"code\.gl-tight \{[^}]*padding-right: 1px", read("glossary.html"))


def test_glossary_letters_are_one_row_in_the_sticky_bar():  # row 539: on a phone, one row you swipe, none left alone
    page = read("glossary.html")
    assert "grid-template-columns: repeat(var(--n, 26), minmax(0, 1fr))" in page
    bar = re.search(r'<div class="gl-bar" role="search">(.*?)</div>', page, re.S).group(1)
    assert 'id="gl-az"' in bar, "the A to Z sits in the sticky bar, so it stays in view"
    phone = page[page.index("@media (max-width: 860px)"):]
    assert re.search(r"\.gl-az \{ display: flex; overflow-x: auto;", phone)


def test_glossary_words_share_one_card_per_letter():  # row 539
    page = read("glossary.html")
    assert re.search(r"\.gl-list \{[^}]*background: #fff; border: 1px solid var\(--line\)", page)
    assert re.search(r"\.gl-item \{[^}]*border-top: 1px solid var\(--line\)", page)
    assert ".gl-item:first-child { border-top: 0; }" in page


def test_glossary_says_how_to_get_back_to_the_blog():  # row 539: it wears the course's shell, not the blog's
    page = read("glossary.html")
    assert '<a class="gl-back" id="gl-back" href="/blog" hidden></a>' in page
    for to in ('"the blog"', '"the post"', '"About me"'):
        assert to in page
    assert "r.origin !== location.origin" in page


def test_the_lock_card_cant_be_scrolled_out_of_view():
    css = read("style.css")
    rule = re.search(r"main\.is-later \{[^}]*\}", css).group(0)
    assert "overflow: clip" in rule, "hidden can be scrolled by a script; clip can't"
    review = read("review.html")
    assert '!document.querySelector("main.is-later")' in review


def test_review_words():
    review = read("review.html")
    assert "labelled" not in re.sub(r"\.labelled\b", "", review), "the words on the page say labeled (the API's field keeps its name)"
    assert 'placeholder="For example:' in review or "For example: started the return" in review
    assert ".rv-label.rv-more::before" in read("style.css")


def test_advanced_card_counts_its_own_units():
    cert = read("certificate.html")
    assert 'const own = t.key === "advanced" ? grow : t.units' in cert
    assert "${done} of ${own.length} done" in cert
    assert "more stamps" not in cert and cert.count("adds ${grow.length} more units for builders.") == 2
    assert "align-items: stretch" in cert and ".ct-tier small .nw { white-space: nowrap; }" in cert
    assert ".ct-tier small .nw { display: block; } .ct-tier small .ct-dot { display: none; }" in cert  # phone: no line opening on "·"


def test_traces_one_chip_per_tool_and_one_answered():
    tr = read("traces.html")
    assert "×${k}" in tr
    assert '${t.outcome === "answered" ? "" :' in tr
    assert '.tr-ids summary::before { content: "▸ "; }' in read("style.css")


def test_monitor_tiles_and_pills_read_plainly():
    mon, css = read("monitor.html"), read("style.css")
    assert "LLM_PRICE_IN/OUT" not in mon
    assert "</b> over the " in mon
    assert ".mn-tiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));" in css


def test_title_icon_padding_goes_around_the_glyph():
    css = read("style.css")
    rule = re.search(r"\.page-head h1 \.ico \{[^}]*\}", css).group(0)
    assert "box-sizing: content-box" in rule, "border-box puts the padding inside the 24px and shrinks the glyph to 10px"
