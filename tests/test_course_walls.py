"""The four Try it walls the audit kept finding, and a lesson that taught two ideas, fixed December 2026 (UAT row 512;
scripts/uat/course_walls.py checks them in a browser, scripts/uat/try_it_audit.py measures the lines). The user picked
each fix from a Before vs After (scripts/uat/course_walls_before_after.py): guardrails#tests quoted three replies whole,
knowledge#misses said on load what to spot, fix#page spelled its section out three times, connect#framework explained
what its marks already show, and vectors#fresh had two Try its for two ideas (F18; both are in vectors#design now).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web" / "learn"


def page(name):
    return (WEB / f"{name}.html").read_text(encoding="utf-8")


def lesson(name, sid):
    s = page(name)
    start = s.index(f'{{ id: "{sid}"')
    nxt = re.compile(r'\n      \{ id: "|\n    \],\n    quiz:').search(s, start + 10)
    return s[start:nxt.start()]


def test_a_recorded_reply_is_one_line_with_show_all():
    g = page("guardrails")
    assert '<div class="gt-said">${Lesson.clip(`“${said}”`, 34)}</div>' in g
    assert '<p class="gt-said">' not in g, "the reply quoted whole is back"


def test_why_it_missed_waits_behind_one_press():
    k = page("knowledge")
    fold = k.index('Lesson.foldBtn("#ms-out .kn-whyis", "Why didn\'t it make the top 3?"')
    box = k.index('<div class="kn-whyis" hidden><div class="kn-pair">', fold)
    assert box > fold
    assert k.index('<p class="kn-say">', box) > box, "the paragraph under the picture waits in the fold too"


def test_the_missing_page_says_its_task_once():
    """One press since the 2026-12-09 review (UAT row 545): Add the section and search again saves the section into your
    copy and searches before and after. The section shows once, to read, with no Copy chip, and the box folds away."""
    f = lesson("fix", "page")
    do = re.search(r"do: `([^`]*)`", f).group(1)
    assert do == "Press <b>Add the section and search again</b>. What moves to the top, and why?"
    assert "wrong item" not in do and "Save" not in do, "the section is on the page: the task line doesn't spell it out again"
    assert "say:" not in f, "no Copy chip: the press adds the section"
    html = page("fix")
    box = html[html.index("function pageBox"):html.index("const chipHtml")]
    assert "Add the section and search again" in box and "Edit the article yourself" in box and '<div id="fx-art" hidden>' in box
    assert "Today" in box and "With your section" in box
    progress = (ROOT / "workshop" / "progress.py").read_text(encoding="utf-8")
    assert 'Check("todo", "The search doesn\'t find a \\"wrong item\\" section yet.")' in progress
    # the page's check for a section is the same word the day 2 check reads
    assert '"damaged-or-missing-items", "wrong")' in progress and "const HAS = /^##[^\\n]*wrong item/im" in html
    # a reload after the press kept only With your section, so the cold read lost the before and after: Today is kept
    # in this browser (a private window that refuses storage gets the note instead), and the score says what it means
    assert "let first = kept();" in box and "keep(hits);" in box
    keep = html[html.index("const KEEP"):html.index("function pageBox")]
    assert keep.count("try {") == 2, "every localStorage access is wrapped: it can throw"
    assert "A higher score is a closer match" in box


def test_each_framework_part_says_one_line_the_marks_dont():
    c = page("beyond")
    says = re.findall(r'says: "([^"]*)"', c[c.index("const FWCODE"):c.index("const FW_FIRST")])
    assert len(says) == 4
    for s in says:
        assert len(re.sub(r"<[^>]+>", "", s)) <= 130, f"one line under the code: {s}"
        assert "is the whole loop" not in s


def test_keep_it_fresh_and_when_it_grows_are_now_one_design_lesson():
    """vectors#fresh had two Try its for two ideas (F18), so it split in two. Then the RAG deepening (2026-12-08, UAT
    row 529) folded both into Design for a customer: a need per row, each way with what it costs."""
    v = page("vectors")
    ids = re.findall(r'^      \{ id: "(\w+)"', v[v.index("steps: ["):v.index("quiz: [")], re.M)
    assert ids[-3:] == ["rerank", "members", "design"], ids  # Prompt, RAG or fine-tune? is folded into Design (2026-12-11)
    assert 'fresh: "design", grow: "design", choose: "design"' in v, "old links to #fresh, #grow and #choose land on Design"
    assert "Fine-tuning shapes how she answers" in lesson("vectors", "design"), "what #choose taught is a Note bullet"
    assert "const FITS" not in v and "function sorter(" not in v and "vx-choose" not in v, "its sorter went with it"
    design = lesson("vectors", "design")
    assert "lab: {" in design and "lab: [" not in design, "Design has one Try it"
    assert 'id="vx-design"' in design and "idea:" in design and "check:" in design and "note:" in design
    needs = v[v.index("const NEEDS"):v.index("function design")]
    assert "Edited every day" in needs and "A million documents" in needs, "what fresh and grow taught is a row each"
    q = re.search(r"options: \[([^\]]*)\], answer: (\d)", design)
    options = re.findall(r'"([^"]*)"', q.group(1))
    right = options[int(q.group(2))]
    assert len(right) < max(len(o) for o in options), "the right answer isn't the longest"