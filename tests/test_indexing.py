"""What search engines need besides the pages: HEAD answers like GET, the made-up store stays out of results, and the
IndexNow key and ping (seo.py, scripts/indexnow.py)."""
import importlib.util
import io
import json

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


PAGE = ('<html><head><title>Memory</title><meta name="description" content="What it keeps"></head><body><nav>{nav}</nav>'
        '<main><h1>Memory</h1><p>{words}</p><script>let n = {n};</script></main></body></html>')


def test_a_pages_fingerprint_follows_its_words_only():
    """A deploy that only moves a menu, a style or a script sends no page (1,032 addresses for 78 pages, 2026-12-24)."""
    ix = _script()
    first = ix.fingerprint(PAGE.format(nav="Tools", words="It forgets.", n=1))
    assert ix.fingerprint(PAGE.format(nav="Playground", words="It forgets.", n=2)) == first
    assert ix.fingerprint(PAGE.format(nav="Tools", words="It remembers.", n=1)) != first
    assert ix.fingerprint(PAGE.format(nav="Tools", words="It forgets.", n=1).replace("What it keeps", "New")) != first


def test_each_kind_of_page_reads_the_same_twice():
    """A page whose words change on each load would be sent after every deploy (all 78 live pages held, 2026-12-25)."""
    ix = _script()
    for path in ("/", "/units", "/agent", "/learn/memory", "/blog", f"/blog/{seo.posts()[0]['slug']}", "/glossary", "/tools/rag", "/art"):
        assert ix.fingerprint(client.get(path).text) == ix.fingerprint(client.get(path).text), path


def test_the_ping_sends_new_changed_and_removed_pages_only():
    ix = _script()
    assert ix.addresses("<urlset><url><loc>https://x.dev/a?b=1&amp;c=2</loc><lastmod>2026-12-18</lastmod></url>"
                        "<url><loc>https://x.dev/</loc></url></urlset>") == ["https://x.dev/a?b=1&c=2", "https://x.dev/"]
    sent = {"same": "1", "changed": "1", "down": "1", "gone": "1"}
    now = {"same": "1", "changed": "2", "down": None, "new": "1", "new-down": None}
    assert ix.to_send(now, sent) == ["changed", "new", "gone"]
    after = ix.remembered(now, sent)
    assert after == {"same": "1", "changed": "2", "down": "1", "new": "1"}, "a page that didn't load keeps its old one"
    assert ix.to_send(now, after) == []
    p = ix.payload("https://x.dev", ["https://x.dev/blog"])
    assert p == {"host": "x.dev", "key": seo.INDEXNOW_KEY, "keyLocation": f"https://x.dev/{seo.INDEXNOW_KEY}.txt",
                 "urlList": ["https://x.dev/blog"]}


def test_a_refused_ping_is_sent_again_and_a_taken_one_is_not(tmp_path, monkeypatch, capsys):
    ix = _script()
    pages = {"/sitemap.xml": "<loc>https://x.dev/a</loc>", f"/{seo.INDEXNOW_KEY}.txt": seo.INDEXNOW_KEY, "/a": "<main>Hi</main>"}
    monkeypatch.setattr(ix, "get", lambda url: pages[url.removeprefix("https://x.dev")])
    monkeypatch.setattr(ix, "SENT", tmp_path / "data" / "indexnow.json")
    monkeypatch.setattr(ix.sys, "argv", ["indexnow.py", "--site", "https://x.dev"])
    posts = []

    class Took:
        status = 200
        __enter__ = lambda self: self  # noqa: E731
        __exit__ = lambda self, *a: None  # noqa: E731

    def refuse(req, timeout):
        raise ix.urllib.error.HTTPError(req.full_url, 429, "slow down", {}, io.BytesIO(b"later"))

    monkeypatch.setattr(ix.urllib.request, "urlopen", refuse)
    assert ix.main() == 1 and not ix.SENT.exists()
    monkeypatch.setattr(ix.urllib.request, "urlopen", lambda req, timeout: posts.append(json.loads(req.data)["urlList"]) or Took())
    assert ix.main() == 0 and ix.main() == 0
    assert posts == [["https://x.dev/a"]], "sent once, and not again while its words are the same"
    assert "nothing was sent" in capsys.readouterr().out
