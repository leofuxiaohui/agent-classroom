"""The Watch pages, easier to follow (UAT row 526): in the order the units meet them, each saying how far it zooms out,
Monitor's alerts one line per kind, Traces 50 at a time, and Review leading with the question."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

WEB = Path(__file__).resolve().parent.parent / "web"
read = lambda name: (WEB / name).read_text(encoding="utf-8")
client = TestClient(server.app)


def test_watch_runs_close_up_to_wide_as_the_units_meet_them():
    # Traces is Unit 8, Review Unit 9, Monitor Unit 12: the sidebar had them the other way round.
    watch = dict(server.NAV)["Watch"]
    assert [h for h, _ in watch] == ["/traces", "/review", "/monitor"]
    side = client.get("/units").text
    part = side[side.index("<h2>Watch</h2>"):side.index("<h2>You</h2>")]
    assert re.findall(r'href="(/\w+)"', part) == ["/traces", "/review", "/monitor"]
    for line in ("One answer", "One chat", "The whole week"):
        assert f"<small>{line}</small>" in part


def test_the_watch_tab_on_a_phone_opens_traces_first():
    html = client.get("/units").text
    tab = re.search(r'<a[^>]*href="(/\w+)"[^>]*data-tab="watch"|<a[^>]*data-tab="watch"[^>]*href="(/\w+)"', html)
    assert tab and "/traces" in tab.groups()


def test_monitor_lists_one_line_per_kind_of_alert():
    mon = read("monitor.html")
    assert "const kinds = [...new Set(hits.map((a) => a.alert))]" in mon
    assert 'class="mn-day"' in mon  # each day it crossed the line is a chip that opens that day
    assert "kinds.map(kind)" in mon and "hits.map((a) =>\n" not in mon


def test_the_flags_tile_names_each_check_in_plain_words():
    mon = read("monitor.html")
    from evals import code_checks
    flag = re.search(r"const FLAG = \{(.*?)\};", mon, re.S).group(1)
    words = set(re.findall(r"(\w+):", flag))
    assert set(code_checks.CHECKS) <= words  # every check, with or without the day 5 challenge's patch applied
    patch = (Path(__file__).resolve().parent.parent / "solutions" / "day-5-challenge.patch").read_text(encoding="utf-8")
    assert words <= set(code_checks.CHECKS) | set(re.findall(r'^\+    "(\w+)": \w+,$', patch, re.M))  # and no made-up ones
    assert 'Object.keys(t.flags).map(esc).join(", ")' not in mon  # the raw names
    assert '<span title="${esc(k)}">' in mon  # still there for whoever wants the code name


def test_traces_draws_fifty_at_a_time_and_always_the_one_you_linked():
    tr = read("traces.html")
    assert 'const PAGE = matchMedia("(max-width: 520px)").matches ? 20 : 50;' in tr and 'id="tr-page"' in tr  # a phone, 20
    assert "items.slice(0, limit)" in tr
    assert "if (at >= limit) limit =" in tr  # a /traces#tr_... far down still opens
    assert "if (asked !== paged) { paged = asked; limit = PAGE; }" in tr  # a new filter starts at 50 again


def test_a_one_turn_conversation_has_a_slim_header():
    tr = read("traces.html")
    assert "turns.length === 1 ? `<b>${esc(who(first.customer_id))}</b> · ${esc(new Date(first.started_at).toLocaleDateString(" in tr
    assert "1 turn" not in tr.replace("turns.length === 1", "")


def test_a_chat_inside_one_minute_shows_one_time():
    # "8:49 PM to 8:49 PM" said nothing: the end time shows only when it's a different minute.
    tr = read("traces.html")
    assert 'clock(last.started_at) === clock(first.started_at) ? "" : ` to ${clock(last.started_at)}`' in tr


def test_review_leads_with_the_question_and_makes_a_case_only_from_a_fail():
    rv = read("review.html")
    item = rv[rv.index("function drawList()"):rv.index("function drawSummary")]
    assert item.index('class="q"') < item.index('class="rv-id"')
    assert 'document.querySelector(".rv-case-link").hidden = lab !== "fail" && i.id !== linked;' in rv
    # A lesson (Unit 10's d25), Traces and the Help desk link here to make a case: the chat they open keeps the button.
    assert 'let linked = params.get("id");' in rv and "id = linked = f.id" in rv
