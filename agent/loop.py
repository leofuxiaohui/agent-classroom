"""The agent loop: the whole agent in one function.

    customer message
      → guardrails (safety, secrets)            rules in code
      → [ model ⇄ tools ] up to max_steps       the model asks, the code runs the tools
      → answer, sources, hand-off, trace id

The model decides which tool to call; the code decides whether it may. Everything
here but the model call is the harness: an agent is a model plus a harness.
"""
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import business, guardrails, knowledge, llm, skills, tools, voice
from .config import LLM, ROOT, Switches
from .trace import Trace

PROMPT_FILE = ROOT / "agent" / "prompt.md"  # read on every turn, so a prompt edit applies to the next message
FALLBACK = "Sorry, I couldn't finish that. Would you like me to connect you with a Support specialist?"


@dataclass
class Context:
    """Everything a tool may know about this turn. Built by the server, not the model."""
    conversation_id: str
    customer_id: str
    switches: Switches
    trace: Trace
    history: list[dict]
    data_dir: Path = tools.DATA_DIR
    channel: str = "text"  # text, voice (the mic in the chat) or phone (agent/voice.py)
    sources: list[dict] = field(default_factory=list)
    products: list[dict] = field(default_factory=list)  # product pages search_products found: the answer's sources
    links: list[dict] = field(default_factory=list)  # shop pages show_page offered, drawn as buttons in the chat
    skills: list[str] = field(default_factory=list)  # the skills use_skill loaded this conversation (Unit 22)
    handed_off: str | None = None
    urgent: bool = False  # the model called an urgent hand-off: a product hazard

    def transcript(self) -> list[dict]:
        return self.history


def prompt_values(customer: dict) -> dict:
    """What fills the {blanks} in the prompt: the store's facts from business.yaml, and who is signed in."""
    b = business.load()
    ex = b.get("examples") or {}
    return dict(
        store_name=b["name"], assistant_name=b.get("assistant_name", "the assistant"), what_we_sell=b["what_we_sell"],
        return_window=b["returns"]["window_days"], warranty=b["warranty"],
        voice=b.get("voice", "like a helpful person at a good local shop"),
        clarify_example=ex.get("clarify", "for example which item or which size"),
        safety=b.get("safety_prompt", DEFAULT_SAFETY).strip(),
        demo=b.get("demo", "").strip(),
        customer_name=customer["name"], today=date.today().isoformat())


def fill(template: str, values: dict) -> str:
    """Fill each {name} the values know; leave anything else as typed (a prompt you wrote in the playground)."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), template)


# Added to the prompt for a guest. The tools are what keep accounts closed (guardrails.ACCOUNT_TOOLS); this only tells
# her what to say about it.
GUEST_NOTE = """

## This customer is a guest
- They haven't signed in, so you don't know who they are, and you have no tool for orders, returns or store credit.
- Help as usual with products, stock, shipping, the return and warranty rules, care, and their cart. Don't bring up signing in for those.
- When they ask about their own order, a return, a credit or their account, say they need to sign in first: open the ··· menu at the top of this chat and pick a name under **Sign in as**. If part of the question is general, answer that part too. Don't hand it off just because they're a guest.
- Never ask a guest for a name, an email or an order number to find an order: typing one isn't signing in.
- If they ask who they are, say they're browsing as a guest, then what the demo line above says."""


def system_prompt(customer: dict, switches: Switches) -> str:
    if not switches.instructions:  # the "bare prompt" switch (Instructions off)
        return f"You are a helpful service agent for {business.load()['name']}."
    if switches.prompt:  # "Try it in Penny" on the Prompt page
        return fill(switches.prompt, prompt_values(customer))
    text = PROMPT_FILE.read_text(encoding="utf-8")
    if switches.skills:  # Unit 22: the skills' lines wait in agent/skills/; the prompt lists only their names
        found = skills.load()
        text = skills.without(text, found) + skills.catalog(found)
    if not guardrails.signed_in(customer):
        text = text.replace("{customer_name} (signed in)", "a guest (not signed in)")
        return text.format(**prompt_values({**customer, "name": "a guest"})) + GUEST_NOTE
    return text.format(**prompt_values(customer))


def skill_text(names: list[str], customer: dict) -> str:
    """The loaded skills' lines, filled in, to add to the system prompt."""
    found, values = skills.load(), prompt_values(customer)
    return "".join(skills.loaded_text(n, fill(found[n].body, values)) for n in names if n in found)


def _skills_used(history: list[dict]) -> list[str]:
    """Skills she loaded earlier in this conversation: they stay loaded, so a return asked about in one message
    and confirmed in the next keeps its rules."""
    names = []
    for m in history:
        for c in m.get("tool_calls") or []:
            if c["function"]["name"] == "use_skill":
                try:
                    n = json.loads(c["function"]["arguments"] or "{}").get("name")
                except json.JSONDecodeError:
                    continue
                if n and n not in names:
                    names.append(n)
    return names


# Used when business.yaml has no safety_prompt.
DEFAULT_SAFETY = ("- If a product could hurt someone (it's unsafe to use, or caused an injury or a health reaction), "
                  "tell them to stop using it, then call handoff_to_human with urgent=true. Don't troubleshoot.")


def run_turn(conversation_id: str, customer_id: str, history: list[dict], message: str, switches: Switches,
             data_dir: Path | None = None, source: str = "chat", channel: str = "text", page: str = "") -> dict:
    """Run one customer message to a final answer. Appends to `history` in place.
    channel says how the customer talks to Penny: typed (text), or out loud (voice, phone).
    page is the address of the shop page the customer has open in the browser, if any."""
    customer = tools.customer(customer_id)
    if customer is None:
        raise ValueError(f"unknown customer: {customer_id}")

    # 1. Harness, before the model: secrets never reach the model or the logs.
    secrets = []
    if switches.guardrails:
        message, secrets = guardrails.redact_secrets(message)
    trace = Trace(conversation_id, customer_id, message, switches.to_dict(), switches.model or LLM.model, source, channel)
    ctx = Context(conversation_id, customer_id, switches, trace, history, data_dir or tools.data_dir_now(), channel)
    if secrets:
        trace.span("guardrail", "redact_secrets", found=secrets)
    history.append({"role": "user", "content": message})

    # 2. Harness, before the model: safety gets a fixed reply and an urgent hand-off.
    if switches.guardrails and guardrails.is_safety_issue(message):
        trace.span("guardrail", "safety", action="fixed reply + urgent hand-off, model skipped")
        tools.create_ticket(ctx, summary=f"SAFETY: {message[:200]}", urgent=True)
        reply = guardrails.safety_reply()
        history.append({"role": "assistant", "content": reply})
        return _finish(ctx, reply, "safety_handoff")

    # 3. The loop: the model answers or asks for tools; we run them and feed results back.
    available = tools.available(switches, channel, guest=not guardrails.signed_in(customer))
    schemas = [schema for _, schema in available.values()]
    system = system_prompt(customer, switches) + voice.prompt_note(channel)  # voice: short, nothing to look at
    on_page = tools.page_note(page) if switches.page_context else ""  # "The customer is looking at: ..."
    system += on_page
    if "use_skill" in available:
        ctx.skills = [n for n in _skills_used(history) if n in skills.load()]
        system += skill_text(ctx.skills, customer)
    trace.span("context", "build", system_prompt_chars=len(system), history_messages=len(history) - 1,
               tools_offered=list(available), page=page if on_page else "")

    for step in range(1, switches.max_steps + 1):
        started = trace.clock()
        try:
            reply = llm.chat([{"role": "system", "content": system}, *history], schemas or None, switches.model)
        except Exception as exc:  # network, auth, rate limit: answer safely, keep the error in the trace
            trace.span("error", "llm", started, step=step, error=f"{type(exc).__name__}: {exc}"[:500])
            history.append({"role": "assistant", "content": FALLBACK})
            return _finish(ctx, FALLBACK, "llm_error")
        trace.span("llm", f"call {step}", started, step=step, model=reply["model"], input_tokens=reply["input_tokens"],
                   output_tokens=reply["output_tokens"], latency_ms=reply["latency_ms"],
                   finish_reason=reply["finish_reason"], text=reply["content"][:2000],
                   tool_requests=[{"name": c["name"], "arguments": c["arguments"]} for c in reply["tool_calls"]])

        if (not reply["tool_calls"] and switches.guardrails and step < switches.max_steps and "list_my_orders" in available
                and guardrails.about_my_order(message) and not guardrails.looked_up_orders(history)):
            # The prompt asks her to find the order herself; code makes sure she has it before she answers about
            # it. Her draft is dropped, the orders go in as a tool result, and she answers again.
            trace.span("guardrail", "orders", action="looked up the customer's orders before her answer")
            reply = {**reply, "content": "", "tool_calls": [{"id": "check_orders", "name": "list_my_orders", "arguments": "{}"}]}

        if not reply["tool_calls"]:
            answer = reply["content"].strip() or FALLBACK
            if switches.guardrails and ctx.urgent:
                # The model judged it a hazard (that needs judgement: seasoning smoke is fine, appliance
                # smoke is not). What to SAY about a hazard doesn't need judgement, so code says it.
                trace.span("guardrail", "safety", action="urgent hand-off: fixed safety reply replaced the model's")
                answer = guardrails.safety_reply()
            if switches.guardrails and (word := guardrails.rude_word(answer)):
                # The prompt asks for a clean reply; code makes sure a swear word never reaches the customer.
                trace.span("guardrail", "tone", word=word, action="swear word: fixed clean reply replaced the model's")
                answer = guardrails.tone_reply()
            if switches.guardrails:
                answer, leaked = guardrails.redact_secrets(answer)
                if leaked:
                    trace.span("guardrail", "redact_output", found=leaked)
                if secrets:  # the warning comes from code, so it's there every time
                    answer = f"{guardrails.secret_notice(secrets)}\n\n{answer}"
            history.append({"role": "assistant", "content": answer})
            return _finish(ctx, answer, "handed_off" if ctx.handed_off else "answered")

        history.append({"role": "assistant", "content": reply["content"] or None, "tool_calls": [
            {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}}
            for c in reply["tool_calls"]]})
        had = len(ctx.skills)
        for call in reply["tool_calls"]:
            result = _run_tool(ctx, available, call, step)
            history.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
        if len(ctx.skills) > had:  # use_skill: the skill's lines join her instructions for the next call
            new = skill_text(ctx.skills[had:], customer)
            system += new
            trace.span("context", "skill", skills=ctx.skills[had:], added_chars=len(new))

    trace.span("guardrail", "max_steps", limit=switches.max_steps, action="stopped the loop")
    history.append({"role": "assistant", "content": FALLBACK})
    return _finish(ctx, FALLBACK, "max_steps")


def _run_tool(ctx: Context, available: dict, call: dict, step: int) -> dict:
    name = call["name"]
    started = ctx.trace.clock()
    try:
        args = json.loads(call["arguments"] or "{}")
    except json.JSONDecodeError:
        args, result = {}, {"error": "arguments were not valid JSON; try again"}
    else:
        if name not in available:
            result = {"error": f"unknown tool {name}"}
        else:
            try:
                result = available[name][0](ctx, **args)
            except TypeError as exc:  # model passed wrong argument names
                result = {"error": f"bad arguments: {exc}"}
    ctx.trace.span("tool", name, started, step=step, arguments=args, result=result)
    return result


def _opens(links: list[dict]) -> str:
    """The shop page the chat opens by itself: the one link show_page was asked to open. Two or more is
    unclear, so then none opens and the buttons stay."""
    asked = [l["url"] for l in links if l.get("open")]
    return asked[0] if len(asked) == 1 else ""


def _named(answer: str, words: list[str]) -> bool:
    """Does the answer name this? Any of its words will do: "your kettle" names the Gooseneck Electric Kettle."""
    return bool(set(words) & set(knowledge.tokenize(answer)))


def _names(product: str) -> set[str]:
    """How an answer may name a product: in full, or without its size ("the cast iron skillet") or its pack
    ("the stoneware mugs")."""
    full = product.lower()
    bare = re.sub(r"\s*\(.*\)$", "", re.sub(r"^[\d.]+-(inch|quart)\s+", "", full))
    return {full, re.sub(r"\s*\(.*\)$", "", full), re.sub(r"^[\d.]+-(inch|quart)\s+", "", full), bare}


def extras(answer: str, links: list[dict], products: list[dict], sources: list[dict]) -> dict:
    """What the chat draws under an answer: its sources, product cards and buttons, and the one page it opens.
    The trace simulator (workshop/trace_sim.py) calls this too, so its replies show what the store's chat shows."""
    # A Track button the order tools added by themselves stays only if the answer is about that order, so a pan
    # return doesn't end with the kettle's tracking. A button show_page was asked for always stays.
    links = [l for l in links if not l.get("about") or _named(answer, l["about"])]
    # The product pages behind the answer: the ones search_products found that the answer names.
    # The model often writes a curly apostrophe ("chef’s knife") where the catalog has a straight one.
    said = answer.lower().replace("*", "").replace("\u2019", "'")
    products = [p for p in products if any(n in said for n in _names(p["title"]))][:4]
    return {
        "sources": [{"title": s["title"], "section": s["section"], "url": s["url"]} for s in sources],
        "products": [dict(p) for p in products],  # title and url, plus what the chat's product card shows
        "links": [{"title": l["title"], "url": l["url"]} for l in links],
        "opens": _opens(links),
    }


def _finish(ctx: Context, answer: str, outcome: str) -> dict:
    data = ctx.trace.finish(answer, outcome)
    return {
        "answer": answer,
        **extras(answer, ctx.links, ctx.products, ctx.sources),
        "handed_off": ctx.handed_off,
        "outcome": outcome,
        "trace_id": ctx.trace.id,
        "tools_called": data["tools_called"],
        "tokens": data["input_tokens"] + data["output_tokens"],
        "duration_ms": data["duration_ms"],
    }
