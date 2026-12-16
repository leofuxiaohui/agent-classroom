"""Five fixes from the course design review (UAT rows 588 to 591; Unit 11's final Q3 is text and is in test_judge_review.py).
- Unit 15, Cost per resolution: 0 resolved shows no price (never total ÷ 1), and the pilot's hand-off rate is per chat.
- Unit 21, Rerank: the top-3 cutoff is drawn in both lists.
- Unit 10, Fail, then pass: one Run both button (COURSE_SOP I2, I7); test_tests_review.py checks the rest.
- Unit 11, Read the rubric: you pick who grades before the table says it; test_judge_rubric_table.py checks the rest.
Run: uv run pytest -q tests/test_quick_five.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
VALUE = (LEARN / "value.html").read_text(encoding="utf-8")
VECTORS = (LEARN / "vectors.html").read_text(encoding="utf-8")


def test_cost_never_divides_by_one_for_zero_resolved():
    assert "|| 1)" not in VALUE and "resolved || 1" not in VALUE
    assert "No resolved chats, so there's no cost per resolution" in VALUE
    assert "No cost per resolution yet: nothing resolved" in VALUE  # the business case card says it too


def test_pilot_hand_off_rate_is_per_chat_not_per_turn():
    # The rate is multiplied by chats a month, so it has to be hand-offs per chat.
    assert "/ PILOT.turns" not in VALUE
    assert "PILOT.conversations" in VALUE and "S.handFrom = `${handed} in ${chats} chats`" in VALUE


def test_rerank_draws_the_top_three_line_in_both_lists():
    """The cut-off is a labelled dashed line over the 4th card of both lists, drawn by CSS on that card, so each list
    keeps its five cards (and their Full chunk buttons). The owner asked whether the dashed line was the cut-off
    (2026-12-15): it now says so on the line."""
    i = VECTORS.index("const cards = (list, r, b) =>")
    cards = VECTORS[i:VECTORS.index("\n", i)]
    assert '${i === 3 ? " cut" : ""}' in cards and 'data-cut="${esc(bot)} reads the 3 above"' in cards
    assert VECTORS.count("${cards(r.hybrid5, r, false)}") == 1 and VECTORS.count("${cards(r.top5, r, true)}") == 1, "both lists"
    near = VECTORS[i:i + 6000]
    assert "reads the 3 above the dashed line. Green is the article that answers it." in near
    assert "no longer gets it" in near and "so now ${esc(bot)} gets it" in near
    assert ".vx-cards li.cut::before" in VECTORS and "content: attr(data-cut)" in VECTORS
