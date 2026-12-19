"""Answers that come as they're made (server.py's live(), web/stream.js), with a fake model.

Penny's stream says only which tools she picks, then her checked answer: her words never reach the page before the
code has checked them (agent/loop.py). Kai's stream carries his words as he writes them.
"""
import json
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

import server
from agent import hosted, llm
from workshop import coach


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


def lines(r) -> list[dict]:
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(x) for x in r.text.splitlines() if x.strip()]


@pytest.fixture
def penny(monkeypatch):
    """Call 1 asks for her orders, call 2 answers."""
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(messages)
        base = {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
        if len(calls) == 1:
            return {**base, "tool_calls": [{"id": "c1", "name": "list_my_orders", "arguments": "{}"}]}
        return {**base, "content": "Your kettle is on its way."}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


def test_penny_streams_her_steps_then_the_same_answer(api, penny):
    ask = {"message": "Where is my kettle?", "customer_id": "cust_you"}
    got = lines(api.post("/api/chat", json={**ask, "stream": True}))
    assert got[:-1] == [{"step": "list_my_orders"}], "the step she took, as she took it"
    done = got[-1]["done"]
    assert done["answer"] == "Your kettle is on its way." and done["tools_called"] == ["list_my_orders"]
    plain = api.post("/api/chat", json=ask).json()  # without stream: one JSON answer, as before
    assert set(plain) == set(done) and plain["answer"] == done["answer"]


def test_penny_never_streams_words_before_the_code_checks_them(api, monkeypatch):
    # A reply with a card number: the code redacts it (agent/guardrails.py), so the stream may not carry her draft.
    card = "4111 1111 1111 1111"
    monkeypatch.setattr(llm, "chat", lambda messages, tools=None, model="": {
        "model": "fake", "content": f"Your card {card} is on file.", "tool_calls": [], "finish_reason": "stop",
        "input_tokens": 1, "output_tokens": 1, "latency_ms": 0})
    r = api.post("/api/chat", json={"message": "What card do you have?", "customer_id": "cust_you", "stream": True})
    got = lines(r)
    assert all(set(x) <= {"step", "done"} for x in got), "only tool names and the checked answer"
    assert card not in r.text, "the draft with the card number never reaches the page"


def test_steps_name_the_tools_and_the_codes_own_order_lookup():
    assert server.steps({"kind": "llm", "tool_requests": [{"name": "search_help_center"}, {"name": "lookup_order"}]}) \
        == ["search_help_center", "lookup_order"]
    assert server.steps({"kind": "guardrail", "name": "orders"}) == ["list_my_orders"]
    assert server.steps({"kind": "llm", "tool_requests": []}) == [] and server.steps({"kind": "tool", "name": "x"}) == []


def chunk(text=None, tool=None, usage=None):
    calls = [NS(index=0, id="t1", function=NS(name=tool, arguments='{"query": "tools"}'))] if tool else None
    return NS(model="fake", usage=usage, choices=[NS(delta=NS(content=text, tool_calls=calls))])


@pytest.fixture
def kai_stream(monkeypatch):
    """Call 1 writes a lead-in, then searches; call 2 writes the answer in two pieces."""
    streams = [[chunk("Let me look."), chunk(tool="search_course")],
               [chunk("A tool "), chunk("is an action."), NS(model="fake", usage=NS(prompt_tokens=5, completion_tokens=3), choices=[])]]
    asked = []
    def create(**kwargs):
        asked.append(kwargs)
        return iter(streams[len(asked) - 1])
    monkeypatch.setattr(llm, "client", lambda: NS(chat=NS(completions=NS(create=create))))
    return asked


def test_kai_streams_his_words_and_drops_a_lead_in_to_a_search(api, kai_stream):
    got = lines(api.post("/api/kai", json={"messages": [{"role": "user", "content": "What is a tool?"}], "stream": True}))
    assert got[:-1] == [{"text": "Let me look."}, {"reset": True}, {"text": "A tool "}, {"text": "is an action."}]
    assert got[-1]["done"]["reply"] == "A tool is an action." and got[-1]["done"]["calls"] == 2
    assert all(k["stream"] for k in kai_stream) and "tools" in kai_stream[0]


def test_kai_without_stream_still_answers_in_one_json(api, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"content": "Hi.", "tool_calls": []})
    r = api.post("/api/kai", json={"messages": [{"role": "user", "content": "Hi"}]})
    assert r.headers["content-type"].startswith("application/json") and r.json()["reply"] == "Hi."


def test_a_spent_budget_on_the_way_is_an_error_line_with_its_words(api, monkeypatch):
    def create(**kwargs):
        raise hosted.OverLimit("You've used today's answers.")
    monkeypatch.setattr(llm, "client", lambda: NS(chat=NS(completions=NS(create=create))))
    got = lines(api.post("/api/kai", json={"messages": [{"role": "user", "content": "Hi"}], "stream": True}))
    assert got == [{"error": "You've used today's answers.", "status": 429}]


def test_every_chat_page_loads_the_stream_reader_before_its_chat(api):
    for path, chat in [("/shop", "widget.js"), ("/units", "kai.js"), ("/", "window.LANDING")]:
        page = api.get(path).text
        assert "stream.js" in page and page.index("stream.js") < page.index(chat), path
    assert set(coach.answer.__code__.co_varnames) >= {"emit"}, "Kai's answer takes emit"
