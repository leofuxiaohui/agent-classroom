"""The team's side of a store: notes and tags in the CRM, alerts for new tickets, one team password, and your own store's
customers and orders changed from the CRM. No model calls. The last three are off on Copper Pot and on the hosted site."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import server
from agent import alerts, demo, helpdesk, hosted, notes, storefile, team, tools
from agent.config import Switches
from agent.loop import system_prompt


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(notes, "DEFAULT_DIR", tmp_path)
    return TestClient(server.app)


# ---------- notes and tags ----------

def test_notes_and_tags_save_and_show(api):
    at = "/api/crm/customers/cust_maya"
    assert api.post(f"{at}/notes", json={"text": " Prefers email. ", "by": "Sam"}).status_code == 200
    api.post(f"{at}/notes", json={"text": "Second"})
    got = api.put(f"{at}/tags", json={"tags": ["VIP", "vip ", "  ", "Trade  buyer"]}).json()
    assert got["tags"] == ["VIP", "Trade buyer"] and [n["text"] for n in got["notes"]] == ["Second", "Prefers email."]
    assert got["notes"][1]["by"] == "Sam"
    assert api.get(at).json()["team"] == got
    assert next(c for c in api.get("/api/crm/customers").json() if c["id"] == "cust_maya")["tags"] == ["VIP", "Trade buyer"]
    left = api.delete(f"{at}/notes/{got['notes'][0]['id']}").json()
    assert [n["text"] for n in left["notes"]] == ["Prefers email."]


def test_notes_have_limits_and_drop_card_numbers(api):
    at = "/api/crm/customers/cust_maya"
    assert "4242" not in json.dumps(api.post(f"{at}/notes", json={"text": "Card 4242 4242 4242 4242"}).json())
    assert api.post(f"{at}/notes", json={"text": "x" * 1001}).status_code == 422
    assert api.post(f"{at}/notes", json={"text": "   "}).status_code == 409
    assert api.put(f"{at}/tags", json={"tags": [str(i) for i in range(7)]}).status_code == 409
    for who in ("nobody", "guest"):
        assert api.post(f"/api/crm/customers/{who}/notes", json={"text": "hi"}).status_code == 404


def test_penny_never_reads_a_note_or_a_tag(api, tmp_path):
    api.post("/api/crm/customers/cust_maya/notes", json={"text": "zebra-note"})
    api.put("/api/crm/customers/cust_maya/tags", json={"tags": ["zebra-tag"]})
    seen = json.dumps(api.get("/api/crm/customers/cust_maya").json()["bot_sees"])
    ctx = SimpleNamespace(customer_id="cust_maya", data_dir=tmp_path, links=[], switches=Switches())
    seen += json.dumps(tools.list_my_orders(ctx)) + json.dumps(tools.lookup_order(ctx, "CP-1001"))
    seen += system_prompt(tools.customer("cust_maya"), Switches()) + json.dumps(api.get("/api/customers").json())
    assert "zebra" not in seen


def test_a_reset_clears_the_notes(api):
    api.post("/api/crm/customers/cust_maya/notes", json={"text": "hi"})
    assert "notes.json" in demo.reset() and notes.get("cust_maya") == {"tags": [], "notes": []}


# ---------- alerts ----------

@pytest.fixture
def sent(monkeypatch):
    got = []
    monkeypatch.setattr(alerts, "_send", got.append)
    return got


def test_a_new_ticket_alerts_the_team_without_the_customers_words(sent):
    helpdesk.create("conv_1", "cust_maya", "My name is Maya and it smokes", "CP-1001", False, "", [])
    t = helpdesk.create("conv_2", "cust_maya", "x", "<!channel> http://evil", True, "", [])
    assert sent[0].startswith("A customer is waiting for a person about order CP-1001 (T-") and "/desk#T-" in sent[0]
    assert sent[1].startswith("URGENT") and "channel" not in sent[1] and "evil" not in sent[1]
    assert "Maya" not in "".join(sent) and "smokes" not in "".join(sent)
    helpdesk.escalate(t["id"])
    helpdesk.add_credit("cust_maya", "CP-1001", 40, "late", "waiting")
    helpdesk.add_credit("cust_maya", "CP-1002", 5, "late", "approved")
    assert len(sent) == 4 and "$40.00 store credit" in sent[3]


def test_evals_and_the_test_bench_send_no_alert(sent, tmp_path):
    box = tmp_path / "sandbox"
    box.mkdir()
    helpdesk.create("conv_1", "cust_maya", "x", "", True, "", [], data_dir=box)
    assert sent == []


def test_the_webhook_is_off_until_set_https_only_and_never_hosted(monkeypatch):
    monkeypatch.delenv("ALERT_WEBHOOK", raising=False)
    assert alerts.webhook() == ""
    for url, ok in (("https://hooks.slack.com/x", True), ("http://hooks.slack.com/x", False), ("http://localhost:9/x", True), ("file:///etc", False)):
        monkeypatch.setenv("ALERT_WEBHOOK", url)
        assert bool(alerts.webhook()) is ok, url
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setenv("ALERT_WEBHOOK", "https://hooks.slack.com/x")
    assert alerts.webhook() == ""


def test_the_post_arrives_and_a_dead_webhook_is_quiet(capsys):
    got = []

    class Hook(BaseHTTPRequestHandler):
        def do_POST(self):
            got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Hook)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/secret-path"
    alerts._post(url, "hello")
    srv.server_close()
    assert got == [{"text": "hello"}]
    alerts._post(url, "hello")  # nobody there now
    assert "alert not sent" in (out := capsys.readouterr().out) and "secret-path" not in out


# ---------- the team password ----------

@pytest.fixture
def locked(api, monkeypatch):
    monkeypatch.setenv("TEAM_PASSWORD", "a long test phrase")

    async def soon(_):
        pass
    monkeypatch.setattr(team.asyncio, "sleep", soon)
    return api


def test_with_no_password_nothing_changes(api):
    assert api.get("/desk").status_code == 200 and "visitor" not in api.get("/desk").text.split("<body")[1][:60]
    assert api.get("/team").status_code == 404 and api.post("/team", content="key=x").status_code == 404
    assert len(api.get("/api/customers").json()) > 1


def test_a_visitor_reaches_only_the_shop_and_the_chat_as_a_guest(locked):
    for path in ("/shop", "/cart", "/checkout", "/orders", "/health", "/team"):
        assert locked.get(path, follow_redirects=False).status_code == 200, path
    assert ' visitor"' in locked.get("/shop").text
    assert [c["id"] for c in locked.get("/api/customers").json()] == ["guest"]
    for call in (locked.get("/api/orders?customer_id=cust_maya"), locked.get("/api/cart?customer_id=cust_maya"),
                 locked.get("/api/chat/conv_1/updates?customer_id=cust_maya"),
                 locked.post("/api/chat", json={"message": "hi", "customer_id": "cust_maya"}),
                 locked.post("/api/cart/claim", json={"customer_id": "cust_maya"})):
        assert call.status_code == 401
    assert locked.get("/", follow_redirects=False).headers["location"] == "/shop"
    assert locked.get("/desk", follow_redirects=False).headers["location"] == "/team?next=/desk"


def test_every_route_but_the_listed_ones_asks_for_the_password(locked):
    """Deny by default: a route added tomorrow is closed. This list is what a stranger can reach."""
    every = {*server.app.openapi()["paths"], *(getattr(r, "path", "") for r in server.app.routes)}  # the schema has the routers' too
    assert "/robots.txt" in every and "/mcp" in every and len(every) > 150, len(every)
    open_ = {p for p in every if team.PUBLIC.fullmatch(p.replace("{", "").replace("}", ""))}
    assert {p for p in open_ if not p.startswith("/phone")} == {
        "/shop", "/shop/{category}", "/shop/{category}/{product}", "/cart", "/checkout", "/orders", "/orders/{order_id}",
        "/articles/{slug}", "/skin/{name}", "/health", "/robots.txt", "/team", "/api/e", "/api/cart", "/api/cart/add",
        "/api/cart/remove", "/api/cart/quantity", "/api/cart/claim", "/api/checkout", "/api/orders", "/api/customers",
        "/api/chat", "/api/chat/{conversation_id}/updates"}
    for path in ("/api/tickets", "/api/crm/customers", "/api/crm/customers/cust_maya", "/api/customers/cust_maya/profile", "/api/traces",
                 "/api/monitor", "/api/review/items", "/api/credits", "/api/config", "/api/agent", "/shopx", "/api/chatx", "/team/out"):
        assert locked.get(path, follow_redirects=False).status_code in (401, 303), path
    for path in ("/api/demo/reset", "/api/kai", "/api/config", "/api/crm/customers", "/api/tickets/T-1/claim", "/mcp", "/team/out"):
        assert locked.post(path, json={}).status_code == 401, path


def test_the_password_opens_it_and_a_new_one_signs_everyone_out(locked, monkeypatch):
    assert locked.post("/team", content="key=wrong&next=/crm").status_code == 403
    r = locked.post("/team", content="key=a+long+test+phrase&next=/crm", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/crm"
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "phrase" not in cookie and "Secure" not in cookie
    assert locked.get("/api/tickets").status_code == 200 and len(locked.get("/api/customers").json()) > 1
    assert "signed in" in locked.get("/team").text
    monkeypatch.setenv("TEAM_PASSWORD", "another one")
    assert locked.get("/api/tickets").status_code == 401
    monkeypatch.setenv("TEAM_PASSWORD", "a long test phrase")
    assert locked.post("/team/out", follow_redirects=False).status_code == 303
    assert locked.get("/api/tickets").status_code == 401


def test_the_sign_in_never_sends_you_to_another_site(locked):
    for bad in ("https://evil.example", "//evil.example", "/\\evil.example", "javascript:alert(1)", ""):
        assert team.local(bad) == "/desk", bad
    assert "evil" not in locked.get("/team?next=//evil.example").text
    r = locked.post("/team", content="key=a+long+test+phrase", headers={"x-forwarded-proto": "https"}, follow_redirects=False)
    assert "Secure" in r.headers["set-cookie"]


def test_wrong_guesses_wait_in_one_line(monkeypatch):
    monkeypatch.setenv("TEAM_PASSWORD", "right")
    waits, inside = [], []

    async def slow(s):
        inside.append(1)
        assert len(inside) == 1
        waits.append(s)
        inside.pop()

    async def go():
        monkeypatch.setattr(team, "_wrong", asyncio.Lock())
        monkeypatch.setattr(team.asyncio, "sleep", slow)
        return await asyncio.gather(*(team.right("no") for _ in range(5)), team.right("right"))
    assert asyncio.run(go()) == [False] * 5 + [True] and waits == [1] * 5


def test_the_password_and_alerts_never_turn_on_on_the_hosted_site(monkeypatch):
    monkeypatch.setenv("TEAM_PASSWORD", "x")
    monkeypatch.setattr(hosted, "HOSTED", True)
    assert not team.on() and team.member() and team.may_be("cust_maya") and not storefile.editable()


# ---------- your own store's customers and orders ----------

HEAD = "order_id,customer_id,customer_name,customer_email,item,total,status,delivered_on,purchased_from,final_sale\n"
GOOD = HEAD + "B-1,c1,Ana Ruiz,ana@example.com,Loaf,8.50,delivered,2026-11-01,us,no\nB-2,c2,Bo Chen,bo@example.com,Cake,40,shipped,,us,no\n"


@pytest.fixture
def mine(api, tmp_path, monkeypatch):
    """The CRM on a store of your own, in a temp folder."""
    orders = tmp_path / "orders.csv"
    orders.write_text(GOOD, encoding="utf-8")
    store = SimpleNamespace(name="stores/x", orders=orders, live=tmp_path / "live")
    store.live.mkdir()
    monkeypatch.setattr(storefile, "STORE", store)
    monkeypatch.setattr(storefile, "CUSTOMERS", tmp_path / "customers.csv")
    monkeypatch.setattr(tools, "ORDERS_FILE", orders)
    return api


def test_copper_pots_records_cant_be_changed(api):
    assert not storefile.editable() and "window.STORE_EDIT = false" in api.get("/crm").text
    assert api.post("/api/crm/customers", json={"name": "X"}).status_code == 404
    assert api.put("/api/crm/customers/cust_maya", json={"name": "X"}).status_code == 404
    assert api.post("/api/crm/orders", json={"csv": GOOD, "replace": True}).status_code == 404


def test_add_and_edit_a_customer_and_an_upload_keeps_the_edit(mine):
    new = mine.post("/api/crm/customers", json={"name": 'Cy "Cy", Ltd', "email": "cy@example.com"}).json()
    assert mine.put("/api/crm/customers/c1", json={"name": "Ana Diaz", "email": "ana@new.example"}).status_code == 200
    names = lambda: {c["id"]: c["name"] for c in mine.get("/api/crm/customers").json()}
    assert names() == {"c1": "Ana Diaz", "c2": "Bo Chen", new["id"]: 'Cy "Cy", Ltd'}
    assert mine.post("/api/crm/orders", json={"csv": GOOD, "replace": True}).status_code == 200
    assert names()["c1"] == "Ana Diaz" and tools.customer(new["id"])["email"] == "cy@example.com"
    for bad in ({"name": " "}, {"name": "X", "email": "nope"}, {"name": "X", "email": "BO@example.com"}):
        assert mine.post("/api/crm/customers", json=bad).status_code == 409, bad
    assert mine.put("/api/crm/customers/nobody", json={"name": "X"}).status_code == 404


def test_an_upload_says_what_it_would_do_first_and_keeps_the_old_file(mine, tmp_path):
    new = HEAD + "B-2,c2,Bo Chen,bo@example.com,Cake,40,delivered,2026-12-01,us,no\nB-3,c3,Di Fox,,Tart,12,processing,,us,\n"
    said = mine.post("/api/crm/orders", json={"csv": "\ufeff" + new}).json()
    assert said == {"problems": [], "orders": 2, "customers": 2, "now": 2, "dropped": 1}
    assert tools.ORDERS_FILE.read_text(encoding="utf-8") == GOOD  # a check changes nothing
    done = mine.post("/api/crm/orders", json={"csv": "\ufeff" + new, "replace": True}).json()
    assert (tmp_path / "live" / done["backup"]).read_text(encoding="utf-8") == GOOD
    assert [o["id"] for o in tools.orders()] == ["B-2", "B-3"]


@pytest.mark.parametrize("text, says", [
    ("", "No orders in it"), ("a,b\n1,2\n", "Missing columns: customer_id"),
    (GOOD + "b-1,c1,Ana,,Loaf,1,shipped,,us,no\n", "used twice"),
    (HEAD + "B-1,c1,Ana,,Loaf,$8,shipped,,us,no\n", "isn't a number"),
    (HEAD + "B-1,c1,Ana,,Loaf,nan,shipped,,us,no\n", "0 or more"),
    (HEAD + "B-1,c1,Ana,,Loaf,8,delivered,2026-13-40,us,no\n", "should look like"),
    (HEAD + "B-1,guest,Ana,,Loaf,8,shipped,,us,no\n", "can't be guest"),
    (HEAD + "B-1,c1,Ana,,Loaf,8,lost,,us,no\n", "use one of"),
])
def test_a_bad_file_is_refused_with_the_row_and_changes_nothing(mine, text, says):
    assert any(says in p for p in mine.post("/api/crm/orders", json={"csv": text}).json()["problems"])
    assert mine.post("/api/crm/orders", json={"csv": text, "replace": True}).status_code == 409
    assert tools.ORDERS_FILE.read_text(encoding="utf-8") == GOOD
