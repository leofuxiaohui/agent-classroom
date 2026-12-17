"""The ROI calculator (/tools/roi, workshop/roi_calc.py): a free page where anyone works out what an AI customer
service agent saves, costs to run and keep up, when it pays back, and the resolution rate it needs. The sum runs in the
browser (web/tools/roi.js); these tests check the page, what search engines read, and that the numbers the page states
in words agree with the sum and with the measured model table."""
import hashlib
import html
import json
import re

import pytest
from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT
from workshop import roi_calc

TOOLS = ROOT / "web" / "tools"
JS = (TOOLS / "roi.js").read_text(encoding="utf-8")
BODY = (TOOLS / "roi.html").read_text(encoding="utf-8")
client = TestClient(server.app)


def _defaults() -> dict[str, float]:
    line = re.search(r"^const D = \{(.*)\};$", JS, re.M).group(1)
    return {k: float(v.strip('"')) for k, v in re.findall(r'(\w+): ("?[\d.]+"?)', line)}


def roi(chats, ticket, res, reopen, cpc, build, upkeep, **_):
    """The page's sum, line for line (draw() in roi.js)."""
    resolved = chats * res / 100
    real = resolved - resolved * reopen / 100
    costs = chats * cpc + upkeep
    net = real * ticket - costs
    be = costs / ticket / (1 - reopen / 100) / chats
    return {"net": net, "pay": build / net if net > 0 else None, "be": be, "per_real": costs / real}


def _page() -> str:
    r = client.get(roi_calc.PATH)
    assert r.status_code == 200
    return r.text


def test_the_page_is_public_with_its_faq_and_structured_data():
    page = _page()
    assert "<title>AI customer service agent ROI calculator | " in page
    assert "<h1>AI customer service agent ROI calculator</h1>" in page
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    found = [x for b in blocks for x in (b if isinstance(b, list) else b.get("@graph", [b]))]
    kinds = {x["@type"]: x for x in found}
    app = kinds["WebApplication"]
    assert app["isAccessibleForFree"] is True and app["offers"]["price"] == "0" and app["url"].endswith("/tools/roi")
    assert [q["name"] for q in kinds["FAQPage"]["mainEntity"]] == [q for q, _ in roi_calc.FAQ]
    assert [i["name"] for i in kinds["BreadcrumbList"]["itemListElement"]][-1] == "ROI calculator"
    for q, a in roi_calc.FAQ:
        # each question shows with its answer, as on the RAG simulator: nothing to open
        assert f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' in page
    assert "<details>" not in page.split('class="faq"')[1].split("</section>")[0] and 'class="sticker"' not in page
    assert not re.search(r"\{[A-Z]+\}", page), "a field in roi.html was left unfilled"


def test_the_top_nav_marks_tools_as_here():
    # The bar's Tools opens the free tools page (HOME_SOP D7), and a tool's page marks it, as a post marks Blog.
    bar = _page().split('<nav aria-label="Site">', 1)[1].split("</nav>", 1)[0]
    assert re.findall(r"aria-current", bar) == ["aria-current"] and '<a href="/tools" aria-current="page">Tools</a>' in bar


def test_search_engines_and_ai_assistants_can_find_it():
    assert "/tools/roi</loc>" in client.get("/sitemap.xml").text
    assert "/tools/roi): " in client.get("/llms.txt").text
    post = seo.post("how-to-measure-an-ai-support-agent-roi")
    assert "](/tools/roi)" in post["body"]


def test_unit_15_ends_on_a_row_to_the_calculator():  # UAT row 669
    src = (ROOT / "web" / "learn" / "value.html").read_text(encoding="utf-8")
    assert 'tool: { href: "/tools/roi", label: "Try it in the ROI calculator" },' in src


def test_the_faq_states_what_the_sum_gives():
    d = _defaults()
    assert d == {"chats": 2000, "ticket": 4, "mins": 8, "rate": 30, "res": 40, "reopen": 6, "cpc": 0.00021, "build": 5000,
                 "upkeep": 800}
    assert d["mins"] / 60 * d["rate"] == d["ticket"]  # the $4 a chat is 8 minutes at $30 an hour, as the FAQ says
    base, flat = roi(**d), roi(**{**d, "cpc": 2})
    assert round(base["be"] * 100) == 11 and round(flat["be"] * 100) == 64
    faq = dict(roi_calc.FAQ)
    rate = faq["What resolution rate does an AI service agent need to pay off?"]
    assert "near 11% resolved" in rate and "at $2 a chat it needs about 64%" in rate
    start = faq["Where do the starting numbers come from?"]
    assert f"{d['chats']:,.0f} chats a month" in start and f"${d['ticket']:.0f} of a person's time a chat" in start
    assert f"({d['mins']:.0f} minutes at ${d['rate']:.0f} an hour)" in start
    assert f"{d['res']:.0f}% resolved and {d['reopen']:.0f}% of those coming back" in start
    assert f"gpt-6-luna for ${d['cpc'] * 1000:.2f} per 1,000 chats" in start
    # and the result the page opens on: saves $2,208 a month, pays back in 2.3 months
    assert round(base["net"]) == 2208 and f"{base['pay']:.1f}" == "2.3"
    assert flat["net"] < 0 and flat["pay"] is None


def test_the_cost_table_and_the_model_chips_match_the_measured_run():
    work = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8")
    assert f"run [`{roi_calc.RUN}`]" in work and (ROOT / "benchmarks" / "runs" / roi_calc.RUN).is_dir()
    for model in ("gpt-6-luna", "claude-haiku-5-5", "claude-sonnet-5-5"):
        measured = re.search(rf"^\| {model} \|.*\| ~\$([\d.]+) \|$", work, re.M).group(1)
        assert f"<tr><td>{model}</td><td>${measured}</td></tr>" in BODY
        per_chat = float(measured) / 1000
        assert f'data-cpc="{per_chat:g}">{model} · ${per_chat:g}</button>' in BODY
        assert re.search(rf"^  {per_chat:g}: \".*{model}", JS, re.M), f"roi.js says nothing for {model}'s chip"
    assert _defaults()["cpc"] == pytest.approx(float(re.search(r"^\| gpt-6-luna \|.*\| ~\$([\d.]+) \|$", work, re.M).group(1)) / 1000)


def test_the_reopen_window_is_the_courses_48_hours():
    # Unit 15 counts a chat as reopened if the customer writes back about the same thing within 48 hours.
    assert "within 48 hours" in (ROOT / "web" / "learn" / "value.html").read_text(encoding="utf-8")
    assert "Come back within 48 hours" in BODY and "reopen within 48 hours" in JS
    assert not re.search(r"\b7 days\b|\bseven days\b", BODY + JS)


def test_step_2_has_no_row_of_dots():
    # The owner, 2026-12-16: the rate reads as "4 in 10 resolved by the agent", with no row of ten dots under it.
    assert not re.search(r'\bdots\b', BODY + JS + (TOOLS / "roi.css").read_text(encoding="utf-8"))
    assert 'id="resSay"' in BODY and "in 10</b> resolved by the agent" in JS


@pytest.mark.parametrize("name", ["Agentforce", "Salesforce", "Intercom", "Zendesk", "Fin ", "Decagon", "Sierra"])
def test_it_names_no_vendor(name):
    words = BODY + JS + " ".join(q + a for q, a in roi_calc.FAQ) + roi_calc.DESCRIPTION
    assert name not in words


def test_it_links_lessons_and_posts_that_exist():
    from tests.test_blog import lesson_ids
    units = seo.core_units()
    for href, name, _ in roi_calc.COURSE:
        key, anchor = href.removeprefix("/learn/").split("#")
        assert anchor in lesson_ids(key), href
        n, _ = units[key]
        assert name.startswith(f"Unit {n}: "), f"{href} is in Unit {n}"
        page = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
        assert re.search(rf'id: "{anchor}", short: "\S+ {re.escape(name.split(": ", 1)[1])}"', page), f"{href}: the lesson's name"
    slugs = {p["slug"] for p in seo.posts()}
    assert set(roi_calc.POSTS) <= slugs
    page = _page()
    for s in roi_calc.POSTS:
        assert f'href="/blog/{s}">{html.escape(seo.post(s)["title"])}</a>' in page
    assert f'href="{seo.REPO}/blob/main/web/tools/roi.js"' in page and 'href="/tools/rag"' in page and 'href="/tools"' in page


def test_the_break_even_bar_is_a_real_range_input():  # UAT row 676
    # The bar under step 2 is a range input over the drawing, so a mouse, a finger and the arrow keys all set the rate.
    assert '<input id="resRange" type="range" min="0" max="100" step="1" aria-label="Chats it resolves, in percent">' in BODY
    assert 'breaks even at ${pct(w)}' in JS and "it can't break even" in JS and "loses money at every rate" in JS


def test_the_payback_line_is_a_picture_with_its_words_for_screen_readers():  # UAT row 676
    assert '<svg id="payLine" aria-hidden="true">' in BODY
    assert '<div class="paid" id="paid" aria-hidden="true" hidden>' in BODY and 'id="payTip" aria-hidden="true"' in BODY
    assert '<span class="sr"> After ${span(pay)} months:' in JS
    # with less motion the sticker doesn't pop (the line already moves at once: moveLine checks calm())
    assert re.search(r"prefers-reduced-motion: reduce\)[^@]*\.paid\.pop \{ animation: none; \}", (TOOLS / "roi.css").read_text(encoding="utf-8"), re.S)


def test_the_payback_line_ends_where_the_sum_does():  # UAT row 676
    d = _defaults()
    start = roi(**d)
    assert round(-d["build"] + 12 * start["net"]) == 21491
    assert round(-d["build"] + 6 * start["net"]) == 8245  # the tip at month 6
    assert round(-d["build"] + 12 * roi(**{**d, "cpc": 2})["net"]) == -26504
    assert round(-d["build"] + 12 * roi(**{**d, "res": 60})["net"]) == 39539


def _span(pay):
    # span() in roi.js: a year, or longer when it pays back late, in steps of six months up to three years
    return 12 if not pay or pay <= 9 else min(36, -(-pay * 1.3 // 6) * 6)


def test_the_line_runs_a_year_or_longer_in_whole_months():  # UAT row 676
    assert "Math.min(36, Math.ceil((pay * 1.3) / 6) * 6) : 12" in JS
    assert "[3, 6, 9, 12, 15, 18].find((s) => M % s === 0 && M / s <= most) || M" in JS
    d = _defaults()
    assert _span(roi(**{**d, "build": 30000})["pay"]) == 18 and round(-30000 + 18 * roi(**d)["net"]) == 9736
    # every span gets whole-month ticks, five at most on a laptop and three on a phone
    for pay in [None, 2.3, 9.5, 12, 15, 20, 25, 40, 100]:
        m = _span(pay)
        for most in (5, 3):
            step = next((s for s in (3, 6, 9, 12, 15, 18) if m % s == 0 and m / s <= most), m)
            assert m % step == 0 and m / step <= most, (pay, m, most)


def test_a_card_taller_than_the_window_sticks_by_its_foot():  # UAT row 676
    # At $2 the result is taller than the window: stuck by its top, its share button would sit below the fold.
    assert "innerHeight - card.offsetHeight - 16" in JS


def test_a_touch_keeps_its_month_tip():  # UAT row 676
    # pointerleave fires after a finger lifts, so only a mouse that leaves takes the tip away
    assert 'if (e.pointerType !== "mouse") return;' in JS


def test_the_waterfall_numbers_its_bars_as_the_lines_of_the_sum():  # UAT row 689
    # Time saved, Running it, Upkeep, Left over: lines 3, 4, 5 and 6 of the sum, each a button that finds its line.
    assert '<svg id="fallChart" role="group"' in BODY and 'id="fallHint">point at a bar to find its line<' in BODY
    for name, line in (('"Time saved"', 3), ('"Running it"', 4), ('"Upkeep"', 5), ('"Left over" : "Lost"', 6)):
        assert re.search(re.escape(name) + r"[^}]*line: " + str(line), JS), name
    assert 'role: "button"' in JS and 'e.key === "Enter"' in JS and "fall(now)" in JS
    d = _defaults()
    # the bars step down from what a person's time saved to what's left: the sum's own lines 3 to 6
    saved = d["chats"] * d["res"] / 100 * (1 - d["reopen"] / 100) * d["ticket"]
    assert round(saved) == 3008 and round(saved - d["chats"] * d["cpc"] - d["upkeep"]) == round(roi(**d)["net"]) == 2208


def test_the_page_assets_are_served_and_versioned_by_content():
    page = _page()
    for name in ("roi.js", "roi_csv.js", "roi.css"):
        url = re.search(rf'/static/tools/{re.escape(name)}\?v=(\w+)', page)
        assert url and url.group(1) == hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]
        assert client.get(url.group(0)).status_code == 200


def test_the_card_downloads_a_csv_to_change_in_a_spreadsheet():  # UAT row 693 (scripts/uat/roi_csv.py checks the sum)
    page = _page()
    assert 'id="csv"' in page and ">Download as CSV</button>" in page and 'id="share"' not in page
    assert page.index("/static/tools/roi_csv.js") < page.index("/static/tools/roi.js")
    csv = (TOOLS / "roi_csv.js").read_text(encoding="utf-8")
    assert "window.roiCSV" in csv and 'download = "roi-calculator.csv"' in JS and "roiCSV(n," in JS
    # the sheet keeps the sum's rules: res and come-backs capped at 100, as draw() does
    assert 'Math.min(v("res"), 100)' in JS and 'Math.min(v("reopen"), 100)' in JS
