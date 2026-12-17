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
    assert 'codes("A", "Keywords", ' in s and 'codes("B", "Vectors", ' in s
    assert 'flip("A", "Keywords"' in s and 'flip("B", "Vectors"' in s
    # one list: every card stays, one under the other, in place of a table (G15)
    assert 'class="vx-sl"' in s and "ls-pick" not in s and "<table" not in s


def test_vectors_slip_task_line_says_what_a_and_b_are():
    st = step(V, "slip")
    assert "<b>A</b> searches by keywords and <b>B</b> by vectors. Press each question to see which search tells the two apart." in st


def test_vectors_slip_shows_the_answer_next_to_its_near_twin():
    # COURSE_SOP E19 (2026-12-15, Option A): one question, "my air fryer says E2" (a customer's words, 2026-12-15
    # evening), and the two chunks it could pick, E2's and E1's, quoted from the guide, a bar each on each search's own
    # scale under named columns, so the gap is the lesson; the "not" quotes each search's first chunk, with its Full
    # chunk, and a bar for each question (the owner, 2026-12-15: like the E2 card). Never a ratio between two questions'
    # scores, and no CP-T300 twin.
    s = V[V.index("// ---- 4. where vectors slip"):V.index("// ---- 5. fuse")]
    assert 'q: "my air fryer says E2"' in s and 'q: "can I return an unused item", b: "can I return a used item"' in s
    assert 'code: "E2"' in s and 'code: "E1"' in s
    assert 'says: "is a temperature sensor fault."' in s and "says: \"means the drawer isn't fully inserted.\"" in s, "each row quotes its chunk"
    assert 'codes("A", "Keywords", "BM25 score"' in s and 'codes("B", "Vectors", "Cosine similarity"' in s and "<span>Chunk</span>" in s, \
        "the columns are named for what they hold (E18): Chunk, then BM25 score or Cosine similarity"
    assert "✓ Tells them apart" in s and "✗ Nearly a tie" in s and "✗ Doesn't notice" in s
    assert 'flip("A", "Keywords", "BM25 score", c, ' in s and 'flip("B", "Vectors", "Cosine similarity", c, ' in s and "<span>Question</span>" in s, \
        "the not's columns are named too: Question, then the search's score"
    assert '"… must be unused or gently used …"' in s and "Chunk.button({ article: h.article, title: h.title, section: h.section, q: c.b })" in s, \
        "the not quotes the chunk each search puts first, and opens it"
    assert "b.score / a.score" not in s and "T300" not in s and "E3" not in s
    st = step(V, "slip")
    assert "The air fryer guide explains two codes, E1 and E2." in st and "model number" not in st


def test_launch_limits_says_the_model_once():
    # Option B (2026-12-06, row 432): no model pick; the lab says once what every message runs on and costs.
    sp = fn(L, "spend")
    assert "data-m=" not in sp
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp


def test_vectors_slip_question_keeps_keywords_ahead_and_vectors_a_tie():
    """The lesson says keywords tell E2's chunk from E1's (1.5x or more, "Tells them apart") and vectors nearly tie.
    "what does error code E2 mean" put keywords at 1.15x too, since both chunks share "error code" (2026-12-15), so an
    edit to the air fryer guide can quietly turn this into two ties: keywords are checked live and in the recording a
    basic install falls back to, vectors in the recording. Ratios, not scores: a challenge solution moves the scores
    (15.44 becomes 15.5 with every solution applied, 2026-12-15)."""
    import json
    import re
    from agent import knowledge
    q = re.search(r'id: "code", q: "([^"]+)"', V).group(1)
    pick = lambda hits, c: next(h["score"] for h in hits if re.search(rf"error code {c}\b", h["section"]))  # noqa: E731
    kw = knowledge.search(q, k=20, mode="keywords")
    assert kw[0]["section"].startswith("What does error code E2") and pick(kw, "E2") >= 1.5 * pick(kw, "E1"), "keywords must tell them apart"
    rec = json.loads((ROOT / "workshop" / "vectors_recorded.json").read_text(encoding="utf-8"))
    got = rec[f'search|{{"k": 20, "q": "{q}"}}']  # what a basic install shows (scripts/vector_examples.py records it)
    assert pick(got["keywords"], "E2") >= 1.5 * pick(got["keywords"], "E1"), "the recorded keywords tell them apart too"
    vx = got["vectors"]
    assert vx[0]["section"].startswith("What does error code E2") and pick(vx, "E2") < 1.15 * pick(vx, "E1"), "vectors nearly tie"
