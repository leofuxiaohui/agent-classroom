"""What search engines need besides the pages: HEAD answers like GET, the made-up store stays out of results, and the
IndexNow key and ping (seo.py, scripts/indexnow.py)."""
import importlib.util
from datetime import date

from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT

client = TestClient(server.app)


def test_head_answers_like_get_with_no_body():
    for path in ("/", "/blog", "/learn/memory", "/sitemap.xml", "/robots.txt"):
        got, head = client.get(path), client.head(path)
        assert head.status_code == got.status_code == 200, path
        assert head.content == b"" and head.headers["content-type"] == got.headers["content-type"], path
    assert client.head("/no-such-page").status_code == 404


def test_the_store_is_read_but_never_listed():
    article = next((ROOT / "data" / "articles").glob("*.md")).stem
    for path in ("/shop", f"/articles/{article}"):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex, follow", path
    shop = client.get("/shop").text.split("</head>")[0]
    assert '<meta name="robots" content="noindex, follow">' in shop and "index, follow, max" not in shop
    assert "x-robots-tag" not in client.get("/").headers and "x-robots-tag" not in client.get("/agent").headers
    sitemap = client.get("/sitemap.xml").text
    assert "/shop<" not in sitemap and "/articles/" not in sitemap and "/agent</loc>" in sitemap
    robots = client.get("/robots.txt").text
    assert "Disallow: /shop" not in robots, "a page robots.txt blocks can't be seen saying noindex"


def test_the_indexnow_key_is_served():
    r = client.get(f"/{seo.INDEXNOW_KEY}.txt")
    assert r.status_code == 200 and r.text == seo.INDEXNOW_KEY and r.headers["content-type"].startswith("text/plain")


def _script():
    spec = importlib.util.spec_from_file_location("indexnow", ROOT / "scripts" / "indexnow.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_ping_sends_only_recently_changed_pages():
    ix = _script()
    sitemap = ("<urlset><url><loc>https://x.dev/blog</loc><lastmod>2026-12-18</lastmod></url>"
               "<url><loc>https://x.dev/old</loc><lastmod>2026-11-01</lastmod></url><url><loc>https://x.dev/</loc></url></urlset>")
    assert ix.changed(sitemap, date(2026, 12, 15)) == ["https://x.dev/blog"]
    assert ix.changed(sitemap, None) == ["https://x.dev/blog", "https://x.dev/old", "https://x.dev/"]
    p = ix.payload("https://x.dev", ["https://x.dev/blog"])
    assert p == {"host": "x.dev", "key": seo.INDEXNOW_KEY, "keyLocation": f"https://x.dev/{seo.INDEXNOW_KEY}.txt",
                 "urlList": ["https://x.dev/blog"]}
