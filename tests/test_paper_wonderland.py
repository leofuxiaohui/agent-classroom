"""Alice's Paper Wonderland at /art/paper-wonderland (workshop/paper_wonderland.py): the papercut game from the owner's
Saylia app, open to everyone on the Art page with no sign-in (the owner, 2026-12-19). scripts/uat/paper_wonderland.py
plays it in a browser (UAT row 784)."""
import json
import pathlib
import re

import pytest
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


def test_the_bundle_carries_the_door_finding_aids():
    """The owner's clip review (2026-12-19, UAT row 787): the shipped bundle was rebuilt with the aids that find doors."""
    js = GAME.read_text(encoding="utf-8")
    for tid in ("paper-hint", "wonderland-next-door", "wonderland-door-nearby", "wonderland-rabbit-bubble", "wonderland-map-route"):
        assert tid in js, tid
    for words in ("Find the 25 doors to fill your album", "This way, Alice!", "Follow me to the next door!", "Door nearby"):
        assert words in js, words


SRC = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "wonderland" / "src"
ENGINE = SRC / "game-engines" / "paper"


@pytest.mark.private
def test_the_source_keeps_the_clip_review_fixes():
    """Each bug from the owner's clip, held in the game's private source (scripts/wonderland/src)."""
    walk = (ENGINE / "player" / "traveller.js").read_text(encoding="utf-8")
    # the walk drawings face right: the mirrored (_m) frames are for walking left, never right
    assert "let lastSide = 1;" in walk and "(lastSide < 0 ? '_m' : '')" in walk, "Alice walked backwards"
    book = (ENGINE / "world" / "book.js").read_text(encoding="utf-8")
    # the meadows sort after the VAR_N dry models: their hay twins must still be baked, or they print black
    assert "const hayTwin = VAR_N > 0 && (modelIds[i] === 'meadow' || modelIds[i] === 'meadow_flowers');" in book
    assert "i < VAR_N || hayTwin" in book, "black squares: the meadows' hay twins weren't baked"
    over = (SRC / "app" / "game" / "wonderland" / "wonderland-overlays.tsx").read_text(encoding="utf-8")
    # the edge chip slides along its anchor so all of it stays on screen (it spilled 10 to 14 px off the side)
    assert "translate(-${slide}%, -50%)" in over and "const box = { l: 14, r: w - 14," in over
    client_src = (SRC / "app" / "game" / "wonderland" / "wonderland-client.tsx").read_text(encoding="utf-8")
    # beside a door already opened the pointer still shows the next one; it hides only at the door it points to
    assert "near?.id !== nextDoor.id" in client_src and "!(rabbitSay && rabbitAt)" in client_src
    doors = (ENGINE / "world" / "doors.js").read_text(encoding="utf-8")
    assert "export const NEAR_RING" in doors, "doors scatter at random; the near-start ring is its own constant"


def test_the_game_saves_pictures_names_lands_by_their_doors_and_plays_saylias_music():
    """The owner's asks of 2026-12-20 (UAT row 792): Save on a scene, land names among their doors, the music list."""
    js = GAME.read_text(encoding="utf-8")
    for tid in ("wonderland-quote-save", "wonderland-map-lands", "wonderland-btn-music", "wonderland-music-sheet", "wonderland-music-now"):
        assert tid in js, tid
    assert "image/jpeg" in js and "alice-paper-wonderland-" in js, "Save writes the scene as a JPEG named for the game"
    # every piece the list names has its file, served as audio, and the list names no file that isn't there
    music = pw.DIR / "music"
    files = sorted(p.stem for p in music.glob("*.m4a"))
    assert len(files) == 12, files
    for name in files:
        assert f"{name}" in js, f"the list doesn't name {name}"
        r = client.get(f"/static/tools/wonderland/music/{name}.m4a")
        assert r.status_code == 200 and r.headers["content-type"].startswith("audio/"), name
        assert 150_000 < len(r.content) < 600_000, (name, len(r.content))
    assert "/static/tools/wonderland/music/" in js, "the music path points at the game's assets"
    assert "Paper Piano" in js, "the game's own piano stays in the list"


@pytest.mark.private
def test_the_map_names_lands_by_their_doors_in_the_source():
    over = (SRC / "app" / "game" / "wonderland" / "wonderland-overlays.tsx").read_text(encoding="utf-8")
    # a name sat above the land's explored cells and was pushed to the map's edge when that spot was off it
    assert "const a = acc.get(b) ?? { x: 0, z: Infinity, n: 0 };" not in over
    assert "doors > 0" in over and "l.doors > o.doors" in over, "one name per land, on the patch with most of its doors"
    tracks = (ENGINE / "audio" / "tracks.js").read_text(encoding="utf-8")
    picks = (SRC.parent / "music.py").read_text(encoding="utf-8")
    ids = re.findall(r"id: '([a-z-]+)'", tracks)
    assert ids[-1] == "piano" and all(f'"{i}":' in picks for i in ids[:-1]), "tracks.js and music.py list the same pieces"


def test_the_phone_gets_a_thumb_stick_and_a_sharper_picture():
    # the owner's iPhone recording (2026-12-20): a thumb stick walks Alice, and Alice and the Rabbit read soft
    js = GAME.read_text(encoding="utf-8")
    for tid in ("wonderland-stick", "wonderland-stick-knob", "Move the stick to walk"):
        assert tid in js, tid
    atlas = json.loads((pw.DIR / "atlas" / "atlas-alice.json").read_text(encoding="utf-8"))
    assert atlas["size"][0] == 4096, "the full-size atlas: every pixel of the sprite sheets"
    assert atlas["sprites"]["alice_stand"]["rect"][3] >= 370 and atlas["sprites"]["rabbit_sit"]["rect"][3] >= 320
    assert 1_000_000 < (pw.DIR / "atlas" / "atlas-alice.webp").stat().st_size < 2_000_000


@pytest.mark.private
def test_the_phone_ring_stick_and_sharpness_in_the_source():
    shared = (ENGINE / "core" / "config" / "shared.js").read_text(encoding="utf-8")
    assert "REVEAL_RADIUS = LANDSCAPE ? 2.0 : 1.6;" in shared, "a phone frame is ~1.4 tiles wide: a 3-tile ring stood every tile on it"
    render = (ENGINE / "core" / "config" / "render.js").read_text(encoding="utf-8")
    low = next(line for line in render.splitlines() if line.strip().startswith("low: {"))
    assert "maxDpr: 3" in low and "sharpen: true" in low
    gov = (ENGINE / "render" / "governor.js").read_text(encoding="utf-8")
    assert "SHARP_STEPS = [3, 2, 1.5, 1]" in gov and "START_STEP = 2" in gov, "3x only after a fast sample"
    controls = (ENGINE / "player" / "controls.js").read_text(encoding="utf-8")
    assert "setStick(x, y)" in controls and "stickRun" in controls
    tool = (SRC.parent / "atlas.cjs").read_text(encoding="utf-8")
    assert "process.env.SCALE || 1" in tool and "process.env.ATLAS_W || 4096" in tool
