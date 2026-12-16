"""Unit 20 review (Voice, 2026-12-16): every check and five Quiz questions repeated their lesson (COURSE_SOP B3): the
Read's question asked back (what the loop does differently, how to test voice answers), the Note's own sentence (a
listener can't skim back, speech-to-speech, the Twilio signature), the Try it's own card (the bold, list and address
draft, a number that matches nothing on a return, the filler switch, streaming) and the idea asked back (where the
guardrails run, why ids are spelled). Each is now a new case; these tests keep the old twins from coming back. The
"fifteen dollars" Quiz question stays: it asks a new case already."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "voice.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz: [", 1)[1]
LESSONS = ["same", "prompt", "clean", "misheard", "pauses", "test"]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def parsed(text):
    opts, right = re.search(r"options: \[(.*?)\], answer: (\d)", text, re.S).groups()
    return re.findall(r'"([^"]+)"', opts), int(right)


def quiz():
    """The Quiz, as (question text, options, index of the right one)."""
    out = []
    for item in re.split(r"\n      \{ q: ", QUIZ)[1:7]:
        q = re.match(r'"([^"]+)"', item).group(1)
        out.append((q, *parsed(item)))
    return out


def test_each_check_is_a_new_case():
    new = {"same": "typed evals on kettle questions all pass", "prompt": "how to descale the kettle",
           "clean": "“vertical bar” between the prices", "misheard": "my cast iron plan",
           "pauses": "a second model call that checks each answer", "test": "“as you can see above”"}
    old = {"same": "what does Penny's loop do differently", "prompt": "ask for one to three short sentences?",
           "clean": "a bold word, a bullet list and a web address", "misheard": "C P one zero zero eight",
           "pauses": "Let me check that order” at once", "test": "How do you test Penny's voice answers?"}
    for lesson in LESSONS:
        c = check(lesson)[:600]
        assert new[lesson] in c and old[lesson] not in c, lesson


def test_the_quiz_asks_new_cases():
    q = [x[0] for x in quiz()]
    assert len(q) == 6
    for new in ("delivered 45 days ago", "spell a price, $129.99", "reads 20% faster", "card number out loud",
                "from the browser's voice to Twilio's", "“fifteen dollars”"):
        assert any(new in x for x in q), new
    for old in ("Where do the guardrails run on a voice turn?", "Why is CP-1001 read out", "starts 4 seconds after",
                "skips the text in the middle", "Before you open a real phone line"):
        assert not any(old in x for x in q), old


def test_the_streaming_question_keeps_its_lesson():
    assert re.search(r'reads 20% faster[^\n]*from: "pauses"', QUIZ)
    assert re.search(r'fifteen dollars[^\n]*from: "misheard"', QUIZ)


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    found = [parsed(check(lesson)) for lesson in LESSONS] + [(o, r) for _, o, r in quiz()]
    assert len(found) == 12
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
