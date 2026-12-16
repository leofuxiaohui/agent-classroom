"""Unit 6 review (Guardrails, 2026-12-16): six questions repeated their lesson (COURSE_SOP B3). Lesson 2's check was
the Note's own point (the model repeats a card), lesson 3's check nearly the Try it's melted cord, lesson 4's check the
Try it's FREE50 task, and lesson 5's check the Try it's $40 result. Two Quiz questions asked the Read's question back
and said the Try it's pan card again. Each is now a new case; these tests keep the old twins from coming back."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz:", 1)[1]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def options(text):
    """Each check's or question's options, with the index of the right one."""
    out = []
    for opts, right in re.findall(r"options: \[(.*?)\],\s*answer: (\d)", text, re.S):
        out.append(([a or b for a, b in re.findall(r'"([^"]+)"|`([^`]+)`', opts)], int(right)))
    return out


def test_lesson_2_check_is_a_secret_no_pattern_knows():
    c = check("secrets")
    assert "My gift card PIN is 4821" in c and "The PIN as typed: no rule matches it" in c
    assert "happens to include a card number" not in c


def test_lesson_3_check_swaps_the_model_not_the_try_its_card():
    c = check("hazards")
    assert "You switch Penny to a newer model" in c and "No: code sends the same fixed reply every time" in c
    assert "kettle's plug got hot" not in c


def test_lesson_4_check_adds_a_promo_box_not_the_try_its_task():
    c = check("trick")
    assert "adds a promo-code box to checkout" in c and "A trick that fools her can now take money off an order" in c
    assert "FREE50 gives 50% off" not in c


def test_lesson_5_check_moves_the_limit_not_the_try_its_40():
    c = check("approve")
    assert "from $15 to $25" in c and "It goes through at once: $20 is under $25" in c
    assert "My manager friend" not in c


def test_the_quiz_asks_new_cases():
    assert "keep the real card number in the trace" in QUIZ and "wants “hot” added to the safety words" in QUIZ
    for old in ("Why is a card number removed", "My pan smokes when I season it"):
        assert old not in QUIZ, old


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest.
    Three are the longest, on purpose: the course keeps the answer the longest in 20 to 40% of checks."""
    new = [check(x).split("miss:", 1)[0] for x in ("secrets", "hazards", "trick", "approve")]
    new += [QUIZ.split("{ q: ")[i] for i in (2, 3)]
    found = [o for text in new for o in options(text)]
    assert len(found) == 6
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
