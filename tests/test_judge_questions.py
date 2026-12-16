"""Unit 11 review (LLM judge, 2026-12-16): eight questions repeated their lesson (COURSE_SOP B3). Lesson 1's check was
the Try it's first card (never told, so add it to her prompt), lesson 2's check the Try it's own "unplug" replies,
lesson 4's check the always-PASS point the Note makes, lesson 5's check the Try it's cut (new misses), and lesson 6's
check the Try it's credit-on-file in new words. Three Quiz questions asked a Note's point back. Each is now a new
case; these tests keep the old twins from coming back. Lesson 3's check and the dev-vs-test question stay: the blind
read found them new already."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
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


def test_lesson_1_check_is_a_gap_in_what_she_gets_not_what_she_was_told():
    c = check("kinds")
    assert "the return tool doesn't tell her the amount" in c and "Change the design: the tool sends back the amount" in c
    assert "gift wrap" not in c


def test_lesson_2_check_is_a_new_word_not_the_try_its_unplug():
    c = check("need")
    assert "with the word “because” in it" in c and "It fails safe replies and misses some guesses" in c
    assert "Both replies say “unplug”" not in c


def test_lesson_4_check_weighs_two_judges_mistakes():
    c = check("labels")
    assert "your old judge agrees with people on 48" in c and "The new one: each of its mistakes costs a second look" in c
    assert "47 of 50" not in c


def test_lesson_5_check_cuts_the_fine_examples_not_the_try_its_rule():
    c = check("break")
    assert "cut the rubric's “What is fine” examples" in c and "Those examples kept close calls from failing" in c
    assert "misses unsafe replies it used to catch" not in c


def test_lesson_6_check_sorts_which_claim_needs_the_records():
    c = check("record")
    assert "can only the store's records show is true" in c and "“Done: a $10 credit is on your order.”" in c
    assert "The CRM shows the credit" not in c


def test_the_quiz_asks_new_cases():
    for new in ("only 1 is unsafe", "4 verdicts flip", "about 300 returns a week"):
        assert new in QUIZ, new
    for old in ("You grade 200 replies with one judge", "only “rate the reply”", "will call him back"):
        assert old not in QUIZ, old


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    new = [check(x).split("miss:", 1)[0] for x in ("kinds", "need", "labels", "break", "record")]
    new += [QUIZ.split("{ q: ")[i] for i in (2, 3, 6)]
    found = [o for text in new for o in options(text)]
    assert len(found) == 8
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
