"""You pick your own face on the Help desk (2026-12-07; UAT row 442).

Nine looks, each drawn in the three skins by scripts/make_art.py: short, long, curly and side-part hair, a headscarf,
a grey beard with glasses, straight bangs and braids (2026-12-13), and a middle part (2026-12-19), over skin tones from light to deep. Each keeps the Support badge and shirt; none wears a headset (the owner, 2026-12-12).
"""
import json
import re

import pytest

import server

ROOT = server.ROOT
WEB = ROOT / "web"
read = lambda p: (WEB / p).read_text(encoding="utf-8")


def _looks():
    """TEAM_LOOKS from web/faces.js, as a dict."""
    js = read("faces.js")
    body = js[js.index("window.TEAM_LOOKS = {") + len("window.TEAM_LOOKS = "):]
    body = body[:body.index("};") + 1]
    return json.loads(re.sub(r'(\b[a-z][\w-]*):', r'"\1":', body.replace("\n", " ")))


def _shapes(svg):
    return re.sub(r'aria-label="[^"]*"', "", svg)


def test_the_page_list_matches_the_looks_make_art_draws():
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_art", ROOT / "scripts" / "make_art.py")
    art = importlib.util.module_from_spec(spec); spec.loader.exec_module(art)
    looks = _looks()
    assert list(looks) == ["you", *art.LOOKS]
    assert all(looks[k] == art.LOOKS[k][0] for k in art.LOOKS)


@pytest.mark.parametrize("skin", ["", "-soft", "-paper"])
def test_every_look_is_drawn_in_every_skin_and_no_two_match(skin):
    seen = set()
    for k in _looks():
        svg = read(f"art/{k}{skin}.svg")
        assert 'aria-label="You, on the Support team"' in svg
        assert "M35 57C35 35" not in svg and "#374151" not in svg  # no headset band, in any skin
        assert "M74 102.5h10" in svg or "M57 84.5h10" in svg  # the badge
        seen.add(_shapes(svg))
    seen.add(_shapes(read(f"art/riley{skin}.svg")))
    assert len(seen) == len(_looks()) + 1  # all different, and none is Riley


def test_the_skin_switch_knows_the_looks():
    rx = re.search(r"window\.SKIN_ART = /(.+)/;", read("faces.js")).group(1).replace("\\.", ".")
    for k in _looks():
        assert re.match(rx, k) and re.match(rx, f"{k}-paper.svg")


def test_your_face_on_the_desk_is_a_button_that_opens_the_looks():
    page = read("desk.html")
    assert 'id="me-face" aria-expanded="false" aria-controls="looks"' in page and 'id="looks" role="group"' in page
    assert "window.TEAM_ART = b.dataset.look;" in page and 'e.key === "Escape"' in page
    js = read("faces.js")
    assert 'localStorage.getItem("cl.face")' in js and "Object.hasOwn(window.TEAM_LOOKS" in js  # a bad saved value falls back to you


def test_the_store_chat_and_your_card_on_learn_use_the_face_you_picked():
    assert "art: TEAM_ART" in read("widget.js")
    assert 'window.TEAM_ART || "you"' in read("you.html") and "art(`${look}.svg`)" in read("you.html")


def test_the_nine_faces_and_your_photo_sit_in_two_rows_of_five():
    # Wrapping left Braids alone on the Help desk's second row on a phone (2026-12-13; UAT rows 442 and 609). Nine
    # drawn faces, and your Google photo makes ten (the owner: "add two more avatar like chinese male + email profile
    # image", 2026-12-19; UAT row 772)
    assert len(_looks()) == 9
    assert "grid-template-columns: repeat(5, max-content)" in read("style.css").split(".hd-faces {")[1].split("}")[0]
    assert '<span class="hd-faces">' in read("desk.html")  # its own grid: the line over the faces spanning the columns widened them
    assert "grid-template-columns: repeat(5, 52px)" in read("you.html").split(".me-looks {")[1].split("}")[0]


def test_your_google_photo_is_a_face_to_pick_once_you_are_signed_in():
    js, acct = read("faces.js"), read("account.js")
    assert 'window.TEAM_LOOKS.photo = "Your photo"' in js and 'localStorage.getItem("cl.photo")' in js
    assert 'file === "photo.svg"' in js and "`/api/me/photo?v=" in js  # from our own address: Google never hears which page
    # account.js keeps the address while you're signed in with a photo, and drops it when you're not
    assert 'set.call(localStorage, "cl.photo", now)' in acct and 'remove.call(localStorage, "cl.photo")' in acct
    from agent import accounts
    assert accounts.KEY.fullmatch("cl.face") and not accounts.KEY.fullmatch("cl.photo")  # the photo's address is never saved to the account


def test_the_row_of_looks_stays_shut_until_you_press_your_face():
    # .hd-looks is display:flex, which beat the hidden attribute: the row showed from the start and never shut (UAT row 442)
    assert ".hd-looks[hidden] { display: none; }" in read("style.css")
