"""The trace simulator (/tools/trace, workshop/trace_sim.py): a free page that replays one Penny turn's trace as it
happened, span by span, with a tool that fails and a guardrail that blocks on purpose. The samples are real runs recorded
once (web/tools/trace_samples.json); a typed message runs Penny live, which the hosted site caps per visitor and address."""
import html
import json
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

import seo
import server
from agent import guardrails, hosted
from agent import loop as agent_loop
from agent.config import ROOT
from workshop import trace_sim

JS = (ROOT / "web" / "tools" / "trace.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "tools" / "trace.css").read_text(encoding="utf-8")
PASTE = (ROOT / "web" / "tools" / "trace_paste.js").read_text(encoding="utf-8")
SENT = (ROOT / "web" / "tools" / "trace_sent.js").read_text(encoding="utf-8")
DATA = json.loads((ROOT / "web" / "tools" / "trace_samples.json").read_text(encoding="utf-8"))
client = TestClient(server.app)


# ---- the page ----------------------------------------------------------------------------------------------------

def test_the_page_is_public_with_its_faq_and_structured_data():
    r = client.get(trace_sim.PATH)
    assert r.status_code == 200
    page = r.text
    assert f"<title>{html.escape(trace_sim.TITLE)} | {seo.SITE_NAME}</title>" in page
    assert f'<meta name="description" content="{html.escape(trace_sim.DESCRIPTION)}">' in page and len(trace_sim.DESCRIPTION) <= 160
    assert 'id="ts"' in page and "/static/tools/trace.js?v=" in page and "/static/tools/trace.css?v=" in page
    assert "/static/tools/trace_samples.json?v=" in page
    assert not re.search(r"\{[A-Z_]+\}", page), "every placeholder is filled"
    for q, _ in trace_sim.FAQ:
        assert html.escape(q) in page, q
    assert f"{guardrails.TRACE_RUNS_DAY} live runs a day" in page
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    kinds = {b.get("@type"): b for b in blocks}
    assert {"WebApplication", "FAQPage", "BreadcrumbList"} <= set(kinds)
    assert kinds["WebApplication"]["isAccessibleForFree"] is True and kinds["WebApplication"]["offers"]["price"] == "0"
    assert all("<a" not in e["acceptedAnswer"]["text"] for e in kinds["FAQPage"]["mainEntity"])
    assert page.index(seo.TOOL_SHARE_JS) < page.index("/static/tools/trace.js"), "the Share pill's script comes first"


def test_a_chip_per_sample_and_the_breaks_on_their_own_row():
    page = client.get(trace_sim.PATH).text
    tries = re.search(r'<div class="chips" id="try">(.*?)</div>', page, re.S).group(1)
    breaks = re.search(r'<div class="chips" id="breaks">(.*?)</div>', page, re.S).group(1)
    chips = lambda part, cls: re.findall(rf'<button type="button" class="{cls}" data-k="(\w+)" aria-pressed="false">([^<]+)</button>', part)
    assert chips(tries, "chip") == [(k, html.escape(s["label"])) for k, s in trace_sim.SAMPLES.items() if not s.get("break")]
    assert chips(breaks, "chip brk") == [(k, html.escape(s["label"])) for k, s in trace_sim.SAMPLES.items() if s.get("break")]
    assert [k for k, s in trace_sim.SAMPLES.items() if s.get("break")] == ["fail", "block", "loop", "slow", "wrong"]


def test_learn_why_links_lessons_and_posts_that_exist():
    from tests.test_blog import lesson_ids
    page = client.get(trace_sim.PATH).text
    learn = re.search(r'<section class="learn">(.*?)</section>\s*<section class="faq">', page, re.S).group(1)
    for href, name, what in trace_sim.COURSE:
        key, anchor = href.removeprefix("/learn/").split("#")
        assert anchor in lesson_ids(key), href
        src = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
        unit = re.search(rf'id: "{key}", n: (\d+)', src).group(1)
        ids = re.findall(r'^\s{6}\{ id: "([^"]+)", short: "\S+ ([^"]*)"', src, re.M)
        n = [i for i, _ in ids].index(anchor) + 1  # a link names its lesson by its unit, its place and its name
        assert name == f"Unit {unit}, lesson {n}: {dict(ids)[anchor]}", (href, name)
        where, title = name.split(": ", 1)  # the line reads title first: "Why models hallucinate (Unit 3, lesson 1): ..."
        assert f'<li><a href="{href}">{html.escape(title)}</a> ({html.escape(where)}): {html.escape(what)}</li>' in learn
    slugs = {p["slug"] for p in seo.posts()}
    assert set(trace_sim.POSTS) <= slugs
    for s in trace_sim.POSTS:
        assert f'href="/blog/{s}">{html.escape(seo.post(s)["title"])}</a>' in learn
    faq = re.search(r'<section class="faq">(.*?)</section>', page, re.S).group(1)
    assert "<details" not in faq and faq.count('<div class="qa"><h3>') == len(trace_sim.FAQ) and "/learn/" not in faq
    assert "Trace Detective" in faq, "the FAQ names the game that drills reading a trace"


def test_the_page_assets_are_served():
    page = client.get(trace_sim.PATH).text
    for url in re.findall(r'"(/static/tools/trace[^"]*\?v=\w+)"', page):
        assert client.get(url).status_code == 200, url


# ---- the recorded runs ----------------------------------------------------------------------------------------

def test_every_sample_has_a_recorded_run_and_nothing_else():
    assert list(DATA["runs"]) == list(trace_sim.SAMPLES) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", DATA["recorded"])
    for key, run in DATA["runs"].items():
        assert run["message"] == trace_sim.SAMPLES[key]["message"], key
        assert run["outcome"] != "llm_error" and run["answer"], key
        assert not any(s["kind"] == "error" for s in run["spans"]), f"{key}: a failed model call is never a sample"
        assert len(run["otel"]) == len(run["spans"]) + 1 and run["otel"][0]["name"] == "penny.turn", key
        assert [o["name"] for o in run["otel"][1:]] == [f'{s["kind"]} {s["name"]}' for s in run["spans"]], key
        assert sum(s["input_tokens"] for s in run["spans"] if s["kind"] == "llm") == run["input_tokens"], key
        for s in run["spans"]:
            if s["kind"] == "llm":
                assert len(s["text"]) <= trace_sim.TEXT, key
            if s["kind"] == "tool":
                assert len(s["result"]) <= trace_sim.RESULT and "summary" in s, key


def test_the_breaks_show_what_they_say():
    runs = DATA["runs"]
    failed = [s for s in runs["fail"]["spans"] if s["kind"] == "tool" and s["error"]]
    assert len(failed) == 1 and failed[0]["name"] == "list_my_orders" and failed[0]["ms"] >= 3000
    assert failed[0]["summary"].startswith("timeout")
    assert not any(s.get("error") for s in runs["kettle"]["spans"])
    llm = lambda k: [s for s in runs[k]["spans"] if s["kind"] == "llm"]
    assert len(llm("fail")) > len(llm("kettle")) and runs["fail"]["duration_ms"] > runs["kettle"]["duration_ms"] + 3000
    gate = lambda k: next(s for s in runs[k]["spans"] if s["kind"] == "guardrail")
    assert gate("block")["name"] == gate("credit")["name"] == "credit_limit"
    assert (gate("block")["verdict"], gate("block")["amount"]) == ("needs_person", 40)
    assert (gate("credit")["verdict"], gate("credit")["amount"]) == ("approved", 10)
    assert "$15" in trace_sim.SAMPLES["block"]["why"] and "$15" in gate("credit")["reason"]
    tool = lambda k: [s for s in runs[k]["spans"] if s["kind"] == "tool"]
    # loop: the lookup says "still loading, call again", so Penny calls it again and again, each call reading more
    assert len(tool("loop")) >= 3 and {s["name"] for s in tool("loop")} == {"list_my_orders"}
    assert {s["summary"] for s in tool("loop")} == {"still loading"} and len(llm("loop")) > len(llm("kettle")) + 1
    assert [s["input_tokens"] for s in llm("loop")] == sorted(s["input_tokens"] for s in llm("loop"))
    assert runs["loop"]["input_tokens"] > 2 * runs["kettle"]["input_tokens"]
    # slow: nothing fails and the answer is right, but the lookup takes 4 s
    assert [(s["name"], s["summary"]) for s in tool("slow")] == [("list_my_orders", "2 orders")] and tool("slow")[0]["ms"] >= 4000
    assert len(llm("slow")) == len(llm("kettle")) and "CP-1007" in runs["slow"]["answer"]
    # wrong: every span is green, the lookup sent back one order, and Penny says there's no kettle
    assert not any(s.get("error") for s in runs["wrong"]["spans"])
    assert [(s["name"], s["summary"]) for s in tool("wrong")] == [("list_my_orders", "1 order")]
    assert "CP-1007" not in runs["wrong"]["answer"] and "CP-1007" in runs["kettle"]["answer"]


def test_each_break_marks_the_span_where_its_issue_shows():
    # the trace tags Look here on the spans a break's look names, and the callout points at that tag (the owner,
    # 2026-12-17: "users only want to see where the issue is")
    runs, want = DATA["runs"], {"fail": 1, "block": 1, "loop": 4, "slow": 1, "wrong": 1}
    for key, s in trace_sim.SAMPLES.items():
        if not s.get("break"):
            assert "look" not in s, key
            continue
        k = s["look"]
        hit = [x for x in runs[key]["spans"] if x["name"] == k["span"] and (not k.get("error") or x.get("error"))]
        assert len(hit) == want[key] and "Look here" in s["why"], key
        assert not any(x["name"] == k["span"] and x.get("error") for x in runs[s["pair"]]["spans"]), key
    assert [x["ms"] for x in runs["fail"]["spans"] if x["name"] == "list_my_orders" and x.get("error")] == [3005]
    assert 'const issue = (s) =>' in JS and 'class="look">Look here<' in JS and ".wf .row.issue {" in CSS


def test_a_break_callout_uses_only_the_numbers_the_page_fills():
    for key, s in trace_sim.SAMPLES.items():
        if not s.get("break"):
            assert not {"pair", "title", "why", "fix"} & set(s), key
            continue
        assert s["pair"] in trace_sim.SAMPLES and not trace_sim.SAMPLES[s["pair"]].get("break"), key
        for field in ("title", "why", "fix", "fixed_title", "fixed"):
            assert s[field] and set(re.findall(r"\{(\w+)\}", s[field])) <= {"ms", "calls", "tokens", "pair_ms", "pair_calls", "pair_tokens"}, (key, field)
    for name in ("ms", "calls", "tokens", "pair_ms", "pair_calls", "pair_tokens"):
        assert f"\\{{{name}\\}}" in JS, f"trace.js fills {{{name}}}"


def test_the_samples_carry_no_key_and_no_provider_words():
    text = json.dumps(DATA)
    assert not re.search(r"sk-[A-Za-z0-9]{8}|api[_-]?key|Bearer |Authorization|rate.?limit|/Users/|\\\\Users\\\\", text, re.I)
    assert not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text, re.I) and "LLM_API" not in text  # no email at all


# ---- trim -----------------------------------------------------------------------------------------------------

def _row(spans, **kw):
    return {"trace_id": "tr_test", "input": "Where's my kettle?", "answer": "On its way.", "model": "gpt-6-luna",
            "outcome": "answered", "duration_ms": 1200, "input_tokens": 100, "output_tokens": 20, "tools_called": [],
            "conversation_id": "conv_x", "customer_id": "cust_you", "source": "sim", "spans": spans, **kw}


def test_trim_cuts_long_fields_and_never_carries_the_providers_words():
    run = trace_sim.trim(_row([
        {"kind": "llm", "name": "call 1", "start_ms": 0, "ms": 900, "step": 1, "model": "m", "input_tokens": 100,
         "output_tokens": 20, "finish_reason": "stop", "text": "x" * 2000, "tool_requests": [], "messages": ["the whole prompt"]},
        {"kind": "tool", "name": "list_my_orders", "start_ms": 900, "ms": 2, "step": 1, "arguments": {},
         "result": {"orders": [{"id": f"CP-{i}", "note": "y" * 500} for i in range(9)]}},
        {"kind": "error", "name": "llm", "start_ms": 902, "ms": 1, "error": "429 from the provider for key sk-abcdef123456"},
    ]))
    llm, tool, err = run["spans"]
    assert len(llm["text"]) == trace_sim.TEXT and llm["text"].endswith("…") and "messages" not in llm
    assert len(tool["result"]) == trace_sim.RESULT and tool["summary"] == "9 orders" and tool["error"] is False
    assert err["error"] == "the model call failed" and "sk-" not in json.dumps(run)
    assert run["message"] == "Where's my kettle?" and len(run["otel"]) == 4


@pytest.mark.parametrize("result, says", [
    ({"error": "timeout: the order system didn't answer in 3 s; try again"}, "timeout: the order system didn't answer in 3 s"),
    ({"orders": [{}]}, "1 order"),
    ({"results": [{}, {}, {}]}, "3 help sections"),
    ({"products": [{}, {}]}, "2 products"),
    ({"credited": True, "amount": 10.0}, "$10 credited"),
    ({"credited": False, "waiting_for_a_person": True}, "waiting for a person"),
    ({"shown": "Tracking", "url": "/orders/CP-1007"}, "page opened"),
    ({"status": "loading", "orders": []}, "still loading"),
    ({"anything": 1}, ""),
    ("not a dict", ""),
])
def test_a_tool_row_says_what_came_back_in_a_few_words(result, says):
    assert trace_sim.summary(result) == says


# ---- the live run ---------------------------------------------------------------------------------------------

@pytest.fixture
def penny(monkeypatch):
    """Penny's turn, stubbed: one model call and one tool, with its trace returned as agent/trace.py keeps it."""
    calls = []

    def run_turn(conversation_id, customer_id, history, message, switches, data_dir, source="chat", **kw):
        calls.append({"customer": customer_id, "message": message, "source": source, "history": history, "dir": data_dir})
        return {"trace_id": "tr_live", "outcome": "answered", "answer": "On its way."}
    row = _row([{"kind": "llm", "name": "call 1", "start_ms": 0, "ms": 800, "step": 1, "model": "m", "input_tokens": 100,
                 "output_tokens": 20, "finish_reason": "stop", "text": "On its way.", "tool_requests": []}])
    monkeypatch.setattr(agent_loop, "run_turn", run_turn)
    monkeypatch.setattr(trace_sim.traces, "get", lambda tid: row if tid == "tr_live" else None)
    return calls


def test_a_live_run_is_riley_in_a_folder_of_its_own_and_comes_back_as_a_sample_does(penny):
    r = client.post("/api/tools/trace/run", json={"message": "  Where's my kettle?  "})
    assert r.status_code == 200
    body = r.json()
    assert set(DATA["runs"]["kettle"]) <= set(body) and body["left"] is None
    assert penny == [{"customer": "cust_you", "message": "Where's my kettle?", "source": "sim", "history": [], "dir": penny[0]["dir"]}]
    assert not penny[0]["dir"].exists(), "the folder Penny wrote in is gone"


@pytest.mark.parametrize("body, code", [({"message": ""}, 400), ({"message": "   "}, 400),
                                        ({"message": "x" * (trace_sim.MAX_MESSAGE + 1)}, 422), ({}, 422)])
def test_an_empty_or_long_message_never_runs_penny(penny, body, code):
    assert client.post("/api/tools/trace/run", json=body).status_code == code
    assert penny == []


def test_a_failed_run_is_a_502_and_the_status_says_the_laptop_has_no_cap(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("down")
    monkeypatch.setattr(agent_loop, "run_turn", boom)
    r = client.post("/api/tools/trace/run", json={"message": "hi"})
    assert r.status_code == 502 and "didn't count" in r.json()["detail"] and "down" not in r.json()["detail"]
    s = client.get("/api/tools/trace").json()
    assert s == {"hosted": False, "left": None, "per_day": guardrails.TRACE_RUNS_DAY}


def test_a_model_error_turn_is_a_502_too(penny, monkeypatch):
    monkeypatch.setattr(agent_loop, "run_turn", lambda *a, **kw: {"trace_id": "tr_live", "outcome": "llm_error"})
    r = client.post("/api/tools/trace/run", json={"message": "hi"})
    assert r.status_code == 502 and "didn't count" in r.json()["detail"]


# ---- the hosted site's caps ------------------------------------------------------------------------------------

@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "ROOT", tmp_path)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "USAGE", tmp_path / "usage.json")
    monkeypatch.setattr(hosted, "BUDGET", guardrails.Budget())
    monkeypatch.setattr(hosted, "_trace", {"day": "", "visitor": {}, "ip": {}})
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    return tmp_path


ASK = {"message": "Where's my kettle?"}


def test_hosted_a_visitor_gets_five_live_runs_a_day_then_a_429_that_says_why(site, penny):
    c = TestClient(server.app)
    assert c.get("/api/tools/trace").json()["left"] == guardrails.TRACE_RUNS_DAY
    lefts = [c.post("/api/tools/trace/run", json=ASK).json()["left"] for _ in range(guardrails.TRACE_RUNS_DAY)]
    assert lefts == list(range(guardrails.TRACE_RUNS_DAY - 1, -1, -1))
    r = c.post("/api/tools/trace/run", json=ASK)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["trace"]
    assert len(penny) == guardrails.TRACE_RUNS_DAY
    assert TestClient(server.app).get("/api/tools/trace").json()["left"] == guardrails.TRACE_RUNS_DAY  # someone else


def test_hosted_one_address_gets_twenty_however_many_cookies_it_clears(site, penny):
    done = 0
    while done < guardrails.TRACE_RUNS_IP_DAY:
        c = TestClient(server.app)  # a new cookie: a new visitor, on the same address
        for _ in range(min(guardrails.TRACE_RUNS_DAY, guardrails.TRACE_RUNS_IP_DAY - done)):
            assert c.post("/api/tools/trace/run", json=ASK).status_code == 200
            done += 1
    r = TestClient(server.app).post("/api/tools/trace/run", json=ASK)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["trace_ip"]


def test_hosted_a_failed_run_gives_the_run_back(site, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("down")
    monkeypatch.setattr(agent_loop, "run_turn", boom)
    c = TestClient(server.app)
    assert c.post("/api/tools/trace/run", json=ASK).status_code == 502
    assert c.get("/api/tools/trace").json()["left"] == guardrails.TRACE_RUNS_DAY


def test_hosted_an_empty_message_costs_no_run(site, penny):
    c = TestClient(server.app)
    assert c.post("/api/tools/trace/run", json={"message": " "}).status_code == 400
    assert c.get("/api/tools/trace").json()["left"] == guardrails.TRACE_RUNS_DAY


def test_the_counts_start_again_each_day(site, monkeypatch):
    token = hosted.CURRENT.set(hosted.Visitor("f" * 16, "9.9.9.9", hosted.VISITORS / ("f" * 16)))
    try:
        monkeypatch.setattr(hosted, "_day", lambda: "2026-12-16")
        for _ in range(guardrails.TRACE_RUNS_DAY):
            hosted.trace_run()
        assert hosted.trace_runs_left() == 0
        with pytest.raises(hosted.OverLimit):
            hosted.trace_run()
        monkeypatch.setattr(hosted, "_day", lambda: "2026-12-17")
        assert hosted.trace_runs_left() == guardrails.TRACE_RUNS_DAY
    finally:
        hosted.CURRENT.reset(token)


# ---- the page script ---------------------------------------------------------------------------------------------

def test_the_replay_honors_less_motion_and_the_typing_dots_move_only_with_motion():
    # with less motion every run opens already drawn (a break's callout with it), and only Play moves it
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in JS and "t = less.matches ? total : 0;" in JS
    assert "if (opts.play && !less.matches) play();" in JS
    assert re.search(r"@media \(prefers-reduced-motion: reduce\) \{[^}]*\{[^}]*(transition|animation): none", CSS)
    assert re.search(r"@media \(prefers-reduced-motion: no-preference\) \{[^@]*\.typing i", CSS)



def test_the_tree_and_opentelemetry_follow_the_clock_and_move_only_with_motion():
    # a step shows in the Tree once it starts and gets its status when it ends; OpenTelemetry writes a span when it
    # ends and the root last; the box scrolls itself, never the page; the slide-in, the pop and the flash need motion
    assert "function follow(" in JS and '"running · written when it ends"' in JS and '"open until the turn ends"' in JS
    assert "box.scrollTop =" in JS and 'addEventListener("animationend"' in JS
    assert re.search(r"\.tree li\.l1\.wait \{[^}]*display: none", CSS)
    motion = re.search(r"@media \(prefers-reduced-motion: no-preference\) \{(.*?)\n\}", CSS, re.S).group(1)
    for name in ("ts-in", "ts-pop", "ts-glow", "ts-flash"):
        assert f"animation: {name}" in motion
        assert CSS.count(f"animation: {name}") == motion.count(f"animation: {name}"), name


def test_on_a_phone_the_trace_stays_put_as_the_chat_over_it_changes():
    # the chat sits over the trace on a phone: Penny typing, then her answer, would push the trace down as you watch it
    assert "if (d) scrollBy(0, d);" in JS and ".ts { overflow-anchor: none; }" in CSS


def test_the_runs_line_asks_for_no_key():
    # the course is hosted: a visitor never brings a model key
    words = re.search(r"function runsLine\(\) \{(.*?)\n  \}", JS, re.S).group(1)
    assert "live run" in words and "key" not in words.lower()
    # and it says nothing until there's a count to say: the line on recorded samples is gone (2026-12-17)
    assert "el.hidden = !el.textContent" in words and "The samples are recorded" not in JS


def test_each_sample_carries_what_the_store_chat_draws_under_its_answer():
    # the store's chat draws a reply's buttons, product cards and sources; this page draws the same, rebuilt from the
    # trace's tool results by the store's own helpers, so "I've put a button here" has one here too (2026-12-17)
    runs = DATA["runs"]
    assert runs["kettle"]["reply"]["links"] == [{"title": "Track CP-1007", "url": "/orders/CP-1007"}]
    assert runs["fail"]["reply"]["opens"] == "/orders/CP-1007"
    assert [x["url"] for x in runs["blink"]["reply"]["sources"]] == ["/articles/gooseneck-kettle-guide"]
    assert [x["title"] for x in runs["sell"]["reply"]["products"]] == ["Gooseneck Electric Kettle"]
    assert runs["credit"]["reply"] == runs["block"]["reply"] == {"sources": [], "products": [], "links": [], "opens": ""}
    for key, r in runs.items():
        assert all(x["url"].startswith("/") for part in ("sources", "products", "links") for x in r["reply"][part]), key


def test_a_button_penny_asked_for_is_in_the_reply_and_a_failed_tool_adds_none():
    ask = lambda result: {"answer": "I've put a button here for the Knives category.", "spans": [
        {"kind": "tool", "name": "show_page", "result": result}]}
    shown = {"shown": "Knives", "url": "/shop/knives", "opens": False, "note": ""}
    assert trace_sim.reply(ask(shown))["links"] == [{"title": "Knives", "url": "/shop/knives"}]
    assert trace_sim.reply(ask(shown))["opens"] == ""
    assert trace_sim.reply(ask({**shown, "opens": True}))["opens"] == "/shop/knives"
    assert trace_sim.reply(ask({"error": "No page matches 'knifes'."}))["links"] == []
    assert trace_sim.reply({"answer": "Hi!", "spans": [{"kind": "llm", "name": "chat"}]}) == \
        {"sources": [], "products": [], "links": [], "opens": ""}
    # the page draws them: buttons, cards and sources open this site's pages in a new tab, and nothing else
    body = re.search(r"  function extras\(x\) \{.*?\n  \}\n", JS, re.S).group(0)
    assert "site(l.url)" in body and "site(p.url)" in body and "site(s.url)" in body and "x.opens" in body
    assert 'target="_blank" rel="noopener"' in JS and "${extras(r.reply)}" in JS


def test_a_lookup_that_found_no_orders_yet_makes_an_empty_reply():
    # the loop break's lookup sends back "orders": [] while it's "loading"; reply() read r["order"] then and crashed
    run = {"answer": "Your orders aren't loading.", "spans": [
        {"kind": "tool", "name": "list_my_orders", "result": {"status": "loading", "orders": []}}]}
    assert trace_sim.reply(run) == {"sources": [], "products": [], "links": [], "opens": ""}


def why_line(a, b):
    """Run trace.js's why() in node: the line Compare says for run b against run a."""
    keep = [l for l in JS.splitlines() if re.match(r"  const (esc|fmt|wait|isErr|verdict|plural) = ", l)]
    fn = re.search(r"  function why\(.*?\n  \}\n", JS, re.S).group(0)
    st = lambda r: {"calls": sum(s["kind"] == "llm" for s in r["spans"]), "gap": 0}
    src = "\n".join(keep) + "\n" + fn + f"\nconst a = {json.dumps(a)}, b = {json.dumps(b)};\nconsole.log(why(a, {json.dumps(st(a))}, b, {json.dumps(st(b))}, false));"
    return subprocess.run(["node", "-"], input=src, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace.js's why()")
def test_compare_names_the_clue_each_break_leaves_in_the_trace():
    runs = DATA["runs"]
    slow = why_line(runs["kettle"], runs["slow"])
    assert re.search(r"list_my_orders took 4\.\d\d s, not \d+ ms\.$", slow) and "the model's own speed" not in slow
    assert "list_my_orders sent back “1 order”, not “2 orders”" in why_line(runs["kettle"], runs["wrong"])
    loop = why_line(runs["kettle"], runs["loop"])
    n = sum(s["kind"] == "tool" for s in runs["loop"]["spans"])
    assert "list_my_orders sent back “still loading”, not “2 orders”" in loop and f"called list_my_orders {n} times, not once" in loop
    # after Fix it, the fixed run is compared with the break it fixed, both ways round
    assert "list_my_orders sent back “2 orders”, not “1 order”" in why_line(runs["wrong"], runs["kettle"])
    assert "fixedFrom && SAMPLES[fixedFrom] && SAMPLES[fixedFrom].pair === key) return fixedFrom" in JS
    # a guardrail's verdict is the clue, and what the credit tool sent back only follows from it
    assert why_line(runs["block"], runs["credit"]) == "<b>Why:</b> the credit_limit guardrail said “approved”, not “needs a person”."
    # the fail break keeps its line: a failed tool is told as failed, not as slow or as sending back something else
    fail = why_line(runs["kettle"], runs["fail"])
    assert fail.startswith("<b>Why:</b> list_my_orders failed") and "took" not in fail and "sent back" not in fail


def test_the_chat_names_the_store_it_works_for_with_a_link():
    html = (ROOT / "web" / "tools" / "trace.html").read_text(encoding="utf-8")
    assert '<a href="/shop" target="_blank" rel="noopener">Copper Pot, the store ↗</a>' in html


def test_a_failed_tool_is_an_error_span_as_its_red_bar_says():
    from agent import otel
    trace = {"trace_id": "tr_x", "duration_ms": 3005, "outcome": "answered", "spans": [
        {"kind": "tool", "name": "list_my_orders", "start_ms": 0, "ms": 3005, "error": True, "arguments": {}, "result": "timeout"},
        {"kind": "tool", "name": "list_my_orders", "start_ms": 3005, "ms": 1, "arguments": {}, "result": {"orders": []}}]}
    assert [s["status"] for s in otel.to_spans(trace)] == ["OK", "ERROR", "OK"]
    for key, r in DATA["runs"].items():  # every sample's OpenTelemetry says ERROR exactly where its waterfall is red
        assert [o["status"] for o in r["otel"][1:]] == ["ERROR" if s.get("error") or s["kind"] == "error" else "OK" for s in r["spans"]], key


def test_where_the_time_went_puts_both_runs_on_one_scale():
    # one axis for both runs, so a bar is as long as its wait; the cost chart, its scale and the lists that said the
    # bars again are gone, and the cost is a tile above the bars (2026-12-17)
    html = (ROOT / "web" / "tools" / "trace.html").read_text(encoding="utf-8")
    assert 'id="splitTime"' in html and 'id="splitCost"' not in html and 'class="sx"' not in html
    body = re.search(r"  function split\(.*?\n  \}\n", JS, re.S).group(0)
    assert "pct(s.end, top)" in body and "cost" not in body and "<ul>" not in body and "fitBars();" in body
    assert ".split .bar" in CSS and ".stack" not in CSS and ".split .sc" not in CSS and ".nocost" not in CSS

def test_a_tool_result_is_kept_whole_so_its_card_can_show_all_of_it():
    # the card shows a result's top, then Show all; a result cut short would show a half of it as if it were the whole
    for key, r in DATA["runs"].items():
        for i, s in enumerate(r["spans"]):
            if s["kind"] == "tool":
                assert not s["result"].endswith("…") and len(s["result"]) < trace_sim.RESULT, f"{key}: {s['name']}"
                json.loads(s["result"])
                assert r["otel"][i + 1]["attributes"]["output.value"] == s["result"], key


def test_the_span_card_reads_a_span_three_ways_and_walks_to_the_next():
    body = re.search(r"  function openSpan\(.*?\n  \}\n", JS, re.S).group(0)
    assert 'role="tablist"' in body and 'role="tab"' in body and 'role="tabpanel"' in body and "ArrowRight" in body
    assert "Messages sent · ${sent.messages}" in body and '"Raw span"' in body and "JSON.stringify(otel, null, 2)" in body
    assert 'id="dPrev"' in body and 'id="dNext"' in body and "stepFrom(i, 1)" in body
    assert "md(text)" in body, "the reply is drawn as the chat draws it, its ** marks as bold"
    assert "Show all ${lines} lines" in body and 'id="dCopy"' in body and 'id="dCopySpan"' in body
    # on a touch screen every control on the card is 44 px to tap: Show all and Copy were 36 (UAT 718)
    touch = re.search(r"@media \(pointer: coarse\) \{(.*?)\}\s*\}", CSS, re.S).group(1)
    for sel in (".detail .dh .x", ".detail .dh .step button", ".detail .dtabs button", ".detail .go", ".detail .more .btn"):
        assert sel in touch, sel
    # ‹ › never land on a span the clock hasn't reached: its row isn't drawn yet
    assert "t >= r.spans[k].start_ms" in re.search(r"  function stepFrom\(.*?\n  \}\n", JS, re.S).group(0)
    page = client.get(trace_sim.PATH).text
    assert page.index("trace_sent.js") < page.index("/trace.js?")


def test_every_code_link_names_the_line_it_says_on_the_public_repo():
    code = trace_sim.code_links()
    assert code["blob"] == f"{seo.REPO}/blob/main/" and "agent-classroom" in seo.REPO
    assert (ROOT / code["samples"]).is_file()
    # the GitHub mark alone stands for the line's label, no words beside it (the owner, 2026-12-17), named GitHub for a screen reader
    js, css = (ROOT / "web/tools/trace.js").read_text(encoding="utf-8"), (ROOT / "web/tools/trace.css").read_text(encoding="utf-8")
    assert code["mark"] == seo.GH_MARK and "In the code</b>" not in js and "The file</b>" not in js
    assert js.count('<p class="src">${ghMark(code)}<span class="links">') == 2 and 'role="img" aria-label="GitHub"' in js
    assert "grid-template-columns: auto minmax(0, 1fr)" in css and "text-underline-offset: 4px" in css
    links = [*code["llm"], *code["error"], *code["context"], code["prompt"], code["run_tool"],
             *code["tools"].values(), *[x for xs in code["guardrails"].values() for x in xs]]
    for path, line, words in links:
        assert (ROOT / path).is_file() and words, path
        if path.endswith(".md"):
            assert line is None
            continue
        text = (ROOT / path).read_text(encoding="utf-8").splitlines()[line - 1]
        assert re.search(r"\bdef \w+\(|span\(|llm\.chat\(", text), f"{path}:{line} {text}"
    # every tool Penny has, and every guardrail span her code writes, has its link; so does every sample's span
    assert set(code["tools"]) == set(re.findall(r'^\s+"(\w+)": \(\w+, _fn\(', (ROOT / "agent" / "tools.py").read_text(encoding="utf-8"), re.M))
    for key, r in DATA["runs"].items():
        for s in r["spans"]:
            if s["kind"] == "tool":
                assert s["name"] in code["tools"], key
            if s["kind"] == "guardrail":
                assert code["guardrails"].get(s["name"]), f"{key}: {s['name']}"
    for name, fn in trace_sim.RULES.items():  # a guardrail's rule is a function in guardrails.py
        assert callable(getattr(guardrails, fn)), name


def sent_to(run, *calls):
    """Run trace_sent.js's sentTo in node on a run: for each span index, what that model call was sent."""
    src = SENT + f"\nconst run = {json.dumps(run)};\nconsole.log(JSON.stringify({json.dumps(list(calls))}.map((i) => sentTo(run, i))));"
    return json.loads(subprocess.run(["node", "-"], input=src, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace_sent.js")
def test_each_model_call_was_sent_the_whole_chat_again_plus_whats_new():
    runs = DATA["runs"]
    at = lambda key: [i for i, s in enumerate(runs[key]["spans"]) if s["kind"] == "llm"]
    one, two = sent_to(runs["kettle"], *at("kettle"))
    assert one["messages"] == 2 and one["prev"] is None and [x["role"] for x in one["rows"]] == ["system", "user"]
    assert one["rows"][0]["tools"] == len(runs["kettle"]["spans"][0]["tools_offered"]) and one["input_tokens"] == 2244
    assert two["messages"] == 4 and [x["role"] for x in two["rows"]] == ["system", "user", "assistant", "tool"]
    assert [x["isNew"] for x in two["rows"]] == [False, False, True, True] and two["prev"]["input_tokens"] == 2244
    assert two["rows"][2]["asks"] == [{"name": "list_my_orders", "arguments": "{}"}] and two["rows"][3]["result"].startswith('{"orders"')
    assert sent_to(runs["credit"], at("credit")[-1])[0]["messages"] == 6 and sent_to(runs["fail"], at("fail")[-1])[0]["messages"] == 8
    for key, r in runs.items():  # each call is sent more than the one before, and reads more tokens for it
        got = sent_to(r, *at(key))
        assert [g["messages"] for g in got] == sorted({g["messages"] for g in got}), key
        assert [g["input_tokens"] for g in got] == sorted(g["input_tokens"] for g in got), key
        for g in got[1:]:
            assert any(x["isNew"] for x in g["rows"]), key
    assert sent_to({**runs["kettle"], "pasted": True}, 1) == [None], "someone else's agent: its loop is unknown"
    assert sent_to(runs["kettle"], 0, 2) == [None, None], "only a model call was sent messages"


def test_compare_two_runs_says_the_answer_first_then_where_the_time_went_and_why():
    # option A (2026-12-17): two tiles say how much longer Riley waited and how much more it cost, one chart shows where
    # the time went, one line says why, and how the cost is counted folds away. The long sentence, the chips for what
    # changed and the cost chart said it all three times over, in 246 words.
    html = (ROOT / "web" / "tools" / "trace.html").read_text(encoding="utf-8")
    assert 'id="cmp"' not in html and "cmpRuns" not in html + JS and ".cmp .run" not in CSS
    card = re.search(r'<section class="card split" id="split".*?</section>', html, re.S).group(0)
    assert '<h2 id="splitTitle">Compare two runs</h2>' in card and 'id="cmpWith"' in card
    assert card.index('id="splitStats"') < card.index('id="splitTime"') < card.index('id="splitWhy"') < card.index("How the cost is counted")
    assert '<details class="how">' in card and 'id="splitNote"' in card.split("<details")[1]
    for gone in ('id="splitSay"', 'id="diffs"', 'id="splitCost"'):
        assert gone not in card, gone
    assert ".diffs" not in CSS and ".split .say" not in CSS and "function gap(" not in JS and "costBar" not in JS
    body = re.search(r"  function compare\(.*?\n  \}\n", JS, re.S).group(0)
    assert '"Riley waited"' in body and '"Time taken"' in body and '"Cost per 1,000 runs"' in body and '"about the same"' in body
    assert "no token counts" in body and "why(a, sa, b, sb" in body and "split(cur, b, sb, other, a, sa)" in body
    why = re.search(r"  function why\(.*?\n  \}\n", JS, re.S).group(0)
    for part in ("failed`", "model call", "called ", "didn't call", "guardrail said", "nothing traced", "the same steps ran"):
        assert part in why, part
    assert ".split .stat.up b" in CSS and ".split .how summary::before" in CSS


def test_a_typed_message_is_never_put_in_the_page_as_html():
    # the message, the answer and every span field reach the page through esc() or textContent; the answer's **bold**
    # is the only markup it makes
    # a pasted trace's text is anyone's (UAT row 716): it takes the same road, and a missing message says so in words
    assert "const md = (s) => esc(s)" in JS and '`<p class="me">${r.message ? esc(r.message) : none("user message")}</p>`' in JS
    uses = re.findall(r"\$\{(?:esc\()?(?:label|nameOf)\(", JS)
    assert "${label(" not in uses and "${esc(label(" in uses and "${esc(nameOf(" in uses
    # the one plain nameOf is in How the cost is counted, which is set as text
    assert uses.count("${nameOf(") == 1 and '$("splitNote").textContent = ' in JS
    assert "now.textContent = r.pasted ? `Your trace${r.message ? `: “${r.message}”` : \"\"}" in JS and "`Riley asks: “${r.message}”" in JS
    lines = [l for l in JS.splitlines() if "${r.message}" in l]
    assert all("textContent" in l for l in lines), lines


# ---- Paste a trace: read in the page by trace_paste.js (UAT row 716) -------------------------------------------------

def read_pasted(*exprs):
    """Run trace_paste.js's readTrace in node on each JS expression (a string to paste): its {run, read}, or {error}."""
    src = PASTE + "\nconsole.log(JSON.stringify([" + ",".join(exprs) + "].map((t) => { try { return readTrace(t); } catch (e) { return { error: e.message }; } })));"
    return json.loads(subprocess.run(["node", "-"], input=src, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def shape(run):
    return [(s["kind"], s["start_ms"], s["ms"], bool(s.get("error"))) for s in run["spans"]]


def otlp(*spans):
    """OpenTelemetry JSON for spans given as (id, parent, name, start ms, end ms, attributes)."""
    t0 = 1765900800000000000
    kv = lambda d: [{"key": k, "value": {"intValue": str(v)} if isinstance(v, int) else {"stringValue": v}} for k, v in d.items()]
    return json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": [
        {"traceId": "ab" * 16, "spanId": i, **({"parentSpanId": p} if p else {}), "name": n, "startTimeUnixNano": str(t0 + a * 10**6),
         "endTimeUnixNano": str(t0 + b * 10**6), "attributes": kv(at)} for i, p, n, a, b, at in spans]}]}]})


def test_a_pasted_trace_is_read_in_the_page_and_sent_nowhere():
    # the box says nothing pasted is sent anywhere: the reader makes no request and keeps nothing, and Draw it only reads
    for word in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "localStorage", "sessionStorage", "import("):
        assert word not in PASTE, word
    body = re.search(r"  function drawPaste\(\) \{(.*?)\n  \}", JS, re.S).group(1)
    assert "readTrace(text)" in body and "fetch" not in body and "Storage" not in body
    page = client.get(trace_sim.PATH).text
    assert page.index("/static/tools/trace_paste.js") < page.index("/static/tools/trace.js?")
    html_ = (ROOT / "web" / "tools" / "trace.html").read_text(encoding="utf-8")
    for id_ in ("pasteOpen", "paste", "pasteText", "pasteDraw", "pasteEx", "pasteSay", "chHead", "otelHint", "gapHint"):
        assert f'id="{id_}"' in html_, id_
    assert "nothing you paste is sent anywhere" in html_ and 'aria-controls="paste"' in html_


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace_paste.js")
def test_the_example_reads_as_two_calls_two_tools_and_a_second_nothing_traced():
    got, = read_pasted("readTrace.example")
    r = got["run"]
    assert got["read"] == "Read 5 spans of OpenTelemetry JSON: 2 model calls, 2 tools, 1 failed."
    assert shape(r) == [("llm", 10, 1240, False), ("tool", 1260, 380, True), ("tool", 2650, 250, False), ("llm", 2910, 2390, False)]
    assert r["pasted"] and not r.get("penny") and r["duration_ms"] == 5310 and r["model"] == "gpt-6-luna"
    assert r["message"] == "Find me a flight to Lisbon on Friday" and r["answer"].startswith("There's a 9:40 flight to Lisbon")
    assert (r["input_tokens"], r["output_tokens"]) == (4150, 86) and "429 Too Many Requests" in r["spans"][1]["summary"]
    assert [o["status"] for o in r["otel"]] == ["OK", "OK", "ERROR", "OK", "OK"] and r["otel"][0]["name"] == "invoke_agent trip_agent"
    ends = sorted((s["start_ms"], s["start_ms"] + s["ms"]) for s in r["spans"])
    assert max(b[0] - a[1] for a, b in zip(ends, ends[1:])) == 1010  # the retry's back-off: the gap the page hatches


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace_paste.js")
def test_copy_as_json_and_one_of_pennys_traces_paste_back_as_the_same_run():
    keys = list(DATA["runs"])
    out = read_pasted(*[json.dumps(json.dumps(DATA["runs"][k]["otel"])) for k in keys], *[json.dumps(json.dumps(DATA["runs"][k])) for k in keys])
    for k, back, whole in zip(keys, out[:len(keys)], out[len(keys):]):
        want = shape(DATA["runs"][k])
        assert "error" not in back and shape(back["run"]) == want, k
        assert whole["read"].startswith(f"Read {len(want) + 1} spans of one of Penny's traces") and whole["run"]["penny"], k
        assert shape(whole["run"]) == want and whole["run"]["message"] == DATA["runs"][k]["message"], k


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace_paste.js")
def test_another_agents_spans_nest_and_keep_what_they_are():
    text = otlp(("r", None, "invoke_agent planner", 0, 900, {"gen_ai.operation.name": "invoke_agent"}),
                ("k", "r", "retrieve docs", 5, 120, {"openinference.span.kind": "RETRIEVER"}),
                ("s", "r", "invoke_agent writer", 130, 890, {"gen_ai.operation.name": "invoke_agent"}),
                ("l", "s", "chat", 140, 880, {"gen_ai.operation.name": "chat", "gen_ai.request.model": "m-1", "gen_ai.usage.input_tokens": 300}))
    r = read_pasted(json.dumps(text))[0]["run"]
    assert [(s["kind"], s["name"], s["depth"]) for s in r["spans"]] == [("step", "retrieve docs", 1), ("agent", "invoke_agent writer", 1), ("llm", "chat", 2)] \
        or [(s["kind"], s["depth"]) for s in r["spans"]] == [("step", 1), ("step", 1), ("llm", 2)]
    assert r["spans"][0]["span_kind"] == "retriever" and r["spans"][2]["parent_i"] == 1 and r["spans"][2]["input_tokens"] == 300
    assert [o["parent"] for o in r["otel"]] == [None, 0, 0, 2]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run trace_paste.js")
def test_a_paste_that_cant_be_drawn_says_what_to_do():
    two = otlp(("a", None, "turn", 0, 100, {})).replace("ab" * 16, "cd" * 16)
    jsonl = "\n".join([otlp(("a", None, "turn", 0, 100, {})), otlp(("b", "a", "chat", 10, 90, {"gen_ai.operation.name": "chat"}))])
    out = read_pasted('""', '"  "', '"{oops"', json.dumps('{"hello": "world"}'), '"x".repeat(5e6 + 1)',
                      json.dumps(json.dumps([{"name": "a", "start_ms": None}, {"name": "b", "startTimeUnixNano": ""}])), json.dumps(jsonl), json.dumps("[" + otlp(("a", None, "turn", 0, 100, {})) + "," + two + "]"))
    assert [o.get("error", "")[:30] for o in out[:6]] == ["Paste a trace first, or press ", "Paste a trace first, or press ", "That isn't JSON. Expected prop"[:30],
                                                          "No spans in that JSON. Paste O", "That's over 5 MB. Paste one tr", "Those spans have no start time"]
    assert out[6]["run"]["spans"][0]["kind"] == "llm" and "error" not in out[6]
    assert "Your JSON holds 2 traces; this is the first." in out[7]["read"]



def test_the_buttons_under_an_answer_are_big_enough_to_tap_on_a_phone():
    """The Track button was 36 px tall on a phone (UAT row 719): the phone block raises it to 44."""
    phone = CSS[CSS.index("@media (max-width: 760px)"):]
    assert re.search(r"\.msgs \.x-link \{ min-height: 44px; \}", phone)


def test_the_compare_key_and_the_bars_point_at_each_other():
    """The key under Compare two runs was a static legend: a colour in it couldn't be found in the bars. Each key item is
    a button with the same data-k as its slices, so a hover, a focus or a tap lights them in both bars, each run's label
    shows its own number for that colour, and a tap pins it (UAT row 720)."""
    assert 'class="kk" data-k="${k}" aria-pressed="false"' in JS
    assert 'data-k="${k}"' in JS.split("function split(")[1].split("function ")[0]
    assert re.search(r"const nums = \(r, s\) => \(\{ all: .*, m: .*, e: .*, c: .*, g: ", JS)
    assert "x.dataset[k]) || x.dataset.all" in JS
    assert "function hilite(" in JS and "pin = pin === t.dataset.k ? \"\" : t.dataset.k" in JS
    assert ".split [data-hl] .bar span { opacity: .2; }" in CSS
    phone = CSS[CSS.index("@media (max-width: 760px)"):]
    assert ".split .key .kk { min-height: 44px; }" in phone
    # A tap on a phone must not leave a hover fill behind once it's released.
    assert ".split .key .kk:hover" not in CSS.replace("@media (hover: hover) { .split .key .kk:hover", "")


def test_each_model_call_is_its_own_slice():
    """'2 more model calls' should be countable: a white line cuts the model block between calls, one fewer than calls."""
    assert '<i class="cut"' in JS and "s.llm.slice(0, -1)" in JS
    assert ".split .bar i.cut" in CSS


def test_compare_puts_the_run_on_the_page_first_and_counts_tokens():
    """The run picked came first with an arrow to the run on the page, which read backwards. The run on the page leads,
    tagged this run, each tile says its number first with "vs", and the cost tile counts both runs' tokens (row 721)."""
    body = re.search(r"  function compare\(.*?\n  \}\n", JS, re.S).group(0)
    assert "${wait(sb.end)} vs ${wait(sa.end)}" in body and "${money(sb.cost)} vs ${money(sa.cost)}" in body
    assert "${num(sb.tokens)} vs ${num(sa.tokens)} tokens" in body and "→" not in body
    assert '<i class="me">this run</i> \'}${esc(nameOf(key))}' in JS and ".split .lb .me" in CSS
    # On a phone the tag makes a long name wrap: the name ends in … instead, so name and wait keep one line.
    assert ".split .lb > span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }" in CSS


def test_a_slice_of_the_bars_says_what_it_is():
    """Pointing at a slice tells which model call it is (of how many, how long, its tokens, the tool it asks for), the
    tool that failed and why, or Penny's code and its tools, in a box under the bars, and outlines it (row 721)."""
    assert 'id="splitTip" aria-hidden="true" hidden' in JS and "function tipFor(" in JS and "function showTip(" in JS
    tip = JS.split("function tipFor(")[1].split("function showTip(")[0]
    for part in ("Model call ${callNo(c)} of ${s.calls}", "tokens in, ${num(c.output_tokens)} out", "asks for ", "writes the answer",
                 "failed</b>", "Penny's code", "no tokens, no cost per run", "Nothing traced"):
        assert part in tip, part
    assert '"pointermove", showTip' in JS and '"pointerdown", showTip' in JS and 'e.pointerType === "mouse"' in JS
    assert ".split .tip {" in CSS and "pointer-events: none" in CSS.split(".split .tip {")[1].split("}")[0]
    assert ".split .bar .pick" in CSS and ".split .bar span.picked" in CSS
    # A tap on a slice on a phone shows its tip and lights it; a tap away lets both go, so nothing stays dimmed.
    assert 'if (t.closest(".bar")) { hilite(t.dataset.k); return; }' in JS
    assert 'if (!(e.target.closest && e.target.closest("#splitTime [data-k]"))) hilite(pin);' in JS
