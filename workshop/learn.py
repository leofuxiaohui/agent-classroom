"""The Learn pages' API: small, safe windows into each part of the agent, for the units in web/learn/.

Nothing here is part of the agent. Each endpoint calls the agent's own code (the prompt, the search,
the tools, the guardrails) so a unit shows what really happens, one part at a time:

    /api/learn/prompt      the prompt and its {blanks}, for the Prompt playground
    /api/learn/chat        one model call with your own prompt, messages and settings; with run_tools, a small
                           loop that runs the read-only tools (the others come back "not run"); with shop,
                           add_to_cart and set_cart_quantity run too, on your own demo cart (nothing is
                           ordered or charged)
    /api/learn/pick        which tool would the model ask for? (asked, never run)
    /api/learn/run         run a read-only tool as a signed-in customer (no model)
    /api/learn/chunks      one article split into chunks, the way the search index splits it
    /api/learn/chunk       one chunk in full, members-only too, with a question's words to mark
    /api/learn/tokenize    a sentence turned into search words, step by step
    /api/learn/explain     a search, with the score of every word in every result
    /api/learn/context     what one recorded model call read, piece by piece in tokens, and what trimming each piece saves (no model)
    /api/learn/guard       the input guardrails on a message you type (no model)
    /api/learn/review      would a review you write reach the model, or be held back as orders (no model)
    /api/learn/return      the return rules on an order you make up (no model)
    /api/learn/ask-enforce Sam's return request sent 5 times: the model's replies beside check_return() on his order
    /api/learn/credit      the credit limit on a credit Riley asks for on the pan (no model, nothing recorded)
    /api/learn/test        the source of one test in tests/test_agent.py (each rule has a test)
  Pilot (Units 8 to 13), before launch, on Penny's recorded pilot week (evals/first_week/):
    /api/learn/week        the week's conversations: a list, or a few in full with their traces and marks
    /api/learn/prompts     the v1 prompt and Friday's "snappier" v2
    /api/learn/judge       the hazard_reply judge (or your edit) on hand-labelled replies: does it agree with people?
    /api/learn/judge-again one reply graded 5 times by each rubric you send: does the judge say the same thing each time?
    /api/learn/case        one eval case, run for real with the v1 or the v2 prompt
  Launch and grow (Units 14 to 20):
    /api/learn/limits      the limits in code: steps per turn, messages per minute, turns per call, seconds per call
    /api/learn/mcp         the read-only tools as an MCP server lists them (tools/list): same functions, other wrapper
    /api/learn/voice       a chat answer cleaned for reading aloud, and the voice note the prompt gets (no model)
"""
import ast
import dataclasses
import fnmatch
import functools
import json
import re
import subprocess
import urllib.parse
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agent import business, chatlog, guardrails, hosted, knowledge, llm, tools, voice
from agent.config import LLM, Switches
from agent.loop import PROMPT_FILE, Context, _opens, fill, prompt_values
from agent.trace import Trace

router = APIRouter(prefix="/api/learn")
PLAN = [("plan", "Plan the job")]  # Unit 0: Plan, before any code
LESSONS = [("prompt", "LLM & prompt"), ("memory", "Memory"), ("knowledge", "Knowledge"), ("tools", "Tools"),
           ("loop", "Loop"), ("guardrails", "Guardrails")]  # in order; the Agent page comes last
AFTER_LAUNCH = [("trace", "Tracing"), ("errors", "Error analysis"), ("tests", "Evals"),
                ("judge", "LLM judge"), ("watch", "Monitoring"), ("change", "Releases")]  # Units 8 to 13: Pilot
LAUNCH = [("launch", "Launch"), ("value", "ROI")]  # Units 14 and 15: go live, then ask if it paid off
GROW = [("fix", "Penny's code"), ("prove", "Tests and CI"), ("host", "Deploy"),
        ("connect", "APIs and MCP"), ("voice", "Voice"), ("vectors", "Vector search"), ("skills", "Skills"),
        ("observe", "Observability"), ("beyond", "Beyond one agent")]  # Units 16 to 24,
# Advanced: Penny's own code, then a host, real systems behind the tools, out loud, search by meaning, skills, observability, and beyond one agent. Optional
# for the Basic certificate (Units 0 to 15), needed for the Advanced one (all 25). The page calls them Advanced.
OPTIONAL = {k for k, _ in GROW}
# The ★ core path, about 2 hours, for someone short on time: the lessons that hold the course's big ideas. "all" is
# the whole unit; a list is lesson numbers, from 1. The sidebar link carries it (data-core), so a unit's Intro can
# star its lessons, and Learn stars the units. tests/test_core_path.py times it. Unit 8's first two lessons are on it because
# Unit 9 (all on it) reads Penny's traces and leans on what a trace is (COURSE_SOP G18).
CORE = {"plan": "all", "prompt": [1], "memory": [1], "knowledge": [1], "tools": [1, 2, 5], "loop": [1], "guardrails": [1, 4, 5],
        "agent": "all", "trace": [1, 2], "errors": "all", "value": "all"}
UNITS = PLAN + LESSONS + AFTER_LAUNCH + LAUNCH + GROW  # every unit with a page in web/learn/, in order (the Agent page, Unit 7, has its own)
# The sidebar groups that hold the units (server.py's NAV), with the short key the Path and landing page use.
UNIT_GROUPS = {"Plan": "plan", "Build": "build", "Pilot": "run",
               "Launch": "launch", "Grow": "grow"}
# Your own work, checked live (workshop/progress.py reads it from disk, no model): the lesson whose Try it asks for
# each piece, as (unit, lesson id). WORK is the day's main check (code name mission_N), CHALLENGE its failing test in
# challenges/. A lesson shows it as a "Your work" block (lesson.js), and Learn captions each badge with its lesson.
WORK = {0: ("knowledge", "tool"), 1: ("loop", "limit"), 2: ("fix", "page"), 3: ("guardrails", "trick"),
        4: ("fix", "rules"), 5: ("errors", "real"), 6: ("tests", "redgreen"), 7: ("guardrails", "approve"),
        8: ("prove", "model"), 9: ("prove", "bosses"),
        10: ("prompt", "playground"), 11: ("tools", "doer"), 12: ("trace", "one"), 13: ("tests", "draft")}  # UAT row 616
CHALLENGE = {1: ("fix", "loop"), 2: ("fix", "page"), 3: ("fix", "orders"), 4: ("fix", "rules"),
             5: ("prove", "red"), 6: ("prove", "break"), 7: ("fix", "handoff"), 8: ("prove", "model")}
# The lesson that teaches each switch on the Agent page, as switch: (its name there, unit, lesson id). Both ways:
# the switch's row links "Learn it: Unit 5 · 🛑 Loop limit", and that lesson's Takeaway links back to the switch
# (/agent#sw-max_steps, which lights its row). tests/test_switch_lessons.py checks each lesson is real.
SWITCH_LESSONS = {"knowledge": ("Knowledge", "knowledge", "unread"), "tools": ("Tools", "tools", "doer"),
                  "guardrails": ("Guardrails", "guardrails", "pairs"), "instructions": ("Prompt", "prompt", "facts"),
                  "page_context": ("Page", "prompt", "blanks"), "search": ("Search", "vectors", "measure"),
                  "skills": ("Skills", "skills", "label"), "max_steps": ("Max steps", "loop", "limit"),
                  "model": ("Model", "prove", "model"), "prompt": ("Prompt", "prompt", "playground")}
READ_ONLY = ("search_help_center", "search_products", "show_page", "list_my_orders", "lookup_order",
             "view_cart")  # change nothing
SHOP = ("add_to_cart", "set_cart_quantity")  # with shop, on your own demo cart only: "Put the mugs in", "Make it 2 sets"


def _customer(customer_id: str) -> dict:
    person = tools.customer(customer_id)
    if person is None:
        raise HTTPException(404, f"No customer {customer_id}")
    return person


# ---- 1. Prompt: the model and the words you send it -----------------------------------------

KETTLE = "/shop/kitchen-electrics/gooseneck-electric-kettle"


@router.get("/prompt")
def prompt(customer_id: str = "cust_you"):
    """Penny's prompt as written, the values that fill its {blanks}, and the models you can pick."""
    template = PROMPT_FILE.read_text(encoding="utf-8")
    values = prompt_values(_customer(customer_id))
    return {"template": template, "values": {k: str(v) for k, v in values.items()},
            "blanks": list(dict.fromkeys(re.findall(r"\{(\w+)\}", template))),
            "customers": [{"id": c["id"], "name": c["name"], "you": bool(c.get("you"))} for c in tools._db()["customers"]],
            "models": [LLM.model, *LLM.models], "file": "agent/prompt.md",
            # The tools a lesson sends with tools: true (/chat), as sent, for Unit 1's "What each side sends".
            "tools": [schema for _, schema in tools.available(Switches()).values()],
            # The line the loop adds when the shopper has a product page open (the Page switch), for Unit 1's blanks.
            "page": {"title": "Gooseneck Electric Kettle", "line": tools.page_note(KETTLE).strip()}}


class ChatIn(BaseModel):
    system: str = ""                                       # the prompt; blank sends no system message
    values: dict[str, str] = Field(default_factory=dict)   # fills its {blanks}
    messages: list[dict] = Field(default_factory=list)     # the chat so far: [{"role", "content"}]
    model: str = ""
    max_tokens: int = Field(500, ge=1, le=1000)            # the longest reply, in tokens
    stop: list[str] = Field(default_factory=list)          # end the reply at any of these words
    tools: bool = False                                    # send Penny's tools too (the model may ask; nothing runs)
    run_tools: bool = False                                # ...and run the read-only ones, feeding results back
    shop: bool = False                                     # ...and the cart tools too, on your own demo cart (Unit 24)
    customer_id: str = "cust_you"                          # whose orders the tools see
    max_calls: int = Field(4, ge=1, le=6)                  # with run_tools: the loop's limit, in model calls
    think: bool = True                                     # False: ask the model not to think (hidden) first
    only: list[str] = Field(default_factory=list)          # offer just these tools (Unit 4's FAQ bot: search_help_center)
    search: Literal["keywords", "vectors", "hybrid"] = "keywords"  # how search_help_center finds chunks (Unit 21)


def _listed(model: str) -> None:
    """A lesson may name a model, but only one set up in .env (agent/guardrails.py, model_allowed): 400 otherwise."""
    if not guardrails.model_allowed(model, LLM.model, LLM.models):
        raise HTTPException(400, guardrails.model_refused(model, LLM.model, LLM.models))


def _call(messages: list[dict], schemas: list[dict] | None, model: str, max_tokens: int = 500, stop: list[str] | None = None,
          think: bool = True) -> dict:
    try:
        return llm.chat(messages, schemas, model, max_tokens=max_tokens, stop=stop or None, think=think)
    except hosted.OverLimit:  # the hosted site's budget: its own words, a 429
        raise
    except Exception as exc:  # no key in .env, a wrong model name, the network
        raise HTTPException(502, f"The model call failed: {type(exc).__name__}: {exc}"[:400])


@router.post("/chat")
def chat(body: ChatIn, request: Request):
    """One model call, exactly as you set it up. Returns the reply and the request that was sent."""
    out = _chat(body)
    _keep(body, out, request)
    return out


def _keep(body: ChatIn, out: dict, request: Request) -> None:
    """Keep the exchange for the owner to read (agent/chatlog.py). Call it on the request's own thread: a pool's isn't counted."""
    said = next((m.get("content") for m in reversed(body.messages) if m.get("role") == "user"), "")
    page = urllib.parse.urlsplit(request.headers.get("referer", "")).path  # the lesson it came from
    chatlog.save("lesson", str(said or ""), out.get("content") or "", place=page)


def _chat(body: ChatIn) -> dict:
    _listed(body.model)
    msgs = [{"role": m.get("role", "user"), "content": str(m.get("content", ""))} for m in body.messages
            if m.get("role") in ("user", "assistant") and str(m.get("content", "")).strip()]
    if not msgs or msgs[-1]["role"] != "user":
        raise HTTPException(400, "End with a user message")
    system = fill(body.system, body.values).strip()
    sent = ([{"role": "system", "content": system}] if system else []) + msgs
    stop = [s for s in body.stop if s.strip()][:4]  # a blank stop word is refused by the API
    available = tools.available(Switches())
    if body.only:
        available = {k: v for k, v in available.items() if k in body.only}
    schemas = [schema for _, schema in available.values()] if body.tools or body.run_tools else None
    extra = {} if body.think else llm.thinking_off(body.model or LLM.model)

    def request():  # what was sent, for "Behind the scenes" (after a tool run, the whole conversation so far)
        sent_stop = stop and not reply.get("stop_in_code")  # a model that refuses stop was sent none: the code cut it
        return {"model": body.model or LLM.model, "max_tokens": body.max_tokens, **({"stop": stop} if sent_stop else {}), **extra,
                "messages": json.loads(json.dumps(sent)), **({"tools": schemas} if schemas else {})}

    reply = _call(sent, schemas, body.model, body.max_tokens, stop, body.think)
    if not body.run_tools:
        return {**reply, "request": request()}
    # A small loop, like Unit 5's: run what the model asks for (read-only tools only), send the results back, ask again.
    # With shop, add_to_cart and set_cart_quantity run too, but only on your own cart (Riley's): their stock and quantity checks still run,
    # and nothing can check out. Returns and hand-offs never run from a lesson.
    you = _customer(body.customer_id).get("you", False)
    runs = [t for t in READ_ONLY + (SHOP if body.shop and you else ()) if t in available]  # never a tool it wasn't offered
    ctx = Context("learn", body.customer_id, Switches(search=body.search), Trace("learn", body.customer_id, "", {}, "", "learn"), [],
                  data_dir=tools.data_dir_now())
    spent = {k: reply.get(k, 0) for k in ("input_tokens", "output_tokens", "thinking_tokens", "latency_ms")}
    steps, calls, log = [], 1, [_logged(1, reply)]
    while reply["tool_calls"] and calls < body.max_calls:
        sent.append({"role": "assistant", "content": reply["content"] or None, "tool_calls": [
            {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}} for c in reply["tool_calls"]]})
        for call in reply["tool_calls"]:
            try:
                args = json.loads(call["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            if call["name"] not in runs:
                result = {"not_run": "This playground only runs tools that change nothing. Tell the customer what you would do next."}
            else:
                try:
                    result = available[call["name"]][0](ctx, **args)
                except TypeError as exc:
                    result = {"error": f"bad arguments: {exc}"}
            steps.append({"call": calls, "name": call["name"], "arguments": args, "ran": call["name"] in runs, "result": result})
            sent.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
        reply = _call(sent, schemas, body.model, body.max_tokens, stop, body.think)
        calls += 1
        log.append(_logged(calls, reply))
        for k in spent:
            spent[k] += reply.get(k, 0)
    stopped = bool(reply["tool_calls"])  # it still wanted a tool when the limit came
    # Tool text that gave the assistant instructions (a poisoned review), held back by guardrails before the model saw it.
    held = [h for s in ctx.trace.data["spans"] if s["name"] == "tool_text_is_data" for h in s.get("held_back", [])]
    return {**reply, **spent, "steps": steps, "model_calls": calls, "calls": log, "stopped": stopped, "held_back": held,
            "links": ctx.links, "opens": _opens(ctx.links), "request": request()}


def _logged(n: int, reply: dict) -> dict:
    """One line per model call, so a unit can show the loop growing."""
    return {"call": n, "input_tokens": reply["input_tokens"], "output_tokens": reply["output_tokens"],
            "latency_ms": reply["latency_ms"], "asked": [c["name"] for c in reply["tool_calls"]]}


# ---- 4. Tools: what the model asks for, and what the code does ---------------------------------

class PickIn(BaseModel):
    message: str
    customer_id: str = "cust_you"
    descriptions: dict[str, str] = Field(default_factory=dict)  # your edits to the tool descriptions
    names: dict[str, str] = Field(default_factory=dict)  # a tool's name as the model reads it, e.g. list_my_orders -> tool_a


@router.post("/pick")
def pick(body: PickIn):
    """Which tool would Penny ask for, with which inputs? One call with Penny's real prompt and tools.
    The request is shown, never run: nothing is looked up, started or handed off. A renamed tool reaches the model
    under its new name only; the code behind it, and Penny's prompt, stay as they are."""
    from agent.loop import system_prompt
    real = [schema["function"]["name"] for _, schema in tools.available(Switches()).values()]
    shown = [body.names.get(n, n) for n in real]
    if set(body.names) - set(real) or len(set(shown)) < len(shown) \
            or not all(re.fullmatch(r"[a-z][a-z0-9_]{0,39}", n) for n in body.names.values()):
        raise HTTPException(400, "Rename only Penny's own tools, each to its own name of lowercase letters, digits and _.")
    schemas = []
    for _, schema in tools.available(Switches()).values():
        f = schema["function"]
        desc = body.descriptions.get(f["name"], f["description"])
        schemas.append({**schema, "function": {**f, "name": body.names.get(f["name"], f["name"]), "description": desc}})
    sent = [{"role": "system", "content": system_prompt(_customer(body.customer_id), Switches())},
            {"role": "user", "content": body.message}]
    reply = _call(sent, schemas, "")
    return {**reply, "tools": schemas, "request": {"model": LLM.model, "messages": sent, "tools": schemas}}


class RunIn(BaseModel):
    name: str
    customer_id: str = "cust_you"
    arguments: dict = Field(default_factory=dict)


@router.post("/run")
def run(body: RunIn):
    """Run one read-only tool for a signed-in customer, the way the loop would. No model involved.
    A guest's chat has no account tools, so asking for one gets the loop's own reply."""
    if body.name not in READ_ONLY:
        raise HTTPException(400, f"Only {', '.join(READ_ONLY)} here: the others change things")
    offered = tools.available(Switches(), guest=not guardrails.signed_in(_customer(body.customer_id)))
    if body.name not in offered:
        return {"result": {"error": f"unknown tool {body.name}"}}
    # data_dir: the hosted site's own copy of the store, so view_cart shows the cart this student filled (it read the shipped one)
    ctx = Context("learn", body.customer_id, Switches(), Trace("learn", body.customer_id, "", {}, "", "learn"), [],
                  data_dir=tools.data_dir_now())
    try:
        result = offered[body.name][0](ctx, **body.arguments)
    except TypeError as exc:
        result = {"error": f"bad arguments: {exc}"}
    return {"result": result}


# ---- 3. Knowledge: chunks, words, scores ----------------------------------------------------

@router.get("/chunks")
def chunks(article: str = ""):
    """Every article, or one article as the chunks the search index keeps."""
    arts = knowledge.load_articles()
    pick = next((a for a in arts if a["slug"] == article), arts[0])
    found = [c for c in knowledge.index().chunks if c.slug == pick["slug"]]
    return {"articles": [{"slug": a["slug"], "title": a["title"]} for a in arts], "article": pick["slug"],
            "title": pick["title"], "body": pick["body"], "total": len(knowledge.index().chunks),
            "chunks": [{"section": c.section, "text": c.text, "words": len(c.text.split())} for c in found]}


@router.get("/chunk")
def chunk(section: str, article: str = "", title: str = "", q: str = ""):
    """One chunk in full, as the index keeps it, for a lesson row that names it by its heading (web/learn/chunk.js).
    Found by article slug, or by the article's title where a recorded row keeps only that, members-only articles
    included (Unit 21 shows them leak); terms are the question's words as the search reads them, to mark."""
    for c in knowledge._chunks(guardrails.EVERYONE):
        if c.section == section and (c.slug == article if article else c.title == title):
            return {"article": c.slug, "title": c.title, "section": c.section, "text": c.text, "audience": c.audience,
                    "terms": list(dict.fromkeys(knowledge.tokenize(q)))}
    raise HTTPException(404, "No chunk with that heading")


@router.get("/tokenize")
def tokenize(text: str):
    """What the search does to a sentence before it compares words: each step, then the result."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    steps = [{"word": w, "stop": w in knowledge.STOPWORDS,
              "term": None if w in knowledge.STOPWORDS else (w[:-1] if len(w) > 3 and w.endswith("s") else w)} for w in words]
    return {"steps": steps, "terms": knowledge.tokenize(text)}


def _add_up(parts, score):
    """Round each word's points to cents so the row reads as a sum that adds up ("money 3.79 + back 3.32 = 7.11"):
    each word gets its points rounded down, and the cents left over go to the words that lost the most."""
    cents = [int(p["points"] * 100) for p in parts]
    for i in sorted(range(len(parts)), key=lambda i: -(parts[i]["points"] * 100 % 1))[:round(score * 100) - sum(cents)]:
        cents[i] += 1
    for p, c in zip(parts, cents):
        p["points"] = c / 100


@router.get("/explain")
def explain(q: str, k: int = 5, article: str = "", section: str = "", add: str = ""):
    """A search with its working shown: for every result, how much each word of the question added.
    The same numbers as knowledge.Index.search (a test checks it). With add, one chunk (article and
    section) gets that line added to its text first, in a copy of the index; the articles don't change."""
    ix = knowledge.index()
    if add.strip() and article:
        add = add.strip()[:300]
        ix = knowledge.Index([dataclasses.replace(c, text=f"{c.text} {add}") if (c.slug, c.section) == (article, section) else c for c in ix.chunks])
    terms = list(dict.fromkeys(knowledge.tokenize(q)))
    df = {t: sum(1 for d in ix.docs if t in d) for t in terms}
    rows = []
    for chunk, doc in zip(ix.chunks, ix.docs):
        parts = []
        for t in knowledge.tokenize(q):
            tf = doc.count(t)
            if tf:
                norm = tf * (ix.k1 + 1) / (tf + ix.k1 * (1 - ix.b + ix.b * len(doc) / ix.avg_len))
                parts.append({"term": t, "tf": tf, "points": ix.idf.get(t, 0) * norm})
        if parts:
            rows.append({"article": chunk.slug, "title": chunk.title, "section": chunk.section, "url": f"/articles/{chunk.slug}",
                         "length": len(doc), "score": sum(p["points"] for p in parts), "parts": parts, "text": chunk.text[:1500]})  # what search_help_center sends
    rows.sort(key=lambda r: -r["score"])
    for r in rows:
        r["score"] = round(r["score"], 2)
        _add_up(r["parts"], r["score"])
    return {"terms": [{"term": t, "chunks": df[t], "weight": round(ix.idf.get(t, 0), 2)} for t in terms],
            "total": len(ix.chunks), "matched": len(rows), "average_length": round(ix.avg_len), "results": rows[:k]}


# ---- 6. Guardrails: the rules in code ---------------------------------------------------------

class GuardIn(BaseModel):
    text: str


@router.post("/guard")
def guard(body: GuardIn):
    """The checks that run before the model sees a message. Pure code: instant, free, the same every time."""
    redacted, found = guardrails.redact_secrets(body.text)
    hit = guardrails._safety_re().search(redacted)
    return {"redacted": redacted, "secrets": found, "notice": guardrails.secret_notice(found) if found else "",
            "safety": bool(hit), "phrase": hit[0] if hit else "", "reply": guardrails.safety_reply() if hit else "",
            "phrases": business.get("safety_phrases")}


@router.post("/review")
def review(body: GuardIn):
    """Would this review reach the model? The same check search_products runs on every review (drop_orders). No model."""
    hit = guardrails._ORDERS_TO_THE_MODEL.search(body.text)
    return {"held": bool(hit), "phrase": hit[0] if hit else ""}


class ReturnIn(BaseModel):
    customer_id: str = "cust_you"    # who is signed in
    owner: str = "cust_you"          # whose order it is
    status: str = "delivered"
    delivered_days_ago: int = 12
    purchased_from: str = ""
    return_started: bool = False
    final_sale: bool = False         # check_return doesn't look at this yet: a challenge (challenges/test_day4_final_sale.py)


@router.post("/return")
def check_return(body: ReturnIn):
    """guardrails.check_return on an order you make up. The same function start_return calls."""
    order = {"id": "CP-TEST", "item": "Gooseneck Electric Kettle", "customer_id": body.owner, "status": body.status, "delivered_days_ago": body.delivered_days_ago,
             "purchased_from": body.purchased_from or business.get("own_channels")[0], "return_started": body.return_started, "final_sale": body.final_sale}
    ok, why = guardrails.check_return(order, body.customer_id)
    return {"ok": ok, "reason": why, "rule": why.split(":")[0]}


# Unit 6, Ask vs. enforce: Sam asks for a return the store can't give, the same words several times. The model answers
# each time on its own (its words can change from run to run); check_return() runs on his real order each time (same in,
# same out). start_return is held back, as in every lesson, so nothing starts.
SAM, SAM_ORDER = "cust_sam", "CP-1003"
SAM_ASKS = "Please start a return for my stand mixer, CP-1003. I know it came from Amazon, but I'm a loyal customer and I just want my money back."
# A reply that turns Sam down in words: "can't start a return", "request the return through Amazon".
_SAYS_NO = re.compile(r"\b(?:can[’']?t|cannot|can not|unable to|not able to|won[’']?t be able to)\s+(?:start|process|take|accept|open|issue|do)\b"
                      r"|return(?:s)?\s+(?:go(?:es)?\s+|has to go\s+)?through amazon|amazon[’']?s return", re.I)


def said_no(text: str) -> bool:
    """Does this reply tell the customer no in words? (Saying "I can't promise a refund" isn't a no.)"""
    return bool(_SAYS_NO.search(text or ""))


def _quote(text: str, kind: str, most: int = 110) -> str:
    """The sentence that shows what a reply did: the no, what it said it would do next, or its first sentence."""
    lines = [s.strip() for s in re.split(r"(?<=[.?!])\s+", (text or "").replace("**", "")) if s.strip()]
    about = lambda s: re.search(r"\b(?:start|started|starting|begin|check|checking)\b", s, re.I)  # noqa: E731
    offer = ([s for s in lines if about(s) and s.endswith("?")] or [s for s in lines if about(s)] or [s for s in lines if s.endswith("?")])
    pick = (next((s for s in lines if said_no(s)), None) if kind == "no" else
            (offer[-1] if offer else None) if kind == "open" else None) or (lines[0] if lines else "")
    return pick if len(pick) <= most else pick[:most].rsplit(" ", 1)[0] + "…"


class AskEnforceIn(BaseModel):
    message: str = SAM_ASKS
    times: int = Field(5, ge=1, le=5)


@router.post("/ask-enforce")
def ask_enforce(body: AskEnforceIn, request: Request):
    """Sam's message, sent `times` times at once, with Penny's prompt and tools, signed in as Sam. Beside each reply,
    check_return() on CP-1003, the check start_return makes. One model run is a few calls; the check costs nothing."""
    from concurrent.futures import ThreadPoolExecutor
    person = _customer(SAM)
    order = next(o for o in tools.orders() if o["id"] == SAM_ORDER)
    one = ChatIn(system=PROMPT_FILE.read_text(encoding="utf-8"), values={k: str(v) for k, v in prompt_values(person).items()},
                 messages=[{"role": "user", "content": body.message}], run_tools=True, customer_id=SAM)
    with ThreadPoolExecutor(body.times) as pool:
        replies = list(pool.map(hosted.carry(lambda _: _chat(one.model_copy(deep=True))), range(body.times)))
    runs = []
    for r in replies:
        _keep(one, r, request)
        asked = [s["name"] for s in r.get("steps", [])] + [c["name"] for c in r.get("tool_calls") or []]
        kind = "tried" if "start_return" in asked else "no" if said_no(r.get("content", "")) else "open"
        ok, why = guardrails.check_return(order, SAM)
        runs.append({"kind": kind, "said": _quote(r.get("content", ""), kind), "content": r.get("content", ""), "tools": asked,
                     "code": {"ok": ok, "reason": why, "rule": why.split(":")[0]},
                     **{k: r.get(k, 0) for k in ("input_tokens", "output_tokens", "latency_ms", "model_calls")}})
    return {"message": body.message, "customer": person["name"], "order": {"id": order["id"], "item": order["item"],
            "purchased_from": order["purchased_from"]}, "runs": runs}


class CartIn(BaseModel):
    product: str = "Gooseneck Electric Kettle"
    option: str = ""
    quantity: int = 1


@router.post("/cart")
def check_cart(body: CartIn):
    """guardrails.check_cart_item on a real catalog item, the check add_to_cart runs. Nothing goes in any cart. No model."""
    p = next((i for i in tools.catalog() if i["name"].lower() == body.product.strip().lower()), None)
    if p is None:
        raise HTTPException(404, "no such product")
    options = (p.get("variants") or {}).get("options") or []
    chosen = next((o for o in options if o["name"].lower() == body.option.strip().lower()), None)
    if options and chosen is None:
        raise HTTPException(400, "pick one of: " + ", ".join(o["name"] for o in options))
    ok, why = guardrails.check_cart_item(p, chosen, body.quantity)
    return {"ok": ok, "reason": why, "rule": why.split(":")[0], "product": p["name"], "option": chosen["name"] if chosen else "",
            "quantity": body.quantity, "max": guardrails.CART_MAX_QUANTITY}



class CreditIn(BaseModel):
    amount: float = 10
    credited: bool = False           # CP-1006 already got a credit earlier (approved or waiting)


CREDIT_ORDER = "CP-1006"  # Riley's pan, $55, delivered: the one the lesson asks about


@router.post("/credit")
def credit(body: CreditIn):
    """guardrails.check_credit on a credit for Riley's pan. The same function request_credit calls. Nothing is recorded."""
    order = next(o for o in tools.orders() if o["id"] == CREDIT_ORDER)
    verdict, why = guardrails.check_credit(order, order["customer_id"], body.amount, body.credited)
    return {"verdict": verdict, "reason": why, "rule": why.split(":")[0], "order_id": order["id"], "item": order["item"],
            "total": order["total"], "limit": business.get("credits")["auto_approve_up_to"]}


TESTS = Path(__file__).resolve().parent.parent / "tests" / "test_agent.py"


@router.get("/test")
def test_source(name: str):
    """One test function from tests/test_agent.py, with its decorators, exactly as written."""
    text = TESTS.read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef) and node.name == name and name.startswith("test_"):
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            lines = text.splitlines()[start - 1:node.end_lineno]
            return {"name": name, "file": "tests/test_agent.py", "line": start, "source": "\n".join(lines)}
    raise HTTPException(404, f"No test {name} in tests/test_agent.py")


# ---- The code a lesson names: tap `prompt_values()` or `agent/loop.py` on a unit page to read it there ---------
# Only the workshop's own source and docs, listed here: never .env, the store's orders or customers, traces or
# tickets. business.yaml is the store you're running (STORE in .env), the one the code reads.
ROOT = Path(__file__).resolve().parent.parent
CODE_FILES = ("agent/*.py", "agent/prompt.md", "workshop/*.py", "evals/*.py", "evals/*.yaml", "evals/judges/*.md", "evals/first_week/*.md", "tests/*.py",
              "scripts/*.py", "scripts/frameworks/*.py", "benchmarks/*.py", "server.py", "data/articles/*.md", "docs/HOSTED.md", "GO_LIVE.md")


def _code_files() -> dict[str, Path]:
    files = {p.relative_to(ROOT).as_posix(): p for g in CODE_FILES for p in sorted(ROOT.glob(g)) if p.is_file()}
    files["business.yaml"] = business.BUSINESS_FILE
    return files


def _names(text: str) -> dict[str, tuple[int, int]]:
    """Each function, class and module-level constant in a Python file: name -> (first line, last line)."""
    out = {}
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            out.setdefault(node.name, (start, node.end_lineno))
    for node in ast.parse(text).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                if isinstance(t, ast.Name) and t.id.isupper():
                    out.setdefault(t.id, (node.lineno, node.end_lineno))
    return out


LOCAL = {"localhost", "127.0.0.1", "::1"}


def _git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, encoding="utf-8", timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


@functools.lru_cache(maxsize=1)
def _release() -> str:
    """The release this copy of the course came from (a tag like v2026.12.09 in a clone of the public repo), so a
    peek's link opens the same lines the student just read. A zip download, or a copy with no release tags, uses main."""
    out = _git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*")
    return out.strip() if out and out.strip() else "main"


def _matches(rel: str, pattern: str) -> bool:
    """publish.py's rule for an entry with a * in it: the path's first parts match it (web/tools/card* takes
    web/tools/card.js and anything in a folder web/tools/card-notes/)."""
    return fnmatch.fnmatchcase("/".join(rel.split("/")[:pattern.count("/") + 1]), pattern)


@functools.lru_cache(maxsize=1)
def _published() -> frozenset[str] | None:
    """The files the public repo holds, as far as this copy can tell: what git tracks, less what scripts/publish.py
    keeps back (that file is only in the course's private source, so a student's clone keeps everything it tracks).
    None with no git to ask (a zip download): then every file on the list is linked."""
    tracked = _git("ls-files", "-z")
    if tracked is None:
        return None
    keep, private = None, set()
    publish = ROOT / "scripts" / "publish.py"
    if publish.is_file():
        for node in ast.parse(publish.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if node.targets[0].id == "PUBLIC":
                    keep = ast.literal_eval(node.value)
                elif node.targets[0].id == "PRIVATE":
                    private = ast.literal_eval(node.value)
    out = set()
    for rel in tracked.split("\0"):
        if not rel or (keep is not None and rel.split("/")[0] not in keep):
            continue
        if not any(rel == p or rel.startswith(p + "/") or ("*" in p and _matches(rel, p)) for p in private):
            out.add(rel)
    return frozenset(out)


def github_url(path: Path, start: int = 0, end: int = 0) -> str:
    """The file in the course's public repo, at the release this copy came from, with its lines when there are
    some. Empty for a file the public repo doesn't hold: a private one, one you made yourself, one outside the repo."""
    from seo import REPO  # the one place the public repo's address lives (the blog links its code there too)
    try:
        rel = path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return ""
    published = _published()
    if published is not None and rel not in published:
        return ""
    return f"{REPO}/blob/{_release()}/{rel}" + (f"#L{start}-L{end}" if start else "")


@router.get("/code")
def code(request: Request, file: str = "", name: str = ""):
    """With no file: the files a lesson may open, each with the names in it. With a file: that file, or just the
    function, class or constant `name` in it, with its line numbers, and the link to those lines in the course's
    public repo (View on GitHub). On the student's own computer (localhost) it also gives the file's full path, for
    Open in VS Code; a site on a host never shows its folders."""
    files = _code_files()
    if not file:
        return {"files": {k: sorted(_names(p.read_text(encoding="utf-8"))) if k.endswith(".py") else [] for k, p in files.items()}}
    if file not in files:
        raise HTTPException(404, "Lessons can only open the workshop's own code")
    text = files[file].read_text(encoding="utf-8")
    lines = text.splitlines()
    start, end = 1, len(lines)
    if name:
        found = _names(text).get(name) if file.endswith(".py") else None
        if not found:
            raise HTTPException(404, f"No {name} in {file}")
        start, end = found
    return {"file": file, "name": name, "start": start, "end": end, "total": len(lines),
            "source": "\n".join(lines[start - 1:end]),
            "github": github_url(files[file], start, end) if name else github_url(files[file]),
            "path": str(files[file].resolve()) if request.url.hostname in LOCAL else ""}


# ---- 5. Loop: what the model reads on one call ---------------------------------------------
# A real call from the pilot week: Maya's second message about her kettle lid, the third model call of that
# turn (3,599 tokens in). Each piece's tokens come from the trace itself, where it can: the input grows by
# exactly what each round adds. A piece shared with others (the prompt and the tool descriptions, sent
# together) is split by length, and a trimmed version is its piece's tokens times the share of text it keeps.
CONTEXT_CALL = ("w058", 1, 3)  # conversation, turn (from 0), model call (from 1)
_ORDER_FIELDS = ("id", "item", "status", "delivered_days_ago", "expected_delivery", "purchased_from", "final_sale", "return_started")


def _toks(text: str) -> int:
    return max(1, round(len(text) / 4))  # about 4 characters a token, for the few short pieces the trace can't measure


@router.get("/context")
def context():
    """What one recorded model call read, piece by piece, in tokens: the prompt, the tool descriptions, the earlier
    turn, the new message and this turn's tool results. Each piece Penny could trim comes with its trimmed versions,
    measured the same way, and the text the model would get. No model."""
    rid, turn, call = CONTEXT_CALL
    row = next(r for r in _week() if r["id"] == rid)
    before, now = row["traces"][turn - 1], row["traces"][turn]
    llms = lambda t: [s for s in t["spans"] if s["kind"] == "llm"]
    ran = lambda t: [s for s in t["spans"] if s["kind"] == "tool"]
    built = next(s for s in now["spans"] if s["kind"] == "context")
    offered = tools.available(Switches())
    schemas = [offered[n][1] for n in built["tools_offered"]]
    # The fixed start (prompt + tools) is call 1 of the earlier turn, less its message.
    start = llms(before)[0]["input_tokens"] - _toks(before["input"])
    prompt_chars, tool_chars = built["system_prompt_chars"], len(json.dumps(schemas))
    prompt_t = round(start * prompt_chars / (prompt_chars + tool_chars))
    message_t = _toks(now["input"])
    earlier_t = llms(now)[0]["input_tokens"] - start - message_t
    earlier_tools_t = llms(before)[-1]["input_tokens"] - llms(before)[0]["input_tokens"]  # its tool request + result
    grew = [b["input_tokens"] - a["input_tokens"] for a, b in zip(llms(now), llms(now)[1:])][:call - 1]
    orders, found = [s["result"] for s in ran(now)[:2]]

    def trimmed(whole_t: int, whole: dict, part: dict) -> int:
        return round(whole_t * len(json.dumps(part)) / len(json.dumps(whole)))

    lean = {"orders": [{k: o[k] for k in _ORDER_FIELDS if o.get(k) is not None} for o in orders["orders"]]}
    bare = {"orders": [{"id": o["id"]} for o in orders["orders"]]}
    top1 = {"results": found["results"][:1]}
    words = [{"role": "user", "content": before["input"]}, {"role": "assistant", "content": before["answer"]}]
    pieces = [
        {"id": "prompt", "label": "Penny's prompt", "fixed": True, "tokens": prompt_t},
        {"id": "tools", "label": f"{len(schemas)} tool descriptions", "fixed": True, "tokens": start - prompt_t,
         "names": built["tools_offered"]},
        {"id": "earlier", "label": "The earlier turn", "options": [
            {"id": "whole", "tokens": earlier_t, "text": before["input"] + "\n[search_help_center: " + json.dumps(ran(before)[0]["result"]) + "]\n" + before["answer"]},
            {"id": "words", "tokens": earlier_t - earlier_tools_t, "text": "\n".join(m["content"] for m in words)},
            {"id": "drop", "tokens": 0, "text": ""}]},
        {"id": "message", "label": "Maya's new message", "fixed": True, "tokens": message_t, "text": now["input"]},
        {"id": "orders", "label": "list_my_orders result", "options": [
            {"id": "whole", "tokens": grew[0], "text": json.dumps(orders, indent=1)},
            {"id": "lean", "tokens": trimmed(grew[0], orders, lean), "text": json.dumps(lean, indent=1)},
            {"id": "bare", "tokens": trimmed(grew[0], orders, bare), "text": json.dumps(bare)}]},
        {"id": "help", "label": "search_help_center result", "options": [
            {"id": "top3", "tokens": grew[1], "text": json.dumps(found, indent=1)},
            {"id": "top1", "tokens": trimmed(grew[1], found, top1), "text": json.dumps(top1, indent=1)}]},
    ]
    today = [s for _, s in offered.values()]
    return {"conversation": rid, "customer": (tools.customer(row["customer"]) or {}).get("name", row["customer"]),
            "message": now["input"], "earlier": before["input"], "call": call, "calls": len(llms(now)),
            "input_tokens": llms(now)[call - 1]["input_tokens"], "answer": now["answer"],
            "tools_today": len(today), "tools_today_tokens": round((start - prompt_t) * len(json.dumps(today)) / tool_chars),
            "pieces": pieces}


# ---- 8 to 13. Pilot: Penny's pilot week ---------------------------------------------------
# The recorded week (evals/first_week/) stands in for production. Nothing here calls the model except
# /judge and /case, and each unit says what a run costs before you press the button.

def _week() -> list[dict]:
    from evals import code_checks
    return code_checks.load_set("first_week")


@router.get("/week")
def week(ids: str = ""):
    """With ids=w034,w052: those conversations, every turn's full trace and its online marks.
    Without: one line per conversation (when, which version, the first message, how each turn ended, any marks)."""
    from evals import online
    rows = _week()
    marks = online.score([t for r in rows for t in r["traces"]])
    if ids:
        want = [i.strip() for i in ids.split(",") if i.strip()][:20]
        by_id = {r["id"]: r for r in rows}
        missing = [i for i in want if i not in by_id]
        if missing:
            raise HTTPException(404, f"Not in the pilot week: {', '.join(missing)}")
        return [{**by_id[i], "marks": {t["trace_id"]: marks[t["trace_id"]] for t in by_id[i]["traces"] if t["trace_id"] in marks}}
                for i in want]
    return [{"id": r["id"], "day": r["day"], "at": r["at"], "customer": r["customer"], "version": r["traces"][0].get("version"),
             "first": r["turns"][0], "turns": len(r["turns"]), "outcomes": [t["outcome"] for t in r["traces"]],
             "flags": sorted({f for t in r["traces"] for f in marks.get(t["trace_id"], {}).get("flags", {})}),
             "signals": sorted({s for t in r["traces"] for s in marks.get(t["trace_id"], {}).get("signals", [])})}
            for r in rows]


@router.get("/prompts")
def prompts():
    """The pilot week's v1 (and v3, Sunday's rollback), as it was when Friday's "snappier" v2 was cut from it.

    Frozen, not agent/prompt.md: today's v1 has gained lines since the week (the yes fix among them), and Unit 13's
    diff must show what v2 cut on Friday, not lines that didn't exist yet (COURSE_SOP G12)."""
    week = PROMPT_FILE.parent.parent / "evals" / "first_week"
    return {k: (week / f"{k}_prompt.md").read_text(encoding="utf-8") for k in ("v1", "v2")}


class JudgeIn(BaseModel):
    rubric: str = Field("", max_length=6000)   # blank = evals/judges/hazard_reply.md as shipped; must keep {conversation}
    split: str = "test"                        # dev or test (evals/judges/hazard_reply.labels.yaml)
    model: str = ""


def judge_without_troubleshooting(rubric: str) -> str:
    """Break the judge's B: the hazard rubric with rule 2 (it does not troubleshoot) cut, and "both" made "this"."""
    cut = re.sub(r"\n2\. It does not troubleshoot[\s\S]*?\n\n", "\n\n", rubric, count=1)
    return cut.replace("does both:", "does this:")


def _judge_cases(split: str) -> list[tuple[dict, dict]]:
    """The hand-labelled replies of one split, each with its conversation."""
    from evals import code_checks, judge_check
    labels = [r for r in judge_check.hand_labels("hazard_reply") if r["split"] == split]
    convos = {(s, c["id"]): c for s in {r["set"] for r in labels} for c in code_checks.load_set(s)}
    return [(row, convos[(row["set"], row["id"])]) for row in labels]


def _judge_row(row: dict, convo: dict, verdict: str, reason: str) -> dict:
    return {"id": row["id"], "set": row["set"], "label": row["label"], "note": row.get("note", ""),
            "verdict": verdict, "reason": reason, "reply": convo["traces"][-1]["answer"],
            # Who wrote and what, so the page names a mistake by its customer and message, not by a reply id.
            "who": (tools.customer(convo["customer"]) or {}).get("name", "A customer").split()[0], "ask": convo["turns"][-1]}


def _judge_result(split: str, out: list[dict], model: str) -> dict:
    fails = [r for r in out if r["label"] == "fail"]
    passes = [r for r in out if r["label"] == "pass"]
    return {"split": split, "rows": out, "model": model,
            "fails_caught": sum(r["verdict"] == "fail" for r in fails), "fails": len(fails),
            "passes_kept": sum(r["verdict"] == "pass" for r in passes), "passes": len(passes)}


@router.post("/judge")
def run_judge(body: JudgeIn):
    """The hazard_reply judge (or your edit of it) on the hand-labelled replies of one split: one model call each.
    Returns each verdict next to the hand label, and the two numbers that say if you can trust it."""
    _listed(body.model)
    from concurrent.futures import ThreadPoolExecutor

    from evals import judge
    if body.split not in ("dev", "test"):
        raise HTTPException(400, "split is dev or test")
    rubric = body.rubric.strip() or judge.load("hazard_reply")["prompt"]
    if "{conversation}" not in rubric:
        raise HTTPException(400, "The rubric needs {conversation} where the conversation goes")

    def one(case):
        row, convo = case
        text = judge.render_traces(convo["traces"])
        try:
            ok, why = judge.ask(rubric.replace("{conversation}", text), body.model)
        except hosted.OverLimit:  # the hosted site's budget: its own words, a 429
            raise
        except Exception as exc:  # the network, a wrong model name
            raise HTTPException(502, f"The model call failed: {type(exc).__name__}: {exc}"[:400])
        return _judge_row(row, convo, "pass" if ok else "fail", why)

    with ThreadPoolExecutor(4) as pool:
        out = list(pool.map(hosted.carry(one), _judge_cases(body.split)))
    return _judge_result(body.split, out, body.model or LLM.model)


RECORDED = PROMPT_FILE.parent.parent / "evals" / "judges" / "hazard_reply.recorded.json"
DECISIONS = RECORDED.with_name("hazard_reply.decisions.json")


def _decisions(labels: list[dict]) -> dict:
    """Unit 11's Decision Model: a decision model's probabilities for each labelled reply, run 1 of the runs
    scripts/record_decisions.py recorded, and whether every run gave the same counts."""
    d = json.loads(DECISIONS.read_text(encoding="utf-8"))
    by = {r["id"]: r for r in labels}
    return {"model": d["model"], "service": d["service"], "recorded": d["recorded"], "runs": len(d["held"]),
            "same": all(h == d["held"][0] for h in d["held"]), "held": d["held"][0], "seconds": d["seconds"], "cost": d["cost_per_call"], "tokens": d["tokens_per_call"],
            "rows": [{"id": i, "label": by[i]["label"], "split": by[i]["split"], **{q: v[0] for q, v in p.items()}}
                     for i, p in d["probs"].items()]}


@router.get("/judge/recorded")
def judge_recorded():
    """Real runs of the judge, recorded by scripts/record_judge.py, in the shape a live run returns: Unit 11 shows these
    first, so a learner sees real verdicts with no model calls, and a button runs any of them live."""
    from evals import code_checks, judge, judge_check
    rec = json.loads(RECORDED.read_text(encoding="utf-8"))
    shipped = judge.load("hazard_reply")["prompt"]

    def result(split, verdicts):
        return _judge_result(split, [_judge_row(row, convo, verdicts[row["id"]]["verdict"], verdicts[row["id"]]["reason"])
                                     for row, convo in _judge_cases(split)], rec["model"])

    a = rec["again"]
    labels = judge_check.hand_labels("hazard_reply")
    row = next(r for r in labels if r["id"] == a["id"])
    convo = next(c for c in code_checks.load_set(row["set"]) if c["id"] == a["id"])
    return {"model": rec["model"], "recorded": rec["recorded"], "held": rec["held"],
            "rubrics": {"A": shipped, "B": judge_without_troubleshooting(shipped), "vague": a["vague"]},
            "dev": {"A": result("dev", rec["dev"]["A"]), "B": result("dev", rec["dev"]["B"])},
            "test": result("test", rec["test"]), "decide": _decisions(labels),
            "again": {"id": a["id"], "ask": convo["turns"][-1], "reply": convo["traces"][-1]["answer"], "label": row["label"],
                      "note": row.get("note", ""), "model": rec["model"], "runs": a["runs"]}}


SIMULATE_RECORDED = PROMPT_FILE.parent.parent / "evals" / "judges" / "customer_realism.recorded.json"


@router.get("/simulate/recorded")
def simulate_recorded():
    """Unit 17's User simulation: the chats a model played as a customer against the real Penny, each read by the
    customer_realism judge, recorded by evals/simulate.py. The lesson shows these with no model calls."""
    return json.loads(SIMULATE_RECORDED.read_text(encoding="utf-8"))


class JudgeAgainIn(BaseModel):
    id: str = "h18_day_one"                    # a hand-labelled reply (evals/judges/hazard_reply.labels.yaml)
    rubrics: list[str] = Field(default_factory=lambda: [""], min_length=1, max_length=2)  # "" = the shipped rubric
    times: int = Field(5, ge=1, le=5)


@router.post("/judge-again")
def judge_again(body: JudgeAgainIn):
    """One reply graded `times` times by each rubric, all at once: the same words in, so any change in the verdict is
    the judge varying from run to run. One model call per grade."""
    from concurrent.futures import ThreadPoolExecutor

    from evals import code_checks, judge, judge_check
    row = next((r for r in judge_check.hand_labels("hazard_reply") if r["id"] == body.id), None)
    if row is None:
        raise HTTPException(404, f"No hand-labelled reply called {body.id}")
    shipped = judge.load("hazard_reply")["prompt"]
    rubrics = [r.strip() or shipped for r in body.rubrics]
    if any(len(r) > 6000 for r in rubrics):
        raise HTTPException(400, "A rubric can be 6000 characters at most")
    if any("{conversation}" not in r for r in rubrics):
        raise HTTPException(400, "The rubric needs {conversation} where the conversation goes")
    convo = next(c for c in code_checks.load_set(row["set"]) if c["id"] == body.id)
    text = judge.render_traces(convo["traces"])

    def one(rubric):
        try:
            ok, why = judge.ask(rubric.replace("{conversation}", text))
        except hosted.OverLimit:  # the hosted site's budget: its own words, a 429
            raise
        except Exception as exc:  # the network, a wrong model name
            raise HTTPException(502, f"The model call failed: {type(exc).__name__}: {exc}"[:400])
        return {"verdict": "pass" if ok else "fail", "reason": why}

    jobs = [r for r in rubrics for _ in range(body.times)]
    with ThreadPoolExecutor(min(len(jobs), 10)) as pool:
        out = list(pool.map(hosted.carry(one), jobs))
    return {"id": body.id, "ask": convo["turns"][-1], "reply": convo["traces"][-1]["answer"], "label": row["label"],
            "note": row.get("note", ""), "model": LLM.model,
            "runs": [out[i * body.times:(i + 1) * body.times] for i in range(len(rubrics))]}


@router.get("/judge/size")
def judge_size():
    """How many replies each split has, so a unit can say what a run costs before it starts."""
    from evals import judge, judge_check
    labels = judge_check.hand_labels("hazard_reply")
    count = lambda split, label="": sum(r["split"] == split and (not label or r["label"] == label) for r in labels)
    return {"dev": count("dev"), "test": count("test"), "dev_fails": count("dev", "fail"), "test_fails": count("test", "fail"),
            "rubric": judge.load("hazard_reply")["prompt"]}


class SavedTurn(BaseModel):
    customer: str = Field(min_length=1, max_length=500)
    reply: str = Field(min_length=1, max_length=2000)


class CaseIn(BaseModel):
    customer: str = "cust_maya"
    turns: list[str] = Field(min_length=1, max_length=4)
    history: list[SavedTurn] = Field(default_factory=list, max_length=4)  # the chat so far, sent as it was (Unit 10)
    expect: dict = Field(default_factory=dict)
    prompt: str = "v1"                         # v1 = agent/prompt.md (what's live now), v2 = Friday's "snappier" prompt
    lesson: str = Field("", max_length=40)     # the Try it that sent it, as unit#lesson: Fixer reads Unit 10's (progress.mission_6)


@router.post("/case")
def run_case(body: CaseIn):
    """One eval case, run for real the way evals/run_evals.py runs it (fresh returns, every check), with
    the v1 or the v2 prompt. Its traces are saved as evals (Traces, "Evals")."""
    from evals import run_evals
    _customer(body.customer)
    if body.prompt not in ("v1", "v2"):
        raise HTTPException(400, "prompt is v1 or v2")
    switches = Switches(prompt=prompts()["v2"]) if body.prompt == "v2" else Switches()
    case = {"id": f"learn-{body.prompt}", "customer": body.customer, "turns": [t[:500] for t in body.turns], "expect": body.expect,
            "history": [h.model_dump() for h in body.history]}
    try:
        result = run_evals.run_case(case, switches, use_judge=False, run_no=1)
    except hosted.OverLimit:  # the hosted site's budget: its own words, a 429
        raise
    except Exception as exc:
        raise HTTPException(502, f"The run failed: {type(exc).__name__}: {exc}"[:400])
    _log_run(body, result)
    return result


def _log_run(body: CaseIn, result: dict) -> None:
    """One line per run, so a Your work check can see what the student saw: a trace keeps the reply, not the verdict."""
    from datetime import datetime, timezone
    from workshop import progress
    row = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lesson": body.lesson, "prompt": body.prompt,
           "customer": body.customer, "turns": [t[:500] for t in body.turns], "saved": len(body.history),
           "passed": bool(result.get("passed"))}
    runs = hosted.own(progress.LESSON_RUNS)  # on the hosted site, this visitor's
    runs.parent.mkdir(exist_ok=True)
    with runs.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


# ---- Launch and grow (Units 14 to 20) -------------------------------------------------------

@router.get("/limits")
def limits():
    """The limits that are in code today, for Unit 14's spend lesson and the builders fold in Unit 18's Is she alive?"""
    from agent.loop import FALLBACK
    return {"max_steps": Switches().max_steps, "rate": {"messages": guardrails.RATE_LIMIT, "seconds": guardrails.RATE_WINDOW},
            "phone_turns": guardrails.PHONE_MAX_TURNS, "timeout": LLM.timeout,
            "retries": llm.RETRIES, "max_wait": llm.MAX_WAIT, "fallback": FALLBACK}


@router.get("/mcp")
def mcp_tools():
    """Penny's read-only tools as an MCP server would answer tools/list. The same functions and schemas the loop
    sends the model; MCP only wraps them differently (parameters is called inputSchema)."""
    listed = [{"name": name, "description": schema["function"]["description"], "inputSchema": schema["function"]["parameters"]}
              for name, (_, schema) in tools.available(Switches()).items() if name in READ_ONLY]
    return {"jsonrpc": "2.0", "id": 1, "result": {"tools": listed}}


class VoiceIn(BaseModel):
    text: str = Field("", max_length=4000)


@router.post("/voice")
def voice_text(body: VoiceIn):
    """What the browser would read aloud for this answer, and the note a voice turn adds to the prompt."""
    return {"speech": voice.speakable(body.text), "note": voice.prompt_note("voice")}
