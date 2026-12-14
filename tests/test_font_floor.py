"""Course text floors (COURSE_SOP F14). A lesson's body is 15px. Words read as a sentence are 14px or more, a code or
prompt block 13px, and an eyebrow, tag, chip or name 12px. "The week, counted: your 2 notes, plus our tags for the other
151 chats" was a 12px .ls-lab, and the sweep found about 170 kinds of text like it. These hold the rules most lessons use;
scripts/uat/font_floor.py (UAT row 388) measures every lesson in a browser."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def size(selector, css=CSS):
    """The font size a rule that starts with this exact selector sets (font-size, or the size in a font shorthand)."""
    m = re.search(r"(?m)(?:^|[}\s])" + re.escape(selector) + r" \{([^}]*)\}", css)
    assert m, f"no rule for {selector}"
    body = m.group(1)
    f = re.search(r"font-size: ?([\d.]+)px", body) or re.search(r"font: ?(?:\d{3} )?([\d.]+)px", body)
    assert f, f"{selector} sets no px size"
    return float(f.group(1))


SENTENCE = [".ls-lab", ".ls-note", ".ls-peek", ".ls-msg", ".ls-row button, .ls-btn", ".ls-steps", ".du-shut-bar",
            ".ls-cards3 > li", ".cs-diff", ".cs-full", ".rt-in", ".rt-ids", ".wl-q p", ".gr-card p", ".gr-test", ".fs-labs"]
FLOOR = [".du-lbl", ".du-note > .du-lbl", ".ls-msg > span", ".ls-facts dt", ".rt-hd", ".ls-bub > small", ".ea-why", ".kn-cut"]


def test_sentences_are_14px_or_more():
    small = {s: size(s) for s in SENTENCE if size(s) < 14}
    assert not small, f"words read as a sentence are 14px or more in a lesson: {small}"


def test_answer_chips_are_14_5px():
    assert size(".ls-pick button") >= 14.5, "the answer chips are what a student taps and reads most"


def test_eyebrows_tags_and_names_are_12px_or_more():
    small = {s: size(s) for s in FLOOR if size(s) < 12}
    assert not small, f"nothing in a lesson is under 12px: {small}"


def test_code_blocks_are_13px_in_a_lesson():
    assert size(".du-card .ag-pre, .du-card .lp-code") >= 13
    assert size(".jj-ta") >= 13 and size(".lp-code") >= 13


def test_shared_parts_are_raised_only_inside_a_lesson():
    """The Agent page, Traces and Monitor share .ag-pre, .ag-ring, .wf-* and .ls-table: the floors sit under .du-card,
    so those pages keep their sizes, and a lesson's <small> doesn't shrink below its line."""
    assert size(".du-card .ag-ring, .du-card .mk, .du-card .ls-table th") >= 12
    assert size(".du-card :is(.wf-who, .wf-kind, .wf-axis, .wf-ms small)") >= 12
    assert size(".du-card :is(.wf-hint, .wf-key)") >= 14
    assert ".du-card small { font-size: inherit; }" in CSS
    assert size(".ag-pre") < 13, "the Agent page keeps its own code size"


def test_lesson_pages_keys_are_14px():
    """The keys under a figure (what each colour or mark means) are read as sentences, on every page that has one."""
    for page, sel in (("change", ".cs-grp"), ("tests", ".ft-key"), ("tests", ".gd-key"), ("vectors", ".vx-key"), ("loop", ".hv-key"),
                      ("tools", ".hv-key"), ("skills", ".hv-key"), ("fix", ".hv-key"), ("connect", ".mp-legend")):
        css = (ROOT / "web" / "learn" / f"{page}.html").read_text(encoding="utf-8")
        assert size(sel, css) >= 14, f"{page}: {sel}"


def test_larger_text_still_fits_its_boxes():
    """What the 13px code and 14.5px chips pushed out (UAT rows 263, 336, 348): the marked loop sketch keeps all its
    lines in view on a phone, the jobs sorter leaves the job 145px, and four messages' request shows without scrolling."""
    loop = (ROOT / "web" / "learn" / "loop.html").read_text(encoding="utf-8")
    assert ".du-card .lp-code:has(> mark.hv-m) { padding-inline: 6px; }" in loop
    assert "#lp-jobs .pl-card:has(> .ls-pick) > .ls-pick button { padding-inline: 9px; }" in loop
    assert re.search(r"\.ls-req \{ max-height: (\d+)px; \}", CSS) and int(re.search(r"\.ls-req \{ max-height: (\d+)px; \}", CSS).group(1)) >= 780


def test_larger_headers_and_names_still_fit_a_phone():
    """UAT rows 353 and 363: the 12px table headers pushed prove#model's models table past a phone's edge, because
    claude-sonnet-5-5 never breaks at its hyphens; and a 12px name overflowed the trace endings' 54px name column."""
    prove = (ROOT / "web" / "learn" / "prove.html").read_text(encoding="utf-8")
    # The models table moved from the Note into the run's result (web/learn/runs.js), which breaks the names the same way.
    runs = (ROOT / "web" / "learn" / "runs.js").read_text(encoding="utf-8")
    assert "<td><code>claude-<wbr>" not in prove and 'replace(/^claude-/, "claude-<wbr>")' in runs and ".sr-cmp code { overflow-wrap: anywhere" not in CSS
    # The trace's name column went with the shared chat bubble (G10): a name sits in the bubble's label, so nothing
    # narrow is left for it to overflow.
    assert ".rt-by {" not in CSS and ".ls-bub > small { display: block;" in CSS
