"""Unit 24's review (2026-12-16, COURSE_SOP B3): three checks asked their own Try it again.

The map's check was the Memory card the task sends you to (LangGraph's checkpointer); the framework check was the
guardrail code's own result (check_return() moves over as it was, which the Note says too); the personal agent's check
offered the Try it's three presses (mugs in the cart, a return, paying). Each is now a new case that won a blind read.
The browser side is UAT rows 82 and 168 and scripts/uat/beyond_review_shipped.py.
"""
import re
from pathlib import Path

B = (Path(__file__).resolve().parents[1] / "web" / "learn" / "beyond.html").read_text(encoding="utf-8")


def lesson(key):
    a = B.index(f'{{ id: "{key}"')
    b = B.find('\n      { id: "', a + 1)
    return B[a: b if b > 0 else B.index("quiz: [")]


def check(key):
    return lesson(key).split("check: {", 1)[1]


def test_the_map_check_is_a_name_no_card_shows():
    cards = B[B.index("const PARTS = ["): B.index("function fwMap(")]
    names = check("names")
    assert "checkpointer" not in names and "middleware" in names
    assert "middleware" not in cards.lower()  # the name is new to the student, the part is not
    assert '"A guardrail, like the safety check"' in names and "answer: 0" in names


def test_the_framework_check_is_another_framework():
    fw = check("framework")
    assert "check_return(), which refuses" not in fw
    assert "Google's ADK. Which part does it write for you?" in fw and '"The loop between the model and her tools"' in fw
    # the Quiz's evals question keeps its lead to itself
    assert len(re.findall(r"You move Penny to the Agents SDK", B)) == 1


def test_the_personal_agent_check_is_not_the_try_its_presses():
    foryou = check("foryou")
    assert "mugs" not in foryou.split("why:")[0]
    assert '"Hold a room you can cancel for free"' in foryou and "answer: 0" in foryou
    assert "or at the least waits for your yes" not in foryou  # paying is your tap, said plainly


def test_the_sort_buckets_say_what_you_would_do():
    """COURSE_SOP D34 (2026-12-16): *Same agent* / *Its own agent* left the owner asking what they meant."""
    sort = lesson("several")
    assert 'buckets: ["Add to Penny", "Build a new agent"]' in sort
    assert "Its own agent" not in sort and "Same agent" not in sort


def test_the_personal_agent_lesson_names_it_and_says_penny_plays_one():
    """COURSE_SOP G1 and G30 (2026-12-16): *An agent for you* named no concept, and Penny shopped as you unexplained."""
    you = lesson("foryou")
    assert 'title: "🛍️ A personal agent"' in you and "An agent for you" not in B
    assert "Here ${esc(bot)} plays one, with the same tools now acting for you" in you.split("lab:", 1)[0]


def test_the_last_lesson_ties_back_to_the_plan():
    """COURSE_SOP G32 (2026-12-16): the case round reruns Unit 0's plan, but only its last Note bullet said so, by lesson 4."""
    case = lesson("case")
    assert 'idea: "Plan before you build, as you did for Penny:' in case
    assert '${link(0, "Unit 0, lesson 2", "job")} planned Penny the same way' in case
    assert "The course opens on the plan and ends on it." in case
