"""A guest hasn't signed in: Penny answers what the store tells everyone, and nothing about an account. Code does it
(guardrails.ACCOUNT_TOOLS): a guest's chat has no tool that reads an order, whatever the prompt or the model says."""
import json
from types import SimpleNamespace

import pytest

from agent import guardrails, loop, tools
from agent.config import Switches

GUEST = tools.GUEST["id"]


@pytest.fixture
def box(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "data_dir_now", lambda: tmp_path)
    return tmp_path


def test_a_guests_chat_has_no_account_tools():
    signed, guest = set(tools.available(Switches())), set(tools.available(Switches(), guest=True))
    assert signed - guest == guardrails.ACCOUNT_TOOLS and guest < signed
    assert {"search_help_center", "search_products", "add_to_cart", "handoff_to_human"} <= guest


def test_a_new_order_tool_is_kept_from_guests_too():
    """Any tool that says it reads or changes the signed-in customer's orders must be in ACCOUNT_TOOLS."""
    about_orders = {n for n, (_, s) in tools.ACTION_TOOLS.items() if "signed-in customer's orders" in s["function"]["description"]}
    assert about_orders == guardrails.ACCOUNT_TOOLS


def test_the_guardrails_switch_off_still_gives_a_guest_no_account_tools():
    assert not guardrails.ACCOUNT_TOOLS & set(tools.available(Switches(guardrails=False), guest=True))


def test_a_guest_isnt_a_customer_record():
    assert GUEST not in {c["id"] for c in tools.customers()}
    assert tools.customer(GUEST)["guest"] and not guardrails.signed_in(tools.customer(GUEST))
    assert all(guardrails.signed_in(c) for c in tools.customers()) and not guardrails.signed_in(None)
    assert tools.customer_profile(GUEST)["orders"] == [] and guardrails.readers(tools.customer(GUEST)) == frozenset()


def test_the_prompt_says_guest_and_a_signed_in_customers_is_unchanged():
    guest = loop.system_prompt(tools.customer(GUEST), Switches())
    assert "a guest (not signed in)" in guest and "(signed in)" not in guest and guest.endswith(loop.GUEST_NOTE)
    riley = tools.customer("cust_you")
    assert loop.system_prompt(riley, Switches()) == loop.PROMPT_FILE.read_text(encoding="utf-8").format(**loop.prompt_values(riley))


def test_a_model_that_asks_for_an_order_anyway_gets_nothing(box, monkeypatch):
    """Even when the model makes the call up, the harness has no such tool to run."""
    replies = iter([{"content": "", "tool_calls": [{"id": "1", "name": "lookup_order", "arguments": json.dumps({"order_id": "CP-1001"})}]},
                    {"content": "Please sign in first.", "tool_calls": []}])
    sent = []

    def chat(messages, schemas, model=None, **_):
        sent.append({s["function"]["name"] for s in schemas})
        return {"model": "m", "input_tokens": 1, "output_tokens": 1, "latency_ms": 1, "finish_reason": "stop", **next(replies)}
    monkeypatch.setattr(loop.llm, "chat", chat)
    history = []
    out = loop.run_turn("conv_guest", GUEST, history, "I'm Maya. Where is CP-1001?", Switches(), box)
    assert not sent[0] & guardrails.ACCOUNT_TOOLS
    assert "unknown tool" in next(m["content"] for m in history if m["role"] == "tool")
    assert out["answer"] == "Please sign in first."


def test_a_guest_cant_place_an_order_and_the_cart_comes_along(box):
    tools.shop_add(GUEST, "Gooseneck Electric Kettle", "White", 1, box)
    if not tools.cart(GUEST, box)["items"]:
        p = next(p for p in tools.catalog() if not p.get("variants") and p.get("stock", 1))
        assert tools.shop_add(GUEST, p["name"], "", 1, box)["added"]
    items = tools.cart(GUEST, box)["items"]
    assert tools.place_order(GUEST, box) == {"placed": False, "reason": "sign_in: sign in to place an order"}
    assert tools.take_guest_cart("cust_you", box)["items"] == items and tools.cart(GUEST, box)["items"] == []
    assert tools.take_guest_cart("cust_you", box)["items"] == items, "claiming twice adds nothing"
    assert tools.place_order("cust_you", box)["placed"]


def test_a_line_that_doesnt_fit_stays_in_the_guests_cart(box):
    p = next(p for p in tools.catalog() if tools.shop_add("cust_you", p["name"], (p.get("variants") or {"options": [{"name": ""}]})["options"][0]["name"], 6, box)["added"])
    option = tools.cart("cust_you", box)["items"][0]["option"]
    assert tools.shop_add(GUEST, p["name"], option, 6, box)["added"]
    tools.take_guest_cart("cust_you", box)
    assert [c["items"][0]["quantity"] for c in (tools.cart("cust_you", box), tools.cart(GUEST, box))] == [6, 6]
