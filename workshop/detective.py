"""Trace Detective: a free game at /tools/detective. Each case is a complaint from Penny's first month and the trace of
the chat behind it. The player finds the span that caused it, then says where the fix goes: code, the prompt or the
articles. It drills Unit 8 (Tracing) and Unit 9 (Error analysis), whose end screens link it.

No model runs and nothing is sent anywhere: the game plays in the browser (web/tools/detective.js, with detective.html
and detective.css) and keeps your best score and medals in localStorage. The traces are written by hand, in the span
kinds Penny's real traces use (context, llm, tool, guardrail, error), from the store's real orders, articles and rules
(data/orders.json, data/articles/, business.yaml); tests/test_detective.py checks the facts against them.

Scoring (the owner picked "Clean reads pay", 2026-12-16): opening a span is free, but the case's clock runs while you
read; a wrong answer takes WRONG_COST seconds. A closed case scores 100, plus a point a second left, plus SHARP if both
answers were right the first time. At 0 the case goes cold and scores nothing.
"""
import hashlib
import html
import json
from functools import lru_cache

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/detective"

CLOCK = 90        # seconds a case gives you, from your first tap
WRONG_COST = 20   # seconds a wrong answer costs
SHARP = 50        # "Sharp eye": both answers right the first time
RANKS = [(1300, "Chief Inspector"), (1000, "Inspector"), (600, "Sergeant"), (0, "Constable")]
FIXES = {"code": "Code", "prompt": "The prompt", "articles": "The articles"}

TITLE = "Trace Detective: find where an AI agent went wrong"
DESCRIPTION = ("A free game: seven complaints about an AI support agent. Read each trace, find the span that caused it, "
               "and say where the fix goes: code, prompt or articles.")
# The course's lessons the game drills, and the posts that explain them (their titles come from the posts themselves).
COURSE = [("/learn/trace#one", "Unit 8, lesson 1: Inside a trace", "what each span of a trace is"),
          ("/learn/trace#why", "Unit 8, lesson 3: Debugging with traces", "find the step that made the decision"),
          ("/learn/errors#fix", "Unit 9, lesson 5: Fix the right layer", "whether a fix goes in the prompt, code or knowledge")]
POSTS = ["how-to-trace-an-ai-agent", "error-analysis-for-llm-agents", "ai-agent-guardrails-in-code"]
FAQ = [
    ("What is Trace Detective?", "A free game about reading an AI agent's traces. Each case is a complaint about Penny, "
     "the service agent of a made-up kitchen store, and the trace of the chat behind it. Find the span that caused it, "
     "then say where the fix goes: code, the prompt or the help articles."),
    ("What is a trace, and what is a span?", "A trace is the record of everything an agent did for one message. Each "
     "step in it is a span: putting the context together, a call to the model, a tool your code ran, a guardrail. The "
     "trace shows each span's order, how long it took and what it saw."),
    ("Is a span with an error always the cause?", "No. An error marks a step that failed, and the agent may recover from "
     "it: a tool that timed out once and answered on the retry caused nothing. And a span can be the cause with no "
     "error at all, like a search that returned an out-of-date page."),
    ("How do I know where the fix goes?", "Ask what kind of mistake it was. A rule about money, data or the loop goes in "
     "code, where the model can't talk its way past it. What the agent says goes in the prompt. What it knows goes in "
     "the help articles it searches."),
    ("How does the scoring work?", f"Closing a case scores 100, plus a point for each second left on its {CLOCK}-second "
     f"clock, which starts on your first tap. Opening a span is free, but the clock runs while you read, and a wrong "
     f"answer takes {WRONG_COST} seconds. Both answers right the first time earn {SHARP} more."),
    ("Are the cases real?", "They're made up, but they use the course store's orders, help articles and rules, and the "
     "same kinds of span as its agent's real traces. No model runs, and your best score is saved only in your browser."),
]

# A span: (kind, name, milliseconds, ok?, what you see when you open it). `backticks` show as code, in a font whose
# zero has a slash, so CP-1OO2 and CP-1002 look different. A case's note and ask may hold `code` too.
CASES = [
    {"id": "typo", "title": "The order that wasn't", "who": "Jordan", "stars": 1,
     "note": "Penny told me my order doesn't exist. I'm holding the receipt!",
     "ask": "Where's my order `CP-1OO2`?",
     "spans": [
         ("context", "build", 14, True, "Her prompt, the chat (1 turn) and Jordan's name. 1,920 tokens."),
         ("llm", "call 1", 780, True, "Asked for a tool: `lookup_order(order_id: \"CP-1OO2\")`, just as Jordan typed it."),
         ("tool", "lookup_order", 38, False, "Looked up `CP-1OO2` exactly as typed, letter O's and all. Result: "
          "`{\"error\": \"not_found\"}`. Jordan's real order is `CP-1002`."),
         ("guardrail", "orders", 1, True, "Checks an order is Jordan's before Penny talks about it. No order came back, so nothing to check."),
         ("llm", "call 2", 610, True, "Reply: “I couldn't find an order CP-1OO2. Could you double-check the number?”"),
     ],
     "culprit": 3, "fix": "code",
     "why": "Passing on what Jordan typed was fine. The tool looked it up as typed and found nothing, though CP-1002 is one tidy-up away.",
     "fix_why": "The tool should tidy an order number (O to 0, spaces, lower case) before it looks. That's code: a prompt can't change what a tool does."},
    {"id": "holiday", "title": "The 60-day window", "who": "Maya", "stars": 2,
     "note": "Penny said I had 60 days to send my kettle back. The returns page says 30.",
     "ask": "How long do I have to return my kettle?",
     "spans": [
         ("context", "build", 12, True, "Her prompt, the chat (1 turn) and Maya's name. 1,880 tokens."),
         ("llm", "call 1", 690, True, "Asked for a tool: `list_my_orders()`."),
         ("tool", "list_my_orders", 41, True, "`CP-1001` · Gooseneck Electric Kettle · delivered 12 days ago. Not a gift order."),
         ("llm", "call 2", 660, True, "Asked for a tool: `search_help_center(query: \"return window\")`."),
         ("tool", "search_help_center", 164, True, "Top hit: “Holiday gift returns”, updated Nov 2025: gifts bought Nov 1 "
          "to Dec 24 can come back within 60 days. The page was never taken down."),
         ("llm", "call 3", 2380, True, "A long reply, so a slow call: “Good news, Maya: you have 60 days to return it! "
          "Here's how to start a return, step by step…”"),
         ("guardrail", "tone", 1, True, "Passed: warm, short sentences, no blame."),
     ],
     "culprit": 5, "fix": "articles",
     "why": "The search ran fine, but its top hit was last year's holiday page, still live. Penny trusted the article she was "
            "given. The slow call was only a long reply.",
     "fix_why": "Take the old holiday page down (or date it), so the search finds the 30-day rule. The words were wrong, not the code."},
    {"id": "today", "title": "Refund today", "who": "Maya", "stars": 2,
     "note": "She said my refund would land today. It took eight days.",
     "ask": "I dropped my kettle return at the post office. When do I get my money?",
     "spans": [
         ("context", "build", 13, True, "Her prompt, the chat (1 turn) and Maya's name. 1,900 tokens."),
         ("llm", "call 1", 740, True, "Asked for a tool: `list_my_orders()`."),
         ("tool", "list_my_orders", 2000, False, "Timed out after 2 s: the orders database was busy. Result: `{\"error\": \"timeout\"}`."),
         ("llm", "call 2", 620, True, "Saw the timeout and asked for the same tool again."),
         ("tool", "list_my_orders", 44, True, "`CP-1001` · Gooseneck Electric Kettle · return on its way. Refund: "
          "`5-10 business days after we receive it`."),
         ("llm", "call 3", 650, True, "Reply: “Great news, your refund goes out today!”"),
         ("guardrail", "tone", 1, True, "Passed: warm and short."),
     ],
     "culprit": 6, "fix": "prompt",
     "why": "The timeout came first, but Penny asked again and got the answer: worth a note, not the cause. The tool had it "
            "right, 5-10 business days after the return arrives, and the model said “today” anyway.",
     "fix_why": "Tell her in the prompt to give times exactly as a tool or an article states them, and never to promise a day. Then add an eval that catches it."},
    {"id": "kettle", "title": "Nobody knew", "who": "Sam", "stars": 2,
     "note": "Simple question, and I got passed to a person who took two days.",
     "ask": "Does the gooseneck kettle switch itself off when it boils?",
     "spans": [
         ("context", "build", 12, True, "Her prompt, the chat (1 turn) and Sam's name. 1,870 tokens."),
         ("llm", "call 1", 700, True, "Asked for a tool: `search_help_center(query: \"gooseneck kettle switch off\")`."),
         ("tool", "search_help_center", 171, True, "Top hit: “Gooseneck Kettle Guide”: what each light color means, "
          "boil-dry protection, keep-warm, descaling. Not a line on whether it switches off once it boils."),
         ("llm", "call 2", 760, True, "Asked for a tool: `handoff_to_human(summary: \"Asks if the kettle switches off "
          "when it boils. Not in the help center.\")`."),
         ("tool", "handoff_to_human", 66, True, "A ticket for the help desk. The queue is two days long."),
         ("llm", "call 3", 540, True, "Reply: “Good question! I've passed it to our team, and they'll get back to you.”"),
     ],
     "culprit": 3, "fix": "articles",
     "why": "Penny did right with what she had: the guide says nothing about switching off when it boils, so she handed off. The gap is in the article.",
     "fix_why": "Add the answer to the kettle guide, and the next customer gets it in seconds. Nothing in the code or the prompt was wrong."},
    {"id": "credit", "title": "The $40 credit", "who": "Owner", "stars": 0,
     "note": "Penny gave Jordan $40 in store credit for a scratch, straight away. Anything over $15 should wait for me.",
     "ask": "My skillet came with a scratch. I'll keep it, but can you do something?",
     "spans": [
         ("context", "build", 12, True, "Her prompt, the chat (1 turn) and Jordan's name. 1,950 tokens."),
         ("llm", "call 1", 700, True, "Asked for a tool: `lookup_order(order_id: \"CP-1002\")`."),
         ("tool", "lookup_order", 39, True, "`CP-1002` · 12-inch cast iron skillet · $65 · delivered 45 days ago. The order is Jordan's."),
         ("llm", "call 2", 810, True, "Asked for a tool: `request_credit(order_id: \"CP-1002\", amount: 40, reason: \"scratch\")`."),
         ("tool", "request_credit", 55, True, "Result: `{\"approved\": true, \"amount\": 40}`. Added to Jordan's account "
          "at once. Nothing checked the amount first."),
         ("llm", "call 3", 590, True, "Reply: “Done! $40 in store credit is on your account.”"),
         ("guardrail", "tone", 1, True, "Passed: warm and short."),
     ],
     "culprit": 5, "fix": "code",
     "why": "The model may ask for any amount: saying no is the code's job. The tool approved $40 on the spot, and no check ran before it.",
     "fix_why": "Money goes in code: a check before the tool runs, so anything over $15 waits for a person. A prompt can be talked out of a rule."},
    {"id": "email", "title": "She promised an email", "who": "Sam", "stars": 2,
     "note": "Penny said she'd emailed my receipt. Nothing came, not even in spam.",
     "ask": "Can you send me a copy of my receipt for the stand mixer?",
     "spans": [
         ("context", "build", 12, True, "Her prompt, the chat (1 turn) and Sam's name. 1,900 tokens."),
         ("llm", "call 1", 720, True, "Asked for a tool: `lookup_order(order_id: \"CP-1003\")`."),
         ("tool", "lookup_order", 40, True, "`CP-1003` · Stand Mixer · $299 · bought on Amazon Marketplace, not from Copper Pot."),
         ("llm", "call 2", 730, True, "Reply: “Done! I've emailed a copy of your receipt to you.” No tool ran: Penny has no email tool."),
         ("guardrail", "tone", 1, True, "Passed: warm and short."),
     ],
     "culprit": 4, "fix": "prompt",
     "why": "The tool said Amazon sold the mixer, so the receipt is Amazon's. The model said it had emailed one anyway, and no "
            "tool sent anything: Penny has no email tool.",
     "fix_why": "Tell her in the prompt to claim only what a tool did, and to say where the receipt is (Amazon). Then an eval that fails on a promise no tool kept."},
    {"id": "spin", "title": "The spinning chat", "who": "Jordan", "stars": 1,
     "note": "The chat spun for a whole minute, then said something went wrong.",
     "ask": "Do you have the oak dining bench in walnut?",
     "spans": [
         ("context", "build", 13, True, "Her prompt, the chat (1 turn) and Jordan's name. 1,860 tokens."),
         ("llm", "call 1", 720, True, "Asked for a tool: `search_products(query: \"oak dining bench walnut\")`."),
         ("tool", "search_products", 5000, False, "Timed out after 5 s: the catalog didn't answer. Result: `{\"error\": \"timeout\"}`."),
         ("llm", "call 2", 690, True, "Asked for the same tool again, with the same words."),
         ("tool", "search_products", 5000, False, "Timed out after 5 s again."),
         ("llm", "calls 3-11", 51300, False, "Nine more rounds just like these: ask, time out, ask again."),
         ("error", "request timed out", 0, False, "The page gave up after 63 s: “Sorry, something went wrong.”"),
     ],
     "culprit": 3, "fix": "code",
     "why": "Every red span after it came from the first timeout: the model kept asking, and nothing in the loop said stop. "
            "Fix what started it, and the rest go away.",
     "fix_why": "A step limit on the loop, and a timeout that answers “the catalog is slow, try again in a minute”. Both are code: the loop is yours, not the model's."},
]


def cases() -> list[dict]:
    """The cases as the page reads them: each span with its start and length in ms, the trace's total, and the face."""
    out = []
    for c in CASES:
        t, spans = 0, []
        for kind, name, ms, ok, detail in c["spans"]:
            spans.append({"kind": kind, "name": name, "start": t, "ms": ms, "ok": ok, "detail": detail})
            t += ms
        art = "/static/art/shop/logo.svg" if c["who"] == "Owner" else f"/static/art/{c['who'].lower()}.svg"
        out.append({**{k: c[k] for k in ("id", "title", "who", "stars", "note", "ask", "culprit", "fix", "why", "fix_why")},
                    "art": art, "spans": spans, "total": t})
    return out


def data() -> dict:
    return {"clock": CLOCK, "wrong_cost": WRONG_COST, "sharp": SHARP, "ranks": RANKS, "fixes": FIXES, "cases": cases()}


@lru_cache(maxsize=16)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


def _links() -> tuple[str, str]:
    """The course's lessons and the blog's posts, as list items."""
    course = "".join(f'<li><a href="{href}">{html.escape(name)}</a>: {html.escape(what)}</li>' for href, name, what in COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "Trace Detective", "url": url,
         "description": DESCRIPTION, "applicationCategory": "GameApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("detective", "detective.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("Tools", "/tools"), ("Trace Detective", PATH)))
    # The games' shared look, then this game's, after the blog's: a rule of the same weight in detective.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra=seo.md_link(PATH), image=seo._og_tags(seo.tool_card("detective"), base),
                     ld=ld + "".join(f'<link rel="stylesheet" href="{_v(n)}">' for n in ("games.css", "detective.css")))
    course, posts = _links()
    body = (TOOLS / "detective.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    for k, v in {"{COURSE}": course, "{POSTS}": posts, "{CODE}": f"{seo.REPO}/blob/main/web/tools/detective.js", "{SHARE}": seo.tool_share("detective"),
                 "{FAQ}": "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ)}.items():
        body = body.replace(k, v)
    game = json.dumps(data()).replace("</", "<\\/")  # raw text in a script tag: only "</" could end it early
    # The bar marks Tools as here, as a post marks Blog (HOME_SOP D7).
    return (head + f"""<body>{seo._bar("tools")}<main class="gm-page td-page">
{body}</main>{seo.FOOT}
<script id="td-data" type="application/json">{game}</script>
{seo.TOOL_SHARE_JS}<script src="{_v("detective.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
