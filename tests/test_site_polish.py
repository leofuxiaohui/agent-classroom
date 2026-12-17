"""Papercuts the whole-site sweep found on a phone and in Dark (UAT rows 696 and 702), each kept fixed by a check
on the files. The browser half is in UAT.md, row 702."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_a_checkbox_label_keeps_its_words_in_one_box():
    # .pg-check is a flex row, so loose words and a <b> after the box become columns of their own: "Send the chat so
    # far" stood beside "with each new message" on a phone, and a tools title was squeezed to 51px on a laptop.
    found = 0
    for f in sorted((WEB / "learn").glob("*.html")):
        for rest in re.findall(r'<label class="pg-check">\s*<input[^>]*>\s*(.*?)</label>', f.read_text(encoding="utf-8"), re.S):
            found += 1
            ok = "<" not in rest or re.fullmatch(r"<span>.*</span>", rest.strip(), re.S)  # plain words are one box too
            assert ok, f"{f.name}: a checkbox's words aren't in one <span>: {rest[:80]}"
    assert found >= 2


def test_one_card_at_a_time_on_a_first_visit():
    # The store's first visit showed Kai's tour card and Penny's hello bubble at once, the hello under the card.
    widget, tour = read("web/widget.js"), read("web/tour.js")
    assert '#tour:not([hidden])' in widget, "Penny's hello must wait while a tour card is up"
    assert re.search(r'\$\("#cl-hello"\).*hidden = true', tour), "a tour card that opens hides Penny's hello"


def test_the_tour_tag_keeps_off_the_sidebar():
    # On the CRM, scrolled, the tour's arrow tag landed over the sidebar's links.
    tour = read("web/tour.js")
    avoid = re.search(r"const avoid = \[.*?\];", tour, re.S).group(0)
    assert '$("aside.side")' in avoid and "lit.some" in avoid, "the tag avoids the sidebar unless the step points into it"


def test_the_glossary_letters_say_there_are_more():
    # On a phone the A to Z is one row you swipe, and J to Z sat past the edge with nothing to say so.
    g = read("web/glossary.html")
    assert ".gl-az.gl-r { mask-image" in g and ".gl-az.gl-l { mask-image" in g
    assert 'az.addEventListener("scroll", edges' in g and re.search(r"az\.innerHTML = .*?;\s*edges\(\);", g, re.S)


def test_ink_chips_take_the_card_color_for_their_words():
    # A number in an ink circle (beyond#framework's key, change#release's habits) was white on white in Dark, 1.24 to 1: --ink turns
    # light there and a hard-coded #fff doesn't, so the words take --card, which turns with it.
    bad = []
    for f in [WEB / "style.css", *sorted((WEB / "learn").glob("*.html"))]:
        for m in re.finditer(r"background: var\(--ink\); color: #fff(?![0-9a-fA-F])", f.read_text(encoding="utf-8")):
            bad.append(f.name)
    assert not bad, f"white words on an ink chip go white on white in Dark: {bad}"


def test_colors_set_by_a_script_get_a_dark_rule():
    # A color a script sets (style="--c:...") is out of Dark's reach (workshop/dark.py turns only the colors in a
    # stylesheet), so words in it need a Dark rule of their own: change#back's version names read 2.25 to 1.
    for page, sel in (("change", ".cs-grp"), ("knowledge", ".kn-pair b")):
        assert f':where([data-skin="dark"]) {sel} {{ color: color-mix(' in read(f"web/learn/{page}.html"), (page, sel)


def test_a_lesson_table_keeps_room_for_its_first_column():
    # On a phone the first column of watch#quality's signal grid took one word a line ("Says / it's / wrong").
    assert re.search(r"@media \(max-width: 560px\) \{ \.du-card \.mn-scroll \.ls-table[^{]*:first-child \{ min-width: 7em; \} \}",
                     read("web/style.css"))


def test_the_store_tour_subline_is_short():
    # "Five quick cards with Kai" left "Kai" alone on a third line of the tour button.
    assert "Five cards with Kai" in read("server.py") and "Five quick cards" not in read("server.py")


def test_brand_words_are_a_plain_var_dark_can_turn():
    # Dark gives words in --brand, --bad or --ok a lighter shade of their own, but only when the color is the plain
    # var() (TEXT_VAR in workshop/dark.py): guardrails' test names, a color-mix of --brand, read 3.64 to 1 in Dark.
    mix = re.compile(r"(?:^|[ ;{])color: color-mix\(in srgb, var\(--(?:brand|brand-deep|bad|ok)\)")
    files = [WEB / "style.css", *sorted((WEB / "learn").glob("*.html")), *sorted(WEB.glob("*.html"))]
    bad = [f.name for f in files if mix.search(f.read_text(encoding="utf-8"))]
    assert not bad, f"a word color mixed from a brand or verdict color stays dark in Dark: {bad}"
    assert ".gt-all > summary code { color: var(--brand-deep); }" in read("web/learn/guardrails.html")
    assert '.fx-parts button.cp-act[aria-pressed="true"] { background: color-mix(in srgb, var(--brand) 10%, var(--card)); color: var(--brand-deep); }' in read("web/learn/fix.html")


def test_a_verdict_box_keeps_its_words_in_ink():
    # A box with the class ok or no takes the plain .ok/.no words (green, red): observe#send's /otlp read 4.43 to 1
    # on its code chip, and tests#draft's verdict went red on amber in Dark (4.15 to 1).
    assert ".ft-say.yes, .ft-say.no { color: var(--ink); }" in read("web/style.css")
    assert ".ob-box code { color: var(--ink); }" in read("web/learn/observe.html")


def test_the_label_in_a_trace_bar_reads_in_dark():
    # The label inside a trace bar sits on --ink, which is light in Dark: its white words read 1.24 to 1.
    css = read("web/skins.css")
    assert ':where([data-skin="dark"]) .wf-ms.inside { background: var(--ink); color: var(--sheet); }' in css
    assert ':where([data-skin="dark"]) .wf-ms.inside small { color: var(--sheet); }' in css


def test_the_lesson_list_marks_read():
    # Row 713: the done ✓ was white on light teal (2.49 to 1), the current lesson's minutes white at 85% (4.15), the ★
    # amber at 80% (2.51), the open Final check white on amber (2.15), the open Fix it white on orange (3.56) and the
    # streak 4.45. No word in the list is faded with opacity.
    css, skins = read("web/style.css"), read("web/skins.css")
    for rule in (".du-steps li.done .du-n { background: #0f766e; color: #fff; }",
                 ".du-steps li.quiz.done:not(.on) .du-n { background: #0f766e; color: #fff; }",
                 ".du-steps li.fix.done:not(.on) .du-n { background: #0f766e; color: #fff; }",
                 ".du-steps li.on small { color: #fff; }", ".du-steps li.done small { color: #0f766e; }", ".du-steps li.quiz small { color: #b45309; }",
                 ".du-steps li.quiz.on button { color: #422006;",
                 ".du-steps li.fix.on button { color: #fff; background: #c2410c; border-color: #9a3412; }",
                 ".du-core b, .du-star { color: #b45309;", ".du-steps li.on .du-star { color: #fde68a; }", ".du-corenext .du-star { color: #b45309;",
                 ".du-adots i.fixed { background: #b45309; } .du-adots i.n { background: #dc2626; }"):
        assert rule in css, rule
    assert ":where([data-skin]) .du-run { border-right-color: var(--ink); color: #8a2a00; }" in skins
    assert ":where([data-skin]) .du-steps button small { color: inherit; }" in skins
    assert ".un-star { color: #b45309;" in read("web/units.html")
    faded = re.findall(r"[^{}]*\.du-steps[^{}]*\bsmall\b[^{}]*\{[^}]*opacity:\s*\.\d", css + skins)
    assert not faded, faded


@pytest.mark.private  # reads scripts/uat/, which the public copy leaves out
def test_the_lesson_number_keeps_its_pink_by_the_owners_call():
    # The owner kept the number's white on pink in Cream paper (2.50 to 1, 2026-12-17), so the sweep lets it be,
    # and no later pass "fixes" it.
    assert "the owner's call, 2026-12-17. Leave it." in read("web/skins.css")
    assert "if (e.closest('.du-card > h2 .du-num')) continue;" in read("scripts/uat/site_sweep.py")
