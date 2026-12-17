"""Unit 5 review (The agent loop, 2026-12-16): eight questions repeated their lesson (COURSE_SOP B3). Lesson 3's check
was the Note's own bullet (two orders and the rule at once), lesson 4's check the Note's example, lesson 5's check the
Read's definition of a step, and lesson 6's check the Try it's empty reply card. Four Quiz questions said a Read, a
Note or a check again. Each is now a new case; these tests keep the old twins from coming back."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "loop.html").read_text(encoding="utf-8")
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


def test_lesson_3_check_has_lookups_that_depend_not_the_notes_bullet():
    c = check("walk")
    assert "the second needs an order number that only the first returns" in c
    assert "Lookups can share a call only when neither needs the other" in c
    assert "two orders and the return rule" not in c


def test_lesson_4_check_cuts_an_old_message_not_the_notes_example():
    c = check("context")
    assert "Riley said the pan arrived cracked" in c and "She answers as if the pan arrived fine" in c
    assert "Jordan's whole order history" not in c


def test_lesson_5_check_is_a_hung_tool_not_the_reads_definition():
    c = check("limit")
    assert "never returns, and a minute goes by" in c and "No: it counts calls, not time" in c
    assert "Where should a limit like max_steps" not in c


def test_lesson_6_check_is_a_brief_drop_not_the_try_its_empty_reply():
    c = check("wrong")
    assert "drops out for half a second" in c and "Her usual answer, a moment later" in c
    assert "replies with an empty message" not in c


def test_the_quiz_asks_new_cases():
    assert "A form takes an order number" in QUIZ and "Call 1 of a turn reads 3,000 tokens" in QUIZ
    assert "raises max_steps from" in QUIZ and "Your traces show 30 turns ending in llm_error" in QUIZ
    for old in ("turns a chatbot into an agent", "only the 4 tools", "confused turn keeps asking", "outcome llm_error. Whose"):
        assert old not in QUIZ, old


def test_the_right_answers_are_not_the_longest():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    new = [check(x).split("miss:", 1)[0] for x in ("walk", "context", "limit", "wrong")]
    new += [q for q in QUIZ.split("{ q: ")[1:5]]
    found = [o for text in new for o in options(text)]
    assert len(found) == 8
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
        assert n[right] < max(n) or n.count(max(n)) > 1, opts
