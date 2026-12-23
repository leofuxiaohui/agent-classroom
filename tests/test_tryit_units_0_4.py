"""The Try its fixed in Units 1 to 4 (prompt, memory, knowledge, tools) say what really happens: each summary is
built from the data, and each claim on the page is one the code or the search backs up. No model calls."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, knowledge, llm, tools

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
page = lambda name: (LEARN / f"{name}.html").read_text(encoding="utf-8")


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


# ---- Unit 4, Which tool?: two tools trade labels, Riley's own kettle ---------------------------------------

def test_which_tool_swaps_two_labels_and_asks_about_rileys_kettle():
    t = page("tools")
    assert "napkins" not in t and "blank out" not in t, "the pick lesson no longer blanks a description"
    asks = json.loads(re.search(r"const ASKS = (\[.*?\]);", t)[1])
    assert asks == ["Where's my kettle?", "How do I descale my kettle?"], "one message for each of the two tools"
    assert 'SWAP = ["list_my_orders", "search_help_center"]' in t
    # A and B side by side: as shipped, then the code behind two labels traded. The labels the model reads stay the same.
    runs = re.search(r"const RUNS = \[(.*?)\n  \];", t, re.S)[1]
    assert re.findall(r'ab: "(\w)", title: "([^"]+)"', runs) == [("A", "Labels match their code"), ("B", "Same labels, code swapped")]
    assert "The labels are the same as in <b>A</b>, on purpose. Only the code behind them traded places." in runs
    assert "names: Object.fromEntries(SWAP.map((k) => [k, other(k)]))" in runs
    assert "descriptions: Object.fromEntries(SWAP.map((k) => [k, ORIG[other(k)]]))" in runs
    assert "tool_a" not in t and "PROMPT_SAYS" not in t, "no third run that hides the names"
    assert "back[c.name] || c.name" in t, "the name the model asks for maps back to the code behind it, for the verdict"
    # Each row is one label, in the same row on both sides; B marks the code behind it as swapped.
    assert "The label: all the model reads" in t and "The code behind it" in t
    assert 'data-label="${k}"' in t and "⇄ swapped" in t and 'class="ab${run.ab === "B" ? " ab-b" : ""}"' in t
    assert ', again' in t and "runs, and nothing warns you." in t and "runs, as in <b>A</b>" in t
    # The difference line names what changed, once both sides are in.
    assert "<b>The difference:</b>" in t and "replies[0] && replies[1]" in t
    assert "In <b>B</b> the very same name ran" in t and "None this time" in t
    # The task wants the swapped run; the check is a new case (COURSE_SOP B3): a wrong description, not B again.
    assert "B traded the code behind the two labels" in t and "Ask “Where's my kettle?” both ways." in t
    assert "A teammate pastes the wrong description onto list_my_orders" in t
    assert '"It picks list_my_orders and gets Riley\'s orders"' in t


def test_a_swap_reaches_the_model_as_the_tools_it_reads(api, monkeypatch):
    sent = []
    monkeypatch.setattr(llm, "chat", lambda messages, schemas=None, *a, **k: sent.append(schemas) or {
        "model": "fake", "content": "", "tool_calls": [{"id": "1", "name": "list_my_orders", "arguments": "{}"}],
        "finish_reason": "tool_calls", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0})
    d = {f["name"]: f["description"] for f in (s["function"] for _, s in tools.available(server.Switches()).values())}
    swapped = {**d, "list_my_orders": d["search_help_center"], "search_help_center": d["list_my_orders"]}
    r = api.post("/api/learn/pick", json={"message": "Where's my kettle?", "descriptions": swapped}).json()
    got = {s["function"]["name"]: s["function"]["description"] for s in sent[0]}
    assert got["list_my_orders"] == d["search_help_center"] and got["search_help_center"] == d["list_my_orders"]
    assert [c["name"] for c in r["tool_calls"]] == ["list_my_orders"]


def test_a_label_swap_trades_names_and_descriptions_and_nothing_else(api, monkeypatch):
    """Run 2 trades two tools' names and descriptions for one call. Penny's prompt, and each tool's inputs, stay put."""
    sent = []
    monkeypatch.setattr(llm, "chat", lambda messages, schemas=None, *a, **k: sent.append((messages, schemas)) or {
        "model": "fake", "content": "", "tool_calls": [{"id": "1", "name": "list_my_orders", "arguments": "{}"}],
        "finish_reason": "tool_calls", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0})
    d = {f["name"]: f["description"] for f in (s["function"] for _, s in tools.available(server.Switches()).values())}
    names = {"list_my_orders": "search_help_center", "search_help_center": "list_my_orders"}
    descs = {**d, "list_my_orders": d["search_help_center"], "search_help_center": d["list_my_orders"]}
    r = api.post("/api/learn/pick", json={"message": "Where's my kettle?", "names": names, "descriptions": descs})
    assert r.status_code == 200 and [c["name"] for c in r.json()["tool_calls"]] == ["list_my_orders"]
    messages, schemas = sent[0]
    fs = [s["function"] for s in schemas]
    shown = [f["name"] for f in fs]
    assert len(shown) == len(set(shown)), "every tool still has a name of its own"
    # The label that reads list_my_orders is the help search's slot: its inputs (a query) came with the code.
    lab = next(f for f in fs if f["name"] == "list_my_orders")
    assert lab["description"] == d["list_my_orders"] and "query" in lab["parameters"].get("properties", {})
    assert "list_my_orders" in messages[0]["content"], "the prompt is the same: only the labels moved"
    # Only Penny's own tools, each to a name of its own.
    for bad in ({"no_such_tool": "x"}, {"list_my_orders": "search_products"}, {"list_my_orders": "Tool A!"},
                {"list_my_orders": "same", "search_help_center": "same"}):
        assert api.post("/api/learn/pick", json={"message": "hi", "names": bad}).status_code == 400, bad
    assert len(sent) == 1, "a bad rename never reaches the model"


# ---- Unit 4, FAQ bot vs agent opens the unit: A live turn folded into it -------------------------------

def test_the_unit_opens_on_faq_bot_vs_agent_and_has_no_live_turn():
    t = page("tools")
    ids = re.findall(r'^      \{ id: "(\w+)"', t, re.M)
    assert ids == ["doer", "halves", "shape", "who", "changes", "least"], ids
    assert "function live(" not in t and "const TURNS" not in t and "const RETURN" not in t and 'id="lt-q"' not in t
    doer = t.split('{ id: "doer"', 1)[1].split("\n      { id: ", 1)[0]
    assert 'class="ls-from"' not in doer, "lesson 1 has nothing to recap"
    # “Held back” isn't told in the Read or the Note: the tag in the result says what didn't happen.
    assert "held back" not in doer.lower()
    for name, words in [("add_to_cart", "your cart is unchanged"), ("start_return", "no return was started"),
                        ("request_credit", "no credit was given"), ("handoff_to_human", "no one was handed your chat")]:
        assert f'{name}: "{words}"' in t, name
    assert "(didn't really run: ${kept[x] || \"nothing changed\"})" in t
    # The count of tools that change things comes first, then two of them "like" examples (2026-12-03: a colon read as
    # the whole list, and 6 of the 12 change things), and the hand-off says what it changes.
    changes = t.split('{ id: "changes"', 1)[1].split("\n      { id: ", 1)[0]
    assert "${actions.length} of ${esc(bot)}'s ${TOOLS.length} <b>change things</b>, like <code>add_to_cart</code>" in changes
    assert "<code>handoff_to_human</code>, which opens a ticket for a person" in changes and "actions.map(" not in changes


def test_someone_elses_order_changes_only_who_is_signed_in(api):
    """The lesson's one press is who's signed in (V3), and the replies are the real tool's: Riley gets not found, Maya
    gets the order, and a guest's chat has no such tool, the same words the loop answers with (agent/loop.py)."""
    who = page("tools").split('{ id: "who"', 1)[1].split("\n      { id: ", 1)[0]
    assert '["cust_you", "Riley (you)"], ["cust_maya", "Maya"], ["guest", "Guest"]' in page("tools")
    assert "threeWays(" in who and "<select" not in who and "Who gets the order back?" in who
    def run(customer, name="lookup_order", args={"order_id": "CP-1001"}):
        return api.post("/api/learn/run", json={"name": name, "customer_id": customer, "arguments": args}).json()["result"]
    assert run("cust_you") == {"error": "not_found: no order with that number on this account"}
    assert run("cust_maya")["order"]["item"] == "Gooseneck Electric Kettle"
    assert run("guest") == {"error": "unknown tool lookup_order"}
    assert run("guest", "list_my_orders", {}) == {"error": "unknown tool list_my_orders"}
    assert "error" not in run("guest", "search_products", {"query": "kettle"}), "a guest still gets the public tools"


def test_two_halves_marks_each_part_the_same_on_both_sides(api):
    """A tool's two halves: the JSON's name and inputs get the same numbered marks as the function's name and
    arguments, so every input the model fills in must be an argument of the code, and the signature must end where
    the page cuts it. The rule checks are marked only where the code really checks a guardrail."""
    t = page("tools")
    for words in ["what the model asks for", "how it tells when the tool fits", "the inputs it fills in",
                  "the same name, so asking for it runs this", "the inputs, as arguments", "never by the model",
                  "runs here, where the model can't skip it", "what goes back to the model"]:
        assert words in t, words
    for tool in api.get("/api/agent").json()["tools"]:
        code, f = tool["code"], tool["schema"]["function"]
        cut = re.search(r"\)\s*(->[^:\n]*)?:\n", code)
        assert cut and code.startswith(f"def {f['name']}(ctx"), tool["name"]
        head, body = code[:cut.start()], code[cut.start():]
        for name in f["parameters"].get("properties", {}):
            assert re.search(rf"\b{name}\b(?=\s*[:=,)])", head), (tool["name"], name)
        assert re.search(r"^[ \t]*return\b", body, re.M), tool["name"]
        body = re.sub(r'"""[\s\S]*?"""', "", body)
        if tool["name"] in ("lookup_order", "start_return", "request_credit", "add_to_cart", "set_cart_quantity", "search_products"):
            assert re.search(r"^[ \t]*if [^\n]*\bguardrails\b", body, re.M), tool["name"]


def test_a_marks_number_is_drawn_inside_its_mark():
    """A number badge used to be its own element before the mark, so on a phone a line could wrap between them and
    leave the 5 at the end of one line and "added" on the next. Now the number is the mark's data-n, drawn by CSS
    inside it. Unit 19 marked code with numbers too until 2026-12-14, when a color and a one-line legend took
    their place, so its marks carry none."""
    t = page("tools")
    assert '` data-n="${r.n}"`' in t and '<mark class="hv-m" data-k="${r.k}"${n}>' in t
    assert '<i class="hv-n" aria-hidden="true">${r.n}</i>' not in t
    assert ".hv-m[data-n]::before { content: attr(data-n);" in t
    c = page("connect")
    assert "data-n" not in c and "hv-n" not in c and '<mark class="hv-m" data-k="${r.k}">' in c


def test_the_yes_turn_holds_start_return_back(api, monkeypatch):
    """Turn 2 says yes: the model asks for start_return, and the lessons' loop doesn't run it (FAQ bot vs agent says so)."""
    replies = iter([{"model": "fake", "content": "", "tool_calls": [{"id": "1", "name": "start_return", "arguments": json.dumps({"order_id": "CP-1006", "reason": "too heavy"})}],
                     "finish_reason": "tool_calls", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0},
                    {"model": "fake", "content": "I can't start it from here.", "tool_calls": [], "finish_reason": "stop", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}])
    monkeypatch.setattr(llm, "chat", lambda *a, **k: next(replies))
    r = api.post("/api/learn/chat", json={"system": "x", "run_tools": True, "customer_id": "cust_you", "messages": [
        {"role": "user", "content": "I want to return my pan, it's too heavy."}, {"role": "assistant", "content": "Shall I start it?"},
        {"role": "user", "content": "Yes, start it."}]}).json()
    assert [(s["name"], s["ran"]) for s in r["steps"]] == [("start_return", False)] and "not_run" in r["steps"][0]["result"]


# ---- Unit 4, Risky tools: the cart's real check, free --------------------------------------------------

@pytest.mark.parametrize("option, quantity, ok, rule", [
    ("Matte black", 12, False, "bad_quantity"), ("Copper", 1, False, "out_of_stock"), ("Matte black", 1, True, "ok")])
def test_the_cart_check_says_what_add_to_cart_would(api, option, quantity, ok, rule):
    r = api.post("/api/learn/cart", json={"product": "Gooseneck Electric Kettle", "option": option, "quantity": quantity}).json()
    assert (r["ok"], r["rule"], r["max"]) == (ok, rule, guardrails.CART_MAX_QUANTITY)
    p = next(i for i in tools.catalog() if i["name"] == "Gooseneck Electric Kettle")
    assert r["reason"] == guardrails.check_cart_item(p, next(o for o in p["variants"]["options"] if o["name"] == option), quantity)[1]


def test_the_cart_marks_turn_the_input_the_rule_caught_red():
    """Risky tools marks the ask, the verdict and what goes back with A tool's two halves' numbers: 3 the inputs, 4 what
    the rule caught, 5 "added". Which input turns red comes from the rule's name, so each rule check_cart_item can
    return must be in the page's map, and the reason the model gets back must start with it."""
    t = page("tools")
    assert 'const caught = { bad_quantity: "quantity", out_of_stock: "option" }[r.rule]' in t
    kettle = next(p for p in tools.catalog() if p["name"] == "Gooseneck Electric Kettle")
    copper = next(o for o in kettle["variants"]["options"] if o["name"] == "Copper")
    assert guardrails.check_cart_item(kettle, None, 12)[1].startswith("bad_quantity:")
    assert guardrails.check_cart_item(kettle, copper, 1)[1].startswith("out_of_stock:")
    for words in ["what the model filled in, and all the check reads", "the rule in code, which caught the ${caught} and says why",
                  "what the model is told, so it can explain"]:
        assert words in t, words


def test_the_cart_check_adds_nothing_and_refuses_what_isnt_sold(api):
    before = tools.cart("cust_you", tools.DATA_DIR)
    api.post("/api/learn/cart", json={"option": "Matte black", "quantity": 1})
    assert tools.cart("cust_you", tools.DATA_DIR) == before
    assert api.post("/api/learn/cart", json={"product": "Toaster", "quantity": 1}).status_code == 404
    assert api.post("/api/learn/cart", json={"option": "Plaid", "quantity": 1}).status_code == 400


def test_risky_tools_runs_the_check_in_the_page_with_no_toaster():
    t = page("tools")
    assert "toaster" not in t.lower()
    chips = re.findall(r'label: "([^"]+)", option: "([^"]+)", quantity: (\d+)', t)
    assert chips == [("Kettle × 12", "Matte black", "12"), ("Kettle in Copper", "Copper", "1"), ("Kettle × 1", "Matte black", "1")]
    assert 'api("/api/learn/cart"' in t and "mount: (el) => cartCheck(" in t


# ---- Unit 2, Trim long chats: a fact is lost only when no kept message has it ---------------------------

def test_trim_finds_each_fact_in_every_kept_message():
    m = page("memory")
    long = re.findall(r'\["(user|assistant)", "(.*?)"\]', m.split("const LONG = [")[1].split("].map(")[0])
    assert len(long) == 11
    gone = lambda pat: len(long) - 1 - max(i for i, (_, c) in enumerate(long) if re.search(pat, c))
    # Jordan is named in message 1 and again in Penny's reply, so the name goes only when both are cut: keep 9.
    assert (gone(r"\bJordan\b"), gone(r"(?i)\bchip on\b")) == (9, 8)
    assert "cut > 0" not in m and "cut > 2" not in m
    assert "NEEDS.filter((f) => !kept.some((m) => f.re.test(m.content)))" in m
    assert 'message${k === 1 ? "" : "s"}' in m, "1 message, not 1 messages"
    # The note says why trimming by age drops facts; it no longer retells how many messages this run kept.
    assert "goneAt" not in m and "Keep ${LONG.length - 1}" not in m
    # With only the name gone the last question still makes sense: only a lost chip makes it a puzzle.
    assert 'gone.includes(NEEDS[1]) ? "So “what should I do about the chip?” is a puzzle to it."' in m


def test_two_calls_says_whose_chat_the_recording_is(api):
    assert "another customer," in (LEARN / "loop.html").read_text(encoding="utf-8")  # the lesson is Unit 5's now
    assert api.get("/api/agent/run").json()["customer"].split()[0] == "Maya"


# ---- Unit 1, Prompt & examples: lead with the dodges; a hedged 30 days isn't the rule --------------------

def test_narrow_leads_with_the_guesses_and_counts_only_straight_rules():
    p = page("prompt")
    body = p.split("function narrow(el)")[1].split("// ---- 2. and examples")[0]
    assert "&& !hedged(x)" in body, "“possibly 30 days” doesn't count as giving the rule"
    assert "<b>A</b> ${side(a)}" in body and "in about half the words" in body
    assert "A ran ${spread(a)}" not in body
    hedge = re.compile(re.search(r"const HEDGE = /(.*)/i;", body)[1].replace("\\\\", "\\"), re.I)
    assert hedge.search("Many retailers allow 30 days, possibly more.") and not hedge.search("Yes, 30 days from delivery.")


# ---- Unit 3, Keyword misses: every chip really misses the top 3 -----------------------------------------

MISS_RE = re.compile(r'"([^"]+)": \{ article: "([a-z-]+)", section: "([^"]+)", say: "([^"]+)", has: "([^"]+)",\s+add: "([^"]+)" \}')


def misses_on_page():
    k = page("knowledge")
    return {q: dict(zip(("article", "section", "say", "has", "add"), rest)) for q, *rest in MISS_RE.findall(k.split("const MISSES = {")[1].split("};")[0])}


def rank(api, q, **extra):
    rows = api.get("/api/learn/explain", params={"q": q, "k": 500, **extra}).json()["results"]
    return rows, next((i for i, r in enumerate(rows) if (r["article"], r["section"]) == (extra.get("article"), extra.get("section"))), None)


def test_every_miss_ranks_below_the_top_3(api):
    k, misses = page("knowledge"), misses_on_page()
    assert set(misses) == {"how long do I have to send it back", "my mugs showed up smashed", "can I swap it for another colour", "how much to send it overnight"}
    assert "won't turn on" not in k and "power up" not in k
    for q, m in misses.items():
        assert m["say"] in q, f"{q!r}: the word pair's left side is the customer's own words"
        rows = api.get("/api/learn/explain", params={"q": q, "k": 500}).json()["results"]
        at = next((i for i, r in enumerate(rows) if (r["article"], r["section"]) == (m["article"], m["section"])), None)
        assert at is None or at >= 3, f"{q!r}: {m['section']} ranks {at + 1}, inside the top 3 Penny reads"
        chunk = next(c for c in api.get("/api/learn/chunks", params={"article": m["article"]}).json()["chunks"] if c["section"] == m["section"])
        assert m["has"].lower() in f"{m['section']} {chunk['text']}".lower(), f"{q!r}: the article's word is in the chunk"
        said = set(knowledge.tokenize(m["say"]))
        assert not said & set(knowledge.tokenize(f"{m['section']} {chunk['text']}")), f"{q!r}: the chunk lacks the customer's word"


def test_fix_it_adds_the_customers_words_and_puts_the_chunk_first_on_a_copy(api):
    misses, art = misses_on_page(), Path(knowledge.ARTICLES_DIR)
    before = {p.name: p.read_text(encoding="utf-8") for p in art.glob("*.md")}
    for q, m in misses.items():
        assert m["say"].lower() in m["add"].lower(), f"{q!r}: the line added is in the customer's words"
        assert m["add"].lower().rstrip(".?!") not in q.lower(), f"{q!r}: the line doesn't copy the question"
        plain, _ = rank(api, q)
        rows, at = rank(api, q, article=m["article"], section=m["section"], add=m["add"])
        assert at == 0, f"{q!r}: with the line added, {m['section']} ranks {at}, not first"
        assert m["add"] in rows[0]["text"]
        again, _ = rank(api, q)
        assert again == plain, "the fix was a copy: the next search is as before"
    assert {p.name: p.read_text(encoding="utf-8") for p in art.glob("*.md")} == before, "the articles on disk don't change"
    m = misses["how long do I have to send it back"]
    orig = next(c for c in api.get("/api/learn/chunks", params={"article": m["article"]}).json()["chunks"] if c["section"] == m["section"])["text"]
    rows, at = rank(api, "send it back", article=m["article"], section=m["section"], add="send it back " * 40)
    assert rows[at]["text"] == f"{orig} {('send it back ' * 40).strip()[:300]}", "the line added is capped at 300 characters"
    k = page("knowledge")
    assert "Add Riley's words to the article" in k and "This was a copy" in k


def test_search_as_a_tool_starts_with_lesson_3s_miss(api):
    k = page("knowledge")
    qs = re.search(r"const TOOL_QS = (\[.*?\]);", k)[1]
    first = json.loads(qs)[0]
    assert first == ["How long do I have to send it back?", "missed in lesson 3"]
    assert first[0].lower().rstrip("?") in {q.lower() for q in misses_on_page()}, "lesson 4's first question is lesson 3's miss"
    assert '<textarea id="lv" class="ls-line" rows="1" aria-label="A question for Penny">${esc(TOOL_QS[0][0])}</textarea>' in k, "and it's in the box to start"
    assert "It also ran before every question" not in k, "lesson 2's search ran on every question; the Read says so"
    assert "words the model added that you didn't say" in k and "The article didn't change; the query did." in k


def test_search_as_a_tool_labels_the_chunks_and_says_why_when_the_help_center_wasnt_searched(api):
    """The rules in web/learn/knowledge.html (came, job, fromPrompt), mirrored here on the real prompt and tools."""
    k = page("knowledge")
    assert "What came back: the top ${n > 1 ? `${n} chunks` : \"chunk\"}" in k and "article it's from. The model reads only" in k
    p = api.get("/api/learn/prompt").json()
    # Another tool ran: the page quotes its description up to the first ":" or ".", brackets left out. Each stays short.
    for t in p["tools"]:
        f = t["function"]
        job = re.split(r"[:.](?=\s|$)", re.sub(r"\s*\([^)]*\)", "", f["description"]))[0].strip()
        assert 3 <= len(job.split()) <= 21 and "e.g" not in job, (f["name"], job)
    assert "No help center search: it used" in k and "That's a different tool from the help center search." in k
    # No tool: the prompt's sentence that shares 3 or more words with the reply. A returns answer finds the returns
    # line; a greeting finds nothing and keeps the plain note.
    skip = set(re.search(r'const SKIP = new Set\(\("([^"]*)"\)', k)[1].split(" "))
    def bag(t):
        return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", t.lower()) if re.search(r"\d", w) or (len(w) > 3 and w not in skip)}
    filled = re.sub(r"\{(\w+)\}", lambda m: str(p["values"].get(m[1], m[0])), p["template"])
    def from_prompt(reply):
        best, most = "", 2
        for s in re.split(r"\n+|(?<=[.!?])\s+", filled):
            n = len(bag(s) & bag(reply))
            if n > most:
                best, most = re.sub(r"^[-*\s]+", "", s).strip(), n
        return best
    days = p["values"]["return_window"]
    assert from_prompt(f"You have {days} days from delivery to start a return.") == f"Returns: {days} days from delivery."
    assert from_prompt("Hi! How can I help?") == "" and "No search this time. The model decided it didn't need one." in k
    assert "No search: the answer was already in the prompt" in k and "Ask again, and it may check anyway." in k
    # The task's "Show me" uses the kettle question, which searches every time; the returns question often doesn't.
    kettle = json.loads(re.search(r"const TOOL_QS = (\[.*?\]);", k)[1])[2][0]
    assert kettle.startswith("My kettle's light") and f"Press the kettle question, “{kettle}”." in k


# ---- Unit 3, How search finds it: the counts add up, the article as written, the store link -----------

def test_the_search_counts_add_up_and_each_match_links_to_the_store(api):
    k = page("knowledge")
    qs = json.loads(re.search(r"const QS = (\[.*?\]);", k)[1])
    assert "explain(q, 500)" in k, "the page asks for every match, so its own and the other matches add up"
    for q in qs:
        d = api.get("/api/learn/explain", params={"q": q, "k": 500}).json()
        assert len(d["results"]) == d["matched"] >= 3, q
        top = d["results"][0]["article"]
        a = api.get("/api/learn/chunks", params={"article": top}).json()
        here = sum(r["article"] == top for r in d["results"])
        assert 1 <= here <= len(a["chunks"]), q
        text = (Path(__file__).resolve().parent.parent / "data" / "articles" / f"{top}.md").read_text(encoding="utf-8")
        for c in a["chunks"]:  # As written shows each chunk as "## heading" and its text, as in the file
            assert c["section"] == "Overview" or f"## {c['section']}" in text, (top, c["section"])
        for slug in {r["article"] for r in d["results"]}:
            assert api.get(f"/articles/{slug}").status_code == 200, slug
        for r in d["results"]:  # each score is the points its words add, as the Score part shows them
            assert r["parts"] and abs(sum(p["points"] for p in r["parts"]) - r["score"]) < 0.02, (q, r["section"])
        assert [r["score"] for r in d["results"]] == sorted((r["score"] for r in d["results"]), reverse=True), q
    assert "Read it on the store ↗" in k
    assert "with no word in common, never reach it." in k and "with no word in common never reach it." in k


def test_the_search_walks_through_cut_words_score_and_top_3():
    k = page("knowledge")
    stages = re.findall(r'\["(\w+)", ?"([\w ]+)"\]', re.search(r"const STAGES = \[(.*?)\];", k)[1])
    assert stages == [("cut", "Cut"), ("words", "Words"), ("score", "Score"), ("top", "Send")]
    assert '<p class="ls-wait">Searching' in k, "a Search says it is working before the new answer comes"
    assert '<input type="range" min="1"' in k and 'id="fd-k"' in k and "setting is 3)" in k, "the cut-off slider, and Penny's setting stays 3"
    assert "the cut-off: nothing below it reaches the model" in k
    # 3 is Penny's setting, not a law of search: the page says so, and names the line of code that sets it.
    assert "always sends 3" not in k and "Penny sends 3, a setting you can change" in k
    assert "<code>k=3</code> in <code>agent/tools.py</code>" in k
    assert re.search(r"knowledge\.search\(query, k=3\b", (LEARN.parent.parent / "agent" / "tools.py").read_text(encoding="utf-8")), "the Note quotes this setting"
    assert "That is the <b>index</b>" in k, "the index is said before the Words part counts chunks in it"
    assert "Step " not in k, "the parts are numbered, never called steps"
    assert "Show the other ${n(left)}</button>" in k and "Show only the top ${fold(k)}" in k, "the folded rows open with a button"
    assert "d.results.length - at > 2 ? at : d.results.length" in k, "1 or 2 rows left over never fold"
    assert "delete el.dataset.all;" in k, "a new search starts folded"
    assert "share a word with it" not in k and 'share${d.matched === 1 ? "s" : ""} a word with the question' in k, "each count in the strip says what it counts: chunks"


def test_b_words_are_marked_and_everyday_words_never_are():
    k = page("knowledge")
    skip = set(re.search(r'const SKIP = new Set\(\("([^"]+)"\)', k)[1].split())
    assert {"means", "usually", "above", "still", "might"} <= skip, "words any answer could use don't count as the chunks'"
    assert 'm.className = "kn-w"' in k and "markWords(out.querySelector(\"#r-yes .ls-md\"), diff.words)" in k
    assert 'm.style.setProperty("--c", RANK[words.get(norm(w))])' in k, "each mark wears the color of the chunk it came from"
    assert "innerHTML = html" not in k, "marks are built as nodes from the raw text, never by pasting escaped HTML back"
    assert "<b>${got} of <b>B</b>'s words</b>" in k and "0 of <b>B</b>'s words · rode along, ${n(wordsIn(d.results[i].text))} words" in k
    assert "det.open = !!got;" in k, "a chunk that gave words is open, one that gave none folded"
    assert "added ${n(idle.reduce((s, i) => s + wordsIn(chunks[i].text), 0))} words to <b>B</b>'s request and nothing to its answer. That's the price of sending" in k
    assert "the trade-off on" not in k and "the cost of sending" not in k, "the line says what the extra chunks buy, not a name for it"
    assert "yet still said ${shared === 1 ? `one of the chunks' words, ${said}" in k and "sharedW.slice(0, 4)" in k, "the chunks' words A said too are named, never just counted"


def test_the_ab_picks_up_the_search_and_shows_each_request_as_blocks():
    k = page("knowledge")
    assert 'if (rag && rag.value.trim() !== q.trim()) { rag.value = q; el.querySelector("#rag-out").innerHTML = ""; }' in k, "a search above fills the A/B box"
    assert "The question you searched above, so <b>B</b> gets the same top 3." in k and "Your own question" in k
    assert 'sends("A", [blk("Rules"' in k and 'blk(`Chunk ${i + 1}`, wordsIn(r.text), RANK[i]' in k, "B's request: rules, the chunks, the question"
    assert "Behind the scenes" not in k.split('kind: "compare"')[1].split("html:")[0], "the blocks show the request, not the JSON"
    assert "<button>Ask A and B</button>" in k and "Search and ask" not in k


# ---- Unit 4, FAQ bot vs agent: the button Penny leaves sits right under her answer -------------------------

def test_the_compare_draws_pennys_buttons_under_her_answer_like_her_chat():
    t, eng = page("tools"), (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert "const reply = (r, under = \"\")" in eng and '<div class="ls-md">${md(r.content)}</div>` : ""}${under}' in eng, \
        "reply() puts `under` straight after the words, before the tokens line"
    side = t[t.index("const side = (head, r) =>"):t.index("// One line on what differed")]
    assert 'class="cl-link"' in side and "Open ${esc(l.title)} →" in side and 'target="_blank"' in side, "the store chat's button, opening in a new tab"
    assert "reply(r, under)" in side and "No button under this answer" in side
    assert "Buttons under the answer" not in t and "🔗" not in side, "the old list below Behind the scenes is gone"
