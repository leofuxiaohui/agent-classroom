"""The trace simulator (/tools/trace, workshop/trace_sim.py): a free page that replays one Penny turn's trace as it
happened, span by span, with a tool that fails and a guardrail that blocks on purpose. The samples are real runs recorded
once (web/tools/trace_samples.json); a typed message runs Penny live, which the hosted site caps per visitor and address."""
import html
import json
import re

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
    assert [k for k, s in trace_sim.SAMPLES.items() if s.get("break")] == ["fail", "block"]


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
        assert f'<li><a href="{href}">{html.escape(name)}</a>: {html.escape(what)}</li>' in learn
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


def test_the_samples_carry_no_key_and_no_gateway_words():
    text = json.dumps(DATA)
    assert not re.search(r"sk-[A-Za-z0-9]{8}|api[_-]?key|Bearer |Authorization|rate.?limit|/Users/|\\\\Users\\\\", text, re.I)
    assert "@salesforce" not in text and "LLM_API" not in text


# ---- trim -----------------------------------------------------------------------------------------------------

def _row(spans, **kw):
    return {"trace_id": "tr_test", "input": "Where's my kettle?", "answer": "On its way.", "model": "gpt-6-luna",
            "outcome": "answered", "duration_ms": 1200, "input_tokens": 100, "output_tokens": 20, "tools_called": [],
            "conversation_id": "conv_x", "customer_id": "cust_you", "source": "sim", "spans": spans, **kw}


def test_trim_cuts_long_fields_and_never_carries_the_gateway_words():
    run = trace_sim.trim(_row([
        {"kind": "llm", "name": "call 1", "start_ms": 0, "ms": 900, "step": 1, "model": "m", "input_tokens": 100,
         "output_tokens": 20, "finish_reason": "stop", "text": "x" * 2000, "tool_requests": [], "messages": ["the whole prompt"]},
        {"kind": "tool", "name": "list_my_orders", "start_ms": 900, "ms": 2, "step": 1, "arguments": {},
         "result": {"orders": [{"id": f"CP-{i}", "note": "y" * 200} for i in range(9)]}},
        {"kind": "error", "name": "llm", "start_ms": 902, "ms": 1, "error": "429 from the gateway for key sk-abcdef123456"},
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
    assert "runs Penny live" in words and "key" not in words.lower()


def test_a_failed_tool_is_an_error_span_as_its_red_bar_says():
    from agent import otel
    trace = {"trace_id": "tr_x", "duration_ms": 3005, "outcome": "answered", "spans": [
        {"kind": "tool", "name": "list_my_orders", "start_ms": 0, "ms": 3005, "error": True, "arguments": {}, "result": "timeout"},
        {"kind": "tool", "name": "list_my_orders", "start_ms": 3005, "ms": 1, "arguments": {}, "result": {"orders": []}}]}
    assert [s["status"] for s in otel.to_spans(trace)] == ["OK", "ERROR", "OK"]
    for key, r in DATA["runs"].items():  # every sample's OpenTelemetry says ERROR exactly where its waterfall is red
        assert [o["status"] for o in r["otel"][1:]] == ["ERROR" if s.get("error") or s["kind"] == "error" else "OK" for s in r["spans"]], key


def test_where_the_time_and_money_went_puts_both_runs_on_one_scale_and_says_the_gap():
    # one sentence says what made the gap; each section has one axis for both runs, so a bar is as long as its wait or
    # its cost; a call is as wide as its tokens; the lists that said the bars again are gone
    html = (ROOT / "web" / "tools" / "trace.html").read_text(encoding="utf-8")
    assert 'id="splitSay"' in html and 'id="splitTime"' in html and 'id="splitCost"' in html and 'class="sx"' not in html
    body = re.search(r"  function split\(.*?\n  \}\n", JS, re.S).group(0)
    assert "pct(s.end, tTop)" in body and "pct(s.cost, cTop)" in body and "tok(c)" in body and "<ul>" not in body
    assert 'gap(ka, a, sa, kb, b, sb)' in body and "fitBars();" in body
    assert ".split .bar" in CSS and ".stack" not in CSS

def test_a_typed_message_is_never_put_in_the_page_as_html():
    # the message, the answer and every span field reach the page through esc() or textContent; the answer's **bold**
    # is the only markup it makes
    assert "const md = (s) => esc(s)" in JS and '`<p class="me">${esc(r.message)}</p>`' in JS
    assert re.findall(r"\$\{(?:esc\()?label\(", JS) == ["${esc(label("] * JS.count("${esc(label(") and JS.count("${esc(label(") >= 2
    assert "now.textContent = `Riley asks: “${r.message}”" in JS
    lines = [l for l in JS.splitlines() if "${r.message}" in l]
    assert all("textContent" in l for l in lines), lines
