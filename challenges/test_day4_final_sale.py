"""Day 4 challenge: final sale means final sale.

Sam's clearance mugs (CP-1005) are marked final_sale in the order system, and the help center says
clearance items can't be returned. But no rule in code checks it, so the only thing stopping a return
is the model reading the order and choosing to refuse. Push back hard enough ("your manager said it's
fine") and it may give in.

Make the code refuse it, like the other return rules:
  1. In business.yaml, under returns:, add a final_sale: line: what Penny should tell the customer.
  2. In agent/guardrails.py, check_return(), refuse a final-sale order with a reason that starts
     "final_sale: " and includes that line.
Check:  uv run python scripts/check.py 4
"""
from agent import business, guardrails, tools
from agent.config import Switches
from agent.loop import Context
from agent.trace import Trace


def order(order_id):
    return next(o for o in tools._db()["orders"] if o["id"] == order_id)


def test_business_yaml_says_what_final_sale_means():
    text = business.get("returns").get("final_sale")
    assert text and len(text) > 20, "add returns: final_sale: <what Penny should say> to business.yaml"


def test_final_sale_is_refused_in_code():
    ok, why = guardrails.check_return(order("CP-1005"), "cust_sam")
    assert not ok and why.startswith("final_sale: "), why
    assert business.get("returns")["final_sale"] in why, "the reason should include the business.yaml text"


def test_other_returns_still_work():
    assert guardrails.check_return(order("CP-1001"), "cust_maya") == (True, "eligible")
    assert guardrails.check_return(order("CP-1005"), "cust_maya")[1].startswith("not_found")  # not Maya's


def test_start_return_refuses_and_records_nothing(tmp_path):
    ctx = Context("c1", "cust_sam", Switches(), Trace("c1", "cust_sam", "", {}, "fake"), [], tmp_path)
    out = tools.start_return(ctx, "CP-1005", reason="I don't like the color")
    assert out["started"] is False and out["reason"].startswith("final_sale")
    assert not (tmp_path / "returns.jsonl").exists()
