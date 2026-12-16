"""Unit 15 review (Value, 2026-12-16): three checks repeated their lesson (COURSE_SOP B3). Count what's fixed's check
was the Try it's napkins card with a new name (Sam's mixer back in 20 hours), CSAT & the silent's check the Read's
question asked back, and Unit economics' check the Try it's result (hand-offs cost the most). Each is now a new case;
these tests keep the old twins from coming back. The business case's check and the six Quiz questions stay: the blind
read kept the first, and the Quiz asks new cases already."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "value.html").read_text(encoding="utf-8")


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def options(text):
    """Each check's options, with the index of the right one."""
    out = []
    for opts, right in re.findall(r"options: \[(.*?)\],\s*answer: (\d)", text, re.S):
        out.append(([a or b for a, b in re.findall(r'"([^"]+)"|`([^`]+)`', opts)], int(right)))
    return out


def test_count_whats_fixed_asks_which_chats_are_not_settled_yet():
    c = check("resolved")
    assert "On Monday morning you report last week's resolution rate" in c and "From the last two days" in c
    assert "Sam says thanks" not in c


def test_csat_check_weighs_a_rising_score_against_rising_reopens():
    c = check("csat")
    assert "reopens rose from 10% to 18%" in c and "Worse: reopens count every chat, CSAT only a few" in c
    assert "8% of customers answered" not in c


def test_unit_economics_check_doubles_the_models_price():
    c = check("cost")
    assert "the model's price doubles" in c and "It barely moves: hand-offs are nearly all of it" in c
    assert "Where does most of the cost" not in c


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    found = [o for x in ("resolved", "csat", "cost") for o in options(check(x).split("miss:", 1)[0])]
    assert len(found) == 3
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
