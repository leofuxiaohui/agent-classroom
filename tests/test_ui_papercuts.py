"""Papercuts from the whole-site UI review (UAT row 260, scripts/uat/ui_papercuts.py checks them in a browser).

Each was seen on the live site: a lock card whose "to go" disagreed with the unit it named, the Final check pill's
flag white on pale yellow, "question" in the lesson header at 18px among 12px words, the Help desk asking for
/static/art/%3F.svg, the Help desk's phone switch showing through its lock card, Value's Next link skipping two
units, and the course's copy still counting three Grow units when there are five.
"""
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
FACES = (ROOT / "web" / "faces.js").read_text(encoding="utf-8")
SKINS = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")


def _rule(sel):
    m = re.search(re.escape(sel) + r" \{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_the_lock_card_names_the_unit_its_count_runs_to():
    later = re.search(r"function later\(.*?\n  \}\n", XP, re.S).group(0)
    # "to go" counts the units up to `unit` (the card goes once it's done), so the pill names that unit too
    assert "units.slice(0, units.indexOf(a) + 1)" in later
    assert 'Opens after Unit ${n(a)} · ${esc(name(a))}' in later
    assert "Unlocks at" not in later and "goal" not in re.sub(r"//.*", "", later)


def test_only_a_name_like_word_asks_for_a_picture():
    assert "/^[a-z][a-z0-9-]*$/.test(file)" in FACES
    pick = re.compile(r"^[a-z][a-z0-9-]*$")
    assert pick.match("maya") and pick.match("kai-soft") and not pick.match("?") and not pick.match("")


def test_the_final_check_pill_shows_its_flag_and_a_tick_when_done():
    on = _rule(".du-steps li.quiz.on .du-n")
    assert "background: #fff" in on and "color: #b45309" in on  # not white on #fef3c7
    assert '<li class="quiz ${kind(at) === "quiz" ? "on" : quizDone() === Q ? "done" : ""}">' in JS
    assert 'kind(at) !== "quiz" && quizDone() === Q ? "✓" : window.icon("flag")' in JS
    assert ".du-steps li.quiz.done:not(.on) .du-n" in CSS
    # Soft gives the Final check an amber shadow; once done it has a done lesson's
    assert ':where([data-skin="soft"]) .du-steps li.quiz.done:not(.on) button { box-shadow: 0 3px 0 var(--edge-d); }' in SKINS


def test_the_header_question_word_is_header_size():
    assert "font: inherit" in _rule(".du-where .du-q")
    assert '<span class="du-q">question </span>' in JS


def test_the_lock_card_sits_above_sticky_parts_of_the_page():
    card = int(re.search(r"main > \.later \{[^}]*z-index: (\d+)", CSS).group(1))
    fade = int(re.search(r"main\.is-later::after \{[^}]*z-index: (\d+)", CSS).group(1))
    roles = int(re.search(r"\.hd-roles \{[^}]*z-index: (\d+)", CSS).group(1))  # the Help desk's sticky phone switch
    assert card > fade > roles


def test_titles_balance_and_python_never_wraps():
    assert "text-wrap: balance" in _rule(".du-title")
    assert "white-space: pre;" in _rule("#rs-sketch .ag-pre, #rs-seam .ag-pre, #rs-mcp .ag-pre")


def test_every_unit_s_next_link_is_the_unit_after_it():
    hrefs = [h for _, h, _ in server._units()]
    for i, h in enumerate(hrefs[:-1]):
        if not h.startswith("/learn/"):
            continue  # /agent is a page of the store, with its own way on
        f = ROOT / "web" / f"{h.strip('/')}.html"
        m = re.search(r'\bnext: \{ href: "([^"]+)"', f.read_text(encoding="utf-8"))
        assert m and m.group(1) == hrefs[i + 1], (h, m and m.group(1), hrefs[i + 1])


def test_the_copy_counts_five_grow_units():
    stale = re.compile(r"three Grow|all 19\b|Three optional units|19 units")
    files = [ROOT / "GLOSSARY.md", *sorted((ROOT / "web").glob("*.html")), *sorted((ROOT / "web" / "learn").glob("*.html"))]
    hits = [f.name for f in files if stale.search(f.read_text(encoding="utf-8"))]
    assert not hits, hits


def test_the_pages_call_grow_advanced_for_builders_not_optional():
    """The Grow units (16 to 24) are Advanced, for builders: needed for the Advanced certificate, not for Basic.
    The pages never call them optional; only the builders fold, which is about that fold, still says Optional."""
    stale = re.compile(r"an optional unit|units are optional|optional units|Grow is optional|Optional: a host|"
                       r"Optional, for builders|Optional, for the Advanced|\+\$\{extra\} optional|Advanced, optional")
    files = [*sorted((ROOT / "web").glob("*.html")), *sorted((ROOT / "web" / "learn").glob("*.html")),
             ROOT / "web" / "learn" / "lesson.js", ROOT / "README.md", ROOT / "GLOSSARY.md", ROOT / "WORKSHOP.md"]
    hits = [f"{f.name}: {m.group(0)}" for f in files for m in stale.finditer(f.read_text(encoding="utf-8"))]
    assert not hits, hits
    units = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    assert '"Grow: Advanced, for builders"' in units and "needed for the Advanced certificate, not for Basic" in units
    value = (ROOT / "web" / "learn" / "value.html").read_text(encoding="utf-8")
    assert "Nine Advanced units follow, for builders" in value and "(Unit 16 on)" in value
    assert "Optional · not needed for the certificate" in (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
