"""The free tools page (/tools, workshop/free_tools.py): one card for each tool, which Tools in every top bar opens.
UAT row 671 checks it in the browser."""
import html
import json
import re

from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT
from workshop import chef, decide_sim, detective, free_tools, rag_sim, redteam, roi_calc, trace_sim

client = TestClient(server.app)


def _page() -> str:
    r = client.get("/tools")
    assert r.status_code == 200
    return r.text


def test_it_lists_every_tool_and_nothing_else():
    page = _page()
    assert page.count("<h1>") == 1 and "<h1>Tools</h1>" in page
    cards = re.findall(r'<li><a href="([^"]+)"><img [^>]+><span><b>([^<]+)</b>', page)
    assert cards == [(rag_sim.PATH, "RAG simulator"), (roi_calc.PATH, "ROI calculator"), (trace_sim.PATH, "Trace simulator"),
                     (redteam.PATH, "Red-team simulator"), (decide_sim.PATH, "Decision model simulator"), (detective.PATH, "Trace Detective"), (chef.PATH, "Context Chef")]
    main = page.split("<main", 1)[1].split("</main>", 1)[0]
    # the owner, 2026-12-16: no lede under the title and no unit chips on the cards, just the title and a card per tool
    assert 'class="bl-by"' not in main and 'class="bl-units"' not in main and "/learn/" not in main
    for path in (rag_sim.PATH, roi_calc.PATH, trace_sim.PATH, redteam.PATH, decide_sim.PATH, detective.PATH, chef.PATH):
        assert client.get(path).status_code == 200, path


def test_tools_in_every_top_bar_opens_it_and_marks_it_here():
    for path in ("/tools", rag_sim.PATH, roi_calc.PATH, trace_sim.PATH, redteam.PATH, decide_sim.PATH, detective.PATH, chef.PATH):
        nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', client.get(path).text, re.S).group(1)
        nav = re.sub(r'<span class="bl-dd-menu">.*?</span>', "", nav)  # its box of the tools, tested below
        assert re.findall(r'href="([^"]+)"', nav) == ["/", "/tools", "/art", "/blog", "/about", seo.REPO], path  # Art: tests/test_art.py
        assert re.findall(r"aria-current", nav) == ["aria-current"] and '<a href="/tools" aria-current="page">Tools</a>' in nav, path
    nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', client.get("/blog").text, re.S).group(1)
    assert '<a href="/tools">Tools</a>' in nav, "a page that isn't a tool doesn't mark Tools"
    landing = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    assert '<span class="ld-dd"><a href="/tools">Tools</a>' in landing, "the home page's Tools opens /tools, not one tool"


def test_search_engines_and_ai_assistants_can_find_it():
    page = _page()
    assert f"<title>{free_tools.TITLE} | {seo.SITE_NAME}</title>" in page
    assert f'<meta name="description" content="{html.escape(free_tools.DESCRIPTION)}">' in page
    assert len(free_tools.DESCRIPTION) <= 160
    ld = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    kinds = {d["@type"]: d for d in ld}
    assert [i["url"].rsplit("/tools", 1)[1] for i in kinds["CollectionPage"]["mainEntity"]["itemListElement"]] == ["/rag", "/roi", "/trace", "/redteam", "/decide", "/detective", "/chef"]
    assert [i["name"] for i in kinds["BreadcrumbList"]["itemListElement"]] == ["Home", "Tools"]
    assert "/tools</loc>" in client.get("/sitemap.xml").text
    assert "/tools): " in client.get("/llms.txt").text


def test_each_card_has_an_open_button():
    page = _page()
    assert re.findall(r'<a class="bl-btn" href="([^"]+)">([^<]+) <span', page) == [
        (rag_sim.PATH, "Try the simulator"), (roi_calc.PATH, "Open the calculator"), (trace_sim.PATH, "Try the simulator"),
        (redteam.PATH, "Try the simulator"), (decide_sim.PATH, "Try the simulator"), (detective.PATH, "Play the game"), (chef.PATH, "Play the game")]  # the holiday toys moved to /art (tests/test_art.py)


def test_the_footer_links_tools_on_every_blog_page():
    for path in ("/tools", "/blog", rag_sim.PATH):
        foot = re.search(r'<nav aria-label="Footer">(.*?)</nav>', client.get(path).text, re.S).group(1)
        assert '<a href="/tools">Tools</a>' in foot, path


def _cards() -> dict[str, str]:
    """Each card's HTML by its tool's key."""
    cards = re.findall(r"<li><a href=.*?</li>", _page().split("<main", 1)[1].split("</main>", 1)[0], re.S)
    assert len(cards) == len(free_tools.TOOLS)
    return {t[-1]: c for t, c in zip(free_tools.TOOLS, cards)}


def test_each_card_shows_the_tool_itself():  # UAT row 908; the owner, 2027-01-01: a real close-up, as on the Art page
    for key, card in _cards().items():
        small, big = re.search(r'<img class="bl-pic" alt="" src="[^"]+" srcset="([^" ]+) 600w, ([^" ]+) 1200w"', card).groups()
        for url, name, w in ((small, f"tools-{key}-shot-600.webp", 600), (big, f"tools-{key}-shot.webp", 1200)):
            assert re.fullmatch(rf"/static/art/{re.escape(name)}\?v=\w+", url), "a new picture gets a new URL"
            head = (ROOT / "web" / "art" / name).read_bytes()
            assert len(head) < 150_000, name
            # a lossy WebP: RIFF, then VP8 , then its width and height at bytes 26 to 29
            assert head[12:16] == b"VP8 " and (int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF) == (w, w * 3 // 4), name


def test_each_card_has_three_clips_with_their_labels():
    for key, card in _cards().items():
        tabs = re.findall(r'data-clip="/static/art/tool-clips/([\w-]+)\.webp\?v=\w{10}" data-still="/static/art/tool-clips/([\w-]+)\.jpg\?v=\w{10}" '
                          r'data-ms="(\d+)">([^<]+)</button>', card)
        assert [(c, label) for c, _, _, label in tabs] == [(f"{key}-{c}", label) for c, label in free_tools.CLIPS[key]], key
        assert all(c == still and 4000 <= int(ms) <= 10_000 for c, still, ms, _ in tabs), tabs
    names = {f"{k}-{c}" for k, cs in free_tools.CLIPS.items() for c, _ in cs}
    files = {p.name for p in free_tools.CLIP_DIR.iterdir()}
    assert len(names) == 21 and files == {f"{n}.{x}" for n in names for x in ("webp", "jpg")}
    for n in names:
        data = (free_tools.CLIP_DIR / f"{n}.webp").read_bytes()
        assert len(data) < 600_000 and b"ANMF" in data, n
    assert '<script src="/static/art-clips.js?v=' in _page()


def test_a_card_links_its_guide_and_its_code():
    """The guide is the post about that tool, which links back to it; a tool with no such post has no blog link (the
    owner, 2027-01-01). The GitHub mark opens the tool's own code, a file that's there."""
    for (path, name, *_, key), card in zip(free_tools.TOOLS, _cards().values()):
        guides = re.findall(r'<a class="bl-story" href="/blog/([\w-]+)" aria-label="Read the guide: ([^"]+)">Read the guide</a>', card)
        about = [p for p in (ROOT / "blog").glob("*.md") if p.name != "README.md" and re.search(rf"\({path}[)#?]", p.read_text(encoding="utf-8"))]
        assert guides == ([(free_tools.GUIDE[key], name)] if key in free_tools.GUIDE else []), key
        assert (key in free_tools.GUIDE) == bool(about), f"{key}: a tool has a guide when a post links it"
        if guides:
            assert guides[0][0] in {p.stem for p in about} and client.get(f"/blog/{guides[0][0]}").status_code == 200
        code = re.search(rf'<a class="bl-code" href="{re.escape(seo.REPO)}/blob/main/([^"]+)"[^>]*aria-label="View the code of {name} on GitHub"', card).group(1)
        assert (ROOT / code).is_file(), code


def test_a_cards_line_is_short_and_says_what_you_do():
    assert set(free_tools.LINES) == {t[-1] for t in free_tools.TOOLS}
    for key, card in _cards().items():
        line = html.unescape(re.search(r'<span class="bl-stat">([^<]+)</span>', card).group(1))
        assert line == free_tools.LINES[key] and len(line) <= 66 and "Penny" not in line, line


def test_tools_in_every_bar_opens_a_box_of_the_tools():
    """Tools in the blog's bar and the home page's opens /tools, and on a laptop a box under it names each tool, from
    the menu's own list (free_tools.MENU: short names in one list with no headings, the owner's, 2026-12-19, each with its
    tile and a line of what you do there, layout C); the home page's phone menu lists them under Tools, the same."""
    assert sorted(p for p, *_ in free_tools.MENU) == sorted(p for p, *_ in free_tools.TOOLS), "every tool, once"
    want = list(free_tools.MENU)
    item = (r'<a {}href="([^"]+)"><img class="{}" src="/static/art/tools-([a-z]+)-thumb\.webp[^"]*" alt="" '
            r'width="(\d+)" height="\3"><b>([^<]+)</b><small>([^<]+)</small></a>')
    def read(box, a="", tile="ld-tt"):
        assert "<small class=" not in box, "no Simulators or Games heading (the owner, 2026-12-19)"
        rows = re.findall(item.format(a, tile), box)
        assert all(m[0] == "/tools/" + m[1] for m in rows), "each tile is its own tool's"
        return [(m[0], m[3], m[4]) for m in rows]
    for page in ("/blog", "/tools", "/tools/rag", "/about"):
        box = re.search(r'<span class="bl-dd"><a href="/tools"[^>]*>Tools</a><span class="bl-dd-menu">(.*?)</span></span>', client.get(page).text)
        assert box and read(box.group(1), tile="bl-dd-t") == want, page
    home = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    box = re.search(r'<span class="ld-dd"><a href="/tools">Tools</a><span class="ld-dd-menu">(.*?)</span></span>', home)
    assert box and read(box.group(1)) == want, "the home page's bar"
    menu = re.search(r'<div class="ld-mtl" id="ld-mtl" hidden>(.*?)</div>', home).group(1)
    assert read(menu, 'class="ld-sub" ') == want, "the home page's phone menu"
    for path, *_ in free_tools.MENU:  # every tile is there, a 96px square WebP (scripts/make_tool_thumbs.py)
        head = (ROOT / "web" / "art" / f"tools-{path.rsplit('/', 1)[1]}-thumb.webp").read_bytes()[:30]
        assert head[12:16] == b"VP8 " and (int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF) == (96, 96), path
    for _, name, *_ in free_tools.TOOLS:  # the cards keep the full names people search
        assert f">{name}<" in client.get("/tools").text, name
    for css in (seo.CSS, home):  # only where a pointer can hover: a phone's tap still opens /tools
        assert re.search(r"@media \(hover: hover\) \{\s*\.(bl|ld)-dd > a::after", css)


TOOL_PATHS = {"rag": rag_sim.PATH, "roi": roi_calc.PATH, "trace": trace_sim.PATH, "redteam": redteam.PATH, "decide": decide_sim.PATH, "detective": detective.PATH, "chef": chef.PATH}


def test_each_tool_has_its_own_share_picture():  # UAT row 692: a link to a tool shows that tool's card, not the home page's
    assert set(free_tools.CARDS) == {t[-1] for t in free_tools.TOOLS} == set(TOOL_PATHS)
    names = {c["name"] for c in seo.og_cards()}  # scripts/make_og.py draws these and keeps them (test_blog checks each is current)
    for key, path in TOOL_PATHS.items():
        card = seo.tool_card(key)
        assert card["name"] in names and card["print"].startswith(f"tools-{key}-hero.webp?v=") and card["chip"].startswith("Free ")
        page = client.get(path).text
        src = f"http://testserver/static/og/tool-{key}.jpg"
        assert f'property="og:image" content="{src}"' in page and f'name="twitter:image" content="{src}"' in page, path
        assert 'name="twitter:card" content="summary_large_image"' in page and "/static/og/home.jpg" not in page, path


def test_each_tool_has_the_blogs_share_pill_by_its_title():  # BLOG_SOP F13's pill, and no row of every site (the owner, 2026-12-16)
    for key, path in TOOL_PATHS.items():
        page = client.get(path).text
        row = re.search(r'<div class="tl-title"><h1>[^<]+</h1><a class="bl-sh tl-gh" href="([^"]+)"[^>]*>.*?</a>(<button[^>]*>)', page)
        # the GitHub mark by the title opens the tool's own code: it's open source (the owner, 2026-12-30)
        assert row and row[1] == f"{seo.REPO}/blob/main/web/tools/{key}.js" and (seo.ROOT / "web" / "tools" / f"{key}.js").is_file(), path
        assert 'class="bl-sh" data-share' in row[2], path
        assert f'data-title="{html.escape(free_tools.CARDS[key][0])}"' in row[2], path
        assert 'class="bl-share"' not in page and "{SHARE}" not in page, path
        # share.js once, before the tool's own script, so a game's Share and the calculator's find window.Share
        assert page.count("window.Share = ") == 1, path
        assert page.index("window.Share = ") < page.index(f'src="/static/tools/{key}.js'), path


def test_the_games_and_the_calculator_share_through_the_menu():
    for game, title in (("chef", "Context Chef"), ("detective", "Trace Detective")):
        js = (ROOT / "web" / "tools" / f"{game}.js").read_text(encoding="utf-8")
        assert f'Share.press(btn, {{ url, title: "{title}", text }})' in js and 'share(b);' in js, game
    # the calculator's card downloads a CSV instead (the owner, 2026-12-16; tests/test_roi_calc.py); Share is by its title
    roi = (ROOT / "web" / "tools" / "roi.html").read_text(encoding="utf-8")
    assert ">Download as CSV</button>" in roi and 'id="share"' not in roi


def test_every_tool_ends_on_learn_why_then_open_answers():  # UAT rows 670, 675, 684, 685: one pattern on all four (the owner, 2026-12-16)
    for path, mod in (("/tools/rag", rag_sim), ("/tools/roi", roi_calc), ("/tools/trace", trace_sim), ("/tools/redteam", redteam), ("/tools/decide", decide_sim), ("/tools/detective", detective), ("/tools/chef", chef)):
        page = client.get(path).text
        assert page.count("<h2>Learn why</h2>") == 1 and "<h3>In the free course</h3>" in page and "<h3>On the blog</h3>" in page, path
        assert page.index("<h2>Learn why</h2>") < page.index("<h2>Questions people ask</h2>"), path
        faq = re.search(r'<section class="faq">(.*?)</section>', page, re.S).group(1)
        n = len(mod.FAQ) if hasattr(mod, "FAQ") else len(mod.faq())  # the red-team page reads its answers' numbers from the runs
        assert "<details" not in faq and faq.count('<div class="qa"><h3>') == n, path


def test_each_title_says_what_people_search_for():  # the owner's titles, 2026-12-18
    assert [m.TITLE for m in (rag_sim, roi_calc, trace_sim, redteam, decide_sim)] == [
        "RAG simulator, step by step", "AI customer service ROI calculator", "LLM trace viewer",
        "Prompt injection and red-team simulator", "Decision model vs. LLM-as-a-judge simulator"]
    for key, mod in free_tools.MODULES.items():
        page = client.get(mod.PATH).text
        assert f"<title>{html.escape(mod.TITLE)}" in page and len(mod.DESCRIPTION) <= 160, key


def test_each_tool_has_a_markdown_copy_for_ai_assistants():
    full, llms = client.get("/llms-full.txt").text, client.get("/llms.txt").text
    assert "every free tool" in llms and "every free tool" in full.split("\n", 1)[0]
    for key, mod in free_tools.MODULES.items():
        r = client.get(f"/tools/{key}.md")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown"), key
        assert r.headers["x-robots-tag"] == "noindex" and f'{mod.PATH}>; rel="canonical"' in r.headers["link"], key
        assert r.text.startswith(f"# {mod.TITLE}\n\n> {mod.DESCRIPTION}\n"), key
        faq = mod.FAQ if hasattr(mod, "FAQ") else mod.faq()
        assert "## Questions" in r.text and all(f"### {q}" in r.text for q, _ in faq), key
        assert f"\n# {mod.TITLE}\n" in full, key
        page = client.get(mod.PATH).text
        assert f'<link rel="alternate" type="text/markdown" href="{mod.PATH}.md">' in page, key
    assert client.get("/tools/nope.md").status_code == 404


def test_each_tool_says_when_it_last_changed():
    sitemap = client.get("/sitemap.xml").text
    for key, mod in free_tools.MODULES.items():
        day = free_tools.updated(key)
        assert day is not None, key
        assert f"{mod.PATH}</loc><lastmod>{day.isoformat()}</lastmod>" in sitemap, key
        page = client.get(mod.PATH).text
        ld = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
        app = next(d for d in ld if d["@type"] == "WebApplication")
        assert app["dateModified"] == day.isoformat(), key


def test_red_team_and_decide_show_their_words_without_a_script():
    """A crawler that runs no script still reads the attacks, the score and the verdict (UAT row 730)."""
    for mod in (redteam, decide_sim):
        page = client.get(mod.PATH).text
        assert seo.SSR in page, mod.PATH
        for box in mod.ssr():
            assert re.search(rf'id="{box}"[^>]*>\s*<(span|div) class="ssr">', page), (mod.PATH, box)
    rt = html.unescape(client.get(redteam.PATH).text).split('id="quiz"')[0]  # the quiz says "Held in" too
    assert all(x["a"]["name"] in rt for x in redteam.report()["rows"])
    assert rt.count("Held in ") == len(redteam.report()["rows"]) and "Ship it" in rt
    dm = html.unescape(client.get(decide_sim.PATH).text)
    assert "Use a decision model when" in dm and "Keep the LLM judge when" in dm and "Or use both." in dm


def test_each_tools_posts_link_it_back():  # BLOG_SOP D5: a post on a tool's subject links the tool in its body
    pairs = {rag_sim: ["rag-for-a-support-agent"], roi_calc: ["how-to-measure-an-ai-support-agent-roi", "ai-support-agent-cost-per-resolution"],
             trace_sim: ["how-to-trace-an-ai-agent", "how-to-monitor-an-ai-agent-in-production"],
             redteam: ["red-team-ai-agent", "owasp-top-10-llm-support-agent", "ai-agent-guardrails-in-code"],
             decide_sim: ["decision-model-vs-llm-judge", "llm-as-a-judge-how-to-trust-it"]}
    for mod, slugs in pairs.items():
        for slug in slugs:
            assert slug in mod.POSTS, (mod.PATH, slug)
            body = (ROOT / "blog" / f"{slug}.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
            links = re.findall(rf"\[([^\]]+)\]\({re.escape(mod.PATH)}\)", body)
            assert len(links) == 1 and links[0].lower() != "here", (slug, links)


def test_each_tools_learn_why_names_the_lesson_first_then_its_unit():
    # "Why models hallucinate (Unit 3, lesson 1): ...", the title as the link: "Unit 3, lesson 1: Why ...: ..." gave every
    # line two colons (the RAG simulator's review, 2026-12-18; UAT row 736).
    for m in (chef, decide_sim, detective, rag_sim, redteam, roi_calc, trace_sim):
        learn = re.search(r'<h2>Learn why</h2>(.*?)<h2', client.get(m.PATH).text, re.S).group(1)
        for href, name, what in m.COURSE:
            where, title = name.split(": ", 1)
            assert re.fullmatch(r"Unit \d+(, lesson \d+)?", where), (m.PATH, name)
            assert f'<a href="{html.escape(href)}">{html.escape(title)}</a> ({where}): {html.escape(what)}</li>' in learn, (m.PATH, name)
        assert not re.search(r">Unit \d+[^<]*</a>", learn), m.PATH


def test_every_tool_is_the_end_row_of_a_unit_that_teaches_it():  # COURSE_SOP F32; UAT row 875
    """The Trace simulator listed six lessons, and no unit led to it (2026-12-22)."""
    rows = {}
    for f in sorted((ROOT / "web" / "learn").glob("*.html")):
        m = re.search(r'^    tool: \{ href: "([^"]+)", label: "[^"]+" \},$', f.read_text(encoding="utf-8"), re.M)
        if m:
            rows.setdefault(m.group(1), []).append(f.stem)
    assert set(rows) == {path for path, *_ in free_tools.TOOLS}
    for key, mod in free_tools.MODULES.items():
        taught = {href.removeprefix("/learn/").split("#")[0] for href, *_ in mod.COURSE}
        assert set(rows[mod.PATH]) <= taught, key  # and that tool's page links the unit back
    assert rows[trace_sim.PATH] == ["observe", "watch"]


def test_seven_lessons_end_on_the_tool_that_plays_them():  # COURSE_SOP D1; UAT row 876
    """Keep playing (web/learn/lesson.js playHtml): one lesson per tool, one its page links back, under its real name."""
    engine = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    names = dict(re.findall(r'(\w+): "([^"]+)"', re.search(r"const PLAY = \{(.*?)\};", engine, re.S).group(1)))
    assert names == {path.rsplit("/", 1)[1]: name for path, name, *_ in free_tools.TOOLS}
    cards = {}
    for f in sorted((ROOT / "web" / "learn").glob("*.html")):
        lesson = None
        for line in f.read_text(encoding="utf-8").splitlines():
            if m := re.match(r'      \{ id: "([^"]+)", short:', line):
                lesson = m.group(1)
            elif m := re.match(r'        play: \{ tool: "(\w+)", do: "([^"]+)" \},$', line):
                cards.setdefault(m.group(1), []).append(f"/learn/{f.stem}#{lesson}")
                assert len(m.group(2)) <= 60 and m.group(2).endswith("."), line  # one line on a laptop, two on a phone
            else:
                assert not line.lstrip().startswith("play: {"), (f.name, line)
    assert set(cards) == set(names) and all(len(v) == 1 for v in cards.values()), cards
    for key, (href,) in cards.items():
        assert href in [h for h, *_ in free_tools.MODULES[key].COURSE], (key, href)
    # it waits for the check: drawn where an answered check is marked, never with the lesson
    assert engine.count("playHtml(play)") == 1 and "playHtml(play)" in engine.split("function markCheck() {", 1)[1].split("\n    }\n", 1)[0]
