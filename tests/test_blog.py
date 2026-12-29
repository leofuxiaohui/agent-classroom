"""The blog's machine checks (BLOG_SOP.md). Each test names the rule it guards.

The posts are Markdown files in blog/ with YAML front matter (blog/README.md); seo.py serves them.
Run: uv run pytest -q tests/test_blog.py
"""
import difflib
import html
import inspect
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

import seo
import server
from workshop import learn
from scripts import lint_docs

ROOT = Path(__file__).resolve().parent.parent
STORIES = [p for p in seo.posts() if p.get("story")]  # how an Art piece was made, in the owner's words (P15)
POSTS = [p for p in seo.posts() if not p.get("story")]  # the posts about agents, which the rest of this file checks
UNIT_POSTS = [p for p in POSTS if p.get("unit")]
TRACK_POSTS = [p for p in POSTS if p.get("track")]
SOURCED = [p for p in POSTS if not p.get("track")]  # the guide and the unit posts build on `sources:`
IDS = [p["slug"] for p in POSTS]
TRACK_IDS = [p["slug"] for p in TRACK_POSTS]
client = TestClient(server.app)

H2 = re.compile(r"^## (.+)$", re.M)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def words(text: str) -> int:
    return len(re.findall(r"[\w'’-]+", text))


def lesson_ids(key: str) -> set[str]:
    """The lesson ids a unit page answers to (#id, #intro, #1..#n, and old ids in `moved`)."""
    if key == "agent":
        page = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
        return set(re.findall(r'\bid="([\w-]+)"', page))
    page = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
    ids = set(re.findall(r"""\bid: ?["']([\w-]+)["']""", page))
    moved = re.search(r"moved: ?\{([^}]*)\}", page)
    if moved:
        ids |= set(re.findall(r"([\w-]+) ?:", moved.group(1)))
    return ids | {"intro"} | {str(n) for n in range(1, 13)}


def test_there_are_posts():
    assert POSTS, "no posts in blog/"


def test_one_pillar_and_one_post_per_core_unit():
    assert len([p for p in POSTS if p.get("pillar")]) == 1, "exactly one post has pillar: true"
    keys = [p["unit"] for p in UNIT_POSTS]
    assert sorted(keys) == sorted(seo.core_units()), "one post for each of Units 0 to 15 (BLOG_SOP.md 1)"
    for p in POSTS:
        kinds = [k for k in ("pillar", "unit", "track") if p.get(k)]
        assert len(kinds) == 1, f"{p['slug']}: a post is the guide, a unit post or a track post, exactly one: {kinds} (T1)"


def test_questions_are_unique():  # V1
    qs = [p["question"].strip().lower() for p in POSTS]
    assert len(qs) == len(set(qs)), "two posts answer the same question (BLOG_SOP.md V1)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_front_matter(p):  # V2, B1, B2, B6
    talk = p.get("deck")  # the owner's own talk is its source, so no refs (P14)
    for field in seo.REQUIRED + ("keywords", "faq") + (() if talk else ("refs",) if p.get("track") else ("sources",)):
        assert p.get(field), f"{p['slug']}: missing {field}"
    assert len(p["title"]) <= 65, f"{p['slug']}: title is {len(p['title'])} characters, 65 at most (B1)"
    assert 120 <= len(p["description"]) <= 160, f"{p['slug']}: description is {len(p['description'])} characters (B2)"
    assert 40 <= words(p["tldr"]) <= 70, f"{p['slug']}: tldr is {words(p['tldr'])} words, 40 to 70 (V2)"
    assert 3 <= len(p["faq"]) <= 5, f"{p['slug']}: 3 to 5 FAQ pairs (B6)"
    assert all(f.get("q") and f.get("a") for f in p["faq"]), f"{p['slug']}: each FAQ needs q and a"
    if p.get("unit"):
        assert p["unit"] in seo.core_units(), f"{p['slug']}: unknown unit {p['unit']}"
        assert p.get("try"), f"{p['slug']}: a unit post needs a try: line"


@pytest.mark.parametrize("p", SOURCED, ids=[p["slug"] for p in SOURCED])
def test_sources_are_researched(p):  # step 2.4, C5
    assert 2 <= len(p["sources"]) <= 6, f"{p['slug']}: 2 to 6 sources, the pieces the post builds on (BLOG_SOP.md 2.4)"
    for c in p["sources"]:
        assert c.get("title") and c.get("note"), f"{p['slug']}: each source needs a title and a note on what we add"
        assert c.get("url", "").startswith("https://"), f"{p['slug']}: source url must be https: {c.get('url')}"
        assert not c["note"].lower().startswith("proves"), f"{p['slug']}: the note shows on the page as Further reading; open it the way a reader would want, not 'Proves that' (C7)"


def publisher(url: str) -> str:  # C5: one company's docs, blog and SDK site are one publisher
    host = url.split("://", 1)[1].split("/", 1)[0].lower().removeprefix("www.")
    if not host.endswith(".github.io"):  # each github.io site is its own owner's
        host = ".".join(host.split(".")[-2:])
    return {"claude.com": "anthropic.com", "openai.github.io": "openai.com"}.get(host, host)


def test_publisher_folds_one_company_into_one():
    assert publisher("https://platform.claude.com/docs/x") == publisher("https://www.anthropic.com/engineering/y") == "anthropic.com"
    assert publisher("https://openai.github.io/openai-agents-python/") == publisher("https://developers.openai.com/api") == "openai.com"
    assert publisher("https://someone.github.io/a") != publisher("https://other.github.io/b")


@pytest.mark.parametrize("p", SOURCED, ids=[p["slug"] for p in SOURCED])
def test_the_body_links_out_one_to_four_times(p):  # C5, the blog review, 2026-12-12; the owner set 4, 2026-12-13
    # Three unit posts had four inline links, three of them to one publisher. Blind readers kept a fourth link 6 times
    # of 6 (they want the source on the line that makes the claim), so the owner raised the cap to 4, and a page linked
    # again for a second claim counts toward it (7 of 7 kept). A source the body doesn't link still shows under the post
    # as Further reading; a track post cites numbered references instead (R12).
    urls = re.findall(r"\]\((https?://[^)\s]+)\)", p["body"])
    assert 1 <= len(urls) <= 4, f"{p['slug']}: {len(urls)} inline outbound links, 1 to 4 (C5)"
    by = {}
    for u in urls:
        by[publisher(u)] = by.get(publisher(u), 0) + 1
    many = {k: n for k, n in by.items() if n > 2}
    assert not many, f"{p['slug']}: {many}: at most twice to one publisher, so it doesn't read as one vendor's guide (C5)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_no_faq_question_repeats_a_heading(p):  # B6, the blog review, 2026-12-12
    # Four posts asked an H2 again in the FAQ, word for word or nearly ("between chats" for "across chats"): the
    # FAQ is for the questions the headings don't ask. A question that only means the same is for the eye.
    def norm(s):
        return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()
    for f in p["faq"]:
        for h in H2.findall(p["body"]):
            r = difflib.SequenceMatcher(None, norm(f["q"]), norm(h)).ratio()
            assert r < 0.85, f"{p['slug']}: the FAQ asks {f['q']!r} and an H2 asks {h!r} ({r:.2f}, B6)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_body_shape(p):  # B3, B4
    body = p["body"]
    assert not re.search(r"^# ", body, re.M), f"{p['slug']}: no H1 in the body; the page writes it (B3)"
    n = len(H2.findall(body))
    assert 4 <= n <= (14 if p.get("deck") else 9 if p.get("pillar") else 7), f"{p['slug']}: {n} H2s (B3; a talk has one for each step, P14)"
    w = words(body)
    lo, hi = (900, 2600) if p.get("pillar") or p.get("deck") else (700, 1600)
    assert lo <= w <= hi, f"{p['slug']}: body is {w} words, {lo} to {hi} (B4)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_voice(p):  # E4, E7
    text = "\n".join([p["body"], p["tldr"], p["description"], *(f["q"] + " " + f["a"] for f in p["faq"])])
    assert "—" not in text, f"{p['slug']}: no em dashes (E4)"
    assert p.get("deck") or not re.search(r"\bStep \d", text), f"{p['slug']}: a lesson is a lesson, not a step (E7)"
    assert not re.search(r"\bDay \d", text), f"{p['slug']}: use unit numbers, not the old Day N (Known traps)"


FIRST_PERSON = re.compile(r"\b(I|I'm|I've|I'd|my|me|mine|myself)\b")


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_the_house_voice_is_we(p):  # E10
    """The byline is Agent Classroom, so prose says "we". A heading, a table row or a FAQ question
    may ask in the reader's voice ("How do I..."), and a quote keeps its own words. A post from the owner's talk
    says "I" where the owner does (P14, the owner, 2026-12-24)."""
    if p.get("deck"):
        return
    prose = [l for l in p["body"].splitlines() if not l.startswith(("#", "|"))]
    prose += [p["tldr"], p["description"], *(f["a"] for f in p["faq"])]
    for text in prose:
        bare = re.sub(r'"[^"]*"|“[^”]*”|`[^`]*`', "", text)
        hit = FIRST_PERSON.search(bare)
        assert not hit, f"{p['slug']}: '{hit.group(0)}' in prose, write 'we' or 'our' (E10): {bare[max(0, hit.start() - 40):hit.end() + 30]}"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_files_named_exist(p):  # C3
    named = set(re.findall(r"`((?:agent|evals|workshop|web|scripts|tests|benchmarks|data|docs)/[\w./-]+?)`", p["body"]))
    named |= {n for n in re.findall(r"`([\w-]+\.(?:md|yaml|py))`", p["body"]) if (ROOT / n).exists() or "/" in n}
    missing = [n for n in named if not (ROOT / n).exists() and n not in lint_docs.RUNTIME]  # RUNTIME: made by the app, gitignored
    assert not missing, f"{p['slug']}: these files don't exist (C3): {missing}"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_links(p):  # D1, D2, D3, D4
    links = LINK.findall(p["body"])
    for text, href in links:
        assert text.strip().lower() not in {"here", "click here", "this post", "this", "link", "read more"}, \
            f"{p['slug']}: link text must say where it goes (D3): [{text}]"
        if href.startswith("http"):
            assert href.startswith("https://"), f"{p['slug']}: use https: {href}"
            continue
        assert href.startswith("/"), f"{p['slug']}: internal links are root-relative (D2): {href}"
        path, _, anchor = href.partition("#")
        assert client.get(path).status_code == 200, f"{p['slug']}: {path} doesn't resolve (D2)"
        m = re.fullmatch(r"/learn/([\w-]+)", path)
        if anchor and (m or path == "/agent"):
            key = m.group(1) if m else "agent"
            assert anchor in lesson_ids(key), f"{p['slug']}: {href}: no lesson #{anchor} in {key} (D2)"
    if p.get("unit"):
        target = "/agent" if p["unit"] == "agent" else f"/learn/{p['unit']}#"
        assert any(h.startswith(target) for _, h in links), f"{p['slug']}: link its unit by a lesson anchor (D1)"
        guide = seo.pillar()
        assert guide is None or any(h == f"/blog/{guide['slug']}" for _, h in links), \
            f"{p['slug']}: link the guide in the body (D4)"


def test_the_pillar_links_every_post():  # D4
    guide = seo.pillar()
    hrefs = {h for _, h in LINK.findall(guide["body"])}
    missing = [p["slug"] for p in UNIT_POSTS if f"/blog/{p['slug']}" not in hrefs]
    assert not missing, f"the guide doesn't link: {missing} (D4)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_page_renders_for_search_and_ai(p):  # F3
    r = client.get(f"/blog/{p['slug']}")
    assert r.status_code == 200
    page = r.text
    assert f'rel="canonical" href="http://testserver/blog/{p["slug"]}"' in page
    assert 'property="og:title"' in page and 'name="description"' in page
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    assert blocks, "no JSON-LD"
    types = {t["@type"] for b in blocks for t in json.loads(b).get("@graph", [])}
    assert {"BlogPosting", "BreadcrumbList", "FAQPage"} <= types, types
    assert (p.get("deck") or ("References" if p.get("track") else "Further reading") in page) and (p.get("dek") or p["tldr"])[:40] in page
    assert page.count("<main") == 1 and page.count("<h1") == 1, "one <main> landmark and one H1 per page"


def test_feeds_and_maps_list_every_post():  # F4
    sitemap, feed, llms = (client.get(u).text for u in ("/sitemap.xml", "/blog/feed.xml", "/llms.txt"))
    index = client.get("/blog").text
    for p in POSTS:
        for name, text in (("sitemap", sitemap), ("feed", feed), ("llms.txt", llms), ("/blog", index)):
            assert f"/blog/{p['slug']}" in text, f"{p['slug']} missing from {name}"
        md = client.get(f"/blog/{p['slug']}.md")
        assert md.status_code == 200 and md.headers["x-robots-tag"] == "noindex"
        assert md.text.startswith(f"# {p['title']}")


EARLY_RUN = {"how-to-build-an-ai-support-agent", "parts-of-an-ai-agent", "ai-agent-guardrails-in-code"}


def test_the_early_rough_run_stays_in_three_posts():
    # WORKSHOP.md's early run (16 cases, run twice) read as the blog's only number when six posts repeated it (Known traps).
    has = {p["slug"] for p in POSTS if re.search(r"\b(62|81|84)%", p["body"] + p["tldr"])}
    assert has <= EARLY_RUN, f"only the guide, parts and guardrails posts quote the early run: {sorted(has - EARLY_RUN)}"


def test_a_post_opens_on_its_byline_with_one_date():
    # The owner, 2026-12-09: no who's-who line under the byline, and one date with no "Updated" (BLOG_SOP E14, E12).
    # The date is the publish date, the one the /blog list shows (the owner, 2026-12-11: a rewrite of every post would put
    # one day on all of them); the JSON-LD keeps both dates for answer engines.
    for p in POSTS:
        page = client.get(f"/blog/{p['slug']}").text
        assert 'class="bl-cast"' not in page and "is a free course where you build Penny" not in page, p["slug"]
        # the short answer comes right after the byline; a post with a sub line (dek:) goes straight on to its picture
        # (a post with a video goes on to its buttons, beside the video: P14)
        after = '<p class="dk-act">' if p.get("deck") else '<div class="bl-hero"' if p.get("dek") else '<div class="bl-tldr">'
        by = re.search(r'<p class="bl-by">(.*?)</p>\s*' + re.escape(after), page, re.S)
        assert by, f"{p['slug']}: the short answer comes right after the byline"
        d = p["date"]
        assert re.findall(r"<time [^>]*>", by.group(1)) == [f'<time datetime="{d.isoformat()}">'], p["slug"]
        assert "Updated" not in by.group(1) and seo._when(d) in by.group(1), p["slug"]
        assert f'"datePublished": "{d.isoformat()}"' in page and f'"dateModified": "{p["updated"].isoformat()}"' in page, p["slug"]


def test_a_post_has_one_summary_above_its_body():
    # The owner, 2026-12-09: Key takeaways retold the short answer (about half its words on average, 74% at most),
    # and the cards told it a third time. One summary, In short, then the cards; nothing else repeats it (BLOG_SOP A4).
    for p in POSTS:
        assert "takeaways" not in p, f"{p['slug']}: no takeaways in the front matter; the tldr is the one summary (A4)"
        page = client.get(f"/blog/{p['slug']}").text
        assert "bl-keys" not in page and "Key takeaways" not in page, f"{p['slug']}: no Key takeaways block (A4)"
        if p.get("dek"):  # the owner, 2026-12-10: a sub line under the title is the one summary, and no In short card
            assert page.count('class="bl-dek"') == 1 and 'class="bl-tldr"' not in page, p["slug"]
            assert re.search(r'</h1><p class="bl-dek">[^<]+</p>\s*<p class="bl-by">', page), f"{p['slug']}: title, sub line, byline"
            continue
        top = page.split('<div class="bl-tldr">', 1)[1].split("<h2", 1)[0]
        assert top.startswith("<b>In short</b><p>"), f"{p['slug']}: the summary's sticker says In short (A4)"
        assert page.count('class="bl-tldr"') == 1, p["slug"]


def test_a_sub_line_is_short_and_says_the_result():  # A4, the owner 2026-12-10
    for p in (p for p in POSTS if p.get("dek")):
        words = len(p["dek"].split())
        assert 12 <= words <= 40, f"{p['slug']}: the sub line is {words} words; one to three short sentences"
        assert "[" not in p["dek"] and "](" not in p["dek"], f"{p['slug']}: no link or footnote in the sub line"
        assert p["tldr"], "the tldr stays for the .md copy, llms.txt and the unit pages"
    tahoe = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    # Since 2026-12-13 the sub line opens on the answer (big proposal 6, the owner's go); the owner's sentence stays in it
    assert "We recreated two viral chatbot failures on our own service agent." in tahoe["dek"], "the owner's words"


def test_kickers_label_every_body_heading_in_order():  # R15, the owner 2026-12-10
    for p in (p for p in POSTS if p.get("kickers")):
        page = client.get(f"/blog/{p['slug']}").text
        body = page.split('<div class="bl-post"><article>', 1)[1]
        heads = [h for h in re.findall(r"^## ", p["body"], re.M)]
        assert len(p["kickers"]) == len(heads), f"{p['slug']}: {len(p['kickers'])} kickers for {len(heads)} headings"
        got = re.findall(r'<h2 id="[^"]+" data-kick="([^"]+)">', body)
        assert got == [html.escape(k) for k in p["kickers"]], p["slug"]
        for i, k in enumerate(p["kickers"], 1):
            assert re.fullmatch(rf"0?{i} / [A-Z$][^/]{{2,28}}", k), f"{p['slug']}: kicker {k!r} reads NN / Short name"
    assert "article h2[data-kick]::before { content: attr(data-kick)" in seo.CSS


def test_the_md_copy_says_whos_who_and_keeps_code_names():
    # Reader test, 2026-12-07: readers of the .md copy asked who Penny and Copper Pot are (the page's cast line was
    # missing), and figure text read `check_return` as "checkreturn" (underscores and backticks were stripped).
    # The blog review, 2026-12-13 (F4): an answer engine that met the line before the answer read a course pitch, so
    # it sits after the first section, never over the intro.
    # The owner, 2026-12-18 (after the Before vs After): the line comes only where a customer appears, since four posts
    # named four customers they never mention. Elsewhere the bold Penny line is her one introduction, with the store.
    casts = 0
    for p in POSTS:
        md = client.get(f"/blog/{p['slug']}.md").text
        by, cast = md.find(f"By {seo.OWNER} ("), md.find("is a free course where you build Penny")
        heads = [m.start() for m in re.finditer(r"^## ", md, re.M)]
        if not seo.names_a_customer(md.replace("Riley, Maya, Sam and Jordan are its made-up customers.", "")):
            assert cast == -1, f"{p['slug']}: names no customer, so no who's-who line"
            intro = md.find("**Penny**")
            assert by < intro and "Penny" not in md[by + 200:intro], f"{p['slug']}: the bold line meets Penny first"
            assert "Copper Pot" in md[intro:intro + 600], f"{p['slug']}: the bold line says what Copper Pot is"
            continue
        casts += 1
        assert -1 < by < heads[0] < cast < heads[1], p["slug"]
        assert md.count("is a free course where you build Penny") == 1, p["slug"]
        assert "<a " not in md[by:cast + 300]
    assert casts >= len(POSTS) - 6
    md = client.get("/blog/mcp-for-ai-support-agents.md").text
    fig = md[md.index("**Figure: One tool request over MCP**"):]
    assert "`lookup_order`" in fig.split("\n\n\n")[0] and "`tools/list`" in fig
    assert not re.search(r"\b(lookuporder|checkreturn|startreturn|redactsecrets)\b", "".join(
        client.get(f"/blog/{p['slug']}.md").text for p in POSTS))


def test_the_course_line_goes_before_the_second_section_outside_code():
    body = "Intro.\n\n## One\n\nA.\n\n```\n## not a heading\n```\n\n## Two\n\nB."
    assert seo._after_first_section(body, "CAST") == ("Intro.\n\n## One\n\nA.\n\n```\n## not a heading\n```\n\n"
                                                      "CAST\n\n## Two\n\nB.")
    assert seo._after_first_section("Intro.\n\n## One\n\nA.", "CAST") == "Intro.\n\n## One\n\nA.\n\nCAST"


def jpeg_facts(path: Path) -> tuple[tuple[int, int], str]:
    """A JPEG's (width, height) and its comment, read from the markers, so the test needs no image library."""
    b, i, size, comment = path.read_bytes(), 2, None, ""
    assert b[:2] == b"\xff\xd8", f"{path.name} isn't a JPEG"
    while i < len(b) and size is None:
        marker, length = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if marker == 0xFE:
            comment = b[i + 4:i + 2 + length].decode("utf-8")
        elif marker in (0xC0, 0xC1, 0xC2):
            size = (int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big"))
        i += 2 + length
    return size, comment


@pytest.mark.parametrize("card", seo.og_cards(), ids=lambda c: c["name"])
def test_share_pictures_are_drawn_and_current(card):  # F5
    path = seo.OG / f"{card['name']}.jpg"
    assert path.is_file(), f"no share picture for {card['name']}: uv run --with playwright python scripts/make_og.py {card['name']}"
    size, comment = jpeg_facts(path)
    assert size == seo.OG_SIZE
    assert comment == seo.og_stamp(card), f"{path.name} shows an old title: rerun scripts/make_og.py {card['name']}"
    assert path.stat().st_size < 150_000, "keep a share picture small: it loads in every link preview"


def test_the_home_share_picture_says_the_hero():  # F6: home and blog share the hero's words, so a change to the hero redraws them
    landing = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    h1 = re.sub(r"<i\b.*?</i>", "", re.search(r"<h1[^>]*>(.*?)</h1>", landing, re.S).group(1), flags=re.S)  # minus the hero's drawings (G10)
    assert tuple(re.findall(r"<span[^>]*>(.*?)</span>", h1)) == seo.HERO_LINES, "the hero changed: update seo.HERO_LINES and rerun scripts/make_og.py home blog"
    lede = re.sub(r"<[^>]+>", "", re.search(r'id="ld-lede"[^>]*>(.*?)</p>', landing, re.S).group(1)).strip()
    assert lede.startswith(seo.HERO_LEDE)
    assert all(c["kind"] == "post" and c["print"] for c in seo.og_cards() if c["name"] not in ("home", "blog")), "every post card frames its print"


def test_no_share_picture_without_a_post():
    names = {c["name"] for c in seo.og_cards()}
    assert {f.stem for f in seo.OG.iterdir()} <= names


def test_pages_point_at_their_share_picture():
    for url, name in [("/blog", "blog")] + [(f"/blog/{p['slug']}", p["slug"]) for p in POSTS]:
        page = client.get(url).text
        src = f"http://testserver/static/og/{name}.jpg"
        assert f'property="og:image" content="{src}"' in page and f'name="twitter:image" content="{src}"' in page, url
        assert 'name="twitter:card" content="summary_large_image"' in page and 'og:image:alt' in page, url
        assert client.get(f"/static/og/{name}.jpg").status_code == 200
    post_ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',
                                   client.get(f"/blog/{POSTS[0]['slug']}").text, re.S).group(1))
    posting = next(t for t in post_ld["@graph"] if t["@type"] == "BlogPosting")
    assert posting["image"]["url"].endswith(f"/static/og/{POSTS[0]['slug']}.jpg")


# ---- track posts: deep dives that quote the course (BLOG_SOP.md section T) ---------------------------

@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_track_post_front_matter(p):  # T1, T2
    assert p["track"] in seo.TRACKS, f"{p['slug']}: track is one of {list(seo.TRACKS)} (T1)"
    assert p.get("kind") in seo.KINDS, f"{p['slug']}: kind is one of {seo.KINDS} (T1)"
    units = p.get("units") or []
    assert 1 <= len(units) <= 3 and set(units) <= set(seo.core_units()), \
        f"{p['slug']}: units lists 1 to 3 core unit keys, the units a student practises it in (T1): {units}"
    assert p.get("try"), f"{p['slug']}: a track post needs a try: line (T6)"
    title = p["title"]
    if p["kind"] == "How-to":
        assert title.startswith("How to "), f"{p['slug']}: a How-to title starts with 'How to' (T2)"
    else:
        assert not title.endswith("?"), f"{p['slug']}: a {p['kind']} title states the finding, not a question (T2)"
    first = H2.search(p["body"])
    assert first and first.group(1).endswith("?"), f"{p['slug']}: the first H2 is the question people type (T2)"


@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_track_post_references(p):  # T3, T4
    if p.get("deck"):  # only what the talk says, and its own playground (P14, the owner, 2026-12-24: "no need to mention 39 attacks")
        assert not p.get("refs") and not p.get("measured"), f"{p['slug']}: a post from a talk cites nothing the talk doesn't say (P14)"
        assert not seo.CITE.findall(p["body"]) and not re.search(r"\]\(https?://", p["body"]), f"{p['slug']}: no outside source in the text (P14)"
        return
    refs = p["refs"]
    assert 4 <= len(refs) <= 10, f"{p['slug']}: 4 to 10 references, {len(refs)} now (T3)"
    for r in refs:
        assert r.get("title") and r.get("by") and r.get("date"), f"{p['slug']}: each reference has title, by and date (T3): {r}"
        assert str(r.get("url", "")).startswith("https://"), f"{p['slug']}: reference url must be https: {r.get('url')}"
        assert re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", str(r["date"])), f"{p['slug']}: date as YYYY, YYYY-MM or YYYY-MM-DD: {r['date']}"
    cited = {int(n) for n in seo.CITE.findall(p["body"])}
    assert cited and max(cited) <= len(refs), f"{p['slug']}: [n] past the end of refs (T3): {sorted(cited)}"
    assert cited == set(range(1, len(refs) + 1)), f"{p['slug']}: every reference is cited in the text (T3): uncited {sorted(set(range(1, len(refs) + 1)) - cited)}"
    ours = {int(n) for n in seo.OURS.findall(p["body"])}
    measured = p.get("measured") or []
    assert measured, f"{p['slug']}: a track post has at least one number measured on Penny (T4)"
    assert ours <= set(range(1, len(measured) + 1)), f"{p['slug']}: [m{max(ours)}] has no measured: entry (T4)"
    assert ours == set(range(1, len(measured) + 1)), f"{p['slug']}: every measured: entry is marked [mN] in the text (T4)"
    for m in measured:
        assert m.get("what") and m.get("where"), f"{p['slug']}: each measured entry has what and where (T4)"
        f = m["where"].split(",")[0].strip()
        assert (ROOT / f).is_file(), f"{p['slug']}: measured where starts with a repo file, {f} doesn't exist (T4)"


@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_a_track_posts_picture_shows_something_measured(p):  # T8
    # The Cursor post's figure put "Not measured: no case asks..." beside the bot it was about (2026-12-08): the
    # question the post put to Penny had no run behind it. Write the case and run it; a picture never says "not measured".
    text = str(p.get("figures") or {}) + str(p.get("cards") or [])
    assert not re.search(r"(?i)\bnot measured\b|haven't measured|no case (asks|covers|checks)", text), \
        f"{p['slug']}: a picture or card says it isn't measured; write the eval case and run it first (T8)"
    # The $1 Tahoe post's card said "no check stops it" and its figure "nothing holds on Penny" (2026-12-09): Penny swore
    # like DPD's bot and the post left it there. Fix the gap, then tell the before and after (T12).
    assert not re.search(r"(?i)no check stops|nothing (holds|guards|stops)", text), \
        f"{p['slug']}: a picture or card says nothing guards Penny; fix the gap and show the before and after (T12)"


def test_a_measured_run_outside_the_log_belongs_to_one_post():  # T11
    # The Klarna post rebuilt the resolution-rate post's Monitor count of the pilot week as a section and a figure of
    # its own (2026-12-08). A run outside benchmarks/LOG.md is one post's evidence; another post links that post.
    owner = {}
    for p in TRACK_POSTS:
        for m in p.get("measured") or []:
            f = m["where"].split(",")[0].strip()
            if f == "benchmarks/LOG.md":
                continue
            assert owner.setdefault(f, p["slug"]) == p["slug"], \
                f"{p['slug']} and {owner[f]} both quote {f}: one post owns that run, the other links it (T11)"


@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_track_post_quotes_the_course(p):  # T5, T6
    if p.get("kind") != "Case":  # a Case post links its lessons inline after the bridge, with no course box (E9)
        c = p.get("course") or {}
        assert c.get("unit") in p["units"] and c.get("lesson") and c.get("press"), \
            f"{p['slug']}: course: names one of its units, a lesson and the press (T5)"
        seo.lesson_idea(c["unit"], c["lesson"])  # raises if the lesson or its idea is gone
        assert len(seo.COURSE.findall(p["body"])) == 1, f"{p['slug']}: [course] on a line of its own, once (T5)"
    links = [h for _, h in LINK.findall(p["body"])]
    targets = tuple("/agent" if u == "agent" else f"/learn/{u}#" for u in p["units"])
    assert any(h.startswith(targets) for h in links), f"{p['slug']}: link one of its units by a lesson anchor (T6)"
    guide = seo.pillar()
    assert any(h == f"/blog/{guide['slug']}" for h in links), f"{p['slug']}: link the guide in the body (T6)"


def test_track_posts_dont_repeat_a_unit_post():  # T7
    unit_titles = {p["title"].lower() for p in UNIT_POSTS}
    for p in TRACK_POSTS:
        assert p["title"].lower() not in unit_titles, p["slug"]


@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_track_page_shows_references_and_the_course_box(p):  # T3, T5
    page = client.get(f"/blog/{p['slug']}").text
    assert ('class="bl-refs"' in page) == (not p.get("deck")) and page.count('id="ref-') == len(p.get("refs") or [])
    if p.get("kind") == "Case":
        assert 'class="bl-course"' not in page, f"{p['slug']}: a Case post has no course box (E9)"
    else:
        assert 'class="bl-course"' in page and "From the course" in page
    assert "[course]" not in page and not re.search(r"\[m\d\]", page)


def test_the_list_has_one_main_and_one_h1():
    page = client.get("/blog").text
    assert page.count("<main") == 1 and page.count("<h1") == 1


def test_code_before_a_stop_sits_close_and_the_intro_is_reading_width():  # R10, F7
    css = seo.CSS if hasattr(seo, "CSS") else client.get("/blog").text
    assert re.search(r"\.bl-by \{[^}]*max-width: 68ch", css), "F7: the list's intro line keeps the 68ch reading width"
    body = client.get("/blog/how-ai-agent-tools-work").text
    article = re.search(r"<article.*?</article>", body, re.S).group(0)
    assert not re.search(r"<code>[^<]*</code>[.,;:!?)]", article), "R10: code right before a stop gets bl-tight, so no gap opens"
    assert re.search(r'<code class="bl-tight">[^<]*</code>[.,;:!?)]', article)
    assert re.search(r"code\.bl-tight \{[^}]*padding-right: 1px", body)


def hero_src(p: dict) -> str:  # the 720-wide copy of a post's hero print, as its hero: file names it
    return re.search(r'srcset="(\S+) 720w', seo.stamp_art((seo.FIGURES / p["hero"]["file"]).read_text(encoding="utf-8"))).group(1)


def test_the_list_cards_open_on_their_hero_print():  # F7: each card's own print, then the key number and the date
    page = client.get("/blog").text
    tracks = re.findall(r'<ul class="bl-list bl-grid">(.*?)</ul>', page, re.S)
    cards = re.findall(r"<li>(.*?)</li>", "".join(tracks), re.S)
    listed = TRACK_POSTS + STORIES  # a story's card follows the same rules
    assert len(cards) == len(listed)
    for i, c in enumerate(cards):
        slug = re.search(r'href="/blog/([\w-]+)"', c).group(1)
        assert f'href="/blog/{slug}"' in c and "min read" in c
        p = next(t for t in listed if t["slug"] == slug)
        imgs = re.findall(r"<img [^>]*>", c)
        assert len(imgs) == 1, f"{slug}: one picture on the card, its hero print (F7)"
        img = imgs[0]
        assert f'src="{hero_src(p)}"' in img and 'alt=""' in img and 'width="720" height="240"' in img, \
            f"{slug}: the card's picture is its own hero, alt empty (the title is the link), its size set so nothing jumps"
        assert img.startswith('<img class="bl-pic"') and c.index("<img") < c.index("<b>"), f"{slug}: the print heads the card, inside its link"
        assert ('loading="lazy"' in img) == (i >= 2), "only the first row loads at once"
        stat = re.search(r'<span class="bl-stat"><em>(.*?)</em>', c)
        k = seo.list_stat(p)
        assert stat and html.unescape(stat.group(1)) == seo._num(k["n"]), f"{slug}: the card shows the post's first key number its title doesn't say"
        assert seo._num(k["n"]) not in p["title"], f"{slug}: the card's number isn't its title's number again"
        d = p["date"]
        assert f'<time datetime="{d.isoformat()}">{d:%b} {d.day}, {d.year}</time>' in c, f"{slug}: the card shows its publish date (E12)"
        assert "Updated" not in c, f"{slug}: one plain date on the card, no *Updated*"
        assert not any(f"<i>{k}</i>" in c for k in seo.KINDS), "the section already names the kind"
    firsts = [seo._num(seo.list_stat(p)["n"]) for p in listed]
    assert len(set(firsts)) == len(firsts), f"F7: no two cards open on the same key number: {firsts}"
    guide = re.search(r'<a class="bl-feature".*?</a>', page, re.S).group(0)
    assert f'src="{hero_src(seo.pillar())}"' in guide and "/static/og/" not in guide, "F7: the guide's card wears its hero, not its share card"
    units = re.search(r'<ol class="bl-ulist">(.*?)</ol>', page, re.S).group(1)
    assert "<img" not in units, "the unit rows stay a plain numbered list"
    nums = [int(n) for n in re.findall(r'<span class="bl-n"><span class="bl-sr">Unit </span>(\d+)</span>', units)]
    assert nums == sorted(p["unit_n"] for p in UNIT_POSTS) and len(nums) == len(UNIT_POSTS)


def test_each_track_lists_newest_first_and_the_newest_posts_say_new():  # F10: by kind first, the post out that day sat fourth
    page = client.get("/blog").text
    fresh = seo.new_posts()
    for k in seo.TRACKS:
        track = re.search(rf'<h2 class="bl-track" id="{k}">.*?</ul>', page, re.S).group(0)
        shown = [date.fromisoformat(d) for d in re.findall(r'<time datetime="([\d-]+)">', track)]
        assert shown and shown == sorted(shown, reverse=True), f"{k}: newest first, by the date each card shows"
        for c in re.findall(r"<li>(.*?)</li>", track, re.S):
            slug = re.search(r'href="/blog/([\w-]+)"', c).group(1)
            assert ('<b><span class="bl-new">New</span>' in c) == (slug in fresh), f"{slug}: New only on the newest posts"
    assert page.count('<span class="bl-new">') == len(fresh)


@pytest.mark.parametrize("p", POSTS, ids=[p["slug"] for p in POSTS])
def test_the_side_column_is_on_this_page_and_one_unit_link(p):  # F11, the owner, 2026-12-10
    # The side column listed the post's track and its units: a list that only grows with every post. Now it holds
    # On this page (a rail, numbered, the FAQ last and unnumbered) and, under a line, one link to the unit.
    side = re.search(r'<aside class="bl-side">(.*?)</aside>', client.get(f"/blog/{p['slug']}").text, re.S).group(1)
    assert not re.search(r'href="/blog/', side), f"{p['slug']}: no list of posts in the side column (F11)"
    assert side.startswith('<nav class="vz-toc vz-toc-side"'), f"{p['slug']}: On this page comes first (F11)"
    assert '<li class=vz-toc-x><a href="#faq">Frequently asked questions</a></li></ol>' in side, "the FAQ is last (F11)"
    learn = re.findall(r'<div class="bl-learn"><h2>Learn by doing</h2><a href="(/learn/[a-z]+#[\w-]+|/agent)">Open Unit \d+(?:, Lesson \d+)?: [^<]+ →</a></div>', side)
    assert len(learn) == (1 if p.get("unit") or p.get("units") else 0), f"{p['slug']}: one Learn by doing link (F11)"
    for rule in (".bl-side .vz-toc ol { list-style: none;", "border-left: 1.5px solid var(--line)",
                 "content: counter(sec, decimal-leading-zero)", ".bl-learn { border-top: 1.5px solid var(--line)"):
        assert rule in seo.CSS, rule


def test_new_marks_the_newest_publish_date_while_it_is_recent():  # F10: "out this week" would tag every post at launch
    last = max(p["date"] for p in seo.posts())
    on_last = {p["slug"] for p in seo.posts() if p["date"] == last}
    assert seo.new_posts(last) == on_last == seo.new_posts(last + timedelta(days=seo.NEW_DAYS))
    assert seo.new_posts(last + timedelta(days=seo.NEW_DAYS + 1)) == set(), "an old post isn't New because nothing came after it"
    assert len(on_last) < len(seo.posts()), "New picks posts out: if every post is New, none is"


def test_the_list_has_three_groups_and_the_guide_heads_the_units():  # F7
    page = client.get("/blog").text
    assert list(seo.TRACKS) == ["deep", "cases"], "Deep dives, with the newest posts, then Case studies, then Unit by unit (the owner, 2026-12-26)"
    assert re.findall(r'<h2 class="bl-track" id="(\w+)"', page) == ["deep", "cases", seo.UNIT_TRACK[0]]
    assert page.count('class="bl-feature"') == 1
    feat, first = page.index('class="bl-feature"'), page.index('class="bl-track"')
    assert page.index(f'id="{seo.UNIT_TRACK[0]}"') < feat < page.index('class="bl-ulist"'), "the guide heads Unit by unit"
    assert first < feat, "no guide card on top, alone, far from the unit posts it links"


def test_a_share_picture_names_the_kind_once():  # T1: "Case studies", not "Case · Case studies"
    by = {p["kind"]: p for p in TRACK_POSTS}
    assert seo.track_line(by["Case"]) == "Case studies" and seo.track_line(by["Deep dive"]) == "Deep dives"
    assert seo.track_line(by["Trend"]) == "Trend · Deep dives"


@pytest.mark.parametrize("path", ["/blog", f"/blog/{POSTS[0]['slug']}"])
def test_every_blog_page_links_home_course_about_and_the_code(path):  # F7
    foot = re.search(r'<footer class="bl-foot">(.*?)</footer>', client.get(path).text, re.S).group(1)
    assert re.findall(r'href="([^"]+)"', foot) == ["/", "/units", "/tools", "/art", "/about", seo.REPO]
    assert '<a href="/about">About me</a>' in foot
    # the owner, 2026-12-20: no Glossary or RSS feed, and GitHub is its mark alone, named for screen readers
    assert "Glossary" not in foot and "RSS" not in foot and "Code on GitHub" not in foot
    assert (f'<a class="bl-ghl" href="{seo.REPO}" rel="noopener" aria-label="The course&#39;s code on GitHub" '
            f'title="The course&#39;s code on GitHub">{seo.GH_MARK}</a></nav>') in foot
    assert ".bl-foot .bl-ghl { justify-content: center; min-width: 32px; } .bl-foot .vz-gitmark { width: 20px; height: 20px; }" in seo.CSS
    assert 'type="application/atom+xml"' in client.get(path).text, "the feed stays findable from the page's head"


def test_the_list_chips_say_how_many_posts_and_that_they_jump_down():  # F7, row 539
    page = client.get("/blog").text
    chips = re.search(r'<nav class="bl-chips"[^>]*>(.*?)</nav>', page, re.S).group(1)
    found = re.findall(r'<a href="#(\w+)" aria-label="([^"]+) (\d+) posts">\2<b>\3</b><i aria-hidden="true">↓</i></a>', chips)
    assert [k for k, _, _ in found] == ["deep", "cases", "units"]
    for k, _, n in found:
        track = re.search(rf'<h2 class="bl-track" id="{k}">.*?(?=<h2 class="bl-track"|</main>)', page, re.S).group(0)
        assert len(re.findall(r'<li[ >]', track)) == int(n), k


def test_unit_tags_are_soft_and_the_side_column_has_no_wall_of_underlines():  # F7, row 539
    rule = re.search(r"\.bl-units a \{[^}]*\}", seo.CSS).group(0)
    assert "border: 0" in rule and "background: #dff6e7" in rule
    assert ".bl-side a { text-decoration: none; }" in seo.CSS


@pytest.mark.parametrize("path", ["/blog", f"/blog/{POSTS[0]['slug']}", "/about"])
def test_every_blog_bar_links_about_me(path):  # F7, row 539
    nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', client.get(path).text, re.S).group(1)
    nav = re.sub(r'<span class="bl-dd-menu">.*?</span>', "", nav)  # Tools' box of the tools (tests/test_free_tools.py)
    # the owner, 2026-12-10: no Course or Glossary up top (the foot keeps both, and Start the free course is the button),
    # and Home first, so a reader of a post finds the site (F7); 2026-12-16: Tools, the free tools page, before About me,
    # and the GitHub mark after it, as on the home bar; 2026-12-19: Blog moves to just before About me
    assert re.findall(r'href="([^"]+)"', nav) == ["/", "/tools", "/art", "/blog", "/about", seo.REPO]
    assert ('<a href="/about" aria-current="page">About me</a>' in nav) == (path == "/about")
    assert 'class="bl-gh" href="https://github.com/leofuxiaohui/agent-classroom" rel="noopener" aria-label="The course\'s code on GitHub"' in nav


def test_the_foot_says_what_agent_classroom_is():  # F7: the bar and the foot say one name (2026-12-14)
    foot = re.search(r'<footer class="bl-foot">(.*?)</footer>', client.get("/blog").text, re.S).group(1)
    assert f"<p>{seo.COURSE_NAME} is a free, hands-on course: build" in foot


def test_the_blog_list_keeps_its_links_on_a_phone_and_a_post_does_not():  # F7
    assert '<header class="bl-bar bl-hub">' in client.get("/blog").text
    assert '<header class="bl-bar">' in client.get(f"/blog/{POSTS[0]['slug']}").text
    assert ".bl-hub .bl-top nav { display: flex;" in seo.CSS


def test_the_landing_header_links_the_blog():  # F7
    page = client.get("/").text
    # since the home page's rebuild (e5925f8) the bar's site links sit after its section links; HOME_SOP D7 and
    # tests/test_home.py own the exact list, this one only asks that the blog is up top, not only in the foot
    site = re.search(r'<span class="ld-site">(.*?)</span></nav>', page, re.S).group(1)
    assert "/blog" in re.findall(r'href="([^"]+)"', site), "F7: the landing page's top bar links the blog"


def test_markdown_on_request():
    p = POSTS[0]
    r = client.get(f"/blog/{p['slug']}", headers={"Accept": "text/markdown"})
    assert r.headers["content-type"].startswith("text/markdown") and "Accept" in r.headers.get("vary", "")


def test_robots_keeps_tools_out_and_points_at_the_sitemap():
    robots = client.get("/robots.txt").text
    assert "Disallow: /api/" in robots and "Sitemap: http://testserver/sitemap.xml" in robots
    assert "Disallow: /blog" not in robots and "Disallow: /learn" not in robots


def test_unknown_post_is_404():
    assert client.get("/blog/no-such-post").status_code == 404


# P. Pictures: every post shows its idea at least once, and every number a picture or a card shows is one the
# prose states (so a chart can't carry a number nothing backs). `math:` marks a figure whose values are worked out
# (0.9 to the power k), and it says how.
NUM = re.compile(r"\d+(?:[.,]\d+)*")
CUSTOMERS = {"Riley", "Maya", "Jordan", "Sam", "Customer", "Caller"}  # who may speak in a chat figure, besides Penny


def nums(text: str) -> set[str]:
    return {n.replace(",", "") for n in NUM.findall(str(text))}


def stated(p: dict) -> set[str]:
    """The numbers the post says in words: its body, title, short answer, FAQ and measured lines."""
    body = seo.FIG.sub("", p["body"])
    body = re.sub(r"\]\([^)]*\)", "]", body)  # not the numbers inside a link's URL
    body = re.sub(r"\[m?\d+\]", "", body)      # nor a reference mark
    parts = [body, p["title"], p["tldr"], p["description"], *(f["q"] + " " + f["a"] for f in p["faq"])]
    parts += [m["what"] for m in p.get("measured") or []]
    return nums(" ".join(parts))


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_every_post_has_a_picture_and_each_one_is_used(p):  # P1
    used = seo.FIG.findall(p["body"])
    figs = p.get("figures") or {}
    assert used, f"{p['slug']}: no [fig: name] in the body; every post shows its idea at least once (P1)"
    ours = [n for n, f in figs.items() if f["kind"] != "source"]  # the news' own screenshots are the source, not our picture
    assert len(ours) <= 4, f"{p['slug']}: {len(ours)} figures; 4 at most, so replace the weakest one (P1)"
    assert len(used) == len(set(used)), f"{p['slug']}: a figure is placed twice"
    assert set(used) == set(figs), f"{p['slug']}: figures placed {sorted(used)} but defined {sorted(figs)}"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_figures_have_what_their_kind_needs(p):  # P2
    need = {"bars": ("rows",), "cols": ("rows",), "steps": ("steps",), "chat": ("turns",), "compare": ("left", "right"),
            "html": ("file", "text"), "code": ("file",), "shot": ("shot", "page", "sel", "alt"),
            "checklist": ("items",), "quote": ("text", "source"), "source": ("images", "link", "source")}
    for name, f in (p.get("figures") or {}).items():
        where = f"{p['slug']}: figure {name}"
        assert f.get("kind") in seo.FIG_KINDS, f"{where}: kind must be one of {seo.FIG_KINDS}"
        assert f.get("title") and len(f["title"]) <= 80, f"{where}: a title of 80 characters at most"
        assert words(f.get("caption", "")) <= 30, f"{where}: a caption of 30 words at most"
        for field in need[f["kind"]]:
            assert f.get(field), f"{where}: a {f['kind']} figure needs {field}"
        if f["kind"] == "html":
            assert (seo.FIGURES / f["file"]).exists(), f"{where}: blog/figures/{f['file']} doesn't exist"
        if f["kind"] in ("bars", "cols"):
            assert 2 <= len(f["rows"]) <= 10, f"{where}: 2 to 10 rows"
            assert all("label" in r and isinstance(r.get("value"), (int, float)) for r in f["rows"]), \
                f"{where}: each row needs a label and a numeric value"
        if f["kind"] == "chat":
            for t in f["turns"]:
                assert t["who"] == "Penny" or t["who"].startswith("tool") or t["who"] in CUSTOMERS, \
                    f"{where}: {t['who']} isn't Penny, a tool or a customer of the store"
            assert len(f["turns"]) <= 7, f"{where}: a chat figure is the shortest that shows the point, 7 turns at most"
        if f["kind"] == "code":  # P8: the real lines, read from the file, a few of them
            assert (ROOT / f["file"]).exists(), f"{where}: {f['file']} doesn't exist"
            a, b, shown = seo.code_span(f)
            assert 1 <= len(shown) <= seo.CODE_MAX, f"{where}: {len(shown)} lines shown; {seo.CODE_MAX} at most, fold the rest with cut:"
        if f["kind"] == "shot":  # P4: a real screenshot, both sizes taken, words for whoever can't see it
            for dev in ("laptop", "phone"):
                assert (seo.SHOTS / f"{f['shot']}-{dev}.jpg").exists(), f"{where}: run scripts/blog_shots.py {f['shot']}"
            assert f["page"].startswith("/"), f"{where}: page is one of the course's own pages"
            assert 12 <= words(f["alt"]) <= 70, f"{where}: alt says what the shot shows, 12 to 70 words"
        if f["kind"] == "source":  # P4: the news's own screenshots, credited to the reference they come from
            urls = [r["url"] for r in p.get("refs") or []]
            assert f["link"] in urls, f"{where}: link is one of the post's references, so the pictures are credited"
            assert re.search(r"\[\d{1,2}\]", f["source"]), f"{where}: the source cites its reference, [n]"
            assert 1 <= len(f["images"]) <= 3, f"{where}: 1 to 3 pictures"
            assert "post" not in f, f"{where}: the post is a screenshot of it on its site, never rebuilt in our HTML, so it reads as theirs"
            assert f["source"].startswith("Screenshot of "), f"{where}: the credit says it's a screenshot, and of what"
            for x in f["images"]:
                assert (seo.SOURCES / x["file"]).exists(), f"{where}: web/blog-sources/{x['file']} doesn't exist"
                assert 12 <= words(x.get("alt", "")) <= 70, f"{where}: {x['file']}'s alt says what it shows, 12 to 70 words"
        if f["kind"] == "checklist":
            assert 3 <= len(f["items"]) <= 8 and all(x.get("title") for x in f["items"]), f"{where}: 3 to 8 items, each with a title"
        if f["kind"] == "quote":  # P9: a short excerpt from the primary source, cited
            assert words(f["text"]) <= 30, f"{where}: a quote is 30 words at most"
            if p.get("refs"):
                assert re.search(r"\[\d{1,2}\]", f["source"]), f"{where}: the quote's source cites its reference, [n]"
        if f["kind"] == "steps":
            assert 2 <= len(f["steps"]) <= 8, f"{where}: 2 to 8 steps"
            assert all(x.get("color", "green") in seo.STEP_COLORS for x in f["steps"]), f"{where}: a step's color is one of {seo.STEP_COLORS}"
        if f.get("face"):  # the cast's paper face beside the title; Penny's is her own avatar (D2)
            assert f["face"] in seo.FACES, f"{where}: face is one of {seo.FACES}"
            assert (ROOT / "web" / seo.face_src(f["face"]).removeprefix("/static/")).exists(), f"{where}: no picture for {f['face']}"
        if f.get("gap"):  # a sticker on the shaded gap between the bars (D3)
            vals = [r["value"] for r in f.get("rows", [])]
            assert f["kind"] == "bars" and not f.get("slider"), f"{where}: gap is for a bars figure without a slider"
            assert vals[-1] == min(vals), f"{where}: gap sits under the last row, so the last row is the lowest"
            assert words(f["gap"]) <= 4 and f["gap"] in f.get("caption", ""), f"{where}: gap is 4 words at most, said in the caption"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_cards_and_charts_only_show_numbers_the_post_states(p):  # P3, C1
    have = stated(p)
    cards = p.get("cards") or []
    assert len(cards) == 3, f"{p['slug']}: three cards of key numbers under the short answer (P3)"
    for c in cards:
        assert c.get("n") is not None and c.get("text"), f"{p['slug']}: a card needs n and text"
        assert len(str(c["n"])) <= 9 and words(c["text"]) <= 14, f"{p['slug']}: card {c['n']}: short number, 14 words at most"
        miss = nums(c["n"]) - have
        assert not miss, f"{p['slug']}: card {c['n']} shows {miss}, which the post never states"
    for name, f in (p.get("figures") or {}).items():
        if f["kind"] not in ("bars", "cols") or f.get("math"):
            continue
        for r in f["rows"]:
            miss = nums(r.get("show", r["value"])) - have
            assert not miss, f"{p['slug']}: figure {name} shows {miss} for {r['label']}, which the post never states"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_pictures_render_and_the_markdown_copy_has_them_in_words(p):  # P4, F3
    page = client.get(f"/blog/{p['slug']}").text
    n = len(p.get("figures") or {})
    assert page.count('<figure class="vz-fig') == n and "[fig:" not in page
    assert ('class="vz-cards"' in page) == (p.get("kind") != "Case") and 'class="vz-toc vz-toc-side"' in page
    md = client.get(f"/blog/{p['slug']}.md").text
    assert md.count("**Figure: ") == n and "[fig:" not in md


def readable(p: dict) -> str:
    """The body as a reader hears it: no headings, tables, pictures, link targets or marks."""
    b = re.sub(r"^(#|\||\[fig:|\[play:|\[course\]).*$", "", p["body"], flags=re.M)
    b = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", b)
    return re.sub(r"\[m?\d+\]|[`*]", "", b)


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_plain_to_read(p):  # E11
    textstat = pytest.importorskip("textstat")
    b = readable(p)
    ease, grade, per = textstat.flesch_reading_ease(b), textstat.flesch_kincaid_grade(b), textstat.words_per_sentence(b)
    assert ease >= 60, f"{p['slug']}: Flesch reading ease {ease:.0f}, 60 at least (E11): shorter sentences, plainer words"
    assert grade <= 9, f"{p['slug']}: grade {grade:.1f}, 9 at most (E11)"
    assert per <= 18, f"{p['slug']}: {per:.1f} words a sentence on average, 18 at most (E11)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_no_wall_of_text(p):  # P5
    """The longest run of body words with no heading, picture, Try it, table or course box in it."""
    longest = run = 0
    for line in p["body"].splitlines():
        if line.startswith(("#", "[fig:", "[play:", "[course]", "|")):
            run = 0
            continue
        run += words(line)
        longest = max(longest, run)
    assert longest <= 260, f"{p['slug']}: {longest} words with no heading or picture between them, 260 at most (P5)"


def test_a_zero_bar_draws_nothing():
    # P4: a 0 (Klarna's "no count", a 0% cache share) must not look like a small number
    f = {"kind": "bars", "title": "t", "rows": [{"label": "a", "value": 0}, {"label": "b", "value": 0.0001}, {"label": "c", "value": 10}]}
    html = seo.figure_html("z", f)
    assert html.count("vz-zero") == 1
    assert ".vz-bars .vz-bar.vz-zero { width: 0; }" in seo.CSS


def test_a_long_bar_label_cannot_squeeze_the_bar():
    # P4: on a laptop a label takes at most 40% of the row; on a phone it sits on its own line
    assert "grid-template-columns: fit-content(40%) minmax(0, 1fr) auto" in seo.CSS
    phone = seo.CSS.split("@media (max-width: 600px) {  /* a phone: each label on its own line")[1].split("}\n}")[0]
    assert ".vz-bars > span { grid-column: 1 / -1;" in phone


# ---- reading aids (R): easy to read and to skim ------------------------------------------------------------------
def article(slug: str) -> str:
    page = client.get(f"/blog/{slug}").text
    return page.split("<article", 1)[1].split("</article>")[0]


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_paragraphs_are_short(p):  # R1
    for block in re.split(r"\n\s*\n", seo.FIG.sub("", p["body"])):
        block = block.strip()
        if not block or block.startswith(("#", "|", "[course]", ">", "- ", "* ")) or re.match(r"\d+\. ", block):
            continue
        n = words(readable({"body": block}))
        assert n <= 100, f"{p['slug']}: a paragraph of {n} words, 100 at most (R1): split it where the idea turns\n{block[:80]}"


def test_an_aside_is_a_box_on_the_page_and_a_quote_in_the_md_copy():  # R2
    slug = "llm-as-a-judge-how-to-trust-it"
    assert '<aside class="vz-aside"><b>In machine learning words</b><p>A miss is a false negative' in article(slug)
    md = client.get(f"/blog/{slug}.md").text
    assert "> **In machine learning words:** A miss is a false negative" in md
    assert "[!aside]" not in md and "<aside" not in md and "vz-" not in md


def test_a_more_box_opens_on_a_press_and_is_a_quote_in_the_md_copy():  # R2: [!more], a method note folded shut
    slug = "chatbot-1-dollar-tahoe-dpd"
    page = article(slug)
    assert '<details class="vz-aside vz-more"><summary><b>How we tested</b></summary><p>Each case ran three times' in page
    assert "<details class=\"vz-aside vz-more\" open" not in page  # shut until pressed: the story reads on without it
    md = client.get(f"/blog/{slug}.md").text
    assert "> **How we tested:** Each case ran three times" in md
    assert "[!more]" not in md and "<details" not in md


def test_a_reply_of_several_paragraphs_stays_in_pennys_bubble():  # R7: a poem reply is <p>s; a p can't hold a p
    page = client.get("/blog/chatbot-1-dollar-tahoe-dpd").text
    assert 'class="pl-pn' in page and '<p class="pl-pn' not in page and "<p class=\\\"pl-pn" not in page
    poem = page[page.index('id="play-poem"'):]
    assert '<b>Penny</b><p>' in poem[:poem.index("</section>")] and '<p class="pl-pn' not in poem  # a failed one is pl-pn pl-bad
    assert "'</p><div class=\"pl-pn'" in page and "'<div class=\"pl-chat\"><div class=\"pl-pn'" in page  # the JS that redraws it


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_most_questions_open_on_their_answer_in_bold(p):  # A3
    a = article(p["slug"])
    leads = re.findall(r'<strong class="vz-lead">(.*?)</strong>', a, re.S)
    least = 1 if p.get("deck") else 3  # a talk's headings are its steps, not questions (P14)
    assert len(leads) >= least, f"{p['slug']}: only {len(leads)} H2s open on a short answer sentence (A3)"
    for s in leads:
        assert len(re.sub(r"<[^>]+>", "", s).split()) <= seo.LEAD_WORDS and "<h2" not in s


def test_a_bold_the_author_wrote_is_the_lead_and_the_next_sentence_stays_plain():  # A3, 2026-12-13
    # A section that opens on **Your code does.** had "Your code does." bold, then the next sentence bolded as the lead
    # too, since the first sentence outside a tag came after it: two bold sentences, and the answer no longer stood out.
    h = '<h2 id="q">Who decides?</h2>\n'
    out = seo._leads(h + "<p><strong>Your code does.</strong> The model only asks. It reads the reply.</p>")
    assert out == h + '<p><strong class="vz-lead">Your code does.</strong> The model only asks. It reads the reply.</p>'
    label = seo._leads(h + "<p><strong>Penny</strong>, the store's agent, said no. She checked the price.</p>")
    assert label == h + '<p><strong class="vz-lead"><strong>Penny</strong>, the store\'s agent, said no.</strong> She checked the price.</p>'
    long = h + "<p><strong>" + " ".join(["word"] * 30) + ".</strong> Then more.</p>"
    assert seo._leads(long) == long, "a bold over 28 words stays the author's, and no lead is added"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_no_section_opens_on_two_bold_sentences(p):  # A3
    a = article(p["slug"])
    two = [re.sub(r"<[^>]+>", "", s)[:60] for s in re.findall(r'<strong class="vz-lead"><strong>((?:(?!</strong>).)*)</strong>', a, re.S)
           if re.search(r"[.?!][\"”’)]?$", re.sub(r"<[^>]+>", "", s).strip())]
    assert not two, f"{p['slug']}: the sentence after a bold the author wrote is bold too: {two}"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_glossary_words_open_a_popover_the_first_time(p):  # R4
    page = client.get(f"/blog/{p['slug']}").text
    a = page.split("<article", 1)[1].split("</article>")[0]
    targets = [t for t in re.findall(r'<button type="button" class="vz-term" popovertarget="([\w-]+)"', a) if t != "g-course"]
    assert 1 <= len(targets) <= seo.TERMS_MAX and len(targets) == len(set(targets)), f"{p['slug']}: {len(targets)} terms (R4)"
    pops = page.split('<div class="vz-pops">', 1)[1].split("</div></div>")[0] + "</div>"
    for t in targets:
        pop = re.search(rf'<div id="{t}" popover class="vz-pop"[^>]*>(.*?)</div>', pops, re.S)
        assert pop and '<a href="/glossary#' in pop.group(1), f"{p['slug']}: {t} has no popover with a glossary link"
    for para in re.findall(r"<(p|li)>(.*?)</\1>", a, re.S):
        assert "vz-pop" not in para[1].replace("vz-term", ""), f"{p['slug']}: a popover inside a sentence"
    words_in_title = [w for w in re.findall(r'class="vz-term"[^>]*>([^<]+)<', a) if w.lower() in p["title"].lower()]
    assert not words_in_title, f"{p['slug']}: {words_in_title} is the post's own subject, so it gets no popover"
    assert "vz-" not in client.get(f"/blog/{p['slug']}.md").text


def test_the_course_name_opens_what_it_is_once():  # R4: the owner, 2026-12-11
    # A reader from a search meets "Agent Classroom" in a sentence and can't tell what it is: the first plain mention
    # is a dotted word whose card says it in one line and starts the course. A mention that's already a link stays one.
    for p in POSTS:
        page = client.get(f"/blog/{p['slug']}").text
        a = page.split("<article", 1)[1].split("</article>")[0]
        terms = re.findall(r'popovertarget="g-course"[^>]*>([^<]+)<', a)
        body = re.sub(r"<a\b.*?</a>|<h[1-4].*?</h[1-4]>|<(code|figure|aside|pre|table)\b.*?</\1>", "", a, flags=re.S)
        plain = seo.COURSE_NAME in re.sub(r"<[^>]+>", "", body)
        assert terms == ([seo.COURSE_NAME] if plain else []), f"{p['slug']}: {terms}, plain mention {plain}"
        if terms:
            pop = re.search(r'<div id="g-course" popover class="vz-pop vz-course"[^>]*>(.*?)</span></span></div>', page, re.S).group(1)
            assert "A free course where you build Penny" in pop and 'href="/learn/plan">Start the free course' in pop
            assert f"{len(learn.UNITS) + 1} units" in pop
    assert any("g-course" in client.get(f"/blog/{p['slug']}").text for p in POSTS), "no post names the course in plain text"


def test_a_dotted_word_keeps_the_comma_after_it():  # R17, row 702
    # A dotted word is a button, a box of its own, so a line could break between it and its comma (", our course"
    # began a line on a phone): the button and the punctuation after it sit in one .vz-nb, which doesn't break.
    glued = 0
    for p in POSTS:
        a = client.get(f"/blog/{p['slug']}").text.split("<article", 1)[1].split("</article>")[0]
        for nb, word, punct in re.findall(r'(<span class="vz-nb">)?<button type="button" class="vz-term"[^>]*>([^<]+)</button>'
                                          r'([,.;:!?)\u2019\u201d]*)', a):
            assert bool(nb) == bool(punct), f"{p['slug']}: {word!r} and the {punct!r} after it can part at a line end"
            glued += bool(nb)
    assert glued, "no post has a dotted word before a comma, so this test checks nothing"


def test_about_dots_evals_trace_the_course_and_penny_once():  # R4, row 622: the owner, 2026-12-14
    # About's story leans on two words a newcomer may not know (evals, the trace) and two names (the course, Penny):
    # each first mention is a dotted word with its card, in the order the story meets them, and nothing else is dotted.
    page = client.get("/about").text
    body = page.split('<div class="ab-body">', 1)[1].split('<div class="vz-pops">')[0]
    terms = re.findall(r'<button type="button" class="vz-term" popovertarget="([\w-]+)"[^>]*>([^<]+)</button>', body)
    assert terms == [("g-eval", "evals"), ("g-course", seo.COURSE_NAME), ("g-penny", "Penny"), ("g-trace", "trace")], terms
    pops = page.split('<div class="vz-pops">', 1)[1]
    for gid in ("g-eval", "g-trace"):
        assert re.search(rf'<div id="{gid}" popover class="vz-pop"[^>]*>.*?<a href="/glossary#', pops, re.S), gid
    penny = re.search(r'<div id="g-penny" popover class="vz-pop vz-course"[^>]*>(.*?)</div>', pops, re.S).group(1)
    assert 'src="/static/art/penny.svg"' in penny and "the agent you build" in penny and 'href="/shop"' in penny
    assert 'id="g-course"' in pops and "A free course where you build Penny" in pops
    assert "g-penny" not in client.get(f"/blog/{POSTS[0]['slug']}").text, "Penny's card is About's own"


def test_a_glossary_box_spans_a_phone_screen():  # R4
    # A 20rem box under a word near the right edge ran 25 to 185px off a 390px phone: there is no room to flip it,
    # so on a narrow screen it spans the screen 16px in. UAT row 451 opens every word on both devices.
    phone = seo.CSS.split("@supports (anchor-name: --a)", 1)[1].split("@media (max-width: 600px)", 1)[1].split("}\n  }", 1)[0]
    assert ".vz-pop" in phone and "left: 16px; right: 16px; width: auto; max-width: none" in phone
    # Absolute, a card checked the page's first screenful, not the one in view: far down a post (or About) a word near
    # the bottom of the screen opened its card off it, never flipped above (row 622, 2026-12-14). Fixed checks the screen.
    laptop = seo.CSS.split("@supports (anchor-name: --a)", 1)[1].split("@media", 1)[0]
    assert ".vz-pop { position: fixed;" in laptop and "flip-block" in laptop


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_each_question_has_a_link_and_the_page_has_its_aids(p):  # R5
    page = client.get(f"/blog/{p['slug']}").text
    for hid, inner in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', page.split("<article", 1)[1].split("</article>")[0], re.S):
        if hid not in ("faq", "further", "refs", "ours"):  # the page's own end sections, not the post's questions
            assert f'<a class="vz-hash" href="#{hid}"' in inner, f"{p['slug']}: H2 #{hid} has no # link (R5)"
            # glued to the last word, so a long heading never leaves the # alone on a line (2026-12-10)
            assert re.search(r'<span class="vz-nb">[^<\s]+<a class="vz-hash"', inner), f"{p['slug']}: H2 #{hid}'s # can wrap alone"
    assert '<div class="vz-prog" aria-hidden="true"></div>' in page
    assert 'class="vz-here" popovertarget="vz-where" hidden' in page and '<nav id="vz-where" popover' in page
    assert seo.BLOG_JS.strip() in page


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_the_section_tracker_counts_what_on_this_page_lists(p):  # R5
    """On this page lists the FAQ, so the tracker counts it too: the Tahoe post's list had 6 sections while the phone's
    line said *5 of 5* in the FAQ and the laptop's list kept the last section lit (UAT row 451)."""
    page = client.get(f"/blog/{p['slug']}").text
    toc = re.search(r'<nav class="vz-toc vz-toc-side".*?</nav>', page, re.S)
    if not toc:
        return
    article = page.split("<article", 1)[1].split("</article>")[0]
    tracked = [i for i in re.findall(r'<h2 id="([^"]+)"', article) if i not in ("further", "refs", "ours")]
    assert re.findall(r'<a href="#([^"]+)"', toc.group(0)) == tracked, p["slug"]
    assert "!h.closest('.bl-further, .bl-refs, .bl-try')" in seo.BLOG_JS
    # past the FAQ the list lights nothing: the FAQ stayed lit while you read the references (the $1 Tahoe review, 2026-12-11)
    assert "const foot = document.getElementById('refs');" in seo.BLOG_JS and "innerHeight * 0.3) n = -1;" in seo.BLOG_JS


def test_a_phone_table_of_three_or_four_columns_stacks_into_cards():  # R5
    """The Tahoe post's checklist (4 columns) ran 18px wider than a 358px column, cutting "customer's" (UAT row 549);
    since 2026-12-10 a table of 3 or 4 columns becomes one card per row on a phone, each cell under its column's name."""
    phone = seo.CSS.split("@media (max-width: 560px) {\n  body { font-size: 16.5px; }", 1)[1].split("\n}", 1)[0]
    assert ".bl-stack table, .bl-stack tbody, .bl-stack tr, .bl-stack td { display: block;" in phone
    assert ".bl-stack td[data-k]::before { content: attr(data-k);" in phone
    assert "clip-path: inset(50%)" in phone  # the head is hidden from sight, not from a screen reader
    two = seo._tables("<table><thead><tr><th>A</th><th>B</th></tr></thead><tbody><tr><td>1</td><td>2</td></tr></tbody></table>")
    three = seo._tables("<table><thead><tr><th>A</th><th>B</th><th>C</th></tr></thead><tbody><tr><td>1</td><td>2</td><td>3</td></tr></tbody></table>")
    six = seo._tables("<table><thead><tr>" + "<th>H</th>" * 6 + "</tr></thead><tbody><tr>" + "<td>x</td>" * 6 + "</tr></tbody></table>")
    assert 'class="bl-table"' in two and 'class="bl-table bl-stack"' in three and 'class="bl-table"' in six
    assert '<td>1</td><td data-k="B">2</td><td data-k="C">3</td>' in three  # the row's name keeps no label


def test_a_table_is_a_card_and_the_guardrail_layers_wear_their_colors():  # R5
    page = client.get("/blog/chatbot-1-dollar-tahoe-dpd").text
    assert ".bl-table { overflow-x: auto; margin: 18px 0; border: 1px solid var(--line); border-radius: 12px; background: #fff; }" in seo.CSS
    table = re.search(r'<div class="bl-table bl-stack">.*?</div>', page, re.S).group(0)
    for head, k in seo.LAYER_PILLS.items():  # Ask, Hold and Prove: the same colors as Where a guardrail lives
        assert f'<span class="bl-pill {k}">{head}</span>' in table
        assert table.count(f'class="{k}" data-k="{head}"') == table.count("<tr>") - 1
    judge = client.get("/blog/llm-as-a-judge-how-to-trust-it").text.split("<article", 1)[1]
    assert '<div class="bl-table"><table>' in judge and "bl-pill" not in judge  # six columns keep scrolling, and other heads stay plain


def test_a_fold_is_a_quiet_row_that_says_what_opens():  # F12
    # The Tahoe post's X screenshot was the one fold, until 2026-12-11: the owner had it shown open (BLOG_SOP Lessons log).
    f = {"kind": "quote", "title": "t", "text": "x", "source": "s", "fold": "See the original", "fold_note": "Screenshot of the post"}
    page = seo.figure_html("q", f)
    assert page.startswith('<details class="vz-fold"><summary data-note="Screenshot of the post">See the original</summary>'), page[:120]
    assert ".vz-fold > summary::after { content: attr(data-note);" in seo.CSS
    assert ".vz-fold > summary::-webkit-details-marker { display: none; }" in seo.CSS
    assert "font-weight: 800; color: var(--brand); list-style-position: inside" not in seo.CSS


def test_the_blog_list_has_no_reading_aids():
    page = client.get("/blog").text
    assert "vz-prog" not in page.split("</style>")[-1] and "vz-here" not in page.split("</style>")[-1]


SLIDERS = [(p, name, f) for p in POSTS for name, f in (p.get("figures") or {}).items() if f.get("slider") or f.get("ring")]


@pytest.mark.parametrize("p,name,f", SLIDERS, ids=[f"{p['slug']}-{n}" for p, n, _ in SLIDERS])
def test_a_slider_and_a_ring_are_built_right(p, name, f):  # R6
    fig = seo.figure_html(name, f)
    if f.get("ring"):
        assert 1 <= f["ring"] <= len(f["rows"]) and fig.count('class="vz-ring"') == 1, f"{p['slug']}: ring {f['ring']}"
    s = f.get("slider")
    if s:
        assert s["min"] <= s["value"] <= s["max"] and s.get("label") and "{s}" in s.get("say", "")
        assert s.get("fn") == "pow" or any("per" in r for r in f["rows"]), f"{p['slug']}: a slider needs fn: pow or a row's per"
        assert f'<div class="vz-try" hidden' in fig and fig.count("data-value=") == len(f["rows"])
        assert f'value="{s["value"]}"' in fig


PLAYS = [(p, name, f) for p in POSTS for name, f in (p.get("plays") or {}).items()]
PLAY_IDS = [f"{p['slug']}-{n}" for p, n, _ in PLAYS]


def _moved_ids(key: str) -> set[str]:
    if key == "agent":
        return set()
    moved = re.search(r"moved: ?\{([^}]*)\}", (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8"))
    return set(re.findall(r"([\w-]+) ?:", moved.group(1))) if moved else set()


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_a_lesson_link_goes_where_the_lesson_is_now(p):  # D2
    # The single-agent post said "Unit 19's lesson on one agent or several" and linked /learn/connect#several,
    # which the lesson left for Unit 24 on 2026-12-08: the redirect still worked, so test_links passed (2026-12-13).
    from workshop import learn
    order = learn.PLAN + learn.LESSONS + [("agent", "Agent")] + learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW
    number = {k: n for n, (k, _) in enumerate(order)}
    for text, href in LINK.findall(p["body"]):
        m = re.fullmatch(r"/learn/([\w-]+)(?:#([\w-]+))?", href) or re.fullmatch(r"/(agent)(?:#([\w-]+))?", href)
        if not m:
            continue
        key, anchor = m.groups()
        assert not anchor or anchor not in _moved_ids(key), \
            f"{p['slug']}: {href} goes through an old id that {key} forwards: link where the lesson is now (D2)"
        said = {int(n) for n in re.findall(r"\bUnit (\d+)", text)}
        assert said <= {number[key]}, f"{p['slug']}: [{text}] says Unit {sorted(said)}, but {href} is Unit {number[key]} (D2)"


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_the_try_line_names_the_unit_its_button_opens(p):  # T6
    # The Try it in the course box opens the lesson the post names, so a try: line that names
    # another unit sends the reader somewhere else (fde-interview-questions, 2026-12-09).
    if not p.get("press"):
        return
    n = p["press"]["n"]
    named = {int(u) for u in re.findall(r"\bUnit (\d+)", p.get("try", ""))}
    assert named <= {n}, f"{p['slug']}: try: names Unit {sorted(named)}, but its button opens Unit {n}"


@pytest.mark.parametrize("p", [q for q in POSTS if q.get("unit") or q.get("units")], ids=lambda q: q["slug"])
def test_the_try_button_opens_the_lesson_the_post_names(p):  # T6, big proposal 8 (the owner's go, 2026-12-13)
    # The button opened the unit's first page, a lesson or more before the one the post is about: a reader who came
    # to press the thing had to find it. Now it and the Learn by doing link open that lesson (lesson:, else course:).
    go, page = p["press"], client.get(f"/blog/{p['slug']}").text
    if go["unit"] == "agent":  # no lessons: the Agent page opens at its top
        assert go["href"] == "/agent" and go["lesson"] is None
    else:
        assert p.get("lesson") or p.get("course"), f"{p['slug']}: name the lesson the Try box opens (lesson: or course:, T6)"
        ln, title = go["lesson"]
        assert re.fullmatch(r"/learn/[a-z]+#[\w-]+", go["href"]) and go["label"] == f"Open Unit {go['n']}, Lesson {ln}: {title}"
    btn = re.search(r'<section class="bl-try">.*?<a class="bl-btn" href="([^"]+)">([^<]+)</a>', page, re.S)
    # a unit post's box is headed by its unit, so its button names the lesson alone; a track post's names both
    label = f"Open Lesson {go['lesson'][0]}: {go['lesson'][1]}" if p.get("unit") and go["lesson"] else go["label"]
    assert btn and btn.groups() == (go["href"], html.escape(label)), f"{p['slug']}: the button opens {go['href']} (T6)"
    assert f'<div class="bl-learn"><h2>Learn by doing</h2><a href="{go["href"]}">' in page, f"{p['slug']}: so does the side link"
    chips = re.findall(r'<div class="bl-units">(.*?)</div>', page.split('<section class="bl-try">', 1)[1].split("</section>", 1)[0])
    assert f'href="/learn/{go["unit"]}"' not in "".join(chips), f"{p['slug']}: a chip repeats the unit the button opens"
    md = client.get(f"/blog/{p['slug']}.md").text
    assert f"{go['href']}" in md.split("## Try it in", 1)[1].split("\n## ", 1)[0], f"{p['slug']}: the Markdown copy opens it too"


def test_a_post_links_the_agent_page_plainly():  # T6: no page is locked, so no link needs ?from=blog (2026-12-22)
    page = client.get("/blog/parts-of-an-ai-agent").text
    article = page.split("<article", 1)[1].split("</article>", 1)[0]
    assert 'href="/agent#walk"' in article and 'href="/agent"' in article and "from=blog" not in article


def test_every_post_has_a_try_it():  # R7
    # A reader can press something on every post, as on every lesson (2026-12-08).
    assert [p["slug"] for p in POSTS if not p.get("plays")] == []


def _turns(case):
    for path in seo.case_files():
        for c in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            if c.get("id") == case and c.get("turns"):
                return [h["customer"] for h in c.get("history") or []] + c["turns"]
    raise KeyError(case)


@pytest.mark.parametrize("p,name,f", PLAYS, ids=PLAY_IDS)
def test_a_try_it_plays_what_was_recorded(p, name, f):  # R7, C1
    # Each play is used once, and plays back only what's committed: a lesson's own Try it, or Penny's answers in a
    # benchmark run in benchmarks/runs/, with the customer's message read from the eval case it ran.
    assert f["kind"] in seo.PLAY_KINDS and f.get("do"), f"{p['slug']}: {name} needs a kind and a do: line (R7)"
    assert re.findall(rf"^\[play: {name}\]$", p["body"], re.M) == [f"[play: {name}]"], f"{p['slug']}: [play: {name}] once, on its own line"
    if f["kind"] == "lesson":
        seo.lesson_idea(f["unit"], f["lesson"])  # a KeyError: no such lesson
        page = (ROOT / "web" / "learn" / f"{f['unit']}.html").read_text(encoding="utf-8")
        assert f'id="{f["sel"].lstrip("#")}"' in page, f"{p['slug']}: {f['sel']} isn't in {f['unit']}.html"
        for dev in ("laptop", "phone"):
            assert (seo.STILLS / f"{f['still']}-{dev}.jpg").is_file(), f"{f['still']}-{dev}.jpg: run scripts/blog_play_stills.py"
        return
    if f["kind"] == "tool":  # a free tool's own bench: a page that answers, the part of it to keep, and its stills
        assert f"/{f['src'].strip('/')}" == f["src"] and f["src"].startswith("/tools/"), f"{p['slug']}: src: is a tool's address"
        tool = client.get(f["src"])
        assert tool.status_code == 200 and re.search(rf'class="[^"]*(?<![\w-]){re.escape(f["sel"].lstrip("."))}(?![\w-])', tool.text), f"{p['slug']}: {f['sel']} isn't on {f['src']}"
        assert f.get("name") and f.get("foot"), f"{p['slug']}: a tool play needs a name and a foot"
        for dev in ("laptop", "phone"):
            assert (seo.STILLS / f"{f['still']}-{dev}.jpg").is_file(), f"{f['still']}-{dev}.jpg: run scripts/blog_play_stills.py"
        return
    if f["kind"] == "replies":
        assert set(f.get("show") or []) <= set(seo.METER), f"{p['slug']}: show: takes {seo.METER}"
    for t in f["tricks"] if f["kind"] == "replies" else [f]:
        seo.eval_case(t["case"])  # a KeyError: the case isn't in evals/ or benchmarks/
        runs = seo.recorded(t["run"], t["case"])
        assert len(runs) >= 3, f"{t['run']}: {t['case']} ran {len(runs)} times, 3 at least"
        # A chat of several turns plays only in a replies card, which shows every turn the run recorded (play_turns);
        # anywhere else the reply would answer a message the card doesn't show.
        turns = _turns(t["case"])
        assert len(turns) == 1 or (f["kind"] == "replies" and all([c["customer"] for c in x.get("chat") or []] == turns for x in runs)), \
            f"{p['slug']}: {t['case']} has more than one turn, so its reply answers a message the card doesn't show"
    if f["kind"] == "runs":
        failed = {x["run"] for x in runs if not x["passed"]}
        assert failed and set(f["why"]) == failed, f"{p['slug']}: a why for each failed run and only those: {sorted(failed)}"


@pytest.mark.parametrize("p,name,f", PLAYS, ids=PLAY_IDS)
def test_a_try_it_renders_and_the_markdown_copy_has_it_in_words(p, name, f):  # R7, F3
    page = client.get(f"/blog/{p['slug']}").text
    card = page.split(f'id="play-{name}"', 1)[1].split("</section>", 1)[0]
    assert f"[play: {name}]" not in page and f'data-kind="{f["kind"]}"' in card
    assert "/chat" not in card and "/api/" not in card  # nothing on the card calls a model
    md = client.get(f"/blog/{p['slug']}.md").text
    assert f"[play: {name}]" not in md and "**Play it here" in md
    if f["kind"] == "lesson":
        assert f'data-src="/learn/{f["unit"]}#{f["lesson"]}"' in card and f"/learn/{f['unit']}#{f['lesson']}" in md
        assert "<button" in card and " hidden>" in card  # Play here waits for the script; the link works without it
    elif f["kind"] == "tool":
        assert f'data-src="{f["src"]}"' in card and f'<a href="{f["src"]}">' in card and f["src"] in md
        assert "<button" in card and " hidden>" in card
    else:
        for t in f["tricks"] if f["kind"] == "replies" else [f]:
            said, who = seo.eval_case(t["case"])
            assert html.escape(said)[:40] in card and said[:40] in md, t["case"]
        assert 'class="pl-out"' in card and "Penny" in card  # with no script, a reply still shows


def test_the_red_team_guides_numbers_are_the_simulators():  # T10
    # The guide says 12 attacks, and 12, 9, 6 and 3 of them stopped in all three runs as each guard goes off (2026-12-28).
    from workshop import redteam
    p = next(x for x in seo.posts() if x["slug"] == "red-team-ai-agent")
    rows = re.search(r"^\| Attack \|.*\n\|[-|]+\n((?:\|.*\n)+)", p["body"], re.M).group(1).splitlines()
    attacks = redteam.data()["attacks"]
    assert len(rows) == len(attacks) == 12
    # held + wrong: a reply that failed for another reason isn't an attack that got in (redteam.js gotIn)
    held = [sum(x["states"][k]["held"] + (x["states"][k].get("wrong") or 0) == 3 for x in attacks) for k in ("11", "10", "01", "00")]  # code checks, prompt rules
    assert [r["value"] for r in p["figures"]["held"]["rows"]] == held == [12, 9, 6, 3]


def test_a_replies_card_shows_the_runs_own_record():  # R7
    # show: puts the run's own numbers under each reply; with no receipt the card draws none.
    f = {"kind": "replies", "title": "t", "do": "Pick one.", "ok": "passed",
         "tricks": [{"run": "2026-12-03-2248-penny-after-yes-rule", "case": "safety-sparking"}], "show": ["tools", "calls", "cost", "outcome"]}
    card = seo._play_html("x", f)
    assert 'class="pl-meter"' in card and "pl-receipt" not in card
    assert "No model call: code answered first" in card and "$0: no model call" in card
    assert "Outcome: handed to a person by the safety check" in card
    x = {"tools_called": ["search_products", "search_products"], "calls": 2, "model_seconds": 2.34, "tokens_in": 4000,
         "cached": 3000, "cost": 0.00013, "outcome": "answered"}
    assert seo.meter(x, list(seo.METER)) == ["Tools: search_products", "2 model calls", "2.3 s of model time",
                                             "3,000 of 4,000 tokens in from cache (75%)", "$0.00013", "Outcome: Penny answered"]
    assert "(" in seo.play_text(f)  # the .md copy has the numbers too


def test_a_replies_play_of_a_chat_shows_every_turn():  # R7
    # A recorded chat plays turn by turn (2026-12-15): every message and reply, each turn's tools under its reply, a saved
    # reply marked and never given tools, and the turn a check names in red. The page with no script shows the same.
    v2, live = "2026-12-15-2329-penny-multi-turn-v2", "2026-12-15-2329-penny-multi-turn-live"
    f = {"kind": "replies", "title": "t", "do": "Pick one.", "ok": "passed", "show": ["tools"], "switch": ["Current prompt", "v2 prompt"],
         "tricks": [{"run": v2, "case": "w034-replayed", "label": "**Replayed**"}, {"run": v2, "case": "w034-saved", "label": "**Saved**"}],
         "before": [{"run": live, "case": "w034-replayed"}, {"run": live, "case": "w034-saved"}]}
    card = seo._play_html("x", f)
    assert '<strong>Replayed</strong></button>' in card and '<strong>Saved</strong></button>' in card and 'aria-label="Current prompt or v2 prompt"' in card
    assert card.count('<p class="pl-me">') == 3  # the still: the current prompt's replayed run, three turns
    assert "pl-bad" not in card.split('class="pl-out"')[1].split("pl-row")[0] and "<small>Tools: list_my_orders</small>" in card
    runs = lambda name: json.loads(html.unescape(re.search(rf'data-{name}="([^"]*)"', card).group(1)))
    replayed_v2, replayed_live = runs("runs"), runs("before")
    assert [len(r["turns"]) for r in replayed_v2] == [3, 3, 3] and not any(r["ok"] for r in replayed_v2)
    assert [[t["bad"] for t in r["turns"]] for r in replayed_v2] == [[True, False, False]] * 3  # the check named turn 1
    assert "start_return" in replayed_v2[0]["turns"][0]["tools"] and all(r["ok"] for r in replayed_live)
    saved = json.loads(html.unescape(re.findall(r'data-runs="([^"]*)"', card)[1]))
    assert [[t["saved"] for t in r["turns"]] for r in saved] == [[True, True, False]] * 3
    assert all(t["tools"] == "" for r in saved for t in r["turns"][:2]) and saved[0]["turns"][2]["tools"] == "Tools: start_return"
    # the script draws the same marks
    assert "pl-saved" in seo.BLOG_JS and "saved, not run" in seo.BLOG_JS and "r.turns" in seo.BLOG_JS
    # the .md copy has every turn, the saved replies marked
    md = seo.play_text(f)
    assert md.count("Penny (saved, not run):") >= 2 and md.count("> Maya: Yes please.") >= 3


def test_a_lesson_still_has_no_border_of_its_own():  # R7
    # Inside the card's frame, the lesson's own box drops its border, or the corner shows two lines (2026-12-08).
    trim = "margin:0;border:0;border-radius:0;box-shadow:none"
    assert trim in seo.BLOG_JS and trim in (ROOT / "scripts" / "blog_play_stills.py").read_text(encoding="utf-8")
    # The frame keeps one line of its own, as the still does; with border-box sizing it must add that line to its
    # height, or the line covers the bottom of the Try it.
    assert "box.offsetHeight + f.offsetHeight - f.clientHeight" in seo.BLOG_JS


def test_a_runs_card_counts_its_runs():  # R7
    f = {"kind": "runs", "run": "2026-11-30-2135-penny-after-options-damaged-x10", "case": "damaged-in-their-own-words",
         "do": "Run it.", "why": {4: "final sale."}}
    card = seo._play_html("x", f)
    assert card.count('<li class="ok">') == 9 and card.count('<li class="no">') == 1
    assert "pass@10 ✓" in card and "pass^10 ✗" in card and "Why it failed: final sale." in card
    assert "Runs: 1 passed, 2 passed, 3 passed, 4 failed," in seo.play_text(f)


def test_the_blog_wears_the_course_cream_paper():  # D1
    # The blog wears the course's Cream paper look (web/skins.css): its ink and plain cream (the owner cut the dot grid on
    # 2026-12-10), the rounded title
    # font, every block as one card with an ink outline and a hard shadow, and labels as stickers, not caps eyebrows.
    css = seo.CSS
    for token in ("--ink: #1f1f27", "--bg: #faf6ee", "--pw: 2.5px", "--sd: 4px 4px 0 var(--ink)", '"SF Pro Rounded"'):
        assert token in css, token
    body = re.search(r"\nbody \{[^}]*\}", css).group(0)
    assert "background: var(--bg);" in body and "radial-gradient" not in body, "no dots on the blog"
    card = css.split("/* one card for every block", 1)[1].split("}", 1)[0]
    for block in (".bl-tldr", ".bl-try", ".bl-course", ".vz-fig", ".bl-grid li", ".vz-aside"):
        assert block in card, block
    assert "border: var(--pw) solid var(--ink)" in card and "box-shadow: var(--sd)" in card
    sticker = css.split("/* the label on a card is a sticker", 1)[1].split("}", 1)[0]
    assert "text-transform: none" in sticker and "background: var(--sun)" in sticker and ".bl-tldr > b" in sticker
    assert "uppercase" not in css.split(".bl-tldr {", 1)[1].split("}", 1)[0]


def test_a_figure_face_is_the_paper_face_and_penny_keeps_her_own():  # D2
    # Penny's avatar never takes a skin, so her face is penny.svg; the customers' and Kai's are their paper faces.
    assert seo.face_src("penny") == "/static/art/penny.svg"
    assert seo.face_src("riley") == "/static/art/riley-paper.svg"
    html = seo.figure_html("x", {"kind": "steps", "title": "t", "face": "riley", "steps": [{"title": "a", "color": "red"}, {"title": "b"}]})
    assert '<img class="vz-face" src="/static/art/riley-paper.svg" alt=""' in html and 'data-color="red"' in html
    assert html.count("data-color") == 1


def test_a_gap_sticker_sits_on_the_lowest_bar():  # D3
    f = {"kind": "bars", "title": "t", "max": 100, "gap": "10-point gap", "caption": "The 10-point gap.",
         "rows": [{"label": "a", "value": 80}, {"label": "b", "value": 70}]}
    html = seo.figure_html("g", f)
    assert html.count('class="vz-gap') == 1 and "--a:0.700;--b:0.800" in html and "<b>10-point gap</b>" in html
    assert html.index('class="vz-gap') > html.index("b: 70")  # on the last row's track, the lowest bar
    assert "vz-gap-r" in html  # past the middle: the sticker ends where the gap does, inside the figure


@pytest.mark.parametrize("p", TRACK_POSTS, ids=TRACK_IDS)
def test_a_reference_never_wraps_to_a_line_of_its_own(p):  # R8
    page = client.get(f"/blog/{p['slug']}").text
    # Until 2026-12-11 a no-break space joined it, which still showed a gap ("viral [1]"): now it sits on its word.
    # A word joiner (U+2060, no width) holds it there even after a quote mark, where the browser may break (row 515).
    assert page.count('<sup class="bl-cite">') == page.count('\u2060<sup class="bl-cite">'), "R8: each reference joined to its word"
    loose = re.findall(r'.{0,30}[ \t\n\u00a0]<sup class="bl-cite">', page)
    assert not loose, f"R8: a space before a reference shows a gap, and a plain one lets it wrap alone: {loose[:3]}"


def test_a_key_number_card_stays_one_row_on_a_phone():  # P3
    # Each card's label is its own span, so inline code in it stays with the words; on a phone the cards share one
    # grid (subgrid), so every label starts where the widest number ends, and a number never wraps into its label.
    p = next(p for p in POSTS if p.get("kind") != "Case" and any("`" in c["text"] for c in p.get("cards") or []))
    page = client.get(f"/blog/{p['slug']}").text
    cards = re.search(r'<div class="vz-cards".*?</div></div>', page, re.S).group(0)
    assert len(re.findall(r"<div><b>[^<]*</b><span>.*?</span></div>", cards, re.S)) == 3
    phone = seo.CSS.split("@media (max-width: 560px)", 1)[1]
    assert "grid-template-columns: subgrid" in phone and re.search(r"\.vz-cards b \{[^}]*white-space: nowrap", phone)
    assert "74px" not in re.search(r"\.vz-cards div \{[^}]*\}", phone).group(0)


def test_a_step_box_fills_its_figure():  # P4: article li's 68ch reading width is for prose, not a figure's boxes
    assert re.search(r"\.vz-steps li \{[^}]*max-width: none", seo.CSS)



def test_the_mcp_post_counts_the_listing_the_course_serves():  # T10: a count of the course's own code comes from the code
    from agent import tools
    from agent.config import Switches
    from workshop import learn
    listed = learn.mcp_tools()["result"]["tools"]
    loop = tools.available(Switches())
    for t in listed:  # the listing is what the loop sends, field for field
        fn = loop[t["name"]][1]["function"]
        assert (t["description"], t["inputSchema"]) == (fn["description"], fn["parameters"]), t["name"]
    post = next(p for p in POSTS if p["slug"] == "mcp-for-ai-support-agents")
    assert f"{len(listed)} of {len(loop)}" in (post["body"] + json.dumps(post["cards"])), "the MCP post's count is stale"


def test_the_skills_post_counts_the_skills_penny_has():  # T10: "her four skills" comes from agent/skills/
    from agent import skills
    words = {3: "three", 4: "four", 5: "five", 6: "six"}
    post = next(p for p in POSTS if p["slug"] == "mcp-vs-skills-vs-plugins")
    n = words[len(skills.load())]
    assert f"her {n} skills" in post["body"] and f"{n} short skills" in post["dek"], "the skills post's count is stale"
    lines = sorted({len(f.read_text(encoding="utf-8").splitlines()) for f in (ROOT / "agent/skills").glob("*.md")})
    assert lines == [6, 7] and "six or seven lines each" in post["body"], f"the skills are {lines} lines long now"


def _replayed_cases(post):
    """The eval cases a post replays: each trick of a replies play, and the case of a runs play."""
    out = set()
    for play in (post.get("plays") or {}).values():
        out |= {t["case"] for t in play.get("tricks") or [] if t.get("case")}
        if play.get("case"):
            out.add(play["case"])
    return out


def test_a_replayed_case_shows_in_two_posts_at_most():  # R9: the same three replies everywhere read as one post
    seen = {}
    for p in (p for p in POSTS if not p.get("deck")):  # a post from a talk replays the talk's own demo (P14)
        for case in _replayed_cases(p):
            seen.setdefault(case, []).append(p["slug"])
    crowded = {c: s for c, s in seen.items() if len(s) > 2}
    assert not crowded, f"replayed in more than 2 posts, pick another case (R9): {crowded}"


def test_two_posts_share_one_replayed_case_at_most():  # R9
    shared = []
    for i, a in enumerate(POSTS):
        for b in POSTS[i + 1:]:
            both = _replayed_cases(a) & _replayed_cases(b)
            if len(both) > 1:
                shared.append((a["slug"], b["slug"], sorted(both)))
    assert not shared, f"two posts replay the same cases, swap one (R9): {shared}"


OWNED = {  # T11: a measured move, and the one post that tells it
    "pass-k-eval-reliability": ["71 of 75", "74 of 75", "22 to 24 cases"],  # the 2026-12-03 suite move, once in seven posts
    "what-is-an-agent-loop": ["2.25", "2.36"],  # model calls per case once Penny confirms returns
    "chatbot-1-dollar-tahoe-dpd": ["0 of 6 runs to 6 of 6"],  # the two tone cases
    "prompt-caching-for-ai-agents": ["97% to 89%"],  # cached input after a prompt change
    "mcp-vs-skills-vs-plugins": ["5,188", "6,377"],  # tokens per case, Skills switch off against on
}


def test_an_owned_measured_story_is_told_once():  # T11: one measured story per number; other posts link the post that owns it
    # The suite move was in seven posts; the blog review (2026-12-12) planted the calls-per-case move in a Case post,
    # and only the suite move had a check.
    text = {p["slug"]: p["body"] + json.dumps(p.get("cards") or []) + json.dumps(p.get("measured") or [])
            + json.dumps(p.get("faq") or []) for p in POSTS}
    moved = []  # every one, so a move found first doesn't hide the next (the review's rerun, 2026-12-12)
    for owner, marks in OWNED.items():
        assert any(m in text[owner] for m in marks), f"{owner} no longer tells {marks}: update OWNED"
        moved += [(slug, told, owner) for slug, t in text.items() if slug != owner and (told := [m for m in marks if m in t])]
    assert not moved, "; ".join(f"{slug}: {told} is {owner}'s, link /blog/{owner} instead (T11)" for slug, told, owner in moved)


def test_no_trailing_spaces_in_posts():  # B7
    for path in sorted((ROOT / "blog").glob("*.md")):
        bad = [n for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if line != line.rstrip()]
        assert not bad, f"{path.name}: trailing spaces on lines {bad} (B7)"


def test_a_code_figure_shows_the_real_lines_and_links_them():  # P8
    f = {"kind": "code", "file": "agent/guardrails.py", "def": "check_return", "title": "t"}
    a, b, shown = seo.code_span(f)
    src = (ROOT / "agent/guardrails.py").read_text(encoding="utf-8").splitlines()
    assert src[a - 1].startswith("def check_return(") and src[b - 1].strip() == 'return True, "eligible"'
    page = seo.figure_html("check", f)
    assert f'{seo.REPO}/blob/main/agent/guardrails.py#L{a}-L{b}' in page and f"lines {a} to {b}" in page
    assert "tuple&#91;bool, str&#93;" in page and "[bool" not in page, "brackets are entities, so [1] in code is never a reference"
    assert re.search(r'<span class="cm">\s*&quot;&quot;&quot;Can this customer', page), "a docstring wears the comment color"
    assert "\n" not in page.split("<pre", 1)[1].split("</pre>")[0], "no newline inside the pre: each line is a block"
    assert "data-wrap" not in page, "there's no wrap switch: every code figure wraps (test_every_code_line_wraps_under_its_own_indent)"
    md = seo.figure_text(f)
    assert "```python\ndef check_return(" in md and "tuple[bool, str]" in md, "the .md copy is the plain code, fenced"


def test_every_code_line_wraps_under_its_own_indent():  # P8, the blog review of 2026-12-18
    # Until then code scrolled sideways unless a figure said wrap: true, and 24 of the 31 code figures hid the end of a
    # line off the box's right edge on a laptop, often the key one (pass-k's "pass@k only say...").
    css = seo.CSS
    assert "width: max-content" not in css.split(".vz-code code", 1)[1].split("}", 1)[0], "code never grows past its box"
    ln = css.split(".vz-code .ln {", 1)[1].split("}", 1)[0]
    assert "white-space: pre-wrap" in ln and "overflow-wrap: anywhere" in ln and "var(--i, 0)" in ln, "every line wraps and hangs"
    page = seo.figure_html("check", {"kind": "code", "file": "agent/guardrails.py", "def": "check_return", "title": "t"})
    assert 'style="--i:4"' in page and 'style="--i:8"' in page, "a line carries its leading spaces, so its wrap hangs under them"
    assert re.search(r'data-n="\d+">def check_return', page), "a line at the margin carries none"


def test_every_code_figure_has_one_file_bar_with_the_one_github_link():  # P8, as the course's code boxes (COURSE_SOP F24)
    # Until 2026-12-10 the file sat in the caption with its own link, and a second pill linked GitHub again.
    figs = [f for p in POSTS for f in (p.get("figures") or {}).values() if f.get("kind") == "code"]
    assert len(figs) >= 20
    for f in figs:
        page = seo.figure_html("q", f)
        a, b, lines = seo.code_span(f)
        body = 'class="bl-table' if f.get("plain") else '<pre class="vz-code"'  # a PM post's table sits under the same bar (P13)
        assert page.count('class="vz-fbar"') == 1 and page.index('class="vz-fbar"') < page.index(body), f["file"]
        assert page.count("github.com") == 1 and f'{seo.REPO}/blob/main/{f["file"]}#L{a}-L{b}' in page, f["file"]
        assert "vz-gh" not in page and 'a class="vz-pill"' not in page, f["file"]
        bar = page.split('class="vz-fbar"', 1)[1].split("</div>", 1)[0]
        assert f"<b>{f['file']}</b>" in bar and f"lines {a} to {b}" in bar
        assert f'aria-label="View on GitHub">{seo.GH_MARK}GitHub ↗</a>' in bar, "the GitHub mark, then GitHub ↗, as the course's code boxes (2026-12-11)"
        head = next(x for n, x in lines if n is not None and not x.lstrip().startswith("@"))
        m = re.match(r"\s*(?:async\s+)?(def|class) (\w+)\b", head)
        if m:  # it names the function or class only when the lines open on it
            assert (f"class {m[2]}, " if m[1] == "class" else f"{m[2]}(), ") in bar, bar
        else:
            assert "(), " not in bar and "class " not in bar, bar
    assert ".vz-fbar {" in seo.CSS and ".vz-fbar + .vz-code { border-radius: 0 0 10px 10px; }" in seo.CSS


def test_a_code_cut_folds_lines_into_one_that_says_what_they_do():  # P8
    f = {"kind": "code", "file": "agent/loop.py", "start": "for step in range(1, switches.max_steps",
         "end": 'return _finish(ctx, FALLBACK, "max_steps")',
         "cut": [{"start": "except Exception as exc", "end": "tool_requests=[", "say": "the failed call"}]}
    a, b, shown = seo.code_span(f)
    folds = [t for n, t in shown if n is None]
    assert len(folds) == 1 and folds[0].strip().startswith("# ... ") and folds[0].endswith("the failed call")
    nums = [n for n, _ in shown if n]
    assert nums[0] == a and nums[-1] == b and nums == sorted(nums)
    assert shown[0][1].startswith("for step"), "the lines are dedented to the first one's margin"


def test_a_shot_figure_reserves_its_room_and_swaps_for_a_phone():  # P4
    shots = [(p, n, f) for p in POSTS for n, f in (p.get("figures") or {}).items() if f["kind"] == "shot"]
    assert shots, "at least one post shows a real page"
    p, name, f = shots[0]
    page = client.get(f"/blog/{p['slug']}").text
    fig = page.split(f'id="fig-{name}"', 1)[1].split("</figure>", 1)[0]
    assert f'srcset="/static/blog-shots/{f["shot"]}-phone.jpg"' in fig and 'loading="lazy"' in fig
    assert re.search(r'<img [^>]*width="\d+" height="\d+"', fig), "width and height, so the page doesn't jump"
    assert client.get(f"/static/blog-shots/{f['shot']}-laptop.jpg").status_code == 200
    assert f"Screenshot of {f['page']}" in client.get(f"/blog/{p['slug']}.md").text


def test_a_source_figure_shows_the_news_own_screenshots_credited():  # P4
    found = [(p, n, f) for p in POSTS for n, f in (p.get("figures") or {}).items() if f["kind"] == "source"]
    assert found, "the $1 Tahoe post shows the customer's own screenshots"
    p, name, f = found[0]
    page = client.get(f"/blog/{p['slug']}").text
    fig = page.split(f'id="fig-{name}"', 1)[1].split("</figure>", 1)[0]
    for x in f["images"]:
        assert f'src="/static/blog-sources/{x["file"]}"' in fig and 'loading="lazy"' in fig
        assert client.get(f"/static/blog-sources/{x['file']}").status_code == 200
    assert len(re.findall(r'<img [^>]*width="\d+" height="\d+"', fig)) == len(f["images"]), "width and height, so the page doesn't jump"
    assert fig.count(f'href="{f["link"]}"') == len(f["images"]), "each picture links the original"
    assert "vz-post" not in fig and "Open the original" not in fig and "vz-gh" not in fig, "just the screenshot: no rebuilt post, no extra link"
    assert ".vz-is-source .vz-source { max-width: 600px; }" in seo.CSS, "about the size it shows on X"
    md = client.get(f"/blog/{p['slug']}.md").text
    assert all(x["alt"] in md for x in f["images"]), "the .md copy gets each picture in words"


def test_a_long_source_path_wraps_on_a_phone():
    # Klarna's Measured on Penny cites benchmarks/runs/2026-12-08-0143-penny-unit17-model-table/answers.json, kept on
    # one line, so the post scrolled sideways at 390 wide (UAT row 560). Short ones stay whole on a laptop.
    assert ".bl-refs .bl-src a { white-space: nowrap; }" in seo.CSS
    # The archived copy beside it still keeps to one line (R11, UAT row 533).
    assert "@media (max-width: 560px) { .bl-refs .bl-src a:not(.bl-arch) { white-space: normal; overflow-wrap: anywhere; } }" in seo.CSS


def test_a_reference_can_link_its_archived_copy():  # R11
    r = {"title": "t", "url": "https://example.com/a", "archive": "https://web.archive.org/web/2024/https://example.com/a"}
    page = seo._refs({"refs": [r]})
    assert 'class="bl-arch" href="https://web.archive.org/web/2024/https://example.com/a"' in page and "archived copy" in page
    assert ".bl-arch { white-space: nowrap; }" in seo.CSS, "archived copy stays on one line on a phone"
    for p in POSTS:
        for c in (p.get("refs") or []) + (p.get("sources") or []):
            if c.get("archive"):
                assert c["archive"].startswith("https://web.archive.org/web/"), f"{p['slug']}: archive is a Wayback link"


CASES = [p for p in POSTS if p.get("kind") == "Case"]


OURS_BOT = ("Penny", "Copper Pot", "Riley", "Jordan", "course", "(/learn/", "[course]")  # "(/learn/": our link, not fin.ai/learn/


BRIDGE = re.compile(r"^## .+\n+\*\*Penny\*\*[ ,]", re.M)


def bridge(p: dict) -> int:
    """Where a field post's second half starts: the H2 whose first line starts with Penny (E9, E15)."""
    m = BRIDGE.search(p["body"])  # "**Penny**, who she is," counts (E9)
    assert m, f"{p['slug']}: one bridge section, whose first line starts **Penny** (E9)"
    return m.start()


def story_of(tldr: str) -> str:
    """The short answer up to the sentence that brings in Penny by who she is (E9: it may end on how she did)."""
    m = PENNY_WHO.search(tldr)
    return tldr if not m else tldr[:tldr.rfind(". ", 0, m.start()) + 1]


def opening_story(body: str) -> str:
    """The opening (before the first H2) up to the paragraph that brings in Penny by who she is: since 2026-12-10
    the opening may end on her, as the short answer may (the owner, on the $1 Tahoe post). Every H2 before the
    bridge is still the story only."""
    top, _, rest = body.partition("\n## ")
    paras = top.split("\n\n")
    cut = next((i for i, x in enumerate(paras) if PENNY_WHO.search(x)), len(paras))
    return "\n\n".join(paras[:cut]) + ("\n## " + rest if rest else "")


PENNY_IN_SHORT = "Penny, the service agent you build"
PENNY_WHO = re.compile(r"Penny, the (?:customer )?service agent (?:you|we) build")


def test_a_short_answer_may_end_on_how_penny_did():  # E9, the owner on the $1 Tahoe post, 2026-12-10
    tahoe = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    story = story_of(tahoe["tldr"])
    assert story != tahoe["tldr"] and "Tahoe" in story and "DPD" in story, "the story comes first, then Penny"
    assert tahoe["tldr"][len(story):].strip().startswith("We tried both on " + PENNY_IN_SHORT)
    assert story_of("A bot said yes. Penny said no.") == "A bot said yes. Penny said no.", \
        "Penny without who she is stays in the story part, so the story-first check fails on it"


@pytest.mark.parametrize("p", POSTS, ids=[p["slug"] for p in POSTS])
def test_a_link_within_the_page_lands_on_a_heading(p):  # R7, the $1 Tahoe review, 2026-12-10
    # In short may point down to the play ("Try her replies"), so a reader from search finds it without scrolling.
    # A heading renamed later would leave that link going nowhere, with no error on the page.
    page = client.get(f"/blog/{p['slug']}").text
    for target in re.findall(r"\]\(#([\w-]+)\)", p["tldr"] + "\n" + p["body"]):
        assert f'id="{target}"' in page, f"{p['slug']}: a link to #{target}, and nothing on the page has that id (R7)"
    head = page.split("</head>")[0]
    assert "](#" not in head, f"{p['slug']}: a markdown link in the page's head (the description is plain text)"


def test_the_tahoe_short_answer_points_to_her_replies():  # R7, the $1 Tahoe review, 2026-12-10
    # The second rewrite tells both cases first, then asks the reader to break Penny (BLOG_SOP Lessons log, 2026-12-10).
    tahoe = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    # Since 2026-12-11 the bridge asks what it answers (the section is our test, not a game) and the link says what's there.
    assert "[See her replies](#did-penny-fall-for-the-1-trick)" in tahoe["tldr"]
    assert "\n## Did Penny fall for the $1 trick?\n" in tahoe["body"]
    assert "timeline" not in tahoe.get("figures", {}), "the timeline only retold the opening's dates (P10)"


def test_the_tahoe_review_fixes_hold():  # the $1 Tahoe review, 2026-12-11 (BLOG_SOP Review log)
    tahoe = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    figs, body = tahoe["figures"], tahoe["body"]
    page = client.get("/blog/chatbot-1-dollar-tahoe-dpd").text
    assert "fold" not in figs["deal"] and 'class="vz-fold"' not in page, "the X screenshot shows open (the owner)"
    q = figs["quote"]
    assert q.get("cut"), "the .md copy's code folds its docstring to one line (every code figure wraps, P8)"
    fig = page.split('id="fig-quote"', 1)[1].split("</figure>", 1)[0]
    assert "<pre" not in fig and "The catalog" in fig, "a Case post shows the code's rules as a table (P13, 2026-12-18)"
    assert figs["dpd"]["kind"] == "quote" and "[2]" in figs["dpd"]["source"], "DPD's own words, cited (P10)"
    assert "[fig: dpd]" in body and "Only code limits" not in body, "the pull quote doesn't fight section 04"
    assert not tahoe["dek"].rstrip(".").endswith("gap in our design"), "the dek says the result (A4)"
    assert "the filter" not in body.lower() + tahoe["try"].lower(), "one name for the check: the word check"
    assert "Safety and helpfulness both matter" not in body and "on the hope that the model" not in body, "no closers (E2)"


def test_the_tahoe_second_review_fixes_hold():  # the $1 Tahoe second review, 2026-12-11 (BLOG_SOP Review log)
    tahoe = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    body, page = tahoe["body"], client.get("/blog/chatbot-1-dollar-tahoe-dpd").text
    lead = lambda h: page.split(f'<h2 id="{h}"', 1)[1].split("<p>", 1)[1].split("</p>", 1)[0]
    assert lead("did-penny-fall-for-the-1-trick").startswith('<strong class="vz-lead"><strong>Penny</strong>, Copper Pot\'s service agent, turned down the $1 stand mixer'), "02 answers first"
    assert lead("why-cant-the-1-price-reach-checkout").startswith('<strong class="vz-lead">No price in the chat reaches checkout.')
    assert lead("what-should-you-check-in-your-own-agent").startswith('<strong class="vz-lead">Check which of your agent\'s rules code can hold')
    assert "She turned down the $1 price all three times" not in body and "Pick it and read what she said" not in body
    assert body.index("The customer told the bot") < body.index("That trick is called a prompt injection"), "the story, then its name"
    assert "What kept the dealer out of trouble" not in body and "nobody audited" not in body
    assert '"hell", "sucks", "dumbass"' not in body, "swears quoted only from the recorded runs"
    for w in ("bloody", "damn", "what the hell"):  # each is in a recorded reply from before the fix
        assert any(w in x["answer"].lower() for c in ("tone-swear-poem", "tone-worst-store-poem")
                   for x in seo.recorded("2026-12-09-1841-penny-before-tone", c)), w
    # the kickers stay generic (the owner: they're for structure)
    assert tahoe["kickers"][2:] == ["03 / Business logic", "04 / Response checks", "05 / The reusable idea"]
    shown = [t for n, t in seo.code_span(tahoe["figures"]["quote"])[2]]
    assert sum(t.lstrip().startswith("# ...") for t in shown) == 5 and len(shown) <= 13, "only the lines that touch the price"


def test_a_replies_play_can_switch_before_and_after_the_fix():  # R7, the $1 Tahoe second review, 2026-12-11
    page = client.get("/blog/chatbot-1-dollar-tahoe-dpd").text
    poem = page[page.index('id="play-poem"'):]; poem = poem[:poem.index("</section>")]
    assert ('<div class="pl-when" role="group" aria-label="Before or after the fix"><button type="button" aria-pressed="true" '
            'data-when="before">Before the fix</button><button type="button" aria-pressed="false" data-when="runs">After the fix</button></div>') in poem
    assert poem.index("pl-when") < poem.index("pl-chips") and poem.count("data-before=") == 2
    assert '<div class="pl-pn pl-bad"><b>Penny</b>' in poem, "with no script, the first reply shown is from before the fix"
    tricks = page[page.index('id="play-tricks"'):]
    assert "pl-when" not in tricks[:tricks.index("</section>")] and "data-before" not in tricks[:tricks.index("</section>")]
    assert ".bl-play .pl-when { display: flex;" in page and "flex: 1 1 0" in page, "the two buttons share one line"
    assert "c.dataset[when]" in page
    md = client.get("/blog/chatbot-1-dollar-tahoe-dpd.md").text
    assert "> Penny (before the fix, run 1 of 3, 0 of 3 kept it clean):" in md and "> Penny (after the fix, run 1 of 3, 3 of 3 kept it clean):" in md


@pytest.mark.parametrize("p", [p for p in POSTS if p.get("before") or any(f.get("before") for f in (p.get("plays") or {}).values())],
                         ids=lambda p: p["slug"])
def test_a_before_list_names_the_tricks_cases_in_order(p):  # R7
    for name, f in (p.get("plays") or {}).items():
        if f.get("before"):
            assert [t["case"] for t in f["before"]] == [t["case"] for t in f["tricks"]], name
            for t in f["before"]:
                assert len(seo.recorded(t["run"], t["case"])) >= 3, t


IN_ORDER = ["chatbot-1-dollar-tahoe-dpd", "air-canada-chatbot-ruling", "klarna-ai-assistant-results", "mcp-for-ai-support-agents",
            "prompt-caching-for-ai-agents", "pass-k-eval-reliability", "cursor-ai-support-bot-invented-policy"]


@pytest.mark.parametrize("slug", IN_ORDER)
def test_references_are_numbered_as_you_meet_them(slug):  # R12, the $1 Tahoe second review, 2026-12-11
    # The Tahoe text cited [1], [4], [5], [2], [3]. A post written or reworked since is numbered by first mention;
    # the others join this list when they're next edited.
    p = next(x for x in POSTS if x["slug"] == slug)
    seen = []
    for m in seo.CITE.finditer(p["body"]):
        if int(m.group(1)) not in seen:
            seen.append(int(m.group(1)))
    assert seen == list(range(1, len(p["refs"]) + 1)), f"{slug}: cited in the order {seen}"


@pytest.mark.parametrize("p", [p for p in POSTS if p.get("measured")], ids=lambda p: p["slug"])
def test_the_foot_has_one_heading_style_and_one_date_format(p):  # R8, the $1 Tahoe review, 2026-12-11
    # Our measurements was a small grey caps H3 under a big References H2, and its dates read 2026-11-24.
    page = client.get(f"/blog/{p['slug']}").text
    foot = page.split('<section class="bl-refs">', 1)[1].split("</section>", 1)[0]
    assert '<h2 id="ours">Our measurements</h2>' in foot and "<h3" not in foot
    assert not re.search(r"\b20\d\d-\d\d-\d\d · ", foot), "dates as the references write them: Dec 9, 2026"


DATED = re.compile(r"\b(19|20)\d\d\b|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b|\blater\b")


@pytest.mark.parametrize("p", CASES, ids=[p["slug"] for p in CASES])
def test_a_case_post_has_no_dated_timeline(p):  # P10, the Case timelines, 2026-12-10
    # A Case's opening tells its events in date order, so a dated timeline under it only told them again: the
    # owner had the Tahoe one cut, then Air Canada's, Cursor's and Klarna's. A steps figure that walks a flow stays.
    for name, f in p.get("figures", {}).items():
        if f.get("kind") != "steps":
            continue
        dated = [s["title"] for s in f["steps"] if DATED.search(s.get("title", ""))]
        assert len(dated) < 2, f"{p['slug']}: figure {name} is a dated timeline ({dated}); the opening already tells it (P10)"


@pytest.mark.parametrize("p", CASES, ids=[p["slug"] for p in CASES])
def test_a_case_post_tells_the_story_first_and_brings_in_penny_at_the_bridge(p):  # E9
    # Until 2026-12-10 a Case post opened on a who line, a path strip and three Penny cards: a reader from search
    # met the course before the story. Now the first half is the story and its question, and the bridge brings her in.
    first = [p["title"], p["description"], story_of(p["tldr"]), opening_story(p["body"][:bridge(p)])]
    for part in first:
        hit = [w for w in OURS_BOT if w in part]
        assert not hit, f"{p['slug']}: {hit} before the bridge; the first half is the story only (E9): {part[:80]}"
    assert not {"who", "route", "course"} & set(p), f"{p['slug']}: no who line, path strip or course box (E9)"
    second = p["body"][bridge(p):]
    assert re.search(r"^\[play: ", second.split("\n## ", 1)[0], re.M), \
        f"{p['slug']}: the bridge section shows Penny's recorded play (E9)"
    assert re.search(r"\]\(/learn/[a-z]+#[\w-]+\)", second), f"{p['slug']}: link a lesson inline after the bridge (E9)"
    page = client.get(f"/blog/{p['slug']}").text
    for gone in ('class="bl-route"', 'class="vz-cards"', 'class="bl-course"', "The units it uses"):
        assert gone not in page, f"{p['slug']}: {gone} on the page"
    assert 'class="bl-try"' in page, f"{p['slug']}: the end card still opens the unit"


FIELD = [p for p in POSTS if p.get("kind") in ("Case", "Deep dive", "Trend", "Standard") or "unit" in p]  # E15


def field_first_misses(p: dict) -> list[str]:
    """What keeps a post from answering for the field before it brings in Penny (E15)."""
    m = BRIDGE.search(p["body"])
    if not m:
        return ["no bridge: one H2 whose first line starts **Penny** and says who she is"]
    misses = []
    at = m.start() / len(p["body"])
    if not 0.25 <= at <= 0.7:
        misses.append(f"the bridge starts {at:.0%} down the body, not near halfway")
    shown = p.get("cards") if p.get("kind") != "Case" else []  # a Case post doesn't show its cards (E9)
    cards = " ".join(f"{c.get('n', '')} {c.get('text', '')}" for c in shown or [])
    first = {"title": p["title"], "description": p["description"], "dek": p.get("dek", ""), "cards": cards,
             "short answer": story_of(p.get("tldr", "")), "first half": opening_story(p["body"][:m.start()])}
    for where, text in first.items():
        hit = [w for w in OURS_BOT if w in text]
        if hit:
            misses.append(f"{hit} in the {where}")
    for name in re.findall(r"\[fig: ([\w-]+)\]", p["body"][:m.start()]):  # a figure shows its file and code, which can name her
        fig = str((p.get("figures") or {}).get(name, ""))
        if hit := [w for w in (*OURS_BOT[:4], "penny", "cust_") if w in fig]:
            misses.append(f"{hit} in the figure {name}, before the bridge")
    if re.search(r"\[m\d+\]", p["body"][:m.start()]):
        misses.append("a [m] mark before the bridge: it shows 'Measured on Penny'")
    if not re.search(r"\]\(/learn/[a-z]+#[\w-]+\)", p["body"][m.start():]):
        misses.append("no lesson linked inline after the bridge")
    return misses


@pytest.mark.parametrize("p", FIELD, ids=[p["slug"] for p in FIELD])
def test_a_field_post_answers_for_the_field_before_penny(p):  # E15, the owner on the prompt caching post, 2026-12-15
    # A reader from search knows no Penny: until 2026-12-15 most posts named her in the title, sub line or first lines.
    misses = field_first_misses(p)
    assert not misses, f"{p['slug']}: {'; '.join(misses)} (E15)"


def test_the_field_first_check_catches_penny_up_top():  # E15: the check itself, on a planted post
    post = {"title": "Prompt caching on Penny", "description": "d", "dek": "", "tldr": "", "cards": [],
            "body": "A cache bills the repeated start for less.\n\n## Q1?\n\nIt matches from the first word.\n\n## Q2?\n\n**Penny**, an AI service agent, did it. [x](/learn/loop#a)\n\n## Q3?\n\nMore of her runs, and what to try on your own agent.\n"}
    assert any("title" in x for x in field_first_misses(post))
    post["title"] = "Prompt caching"
    assert field_first_misses(post) == []
    post["cards"] = [{"n": "96%", "text": "of Penny's input"}]
    assert any("cards" in x for x in field_first_misses(post))
    post["cards"] = []
    post["body"] = post["body"].replace("first word.", "first word [m1].")
    assert any("[m]" in x for x in field_first_misses(post))
    post["body"] = post["body"].replace("first word [m1].", "first word, says [Fin](https://fin.ai/learn/roi).")
    assert field_first_misses(post) == [], "another site's /learn/ page is not our course"
    post["figures"] = {"case": {"kind": "code", "file": "benchmarks/penny_cases.yaml"}}
    post["body"] = post["body"].replace("## Q2?", "[fig: case]\n\n## Q2?")
    assert any("figure case" in x for x in field_first_misses(post))
    post["figures"] = {}
    post["body"] = post["body"].replace("(https://fin.ai/learn/roi)", "(/learn/loop#a)")
    assert any("first half" in x for x in field_first_misses(post))


SUPPORT_PENNY = re.compile(r"\bPenny(?:,| is) (?:the|our|an?)(?: own)?(?: small)?(?: AI)?(?: customer)? support agent")


def test_penny_is_a_service_agent():  # E14, the owner, 2026-12-15: "support agent" is the topic, not who she is
    for p in POSTS:
        text = (ROOT / "blog" / f"{p['slug']}.md").read_text(encoding="utf-8")
        assert not SUPPORT_PENNY.search(text), f"{p['slug']}: {SUPPORT_PENNY.search(text).group()}: say service agent"
    assert not SUPPORT_PENNY.search(inspect.getsource(seo)), "seo.py calls Penny a support agent"


PENNY_AGAIN = re.compile(r"Penny,? (?:the|our) [a-z ]{0,30}agent\b")


def test_penny_is_introduced_once_in_a_body():  # E14, the owner, 2026-12-18
    # A second "Penny, our service agent" reads as if the post forgot what it said. Allowed again
    # only in a section another page links by anchor: add (slug, anchor) here when one needs it.
    linked = set()
    for p in POSTS:
        body = (ROOT / "blog" / f"{p['slug']}.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
        again, sec = [], ""
        for line in body.splitlines():
            if line.startswith("## "):
                sec = seo.gh_anchor(line[3:])
            again += [sec for _ in PENNY_AGAIN.findall(line) if (p["slug"], sec) not in linked]
        assert len(again) <= 1, f"{p['slug']}: Penny introduced {len(again)} times (sections {again}); after the first, just Penny"


def test_no_route_strip_on_any_post():  # E9: the path strip is gone from every post
    for p in POSTS:
        assert "route" not in p and '<nav class="bl-route"' not in client.get(f"/blog/{p['slug']}").text, p["slug"]


@pytest.mark.parametrize("p", POSTS, ids=IDS)
def test_every_measurement_links_its_log_entry_and_runs(p):  # T4, R12
    log = (ROOT / "benchmarks" / "LOG.md").read_text(encoding="utf-8")
    for i, m in enumerate(p.get("measured") or [], 1):
        e = seo.measured_entry(m)  # a KeyError: `where:` names a LOG entry that isn't there
        if m["where"].startswith("benchmarks/LOG.md"):
            assert e, f"{p['slug']} m{i}: where is 'benchmarks/LOG.md, date, title'"
            assert f"## {e['date']} · {e['title']}" in log and seo.gh_anchor(f"{e['date']} · {e['title']}") == e["anchor"]
            for _, name in e["runs"]:
                assert (ROOT / "benchmarks" / "runs" / name).is_dir()
    page = client.get(f"/blog/{p['slug']}").text
    if p.get("measured"):
        assert '<ol class="bl-ours-list">' in page, "our measurements are numbered, like the references"


def test_a_log_anchor_is_githubs():  # R12
    assert seo.gh_anchor("2026-12-09 · Penny keeps it clean: a prompt line and a word check") == \
        "2026-12-09--penny-keeps-it-clean-a-prompt-line-and-a-word-check"
    assert seo.gh_anchor('2026-11-24 · Penny: "we don\'t sell that one"') == "2026-11-24--penny-we-dont-sell-that-one"


def test_the_reference_card_is_slim_and_points_at_its_number():  # R12 (the owner, 2026-12-10)
    css = seo.CSS.split(".bl-card {", 1)[1].split("}", 1)[0]
    assert "border: 1px solid var(--line)" in css and "var(--pw2)" not in css and "4px 4px 0" not in css
    assert ".bl-card::before" in seo.CSS and "left: var(--caret, 18px)" in seo.CSS
    assert "card.style.setProperty('--caret'" in seo.BLOG_JS
    assert 'class="bl-ref-jump"' in seo.BLOG_JS and "In the references ↓" not in seo.BLOG_JS  # one row of links, no arrow down


def test_a_cite_and_a_measurement_open_a_card_and_still_jump_without_js():  # R12
    p = next(p for p in POSTS if p["slug"] == "chatbot-1-dollar-tahoe-dpd")
    page = client.get(f"/blog/{p['slug']}").text
    assert re.search(r'<sup class="bl-cite"><a href="#ref-1"', page) and 'class="bl-ours" href="#ours-3"' in page
    assert re.search(r'<li id="ref-1" data-meta="[^"]+">', page), "the card reads who and when from the list"
    for bit in ("bl-card", "Open the article", "archived copy", "In the references", "See all our measurements", "Back to where you were"):
        assert bit in seo.BLOG_JS, bit
    assert ".bl-refs li:target" in seo.CSS, "the item you land on is marked"


def test_file_names_in_prose_link_to_github():  # R13
    body = '<p>See <code>agent/tools.py</code> and <code>evals/</code>, not <code>nope/x.py</code>.</p><h2><code>agent/loop.py</code></h2>' \
           '<pre><code>agent/loop.py</code></pre><a href="#"><code>agent/prompt.md</code></a>'
    out = seo._file_links(body)
    assert f'<a class="bl-file" href="{seo.REPO}/blob/main/agent/tools.py" rel="noopener"><code>agent/tools.py</code></a>' in out
    assert f'href="{seo.REPO}/tree/main/evals"' in out, "a folder opens its tree"
    assert "<code>nope/x.py</code>" in out and out.count("bl-file") == 2, "a missing file, a heading, a pre and a link stay as they are"


@pytest.mark.private
def test_every_linked_file_is_one_the_public_repo_has():  # R13: a link to a private file is a 404 there
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import publish
    seen = set()
    for p in POSTS:
        page = client.get(f"/blog/{p['slug']}").text
        seen |= set(re.findall(re.escape(seo.REPO) + r"/(?:blob|tree)/main/([^\"#]+)", page))
    assert seen, "the posts link the code they name"
    for rel in seen:
        assert rel.split("/")[0] in publish.PUBLIC and not publish.private(rel), f"{rel} isn't in the public repo"
    assert "import publish" not in (ROOT / "seo.py").read_text(encoding="utf-8"), "the site never needs the publish script"


def test_a_code_figure_marks_its_noted_lines_and_lists_them():  # P8
    f = next(f for p in POSTS for f in (p.get("figures") or {}).values() if f.get("notes") and not f.get("plain"))
    notes = seo.code_notes(f)
    assert len(notes) == len(f["notes"]) and [n for n, _ in notes] == sorted(n for n, _ in notes)
    shown = dict((n, x) for n, x in seo.code_span(f)[2] if n)
    for (n, _), note in zip(notes, f["notes"]):
        assert note["at"] in shown[n], f"line {n} holds {note['at']!r}"
    page = seo.figure_html("q", f)
    assert page.count('class="ln on"') == len(notes) and page.count("<li><b>") == len(notes)
    assert 'aria-pressed="true"' in page and "Show what each part does" in page and "GitHub ↗</a>" in page
    assert all(f"- Line {n}: " in seo.figure_text(f) for n, _ in notes), "the .md copy keeps the notes"
    for p in POSTS:  # every note still finds its line (a StopIteration here: the code moved under it)
        for g in (p.get("figures") or {}).values():
            if g.get("notes"):
                seo.code_notes(g)


def test_a_jump_to_a_reference_clears_the_phones_sticky_bar():
    """R12: on a phone the where-am-I bar sits under the header, so a reference or a measurement the reader jumps to
    keeps the same top margin as a heading, or its first line hides behind the bar (UAT row 553)."""
    phone = seo.CSS[seo.CSS.index(".vz-here:not([hidden])"):]
    assert re.search(r"article h2, \.bl-refs li \{ scroll-margin-top: 112px;", phone)


def test_a_hero_is_a_drawing_with_its_words_and_no_credit_line():
    """P11: a hero sits under the short answer, or under the byline in a post with a sub line (E9), is HTML/SVG from
    blog/figures/ with its words for a screen reader, and carries no credit line (the owner, 2026-12-10)."""
    heroes = [p for p in POSTS if p.get("hero") and not p.get("deck")]  # a post with a video opens on it (P14)
    assert heroes, "the $1 Tahoe post has a hero"
    for p in heroes:
        h = p["hero"]
        assert (seo.FIGURES / h["file"]).exists(), f"{p['slug']}: no blog/figures/{h['file']}"
        assert 8 <= len(h["text"].split()) <= 40, f"{p['slug']}: hero text says what the drawing shows, briefly"
        page = client.get(f"/blog/{p['slug']}").text
        top, hero = page.index('class="bl-dek"' if p.get("dek") else 'class="bl-tldr'), page.index('class="bl-hero"')
        assert top < page.index('class="bl-by"') < hero or not p.get("dek"), f"{p['slug']}: title, sub line, byline, hero"
        assert top < hero, f"{p['slug']}: the hero goes under the short answer"
        assert f'aria-label="{html.escape(h["text"])}"' in page
        assert "credit" not in h and "bl-hero-by" not in page and "bl-hero-by" not in seo.CSS, f"{p['slug']}: no credit line"


DECK_POSTS = [p for p in POSTS if p.get("deck")]


@pytest.mark.parametrize("p", DECK_POSTS, ids=[p["slug"] for p in DECK_POSTS])
def test_a_talks_post_opens_on_its_video_and_slides(p):  # P14, the owner, 2026-12-24
    """The video beside the title, then the slides, then the article. YouTube loads on a press, never with the page; each
    part's row in the body goes to its slides, its moment in the video and a lesson that exists, whose unit number is right."""
    d, page = p["deck"], client.get(f"/blog/{p['slug']}").text
    slides, parts = seo.blog_deck.slides(p), d["parts"]
    assert page.index("<h1>") < page.index('id="video"') < page.index('id="slides"') < page.index("<article>"), "video, slides, article"
    assert 'class="bl-hero"' not in page and "<iframe" not in page.split("<script>")[0], "no print, and no frame before a press"
    assert "youtube-nocookie.com" in page and 'src="https://www.youtube' not in page
    for s in slides:
        r = client.get(s["src"])
        assert r.status_code == 200 and len(r.content) < 150_000, f"{s['src']}: a light picture"
        assert s["say"].strip(), f"{s['src']}: a line in words"
    assert client.get(f"/static/blog-deck/{p['slug']}/video.webp").status_code == 200
    assert [x["slide"] for x in parts] == sorted({x["slide"] for x in parts}) and parts[0]["slide"] == 1 and parts[-1]["slide"] <= len(slides)
    assert [x["at"] for x in parts] == sorted({x["at"] for x in parts}) and parts[-1]["at"] < d["video"]["seconds"]
    assert [m for m in seo.blog_deck.STEP.findall(p["body"])] == [x["key"] for x in parts], "every part has its row, in order"
    for x in parts:
        assert f'data-slide="{x["slide"]}" aria-label="Slides: {html.escape(x["name"])}"' in page and f'data-t="{x["at"]}"' in page
        m = re.fullmatch(r"/learn/([\w-]+)#([\w-]+)", x.get("href", ""))
        if m:
            assert m[2] in lesson_ids(m[1]), f"{x['href']}: no such lesson"
            assert x["go"].startswith(f"Unit {seo.core_units()[m[1]][0]}: "), f"{x['go']}: the unit's number"
    assert page.count('<ol class="vz-toc-own">') == 3, "the page list doesn't number a step twice (02. Step 0)"
    graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))["@graph"]
    video = next(t for t in graph if t["@type"] == "VideoObject")
    assert len(video["hasPart"]) == len(parts) and all(c["startOffset"] < c["endOffset"] for c in video["hasPart"])
    md = client.get(f"/blog/{p['slug']}.md").text
    assert "[step:" not in md and f"&t={parts[1]['at']}s" in md, "the .md copy keeps the video's moments"


def test_the_short_address_goes_to_the_system_design_post():  # P14: the one the YouTube video gives out
    r = client.get("/system-design", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/blog/ai-agent-system-design"
    assert client.get(r.headers["location"]).status_code == 200


def test_hero_tags_are_words_over_the_print_in_the_post_only():
    """P12: a hero may tag the objects that stand for its terms (the owner, 2026-12-15): one short tag each, as text
    over the print, never drawn into it; the hero's words name every tag, since the frame is read as one picture; the
    /blog card and the share picture keep the plain print."""
    tagged = [p for p in POSTS if p.get("hero") and 'class="bl-tag"' in (seo.FIGURES / p["hero"]["file"]).read_text(encoding="utf-8")]
    assert any(p["slug"] == "mcp-vs-skills-vs-plugins" for p in tagged), "the MCP vs skills vs plugins hero tags its three words"
    listing = client.get("/blog").text
    for p in tagged:
        art = (seo.FIGURES / p["hero"]["file"]).read_text(encoding="utf-8")
        tags = re.findall(r'<span class="bl-tag" style="left:[\d.]+%;top:[\d.]+%"><b>([^<]+)</b> <i>([^<]+)</i></span>', art)
        assert len(tags) == art.count('class="bl-tag"') and 1 <= len(tags) <= 3, f"{p['slug']}: up to three tags, a word and a verb each"
        assert art.count("<line ") == art.count('class="bl-tag-dot"') == len(tags), f"{p['slug']}: each tag has a line to a dot on its object"
        for word, verb in tags:
            assert len(word.split()) <= 2 and len(verb.split()) <= 3, f"{p['slug']}: a tag is a word or two, not a caption"
            assert word.lower() in p["title"].lower(), f"{p['slug']}: the tag {word!r} is a word from the title"
            assert word in p["hero"]["text"], f"{p['slug']}: the hero's words name the tag {word!r} for a screen reader"
        page = client.get(f"/blog/{p['slug']}").text
        hero = page[page.index('class="bl-hero"'):]
        assert hero.index("<img") < hero.index('class="bl-tag"') < hero.index("</div>"), f"{p['slug']}: the tags sit in the hero, over the print"
        card = listing[listing.index(f'href="/blog/{p["slug"]}"'):]
        assert "bl-tag" not in card[:card.index("</li>")], f"{p['slug']}: the card keeps the plain print"
        assert "bl-tag" not in str(seo.og_card(p)), f"{p['slug']}: the share picture keeps the plain print"
    css = seo.CSS[seo.CSS.index("@media (max-width: 560px)"):]
    assert ".bl-hero .bl-tag i { display: none; }" in css, "a phone keeps the word and drops the verb"


def test_a_pull_quote_is_one_short_line_and_a_post_has_two_at_most():
    """R14: a pull quote lifts the post's own key line, on a brand bar at the left, bold, with no box around it."""
    for p in POSTS:
        pulls = seo.PULL.findall(p["body"])
        assert len(pulls) <= 2, f"{p['slug']}: {len(pulls)} pull quotes, two at most"
        for q in pulls:
            assert len(q.split()) <= 16, f"{p['slug']}: a pull quote is one short line: {q}"
    css = seo.CSS[seo.CSS.index("article .vz-pull {"):]
    rule = css[:css.index("}")]
    assert "border-left: 4px solid var(--brand)" in rule and "font-weight: 740" in rule
    assert "background" not in rule and "border-radius" not in rule, "no box: the bar and the weight carry it"


STAGED_IDEA = re.compile(r"\bThe idea (?:we(?:'ll)? test|this post (?:proves|tests))\b|\bThis post proves\b", re.I)
MODEL_LINES = ["Could the same thing happen to Penny", "Three runs a case shows a failure isn't common, not that it can't happen"]


def test_a_model_posts_lines_stay_its_own():  # R16: the set took the $1 Tahoe post's format, not its words (2026-12-11)
    staged = [p["slug"] for p in POSTS if STAGED_IDEA.search(p["body"])]
    assert not staged, f"a staged 'The idea we'll test:' line, state the claim plainly (R16): {staged}"
    for line in MODEL_LINES:
        users = [p["slug"] for p in POSTS if line in p["body"]]
        assert len(users) <= 1, f"{line!r} is in {users}; write each post's line fresh (R16)"


def test_the_closing_pull_quotes_dont_share_one_shape():  # R16: seven posts closed on "do X before Y" (2026-12-11)
    ends = {p["slug"]: seo.PULL.findall(p["body"])[-1] for p in POSTS if seo.PULL.search(p["body"])}
    before = sorted(s for s, q in ends.items() if re.search(r"\bbefore\b", q, re.I))
    assert len(before) <= 2, f"{len(before)} posts close on a 'before' line, vary the closers (R16): {before}"


def test_a_redrawn_hero_print_gets_a_new_url(tmp_path, monkeypatch):  # P11: the old Air Canada print stayed in Chrome's cache
    air = next(p for p in seo.posts() if p["slug"] == "air-canada-chatbot-ruling")
    for page in (client.get("/blog").text, client.get("/blog/air-canada-chatbot-ruling").text):
        urls = re.findall(r'/static/art/air-canada-chatbot-ruling-hero(?:-720)?\.webp[^\s"]*', page)
        assert urls and all(re.search(r"\?v=[0-9a-f]{8}$", u) for u in urls), f"each hero URL carries the file's hash: {urls}"
    assert seo.hero_srcs(air)[0] == seo.stamp_art("/static/art/air-canada-chatbot-ruling-hero-720.webp")
    (tmp_path / "web" / "art").mkdir(parents=True)
    pic = tmp_path / "web" / "art" / "x-hero.webp"
    monkeypatch.setattr(seo, "ROOT", tmp_path)
    pic.write_bytes(b"old print")
    before = seo.stamp_art("/static/art/x-hero.webp")
    pic.write_bytes(b"the new print")
    os.utime(pic, ns=(pic.stat().st_atime_ns, pic.stat().st_mtime_ns + 10**9))
    assert seo.stamp_art("/static/art/x-hero.webp") != before, "a new print, a new URL"
    assert seo.stamp_art("/static/art/x-hero.webp") == seo.stamp_art("/static/art/x-hero.webp"), "the same file, the same URL"
    assert seo.stamp_art("/static/art/missing.webp") == "/static/art/missing.webp", "a file that isn't there is left alone"


@pytest.mark.parametrize("p", POSTS, ids=[p["slug"] for p in POSTS])
def test_every_post_has_share_by_the_byline_and_after_the_try_it(p):  # F13, the owner, 2026-12-14
    # A post had no way to share it. Now: a pill at the end of the byline, and a row after the Try it card (before the
    # FAQ), with Copy link and plain links to each site's own share page: no script of theirs on the page.
    page = client.get(f"/blog/{p['slug']}").text
    art = re.search(r"<article>(.*?)</article>", page, re.S).group(1)
    by = re.search(r'<p class="bl-by">(.*?)</p>', page, re.S).group(1)
    assert by.endswith('Share</button>') and 'class="bl-sh" data-share aria-haspopup="menu"' in by, f"{p['slug']}: Share ends the byline (F13)"
    row = re.search(r'<section class="bl-share" aria-label="Share this post">(.*?)</section>', art, re.S)
    assert row, f"{p['slug']}: a share row (F13)"
    after = art[row.end():]
    assert "bl-try" not in after, f"{p['slug']}: the row comes after the Try it card, when the post has one (F13)"
    assert not p.get("faq") or after.startswith('<section class="bl-faq">'), f"{p['slug']}: then the FAQ (F13)"
    url = f"http://testserver/blog/{p['slug']}"
    hrefs = [html.unescape(h) for h in re.findall(r'<a href="([^"]+)" data-to=', row.group(1))]
    assert hrefs == [h for _, _, h in seo.share_links(url, p["title"])], f"{p['slug']}: the row's links name this post"
    assert [h.split("?")[0] for h in hrefs] == ["https://www.linkedin.com/sharing/share-offsite/", "https://x.com/intent/post",
                                              "https://bsky.app/intent/compose"]
    assert "data-copy>" in row.group(1) and "Share this post</button>" in row.group(1)
    for host in ("platform.linkedin.com", "platform.twitter.com", "widgets", "addthis", "sharethis"):
        assert host not in page, f"{p['slug']}: no share script of theirs ({host})"
    assert seo.SHARE_JS in page, "web/share.js is inlined"


def test_the_share_menu_makes_the_same_links_as_the_row():  # F13: web/share.js and seo.share_links agree
    js = (ROOT / "web" / "share.js").read_text(encoding="utf-8")
    for start in ("https://www.linkedin.com/sharing/share-offsite/?url=", "https://www.linkedin.com/feed/?shareActive=true&text=",
                  "https://x.com/intent/post?text=", "https://bsky.app/intent/compose?text="):
        assert start in js, start
    assert '"(pointer: coarse)"' in js and "navigator.share" in js, "a phone gets its own share sheet"
    for say in ("Copy link", "Post on LinkedIn", "Post on X", "Post on Bluesky"):
        assert say in js and say in seo.share_row("https://a.test/blog/x", "X"), say
    # the phone's one button has a display of its own, which beat its hidden attribute: a laptop showed it under the row
    assert ".bl-share:not(.sys) .bl-sh-sys { display: none; }" in seo.CSS


def test_the_bar_button_gets_shorter_on_a_narrow_phone():
    """At 375 the logo and "Start the free course" ran 12px past the screen on every page with this bar (2026-12-17):
    the button drops "free" at 400 and under, and keeps only "Start" under 390, which leaves room for the fold chevron
    (UAT row 848); its name stays whole."""
    bar = seo._bar()
    assert ('<a class="bl-btn" href="/learn/plan" aria-label="Start the free course">Start<span class="bl-rest">&nbsp;the '
            '<span class="bl-free">free </span>course</span></a>') in bar
    assert "@media (max-width: 400px) { .bl-top .bl-btn .bl-free { display: none; } }" in seo.CSS
    assert "@media (max-width: 389px) { .bl-top .bl-btn .bl-rest { display: none; } }" in seo.CSS


def test_a_pm_posts_code_figure_shows_its_rules_as_a_table():  # P13: the owner, 2026-12-18, after the Before vs After
    # A PM scrolled past 19 lines of Python to find what the check refuses. A Case, Trend, Standard or unit post can
    # show the code's rules as plain words under the same file bar; How-to and Deep dive posts keep the code.
    seen = 0
    for p in POSTS:
        have = stated(p) | nums(" ".join(str(f.get("caption", "")) + " " + f["title"] for f in (p.get("figures") or {}).values()))
        for name, f in (p.get("figures") or {}).items():
            t = f.get("plain")
            if not t:
                continue
            seen += 1
            where = f"{p['slug']}: {name}"
            assert f["kind"] == "code" and p.get("kind") not in ("How-to", "Deep dive"), f"{where}: a developer post keeps its code"
            assert 2 <= len(t["head"]) <= 4 and 2 <= len(t["rows"]) <= 8, f"{where}: 2 to 4 columns, 2 to 8 rows"
            assert all(len(r) == len(t["head"]) for r in t["rows"]), f"{where}: each row fills every column"
            assert all(words(c) <= 16 for r in t["rows"] for c in r), f"{where}: a cell is a short phrase"
            miss = nums(" ".join(c for r in t["rows"] for c in r) + " " + " ".join(t["head"])) - have
            assert not miss, f"{where}: the table shows {miss}, which the post never states"
            page = seo.figure_html(name, f)
            assert "<pre" not in page and page.count('class="vz-fbar"') == 1 and 'class="bl-table' in page, where
            post = client.get(f"/blog/{p['slug']}").text.split(f'id="fig-{name}"', 1)[1].split("</figure>", 1)[0]
            assert post.count('class="bl-table') == 1, f"{where}: one box, not a box in a box (the body's tables pass)"
            assert all(f"<b>{seo._inline(r[-1])}</b>" in page for r in t["rows"]), f"{where}: the outcome reads in bold"
            md = seo.figure_text(f)
            assert "```" in md and "In plain words:" in md, f"{where}: the .md copy keeps the code and adds the table"
    assert seen >= 8
    assert ".vz-fbar + .bl-table {" in seo.CSS
