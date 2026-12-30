"""Units 16 to 20: each part of a lesson has its own job, so none repeats another.

- The Try it's end text says what happened in this run, and no fixed rule line rides along on every branch.
- The Takeaway's idea is the rule in one line; its note says why it holds and where else; the check's why is a new
  reason. No 6-word run is shared between any two of them.
- A Read doesn't give the answer away, a check isn't a card from the Try it, and a claim the student didn't see is
  labelled as ours ("In our runs").
Run: uv run pytest -q tests/test_overlap_units_16_20.py
"""
import re
from pathlib import Path

import pytest

from test_lesson_content import checks, field, steps

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
UNITS = ["fix", "prove", "host", "connect", "voice", "beyond"]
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


def between(text: str, start: str, end: str) -> str:
    return text[text.index(start):text.index(end, text.index(start))]


@pytest.mark.parametrize("unit", UNITS)
def test_idea_note_and_why_share_no_six_word_run(unit):
    for sid, step in steps(LEARN / f"{unit}.html"):
        p = parts(step)
        for a, b in (("idea", "note"), ("note", "why"), ("idea", "why")):
            shared = grams(p[a]) & grams(p[b])
            assert not shared, f"{unit}#{sid}: {a} and {b} share {sorted(shared)[:2]}"


@pytest.mark.parametrize("unit", UNITS)
def test_each_part_keeps_to_its_size(unit):
    for sid, step in steps(LEARN / f"{unit}.html"):
        p = parts(step)
        assert len(p["idea"].split()) <= 22, f"{unit}#{sid}: the idea is one short line"
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", p["note"]) if s.strip()]
        assert 1 <= len(sentences) <= 5, f"{unit}#{sid}: the note stays short (a Going deeper aside may add two)"
        assert "—" not in p["idea"] + p["note"] + p["why"], f"{unit}#{sid}: no em dashes"
        assert len(p["note"].split()) <= 90, f"{unit}#{sid}: the note is 90 words or fewer"


@pytest.mark.parametrize("unit", UNITS)
def test_the_right_option_is_not_the_longest(unit):
    for c in checks(LEARN / f"{unit}.html"):
        lens = [len(o) for o in c["options"]]
        right = lens[c["answer"]]
        assert right <= max(lens) and (right < max(lens) or lens.count(right) > 1 or right <= 1.1 * sorted(lens)[-2]), c["options"]


# ---- Unit 16 · Penny's code -------------------------------------------------------------------------

def test_fix_page_end_text_says_only_what_search_returned():
    text = page("fix")
    tail = between(text, "const top = hits[0], at = hits.findIndex(mine)", "} catch (err)")  # the line after the press (row 545)
    assert "Search now has the whole answer" not in tail and "reads whatever comes first" not in tail
    assert "None of the top ${hits.length} is about a wrong item." in tail and "Your section is number ${at + 1}." in tail


def test_fix_page_note_leaves_the_checks_answer_to_the_check():
    note = parts(lesson("fix", "page"))["note"]
    assert "cheapest first" not in note and "customers' words in the section" not in note


def test_fix_rules_note_labels_the_measured_numbers_as_ours():
    note = parts(lesson("fix", "rules"))["note"]
    # the 8 cases that a rule protects, guardrails off and on, once each (evals/results)
    assert note.startswith("In our run on ") and "2 of 8 cases (25%)" in note and "8 of 8" in note


# ---- Unit 17 · Tests and CI -----------------------------------------------------------------------

def test_prove_notes_label_results_the_student_did_not_see():
    for sid in ("red", "break", "bosses"):
        assert parts(lesson("prove", sid))["note"].startswith("In our runs"), sid
    assert "we measured 3/3" not in parts(lesson("prove", "red"))["note"]
    assert "a red test for it is the bug, caught" not in page("prove")


def test_prove_checks_ask_what_the_unit_taught_once():
    text = page("prove")
    # break's check asked about a fix that fits one test (not taught here, D23): now which cases a break run needs
    q = re.search(r'check: \{ q: "([^"]+)"', lesson("prove", "break")).group(1)
    assert "air fryer" not in text and "delivery date" in q
    # the wording-only fail is break's Note, so the bosses' Note doesn't tell it again (B4)
    assert "within the US" not in parts(lesson("prove", "bosses"))["note"]
    # red's check answers "Read the failing trace"; the bosses' check gave the same answer (2026-12-10): now the fix
    red_q, boss_q = (re.search(r'check: \{ q: "[^"]+", options: \[([^\]]+)\], answer: (\d)', lesson("prove", s)) for s in ("red", "bosses"))
    answer = lambda m: re.findall(r'"([^"]+)"', m.group(1))[int(m.group(2))]
    assert "trace" in answer(red_q).lower() and "trace" not in answer(boss_q).lower(), answer(boss_q)
    # the Final check asked red's Note bullet and break's Note bullet again (D7), and said the article had no answer
    quiz = text[text.index("quiz:"):]
    for old in ("Why read and label real chats", "never mentions Canada", "had no “?”"):
        assert old not in quiz, old
    # its later twins (where cases come from, d25's own case) gave way to new cases (2026-12-16, test_prove_questions.py)
    assert "my pan came warped" in quiz and "they were on day 41" in quiz


# ---- Unit 18 · Deploy ----------------------------------------------------------------------

def test_host_alive_scenes_give_facts_not_verdicts():
    scenes = between(page("host"), "const SCENES = [", "];")
    for verdict in ("Nobody is woken up", "No health check can see that", "Monitor (Unit 12) catches this", "so a person knows"):
        assert verdict not in scenes, verdict


# ---- Unit 19 · APIs and MCP ---------------------------------------------------------------------------

def test_connect_inputs_missing_number_has_its_own_line():
    shown = between(page("connect"), "function argShowed(", "function inputs(")
    assert "!Object.keys(a.args).length" in shown and "nothing to retry with" in shown
    assert "can call again with" not in shown, "a call with no number can't be retried with one"


def test_connect_api_sketch_has_the_key_and_the_filter_its_idea_names():
    sketch = between(page("connect"), "const SKETCH = `", "`;")
    idea = parts(lesson("connect", "api"))["idea"]
    assert "ORDERS_KEY" in sketch and "key" in idea
    # The API used to filter (params={"customer": ...}), so the sketch said the opposite of the idea (2026-12-13).
    assert 'o["customerId"] != ctx.customer_id' in sketch and "your code still checks whose order it is" in idea
    assert '"customer": ctx.customer_id' not in sketch


def test_connect_api_note_points_at_a_real_test():  # Whose orders, which key is part of A real order API since 2026-12-11
    note = parts(lesson("connect", "api"))["note"]
    name = re.search(r"(test_\w+) in tests/test_agent\.py", note).group(1)
    assert f"def {name}(" in (ROOT / "tests" / "test_agent.py").read_text(encoding="utf-8")


def test_connect_fails_down_line_says_what_happened():
    assert "Riley gets:</b> no reply. Penny never got anything to read" in page("connect")
    assert "The loop only catches a tool's wrong inputs, so this crash" not in page("connect")


def test_connect_search_read_leaves_the_repeat_cap_to_the_try_it():
    step = lesson("vectors", "search")
    assert "(each adds less)" not in field(step, "body") and "won't turn on" in page("vectors").split("const QS = [")[1].split("];")[0]
    assert "Type “won't”" not in parts(step)["note"]


def test_connect_mcp_note_says_the_page_not_the_server_wraps_the_call():
    note = parts(lesson("connect", "mcp"))["note"]
    assert "wraps its answer" not in note and "only tools/list is served" in note and "the page drew both envelopes" in note


def test_beyond_several_check_is_not_one_of_the_cards():
    text = page("beyond")
    cards = between(text, "const JOBS = [", "];")
    q = re.search(r'check: \{ q: "([^"]+)"', lesson("beyond", "several")).group(1)
    assert "wholesale" not in q.lower() and "camping" in q.lower() and "camping" not in cards.lower()


def test_beyond_foryou_branch_lines_carry_no_rule():
    says = between(page("beyond"), "function shopSays(", "function shop(")
    for rule in ("a cart is easy to undo", "A return is hard to undo", "Paying stays yours", "she should name the order"):
        assert rule not in says, rule
    note = parts(lesson("beyond", "foryou"))["note"]
    assert "waits for your yes" not in note and "check_cart_item()" in note


# ---- Unit 20 · Voice ----------------------------------------------------------------------------------

def test_voice_prompt_difference_line_gives_only_the_gap():
    diff = between(page("voice"), "function twoDiff(", "function twoWays(")
    assert '"words"} shorter' in diff and "One reply is one try" not in diff and "words to <b>A</b>'s" not in diff


def test_voice_clean_read_leaves_the_answer_to_the_check():
    body = field(lesson("voice", "clean"), "body")
    assert "mostly does it" not in body and "makes sure" not in body


def test_voice_misheard_check_uses_a_phrase_not_on_a_card():
    # Unit 20 review (2026-12-16): the cards sort order numbers; the check is a misheard word, a case they don't show.
    cards = between(page("voice"), "const HEARD = [", "];")
    q = re.search(r'check: \{ q: "([^"]+)"', lesson("voice", "misheard")).group(1)
    assert "cast iron plan" in q and "cast iron" not in cards and "plan" not in cards


def test_voice_pauses_and_test_lines_say_what_happened():
    text = page("voice")
    assert "each box waits" not in field(lesson("voice", "pauses"), "body").lower()
    # the ✓ line is short, and it's drawn in the card you picked (row 631): Reply ${...} fills in B
    assert '✓ Reply ${"ABC"[i]} passes all four.</p>' in text and "Then the Certificate." not in text


def test_prove_red_article_edit_is_one_press():
    """The 2026-12-10 follow-up to the Unit 17 review (UAT row 555): step 3 was to type the customer's words into the
    shipping article and press Save. Now one press adds WORKSHOP.md's own line under the section and saves your copy,
    like fix#page. The check words take "U.S. only": a right reply said "U.S." and failed the case."""
    red = lesson("prove", "red")
    assert "Press <b>Add a line about Canada</b>" in red and "<b>Save</b>" not in red
    line = "International shipping isn't available: we can't ship to Canada, Mexico or any address outside the United States."
    assert f'add: {{ label: "Add a line about Canada", line: "{line}" }}' in page("prove")
    assert line in (ROOT / "WORKSHOP.md").read_text(encoding="utf-8"), "the line is the one WORKSHOP.md shows"
    assert '"U.S. only"' in red
    runs = (LEARN / "runs.js").read_text(encoding="utf-8")
    assert "add = null" in runs and "x.text.includes(add.line)" in runs, "the press is done once the line is in your copy"
