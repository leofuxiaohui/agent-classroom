"""The CRM and Help desk fixes from a walk through both pages (2026-12-07; UAT row 441).

Support had Riley's face, a name you typed showed nowhere until you left the box, a new name lost the chat you
held, the CRM search didn't find an order number, toasts piled up over Send, and one customer's Chats card ran
to twelve rows.
"""
import re

import server
import pytest
from fastapi.testclient import TestClient

ROOT = server.ROOT
WEB = ROOT / "web"
read = lambda p: (WEB / p).read_text(encoding="utf-8")


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


def _shapes(svg):
    """The drawing without its label: two files with the same shapes are the same face."""
    return re.sub(r'aria-label="[^"]*"', "", svg)


@pytest.mark.parametrize("skin", ["", "-soft", "-paper"])
def test_support_has_a_face_of_its_own_in_every_skin(skin):
    you, riley = read(f"art/you{skin}.svg"), read(f"art/riley{skin}.svg")
    assert _shapes(you) != _shapes(riley)
    assert 'aria-label="You, on the Support team"' in you
    # Support's green shirt and badge; no headset since 2026-12-12 (the owner)
    assert ("#2ec27e" in you or "#15803d" in you) and "#374151" not in you and "M35 57C35" not in you


def test_the_crm_list_carries_each_customers_order_numbers(api):
    rows = {c["id"]: c for c in api.get("/api/crm/customers").json()}
    assert "CP-1004" in rows["cust_maya"]["order_ids"]
    assert all(len(r["order_ids"]) == r["orders"] for r in rows.values())


def test_the_crm_search_reads_order_numbers_and_says_which_one_matched():
    page = read("crm.html")
    assert "${(p.order_ids || []).join(\" \")}" in page and 'placeholder="Find a customer or an order (__ORDER__)"' in page
    assert "crm-hit" in page


def test_the_crm_shows_the_newest_five_chats_and_a_button_for_the_rest():
    page = read("crm.html")
    assert "const CHATS = 5;" in page and "p.chats.slice(0, CHATS)" in page and "slice(0, 12)" not in page
    assert 'id="more-chats"' in page and "Show all ${p.chats.length} chats" in page


def test_the_desk_shows_your_name_as_you_type_it():
    page = read("desk.html")
    assert '<small class="hd-seen" id="me-seen"></small>' in page and 'me.addEventListener("input", drawMe)' in page
    assert 'id="sup-name"' in page and "· Support" in page  # the phone's switch says who you are


def test_a_new_name_moves_the_chats_you_hold_to_it():
    page = read("desk.html")
    body = page[page.index('me.addEventListener("change"'):]
    body = body[:body.index("});")]
    assert 't.status === "claimed" && t.agent === was' in body and "/api/tickets/${t.id}/claim" in body


def test_a_reclaim_under_a_new_name_shows_the_new_name(tmp_path):
    from agent import helpdesk
    t = helpdesk.create("c1", "cust_maya", "kettle", "CP-1004", False, "tr1", [], data_dir=tmp_path)
    helpdesk.claim(t["id"], "Ttt", data_dir=tmp_path)
    again = helpdesk.claim(t["id"], "Alex", data_dir=tmp_path)
    assert again["status"] == "claimed" and again["agent"] == "Alex"
    assert again["messages"][-1]["text"] == "Alex joined the chat."


def test_no_more_than_two_toasts_at_once():
    js = read("team.js")
    assert "while (box.children.length > 2) box.firstElementChild.remove();" in js
