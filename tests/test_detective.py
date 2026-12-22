"""Trace Detective (/tools/detective, workshop/detective.py): a free game where you read the trace behind each complaint
about Penny, find the span that caused it and say where the fix goes. It plays in the browser (web/tools/detective.js);
these tests check the page, what search engines read, and that every case's facts hold in the store's own data: its
orders, rules, help articles and tools."""
import hashlib
import html
import json
import re

import yaml
from fastapi.testclient import TestClient

import seo
import server
from agent import tools
from agent.config import ROOT
from workshop import detective

TOOLS = ROOT / "web" / "tools"
JS = (TOOLS / "detective.js").read_text(encoding="utf-8")
client = TestClient(server.app)
ORDERS = {o["id"]: o for o in json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]}
CASE = {c["id"]: c for c in detective.CASES}


def _page() -> str:
    r = client.get(detective.PATH)
    assert r.status_code == 200
    return r.text


def _game() -> dict:
    return json.loads(re.search(r'<script id="td-data" type="application/json">(.*?)</script>', _page(), re.S).group(1))


def _text(c: dict) -> str:
    return " ".join([c["note"], c["ask"], c["why"], c["fix_why"]] + [s[4] for s in c["spans"]])


def test_the_page_is_public_with_its_faq_and_structured_data():
    page = _page()
    assert f"<title>{detective.TITLE} | " in page and page.count("<h1") == 1 and "<h1>Trace Detective</h1>" in page
    assert len(detective.DESCRIPTION) <= 160 and len(detective.TITLE) <= 60
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    found = [x for b in blocks for x in (b if isinstance(b, list) else b.get("@graph", [b]))]
    kinds = {x["@type"]: x for x in found}
    app = kinds["WebApplication"]
    assert app["applicationCategory"] == "GameApplication" and app["isAccessibleForFree"] is True
    assert app["offers"]["price"] == "0" and app["url"].endswith("/tools/detective")
    assert [q["name"] for q in kinds["FAQPage"]["mainEntity"]] == [q for q, _ in detective.FAQ]
    assert [i["name"] for i in kinds["BreadcrumbList"]["itemListElement"]] == ["Home", "Playground", "Trace Detective"]
    for q, a in detective.FAQ:
        assert f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" in page  # open, as on the other tools
    assert not re.search(r"\{[A-Z]+\}", page), "a field in detective.html was left unfilled"
    assert "<noscript>" in page, "without JavaScript the page says the game needs it"


def test_the_top_nav_marks_tools_as_here():
    bar = _page().split('<nav aria-label="Site">', 1)[1].split("</nav>", 1)[0]
    assert re.findall(r"aria-current", bar) == ["aria-current"] and '<a href="/tools" aria-current="page">Playground</a>' in bar


def test_search_engines_and_ai_assistants_can_find_it():
    assert "/tools/detective</loc>" in client.get("/sitemap.xml").text
    assert "/tools/detective.md): " in client.get("/llms.txt").text
    assert 'href="/tools/detective"' in client.get("/tools").text


def test_units_8_and_9_end_on_a_row_to_the_game():  # UAT row 684
    for unit in ("trace", "errors"):
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        assert 'tool: { href: "/tools/detective", label: "Play it in Trace Detective" },' in src, unit


def test_the_game_data_the_page_carries_matches_the_cases():
    g = _game()
    assert (g["clock"], g["wrong_cost"], g["sharp"]) == (detective.CLOCK, detective.WRONG_COST, detective.SHARP)
    assert set(g["fixes"]) == {"code", "prompt", "articles"}
    assert [c["id"] for c in g["cases"]] == [c["id"] for c in detective.CASES] and len(g["cases"]) == 7
    for c in g["cases"]:
        spans = c["spans"]
        assert 1 <= c["culprit"] <= len(spans), c["id"]
        assert c["fix"] in g["fixes"], c["id"]
        assert c["total"] == sum(s["ms"] for s in spans) and spans[0]["start"] == 0
        assert all(b["start"] == a["start"] + a["ms"] for a, b in zip(spans, spans[1:])), c["id"]
        assert {s["kind"] for s in spans} <= {"context", "llm", "tool", "guardrail", "error"}, c["id"]
        assert client.get(c["art"]).status_code == 200, c["art"]
    # Each answer is used, so no single guess wins the game.
    assert {c["fix"] for c in detective.CASES} == {"code", "prompt", "articles"}


def test_a_red_span_is_not_always_the_cause_and_the_cause_is_not_always_red():
    # The FAQ says so (an error the agent recovers from caused nothing), and the cases must teach it both ways.
    red_but_innocent = [c["id"] for c in detective.CASES if any(not s[3] for i, s in enumerate(c["spans"], 1) if i != c["culprit"])]
    green_culprit = [c["id"] for c in detective.CASES if c["spans"][c["culprit"] - 1][3]]
    assert "today" in red_but_innocent and len(green_culprit) >= 3


def test_the_end_lessons_come_from_the_run():  # UAT row 684
    # Each result keeps the span and the fix you got wrong, and the end's lessons are drawn from them; a run saved
    # before the picks were still draws (the lessons the cases teach).
    assert "spans: [...S.wrong1], fixes: [...S.wrong2]" in JS and "taught(R)" in JS
    assert "(r.spans || [])" in JS and "(r.fixes || [])" in JS
    # A red span you picked is named with the first sentence of the case's why, so that sentence must say why the red
    # one wasn't the cause.
    for c in detective.CASES:
        if any(not s[3] for i, s in enumerate(c["spans"], 1) if i != c["culprit"]):
            first = re.split(r"(?<=\.) ", c["why"])[0]
            assert re.search(r"timeout", first), (c["id"], first)


def test_the_orders_in_the_cases_are_the_stores_own():
    by_name = {"Maya": "CP-1001", "Jordan": "CP-1002", "Sam": "CP-1003"}
    for who, oid in by_name.items():
        assert ORDERS[oid]["customer_id"] == f"cust_{who.lower()}"
    maya, jordan, sam = ORDERS["CP-1001"], ORDERS["CP-1002"], ORDERS["CP-1003"]
    assert maya["item"] == "Gooseneck Electric Kettle" and "delivered 12 days ago" in _text(CASE["holiday"])
    assert maya["delivered_days_ago"] == 12
    assert jordan["item"] == "12-inch cast iron skillet" and f"${jordan['total']:.0f}" in _text(CASE["credit"])
    assert jordan["delivered_days_ago"] == 45 and "delivered 45 days ago" in _text(CASE["credit"])
    assert sam["item"] == "Stand Mixer" and sam["purchased_from"] == "Amazon Marketplace"
    assert f"${sam['total']:.0f}" in _text(CASE["email"]) and "Amazon Marketplace" in _text(CASE["email"])
    # The typo case looks up letter O's: the order it meant is Jordan's, and the typed one doesn't exist.
    assert "CP-1OO2" in CASE["typo"]["ask"] and "CP-1OO2" not in ORDERS and CASE["typo"]["who"] == "Jordan"


def test_the_rules_in_the_cases_are_the_stores_own():
    biz = yaml.safe_load((ROOT / "business.yaml").read_text(encoding="utf-8"))
    limit = biz["credits"]["auto_approve_up_to"]
    assert f"over ${limit}" in CASE["credit"]["note"] and f"over ${limit}" in CASE["credit"]["fix_why"]
    days = biz["returns"]["window_days"]
    assert f"says {days}" in CASE["holiday"]["note"] and f"{days}-day rule" in CASE["holiday"]["fix_why"]
    assert "5-10 business days after we receive it" in biz["returns"]["how"]
    assert "5-10 business days after we receive it" in _text(CASE["today"])
    # Penny has no email tool, so the promise in the email case is one no tool could keep.
    assert not any("email" in n for n in _schemas())


def _schemas() -> dict:
    return {n: spec for table in (tools.KNOWLEDGE_TOOLS, tools.ACTION_TOOLS, tools.SKILL_TOOLS) for n, (_, spec) in table.items()}


def test_the_tools_the_traces_name_are_pennys_with_their_real_arguments():
    schemas = _schemas()
    for c in detective.CASES:
        for kind, name, *_ in c["spans"]:
            if kind == "tool":
                assert name in schemas, f"{c['id']}: {name} isn't one of Penny's tools"
        for call, args in re.findall(r"`(\w+)\(([^`]*)\)`", _text(c)):
            props = schemas[call]["function"]["parameters"]["properties"]
            assert set(re.findall(r"(\w+):", args)) <= set(props), f"{c['id']}: {call}({args})"


def test_the_kettle_guide_really_has_no_answer_and_the_bench_is_real():
    guide = (ROOT / "data" / "articles" / "gooseneck-kettle-guide.md").read_text(encoding="utf-8").lower()
    for part in ("light", "boil-dry", "keep-warm", "descale"):
        assert part in guide, part  # what the case says the guide covers
    assert not re.search(r"(switch|turn|shut)s? (itself )?off (when|once|after) (it|the water) boils|auto(matic)?[- ]?(shut|off)", guide)
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
    items = products if isinstance(products, list) else products.get("products", products)
    assert any(p.get("name") == "Oak dining bench" for p in items)


def test_it_links_lessons_and_posts_that_exist():
    from tests.test_blog import lesson_ids
    units = seo.core_units()
    for href, name, _ in detective.COURSE:
        key, anchor = href.removeprefix("/learn/").split("#")
        assert anchor in lesson_ids(key), href
        n, _ = units[key]
        assert name.startswith(f"Unit {n}, lesson "), f"{href} is in Unit {n}"
        page = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
        assert re.search(rf'id: "{anchor}", short: "\S+ {re.escape(name.split(": ", 1)[1])}"', page), f"{href}: the lesson's name"
    slugs = {p["slug"] for p in seo.posts()}
    assert set(detective.POSTS) <= slugs
    page = _page()
    for s in detective.POSTS:
        assert f'href="/blog/{s}">{html.escape(seo.post(s)["title"])}</a>' in page
    assert f'href="{seo.REPO}/blob/main/web/tools/detective.js"' in page and 'href="/tools"' in page
    # The end screen's lessons are real lessons too.
    for key, anchor in re.findall(r'href="/learn/(\w+)#(\w+)"', JS):
        assert anchor in lesson_ids(key), f"/learn/{key}#{anchor}"


def test_the_page_assets_are_served_and_versioned_by_content():
    page = _page()
    for name in ("detective.js", "games.css", "detective.css"):
        url = re.search(rf'/static/tools/{re.escape(name)}\?v=(\w+)', page)
        assert url and url.group(1) == hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]
        assert client.get(url.group(0)).status_code == 200


def test_the_game_reads_its_numbers_from_the_page_not_its_own_copy():
    # The clock, the cost of a wrong answer, the bonus and the ranks live in detective.py (the FAQ quotes them); the
    # script takes them from the page's data, so the two can't disagree.
    for k in ("clock", "wrong_cost", "sharp", "ranks", "fixes"):
        assert f"D.{k}" in JS, k
    assert 'getElementById("td-data")' in JS and "localStorage" in JS
