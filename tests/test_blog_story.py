"""A blog post on how an Art piece was made (`story:`, BLOG_SOP P15): the owner's own article, with its clips and its
prompts to copy. The rules for posts about agents (tests/test_blog.py) don't fit it: no Penny, no references, "I"."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import seo
import server
from workshop import art, blog_story

STORIES = [p for p in seo.posts() if p.get("story")]
IDS = [p["slug"] for p in STORIES]
client = TestClient(server.app)


@pytest.mark.parametrize("p", STORIES, ids=IDS)
def test_front_matter(p):
    for field in seo.REQUIRED + ("keywords", "hero", "cards", "clips"):
        assert p.get(field), f"{p['slug']}: missing {field}"
    assert p["track"] == "made" and p["kind"] == "Story" and not p["unit_list"]
    assert len(p["title"]) <= 65 and len(p["seo_title"]) <= 65 and 120 <= len(p["description"]) <= 160
    assert 40 <= len(p["tldr"].split()) <= 70 and "\u2014" not in p["body"] + p["tldr"]


@pytest.mark.parametrize("p", STORIES, ids=IDS)
def test_every_clip_is_there_and_used_once(p):
    """Each clip has its file, a still to show before it plays, words for a screen reader, and one line in the body."""
    used = blog_story.CLIP.findall(p["body"])
    assert sorted(used) == sorted(p["clips"]), "each clip shows once"
    folder = blog_story.CLIPS / p["slug"]
    for c in p["clips"].values():
        f = folder / c["file"]
        assert f.is_file() and f.with_suffix(".webp").is_file() and c["text"]
        assert f.stat().st_size < 2_500_000, f"{c['file']}: under 2.5 MB, for a phone"
    page = client.get(f"/blog/{p['slug']}").text
    assert "[clip:" not in page and page.count("<video ") == sum(c["file"].endswith(".mp4") for c in p["clips"].values())
    for v in re.findall(r"<video [^>]*>", page):
        assert all(x in v for x in ("muted", "playsinline", 'preload="none"', "controls", "poster=", "aria-label=")), v
        assert "autoplay" not in v, "the script plays it, on screen only, never for less motion"
        assert client.get(re.search(r'src="([^"]+)"', v)[1]).status_code == 200


@pytest.mark.parametrize("p", STORIES, ids=IDS)
def test_every_quote_is_a_prompt_to_copy(p):
    page = client.get(f"/blog/{p['slug']}").text
    n = len(re.findall(r"(?:^>.*\n?)+", p["body"], re.M))
    assert n >= 1 and page.count('<div class="st-prompt"><blockquote>') == n == page.count("<blockquote>")


@pytest.mark.parametrize("p", STORIES, ids=IDS)
def test_the_page_for_search_and_the_text_copy(p):
    page = client.get(f"/blog/{p['slug']}").text
    assert f'rel="canonical" href="http://testserver/blog/{p["slug"]}"' in page and f"<title>{p['seo_title']} | " in page
    types = {t["@type"] for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S) for t in json.loads(b)["@graph"]}
    assert {"BlogPosting", "BreadcrumbList"} <= types
    assert page.count("<h1") == 1 and 'class="vz-lead"' not in page, "a story's first lines aren't answers to bold"
    ids = set(re.findall(r'id="([^"]+)"', page))
    assert all(a in ids for a in re.findall(r"\]\(#([^)]+)\)", p["body"]))
    md = client.get(f"/blog/{p['slug']}.md").text
    assert "[clip:" not in md and all(c["text"] in md for c in p["clips"].values())
    for where in ("/sitemap.xml", "/blog/feed.xml", "/llms.txt", "/blog"):
        assert f"/blog/{p['slug']}" in client.get(where).text, where


@pytest.mark.parametrize("p", STORIES, ids=IDS)
def test_the_post_and_its_piece_link_each_other(p):
    path, name = seo.story_piece(p)
    page = client.get(f"/blog/{p['slug']}").text
    assert f'<a href="{path}">Open the {name} →</a>' in page, "the side column opens the piece"
    assert art.STORY[p["story"]][0] == f"/blog/{p['slug']}" and art.STORY[p["story"]][1] in p["body"], "the card opens the post; both know the article on X"


def test_only_a_story_gets_the_clip_code():
    other = next(p for p in seo.posts() if not p.get("story"))
    page = client.get(f"/blog/{other['slug']}").text
    assert ".st-clip" not in page and "Copy prompt" not in page
    assert (Path(seo.__file__).parent / "web" / "blog-story").is_dir()
