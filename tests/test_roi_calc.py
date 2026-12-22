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


def roi(chats, ticket, res, reopen, cpc, build, upkeep, handoff=0, ramp=0, **_):
    """The page's sum, line for line (draw(), cum() and payOf() in roi.js)."""
    resolved = chats * res / 100
    real = resolved - resolved * reopen / 100
    h = handoff / 100
    costs = chats * cpc + upkeep
    extra = (chats - real) * ticket * h  # every chat a person still takes is h slower
    net = real * ticket - extra - costs
    be = (costs + chats * ticket * h) / (ticket * (1 + h)) / (1 - reopen / 100) / chats
    k = real * ticket * (1 + h)  # what the resolved chats are worth at the full rate
    R = ramp if k > 0 else 0

    def cum(m):
        if not R or m >= R:
            return -build + net * m - (k * R / 2 if R else 0)
        return -build + (net - k) * m + k * m * m / (2 * R)

    pay = None
    if net > 0:
        pay = (build + k * R / 2) / net
        if R and pay < R:
            a, b = k / (2 * R), net - k
            pay = (-b + (b * b + 4 * a * build) ** 0.5) / (2 * a)
    return {"net": net, "pay": pay, "be": be, "per_real": costs / real, "extra": extra, "climb": k * R / 2, "cum": cum}


def _page() -> str:
    r = client.get(roi_calc.PATH)
    assert r.status_code == 200
    return r.text


def test_the_page_is_public_with_its_faq_and_structured_data():
    page = _page()
    assert "<title>AI customer service ROI calculator | " in page
    assert "<h1>AI customer service ROI calculator</h1>" in page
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
    assert re.findall(r"aria-current", bar) == ["aria-current"] and '<a href="/tools" aria-current="page">Playground</a>' in bar


def test_search_engines_and_ai_assistants_can_find_it():
    assert "/tools/roi</loc>" in client.get("/sitemap.xml").text
    assert "/tools/roi.md): " in client.get("/llms.txt").text
    post = seo.post("how-to-measure-an-ai-support-agent-roi")
    assert "](/tools/roi)" in post["body"]


def test_unit_15_ends_on_a_row_to_the_calculator():  # UAT row 669
    src = (ROOT / "web" / "learn" / "value.html").read_text(encoding="utf-8")
    assert 'tool: { href: "/tools/roi", label: "Try it in the ROI calculator" },' in src


def test_the_faq_states_what_the_sum_gives():
    d = _defaults()
    assert d == {"chats": 2000, "ticket": 4, "mins": 8, "rate": 30, "res": 40, "reopen": 6, "cpc": 0.00021, "build": 5000,
                 "upkeep": 800, "handoff": 0, "ramp": 0}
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
    for name, line in (('"Time saved"', 3), ('"Running it"', 4), ('"Upkeep"', 5), ('"Hand-offs"', 6)):
        assert re.search(re.escape(name) + r"[^}]*line: " + str(line), JS), name
    # the last bar is the line after the costs: 6, or 7 when slower hand-offs add a bar and a line (UAT row 699)
    assert re.search(r'"Left over" : "Lost"[^}]*line: bars\.length \+ 3', JS) and "if (n.extra > 0) bars.push(" in JS
    assert "cw = W / bars.length" in JS
    # five bars on a phone: a name wider than its column breaks onto two lines, and the bars rise a line (UAT row 699)
    assert "probe.getComputedTextLength() > cw - 6" in JS and 'svg("tspan", { x: cx, dy: 13 }' in JS
    assert "const BB = B + (bars.some((b) => b.wrap) ? 13 : 0);" in JS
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


def test_slower_hand_offs_cost_a_line_of_their_own():  # UAT row 699
    # A box under step 2: every chat a person still takes is that much slower. At 0% (the start) nothing changes.
    assert '<input id="handoff" type="number" min="0" max="200" step="5" inputmode="decimal">' in BODY
    d = _defaults()
    assert roi(**d)["extra"] == 0 and round(roi(**d)["net"]) == 2208
    slow = roi(**{**d, "handoff": 20})
    # 2,000 − 752 = 1,248 chats reach a person, each 20% of $4 slower: $998, so $1,209 is left, and it needs 27% resolved
    assert round(slow["extra"]) == 998 and round(slow["net"]) == 1209 and round(slow["be"] * 100) == 27
    assert "<b>Slower hand-offs.</b>" in JS and 'WORDS[h > 0 ? 9 : 8]' in JS and '<span id="lineCount">Eight</span> lines' in BODY
    assert "A hand-off can take a person longer" not in BODY, "What this leaves out no longer lists what the sum now counts"


def test_a_climb_to_the_full_rate_bends_the_payback_line():  # UAT row 699
    assert '<input id="ramp" type="number" min="0" max="24" step="1" inputmode="numeric">' in BODY
    d = _defaults()
    # 3 months from 0% to 40%: it saves k × 3 ÷ 2 = $4,512 less on the way, so ($5,000 + $4,512) ÷ $2,208 = 4.3 months
    r = roi(**{**d, "ramp": 3})
    assert round(r["climb"]) == 4512 and f"{r['pay']:.1f}" == "4.3"
    assert f"{roi(**{**d, 'handoff': 20, 'ramp': 3})['pay']:.1f}" == "8.6"
    # a small build pays back while it still climbs: the running total is $0 at that month, and the line has no jump
    small = roi(**{**d, "build": 500, "ramp": 3})
    assert small["pay"] < 3 and abs(small["cum"](small["pay"])) < 1e-6 and f"{small['pay']:.1f}" == "2.1"
    assert abs(small["cum"](3 - 1e-9) - small["cum"](3)) < 1e-3
    assert "function cum({ b, net, k, R }, m)" in JS and "function payOf({ b, net, k, R })" in JS


def test_a_build_of_nothing_has_nothing_to_pay_back():  # UAT row 700
    assert '"Build to pay back"' in JS and '"None"' in JS and '"you put $0 to build it"' in JS
    assert "Nothing to build, so nothing to pay back." in JS and '"nothing to build"' in JS


def test_a_box_past_its_limit_is_set_back_with_a_note():  # UAT row 700
    assert "const CAP = { res: 100, reopen: 100, handoff: 200, ramp: 24, t_cache: 100 };" in JS
    assert "% is the most, so it's set to ${cap}%." in JS and "It can't be below 0, so it's set to 0." in JS
    # numbers in a link are checked as typed ones are
    assert 'for (const el of document.querySelectorAll(".roi input[type=number]")) clamp(el);' in JS
    # ...and a box set back inside a closed fold opens it, so its note shows
    assert 'el.closest("details")?.setAttribute("open", "");' in JS


def test_the_address_and_share_keep_your_numbers():  # UAT row 700
    # The FAQ says a copied link holds the numbers you typed: the address follows them, and Share and the CSV use it.
    assert "history.replaceState(history.state, \"\", url)" in JS and "keep();" in JS
    assert 'const long = location.href.split("#")[0]' in JS and "roiCSV(n, shareUrl())" in JS
    assert "Share.now(long)" in JS, "shared, the numbers go as a short link once the site has made one (workshop/links.py)"
    assert "window.shareUrl ? window.shareUrl() : location.origin + location.pathname" in seo.TOOL_SHARE_JS
    assert "only the numbers you typed" in dict(roi_calc.FAQ)["Is what I type saved?"]


def test_the_result_says_the_hours_it_frees():  # UAT row 699
    # 752 chats that stay resolved × 8 minutes = 100 hours, 0.6 of a 160-hour month
    d = _defaults()
    real = d["chats"] * d["res"] / 100 * (1 - d["reopen"] / 100)
    assert round(real * d["mins"] / 60) == 100 and f"{real * d['mins'] / 60 / 160:.1f}" == "0.6"
    assert '<p class="hours" id="hours"></p>' in BODY and "of a person's time a month" in JS and "of a full-time person." in JS


def test_other_sites_can_show_the_calculator_in_a_frame():  # UAT row 731
    """/tools/roi/embed is the form, the result and the sum alone, kept out of search, its links opening a new tab;
    the page's card gives the code to paste, with a plain link under the frame that names the tool."""
    r = client.get(roi_calc.EMBED)
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
    e = r.text
    assert '<meta name="robots" content="noindex, follow">' in e and "index, follow, max-snippet" not in e
    assert f'<link rel="canonical" href="http://testserver{roi_calc.PATH}">' in e and '<base target="_blank">' in e
    for need in ('id="result"', 'id="sum"', 'id="fall"', 'id="csv"', 'id="pb"', 'id="how"'):
        assert need in e, need
    for gone in ('class="bl-bar', 'class="faq"', "Learn why", 'id="embedCode"', 'class="bl-foot', "roi-hero"):
        assert gone not in e, gone
    assert "roiHeight" in e and "parent.postMessage" in e
    assert roi_calc.EMBED not in client.get("/sitemap.xml").text  # one page for search: /tools/roi
    code = roi_calc.embed_code("https://example.com")
    assert '<iframe src="https://example.com/tools/roi/embed"' in code and f'title="{roi_calc.TITLE}"' in code
    assert f'<a href="https://example.com/tools/roi">{roi_calc.TITLE}</a>' in code
    assert 'e.origin==="https://example.com"' in code
    assert roi_calc.embed_code("https://example.com/sub").count('e.origin==="https://example.com"') == 1
    page = client.get(roi_calc.PATH).text
    box = re.search(r'<textarea id="embedCode"[^>]*>(.*?)</textarea>', page, re.S).group(1)
    assert html.unescape(box) == roi_calc.embed_code("http://testserver")
    assert page.index('id="embed"') < page.index("<h2>Learn why</h2>")
    assert "shareUrl = () =>" in JS and '.replace("/tools/roi/embed", "/tools/roi")' in JS  # the CSV's link is the page
