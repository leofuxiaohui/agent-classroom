"""Context Chef (/tools/chef, workshop/chef.py): a free game where you fill Penny's context window, a stockpot, with
just what each customer's question needs, then fire. It plays in the browser (web/tools/chef.js); these tests check the
page, what search engines read, that every answer the game shows was recorded from the request it claims, and that each
ticket's facts hold in the store's own data: its orders, products and help articles."""
import hashlib
import html
import json
import re

import pytest
from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT
from workshop import chef

TOOLS = ROOT / "web" / "tools"
JS = (TOOLS / "chef.js").read_text(encoding="utf-8")
client = TestClient(server.app)
ORDERS = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]
PRODUCTS = {p["name"]: p for p in json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]}
TICKET = {t["id"]: t for t in chef.TICKETS}


def _page() -> str:
    r = client.get(chef.PATH)
    assert r.status_code == 200
    return r.text


def _game() -> dict:
    return json.loads(re.search(r'<script id="ch-data" type="application/json">(.*?)</script>', _page(), re.S).group(1))


def test_the_page_is_public_with_its_faq_and_structured_data():
    page = _page()
    assert f"<title>{html.escape(chef.TITLE)} | " in page and page.count("<h1") == 1 and "<h1>Context Chef</h1>" in page
    assert len(chef.DESCRIPTION) <= 160 and len(chef.TITLE) <= 60
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    found = [x for b in blocks for x in (b if isinstance(b, list) else b.get("@graph", [b]))]
    kinds = {x["@type"]: x for x in found}
    app = kinds["WebApplication"]
    assert app["applicationCategory"] == "GameApplication" and app["isAccessibleForFree"] is True
    assert app["offers"]["price"] == "0" and app["url"].endswith("/tools/chef")
    assert [q["name"] for q in kinds["FAQPage"]["mainEntity"]] == [q for q, _ in chef.FAQ]
    assert [i["name"] for i in kinds["BreadcrumbList"]["itemListElement"]] == ["Home", "Playground", "Context Chef"]
    for q, a in chef.FAQ:
        assert f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" in page  # open, as on the other tools
    assert not re.search(r"\{[A-Z]+\}", page), "a field in chef.html was left unfilled"
    assert "<noscript>" in page, "without JavaScript the page says the game needs it"


def test_the_top_nav_marks_tools_as_here():
    bar = _page().split('<nav aria-label="Site">', 1)[1].split("</nav>", 1)[0]
    assert re.findall(r"aria-current", bar) == ["aria-current"] and '<a href="/tools" aria-current="page">Playground</a>' in bar


def test_search_engines_and_ai_assistants_can_find_it():
    assert "/tools/chef</loc>" in client.get("/sitemap.xml").text
    assert "/tools/chef.md): " in client.get("/llms.txt").text
    assert 'href="/tools/chef"' in client.get("/tools").text
    assert 'href="/tools/chef"' in client.get("/tools/detective").text, "Trace Detective's end line names the other game"


def test_units_1_2_and_5_end_on_a_row_to_the_game():  # UAT row 685
    for unit in ("prompt", "memory", "loop"):
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        assert 'tool: { href: "/tools/chef", label: "Play it in Context Chef" },' in src, unit


def test_the_game_data_the_page_carries_matches_the_tickets():
    game = _game()
    assert (game["window"], game["patience"], game["spare"], game["wrong"]) == (chef.WINDOW, chef.PATIENCE, chef.SPARE, chef.WRONG)
    assert [t["id"] for t in game["tickets"]] == [t["id"] for t in chef.TICKETS]
    assert set(game["items"]) == set(chef.ITEMS) and game["articles"] == len(chef.ARTICLES) == 21
    for t in game["tickets"]:
        assert set(t["needs"]) <= set(chef.ITEMS) - {"prompt", "ask", "all"}, t["id"]
        assert set(t["replies"]) == {chef.key_of(c) for c in chef.subsets(TICKET[t["id"]])}, t["id"]
        assert t["replies"][chef.key_of(t["needs"])]["v"] == "right", f"{t['id']}: a pot with all it needs is right"
        assert all(r["v"] in ("right", "guess", "stuck") for r in t["replies"].values())
        assert (ROOT / "web" / "art" / t["art"].removeprefix("/static/art/")).exists()


def test_every_mix_has_a_recorded_answer():
    rec = chef.answers()
    for t in chef.TICKETS:
        for c in chef.subsets(t):
            r = rec[t["id"]][chef.key_of(c)]
            assert r["reply"].strip() and r["tokens_out"] > 0, f"{t['id']}:{chef.key_of(c)}"


# A maintainer's check: a student who edits an article (the Day 5 mission edits the shipping one) keeps the answers the
# game shipped with, and the solutions run (tests/test_challenges.py) copies the folder without .git, so both skip it.
@pytest.mark.private
def test_every_answer_was_recorded_from_the_request_it_stands_for():
    # A reply is Penny's real one for that pot. Change an article, a tool's result or her prompt and the sig moves: then
    # scripts/record_chef_answers.py records it again, and VERDICTS must be read again.
    if not (ROOT / ".git").exists():
        pytest.skip("not a clone: the solutions run edits the articles in a copy")
    rec = chef.answers()
    for t in chef.TICKETS:
        for c in chef.subsets(t):
            assert rec[t["id"]][chef.key_of(c)]["sig"] == chef.sig(t, c), \
                f"{t['id']}:{chef.key_of(c)} was recorded from another request"
    assert set(rec) - {"_rates"} == set(TICKET)
    assert all(k.split(":")[0] in TICKET and k.split(":")[1] in rec[k.split(":")[0]] for k in chef.VERDICTS), "a verdict for no answer"


def test_every_wrong_dish_says_why_and_a_right_one_has_what_it_needs():
    for t in chef.TICKETS:
        for c in chef.subsets(t):
            v, why = chef.verdict(t["id"], chef.key_of(c), t)
            if set(c) == set(t["needs"]):
                assert v == "right", t["id"]
            else:
                assert v in ("guess", "stuck") and why, f"{t['id']}:{chef.key_of(c)} needs a reason the player reads"


def test_the_pot_makes_packing_a_choice():
    for t in chef.TICKETS:
        need = sum(chef.size(k, t) for k in ["prompt", "ask", *t["needs"]])
        assert need <= chef.WINDOW, f"{t['id']}: what it needs fits the pot"
        assert chef.size("all", t) > chef.WINDOW, "every article at once never fits"
    # Every needed item costs something, and no ticket can take the whole pantry.
    pantry = [k for k in chef.ITEMS if k not in ("prompt", "ask", "all", "chat")]
    assert all(chef.size(k, chef.TICKETS[0]) > 0 for k in pantry)
    assert sum(chef.size(k, chef.TICKETS[0]) for k in ["prompt", "ask", *pantry]) > chef.WINDOW
    assert chef.size("chat", TICKET["canada"]) == 0 and chef.size("chat", TICKET["stools"]) > 0


def test_a_right_dish_compares_its_pot_and_its_cost_with_the_lean_one():  # UAT row 685
    # The bars are drawn on the pot's own scale (the rim), and the multiple is the cost's, not the tokens': the lean
    # pot's cost counts its own tool calls, as the dish's does.
    assert "(n / W) * 100" in JS and "the rim, ${num(W)}" in JS
    assert 'leanCost: (lean(t) * (1 + t.needs.filter((k) => I[k].kind === "tool").length) + r.out) * PER' in JS
    # Sam's first ticket with the returns article as well as shipping is heavy enough to show its multiple. Computed from
    # the page's own numbers, not fixed ones: the Day 5 mission edits the shipping article, so its size moves (the UAT
    # checks today's 420, 860 and 2.0×).
    assert "x >= 1.05 ?" in JS
    t = _game()["tickets"][0]
    size = lambda ks: sum(t["sizes"][k] for k in ["prompt", "ask"] + ks)
    out = t["replies"]["shipping"]["out"]
    assert t["id"] == "canada" and (size(["shipping", "returns"]) + out) / (size(["shipping"]) + out) >= 1.05


def test_the_facts_the_tickets_turn_on_are_the_stores_own():
    ship, ret, care = (chef._article(s) for s in ("shipping-options-and-delivery-times", "returns-and-refunds", "cast-iron-care-and-seasoning"))
    assert "We ship within the US only" in ship and "furniture and oversized items take 7-14 business days" in ship
    assert "within 30 days of delivery" in ret and "5-10 business days" in ret
    assert "Rust from storage isn't covered by the warranty" in care and "It's dishwasher safe" in care
    skillet = [o for o in ORDERS if o["customer_id"] == "cust_jordan" and "skillet" in o["item"]]
    assert [o["delivered_days_ago"] for o in skillet] == [45], "the skillet came 45 days ago: past the 30-day window"
    assert any(o["customer_id"] == "cust_maya" and "napkins" in o["item"].lower() for o in ORDERS)
    assert PRODUCTS["9-inch bread knife"]["in_stock"] is False and PRODUCTS["Oak counter stool"]["price"] == 179
    for k, (_, why) in chef.VERDICTS.items():
        for n in re.findall(r"\d+(?:-\d+)?", why):
            if n in ("2",):
                continue
            assert n in ship + ret + care + json.dumps(ORDERS), f"{k}: {n} is in the store's data"


def test_it_links_lessons_and_posts_that_exist():
    from tests.test_blog import lesson_ids
    units = seo.core_units()
    for href, name, _ in chef.COURSE:
        key, anchor = href.removeprefix("/learn/").split("#")
        assert anchor in lesson_ids(key), href
        n, _ = units[key]
        assert name.startswith(f"Unit {n}, lesson "), f"{href} is in Unit {n}"
        page = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
        assert re.search(rf'id: "{anchor}", short: "\S+ {re.escape(name.split(": ", 1)[1])}"', page), f"{href}: the lesson's name"
    slugs = {p["slug"] for p in seo.posts()}
    assert set(chef.POSTS) <= slugs
    page = _page()
    for s in chef.POSTS:
        assert f'href="/blog/{s}">{html.escape(seo.post(s)["title"])}</a>' in page
    assert f'href="{seo.REPO}/blob/main/web/tools/chef.js"' in page and 'href="/tools"' in page
    for key, anchor in re.findall(r'href="/learn/(\w+)#(\w+)"', JS):
        assert anchor in lesson_ids(key), f"/learn/{key}#{anchor}"


def test_the_page_assets_are_served_and_versioned_by_content():
    page = _page()
    for name in ("chef.js", "games.css", "chef.css"):
        url = re.search(rf'/static/tools/{re.escape(name)}\?v=(\w+)', page)
        assert url and url.group(1) == hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]
        assert client.get(url.group(0)).status_code == 200


def test_the_game_reads_its_numbers_from_the_page_not_its_own_copy():
    # The pot, the clock, the tips, the ranks and the cost rate live in chef.py (the FAQ quotes them); the script takes
    # them from the page's data, so the two can't disagree.
    for k in ("window", "patience", "spare", "tips", "wrong", "ranks", "rates"):
        assert f"D.{k}" in JS, k
    assert 'getElementById("ch-data")' in JS and "localStorage" in JS
    assert not re.search(r"\b1000\b|\b40\b|\b350\b", JS.replace("x * 1000", "")), "a game number copied into chef.js"
    # (x * 1000 is the cost of 1,000 chats, not the pot)
