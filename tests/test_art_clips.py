"""The Art page's cards play what each piece does (the owner, 2026-12-20: "Clips that play", not a carousel of stills):
three clips per card from web/art/clips/, a label for each, and web/art-clips.js to play them. UAT row 826."""
import re

from fastapi.testclient import TestClient

import server
from workshop import art

client = TestClient(server.app)
JS = (art.seo.ROOT / "web" / "art-clips.js").read_text(encoding="utf-8")


def test_each_card_has_three_clips_with_their_labels():
    page = client.get(art.PATH).text
    cards = re.findall(r'<li id="[\w-]+".*?</li>', page, flags=re.S)
    assert len(cards) == len(art.PIECES) == 4
    for card, (*_, key, _line) in zip(cards, art.PIECES):
        tabs = re.findall(r'<button type="button" aria-pressed="false" data-clip="(/static/art/clips/[\w-]+\.webp)\?v=\w{10}" '
                          r'data-still="(/static/art/clips/[\w-]+\.jpg)\?v=\w{10}" data-ms="(\d+)">([^<]+)</button>', card)
        assert [t[3] for t in tabs] == [label for _, label in art.CLIPS[key]], card[-600:]
        for clip, still, ms, _ in tabs:
            assert client.get(clip).status_code == 200 and client.get(still).status_code == 200
            assert 3000 <= int(ms) <= 15000, (clip, ms)  # what the player waits before the next one
        # the layer over the picture never takes a click from it, and a screen reader hears the labels, not the layer
        assert '<span class="ac-clip" aria-hidden="true" hidden>' in card and 'role="group" aria-label="See ' in card
    assert '<script src="/static/art-clips.js?v=' in page


def test_the_clips_are_small_and_only_the_feature_ones():
    """Each clip is 480 wide (scripts/uat/art_demos.py SITE_W) and under 1.3 MB; the phone clips, which are tall, stay in
    the repos' READMEs, so the folder holds just the twelve the cards play, each with its still."""
    names = {f"{art.CODE[k]}-{c}" for k, cs in art.CLIPS.items() for c, _ in cs}
    files = {p.name for p in art.CLIP_DIR.iterdir()}
    assert files == {f"{n}.{x}" for n in names for x in ("webp", "jpg")}, files ^ {f"{n}.{x}" for n in names for x in ("webp", "jpg")}
    for n in names:
        data = (art.CLIP_DIR / f"{n}.webp").read_bytes()
        assert len(data) < 1_300_000 and b"ANMF" in data, n


def test_the_player_waits_for_you_and_respects_less_motion():
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in JS and "if (still.matches) { fg.src = b.dataset.still; return; }" in JS
    assert "navigator.connection?.saveData" in JS, "Save-Data: a phone waits for a tap"
    assert 'li.addEventListener("mouseenter", play)' in JS and 'li.addEventListener("mouseleave", stop)' in JS
    assert "new IntersectionObserver" in JS and "threshold: 0.6" in JS
    assert "fetch(url)" in JS and "URL.createObjectURL(blob)" in JS, "fetched once, when it's about to play; a new address restarts it"
    css = client.get(art.PATH).text
    assert ".bl-art :is(.ac-clip, .ac-tabs) { position: absolute; top: 0; left: 0; right: 0; aspect-ratio: 4 / 3; pointer-events: none; }" in css
    assert ".bl-art .ac-tabs button { pointer-events: auto;" in css
