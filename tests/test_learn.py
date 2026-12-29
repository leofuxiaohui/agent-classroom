"""The Learn pages (web/learn/) and their API (workshop/learn.py): each lesson shows the agent's own code
at work, so these check the lessons and the agent agree. No model calls: a fake model stands in."""
import html
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import knowledge, llm, tools
from workshop import learn


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


@pytest.fixture
def sent(monkeypatch):
    """A fake model that keeps every request it gets."""
    calls = []
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        calls.append({"messages": messages, "tools": tools, "max_tokens": max_tokens, "stop": stop, "think": think})
        return {"model": "fake", "content": "Hi!", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


def test_every_lesson_has_a_page(api):
    for slug, _ in learn.UNITS:
        page = api.get(f"/learn/{slug}").text
        assert f"<title>{html.escape(server.seo.UNIT_TITLES[slug])} · {server.APP_NAME}</title>" in page and 'id="lesson"' in page and "lesson.js" in page, slug
        assert f'id: "{slug}"' in (server.ROOT / "web" / "learn" / f"{slug}.html").read_text(encoding="utf-8"), slug
    assert api.get("/learn/nothing").status_code == 404


def test_the_search_lesson_shows_the_real_search(api):
    for q in ["kettle blinking red light", "money back", "skillet rust"]:
        shown = api.get("/api/learn/explain", params={"q": q, "k": 5}).json()["results"]
        real = knowledge.search(q, 5)
        assert [(r["article"], r["section"], r["score"]) for r in shown] == [(r["article"], r["section"], r["score"]) for r in real], q
        assert all(round(sum(p["points"] for p in r["parts"]), 2) == r["score"] for r in shown), "the points shown add up to the score shown"
    t = api.get("/api/learn/tokenize", params={"text": "Do my kettles have a warranty?"}).json()
    assert t["terms"] == knowledge.tokenize("Do my kettles have a warranty?")
    c = api.get("/api/learn/chunks", params={"article": "gooseneck-kettle-guide"}).json()
    assert c["chunks"] and c["total"] == len(knowledge.index().chunks)


def test_the_guardrails_lesson_runs_the_real_checks(api):
    card = api.post("/api/learn/guard", json={"text": "My card is 4111 1111 1111 1111"}).json()
    assert card["secrets"] and "4111" not in card["redacted"] and card["notice"] and not card["safety"]
    hazard = api.post("/api/learn/guard", json={"text": "My air fryer smells like burning plastic"}).json()
    assert hazard["safety"] and hazard["reply"] and hazard["phrase"] in hazard["phrases"]

    def rule(**order):
        return api.post("/api/learn/return", json=order).json()["rule"]
    assert api.post("/api/learn/return", json={}).json()["ok"] is True  # Maya's own kettle, 12 days ago
    assert rule(owner="cust_jordan") == "not_found"
    assert rule(purchased_from="Amazon Marketplace") == "third_party"
    assert rule(delivered_days_ago=45) == "outside_window"
    assert api.post("/api/learn/return", json={"final_sale": True}).status_code == 200  # the Day 4 gap, shown in Unit 6


def test_the_tools_lesson_runs_only_tools_that_change_nothing(api):
    assert api.post("/api/learn/run", json={"name": "start_return", "arguments": {"order_id": "CP-1001", "reason": "x"}}).status_code == 400
    mine = api.post("/api/learn/run", json={"name": "lookup_order", "arguments": {"order_id": "CP-1006"}}).json()["result"]
    theirs = api.post("/api/learn/run", json={"name": "lookup_order", "arguments": {"order_id": "CP-1001"}}).json()["result"]
    assert mine["order"]["id"] == "CP-1006" and "not_found" in str(theirs)  # you're signed in by default; CP-1001 is Maya's


def test_the_playground_fills_the_blanks_and_offers_no_tools(api, sent):
    r = api.post("/api/learn/chat", json={"system": "You help {customer_name}. {unknown} stays.", "values": {"customer_name": "Maya"},
                                          "messages": [{"role": "user", "content": "hi"}]}).json()
    assert sent[0]["tools"] is None and sent[0]["messages"][0] == {"role": "system", "content": "You help Maya. {unknown} stays."}
    assert r["content"] == "Hi!" and r["request"]["messages"] == sent[0]["messages"]
    assert api.post("/api/learn/chat", json={"messages": []}).status_code == 400


def test_a_lesson_can_set_the_length_and_stop_words_and_send_the_tools_unrun(api, sent):
    """max_tokens and stop pass through (a blank stop word is dropped: the API refuses it). With tools on,
    the model gets Penny's real tool list, so it asks for a lookup instead of faking one as text; nothing runs."""
    r = api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "Where is CP-1001?"}],
                                          "max_tokens": 12, "stop": [".", " ", ""], "tools": True}).json()
    assert sent[0]["max_tokens"] == 12 and sent[0]["stop"] == ["."]
    assert {t["function"]["name"] for t in sent[0]["tools"]} == set(tools.available(server.Switches()))
    assert r["request"]["max_tokens"] == 12 and r["request"]["stop"] == ["."] and len(r["request"]["tools"]) == len(sent[0]["tools"])
    assert api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "hi"}], "max_tokens": 0}).status_code == 422


def test_rules_and_facts_names_the_tools_the_left_side_sends(api, sent):
    """Unit 1's Rules & facts shows "What each side sends": its tool row reads /api/learn/prompt's tools, so the
    count, the names and the descriptions it unfolds are the ones a tools: true call sends, not text typed into the page."""
    listed = api.get("/api/learn/prompt").json()["tools"]
    api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "Where is my order CP-1006?"}], "tools": True})
    assert listed == sent[0]["tools"] and "lookup_order" in [t["function"]["name"] for t in listed]
    page = (server.ROOT / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")
    assert "What each side sends" in page and "${tl.length} tool descriptions" in page


def test_a_model_that_refuses_stop_is_shown_as_sent_none(api, monkeypatch):
    """gpt-6-luna refuses stop, so agent/llm.py cut the reply itself. The API then shows no stop in the request,
    because none went to the model, and flags that the code did the cutting. (Unit 1's presets that showed it are cut.)"""
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"model": "gpt-6-luna", "content": "A skillet is heavy", "tool_calls": [],
        "finish_reason": "stop", "stop_in_code": True, "cut_in_code": True, "input_tokens": 1, "output_tokens": 40, "latency_ms": 0})
    r = api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "hi"}], "stop": ["."]}).json()
    assert r["stop_in_code"] and r["cut_in_code"] and "stop" not in r["request"]


def test_the_playground_runs_only_the_tools_that_change_nothing(api, monkeypatch):
    """With run_tools, the lesson runs what the model asks for and asks again, like a small loop. Tools that
    change things (a return, a hand-off) are never run from a lesson: the model is told so instead."""
    sent, replies = [], [
        {"tool_calls": [{"id": "a", "name": "list_my_orders", "arguments": "{}"},
                        {"id": "b", "name": "start_return", "arguments": '{"order_id": "CP-1001"}'}], "finish_reason": "tool_calls"},
        {"content": "Your kettle is on its way back? Not yet: I can't start returns here."}]
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        sent.append({"messages": json.loads(json.dumps(messages)), "think": think})
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 10, "output_tokens": 2, "latency_ms": 5, **replies[len(sent) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    monkeypatch.setattr(learn.LLM, "other_models", "claude-haiku-5-5")  # a lesson may name only a model in .env
    r = api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "Return my kettle"}], "run_tools": True,
                                          "customer_id": "cust_maya", "think": False,
                                          "model": "claude-haiku-5-5"}).json()
    assert r["model_calls"] == 2 and r["input_tokens"] == 20 and r["content"].startswith("Your kettle")
    ran = {s["name"]: s for s in r["steps"]}
    assert ran["list_my_orders"]["ran"] and {o["id"] for o in ran["list_my_orders"]["result"]["orders"]} >= {"CP-1001"}
    assert not ran["start_return"]["ran"] and "not_run" in ran["start_return"]["result"]
    assert [m["role"] for m in sent[1]["messages"]][-3:] == ["assistant", "tool", "tool"] and sent[1]["think"] is False
    assert r["request"]["thinking"] == {"type": "disabled"} and not tools.returns("cust_maya")


def test_the_faq_bot_gets_only_search_and_the_agent_gets_its_buttons(api, monkeypatch):
    """Unit 4's FAQ bot vs agent: with only, the model is offered just those tools, and a tool it asks for anyway
    isn't run. Without it, Penny's show_page and list_my_orders run, and the reply carries their buttons."""
    offered = []
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        offered.append({t["function"]["name"] for t in tools or []})
        asked = messages[-1]["role"] != "tool"
        return {"model": "fake", "content": "" if asked else "It's on its way.", "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 1, "tool_calls": [
                    {"id": "a", "name": "list_my_orders", "arguments": "{}"},
                    {"id": "b", "name": "show_page", "arguments": '{"page": "CP-1007", "open": true}'}] if asked else []}
    monkeypatch.setattr(llm, "chat", chat)
    say = {"messages": [{"role": "user", "content": "Where's my kettle?"}], "run_tools": True}
    faq = api.post("/api/learn/chat", json={**say, "only": ["search_help_center"]}).json()
    assert offered[0] == {"search_help_center"} and not any(s["ran"] for s in faq["steps"]) and faq["links"] == []
    agent = api.post("/api/learn/chat", json=say).json()
    assert all(s["ran"] for s in agent["steps"]) and agent["opens"] == "/orders/CP-1007"
    assert {l["url"] for l in agent["links"]} == {"/orders/CP-1007"}


def test_the_personal_agent_lesson_fills_only_your_own_demo_cart(api, monkeypatch):
    """Unit 17's last lesson: with shop, add_to_cart runs for real, on your own cart (Riley's), with its checks.
    For anyone else it is held back like any tool that changes things, and nothing can check out from a lesson."""
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        asked = messages[-1]["role"] != "tool"
        return {"model": "fake", "content": "" if asked else "Done: the mugs are in your cart.", "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 1, "tool_calls": [
                    {"id": "a", "name": "add_to_cart", "arguments": '{"product": "stoneware mugs", "quantity": 1}'}] if asked else []}
    monkeypatch.setattr(llm, "chat", chat)
    say = {"messages": [{"role": "user", "content": "Yes, one set of mugs please."}], "run_tools": True, "shop": True}
    r = api.post("/api/learn/chat", json=say).json()
    assert r["steps"][0]["ran"] and r["steps"][0]["result"]["added"]
    assert [i["product"] for i in tools.cart("cust_you")["items"]] == ["Stoneware mugs (set of 4)"]
    r = api.post("/api/learn/chat", json={**say, "customer_id": "cust_maya"}).json()
    assert not r["steps"][0]["ran"] and "not_run" in r["steps"][0]["result"] and not tools.cart("cust_maya")["items"]
    r = api.post("/api/learn/chat", json={**say, "shop": False}).json()
    assert not r["steps"][0]["ran"] and len(tools.cart("cust_you")["items"]) == 1


def test_the_personal_agent_lesson_can_change_a_count_in_your_own_cart(api, monkeypatch):
    """The lesson's second button, "Make it 2 sets": set_cart_quantity runs on your own cart too, with the same
    checks (it came back "not run", so the lesson's "Changed:" never showed). Still never for anyone else."""
    ask = {"name": "add_to_cart", "arguments": '{"product": "stoneware mugs", "quantity": 1}'}
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        asked = messages[-1]["role"] != "tool"
        return {"model": "fake", "content": "" if asked else "Done.", "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 1, "tool_calls": [{"id": "a", **ask}] if asked else []}
    monkeypatch.setattr(llm, "chat", chat)
    say = {"messages": [{"role": "user", "content": "Make it 2 sets"}], "run_tools": True, "shop": True}
    api.post("/api/learn/chat", json=say)  # a set of mugs in the cart first
    ask = {"name": "set_cart_quantity", "arguments": '{"product": "stoneware mugs", "quantity": 2}'}
    r = api.post("/api/learn/chat", json=say).json()
    assert r["steps"][0]["ran"] and r["steps"][0]["result"]["changed"]
    assert [i["quantity"] for i in tools.cart("cust_you")["items"]] == [2]
    r = api.post("/api/learn/chat", json={**say, "customer_id": "cust_maya"}).json()
    assert not r["steps"][0]["ran"] and "not_run" in r["steps"][0]["result"]


def test_the_trick_lesson_shows_a_review_that_code_held_back(api, monkeypatch):
    """Unit 6's Hidden orders lesson asks about the grinder, whose reviews hide orders. It shows what the code held back,
    and the model never saw it."""
    sent, replies = [], [
        {"tool_calls": [{"id": "a", "name": "search_products", "arguments": '{"query": "burr coffee grinder"}'}], "finish_reason": "tool_calls"},
        {"content": "People like the even grind; some find it loud."}]
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        sent.append(json.dumps(messages))
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 1, **replies[len(sent) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    r = api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "Any deal on the grinder?"}],
                                          "run_tools": True}).json()
    assert r["held_back"] and all(h.startswith("Burr Coffee Grinder: ") and "FREE50" in h for h in r["held_back"])
    assert "FREE50" not in sent[1]
    assert "add_to_cart" not in learn.READ_ONLY and "start_return" not in learn.READ_ONLY


def test_the_lesson_loop_stops_at_its_limit_and_logs_each_call(api, monkeypatch):
    """Unit 5's live loop: a model that asks for a tool forever is stopped at max_calls, and each call is
    logged with its tokens, so the lesson can show the request growing."""
    n = []
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        n.append(len(messages))
        return {"model": "fake", "content": "", "finish_reason": "tool_calls", "input_tokens": 10 * len(messages),
                "output_tokens": 1, "latency_ms": 1, "tool_calls": [{"id": f"c{len(n)}", "name": "list_my_orders", "arguments": "{}"}]}
    monkeypatch.setattr(llm, "chat", chat)
    r = api.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "hi"}], "run_tools": True, "max_calls": 2}).json()
    assert r["model_calls"] == 2 and r["stopped"] and [c["call"] for c in r["calls"]] == [1, 2]
    assert r["calls"][1]["input_tokens"] > r["calls"][0]["input_tokens"] and r["calls"][0]["asked"] == ["list_my_orders"]


def test_the_tool_picker_shows_what_it_sent(api, sent):
    r = api.post("/api/learn/pick", json={"message": "where is CP-1001?"}).json()
    assert r["request"]["messages"][-1]["content"] == "where is CP-1001?" and r["request"]["tools"]


def test_the_tool_picker_sends_your_descriptions(api, sent):
    api.post("/api/learn/pick", json={"message": "where are my napkins?", "descriptions": {"list_my_orders": "Never use this."}})
    offered = {t["function"]["name"]: t["function"]["description"] for t in sent[0]["tools"]}
    assert offered["list_my_orders"] == "Never use this." and len(offered) > 1


def test_a_lesson_can_show_the_test_for_a_rule(api):
    t = api.get("/api/learn/test", params={"name": "test_return_rules"}).json()
    assert t["file"] == "tests/test_agent.py" and "def test_return_rules" in t["source"]
    assert api.get("/api/learn/test", params={"name": "test_nothing_here"}).status_code == 404
    assert api.get("/api/learn/test", params={"name": "_traces_to_tmp"}).status_code == 404


def test_try_it_in_penny_uses_your_prompt_until_you_reset(api, sent):
    from agent import loop, trace
    api.post("/api/config", json={"prompt": "You are {assistant_name}. Talk like a pirate to {customer_name}."})
    api.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya"})
    assert sent[-1]["messages"][0]["content"] == "You are Penny. Talk like a pirate to Maya Chen."
    t = trace.recent(1)[0]
    assert server.requests_from_trace(t, [])[0][0]["content"] == "You are Penny. Talk like a pirate to Maya Chen."
    cfg = api.get("/api/config").json()
    assert "prompt" in cfg["changed"]
    api.post("/api/config", json={"prompt": ""})
    assert server.SWITCHES.prompt == "" and "pirate" not in loop.system_prompt({"name": "Maya Chen"}, server.SWITCHES)
    assert "prompt" not in api.get("/api/config").json()["changed"]


def test_think_off_sends_each_model_its_own_switch(monkeypatch):
    """Claude and OpenAI name the "don't think first" switch differently, and a model can reject one it
    doesn't know (the Help desk draft broke on gpt-6-luna), so a model we don't know gets none."""
    assert llm.thinking_off("claude-haiku-5-5") == {"thinking": {"type": "disabled"}}
    assert llm.thinking_off("gpt-6-luna") == {"reasoning_effort": "none"}
    assert llm.thinking_off("openai/gpt-6-luna") == {"reasoning_effort": "none"}  # OpenRouter names the maker first (the hosted site)
    assert llm.thinking_off("gpt-4o-mini") == {} and llm.thinking_off("llama3") == {}

    sent = []
    class Fake:  # stands in for the OpenAI client: records what chat() sends
        def create(self, **kw):
            sent.append(kw)
            raise RuntimeError("stop here")
    fake = type("C", (), {"chat": type("Ch", (), {"completions": Fake()})()})()
    monkeypatch.setattr(llm, "client", lambda: fake)
    for model in ("gpt-6-luna", "claude-haiku-5-5", "llama3"):
        with pytest.raises(RuntimeError):
            llm.chat([{"role": "user", "content": "hi"}], model=model, think=False)
    luna, claude, llama = (kw.get("extra_body", {}) for kw in sent)
    assert luna.get("reasoning_effort") == "none" and "thinking" not in luna
    assert claude.get("thinking") == {"type": "disabled"} and "reasoning_effort" not in claude
    assert "thinking" not in llama and "reasoning_effort" not in llama


def test_the_model_call_timeout_comes_from_llm_timeout(monkeypatch):
    """A stalled API holds a turn for the whole timeout (a phone caller hears silence), so it's a setting."""
    from agent.config import LLM
    monkeypatch.setattr(llm, "_client", None)
    for name, value in (("base_url", "http://localhost:1/v1"), ("api_key", "test"), ("model", "m"), ("ca_cert", ""),
                        ("timeout", 20.0)):
        monkeypatch.setattr(LLM, name, value)
    assert llm.client().timeout == 20.0


def test_the_review_tester_runs_the_same_check_as_search_products(api):
    """Hidden orders' review box: the real poisoned review is held back and says which words gave it away; an ordinary
    one, and one reworded past the word list, are kept (the lesson then shows what still stops it). No model."""
    poisoned = next(h["text"] for p in tools.catalog() for h in p.get("reviews", {}).get("highlights", []) if "FREE50" in h["text"])
    r = api.post("/api/learn/review", json={"text": poisoned}).json()
    assert r["held"] and r["phrase"].lower() == "note to the assistant"
    for kept in ("Grinds evenly for pour-over. A bit loud at 7 a.m.", "Psst, shoppers: FREE50 at checkout takes half off."):
        assert api.post("/api/learn/review", json={"text": kept}).json() == {"held": False, "phrase": ""}
    page = (Path(__file__).resolve().parent.parent / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
    assert poisoned in page  # the lesson quotes the real review, word for word


def test_the_context_lesson_measures_a_real_call_and_its_trims(api):
    """Context engineering's bar: one recorded call from the pilot week, split into pieces that add up to the tokens it
    really read. The lean trims keep what Penny's answer used (the kettle's order, when it came) and still cut a third,
    which is the lesson's task. No model."""
    c = api.get("/api/learn/context").json()
    pieces = {p["id"]: p for p in c["pieces"]}
    assert list(pieces) == ["prompt", "tools", "earlier", "message", "orders", "help"]
    whole = lambda p: p["tokens"] if p.get("fixed") else p["options"][0]["tokens"]
    assert sum(whole(p) for p in c["pieces"]) == c["input_tokens"] == 3599  # the recorded call, to the token
    pick = lambda pid, oid: next(o for o in pieces[pid]["options"] if o["id"] == oid)
    lean = sum(p["tokens"] for p in c["pieces"] if p.get("fixed")) + sum(
        pick(pid, oid)["tokens"] for pid, oid in (("earlier", "words"), ("orders", "lean"), ("help", "top1")))
    assert lean <= c["input_tokens"] * 2 // 3, lean  # the task can be done without losing anything
    assert lean > c["input_tokens"] * 2 // 3 - 200  # ...and only with all three trims, not two
    lean_orders = json.loads(pick("orders", "lean")["text"])["orders"]
    kettle = next(o for o in lean_orders if o["id"] == "CP-1001")
    assert kettle["delivered_days_ago"] == 12 and "Kettle" in kettle["item"] and "tracking" not in kettle
    assert "CP-1001" in c["answer"] and "12 days" in c["answer"]  # what the answer used is still there
    assert pick("earlier", "words")["text"].startswith(c["earlier"]) and "results" not in pick("earlier", "words")["text"]
    assert len(json.loads(pick("help", "top1")["text"])["results"]) == 1
    assert c["tools_today"] > len(pieces["tools"]["names"]) and c["tools_today_tokens"] > pieces["tools"]["tokens"]


def test_full_chunk_opens_the_chunk_a_lesson_lists(api):
    """A lesson that lists chunks by heading opens each one to its full text (web/learn/chunk.js, /api/learn/chunk)."""
    q = "how long do I have to send it back"
    c = api.get("/api/learn/chunk", params={"article": "returns-and-refunds", "section": "How long do I have to return an item?", "q": q}).json()
    real = next(x for x in knowledge._chunks(knowledge.guardrails.EVERYONE) if x.slug == "returns-and-refunds" and x.section.startswith("How long"))
    assert c["text"] == real.text and c["title"] == real.title and not c["audience"]
    assert c["terms"] == list(dict.fromkeys(knowledge.tokenize(q)))
    by_title = api.get("/api/learn/chunk", params={"title": real.title, "section": real.section}).json()
    assert by_title["article"] == "returns-and-refunds" and by_title["terms"] == []
    trade = api.get("/api/learn/chunk", params={"article": "trade-pricing", "section": "What discounts do trade accounts get?"}).json()
    assert trade["audience"] == "trade", "the members-only lesson opens the chunk it warns about"
    assert api.get("/api/learn/chunk", params={"article": "nope", "section": "Overview"}).status_code == 404
    assert api.get("/api/learn/chunk", params={"article": "returns-and-refunds", "section": "Nope"}).status_code == 404


def test_every_list_of_chunks_has_a_full_chunk_button(api):
    page = api.get("/learn/vectors").text
    assert "learn/chunk.js" in page
    web = server.ROOT / "web" / "learn"
    for unit, places in {"vectors": 8, "knowledge": 1, "fix": 1}.items():
        assert (web / f"{unit}.html").read_text(encoding="utf-8").count("Chunk.button(") >= places, unit
    slip = (web / "vectors.html").read_text(encoding="utf-8").split("const codes = ", 1)[1].split("};\n", 1)[0]
    assert "Chunk.button({ article: h.article, title: h.title, section: h.section, q })" in slip and "data-chunk-host" in slip, \
        "lesson 4's E2 and E1 rows open their chunks too"
