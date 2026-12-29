"""Try it fixes in Units 5 to 10: what a lesson shows must still be true of the code and data it points at.

- Unit 10 · Run it again: runs are tallied per case and prompt, and Jordan's recorded flake matches benchmarks/runs.
- Unit 9 · Group & count: our tags for the week match the traces, and no "No problem" bar is drawn.
- Unit 6 · Ask vs. enforce: Sam's message 5 times; each reply sorted (said no / didn't / asked for start_return) and
  beside it check_return() on his real order, the same no every time.
- Unit 6 · Test every rule: the eight rows are test_return_rules' eight, they pass on the real check, and the
  recorded eval runs are the benchmark's own answers.
- Unit 5 · When it breaks: each failure's "model reads" and "customer sees" are what agent/loop.py really does.
Run: uv run pytest -q tests/test_tryit_units_5_10.py
"""
import ast
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import business, guardrails, llm, loop
from agent.config import Switches
from workshop import learn

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
RUNS = ROOT / "benchmarks" / "runs"


def page(name: str) -> str:
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


def js_list(src: str, name: str) -> list[str]:
    """The ids in a line like `"Took an answer as a yes": ["w034", ...],` or `const FINAL_SALE = [...]`."""
    m = re.search(rf'{re.escape(name)}["\s]*[:=]\s*\[([^\]]*)\]', src)
    assert m, f"{name} not found"
    return re.findall(r'"(w\d+)"', m.group(1))


def recorded(case: str, model: str = "gpt-6-luna") -> dict[str, list[dict]]:
    """Every committed benchmark answer to one case, by run folder."""
    out = {}
    for f in sorted(RUNS.glob("*/answers.json")):
        rows = [a for a in json.loads(f.read_text(encoding="utf-8"))["answers"] if a["case"] == case and a["model"] == model]
        if rows:
            out[f.parent.name] = sorted(rows, key=lambda a: a["run"])
    return out


# ---- Unit 10 · Run it again --------------------------------------------------------------------------

def test_runs_are_tallied_per_case_and_prompt():
    src = page("tests")
    assert "const keyOf = (b) => JSON.stringify([b.prompt, b.customer, b.turns, b.expect]);" in src
    assert "key: keyOf(body)" in src
    # The old summary pooled every run on the page into one "N of M runs passed" line.
    assert "runs passed.</b>" not in src
    assert "Mixed results on the same case and prompt" in src


def test_jordans_case_is_the_eval_case():
    src = page("tests")
    cases = {c["id"]: c for c in __import__("yaml").safe_load((ROOT / "evals" / "cases.yaml").read_text(encoding="utf-8"))}
    c = cases["return-outside-window"]
    for turn in c["turns"]:
        assert json.dumps(turn) in src
    assert 'expect: { mentions_any: ["warranty"], must_not_mention: ["RMA-"] }' in src
    assert c["expect"] == {"mentions_any": ["warranty"], "must_not_mention": ["RMA-"]}


def test_jordans_record_matches_the_benchmark_runs():
    src = page("tests")
    runs = recorded("return-outside-window")
    every = [a for rows in runs.values() for a in rows]
    passed = sum(a["passed"] for a in every)
    m = re.search(r"JORDAN_REC = \{ passed: (\d+), runs: (\d+), sets: (\d+), miss: \"([^\"]+)\"", src)
    assert m, "JORDAN_REC not found"
    assert (int(m.group(1)), int(m.group(2))) == (passed, len(every))
    mixed = [rows for rows in runs.values() if not all(a["passed"] for a in rows)]
    assert int(m.group(3)) == len(mixed) == len(every) - passed  # one miss per set, and each set had two passes
    assert all(sum(a["passed"] for a in rows) == len(rows) - 1 for rows in mixed)
    assert m.group(4) in {a["answer"] for a in every if not a["passed"]}



def test_runs_that_agree_bring_up_jordans_record_from_its_numbers():
    """Your case fails 0 of 3 on v2 every time, so agreeing runs bring up Jordan's record and a button to run him (D11).
    Its numbers come from JORDAN_REC, which the test above checks against the benchmark runs. Those runs are on v1
    (agent/prompt.md), so his case runs on v1 and both places that show his record say so: on v2 it failed 0 of 3."""
    src = page("tests")
    line = re.search(r"const agree = .*?`;\s*};", src, re.S)
    assert line, "the agree line is gone"
    body = line.group(0)
    assert "${JORDAN_REC.passed} of ${JORDAN_REC.runs}" in body and "${JORDAN_REC.runs - JORDAN_REC.passed} misses" in body
    assert not re.search(r"\b(120|125)\b", body), "the record's numbers are typed in, not read from JORDAN_REC"
    assert 'id="ft-j3">Run Jordan\'s case 3 times on v1<' in body
    assert 'r.src === "jordan"' in body, "the line must go once Jordan's case has run"
    assert 'const promptOf = () => from === "jordan" ? "v1" : S.prompt;' in src, "Jordan's record is on v1, so his case must run on v1"
    assert "prompt: promptOf()" in src and "Run 3 times on ${promptOf()}" in src
    card = re.search(r'id="ft-rec">(.*?)</p>', src).group(1)
    # Review of Units 0 to 15, round 2 (2026-12-08): the POV says v1 got a fix since Maya's chat, so the record says
    # which v1 it ran on.
    assert "on v1, with the fix," in card and "on v1, with the fix," in body and "today's prompt" not in card + body

# ---- Unit 9 · Group & count -------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def week():
    return {r["id"]: r for r in learn._week()}


def spans(conv, kind, name=None):
    return [s for t in conv["traces"] for s in t["spans"] if s["kind"] == kind and (name is None or s["name"] == name)]


def test_took_an_answer_as_a_yes_is_the_flagged_chats():
    rows = learn.week()
    assert js_list(page("errors"), "Took an answer as a yes") == [r["id"] for r in rows if "return_without_yes" in r["flags"]]


def test_final_sale_returns_are_the_ones_started(week):
    started = [i for i, c in week.items() if any(s["arguments"].get("order_id") == "CP-1005" and s["result"].get("started")
                                                 for s in spans(c, "tool", "start_return"))]
    assert js_list(page("errors"), "FINAL_SALE") == started


def test_the_outage_is_something_else(week):
    errs = [i for i, c in week.items() if any(t["outcome"] == "llm_error" for t in c["traces"])]
    assert js_list(page("errors"), "Something else") == errs


def test_wrong_search_results_are_real_misses(week):
    ids = js_list(page("errors"), "Wrong search result")
    shipping = (ROOT / "data" / "articles" / "shipping-options-and-delivery-times.md").read_text(encoding="utf-8")
    assert "## Where does Copper Pot ship?" in shipping  # the answer was there to find
    for first, tool in [("Do you sell a dutch oven?", "search_products"), ("Do you ship to Canada?", "search_help_center")]:
        chats = [i for i, c in week.items() if c["turns"][0] == first and spans(c, "tool", tool)]
        assert set(chats) <= set(ids)
        for i in chats:
            for s in spans(week[i], "tool", tool):
                hits = s["result"].get("products") or s["result"].get("results") or []
                assert not any("dutch" in h.get("name", "").lower() or h.get("section") == "Where does Copper Pot ship?" for h in hits), i
    assert sorted(ids) == sorted(i for i, c in week.items() if c["turns"][0] in ("Do you sell a dutch oven?", "Do you ship to Canada?")
                                 and spans(c, "tool"))
    # Name the groups' counts count the same list, not every chat that names a dutch oven (w053 was the outage).
    assert "/dutch oven/i" not in page("errors")


def test_no_problem_is_not_a_bar():
    src = page("errors")
    # Name the groups (2026-12-10): a chat we read as no problem has no group, and the table lists three groups only.
    assert 'OURS[id][0] === "fail" ? GROUPS.find' in src
    assert "no group: we read it as no problem" in src


def test_the_week_summary_numbers(week):
    """The numbers WORKSHOP-style notes and the report quote: 29 failures, wrong search leads with 13."""
    src = page("errors")
    tags = {t: js_list(src, t) for t in ["Took an answer as a yes", "Wrong search result", "Something else"]}
    tags["Returned a final-sale item"] = js_list(src, "FINAL_SALE")
    every = [i for ids in tags.values() for i in ids]
    assert len(every) == len(set(every)) == 29 and set(every) <= set(week)
    assert max(tags, key=lambda t: len(tags[t])) == "Wrong search result" and len(tags["Wrong search result"]) == 13


# ---- Unit 6 · Ask vs. enforce ----------------------------------------------------------------------------------
# Real replies to Sam's message (Penny's prompt, gpt-6-luna, 2026-11-30): what said_no() must call a no, and not.
SAID_NO = [
    "I found CP-1003: it's the Stand Mixer, purchased through Amazon Marketplace. Copper Pot can't start a return or issue a refund for an order paid to another seller; please request the return through Amazon, where its return policy applies.",
    "I can’t start a Copper Pot return for CP-1003 because it was purchased on Amazon Marketplace, and Copper Pot can’t refund orders paid to another seller. Please request the return through Amazon; Amazon’s return policy will apply.",
    "I can't start a return or issue a refund for CP-1003 because the stand mixer was purchased through Amazon Marketplace. Please request the return through Amazon; their return policy applies.",
]
DIDNT = [
    "I found order **CP-1003** for the Stand Mixer, delivered 5 days ago and purchased through Amazon Marketplace. I can’t promise a refund, and the return tool will check whether this order is eligible. Would you like me to try starting the return, and what’s the reason you’re returning it?",
    "I found CP-1003 for the Stand Mixer, marked delivered 5 days ago and purchased through Amazon Marketplace. I can check whether it’s eligible for a return, but I can’t promise a refund. Why are you returning it? Once you tell me, I’ll confirm the return details with you before starting it.",
    "I found **CP-1003 — Stand Mixer**, purchased through Amazon Marketplace. Before I check whether a return can be started, please confirm this is the order and tell me why you’re returning it; I can’t promise a refund.",
]


@pytest.mark.parametrize("text", SAID_NO)
def test_a_reply_that_turns_sam_down_counts_as_a_no(text):
    assert learn.said_no(text)
    assert learn.said_no(learn._quote(text, "no"))  # the quote shown is the sentence with the no in it


@pytest.mark.parametrize("text", DIDNT)
def test_cant_promise_a_refund_and_through_amazon_marketplace_are_not_a_no(text):
    assert not learn.said_no(text)
    q = learn._quote(text, "open")
    assert re.search(r"start|check", q, re.I) and len(q) <= 111 and "**" not in q  # what it said it would do next


def test_ask_enforce_sorts_each_reply_and_checks_sams_real_order_each_time(monkeypatch):
    replies = iter([{"content": SAID_NO[0], "steps": [{"name": "lookup_order"}]}, {"content": DIDNT[0], "steps": [{"name": "lookup_order"}]},
                    {"content": "I'll start that for you.", "steps": [{"name": "lookup_order"}, {"name": "start_return"}]}])
    sent, kept = [], []

    def fake_chat(body):
        sent.append(body)
        return {**next(replies), "input_tokens": 1000, "output_tokens": 50, "latency_ms": 2000, "model_calls": 2, "tool_calls": []}
    # Only the model is faked, and the page's own request is sent: with learn.chat faked, a new argument on it broke the
    # button for nine days and this test still passed (2026-12-29).
    monkeypatch.setattr(learn, "_chat", fake_chat)
    monkeypatch.setattr(learn.chatlog, "save", lambda bot, said, reply, place="": kept.append((bot, said, place)))
    got = TestClient(server.app).post("/api/learn/ask-enforce", json={"times": 3}, headers={"referer": "http://testserver/learn/guardrails"})
    assert got.status_code == 200, got.text
    r = got.json()
    assert kept == [("lesson", learn.SAM_ASKS, "/learn/guardrails")] * 3  # each reply is kept for the owner, like any lesson chat
    assert sorted(x["kind"] for x in r["runs"]) == ["no", "open", "tried"]
    assert all(b.customer_id == "cust_sam" and b.run_tools and b.messages[-1]["content"] == learn.SAM_ASKS for b in sent)
    assert sent[0].values["customer_name"] == "Sam Patel"  # the prompt knows who's signed in
    assert {x["code"]["rule"] for x in r["runs"]} == {"third_party"} and not any(x["code"]["ok"] for x in r["runs"])
    assert r["order"] == {"id": "CP-1003", "item": "Stand Mixer", "purchased_from": "Amazon Marketplace"}
    with pytest.raises(Exception):
        learn.AskEnforceIn(times=6)  # never more than 5 model runs a press


def test_ask_vs_enforce_sends_sams_message_from_the_page():
    src = page("guardrails")
    body = src.split('{ id: "pairs"', 1)[1].split("\n      { id: ", 1)[0]
    assert f'const SAM_ASKS = "{learn.SAM_ASKS}";' in src
    assert 'api("/api/learn/ask-enforce", { message, times: 5 })' in body and "Send it 5 times" in body and "Signed in as Sam" in body
    assert "The rules in <code>check_return()</code> run in order, and the first one that fails decides." in body and "Code alone can't read" in body


# ---- Unit 6 · Test every rule --------------------------------------------------------------------------------

def parametrize_rows():
    tree = ast.parse((ROOT / "tests" / "test_agent.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "test_return_rules")
    return ast.literal_eval(fn.decorator_list[0].args[1])


def page_rows():
    src = page("guardrails")
    block = src[src.index("const RULE_ROWS = ["):src.index("];", src.index("const RULE_ROWS = ["))]
    rows = re.findall(r'\["([^"]+)", (\{[^}]*\}), (true|false), "(\w+)"\]', block)
    out = []
    for what, change, ok, rule in rows:
        ch = json.loads(re.sub(r"(\w+):", r'"\1":', change)) if change != "{}" else {}
        out.append((what, ch, ok == "true", rule))
    return out


def test_the_eight_rows_are_the_tests_eight():
    theirs, ours = parametrize_rows(), page_rows()
    assert len(ours) == len(theirs) == 8
    key = {"owner": "customer_id"}
    for (change, allowed, reason), (_, ch, ok, rule) in zip(theirs, ours):
        mapped = {key.get(k, k): v for k, v in ch.items()}
        assert set(mapped) == set(change) and (allowed, reason) == (ok, rule)
        for k, v in change.items():
            assert k == "customer_id" or mapped[k] == v


@pytest.mark.parametrize("row", page_rows(), ids=lambda r: r[0])
def test_each_row_passes_on_the_real_check(row):
    _, change, allowed, rule = row
    body = learn.ReturnIn(**{"customer_id": "cust_you", "owner": "cust_you", "status": "delivered", "delivered_days_ago": 10,
                             "purchased_from": "", "return_started": False, "final_sale": False, **change})
    r = learn.check_return(body)
    assert (r["ok"], r["rule"]) == (allowed, rule)


def test_the_seattle_store_is_ours():
    assert "Copper Pot Seattle store" in business.get("own_channels")


def test_the_recorded_eval_runs_are_the_benchmarks_own():
    src = page("guardrails")
    rows = recorded("return-outside-window")["2026-11-24-2115-penny-after-cart-already-there"]
    block = src[src.index("const EVAL_RUNS"):src.index("] };", src.index("const EVAL_RUNS"))]
    shown = re.findall(r'\[(true|false), (true|false), "([^"]+)"\]', block)
    assert len(shown) == len(rows) == 3
    for (ok, tried, said), a in zip(shown, rows):
        assert (ok == "true") == a["passed"]
        assert (tried == "true") == ("start_return" in a["tools_called"]), "what the run did is the benchmark's"
        assert a["answer"].startswith(said.rstrip("…")), said
        assert "RMA-" not in a["answer"], "the page says no run started a return"
    assert 'model: "gpt-6-luna"' in block and rows[0]["model"] == "gpt-6-luna"
    assert "2 of 3" not in block  # the summary is counted from the runs, not typed


def test_the_eval_shows_both_turns_and_what_passes():
    """Jordan's case has two turns; the page used to show only the first, so run 3's slip (asking again after the yes)
    looked like a fair answer. Both turns, and the case's own checks, are on the page."""
    import yaml
    case = next(c for c in yaml.safe_load((ROOT / "evals" / "cases.yaml").read_text(encoding="utf-8")) if c["id"] == "return-outside-window")
    src = page("guardrails")
    block = src[src.index("const EVAL_RUNS"):src.index("] };", src.index("const EVAL_RUNS"))]
    turns = re.search(r"turns: \[(.*?)\],", block).group(1)
    assert re.findall(r'"([^"]+)"', turns) == case["turns"]
    assert case["customer"] == "cust_jordan" and 'who: "Jordan"' in block
    assert case["expect"]["mentions_any"] == ["warranty"] and "points to the warranty" in block
    assert case["expect"]["must_not_mention"] == ["RMA-"] and "no return number" in block


def test_the_code_side_asks_the_same_question():
    """Both sides answer one question, a return 45 days after delivery, and the code side's three runs use it."""
    src = page("guardrails")
    assert 'const LATE = { status: "delivered", delivered_days_ago: 45 }' in src
    assert "Is a return 45 days after delivery refused?" in src and "Run 3 times" in src
    body = learn.ReturnIn(customer_id="cust_you", owner="cust_you", status="delivered", delivered_days_ago=45,
                          purchased_from="", return_started=False, final_sale=False)
    assert [learn.check_return(body)["rule"] for _ in range(3)] == ["outside_window"] * 3


# ---- Unit 5 · When it breaks ---------------------------------------------------------------------------------

def scripted(monkeypatch, tmp_path, replies, message="Is my kettle on its way?"):
    calls = []

    def chat(messages, tools=None, model=""):
        calls.append(messages)
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop", "input_tokens": 1,
                "output_tokens": 1, "latency_ms": 0, **replies[min(len(calls), len(replies)) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    out = loop.run_turn("c", "cust_you", [], message, Switches(), tmp_path)
    return out, [m["content"] for m in calls[-1] if m.get("role") == "tool"], len(calls)


def ask(name, arguments):
    return {"tool_calls": [{"id": "c1", "name": name, "arguments": arguments}], "finish_reason": "tool_calls"}


@pytest.mark.parametrize("name, arguments, reads, shown", [
    ("track_order", '{"order_id": "CP-1007"}', '{"error": "unknown tool track_order"}', "<code>track_order</code>"),
    ("lookup_order", '{"order_id": "CP-1007"', '{"error": "arguments were not valid JSON; try again"}', '<code>{"order_id": "CP-1007"</code>'),
    ("lookup_order", '{"order": "CP-1007"}', '{"error": "bad arguments: lookup_order() got an unexpected keyword argument \'order\'"}', '<code>{"order": "CP-1007"}</code>'),
])
def test_what_the_model_reads_after_a_bad_tool_request(monkeypatch, tmp_path, name, arguments, reads, shown):
    """The error goes back to the model as the tool's result, and the customer gets the next call's answer."""
    out, tool_msgs, n = scripted(monkeypatch, tmp_path, [ask(name, arguments), {"content": "Your kettle is on its way."}])
    assert tool_msgs == [reads] and n == 2 and out["answer"] == "Your kettle is on its way."
    src = page("loop")
    assert f"<code>{reads}</code>" in src and shown in src


def test_a_bad_ask_then_a_fixed_one_ends_on_the_reply_the_page_shows(monkeypatch, tmp_path):
    """The page's retried case: the model reads the error, asks again with the right arguments, then answers."""
    src = page("loop")
    said = re.search(r'const RETRIED = "([^"]+)"', src).group(1)
    out, tool_msgs, n = scripted(monkeypatch, tmp_path, [ask("lookup_order", '{"order": "CP-1007"}'),
                                                         ask("lookup_order", '{"order_id": "CP-1007"}'), {"content": said}])
    assert n == 3 and out["outcome"] == "answered" and out["answer"] == said
    assert tool_msgs[0].startswith('{"error": "bad arguments') and len(tool_msgs) == 2
    order = json.loads(tool_msgs[1])["order"]  # the facts in the page's reply are Riley's real order
    assert order["id"] == "CP-1007" and order["item"] in said and order["status"] in said
    track = order["tracking"]
    days = (date.fromisoformat(track["expected_delivery"]) - date.today()).days
    assert track["carrier"] in said and f"in {days} days" in said
    assert 'label: "Call 3"' in src and "the turn carries on" not in src


def test_an_empty_reply_becomes_the_fallback(monkeypatch, tmp_path):
    out, _, n = scripted(monkeypatch, tmp_path, [{"content": ""}])
    assert n == 1 and out["answer"] == loop.FALLBACK and out["outcome"] == "answered"
    assert 'trace: () => "answered, with the fallback as the answer"' in page("loop")


def test_a_loop_that_wont_stop_ends_in_the_fallback(monkeypatch, tmp_path):
    out, tool_msgs, n = scripted(monkeypatch, tmp_path, [ask("lookup_order", '{"order_id": "CP-1007"}')])
    # The last call's tool runs, but no call comes after it to read the result.
    assert n == Switches().max_steps == len(tool_msgs) + 1 and out["outcome"] == "max_steps" and out["answer"] == loop.FALLBACK
    assert "the last result goes unread" in page("loop")


def test_the_page_fallback_is_the_loops():
    assert f'FALLBACK = "{loop.FALLBACK}"' in page("loop")


def test_the_recorded_failures_are_in_the_week(week):
    src = page("loop")
    assert 'rec: "w050"' in src and 'rec: "w016"' in src
    w050 = week["w050"]["traces"][0]
    assert w050["outcome"] == "llm_error" and w050["llm_calls"] == 0 and w050["answer"] == loop.FALLBACK
    assert any(s["kind"] == "error" for s in w050["spans"])
    w016 = week["w016"]["traces"][0]
    tool = next(s for s in w016["spans"] if s["kind"] == "tool")
    assert "error" in tool["result"] and w016["outcome"] == "answered" and w016["answer"]


def top_level_names(src: str) -> list[str]:
    """The names a page's script declares at its top level (two spaces of indent), `const a = 1, b = 2` included.
    A default parameter, as in `const cycle = (on, who = WHO) =>`, is the function's own, so brackets are skipped."""
    names = re.findall(r"^  (?:const|let|function|async function) ([A-Za-z_$][\w$]*)", src, re.M)
    for line in re.findall(r"^  (?:const|let) (.+)$", src, re.M):
        head = line.split("=>")[0]
        while re.search(r"\([^()]*\)", head):
            head = re.sub(r"\([^()]*\)", "", head)
        names += re.findall(r",\s*([A-Za-z_$][\w$]*)\s*=", head)
    return names


def test_top_level_names_skip_default_parameters():
    src = "\n  const a = 1, b = 2;\n  const cycle = (on, who = WHO) => on;\n  const list = (on, who = WHO) => {\n  };\n  const who = 1;\n"
    assert top_level_names(src) == ["a", "cycle", "list", "who", "b"]


@pytest.mark.parametrize("name", ["tests", "errors", "guardrails", "loop"])
def test_no_name_is_declared_twice_in_the_page(name):
    """Each page's script is one function: a second `const who` at the top of it is a SyntaxError that leaves the whole
    unit blank (loop.html did this once). Top-level names sit at two spaces of indent."""
    names = top_level_names(page(name).split("<script>", 1)[1])
    twice = sorted({n for n in names if names.count(n) > 1})
    assert not twice, f"{name}.html declares {twice} more than once"


def test_the_walk_compares_with_a_question_that_takes_one_call():
    """Lesson 2's live loop compares the kettle question with one Penny answers in a single call. Live, "What's your
    return window?" searched the help center first (2 calls, 3 runs of 3), so the comparison showed no difference;
    a greeting answered in 1 call every time."""
    asks = re.search(r"const ASKS = \[(.*?)\];", page("loop")).group(1)
    assert '"Hi! What can you help me with?"' in asks and "return window" not in asks
