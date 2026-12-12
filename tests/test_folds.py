"""Fewer walls on the lesson pages: code folds away for builders, and tables and long lists become cards a beginner can
scan. No browser here, so these read the pages; UAT.md row 144 checks the look on a laptop and a phone.
Run: uv run pytest -q tests/test_folds.py
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"


def lesson(unit: str, lesson_id: str) -> str:
    src = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
    return src.split(f'{{ id: "{lesson_id}"', 1)[1].split("\n      { id: ", 1)[0]


def test_unit_4_folds_the_add_to_cart_code_and_says_what_to_try():
    body = lesson("tools", "changes")
    # The snippet sits in a file box, so it gets the file bar with its line and View on GitHub (COURSE_SOP F24).
    assert ('<details class="ls-peek ls-code"><summary>Show the code (for builders)</summary>'
            '<div class="cp-file" data-file="agent/tools.py" data-name="add_to_cart"><pre class="ag-pre">${esc(byName.add_to_cart') in body
    # The store's chat, with the message ready to open there or copy (lesson.js SAY).
    assert 'say: { at: "/shop", items: ["Please add 12 ' in body and "12 kettles" in body


def test_unit_6_shows_one_rule_card_at_a_time_picked_by_pills():
    # Eight cards at once was a wall to read: a pill per rule, and the card for the one you picked. Ask vs. enforce
    # shows only Returns, the rule Sam pushed on; the pills for all of them, and the two gaps, are in Gaps and tests.
    body = lesson("guardrails", "pairs")
    assert '<div class="gr-one">${ruleCard(A.guardrails[SAM])}</div>' in body and 'data-g="${i}"' not in body
    assert "<table" not in body and "gr-cards" not in body
    gaps = lesson("guardrails", "tests")
    assert 'data-g="${i}"' in gaps and 'data-gap="${i}"' in gaps and "gapCard(GAPS[" in gaps and "<table" not in gaps
    page = (ROOT / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
    card = page.split("const ruleCard = (g) =>", 1)[1].split(";\n", 1)[0]
    assert 'class="gr-asks"' in card and 'class="gr-makes"' in card
    assert 'g.where === "check_return()"' in page


def test_unit_13_shows_the_release_habits_as_numbered_chips():
    # Three phase blocks until 2026-12-07; now one row of six numbered chips (row 448).
    body = lesson("change", "release")
    assert 'class="rl-phase"' not in body and '<ol class="cs-habits">' in body
    assert "nw-list" not in body


def test_the_cards_have_their_styles_and_go_to_one_column_on_a_phone():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".gr-one {" in css and ".gr-cards" not in css
    assert ".rl-flow {" in css and "@media (max-width: 560px) { .rl-phase { grid-template-columns: 1fr; } }" in css


# ---- "How it works (for builders)": a lesson's optional fold --------------------------------------------------------
# A lesson can carry `builders: { what, html, open }`: how the code does what the lesson just taught. It's optional, so
# the Basic certificate can't depend on it: its words aren't timed, Kai doesn't index them, and no check asks about a
# term only the fold names.
FILES = sorted(LEARN.glob("*.html"))


def _braced(src: str, at: int) -> str:
    """The `{ ... }` that opens at or after `at`, matched by counting braces (the lesson files keep them balanced)."""
    start, depth = src.index("{", at), 0
    for i in range(start, len(src)):
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        if not depth:
            return src[start:i + 1]
    raise AssertionError("unbalanced braces")


def folds(src: str) -> list[str]:
    return [_braced(src, m.end()) for m in re.finditer(r"\bbuilders:\s*", src)]


def test_the_engine_draws_the_fold_closed_and_says_it_is_optional():
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert '<details class="ls-peek ls-build" data-blk="For builders"><summary>▸ How it works (for builders)' in js
    assert "Optional · not needed for the certificate" in js
    assert "s.builders.open?.(fb)" in js  # its lab is built the first time someone opens it, not on every lesson
    body = js.split("function mins(st) {", 1)[1].split("\n  }", 1)[0]
    assert "builders" not in body  # the time rule reads body, do, note and idea only
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".ls-build {" in css


def test_some_lessons_have_a_fold_for_builders():
    assert sum(len(folds(p.read_text(encoding="utf-8"))) for p in FILES) >= 4  # Prompt's settings, the loop's code, a chat's trace ids, where a case lives


def test_a_fold_uses_only_its_own_keys_so_neither_time_rule_counts_it():
    for p in FILES:
        for f in folds(p.read_text(encoding="utf-8")):
            keys = set(re.findall(r"(?:^|[{,]\s*)(\w+):", f, re.M))
            assert not keys & {"body", "do", "note", "idea", "mount", "task", "check", "mins", "lab"}, (p.name, keys)
            assert not re.search(r"\bmount[:(]|\btask:|\bcheck:", f), p.name  # workshop/coach.py's regexes


TERM = re.compile(r"<(?:b|code)>([^<${}]{3,40})</(?:b|code)>")


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_no_check_asks_about_what_only_a_fold_says(path):
    src = path.read_text(encoding="utf-8")
    fs = folds(src)
    rest = src
    for f in fs:
        rest = rest.replace(f, "")
    only = {t for f in fs for t in TERM.findall(f)} - {t for t in TERM.findall(rest)}
    quiz = src.split("\n    quiz:", 1)[-1]
    asked = " ".join(re.findall(r"\b(?:q|why):\s*\"((?:[^\"\\]|\\.)*)\"", rest)) + " " + " ".join(re.findall(r"options:\s*\[([^\]]*)\]", rest)) + quiz
    hit = sorted(t for t in only if t.lower() in asked.lower())
    assert not hit, f"{path.name}: a check asks about {hit}, which only the fold for builders explains"


# ---- Phone papercuts found while simplifying Units 8 to 15 (UAT.md row 146) ----------------------------------------
@pytest.mark.parametrize("unit,n", [("errors", 1), ("watch", 1), ("launch", 1)])
def test_wide_tables_scroll_in_their_own_box_on_a_phone(unit, n):
    # A table wider than a phone sat straight in its Try it and pushed the whole page sideways.
    src = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
    # Or it stacks into a card per row with its column names (COURSE_SOP.md F3), as Unit 10's tables do.
    assert src.count('<div class="mn-scroll"><table') + src.count('<table class="ls-table ls-stack">') >= n, unit


def test_the_waterfall_kind_keeps_a_gap_before_the_step_name():
    # "MODEL CALL" filled its 74px box, so it ran into the name: "MODEL CALLcall 1".
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    rule = re.search(r"\.wf-kind \{([^}]*)\}", css).group(1)
    assert "margin-right" in rule


def test_every_waterfall_row_says_whether_the_model_or_your_code_ran_it():
    # Traces and Unit 8 tag each step with the Agent page's names: the model (it can answer differently each time) or
    # your code (the same every time), with a key above the bars. On a phone the tag sits above the name, not hidden.
    js = (ROOT / "web" / "waterfall.js").read_text(encoding="utf-8")
    assert 'const WHO = { llm: "model", context: "code", tool: "code", guardrail: "code" };' in js
    assert "The model</b> can answer differently each time" in js and "Runs in your code</b> the same way every time" in js
    assert "${KEY}<div class=\"wf-axis\">" in js and 'WHO_NAME[who]' in js  # the key on every waterfall, the tag read aloud too
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".wf-who.model { background: #f3e8ff; color: #7c3aed; } .wf-who.code { background: #ccfbf1; color: #0f766e; }" in css
    assert ".ag-ring.model, .r.model { background: #f3e8ff; color: #7c3aed; }" in css  # the same colors as the Agent page
    assert ".wf-kind { display: none; }" not in css
    trace = (LEARN / "trace.html").read_text(encoding="utf-8")
    assert 'const pill = W.pill(s.kind);' in trace and '"wf-kind " + pill' in trace  # the span card under it matches its row
