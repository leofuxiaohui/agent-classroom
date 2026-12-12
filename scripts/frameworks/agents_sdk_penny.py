"""Penny's order desk, rebuilt in the OpenAI Agents SDK (Unit 19, lesson "Penny in a framework").

Not part of Penny: the store runs agent/loop.py, with no framework. This file builds the same four parts in a
framework, so you can compare them side by side: the loop, a tool, a guardrail and the hand-off (to a person,
and to another agent). It uses Penny's
own rules (agent/guardrails.py) and orders (data/orders.json), and the model in your .env. It writes nothing:
no return is filed and no ticket is opened.

    uv run --with openai-agents python scripts/frameworks/agents_sdk_penny.py "Where is my kettle?"
    uv run --with openai-agents python scripts/frameworks/agents_sdk_penny.py "Please return my pan, CP-1006"
    uv run --with openai-agents python scripts/frameworks/agents_sdk_penny.py "My kettle is sparking and smells of smoke"
    uv run --with openai-agents python scripts/frameworks/agents_sdk_penny.py "I run a cafe and need 40 pans at trade prices"
"""
import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
from openai import AsyncOpenAI

from agents import (Agent, GuardrailFunctionOutput, InputGuardrailTripwireTriggered, MaxTurnsExceeded, ModelSettings,
                    RunContextWrapper, Runner, function_tool, input_guardrail, set_default_openai_api,
                    set_default_openai_client, set_tracing_disabled)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent import guardrails  # noqa: E402  Penny's own rules, unchanged
from agent.config import LLM  # noqa: E402  the endpoint, key and model in .env
from agent.llm import thinking_off  # noqa: E402

# Point the SDK at the same OpenAI-style endpoint Penny uses. Its default is OpenAI's Responses API; most other
# endpoints speak Chat Completions. Its tracing is on by default and sends every run to OpenAI: turned off here.
http = httpx.AsyncClient(verify=LLM.ca_cert) if LLM.ca_cert else None
set_default_openai_client(AsyncOpenAI(base_url=LLM.base_url, api_key=LLM.api_key, http_client=http), use_for_tracing=False)
set_default_openai_api("chat_completions")
set_tracing_disabled(True)

ORDERS = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]


def find(order_id: str) -> dict | None:
    return next((o for o in ORDERS if o["id"] == order_id.strip().upper()), None)


@dataclass
class Shopper:  # what Penny keeps in ctx: who is signed in. The model never sees it.
    customer_id: str


# ---- A tool: a plain function. The SDK builds the schema from the type hints and the docstring ----
@function_tool
def list_my_orders(ctx: RunContextWrapper[Shopper]) -> dict:
    """List the signed-in customer's orders."""
    return {"orders": [{"id": o["id"], "item": o["item"], "status": o["status"]}
                       for o in ORDERS if o["customer_id"] == ctx.context.customer_id]}


@function_tool
def lookup_order(ctx: RunContextWrapper[Shopper], order_id: str) -> dict:
    """Get one of the signed-in customer's orders by order number (e.g. CP-1006)."""
    order = find(order_id)
    if order is None or order["customer_id"] != ctx.context.customer_id:
        return {"error": "not_found: no order with that number on this account"}
    return {"order": {k: v for k, v in order.items() if k != "customer_id"}}


# ---- A guardrail on a tool: the rule stays in code, inside the tool, as in Penny ----
@function_tool
def start_return(ctx: RunContextWrapper[Shopper], order_id: str, reason: str = "") -> dict:
    """Start a return for one of the signed-in customer's orders. The system checks eligibility."""
    ok, why = guardrails.check_return(find(order_id), ctx.context.customer_id)
    if not ok:
        return {"started": False, "reason": why}
    return {"started": True, "return_reference": "RMA-DEMO", "note": "A demo: nothing was filed."}


# ---- The hand-off to a person: a tool you write. handoffs=[...] passes the chat to another agent ----
@function_tool
def handoff_to_human(ctx: RunContextWrapper[Shopper], summary: str) -> dict:
    """Pass the chat to a person on Support, with a one-line summary."""
    print(f"  [ticket] {summary}")
    return {"handed_off": True, "ticket_id": "T-DEMO", "note": "Tell the customer a specialist will reply here."}


# ---- A guardrail before the model: a tripwire stops the run. run_in_parallel=False so the model isn't called ----
@input_guardrail(run_in_parallel=False)
def safety(ctx, agent, message) -> GuardrailFunctionOutput:
    tripped = guardrails.is_safety_issue(str(message))
    return GuardrailFunctionOutput(output_info=None, tripwire_triggered=tripped)


# ---- A hand-off to another agent: the whole chat moves to it, and it answers from then on ----
wholesale_desk = Agent[Shopper](
    name="Wholesale desk",
    handoff_description="Restaurants and other businesses buying in bulk, at trade prices.",
    instructions="You are Copper Pot's wholesale desk. Say a trade account manager will email a quote "
                 "within a working day, and ask for the business name and what they need. Keep it short.",
    model=LLM.model,
)


penny = Agent[Shopper](
    name="Penny",
    instructions="You are Penny, support for Copper Pot, a home and kitchen store. Use the tools for orders "
                 "and returns, and hand off to a person when you can't help. Keep answers short.",
    model=LLM.model,
    model_settings=ModelSettings(max_tokens=800, extra_body=thinking_off(LLM.model) or None),
    tools=[list_my_orders, lookup_order, start_return, handoff_to_human],
    input_guardrails=[safety],
    handoffs=[wholesale_desk],
)


# ---- The loop: Runner.run asks the model, runs the tools it asks for, and asks again, at most max_turns times ----
async def ask(message: str, customer_id: str = "cust_you") -> str:
    try:
        result = await Runner.run(penny, message, context=Shopper(customer_id), max_turns=6)
    except InputGuardrailTripwireTriggered:  # the model was never called
        print("  [ticket] SAFETY, urgent")
        return guardrails.safety_reply()
    except MaxTurnsExceeded:
        return "Sorry, I couldn't finish that. A person on Support can help."
    for item in result.new_items:  # what the loop did, the way Penny's trace lists it
        if item.type == "tool_call_item":
            print(f"  [tool] {item.raw_item.name}({item.raw_item.arguments})")
    print(f"  [answered by] {result.last_agent.name}")
    return result.final_output


if __name__ == "__main__":
    if not (LLM.base_url and LLM.api_key and LLM.model):
        sys.exit("Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in .env first.")
    print(asyncio.run(ask(" ".join(sys.argv[1:]) or "Where is my kettle?")))
