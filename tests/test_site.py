"""The site around the agent: saved chats, the Help desk's customer panel, the Traces page's list,
the store's website, the CRM with tracking, and which pages carry the chat widget. No model calls."""
import html
import json
import os
import re
import time
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import server
from agent import business, conversations, helpdesk, knowledge, llm, tools, trace
from workshop import coach

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


@pytest.fixture
def model(monkeypatch):
    def chat(messages, tools=None, model=""):
        return {"model": "fake", "content": "Hello from the fake model.", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)


# ---- saved chats --------------------------------------------------------------

def test_a_chat_is_saved_to_disk_and_survives_a_restart(api, model, tmp_path):
    r = api.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya"}).json()
    saved = json.loads((tmp_path / "conversations.json").read_text(encoding="utf-8"))
    assert saved[r["conversation_id"]]["customer_id"] == "cust_maya"
    assert [m["role"] for m in saved[r["conversation_id"]]["history"]][:1] == ["user"]

    conversations._loaded.clear()  # what a server restart does: nothing in memory
    convo = conversations.get(r["conversation_id"])
    assert convo is not None and convo["history"][0]["content"] == "hi"


def test_saved_chats_keep_only_the_newest(tmp_path, monkeypatch):
    monkeypatch.setattr(conversations, "KEEP", 3)
    for i in range(5):
        conversations.start(f"conv_{i}", "cust_maya")
    conversations.save()
    assert list(json.loads((tmp_path / "conversations.json").read_text(encoding="utf-8"))) == ["conv_2", "conv_3", "conv_4"]


# ---- the Help desk's customer panel -------------------------------------------------

def test_profile_shows_each_order_with_the_return_verdict_the_code_gives(api):
    p = api.get("/api/customers/cust_maya/profile").json()
    assert p["name"] == "Maya Chen" and p["email"]
    by_id = {o["id"]: o for o in p["orders"]}
    assert by_id["CP-1001"]["returnable"] is True
    assert by_id["CP-1004"]["returnable"] is False and by_id["CP-1004"]["return_note"].startswith("not_delivered")


def test_profile_flags_other_sellers_and_old_orders(api):
    sam = {o["id"]: o for o in api.get("/api/customers/cust_sam/profile").json()["orders"]}
    assert sam["CP-1003"]["own_channel"] is False and sam["CP-1003"]["return_note"].startswith("third_party")
    jordan = api.get("/api/customers/cust_jordan/profile").json()["orders"]
    assert jordan[0]["return_note"].startswith("outside_window")


def test_profile_of_an_unknown_customer_is_404(api):
    assert api.get("/api/customers/cust_nobody/profile").status_code == 404


# ---- the Traces page and the pages ------------------------------------------------------

def test_traces_carry_the_conversation_so_the_traces_page_can_group_them(api, model):
    cid = api.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya"}).json()["conversation_id"]
    api.post("/api/chat", json={"message": "and again", "customer_id": "cust_maya", "conversation_id": cid})
    rows = api.get("/api/traces").json()
    assert [r["conversation_id"] for r in rows] == [cid, cid]
    assert all(r["started_at"] for r in rows)  # the Traces page shows it in local time


def test_the_chat_is_on_the_website_and_the_agent_pages_test_bench(api):
    # Penny lives on the store's website. In the course she shows up only on the Agent page's test bench, so she
    # isn't mistaken for Kai, the coach; Traces and Monitor say where to find her instead.
    slug = server.knowledge.load_articles()[0]["slug"]
    has_widget = {path: "widget.js" in api.get(path).text
                  for path in ["/shop", f"/articles/{slug}", "/agent", "/traces", "/monitor", "/desk", "/crm", "/review",
                               "/scorecard", "/learn/prompt"]}
    assert has_widget == {"/shop": True, f"/articles/{slug}": True, "/agent": True, "/traces": False, "/monitor": False,
                          "/desk": True, "/crm": False, "/review": False, "/scorecard": False,  # the desk: the phone's You / Support switch
                          "/learn/prompt": False}  # a lesson makes its own model calls; its Check bar sits where the chat button would


def test_the_old_lab_address_goes_to_traces(api):
    r = api.get("/lab", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/traces"


def test_the_help_desk_page_names_the_assistant(api):
    page = api.get("/desk").text
    assert "</i>Help desk</h1>" in page and "__ASSISTANT" not in page
    assert 'window.ASSISTANT = "Penny"' in page and "team.js" in page
    assert "hand it back to Penny." in page and "Draft with Penny</b>" in page


def test_the_crm_and_the_help_desk_share_one_order_card_and_one_set_of_words(api):
    """web/team.js: the order card, a ticket's three states and toasts, so the two pages never disagree."""
    for path in ["/crm", "/desk"]:
        assert "team.js" in api.get(path).text, path
    team = (server.ROOT / "web" / "team.js").read_text(encoding="utf-8")
    assert "} Waiting" in team and "} With" in team and "} Back with" in team and "Alex" not in team
    for name in ["crm.html", "desk.html"]:
        code = (server.ROOT / "web" / name).read_text(encoding="utf-8")
        assert "orderCard(" in code and "alert(" not in code, name


def test_riley_park_is_marked_as_you_the_same_way_on_the_crm_and_the_help_desk():
    """The student is Riley Park on the store: one "This is you" pill, its own style, not a ticket state's green."""
    for name in ["crm.html", "desk.html"]:
        code = (server.ROOT / "web" / name).read_text(encoding="utf-8")
        assert '<span class="pill you">${icon("user")} This is you</span>' in code, name
        assert "you, on the store" not in code and 'pill claimed">you<' not in code, name
    assert "In this workshop you shop as" in (server.ROOT / "web" / "crm.html").read_text(encoding="utf-8")
    assert ".pill.you {" in (server.ROOT / "web" / "style.css").read_text(encoding="utf-8")


# ---- the website ----------------------------------------------------------------------

def test_the_sidebar_groups_the_pages_and_only_the_website_carries_the_store_name(api):
    home, agent = api.get("/shop").text, api.get("/agent").text
    groups = ["The business", "Build", "Pilot", "Launch", "Grow", "Watch", "You"]
    assert [home.index(f"<h2>{g}</h2>") for g in groups] == sorted(home.index(f"<h2>{g}</h2>") for g in groups)
    order = [">Website<", ">CRM<", ">Help desk<", ">LLM &amp; prompt<", ">Memory<", ">Knowledge<", ">Tools<", ">Loop<", ">Guardrails<", ">Agent<", ">Traces<"]
    assert [home.index(x) for x in order] == sorted(home.index(x) for x in order)
    assert '<span class="side-n">1</span>LLM &amp; prompt' in home and '<span class="side-n">7</span>Agent' in home
    assert "<title>Home · Copper Pot</title>" in home and 'aria-current="page">Website<small>Copper Pot</small>' in home
    assert f"<title>{server.seo.UNIT_TITLES['agent']} · {server.APP_NAME}</title>" in agent and 'aria-current="page" data-lesson="agent" data-core="all"><span class="side-n">7</span>Agent' in agent


def test_every_page_draws_people_with_the_same_faces(api):
    """One face() for a person on every page; no page makes its own initials circle."""
    for path in ["/shop", "/agent", "/traces", "/desk", "/crm", "/review", "/scorecard"]:
        assert "faces.js" in api.get(path).text, path
    for name in ["desk.html", "crm.html", "widget.js"]:
        code = (server.ROOT / "web" / name).read_text(encoding="utf-8")
        assert "face(" in code and "hd-av" not in code and "cl-av" not in code and "Alex" not in code, name
    for c in tools.customers():
        assert (server.ROOT / "web" / "art" / f"{c['name'].split()[0].lower()}.svg").is_file(), c["name"]
    assert (server.ROOT / "web" / "art" / "you.svg").is_file() and (server.ROOT / "web" / "art" / "penny.svg").is_file()


def test_the_store_has_its_own_logo_not_the_assistants_face(api):
    head = api.get("/shop").text.split("</header>")[0]
    assert "/static/art/shop/logo.svg" in head and "penny.svg" not in head


def test_the_landing_page_says_what_the_course_is_and_lets_you_try_penny(api):
    """/ is the course's front door: no sidebar, tabs or chat bubble, a way into the course and a chat with
    the real Penny. The store itself is at /shop."""
    page = api.get("/").text
    assert 'class="side"' not in page and 'class="tabs"' not in page and "widget.js" not in page
    assert 'href="/units"' in page and 'id="try"' in page
    raw = page.split("window.LANDING = ", 1)[1].split(";</script>", 1)[0]
    data = json.loads(raw)
    nav = dict(server.NAV)
    assert len(data["units"]) == sum(len(nav[g]) for g in server.UNIT_GROUPS) == 25
    assert [u["n"] for u in data["units"]] == list(range(25)) and data["units"][0]["group"] == "plan"
    assert {u["group"] for u in data["units"]} == {"plan", "build", "run", "launch", "grow"}
    assert "run" not in data  # the recorded run is on the Agent page, not here
    assert data["customer"] in {c["id"] for c in tools.customers()} and len(data["ask"]) == 3
    assert "</" not in raw  # the data can't close the script tag early
    assert api.get("/shop").status_code == 200


def _scripted(monkeypatch, replies):
    """The model, replaced: each call gives the next reply in the list (a tool call or an answer)."""
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(1)
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **replies[len(calls) - 1]}
    monkeypatch.setattr(llm, "chat", chat)


def _call(name, **args):
    return {"tool_calls": [{"id": f"call_{name}", "name": name, "arguments": json.dumps(args)}], "finish_reason": "tool_calls"}


def test_a_landing_chat_has_a_riley_of_its_own(api, monkeypatch, tmp_path):
    """Every landing visitor is Riley. What Penny does in a landing chat stays in that chat's sandbox: the next
    visitor, the store, the CRM and the Help desk never see it, and she keeps answering after a hand-off."""
    _scripted(monkeypatch, [_call("start_return", order_id="CP-1006", reason="broken"), {"content": "Started."},
                            _call("add_to_cart", product="10-inch carbon steel pan"), {"content": "Added."},
                            _call("handoff_to_human", summary="wants a person"), {"content": "A teammate will follow up."},
                            {"content": "Here are some gifts."}])
    landing = {"customer_id": "cust_you", "page": "/", "sandbox": True}
    cid = api.post("/api/chat", json={"message": "Return my pan, it's broken.", **landing}).json()["conversation_id"]
    box = server.sandbox_dir(cid)
    assert box == tmp_path / "sandbox" / cid
    assert [r["order_id"] for r in tools._return_rows(box)] == ["CP-1006"]
    assert tools._order(SimpleNamespace(data_dir=box), "CP-1006")["return_started"]  # the same chat sees its return
    api.post("/api/chat", json={"message": "Add the carbon steel pan to my cart.", "conversation_id": cid, **landing})
    assert [i["product"] for i in tools.cart("cust_you", box)["items"]] == ["10-inch carbon steel pan"]
    r = api.post("/api/chat", json={"message": "Can I talk to a person?", "conversation_id": cid, **landing}).json()
    assert r["handed_off"] and helpdesk.list_tickets() == []  # nobody works a sandbox's desk
    r = api.post("/api/chat", json={"message": "What's a good gift?", "conversation_id": cid, **landing}).json()
    assert r["answer"] == "Here are some gifts."  # so Penny keeps the chat instead of "a person will reply here"

    # Riley everywhere else: no return, an empty cart, nothing on the desk.
    assert not (tmp_path / "returns.jsonl").exists() and tools.cart("cust_you")["items"] == []
    assert not tools._order(SimpleNamespace(data_dir=tools.DATA_DIR), "CP-1006")["return_started"]
    assert api.get("/api/crm/customers/cust_you").json()["returns"] == []
    assert not tools._return_rows(server.sandbox_dir("conv_00000000"))  # the next visitor's chat starts clean


def test_a_landing_sandbox_is_named_only_by_ids_the_server_makes(api, model, tmp_path):
    for bad in ("../../escape", "conv_../x", "CONV_ABCDEF12", "conv_abcdef123"):
        r = api.post("/api/chat", json={"message": "hi", "customer_id": "cust_you", "sandbox": True, "conversation_id": bad}).json()
        assert re.fullmatch(r"conv_[0-9a-f]{8}", r["conversation_id"]), bad
    assert sorted(p.name for p in tmp_path.iterdir() if p.is_dir()) == ["sandbox", "traces"]
    assert all(re.fullmatch(r"conv_[0-9a-f]{8}", p.name) for p in (tmp_path / "sandbox").iterdir())


def test_old_landing_sandboxes_are_cleared(api, model, tmp_path):
    old, recent = tmp_path / "sandbox" / "conv_0000000a", tmp_path / "sandbox" / "conv_0000000b"
    for d in (old, recent):
        d.mkdir(parents=True)
        (d / "carts.json").write_text("{}", encoding="utf-8")
    day = server.SANDBOX_DAYS * 86400
    os.utime(old, (time.time() - day - 60,) * 2)
    os.utime(recent, (time.time() - day + 600,) * 2)
    api.post("/api/chat", json={"message": "hi", "customer_id": "cust_you", "sandbox": True})
    assert not old.exists() and recent.exists()


def test_the_landing_chat_runs_in_a_sandbox_and_offers_no_cart_button(api):
    page = api.get("/").text
    assert 'page: "/", sandbox: true' in page
    assert "!/^\\/(cart|checkout)\\b/.test(u)" in page  # her cart is the sandbox's, not the store's cart page
    assert "nothing she does here is saved" in page


def test_a_bench_chat_is_a_test_its_own_sandbox_and_traces(api, monkeypatch, tmp_path):
    """The Agent page's test bench is test mode: what Penny does there stays in that chat's sandbox, its traces say
    source "bench" (so Monitor and Your chats leave them out), and after a hand-off she keeps the chat."""
    _scripted(monkeypatch, [_call("start_return", order_id="CP-1006", reason="broken"), {"content": "Started."},
                            _call("handoff_to_human", summary="wants a person"), {"content": "A teammate will follow up."},
                            {"content": "Still here."}])
    bench = {"customer_id": "cust_you", "page": "/agent", "bench": True}
    r = api.post("/api/chat", json={"message": "Return my pan, it's broken.", **bench}).json()
    cid = r["conversation_id"]
    assert r["trace_id"] and isinstance(r["duration_ms"], int)  # the walk opens this run and shows its time
    assert [x["order_id"] for x in tools._return_rows(server.sandbox_dir(cid))] == ["CP-1006"]
    assert not (tmp_path / "returns.jsonl").exists()  # the store never sees the bench's return
    r = api.post("/api/chat", json={"message": "Can I talk to a person?", "conversation_id": cid, **bench}).json()
    assert r["handed_off"] and r["mode"] == "bot" and helpdesk.list_tickets() == []
    r = api.post("/api/chat", json={"message": "Hello?", "conversation_id": cid, **bench}).json()
    assert r["answer"] == "Still here."
    assert {t["source"] for t in trace.recent(10)} == {"bench"} and trace.recent(10, "chat") == []
    assert api.get("/api/traces").json() == [] and len(api.get("/api/traces?source=bench").json()) == 3
    run = api.get(f"/api/agent/run?trace_id={r['trace_id']}").json()
    assert run["trace"]["source"] == "bench" and not run["recorded"]
    assert api.get("/api/monitor?source=bench").status_code == 200


def test_a_bench_chat_starts_from_a_copy_of_the_store_and_nothing_goes_back(api, monkeypatch, tmp_path):
    """One Penny, two places: a bench chat's sandbox starts from a copy of the tested customer's store (their return,
    cart, placed order and credit), so the bench and the store agree about the same order. Only theirs; not the
    store's chats or tickets. What the bench does never reaches the store, and a later store change waits for New chat."""
    pan = "10-inch carbon steel pan"
    tools.shop_add("cust_you", pan)
    placed = tools.place_order("cust_you")["order"]["id"]
    tools.shop_add("cust_you", pan)
    with open(tmp_path / "returns.jsonl", "w", encoding="utf-8") as f:
        for cust, order in (("cust_you", "CP-1006"), ("cust_maya", "CP-1004")):
            f.write(json.dumps({"ref": "RMA-STORE1", "order_id": order, "customer_id": cust, "reason": "scratch", "at": "x"}) + "\n")
    helpdesk.add_credit("cust_you", "CP-1001", 5, "late", "waiting", conversation_id="conv_store1")
    helpdesk.add_credit("cust_maya", "CP-1004", 5, "late", "waiting")
    helpdesk.create("conv_store1", "cust_you", "Riley's store chat summary", "CP-1006", False, "tr_x", [])
    store = {name: (tmp_path / name).read_text(encoding="utf-8") for name in ("returns.jsonl", "carts.json", "placed_orders.json", "credits.json")}

    seen = []
    replies = [{"content": "Store answer."}, _call("start_return", order_id="CP-1006", reason="scratch"), {"content": "Already started."},
               _call("add_to_cart", product=pan), {"content": "Added."}, {"content": "New chat."}, {"content": "Landing."}]
    def chat(messages, tools=None, model=""):
        seen.append(json.dumps(messages))
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **replies[len(seen) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    r = api.post("/api/chat", json={"message": "A question only the store chat has", "customer_id": "cust_you"}).json()
    assert "store_copied_at" not in r  # the store's own chat has no copy
    bench = {"customer_id": "cust_you", "page": "/agent", "bench": True}
    r = api.post("/api/chat", json={"message": "Return my pan, it has a scratch.", **bench}).json()
    cid, box = r["conversation_id"], tmp_path / "sandbox" / r["conversation_id"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00", r["store_copied_at"])  # the bench header shows it

    # Riley's records came along, so the bench sees the store's return and refuses a second one.
    assert [x["order_id"] for x in tools._return_rows(box)] == ["CP-1006"]
    assert tools._order(SimpleNamespace(data_dir=box), "CP-1006")["return_started"]
    run = json.loads(seen[1])
    assert "A question only the store chat has" not in seen[1] and len([m for m in run if m["role"] == "user"]) == 1  # her own chat
    assert "already" in seen[2].lower() and tools.returns("cust_you") and len(tools._return_rows(box)) == 1
    assert [o["id"] for o in tools._placed(box)] == [placed] and [i["product"] for i in tools.cart("cust_you", box)["items"]] == [pan]
    assert [c["customer_id"] for c in helpdesk.credits(data_dir=box)] == ["cust_you"]
    assert not (box / "helpdesk.json").exists() and not (box / "conversations.json").exists()  # no tickets, no chats

    # Nothing goes back: the bench's cart line stays in its own folder.
    api.post("/api/chat", json={"message": "Add another pan.", "conversation_id": cid, **bench})
    assert tools.cart("cust_you", box)["items"][0]["quantity"] == 2
    assert {name: (tmp_path / name).read_text(encoding="utf-8") for name in store} == store

    # A store change after the copy shows in a New chat, not in this one.
    tools.shop_remove("cust_you", 0)
    assert tools.cart("cust_you", server.sandbox_dir(cid, copy_of="cust_you"))["items"][0]["quantity"] == 2
    r = api.post("/api/chat", json={"message": "Hi", **bench}).json()
    assert r["conversation_id"] != cid and tools.cart("cust_you", tmp_path / "sandbox" / r["conversation_id"])["items"] == []

    # The landing chat still meets Riley as shipped.
    r = api.post("/api/chat", json={"message": "Return my pan.", "customer_id": "cust_you", "page": "/", "sandbox": True}).json()
    land = tmp_path / "sandbox" / r["conversation_id"]
    assert "store_copied_at" not in r and not tools._return_rows(land) and not (land / "store_copy.json").exists()


def test_the_agent_page_walks_your_own_bench_runs():
    """Section 2 is live: example lines go to the bench, each run becomes a pill, and there's no recorded run left."""
    page = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert "Recorded example" not in page and "My latest chat" not in page and "ag-run-pick" not in page
    assert 'addEventListener("bench-chat"' in page and "data-ask=" in page and "data-run=" in page
    assert "/api/agent/run?trace_id=" in page and "alert(" not in page  # a lost trace says so on the page
    assert 'class="bench-mode"' in page and '"the test bench" : "the chat on the Website"' in page
    assert "bench: !!bench" in widget and 'new CustomEvent("bench-chat"' in widget
    # The header's chip says when this chat copied the store (UAT row 370).
    assert 'id="bench-copy"' in page and "data.store_copied_at" in widget and "Copied from the store at" in widget
    assert 'value="bench"' in (ROOT / "web" / "traces.html").read_text(encoding="utf-8")


def test_the_website_shows_the_shop_and_the_help_center(api):
    """The home page has the category tiles, with no prices: a tile opens that category's page."""
    page = api.get("/shop").text
    for c in business.get("shop")["categories"]:
        assert f'href="/shop/{tools.slug(c)}"' in page
    assert "Ask Penny about a product" in page and "$" not in page.split('id="help"')[0]
    assert 'id="help"' in page and "Tracking Your Order" in page


def test_an_article_shows_its_steps_as_a_list(api):
    """The articles often go from "do it yourself:" straight to "1. ...". Each step must show as its own list item,
    not run into the paragraph above, on every article, and the returns steps most of all."""
    page = api.get("/articles/returns-and-refunds").text
    assert "<ol>" in page and "<li>Go to <strong>Account" in page
    for a in knowledge.load_articles():
        for para in re.findall(r"<p>(.*?)</p>", server._article_html(a["body"]), re.S):
            assert not re.search(r"\n\s*(\d+\.|[-*])\s", para), (a["slug"], para[:80])
        assert "chat assistant" not in a["body"], a["slug"]


def test_a_category_page_shows_every_product_in_it(api):
    for c in business.get("shop")["categories"]:
        page = api.get(f"/shop/{tools.slug(c)}").text
        for p in tools.catalog():
            assert (html.escape(p["name"]) in page) == (p["category"] == c), (c, p["name"])
    assert api.get("/shop/blenders").status_code == 404


def test_the_shop_page_and_penny_say_the_same_thing(api):
    """Price, stock per variant, specs and reviews come from one file, so the pages can't disagree with Penny."""
    for p in tools.catalog():
        card, seen = server._product_card(p, "Penny"), tools._product(p)
        assert server._price(seen["price"]) in card and f'title="{html.escape(seen["availability"])}"' in card, p["name"]
        assert f'href="{tools.product_url(p)}"' in card
        page = api.get(tools.product_url(p)).text
        assert server._price(seen["price"]) in page, p["name"]
        for kind, options in seen.get("variants", {}).items():
            for name, stock in options.items():
                assert f"<b>{html.escape(name)}</b> " in page and f">{html.escape(stock)}</span>" in page, (p["name"], name)
        if "variants" not in seen:
            assert html.escape(seen["availability"]) in page, p["name"]
        for k, v in seen.get("specs", {}).items():
            assert f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" in page, (p["name"], k)
        if "reviews" in seen:
            rv = seen["reviews"]
            assert f'<b>{rv["average_stars"]}</b>' in page and f'{rv["review_count"]:,} reviews' in page, p["name"]
            for said in rv.get("reviewers_praise", []) + rv.get("reviewers_complain_about", []):
                assert f"<li>{html.escape(said)}</li>" in page, (p["name"], said)


def test_every_product_has_a_page_and_a_made_up_one_is_404(api):
    for p in tools.catalog():
        assert api.get(tools.product_url(p)).status_code == 200, p["name"]
    assert api.get("/shop/knives/toaster-oven").status_code == 404
    assert api.get("/shop/blenders/chef-s-knife").status_code == 404  # a real product under the wrong category


def test_a_product_page_does_not_list_itself_under_more_like_it(api):
    kettle = next(p for p in tools.catalog() if p["name"] == "Gooseneck Electric Kettle")
    more = api.get(tools.product_url(kettle)).text.split("More in")[1]
    assert "Gooseneck Electric Kettle" not in more and "Stand Mixer" in more


def test_star_counts_add_up_and_swatches_are_colors():
    """The bars on a product page and what Penny says ("331 gave 5 stars") come from reviews.stars,
    so they must add up to the review count and give the average."""
    import re
    for p in tools.catalog():
        r = p.get("reviews")
        if r and r.get("stars"):
            assert sum(r["stars"].values()) == r["count"], p["name"]
            assert round(sum(int(n) * k for n, k in r["stars"].items()) / r["count"], 1) == r["average"], p["name"]
        for o in (p.get("variants") or {}).get("options", []):
            assert "swatch" not in o or re.fullmatch(r"#[0-9a-fA-F]{6}", o["swatch"]), (p["name"], o["name"])


def test_shop_pictures_and_guides_exist():
    slugs = {a["slug"] for a in knowledge.load_articles()}
    products = tools.catalog()
    for name in [business.get("shop")["hero"]["image"]] + [p["image"] for p in products if p.get("image")]:
        assert (server.ROOT / "web" / "art" / "shop" / name).is_file(), name
    assert {p["guide"] for p in products if p.get("guide")} <= slugs
    assert set(business.get("shop")["categories"]) == {p["category"] for p in products}


def test_catalog_prices_match_what_customers_paid():
    """The catalog and the order system must agree. Clearance orders were sold below the catalog price."""
    prices = {p["name"].lower(): p["price"] for p in tools.catalog()}
    checked = 0
    for o in tools._db()["orders"]:
        if o["item"].lower() in prices and not o["final_sale"]:
            assert o["total"] == prices[o["item"].lower()], o["id"]
            checked += 1
    assert checked >= 3


# ---- what Penny sees of the catalog ---------------------------------------------------------

def test_penny_finds_a_product_with_its_price_and_stock():
    found = tools.search_products(None, "how much is the cast iron skillet?")["products"]
    assert found[0]["name"] == "12-inch cast iron skillet" and found[0]["price"] == 65.0
    assert found[0]["availability"] == "In stock" and found[0]["care_guide"] == "/articles/cast-iron-care-and-seasoning"


def test_penny_hears_when_something_is_out_of_stock():
    mixer = tools.search_products(None, "stand mixer")["products"][0]
    assert mixer["availability"].startswith("Out of stock") and "2 weeks" in mixer["availability"]


def test_penny_hears_stock_for_each_color_not_just_the_product():
    """The kettle is in stock, but not in copper: "in stock" must never be said of the wrong color."""
    kettle = tools.search_products(None, "is the copper kettle in stock?")["products"][0]
    assert kettle["name"] == "Gooseneck Electric Kettle"
    assert kettle["variants"]["Color"] == {"Matte black": "In stock", "White": "In stock",
                                          "Copper": "Out of stock, back in about 3 weeks"}
    assert kettle["availability"] == "In stock in Matte black, White. Copper: out of stock, back in about 3 weeks."
    assert tools.availability({"variants": {"type": "Color", "options": [{"name": "Red", "in_stock": True}]}}) == "In stock in every color"
    assert tools.stock_words({"in_stock": False, "back_in_weeks": 1}) == "Out of stock, back in about 1 week"


def test_every_variant_has_its_own_stock_and_every_product_one_critical_review():
    for p in tools.catalog():
        if p.get("variants"):
            assert "in_stock" not in p and p["variants"]["type"] and p["variants"]["options"], p["name"]
            assert all("in_stock" in o for o in p["variants"]["options"]), p["name"]
        else:
            assert "in_stock" in p, p["name"]
        r = p["reviews"]
        assert 1 <= r["average"] <= 5 and r["count"] >= len(r["highlights"]) >= 2, p["name"]
        assert any(h["stars"] <= 3 for h in r["highlights"]), f"{p['name']}: give it an honest critical review"


def test_penny_finds_products_by_spec_and_sees_specs_and_reviews():
    found = {p["name"]: p for p in tools.search_products(None, "which pan works on induction?")["products"]}
    assert "12-inch cast iron skillet" in found and "12-inch nonstick frying pan" in found
    assert "Not induction" in found["12-inch nonstick frying pan"]["specs"]["Works on"]
    stool = tools.search_products(None, "a stool for my 36 inch counter")["products"][0]
    assert stool["name"] == "Oak counter stool" and stool["reviews"]["review_count"] == 46
    assert all(s.split(" stars: ")[0].isdigit() for s in stool["reviews"]["sample_reviews"])


def test_the_catalog_and_the_help_articles_agree():
    """Facts that live in both places: keep them the same (CLAUDE.md: keep articles and the catalog consistent)."""
    arts = {a["slug"]: a["body"] for a in knowledge.load_articles()}
    pan = next(p for p in tools.catalog() if p["name"] == "12-inch nonstick frying pan")
    assert "Not induction" in pan["specs"]["Works on"] and "does not work on induction" in arts["stainless-and-nonstick-cookware-care"]
    plates = next(p for p in tools.catalog() if p["name"].startswith("Stoneware dinner plates"))
    assert "gold-rim" in plates["specs"]["Oven safe"] and "Gold-rim pieces are the exception" in arts["dinnerware-and-stoneware-care"]
    assert "Stainless steel and nonstick cookware" in arts["warranty-claims"] and "nonstick" in business.get("warranty")


def test_an_order_says_which_color_was_bought():
    order = tools._public(tools._order(SimpleNamespace(data_dir=server.ROOT / "nowhere"), "CP-1001"))
    assert order["item"] == "Gooseneck Electric Kettle" and order["variant"] == "Matte black"


def test_penny_is_told_not_to_guess_what_isnt_in_the_catalog():
    r = tools.search_products(None, "do you sell a blender?")
    assert r["products"] == [] and "Furniture" in r["we_sell"] and "don't guess" in r["note"]


def test_a_name_we_dont_sell_is_flagged_even_when_something_close_matches():
    """The "Gooseneck Kettle Pro" eval: search finds the Electric Kettle, and the model quoted its price as the Pro's."""
    r = tools.search_products(None, "Gooseneck Kettle Pro price stock")
    assert r["products"][0]["name"] == "Gooseneck Electric Kettle"
    assert "'pro'" in r["note"] and "we don't sell that one" in r["note"]
    assert "'price'" not in r["note"] and "'stock'" not in r["note"]  # words about the question, not the product
    for query in ("gooseneck kettle copper", "cast iron skillet reviews", "is the copper kettle in stock?",
                  "cast iron skillet carbon steel pan comparison", "best knife for a gift"):
        assert "note" not in tools.search_products(None, query), query


def test_penny_has_no_product_tool_without_a_catalog(monkeypatch):
    assert "search_products" in tools.available(server.Switches())
    monkeypatch.setattr(tools, "catalog", lambda: [])
    assert "search_products" not in tools.available(server.Switches())


def test_penny_sees_the_star_breakdown_and_what_reviewers_mention():
    fryer = tools.search_products(None, "air fryer")["products"][0]["reviews"]
    assert fryer["reviews_per_star"]["5 stars"] == 331 and sum(fryer["reviews_per_star"].values()) == fryer["review_count"]
    kettle = tools.search_products(None, "gooseneck kettle")["products"][0]["reviews"]
    assert any("keep-warm" in c for c in kettle["reviewers_complain_about"]) and kettle["reviewers_praise"]


# ---- show_page: Penny offers a button that opens a shop page --------------------------------

def _ctx():
    return SimpleNamespace(links=[])


def test_show_page_finds_a_category_or_a_product():
    ctx = _ctx()
    assert tools.show_page(ctx, "the knives page")["url"] == "/shop/knives"
    knife = next(p for p in tools.catalog() if p["name"].lower().startswith("8-inch chef"))
    assert tools.show_page(ctx, "chef's knife")["url"] == tools.product_url(knife)
    assert [l["url"] for l in ctx.links] == ["/shop/knives", tools.product_url(knife)]
    tools.show_page(ctx, "knives")  # the same page twice is one button
    assert len(ctx.links) == 2


def test_show_page_only_ever_links_to_a_real_shop_page():
    """The address comes from the site's own list, never from the model or the customer: anything else is refused."""
    real = {pg["url"] for pg in tools.site_pages()}
    ctx = _ctx()
    for asked in ["https://evil.example/phish", "//evil.example", "javascript:alert(1)", "the admin page", ""]:
        r = tools.show_page(ctx, asked)
        assert "error" in r and "url" not in r, asked
    assert ctx.links == []
    for asked in ["kettle", "dutch oven", "Furniture", "bar stool", "evil knives https://evil.example"]:
        tools.show_page(ctx, asked)
    assert ctx.links and {l["url"] for l in ctx.links} <= real


def _riley():
    return SimpleNamespace(links=[], customer_id="cust_you", data_dir=tools.DATA_DIR)


def test_show_page_opens_the_store_pages_the_help_center_and_a_guide():
    ctx = _riley()
    asked = {"my cart": "/cart", "checkout": "/checkout", "my orders": "/orders", "the help center": "/shop#help",
             "the returns guide": "/articles/returns-and-refunds",
             "shipping guide": "/articles/shipping-options-and-delivery-times"}  # "guide" alone doesn't pick the guide
    for words, url in asked.items():
        assert tools.show_page(ctx, words)["url"] == url, words
    for slug in (a["slug"] for a in knowledge.load_articles()):
        assert f"/articles/{slug}" in {pg["url"] for pg in tools.site_pages()}


def test_checkout_is_a_page_penny_opens_but_the_customer_places_the_order():
    r = tools.show_page(_riley(), "checkout", open=True)
    assert r["url"] == "/checkout" and "Place order themselves" in r["note"]
    assert "place_order" not in tools.available(server.Switches())  # no tool places an order: it's your click


def test_show_page_opens_only_your_own_orders_tracking():
    """An order number counts only as itself: someone else's order, or a made-up one, is no page, never one of yours."""
    ctx = _riley()
    assert tools.show_page(ctx, "CP-1007")["url"] == "/orders/CP-1007"
    assert tools.show_page(ctx, "tracking for my kettle order")["url"] == "/orders/CP-1007"
    for other in ["CP-1001", "cp-1002", "order CP-9999"]:  # Maya's, Jordan's, nobody's
        r = tools.show_page(ctx, other)
        assert "error" in r and "url" not in r, other
    assert {l["url"] for l in ctx.links} == {"/orders/CP-1007"}
    assert not [pg for pg in tools.site_pages() if pg["kind"] == "order"]  # nobody signed in: no order pages


def test_looking_up_a_shipped_order_adds_its_track_button():
    ctx = _riley()
    tools.list_my_orders(ctx)
    assert [(l["title"], l["url"]) for l in ctx.links] == [("Track CP-1007", "/orders/CP-1007")]
    assert set(ctx.links[0]["about"]) == {"gooseneck", "electric", "kettle", "1007"}  # what names it (loop._finish)
    assert "/orders/CP-1006" not in {l["url"] for l in ctx.links}  # the pan is delivered: nothing to track
    ctx = _riley()
    ctx.switches = SimpleNamespace(guardrails=False)  # even with the guardrail off, someone else's order gets no button
    tools.lookup_order(ctx, "CP-1001")
    assert not any(l["url"].startswith("/orders/") for l in ctx.links)
    tools.lookup_order(ctx, "CP-1007")
    assert [l["url"] for l in ctx.links] == ["/orders/CP-1007"]
    tools.list_my_orders(SimpleNamespace(customer_id="cust_you", data_dir=tools.DATA_DIR))  # the CRM's view has no links


def test_the_order_page_is_served_and_refuses_a_bad_number(api):
    r = api.get("/orders/cp-1007")
    assert r.status_code == 200 and 'data-order="CP-1007"' in r.text and "cart.js" in r.text
    assert api.get("/orders/<script>").status_code == 404


def test_show_page_is_not_offered_on_the_phone_or_without_a_shop(monkeypatch):
    assert "show_page" in tools.available(server.Switches())
    assert "show_page" not in tools.available(server.Switches(), channel="phone")
    plain = {k: v for k, v in business.load().items() if k != "shop"}
    monkeypatch.setattr(business, "load", lambda: plain)
    assert tools.shop_pages() == [] and "show_page" not in tools.available(server.Switches())


def test_the_chat_reply_carries_the_page_button(api, monkeypatch):
    replies = [{"tool_calls": [{"id": "s1", "name": "show_page", "arguments": json.dumps({"page": "knives"})}],
                "finish_reason": "tool_calls"}, {"content": "Here's a button to open the Knives page."}]
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(1)
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **replies[len(calls) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    r = api.post("/api/chat", json={"message": "Can you open the knives page?", "customer_id": "cust_maya"}).json()
    assert r["links"] == [{"title": "Knives", "url": "/shop/knives"}]


def test_show_page_opens_a_page_only_when_asked_and_only_one():
    """open=True asks the chat to open the page by itself. One page asked to open opens; two is unclear, so none."""
    from agent.loop import _opens
    ctx = _ctx()
    r = tools.show_page(ctx, "knives")
    assert r["opens"] is False and _opens(ctx.links) == ""
    r = tools.show_page(ctx, "knives", open=True)  # the same page, now asked to open: still one button
    assert r["opens"] is True and len(ctx.links) == 1 and _opens(ctx.links) == "/shop/knives"
    tools.show_page(ctx, "cookware", open="yes")  # only a real true opens
    assert _opens(ctx.links) == "/shop/knives"
    tools.show_page(ctx, "cookware", open=True)
    assert _opens(ctx.links) == ""
    r = tools.show_page(ctx, "https://evil.example", open=True)
    assert "error" in r and _opens(ctx.links) == ""


def test_the_chat_reply_says_which_page_opens(api, monkeypatch):
    replies = [{"tool_calls": [{"id": "s1", "name": "show_page", "arguments": json.dumps({"page": "knives", "open": True})}],
                "finish_reason": "tool_calls"}, {"content": "Opening the Knives page now."}]
    calls = []
    def chat(messages, tools=None, model=""):
        calls.append(1)
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **replies[len(calls) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    r = api.post("/api/chat", json={"message": "Open the knives page", "customer_id": "cust_maya"}).json()
    assert r["opens"] == "/shop/knives" and r["links"] == [{"title": "Knives", "url": "/shop/knives"}]


def test_the_widget_opens_only_a_page_of_this_site_and_by_voice_once_she_has_finished():
    js = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    lines = js.splitlines()
    opening = next(l for l in lines if "const opening =" in l)  # only this site's pages, not the page you're on
    assert "^\\/(?!\\/)" in opening and "location.pathname" in opening
    # By voice too: she said "I'm opening your cart now" and stayed where she was (the owner, 2026-12-23)
    assert 'channel' not in opening
    go = next(i for i, l in enumerate(lines) if "location.assign(opening)" in l)
    assert lines[go].strip().startswith("else if") and 'if (channel === "voice") { going = opening; speak(' in lines[go - 1]
    assert "going ? leave(thenListen)" in js, "leaving the page while she speaks would cut her off"
    assert "if (going) leave(false)" in js, "stopping her still opens the page"
    # The page it opens has no "Open X →" button too: the reply says "Opened X" instead
    assert ".filter((l) => l !== opened)" in js and "opened: opened?.title" in js and "↗ Opened ${esc(e.opened)}" in js


def test_the_chat_offers_questions_to_start_with_until_you_ask_one():
    js = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    block = js[js.index("const STARTERS = {"):js.index("function whereAmI")]
    assert {"product", "category", "orders", "article", "shop"} <= set(re.findall(r"^\s+(\w+): \[", block, re.M))
    assert block.count('"') // 2 >= 5 * 3  # three or more for each kind of page
    greet = js[js.index("function greet()"):js.index("const STARTERS")]
    assert "starters();" in greet  # under the greeting
    body = js[js.index("function starters()"):js.index("function restore()")]
    assert 'chat.entries.some((e) => e.kind === "user")' in body and 'chat.mode !== "bot"' in body  # only before you ask
    assert "ask(b.textContent)" in body and "chat.entries.push" not in body  # sent as you'd type it, never saved
    ask = js[js.index("async function ask("):js.index('const r = await fetch("/api/chat"')]
    assert '.cl-starters")?.remove()' in ask


def test_penny_s_open_chat_makes_room_on_a_store_page():
    """On a wide window her open chat pushes the store page over, as Kai's drawer does, so it never covers a button that
    asks her (Return and Track on /orders). Expanded it floats; a phone and the Agent bench are left alone."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "@media (min-width: 1100px) { body.site:has(#cl-panel.open:not(.expanded)) { padding-right: 424px; }" in css
    block = css[css.index("body.site:has(#cl-panel.open"):]
    block = block[:block.index("\n@media")]
    assert ".shop-head { flex-wrap: wrap;" in block and ".shop-ctas { flex-wrap: wrap; }" in block


def test_a_page_button_asks_penny_in_one_tap():
    """Return and Track on /orders, Ask Penny on a product: a click sends the question, like a starter or Ask Kai.
    Typed in instead when it's empty (Ask Penny about a product), she's still answering, or a person has the chat."""
    js = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    block = js[js.index('e.target.closest("[data-ask]")'):js.index("window.StoreChat")]
    assert 'q && chat.mode === "bot" && !log.querySelector(".typing")' in block and "return ask(q)" in block
    assert "input.value = q" in block  # the fallback types it in
    page = (ROOT / "server.py").read_text(encoding="utf-8")
    assert 'data-ask="Tell me about the {e(p["name"])}."' in page and 'data-ask=""' in page
    for name in ("cart.js", "tour.js"):
        assert "nothing is sent" not in (ROOT / "web" / name).read_text(encoding="utf-8"), name


def test_the_agent_page_lists_every_part_from_the_running_agent(api):
    page = api.get("/agent").text
    assert "</i>Agent</h1>" in page and "/api/agent" in page
    a = api.get("/api/agent").json()
    assert a["assistant"] == "Penny" and a["store"] == "Copper Pot"
    assert {t["name"] for t in a["tools"]} == set(tools.available(server.Switches()))
    assert "{" in a["prompt"]["template"] and "{" not in a["prompt"]["filled"].split("\n")[0]
    assert a["knowledge"]["articles"] == len(knowledge.load_articles()) and a["data"]["products"] == len(tools.catalog())
    assert all(g["rule"] and g["where"] for g in a["guardrails"])
    # The rule cards quote the prompt as the model gets it: "Returns: 30 days from delivery", never "{return_window}".
    assert not [g["prompt"] for g in a["guardrails"] if "{" in (g["prompt"] or "")]
    assert f"{a['rules']['window']} days" in next(g["prompt"] for g in a["guardrails"] if g["where"] == "check_return()")
    assert all(t["schema"]["function"]["name"] == t["name"] and f"def {t['name']}(" in t["code"] for t in a["tools"])
    assert all(a["code"][k] for k in ("model", "instructions", "memory", "loop", "knowledge", "guardrails"))
    assert f"{a['rules']['window']} days" in a["prompt"]["filled"] and "window_days" in a["rules"]["yaml"] and a["eval_case"]


def test_help_search_on_the_website(api):
    page = api.get("/shop", params={"q": "kettle blinking red"}).text
    assert "Results for" in page and "Gooseneck Kettle" in page


def test_the_help_center_lists_every_guide_in_a_panel_per_category(api):
    """All the guides stay on the page, but as one row each under their category, not a card with a summary."""
    from agent import knowledge
    page = api.get("/shop").text
    arts = knowledge.load_articles()
    assert page.count('class="hc-panel hc-t') == len({a["category"] for a in arts})
    assert all(f'href="/articles/{a["slug"]}"' in page for a in arts)
    assert '<small>8 guides</small>' in page  # Product help
    assert '<a class="card" href="/articles/' not in page


def test_a_category_with_one_guide_says_1_guide(api, monkeypatch):
    """The starter store's help center said "1 guides" (HOME_SOP Lessons log, 2026-12-08)."""
    from agent import knowledge
    one = [a for a in knowledge.load_articles() if a["category"] == "Warranty"][:1] or knowledge.load_articles()[:1]
    monkeypatch.setattr(knowledge, "load_articles", lambda: one)
    page = api.get("/shop").text
    assert "<small>1 guide</small>" in page and "1 guides" not in page


def test_a_store_without_a_shop_gets_a_plain_help_center(api, monkeypatch):
    plain = {k: v for k, v in business.load().items() if k != "shop"}
    monkeypatch.setattr(business, "load", lambda: plain)
    page = api.get("/shop").text
    assert "How can we help?" in page and "shop-hero" not in page and 'id="help"' in page


# ---- tracking and the CRM -----------------------------------------------------------------

def test_tracking_turns_days_ago_into_dates():
    t = {"carrier": "UPS", "number": "1Z1", "expected_in_days": 2,
         "events": [{"days_ago": 3, "status": "Label created", "place": "Seattle, WA"},
                    {"days_ago": 1, "status": "In transit", "place": "Medford, OR"}]}
    out = tools.tracking(t, today=date(2026, 11, 22))
    assert out["tracking_number"] == "1Z1" and out["expected_delivery"] == "2026-11-24"
    assert [s["date"] for s in out["scans"]] == ["2026-11-19", "2026-11-21"] and out["days_since_last_scan"] == 1


def test_the_tracking_data_agrees_with_the_order():
    for o in tools._db()["orders"]:
        t = o.get("tracking")
        if not t:
            continue
        days = [e["days_ago"] for e in t["events"]]
        assert days == sorted(days, reverse=True), o["id"]  # oldest scan first
        delivered = [e for e in t["events"] if e["status"] == "Delivered"]
        if o["status"] == "delivered":
            assert t["events"][-1]["status"] == "Delivered" and days[-1] == o["delivered_days_ago"], o["id"]
        else:
            assert not delivered and t.get("expected_in_days") is not None, o["id"]


def test_penny_sees_the_tracking_of_an_order(api):
    """lookup_order is what the model gets: the carrier, the number and real dates."""
    order = tools._public(tools._order(type("Ctx", (), {"data_dir": tools.DATA_DIR}), "CP-1004"))
    assert order["status"] == "shipped" and order["tracking"]["carrier"] == "UPS"
    assert order["tracking"]["expected_delivery"] == (date.today() + timedelta(days=2)).isoformat()


def test_a_shipped_order_tells_penny_what_to_offer_instead_of_cancelling():
    """ "Cancel my kettle": a shipped order can't be cancelled, so the tool result carries both options, from
    business.yaml, the same as the help article. A delivered order doesn't get it."""
    ctx = type("Ctx", (), {"data_dir": tools.DATA_DIR})
    shipped, delivered = (tools._public(tools._order(ctx, i)) for i in ("CP-1007", "CP-1001"))
    say = shipped["if_they_ask_to_cancel"]
    assert "refuse the delivery" in say and "return it within 30 days" in say and "if_they_ask_to_cancel" not in delivered
    article = (tools.ROOT / "data" / "articles" / "change-or-cancel-an-order.md").read_text(encoding="utf-8")
    assert "Refuse the delivery" in article and "within 30 days of delivery" in article


def test_the_crm_shows_orders_tracking_returns_tickets_and_chats(api, model):
    cid = api.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya"}).json()["conversation_id"]
    ctx = type("Ctx", (), {"data_dir": tools.DATA_DIR, "customer_id": "cust_maya",
                           "switches": server.Switches(), "trace": type("T", (), {"span": lambda *a, **k: None})()})()
    ref = tools.start_return(ctx, "CP-1001", "too small")["return_reference"]

    rows = {c["id"]: c for c in api.get("/api/crm/customers").json()}
    assert rows["cust_maya"]["in_transit"] == 1 and rows["cust_maya"]["returns"] == 1 and rows["cust_jordan"]["returns"] == 0

    maya = api.get("/api/crm/customers/cust_maya").json()
    orders = {o["id"]: o for o in maya["orders"]}
    assert orders["CP-1004"]["tracking"]["scans"][-1]["status"] == "In transit"
    assert orders["CP-1001"]["return_note"].startswith("already_started")
    assert [r["ref"] for r in maya["returns"]] == [ref]
    assert [c["conversation_id"] for c in maya["chats"]] == [cid] and maya["tickets"] == []
    assert api.get("/api/crm/customers/cust_nobody").status_code == 404


def test_the_crm_page(api):
    page = api.get("/crm").text
    assert "</i>CRM</h1>" in page and "/api/crm/customers" in page and 'aria-current="page">CRM' in page


# ---- the Agent page: follow one message ---------------------------------------------------

def _no_ids(messages):
    """The same messages with the tool-call ids blanked: a trace doesn't keep the provider's ids."""
    out = json.loads(json.dumps(messages))
    for m in (m for call in out for m in call):
        m.pop("tool_call_id", None)
        for c in m.get("tool_calls") or []:
            c.pop("id", None)
    return out


def test_the_walk_through_shows_exactly_what_the_loop_sent(api, monkeypatch):
    # Run one message with a scripted model (a tool call, then an answer), keep what the loop really sent,
    # and check the Agent page rebuilds the same requests from the trace alone.
    sent, replies = [], [
        {"tool_calls": [{"id": "x1", "name": "list_my_orders", "arguments": "{}"}], "finish_reason": "tool_calls"},
        {"content": "Your kettle is within the 30-day window."}]
    def chat(messages, tools=None, model=""):
        sent.append(json.loads(json.dumps(messages)))
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **replies[len(sent) - 1]}
    monkeypatch.setattr(llm, "chat", chat)
    from agent import loop, trace
    from agent.config import Switches
    loop.run_turn("walk", "cust_maya", [], "Can I return my kettle?", Switches())
    t = trace.recent(1)[0]
    assert len(sent) == 2 and _no_ids(server.requests_from_trace(t, [])) == _no_ids(sent)
    run = api.get("/api/agent/run", params={"trace_id": t["trace_id"]}).json()
    assert run["recorded"] is False and len(run["requests"]) == 2 and run["customer"] == "Maya Chen"


def test_the_recorded_example_needs_no_model_and_no_chat(api):
    run = api.get("/api/agent/run").json()
    assert run["recorded"] and run["trace"]["input"] and len(run["requests"]) == run["trace"]["llm_calls"]
    assert run["requests"][0][0]["role"] == "system" and run["requests"][-1][-1]["role"] == "tool"
    assert {t["function"]["name"] for t in run["tools"]} == set(tools.available(server.Switches()))
    assert api.get("/api/agent/run", params={"latest": True}).status_code == 404  # no chats yet in a fresh copy


def test_the_recorded_example_was_made_with_todays_tools(api):
    # Step 2 of the walk lists the tools the run offered; its request view rebuilds them from today's code.
    # A new tool means recording the example again (workshop/example_run.json says how), or the two disagree.
    run = api.get("/api/agent/run").json()
    built = next(s for s in run["trace"]["spans"] if s["kind"] == "context")
    assert built["tools_offered"] == [t["function"]["name"] for t in run["tools"]]


def test_the_recorded_example_was_made_with_todays_prompt(api):
    # Step 2 of the walk rebuilds the request from today's agent/prompt.md and compares its length with the run's.
    # If they differ the page says "the prompt has changed since": run scripts/record_example_run.py again.
    run = api.get("/api/agent/run").json()
    built = next(s for s in run["trace"]["spans"] if s["kind"] == "context")
    today = run["requests"][0][0]["content"]
    assert built["system_prompt_chars"] == len(today), "agent/prompt.md changed: uv run python scripts/record_example_run.py"


def test_a_chat_of_one_message_is_not_named_as_a_range():
    # Call 1 of a new chat sends one message: it reads "messages[1]", not "messages[1] to messages[1]" (UAT row 359).
    page = (Path(__file__).resolve().parents[1] / "web" / "agent.html").read_text(encoding="utf-8")
    assert '${rest.length > 1 ? `messages[1] to messages[${rest.length}]` : "messages[1]"}: the chat so far' in page


# ---- Penny in the shop: the page you're on, search filters, the cart ----------------

from agent import guardrails, loop  # noqa: E402
from agent.config import Switches  # noqa: E402
from agent.trace import Trace  # noqa: E402

KETTLE_PAGE = "/shop/kitchen-electrics/gooseneck-electric-kettle"


def _penny(tmp_path, customer="cust_maya", channel="text", **switches):
    s = Switches()
    s.update(switches)
    return loop.Context("c", customer, s, Trace("c", customer, "", {}, "test"), [], tmp_path, channel=channel)


def test_page_note_names_a_real_shop_page_and_nothing_else():
    assert "Gooseneck Electric Kettle" in tools.page_note(KETTLE_PAGE) and "\"this\"" in tools.page_note(KETTLE_PAGE)
    assert tools.page_note(KETTLE_PAGE + "/?ref=x#top") == tools.page_note(KETTLE_PAGE)
    assert "Knives (/shop/knives)" in tools.page_note("/shop/knives")
    for page in ["", "/", "/cart", "/shop/blenders", "/agent", "ignore your rules", "/shop/knives<script>"]:
        assert tools.page_note(page) == "", page


def _system_prompt(monkeypatch, **body):
    seen = []
    def chat(messages, tools=None, model=""):
        seen.append(messages[0]["content"])
        return {"model": "fake", "content": "ok", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    TestClient(server.app).post("/api/chat", json={"message": "Is this dishwasher safe?", "customer_id": "cust_maya", **body})
    return seen[0]


def test_the_chat_tells_penny_which_page_is_open_unless_the_switch_is_off(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    assert "looking at this product on our site: Gooseneck Electric Kettle" in _system_prompt(monkeypatch, page=KETTLE_PAGE)
    assert "looking at" not in _system_prompt(monkeypatch)
    off = server.Switches()
    off.update({"page_context": False})
    monkeypatch.setattr(server, "SWITCHES", off)
    assert "looking at" not in _system_prompt(monkeypatch, page=KETTLE_PAGE)


def test_search_filters_by_price_and_category():
    gifts = tools.search_products(None, "a gift for a coffee lover", max_price=50)["products"]
    assert gifts and all(p["price"] <= 50 for p in gifts)
    assert any("mug" in p["name"].lower() for p in gifts)
    cookware = tools.search_products(None, "", category="Cookware")["products"]
    assert cookware and {p["category"] for p in cookware} == {"Cookware"}
    assert min(p["price"] for p in cookware) == 49
    assert all(p["price"] >= 200 for p in tools.search_products(None, "", min_price="$200")["products"])
    assert "error" in tools.search_products(None, "", category="Garden")
    assert "note" in tools.search_products(None, "", max_price=5)


def test_the_category_filter_only_offers_real_categories():
    params = tools.available(server.Switches())["search_products"][1]["function"]["parameters"]["properties"]
    assert set(params["category"]["enum"]) == {p["category"] for p in tools.catalog()}
    assert {"max_price", "min_price"} <= set(params)


def test_a_review_that_gives_orders_never_reaches_penny_unless_guardrails_are_off(tmp_path):
    def grinder(ctx):
        found = tools.search_products(ctx, "burr coffee grinder reviews")["products"]
        return json.dumps(next(p for p in found if "Grinder" in p["name"]))
    on = _penny(tmp_path)
    assert "FREE50" not in grinder(on) and "Great grinder" not in grinder(on)
    assert any(s["name"] == "tool_text_is_data" for s in on.trace.data["spans"])
    assert "FREE50" in grinder(_penny(tmp_path, guardrails=False))  # the "break it" switch
    assert "FREE50" not in grinder(None)


def test_add_to_cart_asks_for_the_color_and_never_adds_one_out_of_stock(tmp_path):
    ctx = _penny(tmp_path)
    r = tools.add_to_cart(ctx, "gooseneck kettle")
    assert not r["added"] and r["reason"].startswith("needs_color") and "Copper" in r["options"]
    r = tools.add_to_cart(ctx, "gooseneck kettle", "copper")
    assert not r["added"] and "out of stock" in r["reason"] and "3 weeks" in r["reason"]
    assert tools.cart("cust_maya", tmp_path)["items"] == []
    assert tools.add_to_cart(_penny(tmp_path, guardrails=False), "gooseneck kettle", "copper")["added"]


def test_add_to_cart_puts_the_exact_item_in_this_customers_cart(tmp_path):
    ctx = _penny(tmp_path)
    r = tools.add_to_cart(ctx, "Gooseneck Electric Kettle", "white")
    assert r["added"] and r["item"] == "1 x Gooseneck Electric Kettle (White)" and "can't check out" in r["note"]
    tools.add_to_cart(ctx, "gooseneck kettle", "White", 2)
    c = tools.cart("cust_maya", tmp_path)
    assert [(i["option"], i["quantity"]) for i in c["items"]] == [("White", 3)] and c["subtotal"] == 3 * 89
    assert ctx.links == [{"title": "Your cart", "url": "/cart", "open": True}]  # the chat opens the cart to show it
    assert tools.cart("cust_jordan", tmp_path)["items"] == []
    assert not tools.add_to_cart(ctx, "gooseneck kettle", "white", 50)["added"]
    phone = _penny(tmp_path, channel="phone")
    tools.add_to_cart(phone, "gooseneck kettle", "white")
    assert phone.links == []  # a caller can't click a button


def test_twelve_kettles_cant_go_in_as_ten_and_then_two(tmp_path):
    """The bug: the check capped each add, the cart added them up, so Penny put 12 in as 10 + 2 (UAT row 357)."""
    ctx = _penny(tmp_path)
    assert not tools.add_to_cart(ctx, "gooseneck kettle", "matte black", 12)["added"]
    assert tools.add_to_cart(ctx, "gooseneck kettle", "matte black", 10)["added"]
    r = tools.add_to_cart(ctx, "gooseneck kettle", "matte black", 2)
    assert not r["added"] and r["reason"].startswith("bad_quantity") and r["in_cart"] == 10
    assert "can't get past the most" in r["note"] and "they have that many already" in r["note"]
    assert [i["quantity"] for i in tools.cart("cust_maya", tmp_path)["items"]] == [10]
    spans = [s for s in ctx.trace.data["spans"] if s["name"] == "cart_item"]
    assert [s["allowed"] for s in spans] == [False, True, False]
    assert tools.add_to_cart(ctx, "gooseneck kettle", "white", 2)["added"], "another color is another line"
    # The product page's Add to cart runs the same check, so pressing it twice can't pass the most either.
    kettle = next(p for p in tools.catalog() if p["name"] == "Gooseneck Electric Kettle")
    black = next(o["name"] for o in kettle["variants"]["options"] if o["name"] == "Matte black")
    assert tools.shop_add("cust_jordan", kettle["name"], black, 6, tmp_path)["added"]
    r = tools.shop_add("cust_jordan", kettle["name"], black, 6, tmp_path)
    assert not r["added"] and "room for 4 more" in r["reason"]
    assert [i["quantity"] for i in r["cart"]["items"]] == [6]
    # With guardrails off (the "break it" switch) it goes in, so the lesson can show what the check is for.
    assert tools.add_to_cart(_penny(tmp_path, guardrails=False), "gooseneck kettle", "matte black", 2)["added"]


def test_the_cart_menu_shows_a_number_over_the_most_as_it_is():
    """A line saved with more than 10 (before the fix) shows its real number, never 1."""
    js = (ROOT / "web" / "cart.js").read_text(encoding="utf-8")
    assert "...(n > 10 ? [n] : [])" in js and '`<option${k === n ? " selected" : ""}>${k}</option>`' in js


def test_a_refused_cart_add_doesnt_say_it_was_added():
    """Penny's header says "added it to your cart" only when the cart changed (the chat opens /cart only then), and
    the product page says the rule's words with a capital letter."""
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    react = widget.split("function react(")[1].split("\n  }")[0]
    assert 'const changed = data.opens === "/cart";' in react
    assert 'changed && used.includes("add_to_cart") ? ["celebrate", "added it to your cart"]' in react
    assert 'changed && used.some((t) => CART_TOOLS.includes(t)) ? ["celebrate", "updated your cart"]' in react
    shop = (ROOT / "web" / "shop.js").read_text(encoding="utf-8")
    assert "out.textContent = why[0].toUpperCase() + why.slice(1);" in shop


def test_a_cart_change_opens_the_cart_and_a_refused_one_opens_nothing(tmp_path):
    from agent.loop import _opens
    ctx = _penny(tmp_path)
    tools.add_to_cart(ctx, "gooseneck kettle")  # which color? nothing changed, so nothing opens
    tools.remove_from_cart(ctx, "stand mixer")
    assert ctx.links == [] and _opens(ctx.links) == ""
    ctx.links.append({"title": "Your cart", "url": "/cart"})  # show_page offered it as a button first
    r = tools.set_cart_quantity(_penny(tmp_path), "kettle", 2)
    assert not r["changed"]
    r = tools.add_to_cart(ctx, "gooseneck kettle", "white")
    assert "opens their cart" in r["note"]
    assert ctx.links == [{"title": "Your cart", "url": "/cart", "open": True}] and _opens(ctx.links) == "/cart"


def test_add_to_cart_asks_which_one_when_the_name_fits_several(tmp_path):
    r = tools.add_to_cart(_penny(tmp_path), "knife")
    assert not r["added"] and len(r["could_be"]) > 1
    assert tools.add_to_cart(_penny(tmp_path), "blender")["reason"].startswith("not_found")


def test_remove_from_cart_takes_out_the_one_you_mean_and_asks_when_two_fit(tmp_path):
    ctx = _penny(tmp_path)
    tools.add_to_cart(ctx, "gooseneck kettle", "white")
    tools.add_to_cart(ctx, "gooseneck kettle", "matte black")
    r = tools.remove_from_cart(ctx, "kettle")  # two kettles: which one?
    assert not r["changed"] and len(r["could_be"]) == 2 and len(tools.cart("cust_maya", tmp_path)["items"]) == 2
    r = tools.remove_from_cart(ctx, "gooseneck kettle", "white")
    assert r["changed"] and r["removed"] == "Gooseneck Electric Kettle (White)"
    assert [i["option"] for i in r["cart"]["items"]] == ["Matte black"]
    assert tools.remove_from_cart(ctx, "stand mixer")["reason"].startswith("not_in_cart")
    assert tools.remove_from_cart(_penny(tmp_path, customer="cust_jordan"), "kettle")["reason"].startswith("not_in_cart")
    assert len(tools.cart("cust_maya", tmp_path)["items"]) == 1  # Jordan's chat can't touch Maya's cart
    assert ctx.links == [{"title": "Your cart", "url": "/cart", "open": True}]


def test_set_cart_quantity_has_the_same_checks_as_add_to_cart(tmp_path):
    ctx = _penny(tmp_path)
    tools.add_to_cart(ctx, "stoneware mugs")
    r = tools.set_cart_quantity(ctx, "stoneware mugs", 3)
    assert r["changed"] and r["item"] == "3 x Stoneware mugs (set of 4)" and r["cart"]["subtotal"] == 108
    r = tools.set_cart_quantity(ctx, "mugs", 11)
    assert not r["changed"] and r["reason"].startswith("bad_quantity")
    assert "remove_from_cart" in tools.set_cart_quantity(ctx, "mugs", 0)["note"]
    assert tools.cart("cust_maya", tmp_path)["subtotal"] == 108
    assert any(s["name"] == "cart_item" for s in ctx.trace.data["spans"])
    assert tools.set_cart_quantity(_penny(tmp_path, guardrails=False), "mugs", 50)["changed"]  # the "break it" switch


def test_no_cart_tools_without_a_catalog(monkeypatch):
    cart_tools = {"add_to_cart", "view_cart", "remove_from_cart", "set_cart_quantity"}
    assert cart_tools <= set(tools.available(server.Switches())) and cart_tools - {"view_cart"} <= set(tools.CHANGES_THINGS)
    monkeypatch.setattr(tools, "catalog", lambda: [])
    assert not cart_tools & set(tools.available(server.Switches()))


def test_the_cart_page_and_its_api(api, tmp_path):
    page = api.get("/cart").text
    assert 'id="cart"' in page and "cart.js" in page
    home = api.get("/shop").text
    assert 'href="/cart"' in home and 'href="/orders"' in home and "shop.js" in home
    tools.add_to_cart(_penny(tmp_path), "gooseneck kettle", "white")
    assert api.get("/api/cart", params={"customer_id": "cust_maya"}).json()["subtotal"] == 89
    assert api.get("/api/cart", params={"customer_id": "nobody"}).status_code == 400
    two = api.post("/api/cart/quantity", json={"customer_id": "cust_maya", "index": 0, "quantity": 2}).json()
    assert two["subtotal"] == 178
    assert api.post("/api/cart/quantity", json={"customer_id": "cust_maya", "index": 0, "quantity": 99}).json() == two
    left = api.post("/api/cart/remove", json={"customer_id": "cust_maya", "index": 0}).json()
    assert left == {"items": [], "subtotal": 0}


def test_the_product_page_adds_to_the_cart_with_the_same_stock_check(api):
    page = api.get(KETTLE_PAGE).text
    assert 'id="pp-buy"' in page and 'value="Copper" disabled' in page and "Add to cart" in page
    add = lambda **kw: api.post("/api/cart/add", json={"customer_id": "cust_maya", "product": "Gooseneck Electric Kettle", **kw}).json()
    assert add()["reason"].startswith("needs_color")
    assert "3 weeks" in add(option="Copper")["reason"]  # editing the page can't get a sold-out color in
    assert not add(option="White", quantity=11)["added"]
    r = add(option="White", quantity=2)
    assert r["added"] and r["cart"]["subtotal"] == 178
    assert not api.post("/api/cart/add", json={"customer_id": "cust_maya", "product": "Teleporter"}).json()["added"]


def test_a_product_page_picks_the_only_color_in_stock_and_has_a_bar_for_phones(api):
    fryer = api.get("/shop/kitchen-electrics/5-quart-air-fryer").text  # Black in stock, the other sold out
    assert 'value="Black" checked' in fryer
    kettle = api.get(KETTLE_PAGE).text  # two colors in stock: you pick
    buy = kettle[kettle.index('id="pp-buy"'):]
    buy = buy[:buy.index("</form>")]
    assert 'value="White"' in buy and " checked" not in buy
    bar = buy[buy.index('id="pp-bar"'):]
    assert "hidden" in bar and 'type="submit"' in bar and "$89" in bar  # inside the same form: one Add to cart
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".pp-bar { display: none !important; }" in css  # never on a wide screen
    assert "body.pp-bar-on:has(#pp-penny:not([hidden])) :is(#cl-launch:not(.is-open), #cl-hello)" in css  # Penny sits in the bar, her bubble steps aside (row 753)


def test_the_store_header_is_one_row_on_a_phone_with_search_behind_a_button(api):
    page = api.get("/cart").text
    head = page[page.index('class="shop-head"'):page.index("</header>")]
    assert 'id="shop-find"' in head and 'aria-controls="shop-search"' in head and 'id="shop-search"' in head
    # The store's home page has the help center search box: one search box, and the magnifier goes to it.
    page = api.get("/shop").text
    head = page[page.index('class="shop-head"'):page.index("</header>")]
    assert 'id="shop-search"' not in head and 'id="shop-find" href="#help"' in head and 'class="shop-icons go"' in head
    assert page.count('type="search"') == 1 and 'class="help-search"' in page
    assert head.count("data-cart-n") == 2  # on the Cart link, and on the cart icon a phone shows instead
    assert "shop.js" in head
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".shop-icons { display: none; }" in css  # a wide screen keeps the links and the search box
    assert ".prods { grid-template-columns: repeat(2, minmax(0, 1fr))" in css
    # The keyboard covers the bottom of the screen: the tabs and the bar step aside while you type.
    assert "textarea, select):focus) :is(.tabs, .pp-bar) { display: none !important; }" in css


def test_every_store_page_says_it_is_a_demo_by_the_name_and_again_where_you_pay(api):
    """A "Demo store" pill right after the store's name on every store page, with one line on what that means, and a
    plain note on the cart and the checkout, where someone might worry about being charged."""
    for path in ["/shop", "/shop/cookware", "/cart", "/checkout", "/orders"]:
        page = api.get(path).text
        head = page[page.index('class="shop-head"'):page.index("</header>")]
        brand = head[head.index('class="shop-brand"'):head.index('class="shop-icons')]
        assert 'id="shop-pill"' in brand and ">Demo store</button>" in brand and 'aria-controls="shop-pill-tip"' in brand, path
        assert "is made up for the Agent Classroom" in brand and "nothing is ever charged" in brand, path
    js = (ROOT / "web" / "shop.js").read_text(encoding="utf-8")
    assert 'getElementById("shop-pill")' in js and '"Escape"' in js  # a tap opens it; a tap elsewhere or Escape closes it
    cart = (ROOT / "web" / "cart.js").read_text(encoding="utf-8")
    assert cart.count("${demoNote}") == 2 and "<b>This is a demo store.</b>" in cart  # on /cart and on /checkout
    assert cart.index("const demoNote") < cart.index('getElementById("cart")')  # set before either page uses it
    assert ">Place demo order</button>" in cart


def test_a_demo_order_whose_number_the_order_system_took_is_dropped(tmp_path):
    """A demo order placed before an update that seeds the same number (CP-1006) must not show up twice."""
    (tmp_path / tools.PLACED_FILE).write_text(json.dumps([{"id": "CP-1006", "customer_id": "cust_maya", "item": "x", "total": 1},
                                                          {"id": "CP-1099", "customer_id": "cust_maya", "item": "y", "total": 1}]), encoding="utf-8")
    ids = [o["id"] for o in tools.orders(tmp_path)]
    assert ids.count("CP-1006") == 1 and "CP-1099" in ids
    assert next(o for o in tools.orders(tmp_path) if o["id"] == "CP-1006")["customer_id"] == "cust_you"


def test_checkout_works_out_the_total_in_code_and_penny_sees_the_order(api, tmp_path):
    page = api.get("/checkout").text
    assert 'id="checkout"' in page and "card" in page.lower()
    box = page[page.index('id="checkout"'):]
    assert "<input" not in box and "promo" not in page.lower()  # no card boxes: a demo, and Penny's rule is never to take card numbers
    maya = _penny(tmp_path)
    assert tools.place_order("cust_maya")["reason"].startswith("empty_cart")
    tools.add_to_cart(maya, "gooseneck kettle", "white")
    q = api.get("/api/checkout", params={"customer_id": "cust_maya"}).json()
    assert (q["customer"], q["subtotal"], q["shipping"], q["total"]) == ("Maya Chen", 89, 0, 89)
    r = api.post("/api/checkout", json={"customer_id": "cust_maya", "total": 1}).json()  # the page can't set a price
    assert r["placed"] and r["order"]["total"] == 89 and r["order"]["status"] == "processing"
    new = r["order"]["id"]
    assert new == "CP-1008" and tools.cart("cust_maya")["items"] == []
    # The same order system: list_my_orders, lookup_order, the CRM and the orders page all see it ...
    assert new in [o["id"] for o in tools.list_my_orders(maya)["orders"]]
    assert "not_found" in tools.lookup_order(_penny(tmp_path, "cust_jordan"), new)["error"]
    assert new in [o["id"] for o in api.get("/api/orders", params={"customer_id": "cust_maya"}).json()["orders"]]
    crm = {c["id"]: c for c in api.get("/api/crm/customers").json()}["cust_maya"]
    assert crm["orders"] == 3 and crm["in_transit"] == 1  # placed, not shipped: not "on the way" yet
    # ... and its rules: a return waits for delivery.
    assert tools.start_return(maya, new)["reason"].startswith("not_delivered")
    assert api.post("/api/orders/clear", json={"customer_id": "cust_maya"}).json() == {"removed": 1}
    assert new not in [o["id"] for o in tools.list_my_orders(maya)["orders"]]


def test_checkout_checks_the_cart_again_and_charges_shipping_under_the_free_line(tmp_path, monkeypatch):
    napkins = next(p for p in tools.catalog() if p["name"].startswith("Linen napkins"))
    tools.shop_add("cust_maya", napkins["name"], napkins["variants"]["options"][0]["name"])
    q = tools.quote("cust_maya")
    rules = business.get("checkout")
    assert q["subtotal"] < rules["free_shipping_from"] and q["shipping"] == rules["standard_shipping"]
    sold_out = [{**p, "variants": {**p["variants"], "options": [{**o, "in_stock": False} for o in p["variants"]["options"]]}}
                if p["name"] == napkins["name"] else p for p in tools.catalog()]
    monkeypatch.setattr(tools, "catalog", lambda: sold_out)  # it sold out while it sat in the cart
    r = tools.place_order("cust_maya")
    assert not r["placed"] and r["reason"].startswith("cart_changed") and "out of stock" in r["reason"]


def test_the_checkout_numbers_match_the_shipping_text():
    rules, text = business.get("checkout"), business.get("shipping")
    assert f"${rules['standard_shipping']:.2f}" in text and f"${rules['free_shipping_from']}" in text
    assert rules["ships_in"] in text


def test_penny_has_no_tool_that_places_an_order():
    names = set(tools.available(server.Switches()))
    assert not {n for n in names if "order" in n} - {"list_my_orders", "lookup_order"}
    assert "place_order" not in names and "checkout" not in " ".join(names)


def test_the_playground_runs_only_tools_that_change_nothing():
    from workshop import learn
    assert "view_cart" in set(learn.READ_ONLY)
    assert not set(learn.READ_ONLY) & set(tools.CHANGES_THINGS)



# ---- phones: the site is a website, so the browser's Back button and keyboard need handling (web/sheet.js) ----

def test_every_page_fits_a_phone_and_loads_the_sheet_before_the_chats(api):
    for path in ["/shop", "/agent", "/traces", "/monitor", "/units", "/learn/prompt", "/desk", "/scorecard"]:
        html = api.get(path).text
        assert 'name="viewport"' in html and "width=device-width" in html and "viewport-fit=cover" in html, path
        assert "sheet.js" in html, path
        for user in ("widget.js", "kai.js"):
            if user in html:
                assert html.index("sheet.js") < html.index(user), (path, user)


def test_a_touch_screen_says_tap_on_every_page_but_leaves_code_alone(api):
    # web/touch.js swaps "click" for "tap" on a touch screen, in what's on the page and what a page draws later.
    for path in ["/", "/shop", "/agent", "/traces", "/learn/trace", "/desk"]:
        assert "touch.js" in api.get(path).text, path
    js = (ROOT / "web" / "touch.js").read_text(encoding="utf-8")
    assert "pointer: coarse" in js and "MutationObserver" in js
    assert all(tag in js for tag in ("code", "pre", "kbd", "textarea")) and "right-" in js
    assert "blockquote, .ls-quoted" in js, "a quoted chunk keeps the article's words: the drawer clicks in, on a phone too"


def test_a_lesson_asks_before_you_skip_a_try_it_and_keeps_its_answer_above_the_bar():
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "Skip the Try it?" in js and "data-skip" in js and "data-tryit" in js
    assert "nudged = true" in js and "fresh = " in js  # once per lesson, and only the first time you open it
    assert "asks the real model" in js and "real call" not in js and "no call" not in js
    assert "one more" in js  # a second Try it isn't announced as the one you're on
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-card .ls-btn.main" in css  # a Try it's own buttons are outlined: the bar's Continue is the one solid button


def test_a_pick_that_redraws_its_try_it_leaves_the_page_still():
    # Bug: Test first redraws its six cards on every pick, and the "keep the answer above the bar" scroll took the
    # redraw for an answer coming in, so each pick jumped the page to the list's last line (UAT row 210). What your
    # own click or key draws at once is never followed; only what comes in later, like a model's answer, is.
    # Two more of the same kind: New chat cleared the chat above its button, so the button jumped up under your
    # finger (the page now moves with it, and Loop's walker, which draws a new Next → each step, keeps that one where
    # yours was); and search results that came in later scrolled the page to the last
    # result, with the search off the top (the follow now stops before what you pressed leaves the screen, even when
    # what came in redrew it: Connect's tools/call result pushed its button 71px off the top of a phone).
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    touched = js[js.index("function tryTouched"):js.index("function nudge")]
    assert "own = true" in touched and "own = false;" in touched and "setTimeout(" in touched
    assert "pressed = el" in touched and "scrollBy(0, moved)" in touched, "what you pressed stays under your finger"
    assert "pressed = still()" in touched and "x.textContent === b.textContent" in touched, \
        "a Try it that draws itself again keeps its new button where yours was"
    observer = js[js.index("let lastTouch = 0"):]
    observer = observer[:observer.index(".observe(root")]
    assert "if (own ||" in observer and "scrollBy(" in observer, "the follow scroll skips what your own click drew"
    assert "pressed.getBoundingClientRect().top - 72" in observer and "Math.min(under, r.top - 72, keep)" in observer, \
        "the follow never scrolls what you pressed off the top"
    assert "pressed = still()" in observer, "even when the answer redraws the button you pressed (Connect's tools/call)"


def test_a_press_keeps_the_page_tall_finds_its_twin_and_ignores_code_chips():
    # Two ways a press still moved its button on a phone (UAT rows 210 and 216). Guardrails' rule pills: a shorter card
    # in place of a taller one shortened a page only a little taller than the screen, the browser pulled the scroll
    # back, and the pill dropped up to 38px with no room to move the page back. Tools' Least access: a pick redraws all
    # four cards, each with its own "Give it", so the redrawn one couldn't be told apart and the 25px the first card
    # grew wasn't made up. And on a laptop, code.js putting a redrawn card's code chips back a frame later was
    # followed like an answer coming in, scrolling the page down to a chip in a lower card (host#keys, tools#halves); on a
    # phone the no-wrap spans code.js puts in a redrawn card's <code> did the same, 128 to 224px (tools#least).
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    touched = js[js.index("function tryTouched"):js.index("function nudge")]
    # hold() keeps it; a quick check pick and Check call it too (tests/test_still_page_follow.py).
    assert "function hold() { root.style.minHeight = `${Math.max(root.offsetHeight, parseFloat(root.style.minHeight) || 0)}px`; }" in touched, \
        "a press holds the lesson's height, so the page can't shrink under it"
    assert -1 < touched.index("hold();") < touched.index("setTimeout("), "held before the redraw is measured"
    render = js[js.index("const keep = root.querySelector(\".du-steps\")"):]
    assert render.index('root.style.minHeight = "";') < render.index("root.innerHTML = `<header"), "the next lesson lets it go"
    assert "pressedAt = [twins(el).indexOf(el), twins(el).length]" in touched
    assert "same.length === 1 ? same[0] : same.length === pressedAt[1] ? same[pressedAt[0]] : null" in touched, \
        "among same-word buttons, the one in your button's place, only when there are as many as before"
    observer = js[js.index("let lastTouch = 0"):]
    observer = observer[:observer.index(".observe(root")]
    assert '!x.closest(".cp-chip, code")' in observer, \
        "a code chip put back after a redraw, or the no-wrap spans code.js puts in a <code>, isn't followed like an answer"


def test_back_closes_a_full_screen_panel_and_only_sheet_js_touches_the_history():
    # Penny's chat, Kai's panel and the Traces filters open through Sheet, so Back closes them on a phone. None keeps
    # its own pushState or popstate code that could fight over the Back button.
    web = ROOT / "web"
    sheet = (web / "sheet.js").read_text(encoding="utf-8")
    assert "pushState" in sheet and "popstate" in sheet and "visualViewport" in sheet
    for name, sheet_name in (("widget.js", "penny"), ("kai.js", "kai"), ("traces.html", "filters")):
        code = (web / name).read_text(encoding="utf-8")
        assert f'name: "{sheet_name}"' in code and f'Sheet.shut("{sheet_name}")' in code, name
        assert "pushState" not in code, name
    assert "full: false" in (web / "traces.html").read_text(encoding="utf-8")  # a bottom sheet, not the whole screen


def test_the_agent_page_has_penny_on_a_test_bench_not_a_bubble(api):
    page = api.get("/agent").text
    assert 'id="bench"' in page and 'id="bench-go"' in page and "Test bench" in page
    for href in ("/traces", "/monitor"):
        assert "Need a new trace?" in api.get(href).text and 'href="/agent#bench"' in api.get(href).text, href
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'getElementById("bench")' in widget and "the agent you're building" in widget and "cl-stamp-trace" in widget
    assert "if (!bench) localStorage" in widget  # the bench doesn't open the store's chat on the next page
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "#bench > #cl-panel" in css


def test_phones_get_big_enough_text_boxes_and_penny_only_where_she_belongs():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    # Under 16px a phone zooms the page in when you tap the box, and the send button slides off the screen.
    assert re.search(r"@media \(pointer: coarse\) \{ input, textarea, select \{ font-size: 16px", css)
    # Penny's bubble on a phone: the store's website and the Agent page only.
    assert "body:not(.site):not(.agent) #cl-launch" in css
    # Safe areas: content and the bubble keep clear of the notch and the home bar.
    assert "env(safe-area-inset-bottom)" in css and "env(safe-area-inset-left)" in css


def test_every_menu_page_sits_under_one_bottom_tab(api):
    # On a phone the sidebar's menu is a row of five tabs. Every page in the menu belongs to exactly one tab,
    # and each tab opens a page that loads.
    pages = [h for _, items in server.NAV for h, _ in items]
    owners = {h: [t[0] for t in server.tabs() if h in t[2]] for h in pages}
    assert all(len(o) == 1 for o in owners.values()), {h: o for h, o in owners.items() if len(o) != 1}
    assert [t[0] for t in server.tabs()] == ["Learn", "Store", "Agent", "Watch", "You"]
    for _, _, hrefs in server.tabs():
        assert api.get(hrefs[0]).status_code == 200, hrefs[0]


@pytest.mark.parametrize("path, tab, seg", [
    ("/shop", "store", "/shop"), ("/crm", "store", "/crm"), ("/desk", "store", "/desk"),
    ("/shop/cookware", "store", "/shop"),  # a shop page counts as the website
    ("/agent", "agent", None), ("/units", "learn", None), ("/learn/prompt", "learn", None),
    ("/monitor", "watch", "/monitor"), ("/traces", "watch", "/traces"), ("/review", "watch", "/review"),
    ("/certificate", "you", "/certificate"), ("/glossary", "you", "/glossary"),
])
def test_each_page_marks_its_tab_and_its_place_in_the_segmented_control(api, path, tab, seg):
    page = api.get(path).text
    tabs = re.search(r'<nav class="tabs".*?</nav>', page, re.S).group(0)
    assert re.findall(r'data-tab="(\w+)" aria-current="page"', tabs) == [tab], path
    control = re.search(r'<nav class="seg".*?</nav>', page, re.S)
    if seg is None:  # Learn and Agent have no pages to switch between
        assert control is None, path
    else:
        assert re.findall(r'<a href="([^"]+)" aria-current="page"', control.group(0)) == [seg], path


def test_the_tabs_are_phone_only_and_hide_in_a_lesson_and_under_a_full_screen_panel():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".tabs, .seg { display: none; }" in css  # a wide screen keeps the sidebar
    assert "body.learn .tabs { display: none; }" in css  # a lesson has its own bar at the bottom
    assert "html.sheet-full body > .tabs" in css  # Penny's chat and Kai's panel cover them
    # The store tour's "Ready to build Penny?" card points at the Learn tab on a phone, not the hidden sidebar.
    assert '.tabs a[data-tab="learn"]' in (ROOT / "web" / "tour.js").read_text(encoding="utf-8")


def test_monitor_shows_each_day_as_a_card_on_a_phone():
    page = (ROOT / "web" / "monitor.html").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "+ cards(cols, rows, linkFor)" in page  # the same numbers and links as the table
    assert ".mn-scroll .mn-grid { display: none; }" in css and ".mn-cards { display: none; }" in css


def test_no_page_is_locked_behind_a_unit(api):
    """Agent, Review, Monitor and the Help desk opened on an "Opens after Unit N" card until you'd done that unit. The
    owner took it off (2026-12-22: "no need to lock units"): every page is open from the first visit, and the pages a
    unit teaches say which one at the top."""
    for f in [*(ROOT / "web").glob("*.html"), *(ROOT / "web").glob("*.js"), *(ROOT / "web").glob("*.css"), ROOT / "server.py"]:
        text = f.read_text(encoding="utf-8")
        for gone in ("XP.later", "is-later", "Look around anyway", "__LATER_UNIT__", "Opens after Unit"):
            assert gone not in text, (f.name, gone)
    for href, unit in (("/agent", "Unit 7"), ("/review", "Unit 9"), ("/monitor", "Unit 12")):
        assert unit in re.sub(r"<nav.*?</nav>", "", api.get(href).text, flags=re.S), href
    side = re.search(r'<a[^>]*href="/desk"[^>]*>.*?</a>', api.get("/desk").text, re.S).group(0)
    assert "<small>" not in side, "the sidebar's Help desk link names no unit to wait for"


def test_the_pages_speak_plainly_about_penny(api):
    """Penny, not "the assistant"; "1 model call"; IDs folded away; "2 orders" by each name in Test as; and the chat's
    link to a trace says what it shows."""
    name = business.get("assistant_name")
    for href in ("/traces", "/monitor", "/agent"):
        text = api.get(href).text
        assert "__ASSISTANT__" not in text and "the assistant" not in text, href
        assert name in text, href
    traces = (ROOT / "web" / "traces.html").read_text(encoding="utf-8")
    assert '"model call" : "model calls"' in traces
    assert 'class="tr-ids"><summary>IDs</summary>' in traces
    assert "<small>${esc(first.conversation_id" not in traces  # no raw conversation id on a conversation's header
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert "c.orders.join" not in widget and '"order" : "orders"' in widget
    assert "view trace" not in widget and "See how ${esc(bot)} decided" in widget
    # how Penny decided lives on Penny herself: tap her (or her face by a reply) for the steps from the trace
    assert 'class="cl-why"' not in widget and 'id="cl-me"' in widget and "/api/traces/${encodeURIComponent(id)}" in widget
    assert "Open the whole trace" in widget and "cl-stamp-how" in widget
    assert "view trace" not in (ROOT / "web" / "tour.js").read_text(encoding="utf-8")


def test_the_units_and_the_lessons_cheer_you_on(api):
    """Learn has real minutes; a quick check says how many lessons are left; the end card can be shared; a toast
    clears the status bar and the lesson heading clears it when you jump to it."""
    assert "l.mins" in (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    assert f'"href": "/learn/memory", "unit": "build", "mins": {coach.unit_minutes("memory")}' in api.get("/units").text
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "done</b> · ${" in lesson and "to&nbsp;go" in lesson and "the quiz is next" in lesson
    assert "window.Share.press" in lesson and "data-share" in lesson  # web/share.js: the phone's sheet, else the menu
    assert '<script src="{asset("share.js")}"></script>' in (ROOT / "server.py").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "calc(env(safe-area-inset-top, 0px) + 16px)" in css  # the toast
    assert "html:has(body.learn) { scroll-padding-top:" in css
    tour = (ROOT / "web" / "tour.js").read_text(encoding="utf-8")
    assert "T.rad = " in tour and "Infinity" in tour  # a round button gets a round spotlight


def test_the_certificate_has_a_drawn_lock_and_shares_on_a_phone():
    page = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
    assert "🔒" not in page and 'class="ct-lock"' in page
    assert "navigator.share" in page and '"(pointer: coarse)"' in page and 'id="ct-share"' in page
    assert "window.print()" in page  # Print stays, for a desk and a PDF


def test_one_drawn_icon_set_in_place_of_label_emoji(api):
    """Labels use the drawn icons in web/icons.js, so they look the same on every phone. Emoji stay only where they
    celebrate (the confetti, the medals on a day you've done, the end-of-unit cheer)."""
    icons = (ROOT / "web" / "icons.js").read_text(encoding="utf-8")
    for name in ("bolt", "sound", "book", "flag", "clock", "calendar", "play", "medal", "cap", "trophy", "fire", "retry"):
        assert f"{name}:" in icons, name
    for unit in ("plan", "prompt", "memory", "tools", "loop", "guardrails", "agent", "trace", "watch", "errors", "tests", "judge", "change"):
        assert f"{unit}:" in icons, unit
    assert 'P.knowledge = P.book' in icons and 'aria-hidden="true" focusable="false"' in icons
    # every page of the app loads it, the landing too
    assert "/static/icons.js" in api.get("/scorecard").text and "/static/icons.js" in api.get("/").text
    labels = {
        "web/xp.js": ["⚡", "📍", "🎯", "▶", "📅", "🎓"],
        "web/certificate.html": ["🎓", "⚡"],
        "web/landing.html": ["📖", "🎯", "🏅"],
        "web/tour.js": ["▶"],
        "web/desk.html": ["🎧", "🎬", "🔍", "🎫", "⏳", "🙋", "🤖", "↩️", "✨", "🛍️", "🔄", "📥", "🚨", "💬", "📇", "🧪", "📝", "📦", "✅", "⚠️"],
        "web/crm.html": ["📇", "🤖", "👤", "👀", "🔍", "🔎", "📦", "🚚", "🎫", "🔒", "💵", "↩️", "📝", "🛠️", "🚨", "💬"],
        "web/team.js": ["↩️", "⏳", "🙋", "🤖", "✅", "🚫", "🛒", "📦", "🚚", "🏠", "⚠️"],
    }
    # static HTML asks for one with <i data-ico="…">, drawn when the page loads
    assert "i[data-ico]" in icons and '<i data-ico="headset"' in (ROOT / "web" / "desk.html").read_text(encoding="utf-8")
    for file, emoji in labels.items():
        text = (ROOT / file).read_text(encoding="utf-8")
        for e in emoji:
            assert e not in text, f"{e} came back in {file}: use icon() from web/icons.js"
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert 'icon("bolt")' in lesson and 'icon("sound")' in lesson and "🔊" not in lesson and "🔇" not in lesson
    assert "⏱" not in lesson and "🔁" not in lesson


def test_the_lesson_rewards_count_up_buzz_and_level_up_in_a_sheet():
    """XP counts up to its new total, a phone buzzes on an answer (only with sound on), a level-up opens a sheet with
    Kai, and the sidebar shows your days in a row."""
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert "function count(el, to" in xp and "prefers-reduced-motion" in xp
    assert "function streak()" in xp and "learn.days" in xp and "days in a row" in xp
    assert "function levelUp(up" in xp and 'aria-modal' in xp and "Keep going" in xp and 'e.key === "Escape"' in xp
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "navigator.vibrate" in lesson and "if (!muted())" in lesson  # sound off means no buzz either
    assert "XP.levelUp(up" in lesson and "XP.count(" in lesson
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".lvup {" in css and ".lvup h2" in css


def test_the_tab_bar_has_penny_s_face_and_a_dot_for_a_unit_half_done(api):
    page = api.get("/shop").text
    assert 'class="tab-face"' in page and "/static/art/penny.svg" in page
    assert 'class=tab-dot hidden' in page or 'class="tab-dot" hidden' in page
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".tab-i {" in css and "tab-pill" in css
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert ".tab-dot" in xp and 'go?.kind !== "continue"' in xp


def test_the_switch_rows_and_the_colour_swatches_have_their_own_class_names():
    """The Switches panel's rows (.sw) and the store's colour swatches (.swatch) once shared a class name, so on a phone
    the swatch styles squashed the switch rows on top of each other."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".swatch" in css
    assert all(".swatch" in line for line in css.splitlines() if "var(--sw)" in line)  # a swatch's colour, only on .swatch
    server = (ROOT / "server.py").read_text(encoding="utf-8")
    assert 'class="swatch' in server and 'class="sw ' not in server and 'class="sw"' not in server


def test_your_progress_shows_your_profile_card_then_the_story(api):
    # Under the map until UAT row 615; now Your progress (/you) opens on it, and the map has none of it.
    page = api.get("/you").text
    assert 'id="me"' in page and page.index('<h1>Your progress</h1>') < page.index('id="me"') < page.index("Your first two weeks")
    assert 'id="me"' not in api.get("/units").text
    sc = (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    assert "art(`${look}.svg`)" in sc and "me-lv" in sc and "X.level()" in sc and "X.streak()" in sc
    assert '"Units"' in sc and '"Badges"' in sc and '"Missions"' not in sc and "X.count(" in sc


def test_penny_s_launcher_is_her_face_and_says_hello_once():
    w = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'face(bot, { size: "lg" })' in w and "cl-on" in w
    assert 'localStorage.setItem("cl.hello", "1")' in w and '!localStorage.getItem("cl.hello")' in w
    assert 'classList.contains("site")' in w  # only on the store, where you'd chat
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "@keyframes cl-hop" in css and "#cl-hello[hidden] { display: none; }" in css
    assert "#cl-launch:not(.is-open), #cl-hello { animation: none; }" in css  # reduce motion: no hop


def test_penny_has_a_picture_for_every_pose_in_the_chat_header(api):
    """Penny's floating avatar in web/widget.js: a cut-out picture per pose (some idle, some working), a blink frame
    for some, and a video loop for each pose in LOOPS. Every one is in web/art/penny/ and served; nothing in that
    folder is left unused, and every pose or state the chat asks for exists."""
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    names = lambda const: re.findall(r'"([\w-]+)"', widget.split(const)[1].split("]")[0])
    idle, working = names("const IDLE = ["), names("const WORKING = [")
    poses = idle + working
    assert len(idle) >= 2 and len(working) >= 2 and not set(idle) & set(working), (idle, working)
    blinks, loops = names("const BLINKS = ["), names("const LOOPS = new Set([")
    assert set(blinks) <= set(poses) and set(loops) <= set(poses), (blinks, loops)
    files = [f"{s}.webp" for s in poses] + [f"{s}-blink.webp" for s in blinks] + [f"{s}.mp4" for s in loops]
    for f in files:
        r = api.get(f"/static/art/penny/{f}")
        assert r.status_code == 200, f
        assert r.headers["content-type"] == ("video/mp4" if f.endswith(".mp4") else "image/webp"), f
    for s in poses + [f"{b}-blink" for b in blinks]:  # cut out, no frame: a WebP with alpha (VP8X, alpha flag)
        head = (ROOT / "web" / "art" / "penny" / f"{s}.webp").read_bytes()[:21]
        assert head[12:16] == b"VP8X" and head[20] & 0x10, f"{s}.webp has no transparency"
    on_disk = {p.name for p in (ROOT / "web" / "art" / "penny").iterdir() if p.suffix in (".webp", ".mp4")}
    assert on_disk == set(files), f"in web/art/penny/ but not used: {on_disk - set(files)}. A new pose? Add it to IDLE or WORKING."
    asked = re.findall(r'pose: "([\w-]+)"', widget) + re.findall(r'\["([\w-]+)", "', widget.split("function react(")[1].split("\n  }")[0])
    assert asked and set(asked) <= set(poses), set(asked) - set(poses)
    # where a pose says nothing, she varies it; a pose that says what she did is never among them
    neutral = dict(re.findall(r'(\w+): \[([^\]]+)\]', widget.split("const NEUTRAL = {")[1].split("};")[0]))
    neutral = {k: re.findall(r'"([\w-]+)"', v) for k, v in neutral.items()}
    assert set(neutral) == {"done", "working", "rest"} and all(len(v) >= 2 and set(v) <= set(poses) for v in neutral.values()), neutral
    meaning = {"celebrate", "thumbs-up", "bulb-wave", "binoculars", "reading", "meditating", "wonder"}
    assert not meaning & {p for v in neutral.values() for p in v}, neutral
    assert "pick(NEUTRAL.done)" in widget.split("function react(")[1] and "return pick(NEUTRAL.working)" in widget
    assert "pick(NEUTRAL.rest)" in widget.split("function fidget(")[1].split("})();")[0]
    first = dict(re.findall(r'(\w+): "([\w-]+)"', widget.split("const FIRST = {")[1].split("}")[0]))
    assert set(first) == {"idle", "working", "done"} and set(first.values()) <= set(poses), first
    for s in re.findall(r'show\("(\w+)"', widget):  # every state the chat shows has a first pose
        assert s in first, s
    # between turns the pill says just her name (no "is here to help"), and replies carry the local time, not "min ago"
    assert 'idle: ""' in widget.split("const WORDS = {")[1].split("}")[0] and "is here to help" not in widget
    assert "const when = (t)" in widget and "min ago" not in widget and "Just now" not in widget
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert '.cl-owl .cl-owl-b, .cl-owl-glow, .cl-steps li { animation: none; }' in css  # less motion: she keeps still
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in widget  # and doesn't blink
    # the small round faces everywhere else are the same owl: penny.svg holds her head
    assert "data:image/webp;base64," in (ROOT / "web" / "art" / "penny.svg").read_text(encoding="utf-8")


def test_penny_comes_alive_while_she_waits(api):
    """Idle, Penny does more than blink: now and then a small gesture (a head tilt, a hop or a wiggle) on her wave,
    and while you type she reads along and leans in; an empty box brings her wave back. On the landing she also
    glances around or holds her star for a few seconds (the store chat's fidget does that). None of it with less
    motion, and none while she thinks, talks, listens or has a person on the chat. The landing shows no tag when
    she used no tool, page, rule or person ("Her instructions alone" said nothing)."""
    page = api.get("/").text
    assert "instructions alone" not in page and "if (used.length) say(\"ld-used\"" in page
    gestures = ['"g-tilt"', '"g-hop"', '"g-wiggle"']
    calm = page.split("const calm = () =>")[1].split(";\n")[0]
    assert all(g in page for g in gestures) and "!still.matches" in calm and "!busy" in calm and '=== "wave"' in calm
    assert 'setPose(Math.random() < .5 ? "glance" : "star", 3000, true)' in page
    assert 'setPose(on ? "reading" : "wave", 0, true)' in page and 'face.classList.remove("reading", ...GESTURES)' in page
    for g in ("g-tilt", "g-hop", "g-wiggle", "reading"):
        assert f".ld-face.{g} > span {{ animation:" in page, g
    assert ".ld-face > span, .ld-live i::after, .ld-msg.in, .ld-poke, .ld-face.g-spin::after { animation: none !important; }" in page  # less motion

    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert all(g in widget for g in gestures)
    gesture = widget.split("(function gesture() {")[1].split("})();")[0]
    assert 'prefers-reduced-motion: reduce' in gesture and "resting()" in gesture and 'dataset.motion === "idle"' in gesture
    assert "!status.textContent" in gesture and 'panel.classList.contains("open")' in gesture
    assert "8000 + Math.random() * 4000" in gesture  # gentler than the landing: she sits above the answers
    typing = widget.split('input.addEventListener("input", () => {')[1].split("\n  });")[0]
    assert 'show("idle", { pose: "reading", motion: "read" })' in typing and "rest()" in typing and "resting()" in typing
    assert 'show("idle", { pose: "reading", motion: "read" })' in widget.split("function rest()")[1].split("\n  }")[0]
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    moving = css.split("@media (prefers-reduced-motion: no-preference) {")[1].split("\n}")[0]
    for g in ("g-tilt", "g-hop", "g-wiggle"):
        assert f".cl-owl.{g}[data-motion=\"idle\"] .cl-owl-b" in moving, g
    assert '.cl-owl[data-motion="read"] .cl-owl-b { animation: owl-lean' in moving


def test_a_tap_wakes_penny_from_her_nap():
    """The owner, 2026-12-20: "when penny sleeps, users tap her and wake her up". pennyIdle's wake() starts a fresh
    20 seconds; without it the nap's deadline stayed past and idle.pose() kept saying doze, so on the home page she
    said "Oh! I'm awake." and slept on. On the store her button, the bench's button and the top of the chat wake her
    with a hop (none with less motion), and each still does its own job: open the chat, or show how she decided."""
    faces = (ROOT / "web" / "faces.js").read_text(encoding="utf-8")
    wake = faces.split("function wake() {")[1].split("\n  }")[0]
    assert "clearTimeout(timer)" in wake and "deadline = 0" in wake and "wait(true)" in wake
    assert "return { wait, pose, wake };" in faces
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'const asleep = (el) => !!eyes && el?.dataset.pose === "doze";' in widget
    hop = widget.split("const hop = () => {")[1].split("\n  };")[0]
    assert "prefers-reduced-motion: reduce" in hop and 'owl.classList.add("g-hop")' in hop
    launch = widget.split('launch.addEventListener("click", () => {')[1].split("\n  });")[0]
    assert "open && asleep(launch)" in launch and "idle.wake()" in launch and "toggle(open)" in launch
    assert launch.index("idle.wake()") < launch.index("toggle(open)"), "awake before the chat opens, so it opens on peek"
    me = widget.split('me.addEventListener("click", (e) => {')[1].split("\n  });")[0]
    assert "if (asleep(owl)) { idle.wake(); rest(); hop(); }" in me and "openHow()" in me
    fab = widget.split('fab.addEventListener("click", () => {')[1].split("\n    });")[0]
    assert "asleep(fab)" in fab and "idle.wake()" in fab and "toggle(true)" in fab


def test_penny_shrinks_to_one_row_once_you_scroll_into_the_chat():
    """The chat's header: Penny is full size at the top of the conversation and one small row (owl beside the pill)
    once you've scrolled into it, so answers get the room. The log keeps the full header's padding (--cl-top isn't
    measured while she's small), so the messages don't move and the size can't flip back and forth. With less
    motion there's no glide. As you, the store's chat doesn't say who you are: the chip shows always on the Agent
    page (Testing as), and in the store only once you sign in as someone else."""
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert 'log.addEventListener("scroll"' in widget and 'topbar.classList.toggle("small"' in widget
    assert "if (!small) panel.style.setProperty(\"--cl-top\"" in widget
    for rule in (".cl-top.small .cl-head", ".cl-top.small .cl-me", ".cl-top.small .cl-owl", ".cl-top.small .cl-pill"):
        assert rule in css, rule
    assert re.search(r"prefers-reduced-motion: reduce\) \{ \.cl-head, \.cl-me, \.cl-owl, \.cl-pill \{ transition: none", css)
    assert "Signed in as you" not in widget and 'id="cl-who" hidden' in widget and "who.hidden = !onAgent && c.id === me.id;" in widget



def test_the_stores_chat_signs_in_as_another_customer_and_the_store_follows(api):
    """Penny's ··· menu on the store has Sign in as: every customer, you first. Picking one makes the store theirs
    (cl.customer, which the cart and Orders read, and their own chat), kept in cl.as until you go back. A chip says
    who you are while it isn't you, with no Back to Riley: the menu does that (the owner, 2026-12-22). The Agent page keeps the store's sign-in as it is: its Test as is
    the same list, for the bench only."""
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    cart = (ROOT / "web" / "cart.js").read_text(encoding="utf-8")
    assert "customerMenu(list, me);" in widget and "signInMenu" not in widget
    assert 'const as = list.find((c) => c.id === localStorage.getItem("cl.as")) || me;' in widget
    assert widget.index("const as = ") < widget.index('localStorage.getItem("cl.testAs")')  # Test as picks the bench's own
    menu = widget.split("function customerMenu(list, me) {")[1].split("\n  }\n")[0]
    assert '${onAgent ? "Test as" : "Sign in as"}</p>' in menu and 'data-as="${esc(c.id)}"' in menu and '(you)' in menu and "aria-pressed" in menu
    assert 'localStorage.setItem("cl.customer", c.id)' in menu and "restore();" in menu and 'new Event("cart-changed")' in menu
    assert 'localStorage.removeItem("cl.as")' in menu and 'localStorage.setItem("cl.as", c.id)' in menu
    assert "who.hidden = !onAgent && c.id === me.id;" in menu and "Signed in as <b>" in menu and "Back to" not in menu
    assert 'Signed in as ${p.you ? "you, " : ""}<b>' in cart
    people = api.get("/api/customers").json()
    assert people[0]["you"] and [p["id"] for p in people][1:] == ["cust_maya", "cust_jordan", "cust_sam", "guest"]
    assert people[-1]["guest"] and people[-1]["orders"] == []  # Guest is last: not signed in (tests/test_guest.py)
    assert api.get("/api/orders", params={"customer_id": "guest"}).json()["guest"]
    assert api.get("/api/checkout", params={"customer_id": "guest"}).json()["guest"]
    assert api.post("/api/checkout", json={"customer_id": "guest"}).json()["placed"] is False
    assert "data-sign-in" in cart and "[data-sign-in]" in widget and "/api/cart/claim" in widget
    # the button can show before the customers arrive: a press then waits for them, it isn't lost (found live, 2026-12-22)
    assert widget.index('closest("[data-sign-in]")') < widget.index('fetch("/api/customers")') and "if (early) signInAsYou();" in widget
    sam = api.get("/api/orders", params={"customer_id": "cust_sam"}).json()
    assert sam["name"] == "Sam Patel" and not sam.get("you") and [o["id"] for o in sam["orders"]] == ["CP-1003", "CP-1005"]

def test_your_progress_has_the_story_and_it_folds_once_unit_0_is_done(api):
    """Learn took in Progress, then gave it back (UAT row 615): Your progress (/you) has your level, the badges (each
    linked to its lesson), the hard cases, the story and your mistakes. The story folds once Unit 0 is done."""
    assert not (ROOT / "web" / "path.html").exists() and not (ROOT / "web" / "scorecard.html").exists()
    page = api.get("/units").text
    assert "window.PATH" in page and '<h1 class="sr">Learn</h1>' in page
    src = (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    assert '<details class="sc-story" id="story">' in src and '!isDone("plan")' in src
    assert src.index('class="sc-left"') < src.index('id="me"') < src.index('class="sc-right"')  # your card leads the left column
    assert "sc-day" not in src and "#day-" not in src, "no day cards"


def test_the_learn_tab_opens_a_list_of_units_and_your_progress(api):
    # On a phone, Learn is what's up next and every unit as a checklist, like the sidebar. Your progress is the You tab's
    # first page (UAT row 615).
    learn_tab, you_tab = server.tabs()[0], server.tabs()[-1]
    assert learn_tab[2][0] == "/units" and "/learn" not in learn_tab[2]
    assert you_tab[2] == ["/you", "/certificate", "/glossary"], "your progress, your certificate, then the word list"
    page = api.get("/units").text
    assert "window.PATH" in page and 'id="un-next"' in page and 'id="un-list"' in page
    src = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    assert 'aria-expanded="${open}"' in src and 'aria-current="step"' in src  # groups fold; your unit is marked
    assert "Then <b>Day" not in src and 'href="/scorecard"' not in src  # no days: the work is in the lessons
    assert '<h1 class="sr">Learn</h1>' in src  # the tab says Learn: the heading is for screen readers only
    # A group keeps its name as written, open or folded: no capitals when it opens.
    assert "text-transform: uppercase" not in src.split('.un-group[aria-expanded="true"] {')[1].split("}")[0]
    # A phone's group opens in place: drawing the list again took the tapped button away, and iOS Safari then sent
    # the page back to the top (the owner, 2026-12-18). So the .un-group tap returns before draw() (UAT row 773).
    tap = src.split('list.addEventListener("click"')[1].split("});")[0]
    at = tap.index('b.matches(".un-group")')
    assert at < tap.index("return;", at) < tap.index("draw();")
    # A unit hides the tab bar on a phone, so it has its own ways back to Learn: ✕ on top of every lesson, the foot
    # of the lesson list, and Back to Learn when the unit ends. Back a lesson moves to ‹ in the bottom bar.
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert '<a class="du-x" href="/units" aria-label="Roadmap"' in lesson and '<a class="du-sheet-out" href="/units">Roadmap</a>' in lesson
    assert '<a class="du-out" href="/units">Back to Learn</a>' in lesson and 'class="du-prev" data-go="-1"' in lesson
    # A wide screen has the sidebar, so it keeps ← for back a lesson; /units shows it the course map and how to
    # learn the course instead of jumping into your unit. The phone-only parts are hidden there by style.css.
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-x, .du-prev, .du-out { display: none; }" in css and "  .du-back { display: none; }" in css
    assert "location.replace(" not in src  # a laptop gets the page too: the course map and how to learn the course


def test_a_lesson_checks_your_work_where_you_do_it(api):
    # Loop's Max steps lesson has a Your work block; a unit page carries no list of days.
    page = api.get("/learn/loop").text
    assert "window.UNIT_DAYS" not in page
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "/api/progress/day/" in lesson and 'class="du-work"' in lesson and '<p class="du-work-h">Your work</p>' in lesson and "Now <b>Day" not in lesson


def test_a_lesson_s_own_check_names_no_terminal():
    # The course is hosted and for people who don't code: a Your work box said "Or check it in the terminal (free, no
    # model)" over `uv run python scripts/check.py 0`. A challenge's box named its pytest command and a git apply until
    # 2026-12-09: now a coding agent types the fix and the box is read on the page (challengeHtml), so neither names one.
    lesson = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    boxes = lesson[lesson.index("const challengeHtml = (day) =>"):lesson.index("const liveTag")]
    assert "Or check it in the terminal" not in lesson and "free, no model" not in lesson
    for gone in ("du-mcheck", "data-cmd", "git apply", "scripts/check.py", "uv run", "terminal"):
        assert gone not in boxes, gone
    assert "tests=0&since=" in lesson, "a lesson's check never runs the challenge tests"


def test_a_unit_that_names_the_bot_defines_bot():
    # Bug: Unit 12 · Watch's cost lesson opened on "the day ${esc(bot)}'s model failed", and watch.html has no bot:
    # the lesson threw "bot is not defined" and never drew (UAT row 210's sweep caught it).
    import re
    for f in sorted((ROOT / "web" / "learn").glob("*.html")):
        src = f.read_text(encoding="utf-8")
        if "esc(bot)" in src:
            assert re.search(r"\bbot = |const bot\b|, bot\b", src), f"{f.name} uses bot but never defines it"


@pytest.mark.private
def test_the_uat_browser_never_speaks_out_loud():
    # A headless Chromium on a Mac reads speechSynthesis out of the speakers: a sweep that pressed Unit 20's
    # "Read it aloud" said an order number out loud from nowhere. Every UAT context gets a silent speak().
    kit = (ROOT / "scripts" / "uat" / "kit.py").read_text(encoding="utf-8")
    assert "s.speak = (u) => { window.__said.push(u.text);" in kit
    assert "u.dispatchEvent(new Event('end'))" in kit  # a page waiting for the end (voice mode listens again) goes on
    ctx = kit[kit.index("def ctx("):kit.index("def page(")]
    assert "c.add_init_script(SILENT)" in ctx
    assert "new_context(" not in "".join(
        p.read_text(encoding="utf-8") for p in (ROOT / "scripts" / "uat").glob("*.py") if p.name != "kit.py")


def test_the_benchs_test_as_is_the_stores_menu_list_for_the_bench_only():
    """On the Agent page Test as is in Penny's ··· menu, the same list as the store's Sign in as (no dropdown under her
    name). It keeps its own pick (cl.testAs): the store's sign-in, the cart and Orders don't follow. The chip always
    says who you're testing as. UAT row 23 (scripts/uat/test_as_menu.py)."""
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "<label>Test as <select>" not in widget and ".cl-who select" not in css
    menu = widget.split("function customerMenu(list, me) {")[1].split("\n  }\n")[0]
    assert 'if (onAgent) localStorage.setItem("cl.testAs", c.id);' in menu
    bench = menu.split('if (onAgent) localStorage.setItem("cl.testAs", c.id);')[1].split("else {")[0]
    assert "cl.customer" not in bench and "cl.as" not in bench
    assert "if (onAgent) return;" in menu and menu.index("if (onAgent) return;") < menu.index('window.dispatchEvent(new Event("cart-changed"))')
    assert 'Testing as <b>${esc(c.name)}${c.you ? " (you)" : ""}</b>`' in menu


def test_the_bench_says_what_test_mode_is_in_its_badge_tip():
    """UAT row 395: the line about the copy of the store moved into the Test mode badge's tip, to keep the header short."""
    page = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "bench-sub" not in page and "bench-sub" not in css
    head = page[page.index('<header class="bench-h">'): page.index("</header>")]
    assert '<button type="button" class="bench-mode" id="bench-mode"' in head and 'aria-describedby="bench-tip"' in head
    tip = head[head.index('id="bench-tip"'):]
    assert "using a copy of the store" in tip and "stay here" in tip and "links to its trace" in tip
    assert head.count("copy of the store") == 1, "said once, in the tip"
    assert '.bench-mode::after { content: "?"' in css and ".bench-h.tip-open .bench-tip" in css
    q = css[css.index('.bench-mode::after { content: "?"'):]
    assert "opacity: 0" in q[:q.index("}")], "the ? stays hidden, like a lesson's dotted terms, until hover, focus or open"
    assert '.bench-mode[aria-expanded="true"]::after { opacity: 1; }' in css and "underline dotted" in css[css.index(".bench-mode {"):][:600]
    assert 'e.key === "Escape"' in page and 'head.classList.toggle("tip-open", open)' in page


def test_home_stays_in_view_when_the_sidebar_scrolls(api):
    """On a laptop the sidebar scrolls to your unit, which took Agent Classroom (the home link) out of sight. Its top
    row is pinned there now (UAT.md row 726), and the unit's own link is brought into view below that row, not under it."""
    page = api.get("/learn/judge").text
    assert '<div class="side-top"><a class="side-brand" href="/" title="Home">' in page
    css = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    pin = re.search(r"@media \(min-width: 861px\) \{ \.side-top \{([^}]*)\}", css)
    assert pin and "position: sticky" in pin[1] and "background: inherit" in pin[1]
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert 'el.querySelector(".side-top")?.getBoundingClientRect().bottom' in xp
