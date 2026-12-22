"""Short share links (workshop/links.py): /s/<code> opens a card's, a tree's, a jam's or the ROI calculator's long address."""
import pytest
from fastapi.testclient import TestClient

import server
from workshop import links

CARD = "/art/christmas-card/for-you#card=WzcsMiwzLDQsMCx0cnVlLHRydWUsIk1lcnJ5IENocmlzdG1hcyIsIiIsIiIsW10sMF0"
TREE = "/art/gesture-tree/for-you#c=midnight&g=8&m=Merry+Christmas+from+us"
ROI = "/tools/roi?chats=5000&rate=0.45"
JAM = "/art/jingle-bell-jazz/for-you#jam=AQAbTWVycnkgQ2hyaXN0bWFzIGZyb20gUmlsZXkhcwIDFQIFEw"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(links, "FILE", tmp_path / "links.json")
    return TestClient(server.app)


@pytest.mark.parametrize("long", [CARD, TREE, ROI, JAM])
def test_a_share_link_gets_a_short_one_that_opens_it(client, long):
    made = client.post("/api/link", json={"url": long})
    assert made.status_code == 200
    code = made.json()["code"]
    assert made.json()["url"] == "/s/" + code and len(code) == 8 and code.isalnum()
    again = client.post("/api/link", json={"url": long}).json()["code"]
    assert again == code, "the same card always gets the same short link"
    opened = client.get("/s/" + code, follow_redirects=False)
    assert opened.status_code == 302 and opened.headers["location"] == long, "the # and ? go along"
    assert "set-cookie" not in opened.headers and "max-age" in opened.headers["cache-control"]


def test_two_cards_get_two_links(client):
    a = client.post("/api/link", json={"url": CARD}).json()["code"]
    b = client.post("/api/link", json={"url": CARD + "x"}).json()["code"]
    assert a != b


@pytest.mark.parametrize("long", ["https://example.com/", "//example.com/art/christmas-card/for-you#card=abc",
                                  "/art/christmas-card/for-you#card=<script>", "/admin", "/tools/roi?x=1\n",
                                  "/art/christmas-card/for-you#card=" + "a" * 24577,
                                  "/art/jingle-bell-jazz/for-you#jam=a+b", "/art/jingle-bell-jazz#jam=abc",
                                  "/art/jingle-bell-jazz/for-you#jam=" + "a" * 8001])
def test_only_the_four_kinds_of_share_are_kept(client, long):
    assert client.post("/api/link", json={"url": long}).status_code in (400, 422)


@pytest.mark.parametrize("code", ["nothere1", "short", "../../etc", "abcdefgh!"])
def test_an_unknown_short_link_is_a_404(client, code):
    assert client.get("/s/" + code, follow_redirects=False).status_code == 404


def test_the_code_is_the_addresss_own_hash():
    assert links.code_of(CARD) == links.code_of(CARD) and links.code_of(CARD) != links.code_of(TREE)
    assert len({links.code_of(f"/tools/roi?n={i}") for i in range(5000)}) == 5000


def test_the_table_is_the_servers_alone_and_the_privacy_page_says_so():
    from agent.config import ROOT
    sql = (ROOT / "agent" / "hosted.sql").read_text(encoding="utf-8")
    assert "create table if not exists links" in sql and "alter table links enable row level security" in sql
    assert "revoke all on links from anon, authenticated" in sql
    privacy = (ROOT / "web" / "legal" / "privacy.md").read_text(encoding="utf-8")
    assert "## Short links" in privacy and "never who made it" in privacy


@pytest.mark.private  # reads the card maker and scripts/art_export.py, which the public copy doesn't have
def test_every_share_that_carries_its_thing_asks_for_a_short_link():
    from agent.config import ROOT
    web = ROOT / "web"
    card = (web / "tools" / "card-share.js").read_text(encoding="utf-8")
    share = (web / "share.js").read_text(encoding="utf-8")
    roi = (web / "tools" / "roi.js").read_text(encoding="utf-8")
    tree = (web / "tools" / "starlight-mine.js").read_text(encoding="utf-8")
    jam = (web / "tools" / "jazz" / "share.js").read_text(encoding="utf-8")
    assert all('const SHORT = "/api/link";' in js for js in (card, share, tree)) and "const SHORT = '/api/link';" in jam
    assert "shorten(link(sending()))" in (web / "tools" / "starlight.js").read_text(encoding="utf-8")
    assert "Share.now(long)" in roi and "Share?.short(" in roi
    export = (ROOT / "scripts" / "art_export.py").read_text(encoding="utf-8")
    assert export.count("""('const SHORT = "/api/link";', 'const SHORT = "";')""") == 2, "the art repos share the long link"
    assert """("const SHORT = '/api/link';", "const SHORT = '';")""" in export


def test_a_link_made_by_the_owner_is_marked_and_a_students_never_unmarks_it(monkeypatch):
    """The Art numbers leave the owner's own cards out (the owner, 2026-12-21: "mark mine"): the owner's link says so,
    a student's sends no mark at all, so sharing the same card later can't take the owner's mark off."""
    from agent import cloud, hosted
    rows = []
    monkeypatch.setattr(cloud, "on", lambda: True)
    monkeypatch.setattr(cloud, "rpc", lambda name, **a: 1)
    monkeypatch.setattr(cloud, "upsert", lambda table, row, on_conflict="": rows.append((table, row, on_conflict)))
    c = TestClient(server.app)
    for owner in (True, False):
        monkeypatch.setattr(hosted, "is_owner", lambda request, owner=owner: owner)
        assert c.post("/api/link", json={"url": CARD}).status_code == 200
    code = links.code_of(CARD)
    assert rows == [("links", {"code": code, "path": CARD, "owner": True}, "code"), ("links", {"code": code, "path": CARD}, "code")]
    from agent.config import ROOT
    assert "alter table links add column if not exists owner boolean not null default false;" in (ROOT / "agent" / "hosted.sql").read_text(encoding="utf-8")
