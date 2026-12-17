"""Unit 23 review (Observability, 2026-12-16): all six checks and four Quiz questions repeated their lesson (COURSE_SOP B3):
the Try it's own count (a turn and one span per step) and its hung tool, the Read's question asked back (why compare two
runs), the Note's own lines (Phoenix opens on the last week, outcome in the root's metadata, two lines of .env, only none
sends no words, 1 case in 23 moved) and the Try it's Sam Lee. Each is now a new case; these tests keep the old twins from
coming back. Quiz questions 1 (the root span is the whole wait) and 4 (Phoenix down for an hour) stay."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "observe.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz: [", 1)[1]
ITEMS = re.split(r"\n      \{ q: ", QUIZ)[1:7]
LESSONS = ["spans", "send", "find", "live", "runs", "redact"]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def parsed(text):
    opts, right = re.search(r"options: \[(.*?)\], answer: (\d)", text, re.S).groups()
    return re.findall(r'"([^"]+)"', opts), int(right)


def test_each_check_is_a_new_case():
    new = {"spans": "like penny.tokens_in", "send": "at 9:14 and 9:17 today", "find": "the phone line felt slow",
           "live": "email a receipt after each return", "runs": "keeps the pass rate at 60 of 69 runs",
           "redact": "search the week's turns for “refund”"}
    old = {"spans": "How many spans reach", "send": "Why does the send move", "find": "Where does a tracing tool find",
           "live": "hangs for an hour", "runs": "Why compare two runs", "redact": "what can still reach the tool"}
    for lesson in LESSONS:
        c = check(lesson)[:700]
        assert new[lesson] in c and old[lesson] not in c, lesson


def test_each_quiz_question_is_a_new_case():
    new = {1: "reads only its own format, not OTLP", 2: "whether the customer was signed in",
           4: "the old 23 plus 5 a teammate added", 5: "“jordan at example dot com”"}
    old = {1: "moves from Phoenix to Langfuse", 2: "faster at than /traces", 4: "from 20 of 23 eval cases to 21",
           5: "the store's lawyer"}
    for n, phrase in new.items():
        assert phrase in ITEMS[n] and old[n] not in ITEMS[n], n


def test_the_kept_questions_stay():
    assert "Which span's length is the customer's whole wait?" in ITEMS[0]
    assert "The tracing tool was down for an hour on Saturday" in ITEMS[3]


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    for text in [check(lesson) for lesson in LESSONS] + [ITEMS[n] for n in (1, 2, 4, 5)]:
        opts, right = parsed(text)
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
