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
    i = VECTORS.index("Hybrid's top 5</h4>")
    lists = VECTORS[i:VECTORS.index("</ol>", VECTORS.index("Reranked</h4>", i)) + 5]
    assert lists.count('${i === 3 ? " cut" : ""}') == 2, "both lists mark the 4th card, the first Penny doesn't get"
    near = VECTORS[i - 800:i + 1200]
    assert "gets the top 3, above the dashed line. Green is the article that answers it." in near
    assert "no longer gets it" in near and "so now ${esc(bot)} gets it" in near
    assert ".vx-cards li.cut" in VECTORS
