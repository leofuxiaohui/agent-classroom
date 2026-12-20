"""Starlight Tree (/art/starlight-tree, workshop/starlight.py): its gifts are the Gesture Tree's 3D boxes
(web/tools/starlight-boxes.js) holding the Gesture Tree's six pictures, and its Gifts setting adds the Starlight Tree's
own six as gifts 7 to 12 (the owner, 2026-12-19). scripts/uat/starlight.py plays it in a browser."""
import json
import re
import shutil
import subprocess

import pytest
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
    assert "const PLACES = Array.from({length: 12}" in scene, "a place on the tree for each of 12 gifts"
    # they hang inside the branches: smaller near the top, and in by their own half width
    assert "const grow = .62 + .45*h;" in scene and "(.394*h + .011)*.92 - half" in scene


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


def mine_in_node(script: str):
    """Run web/tools/starlight-mine.js's plain functions in node, at a pretend address."""
    src = (f'globalThis.location = {{origin: "https://agentclassroom.dev", pathname: "{starlight.PATH}", search: "", hash: ""}};'
           f'const m = await import({json.dumps((TOOLS / "starlight-mine.js").as_uri())});'
           f'console.log(JSON.stringify(await (async () => {{ {script} }})()));')
    out = subprocess.run(["node", "--input-type=module", "-e", src], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run starlight-mine.js")
def test_a_shared_link_carries_the_tree_and_only_plain_words():
    """Share your tree (the owner, 2026-12-20): the link's # holds the colors, gifts and greeting, never more."""
    got = mine_in_node("""
      const url = m.link({theme: "berry", count: 9, words: "Merry Christmas, Mom", density: 2000});
      return {url, back: m.fromLink(url.split("#")[1]), bad: m.fromLink("#c=red&g=13&m=%0A%0A"),
              long: m.clean("x".repeat(60)), lines: m.clean("  Merry\\n\\tChristmas  "), plain: m.link({theme: "pine", count: 6, words: ""})};""")
    assert got["url"] == "https://agentclassroom.dev/art/starlight-tree#c=berry&g=9&m=Merry+Christmas%2C+Mom"
    assert got["back"] == {"theme": "berry", "count": 9, "words": "Merry Christmas, Mom"}
    assert got["bad"] == {}, "a color, count or greeting the tree doesn't have is left out"
    assert got["long"] == "x" * 40 and got["lines"] == "Merry Christmas"
    assert got["plain"].endswith("#c=pine&g=6"), "no greeting, no m="


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run starlight-mine.js")
def test_the_title_is_merry_christmas_until_6_january_then_let_it_snow():
    got = mine_in_node("""
      const at = (y, mo, d) => m.greetingFor(m.season(new Date(y, mo, d), null));
      return [at(2026, 11, 1), at(2027, 0, 6), at(2027, 0, 7), at(2026, 10, 30), m.greetingFor(m.season(new Date(2026, 6, 1), "christmas"))];""")
    assert got == ["Merry Christmas", "Merry Christmas", "Let it snow", "Let it snow", "Merry Christmas"]


def test_the_page_has_share_save_picture_the_star_and_a_greeting():
    page = client.get(starlight.PATH).text
    assert "window.Share = {" in page, "the site's share menu is on the page (web/share.js)"
    for needle in ('id="share"', 'id="snap"', 'id="star"', 'id="greet"', '<dialog id="greeting-box"', 'maxlength="40"'):
        assert needle in page, needle
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert 'addEventListener("hashchange"' in js, "a link pasted into an open tab opens its tree"
    assert "if (location.hash) history.replaceState" in js, "once you change it, the tree is yours, not the link's"
    assert '$("words").textContent = state.words || usual;' in js, "the greeting is text, never HTML"
