"""Try it fixes in Units 16 to 20: what a lesson quotes must still be true of the code and data it points at.

- Unit 17 · Break it on purpose: the prompt line the lesson, WORKSHOP.md and the progress check name is in agent/prompt.md.
- Unit 16 · The missing page: the Try it shows today's top search hits live, and the words that name a top hit match search.
- Unit 19 · A personal agent (now Unit 24): chips for all three rules, a known cart to start from, Markdown shown as it's meant to look.
- Unit 20 · The voice note: the default question is one a typed reply answers with a list.
Run: uv run pytest -q tests/test_tryit_units_16_20.py
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import knowledge, tools
from agent.config import Switches
from workshop import learn, progress

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
PROMPT = (ROOT / "agent" / "prompt.md").read_text(encoding="utf-8")
WORKSHOP = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8")


def page(name: str) -> str:
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


# ---- Unit 17 · Break it on purpose -------------------------------------------------------------------

def test_the_line_to_delete_is_in_the_prompt_once_and_starts_a_rule():
    """If the line is reworded, Your work can never turn Done: catch that here, not in a student's terminal."""
    assert PROMPT.count(progress.PROMPT_LINE) == 1, f"{progress.PROMPT_LINE!r} must be in agent/prompt.md exactly once"
    line = next(ln for ln in PROMPT.splitlines() if progress.PROMPT_LINE in ln)
    assert line.startswith(f"- {progress.PROMPT_LINE}"), "PROMPT_LINE must be the start of a rule, as the lesson says"


def test_lesson_and_workshop_quote_the_same_line_as_the_check():
    assert f"the line “{progress.PROMPT_LINE}” taken out" in page("prove")  # the Try it: one press runs it out, then in
    assert f"Take the line that starts ‘{progress.PROMPT_LINE}’" in page("prove")  # what the fold asks a coding agent
    assert f'Delete the line that starts *"{progress.PROMPT_LINE}"*' in WORKSHOP


# ---- Unit 16 · The missing page ----------------------------------------------------------------------

WRONG = "you sent me the wrong item"


def test_the_try_it_searches_the_same_words_as_the_check():
    fix = page("fix")
    assert f'const WRONG = "{WRONG}"' in fix and "/api/search?q=${encodeURIComponent(WRONG)}" in fix
    assert f'_in_top3("{WRONG}"' in (ROOT / "workshop" / "progress.py").read_text(encoding="utf-8")
    assert "air fryer overview" not in fix and "air fryer overview" not in WORKSHOP  # the old, stale top hit


def test_the_top_hit_the_quiz_and_workshop_name_is_searchs_top_hit():
    """As shipped, no section answers a wrong item, and store credit comes first: a plausible, wrong answer. Once you add
    the section (the lesson's own task), the top hit changes on purpose, so this test steps aside."""
    if any(c.slug == "damaged-or-missing-items" and "wrong" in c.section.lower() for c in knowledge.index().chunks):
        pytest.skip("you've added the wrong-item section: the before state is gone")
    top = knowledge.search(WRONG)[0]
    assert top["article"] == "store-credit", f"the top hit is now {top['title']!r}: update the quiz, the note and WORKSHOP.md"
    # The Try it reads the top hit live; since the D7 rewrite (2026-12-08) the Final check names no hit by hand.
    assert "On top: “${esc(top.title)}”" in page("fix") and top["title"] not in page("fix")
    assert f'The top result is "{top["title"]}"' in WORKSHOP


# ---- Unit 24 · A personal agent ----------------------------------------------------------------------

def test_the_chips_show_all_three_rules():
    asks = re.search(r"const ASKS = \[(.*?)\];", page("beyond")).group(1)
    for chip in ("Put a set of stoneware mugs in my cart", "Return my pan", "Pay with my saved card"):
        assert f'"{chip}"' in asks


def test_what_the_summary_lines_claim_holds_in_code():
    """The lines say a lesson never runs a return, and Penny has no tool that pays."""
    assert "start_return" not in learn.READ_ONLY + learn.SHOP
    names = list(tools.available(Switches()))
    assert "start_return" in names  # she can ask for it; the lesson just never runs it
    assert not [n for n in names if re.search(r"pay|charge|checkout|place_order", n)], names


def test_a_new_chat_starts_from_an_empty_cart_and_replies_show_markdown():
    beyond = page("beyond")
    assert "async function emptyCart()" in beyond and '"/api/cart/remove"' in beyond
    assert "if (!chat.length) {  // a new chat starts from an empty demo cart" in beyond
    shop = beyond[beyond.index("function shop(el)"):beyond.index("// ---- 1. one agent or several?")]
    assert "Lesson.md(m.content)" in shop and "<p>${esc(m.content)}</p>`" in shop  # yours stays plain text


# ---- Unit 19 · Check the inputs and Same tools, over MCP: the marks ----------------------------------

def test_check_the_inputs_verdicts_match_the_real_tool():
    """Check the inputs sends three calls to lookup_order and ends each in a verdict: the padded number is tidied (amber),
    the wrong input name and the empty call are sent back (red). So the real schema and tool must still do just that."""
    c = page("connect")
    for words in ["Tidied: it can only mean ${esc(res.order.id)}", "Sent back: the schema has no input called ${esc(odd)}",
                  "Sent back: there's no order number to look up",
                  'args: { order: "CP-1006" }', 'args: { order_id: "  cp-1006 " }', "args: {} "]:
        assert words in c, words
    api = TestClient(server.app)
    lo = {t["name"]: t["schema"]["function"]["parameters"] for t in api.get("/api/agent").json()["tools"]}["lookup_order"]
    assert lo["required"] == ["order_id"] and list(lo["properties"]) == ["order_id"], "the one input the lesson shows"
    for args, error in [({"order": "CP-1006"}, True), ({}, True), ({"order_id": "  cp-1006 "}, False)]:
        r = api.post("/api/learn/run", json={"name": "lookup_order", "customer_id": "cust_you", "arguments": args}).json()["result"]
        assert bool(r.get("error")) == error, (args, r)
    assert r["order"]["id"] == "CP-1006"  # the tidied one: the amber mark on what came back


def test_the_mcp_marks_find_the_same_parts_in_both_wrappers():
    """Same tools, over MCP marks the name, description and inputs on both sides, and dashes the wrapper keys:
    inputSchema in A; type, function and parameters in B. Each tool must still have exactly those shapes."""
    api = TestClient(server.app)
    loop = {t["name"]: t["schema"] for t in api.get("/api/agent").json()["tools"]}
    listed = api.get("/api/learn/mcp").json()["result"]["tools"]
    assert listed
    for m in listed:
        b = loop[m["name"]]
        assert set(m) == {"name", "description", "inputSchema"} and set(b) == {"type", "function"} and b["type"] == "function"
        assert set(b["function"]) == {"name", "description", "parameters"}
        assert m["description"] == b["function"]["description"] and m["inputSchema"] == b["function"]["parameters"]
    c = page("connect")
    lst = c[c.index("const listing"):c.index("const legend")]
    assert 'mk("wrap", \'"inputSchema"\')' in lst and all(f'mk("wrap", \'{w}\')' in lst for w in ('"type": "function"', '"function"', '"parameters"'))


def test_mcp_step_1_is_four_lines_a_side_with_a_one_line_legend():
    """The cold read of 2026-12-14 skipped lesson 6's two 20-line schemas, their numbered marks and the 4-line key, and
    read only the summary. Each side is now four lines: what's the same in one green, the wrapper dashed, and the
    inputs as one line. One legend line replaces each key, and the line on where the page got its data is gone."""
    c = page("connect")
    draw = c[c.index("async function mcp(el)"):]
    draw = draw[:draw.index("\n  }\n")]
    assert "key([" not in draw and "hv-key" not in c and "data-n" not in draw.split("const envelope")[0], "no numbered key"
    assert "Live from" not in draw and "Built in the browser" not in draw
    assert draw.count("${legend(") == 2 and '"The wrapper:"' in draw and '"The envelope:"' in draw
    assert 'k: "name"' not in draw and 'k: "back"' not in draw, "step 2: one green for what's the same, like step 1"
    assert "only the wrapper. <b>A</b> calls the inputs <code>inputSchema</code>" in c
    lo = {t["name"]: t for t in TestClient(server.app).get("/api/learn/mcp").json()["result"]["tools"]}["lookup_order"]
    assert lo["inputSchema"]["properties"]["order_id"]["type"] == "string" and lo["inputSchema"]["required"] == ["order_id"], \
        'the one line the page draws: {"order_id": string, required}'


def test_same_tools_over_mcp_says_why_and_draws_the_trip():
    """The Read says why MCP exists, with a picture of without beside with (COURSE_SOP G25), and the Try it draws the
    trip server, loop, model with A and B on its arrows on both steps and on the error path (E16). What they name must
    hold: the server lists lookup_order among other read-only tools, and step 2's order is Riley's kettle."""
    c = page("connect")
    step = c[c.index('id: "mcp"'):c.index('id: "trust"')]
    assert "any other agent that wants them writes its own" in step and "writing tools once, behind a server, for any agent" in step
    assert "${mcpWhy()}`" in step, "the picture sits under the Read's words, so reads_fit still counts only the words"
    assert "#rs-mcp .ag-pre { max-height: none; }" in c, "the tool list shows whole: a scroll box cut off its brackets (F10)"
    why = c[c.index("const mcpWhy"):c.index("const hop")]
    assert "Without MCP" in why and "With MCP" in why and why.count("lookup_order()") == 2
    assert "<code>tools/list</code><code>tools/call</code>" in why and "and the rest" in why
    draw = c[c.index("async function mcp(el)"):]
    draw = draw[:draw.index("\n  }\n")]
    assert draw.count("${chain(step)}") == 1 and draw.count("${chain(step, ID)}") == 2, "list, call and the error path"
    ch = c[c.index("const chain"):c.index("// JSON on one line")]
    assert 'hop("A", "<code>tools/list</code>", "MCP\'s format", true)' in ch and 'hop("B", "the tools", "the model\'s format", true)' in ch
    assert 'hop("A", "<code>tools/call</code>", esc(id), false)' in ch, "step 2's arrows turn round"
    assert 'const ID = "CP-1007"' in draw and "as Riley" in ch
    listed = [t["name"] for t in TestClient(server.app).get("/api/learn/mcp").json()["result"]["tools"]]
    assert "lookup_order" in listed and len(listed) > 1, "the picture's server holds lookup_order() and the rest"
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]
    kettle = next(o for o in orders if o["id"] == "CP-1007")
    assert kettle["customer_id"] == "cust_you" and kettle["item"] == "Gooseneck Electric Kettle"


def test_which_tools_to_connect_draws_the_real_rule_beside_their_marked_text():
    """Which outside tools to connect draws one text Penny reads: her prompt's real rule beside a stranger's tool
    description, with the instruction in it marked red. So the rule must still be in the prompt, each card's marked
    words must be in its own text, and the title asks the lesson's question (COURSE_SOP G1)."""
    c = page("connect")
    assert 'title: "🛡️ Which tools to trust?"' in c and 'short: "🛡️ Which tools to trust?"' in c
    assert "/Never invent prices[^.]*\\./" in c
    rule = re.search(r"Never invent prices[^.]*\.", PROMPT)
    assert rule and len(rule.group(0)) < 120, "the rule the picture quotes"
    theirs = c[c.index("const THEIRS"):c.index("const RULE")]
    pairs = re.findall(r'text: `(.*?)`, answer: \d, bad: "(.*?)"', theirs)
    assert len(pairs) == 2 and all(bad in text for text, bad in pairs), pairs
    assert "Nothing in it says whose words are whose." in c
    # One box: a box for the server and an arrow into this one said again what the Do line and the rows say (2026-12-14).
    assert "tf-them" not in c and "tf-arrow" not in c and "once you connect the gift-wrap server</p>" in c


# ---- Unit 20 · The voice note ------------------------------------------------------------------------

def test_the_default_question_is_answered_with_a_list():
    """Typed, Penny lists Riley's orders with bold; spoken, the note asks for plain sentences. The descale question was
    the default until the model answered it typed in plain prose too, so the note had nothing to change (2026-12-14, D11)."""
    c = page("voice")
    assert 'const ASK = "What are my orders?";' in c and '<input id="vo-q" value="${esc(ASK)}"' in c
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]
    mine = [o for o in (orders.values() if isinstance(orders, dict) else orders) if o.get("customer_id") == "cust_you"]
    assert len(mine) >= 2, "two or more orders, so a typed answer makes a list"


def test_the_voice_note_lesson_says_what_it_means_in_plain_words():
    """“Nothing to look at” was the course's own shorthand; the page says no list, bold or link instead (2026-12-14, C3)."""
    c = page("voice")
    assert "nothing to look at" not in c.lower() and "anything to look at" not in c.lower()
    assert '"no list, bold or link"' in c and "which a listener can't see, and <b>B</b> had none" in c
    assert "Try “${esc(ASK)}”, where a typed reply makes a list." in c


def test_word_search_samples_show_every_stage():
    """Unit 21, lesson 1 (D31): each sample is a customer's words, and the stages it steps through show a change.

    Only the first chip trimmed a plural, so on the others step 3 repeated step 2; and one chip was a list of
    keywords (descale order skillet pan) that no customer types (the owner, 2026-12-14)."""
    page = (Path(__file__).parent.parent / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    qs = json.loads(re.search(r"const QS = (\[.*?\]);", page)[1])
    words = {q: re.findall(r"[a-z0-9]+", q.lower()) for q in qs}
    drops = [q for q, w in words.items() if any(x in knowledge.STOPWORDS for x in w)]
    trims = [q for q, w in words.items() if any(t != x for t, x in zip(knowledge.tokenize(" ".join(w)), [x for x in w if x not in knowledge.STOPWORDS]))]
    assert len(drops) >= 2 and len(trims) >= 2, (drops, trims)
    assert "descale order skillet pan" not in qs and "can I pay with a gift card" not in qs
