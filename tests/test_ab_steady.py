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
    # one pair of headings, used for all three cases: no case draws its own A and B
    assert 'keeps("A", "Keywords"' in s and 'keeps("B", "Vectors"' in s and s.count("keeps(") == 2
    # one list: every case stays, one under the other, in place of a table (G15)
    assert 'class="vx-sl"' in s and "ls-pick" not in s and "<table" not in s


def test_vectors_slip_task_line_says_what_a_and_b_are():
    st = step(V, "slip")
    assert "<b>A</b> searches by keywords, <b>B</b> by vectors. Change one thing in each question: how much of its score does each search keep?" in st


def test_vectors_slip_cases_are_twins_on_one_scale():
    # COURSE_SOP E19 (2026-12-15): each case changes one exact thing; both searches sit on one scale (the share of the
    # first question's score the changed one keeps), one bar each with a verdict in words, never two scales or a ratio
    s = V[V.index("// ---- 4. where vectors slip"):V.index("// ---- 5. fuse")]
    for a, b in (("what does E2 mean", "what does E3 mean"), ("is the CP-T200 safe", "is the CP-T300 safe"),
                 ("can I return an unused item", "can I return a used item")):
        assert f'a: "{a}", b: "{b}"' in s
    assert "✓ It notices" in s and "✗ It barely notices" in s and "✗ It can't tell them apart" in s
    assert "b.score / a.score" in s and "KMAX" not in s and "vx-tw" not in s
    assert "Change ${esc(c.ka)} → ${esc(c.kb)}" in s, "the press is the change"


def test_launch_limits_says_the_model_once():
    # Option B (2026-12-06, row 432): no model pick; the lab says once what every message runs on and costs.
    sp = fn(L, "spend")
    assert "data-m=" not in sp
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp
