"""Unit 16 review (Penny's code, 2026-12-16): four checks repeated their lesson (COURSE_SOP B3). The loop's check was
the No echo challenge the Note retells, Your orders only's check asked why the Try it's own card (Maya's CP-1001) is
"not found", Rules in code's check asked back the Try it's own result, and Hand-off in code's check was the Note's
card number. Each is now a new case; these tests keep the old twins from coming back. The missing page's check and
the six Quiz questions stay: the blind read kept the first, and the Quiz asks new cases already."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "fix.html").read_text(encoding="utf-8")


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def options(text):
    """Each check's options, with the index of the right one."""
    out = []
    for opts, right in re.findall(r"options: \[(.*?)\],\s*answer: (\d)", text, re.S):
        out.append(([a or b for a, b in re.findall(r'"([^"]+)"|`([^`]+)`', opts)], int(right)))
    return out


def test_the_loop_check_caps_a_turns_cost_not_the_echo_challenge():
    c = check("loop")
    assert "no turn to spend more than 1 cent" in c and "In run_turn(), before each model call" in c
    assert "same search twice" not in c


def test_your_orders_only_check_carries_the_rule_to_a_new_tool():
    c = check("orders")
    assert "arrival_date(order_id)" in c and "CP-1002, Jordan's order" in c and "“Not found”, the same as lookup_order" in c
    assert "Why does Maya's order" not in c


def test_rules_in_code_check_weighs_99_of_100():
    c = check("rules")
    assert "refuse 99 of 100 late returns" in c and "No: the one she misses gives money away" in c
    assert "still passed some of the 8" not in c


def test_hand_off_check_is_a_desk_left_empty_not_the_notes_card_number():
    c = check("handoff")
    assert "logs off for the night without handing it back" in c and "No one yet: it waits on the desk" in c
    assert "card number" not in c


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    found = [o for x in ("loop", "orders", "rules", "handoff") for o in options(check(x).split("miss:", 1)[0])]
    assert len(found) == 4
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
