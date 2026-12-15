"""Unit 21, lesson 5 (How hybrid search merges, once Fuse two lists): one question, two chunks, two ways (2026-12-15, COURSE_SOP E20, UAT row 642,
scripts/uat/vectors_fuse_two.py). The owner didn't follow it twice: as five cards of small print, then as two lists
of 10 bars, a merged list of 5 and a key, three questions deep. The point lives in two chunks, so the Try it shows those.
Run: uv run pytest -q tests/test_vectors_fuse.py
"""
import json
import re
from pathlib import Path

from agent.vectors import CUTOFF, RRF_K

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
FUSE = SRC[SRC.index("// ---- 5. fuse the two lists"): SRC.index("// ---- 6. measure it")]
LESSON = SRC[SRC.index('id: "fuse"'): SRC.index('id: "measure"')]
REC = json.loads((ROOT / "workshop" / "vectors_recorded.json").read_text(encoding="utf-8"))
Q = re.search(r'const FUSE = \{ q: "([^"]+)"', FUSE).group(1)
CHUNKS = re.findall(r'\{ name: "([^"]+)", section: "([^"]+)"(, right: true)? \}', FUSE)


def lists():
    r = REC[f'search|{{"k": 20, "q": "{Q}"}}']
    return {"keywords": r["keywords"], "vectors": [h for h in r["vectors"] if h["score"] >= CUTOFF]}


def at(name, section):
    L = lists()[name]
    i = next(i for i, h in enumerate(L) if h["section"] == section)
    return i + 1, round(L[i]["score"], 2), len(L)


def test_one_question_and_the_two_chunks_that_tell_the_story():
    assert Q == "how long do I have to send it back"
    assert [(n, bool(r)) for n, _, r in CHUNKS] == [("Broken glass", False), ("Return window", True)], "two chunks, the second the answer"
    for gone in ("data-f=", "vx-fu-lists", "vx-fu-merge", "vx-fu-key", "reads the top 3", "foil"):
        assert gone not in FUSE, f"cut: {gone}"
    for part in ('class="vx-fu-t"', 'scope="row"', 'aria-label="Ways to merge"', ">Add the scores<", ">Add the places<",
                 'The ${places ? "lower" : "higher"} total comes first.', "reads it first"):
        assert part in FUSE, part


def test_the_recording_gives_the_places_and_scores_the_page_and_note_quote():
    (_, glass, _), (_, ret, _) = CHUNKS
    assert at("keywords", glass)[:2] == (1, 7.12) and at("vectors", glass)[:2] == (12, 0.69)
    assert at("keywords", ret)[:2] == (4, 5.01) and at("vectors", ret)[:2] == (2, 0.73)
    assert at("keywords", glass)[2] == at("vectors", glass)[2] == 20, "of 20 in both lists"
    assert "The return window, 4th and 2nd, beats broken glass, 1st in one list and 12th in the other" in LESSON


def test_each_way_puts_the_chunk_first_the_task_and_lines_say():
    (_, glass, _), (_, ret, _) = CHUNKS
    g, r = [(at("keywords", s), at("vectors", s)) for s in (glass, ret)]
    assert round(g[0][1] + g[1][1], 2) == 7.81 and round(r[0][1] + r[1][1], 2) == 5.74, "the sums the page writes"
    assert g[0][1] + g[1][1] > r[0][1] + r[1][1], "adding the scores: broken glass first"
    assert r[0][0] + r[1][0] == 6 < g[0][0] + g[1][0] == 13, "adding the places: the return window first"
    assert "Adding the scores puts broken glass first. Adding the places puts the return window first." in LESSON


def test_the_note_is_right_that_penny_s_fusion_gives_the_same_order():
    (_, glass, _), (_, ret, _) = CHUNKS
    rrf = lambda s: sum(1 / (RRF_K + at(n, s)[0]) for n in ("keywords", "vectors"))
    assert rrf(ret) > rrf(glass), "reciprocal rank fusion agrees with adding the places"
    assert "reciprocal rank fusion</b> adds 1 ÷ (${S.rrf_k} + place) from each list, and gives the same order here" in LESSON


def test_the_task_needs_both_ways_and_keeps_the_saved_name():
    assert 'data-way="ranks"' in FUSE and '(e.ways || []).includes("ranks")' in LESSON, "the places keep the saved name ranks"
    assert '(e.ways || []).includes("scores")' in LESSON
    assert 'do: "Add up the two chunks each way. Which one does Penny read first?"' in LESSON


def test_a_press_redraws_only_the_result_so_focus_stays():
    """The table and buttons are drawn once; a press fills the result and sets aria-pressed."""
    result = FUSE[FUSE.index("const result = "): FUSE.index("const load = ")]
    assert "el.innerHTML" not in result and 'querySelector(".vx-fu-out").innerHTML' in result
    assert 'setAttribute("aria-pressed"' in result
