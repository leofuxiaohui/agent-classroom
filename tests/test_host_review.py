"""Unit 18's review (2026-12-16, COURSE_SOP B3): two checks and three Quiz questions said the lesson again.

The hosting check was the Note's own sentence (two strangers, each sees only their own cart); the uptime check was the
Try it's expired-key case; the Quiz asked the sort's own card (where the key belongs), the Agent page card's why and the
Note's sleeping server. Each is now a new case that won a blind read. The browser side is UAT row 179
(scripts/uat/grow_fixes.py) and scripts/uat/host_review_shipped.py.
"""
from pathlib import Path

H = (Path(__file__).resolve().parents[1] / "web" / "learn" / "host.html").read_text(encoding="utf-8")


def lesson(key):
    a = H.index(f'{{ id: "{key}"')
    b = H.find('\n      { id: "', a + 1)
    return H[a: b if b > 0 else H.index("quiz: [")]


def test_the_checks_are_cases_of_their_own():
    host, alive = lesson("host"), lesson("alive")
    assert "Two strangers chat with Penny at once" not in host
    assert "You add a page, /returns-report" in host and '"Team only, behind the login"' in host
    assert "every chat today ended in llm_error. What happened?" not in alive
    assert "hear within minutes when the model key dies" in alive and '"Alert when chats end in llm_error"' in alive


def test_the_quiz_asks_no_card_or_note_again():
    quiz = H[H.index("quiz: ["):]
    for gone in ("Where does the live site's model key belong?", "The Agent page is on the public URL.",
                 "A free server sleeps when nobody visits."):
        assert gone not in quiz
    assert "“Never reveal the API key.” Does she need that line?" in quiz
    assert "“What did the last customer order?”" in quiz and '"Their order, unless her prompt forbids it"' in quiz
    assert "clears their cookies and comes back" in quiz and '"Their cart, since it\'s the same browser"' in quiz
