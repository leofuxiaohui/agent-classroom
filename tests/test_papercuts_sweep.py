"""Papercuts from the second whole-site sweep, every lesson's Try it run on a laptop and a phone (UAT row 313,
scripts/uat/papercuts_sweep.py checks them in a browser).

Each was seen on the site: a tool's JSON in Play the turn pushing the page sideways, an open code peek widening a
card in tools#least, taps under 44 points on a touch screen, commands breaking mid-flag, tables squeezed to a word
a line on a phone, Back looking like Next in loop#walk, a boss card naming an eval run by its file name, an alert's
number wrapping away from its line on /monitor, and the Traces search box cutting its own placeholder off.
"""
import re
from pathlib import Path

from workshop import progress

ROOT = Path(__file__).resolve().parent.parent


def read(*parts: str) -> str:
    return (ROOT / "web" / Path(*parts)).read_text(encoding="utf-8")


def touch_block() -> str:
    css = read("style.css")
    start = css.index("/* ---- touch screens: everything you tap is at least 44 by 44 points ---- */")
    return css[start:css.index("/* A phone with a notch", start)]


def test_a_tool_s_json_wraps_inside_its_bubble():
    assert ".ls-msg.tool p { overflow-wrap: anywhere; }" in read("style.css")


def test_other_bubbles_keep_their_words_whole():
    # Any overflow-wrap on every bubble split a word beside a floated tag instead of moving it below: on a phone the
    # system bubble read "(th / e system prompt)". Only the tool's JSON may break inside a word.
    css = read("style.css")
    assert ".ls-msg p { margin: 0; white-space: pre-wrap; }" in css
    assert not re.search(r"\.ls-msg p \{[^}]*overflow-wrap", css)


def test_a_plan_card_never_grows_wider_than_its_column():
    assert ".pl-cards > li { min-width: 0; }" in read("style.css")


def code_peek_touch() -> str:
    """The touch rules for the code chip and peek, which sit after the peek's own styles."""
    css = read("style.css")
    start = css.index("/* Touch: the code chip and the peek's buttons get 44 points.")
    return css[start:css.index("\n}\n", start) + 2]


def test_every_small_target_gets_44_points_on_touch():
    block = touch_block()
    for sel in (".du-asks button", ".ls-pick button", ".mt-strip .mt-go", ".pg-msgs > button", "button.ag-ring",
                ".wf-row", ".ls-row button", ".side-brand", ".ls-peek > summary", ".page-how summary"):
        assert sel in block, sel
    # Targets inside a line of text get an invisible 44-point area, so the words around them don't move.
    assert re.search(r"\.ls-link::after, \.du-why a::after, \.ls-more::after \{[^}]*height: 44px", block)
    peek = code_peek_touch()
    assert peek.startswith("/* Touch") and "@media (pointer: coarse) {" in peek
    for rule in (".cp-chip { position: relative; }", ".cp-chip::after {", ".cp-head button {", ".cp-act {"):
        assert rule in peek, rule
    # A laptop keeps the smaller buttons: none of this is outside a touch block.
    assert read("style.css").count(".cp-chip::after") == 1


def test_a_chip_s_name_sits_over_the_tap_area_of_the_chip_below():
    # Two chips on lines one under the other (Unit 14's cases.yaml, then run_evals.py): the lower chip's 44-point area
    # reached over the upper one, so a tap on cases.yaml opened run_evals.py (UAT row 358). Names over areas, always.
    peek = code_peek_touch()
    assert re.search(r"\.cp-chip::after \{[^}]*z-index: 1;", peek)
    assert ".cp-chip > * { position: relative; z-index: 2; }" in peek


def test_the_code_peek_s_touch_sizes_come_after_its_all_unset():
    # .cp-chip, .cp-head button and .cp-act start with all: unset. Touch sizes set before them were wiped: the chip lost
    # position: relative (its tap area floated off), and the x and Copy path (since cut) stayed at 26 and 30 points.
    css = read("style.css")
    at = css.index("/* Touch: the code chip and the peek's buttons get 44 points.")
    for unset in (".cp-chip { all: unset;", ".cp-head button { all: unset;", ".cp-act { all: unset;"):
        assert css.index(unset) < at, unset
    assert ".cp-head button" not in touch_block() and ".cp-act" not in touch_block()


def test_a_tap_area_never_reaches_past_its_target_s_sides():
    # left: -2px / right: -2px on a chip at the end of a line pushed a 390 phone 2 points sideways.
    for css in (touch_block(), code_peek_touch()):
        for rule in re.findall(r"::after \{[^}]*\}", css):
            assert "inset: 50% 0 auto" in rule, rule
            assert not re.search(r"\b(left|right): -", rule), rule


def test_a_command_breaks_only_between_its_words():
    js = read("learn", "code.js")
    keep = js[js.index("function keep(c)"):js.index("async function scan(root)")]
    assert 'class="cp-nb"' in keep and "esc(w)" in keep, "each word is its own span, escaped"
    assert "\\u2011" not in js and "‑" not in js, "no non-breaking hyphens: copying must give the real command"
    assert "keep(c)" in js[js.index("async function scan(root)"):]
    assert ".cp-nb { white-space: nowrap; }" in read("style.css")


def test_two_tables_stack_on_a_phone_with_their_column_names():
    css = read("style.css")
    assert "@media (max-width: 560px) {\n  .ls-stack, .ls-stack tbody, .ls-stack tr { display: block; }" in css
    assert "content: attr(data-th)" in css
    # 2026-12-10: Unit 10's Kinds of check table became Fix or test?, a three-question path, so Monitor's is the one left
    # here; launch.html's limits table stacks the same way.
    for page, cols in ((read("monitor.html"), ("Watches", "Line")),
                       (read("learn", "launch.html"), ("It stops",))):
        assert "ls-stack" in page
        for c in cols:
            assert f'data-th="{c}"' in page, c


def test_back_in_walk_the_loop_is_the_quiet_button():
    loop = read("learn", "loop.html")
    # The step-through and its Back button were cut on 2026-12-07 (row 449); the quiet-button rule stays for the rest.
    assert 'data-w="-1"' not in loop
    assert 'style="background:var(--card)' not in loop
    assert ".ls-row button.ls-sec" in read("style.css")
    assert ":where([data-skin]) .ls-row button.ls-sec {" in read("skins.css"), "the skins make every .ls-row button green"


def test_an_eval_run_is_named_by_its_date():
    assert progress.run_name("20261124-005137.json") == "the run on Nov 24"
    assert progress.run_name("20261103-140501.json", time=True) == "the run on Nov 3 at 14:05"
    assert progress.run_name("my-run.json") == "my-run.json"
    assert progress.run_name("20261399-000000.json") == "20261399-000000.json"


def test_no_progress_message_shows_a_bare_file_name():
    src = (ROOT / "workshop" / "progress.py").read_text(encoding="utf-8")
    assert "({name})" not in src and "({failed_at})" not in src


def test_a_boss_card_names_its_run_by_date(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(progress, "RESULTS_DIR", tmp_path)
    cid = progress.boss_ids()[0]
    (tmp_path / "20261124-005137.json").write_text(json.dumps({"results": []}), encoding="utf-8")
    monkeypatch.setattr(progress, "_runs", lambda r, c: [False, False, False] if c == cid else [])
    assert progress.bosses()[cid].detail == "Last try: 0 of 3 (the run on Nov 24). You need 3 of 3."


def test_an_alert_keeps_its_number_beside_its_line():
    mon = read("monitor.html")
    assert "<b>${show(top)}</b> over the " in mon and "<small>line:" not in mon
    css = read("style.css")
    assert re.search(r"\.mn-pill \{[^}]*white-space: nowrap", css)
    assert re.search(r"\.mn-alerts ul \{[^}]*list-style: none", css)
    # On a wide laptop the pill follows its words: pushed to the far edge it sat 600 points from what it measures.
    assert ".mn-alerts li > a { flex: 0 1 auto; min-width: 0; }" in css
    assert not re.search(r"\.mn-pill \{[^}]*margin-left: auto", css)


def test_the_traces_search_fits_its_box():
    assert 'placeholder="Search traces"' in read("traces.html")
