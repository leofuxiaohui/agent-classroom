"""Each customer's name only ever means its own record in the CRM, in every unit.

The course has four customers (data/orders.json): Riley Park is you on the store; Maya, Jordan and Sam are others. A
student meets them across 20 units, so a name that switches products ("Sam bought a kettle" in one unit, Sam's mugs in
the next) makes them wonder whose order it is. A lesson about someone the CRM doesn't have says "a customer".
Who's who on the store (web/whoswho.js, data in workshop/story.py) shows the four on the course map, in the story.
"""
import json
import re
from pathlib import Path

import yaml

from workshop import story

ROOT = Path(__file__).resolve().parent.parent
CRM = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
ORDERS = {o["id"]: o for o in CRM["orders"]}
PEOPLE = {c["id"]: c for c in CRM["customers"]}
WINDOW = yaml.safe_load((ROOT / "business.yaml").read_text(encoding="utf-8"))["returns"]["window_days"]
LEARN = sorted((ROOT / "web" / "learn").glob("*.html"))


def test_whos_who_is_the_whole_crm_in_order_with_riley_first():
    assert [c["id"] for c in story.WHOS_WHO] == [c["id"] for c in CRM["customers"]]
    assert story.WHOS_WHO[0]["id"] == "cust_you" and story.WHOS_WHO[0].get("you") and PEOPLE["cust_you"].get("you")
    assert sum(1 for c in story.WHOS_WHO if c.get("you")) == 1


def test_each_card_names_its_own_record_and_every_order():
    for c in story.WHOS_WHO:
        assert c["name"] == PEOPLE[c["id"]]["name"]
        assert sorted(c["orders"]) == sorted(o for o, r in ORDERS.items() if r["customer_id"] == c["id"]), c["name"]
        assert (ROOT / "web" / "art" / c["art"]).exists(), c["art"]


def test_each_line_says_what_the_orders_say():
    line = {c["id"]: c["line"] for c in story.WHOS_WHO}
    riley, maya, jordan, sam = (line[k] for k in ("cust_you", "cust_maya", "cust_jordan", "cust_sam"))
    assert "pan" in riley and ORDERS["CP-1006"]["status"] == "delivered"
    assert "kettle on its way" in riley and ORDERS["CP-1007"]["status"] == "shipped"
    assert ORDERS["CP-1007"]["variant"].lower() in riley and ORDERS["CP-1001"]["variant"].split()[-1].lower() in maya
    assert "kettle, delivered" in maya and ORDERS["CP-1001"]["status"] == "delivered"
    assert "napkins on the way" in maya and ORDERS["CP-1004"]["status"] == "shipped"
    days = ORDERS["CP-1002"]["delivered_days_ago"]
    assert f"delivered {days} days ago" in jordan and f"past the {WINDOW}-day" in jordan and days > WINDOW
    assert "Amazon" in sam and ORDERS["CP-1003"]["purchased_from"].startswith("Amazon")
    assert "final-sale mugs" in sam and ORDERS["CP-1005"]["final_sale"]


# What each customer owns, by the words a lesson would use. A sentence that names one customer and a product only
# someone else owns hands them another customer's order. "pan" is left out: Jordan's skillet is a pan too.
OWNS = {"Riley": {"kettle"}, "Maya": {"kettle", "napkin"}, "Jordan": {"skillet", "cast iron"}, "Sam": {"mixer", "mug"}}
PRODUCTS = {"kettle", "napkin", "skillet", "cast iron", "mixer", "mug", "air fryer", "blender", "dutch oven", "knife"}


def sentences(text):
    text = re.sub(r"<[^>]+>|\$\{[^}]*\}", " ", text)
    return re.split(r"(?<=[.!?”\"])\s+|\n|\",\s*\"|`,", text)


def test_no_lesson_gives_a_customer_someone_elses_product():
    bad = []
    for path in LEARN:
        for s in sentences(path.read_text(encoding="utf-8")):
            names = [n for n in OWNS if re.search(rf"\b{n}\b", s)]
            if len(names) != 1:
                continue
            low = s.lower()
            # Shopping for something new is fine ("asks which knife to buy"); owning it is not.
            wrong = [p for p in PRODUCTS - OWNS[names[0]] if p in low and not re.search(rf"(buy|shop for|which) (a |the )?{p}", low)]
            if wrong:
                bad.append(f"{path.stem}: {names[0]} with {wrong}: {s.strip()[:140]}")
    assert not bad, "\n".join(bad)


def test_whos_who_shows_on_your_progress_only():
    # The story on Your progress has the card (the course map's, until UAT row 615); no unit draws it (Unit 2's Intro
    # used to, and didn't need to).
    assert "whosWho(" not in (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    assert "whosWho(" in (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    assert "whosWho" not in (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert not any("whoswho" in p.read_text(encoding="utf-8") for p in LEARN)


def test_the_pages_carry_the_data():
    from fastapi.testclient import TestClient

    import server
    c = TestClient(server.app)
    course, unit = c.get("/you").text, c.get("/learn/memory").text
    assert "whoswho.js" in course and all(w["line"] in course for w in story.WHOS_WHO)
    assert "whoswho.js" not in unit and not any(w["line"] in unit for w in story.WHOS_WHO)


def test_the_date_check_uses_jordans_real_order():
    # Guardrails' check sets a chat claim against the order's date: the customer and the days are Jordan's skillet's.
    g = (ROOT / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
    m = re.search(r"Signed in as (\w+), you type “it arrived 3 days ago”, but the order says (\d+)", g)
    assert m and m.group(1) == "Jordan" and int(m.group(2)) == ORDERS["CP-1002"]["delivered_days_ago"]


def test_rileys_kettle_is_never_in_use():
    # CP-1007 hasn't arrived, so no lesson has Riley using it (a blinking light, descaling).
    assert ORDERS["CP-1007"]["status"] != "delivered"
    for path in LEARN:
        t = path.read_text(encoding="utf-8")
        assert not re.search(r"Riley's (kettle light|question\" *>?.{0,40}descale)", t), path.stem
        assert "Riley's kettle light" not in t and 'aria-label="Riley\'s question"' not in t, path.stem
