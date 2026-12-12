"""Day 8 challenge: when the model is down, try another one.

Providers have bad minutes: a timeout, a 429, a 500. Today one error ends the turn with
"Sorry, I couldn't finish that", even if another model would have answered.

Add a fallback: when a model call raises, record an error span, then try the same call once with
LLM.fallback_model (LLM_FALLBACK_MODEL in .env). If that fails too, or there's no fallback set, end the
turn the way it ends today (outcome llm_error).

Where: agent/loop.py, the try/except around llm.chat in run_turn().
Check:  uv run python scripts/check.py 8
"""
from agent import llm
from agent.config import LLM, Switches
from agent.loop import FALLBACK, run_turn
from challenge_helpers import reply


def flaky(monkeypatch, works: set[str]) -> list[str]:
    """A model endpoint where only the models in `works` answer. Returns the models that were tried."""
    tried = []
    def chat(messages, tools=None, model="", max_tokens=800):
        tried.append(model or "main")
        if (model or "main") not in works:
            raise TimeoutError("the provider took too long")
        return reply("We ship within the US only.")
    monkeypatch.setattr(llm, "chat", chat)
    return tried


def test_the_fallback_answers_when_the_main_model_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(LLM, "fallback_model", "backup")
    tried = flaky(monkeypatch, works={"backup"})
    out = run_turn("c1", "cust_jordan", [], "Do you ship to Canada?", Switches(), tmp_path)
    assert tried == ["main", "backup"]
    assert out["outcome"] == "answered" and "US only" in out["answer"]
    from agent import trace
    spans = trace.get(out["trace_id"])["spans"]
    assert any(s["kind"] == "error" for s in spans), "keep the first error in the trace, so you can see it happened"


def test_no_fallback_set_ends_the_turn_as_before(monkeypatch, tmp_path):
    monkeypatch.setattr(LLM, "fallback_model", "")
    tried = flaky(monkeypatch, works=set())
    out = run_turn("c1", "cust_jordan", [], "Do you ship to Canada?", Switches(), tmp_path)
    assert tried == ["main"] and out["outcome"] == "llm_error" and out["answer"] == FALLBACK


def test_both_fail(monkeypatch, tmp_path):
    monkeypatch.setattr(LLM, "fallback_model", "backup")
    tried = flaky(monkeypatch, works=set())
    out = run_turn("c1", "cust_jordan", [], "Do you ship to Canada?", Switches(), tmp_path)
    assert tried == ["main", "backup"], "try the fallback once, not in a loop"
    assert out["outcome"] == "llm_error"
