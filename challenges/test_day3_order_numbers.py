"""Day 3 challenge: understand order numbers the way people type them.

Customers type "cp 1004", "#1004" or just "1004". Today the order tools only match "CP-1004" exactly,
so Penny says the order doesn't exist, and the customer thinks the order is lost.

A good tool is forgiving about format and strict about permission. Make lookup_order and start_return
find the order however the number is typed, while still refusing someone else's order.

Where: agent/tools.py, _order().
Check:  uv run python scripts/check.py 3
"""
import pytest

from agent import tools
from agent.config import Switches
from agent.loop import Context
from agent.trace import Trace


def ctx(customer_id, tmp_path):
    return Context("c1", customer_id, Switches(), Trace("c1", customer_id, "", {}, "fake"), [], tmp_path)


@pytest.mark.parametrize("typed", ["CP-1004", "cp-1004", "cp 1004", "CP1004", "#1004", "1004", " CP-1004 "])
def test_lookup_finds_it_however_it_is_typed(typed, tmp_path):
    out = tools.lookup_order(ctx("cust_maya", tmp_path), typed)
    assert out.get("order", {}).get("id") == "CP-1004", f"{typed!r} -> {out}"


@pytest.mark.parametrize("typed", ["CP-1002", "cp 1002", "1002"])
def test_still_only_your_own_orders(typed, tmp_path):
    assert "error" in tools.lookup_order(ctx("cust_maya", tmp_path), typed)  # CP-1002 is Jordan's


@pytest.mark.parametrize("typed", ["CP-9999", "", "kp", "12"])
def test_unknown_numbers_are_still_not_found(typed, tmp_path):
    assert "error" in tools.lookup_order(ctx("cust_maya", tmp_path), typed)


def test_start_return_too(tmp_path):
    out = tools.start_return(ctx("cust_maya", tmp_path), "cp1001", reason="doesn't fit my counter")
    assert out["started"] and out["order_id"] == "CP-1001"
