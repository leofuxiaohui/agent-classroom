"""Alice's Paper Wonderland at /art/paper-wonderland (workshop/paper_wonderland.py): the papercut game from the owner's
Saylia app, open to everyone on the Art page with no sign-in (the owner, 2026-12-19). scripts/uat/paper_wonderland.py
plays it in a browser (UAT row 784)."""
import re

from fastapi.testclient import TestClient

import server
from workshop import paper_wonderland as pw

client = TestClient(server.app)
GAME = pw.DIR / "wonderland.js"


def test_it_opens_to_anyone_with_no_sign_in():
    r = client.get(pw.PATH)  # no cookie, no account
    assert r.status_code == 200
    page = r.text
    assert "<main><h1 class=\"sr-only\">" in page and "<div id=\"wonderland\"" in page and page.count("<h1") == 1
    assert '"@type": "VideoGame"' in page and '"isAccessibleForFree": true' in page
    assert '<a href="/">' not in page.split("<body", 1)[1], "a full-screen game: its own Back button goes to Art"
    for src in re.findall(r'(?:src|href)="(/static/tools/wonderland/[^"]+)"', page):
        assert re.search(r"\?v=[0-9a-f]{10}$", src) and client.get(src).status_code == 200, src
    og = re.search(r'property="og:image" content="([^"]+)"', page)[1]
    assert "art-wonderland-og.jpg?v=" in og and client.get(og.removeprefix("http://testserver")).status_code == 200


def test_the_bundle_points_home_here_not_at_saylia():
    js = GAME.read_text(encoding="utf-8")
    assert '"/art"' in js and "https://agentclassroom.dev/art/paper-wonderland" in js, "Back goes to Art, Share to this page"
    assert "saylia.ai" not in js and "/game/wonderland" not in js and "posthog" not in js.lower()
    assert "/api/" not in js, "nothing is sent to a server: progress stays in the browser"
    for path in ("textures/manifest.json", "atlas/atlas-alice.json", "atlas/atlas-alice.webp"):
        assert f"/static/tools/wonderland/{path}" in js or path.split("/")[-1] in js
        assert client.get(f"/static/tools/wonderland/{path}").status_code == 200, path


def test_every_scene_and_texture_the_game_names_is_here():
    js = GAME.read_text(encoding="utf-8")
    scenes = set(re.findall(r"([a-z0-9-]+)(?:-thumb)?\.webp", js)) - {"atlas-alice"}
    assert len(scenes) >= 25, "the 25 doors' scenes"
    for name in scenes:
        assert (pw.DIR / "scenes" / f"{name}.webp").is_file() or (pw.DIR / "scenes" / f"{name}-thumb.webp").is_file(), name
    manifest = (pw.DIR / "textures" / "manifest.json").read_text(encoding="utf-8")
    for f in re.findall(r'"([a-z_/]+\.jpg)"', manifest):
        assert (pw.DIR / "textures" / f).is_file() or (pw.DIR / "textures" / "paper" / f.split("/")[-1]).is_file(), f


def test_the_engine_keeps_its_licence():
    assert "MIT License" in (pw.DIR / "LICENSE-PAPERTRAILS.txt").read_text(encoding="utf-8")
