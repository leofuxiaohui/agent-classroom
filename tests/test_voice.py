"""Voice: the mic in the chat and the phone line, with a fake model and a fake Twilio. No microphone, no calls."""
import base64
import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

import phone
import server
from agent import guardrails, llm, trace, voice

TOKEN = "test-auth-token"
PUBLIC = "https://penny.example"


# ---- speakable: what gets read aloud --------------------------------------------

def test_speakable_drops_what_you_can_only_see():
    text = ("Go to **Account → Orders → Start a return**.\n\n1. Pick the item\n2. Say why\n"
            "- More in [Returns](/help/returns) or https://copperpot.example/help 😊")
    said = voice.speakable(text)
    assert "*" not in said and "[" not in said and "http" not in said and "😊" not in said
    assert "Account, then Orders, then Start a return" in said
    assert "Step 1: Pick the item" in said and "Returns" in said


def test_speakable_spells_out_order_and_ticket_numbers():
    said = voice.speakable("Order CP-1001 is on ticket T-4F2A9C.")
    assert "C P 1 0 0 1" in said and "T 4 F 2 A 9 C" in said


def test_typed_chat_gets_no_voice_note():
    assert voice.prompt_note("text") == ""
    assert "phone" in voice.prompt_note("phone") and "out loud" in voice.prompt_note("voice")


# ---- the web mic: /api/chat with channel "voice" -----------------------------------

@pytest.fixture
def model(monkeypatch):
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(messages)
        return {"model": "fake", "content": "Your order **CP-1001** was delivered.", "tool_calls": [],
                "finish_reason": "stop", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


@pytest.fixture
def api(monkeypatch):
    switches = server.Switches()
    monkeypatch.setattr(server, "SWITCHES", switches)
    monkeypatch.setattr(phone, "SWITCHES", switches)
    return TestClient(server.app)


def test_a_voice_turn_adds_the_note_and_returns_speech(api, model):
    r = api.post("/api/chat", json={"message": "where is my kettle", "customer_id": "cust_maya", "channel": "voice"}).json()
    assert r["speech"] == "Your order C P 1 0 0 1 was delivered."
    assert "## This is a voice conversation" in model[0][0]["content"]
    assert trace.get(r["trace_id"])["channel"] == "voice"
    listed = {t["trace_id"]: t for t in api.get("/api/traces").json()}
    assert listed[r["trace_id"]]["channel"] == "voice", "the Traces list marks a voice turn 🎙, so the list carries its channel"


def test_a_typed_turn_is_unchanged(api, model):
    r = api.post("/api/chat", json={"message": "where is my kettle", "customer_id": "cust_maya"}).json()
    assert r["speech"] is None and "voice conversation" not in model[0][0]["content"]
    assert trace.get(r["trace_id"])["channel"] == "text"


def test_unknown_channels_are_refused(api, model):
    r = api.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya", "channel": "phone"})
    assert r.status_code == 422  # only Twilio's signed webhooks make phone turns


# ---- the phone line: Twilio webhooks ---------------------------------------------

def sign(path, params, token=TOKEN):
    payload = PUBLIC + path + "".join(k + params[k] for k in sorted(params))
    return base64.b64encode(hmac.new(token.encode(), payload.encode(), hashlib.sha1).digest()).decode()


def twilio(api, path, token=TOKEN, **params):
    params = {"CallSid": "CA123", **params}
    return api.post(path, content=urlencode(params), headers={
        "Content-Type": "application/x-www-form-urlencoded", "X-Twilio-Signature": sign(path, params, token)})


@pytest.fixture
def line(monkeypatch, api):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", TOKEN)
    monkeypatch.setenv("PUBLIC_URL", PUBLIC)
    monkeypatch.setattr(phone, "CALLS", {})
    return api


def test_signature_matches_twilios_published_example():
    # The worked example in Twilio's "Webhooks security" docs.
    url = "https://example.com/myapp.php?foo=1&bar=2"
    params = {"CallSid": "CA1234567890ABCDE", "Caller": "+14158675310", "Digits": "1234", "From": "+14158675310",
              "To": "+18005551212"}
    assert guardrails.twilio_signature_ok("12345", url, params, "L/OH5YylLD5NRKLltdqwSvS0BnU=")
    assert not guardrails.twilio_signature_ok("12345", url, {**params, "Digits": "9"}, "L/OH5YylLD5NRKLltdqwSvS0BnU=")
    assert not guardrails.twilio_signature_ok("", url, params, "")


def test_the_line_is_off_until_twilio_is_set_up(api, monkeypatch):
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    assert twilio(api, "/phone/call").status_code == 404


def test_an_unsigned_or_badly_signed_call_is_refused(line, model):
    assert line.post("/phone/call", content="CallSid=CA1", headers={"Content-Type": "application/x-www-form-urlencoded"}).status_code == 404
    assert twilio(line, "/phone/call", token="someone-elses-token").status_code == 404
    assert twilio(line, "/phone/turn", token="wrong", SpeechResult="where is my kettle").status_code == 404
    assert model == []  # no model call on your key


def test_a_call_from_menu_to_answer(line, model):
    menu = twilio(line, "/phone/call").text
    assert 'input="dtmf"' in menu and "press 1 for Riley" in menu and "press 2 for Maya" in menu
    hello = twilio(line, "/phone/who", Digits="2").text
    assert "Hi Maya" in hello and 'input="speech"' in hello
    answer = twilio(line, "/phone/turn", SpeechResult="Where is my kettle?").text
    assert "C P 1 0 0 1" in answer and "**" not in answer and 'input="speech"' in answer  # said, then listening again
    assert "on the phone" in model[0][0]["content"]
    t = trace.recent(1)[0]
    assert t["channel"] == "phone" and t["customer_id"] == "cust_maya" and t["input"] == "Where is my kettle?"


def test_silence_asks_once_then_hangs_up(line, model):
    twilio(line, "/phone/who", Digits="2")
    assert "didn't catch that" in twilio(line, "/phone/turn", SpeechResult="").text
    assert "<Hangup/>" in twilio(line, "/phone/turn", SpeechResult="").text
    assert model == []


def test_goodbye_ends_the_call_without_a_model_call(line, model):
    twilio(line, "/phone/who", Digits="1")
    assert "<Hangup/>" in twilio(line, "/phone/turn", SpeechResult="No thanks, bye.").text
    assert model == []


def test_a_call_has_a_turn_limit(line, model, monkeypatch):
    monkeypatch.setattr(guardrails, "PHONE_MAX_TURNS", 2)
    twilio(line, "/phone/who", Digits="1")
    for _ in range(2):
        assert "<Hangup/>" not in twilio(line, "/phone/turn", SpeechResult="Where is my kettle?").text
    assert "<Hangup/>" in twilio(line, "/phone/turn", SpeechResult="And my napkins?").text
    assert len(model) == 2


def test_a_slow_answer_says_one_moment_and_comes_back(line, monkeypatch):
    import threading
    gate = threading.Event()
    def slow(messages, tools=None, model=""):
        gate.wait(5)
        return {"model": "fake", "content": "Here it is.", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", slow)
    monkeypatch.setattr(phone, "WAIT_S", 0.05)
    twilio(line, "/phone/who", Digits="1")
    first = twilio(line, "/phone/turn", SpeechResult="Where is my kettle?").text
    assert "One moment." in first and "/phone/wait" in first
    gate.set()
    monkeypatch.setattr(phone, "WAIT_S", 5)
    assert "Here it is." in twilio(line, "/phone/wait").text


def test_a_phone_hand_off_says_email_and_ends_the_call(line, monkeypatch):
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(messages)
        base = {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
        if len(calls) == 1:
            args = json.dumps({"summary": "Kettle leaks", "order_id": "CP-1001"})
            return {**base, "tool_calls": [{"id": "c1", "name": "handoff_to_human", "arguments": args}]}
        return {**base, "content": "A specialist will email you."}
    monkeypatch.setattr(llm, "chat", chat)
    twilio(line, "/phone/who", Digits="1")
    said = twilio(line, "/phone/turn", SpeechResult="My kettle leaks, I want a person").text
    assert "<Hangup/>" in said and "email you" in said
    tool_result = next(m for m in calls[1] if m["role"] == "tool")
    assert "by email" in tool_result["content"]  # the hand-off tells Penny a caller can't see the chat
