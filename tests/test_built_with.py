"""The Agent page's "Penny's stack" panel (UAT row 364).

Six tiles, one per piece of the stack, each opening the unit that teaches it, then a line on why there's no agent
framework that links Unit 19's framework map. The unit numbers are typed in agent.html, so this checks them against
the sidebar's order: a unit added or moved can't leave a tile saying the wrong number.
"""
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")


def stack():
    src = PAGE[PAGE.index("const STACK = ["):PAGE.index("const built = ")]
    return re.findall(r'icon: "([^"]+)", role: "([^"]+)", what: "([^"]+)".*?go: "([^"]+)", href: "([^"]+)"', src)


def test_six_pieces_each_with_a_drawn_sticker_and_a_unit():
    rows = stack()
    assert len(rows) == 6
    assert len({r[0] for r in rows}) == 6  # a different sticker for each
    stickers = PAGE[PAGE.index("const STICKER = {"):PAGE.index("const sticker = ")]
    for icon in [r[0] for r in rows] + ["piece"]:  # the six, and the one by Why no agent framework?
        assert re.search(rf"^    {icon}: `", stickers, re.M), icon


def test_no_emoji_left_in_the_panel():
    # An emoji draws differently on every phone, so the panel uses drawings (row 403).
    src = PAGE[PAGE.index("const STACK = ["):PAGE.index("function draw(a)")]
    assert not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", src)
    assert "bw-emoji" not in src and 'sticker("piece")' in src


def test_cream_paper_outlines_the_stickers_and_the_others_do_not():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    assert ".bw-ico .o { stroke: none; }" in css  # Classic and Soft flat: color shapes, no outline
    assert ':where([data-skin="paper"]) .bw-ico .o { stroke: var(--bw-ink);' in skins
    assert ':where([data-skin="soft"]) .bw-ico' not in skins


def test_a_short_title_and_one_word_roles():
    assert "<h3>3. ${bot}'s stack</h3>" in PAGE and "small enough to read" not in PAGE
    assert [r[1] for r in stack()] == ["Brain", "Loop", "Search", "Data", "Site", "Checks"]


def test_each_tile_names_the_unit_its_link_opens():
    named = {h: f"Unit {i} · {n}" for i, (_, h, n) in enumerate(server._units())}
    for _, _, what, go, href in stack():
        assert named.get(href) == go, (what, go, href)


def test_it_sits_between_the_quiz_and_where_next():
    assert re.search(r"\+ quiz\(\)\s*\+ built\(bot\)\s*\+ `<section class=\"panel ag-next\">", PAGE)


def test_why_no_framework_links_the_framework_map():
    src = PAGE[PAGE.index("const built = "):PAGE.index("function draw(a)")]
    assert 'href="/learn/beyond#names"' in src
    for fw in ("OpenAI Agents SDK", "LangGraph", "Google ADK"):
        assert fw in src
    assert re.search(r'id: "names"', (ROOT / "web" / "learn" / "beyond.html").read_text(encoding="utf-8"))
