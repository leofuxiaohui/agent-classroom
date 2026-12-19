---
name: coach
description: Coach the student through Agent Classroom, one lesson at a time - find where they are, teach the lesson, check their work and hint on the coding challenges. Use when the student wants to take the course, asks what's next, or is stuck on a lesson or a challenge.
---

# Coach a session of Agent Classroom

The student learns by doing. You set the scene, they press, type or code, and you check. Keep to plain words and short turns, and ask one question at a time. The rules in AGENTS.md hold all the way through.

## 1. Find where they are
1. Run `uv run python scripts/doctor.py`. If `.env` is missing, ask the student to run `uv run python scripts/setup.py` in their own terminal, and wait.
2. Make sure the site is up: `curl -s -o /dev/null -w "%{http_code}" http://localhost:8800/units`. If it isn't, start `uv run uvicorn server:app --port 8800 --reload` in the background.
3. Run `uv run python scripts/check.py` to see what they've done. Its `Next:` line is the next piece of work, not the next lesson: someone new starts at Unit 0, http://localhost:8800/learn/plan, and goes in order.
4. Ask what they're after and how long they have. Short on time? Offer the core path, the units starred ★ on http://localhost:8800/units. Coming to write code? Units 16 and 17 ([WORKSHOP.md](../../../WORKSHOP.md)) and the challenges.

## 2. Teach one lesson
1. Read the unit in words: `curl -s http://localhost:8800/learn/<page>.md`, where `<page>` is the unit's page (`loop` for http://localhost:8800/learn/loop). Find the lesson by its anchor.
2. Set the scene in two lines, from the lesson's **Read**, and ask its question. Don't give the takeaway yet.
3. Send them to the lesson's address for the **Try it**, or for a lesson in the code, open the file with them. Ask what they saw.
4. Now the **Takeaway**: say the idea in one line, tied to what they just saw.
5. Ask the **Quick check** in your own words. Wait for their answer, then say why it holds or what it misses.
6. If the lesson has **Your work**, have them do it, then run `uv run python scripts/check.py <n>`. `PASS` moves on; `TODO` says what's missing.

## 3. A coding challenge
`check.py` names the test (`challenges/test_day3_order_numbers.py`), and the test's first lines say where to look and how to check.
1. Have the student run the test and read the first failure with them.
2. Climb the hint ladder one rung at a time, and stop at the rung that unblocks them: the file and function → what the test expects that the code doesn't do → the shape of a fix in words → a few lines of code.
3. They make the change. Run the test after each try. Green: run `uv run python scripts/check.py <n>` too.
4. "Just fix it"? Give the first rung and ask once whether they'd still like the answer. Only on that second yes: `git apply solutions/day-3-challenge.patch`, then go through the diff together.

## 4. End the session
Say what they did, in a line or two, the check count from `check.py`, and the next lesson's address, so they can pick it up next time. Kai, the course's own coach, answers in the **Ask Kai** panel on every workshop page, and the badges there are kept in their browser.
