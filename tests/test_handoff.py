"""Hand-off to a person, end to end through the API, with a fake model.

The rule under test: once a chat is handed off, the bot stays out of it
until the person on the desk closes the ticket.
"""
import json

import pytest
from fastapi.testclient import TestClient

import server
from agent import llm


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


@pytest.fixture
def model(monkeypatch):
    """Turn 1: the model hands off. Any later call answers 'bot is back'. Records every call."""
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(messages)
        base = {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
        if len(calls) == 1:
            args = json.dumps({"summary": "Kettle shows red light every boil; descaled, still happens", "order_id": "CP-1001"})
            return {**base, "tool_calls": [{"id": "c1", "name": "handoff_to_human", "arguments": args}]}
        if len(calls) == 2:
            return {**base, "content": "A specialist will reply here."}
        return {**base, "content": "Bot is back."}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


def say(api, text, cid=None, customer="cust_maya"):
    r = api.post("/api/chat", json={"message": text, "customer_id": customer, "conversation_id": cid})
    assert r.status_code == 200, r.text
    return r.json()


def test_full_handoff_loop(api, model):
    first = say(api, "I want a real person. Order CP-1001, the kettle shows a red light every time.")
    cid, ticket_id = first["conversation_id"], first["handed_off"]
    assert first["mode"] == "waiting" and ticket_id

    # Waiting for a person: the message queues on the ticket, the model is not called.
    queued = say(api, "Are you there?", cid)
    assert queued["answer"] is None and queued["mode"] == "waiting" and len(model) == 2

    # The desk claims and replies; the widget's poll sees both.
    assert api.post(f"/api/tickets/{ticket_id}/claim", json={"agent": "Alex"}).status_code == 200
    assert api.post(f"/api/tickets/{ticket_id}/reply", json={"text": "Hi Maya, looking now."}).status_code == 200
    updates = api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_maya"}).json()
    assert updates["mode"] == "human" and updates["agent"] == "Alex"
    assert [m["from"] for m in updates["messages"]] == ["customer", "system", "agent"]

    # Still the person's chat: no model call.
    assert say(api, "Thanks!", cid)["mode"] == "human" and len(model) == 2

    # Close: the bot answers again, and it can see what the person said.
    api.post(f"/api/tickets/{ticket_id}/close")
    back = say(api, "One more question.", cid)
    assert back["mode"] == "bot" and back["answer"] == "Bot is back."
    assert "looking now" in json.dumps(model[-1])


def test_ticket_has_what_the_bot_collected(api, model):
    first = say(api, "I want a real person. Order CP-1001.")
    t = next(t for t in api.get("/api/tickets").json() if t["id"] == first["handed_off"])
    assert t["order_id"] == "CP-1001" and t["customer_name"].startswith("Maya")
    assert t["transcript"][0]["role"] == "user" and t["trace_id"]


def test_reply_needs_a_claim_and_closed_tickets_stay_closed(api, model):
    tid = say(api, "real person please")["handed_off"]
    assert api.post(f"/api/tickets/{tid}/reply", json={"text": "hi"}).status_code == 409
    api.post(f"/api/tickets/{tid}/close")
    assert api.post(f"/api/tickets/{tid}/claim", json={"agent": "Alex"}).status_code == 409
    assert api.post("/api/tickets/T-NOPE/claim", json={"agent": "Alex"}).status_code == 404


def test_only_the_signed_in_customer_sees_desk_replies(api, model):
    cid = say(api, "real person please")["conversation_id"]
    r = api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_jordan"})
    assert r.status_code == 404


def test_secrets_are_redacted_before_the_desk_sees_them(api, model):
    first = say(api, "real person please")
    say(api, "my card is 4111 1111 1111 1111", first["conversation_id"])
    t = next(t for t in api.get("/api/tickets").json() if t["id"] == first["handed_off"])
    assert "4111 1111" not in json.dumps(t)


def test_safety_report_while_waiting_marks_the_ticket_urgent(api, model):
    first = say(api, "real person please")
    say(api, "wait, now the toaster is sparking", first["conversation_id"])
    t = next(t for t in api.get("/api/tickets").json() if t["id"] == first["handed_off"])
    assert t["urgent"] is True and len(model) == 2


# ---- agent assist: "Draft with <assistant>" on the Help desk ------------------------------------

@pytest.fixture
def drafter(monkeypatch):
    """A fake model for drafts: returns `text` and records the messages it was sent.
    The chat itself (a call with tools) still goes to the `model` fake, so the hand-off happens as before."""
    seen = {"text": "Hi Maya, I'm sorry about the kettle. I'm checking order CP-1001 now.", "calls": []}
    chat_model = llm.chat
    def chat(messages, tools=None, model="", max_tokens=800, **kw):
        if tools is not None:
            return chat_model(messages, tools, model)
        seen["calls"].append(messages)
        return {"model": "fake", "content": seen["text"], "tool_calls": [], "finish_reason": seen.get("finish", "stop"),
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    return seen


def test_a_draft_needs_a_claim_and_never_sends_itself(api, model, drafter):
    first = say(api, "I want a real person. Order CP-1001, the kettle shows a red light every time.")
    tid = first["handed_off"]
    assert api.post(f"/api/tickets/{tid}/draft").status_code == 409  # waiting: nobody to draft for
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    before = api.get("/api/tickets").json()[0]["messages"]
    r = api.post(f"/api/tickets/{tid}/draft")
    assert r.status_code == 200 and "CP-1001" in r.json()["draft"]
    assert api.get("/api/tickets").json()[0]["messages"] == before  # only text back: the person sends it
    sent = json.dumps(drafter["calls"][-1])
    assert "Riley" in sent and "red light" in sent and "can be returned" in sent  # the chat, the name, the code's verdict
    assert api.post("/api/tickets/T-NOPE/draft").status_code == 404


def test_a_draft_is_traced_as_help_desk_and_redacted(api, model, drafter):
    tid = say(api, "real person please")["handed_off"]
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    drafter["text"] = "I see the card 4111 1111 1111 1111 on file. Your password is hunter2."
    r = api.post(f"/api/tickets/{tid}/draft").json()
    assert "4111 1111" not in r["draft"] and "hunter2" not in r["draft"]
    desk = api.get("/api/traces", params={"source": "desk"}).json()
    assert [t["trace_id"] for t in desk] == [r["trace_id"]] and desk[0]["outcome"] == "draft"
    assert r["trace_id"] not in [t["trace_id"] for t in api.get("/api/traces").json()]  # not mixed in with the chats


def test_a_draft_says_so_when_the_model_fails(api, model, monkeypatch):
    tid = say(api, "real person please")["handed_off"]
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    def broken(*a, **kw):
        raise TimeoutError("slow")
    monkeypatch.setattr(llm, "chat", broken)
    r = api.post(f"/api/tickets/{tid}/draft")
    assert r.status_code == 503 and "yourself" in r.json()["detail"]


def test_an_empty_or_cut_off_draft_is_an_error_not_a_draft(api, model, drafter):
    """A model that thinks first can use up the budget and write nothing (or half a word)."""
    tid = say(api, "real person please")["handed_off"]
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    drafter["text"], drafter["finish"] = "", "length"
    assert api.post(f"/api/tickets/{tid}/draft").status_code == 503
    drafter["text"] = "Than"
    assert api.post(f"/api/tickets/{tid}/draft").status_code == 503
    assert api.get("/api/traces", params={"source": "desk"}).json()[0]["outcome"] == "no_draft"


def test_handing_back_names_the_assistant(api, model):
    tid = say(api, "real person please")["handed_off"]
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    api.post(f"/api/tickets/{tid}/close")
    t = api.get("/api/tickets").json()[0]
    assert t["messages"][-1]["text"] == f"Riley handed the chat back to {server.business.get('assistant_name')}."


def test_a_closed_chat_can_be_reopened_and_comes_back_to_the_desk(api, model):
    first = say(api, "real person please")
    cid, tid = first["conversation_id"], first["handed_off"]
    api.post(f"/api/tickets/{tid}/claim", json={"agent": "Riley"})
    api.post(f"/api/tickets/{tid}/close")
    assert api.post(f"/api/tickets/{tid}/reopen", json={"agent": "Riley"}).status_code == 200
    t = next(t for t in api.get("/api/tickets").json() if t["id"] == tid)
    assert t["status"] == "claimed" and t["messages"][-1]["text"] == "Riley reopened the chat."
    # The person has it again: the customer's next message goes to the desk, not the model.
    calls = len(model)
    assert say(api, "One more thing.", cid)["mode"] == "human" and len(model) == calls
    updates = api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_maya"}).json()
    assert updates["mode"] == "human" and updates["ticket"] == tid
    assert api.post(f"/api/tickets/{tid}/reopen", json={"agent": "Riley"}).status_code == 409  # it isn't closed


def test_reopen_refuses_when_the_chat_has_a_newer_open_ticket(tmp_path):
    from agent import helpdesk
    old = helpdesk.create("c1", "cust_maya", "first", "", False, "tr1", [], data_dir=tmp_path)
    helpdesk.close(old["id"], data_dir=tmp_path)
    helpdesk.create("c1", "cust_maya", "second", "", False, "tr2", [], data_dir=tmp_path)
    with pytest.raises(ValueError):
        helpdesk.reopen(old["id"], "Riley", data_dir=tmp_path)


def test_the_crm_shows_exactly_what_the_assistant_reads(api):
    """'See it as Penny': the prompt line that names the customer and list_my_orders' real reply. No email, no verdicts."""
    seen = api.get("/api/crm/customers/cust_maya").json()["bot_sees"]
    assert "Maya Chen" in seen["prompt_line"]
    assert {o["id"] for o in seen["list_my_orders"]["orders"]} == {"CP-1001", "CP-1004"}
    text = json.dumps(seen)
    assert "maya@example.com" not in text and "returnable" not in text and "cust_jordan" not in text


def test_a_fresh_desk_starts_with_two_example_tickets_marked_example(tmp_path, monkeypatch):
    """data/helpdesk.seed.json: copied in the first time data/helpdesk.json is missing, times moved to just now."""
    from datetime import datetime, timezone

    from agent import business, helpdesk, tools
    rows = helpdesk.seed()
    assert [t["id"] for t in rows] == ["T-EX0002", "T-EX0001"] and all(t["example"] for t in rows)
    now = datetime.now(timezone.utc).isoformat()
    for t in rows:
        assert "ago_min" not in t and t["at"] < now and all("ago_min" not in m and m["at"] < now for m in t["messages"])
        order = next(o for o in tools.orders() if o["id"] == t["order_id"])  # real customers and their own orders
        assert order["customer_id"] == t["customer_id"] and not t["conversation_id"].startswith("conv_")
    assert "{assistant}" not in json.dumps(rows) and business.get("assistant_name") in rows[0]["messages"][-1]["text"]
    assert {t["status"] for t in rows} == {"open", "closed"}

    # Only the real data folder is seeded: a test's own folder starts empty.
    assert helpdesk.list_tickets(data_dir=tmp_path) == []
    seed = tmp_path / "data" / "helpdesk.seed.json"
    seed.parent.mkdir()
    seed.write_text(helpdesk.SEED.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(helpdesk, "SEED", seed)
    assert [t["id"] for t in helpdesk.list_tickets(data_dir=seed.parent)] == ["T-EX0001", "T-EX0002"]
    assert (seed.parent / "helpdesk.json").exists()  # written once, so the times stay put
    helpdesk.claim("T-EX0001", "Riley", data_dir=seed.parent)
    assert helpdesk.get("T-EX0001", data_dir=seed.parent)["status"] == "claimed"


def test_the_example_tickets_dont_count_as_your_hand_off():
    desk = (server.ROOT / "web" / "desk.html").read_text(encoding="utf-8")
    assert "tickets.find((x) => !x.example)" in desk and ">Example</span>" in desk


def test_a_credit_over_the_limit_waits_and_the_chat_hears_the_answer(api, monkeypatch):
    # Riley asks for $40 on the pan: over the $15 limit, so it waits on the Help desk. The widget's poll
    # sees it waiting, then sees the person's answer, and the model's history has it for the next turn.
    def chat(messages, tools=None, model=""):
        base = {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
        if not any(m.get("role") == "tool" for m in messages):
            args = json.dumps({"order_id": "CP-1006", "amount": 40, "reason": "a scratch on the handle"})
            return {**base, "tool_calls": [{"id": "c1", "name": "request_credit", "arguments": args}]}
        return {**base, "content": "It's waiting for a person on Support."}
    monkeypatch.setattr(llm, "chat", chat)
    first = say(api, "Can I get $40 off my pan? The handle is scratched.", customer="cust_you")
    cid = first["conversation_id"]
    assert first["mode"] == "bot" and "request_credit" in first["tools_called"]
    poll = lambda: api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_you"}).json()
    waiting = poll()
    assert waiting["credits_waiting"] and [c["status"] for c in waiting["credits"]] == ["waiting"]
    credit = waiting["credits"][0]
    assert (credit["order_id"], credit["amount"]) == ("CP-1006", 40)
    assert credit["id"] in [c["id"] for c in api.get("/api/credits").json()["credits"]]  # on the Help desk's list
    assert api.post(f"/api/credits/{credit['id']}/approve", json={"agent": "Alex"}).status_code == 200
    assert api.post(f"/api/credits/{credit['id']}/decline", json={"agent": "Alex"}).status_code == 409  # decided once
    done = poll()
    assert not done["credits_waiting"] and (done["credits"][0]["status"], done["credits"][0]["by"]) == ("approved", "Alex")
    assert api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_maya"}).status_code == 404  # only Riley sees it
    from agent import conversations
    assert "Alex from Support approved the $40.00 store credit on CP-1006" in conversations.get(cid)["history"][-1]["content"]


def test_a_credit_decided_by_an_unnamed_desk_reads_a_person_from_support(api, monkeypatch):
    # The desk's default name is "Support": the note must read "a person from Support", never "Support from Support".
    def chat(messages, tools=None, model=""):
        base = {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
        if not any(m.get("role") == "tool" for m in messages):
            args = json.dumps({"order_id": "CP-1006", "amount": 40, "reason": "a scratch on the handle"})
            return {**base, "tool_calls": [{"id": "c1", "name": "request_credit", "arguments": args}]}
        return {**base, "content": "It's waiting for a person on Support."}
    monkeypatch.setattr(llm, "chat", chat)
    cid = say(api, "Can I get $40 off my pan?", customer="cust_you")["conversation_id"]
    credit = api.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_you"}).json()["credits"][0]
    assert api.post(f"/api/credits/{credit['id']}/decline", json={"agent": "Support"}).status_code == 200
    from agent import conversations
    note = conversations.get(cid)["history"][-1]["content"]
    assert "A person from Support declined the $40.00 store credit" in note and "Support from Support" not in note
    widget = (server.ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'c.by && c.by !== "Support" ? c.by : "A person"' in widget  # the chat note says it the same way
