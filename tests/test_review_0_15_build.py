"""The build of the 2026-12-07 review of Units 0 to 15: the Before vs After page's picks, one block per pick.

Unit 5 (rows 449): Calls per message lost its step-through of Unit 2, lesson 2's turn, which replayed that lesson on the
loop picture Lesson 1 had just shown; the live run is the lesson now. What she reads names the tool results, the bulk of
a long call, and its check is a new scene (Jordan's order history), not Maya's call 3 from the Try it.

Units 10, 0 and 1 (row 452): Kinds of check keeps its sort and names the cost in its idea, its judge bullet cut;
Permissions & handbook's idea is "Give her only what her jobs need." with a new check (an order that ships); Guess the
next word loses its dice Try it (Prompt & examples' A side asks one question 5 times already), so Prompt & examples
opens on the weighted dice. The CRM's JSON gloss, lost in a rewrite, is back.

Units 9, 6 and 4 (rows 453 to 455): Pick a sample says its finding above the table and marks a random pick with no mark;
Ask vs. enforce shows its two halves waiting before the run; A tool's two halves shows two short cards and folds the
JSON and the code, with 4 tools first and "+ 8 more".
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
LOOP = (LEARN / "loop.html").read_text(encoding="utf-8")
TESTS = (LEARN / "tests.html").read_text(encoding="utf-8")
JUDGE = (LEARN / "judge.html").read_text(encoding="utf-8")
PLAN = (LEARN / "plan.html").read_text(encoding="utf-8")
PROMPT = (LEARN / "prompt.html").read_text(encoding="utf-8")
ERRORS = (LEARN / "errors.html").read_text(encoding="utf-8")
GUARD = (LEARN / "guardrails.html").read_text(encoding="utf-8")
TOOLS = (LEARN / "tools.html").read_text(encoding="utf-8")


def step(text: str, sid: str) -> str:
    block = text[text.index("\n    steps: ["):text.index("\n    quiz: [")]
    return next(s for s in re.split(r'\n {6}\{ id: "', block)[1:] if s.startswith(f'{sid}"'))


def options(src: str) -> list[str]:
    return re.findall(r'"([^"]+)"', re.search(r"options: \[(.*?)\]", src, re.S).group(1))


def test_calls_per_message_is_the_live_run_alone():
    walk = step(LOOP, "walk")
    assert 'title: "🔢 The agent loop"' in walk
    assert 'lab: { kind: "ask the model", live: true,' in walk, "one Try it, the live run"
    assert "#wk" not in LOOP and "function states()" not in LOOP and "function walk(" not in LOOP, "the step-through is gone"
    assert "<p>Each model call adds to the bill and to the customer's wait. Riley asks three questions. How many model calls does each one take?</p>" in walk
    assert "link(" not in walk, "it no longer replays Unit 2, lesson 2"


def test_calls_per_message_idea_and_check():
    walk = step(LOOP, "walk")
    assert 'idea: "A message takes as many model calls as its question needs: one, or several."' in walk
    assert "re-sends everything" not in walk, "what goes again on each call is What she reads' point"
    # 2026-12-16 review: two orders and the rule at once was the Note's own bullet (B3); now the lookups depend
    assert "the second needs an order number that only the first returns" in walk
    assert "two orders and the return rule in one message" not in walk
    opts = options(walk)
    assert len(opts) == 3 and opts[0].startswith("Three: one lookup, the next")
    assert len(opts[0]) <= 1.1 * max(len(o) for o in opts[1:]), "the answer isn't the longest by far"
    assert re.search(r"answer: 0,", walk)


def test_what_she_reads_names_the_tool_results_and_asks_a_new_scene():
    ctx = step(LOOP, "context")
    assert "Every tool result goes back to the model on each call, the long ones too." in ctx
    check = ctx[ctx.index("check:"):]
    # 2026-12-16 review: keeping one order's date was the Try it's own "Just the facts" pick (B3); now a trim loses a fact
    assert "Riley said the pan arrived cracked" in check and "Jordan's whole order history" not in check
    opts = options(check)
    assert opts[0] == "She answers as if the pan arrived fine" and re.search(r"answer: 0,", check)
    assert len(opts[0]) <= 1.1 * max(len(o) for o in opts[1:])


def test_nothing_links_the_cut_step_through():
    for f in LEARN.glob("*.html"):
        text = f.read_text(encoding="utf-8")
        assert 'link(5, "Unit 5, lesson 2", "walk")' not in text, f.name


def test_fix_or_test_names_the_cost_and_drops_the_judge_bullet():
    kinds = step(JUDGE, "kinds")  # Unit 11's first lesson since 2026-12-11. Kinds of check became Fix or test? (2026-12-10); the cost line moved to its Note
    assert "a judge costs a model call per reply" in kinds and "Code reads the saved trace on every chat for free" in kinds
    assert "Use a judge only" not in kinds
    assert "sorter(el.querySelector(\"#ft-k\"))" in kinds, "the sort stays"


def test_permissions_idea_and_its_new_check():
    kit = step(PLAN, "kit")
    assert 'idea: "Give her only what her jobs need."' in kit
    check = kit[kit.index("check:"):]
    assert "when their order ships" in check and re.search(r"answer: 0,", check)
    opts = options(check)
    assert len(opts) == 3 and opts[0] == "Read this customer's order status"
    assert len(opts[0]) <= 1.1 * max(len(o) for o in opts[1:]), "the answer isn't the longest by far"


def test_guess_the_next_word_has_no_dice_and_narrow_does_not_lean_on_them():
    nxt, narrow = step(PROMPT, "next"), step(PROMPT, "narrow")
    assert "function dice(" not in PROMPT and 'id="dz"' not in PROMPT and "const DICE" not in PROMPT
    assert "in our runs it said 7 in 20 of 20 tries" in nxt, "the measured 7 stays in the note"
    assert '<span class="ls-from">The model picks each word with weighted dice, so the same question can get different answers.</span>' in narrow
    assert "Asked the same question 5 times" not in narrow


def test_the_crm_glosses_json():
    crm = (LEARN.parent / "crm.html").read_text(encoding="utf-8")
    assert "a JSON file (plain text data) standing in for Shopify." in crm


def test_pick_a_sample_says_its_finding_above_the_table():
    assert '`<p class="ea-find" aria-live="polite">${find}</p><div class="mn-scroll">' in ERRORS, "the finding comes first"
    assert "This draw:" not in ERRORS, "the old line under the table is gone"
    assert '<span class="mk none">no mark</span>' in ERRORS and ".mk.none {" in ERRORS
    assert "Open a chat that says no mark." in step(ERRORS, "sample")
    assert "<th>Picked</th><th>Marks</th><th>Chat</th>" in ERRORS, "a phone sees the marks without scrolling the table"


def test_ask_vs_enforce_shows_the_halves_waiting():
    pairs = step(GUARD, "pairs")
    assert "const waiting = (" in GUARD and '<div id="ae-out" aria-live="polite">${waiting()}</div>' in pairs
    assert 'waiting("Sending it 5 times at once…"' in pairs
    assert '"Not sent yet."' in GUARD and '"Not run yet."' in GUARD


def test_a_tools_two_halves_is_two_cards_and_a_fold():
    halves = step(TOOLS, "halves")
    assert 'const FIRST = ["lookup_order", "list_my_orders", "search_help_center", "start_return"];' in TOOLS
    assert "fewPills(TOOLS.map((t) => t.name), \"lookup_order\")" in halves and "hv-more" in TOOLS
    assert "Show the JSON and the code" in TOOLS and "▸ Show the JSON" not in TOOLS and "hv-fold" in TOOLS
    assert "A Python function, never sent to the model: it runs when the model asks for" in TOOLS
