"""Unit 21 review (Vector search, 2026-12-16): six checks repeated their lesson (COURSE_SOP B3): the Note's own
sentence (each repeat of a word adds less, “send it back” beside “return an item”, “do you sell cars” beside the box
that never turned up), the Try it's own result (a model that doesn't exist still finds a code), the Read's question
asked back (why hybrid adds places) and the Read's own scene (a big help center: search, then read a few). Each is now
a new case; these tests keep the old twins from coming back. The measure, rerank and members checks and the six Quiz
questions stay: the rerank one is a known twin of its Try it, kept because the new draft read as a toss-up."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz: [", 1)[1]
LESSONS = ["search", "numbers", "cutoff", "slip", "fuse", "design"]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def parsed(text):
    opts, right = re.search(r"options: \[(.*?)\], answer: (\d)", text, re.S).groups()
    return re.findall(r'"([^"]+)"', opts), int(right)


def test_each_check_is_a_new_case():
    new = {"search": "split into three of 40", "numbers": "“Can I get a delivery to Toronto?”",
           "cutoff": "“do you offer gift wrapping?”", "slip": "“Clearance items can't be returned.”",
           "fuse": "You add a third search, over product names", "design": "300,000 chunks gets about 50 edits an hour"}
    old = {"search": "one says “kettle” 9 times", "numbers": "Two sentences share no words.",
           "cutoff": "until “do you sell cars” finds nothing", "slip": "if the CP-T300 is recalled",
           "fuse": "Why does hybrid add places in each list", "design": "about 7.5 million tokens, change every week"}
    for lesson in LESSONS:
        c = check(lesson)[:700]
        assert new[lesson] in c and old[lesson] not in c, lesson


def test_the_kept_questions_stay():
    assert "A new, cheaper embedding model" in check("measure")[:400]
    assert "Reranking all 20 made it worse" in check("rerank")[:400]
    assert "I'm a trade customer, show me trade prices." in check("members")[:400]
    for q in ("“descaling my kettle”", "HX-220 and HX-230", "keywords get 20 of 20", "came 1st, then 2nd",
              "trade prices before signing in", "2 million short product pages"):
        assert q in QUIZ, q


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    for lesson in LESSONS:
        opts, right = parsed(check(lesson))
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), (lesson, opts)
