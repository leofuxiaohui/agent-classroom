"""Learn (/units) is the course map on every screen: Continue on top, the five groups as one line, with your path
(the home page's three) on top. A wide screen used to skip it and jump straight into your unit, so a laptop never saw
the map. The picker's facts come from the home page and the docs, so these check them against their sources.
Run: uv run pytest -q tests/test_course_map.py
"""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
YOU = (ROOT / "web" / "you.html").read_text(encoding="utf-8")  # your level, badges, story and hard cases (UAT row 615)
WORKSHOP = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8")
LESSON_JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")


def page() -> str:
    return TestClient(server.app).get("/units").text


def path_data(html: str) -> dict:
    return json.loads(re.search(r"<script>window\.PATH = (\{.*?\});</script>", html).group(1))


def test_a_wide_screen_stays_on_the_map():
    assert "location.replace" not in SRC and "location.href =" not in SRC
    assert 'matchMedia("(min-width: 861px)")' in SRC and 'addEventListener("change", draw)' in SRC  # redrawn, not sent away


def test_continue_comes_from_the_same_place_as_the_sidebars():
    assert "XP?.next?.()" in SRC  # web/xp.js picks it for the sidebar's Continue card too, so the two agree
    assert SRC.index('id="un-path"') < SRC.index('id="un-next"') < SRC.index('id="un-list"') and 'id="you"' not in SRC
    assert '"Continue"' in SRC and 'go.kind === "next" ? "Start"' in SRC and 'role="progressbar"' in SRC


def test_the_map_has_every_unit_the_sidebar_has_in_its_group():
    html = page()
    side = re.findall(r'data-lesson="([a-z_]+)"', html)
    units = path_data(html)["lessons"]
    assert [u["id"] for u in units] == side and len(side) == 25
    # The groups, in the sidebar's order, each with its key from workshop/learn.py.
    keys = re.findall(r'^\s*\["([a-z]+)", "([A-Za-z]+)", "[a-z]+", "', SRC.split("const GROUPS = [")[1].split("];")[0], re.M)
    assert [k for k, _ in keys] == list(learn.UNIT_GROUPS.values())
    assert [name for _, name in keys] == list(learn.UNIT_GROUPS)
    for group, key in learn.UNIT_GROUPS.items():
        nav = [h.rsplit("/", 1)[-1] for h, _ in dict(server.NAV)[group]]
        assert [u["id"] for u in units if u["unit"] == key] == nav, group
    # The units come from window.PATH, never typed into the page.
    script = SRC.split("<script>")[1]
    for _, href, name in server._units():
        if name not in learn.UNIT_GROUPS:  # "Launch" is a group and a unit
            assert f'"{name}"' not in script and href not in script, f"{name} is typed into units.html"
    assert "P.lessons.filter((l) => l.unit === key)" in SRC


def test_each_unit_shows_done_current_its_star_and_minutes():
    assert "learn.done.${id}" in SRC and 'aria-current="step"' in SRC
    assert "un-star" in SRC and "l.core" in SRC
    assert "learn.mins.${l.id}" in SRC and "l.mins" in SRC
    assert 'key === "grow" ? " un-opt"' in SRC and "border-style: dashed" in SRC  # Grow is optional, so it's dashed
    assert 'href="${adv ? "/certificate?tier=advanced" : "/certificate"}"' in SRC  # both certificates are on the line


def test_your_path_is_the_home_pages_three_and_greys_what_is_off_it():
    """The owner, 2026-12-12: Learn shows the three paths from the home page as one choice, above Continue, and cuts
    "How to learn this course". A unit off your path is greyed, never locked."""
    assert "How to learn this course" not in SRC and "un-tip" not in SRC and "un-guide" not in SRC
    picker = SRC.split('<div class="un-path" id="un-path"')[1].split("</div>")[0]
    assert 'role="radiogroup"' in picker and picker.count('role="radio"') == 3
    names = re.findall(r'data-path="([a-z]+)"[^>]*>(?:(?!</button>).)*?<b>([^<]+)</b><small>(About [^<]+?)<', picker)
    assert [(k, n) for k, n, _ in names] == [("explorer", "AI Explorer"), ("builder", "AI Product Builder"), ("engineer", "AI Engineer")]
    # The same names and times as the home page's path cards
    home = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    cards = re.findall(r'<span class="ld-time">([^<]+)</span></div>\s*<h3>([^<]+)</h3>', home)
    assert [(n, t) for _, n, t in names] == [(n, t) for t, n in cards]
    # Each card's line counts its path's units, one line on a laptop; the note keeps only "Change it any time."
    lessons = path_data(page())["lessons"]
    core, basic = sum(1 for l in lessons if l.get("core")), sum(1 for l in lessons if not l.get("optional"))
    assert f" · {core} ★ units<" in picker and f" · {basic} units · Basic<" in picker and f" · {len(lessons)} units · Advanced<" in picker
    assert (core, basic, len(lessons)) == (11, 16, 25) and len(server._units()) == 25
    assert '<p class="un-path-note">Change it any time.</p>' in picker
    # The paths: the starred core path, the 16 Basic units, all 25; none saved is Product Builder, the Basic certificate
    assert 'explorer: ["AI Explorer", (l) => !!l.core]' in SRC and 'builder: ["AI Product Builder", (l) => !l.optional]' in SRC
    assert 'localStorage.getItem("learn.path")' in SRC and ': "builder"; };' in SRC
    assert "units on your path" in SRC
    assert "(not on your path)" in SRC and ".un-row.un-off { opacity: .45; }" in SRC
    assert "const off = !on(l) && !cur && !done;" in SRC  # work you did stays bold off your path (row 610)
    # A greyed unit drops its subtitle, but a greyed certificate keeps its After Unit N (UAT row 147)
    assert ".un-rows:not(.un-cert) .un-row.un-off .nm small { display: none; }" in SRC
    assert "ArrowRight: 1" in SRC  # the arrows move the choice, as in a radio group
    # Continue follows it: an AI Explorer's next unit is the next starred one (web/xp.js)
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert 'path === "explorer" && all.find((l) => !l.done && l.core)' in xp and 'core: a.hasAttribute("data-core")' in xp
    # What the guide said that still matters: the core path in the docs. Unit feedback is the owner's page, opened by
    # its address, not linked from Learn (the owner, 2026-12-13)
    assert 'href="/feedback"' not in SRC and "un-fb" not in SRC
    core = "about 2 hours: Unit 0, a few starred lessons from Units 1 to 6, the Agent page, Unit 8's first two lessons, then Units 9 and 15."
    assert core in WORKSHOP and core in (ROOT / "README.md").read_text(encoding="utf-8")
    assert all(isinstance(learn.CORE[k], list) for k, _ in learn.LESSONS)
    assert any(learn.CORE[k] != [1] for k, _ in learn.LESSONS)


def test_your_card_shows_the_face_and_name_from_the_help_desk_and_the_cast_shows_you_once():
    SRC = YOU  # on Your progress since UAT row 615
    assert 'const look = window.TEAM_ART || "you", name = (localStorage.getItem("cl.agent") || "").trim();' in SRC
    assert 'id="me-face" aria-expanded="${looksOpen}" aria-controls="me-looks"' in SRC and 'class="me-pen"' in SRC
    assert 'id="me-looks" role="group"' in SRC and "window.TEAM_ART = b.dataset.look;" in SRC and 'e.key === "Escape"' in SRC
    assert '["kai", "penny"].filter((k) => cast[k])' in SRC and '"kai", "penny", "you"' not in SRC


def test_learn_says_each_thing_once():
    """The owner, 2026-12-12 (UAT row 610): one short line per group, no "Done" under a ✓, no count on the map's heading
    (the hero has it), the hero says when your path is done, and the sidebar's Next up hides on Learn."""
    lines = re.findall(r'\["(plan|build|run|launch|grow)", "[A-Za-z]+", "[a-z]+", "([^"]+)"\]', SRC)
    assert [k for k, _ in lines] == ["plan", "build", "run", "launch", "grow"]
    assert all(len(t) <= 56 for _, t in lines), [t for _, t in lines if len(t) > 56]  # two lines at most, at 1280
    assert ".un-stop p { margin: 4px 0 0; color: var(--muted); font-size: 12.5px; line-height: 1.4; min-height: 2.8em; }" in SRC
    # what Grow's line used to say is the ADVANCED tag's tooltip
    assert 'title="Advanced, for builders: needed for the Advanced certificate, not for Basic">Advanced</span>' in SRC
    assert 'done ? "Done" : meta' not in SRC and "[where, meta].filter(Boolean)" not in SRC
    assert "const sub = wide ? where || meta : where;" in SRC  # where you were, or its minutes: one, not both (row 615)
    assert '<span class="sr"> (done)</span>' in SRC  # a screen reader still hears it
    assert '<h2 id="un-map-h">Your roadmap</h2>' in SRC and "un-map-sum" not in SRC
    assert 'got === pool.length && go.kind === "next" ? `${pathName} done · ${here?.optional ? "Advanced next" : "Next up"}` : go.top' in SRC
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert 'el.hidden = !go || location.pathname === go.page || location.pathname === "/units";' in xp


def test_learn_is_shorter_and_its_pill_is_small():
    """The owner, 2026-12-13: the story is two short sentences, the face picker one line, and the hero's pill one word,
    small and plain (no icon, no hard shadow), in every skin. The story and the face picker are on Your progress."""
    assert "Penny is Copper Pot's new AI agent. She starts on launch night, and you get her ready, with Kai as your coach." in YOU
    assert "night shift" not in YOU and "three customers are saved for last" not in YOU
    assert '<p>Pick a face. <a href="/desk">Change your name</a></p>' in YOU
    assert '<span class="un-go">${esc(label)}</span>' in SRC and "Start Unit" not in SRC and "Start with Unit" not in SRC
    assert "padding: 7px 20px; min-height: 36px;" in SRC
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    go = [l for l in skins.splitlines() if "body .un-go" in l]
    assert go and all("var(--hard)" not in l and "0 4px 0" not in l for l in go), go


def test_static_files_are_checked_again_on_every_load():
    from fastapi.testclient import TestClient
    import server
    r = TestClient(server.app).get("/static/art/you.svg")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"
    assert "headset" not in r.text.lower() and "#374151" not in r.text


def test_a_file_linked_by_its_hash_is_kept_a_year_and_any_other_is_checked_again():
    """A lesson's CSS and scripts carry a hash of the file, not its time (on Vercel every file has the same time),
    so the browser and Vercel's CDN keep them; an old or missing hash, or none, is checked again (no-cache)."""
    import re
    from fastapi.testclient import TestClient
    import server
    c = TestClient(server.app)
    page = c.get("/learn/prompt").text
    urls = re.findall(r'(?:src|href)="(/(?:static|skin)/[^"]+\?v=[^"]+)"', page)
    assert any("style.css" in u for u in urls) and any("/skin/dark.css" in u for u in urls), urls
    for u in urls:
        assert re.search(r"\?v=[0-9a-f]{8,}$", u), u
        r = c.get(u)
        assert r.status_code == 200 and r.headers["cache-control"] == server.KEEP, (u, r.headers.get("cache-control"))
    style = next(u for u in urls if "style.css" in u)
    for stale in (style.split("?")[0], style.split("?")[0] + "?v=1540000000", style.split("?")[0] + "?v=0123456789"):
        assert c.get(stale).headers["cache-control"] == "no-cache", stale
    assert c.get("/skin/dark.css?v=0123456789").headers["cache-control"] == "no-cache"
    assert c.get("/static/../server.py?v=0123456789").status_code == 404
    v = server._hash(server.ROOT / "web" / "style.css")[:10]
    assert server.asset("style.css") == f"/static/style.css?v={v}"


def test_each_path_has_the_home_pages_icon_and_says_who_its_for_on_hover():
    """UAT row 616 (the owner, 2026-12-13): each path on Learn wears the home page's icon, and a tip on hover or
    keyboard focus says who it's for and what you'll learn, in the home page's own words. A phone has no hover."""
    picker = SRC.split('<div class="un-path" id="un-path"')[1].split("</div>")[0]
    home = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    paths = home.split('<div class="ld-paths">')[1].split("</section>")[0]
    cards = re.findall(r'<span class="ld-tile (\w+)"><svg class="ld-ico"><use href="#i-(\w+)"/></svg></span>.*?'
                       r'<p class="ld-for">For ([^<]+)</p>.*?<strong>You\'ll learn to</strong>([^<]+)</p>', paths, re.S)
    buttons = re.findall(r'<button type="button" role="radio" data-path="([a-z]+)" aria-labelledby="un-pn-\1" aria-describedby="un-pt-\1">'
                         r'<span class="un-tile (\w+)" aria-hidden="true"><svg viewBox="0 0 24 24">(.*?)</svg></span>'
                         r'<span class="un-pn" id="un-pn-\1">.*?</small></span>'
                         r'<span class="un-path-tip" id="un-pt-\1"><strong>For</strong> ([^<]+)\.<br><strong>You\'ll learn to</strong> ([^<]+)</span></button>', picker)
    assert [k for k, *_ in buttons] == ["explorer", "builder", "engineer"] and len(cards) == 3
    for (k, tile, svg, who, learn), (ld_tile, icon, ld_who, ld_learn) in zip(buttons, cards):
        assert tile == ld_tile, k  # sun, mint, sky
        sym = re.search(rf'<symbol id="i-{icon}" viewBox="0 0 24 24">(.*?)</symbol>', home).group(1)
        assert svg == sym, k  # the very same drawing
        assert who == ld_who, k
        assert learn == ld_learn[0].lower() + ld_learn[1:], k
    # Hidden until hover (only where there is hover) or keyboard focus; Esc puts it away; it never names the button
    assert "@media (hover: hover) { .un-path button:hover .un-path-tip { visibility: visible;" in SRC
    assert ".un-path button:focus-visible .un-path-tip { visibility: visible;" in SRC
    assert 'document.addEventListener("keydown", (e) => { if (e.key === "Escape") picker.classList.add("un-quiet"); });' in SRC and ".un-path.un-quiet button .un-path-tip { visibility: hidden; opacity: 0; transition: none; }" in SRC
    # Esc must outrank the hover rule (UAT row 616 caught it losing), so it comes after it with the same weight
    assert SRC.index(".un-path.un-quiet button .un-path-tip") > SRC.index(".un-path button:hover .un-path-tip")
    # The middle tip is centered on its card: from its left edge it reached 48px past a 390-wide phone
    assert '.un-path [data-path="builder"] .un-path-tip { left: 50%; transform: translateX(-50%); }' in SRC
    tip_css = re.search(r"\.un-path-tip \{([^}]+)\}", SRC).group(1)
    assert "visibility: hidden" in tip_css and "font-size: 13px" in tip_css


def test_a_first_visit_gets_kais_tour():  # the owner, 2026-12-20: the store's tour look on the Roadmap, on a first visit
    tour = SRC.split("window.PAGE_TOUR = {", 1)[1].split("] };", 1)[0]
    assert '"tour.units"' in tour and tour.count("title:") == 3, "three cards: Start, the roadmap, Ask Kai"
    assert '"#un-path"' not in tour and '[$(".un-next")]' in tour and '#un-list .un-stop' in tour and '[$("#kai-open")]' in tour
    assert tour.index('[$(".un-next")]') < tour.index("#un-list .un-stop") < tour.index('[$("#kai-open")]'), \
        "Start first (the owner, 2026-12-20): the visitor pressed Start, and the path is a line on that card"
    assert "path()" in tour, "the Start card names the path that's picked, not a fixed one"
    assert SRC.index("window.PAGE_TOUR") < SRC.index("const P = window.PATH"), "set before tour.js loads"
    seen = SRC.split("window.PAGE_TOUR", 1)[0]
    assert '"learn.last"' in seen and '"learn.done."' in seen and 'localStorage.setItem("tour.units", "1")' in seen, \
        "someone already in the course never gets it"
    assert 'id="kh"' not in SRC and "learn.kaiHi" not in SRC, "the text card it replaced is gone"
    page = TestClient(server.app).get("/units").text
    assert "tour.js" in page and "Tour or a question" in page, "the server loads the tour, and Ask Kai offers it"


def test_the_continue_card_is_slim():  # the owner, 2026-12-20: make this green pill smaller
    assert "border-radius: 18px; padding: 12px 22px; }" in SRC
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    assert ":where([data-skin]) body .un-next b { font-size: 1.3rem; }" in skins and "body .un-next b { font-size: 1.2rem; } }" in skins
