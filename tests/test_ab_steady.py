"""COURSE_SOP G15, 2026-12-06 sweep (UAT.md rows 416, 417): a compare Try it keeps A and B meaning the same thing on
every pick, every pick group says what it picks, and a pick that changes what a later number means is named in the
task line.

Unit 21's Where vectors slip had A and B as keywords and vectors for three cases, then as two vector searches on two
questions in the "not" case. Unit 14's Limits that hold had two model buttons with no label, and its bill only
shows on the bigger one, which the task line never said."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
L = (ROOT / "web" / "learn" / "launch.html").read_text(encoding="utf-8")


def fn(src, name):
    a = src.index(f"function {name}(")
    ends = [i for i in (src.find("\n  function ", a + 1), src.find("\n  // ----", a + 1)) if i > 0]
    return src[a: min(ends)]


def step(src, sid):
    a = src.index(f'{{ id: "{sid}",')
    b = src.find("\n      { id: ", a + 1)
    return src[a: b if b > 0 else src.index("\n    quiz:", a)]


def test_vectors_slip_keeps_a_keywords_and_b_vectors_on_every_case():
    s = fn(V, "slips")
    # one pair of headings, used for all four cases: no case draws its own A and B
    assert s.count('<span class="ab">A</span>') == 1 and s.count('<span class="ab ab-b">B</span>') == 1
    assert '<span class="ab">A</span>Keywords</h4>' in s and '<span class="ab ab-b">B</span>Vectors</h4>' in s
    assert "Searching ${q}" in s, "every case says the question it searched"
    # the "not" case's second question sits under each list, not as a side of its own
    assert 'class="vx-also"' in s and "c.other" in s
    assert "The cases side by side" in s and 'class="ls-table vx-cmp"' in s
    assert 'role="group" aria-label="Cases"' in s


def test_vectors_slip_task_line_says_what_a_and_b_are():
    st = step(V, "slip")
    assert "<b>A</b> searches by keywords, <b>B</b> by vectors, the same question each time" in st
    assert "The table keeps every case you pick" in st
    # the not case's difference still compares the two questions' closeness, with both sides named for what they are
    d = s_not()
    assert "<b>A</b> ${sameK ? `gives the very same list" in d and "<b>B</b>" in d


def s_not():
    s = fn(V, "slips")
    return s[s.index("neither tells them apart"):][:400]


def test_launch_limits_says_the_model_once():
    # Option B (2026-12-06, row 432): no model pick; the lab says once what every message runs on and costs.
    sp = fn(L, "spend")
    assert "data-m=" not in sp
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp
