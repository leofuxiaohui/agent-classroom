"""The Orders page's "Reset Riley's store" box and scripts/reset_demo.py: one reset (agent/demo.py) that puts the demo
store back to how the course starts, with no restart, and never touches what the student learned. No model calls."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import conversations, demo, helpdesk, loop, tools
from agent.config import Switches
from agent.trace import Trace

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


def _riley(tmp_path):
    return loop.Context("c", "cust_you", Switches(), Trace("c", "cust_you", "", {}, "test"), [], tmp_path)


def _order_ids(api):
    return [o["id"] for o in api.get("/api/orders", params={"customer_id": "cust_you"}).json()["orders"]]


def test_the_reset_puts_rileys_store_back_without_a_restart(api, tmp_path):
    riley = _riley(tmp_path)
    shipped = _order_ids(api)
    assert sorted(shipped) == ["CP-1006", "CP-1007"]  # the pan to return, the kettle on its way
    # Use the store: a return on the pan, an order at the checkout, a mug in the cart, a hand-off and a chat.
    assert tools.start_return(riley, "CP-1006")["started"]
    tools.add_to_cart(riley, "gooseneck kettle", "white")
    assert api.post("/api/checkout", json={"customer_id": "cust_you"}).json()["placed"]
    tools.add_to_cart(riley, "stoneware mugs")
    helpdesk.create("c", "cust_you", "Wants a person", "CP-1006", False, "", [])
    conversations.start("c", "cust_you")["history"].append({"role": "user", "content": "hi"})
    conversations.save()
    assert len(_order_ids(api)) == 3 and tools.cart("cust_you")["items"] and tools.returns("cust_you")

    r = api.post("/api/demo/reset").json()
    assert {"carts.json", "placed_orders.json", "returns.jsonl", "helpdesk.json", "conversations.json"} <= set(r["removed"])

    assert sorted(_order_ids(api)) == shipped  # the order system's own orders stay
    assert tools.cart("cust_you")["items"] == [] and tools.returns("cust_you") == []
    profile = api.get("/api/orders", params={"customer_id": "cust_you"}).json()
    pan = next(o for o in profile["orders"] if o["id"] == "CP-1006")
    assert pan["returnable"] and not pan["return_started"]  # the pan can be returned again
    assert helpdesk.active_for("c") is None
    assert conversations.get("c") is None  # forgotten in memory too: no restart needed


def test_the_reset_never_touches_traces_labels_or_evals(api, tmp_path):
    keep = [tmp_path / "traces" / "t.jsonl", tmp_path / "labels.json", tmp_path / "results" / "run.json"]
    for path in keep:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}", encoding="utf-8")
    api.post("/api/demo/reset")
    assert all(path.exists() for path in keep)
    assert all(path.parent == tmp_path for path in demo.files())  # only the store's own files, in its data folder


def test_a_reset_with_nothing_to_clear_is_fine(api):
    assert api.post("/api/demo/reset").json() == {"removed": []}


def test_the_orders_page_asks_first_and_the_chat_starts_fresh():
    page = (ROOT / "web" / "cart.js").read_text(encoding="utf-8")
    assert "Clear my demo orders" not in page  # the old link only cleared checkout orders
    for words in ("Want a clean slate?", "Reset ${first}'s store?", "Yes, reset", "Cancel", "Your lessons and XP stay",
                  "store is back to the start"):
        assert words in page
    assert "/api/demo/reset" in page and 'startsWith("cl.chat.")' in page  # the browser's copy of the chat goes too
    assert "p.you ?" in page  # only under your own orders, not when you test as Maya
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'addEventListener("demo-reset", greet)' in widget


def test_the_terminal_reset_is_the_same_reset():
    script = (ROOT / "scripts" / "reset_demo.py").read_text(encoding="utf-8")
    assert "demo.reset()" in script and "unlink" in script.split("--traces\" in sys.argv")[1]
    names = {path.name for path in demo.files()}
    assert {tools.CART_FILE, tools.PLACED_FILE} <= names  # the old script left the cart and checkout orders behind
    assert json.loads((ROOT / "data" / "helpdesk.seed.json").read_text(encoding="utf-8"))["tickets"]  # the desk restarts from these
