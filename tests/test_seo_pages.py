"""What search engines and AI answer engines read on the site's own pages: head tags, JSON-LD, the server-written
copy of each unit's outline and the glossary, and the About page (BLOG_SOP E10, HOME_SOP)."""
import html
import json
import os
import re

import pytest
from fastapi.testclient import TestClient

import seo
import server

client = TestClient(server.app)
PAGES = ["/", "/shop", "/agent", "/units", "/learn/memory", "/glossary", "/about"]


def ld(page: str) -> list[dict]:
    """Every JSON-LD node on a page, @graph flattened."""
    out = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        d = json.loads(raw)
        out += d.get("@graph", [d])
    return out


def of(page: str, kind: str) -> dict:
    return next(n for n in ld(page) if n.get("@type") == kind)


@pytest.mark.parametrize("path", PAGES + ["/blog", f"/blog/{seo.posts()[0]['slug']}"])
def test_every_public_page_has_its_head_tags(path):
    page = client.get(path).text
    icon = server.SHOP_ICON if path == "/shop" else seo.FAVICON  # the store wears its own logo, the course Kai
    assert 'href="data:,"' not in page and page.count('rel="icon"') == icon.count('rel="icon"') and icon in page, path
    for tag in ('name="description"', 'rel="canonical"', 'property="og:title"', 'property="og:image"', 'name="twitter:card"'):
        assert tag in page, (path, tag)
    assert page.count("<title>") == 1


def test_the_home_page_says_who_and_what():
    page = client.get("/").text
    assert f'content="{seo.HOME_LINE}"' in page
    org, site = of(page, "Organization"), of(page, "WebSite")
    assert org["name"] == seo.SITE_NAME and org["founder"]["name"] == seo.OWNER
    assert site["publisher"] == {"@id": org["@id"]}


def test_a_unit_page_carries_its_outline_without_scripts():
    page = client.get("/learn/memory").text
    outline = page.split('<div id="lesson">', 1)[1].split("</div></div>", 1)[0]
    assert 'class="ssr"' in outline and "<h1>Unit 2 · Memory</h1>" in outline
    for lid, title, idea in seo.lessons("memory"):
        assert f'href="/learn/memory#{lid}"' in outline, lid
    assert "Loading…" not in outline
    assert ".js .ssr{display:none}" in page, "lesson.js draws the unit, so the copy hides once scripts run"
    res = of(page, "LearningResource")
    assert res["isPartOf"]["@type"] == "Course" and res["author"]["name"] == seo.OWNER
    assert len(res["hasPart"]) == len(seo.lessons("memory"))


@pytest.mark.parametrize("unit", [u for u, _ in server.learn.UNITS])
def test_every_unit_page_has_one_outline(unit):
    page = client.get(f"/learn/{unit}").text
    assert page.count('<div class="ssr">') == 1 and '<div id="lesson">Loading…' not in page, unit


@pytest.mark.parametrize("unit", [u for u, _ in server.learn.UNITS])
def test_a_unit_page_has_every_lesson_in_words_for_crawlers(unit):
    """Search and AI crawlers that run no scripts read each lesson in the page itself, not only its title: before,
    a unit was about 280 words of HTML. The words are the .md copy's, so the quick check's answer stays off."""
    page = client.get(f"/learn/{unit}").text
    outline = page.split('<div class="ssr">', 1)[1].split("</div>", 1)[0]  # the outline has no div of its own
    md = client.get(f"/learn/{unit}.md").text
    assert outline.count("<strong>Read.</strong>") == md.count("**Read.**") > 0, unit
    assert outline.count("<strong>Quick check.</strong>") == md.count("**Quick check.**"), unit
    for lid, _, _ in seo.lessons(unit):
        assert f'id="ssr-{lid}"' in outline and f'id="{lid}"' not in outline, lid  # lesson.js owns the bare ids
    block = (server.ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    assert not any(w in outline for w in re.findall(r'why:\s*"([^"]{30,})"', block)), unit
    assert len(re.sub(r"<[^>]+>", " ", outline).split()) > 450, unit


def test_the_glossary_is_in_the_page():
    page = client.get("/glossary").text
    ids = re.findall(r'<dt id="([\w-]+)">', page)
    assert len(ids) > 100 and len(ids) == len(set(ids))
    terms = of(page, "DefinedTermSet")["hasDefinedTerm"]
    assert len(terms) == len(ids)
    assert all(t["url"].endswith(f"/glossary#{i}") for t, i in zip(terms, ids))


def test_no_footer_says_the_store_is_made_up():
    """The owner, 2026-12-14: the foot ends on what the course is; the store's Demo store pill and Penny say it's made up."""
    for path, foot in (("/about", "footer"), ("/blog", "footer"), ("/blog/how-to-write-evals-for-an-ai-agent", "footer"), ("/", "footer")):
        page = client.get(path).text
        end = page.split(f"<{foot}", 1)[1].split(f"</{foot}>", 1)[0]
        assert "made up" not in end and "Copper Pot" not in end, path
        assert "is a free, hands-on course" in end and "prove it works.</p>" in end, path


def test_the_about_page():
    page = client.get("/about").text
    assert "<h1>Hey, I'm Ran 👋</h1>" in page
    assert '/static/art/ran.jpg' in page and "border-radius: 50%" in page
    assert f'href="{seo.LINKEDIN}"' in page and "not a Salesforce product" in page
    assert not re.search(r"[\w.]+@[\w.]+\.\w+", page.split("</head>", 1)[1]), "no email on the page"
    person = of(page, "ProfilePage")["mainEntity"]
    assert person["@type"] == "Person" and person["sameAs"] == [seo.LINKEDIN, seo.X_URL, seo.GITHUB_ME, seo.SF_AUTHOR]


def test_about_tells_why_and_lists_the_work():
    page = client.get("/about").text
    body = page.split('<div class="ab-body">', 1)[1].split('<div class="ab-go">', 1)[0]
    prose = re.findall(r"<p>(.*?)</p>", body, re.S)
    assert len(prose) >= 6, "About is told in prose, a paragraph at a time"
    assert "how do we know it works?" in body
    assert "Say hello" not in body and body.count(f'href="{seo.LINKEDIN}"') == 0, "Say hello is cut: the pill at the top does its job"
    for kind, title, where, url in seo.ABOUT_WORK:
        assert url.startswith("https://") and f'href="{url}"' in body and html.escape(title) in body, title
    assert " · with " not in body, "no co-authors"
    assert "Measure and Optimize Quality of Agents" not in page, "BLOG_SOP E10: Ran says it isn't his talk"
    assert f'href="{seo.SF_AUTHOR}"' not in body, "the Salesforce blog link is gone from the page (sameAs keeps it)"


def test_about_makes_evals_stand_out():
    """The owner's picks, 2026-12-14 (B, C, D of the mock): paragraph 1's question gets a bold answer, the line about the job
    is bold where it stands (no pull quote), and two links into evals follow the paragraph that says you write one."""
    page = client.get("/about").text
    body = page.split('<div class="ab-body">', 1)[1].split('<div class="ab-go">', 1)[0]
    flat = re.sub(r"\s+", " ", body)
    assert "how do we know it works? <b>My answer is always the same: evals.</b></p>" in flat
    assert "<b>Reading the trace, writing the case and proving the fix will still be the job.</b></p>" in flat
    assert "<blockquote" not in body and "ab-case" not in body, "no pull quote and no example box (the owner said no to A)"
    more = re.search(r'<p class="ab-more">(.*?)</p>', body, re.S)
    assert more, "the links row is on the page"
    links = re.findall(r'<a href="([^"]+)">([^<]+)</a>', more.group(1))
    assert links == [("/learn/tests", "Unit 10 · Evals →"), ("/blog/how-to-write-evals-for-an-ai-agent", "How do you write evals for an AI agent? →")]
    assert body.index("so nothing is hidden.</p>") < body.index('class="ab-more"') < body.index("I made it for")
    for url, _ in links:
        assert client.get(url).status_code == 200, url
    assert ".ab-more a {" in page and "min-height: 44px" in page.split(".ab-more a {", 1)[1].split("}", 1)[0], "a phone can press them"


def test_about_says_what_ran_works_on():
    page = client.get("/about").text
    assert "Testing Center" not in seo.ABOUT_LINE and of(page, "ProfilePage")["mainEntity"]["jobTitle"] == "Product builder and leader"
    assert "Director" not in page and "a product builder and leader at Salesforce" in seo.ABOUT_LINE  # Ran's words, not the full title
    body = page.split('<div class="ab-body">', 1)[1].split("<h2>", 1)[0]
    assert "Testing Center" not in body and "evals" in body and "real customers" in body


def test_about_me_opens_short_and_asks_for_feedback_on_linkedin():
    page = client.get("/about").text
    head = page.split('<div class="ab-head">', 1)[1].split('<div class="ab-body">', 1)[0]
    assert "<p>I make AI agents work after the demo. This course shows you how.</p>" in head
    say = re.search(r'<p class="ab-say"><span>(.*?)</span><span class="ab-find">(.*?)</span></p>', head, re.S)
    assert say and say.group(1) == "I'd love to hear what you think of the course.", "the reason comes first, then the pills"
    pills = re.findall(r'<a class="ab-in [^"]+" href="([^"]+)" rel="me noopener"><svg[^>]*aria-hidden="true">.*?</svg>([^<]+)</a>', say.group(2))
    assert pills == [(seo.LINKEDIN, "LinkedIn"), (seo.X_URL, "X"), (seo.INSTAGRAM, "Instagram"), (seo.GITHUB_ME, "GitHub")], \
        "four named pills, each with its logo (the owner, 2026-12-20)"
    assert seo.X_URL == "https://x.com/ran_fu_maker" and seo.INSTAGRAM == "https://www.instagram.com/agent.classroom/" \
        and seo.GITHUB_ME == "https://github.com/leofuxiaohui"
    css = re.search(r"\.ab-head \.ab-say \{([^}]*)\}", seo.ABOUT_CSS).group(1)
    assert "border: 2px solid var(--ink)" in css and "background: #fff" in css and ".ab-head .ab-say::before" in seo.ABOUT_CSS, "a speech bubble from Ran"
    assert head.count(f'href="{seo.LINKEDIN}"') == 1 and page.count(f'href="{seo.LINKEDIN}"') == 1, "one way to LinkedIn on the page"
    assert "<p>By day I'm a product builder and leader at Salesforce." in page
    assert '<a href="/">Home</a> › About me</nav>' in page and of(page, "BreadcrumbList")["itemListElement"][-1]["name"] == "About me"


def test_posts_are_by_a_person():
    p = seo.posts()[0]
    page = client.get(f"/blog/{p['slug']}").text
    assert f'By <a href="/about" rel="author">{seo.OWNER}</a>' in page
    author = of(page, "BlogPosting")["author"]
    assert author["@type"] == "Person" and seo.LINKEDIN in author["sameAs"]


def test_about_is_listed_for_crawlers():
    assert "/about</loc>" in client.get("/sitemap.xml").text
    llms = client.get("/llms.txt").text
    assert "/about.md)" in llms  # its Markdown copy, as llms.txt gives every page
    assert f"]({seo.REPO})" in llms  # the code, on the public repo
    assert f"{len(seo.core_units())} core units" in llms


def test_no_keyword_is_shared_by_two_posts():  # F2: each question has one post that owns it
    """Every shared keyword at once: stopping at the first hid a second one (the blog review's planted test, 2026-12-12)."""
    seen, shared = {}, []
    for p in seo.posts():
        for k in p.get("keywords", []):
            if k.lower() in seen:
                shared.append(f"{k!r} in {seen[k.lower()]} and {p['slug']}")
            seen.setdefault(k.lower(), p["slug"])
    assert not shared, "a keyword belongs to one post (F2): " + "; ".join(shared)


def test_the_home_learn_and_unit_titles_say_what_people_search():
    """Google showed "Learn - Agent Classroom", "Skills - Agent Classroom" (2026-12-26): each title now names its topic, fits a
    result, and is not its blog post's title. The unit's name on the page stays, and Ask Kai reads that, not the tab."""
    from workshop import learn
    assert f"<title>{seo.HOME_TITLE}</title>" in client.get("/").text and len(seo.HOME_TITLE) <= 65
    assert f"<title>{seo.units_title(len(server._units()))} · {seo.SITE_NAME}</title>" in client.get("/units").text
    names = dict(learn.UNITS)
    assert set(seo.UNIT_TITLES) == set(names) | {"agent"}, "every unit has a search title"
    assert len(set(seo.UNIT_TITLES.values())) == len(seo.UNIT_TITLES)
    posts = {(p.get("seo_title") or p["title"]).lower() for p in seo.posts()}
    for unit, title in seo.UNIT_TITLES.items():
        full = f"{title} · {seo.SITE_NAME}"
        assert len(full) <= 60 and title.lower() not in posts, (unit, full)
        page = client.get("/agent" if unit == "agent" else f"/learn/{unit}").text
        assert f"<title>{full}</title>" in page and f'property="og:title" content="{full}"' in page, unit
        if unit != "agent":
            assert f"window.UNIT_NAME = {json.dumps(names[unit])};" in page, unit
    ask = (server.ROOT / "web" / "learn" / "ask.js").read_text(encoding="utf-8")
    assert "window.UNIT_NAME" in ask and "document.title" not in ask


def test_the_course_map_description_fits():
    """Bing Webmaster Tools flags a description over 160 characters: /units had 190 (2026-12-30)."""
    page = client.get("/units").text
    said = page.split('<meta name="description" content="', 1)[1].split('"', 1)[0]
    assert said.startswith(f"All {len(server._units())} units in order: ") and 25 <= len(said) <= 160, (len(said), said)


def test_the_tools_and_art_titles_fit():
    """Bing Webmaster Tools flags a long title: /tools had 78 characters and /art 94, the site's name included (2027-01-01)."""
    for path in ("/tools", "/art"):
        title = client.get(path).text.split("<title>", 1)[1].split("</title>", 1)[0]
        assert title.endswith(f" | {seo.SITE_NAME}") and len(title) <= 65, (len(title), title)


def test_search_titles_fit():  # B1: a result shows about 65 characters of a title
    for p in seo.posts():
        title = p.get("seo_title") or p["title"]
        assert len(title) <= 65, (p["slug"], title)
        assert f"<title>{title} | {seo.SITE_NAME}</title>".replace("'", "&#x27;") in client.get(f"/blog/{p['slug']}").text


def test_the_tab_wears_kai_the_coach():  # UAT row 531
    """Every page's tab shows Kai, the student's coach, in the default Look's drawing (Cream paper); the store keeps its
    logo. The picture has to exist and stay a round face that reads at 16 px: a viewBox, a filled circle behind it."""
    assert '<link rel="icon" type="image/svg+xml" href="/static/art/kai-paper.svg">' in seo.FAVICON
    art = (server.ROOT / "web" / "art" / "kai-paper.svg").read_text(encoding="utf-8")
    assert 'viewBox="0 0 120 120"' in art and "<circle" in art
    for path in ("/", "/units", "/learn/memory", "/agent", "/blog", "/about", "/certificate"):
        assert "/static/art/kai-paper.svg" in client.get(path).text and "art/penny.svg\">" not in client.get(path).text.split("</head>")[0], path
    assert "/static/art/shop/logo.svg" in client.get("/shop").text.split("</head>")[0]


def test_the_home_description_puts_the_skills_first():  # HOME_SOP log, 2026-12-20: the owner's line, short enough for a result
    assert seo.HOME_LINE.startswith("Learn evals, tracing, guardrails and error analysis") and len(seo.HOME_LINE) <= 120, seo.HOME_LINE
    page = client.get("/").text
    assert f'<meta name="description" content="{seo.HOME_LINE}">' in page or f'content="{seo.HOME_LINE}"' in page
    assert of(page, "Organization")["description"] == of(page, "WebSite")["description"] == seo.HOME_LINE


def test_kai_is_the_icon_crawlers_find_and_the_logo_in_search_data():  # UAT row 776
    """Bing and many crawlers read no SVG and ask for /favicon.ico; a phone's home screen wants a 180 px PNG; Google
    wants the Organization logo 112 px or more. All three are Kai, drawn from kai-paper.svg by scripts/make_icons.py."""
    import struct
    assert '<link rel="icon" href="/favicon.ico" sizes="32x32">' in seo.FAVICON
    assert '<link rel="apple-touch-icon" href="/static/art/kai-180.png">' in seo.FAVICON
    r = client.get("/favicon.ico")
    assert r.status_code == 200 and r.headers["content-type"] == "image/x-icon" and "max-age=86400" in r.headers["cache-control"]
    reserved, kind, n = struct.unpack("<HHH", r.content[:6])
    assert (reserved, kind, n) == (0, 1, 3)
    sizes = []
    for i in range(n):
        w, h, _, _, _, _, size, offset = struct.unpack("<BBBBHHII", r.content[6 + 16 * i:22 + 16 * i])
        assert r.content[offset:offset + 8] == b"\x89PNG\r\n\x1a\n" and offset + size <= len(r.content)
        sizes.append((w, h))
    assert sizes == [(16, 16), (32, 32), (48, 48)]

    def png_size(path: str) -> tuple[int, int]:
        body = client.get(path).content
        assert body[:8] == b"\x89PNG\r\n\x1a\n", path
        return struct.unpack(">II", body[16:24])
    assert png_size("/static/art/kai-180.png") == (180, 180)
    org = of(client.get("/").text, "Organization")
    assert org["logo"]["url"].endswith("/static/art/kai-512.png") and png_size("/static/art/kai-512.png") == (512, 512)
    assert org["sameAs"] == [seo.REPO]
    post = client.get(f"/blog/{seo.posts()[0]['slug']}").text
    assert "/static/art/kai-512.png" in post and "art/penny.svg\"}" not in post


# The units run in the browser, so without JavaScript a unit page is mostly its sidebar. Each one has a Markdown
# copy, the lessons in words, for an agent that reads the page without running it (seo.unit_markdown).
from workshop import coach, learn  # noqa: E402


@pytest.mark.parametrize("unit", [k for k, _ in learn.UNITS])
def test_every_unit_has_a_markdown_copy_with_every_lesson(unit):
    r = client.get(f"/learn/{unit}.md")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown")
    assert r.headers["x-robots-tag"] == "noindex" and f"<http://testserver/learn/{unit}>; rel=\"canonical\"" in r.headers["link"]
    md = r.text
    blocks = coach._lesson_blocks((server.ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8"))
    ids = [lid for lid, _ in blocks]
    checks = sum(bool(re.search(r"\bcheck:\s*\{", b)) for _, b in blocks)  # a unit's last lesson may leave it to the quiz
    assert md.startswith("# Unit ") and len(re.findall(r"^## Lesson \d+ of \d+: ", md, re.M)) == len(ids)
    for lid in ids:
        assert f"http://testserver/learn/{unit}#{lid}" in md, lid
    assert "${" not in md and "\x00" not in md and "<li" not in md and "<b>" not in md  # words, not the source
    assert md.count("**Read.**") == len(ids) and md.count("**Quick check.**") == checks
    assert "Unit None" not in md and "undefined" not in md


def test_a_unit_answers_markdown_by_accept_and_its_page_links_the_copy():
    r = client.get("/learn/tools", headers={"Accept": "text/markdown"})
    assert r.headers["content-type"].startswith("text/markdown") and r.text == client.get("/learn/tools.md").text
    page = client.get("/learn/tools")
    assert page.headers["content-type"].startswith("text/html") and "Accept" in page.headers["vary"]
    assert '<link rel="alternate" type="text/markdown" href="/learn/tools.md">' in page.text
    assert 'type="text/markdown"' not in client.get("/agent").text  # the Agent page is the app, with no copy
    assert client.get("/learn/no-such-unit.md").status_code == 404


def test_the_copy_keeps_code_and_card_labels_readable():
    assert "`run_turn()`" in client.get("/learn/fix.md").text  # a function keeps its brackets
    assert "- Final-sale push: Sam pushes" in client.get("/learn/launch.md").text  # a card's label, then its line
    beyond = client.get("/learn/beyond.md").text
    assert "**Kai**\n\n- Serves: you\n- Tools: 1, `search_course`" in beyond  # a side-by-side card, one fact a line


def test_the_quick_check_keeps_its_answer_off_the_copy():
    """The copy gives each check's question so an agent can quiz a student, not the answer it would give away."""
    md = client.get("/learn/tools.md").text
    block = (server.ROOT / "web" / "learn" / "tools.html").read_text(encoding="utf-8")
    whys = re.findall(r'why:\s*"([^"]{30,})"', block)
    assert whys and not any(w[:40] in md for w in whys)


def test_llms_txt_lists_each_units_markdown_copy():
    llms = client.get("/llms.txt").text
    for unit, _ in learn.UNITS:
        assert f"(http://testserver/learn/{unit}.md)" in llms, unit
        assert client.get(f"/learn/{unit}.md").status_code == 200
    assert "(http://testserver/agent)" in llms  # the Agent page is linked as it is


# ---- dates the hosted site can trust, and every page in words for agents (UAT.md row in this commit) ----------------

def _no_git_here(monkeypatch, tmp_path, baked: dict | None):
    """seo as on the hosted site: no git where it runs, and deploy.py's file of dates (or none)."""
    monkeypatch.setattr(seo, "ROOT", tmp_path)
    monkeypatch.setattr(seo, "FILE_DATES", tmp_path / "file_dates.json")
    if baked is not None:
        (tmp_path / "file_dates.json").write_text(json.dumps(baked), encoding="utf-8")
    seo.baked_dates.cache_clear()
    seo.changed_on.cache_clear()


def test_the_hosted_site_dates_a_file_by_its_last_commit_never_by_its_file_date(monkeypatch, tmp_path):
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "a.html").write_text("x", encoding="utf-8")  # today's file date, as Vercel's 2018 would be wrong
    try:
        _no_git_here(monkeypatch, tmp_path, {"web/a.html": "2026-12-01", "web/b.html": "2026-12-09"})
        assert seo.changed_on("web/a.html", "web/b.html").isoformat() == "2026-12-09"
        assert seo.changed_on("web/a.html").isoformat() == "2026-12-01"
        assert seo.changed_on("web/new.html") is None  # unknown: no date, not a wrong one
        _no_git_here(monkeypatch, tmp_path, None)  # a download with no git and no file of dates: the file's own date
        assert seo.changed_on("web/a.html") is not None
    finally:
        seo.baked_dates.cache_clear()
        seo.changed_on.cache_clear()


def test_file_dates_takes_each_files_last_commit(tmp_path):
    import subprocess
    def git(*args, day="2026-12-01T12:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": day, "GIT_COMMITTER_DATE": day}
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=tmp_path, check=True,
                       capture_output=True, env=env)
    git("init", "-q")
    (tmp_path / "web" / "learn").mkdir(parents=True)
    (tmp_path / "web" / "learn" / "memory.html").write_text("1", encoding="utf-8")
    (tmp_path / "GLOSSARY.md").write_text("1", encoding="utf-8")
    (tmp_path / "other.txt").write_text("1", encoding="utf-8")
    git("add", "-A"); git("commit", "-qm", "one")
    (tmp_path / "web" / "learn" / "memory.html").write_text("2", encoding="utf-8")
    git("add", "-A"); git("commit", "-qm", "two", day="2026-12-15T12:00:00")
    days = seo.file_dates(tmp_path)
    assert days == {"web/learn/memory.html": "2026-12-15", "GLOSSARY.md": "2026-12-01"}  # other.txt isn't asked about


def test_the_sitemap_dates_each_unit_and_the_glossary():
    sitemap = client.get("/sitemap.xml").text
    for path in ("/learn/memory", "/learn/plan", "/learn/beyond", "/glossary"):
        assert re.search(rf"{path}</loc><lastmod>\d{{4}}-\d\d-\d\d</lastmod>", sitemap), path
    assert "<lastmod>2018-" not in sitemap


@pytest.mark.parametrize("path, first", [("/units", "# "), ("/glossary", "# Glossary"), ("/about", "# About")])
def test_the_roadmap_glossary_and_about_in_markdown(path, first):
    for r in (client.get(f"{path}.md"), client.get(path, headers={"Accept": "text/markdown"})):
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown"), path
        assert r.text.startswith(first) and "<" not in r.text.replace("<http", ""), path
        assert r.headers["x-robots-tag"] == "noindex" and f'{path}>; rel="canonical"' in r.headers["link"], path
    page = client.get(path)
    assert page.headers["content-type"].startswith("text/html") and "Accept" in page.headers.get("vary", ""), path
    assert f'<link rel="alternate" type="text/markdown" href="{path}.md">' in page.text, path


def test_the_roadmaps_markdown_lists_every_unit_with_its_words():
    md = client.get("/units.md").text
    units = server._units()
    for n, (_, href, name) in enumerate(units):
        assert f"[Unit {n} · {name}](" in md, name
    assert "/learn/memory.md)" in md and "/agent)" in md and "/mcp" in md
    assert "## Build" in md and "## Grow" in md


def test_the_glossarys_markdown_has_every_term_and_its_unit():
    words = server._glossary()
    md = client.get("/glossary.md").text
    assert all(f"**{w['word']}**" in md for w in words)
    assert "Taught in [Unit " in md and "&amp;" not in md


def test_about_in_markdown_has_the_story_and_whole_links():
    md = client.get("/about.md").text
    assert "evals" in md and "## Writing and talks" in md
    assert "](http://testserver/learn/plan)" in md  # a site link made whole, so an agent can follow it


def test_a_free_tool_answers_markdown_at_its_own_address():
    from workshop import free_tools
    for key, mod in free_tools.MODULES.items():
        r = client.get(mod.PATH, headers={"Accept": "text/markdown"})
        assert r.headers["content-type"].startswith("text/markdown") and f"# {mod.TITLE}" in r.text, key
        assert "Accept" in client.get(mod.PATH).headers.get("vary", ""), key


def test_llms_txt_shows_agents_the_mcp_server_and_the_markdown_copies():
    txt = client.get("/llms.txt").text
    agents = txt.split("## For agents", 1)[1].split("\n## ", 1)[0]
    assert "/mcp)" in agents and "claude mcp add" in agents and "/llms-full.txt" in agents and "text/markdown" in agents
    # awesome-remote-mcp-servers keeps the listing only while a page of the site links the Glama connector
    assert "(https://glama.ai/mcp/connectors/io.github.leofuxiaohui/agent-classroom)" in agents
    assert "/units.md)" in txt and "/glossary.md)" in txt and "/about.md)" in txt and "/tools/rag.md)" in txt
