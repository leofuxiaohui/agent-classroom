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
    assert "count:6," in js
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
      const fw = m.link({theme: "pine", count: 6, words: "", fireworks: 75});
      const off = m.link({theme: "pine", count: 6, words: "", fireworks: 0}), few = m.link({theme: "pine", count: 6, words: "", fireworks: 25});
      return {url, fw, off, few, offBack: m.fromLink(off.split("#")[1]), fwBack: m.fromLink(fw.split("#")[1]), back: m.fromLink(url.split("#")[1]), bad: m.fromLink("#c=red&g=13&m=%0A%0A&f=60"),
              long: m.clean("x".repeat(60)), lines: m.clean("  Merry\\n\\tChristmas  "), plain: m.link({theme: "pine", count: 6, words: ""})};""")
    assert got["url"] == "https://agentclassroom.dev/art/starlight-tree#c=berry&g=9&m=Merry+Christmas%2C+Mom"
    assert got["back"] == {"theme": "berry", "count": 9, "words": "Merry Christmas, Mom"}
    assert got["fw"].endswith("#c=pine&g=6&f=75") and got["fwBack"]["fireworks"] == 75, "fireworks ride along"
    assert got["few"].endswith("#c=pine&g=6"), "the usual Few needs no f="
    assert got["off"].endswith("#c=pine&g=6&f=0") and got["offBack"]["fireworks"] == 0, "Off travels too"
    assert got["bad"] == {}, "a color, count, fireworks step or greeting the tree doesn't have is left out"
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
    for needle in ('id="share"', 'id="star"', '<span id="words" role="button" tabindex="0"', '<dialog id="greeting-box"', 'maxlength="40"',
                   '<input id="ownWords" type="text" maxlength="40"', 'id="fireworks" type="range" min="0" max="100" step="25" value="25"',
                   '<select id="tune">'):
        assert needle in page, needle
    assert 'id="greet"' not in page, "no pencil: the title itself opens the greeting (the owner, 2026-12-20)"
    assert 'id="snap"' not in page, "Save picture lives in the Share menu, not a button of its own (the owner, 2026-12-20)"
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert 'more: [save]' in js and 'label: "Save picture"' in js
    assert 'if (!typing) $("ownWords").value = state.words;' in js, "the settings' greeting and the title's stay the same"
    assert 'addEventListener("hashchange"' in js, "a link pasted into an open tab opens its tree"
    assert "if (location.hash) history.replaceState" in js, "once you change it, the tree is yours, not the link's"
    assert '$("words").textContent = state.words || usual;' in js, "the greeting is text, never HTML"


def test_the_share_menu_takes_a_page_s_own_items_first():
    """Save picture sits in the Starlight Tree's Share menu; on a phone that menu offers Share link… for the sheet,
    and a page without items of its own still goes straight to the sheet (the blog, a unit's end)."""
    js = (ROOT / "web" / "share.js").read_text(encoding="utf-8")
    assert 'data-more="${i}"' in js and "sys() && more.length ?" in js and "Share link…" in js
    assert "if (sys() && !opt.more?.length) return sheet(btn, opt);" in js


def test_hand_gestures_answer_quickly():
    """The lag the owner felt (2026-12-20): a frame goes as soon as the last answer is back, the GPU is tried
    first and left for the CPU when it's slow, short holds, a smooth two-finger turn and a scatter that starts at once."""
    hands = (TOOLS / "starlight-hands.js").read_text(encoding="utf-8")
    assert "frameRate: {ideal: 30}" in hands and "requestVideoFrameCallback" in hands
    assert "lastTime + 66" not in hands, "no fixed wait between frames"
    assert '"#cpu"' in hands and '[4] > 45) self.postMessage("slow")' in hands
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert "const HOLD = {palm: 60, fist: 60, pinch: 90};" in js and "now-since < 125" not in js
    assert "state.turn = Math.abs(off) < .05 ? 0" in js and "state.angle += (x-.5)*.36" not in js
    scene = (TOOLS / "starlight-scene.js").read_text(encoding="utf-8")
    assert "if (state.turn) state.angle += state.turn * dt;" in scene
    assert "mix + (target-mix)*(1-Math.exp(-dt*4.2))" in scene, "the lights leave at once and slow as they land"


def test_fireworks_go_off_behind_the_tree_and_on_a_tap():
    scene = (TOOLS / "starlight-scene.js").read_text(encoding="utf-8")
    body = scene[scene.index("  function draw(now)"):]
    assert body.index("fireworks(dt, moving);") < body.index("layer("), "drawn before the tree, so behind it"
    assert "if (calm) {" in scene[scene.index("function fireworks"):], "with less motion, a bloom in place"
    assert "invalidate.launch" in scene
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert "redraw.launch(event.clientX - r.left, event.clientY - r.top);" in js
    assert '"fireworks"' in js.split("const RANGES")[1].split("\n")[0], "kept with the other settings"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to read the carols")
def test_the_music_box_plays_six_carols_in_whole_bars():
    """The owner picked the classic five and Joy to the World (2026-12-20): every bar but a pickup fills its meter."""
    out = subprocess.run(["node", "--input-type=module", "-e",
        f"const m = await import({json.dumps((TOOLS / 'starlight-music.js').as_uri())});"
        "console.log(JSON.stringify(m.SONGS.map(s => [s.name, m.bars(s).map(b => b.length)])));"],
        capture_output=True, text=True, encoding="utf-8", check=True)
    songs = json.loads(out.stdout)
    assert [n for n, _ in songs] == ["Jingle Bells", "We Wish You a Merry Christmas", "Deck the Halls", "O Christmas Tree",
                                     "Silent Night", "Joy to the World"]
    for name, lengths in songs:
        meter = max(lengths)
        assert meter in (3, 4) and all(n == meter for n in lengths if n != 1), (name, lengths)   # 1: a pickup bar
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert '<option value="-1">All carols, in turn</option>' in js and "tree.tune = Number" in js


def test_few_fireworks_only_where_tapped_and_the_picture_has_no_credit_line():
    scene = (TOOLS / "starlight-scene.js").read_text(encoding="utf-8")
    assert "if (moving && state.fireworks > 25 && elapsed >= nextShell)" in scene, "Few: none go off on their own"
    mine = (TOOLS / "starlight-mine.js").read_text(encoding="utf-8")
    assert "agentclassroom.dev" not in mine, "a saved picture carries no watermark (the owner, 2026-12-20)"
    assert "if (s.v !== 2) delete s.fireworks;" in mine, "an old saved Off was only the old start, so Few wins"


def test_on_a_tv_the_buttons_fade_and_full_screen_hides_them_at_once():
    css = (TOOLS / "starlight.css").read_text(encoding="utf-8")
    assert "#night.idle :is(.top, .bottom) { opacity: 0; pointer-events: none; }" in css
    assert "#night.idle, #night.idle * { cursor: none; }" in css
    js = (TOOLS / "starlight.js").read_text(encoding="utf-8")
    assert "idleTimer = setTimeout(rest, 5000);" in js
    assert "await $(\"night\").requestFullscreen(); rest(true);" in js
