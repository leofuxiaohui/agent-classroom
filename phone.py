"""The phone line: call a number and talk to Penny. Twilio does the hearing and the speaking.

    caller ──▶ Twilio ──POST /phone/call──▶ this file ──▶ run_turn (the same Penny as the chat)
           ◀── Twilio reads <Say> aloud ◀── TwiML (XML) ◀──┘

Twilio turns the caller's words into text (<Gather input="speech">) and posts it here. We run one turn
and answer with TwiML: <Say> the answer, then <Gather> again for the next thing they say.

One call, step by step:
  /phone/call   the call comes in: "press 1 for Riley (you), 2 for Maya..." (a demo: anyone may call as anyone)
  /phone/who    the caller pressed a key: greet them and listen
  /phone/turn   Twilio heard something: run Penny, say the answer, listen again
  /phone/wait   Penny is still working: Twilio comes back here until the answer is ready

Off until you set TWILIO_AUTH_TOKEN and PUBLIC_URL in .env. Every request must carry Twilio's
signature (agent/guardrails.py), so nobody else can make model calls on your key. Setup: VOICE.md.
"""
import os
import threading
import uuid
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError as Wait
from urllib.parse import parse_qsl
from xml.sax.saxutils import escape, quoteattr

from fastapi import APIRouter, HTTPException, Request, Response

from agent import business, conversations, guardrails, tools, voice
from agent.loop import run_turn

router = APIRouter()
SPEAKER = os.environ.get("TWILIO_VOICE", "Polly.Joanna")  # any voice Twilio's <Say> supports
WAIT_S = 9         # Twilio gives up on a webhook after 15 s, so answer within this, or say "one moment"
BYE = ("goodbye", "bye", "that's all", "that is all", "hang up", "nothing else", "no thanks", "no thank you")

CALLS: dict[str, dict] = {}   # CallSid → who is calling, their conversation, turns so far, the answer in progress
_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=4)
SWITCHES = None               # set by server.py: the same switches as the chat


def _settings() -> tuple[str, str]:
    return os.environ.get("TWILIO_AUTH_TOKEN", ""), os.environ.get("PUBLIC_URL", "").rstrip("/")


async def _form(request: Request) -> dict:
    """Read Twilio's form post and check its signature. No setup or a bad signature: 404, as if the line didn't exist."""
    token, public = _settings()
    if not (token and public):
        raise HTTPException(404, "The phone line is off. Set TWILIO_AUTH_TOKEN and PUBLIC_URL in .env (see VOICE.md).")
    params = dict(parse_qsl((await request.body()).decode("utf-8"), keep_blank_values=True))
    url = public + request.url.path + (f"?{request.url.query}" if request.url.query else "")  # the URL Twilio called
    if not guardrails.twilio_signature_ok(token, url, params, request.headers.get("X-Twilio-Signature", "")):
        raise HTTPException(404, "Not found")
    return params


def _twiml(*parts: str) -> Response:
    return Response('<?xml version="1.0" encoding="UTF-8"?><Response>' + "".join(parts) + "</Response>",
                    media_type="application/xml")


def say(text: str) -> str:
    return f"<Say voice={quoteattr(SPEAKER)}>{escape(text)}</Say>"


def listen(prompt: str = "") -> str:
    """Say the prompt, then listen. A caller can talk over the prompt (barge-in) and Twilio stops speaking.
    Silence still posts to /phone/turn (actionOnEmptyResult), which asks once more, then hangs up."""
    inner = say(prompt) if prompt else ""
    return (f'<Gather input="speech" action="/phone/turn" method="POST" speechTimeout="auto" language="en-US" '
            f'actionOnEmptyResult="true">{inner}</Gather>')


def _people() -> list[dict]:
    return tools.customers()[:9]  # one keypad digit each


@router.post("/phone/call")
async def call(request: Request):
    await _form(request)
    store, bot = business.get("name"), business.get("assistant_name") or "the assistant"
    menu = ", ".join(f"press {i} for {c['name'].split()[0]}" for i, c in enumerate(_people(), 1))
    return _twiml(f'<Gather input="dtmf" numDigits="1" action="/phone/who" method="POST" timeout="8">',
                  say(f"Hi, you've reached {store}. You'll talk to {bot}, an AI assistant. This is a demo line, so "
                      f"choose who you are: {menu}."), "</Gather>",
                  say("Sorry, I didn't catch a key. Please call again."), "<Hangup/>")


@router.post("/phone/who")
async def who(request: Request):
    form = await _form(request)
    digit = form.get("Digits", "")
    people = _people()
    if not (digit.isdigit() and 1 <= int(digit) <= len(people)):
        return _twiml(say("Sorry, that isn't one of the choices."), '<Redirect method="POST">/phone/call</Redirect>')
    person = people[int(digit) - 1]
    cid = "call_" + uuid.uuid4().hex[:8]
    conversations.start(cid, person["id"])
    with _lock:
        while len(CALLS) >= 200:  # forget the oldest calls; their conversations stay on the Traces page
            CALLS.pop(next(iter(CALLS)))
        CALLS[form["CallSid"]] = {"customer_id": person["id"], "conversation_id": cid, "turns": 0, "silent": 0,
                                  "pending": None}
    bot = business.get("assistant_name") or "the assistant"
    return _twiml(listen(f"Hi {person['name'].split()[0]}, this is {bot}. How can I help?"))


@router.post("/phone/turn")
async def turn(request: Request):
    form = await _form(request)
    state = CALLS.get(form.get("CallSid", ""))
    if state is None:  # the server restarted mid-call, or someone skipped the menu
        return _twiml('<Redirect method="POST">/phone/call</Redirect>')
    heard = form.get("SpeechResult", "").strip()
    if not heard:
        state["silent"] += 1
        if state["silent"] >= 2:
            return _twiml(say("I haven't heard anything, so I'll hang up now. Call back any time."), "<Hangup/>")
        return _twiml(listen("Sorry, I didn't catch that. What can I help with?"))
    state["silent"] = 0
    if any(heard.lower().rstrip(".!").endswith(b) for b in BYE):
        return _twiml(say("Thanks for calling. Goodbye."), "<Hangup/>")
    if not guardrails.phone_turns_left(state["turns"]):
        return _twiml(say("We've been talking a while, so I'll end the call here. Call back any time, "
                          "or chat with us on the website."), "<Hangup/>")
    state["turns"] += 1
    state["pending"] = _pool.submit(_run, state, heard)
    return _answer(state)


@router.post("/phone/wait")
async def wait(request: Request):
    form = await _form(request)
    state = CALLS.get(form.get("CallSid", ""))
    if state is None or state["pending"] is None:
        return _twiml(listen())
    return _answer(state)


def _run(state: dict, heard: str) -> dict:
    convo = conversations.get(state["conversation_id"])
    result = run_turn(state["conversation_id"], state["customer_id"], convo["history"], heard, SWITCHES,
                      channel="phone")
    conversations.save()
    return result


def _answer(state: dict) -> Response:
    """Wait a few seconds for Penny. Ready: say it. Not yet: say "one moment" and have Twilio come back."""
    job: Future = state["pending"]
    try:
        result = job.result(timeout=WAIT_S)
    except Wait:
        return _twiml(say("One moment."), '<Redirect method="POST">/phone/wait</Redirect>')
    except Exception:  # run_turn already answers model errors; this is a bug in our code
        state["pending"] = None
        return _twiml(say("Sorry, something went wrong on our side. Please call again later."), "<Hangup/>")
    state["pending"] = None
    spoken = voice.speakable(result["answer"])
    if result["handed_off"]:  # a person takes it from here: say the answer, then end the call
        return _twiml(say(spoken), say("Thanks for calling. Goodbye."), "<Hangup/>")
    return _twiml(listen(spoken))  # if they say nothing, /phone/turn asks again, then hangs up
