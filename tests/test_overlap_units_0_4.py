"""Units 0 to 4: each part of a lesson has its own job, so none repeats another.

- The Try it's end text says what happened in this run, and no fixed rule line rides along on every branch.
- The Takeaway's idea is the rule in one line; its note says why it holds and where else; the check's why is a new
  reason. No 6-word run is shared between any two of them.
- A Read doesn't give the answer away, and a check isn't a card from the Try it.
Run: uv run pytest -q tests/test_overlap_units_0_4.py
"""
import re
from pathlib import Path

import pytest

from test_lesson_content import field, steps

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
UNITS = ["plan", "prompt", "memory", "knowledge", "tools"]
WHY = re.compile(r'why:\s*("(?:[^"\\]|\\.)*"|`[^`]*`)', re.S)


def page(name: str) -> str:
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


def plain(s: str | None) -> str:
    s = (s or "").strip().rstrip(",").strip().strip("`\"")
    return " ".join(re.sub(r"\$\{[^}]*\}", " ", re.sub(r"<[^>]+>", " ", s)).split())


def parts(step: str) -> dict[str, str]:
    m = WHY.search(step)
    return {"idea": plain(field(step, "idea")), "note": plain(field(step, "note")), "why": plain(m.group(1) if m else "")}


def grams(s: str, n: int = 6) -> set[str]:
    w = re.findall(r"[a-z0-9']+", s.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def lesson(unit: str, sid: str) -> str:
    return dict(steps(LEARN / f"{unit}.html"))[sid]


@pytest.mark.parametrize("unit", UNITS)
def test_idea_note_and_why_share_no_6_word_run(unit):
    for sid, st in steps(LEARN / f"{unit}.html"):
        p = parts(st)
        for a, b in (("idea", "note"), ("note", "why"), ("idea", "why")):
            same = grams(p[a]) & grams(p[b])
            assert not same, f"{unit}#{sid}: {a} and {b} share {sorted(same)[0]!r}"


# ---- Try it end text: what happened, no rule riding along -------------------------------------------------------

@pytest.mark.parametrize("unit, gone", [
    ("plan", "Give her only what a job needs."),                          # the refund chip said the idea
    ("prompt", "When we tried it, 7 won 20 rolls"),                       # a measured claim in the dice Try it
    ("prompt", "The examples set the format"),                            # the few-shot difference line's moral
    ("prompt", "the model copied them"),
    ("prompt", "The examples fix the format, not the choice"),
    ("prompt", "read it again, it may be a guess"),                       # Rules & facts: a rule in the diff line
    ("prompt", "Watch the length: B is told 2 sentences"),                # the playground's fixed advice
    ("memory", "Tomorrow's scan shows up tomorrow, with nothing to update"),
    ("tools", "picked from what the model reads: nothing in the code says which"),
    ("tools", "the sign-in decides what the tool can see"),
    ("tools", "and read each result before it picked the next"),
    ("tools", "the description moved the pick"),
])
def test_no_rule_line_in_the_try_it(unit, gone):
    assert gone not in page(unit)


def test_the_measured_seven_is_in_the_note_labelled_as_ours():
    p = page("prompt")
    assert "const seven" not in p, "no fixed claim about 7 in a Try it"
    # the dice Try it is cut (2026-12-07); the measured 7-of-20 stays in the note, labelled as ours
    assert "it said 7 in all 20 of our tries" in parts(lesson("prompt", "next"))["note"]


def test_narrow_bunch_together_only_when_b_is_closer():
    p = page("prompt")
    assert "<p>Same model, same question.${dots}</p>" in p
    assert "spreadOf(b) < spreadOf(a)" in p and "<b>B</b>'s dots aren't closer this time." in p


def test_narrow_one_word_answer_says_1_word():
    p = page("prompt")
    assert '<b class="nw-w">${wd(words(plain(r.content)))}</b>' in p and "))} words</b>" not in p


def test_facts_difference_line_is_built_from_the_run():
    p = page("prompt")
    assert 'nb.length === 1 ? "" : nb.length === 2 ? "both " : "all "' in p, "“both” or “all” only when it's true"
    assert "named nothing from the order, though it was in its prompt" in p


def test_playground_unchanged_says_so_once():
    p = page("prompt")
    assert p.count("none yet: <b>B</b> is still <b>A</b>.") == 1
    assert 'const more = changed ? toolsLine() : "Pick a change for <b>B</b> and run again.";' in p


def test_memory_record_end_text_is_computed():
    m = page("memory")
    assert "✓ Looked up just now: ${result.orders.length} order${result.orders.length === 1 ? \"\" : \"s\"} from the order system." in m


def test_across_chats_links_its_try_its():
    # Try it 1 sorts into three piles; Try its 2 and 3 each name the pile they show at work.
    m = page("memory")
    assert 'do: "Sort six things Riley said in past chats into the three piles.", taskHere: true,' in m
    assert "<b>Look it up</b>A system already stores it, like orders. A copy gets out of date." in m and "like the orders above" not in m
    assert "Nothing came from memory." in m and 'do: "Here\'s the Look it up pile at work. Run the lookup a new chat makes.", html:' in m
    assert 'do: "Last, the Remember pile. Press all three chat buttons,' in m


# ---- Takeaways: the note doesn't retell the run, and each why has its own angle ------------------------------------

@pytest.mark.parametrize("unit, sid, part, gone", [
    ("plan", "kit", "note", "To name CP-1007's last scan"),
    ("plan", "kit", "why", "The model talks; the code decides"),
    ("plan", "number", "why", "We wait 2 days"),
    ("prompt", "next", "note", "The dice lean towards the likely words"),
    ("prompt", "narrow", "note", "makes fewer answers likely"),
    ("prompt", "facts", "note", "B could answer because the facts were in the request"),
    ("prompt", "playground", "why", "The dice again"),
    ("memory", "forget", "note", "In A your name was nowhere in the request"),
    ("memory", "long", "note", "of Jordan's"),
    ("memory", "across", "note", "She didn't remember"),
    ("knowledge", "unread", "why", "A model only knows its training plus the request"),
    ("knowledge", "chunks", "note", "A had only its training"),
    ("knowledge", "chunks", "why", "Chunks rank by the words they share"),
    ("knowledge", "misses", "why", "Keyword search misses synonyms"),
    ("knowledge", "tool", "note", "The query is short even when the message rambles"),
    ("knowledge", "tool", "why", "retrieval is a tool"),
    ("tools", "halves", "note", "is all it gets"),
    ("tools", "halves", "note", "In our runs the swap didn't move the pick"),
    ("tools", "who", "note", "the same as for one that doesn't exist"),
    ("tools", "who", "why", "no message can read another customer's order"),
    ("tools", "doer", "note", "Both sides ran on the same model and prompt"),
    ("tools", "doer", "why", "Both run on the same model and prompt"),
    ("tools", "changes", "why", "are checked in code first"),
    ("tools", "least", "note", "breaks all four"),
    ("tools", "least", "why", "keep the worst case small"),
])
def test_takeaway_part_lost_its_repeat(unit, sid, part, gone):
    assert gone not in parts(lesson(unit, sid))[part], f"{unit}#{sid} {part}"


@pytest.mark.parametrize("unit, sid, part, has", [
    ("plan", "tryout", "note", "A test you write first says what a good answer is"),
    ("plan", "kit", "note", 'link(4, "Unit 4, lesson 6", "least")'),
    ("plan", "number", "note", "so no one can pick a better-looking number later"),
    ("plan", "number", "why", "An agent works to raise the number you count"),
    ("prompt", "narrow", "note", "few-shot prompting"),
    ("memory", "across", "note", "a saved order status is wrong the day it changes"),
    ("knowledge", "misses", "note", "would find “send it back”"),
    ("tools", "halves", "note", "only they tell the model why to pick it"),  # Which tool? is part of A tool's two halves now
    ("tools", "doer", "note", 'link(6, "Unit 6, lesson 4", "trick")'),
])
def test_takeaway_part_says_why_or_where_else(unit, sid, part, has):
    step = lesson(unit, sid)  # a link(...) to the lesson is code, so look for it in the source
    assert has in (step if has.startswith("link(") else parts(step)[part]), f"{unit}#{sid} {part}"


# ---- Reads and checks -----------------------------------------------------------------------------------------------

def test_reads_dont_give_the_answer_away():
    plan = page("plan")
    assert "starts with <b>her role</b>. Start where any manager would" in plan
    assert "what she must never do. To write them" not in plan, "the Read gave the check's answer"
    assert "write it down before she starts, so no one picks" not in field(lesson("plan", "number"), "body")
    assert "and they don't always" not in page("knowledge")


def test_success_metric_check_has_one_answer_that_holds():
    """All 5 people who answered it in a week missed it (2026-12-29): it asked what the agent "will learn to do", and
    fixing problems faster is a fair guess. Now it asks what the number proves (COURSE_SOP D6)."""
    st = lesson("plan", "number")
    assert "learn to do?" not in st and "Fix problems faster than before" not in st
    assert "What do you know for sure?" in st and '"More problems were fixed"' in st


def test_memory_across_check_is_not_a_card_from_the_try_it():
    st = lesson("memory", "across")
    assert "What's wrong with that?" not in st, "the old check repeated the kettle card"
    q = re.search(r'check: \{ q: "([^"]+)", options: (\[[^\]]+\]), answer: (\d)', st)
    assert q and "New chat" in q[1]
    opts = re.findall(r'"([^"]+)"', q[2])
    assert len(opts) == 3 and opts[int(q[3])] == "A lookup of the order system, just now"
    assert len(opts[int(q[3])]) < max(len(o) for o in opts), "the right one isn't the longest"


def test_pick_check_is_a_new_case():
    t = page("tools")
    assert "A teammate pastes the wrong description onto list_my_orders" in t
    assert '"It picks list_my_orders and gets Riley\'s orders"' in t
    assert "runs, and nothing warns you." in t, "a pick that led to other code says so, next to the run"


def test_tools_review_wording_and_label():
    """Unit 4 review: one phrase for "nothing warns you", the word "label" named in lesson 2, the Goal matches the lessons."""
    t = page("tools")
    for gone in ("no error anywhere", "nothing flagged it", "misread the label in B\"", "Fix a wrongly chosen tool",
                 "so the model asks for the same tool", "Each tool that changes things"):
        assert gone not in t, gone
    assert "now led to the help search code, and nothing warned you." in t and "ran ${ran(codeB)}, and nothing warned you.`" in t
    assert '"Explain why the model picks a tool by its label alone"' in t
    halves = lesson("tools", "halves")
    assert "What the model sees: its label" in t and "a tool's <b>label</b>" in halves
    changes = lesson("tools", "changes")
    assert "<code>handoff_to_human</code> has no guardrail" in changes, "the Read names it, so the Note shows it"
    assert "in stock in that color, and 1 to 10 at a time" in changes, "the Note's flow says what the check wants"


def test_tools_checks_and_quiz_ask_new_cases():
    """Unit 4 review: the who check and three quiz questions move to a new case instead of repeating a lesson."""
    t = page("tools")
    who = lesson("tools", "who")
    assert "start a return on CP-1001" in who and "lookup_order(\\\"CP-1001\\\")" not in who
    for gone in ("show me order CP-1001", "first thing to look at", "What lets the agent do the job"):
        assert gone not in t, gone
    for new in ("“Gets orders” and “Gets an order”", "Who checks both orders are the customer", "“Put a kettle in my cart.”"):
        assert new in t, new
