"""Unit 2's Across chats ends with a sketch of a long-term memory read into a new chat (web/learn/memory.html, keeper).

The sort says what to remember; the sketch shows the Remember pile saved and read in as message 1 of a new chat, and
what goes wrong once a Look it up fact (the kettle's status) is saved too. It must stay a sketch (Penny keeps no
memory), match the sort, and match the store's data. Run: uv run pytest -q tests/test_memory_sketch.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "web" / "learn" / "memory.html").read_text(encoding="utf-8")
KEEPER = HTML[HTML.index("  function keeper(el) {"):HTML.index("  Lesson.start({")]


def test_the_sketch_is_the_third_try_it_after_the_sort_and_the_lookup():
    across = HTML[HTML.index('{ id: "across"'):]
    rec, sort, mem = (across.index(f'id="{i}"') for i in ("ac-rec", "ac-sort", "ac-mem"))
    assert sort < rec < mem
    assert 'keeper(el.querySelector("#ac-mem"))' in HTML


def test_it_says_its_a_sketch_and_penny_keeps_no_memory():
    assert "A sketch: ${esc(bot)} keeps no memory across chats today." in KEEPER
    assert "keeper" not in (ROOT / "agent" / "loop.py").read_text(encoding="utf-8")


def test_what_it_saves_is_the_sorts_remember_pile_and_the_stale_fact_is_a_look_it_up_one():
    facts = re.findall(r'\{ text: "([^"]+)", answer: (\d)', HTML)
    remember = [t for t, a in facts if a == "0"]
    lookup = [t for t, a in facts if a == "1"]
    saved = re.search(r"const SAVED = \[([^\]]+)\]", KEEPER).group(1)
    assert "induction stove" in saved and "email" in saved
    assert any("induction stove" in t for t in remember) and any("email" in t for t in remember)
    assert 'STALE = "kettle CP-1007 is in transit"' in KEEPER
    assert any("CP-1007" in t and "in transit" in t for t in lookup), "the saved status is one the sort says to look up"


def test_no_card_number_in_the_sketch():
    # The sort already puts the card number in Forget; the sketch's lesson is a different one: saved copies go stale.
    assert "card" not in KEEPER.lower()


def test_the_pan_reply_matches_the_catalog():
    products = {p["name"]: p for p in json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]}
    nonstick, iron = products["12-inch nonstick frying pan"], products["12-inch cast iron skillet"]
    assert "Not induction" in nonstick["specs"]["Works on"]
    assert "induction" in iron["specs"]["Works on"] and iron["price"] == 65.0
    assert "skip the 12-inch nonstick: it doesn't work on induction. The 12-inch cast iron skillet ($65) does." in KEEPER


def test_the_kettle_is_rileys_white_kettle_on_its_way():
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]
    o = next(x for x in orders if x["id"] == "CP-1007")
    assert o["customer_id"] == "cust_you" and o["item"] == "Gooseneck Electric Kettle" and o["variant"] == "White"
    assert o["status"] == "shipped"  # in transit today; the sketch is two weeks on, when it has arrived
    assert "CP-1007 Gooseneck Electric Kettle (White): delivered 12 days ago" in KEEPER


def test_the_saved_status_answer_is_marked_wrong_and_the_lookup_answer_right():
    assert '"Not yet: your kettle, CP-1007, is still in transit." }, 3, "wrong: delivered 12 days ago", "ac-wrong"' in KEEPER
    assert 'name: "list_my_orders"' in KEEPER and '"added by the code"' in KEEPER
    assert 'class="bad">✗ The saved copy is two weeks old.' in KEEPER


def test_each_saved_fact_has_a_chat_that_uses_it():
    # Induction picks the pan; email decides how Riley hears about the refund. A saved fact no reply uses teaches
    # "save everything", when every saved fact rides along in every call.
    assert '<button type="button" data-q="refund"' in KEEPER
    assert 'refund: "Let me know when my pan refund goes through."' in KEEPER
    assert "When the refund for your 10-inch carbon steel pan goes through, I'll email you, not text." in KEEPER
    assert 'class="ok">✓ Riley never said “email” in this chat.' in KEEPER
    assert "email" not in re.search(r'refund: "([^"]+)"', KEEPER).group(1)


def test_the_refund_is_for_rileys_carbon_steel_pan():
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]
    o = next(x for x in orders if x["id"] == "CP-1006")
    assert o["customer_id"] == "cust_you" and "carbon steel pan" in o["item"].lower() and "10-inch" in o["item"]
