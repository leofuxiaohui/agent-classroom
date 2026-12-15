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
    # one pair of headings for each question's card: no card names A or B anything else
    assert 'codes("A", "Keywords"' in s and 'codes("B", "Vectors"' in s
    assert 'flip("A", "Keywords"' in s and 'flip("B", "Vectors"' in s
    # one list: every card stays, one under the other, in place of a table (G15)
    assert 'class="vx-sl"' in s and "ls-pick" not in s and "<table" not in s


def test_vectors_slip_task_line_says_what_a_and_b_are():
    st = step(V, "slip")
    assert "<b>A</b> searches by keywords, <b>B</b> by vectors. Press each question: which search tells the two apart?" in st


def test_vectors_slip_shows_the_answer_next_to_its_near_twin():
    # COURSE_SOP E19 (2026-12-15, Option A): one question, "what does E2 mean", and the two chunks it could pick, E2
    # and E1, a bar each on each search's own scale, so the gap is the lesson; the "not" says, a line a search, whether
    # the first chunk and score move. Never a ratio between two questions' scores, and no CP-T300 twin.
    s = V[V.index("// ---- 4. where vectors slip"):V.index("// ---- 5. fuse")]
    assert 'q: "what does E2 mean"' in s and 'q: "can I return an unused item", b: "can I return a used item"' in s
    assert 'code: "E2"' in s and 'code: "E1"' in s
    assert "✓ Tells them apart" in s and "✗ Nearly a tie" in s and "✗ Doesn't notice" in s
    assert "b.score / a.score" not in s and "T300" not in s and "E3" not in s
    st = step(V, "slip")
    assert "The air fryer guide explains two codes, E1 and E2." in st and "model number" not in st


def test_launch_limits_says_the_model_once():
    # Option B (2026-12-06, row 432): no model pick; the lab says once what every message runs on and costs.
    sp = fn(L, "spend")
    assert "data-m=" not in sp
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp
