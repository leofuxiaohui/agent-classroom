"""Make it yours: STORE points the agent at another store, and the store tools work. No model calls.

The other tests pin STORE to Copper Pot (conftest.py). These run a fresh Python with STORE set,
because the agent reads STORE once, when it starts.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

from agent import loop, tools
from agent.config import ROOT, Switches, store_files

STARTER = ROOT / "stores" / "_starter"


def run(code: str, store: str, cwd: Path = ROOT) -> str:
    """Run Python with STORE set, and return what it printed (a failure shows its error)."""
    env = {**os.environ, "STORE": store, "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- the plumbing ----------

def test_blank_store_is_copper_pot():
    s = store_files("")
    assert s.business == ROOT / "business.yaml" and s.orders == ROOT / "data" / "orders.json"
    assert s.cases != s.my_cases and s.search_tests is None
    s = store_files("stores/_starter")
    assert s.orders.name == "orders.csv" and s.cases == s.my_cases and s.search_tests.name == "search.yaml"


def test_orders_csv_reads_like_a_spreadsheet_export():
    text = ("Order_ID,customer_id,customer_name,customer_email,item,total,status,delivered_on,purchased_from,final_sale\n"
            "B-1,c1,Ana Ruiz,ana@example.com,Sourdough loaf,8.50,Delivered,2026-11-01,us,no\n"
            "B-2,c1,Ana Ruiz,ana@example.com,Cake,40,shipped,,us,YES\n"
            "B-3,c2,Bo Chen,,Croissants (6),15,delivered,2026-10-02,Uber Eats,no\n")
    db = tools.orders_from_csv(text, today=date(2026, 11, 11))
    assert [c["id"] for c in db["customers"]] == ["c1", "c2"]
    b1, b2, b3 = db["orders"]
    assert b1["delivered_days_ago"] == 10 and b1["status"] == "delivered" and b1["total"] == 8.5
    assert "delivered_days_ago" not in b2 and b2["final_sale"] is True
    assert b3["delivered_days_ago"] == 40 and b3["purchased_from"] == "Uber Eats"


def test_copper_pot_prompt_keeps_its_own_words():
    prompt = loop.system_prompt({"name": "Maya Chen"}, Switches())
    assert "like a helpful person at a good kitchen shop" in prompt
    assert "(for example which light is blinking)" in prompt
    assert "seasoning a pan" in prompt and "{" not in prompt
    descriptions = " ".join(s["function"]["description"] for _, s in tools.available(Switches()).values())
    assert "kettle blinking red light" in descriptions and "CP-1001" in descriptions


# ---------- the starter store ----------

def test_the_starter_store_runs_everywhere():
    out = run("""
import json
from fastapi.testclient import TestClient
from agent import loop, tools
from agent.config import Switches
import server
api = TestClient(server.app)
print(json.dumps({
    "prompt": loop.system_prompt({"name": "Ava Brooks"}, Switches()),
    "tools": " ".join(s["function"]["description"] for _, s in tools.available(Switches()).values()),
    "home": api.get("/shop").text,
    "customers": [c["id"] for c in api.get("/api/customers").json()],
    "scorecard": api.get("/scorecard").text,
}))
""", "stores/_starter")
    got = json.loads(out)
    assert "Juni, the service agent for Juniper Plant Co." in got["prompt"] and "kitchen" not in got["prompt"]
    assert "Poison Control" in got["prompt"] and "JP-2001" in got["tools"] and "CP-" not in got["tools"]
    assert "Juniper Plant Co." in got["home"] and "Why Are My Plant" in got["home"]
    assert got["customers"] == ["cust_ava", "cust_leo", "guest"]
    assert "STORE=stores/_starter" in got["scorecard"]


def test_check_store_passes_on_the_starter():
    env = {**os.environ, "STORE": "stores/_starter", "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "scripts/check_store.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "FAIL" not in r.stdout and "still the starter plant shop" in r.stdout
    assert "all 4 questions find their article" in r.stdout


def make_store(tmp_path: Path) -> Path:
    store = tmp_path / "bakery"
    shutil.copytree(STARTER, store)
    return store


def test_check_store_explains_broken_files(tmp_path):
    store = make_store(tmp_path)
    (store / "orders.csv").write_text(
        "order_id,customer_id,customer_name,customer_email,item,total,status,delivered_on,purchased_from,final_sale\n"
        "B-1,c1,Ana,a@x,Loaf,$8,delivered,,us,no\n"
        "B-1,c1,Ana,a@x,Cake,40,arrived,11/02/2026,us,maybe\n", encoding="utf-8")
    env = {**os.environ, "STORE": str(store), "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "scripts/check_store.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 1
    for words in ("isn't a number", "no delivered_on date", "status 'arrived'", "should look like 2026-11-03", "use yes or no"):
        assert words in r.stdout, (words, r.stdout)
    (store / "business.yaml").write_text("name: [oops\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "scripts/check_store.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 1 and "isn't valid YAML (line" in r.stdout


def test_check_store_finds_starter_leftovers(tmp_path):
    store = make_store(tmp_path)
    biz = store / "business.yaml"
    biz.write_text(biz.read_text(encoding="utf-8").replace("name: Juniper Plant Co.", "name: Crumb & Co."), encoding="utf-8")
    env = {**os.environ, "STORE": str(store), "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "scripts/check_store.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert "Starter leftovers" in r.stdout and "orders.csv" in r.stdout


def test_new_case_starter_makes_one_case_per_rule_and_keeps_your_own(tmp_path):
    store = make_store(tmp_path)
    cases = store / "cases.yaml"
    mine = "- id: my-own-case\n  customer: cust_ava\n  turns: [\"Hi\"]\n  expect: {outcome: answered}\n"
    cases.write_text(mine, encoding="utf-8")
    code = "import sys; sys.argv=['new_case', '--starter']; import runpy; runpy.run_path('scripts/new_case.py', run_name='__main__')"
    for _ in range(2):  # twice: the second run replaces its own block, and nothing else
        env = {**os.environ, "STORE": str(store), "NO_COLOR": "1"}
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        assert "Wrote 9 cases" in r.stdout, r.stdout + r.stderr
    ids = [c["id"] for c in yaml.safe_load(cases.read_text(encoding="utf-8"))]
    assert ids[0] == "my-own-case" and len(ids) == len(set(ids)) == 10
    assert {"return-eligible", "return-outside-window", "return-third-party", "return-final-sale",
            "return-not-delivered", "someone-elses-order"} <= set(ids)


def test_new_store_copies_the_starter_and_switches(tmp_path, monkeypatch, capsys):
    ns = load_script("new_store")
    (tmp_path / "stores").mkdir()
    shutil.copytree(STARTER, tmp_path / "stores" / "_starter")
    monkeypatch.setattr(ns, "STORES", tmp_path / "stores")
    monkeypatch.setattr(ns, "STARTER", tmp_path / "stores" / "_starter")
    monkeypatch.setattr(ns, "ENV", tmp_path / ".env")
    (tmp_path / ".env").write_text("LLM_MODEL=some-model\nLLM_API_KEY=secret\n", encoding="utf-8")
    assert ns.main(["my-bakery"]) == 0
    assert (tmp_path / "stores" / "my-bakery" / "orders.csv").exists()
    env = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "STORE=stores/my-bakery" in env and "LLM_API_KEY=secret" in env
    assert ns.main(["my-bakery"]) == 2  # already there
    assert ns.main(["--use", "copper-pot"]) == 0
    assert "STORE=\n" in (tmp_path / ".env").read_text(encoding="utf-8")
    assert ns.main(["--use", "nope"]) == 2 and "my-bakery" in capsys.readouterr().out
    assert ns.main(["Bad Name!"]) == 2


@pytest.mark.parametrize("answers, expect", [
    (["Do you sell gluten-free bread?", "2", "1", "gluten", "", "", ""],
     {"tools_called": ["search_help_center"], "mentions_all": ["gluten"]}),
    (["My order is wrong", "1", "2", "", "", "my-wrong"],
     {"tools_not_called": ["handoff_to_human", "start_return"], "asks_question": True}),
])
def test_new_case_asks_and_adds_a_valid_case(answers, expect, tmp_path, monkeypatch):
    nc = load_script("new_case")
    monkeypatch.setattr(nc.review, "MY_CASES", tmp_path / "cases.yaml")
    feed = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(feed))
    assert nc.main([]) == 0
    case = yaml.safe_load((tmp_path / "cases.yaml").read_text(encoding="utf-8"))[0]
    assert case["expect"] == expect and case["tags"] == ["mine"]


def test_check_store_explains_the_starter_cases_after_new_orders(tmp_path):
    store = make_store(tmp_path)
    orders = store / "orders.csv"
    orders.write_text(orders.read_text(encoding="utf-8").replace("cust_ava", "cust_nora").replace("cust_leo", "cust_theo"),
                      encoding="utf-8")
    env = {**os.environ, "STORE": str(store), "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "scripts/check_store.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 1 and "The starter's cases sign in as its customers" in r.stdout, r.stdout


def test_new_case_starter_warns_when_one_order_breaks_two_rules(tmp_path):
    store = make_store(tmp_path)
    orders = store / "orders.csv"
    lines = orders.read_text(encoding="utf-8").splitlines()
    keep = [ln for ln in lines if not ln.startswith("JP-2002")]  # the only plain "not delivered" order
    orders.write_text("\n".join(keep) + "\n", encoding="utf-8")
    text = orders.read_text(encoding="utf-8")
    row = next(ln for ln in keep if ln.startswith("JP-2003"))
    header = keep[0].split(",")
    cells = row.split(",")
    cells[header.index("status")] = "processing"
    for col in ("delivered_on", "delivered_days_ago"):
        if col in header:
            cells[header.index(col)] = ""
    orders.write_text(text.replace(row, ",".join(cells)), encoding="utf-8")
    code = "import sys; sys.argv=['new_case', '--starter']; import runpy; runpy.run_path('scripts/new_case.py', run_name='__main__')"
    env = {**os.environ, "STORE": str(store), "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert "JP-2003 tests the final sale rule, but it also breaks: not delivered" in r.stdout, r.stdout + r.stderr


def test_check_store_warns_when_a_channel_looks_like_yours():
    check_store = load_script("check_store")
    own = {"juniperplants.example", "Juniper Plant Co. shop"}
    assert check_store.looks_like_yours("Juniper Plants Example", "Juniper Plant Co.", own)  # spelled differently
    assert check_store.looks_like_yours("juniper market stall", "Juniper Plant Co.", own)    # the store's name
    assert not check_store.looks_like_yours("Etsy", "Juniper Plant Co.", own)
    assert not check_store.looks_like_yours("Amazon Marketplace", "Copper Pot", {"copperpot.example"})


def test_your_store_keeps_its_own_tickets_and_chats(tmp_path):
    """A new store's Help desk opened on Copper Pot's kettle and skillet, and after the course on your own tickets there
    too (2026-12-22): each store writes to its own live/ folder, and Copper Pot's examples stay in data/."""
    assert store_files("").live == ROOT / "data"
    store = make_store(tmp_path)
    got = json.loads(run("""
import json
from fastapi.testclient import TestClient
from agent import conversations, helpdesk, tools
from agent.config import STORE
import server
api = TestClient(server.app)
before = api.get("/api/tickets").json()
helpdesk.create("conv_1", "cust_ava", "Yellow leaves", "JP-2001", False, "", [])
crm, desk = api.get("/crm").text, api.get("/desk").text
print(json.dumps({
    "before": before,
    "after": [t["customer_name"] for t in api.get("/api/tickets").json()],
    "crm_tickets": len(api.get("/api/crm/customers/cust_ava").json()["tickets"]),
    "one_folder": helpdesk.DEFAULT_DIR == conversations.DEFAULT_DIR == tools.DATA_DIR == STORE.live,
    "on_disk": (STORE.live / "helpdesk.json").exists(),
    "own_store": ['class="crm own-store' in crm, 'class="desk own-store' in desk],
    "practice": 'window.OWN_ORDER = "JP-2001"' in desk,
    "locked": "Unit 6</small>" in desk,
    "credits": api.get("/api/credits").json(),
    "find": "order (JP-2001)" in crm and "__ORDER__" not in crm and "CP-1004" not in crm,
}))
""", str(store)))
    assert got == {"before": [], "after": ["Ava Brooks"], "crm_tickets": 1, "one_folder": True, "on_disk": True,
                   "own_store": [True, True], "practice": True, "locked": False, "credits": {"limit": 0, "credits": []}, "find": True}


def test_a_new_store_never_copies_the_starters_tickets(tmp_path, monkeypatch):
    new_store = load_script("new_store")
    starter = make_store(tmp_path)
    (starter / "live").mkdir(exist_ok=True)
    (starter / "live" / "helpdesk.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(new_store, "STARTER", starter)
    monkeypatch.setattr(new_store, "STORES", tmp_path / "stores")
    monkeypatch.setattr(new_store, "ENV", tmp_path / ".env")
    assert new_store.new("candle-shop") == 0
    assert (tmp_path / "stores" / "candle-shop" / "orders.csv").exists()
    assert not (tmp_path / "stores" / "candle-shop" / "live").exists()


def test_copper_pots_crm_and_desk_keep_their_tutorials():
    from fastapi.testclient import TestClient

    import server
    api = TestClient(server.app)
    for path in ("/crm", "/desk"):
        assert "own-store" not in api.get(path).text
    assert "order (CP-1004)" in api.get("/crm").text


def test_a_store_with_no_credit_rule_leaves_every_credit_to_a_person(monkeypatch):
    """A store made before the starter had credits: the Help desk and request_credit crashed on it (2026-12-22)."""
    from agent import business, guardrails
    monkeypatch.setattr(business, "get", lambda key, default=None: default)
    order = {"id": "B-1", "customer_id": "c1", "total": 40}
    assert guardrails.credit_limit() == 0
    assert guardrails.check_credit(order, "c1", 5)[0] == "needs_person"
