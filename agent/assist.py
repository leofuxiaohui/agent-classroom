"""Agent assist: Penny drafts a reply for the person on the Help desk, and the person sends it (or doesn't).

This is the other way to use an agent in support. Penny doesn't answer the customer here: it writes a
draft that a person reads, edits and sends. The person is the guardrail, so the draft never goes out
on its own: draft_reply() only returns text, and nothing here touches the ticket.

One model call per draft, recorded as a trace with source "desk" (the Traces page, "Help desk").
"""
from . import guardrails, llm
from .config import LLM
from .trace import Trace

PROMPT = """You are {assistant}, the AI assistant at {store}. A customer's chat was handed to {agent}, a person on the
Support team. Write {agent}'s next message to {first}. {agent} will read it, may change it, then send it.

- Write only the message, as {agent}, in the first person. 1 to 4 short sentences, warm and plain.
- Use only the facts below. Never promise a refund or a return the return verdict doesn't allow; say what
  you'll check instead.
- Don't repeat questions the customer already answered.

Customer: {name} ({email})
Your hand-off summary: {summary}
Their orders, with the return verdict the store's code gives:
{orders}"""


def _orders(profile: dict) -> str:
    rows = []
    for o in profile.get("orders", []):
        when = f", delivered {o['delivered_days_ago']} days ago" if o.get("delivered_days_ago") is not None else ""
        verdict = "can be returned" if o["returnable"] else f"no return ({o['return_note']})"
        rows.append(f"- {o['id']} {o['item']}, ${o['total']:.2f}, {o['status']}{when}: {verdict}")
    return "\n".join(rows) or "- none"


def chat_so_far(ticket: dict, assistant: str) -> list[dict]:
    """The whole chat as the model reads it: the part with Penny, then the part with the person."""
    first = ticket["customer_name"].split()[0] if ticket.get("customer_name") else "Customer"
    lines = [f"{first}: {m['content']}" if m["role"] == "user" else f"{assistant}: {m['content']}"
             for m in ticket["transcript"] if m.get("content")]
    lines.append("(handed off to Support)")
    for m in ticket["messages"]:
        who = {"customer": first, "agent": ticket.get("agent") or "Support"}.get(m["from"])
        lines.append(f"{who}: {m['text']}" if who else f"({m['text']})")
    return [{"role": "user", "content": "The chat so far:\n\n" + "\n".join(lines) + f"\n\nWrite {ticket.get('agent') or 'Support'}'s next message."}]


def draft_reply(ticket: dict, profile: dict, store: str, assistant: str, switches: dict, model: str = "") -> dict:
    """A draft of the person's next reply. Returns {"draft", "trace_id"}. Raises if the model call fails or
    comes back empty or cut off, so the desk never shows half a sentence as a draft."""
    agent = ticket.get("agent") or "Support"
    system = PROMPT.format(assistant=assistant, store=store, agent=agent, first=profile["name"].split()[0],
                           name=profile["name"], email=profile.get("email", ""), summary=ticket["summary"],
                           orders=_orders(profile))
    messages = [{"role": "system", "content": system}, *chat_so_far({**ticket, "customer_name": profile["name"]}, assistant)]
    trace = Trace(ticket["conversation_id"], ticket["customer_id"], f"(draft a reply for {agent} on {ticket['id']})",
                  switches, model or LLM.model, source="desk")
    started = trace.clock()
    try:
        # think=False: a model that thinks first can spend the whole budget thinking and write nothing.
        reply = llm.chat(messages, None, model, max_tokens=600, think=False)
    except Exception as exc:
        trace.span("error", "llm", started, step=1, error=f"{type(exc).__name__}: {exc}"[:500])
        trace.finish("", "llm_error")
        raise
    trace.span("llm", "call 1", started, step=1, model=reply["model"], input_tokens=reply["input_tokens"], output_tokens=reply["output_tokens"],
               latency_ms=reply["latency_ms"], finish_reason=reply["finish_reason"], text=reply["content"][:2000],
               tool_requests=[])
    if not reply["content"].strip() or reply["finish_reason"] == "length":  # empty or cut off: not a draft
        trace.finish(reply["content"], "no_draft")
        raise RuntimeError(f"no usable draft (finish_reason {reply['finish_reason']})")
    draft, found = guardrails.redact_secrets(reply["content"].strip())  # same rule as Penny's own answers
    if found:
        trace.span("guardrail", "redact_output", found=found)
    trace.finish(draft, "draft")
    return {"draft": draft, "trace_id": trace.id}
