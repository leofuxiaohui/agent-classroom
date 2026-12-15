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
    assert s.count('"ab" : "ab ab-b"') == 1 and 'side("A", "Keywords"' in s and 'side("B", "Vectors"' in s
    assert "Searching “${esc(c.a)}”, then “${esc(c.b)}”" in s, "every case says both questions it searched"
    assert "The cases side by side" in s and 'class="ls-table vx-cmp"' in s
    assert 'role="group" aria-label="Cases"' in s


def test_vectors_slip_task_line_says_what_a_and_b_are():
    st = step(V, "slip")
    assert "<b>A</b> searches by keywords, <b>B</b> by vectors, a question and then the same question with one thing changed" in st
    assert "The table keeps every case you pick" in st


def test_vectors_slip_cases_are_twins_read_as_bars_and_words():
    # COURSE_SOP E19 (2026-12-14): each case changes one exact thing; each side's two scores are bars on its own
    # scale with what moved said in words, never a ratio the student works out
    s = V[V.index("// ---- 4. where vectors slip"):V.index("// ---- 5. fuse")]
    for a, b in (("what does E2 mean", "what does E3 mean"), ("is the CP-T200 safe", "is the CP-T300 safe"),
                 ("can I return an unused item", "can I return a used item")):
        assert f'a: "{a}", b: "{b}"' in s
    assert "Fell by half: it notices" in s and "Barely moved" in s and "it can't tell them apart" in s
    assert "times its second" not in s and "top3(" not in s


def test_launch_limits_says_the_model_once():
    # Option B (2026-12-06, row 432): no model pick; the lab says once what every message runs on and costs.
    sp = fn(L, "spend")
    assert "data-m=" not in sp
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp
