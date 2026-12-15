"""Unit 21, lesson 5 (Fuse two lists) draws the math (2026-12-15, COURSE_SOP E20, UAT row 642,
scripts/uat/vectors_fuse_bars.py). The owner didn't follow it when the merged list was five cards with the math in
small print: the two lists being fused never showed, and the scale clash was something to work out in your head.
Run: uv run pytest -q tests/test_vectors_fuse.py
"""
import json
import re
from pathlib import Path

from agent.vectors import CUTOFF, RRF_K

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
FUSE = SRC[SRC.index("// ---- 5. fuse the two lists"): SRC.index("// ---- 6. measure it")]
REC = json.loads((ROOT / "workshop" / "vectors_recorded.json").read_text(encoding="utf-8"))
QS = re.findall(r'\{ q: "([^"]+)", article: "([^"]+)", section: "([^"]+)" \}', FUSE)


def recorded(q):
    return REC[f'search|{{"k": 20, "q": "{q}"}}']


def fused(r, way):
    """The page's fused(), in Python: vectors count only over Penny's line."""
    rows = {}
    for name, hits in (("keywords", r["keywords"]), ("vectors", [h for h in r["vectors"] if h["score"] >= CUTOFF])):
        for i, h in enumerate(hits):
            row = rows.setdefault((h["article"], h["section"]), {"section": h["section"], "total": 0.0})
            row[name] = i + 1
            row["total"] += h["score"] if way == "scores" else 1 / (RRF_K + i + 1)
    return sorted(rows.values(), key=lambda x: -x["total"])


def test_the_try_it_draws_both_lists_and_the_merge_as_stacked_bars():
    for part in ('class="vx-fu-lists"', 'data-list="${name}"', 'class="vx-fu-merge"', 'class="stack"', "reads the top 3",
                 "from keywords", "from vectors", 'class="vx-fu-say"', 'aria-label="Ways to merge"'):
        assert part in FUSE, part
    assert "vx-cards" not in FUSE and "<small>" not in FUSE, "the math is drawn, not small print"
    assert "max = ranks ? 2 * fusePts(0) : byScore[0].total" in FUSE, "every bar on screen on one scale"
    assert '<span class="sr">: keywords add' in FUSE, "a screen reader hears what each list adds"
    assert "load();\n  }" in FUSE, "the two lists show as the lesson opens, before you pick a way"


def test_each_question_marks_one_section_and_it_is_in_the_recording():
    """A ✓ on a whole article marked two chunks in a list, and gave the mugs question a ✓ on 'delivered but not received'."""
    assert [q for q, _, _ in QS] == ["how long do I have to send it back", "my mugs showed up smashed", "what does E2 mean"]
    for q, article, section in QS:
        r = recorded(q)
        assert any(h["article"] == article and h["section"] == section for h in r["keywords"] + r["vectors"]), q


def test_the_recording_tells_the_story_the_task_and_note_tell():
    q, _, right = QS[0]
    r = recorded(q)
    scores, ranks = fused(r, "scores"), fused(r, "ranks")
    assert scores[0]["section"] == "Do I need to send back broken glass or ceramics?", "adding the scores: broken glass first"
    assert ranks[0]["section"] == right and (ranks[0]["keywords"], ranks[0]["vectors"]) == (4, 2), "4th and 2nd wins"
    glass = next(i for i, x in enumerate(ranks) if x["section"] == scores[0]["section"])
    assert (ranks[glass]["keywords"], ranks[glass]["vectors"], glass) == (1, 12, 4), "1st and 12th falls to 5th"
    lesson = SRC[SRC.index('id: "fuse"'): SRC.index('id: "measure"')]
    assert "The returns policy is 4th for keywords and 2nd for vectors" in lesson, "the note quotes these places"


def test_the_mugs_answer_misses_the_top_3_both_ways_and_the_page_says_so():
    q, _, right = QS[1]
    r = recorded(q)
    for way in ("scores", "ranks"):
        assert right not in [x["section"] for x in fused(r, way)[:3]], way
    assert "doesn't make the top 3 this way" in FUSE
