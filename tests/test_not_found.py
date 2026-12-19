"""A bad link shows a page with a way back, not {"detail":"Not Found"} (the live site's UAT, 2026-12-18). Scripts and
the API keep the JSON answer they read."""
from fastapi.testclient import TestClient

import server

api = TestClient(server.app)
HTML = {"Accept": "text/html,application/xhtml+xml"}


def test_a_person_who_follows_a_bad_link_gets_a_page_with_a_way_back():
    for path in ("/nope", "/learn/unit1", "/shop/kitchen/no-such-thing"):  # no route, no unit, no product
        r = api.get(path, headers=HTML)
        assert r.status_code == 404 and r.headers["content-type"].startswith("text/html"), path
        assert "We couldn't find that page" in r.text and 'href="/units"' in r.text and "noindex" in r.text


def test_the_api_and_scripts_still_get_json():
    assert api.get("/api/nope", headers=HTML).json() == {"detail": "Not Found"}
    assert api.get("/nope").json() == {"detail": "Not Found"}  # no Accept: text/html
    assert api.get("/learn/unit1").json() == {"detail": "No such unit"}


def test_the_address_shown_is_escaped():
    r = api.get("/<script>alert(1)</script>", headers=HTML)
    assert r.status_code == 404 and "<script>alert(1)" not in r.text and "&lt;script&gt;" in r.text
