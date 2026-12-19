"""Unit connect's tool runner (/api/learn/run) reads the student's own copy of the store, as Penny's chat does.
On the hosted site it read the shipped data: a student who put 3 kettles in the cart saw an empty one there."""
import shutil

from fastapi.testclient import TestClient

import server
from agent import tools


def test_the_tool_runner_reads_your_own_cart(tmp_path, monkeypatch):
    mine = tmp_path / "data"
    shutil.copytree(tools.DATA_DIR, mine, ignore=shutil.ignore_patterns("visitors", "sandbox", "mine", "vectors", "articles", "carts.json"))
    monkeypatch.setattr(tools, "data_dir_now", lambda: mine)  # what hosted.own() hands back for a visitor
    tools.shop_add("cust_you", "Gooseneck Electric Kettle", "Matte black", 3, data_dir=mine)
    api = TestClient(server.app)
    cart = api.post("/api/learn/run", json={"name": "view_cart", "customer_id": "cust_you", "arguments": {}}).json()["result"]
    assert [(i["product"], i["quantity"]) for i in cart["items"]] == [("Gooseneck Electric Kettle", 3)]
