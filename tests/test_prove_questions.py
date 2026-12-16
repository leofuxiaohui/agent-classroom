"""Unit 17 review (Prove it works, 2026-12-16): User simulation's check asked the Read's question back (can you trust
the simulated customer?), and every Quiz question repeated its lesson (COURSE_SOP B3): the red lesson's idea, the
Note's 0 of 18, the Try it's line taken out, d25's own case, the model idea asked back and the hard-case gate's Note.
Each is now a new case; these tests keep the old twins from coming back. The other four checks stay: they ask new
cases already."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "prove.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz: [", 1)[1]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    return block.split("check:", 1)[1]


def questions():
    """The Quiz, as (question text, options, index of the right one, lesson it comes from)."""
    out = []
    for item in re.split(r"\n      \{ q: ", QUIZ)[1:7]:
        q = re.match(r'"([^"]+)"', item).group(1)
        opts, right = re.search(r"options: \[(.*?)\], answer: (\d)", item, re.S).groups()
        out.append((q, re.findall(r'"([^"]+)"', opts), int(right), re.search(r'from: "(\w+)"', item).group(1)))
    return out


def test_user_simulations_check_is_a_customer_who_makes_up_an_order():
    c = check("simulate")
    assert "CP-9999, an order that doesn't exist" in c and "The customer prompt: give it a real order" in c
    assert "Every simulated customer gets a good answer" not in c and "persistent" not in c


def test_the_quiz_asks_new_cases():
    q = [x[0] for x in questions()]
    assert len(q) == 6
    for new in ("my pan came warped can i swap it", "4 of 30 real chats went wrong", "two prompt lines out at once",
                "they were on day 41", "A public leaderboard ranks a new model first",
                "also wrote all three hard cases"):
        assert any(new in x for x in q), new
    for old in ("20 new eval cases by Friday", "0 of 18 simulated customers give up", "search-first line out",
                "written from d25's chat", "Which model should Penny run on?", "practiced on the three hard cases"):
        assert not any(old in x for x in q), old


def test_each_lesson_keeps_its_quiz_question():
    assert [x[3] for x in questions()] == ["red", "simulate", "break", "red", "model", "bosses"]


def test_the_right_answers_keep_the_length_rule():
    """The new ones stay within the course's length rule: at most 1.1x the longest other, at least 0.7x the shortest."""
    sim = re.search(r"options: \[(.*?)\], answer: (\d)", check("simulate"), re.S)
    found = [(re.findall(r'"([^"]+)"', sim.group(1)), int(sim.group(2)))] + [(o, r) for _, o, r, _ in questions()]
    assert len(found) == 7
    for opts, right in found:
        n = [len(o) for o in opts]
        others = n[:right] + n[right + 1:]
        assert n[right] <= 1.1 * max(others) and n[right] >= 0.7 * min(others), opts
