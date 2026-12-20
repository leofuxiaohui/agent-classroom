"""Starlight Tree (/art/starlight-tree, workshop/starlight.py): its gifts are the Gesture Tree's 3D boxes
(web/tools/starlight-boxes.js) holding the Gesture Tree's six pictures, and its Gifts setting adds the Starlight Tree's
own six as gifts 7 to 12 (the owner, 2026-12-19). scripts/uat/starlight.py plays it in a browser."""
import re

from fastapi.testclient import TestClient

import server
from agent.config import ROOT
from workshop import gesture_tree, starlight

TOOLS = ROOT / "web" / "tools"
client = TestClient(server.app)


def test_gifts_one_to_six_hold_the_gesture_trees_pictures_and_captions():
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    block = js[js.index("const fromGestureTree"):js.index("const starlight")]
    assert re.findall(r'\["#[0-9a-f]{6}", "([^"]+)"\]', block) == gesture_tree.GIFTS
    assert '"/static/tools/tree/gift-" + (i+1) + ".webp"' in block
    for n in range(1, 7):
        assert (TOOLS / "tree" / f"gift-{n}.webp").exists()
    # the box colors are the Gesture Tree's, in its order
    tree = (TOOLS / "tree.js").read_text(encoding="utf-8")
    colors = re.search(r"const BOX = \[(.*?)\]", tree)[1].replace('"', "").replace(" ", "").split(",")
    assert re.findall(r'\["(#[0-9a-f]{6})"', block) == colors


def test_the_gifts_setting_runs_from_six_to_twelve_and_starts_at_six():
    page = client.get(starlight.PATH).text
    slider = re.search(r'<input id="count"[^>]*>', page)[0]
    for attr in ('min="6"', 'max="12"', 'value="6"', 'type="range"'):
        assert attr in slider
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert "count:6}" in js
    scene = (TOOLS / "starlight-scene.js").read_text(encoding="utf-8")
    places = re.search(r"const PLACES = \[(.*?)\];", scene, re.S)[1]
    assert len(re.findall(r"\[[-.\d]+,[-.\d]+\]", places)) == 12, "a place on the tree for each of 12 gifts"


def test_the_boxes_use_this_sites_three_js_and_keep_the_parcels_as_a_fallback():
    page = client.get(starlight.PATH).text
    assert '<link rel="modulepreload" href="/static/tools/vendor/three.module.js">' in page
    boxes = (TOOLS / "starlight-boxes.js").read_text(encoding="utf-8")
    assert 'import("/static/tools/vendor/three.module.js")' in boxes and "https://" not in boxes
    css = (TOOLS / "starlight.css").read_text(encoding="utf-8")
    assert "#gifts:not(.flat) .gift svg { visibility: hidden; }" in css
    # the boxes are painted into the tree's own canvas in depth order, so the branches in front glow over them
    scene = (TOOLS / "starlight-scene.js").read_text(encoding="utf-8")
    assert "places[a].z - places[b].z" in scene and "layer(lo, hi)" in scene


def test_the_gifts_setting_shows_its_number():
    page = client.get(starlight.PATH).text
    assert '<output id="countShown" for="count">6</output>' in page
    assert '$("countShown").value = giftCount();' in (TOOLS / "starlight.js").read_text(encoding="utf-8")
