"""Fakes for the challenge tests: a scripted model, so no test calls a real one."""
import json

import pytest

from agent import llm


def reply(content: str = "", tool_calls: list | None = None) -> dict:
    """One fake model reply, in the shape agent/llm.py returns."""
    return {"model": "fake", "content": content, "tool_calls": tool_calls or [],
            "finish_reason": "tool_calls" if tool_calls else "stop", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}


def call(name: str, n: int = 1, **args) -> dict:
    return {"id": f"call_{name}_{n}", "name": name, "arguments": json.dumps(args)}


@pytest.fixture
def scripted_model(monkeypatch):
    """Replace the model with a script: scripted_model([reply(...), reply(...)]). Returns the messages it saw."""
    def install(replies):
        seen = []
        def chat(messages, tools=None, model="", max_tokens=800):
            seen.append(messages)
            return replies[min(len(seen), len(replies)) - 1]
        monkeypatch.setattr(llm, "chat", chat)
        return seen
    return install
