"""Launch and grow (Units 14 to 18): the rate limit, the health check, and the small windows the units use."""
import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, llm, loop
from agent.config import LLM


# ---- the rate limit: one customer can't run up the bill ------------------------------

def test_the_rate_limit_counts_a_window_of_messages():
    times = []
    assert all(guardrails.rate_ok(times, 100 + i * 0.1) for i in range(guardrails.RATE_LIMIT))
    assert not guardrails.rate_ok(times, 101)  # one too many inside the window
    assert len(times) == guardrails.RATE_LIMIT  # a refused message isn't counted
    assert guardrails.rate_ok(times, 100 + guardrails.RATE_WINDOW + 1)  # a minute on, the old ones are forgotten


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    def chat(messages, tools=None, model=""):
        return {"model": "fake", "content": "Hi!", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    return TestClient(server.app)


def test_the_chat_says_wait_after_too_many_messages(api, monkeypatch):
    monkeypatch.setattr(guardrails, "RATE_LIMIT", 2)
    send = lambda who: api.post("/api/chat", json={"message": "hi", "customer_id": who})
    assert send("cust_maya").status_code == 200 and send("cust_maya").status_code == 200
    r = send("cust_maya")
    assert r.status_code == 429 and "wait a minute" in r.json()["detail"]
    assert send("cust_jordan").status_code == 200  # counted per customer


# ---- is she alive? ------------------------------------------------------------------

def test_the_health_check_makes_no_model_call(api, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: pytest.fail("the health check called the model"))
    body = api.get("/health").json()
    assert body["checks"]["articles"] > 0 and body["checks"]["orders"] > 0
    assert body["ok"] == body["checks"]["model_set"]


# ---- the units' windows ---------------------------------------------------------------

def test_the_limits_are_the_ones_in_code(api):
    body = api.get("/api/learn/limits").json()
    assert body["max_steps"] == server.Switches().max_steps
    assert body["rate"] == {"messages": guardrails.RATE_LIMIT, "seconds": guardrails.RATE_WINDOW}
    assert body["phone_turns"] == guardrails.PHONE_MAX_TURNS
    assert (body["retries"], body["max_wait"], body["timeout"]) == (llm.RETRIES, llm.MAX_WAIT, LLM.timeout)
    assert body["fallback"] == loop.FALLBACK  # Unit 18's Is she alive? fold shows these, never typed copies


def test_mcp_lists_the_same_read_only_tools(api):
    body = api.get("/api/learn/mcp").json()
    listed = {t["name"]: t for t in body["result"]["tools"]}
    assert body["jsonrpc"] == "2.0" and "lookup_order" in listed
    assert "start_return" not in listed and "handoff_to_human" not in listed  # nothing that changes anything
    assert set(listed["lookup_order"]["inputSchema"]["properties"]) == {"order_id"}


def test_the_voice_window_cleans_an_answer(api):
    body = api.post("/api/learn/voice", json={"text": "Order **CP-1001**: see [Returns](/help/returns)."}).json()
    assert body["speech"] == "Order C P 1 0 0 1: see Returns."
    assert "voice conversation" in body["note"] and "out loud" in body["note"]
