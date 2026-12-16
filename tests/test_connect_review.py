"""Unit 19 review (Connect, 2026-12-16): eight questions repeated their lesson (COURSE_SOP B3). The five checks were
each lesson's Try it again (the order API swap, " cp-1007 ", "it's down", a timed-out return as a refund, lookup_order
behind MCP), and three Quiz questions were the Try it's timeout, the tools/list name and the Note's narrowest key.
Each is now a new case; these tests keep the old twins from coming back."""
import json
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "web" / "learn" / "connect.html").read_text(encoding="utf-8")
QUIZ = PAGE.split("quiz:", 1)[1]


def check(lesson):
    block = PAGE.split(f'id: "{lesson}"', 1)[1].split("\n      { id:", 1)[0]
    m = re.search(r'check: \{ q: ("(?:[^"\\]|\\.)*"), options: (\[.*?\]), answer: (\d)', block)
    return json.loads(m.group(1)), json.loads(m.group(2)), int(m.group(3))


def test_the_seam_check_renames_an_input_not_the_try_its_swap():
    q, opts, a = check("seam")
    assert "order_number" in q and "JSON file" not in q
    assert opts[a].startswith("Only the body")


def test_the_inputs_check_is_another_tool_and_type():
    q, opts, a = check("inputs")
    assert "add_to_cart" in q and "cp-100" not in " ".join(opts)
    assert opts[a] == "“2”, sent as text"


def test_the_fails_check_is_half_an_answer_not_the_down_card():
    q, opts, a = check("fails")
    assert "parcel tracker" in q and "is down, and lookup_order returns" not in q
    assert opts[a].startswith("It shipped Monday")


def test_the_retry_check_has_no_request_id_to_lean_on():
    q, opts, a = check("retry")
    assert "no request IDs" in q and "refund request" not in q
    assert opts[a] == "Check whether the return saved"


def test_the_mcp_check_is_another_caller():
    q, opts, a = check("mcp")
    assert "Another team's agent" in q and "What has to change" not in q
    assert opts[a].startswith("Not found")


def test_the_quiz_asks_new_cases_not_the_lessons_again():
    assert "Where does the timeout belong?" not in QUIZ and "nightly job" in QUIZ
    assert "Which MCP call asks a server" not in QUIZ and "the only agent that will ever use her tools" in QUIZ
    assert "one also issues refunds" not in QUIZ and "sells only one key" in QUIZ
