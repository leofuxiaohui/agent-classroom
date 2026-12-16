"""Unit 1 review (LLM & prompt, 2026-12-16): five questions repeated their lesson (COURSE_SOP B3). Lesson 1's check was
its Try it's own result (two answers to one question), lesson 2's check said its idea again, and three Quiz questions
were a Note's own example: the return window from business.yaml, "name a fruit" for the Note's 7 in 20, and a call
with no system prompt. Each is now a new case; these tests keep the old twins from coming back."""
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz:", 1)[1]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1].split("builders:", 1)[0]


def test_lesson_1_check_reads_two_replies_not_the_try_its_two_endings():
    c = check("next")
    assert "Which pan is best for eggs?" in c and "That she can give either one" in c
    assert "same question twice" not in c


def test_lesson_2_check_predicts_100_replies_not_the_idea_again():
    c = check("narrow")
    assert "Always end with a question" in c and "Most end with a question; a few may not" in c
    assert "more alike" not in c and "a few answers likely" not in c


def test_the_quiz_asks_new_cases_not_the_notes_examples():
    assert "Hi Riley!" in QUIZ and "The code that fills {customer_name}" in QUIZ
    assert "capped at 300 tokens" in QUIZ and "Under 300: some words take 2 tokens" in QUIZ
    assert "a saucepan and a skillet" in QUIZ and "Yes: she learned that in training" in QUIZ
    assert "name a fruit" not in QUIZ and "return window?" not in QUIZ and "no system prompt and ask" not in QUIZ


def test_the_right_answers_are_not_the_longest():
    for opts, right in (
        (["That she can give either one", "That cast iron is her corrected answer", "That nonstick is her real answer"], 0),
        (["Most end with a question; a few may not", "All 100: a prompt line fixes the reply", "About half: a prompt can't change the odds"], 0),
        (["Yes: she learned that in training", "No: she knows only what the request says", "Only if Copper Pot's site explains it"], 0),
    ):
        assert all(o in PAGE.replace("${esc(store)}", "Copper Pot") for o in opts)
        assert len(opts[right]) < max(len(o) for i, o in enumerate(opts) if i != right)
