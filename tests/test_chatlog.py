"""The chats the live site keeps for its owner (agent/chatlog.py, the chats table in agent/hosted.sql): each message to
Penny, Kai or a lesson's playground and the reply, under the hashed visitor id, never for the owner, a crawler or a
test browser, kept 30 days, and the privacy page says so."""
import re
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import chatlog, cloud, hosted, telemetry
from workshop import coach, learn

ROOT = Path(__file__).resolve().parent.parent
BROWSER = {"user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
CARD = "4111 1111 1111 1111"


@pytest.fixture
def chats(tmp_path, monkeypatch):
    """The live site with Supabase, where every saved chat lands in a list; the model is faked."""
    rows: list[dict] = []
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "_switches", {})
    monkeypatch.setattr(hosted, "_seen", {})
    monkeypatch.setattr(hosted, "_last_sweep", [time.time()])
    monkeypatch.setattr(telemetry, "_per_day", {})
    monkeypatch.setattr(cloud, "on", lambda: True)
    monkeypatch.setattr(cloud, "select", lambda table, **f: [])
    monkeypatch.setattr(cloud, "rpc", lambda name, **a: name == "take_turn" or None)  # each request gets its turn at once
    monkeypatch.setattr(cloud, "upsert", lambda table, row, on_conflict="": rows.append(row) if table == "chats" else None)
    monkeypatch.setattr(hosted, "pull", lambda vid, folder, others=False: False)
    monkeypatch.setattr(hosted, "_push_in_turn", lambda *a: None)
    for name in ("TELEMETRY", "VERCEL", "OWNER_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(server, "run_turn", lambda cid, customer, history, message, *a, **k: {
        "answer": f"Penny says hi to: {message}", "handed_off": None, "outcome": "answered", "sources": [], "products": [],
        "links": [], "trace_id": None, "tools_called": [], "tokens": 1})
    monkeypatch.setattr(coach, "answer", lambda msgs, page="", progress=None, image=None, nav=None, emit=None: {
        "reply": f"Kai says: {msgs[-1]['content']}", "links": [], "calls": 1})
    monkeypatch.setattr(learn, "_call", lambda sent, *a, **k: {
        "content": "A lesson reply", "tool_calls": [], "input_tokens": 1, "output_tokens": 1, "thinking_tokens": 0, "latency_ms": 1})
    return rows


def talk(c: TestClient, headers=BROWSER):
    c.post("/api/chat", json={"message": "Where's my order?", "customer_id": "cust_you", "page": "/shop/kettle"}, headers=headers)
    c.post("/api/chat", json={"message": "and the pan?", "customer_id": "cust_you", "sandbox": True}, headers=headers)
    c.post("/api/kai", json={"messages": [{"role": "user", "content": "What is a trace?"}], "page": "/learn/trace"}, headers=headers)
    c.post("/api/learn/chat", json={"messages": [{"role": "user", "content": "Say hello"}]},
           headers={**headers, "referer": "https://agentclassroom.dev/learn/llm?x=1"})


def test_each_message_and_reply_is_kept_under_the_hashed_id(chats):
    c = TestClient(server.app)
    talk(c)
    assert [(r["bot"], r["place"], r["said"], r["reply"]) for r in chats] == [
        ("penny", "/shop/kettle", "Where's my order?", "Penny says hi to: Where's my order?"),
        ("penny", "home", "and the pan?", "Penny says hi to: and the pan?"),
        ("kai", "/learn/trace", "What is a trace?", "Kai says: What is a trace?"),
        ("lesson", "/learn/llm", "Say hello", "A lesson reply")]
    vid = hosted.verify(c.cookies.get(hosted.COOKIE))
    assert vid and {r["who"] for r in chats} == {hosted.hashed(vid)} and vid not in str(chats)
    assert re.fullmatch(r"conv_[0-9a-f]{8}", chats[0]["convo"]) and chats[2]["convo"] == ""


def test_a_streamed_kai_answer_is_kept_too(chats):
    TestClient(server.app).post("/api/kai", json={"messages": [{"role": "user", "content": "Hi Kai"}], "stream": True}, headers=BROWSER)
    assert [(r["bot"], r["said"]) for r in chats] == [("kai", "Hi Kai")]


def test_never_for_the_owner_a_test_browser_a_laptop_or_with_TELEMETRY_0(chats, monkeypatch):
    talk(TestClient(server.app), headers={"user-agent": "Mozilla/5.0 HeadlessChrome/131.0"})
    assert chats == []
    monkeypatch.setattr(hosted, "is_owner", lambda request: True)
    talk(TestClient(server.app))
    assert chats == []
    monkeypatch.undo()


def test_off_on_a_laptop_and_with_TELEMETRY_0(chats, monkeypatch):
    monkeypatch.setenv("TELEMETRY", "0")
    talk(TestClient(server.app))
    assert chats == []
    monkeypatch.delenv("TELEMETRY")
    monkeypatch.setattr(hosted, "HOSTED", False)
    talk(TestClient(server.app))
    assert chats == []


def test_a_card_or_password_is_masked_and_a_picture_only_named(chats):
    c = TestClient(server.app)
    c.post("/api/chat", json={"message": f"card {CARD}, my password is Hunter2!", "customer_id": "cust_you"}, headers=BROWSER)
    c.post("/api/kai", json={"messages": [{"role": "user", "content": "look"}], "image": "data:image/png;base64,iVBORw0KGgo="}, headers=BROWSER)
    assert CARD not in str(chats) and "Hunter2" not in str(chats) and "my password is" in chats[0]["said"]
    assert chats[1]["said"] == "look [with a picture]" and "base64" not in str(chats)


def test_a_lost_database_never_breaks_a_chat(chats, monkeypatch):
    def down(*a, **k):
        raise cloud.CloudError("down")
    monkeypatch.setattr(cloud, "upsert", down)
    r = TestClient(server.app).post("/api/kai", json={"messages": [{"role": "user", "content": "hi"}]}, headers=BROWSER)
    assert r.status_code == 200 and r.json()["reply"] == "Kai says: hi"
    assert chatlog.save("kai", "x", "y") is False  # and outside a request, nothing to save


def test_the_chats_table_is_locked_and_swept_after_30_days():
    sql = (ROOT / "agent" / "hosted.sql").read_text(encoding="utf-8")
    assert "create table if not exists chats" in sql and "alter table chats         enable row level security;" in sql
    assert re.search(r"revoke all on [^;]*\bchats\b[^;]* from anon, authenticated;", sql)
    sweep = sql[sql.index("create or replace function sweep"):]
    assert "delete from chats where at < now() - interval '30 days';" in sweep[:sweep.index("end $$;")]


def test_the_privacy_page_says_the_chats_are_kept():
    text = (ROOT / "web" / "legal" / "privacy.md").read_text(encoding="utf-8")
    assert "We keep your chats with Penny and Kai for 30 days to improve the course." in text
    assert "only you can see" not in text
