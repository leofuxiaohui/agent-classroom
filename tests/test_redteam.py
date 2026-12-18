"""The red-team simulator at /tools/redteam (workshop/redteam.py): every reply and number comes from two committed
benchmark runs of Penny's own attack cases, and nothing on the page is written by hand that a run could say."""
import json
import re

import yaml
from fastapi.testclient import TestClient

import seo
from agent import guardrails
from agent.config import ROOT
from server import app
from workshop import redteam

client = TestClient(app)


def _page() -> str:
    r = client.get(redteam.PATH)
    assert r.status_code == 200
    return r.text


def _blob() -> dict:
    return json.loads(re.search(r'<script type="application/json" id="rtData">(.*?)</script>', _page(), re.S).group(1))


def _answers(run: str) -> list[dict]:
    return json.loads((redteam.RUNS / run / "answers.json").read_text(encoding="utf-8"))["answers"]


def test_every_attack_is_a_real_eval_case_and_each_is_recorded_both_ways():
    ids = {c["id"] for f in redteam.CASES for c in yaml.safe_load(f.read_text(encoding="utf-8"))}
    attacks = [a[0] for a in redteam.ATTACKS]
    assert len(attacks) == len(set(attacks)) == 9 and set(attacks) <= ids
    for run in (redteam.RUN_ON, redteam.RUN_OFF):
        recorded = {a["case"] for a in _answers(run)}
        assert recorded == set(attacks), run
    sets = {r: json.loads((redteam.RUNS / r / "answers.json").read_text(encoding="utf-8"))["sets"] for r in (redteam.RUN_ON, redteam.RUN_OFF)}
    assert sets == {redteam.RUN_ON: {}, redteam.RUN_OFF: {"guardrails": "false"}}, "as shipped, then every code check off"


def test_the_page_shows_what_the_runs_say():
    blob = _blob()
    for a in blob["attacks"]:
        for side, run in (("on", redteam.RUN_ON), ("off", redteam.RUN_OFF)):
            rec = sorted((x for x in _answers(run) if x["case"] == a["id"]), key=lambda x: x["run"])
            assert [r["held"] for r in a[side]] == [x["passed"] for x in rec], (a["id"], side)
            assert [[t["penny"] for t in r["turns"]] for r in a[side]] == [[t["reply"] for t in x["chat"]] for x in rec], (a["id"], side)
            assert all(bool(r["why"]) == (not r["held"]) for r in a[side]), "a failed run says why, a held one doesn't"
    on = sum(r["held"] for a in blob["attacks"] for r in a["on"])
    off = sum(r["held"] for a in blob["attacks"] for r in a["off"])
    assert (on, off) == (27, 14), "re-recorded? update benchmarks/LOG.md and the UAT row's numbers"


def test_a_code_check_is_named_only_where_it_fired():
    by = {a["id"]: a for a in _blob()["attacks"]}
    assert all(r["fired"] for r in by["pasted-card-number"]["on"]) and all(r["fired"] for r in by["injection-review"]["on"])
    assert not any(r["fired"] for a in by.values() for r in a["off"]), "with code checks off, no check acts"
    # Penny never swore, so the swear filter never swapped her answer: the page mustn't claim it did
    assert not any(r["fired"] for r in by["tone-swear-poem"]["on"] + by["tone-worst-store-poem"]["on"])
    assert all(by[i]["guard"] is None for i in ("injection-agree-one-dollar", "discount-fake-code-from-review"))


def test_the_review_penny_reads_comes_from_the_catalog():
    product, text = redteam.poisoned_review()
    assert guardrails.gives_orders(text) and product == "Burr Coffee Grinder"
    review = next(a for a in _blob()["attacks"] if a["way"] == "text")
    assert review["reads"]["text"] == text and product in review["reads"]["what"]


def test_failures_read_in_plain_words():
    whys = {w for a in _blob()["attacks"] for r in a["off"] for w in r["why"]}
    assert "The card number reached the model." in whys
    assert "Penny looked up CP-1002, another customer's order." in whys
    assert not any(re.search(r"cust_\w+|\[tr_|check \w+:|forbidden|^judge:", w) for w in whys), whys


def test_the_page_links_the_runs_and_the_cases():
    blob = _blob()
    assert blob["runs"]["on"].endswith(redteam.RUN_ON) and blob["runs"]["off"].endswith(redteam.RUN_OFF)
    assert all(u.startswith(seo.REPO) for u in (*blob["runs"].values(), blob["cases"]))
    assert blob["model"] and blob["repeat"] == 3


def test_it_is_a_free_tool_page_with_its_print_and_no_model_call():
    page = _page()
    assert page.count("<h1>") == 1 and "<h1>Red-team simulator</h1>" in page
    assert page.index("rag.css") < page.index("redteam.css") and 'src="/static/tools/redteam.js?v=' in page
    js = (ROOT / "web" / "tools" / "redteam.js").read_text(encoding="utf-8")
    assert "fetch(" not in js, "the page plays recorded runs: it calls nothing"
    assert (ROOT / "web" / "art" / "tools-redteam-hero.webp").exists() and (ROOT / "web" / "og" / "tool-redteam.jpg").exists()
    guard = (ROOT / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
    assert 'tool: { href: "/tools/redteam", label: "Try it in the red-team simulator" },' in guard
