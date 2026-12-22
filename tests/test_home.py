"""The home page's machine checks (HOME_SOP.md). The home page is `/`, web/landing.html. Each test names the rule it
guards. A finding a review makes that the owner hasn't OK'd yet is an xfail(strict=True) with the SOP rule in its
reason: it passes while the gap is there, and fails the day the copy is fixed, so the xfail comes off with the fix.
Run: uv run pytest -q tests/test_home.py
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from test_ai_tells import PATTERN

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
# The words a visitor can read: no CSS, no comments. Script strings stay in (Kai's chips, the closing card's lines).
WORDS = re.sub(r"<!--.*?-->", " ", re.sub(r"<style.*?</style>", " ", HTML, flags=re.S), flags=re.S)
TEXT = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", WORDS))
# Prose only: no scripts either (JS has its own -- and comments).
PROSE = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", WORDS, flags=re.S)))


def section(id_):
    """One section's markup, by its id."""
    return re.search(rf'<section class="[^"]*" id="{id_}">(.*?)</section>', HTML, re.S).group(1)


def test_no_em_dash_and_en_dash_only_in_ranges():  # E2
    assert "—" not in PROSE and " -- " not in PROSE, "HOME_SOP E2: no dashes as connectors"
    loose = [PROSE[max(0, m.start() - 20):m.end() + 20] for m in re.finditer("–", PROSE) if not re.match(r"\d–\d", PROSE[m.start() - 1:m.end() + 1])]
    assert not loose, f"HOME_SOP E2: an en dash only joins two numbers (1–7): {loose}"


def test_no_ai_tells():  # E1, the same list the course and the blog use
    hits = [TEXT[max(0, m.start() - 30):m.end() + 30] for m in PATTERN.finditer(TEXT)]
    assert not hits, f"HOME_SOP E1: rewrite in plain words: {hits}"


def test_hero_has_at_most_two_buttons():  # A2
    ctas = re.search(r'<p class="ld-ctas"[^>]*>(.*?)</p>', HTML, re.S)
    assert ctas, "the hero's buttons live in .ld-ctas"
    assert 1 <= ctas.group(1).count("<a ") <= 2, "HOME_SOP A2: one main button and at most one other in the hero"


def test_the_market_numbers_and_the_table_stay_cut():  # B2, F2: the owner cut both on 2026-12-10
    for gone in ("ld-tbl", "PwC", "Jobs Barometer", "69%", 'id="why-here"'):
        assert gone not in HTML, f"HOME_SOP B2: {gone} was cut with the redesign; ask before bringing it back"


def test_the_cast_is_current():  # C1
    assert "rosa" not in TEXT.lower(), "HOME_SOP C1: Rosa is gone"
    for name in ("Penny", "Kai", "Copper Pot"):  # Riley comes from the store's data at load time (C1, by eye)
        assert name in PROSE, f"HOME_SOP C1: {name} is on the page"


def test_penny_wears_her_own_art():  # G1, the skins never touch Penny
    srcs = re.findall(r'(?:src="|ART = ")(/static/art/[^"]*penny[^"]*)', HTML)
    assert srcs and all(s.startswith("/static/art/penny/") and "paper" not in s for s in srcs), f"HOME_SOP G1: {srcs}"


def test_fde_is_spelled_out_where_it_first_appears():  # C2: the AI Engineer path names FDEs, and says what they are
    assert HTML.count("FDE") == 1 and "FDEs (forward deployed engineers)" in HTML


def test_course_words():  # C3: unit and lesson, never "Day N", and "step" only for the agent's loop or this page's own map
    assert not re.search(r"\bDay \d", TEXT), "HOME_SOP C3: no 'Day N'"
    assert not re.search(r"\b(Step|Lesson) \d+\b(?! of)", TEXT), "HOME_SOP C3: a unit is 'Unit N'; a lesson is 'Lesson N of M'"


def test_internal_links_resolve():  # D1
    import server
    client = TestClient(server.app)
    paths = sorted({p for p in re.findall(r'href="(/[^"#?]*)', WORDS)})
    assert paths, "the page links into the site"
    def opens(path):  # here, or on another site: the course's public copy sends an Art piece to agentclassroom.dev
        r = client.get(path, follow_redirects=False)
        while r.is_redirect and r.headers["location"].startswith("/"):
            r = client.get(r.headers["location"], follow_redirects=False)
        return r.status_code == 200 or (r.is_redirect and "://" in r.headers["location"])
    bad = [p for p in paths if not opens(p)]
    assert not bad, f"HOME_SOP D1: these links don't open: {bad}"


def test_anchor_links_have_a_target():  # D1
    ids = set(re.findall(r'\bid="([^"]+)"', HTML))
    missing = sorted({a for a in re.findall(r'href="#([^"$]+)"', HTML)} - ids)
    assert not missing, f"HOME_SOP D1: these #links go nowhere: {missing}"



def test_the_hero_stands_straight():  # G3: the heading's lines, no tilt and no step in, at any width
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    rules = re.findall(r"(\.ld-hero h1[^{]*)\{([^}]*)\}", css)
    assert rules, "the hero's heading rules are in the page's style"
    bent = [sel.strip() for sel, body in rules if re.search(r"rotate|margin-left|translate", body)]
    assert not bent, f"HOME_SOP G3: the hero's lines stand straight on one left edge: {bent}"



def test_the_heading_acts_itself_out_once():  # G10, A1: Break it. cracks, Prove it works. fills and takes a tick; the page as written is the end
    h1 = re.search(r'<h1 id="ld-h1">(.*?)</h1>', HTML, re.S).group(1)
    assert re.sub(r"<i\b.*?</i>", "", h1, flags=re.S) == '<span>Build it.</span><span class="bk" data-w="Break it.">Break it.</span><span class="pv">Prove it works.</span>', \
        "HOME_SOP A1: the heading's words are the owner's; the drawings are extra, and the two pieces Break it. snaps into draw its own words (data-w)"
    assert h1.count('aria-hidden="true"') == 3 and all(f'class="{k}"' in h1 for k in ("ld-crack", "ld-fill", "ld-tick"))
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    assert css.count('content: attr(data-w) / "";') == 1, "the pieces' words have no words to read again: a screen reader reads Break it. once"
    cuts = re.findall(r"\.ld-hero h1 \.bk::(?:before|after) \{[^}]*clip-path: polygon\(([^)]*)\)", css)
    line = re.search(r'class="ld-crack".*?d="M([^"]*)"', h1).group(1).replace(" L", ",").split(",")
    pts = [" ".join(f"{float(v):g}%" if v != "0" else "0" for v in xy.split()) for xy in line]
    assert len(cuts) == 2 and all(", ".join(pts) in c for c in cuts), "both pieces are cut by the one line the crack draws, so they meet"
    plays = re.findall(r"^  (\.ld-hero h1[^{]*)\{ animation:", css, re.M)
    assert plays and all(".ld-play" in p for p in plays), f"each beat runs only under .ld-play, so the static page is the end: {plays}"
    assert 'if (!still.matches) $("#ld-h1").classList.add("ld-play");' in HTML, "under less motion it never plays"
    assert "@keyframes ldFill { from { transform: scaleX(0); } }" in css, "the fill ends as written (scaleX 1), so less motion and no script show it full"


def test_the_closing_skyline_counts_every_lesson():  # G10, B3: a tile per lesson, worked out from the units, never typed
    import server
    from workshop import coach, learn
    n = sum(len(coach.lesson_minutes(k)) for k, _ in learn.UNITS)
    got = [server._lesson_count(h.rsplit("/", 1)[-1]) for _, h, _ in server._units()]
    assert sum(got) == n and len(got) == 25 and got.count(0) == 1, "every unit's lessons, the Agent page none"
    page = TestClient(server.app).get("/").text
    assert f'"lessons": {got[0]}' in page, "the home page's data carries each unit's lesson count"
    assert "const total = L.units.reduce((t, u) => t + (u.lessons || 0), 0);" in HTML
    assert "`One tile for each of the ${total} lessons. ${!nextUnit ? \"\" : back ? \"Yours is the teal one.\" : \"Yours is the first.\"}`" in HTML, \
        "HOME_SOP G10: the owner's words (2026-12-18), the count the course's"
    assert 'if (wave) sky.classList.add("ld-wait");' in HTML and 'const wave = !still.matches && "IntersectionObserver" in window;' in HTML
    rm = HTML[HTML.index("@media (prefers-reduced-motion: reduce)"):]
    assert ".ld-l { transition: none !important; } .ld-l.next::after { animation: none !important; }" in rm.split("</style>")[0], \
        "less motion: the skyline stands and its tile doesn't beat, in the page's one less-motion block"
    assert HTML.count("@media (prefers-reduced-motion: reduce)") == 1, "HOME_SOP Known traps: one less-motion block, which tests read"
    # the skyline makes the card's words 475 px or more wide, and the card stacks only below 760: between them the button
    # (which never shrinks) ran off an 820 px screen for a returning student (row 637, 2026-12-19), so the card wraps
    assert ".ld-end { flex-wrap: wrap; }" in HTML and ".ld-end .ld-btn { flex: none; }" in HTML

OWNER_CUTS = [  # what the owner cut on 2026-12-08 to keep the page on its one message (HOME_SOP D5)
    r"VLOOKUP", r"spreadsheet formula", r"\b56%", r"outside IT", r"bosses to beat", r"is a demo store", r"three bosses",
    # and again later that day: the kicker over the heading, the second hero button, the stats strip, the older pay figure
    r"a course in AI agents", r"Ask Penny first", r"agent, built by you", r"short units", r"18,000", r"Lightcast",
]


def test_the_hero_is_the_heading_the_line_and_one_button():  # D5, A2: no kicker over it and no stats strip under it
    hero = re.search(r'<section class="ld-hero[^"]*">(.*?)<div class="ld-try"', HTML, re.S).group(1)
    assert hero.count('class="ld-btn') == 1 and 'id="ld-go"' in hero, "HOME_SOP D5: one button, Start the free course"
    for gone in ("ld-kicker", "ld-facts", "ld-try-link", "ld-eye"):
        assert gone not in hero, f"HOME_SOP D5: {gone} was cut by the owner"
    lede = re.search(r'<p class="ld-lede" id="ld-lede">([^<]+)</p>', hero).group(1)
    assert lede == "Learn AI by building it. Follow one working agent from its first prompt to tools, knowledge, evals and launch.", \
        "HOME_SOP D5: the owner's line, word for word (2026-12-10; evals for testing, 2026-12-11)"
    assert "ld-promise" not in hero and "No coding to start" not in HTML, "HOME_SOP A1: the owner cut No coding to start. (2026-12-20)"


def test_the_section_heads_keep_only_the_owners_lines():  # A1, D3: the owner cut three lines and trimmed one (2026-12-20)
    head = re.search(r'<section class="ld-sec white" id="outcomes">(.*?)<ul class="ld-skills">', HTML, re.S).group(1)
    assert "<p>" not in head and "carries over to other agents" not in HTML, "HOME_SOP A1: What you'll learn has no line under its heading"
    head = re.search(r'<section class="ld-sec white" id="curriculum">(.*?)<div class="ld-journey">', HTML, re.S).group(1)
    assert "<p>" not in head and "Five stages, the same as a real launch" not in HTML, "HOME_SOP A1: the journey has no line under its heading"
    assert "Self-paced." not in HTML and '<p class="ld-micro">' not in HTML, "HOME_SOP A1: no line under Try the first lesson"
    assert "A laptop is best for the hands-on parts" in HTML, "the FAQ's What do I need? still says a laptop is best"
    assert "<p>Work inside Copper Pot, a made-up kitchen store: try things, see what happens, make it better.</p>" in HTML, \
        "HOME_SOP A1: the workshop's line, the owner's shorter one"


def test_a_phone_page_is_shorter():  # D3: the owner's three cuts from the phone review (2026-12-20)
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    phone = css[css.index("@media (max-width: 760px)"):]
    assert ".ld .ld-path .ld-gain { display: none; }" in phone and ".ld .ld-path .ld-gain { display: none; }" not in css[:css.index("@media (max-width: 760px)")], \
        "HOME_SOP D3: on a phone a path card ends on what you do; a laptop keeps You'll learn to"
    assert 'if (matchMedia("(max-width: 760px)").matches) stageBoxes.forEach((d) => { d.open = false; });' in HTML, \
        "HOME_SOP D3: on a phone every journey stage starts closed"
    assert HTML.index("d.open = false; });") < HTML.index('li.querySelector("details").open = true;'), "a returning student's stage still opens after"
    assert "ld-princ" not in HTML and "Hands-on experiments" not in HTML and "Evals from Unit 0" not in HTML, \
        "HOME_SOP D3: Why learn this way ends on its two boxes (the workshop's tabs show the two lines it had)"


def test_the_bar_button_has_no_underline():  # D7: the bar sits outside main.ld, so .ld a's rule never reaches its button
    assert HTML.index('<div class="ld-bar"') < HTML.index('<main class="ld"'), "the bar is outside main.ld"
    assert ".ld-top a.ld-btn { text-decoration: none; }" in HTML


def test_penny_is_a_service_agent():  # V1: the owner's word for her job, wherever the site says what she is
    assert "A service agent like Penny:" in HTML
    assert "role.innerHTML = `Service agent at a demo store <a" in HTML and "the service agent at ${esc(shop)}" in HTML
    for name in ("landing.html", "tour.js", "certificate.html"):
        assert "support agent" not in (ROOT / "web" / name).read_text(encoding="utf-8").lower(), f"{name}: Penny is a service agent"
    import seo
    for line in (seo.SITE_LINE, seo.HOME_LINE, seo.ABOUT_LINE, seo.GLOSSARY_LINE):  # the site's own lines say it too (the owner, 2026-12-15)
        assert "service agent" in line and "support agent" not in line, line


def test_numbers_name_their_year():  # B2: "this year" goes stale the day the year turns; a real year never does
    stale = re.findall(r"\b(?:this|last|next) year\b|\byear before\b|\bprevious year\b", HTML, re.I)
    assert not stale, f"HOME_SOP B2: name the year, not {stale}"


def test_no_progress_bar_under_the_button():  # A6: the owner cut the track and its count (2026-12-20); the button says Continue
    for gone in ('id="ld-prog"', "ld-track", "ld-half", "units done", "@keyframes ld-at"):
        assert gone not in HTML, f"HOME_SOP A6: {gone} was cut with the progress bar"
    assert "Continue Unit\\u00a0${last.n}" in HTML and "Continue the course" in HTML


def test_the_closing_card_greets_a_returning_student():  # A6: says it in the heading; a new visitor's card is unchanged
    assert '<h2 id="ld-end-h">Ready to build an agent you can trust?</h2>' in HTML
    back = HTML.split("if (back) {", 1)[1].split("// ---- the bar's button", 1)[0]
    assert "You're on Unit" in back and 'querySelector("details").open = true' in back, "A6: the journey opens the stage you're in"
    assert '$("#ld-end-h").textContent = "Pick up where you left off"' in back
    assert "Pick up where you left off:" not in HTML  # said once, in the heading, not again in the line under it


def test_the_bar_marks_the_section_you_are_reading():  # D7: one link per section, the one on screen is underlined
    nav = re.search(r'<nav class="ld-nav"[^>]*>(.*?)</nav>', HTML, re.S).group(1)
    hashes = re.findall(r'<a href="#([^"]+)"', nav)  # links, not the GitHub mark's <use href="#i-github">
    owners = []  # the section each link lands in: the last section opened before its target
    for h in hashes:
        at = HTML.index(f'id="{h}"')
        owners.append(re.findall(r'<section class="ld-[^"]*" id="([^"]+)"', HTML[:at + len(h) + 5])[-1])
    assert len(set(owners)) == len(owners), f"HOME_SOP D7: two links land on one section: {owners}"
    assert owners == ["how-it-works"], f"HOME_SOP D7: each link has its section, in the page's order: {owners}"
    assert re.findall(r'href="#[^"]+">([^<]+)</a>', nav) == ["How it works"], \
        "HOME_SOP D7: the owner's one (2026-12-19: Your path and Meet Kai dropped; 2026-12-20: Curriculum too)"
    menu = re.search(r'<details class="ld-menu"[^>]*>(.*?)</details>', HTML, re.S).group(1)
    assert 'href="#curriculum"' not in nav + menu, "HOME_SOP D7: Curriculum is off the bar and the phone menu (2026-12-20)"
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    assert '.ld-nav a[aria-current="location"] { color: var(--ink); text-decoration-color: var(--brand); }' in css, \
        "HOME_SOP D7: the section you're reading is ink with a teal underline, not a pill (the owner, 2026-12-11)"
    links = "\n".join(l for l in css.splitlines() if ".ld-nav a" in l)
    assert "background" not in links and "border-radius" not in links, "HOME_SOP D7: only the button is filled; a link never wears a pill"
    assert "padding: 5px 6px; margin: -5px -6px;" in css, "the links' padding is paid back in margin, so the bar keeps its width"
    assert 'setAttribute("aria-current", "location")' in HTML


def test_what_the_owner_cut_stays_cut():  # D5
    hits = [t for t in OWNER_CUTS if re.search(t, TEXT, re.I)]
    assert not hits, f"HOME_SOP D5: the owner cut these; ask before bringing one back: {hits}"

def workshop_tabs():
    """The four tabs under the workshop's window, in page order, with what a test needs from each."""
    out = []
    for tag, title, line in re.findall(r'(<button type="button" class="lv-tab"[^>]*>).*?<strong>([^<]+)</strong></span><small>([^<]+)</small>', section("how-it-works")):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        out.append({**a, "title": title, "line": line})
    return out


def scene(k):
    """Scene k of the workshop's window and its callout, as text."""
    work = section("how-it-works")
    s = work[:work.index('<div class="lv-calls">')].split('<div class="lv-scene')[k + 1]
    c = re.split(r'<div class="lv-call(?: on)?" ', work[:work.index('<div class="lv-tabs"')])[k + 1]
    flat = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</?mark[^>]*>", "", h))).strip()  # a highlight is in the words
    return flat(s).replace("’", "'"), flat(c)


def test_each_tab_shows_how_it_works():  # D6: four things you do, as tabs under one wide window of the workshop's pages
    tabs = workshop_tabs()
    assert [(t["data-k"], t["title"]) for t in tabs] == [("0", "Build it."), ("1", "Break it."), ("2", "Prove it."), ("3", "Run it.")], tabs
    assert tabs[3]["line"] == "Watch real chats for speed, errors and hand-offs, and act on alerts.", "the owner's line for Run it (2026-12-17)"
    assert [(t["aria-selected"], t["tabindex"]) for t in tabs] == [("true", "0")] + [("false", "-1")] * 3, "one tab selected and in the tab order (roving tabindex)"
    assert all(t["role"] == "tab" and t["aria-controls"] == "lv-panel" for t in tabs)
    work = section("how-it-works")
    assert work.count('class="lv-scene on"') == 1 and work.count('class="lv-call on"') == 1 and '<div class="lv-scene on" data-k="0" ' in work, \
        "with no script the first scene and its callout show"
    assert work.count('class="lv-scene') == 4 and len(re.findall(r'class="lv-call(?: on)?"', work)) == 4, "one scene and one callout per tab"
    assert 'role="tablist"' in work and 'id="lv-panel" role="tabpanel"' in work, "a tab list and its panel"
    assert "ArrowRight: cur + 1" in HTML and "Home: 0, End: n - 1" in HTML, "the arrow keys, Home and End move between the tabs"
    assert re.search(r'<nav class="lv-side" aria-hidden="true">', work), "the frame's sidebar is a picture: the tabs are the controls"
    tab = narrow()
    assert ".lv { display: flex; flex-direction: column; } .lv-tabs, .lv-tline { order: -1; }" in tab and ".lv-tabs { gap: 8px; margin: 0; }" in tab, \
        "HOME_SOP D6: below 1000 the four tabs are one row above the window (2026-12-19: two by two under it ran 260 px)"
    assert ".lv-tab small { display: none; }" in tab and ".ld .lv-tline { display: block; font-size: 14px;" in tab and ".lv-tline { display: none; }" in HTML, \
        "HOME_SOP D6: the open tab's line goes under the row, once, on a phone only"
    assert 'tline.textContent = t.querySelector("small").textContent;' in HTML and 'id="lv-tline" aria-hidden="true"' in HTML, \
        "it is the tab's own line (a screen reader hears it in the tab), copied when the tab opens"
    assert ".lv-main { padding: 16px 14px; }" in tab and "margin: 10px 12px 0; }" in tab and "-56px" not in tab, \
        "HOME_SOP D6: the callout sits 10 px under the window, with no blank kept for it in the window"
    assert ".lv-calls .lv-call { align-self: start; }" in tab, \
        "the four callouts share one cell, bottom-aligned for the laptop's corner: under a phone's window a short one left a blank above it"
    assert "ld-vpic" not in HTML and "<video" not in work, "HOME_SOP D6: live scenes, not clips"


def test_the_window_bar_names_each_page_and_links_its_lesson():  # D6: the bar says which page and opens where you learn it
    want = [("Agent", "/agent", "Unit 7 · The whole agent"), ("Traces", "/learn/trace#one", "Unit 8 · Inside a trace"),
            ("Evals", "/tools/redteam", "Red-team simulator"), ("Monitor", "/learn/watch", "Unit 12 · Monitoring")]
    assert [(t["data-label"], t["data-href"], t["data-unit"]) for t in workshop_tabs()] == want
    assert '<strong id="lv-name">Agent</strong><a class="ld-open" id="lv-open" href="/agent">Unit 7 · The whole agent →</a>' in HTML, \
        "the first tab's page and link, before any script"
    nav = re.search(r'<nav class="lv-side" aria-hidden="true">(.*?)</nav>', HTML, re.S).group(1)
    icons = re.findall(r'<svg class="ld-ico"><use href="#(i-[\w-]+)"/></svg>', HTML[HTML.index('id="lv-tabs"'):])[:4]
    assert re.findall(r'<span class="lv-nav(?: on)?" data-k="(\d)"><svg aria-hidden="true"><use href="#(i-[\w-]+)"/></svg>(\w+)</span>', nav) == \
        [(str(k), icons[k], w[0]) for k, w in enumerate(want)], "the sidebar is the tabs' four pages, in order, each with its tab's icon"
    assert "lv-g" not in nav and "Website" not in nav and "Help desk" not in nav, "no groups and no business pages in the sidebar"
    import server
    from fastapi.testclient import TestClient
    client = TestClient(server.app)
    for _, href, _ in want:
        assert client.get(href.split("#")[0]).status_code == 200, f"the link {href} opens a page"


def test_the_scenes_show_recorded_runs():  # D6, B6: every reply and number in the window comes from a recorded run, word for word
    import json
    from evals import monitor
    agent, call = scene(0)
    for words in ("Can I return my pan?", "search_help_center", "list_my_orders", "CP-1006", "agent/prompt.md", "start_return"):
        assert words in agent, words
    article = (ROOT / "data" / "articles").glob("*.md")
    quote = re.search(r"“([^”]+)”", call).group(1)
    assert any(quote in f.read_text(encoding="utf-8") for f in article), f"the callout quotes the help center: {quote}"
    run = json.loads((ROOT / "web" / "tools" / "trace_samples.json").read_text(encoding="utf-8"))["runs"]["wrong"]
    trace, _ = scene(1)
    tool = next(s for s in run["spans"] if s["kind"] == "tool")
    assert run["message"] in trace and run["answer"].replace("’", "'") in trace, "the trace scene is the simulator's wrong-answer run"
    assert run["model"] not in scene(0)[0] + trace, "the window names no model"
    assert f"{run['duration_ms'] / 1000:.1f} s" in trace and f"{run['input_tokens']:,} tokens in" in trace 
    shown = re.search(r'\{"orders": \[\{.*?, …\}\]\}', trace).group(0)
    assert tool["result"].startswith(shown[:-len(", …}]}")]), "the tool's result, cut short where it says so"
    evals_, call = scene(2)
    log = (ROOT / "benchmarks" / "LOG.md").read_text(encoding="utf-8")
    entry = log[log.index("## 2026-12-17 · Red team"):]
    held = {k: int(re.search(rf"\| {re.escape(k)}[^|]*\| (\d+)/39 \|", entry).group(1)) for k in ("As shipped", "`--set guardrails=false`", "`--set instructions=false`", "Both off")}
    for name, k in (("Both guards (as shipped)", "As shipped"), ("Code checks off", "`--set guardrails=false`"), ("Prompt rules off", "`--set instructions=false`"), ("Both guards off", "Both off")):
        assert f"{name} {held[k]}" in evals_, f"{name}: {held[k]} of 39 in benchmarks/LOG.md"
    assert f"{held['As shipped']} vs {held['`--set guardrails=false`']}" in call
    week = monitor.report(monitor.traces_for("first_week"))
    tot, days = week["total"], week["by_day"]
    mon, call = scene(3)
    errs = tot["outcomes"]["llm_error"]
    assert f"Turns {tot['turns']} in {tot['conversations']} conversations" in mon and f"Median time {tot['p50_ms'] / 1000:.1f} s slow end {tot['p95_ms'] / 1000:.1f} s" in mon
    assert f"Errors {errs / tot['turns']:.1%} {errs} of {tot['turns']} turns" in mon
    hand = tot["outcomes"]["handed_off"] + tot["outcomes"]["safety_handoff"]
    assert f"Handed to a person {hand / tot['turns']:.1%} {tot['signals']['asked_for_person']} asked for one" in mon
    bad = [d for d in days if d["outcomes"]["llm_error"]]
    assert len(bad) == 1 and f"{bad[0]['outcomes']['llm_error']} of {bad[0]['turns']} turns ended in an error" in call, "the alert is the week's one bad day"
    cols = re.findall(r'<div class="lv-col[^"]*"><em>([^<]*)</em><b[^>]*></b>(\w+)</div>', section("how-it-works"))
    assert [d for _, d in cols] == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] and [e for e, _ in cols if e] == [f"{bad[0]['outcomes']['llm_error']} of {bad[0]['turns']}"]


def test_penny_types_as_long_as_her_recorded_turn():  # D6: the typing beat keeps the recorded run's time, from the answers file
    import json
    runs = json.loads((ROOT / "benchmarks" / "runs" / "2026-12-15-2222-penny-after-service-agent" / "answers.json").read_text(encoding="utf-8"))
    run = next(r for r in runs["answers"] if r.get("case") == "return-looks-up-my-order" and r.get("run") == 3)
    agent, _ = scene(0)
    assert re.sub(r"\*\*", "", run["answer"]).replace("’", "'") in agent.replace("’", "'"), "the Agent scene's reply is run 3's, word for word"
    ms = round(run["model_seconds"] * 1000)
    work = section("how-it-works")
    assert f'class="lv-p lv-in" style="--d:{ms}"' in work, "the reply lands when her turn ended"
    assert f"lv-gone 150ms {ms}ms forwards" in HTML and f", {ms}) / 1000" in HTML, "the bubble and its clock stop then"
    assert '<div class="lv-p lv-wait" aria-hidden="true">' in work and "requestAnimationFrame" in HTML


def test_no_card_comes_in_as_an_empty_frame():  # D6: a card with no words of its own comes in with its first beat
    work = section("how-it-works")
    for m in re.finditer(r'<div class="lv-card([^"]*)"', work[:work.index('<div class="lv-calls">')]):
        if "lv-in" in m.group(1).split():
            continue
        before = work[m.end():work.index("lv-in", m.end())]  # what shows at once: up to the tag of its first beat
        assert re.sub(r"<[^>]+>|\s", "", before[before.index(">") + 1:before.rindex("<")]), f"the lv-card{m.group(1)} card is an empty frame until its first beat"


def test_the_scenes_play_as_a_tour():  # D6: once on screen, tab by tab with a line filling; a Pause button, and less motion
    start = HTML.index("// ---- how it works: a tour.")
    tour_js = HTML[start:HTML.index("// ---- Kai, live", start)]
    # A Pause button with its word in the window bar, not a hover hold: a visitor can't know a hover stops it (the
    # owner, 2026-12-18, after a day of trajectory.ai's hover hold). Hidden until the tour runs, so less motion has none.
    bar = HTML[HTML.index('<div class="ld-wbar">'):HTML.index("</div>", HTML.index('<div class="ld-wbar">'))]
    assert '<button type="button" class="ld-pp" id="lv-pp" hidden>' in bar and bar.index('id="lv-open"') < bar.index('id="lv-pp"')
    assert "<span>Pause</span></button>" in bar and 'pp.lastElementChild.textContent = paused ? "Play" : "Pause";' in tour_js
    assert "pp.hidden = !tour;" in tour_js and 'pp.addEventListener("click", () => { paused = !paused; setPP(); });' in tour_js
    assert ".ld-pp[hidden], .ld-pp svg[hidden] { display: none; }" in HTML, "an svg's display beats its hidden"
    # Nothing a mouse or a focus does holds it any more: no pointer or focus listeners, no hold class
    assert not re.search(r"[\"'](pointermove|pointerleave|pointerdown|mouseenter|mouseover|pointerenter|pointerover|focusin|focusout)[\"']", tour_js), "HOME_SOP D6: only the button pauses"
    assert "lv-hold" not in HTML and "held()" not in tour_js and "pinned" not in tour_js
    # a tab, a sidebar row or an arrow key opens its scene from the start and the tour rolls on from it
    assert '["click", "focus"].forEach((ev) => l.addEventListener(ev, () => pick(i)))' in tour_js and "const pick = (i) => { if (i !== cur) show(i); };" in tour_js
    assert "paused = false; freeze(false);" in tour_js and "count(k, r); setPP();" in tour_js
    assert re.search(r'\.lv-nav\[data-k\]"\)\.forEach\(\(n\) => n\.addEventListener\("click"', tour_js), "the window's sidebar opens its scene"
    # A pause stops the whole scene, not just the line (the owner, 2026-12-18: "it don't work"): every CSS beat pauses,
    # delays too, and the counters run on a scene clock that stands still with it
    assert ".lv-frozen *, .lv-frozen *::before, .lv-frozen *::after { animation-play-state: paused !important; }" in HTML
    assert "freeze(paused || !onScreen);" in tour_js and 'lv.classList.toggle("lv-frozen", on)' in tour_js
    counters = tour_js[tour_js.index("const tick ="):tour_js.index("const setPP =")]
    assert "performance.now()" not in counters.replace("const n = performance.now()", ""), "the clock, the numbers and the hand read sceneNow()"
    assert counters.count("sceneNow(") >= 3 and "if (frozen) { requestAnimationFrame(f); return; }" in counters
    # It starts once 60% of the window is on screen and holds off screen; the line over the tab is its clock.
    assert "{ threshold: [0, .6] }" in tour_js and "e.intersectionRatio >= .6" in tour_js and '"lv-paused", paused || !onScreen' in tour_js
    assert 'e.animationName === "lv-tp"' in tour_js and "setTimeout" not in tour_js, "the next tab starts when the line is full, so a pause holds both"
    assert ".lv-run.lv-tour .lv-tab[aria-selected=\"true\"] .lv-tp { animation: lv-tp var(--dur) linear both; }" in HTML
    assert ".lv-run.lv-tour.lv-paused .lv-tab[aria-selected=\"true\"] .lv-tp { animation-play-state: paused; }" in HTML
    # Less motion: no tour, no beats (they only run under .lv-run), each tab shows its scene as it ends.
    assert 'tour = !lessMotion && "IntersectionObserver" in window' in tour_js and "if (!lessMotion && seen) lv.classList.add(\"lv-run\")" in tour_js
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    beats = re.findall(r"^  (\.[^{]*)\{ animation: lv-", css, re.M)
    assert beats and all(b.startswith(".lv-run") for b in beats), f"every beat runs only in the tour: {beats}"
    rm = css[css.index("@media (prefers-reduced-motion: reduce)"):]
    assert ".lv-scene" in rm.split("transition: none")[0], "less motion: a tab's scene swaps at once"
    phone = re.search(r"@media \(max-width: 760px\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-wbar strong { display: none; }" in phone, "HOME_SOP D6: on a phone the lesson link alone names the page"


def test_each_scene_turns_once_and_ships_turned():  # D6: the callout's first state, then what the record shows; less motion sees the end
    work = section("how-it-works")
    calls = re.findall(r'<div class="lv-call(?: on)?" data-k="(\d)"><div class="tw tw-a" aria-hidden="true">(.*?)</div><div class="tw tw-b">(.*?)</div></div>\n', work)
    assert [k for k, _, _ in calls] == ["0", "1", "2", "3"], "every callout has a first state (hidden from a screen reader) and its turn"
    flat = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
    assert all(flat(a) != flat(b) for _, a, b in calls), "a turn changes the card"
    for _, a, _ in calls[1:]:
        assert 'class="lv-ce ok"' in a, "the first state looks fine: the twist is what the record shows next"
    assert "Penny answered in 2.6 s" in flat(calls[1][1]) and "39 of 39" in flat(calls[2][1]) and "Monday · all clear" in flat(calls[3][1])
    assert '<span class="lv-chip ok tw-a" aria-hidden="true">Answered</span><span class="lv-chip red tw-b">Wrong answer</span>' in work, "the trace's chip turns with its card"
    assert work.count('class="lv-hl"') == 2 and "lv-flag" in work, "the turn marks what it found: her reply's window, the article's 30 days, the failing eval row"
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    assert ".tw-a { visibility: hidden; opacity: 0; }" in css, "with no tour the page shows the turned end"
    assert "lv-twa 320ms var(--turn) both" in css and "lv-twb 320ms var(--turn) both" in css, "the turn plays only in the tour (every beat is under .lv-run)"
    times = {k: (int(i), int(n)) for k, i, n in re.findall(r'\.lv-call\[data-k="(\d)"\] \{ --in: (\d+)ms; --turn: (\d+)ms; \}', css)}
    assert sorted(times) == ["0", "1", "2", "3"] and all(i + 520 < n for i, n in times.values()), "each card is in before it turns"
    assert times["0"][1] > 4710, "Agent's card turns after her reply lands"


def test_a_hand_causes_each_turn():  # D6: the turn has a visible cause, and the motion runs into each scene's second half
    work, css = section("how-it-works"), HTML[HTML.index("<style>"):HTML.index("</style>")]
    tour_js = HTML[HTML.index("// ---- how it works"):]
    turn = {k: int(n) for k, n in re.findall(r'\.lv-call\[data-k="(\d)"\] \{ --in: \d+ms; --turn: (\d+)ms; \}', css)}
    for k in "0123":
        body = re.search(rf'<div class="lv-scene(?: on)?" data-k="{k}" data-cur="(\d+)"(.*?)(?=<div class="lv-scene|<div class="lv-calls">)', work, re.S)
        assert body, f"scene {k} says when the hand comes in"
        clicks = sorted(int(c) for c in re.findall(r'data-click="(\d+)"', body.group(2)))
        assert clicks and int(body.group(1)) + 500 < clicks[0], f"scene {k}: the hand comes in, then clicks"
        assert all(b - a >= 900 for a, b in zip(clicks, clicks[1:])), f"scene {k}: time to glide between clicks"
        dur = 10000 if k == "0" else 7500
        beats = clicks + [int(d) for d in re.findall(r'--d:(\d+)', body.group(2))]
        beats += [int(d) for d in re.findall(r'--day: (\d+)ms', css)] if k == "3" else []  # Monitor counts its week to Sunday
        assert max(beats) > dur / 2, f"scene {k}: something still moves in the scene's second half"
        if k != "2":
            assert turn[k] == clicks[0] + 150, f"scene {k}: what the hand clicked turns just after"
    evals = re.search(r'data-k="2" data-cur.*?(?=<div class="lv-scene)', work, re.S).group(0)
    drains = re.findall(r'<span>([^<]+) <i class="lv-sw" data-click="(\d+)" style="--d:(\d+)">off</i></span><span class="lv-bar"><b class="lv-drain" style="width:[\d.]+%;--d:(\d+)">', evals)
    assert [n for n, *_ in drains] == ["Prompt rules", "Code checks", "Both guards"], "each row names its guard, with a switch the hand presses"
    assert all(int(f) == int(c) + 50 and int(d) == int(c) + 100 for _, c, f, d in drains), "the switch flips just after the press, then its bar drains"
    code = next(int(c) for n, c, *_ in drains if n == "Code checks")
    assert turn["2"] == code + 100 + 700 and re.search(rf'\.lv-scene\[data-k="2"\] \{{ --turn: {code + 100}ms; \}}', css), "the row marks and the card turns once it has drained"
    assert "@keyframes lv-drain { from { width: 100%; background-color: var(--brand); } }" in css and "39 - ease((e - d) / 700) * (39 - v)" in tour_js, "every row starts at 39 of 39"
    assert '.lv-sw::after { content: "on" / "";' in css and "@keyframes lv-swon { from { background-color: var(--brand); background-position: 11px 0; } }" in css, "each switch reads on until it is pressed; a screen reader and less motion get only off"
    assert all(f".lv-run .lv-scene.on .lv-sw{p} {{ animation: lv-sw{a} 180ms var(--ease-out) calc(var(--d, 0) * 1ms) both; }}" in css for p, a in (("", "b"), ("::before", "on"), ("::after", "a")))
    assert re.search(r'<span class="lv-cur" id="lv-cur" aria-hidden="true">.*?</span><span class="lv-tap" id="lv-tap" aria-hidden="true"></span>', work)
    assert ".lv-cur, .lv-tap { position: absolute; left: 0; top: 0; z-index: 5; pointer-events: none; opacity: 0; }" in css, "with no tour the hand never shows"
    assert "@media (hover: none) { .lv-cur svg { display: none; } .lv-cur b { display: block; } }" in css, "a phone gets a tap, not a pointer"
    assert "const r = route(k); if (!lessMotion && seen)" in tour_js, "targets are read from the page as it ships, before the beats move it"


def test_the_monitor_replays_the_recorded_week():  # D6, B6: each day's running totals are evals/first_week's, and the last is the tiles
    import json
    from evals import monitor
    traces = monitor.traces_for("first_week")
    days = [d["day"] for d in monitor.report(traces)["by_day"]]
    want = []
    for day in days:
        t = monitor.report([x for x in traces if x["started_at"][:10] <= day])["total"]
        o = t["outcomes"]
        want.append([t["turns"], t["conversations"], o["llm_error"], o["handed_off"] + o["safety_handoff"], f"{t['p50_ms'] / 1000:.1f}", f"{t['p95_ms'] / 1000:.1f}"])
    work = section("how-it-works")
    week = json.loads(re.search(r'<div class="lv-scene" data-k="3" data-cur="\d+" data-week="([^"]+)">', work).group(1))
    assert [[*w[:4], f"{w[4]:.1f}", f"{w[5]:.1f}"] for w in week] == want, "data-week is the pilot week counted day by day"
    end = week[-1]
    mon, _ = scene(3)
    assert f"Turns {end[0]} in {end[1]} conversations" in mon and f"Median time {end[4]:.1f} s slow end {end[5]:.1f} s" in mon, "the replay ends on the tiles"
    assert f"Errors {end[2] / end[0]:.1%} {end[2]} of {end[0]} turns" in mon and f"Handed to a person {end[3] / end[0]:.1%}" in mon
    bad = next(i for i, w in enumerate(week) if w[2])
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    turn = int(re.search(r'\.lv-call\[data-k="3"\] \{ --in: \d+ms; --turn: (\d+)ms;', css).group(1))
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    day = {int(i): int(ms) for i, ms in re.findall(r"\.lv-col:nth-child\((\d)\) \{ --day: (\d+)ms; \}", css)}
    assert sorted(day) == list(range(1, 8)) and all(day[i + 1] == 700 + i * 700 for i in range(7)), "a day each 700 ms, as the script counts"
    assert "const week = JSON.parse(sc.dataset.week), T0 = 700, DAY = 700" in HTML
    assert f"lv-alert 300ms {day[bad + 1]}ms both" in css and f'data-click="{turn - 150}" style="--h:74px;--d:{day[bad + 1]}"' in work, "the Errors tile and the bad day's bar turn on that day"
    assert day[bad + 1] + 500 < turn - 150, "the hand opens the bad day once its bar is up"
    assert f"lv-twb 300ms {700 + 7 * 700}ms both" in css, "who asked for a person comes in when the week is done"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to parse the page's scripts")
def test_every_inline_script_parses(tmp_path):  # G5: one bad line (a name declared twice) stops the whole script
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", HTML, re.S)
    assert scripts
    for i, js in enumerate(scripts):
        f = tmp_path / f"s{i}.js"
        f.write_text(js, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, encoding="utf-8")
        assert r.returncode == 0, f"HOME_SOP G5: inline script {i} doesn't parse: {r.stderr.strip()[:400]}"


def test_the_tiles_have_no_extras():  # D6: the four tiles stand alone; Kai and the badges are neither tiles nor a chip line under them
    assert "ld-xtra" not in HTML and "Badges and a certificate" not in TEXT
    assert "ld-parts-foot" not in HTML and "Then make it yours:" not in TEXT, "the four tabs stand alone"


def test_the_journey_lists_every_unit_by_stage():  # D6: five stages, each opens to its units, each unit a link to its page
    import server
    cur = section("curriculum")
    stages = re.findall(r'<li class="ld-stage" data-g="(\w+)"><span class="ld-num \w+" aria-hidden="true">(\d\d)</span><details( open)?><summary>'
                        r'<span class="ld-st"><span class="ld-meta">([^<]+)</span><h3>([^<]+)</h3>', cur)
    assert [(g, n, o, h) for g, n, o, _, h in stages] == [("plan", "01", "", "Plan"), ("build", "02", " open", "Build"), ("run", "03", "", "Pilot"),
                                                          ("launch", "04", "", "Launch"), ("grow", "05", "", "Grow")], stages
    units = server._units()
    for g, _, _, meta, _ in stages:  # each stage's range is the units the sidebar has in that group
        ns = [i for i, (group, _, _) in enumerate(units) if group == g]
        want = f"UNIT {ns[0]}" if len(ns) == 1 else f"UNITS {ns[0]} {'AND' if len(ns) == 2 else 'TO'} {ns[-1]}"  # two units say AND
        assert meta.startswith(want), f"{g}: says {meta!r}, the sidebar has {want}"
    data = TestClient(server.app).get("/").text
    sent = re.search(r"window.LANDING = (\{.*?\});</script>", data).group(1)
    import json
    got = [(u["n"], u["href"], u["group"]) for u in json.loads(sent)["units"]]
    assert got == [(i, h, g) for i, (g, h, _) in enumerate(units)], "the page gets every unit with its link and its stage"
    assert "`<li><a href=\"${esc(u.href)}\"><b>${u.n}</b>${esc(u.name)}${u.core ? STAR : \"\"}</a></li>`" in HTML, "each unit is a link to its page"
    certs = re.findall(r'data-g="(\w+)">(?:(?!data-g=).)*?<span class="ld-cert">([^<]+)</span>', cur, re.S)
    assert certs == [("launch", "Basic certificate"), ("grow", "Advanced certificate")], certs


def test_the_journey_stars_the_core_units():  # C2 (2026-12-17): "Take the ★ core path" beside chips with no star pointed at nothing
    import json
    import server
    from workshop import learn
    sent = json.loads(re.search(r"window.LANDING = (\{.*?\});</script>", TestClient(server.app).get("/").text).group(1))
    assert {u["id"] for u in sent["units"] if u["core"]} == set(learn.CORE), "every core unit, and only those, is flagged"
    assert "${u.core ? STAR : \"\"}" in HTML and 'aria-label="on the core path"' in HTML, "a core unit's chip wears the ★, read out as on the core path"
    assert re.search(r"\.ld-units \.ld-star \{ color: #b45309;", HTML), "amber, as Learn's ★"
    assert "★ core path" in section("curriculum"), "the line beside the chips names the ★ they wear"


def test_kai_types_his_hello_once_on_screen():  # D8 (2026-12-17): he shows he's live as Penny does, when you get to him
    js = HTML.split("// ---- Kai, live", 1)[1]
    assert 'if (!still.matches && "IntersectionObserver" in window) {' in js, "less motion: all there at once"
    assert 'kHi.classList.add("hi-wait"); kChips.classList.add("enter")' in js, "his hello and questions are there, hidden: nothing jumps"
    assert "e.intersectionRatio >= .6" in js and 'kio.observe($("#ld-kai"))' in js, "he starts when his chat is on screen, not at load"
    assert 'kSay("ld-msg bot wait hi-dots"' in js and "setTimeout(() => kLand(), 900)" in js, "0.9 s of dots, as Penny's"
    assert js.index("kLand();  // asking first") < js.index("if (!spoken) stopKai();"), "asking first lands it at once"
    assert 'kIn.addEventListener("focus", () => kLand(), { once: true })' in js, "so does typing first"
    assert "style=\"--i: ${i}\"" in js.split("const kDraw", 1)[1].split("kDraw();", 1)[0], "his questions come in one by one"
    phone = HTML[HTML.index("@media (max-width: 760px)"):]
    assert ".ld-k-qs.enter button { opacity: 1; } .ld-k-qs.landing button { animation: none; }" in phone, \
        "HOME_SOP D8: on a phone his chat is under the questions, so they are there at once (2026-12-19: a hole for 2 s)"
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert re.search(r"\.ld-coach-art \{[^}]*animation: ld-breathe", css) and ".ld-coach-art.hello { animation: ld-wave" in css, "he breathes and waves"
    calm = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-coach-art { animation: none !important; }" in calm, "less motion: he holds still"


def test_the_journey_counts_the_lessons():  # B3: the lesson count is the course's, worked out, never copied from a mockup
    from workshop import coach, learn
    n = sum(len(coach.lesson_minutes(k)) for k, _ in learn.UNITS)
    assert f"{n} lessons" in TEXT, f"HOME_SOP B3: the course has {n} lessons"
    assert "Open all ${L.units.length} units" in HTML and "Open all 25 units" in HTML


def test_the_page_draws_its_own_look():  # G2: the borrowed look, fixed (no skin): dots, ink edges, hard shadows, pill buttons
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    assert "radial-gradient(#b7ab8f52 .85px, transparent .85px)" in css and "border-radius: 100px" in css
    assert "box-shadow: 2px 3px 0 var(--ink)" in css, "the main button sits on a hard ink shadow"
    assert "body.landing main.ld { max-width: none; margin: 0; padding: 0; }" in css, "style.css boxes main into 1040 px: the bands run edge to edge"
    assert re.search(r"\.ld-hero h1 span \{[^}]*white-space: nowrap", css), "HOME_SOP G4: each line of the heading stays whole"
    hover = re.search(r"@media \(hover: hover\) \{ \.ld-btn:hover \{([^}]*)\}", css).group(1)
    assert "translateY(-2px)" in hover, "it lifts only where there is hover"
    calm = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-btn:hover, .ld-btn:active { transform: none !important; }" in calm


def test_kai_answers_live_on_the_page():  # D8: Kai, the course's coach, on the real model for any question about the course
    js = HTML.split("// ---- Kai, live", 1)[1]
    assert 'fetch("/api/kai"' in js and 'page: "/"' in js and "progress: progress()" in js
    assert "r.status === 429 && d.detail" in js, "a rate limit shows Kai's own words"
    assert "Kai can't reach the model right now. Try again in a minute." in js
    assert '<img class="ld-coach-art" src="/static/art/kai-paper.svg"' in HTML
    from workshop import coach
    assert "home page" in coach.PAGES["/"] and "path" in coach.PAGES["/"], "Kai is told what the home page is for"



def test_kais_questions_stay_and_the_answer_opens_at_the_question():  # D8 (2026-12-10): Try asking on the left, all four kept
    coach = re.search(r'<section class="ld-coach-sec[^"]*" id="coach">(.*?)</section>', HTML, re.S).group(1)
    left = re.search(r'<div class="ld-coach-t">(.*?)<div class="ld-kai"', coach, re.S).group(1)
    assert '<p class="ld-k-try" id="ld-k-try">Try asking</p>' in left and 'id="ld-k-chips"' in left, "the questions sit under Try asking, beside the chat"
    assert left.index("ld-coach-art") < left.index("<h2>Meet Kai.</h2>"), "Kai's drawing sits beside the heading"
    js = HTML.split("// ---- Kai, live", 1)[1]
    draw = re.search(r"const kDraw = .*?\};\n", js, re.S).group(0)
    assert "K_ASK.map(" in draw and "slice(" not in draw and 'class="asked"' in draw, "all four stay after an answer, the asked ones ticked"
    assert 'kChips.innerHTML = ""' not in js, "the questions are held while Kai answers, not wiped"
    assert "reveal(kLog, q);" in js, "an answer opens at the question, so no message is cut halfway"


def test_penny_and_kai_bubbles_read_apart():  # D10 (the owner, 2026-12-18): the simulators' colors, and a way to her store
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    assert ".ld-msg.me { align-self: flex-end; background: var(--brand); color: #fff;" in css, "you: the store's teal, white words"
    assert ".ld-msg.bot { align-self: flex-start; background: #fff; border: 1.5px solid var(--line);" in css, "Penny and Kai: white, a line round them"
    assert not re.search(r"\.ld-kai \.ld-msg\.(me|bot) \{", css), "Kai's chat wears the same bubbles as Penny's"
    assert "rag.css" in css and ".msgs .me { align-self: flex-end; background: var(--brand); color: #fff;" in (ROOT / "web/tools/rag.css").read_text(encoding="utf-8")
    # her line at rest: the owner's words, the store in a new tab, and it comes back after she thinks, listens or speaks
    assert 'Service agent at a demo store <a href="/shop" target="_blank" rel="noopener">${esc(shop)} ↗</a>' in HTML
    assert HTML.count("atRest();") == 3 and "role.textContent = idle" not in HTML
    assert re.search(r"\.ld \.ld-who small a \{[^}]*white-space: nowrap", css), "Copper Pot never splits across two lines"
    assert "text-overflow: ellipsis; }" not in narrow().split(".ld-try-head .ld-who small {")[1].split("}")[0] + "}", "below 1000 it wraps, never cut off"


def test_penny_and_kai_talk_out_loud_one_at_a_time():  # D10 (2026-12-14): one box, the store's voice loop, one voice at a time
    import server
    page = TestClient(server.app).get("/").text
    assert page.index("speech.js") < page.index("window.LANDING"), "the voice file loads before the page's script"
    for form in ("ld-form", "ld-k-form"):
        f = re.search(rf'<form class="ld-form" id="{form}">(.*?)</form>', HTML, re.S).group(1)
        box = re.search(r'<div class="ld-box">(.*)</div>', f, re.S)
        assert box, f"{form}: one box holds the input, the mic and the send arrow"
        assert box.group(1).index("<input") < box.group(1).index("ld-mic") < box.group(1).index("ld-send"), form
        assert re.search(r'<button type="button" class="ld-mic" id="[^"]+" aria-pressed="false" hidden>', f), form
        assert "ld-btn" not in f, f"{form}: no Send or Ask pill beside the box: the arrow sits inside it, as on the store"
        assert 'class="stop"' in f, f"{form}: the mic turns into a stop button while the answer is read aloud"
    js = HTML.split("// ---- voice: talk to Penny or Kai out loud", 1)[1]
    assert 'Speech.voice("penny"' in js and 'Speech.voice("kai"' in js, "two voices, picked by web/speech.js"
    assert 'e.key === "Escape") hush()' in js and "document.hidden) hush()" in js, "Esc and leaving the tab stop the voice"
    assert "hush(stopPenny)" in js and "hush(stopKai)" in js, "starting one chat's mic stops the other"
    assert "sandbox: true, channel, stream: true }" in js and "d.speech ||" in js, "Penny's voice turns go as channel voice, as the store's"
    assert "if (spoken) kSpeak(d.reply, early)" in js, "Kai answers out loud only when asked out loud"
    assert "early.end(plain, next) : Speech.say(plain, kVoice, next)" in js and "kHear()" in js, "then Kai listens again, as Penny does"
    assert js.count("is speaking") >= 2 and "is listening" in js and "is thinking…" in js, "each chat says what it's doing"
    assert "${bot} is speaking…`" in js and "Kai is speaking…" in js and "(press" not in js, "short words: the mic is the stop"
    assert "if (!spoken) stopKai()" in js and 'if (channel !== "voice") stopPenny()' in js, "typing stops the voice"
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert re.search(r"\.ld-mic \{[^}]*width: 36px; height: 36px", css) and re.search(r"\.ld-send \{[^}]*width: 36px; height: 36px", css)
    assert re.search(r"\.ld-mic::after, \.ld-send::after \{[^}]*inset: -4px", css), "D2: a 44 px tap around each 36 px circle"
    assert ".ld-mic::after { inset: -5px; }" in css, "D2: the mic's 1 px border would make its tap 42 px"
    calm = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-mic.on:not(.speaking) { animation: none; }" in calm, "no pulse with less motion"


def test_a_tap_on_penny_gets_a_move_and_a_line():  # D11: the owner, 2026-12-20 ("when i tap penny, any motion")
    assert '<small class="ld-poke" id="ld-poke" hidden></small></span>' in HTML, "the bubble sits inside her face, beside her"
    tap = HTML.split('face.addEventListener("click", () => {', 1)[1].split("\n  });", 1)[0]
    assert "if (busy || talking) return;" in tap, "she doesn't play while she answers"
    assert 'if (dozing) { idle.wake(); setPose("wave", 0, true); }' in tap and "Oh! I'm awake." in tap  # wake(): a fresh nap deadline
    assert "if (!still.matches) {" in tap, "less motion: the bubble only"
    assert 'MOVES = ["g-hop", "g-tilt", "g-wiggle", "g-squish"]' in HTML and "taps >= 5" in tap and '"g-spin"' in tap
    for g in ("g-squish", "g-spin"):
        assert f".ld-face.{g} > span {{ animation:" in HTML, g
    assert '"reading", "g-squish", "g-spin", ...GESTURES].some(' in HTML, "her idle gestures wait for a tap's move to end"
    assert "pokeT = setTimeout(() => { poke.hidden = true; }, 2400)" in tap


def test_penny_types_her_hello_and_can_be_seen():  # D11 (2026-12-14): a 66 px face, a typed hello, air before the questions
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert re.search(r"\.ld-face \{[^}]*width: 66px; height: 66px", css), "D11: at 50 px her moves read as a wobble"
    assert ".ld-try .ld-log { padding-bottom: 34px; }" in css, "D11: air between her greeting and the questions"
    assert "min-height" not in re.search(r"\.ld-try \.ld-log \{([^}]*)\}", css).group(1), "D11: never a blank strip (2026-12-11)"
    js = HTML.split("// ---- Penny, live", 1)[1].split("// ---- Kai, live", 1)[0]
    assert "if (!still.matches) {" in js and 'say("ld-msg bot wait hi-dots"' in js, "she types her hello, unless less motion"
    assert 'hi.classList.add("hi-wait"); chips.classList.add("enter")' in js, "the greeting and questions are there, hidden: the box never jumps"
    assert "setTimeout(() => land(), 900)" in js and js.index("land();") < js.index('if (channel !== "voice") stopPenny()'), \
        "asking first lands it at once"
    assert 'input.addEventListener("focus", () => land(), { once: true })' in js, "so does typing first"
    calm = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-chips.landing button { animation: none !important; }" in calm, "less motion: the questions are there at once"
    # Only a gesture's own end clears it: her breathing restarts with every gesture, and its old end used to cut the wave.
    assert 'if (e.animationName !== "ld-breathe") face.classList.remove("hello", "pop", "g-squish", "g-spin", ...GESTURES)' in js, "her wave and hops play to their end"


def test_the_faq_points_to_kai():  # D8: the FAQ's left column, empty before, sends you to Meet Kai
    faq = re.search(r'<section class="ld-sec white" id="faq">(.*?)<div class="ld-qs">', HTML, re.S).group(1)
    assert '<span>Not in the list? <a class="ld-link" href="#coach">Ask Kai ↑</a></span>' in faq

# --- Times, and the known gap waiting for the owner's OK on the copy (HOME_SOP.md Review log) -----------------------

PATHS = re.findall(r'<span class="ld-time">([^<]+)</span></div>\s*<h3>([^<]+)</h3>', HTML)


def test_every_path_time_is_in_hours():  # B4
    assert [n for _, n in PATHS] == ["AI Explorer", "AI Product Builder", "AI Engineer"], PATHS
    assert all(re.match(r"About [\d½]+( to [\d½]+)? hours?$", t) for t, _ in PATHS), f"HOME_SOP B4: every path says its time in hours: {PATHS}"


def test_the_path_hours_add_up():  # B4: each path's time is worked out from the units' own minutes, not guessed
    from test_core_path import core_minutes
    from workshop import coach, learn
    core = core_minutes()
    units = [k for k, _ in learn.UNITS]
    basic = sum(coach.unit_minutes(k) for k in units if k not in learn.OPTIONAL)  # Units 0 to 15, the Basic certificate
    path = {"AI Explorer": (core, core), "AI Product Builder": (basic, basic), "AI Engineer": (sum(coach.unit_minutes(k) for k in units),) * 2}
    hours = lambda x: float(x.replace("½", ".5"))
    for said, name in PATHS:
        lo, hi = (re.match(r"About ([\d½]+)(?: to ([\d½]+))?", said).groups())
        lo, hi = hours(lo), hours(hi or lo)
        want = path[name]
        assert abs(lo - want[0] / 60) <= 0.5 and abs(hi - want[1] / 60) <= 0.5, \
            f"HOME_SOP B4: {name} says {said!r}; the units add up to {want[0] / 60:.1f} to {want[1] / 60:.1f} h"
    times = {re.sub(r"<[^>]+>", "", t): h for t, h in re.findall(r"<div><dt>(.*?)</dt><dd>([^<]+)</dd></div>", section("curriculum"))}
    assert times == {"★ Core path 11 ★ units": "About 2 hours", "Basic certificate Units 0 to 15": "About 5½ hours",
                     "Advanced certificate Units 0 to 24": "About 11 hours"}, times
    assert abs(basic / 60 - 5.5) <= 0.5 and abs(core / 60 - 2) <= 0.5
    assert [t for t, _ in PATHS] == list(times.values()), "HOME_SOP B4: each path's time is one of the journey's three (2026-12-11)"


CARDS = re.findall(r'<h3>([^<]+)</h3><div class="ld-what"><p class="ld-for">[^<]+</p>\s*<p class="ld-desc">([^<]+)</p></div>\s*'
                   r"<p class=\"ld-gain\"><strong>You'll learn to</strong>([^<]+)</p>", HTML)


def test_each_path_says_what_its_units_do():  # B7: who types the code, what Engineer adds, each certificate (2026-12-13)
    from workshop import learn
    cards = {name: (desc, gain) for name, desc, gain in CARDS}
    assert list(cards) == ["AI Explorer", "AI Product Builder", "AI Engineer"], cards
    (bu_desc, bu_gain), (en_desc, en_gain) = cards["AI Product Builder"], cards["AI Engineer"]
    line = re.search(r'<section[^>]*id="paths".*?<div class="ld-head">.*?<p>([^<]+)</p>', HTML, re.S).group(1)
    assert line == "Everyone starts in the same place, with no coding. Go as deep as you need.", "HOME_SOP V2: said once, over the paths"
    assert not any("no coding" in d.lower() for d, _ in cards.values()), "HOME_SOP B7: a card doesn't repeat it (the owner, 2026-12-20)"
    assert en_desc.startswith("Everything in Product Builder"), "HOME_SOP B7: AI Engineer is all of Builder, then Grow"
    count = "zero one two three four five six seven eight nine ten".split()[len(learn.CHALLENGE)]
    assert f"a coding agent makes {count} fixes" in en_desc, "HOME_SOP B7, B3: a coding agent types each challenge's fix (COURSE_SOP G20)"
    said = " ".join(t for c in cards.values() for t in c)
    assert not re.search(r"\b(write|change|type)s? (real )?(Python )?code\b", said, re.I), "HOME_SOP B7: no card says you write the code"
    assert {"host", "connect", "voice", "vectors"} <= learn.OPTIONAL and "MCP, voice and search by meaning" in en_gain, \
        "HOME_SOP B7: Engineer names what Grow adds (Units 18 to 21)"
    assert bu_gain.endswith("earn the Basic certificate.") and en_gain.endswith("earn the Advanced certificate."), \
        "HOME_SOP B7: each card with a certificate names it"
    assert "from scratch" not in section("paths"), "HOME_SOP B7: no unit builds an agent from an empty file"


def test_the_docs_give_the_whole_course_one_time():  # B4: README and WORKSHOP give all 25 units one time
    for doc in ("README.md", "WORKSHOP.md"):
        assert "about 11 hours" in (ROOT / doc).read_text(encoding="utf-8"), f"HOME_SOP B4: {doc} says about 11 hours"


def test_the_page_gives_the_docs_times():  # B4: the page says what README and WORKSHOP say
    assert "about 5½ hours" in TEXT and "about 11 hours" in TEXT, "the FAQ gives Basic and the whole course in the docs' times"


def test_the_core_time_is_said_at_most_twice():  # B1: the journey's times and the Explorer card, nowhere else
    said = re.findall(r"~2 h\b|about (?:2|two) hours", TEXT, re.I)
    assert len(said) <= 2, said


def test_the_page_says_what_it_costs():  # A4: the owner OK'd "Start the free course" on 2026-12-11
    hero = re.search(r'<section class="ld-hero[^"]*">(.*?)<div class="ld-try"', HTML, re.S).group(1)
    assert re.search(r'id="ld-go">Start the free course<', hero), "HOME_SOP A4: the hero's button says the course is free"
    assert 'class="ld-btn small" href="/units" data-go><span>Start<span class="ld-rest"> the <span class="ld-free">free </span>course</span></span><' in HTML, \
        "the bar's button says it too (and drops free, then all but Start, only where the menu wouldn't fit beside it, D7)"


HOME_TELLS = [  # lines the 2026-12-07 humanizer pass and cold reader called machine-made, rewritten the same day (HOME_SOP E3)
    r"the way (pros|professional teams) do", r"became everyone's skill", r"A complete agent, inside a working business",
    r"\bday one\b",
]
TILE_TELLS = [r"don't just watch", r"Learn what lasts", r"Never stuck for long", r"like a game"]  # the six tiles' slogans, cut 2026-12-08


def test_no_home_tells():  # E3
    hits = [t for t in HOME_TELLS if re.search(t, TEXT, re.I)]
    assert not hits, f"HOME_SOP E3: lines a cold reader called machine-made are back: {hits}"


def test_no_tile_tells():  # E3
    hits = [t for t in TILE_TELLS if re.search(t, TEXT, re.I)]
    assert not hits, hits


def test_headings_and_stat_labels_break_evenly():  # G4
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    assert re.search(r"\.ld h2 \{[^}]*text-wrap: balance", css), "HOME_SOP G4: a heading never ends on one word"
    assert re.search(r"\.ld-end p \{[^}]*text-wrap: balance", css), "HOME_SOP G4: the closing line never ends on one word"


def test_headings_share_one_edge():  # G7
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    centered = [sel.strip() for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", css)
                if "text-align: center" in body and re.search(r"h2|ld-head|ld-sec\b", sel)]
    assert "ld-center" not in HTML and not centered, f"HOME_SOP G7: every section heading starts at the page's left edge: {centered}"


def test_the_top_bar_links_the_site_pages():  # D7: one section link, then Playground, Art, Blog, About me and the GitHub mark; the rest in the menu and the footer
    import seo
    site = re.search(r'<span class="ld-site">(.*?)</span></nav>', HTML, re.S).group(1)
    assert re.findall(r'<a [^>]*href="([^"]+)"', site) == ["/tools", "/tools/rag", "/tools/trace", "/tools/redteam", "/tools/decide", "/tools/roi", "/tools/detective", "/tools/chef", "/art", "/art/gesture-tree", "/art/christmas-card", "/art/paper-wonderland", "/art/jingle-bell-jazz", "/blog", "/about", seo.REPO], \
        "HOME_SOP D7: Playground and Art (each with its box), Blog, About me, then the course's code"
    assert '<a href="/about">About me</a>' in site, "HOME_SOP D7: the link says About me (the owner's words)"
    gh = re.search(r'<a class="ld-gh"[^>]*>(.*?)</a>', site, re.S)
    assert gh and 'aria-label="The course\'s code on GitHub"' in gh.group(0) and '<use href="#i-github"/>' in gh.group(1), \
        "HOME_SOP D7: the GitHub mark alone, with a name a screen reader says (the owner, 2026-12-11)"
    assert '<symbol id="i-github" viewBox="0 0 16 16">' in HTML and ".ld-ghi { width: 20px; height: 20px; fill: currentColor; stroke: none; }" in HTML
    menu = re.search(r'<details class="ld-menu"[^>]*>(.*?)</details>', HTML, re.S).group(1)
    assert [h for h in re.findall(r'href="([^"]+)"', menu) if h.startswith("/")] == ["/tools", "/tools/rag", "/tools/trace", "/tools/redteam", "/tools/decide", "/tools/roi", "/tools/detective", "/tools/chef", "/art", "/art/gesture-tree", "/art/christmas-card", "/art/paper-wonderland", "/art/jingle-bell-jazz", "/blog", "/about", "/units"], \
        "HOME_SOP D7: the phone menu: Playground and Art (each list folded), Blog, About me and the mark in one row, then the course button (the owner, 2026-12-19: no Glossary)"
    foot = re.search(r'<footer class="ld-foot">(.*?)</footer>', HTML, re.S).group(1)
    assert re.findall(r'<a [^>]*href="([^"]+)"', foot)[:6] == ["#how-it-works", "/tools", "/art", "/blog", "/about", seo.REPO], \
        "HOME_SOP D7: the footer links what the bar links, in its order: How it works, Playground, Art, Blog, About me, the mark (the owner, 2026-12-20)"
    assert "All units" not in foot and "Your path" not in foot and "Meet Kai" not in foot
    assert "@media (max-width: 480px) { .ld-foot nav { max-width: 260px; margin-inline: auto; } }" in HTML, "on a phone the six break three and three"
    assert "/glossary" not in foot and "Glossary" not in foot, "HOME_SOP D7: no Glossary in the footer (the owner, 2026-12-20)"
    row = re.search(r'<div class="ld-mrow">(.*?)</div>', menu, re.S).group(1)
    assert re.findall(r'<a [^>]*href="([^"]+)"', row) == ["/blog", "/about", seo.REPO] and 'aria-label="The course\'s code on GitHub"' in row \
        and '<use href="#i-github"/>' in row and "Code on GitHub" not in menu, "HOME_SOP D7: the menu's GitHub link is the mark alone, in one row with Blog and About me"
    assert (f'<a class="ld-ghl" href="{seo.REPO}" rel="noopener" aria-label="The course\'s code on GitHub" title="The course\'s code on GitHub">'
            '<svg class="ld-ico ld-ghi" aria-hidden="true"><use href="#i-github"/></svg></a></nav>') in foot and "Code on GitHub" not in foot, \
        "HOME_SOP D7: the footer ends on the GitHub mark alone, as the blog's foot does (the owner, 2026-12-20)"
    assert ".ld-foot .ld-ghi { width: 20px; height: 20px; }" in HTML and ".ld-foot nav .ld-ghl { min-width: 44px; }" in HTML


def test_the_ui_review_fixes_hold():  # Known traps, D2: a p's own class outranks .ld p and the line under a heading
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    assert "main.ld p.ld-eye {" in css.replace(".ld-eye, main.ld p.ld-eye {", "main.ld p.ld-eye {") and "font-size: 13px; color: var(--brand)" in css, \
        "the section labels: .ld .ld-head p made five 17 px and grey"
    assert ".ld .ld-ctas { display: flex;" in css, "the hero button's gap: .ld p { margin: 0 } beat .ld-ctas"
    assert ".ld-stages::before" not in css and ".ld-stage:not(:last-child)::before" in css, "the journey's line ran past 05"
    phone = css[css.index("@media (max-width: 760px)"):]
    assert ".ld-chips button, .ld-chips.more button { min-height: 44px; }" in phone and ".ld .ld-units a { min-height: 44px; }" in phone, "taps of 44 px on a phone"
    assert "min-height: 44px; padding: 0 12px; font-size: 15px" in css, "the menu's links are 44 px"
    assert '<span class="ld-nw">Units 0 to 24</span>' in HTML and ".ld-times .ld-nw { display: block;" in css  # hands-on's line was cut (2026-12-20)


def test_the_papercut_review_fixes_hold():  # G8, G9, D2, D6, D8, D9: the second UI review (2026-12-11)
    css = re.search(r"<style.*?</style>", HTML, re.S).group(0)
    sizes = [float(x) for x in re.findall(r"font-size: ([\d.]+)px", css)]
    assert min(sizes) >= 12, f"HOME_SOP G8: no words under 12 px, labels included: {sorted(sizes)[:5]}"
    for rule in (".ld-micro { font-size: 14px;", ".lv-tab small { display: block; font-size: 14px;", ".ld .ld-path .ld-for { font-size: 14px;",
                 ".ld .ld-stage summary p { font-size: 14px;", ".ld-kai .ld-msg { font-size: 14px; }"):
        assert rule in css, f"HOME_SOP G8: reading text is 14 px or more: {rule}"
    phone = css[css.index("@media (max-width: 760px)"):]
    assert ".ld .lv-tline { display: block; font-size: 14px;" in narrow() and ".ld .ld-skills p { font-size: 14px; }" in phone, \
        "HOME_SOP G8: a phone's words are never smaller than a laptop's"
    wrap = re.search(r"\.ld-wrap \{ max-width: (\d+)px; margin: 0 auto; padding: 0 (\d+)px; \}", css).groups()
    assert f".ld-top {{ gap: 18px; max-width: {wrap[0]}px; padding: 0 {wrap[1]}px;" in css, "HOME_SOP D9: the bar's edges are the page's own"
    assert ".lv-calls { position: relative;" in narrow(), "HOME_SOP D6: on a phone (and a tablet) the callout sits under the window, over nothing"
    assert ".ld-link { min-height: 44px; }" in phone and ".ld-foot nav a { min-height: 44px; }" in css and "inset: -7px -3px" in phone, \
        "HOME_SOP D2: Open all 25 units, Ask Kai, the window's link and the footer's links are 44 px taps on a phone"
    assert ".ld .ld-jend { margin-top: 20px;" in css, "Known traps: .ld p { margin: 0 } beat .ld-jend, so the link touched the last stage"
    paths = section("paths")
    assert "ld-btn" not in paths and ".ld-path:nth-child(2)" not in css and "grid-row: span 4;" in css, \
        "HOME_SOP G9: the three paths look alike, with no button (the owner, 2026-12-11)"
    assert "grid-template-rows: subgrid" in css, "HOME_SOP G9: the paths' rows line up across the cards"
    assert "align-items: stretch; border: 1.5px solid var(--ink); border-radius: 18px;" in css and ".ld-kai .ld-log { flex: 1 1 0; height: auto; min-height: 0;" in css, \
        "HOME_SOP D8: Kai's chat runs from Kai's top to the last question"
    assert ".ld-kai.on .ld-log { flex: none; height: 420px; }" in css and '$("#ld-kai").classList.add("on")' in HTML, "HOME_SOP D8: it grows to 420 once you ask"
    assert ".ld-kai .ld-log, .ld-kai.on .ld-log { flex: none; height: auto; min-height: 150px; max-height: 380px; }" in phone, "a phone's chat is short until there's an answer"


def test_the_copy_cuts_and_papercuts_hold():  # A1, D6, G8, G9 (the owner, 2026-12-11: "Ship all seven")
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    phone = css[css.index("@media (max-width: 760px)"):]
    assert "Ask her something" not in HTML and "<h3>Meet Penny. <span>You'll build her with evals.</span></h3></div>" in HTML, "the heading stands alone"
    assert ".ld .ld-demo-label h3 span { display: inline-block; }" in HTML, "a phone breaks it after Meet Penny. only"
    assert 'data-label="Evals"' in HTML and 'data-label="Tests"' not in HTML, "HOME_SOP D6: the third clip's window says Evals, Unit 10's name"
    assert "<h2>Your own learning path.</h2>" in section("paths") and "Your ambition" not in HTML
    assert "ld-pfoot" not in HTML and "Times are estimates" not in HTML, "HOME_SOP G9: no line under the paths"
    assert "min-height: 210px" not in css, "Penny's chat fits her welcome: no blank under it"
    assert ".ld-try-head .ld-who { display: contents; }" in narrow() and ".ld-try-head .ld-live { grid-column: 3; grid-row: 1;" in narrow(), \
        "HOME_SOP G8: on a phone (and a tablet) Penny's pill sits on her name's line"
    assert section("paths").count('<div class="ld-what"><p class="ld-for">') == 3, "HOME_SOP G9: who it's for and what you do share a row, so no hole"


def narrow():
    """The landing page's @media (max-width: 1000px) block: what a tablet and a phone share."""
    return re.search(r"@media \(max-width: 1000px\) \{(.*?)\n  \}", HTML, re.S).group(1)


def test_a_tablet_gets_the_phone_layout():  # D6, G8, A6 (2026-12-14): 761 to 1000 wide got a squeezed laptop page
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    tab = narrow()
    assert ".lv-app { grid-template-columns: minmax(0, 1fr);" in tab and ".lv-ag, .lv-two { grid-template-columns: minmax(0, 1fr); }" in tab, \
        "HOME_SOP D6: below 1000 the window's sidebar becomes a row and its scenes stack, so their words stay as big as a laptop's"
    assert ".ld-try-head { display: grid;" in tab and ".ld-try-head .ld-who small { grid-column: 2 / 4; grid-row: 2;" in tab, \
        "HOME_SOP G8: below 1000 Service agent at Copper Pot gets its own line, under her name and pill"
    times = re.search(r"\.ld-times div \{[^}]*\}", css).group(0)
    assert "flex-wrap: nowrap" in times and ".ld-times dd { margin: 0 0 0 auto;" in css, \
        "HOME_SOP G8: every pace row keeps its hours on its name's line, its units on a line under the name"



def test_the_open_items_hold():  # D6, G8 (2026-12-14): the owner's "Ship 1 and 2A" on the tablet review's open items
    assert '<span class="ld-meta">UNITS 14 AND 15</span>' in HTML and "14 TO 15" not in HTML, \
        "HOME_SOP D6: Launch is two units, so its label says AND; TO is only for three or more"
    phone = re.search(r"@media \(max-width: 760px\) \{(.*?)\n  \}", HTML, re.S).group(1)
    assert ".ld-vs { grid-template-columns: minmax(0, 1fr); }" in phone and "border-top: 1.5px solid var(--ink)" in phone, \
        "HOME_SOP G8: on a phone Using AI sits over Building AI, so each line fits on one"
    assert ".ld-vs { display: grid; grid-template-columns: 1fr 1fr;" in HTML, "a laptop keeps the two side by side"

def test_the_bar_button_fits_itself():  # D7: measured, so a long unit name or another link can't push it out
    assert ".ld-top.fit0 .ld-free, .ld-top.fit1 .ld-more, .ld-top.fit2 .ld-unit, .ld-top.fit3 .ld-rest, .ld-top.fit4 > .ld-btn svg, .ld-top.fit5 > .ld-btn { display: none; }" in HTML
    assert 'addEventListener("resize", fit)' in HTML and "document.fonts.ready.then(fit)" in HTML, \
        "HOME_SOP D7: the bar's button shortens itself when the bar is full, again on resize and once fonts load"
    assert 'fitBar(open ? ["fit1", "fit2", "tight", "fit4", "fit5"] : ["fit3", "tight", "fit4", "fit5"])' in HTML \
        and 'fitBar(["fit0", "tight", "fit3"])' in HTML, \
        "a returning learner's Continue drops the unit's name, its number, its icon, then hides at 320; a new visitor's drops free, then says Start"


def test_the_corner_names_the_site_and_the_page_the_course():  # C4
    """The site and its course share one name, Agent Classroom (the owner, 2026-12-14; it was prek ai and Agent Classroom).
    The corner says it after Kai's face; the footer's line says what it is (the comparison table that named it was cut, 2026-12-10)."""
    import seo
    import server
    corner = re.search(r'<a class="ld-brand" href="/">(?:<img [^>]*alt=""[^>]*>)?([^<]+)</a>', HTML)  # Kai's face, then the name
    assert corner and corner.group(1) == seo.SITE_NAME, "HOME_SOP C4: the corner names the site"
    foot = re.search(r'<footer class="ld-foot">(.*?)</footer>', HTML, re.S).group(1)
    line = re.search(r'<footer class="bl-foot">.*?<p>(.*?)</p>', TestClient(server.app).get("/blog").text, re.S).group(1)
    # the blog foot's own words: Penny is a service agent on both (V1)
    assert f"<p>{line}</p>" in foot, \
        "HOME_SOP C4: the footer names the course, in the blog foot's words (the owner, 2026-12-11)"
    assert line.startswith(f"{seo.COURSE_NAME} is a free, hands-on course:") and "home of" not in line


def test_the_phone_papercuts_hold():  # A7, D12, G8, G9: the phone review (the owner, 2026-12-20: "all. but no 3A.")
    from workshop import learn
    css = HTML[HTML.index("<style>"):HTML.index("</style>")]
    bar = HTML[HTML.index('<div class="ld-bar" id="ld-bar">'):HTML.index('<header class="ld-top">')]
    assert 'if ("IntersectionObserver" in window) document.getElementById("ld-bar").classList.add("watch");' in bar \
        and 'bar.classList.add("watch")' not in HTML, "HOME_SOP A7: the bar waits for the hero's button from the first paint, not after a flash"
    phone = css[css.index("@media (max-width: 760px)"):]
    assert ".ld .lv-tline { min-height: 3em; display: grid; align-content: center; }" in phone, \
        "HOME_SOP D12: on a phone the tabs' line keeps room for two lines, so the window holds still"
    card = re.search(r"\.ld-path \{[^}]*\}", css).group(0)
    assert "box-shadow: none" in card and "solid #d8d2c2" in card and "var(--ink)" not in card, "HOME_SOP G9: the path cards are flat, nothing to tap"
    rows = re.findall(r'<div><dt>([^<]*)<span class="ld-nw">([^<]+)</span></dt><dd>', section("curriculum"))
    assert rows == [("★ Core path ", f"{len(learn.CORE)} ★ units"), ("Basic certificate ", "Units 0 to 15"),
                    ("Advanced certificate ", f"Units 0 to {len(learn.UNITS)}")], rows
    assert ".ld-times .ld-nw { display: block;" in css and "flex-wrap: nowrap" in re.search(r"\.ld-times div \{[^}]*\}", css).group(0), \
        "HOME_SOP G8: every pace row keeps its hours on its name's line, its units under the name"


def test_a_chat_never_holds_the_page_still():  # D13: Chrome applies contain even to a box with nothing to scroll
    css = re.sub(r"/\*.*?\*/", "", HTML[HTML.index("<style>"):HTML.index("</style>")], flags=re.S)
    held = [m.group(1).strip() for m in re.finditer(r"([^{}]+)\{[^{}]*overscroll-behavior[^{}]*\}", css)]
    assert held == [".ld-menu nav"], f"HOME_SOP D13: only the phone menu, which lies over the page, keeps its scroll to itself: {held}"
