"""COURSE_SOP F17, 2026-12-07 (UAT.md rows 470 to 474): the end-to-end walk of every unit on a laptop and a phone.
The course's controls look and act the same in every unit. No browser here, so these read the code; the browser side
is scripts/uat/course_e2e.py."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
ENGINE = (LEARN / "lesson.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
SKINS = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")


def unit_pages():
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(LEARN.glob("*.html"))}


def test_a_one_line_box_is_a_textarea_that_wraps_and_sends_on_enter():
    """A long sample message was cut off in an <input> on a phone. Now a one-line box whose sample doesn't fit is a
    textarea.ls-line: it wraps, tidy() grows it, and Enter (not Shift+Enter, not mid-composition) sends its form.
    scripts/uat/course_e2e.py row 471 walks every lesson for a box that still cuts its text."""
    pages = unit_pages()
    boxes = {"guardrails.html": ["ae", "rv", "sc", "tk"], "prompt.html": ["bk", "fs-q"], "knowledge.html": ["lv"],
             "loop.html": ["lv"]}
    for name, ids in boxes.items():
        for i in ids:
            assert re.search(rf'<textarea id="{re.escape(i)}"[^>]*class="[^"]*\bls-line\b', pages[name]), f"{name} #{i}"
            assert not re.search(rf'<input[^>]*id="{re.escape(i)}"', pages[name]), f"{name} #{i} is still an <input>"
    assert '<textarea id="msg-${id}" class="ls-line" rows="1"' in ENGINE
    tidy = ENGINE.split("function tidy(", 1)[1].split("\n  function ", 1)[0]
    assert 'e.key !== "Enter" || e.shiftKey || e.isComposing' in tidy and "requestSubmit()" in tidy
    assert "textarea.ls-line { display: block; margin: 0; resize: none; overflow: hidden;" in CSS
    # stacked on a phone (a column), flex: 1 sized the box from 0 and cut its second line: it keeps tidy()'s height
    stack = CSS.split("@media (max-width: 520px) {\n  /* A playground's ask row", 1)[1].split("\n}\n", 1)[0]
    assert ".ls-row:has(input, textarea) > textarea.ls-line { flex: 0 0 auto; }" in stack


def test_sliders_checkboxes_and_folds_share_one_look():
    assert ".du-card input[type=range], .du-card input[type=checkbox], .du-card input[type=radio] { accent-color: var(--brand); }" in CSS
    fold = ".du-card details:not(.ls-build, .du-answers, .kn-src)"
    assert f"{fold} > summary, .ct-post > summary {{ list-style: none;" in CSS
    assert f'{fold} > summary::after, .ct-post > summary::after {{ content: " \\25BE"' in CSS
    assert f'{fold}[open] > summary::after, .ct-post[open] > summary::after {{ content: " \\25B4"; }}' in CSS
    # the fold rule draws the ▸ itself, so no label starts with one
    assert "▸ Show the" not in (LEARN / "tools.html").read_text(encoding="utf-8")


def test_on_touch_buttons_selects_and_checkbox_rows_are_44px():
    coarse = CSS.split("@media (pointer: coarse) {\n  .du-card label:has(> input[type=checkbox])", 1)[1].split("\n}\n", 1)[0]
    assert "min-height: 44px" in coarse and ".ls-btn, select" in coarse


def test_the_phone_answer_bar_runs_edge_to_edge_in_sentence_case():
    phone = SKINS.split("/* On a phone the bar runs edge to edge", 1)[1].split("\n}\n", 1)[0]
    assert "@media (max-width: 860px)" in phone and ".du-foot { border-radius: 0; border-width: 2px 0 0;" in phone
    pick = CSS.split("  .du-pick {", 1)[1].split("}", 1)[0]
    assert "text-transform: none" in pick and "uppercase" not in pick and "font-size: 13px" in pick
    # in the final check the label is the count alone: the card already says Final check
    assert 'const pickLabel = k === "quiz" ? `Question ${at - S - F + 1} of ${Q}` : label;' in ENGINE
    assert "${pickLabel}" in ENGINE


def test_the_hello_keeps_to_one_sentence_on_a_phone():
    greet = ENGINE.split("function greet(", 1)[1].split("\n    }\n", 1)[0]
    assert greet.count('<span class="du-hello-more">') == 2
    phone = CSS.split("@media (max-width: 860px)", 1)[1]
    assert ".du-hello .du-hello-more { display: none; }" in CSS and ".du-pick .du-q" not in CSS
    assert phone


def test_the_laptop_strip_fades_only_where_more_is_hidden():
    edges = ENGINE.split("function edges()", 1)[1].split("\n    }\n", 1)[0]
    assert 'bar.classList.toggle("at-start", l.hidden); bar.classList.toggle("at-end", r.hidden);' in edges
    strip = CSS.split("@media (min-width: 861px) {\n  .du-steps { -webkit-mask-image", 1)[1].split("\n}\n", 1)[0]
    assert ".du-steps.at-start.at-end { -webkit-mask-image: none; mask-image: none; }" in strip
    assert ".du-scroll::before" in strip and "border-radius: 999px" in strip


def test_the_end_card_buttons_line_up_with_the_boxes():
    assert ".du-endnav { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; max-width: 560px;" in CSS
    assert ".du-endnav > .du-go { flex: 1 1 0;" in CSS and ".du-endnav > .du-go.gold { flex-basis: 100%; }" in CSS
    assert "@media (max-width: 600px) { .du-endnav > .du-go { flex-basis: 100%; } }" in CSS
    nxt = CSS.split(".du-next {", 1)[1].split("}", 1)[0]
    assert "width: 100%" in nxt and "max-width: 560px" in nxt


def test_layouts_that_cut_or_buried_what_they_show():
    # a numbered how-to as wide as its box; a span's reason wraps instead of being cut; Memory's summary first on a phone
    assert "ol.ls-says.ls-steps { max-width: none; }" in CSS
    ms = CSS.split(".du-card .wf-ms.after {", 1)[1].split("}", 1)[0]
    assert "white-space: normal" in ms and "text-overflow: clip" in ms and "overflow-wrap: break-word" in ms
    phone = CSS.split("@media (max-width: 700px) {\n  .du-card .wf-track {", 1)[1].split("\n}\n", 1)[0]
    assert "position: static" in phone and "left: auto !important" in phone and "max-width: none !important" in phone
    assert "@media (max-width: 760px) { #tr-box .tr-side { order: -1; } }" in CSS
    assert '<div class="tr-side"><div class="ls-lab">What gets sent</div>' in (LEARN / "memory.html").read_text(encoding="utf-8")


def test_the_certificate_and_units_pages():
    cert = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
    assert "sub: `${range(grow)} · ${grow.length} more units`" in cert
    # The cards no longer list unit names, so one can't stretch the other: they share one height (UAT row 524)
    assert ".ct-tiers { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 0 0 18px; align-items: stretch; }" in cert
    units = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    assert "@media (min-width: 1180px) { .un-you .sc-right > h2:first-child" in units


def test_the_wording_fixes():
    k = (LEARN / "knowledge.html").read_text(encoding="utf-8")
    assert k.count("My kettle's light is blinking red and it won't heat. What does that mean?") >= 2
    assert 'next: { href: "/learn/plan", label: "Put it all together" }' in (LEARN / "guardrails.html").read_text(encoding="utf-8") \
        or 'label: "Put it all together"' in (LEARN / "guardrails.html").read_text(encoding="utf-8")
    assert "with each rubric (${TIMES * 2} calls)" in (LEARN / "judge.html").read_text(encoding="utf-8")
    assert '${i ? "" : " chats"}' in (LEARN / "value.html").read_text(encoding="utf-8")
    assert "Write the 4 parts: ${count()} done. Each lesson writes one." in (LEARN / "plan.html").read_text(encoding="utf-8")
