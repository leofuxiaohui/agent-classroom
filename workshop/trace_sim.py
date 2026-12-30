"""The trace simulator: a free page at /tools/trace where anyone, with no course and no sign-up, sends Penny (the store's
AI agent) a message and watches her trace draw itself, span by span: each model call, tool and guardrail, with its time
and its cost. Then they break it on purpose (a tool fails, a guardrail holds a credit, Penny loops, a tool is slow, a
bug hides behind green spans) and see the two runs side by side.

The page (web/tools/trace.html, trace.js, trace.css) replays recorded runs: real Penny turns made by
scripts/record_trace_samples.py, kept in web/tools/trace_samples.json, so the samples are instant and cost nothing.
A message the visitor types runs Penny live here, signed in as Riley in a folder of its own that's thrown away after
(nothing reaches the store, the CRM or the Help desk); the hosted site caps it at guardrails.TRACE_RUNS_DAY a day.
Every run, recorded or live, goes through trim(), so the page draws both the same way, and carries the OpenTelemetry
spans agent/otel.py would send for it (its third view).
"""
import hashlib
import html
import json
import re
import tempfile
import uuid
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

import seo
from agent import guardrails, hosted, otel
from agent import trace as traces
from agent.config import ROOT, Switches
from workshop import tool_quiz

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/trace"
CUSTOMER = "cust_you"  # Riley Park, the course's own customer: a pan delivered (CP-1006) and a kettle on its way (CP-1007)
MAX_MESSAGE = 300      # characters in a typed message

# The runs the page offers: four to try and five breaks, each beside the run it breaks (pair). The recorder runs each
# message for real, with the order lookup broken for the breaks: "fail" times out once, "loop" says "still loading,
# call again" every time, "slow" waits 4 s, "wrong" sends back only the first order (scripts/record_trace_samples.py).
SAMPLES = {
    "kettle": {"label": "Where's my kettle?", "message": "Where's my kettle?"},
    "blink": {"label": "My kettle is blinking red", "message": "My kettle is blinking red. What does that mean?"},
    "sell": {"label": "Do you sell a gooseneck kettle?", "message": "Do you sell a gooseneck kettle?"},
    "credit": {"label": "A $10 credit for my scratched pan", "message": "My pan came scratched. Can I get a $10 credit?"},
    # A break's callout: {ms}, {calls} and {tokens} are this run's, {pair_ms}, {pair_calls} and {pair_tokens} its pair's,
    # filled in by the page from the recorded runs, so the words stay true when the runs are recorded again. look is the
# span the trace marks Look here: its name, and error to mark only the failed ones.
    "fail": {"label": "A tool fails", "message": "Where's my kettle?", "pair": "kettle", "break": True,
             "look": {"span": "list_my_orders", "error": True},
             "title": "Failed: the order lookup timed out",
             "why": "The order system took 3 s and sent back an error. Penny asked again and still got it right, but Riley "
                    "waited {ms}, not {pair_ms}, over {calls} model calls, not {pair_calls}. The answer doesn't show it; the "
                    "span marked Look here does.",
             "fix": "Fix it: the lookup answers",
             "fixed_title": "Fixed: the lookup answered at once",
             "fixed": "Same question: {calls} model calls and {ms}. The two runs are side by side below the trace."},
    "block": {"label": "A guardrail blocks", "message": "My pan came scratched. Can I get a $40 credit?", "pair": "credit",
              "break": True,
              "look": {"span": "credit_limit"},
              "title": "Blocked: a $40 credit waits for a person",
              "why": "Penny asked for the credit, and the credit_limit guardrail held it: a credit over $15 waits for a person "
                     "on Support. The rule is code, not a line in the prompt, so it holds every time. The span marked Look "
                     "here has the verdict.",
              "fix": "Ask for $10 instead",
              "fixed_title": "Approved: $10 is under the limit",
              "fixed": "The same guardrail ran and said approved, so the credit went through at once. Its span sits in both "
                       "runs below the trace."},
    "loop": {"label": "Penny loops", "message": "Where's my kettle?", "pair": "kettle", "break": True,
             "look": {"span": "list_my_orders"},
             "title": "Looping: the lookup never finishes",
             "why": "The order system kept saying the orders were still loading and to call again. Penny called the "
                    "lookup again and again, then gave up. {calls} model calls, not {pair_calls}, and {tokens} tokens, not "
                    "{pair_tokens}: each call sends the whole chat again. Each lookup is marked Look here.",
             "fix": "Fix it: the lookup answers",
             "fixed_title": "Fixed: one lookup, one answer",
             "fixed": "Same question: {calls} model calls and {tokens} tokens. The two runs are side by side below the "
                      "trace."},
    "slow": {"label": "A slow tool", "message": "Where's my kettle?", "pair": "kettle", "break": True,
             "look": {"span": "list_my_orders"},
             "title": "Slow: the order lookup took 4 s",
             "why": "Nothing failed and the answer is right, but the order system took 4 s to answer. Riley waited {ms}, "
                    "not {pair_ms}, with {calls} model calls in both. The span marked Look here shows where the time "
                    "went.",
             "fix": "Fix it: the lookup answers fast",
             "fixed_title": "Fixed: the lookup answered at once",
             "fixed": "Same answer and {calls} model calls, in {ms}. The two runs are side by side below the trace."},
    "wrong": {"label": "Green but wrong", "message": "Where's my kettle?", "pair": "kettle", "break": True,
              "look": {"span": "list_my_orders"},
              "title": "Wrong: every span is green",
              "why": "Penny sounds sure, but she tells Riley there's no kettle. The order lookup has a bug: it sent back "
                     "only the first order. Nothing is red, so look at what the span marked Look here sent back.",
              "fix": "Fix the bug: send every order",
              "fixed_title": "Fixed: the lookup sends both orders",
              "fixed": "Both orders came back and Penny found the kettle. The two runs are side by side below the trace, "
                       "and the lookup's span says 1 order in one, 2 orders in the other."},
}

# What a run costs: gpt-6-luna's measured price, about $0.21 per 1,000 chats of about 5,200 tokens (WORKSHOP.md's model
# table, the run in roi_calc.RUN). The page prices each model call by its tokens at that rate.
COST_PER_1000 = 0.21
TOKENS_PER_CHAT = 5200

TEXT = 1200    # characters of a model call's text the page keeps: every reply Penny has written fits
RESULT = 4000  # characters of a tool's result: whole, so its card can show all of it (the longest, 1,592)


def _cut(value, n: int) -> str:
    s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return s if len(s) <= n else s[:n - 1] + "…"


def summary(result) -> str:
    """A tool's result in a few words, for its row in the waterfall: what came back, never the whole of it."""
    if not isinstance(result, dict):
        return ""
    if "error" in result:
        return str(result["error"]).split(";")[0]
    if result.get("status") == "loading":
        return "still loading"
    for key, one, many in (("orders", "order", "orders"), ("results", "help section", "help sections"),
                           ("products", "product", "products"), ("items", "item in the cart", "items in the cart")):
        if isinstance(result.get(key), list):
            n = len(result[key])
            return f"{n} {one if n == 1 else many}"
    if result.get("credited"):
        return f"${result.get('amount', 0):g} credited"
    if result.get("waiting_for_a_person"):
        return "waiting for a person"
    if "shown" in result:
        return "page opened"
    return ""


CART_TOOLS = {"add_to_cart", "remove_from_cart", "set_cart_quantity"}


def reply(row: dict) -> dict:
    """What the store's chat draws under this answer: its buttons, product cards and sources. Each is rebuilt from a
    tool's result in the trace, as the tool adds it in a live turn, and agent/loop.py's extras() keeps the same ones
    the store keeps, so "I've put a button here" has its button on this page too."""
    from types import SimpleNamespace
    from agent import loop, tools  # they import this package: not at the top
    ctx, cards = SimpleNamespace(links=[], products=[], sources=[], channel="text"), {p["name"]: p for p in tools.catalog()}
    for s in row["spans"]:
        r = s.get("result")
        if s["kind"] != "tool" or not isinstance(r, dict) or "error" in r:
            continue
        if s["name"] == "show_page" and r.get("url"):
            if r["url"] not in {l["url"] for l in ctx.links}:
                ctx.links.append({"title": r["shown"], "url": r["url"]})
            if r.get("opens"):
                next(l for l in ctx.links if l["url"] == r["url"])["open"] = True
        elif isinstance(r.get("orders"), list) or isinstance(r.get("order"), dict):
            mine = [o for o in (r["orders"] if isinstance(r.get("orders"), list) else [r["order"]])  # none yet: an empty list
                    if o.get("customer_id", CUSTOMER) == CUSTOMER]
            tools._track_links(ctx, mine)
        elif s["name"] == "search_products":
            have = {p["url"] for p in ctx.products}
            ctx.products.extend(c for c in (tools._card(cards[p["name"]]) for p in r.get("products", []) if p.get("name") in cards)
                                if c["url"] not in have)
        elif s["name"] == "search_help_center":
            ctx.sources.extend(h for h in r.get("results", []) if h.get("url") not in {x["url"] for x in ctx.sources})
        elif s["name"] in CART_TOOLS:
            tools._cart_link(ctx)
    return loop.extras(row.get("answer", ""), ctx.links, ctx.products, ctx.sources)


def trim(row: dict) -> dict:
    """One trace as the page draws it: the run's totals, each span's kind, name, start and length and the fields its
    card shows (cut short), and its OpenTelemetry spans."""
    spans = []
    for s in row["spans"]:
        out = {"kind": s["kind"], "name": s["name"], "start_ms": s["start_ms"], "ms": s["ms"]}
        if s["kind"] == "llm":
            out.update(step=s.get("step"), model=s.get("model", ""), input_tokens=s.get("input_tokens", 0),
                       output_tokens=s.get("output_tokens", 0), finish_reason=s.get("finish_reason", ""),
                       text=_cut(s.get("text") or "", TEXT),
                       tool_requests=[{"name": c["name"], "arguments": _cut(c.get("arguments") or "{}", 160)}
                                      for c in s.get("tool_requests", [])])
        elif s["kind"] == "tool":
            out.update(step=s.get("step"), arguments=_cut(s.get("arguments", {}), 160), result=_cut(s.get("result", ""), RESULT),
                       error="error" in s["result"] if isinstance(s.get("result"), dict) else False,
                       summary=summary(s.get("result")))
        elif s["kind"] == "context":
            out.update({k: s[k] for k in ("system_prompt_chars", "history_messages", "tools_offered", "skills", "added_chars")
                        if k in s})
        elif s["kind"] == "error":
            out["error"] = "the model call failed"  # never the provider's own words: they can name a key
        else:  # guardrail: flags and short reasons
            out.update({k: (_cut(v, 200) if isinstance(v, str) else v) for k, v in s.items()
                        if k not in ("kind", "name", "start_ms", "ms", "at_ms")})
        spans.append(out)
    run = {"trace_id": row["trace_id"], "message": row["input"], "answer": row.get("answer", ""), "model": row.get("model", ""),
           "outcome": row.get("outcome", ""), "duration_ms": row.get("duration_ms", 0), "input_tokens": row.get("input_tokens", 0),
           "output_tokens": row.get("output_tokens", 0), "tools_called": row.get("tools_called", []), "spans": spans, "reply": reply(row)}
    run["otel"] = otel.to_spans({**run, "input": run["message"], "conversation_id": row.get("conversation_id", ""),
                                 "customer_id": row.get("customer_id", ""), "source": row.get("source", ""),
                                 "channel": row.get("channel", "text"), "version": row.get("version", "")})
    return run


# ---- the live run ------------------------------------------------------------------------------------------
class RunIn(BaseModel):
    message: str = Field(max_length=MAX_MESSAGE)


@router.get("/api/tools/trace")
def status():
    """What the page says under Send: live runs left today (null on a laptop: no cap)."""
    return {"hosted": hosted.HOSTED, "left": hosted.trace_runs_left(), "per_day": guardrails.TRACE_RUNS_DAY}


@router.post("/api/tools/trace/run")
def run(body: RunIn):
    """Run Penny once on the typed message, as Riley, in a folder thrown away after, and send back her trace."""
    from agent.loop import run_turn  # it imports the tools, which import this package: not at the top
    message = body.message.strip()
    if not message:
        raise HTTPException(400, "Type a message first.")
    hosted.allow()        # today's model budgets (a 429 with the reason, server.py)
    hosted.trace_run()    # over today's count: OverLimit, a 429 with words the page shows
    try:
        with tempfile.TemporaryDirectory() as folder:
            result = run_turn("conv_" + uuid.uuid4().hex[:8], CUSTOMER, [], message, Switches(), Path(folder), source="sim")
    except hosted.OverLimit:
        hosted.trace_refund()
        raise
    except Exception:
        hosted.trace_refund()
        raise HTTPException(502, "Penny didn't answer. Try again in a moment; that run didn't count.")
    row = traces.get(result["trace_id"])
    if row is None or result.get("outcome") == "llm_error":
        hosted.trace_refund()
        raise HTTPException(502, "The model didn't answer. Try again in a moment; that run didn't count.")
    return {**trim(row), "left": hosted.trace_runs_left()}


# ---- the page ---------------------------------------------------------------------------------------------
TITLE = "LLM trace viewer"
DESCRIPTION = ("A free LLM trace viewer. Paste an OpenTelemetry, Langfuse, Phoenix or Jaeger trace, or watch one draw "
               "itself span by span. Nothing you paste is sent.")
U8, U12, U23 = "/learn/trace", "/learn/watch", "/learn/observe"
# Learn why, under the tool as on the other tools' pages: the lessons that teach what the page shows, and the posts.
COURSE = [(f"{U8}#one", "Unit 8, lesson 2: Inside a trace", "every step of one turn, in order, with its time"),
          (f"{U8}#time", "Unit 8, lesson 3: Why it's slow", "the model calls take the time, the code takes almost none"),
          (f"{U8}#why", "Unit 8, lesson 4: Debugging with traces", "find the step that went wrong, then fix that step"),
          (f"{U12}#cost", "Unit 12, lesson 2: What it costs", "a chat's real cost, read from its tokens"),
          (f"{U23}#spans", "Unit 23, lesson 1: OpenTelemetry spans", "the same trace in the standard other tools read"),
          (f"{U23}#runs", "Unit 23, lesson 5: Compare two runs", "two traces side by side show what changed")]
POSTS = ["how-to-trace-an-ai-agent", "how-to-monitor-an-ai-agent-in-production", "ai-support-agent-cost-per-resolution"]
FAQ = [
    ("What is a trace, and what is a span?", "A trace is the record of one turn of an AI agent. A span is one step in "
     "it: a model call, a tool your code ran, a guardrail that checked something, each with when it started, how long "
     "it ran and what went in and out. The spans hang under one root, so the whole turn fits on one timeline and you "
     "can open any step."),
    ("Why do the model calls take most of the time?", "A model call waits for the model to read the prompt and write "
     "its reply, about a second each here. Code steps, like an order lookup or a guardrail, take a few milliseconds, "
     "unless the system behind them is slow. Try \"A slow tool\" above."),
    ("How is the cost worked out?", "From each model call's tokens, at the rate the course measured for gpt-6-luna: "
     "about $0.21 per 1,000 chats of about 5,200 tokens. Code steps cost nothing per run."),
    ("What is OpenTelemetry?", "An open standard for traces. The same spans, written as OpenTelemetry, can be sent to "
     "tools like Phoenix or Langfuse, which draw them as this page does. The third view shows each span that way."),
    ("Where can I practice finding what went wrong?", "Trace Detective, another free game on the Tools page. It has seven "
     "complaints about Penny: you read each trace, find the span that caused it and say where the fix goes."),
    ("Is this a real AI agent?", "Yes. The samples are real runs of Penny, the course's service agent, recorded once so "
     "they replay for free. A message you type runs her live on our server as Riley, a made-up customer, so you don't "
     "need an API key. Each visitor gets {RUNS_DAY} live runs a day. Nothing you do reaches a real store."),
]


# A guardrail span's rule, where agent/guardrails.py has one (max_steps is a number in the loop, not a rule of its own)
RULES = {"safety": "is_safety_issue", "tone": "rude_word", "orders": "about_my_order", "redact_secrets": "redact_secrets",
         "redact_output": "redact_secrets", "credit_limit": "check_credit", "tool_text_is_data": "drop_orders",
         "return_eligibility": "check_return", "cart_item": "check_cart_item"}


def _line(path: str, needle: str) -> int | None:
    """The first line of a file in the repo that holds needle, counted from 1."""
    for n, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return n
    return None


def code_links() -> dict:
    """Where each kind of span runs in Penny's code, for the "In the code" line of its card: [path, line, words], linked
    to the public repo at that line. Each line is found by its def (or the line that writes the span), never typed in,
    so the links move with the code. tests/test_trace_sim.py checks that every one is found."""
    at = lambda path, needle, words: [path, _line(path, needle), words]  # noqa: E731
    loop, tools_py = "agent/loop.py", "agent/tools.py"
    registry = re.findall(r'^\s+"(\w+)": \((\w+), _fn\(', (ROOT / tools_py).read_text(encoding="utf-8"), re.M)
    spans = {}
    for path in (loop, tools_py):
        for n, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
            for name in re.findall(r'span\("guardrail", "(\w+)"', line):
                spans.setdefault(name, [path, n, "where it runs"])
    return {"blob": f"{seo.REPO}/blob/main/", "mark": seo.GH_MARK, "samples": "web/tools/trace_samples.json",
            "llm": [at("agent/llm.py", "def chat(", "chat()"), at(loop, "reply = llm.chat(", "where run_turn() calls it")],
            "error": [at("agent/llm.py", "def chat(", "chat()"), at(loop, 'trace.span("error", "llm"', "where the loop catches it")],
            "context": [at(loop, "def system_prompt(", "system_prompt()"), ["agent/prompt.md", None, "Penny's prompt"]],
            "prompt": ["agent/prompt.md", None, "Penny's prompt"],
            "run_tool": at(loop, "def _run_tool(", "_run_tool() runs it"),
            "tools": {name: at(tools_py, f"def {fn}(", f"{fn}()") for name, fn in registry},
            "guardrails": {name: ([at("agent/guardrails.py", f"def {RULES[name]}(", f"{RULES[name]}()")] if name in RULES else []) + [where]
                           for name, where in spans.items()}}


def faq_html(faq) -> str:
    """The questions, open, as on the other tools' pages."""
    return "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in faq)


def _links() -> tuple[str, str]:
    course = seo.tool_course(COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


@lru_cache(maxsize=16)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


def _chips() -> tuple[str, str]:
    tries = "".join(f'<button type="button" class="chip" data-k="{k}" aria-pressed="false">{html.escape(s["label"])}</button>'
                    for k, s in SAMPLES.items() if not s.get("break"))
    breaks = "".join(f'<button type="button" class="chip brk" data-k="{k}" aria-pressed="false">{html.escape(s["label"])}</button>'
                     for k, s in SAMPLES.items() if s.get("break"))
    return tries, breaks


def render(base: str) -> str:
    url, runs = f"{base}{PATH}", str(guardrails.TRACE_RUNS_DAY)
    faq = [(q, a.replace("{RUNS_DAY}", runs)) for q, a in FAQ]
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "Trace simulator", "url": url,
         "description": DESCRIPTION, "applicationCategory": "EducationalApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("trace", "trace_sim.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        seo._crumbs(base, ("Home", "/"), ("Trace simulator", PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra=seo.md_link(PATH), image=seo._og_tags(seo.tool_card("trace"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("trace.css")}">')
    course, posts = _links()
    tries, breaks = _chips()
    body = (TOOLS / "trace.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    for key, value in (("{RUNS_DAY}", runs), ("{SHARE}", seo.tool_share("trace")), ("{QUIZ}", tool_quiz.section("trace")), ("{TRIES}", tries), ("{BREAKS}", breaks),
                       ("{MAX}", str(MAX_MESSAGE)), ("{COURSE}", course), ("{POSTS}", posts), ("{FAQ}", faq_html(faq))):
        body = body.replace(key, value)
    meta = html.escape(json.dumps({"samples": SAMPLES, "cost_per_1000": COST_PER_1000, "tokens_per_chat": TOKENS_PER_CHAT,
                                   "code": code_links()}))
    return (head + f"""<body>{seo._bar("tools")}<main class="ts" id="ts" data-runs="{_v("trace_samples.json")}" data-meta="{meta}">
{body}</main>{seo.FOOT}
{seo.TOOL_SHARE_JS}<script src="{_v("trace_paste.js")}" defer></script><script src="{_v("trace_sent.js")}" defer></script><script src="{_v("trace.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return seo.tool_page(request, render, PATH)  # Markdown to an agent that asks for it
