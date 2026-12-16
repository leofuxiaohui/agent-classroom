"""Unit 22 review (Skills, 2026-12-16): four checks and three Quiz questions repeated their lesson (COURSE_SOP B3):
the Try it's own cards (which one is a skill, where's my kettle), the Try it's own scene (the 30-day line gone for
Jordan's skillet) and its task (a warranty skill that loads for a plain return), the Note's definition asked back
(tool or skill), the Note's 23% result, and its "wait for a yes" example. Each is now a new case; these tests keep the
old twins from coming back. The context and label checks and Quiz questions 3, 5 and 6 stay."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "skills.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz: [", 1)[1]
ITEMS = re.split(r"\n      \{ q: ", QUIZ)[1:7]
LESSONS = ["sort", "pick", "enforce", "write"]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def parsed(text):
    opts, right = re.search(r"options: \[(.*?)\], answer: (\d)", text, re.S).groups()
    return re.findall(r'"([^"]+)"', opts), int(right)


def test_each_check_is_a_new_case():
    new = {"sort": "Copper Pot starts selling gift cards", "pick": "about a dented kettle",
           "enforce": "“Nothing bought on sale can be returned.”", "write": "all 12 steps of the warranty claim"}
    old = {"sort": "Which one is a skill?", "pick": "asks where their kettle is",
           "enforce": "You delete the 30-day line", "write": "loads for “Return my skillet” too"}
    for lesson in LESSONS:
        c = check(lesson)[:700]
        assert new[lesson] in c and old[lesson] not in c, lesson


def test_each_quiz_question_is_a_new_case():
    new = {0: "a tool, get_tone", 1: "outside her skills doubles", 3: "came with a small chip"}
    old = {0: "difference between a tool and a skill", 1: "Penny's four skills are short",
           3: "before the customer said yes"}
    for n, phrase in new.items():
        assert phrase in ITEMS[n] and old[n] not in ITEMS[n], n


def test_the_kept_questions_stay():
    assert "A staff note on Riley's account" in check("ctx")[:400]
    assert "3 skills, each 5 pages of policy" in check("label")[:400]
    for n, q in ((2, "pastes the whole catalog"), (4, "A new gift_wrap skill"), (5, "ask for the gift message")):
        assert q in ITEMS[n], q


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    for text in [check(lesson) for lesson in LESSONS] + [ITEMS[0], ITEMS[1], ITEMS[3]]:
        opts, right = parsed(text)
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
