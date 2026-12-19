"""workshop/mcp_server.py: the course at /mcp, for a student's own agent. The protocol, every tool on every lesson,
and the one promise that matters most: a quick check's answer never leaves the server. No model, no network."""
import re

import pytest
from fastapi.testclient import TestClient

import server
from workshop import mcp_server as mcp

client = TestClient(server.app)
BASE = "https://agentclassroom.dev"


def rpc(method: str, params: dict | None = None, mid: int = 1) -> dict:
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})
    assert r.status_code == 200, r.text
    assert r.headers["access-control-allow-origin"] == "*"
    return r.json()


def tool(name: str, **args) -> dict:
    return rpc("tools/call", {"name": name, "arguments": args})["result"]


EVERY_LESSON = [(key, k) for key, _, _ in mcp.units() for k in range(1, len(mcp.lessons(key)) + 1)]
EVERY_CHECK = [(key, k) for key, k in EVERY_LESSON if mcp.lessons(key)[k - 1]["check"]]


def test_initialize_speaks_the_clients_version_and_says_how_to_coach():
    r = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})["result"]
    assert r["protocolVersion"] == "2025-06-18"
    assert r["serverInfo"]["name"] == "agent-classroom" and set(r["capabilities"]) == {"tools", "prompts"}
    assert "never gives the right answer away" in r["instructions"]
    newer = rpc("initialize", {"protocolVersion": "2031-01-01"})["result"]["protocolVersion"]
    assert newer == mcp.VERSIONS[0]  # one it doesn't know: its newest, and the client decides


def test_the_try_it_stays_the_students_to_do():
    """Asked to "visualize it", Claude Duet drew Unit 0's sorter with two real cards already sorted (2026-12-19), and
    a ChatGPT Dot did the same. The instructions, every lesson and the prompt say the Try it isn't the agent's to do."""
    init = rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]["instructions"]
    assert "Never sort, answer or fill it in for them" in init and "Try it left blank" in init
    assert "don't sort, answer or fill it in for them, even in a picture" in tool("get_lesson", unit="plan", lesson="1")["content"][0]["text"]
    prompt = rpc("prompts/get", {"name": "teach_unit", "arguments": {"unit": "0"}})["result"]["messages"][0]["content"]["text"]
    assert "leave the Try it blank" in prompt


def test_a_notification_gets_no_reply_and_ping_answers():
    r = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert r.status_code == 202 and r.content == b""
    assert rpc("ping")["result"] == {}


def test_every_tool_is_read_only_with_a_closed_schema():
    tools = rpc("tools/list")["result"]["tools"]
    assert [t["name"] for t in tools] == list(mcp.TOOLS)
    for t in tools:
        assert t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"], t["name"]
        schema = t["inputSchema"]
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert set(schema["required"]) <= set(schema["properties"]), t["name"]
        assert 40 < len(t["description"]) < 300, t["name"]


def test_list_units_has_every_unit_in_order_with_its_page():
    data = tool("list_units")["structuredContent"]["units"]
    assert [u["unit"] for u in data] == list(range(25))
    assert data[7]["key"] == "agent" and data[7]["lessons"] == 0 and data[7]["on_core_path"]
    assert all(u["url"].endswith(f"/learn/{u['key']}") for u in data if u["key"] != "agent")
    assert data[4]["core_lessons"] == [1, 2, 5] and not data[10]["on_core_path"]


@pytest.mark.parametrize("key,k", EVERY_LESSON, ids=lambda x: str(x))
def test_every_lesson_reads_in_words(key, k):
    r = tool("get_lesson", unit=key, lesson=str(k))
    assert not r["isError"], r["content"][0]["text"]
    d, text = r["structuredContent"], r["content"][0]["text"]
    assert d["read"] and d["title"] and f"/learn/{key}#{d['id']}" in d["url"]
    assert "\x00" not in text and "${" not in text and "<" not in re.sub(r"<[=-]|<\d", "", text), text[:400]


@pytest.mark.parametrize("key,k", EVERY_CHECK, ids=lambda x: str(x))
def test_every_quick_check_asks_three_options_and_keeps_its_answer(key, k):
    c = mcp.lessons(key)[k - 1]["check"]
    asked = tool("get_check", unit=key, lesson=str(k))
    assert not asked["isError"]
    shown = asked["structuredContent"]
    assert shown["question"] == c["q"] and [o["text"] for o in shown["options"]] == c["options"]
    assert "answer" not in shown and "why" not in shown and not [m for m in c["miss"] + [c["why"]] if m and m in str(shown)]
    assert all(o and "${" not in o for o in c["options"]) and c["q"]
    right = mcp.LETTERS[c["answer"]]
    for j, letter in enumerate(mcp.LETTERS):
        r = tool("check_answer", unit=key, lesson=str(k), choice=letter.lower() if j else letter)
        d = r["structuredContent"]
        assert d["right"] == (letter == right)
        if letter != right:
            assert d["miss"] == c["miss"][j] and d["miss"]
            said = r["content"][0]["text"]
            assert f" {right}." not in said and "why" not in d, said  # a wrong pick never names the right one


def test_a_unit_reads_whole_as_its_md_copy_does():
    r = tool("get_unit", unit="Unit 5")
    assert "## Lesson 1 of 6: Model + harness" in r["content"][0]["text"]
    assert r["structuredContent"]["key"] == "loop"
    assert "/agent" in tool("get_unit", unit="7")["content"][0]["text"]


def test_a_unit_or_lesson_it_doesnt_have_says_what_there_is():
    r = tool("get_lesson", unit="nope")
    assert r["isError"] and "5 loop" in r["content"][0]["text"]
    r = tool("get_lesson", unit="loop", lesson="99")
    assert r["isError"] and "1 cycle" in r["content"][0]["text"]
    r = tool("check_answer", unit="loop", lesson="1", choice="D")
    assert r["isError"] and "A, B or C" in r["content"][0]["text"]
    assert tool("get_lesson", unit="agent")["isError"]


def test_search_and_glossary_link_back_to_the_site():
    found = tool("search_course", query="why put rules in code")["structuredContent"]["results"]
    assert found and all(f["link"] is None or f["link"].startswith("http") for f in found)
    word = tool("glossary", term="Harness")["structuredContent"]["terms"][0]
    assert word["term"] == "Harness" and word["unit"]["unit"] == 5
    assert "Harness" in tool("glossary")["structuredContent"]["terms"]
    assert tool("glossary", term="zzzz")["isError"]


def test_the_prompt_coaches_one_unit_and_hides_the_answer():
    listed = rpc("prompts/list")["result"]["prompts"]
    assert [p["name"] for p in listed] == ["teach_unit"]
    got = rpc("prompts/get", {"name": "teach_unit", "arguments": {"unit": "Loop"}})["result"]
    text = got["messages"][0]["content"]["text"]
    assert "Unit 5" in text and "Never tell me the right option" in text
    assert "Unit 0" in rpc("prompts/get", {"name": "teach_unit"})["result"]["messages"][0]["content"]["text"]


def test_protocol_errors():
    assert rpc("nope")["error"]["code"] == -32601
    assert rpc("tools/call", {"name": "nope"})["error"]["code"] == -32602
    assert rpc("prompts/get", {"name": "nope"})["error"]["code"] == -32602
    r = client.post("/mcp", content=b"{not json", headers={"content-type": "application/json"})
    assert r.status_code == 400 and r.json()["error"]["code"] == -32700
    r = client.post("/mcp", json=[{"jsonrpc": "2.0", "id": 1, "method": "ping"}])
    assert r.json()["error"]["code"] == -32600
    r = client.post("/mcp", content=b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"' + b"a" * 70000 + b'"}}')
    assert r.status_code == 413


def test_get_says_what_it_is_and_a_browser_may_ask():
    r = client.get("/mcp")
    assert r.status_code == 405 and "POST" in r.headers["allow"] and "connector" in r.text
    r = client.options("/mcp")
    assert r.status_code == 204 and "Mcp-Protocol-Version" in r.headers["access-control-allow-headers"]


def test_the_hosted_site_makes_no_visitor_copy_for_an_mcp_call():
    """An MCP client sends no cookie: without the skip, each call would make a new visitor and a folder."""
    import inspect
    from agent import hosted
    assert '"/mcp"' in inspect.getsource(hosted.middleware)
