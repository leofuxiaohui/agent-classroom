"""Two names. The course is Agent Classroom, with no round dot in front of it: in the sidebar, the tab titles, the
certificate and the home page's kicker. The site, the domain it lives on, is prek ai: the home page's corner, the blog, the
share pictures and the search data (UAT rows 204, 530).
Run: uv run pytest -q tests/test_brand.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
client = TestClient(server.app)


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def test_the_app_is_called_agent_classroom():
    assert server.APP_NAME == "Agent Classroom"
    for path in ("/units", "/agent", "/learn/prompt", "/scorecard"):
        page = client.get(path).text
        assert "<title>" in page and "· Agent Classroom</title>" in page, path
        assert "Agent Workshop" not in page, path


def test_the_sidebar_brand_is_the_name_alone_with_no_dot():
    page = client.get("/units").text
    brand = re.search(r'<a class="side-brand" href="/" title="Home">(.*?)</a>', page)
    assert brand and brand.group(1) == "Agent Classroom"
    for css in ("style.css", "skins.css"):
        assert ".side-brand .dot" not in read(css), css


def test_the_sidebar_name_goes_home_to_the_landing_page():
    """Inside the course the name is the way back to / (as on most sites); Agent keeps its own link under Build."""
    for path in ("/units", "/desk", "/learn/prompt", "/agent"):
        page = client.get(path).text
        assert '<a class="side-brand" href="/" title="Home">Agent Classroom</a>' in page, path
        assert '<nav aria-label="Workshop">' in page and 'href="/agent"' in page.split('<nav aria-label="Workshop">')[1], path
    assert client.get("/").status_code == 200


def test_the_site_and_the_course_are_both_agent_classroom():  # one name since 2026-12-14 (the owner): prek ai is gone
    import seo
    assert seo.SITE_NAME == seo.COURSE_NAME == server.APP_NAME == "Agent Classroom"
    blog = client.get("/blog").text
    assert '<a class="bl-brand" href="/"><img src="/static/art/kai-paper.svg" alt="" width="28" height="28">Agent Classroom</a>' in blog and '<meta property="og:site_name" content="Agent Classroom">' in blog
    about = client.get("/about").text
    assert "So I built Agent Classroom around" in re.sub(r"<[^>]+>", "", about)  # the name may wear its card's button
    for path in ("/", "/blog", "/blog/parts-of-an-ai-agent", "/about", "/glossary", "/robots.txt", "/llms.txt", "/blog/feed.xml", "/units", "/certificate"):
        assert "prek" not in client.get(path).text.lower(), path


def test_the_landing_page_and_the_certificate_say_agent_classroom():
    landing = read("landing.html")
    assert '<a class="ld-brand" href="/"><img class="ld-logo" src="/static/art/kai-paper.svg" alt="" width="28" height="28">Agent Classroom</a>' in landing and ".ld-brand .dot" not in landing
    assert "ld-kicker" not in landing  # the owner cut the kicker; the footer and the tab title name the course
    assert "<p>Agent Classroom is a free, hands-on course:" in landing  # the footer names it, as the blog's does (HOME_SOP B2, C4)
    cert = read("certificate.html")
    assert cert.count('<span class="nw">Agent Classroom</span><span class="ct-kdot"> · </span><span class="nw">Certificate of completion</span>') == 2 and "Copper Pot" not in cert and cert.count('<div class="ct-sign"><b>Agent Classroom</b><small>Issued by the course</small></div>') == 2
    assert "Kai, your coach" not in cert  # the course signs it, not the coach
    for name in ("landing.html", "certificate.html", "learn/lesson.js"):
        assert "Agent Workshop" not in read(name), name
