"""Draws the pop-up card maker's art (web/tools/popup/) and writes its catalog, web/tools/popup/items.json.

    uv run python scripts/make_popup_art.py                 # the SVG trees and stickers, and items.json
    uv run python scripts/make_popup_art.py --sheets DIR    # also cut Codex's sheets in DIR into one WebP per sticker

Half the art is drawn here in code: six graphic trees, baubles, stars, bows, hearts, snowflakes and strings of lights
(each string of bulbs has a lit twin, <id>-on.svg, that the card swaps in when you pull the heart cord). The other
half came from Codex (scripts/gen_image.py) as transparent pictures: six textured trees, one per file, and four sticker
sheets on a grid (animals, ornaments, gifts and treats, lettering). --sheets cuts each grid cell to its drawing and
saves it as WebP; the sheets themselves aren't committed, only what this cuts from them.
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "tools" / "popup"

RED, CHERRY, PINK, ROSE, BLUSH = "#b3162f", "#d42b45", "#ee7f9b", "#f4a6b8", "#fbd3dc"
CREAM, GOLD, GOLD_D, SAGE, GREEN, PINE = "#fbf3e6", "#e9b949", "#c98f1f", "#8fb08a", "#3e7d55", "#24573d"


def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            + (f"<defs>{defs}</defs>" if defs else "") + body + "</svg>\n")


def f(n):
    return f"{n:.1f}".rstrip("0").rstrip(".")


# ---- stickers -------------------------------------------------------------------------------------------------------
def bauble(key, base, light, pattern=""):
    g = f"g{key}"
    defs = (f'<radialGradient id="{g}" cx="38%" cy="34%" r="70%"><stop offset="0" stop-color="{light}"/>'
            f'<stop offset="1" stop-color="{base}"/></radialGradient><clipPath id="c{key}"><circle cx="50" cy="66" r="40"/></clipPath>')
    pat = ""
    if pattern == "dots":
        pat = "".join(f'<circle cx="{x}" cy="{y}" r="4.2" fill="{CREAM}" opacity=".9"/>'
                      for x, y in ((30, 50), (54, 42), (72, 58), (40, 72), (62, 82), (28, 88), (78, 86), (50, 100), (20, 68)))
    elif pattern == "stripes":
        pat = "".join(f'<rect x="{x}" y="10" width="9" height="140" fill="{CREAM}" transform="rotate(32 50 66)"/>' for x in range(-30, 140, 24))
    elif pattern == "band":
        zig = " ".join(f"{x},{62 + (6 if i % 2 else -6)}" for i, x in enumerate(range(6, 100, 8)))
        pat = (f'<rect x="0" y="54" width="100" height="22" fill="{GOLD}"/>'
               f'<polyline points="{zig}" fill="none" stroke="{CREAM}" stroke-width="3" stroke-linejoin="round"/>')
    elif pattern == "heart":
        pat = f'<path d="M50 84 C30 70 30 54 41 54 C46 54 49 58 50 61 C51 58 54 54 59 54 C70 54 70 70 50 84Z" fill="{CREAM}"/>'
    body = (f'<circle cx="50" cy="8" r="5" fill="none" stroke="{GOLD_D}" stroke-width="3"/>'
            f'<rect x="40" y="13" width="20" height="14" rx="3" fill="{GOLD}"/><rect x="40" y="22" width="20" height="4" fill="{GOLD_D}"/>'
            f'<circle cx="50" cy="66" r="40" fill="url(#{g})"/><g clip-path="url(#c{key})">{pat}</g>'
            '<ellipse cx="35" cy="47" rx="10" ry="6" fill="#fff" opacity=".45" transform="rotate(-30 35 47)"/>')
    return svg(100, 108, body, defs)


def star_points(cx, cy, r1, r2, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.radians(rot + i * 180 / n)
        pts.append(f"{f(cx + r * math.cos(a))},{f(cy + r * math.sin(a))}")
    return " ".join(pts)


def star(fill, inner):
    return svg(100, 100, f'<polygon points="{star_points(50, 53, 44, 19)}" fill="{fill}" stroke="{fill}" stroke-width="7" stroke-linejoin="round"/>'
                         f'<polygon points="{star_points(50, 53, 24, 10)}" fill="{inner}" opacity=".55"/>')


def sparkle(fill, n=4, r2=9):
    return svg(100, 100, f'<polygon points="{star_points(50, 50, 46, r2, n)}" fill="{fill}" stroke="{fill}" stroke-width="3" stroke-linejoin="round"/>')


def topper(lit):
    glow = ""
    defs = ('<radialGradient id="tg"><stop offset="0" stop-color="#fff6c8"/><stop offset=".45" stop-color="#ffe27a" stop-opacity=".7"/>'
            '<stop offset="1" stop-color="#ffd23f" stop-opacity="0"/></radialGradient>')
    if lit:
        rays = "".join(f'<line x1="70" y1="72" x2="{f(70 + 66 * math.cos(math.radians(a)))}" y2="{f(72 + 66 * math.sin(math.radians(a)))}" '
                       f'stroke="#fff1b0" stroke-width="3" stroke-linecap="round" opacity=".8"/>' for a in range(0, 360, 30))
        glow = f'<circle cx="70" cy="72" r="68" fill="url(#tg)"/>{rays}'
    fill, inner = ("#ffd84a", "#fff6c8") if lit else (GOLD, "#fff1c2")
    return svg(140, 140, glow + f'<polygon points="{star_points(70, 74, 46, 20)}" fill="{fill}" stroke="{GOLD_D if not lit else fill}" '
                                f'stroke-width="5" stroke-linejoin="round"/><polygon points="{star_points(70, 74, 24, 10)}" fill="{inner}" opacity=".8"/>', defs)


def bow(base, dark):
    loop = "M50 46 C26 14 2 30 12 52 C18 64 36 60 50 50Z"
    tail = "M47 52 L30 94 L39 89 L44 98 L52 56Z"
    inner = "M48 48 C32 30 18 34 20 46"
    body = (f'<path d="{tail}" fill="{dark}"/><path d="{tail}" fill="{dark}" transform="translate(100 0) scale(-1 1)"/>'
            f'<path d="{loop}" fill="{base}"/><path d="{loop}" fill="{base}" transform="translate(100 0) scale(-1 1)"/>'
            f'<path d="{inner}" fill="none" stroke="{dark}" stroke-width="3" stroke-linecap="round" opacity=".6"/>'
            f'<path d="{inner}" fill="none" stroke="{dark}" stroke-width="3" stroke-linecap="round" opacity=".6" transform="translate(100 0) scale(-1 1)"/>'
            f'<rect x="41" y="40" width="18" height="18" rx="6" fill="{base}" stroke="{dark}" stroke-width="2.5"/>')
    return svg(100, 100, body)


def heart(fill, light, pattern=""):
    d = "M50 88 C14 64 4 40 18 24 C30 10 46 18 50 30 C54 18 70 10 82 24 C96 40 86 64 50 88Z"
    pat = ""
    if pattern == "gingham":
        pat = ('<clipPath id="hc"><path d="' + d + '"/></clipPath><g clip-path="url(#hc)" opacity=".38">'
               + "".join(f'<rect x="{x}" y="0" width="7" height="100" fill="#fff"/>' for x in range(0, 100, 14))
               + "".join(f'<rect x="0" y="{y}" width="100" height="7" fill="#fff"/>' for y in range(0, 100, 14)) + "</g>")
    return svg(100, 100, f'<path d="{d}" fill="{fill}"/>{pat}<ellipse cx="30" cy="34" rx="8" ry="5" fill="{light}" opacity=".7" transform="rotate(-35 30 34)"/>')


def snowflake(color, shade):
    arm = ('<line x1="50" y1="50" x2="50" y2="8"/><line x1="50" y1="22" x2="40" y2="13"/><line x1="50" y1="22" x2="60" y2="13"/>'
           '<line x1="50" y1="35" x2="42" y2="28"/><line x1="50" y1="35" x2="58" y2="28"/>')
    arms = "".join(f'<g transform="rotate({a} 50 50)">{arm}</g>' for a in range(0, 360, 60))
    return svg(100, 100, f'<g stroke="{shade}" stroke-width="7" stroke-linecap="round" opacity=".5">{arms}</g>'
                         f'<g stroke="{color}" stroke-width="4.5" stroke-linecap="round">{arms}</g><circle cx="50" cy="50" r="6" fill="{color}"/>')


def garland(kind, colors, lit=False):
    """A string sagging across 300x90: bulbs, beads or pom-poms along it."""
    w, h, y0, sag = 300, 96, 14, 46

    def at(t):
        x = 6 + t * (w - 12)
        y = y0 + sag * 4 * t * (1 - t)
        return x, y

    cord = f'<path d="M6 {y0} Q150 {y0 + sag * 2} 294 {y0}" fill="none" stroke="{PINE}" stroke-width="2.6"/>'
    defs, parts = "", []
    if kind == "bulbs":
        n = 9
        defs = ('<radialGradient id="halo"><stop offset="0" stop-color="#fff8d6" stop-opacity=".95"/>'
                '<stop offset=".4" stop-color="#ffe9a0" stop-opacity=".55"/><stop offset="1" stop-color="#ffe9a0" stop-opacity="0"/></radialGradient>')
        for i in range(n):
            x, y = at((i + 0.5) / n)
            c = colors[i % len(colors)]
            if lit:
                parts.append(f'<circle cx="{f(x)}" cy="{f(y + 13)}" r="17" fill="url(#halo)"/>')
            parts.append(f'<rect x="{f(x - 3.5)}" y="{f(y - 1)}" width="7" height="7" rx="1.5" fill="{PINE}"/>'
                         f'<ellipse cx="{f(x)}" cy="{f(y + 14)}" rx="6.5" ry="9.5" fill="{c}"/>'
                         f'<ellipse cx="{f(x - 2)}" cy="{f(y + 10)}" rx="2" ry="3.4" fill="#fff" opacity="{".95" if lit else ".55"}"/>')
    elif kind == "beads":
        n = 26
        for i in range(n):
            x, y = at(i / (n - 1))
            c = colors[i % len(colors)]
            parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="6" fill="{c}"/><circle cx="{f(x - 2)}" cy="{f(y - 2)}" r="1.8" fill="#fff" opacity=".7"/>')
    elif kind == "poms":
        n = 11
        for i in range(n):
            x, y = at(i / (n - 1))
            if i % 2:
                parts.append(f'<ellipse cx="{f(x)}" cy="{f(y + 2)}" rx="9" ry="4.5" fill="{SAGE}" transform="rotate(25 {f(x)} {f(y)})"/>')
            else:
                parts.append(f'<circle cx="{f(x)}" cy="{f(y + 2)}" r="9" fill="{colors[(i // 2) % len(colors)]}"/>'
                             f'<circle cx="{f(x - 3)}" cy="{f(y - 1)}" r="2.6" fill="#fff" opacity=".55"/>')
    return svg(w, h, cord + "".join(parts), defs)


# ---- trees (300x420, undecorated) -----------------------------------------------------------------------------------
TRUNK = '<rect x="138" y="378" width="24" height="32" rx="4" fill="#8a5a3c"/>'


def tree_spiral():
    pts = []
    for i in range(0, 721):
        t = i / 720
        a = t * 2 * math.pi * 6.5
        r = 8 + 112 * t
        pts.append(f"{f(150 + r * math.sin(a))},{f(46 + 320 * t + 9 * math.cos(a))}")
    p = " ".join(pts)
    return svg(300, 420, TRUNK + f'<polyline points="{p}" fill="none" stroke="{CHERRY}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'
                                 f'<polyline points="{p}" fill="none" stroke="#fff" stroke-width="5" stroke-dasharray="7 12" stroke-linecap="round"/>')


def tree_scallop():
    tiers, body = 6, []
    for i in reversed(range(tiers)):
        top, bot = 40 + i * 54, 40 + i * 54 + 84
        half = 30 + i * 22
        n = 3 + i
        step = 2 * half / n
        d = f"M150 {top} L{f(150 + half)} {bot} "
        for k in range(n):
            x0 = 150 + half - k * step
            d += f"A{f(step / 2)} {f(step / 2.4)} 0 0 1 {f(x0 - step)} {bot} "
        d += "Z"
        body.append(f'<path d="{d}" fill="{PINK}"/>')
        for k in range(n):
            cx = 150 + half - (k + 0.5) * step
            body.append(f'<path d="M{f(cx - step / 3)} {f(bot - 4)} A{f(step / 3)} {f(step / 3.6)} 0 0 0 {f(cx + step / 3)} {f(bot - 4)}" '
                        f'fill="none" stroke="{BLUSH}" stroke-width="3" stroke-linecap="round"/>')
    return svg(300, 420, TRUNK + "".join(body))


def tree_zigzag():
    body = [f'<polygon points="150,30 272,376 28,376" fill="{SAGE}" stroke="{SAGE}" stroke-width="14" stroke-linejoin="round"/>']
    for i in range(1, 8):
        y = 30 + i * 43
        half = (y - 30) / 346 * 122
        n = 2 + i
        pts = [f"{f(150 - half + k * 2 * half / n)},{f(y + (8 if k % 2 else -4))}" for k in range(n + 1)]
        body.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{CREAM}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>')
    return svg(300, 420, TRUNK + "".join(body))


def tree_triangles():
    body = []
    for i, (top, half, c) in enumerate(((160, 132, RED), (96, 104, CHERRY), (34, 76, "#e54a5f"))):
        bot = top + 210 - i * 22
        body.append(f'<polygon points="150,{top} {150 + half},{bot} {150 - half},{bot}" fill="{c}" stroke="{c}" stroke-width="12" stroke-linejoin="round"/>')
    dots = [(150, 120), (122, 190), (180, 176), (150, 236), (104, 280), (196, 268), (150, 318), (84, 340), (216, 336), (128, 352), (176, 356)]
    body += [f'<circle cx="{x}" cy="{y}" r="5" fill="{GOLD}"/>' for x, y in dots]
    return svg(300, 420, TRUNK + "".join(body))


def tree_polka():
    d = "M150 26 C170 120 240 260 262 352 Q264 378 236 380 L64 380 Q36 378 38 352 C60 260 130 120 150 26Z"
    dots = [(150, 96), (134, 150), (168, 168), (120, 214), (178, 226), (150, 262), (96, 290), (204, 286), (132, 318), (180, 340),
            (78, 352), (222, 352), (150, 366)]
    return svg(300, 420, TRUNK + f'<path d="{d}" fill="#9fd8c4"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#fff" opacity=".9"/>' for x, y in dots))


def tree_fishbone():
    lines = [f'<line x1="150" y1="34" x2="150" y2="384"/>']
    for i in range(10):
        y = 54 + i * 33
        half = 22 + i * 11.5
        lines.append(f'<polyline points="{f(150 - half)},{f(y + 26)} 150,{y} {f(150 + half)},{f(y + 26)}" fill="none"/>')
    return svg(300, 420, f'<g stroke="{GREEN}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">{"".join(lines)}</g>'
                         f'<rect x="140" y="384" width="20" height="24" rx="4" fill="#8a5a3c"/>')


# ---- the catalog ------------------------------------------------------------------------------------------------------
# Codex's textured trees, one picture each: (id, label, file in the sheets folder).
CODEX_TREES = [("tinsel", "Pink tinsel", "tree-tinsel"), ("fir", "Snowy fir", "tree-fir"), ("flocked", "Frosted white", "tree-flocked"),
               ("gold", "Gold glitter", "tree-gold"), ("watercolor", "Watercolor", "tree-watercolor"), ("knit", "Knitted", "tree-knit")]
SVG_TREES = [("spiral", "Candy ribbon", tree_spiral), ("scallop", "Pink scallops", tree_scallop), ("zigzag", "Sage zigzag", tree_zigzag),
             ("triangles", "Red triangles", tree_triangles), ("polka", "Mint polka", tree_polka), ("fishbone", "Pine sketch", tree_fishbone)]

# Each sheet's grid, row by row: (sheet, columns, [(id, label, category, width on the tree) ...]).
SHEETS = [
    ("sheet-ornaments", 4, [("glass-pink", "Pink glass bauble", "baubles", .15), ("snow-bauble", "Snowflake bauble", "baubles", .15),
                            ("gold-bauble", "Gold bauble", "baubles", .14), ("swirl-bauble", "Swirl bauble", "baubles", .15),
                            ("snow-globe", "Snow globe", "cozy", .15), ("ginger-house", "Gingerbread house", "cozy", .16),
                            ("toy-car", "Little red car", "cozy", .17), ("nutcracker", "Nutcracker", "cozy", .11),
                            ("bells", "Gold bells", "bows", .17), ("pine-cone", "Pine cone", "nature", .11),
                            ("holly", "Holly", "nature", .15), ("mistletoe", "Mistletoe", "nature", .15),
                            ("stocking", "Stocking", "cozy", .12), ("mitten", "Mitten", "cozy", .12),
                            ("dove", "White dove", "nature", .16), ("wings", "Angel wings", "nature", .18)]),
    ("sheet-treats", 4, [("gift-red", "Red gift", "gifts", .17), ("gift-stripes", "Striped gift", "gifts", .17),
                         ("gift-green", "Green gift", "gifts", .17), ("gift-cream", "Cream gift", "gifts", .17),
                         ("gift-stack", "Gift stack", "gifts", .19), ("hat-box", "Hat box", "gifts", .18),
                         ("gingerbread", "Gingerbread man", "treats", .14), ("candy-cane", "Candy cane", "treats", .1),
                         ("peppermint", "Peppermint", "treats", .11), ("cupcake", "Cupcake", "treats", .13),
                         ("macaron", "Macaron", "treats", .13), ("donut", "Donut", "treats", .13),
                         ("cocoa", "Hot cocoa", "cozy", .14), ("star-cookie", "Star cookie", "treats", .13),
                         ("candy", "Wrapped candy", "treats", .14), ("cake", "Strawberry cake", "treats", .14)]),
    ("sheet-animals", 3, [("robin", "Robin", "animals", .15), ("reindeer", "Reindeer", "animals", .17), ("polar-bear", "Polar bear", "animals", .17),
                          ("penguin", "Penguin", "animals", .15), ("squirrel", "Squirrel", "animals", .16), ("bunny", "Bunny", "animals", .15),
                          ("cat", "Cat in a Santa hat", "animals", .16), ("fox", "Sleepy fox", "animals", .18), ("owl", "Owl", "animals", .14)]),
    ("sheet-words", 3, [("w-joy", "Joy", "words", .26), ("w-noel", "Noel", "words", .28), ("w-love", "with love", "words", .3),
                        ("w-xo", "XO", "words", .22), ("w-merry", "Merry Christmas", "words", .4), ("w-happy", "Happy Holidays", "words", .4),
                        ("w-snow", "Let it snow", "words", .32), ("w-hohoho", "Ho ho ho", "words", .34), ("w-cheers", "Cheers", "words", .34)]),
]

# The stickers drawn here: (id, label, category, width on the tree, svg, lit svg or None).
CODE_STICKERS = [
    ("b-red", "Red bauble", "baubles", .14, lambda: bauble("r", RED, "#f2667b"), None),
    ("b-pink", "Pink dotted bauble", "baubles", .14, lambda: bauble("p", PINK, BLUSH, "dots"), None),
    ("b-stripe", "Striped bauble", "baubles", .14, lambda: bauble("s", CHERRY, "#f27b8c", "stripes"), None),
    ("b-band", "Banded bauble", "baubles", .14, lambda: bauble("b", PINE, "#5f9b78", "band"), None),
    ("b-heart", "Heart bauble", "baubles", .14, lambda: bauble("h", ROSE, "#fde3ea", "heart"), None),
    ("b-gold", "Gold dotted bauble", "baubles", .13, lambda: bauble("g", GOLD_D, "#ffe08a", "dots"), None),
    ("topper", "Tree-top star", "stars", .2, lambda: topper(False), lambda: topper(True)),
    ("s-gold", "Gold star", "stars", .12, lambda: star(GOLD, "#fff1c2"), None),
    ("s-red", "Red star", "stars", .12, lambda: star(CHERRY, "#ffc2cc"), None),
    ("s-pink", "Pink star", "stars", .12, lambda: star(ROSE, "#fff"), None),
    ("s-twinkle", "Gold twinkle", "stars", .1, lambda: sparkle(GOLD), None),
    ("s-white", "White twinkle", "stars", .1, lambda: sparkle("#fff"), None),
    ("s-burst", "Starburst", "stars", .12, lambda: sparkle("#f6c453", 8, 18), None),
    ("bow-red", "Red bow", "bows", .16, lambda: bow(CHERRY, RED), None),
    ("bow-pink", "Pink bow", "bows", .16, lambda: bow(ROSE, PINK), None),
    ("bow-green", "Green bow", "bows", .16, lambda: bow("#4f9a6a", PINE), None),
    ("bow-gold", "Gold bow", "bows", .16, lambda: bow(GOLD, GOLD_D), None),
    ("l-red", "Red lights", "lights", .62, lambda: garland("bulbs", [CHERRY, "#e8455c"]), lambda: garland("bulbs", ["#ff4a64", "#ff7a8c"], True)),
    ("l-multi", "Colored lights", "lights", .62, lambda: garland("bulbs", [CHERRY, GOLD, "#4f9a6a", PINK]),
     lambda: garland("bulbs", ["#ff4a64", "#ffd84a", "#62d18e", "#ff9ab5"], True)),
    ("l-warm", "Warm white lights", "lights", .62, lambda: garland("bulbs", ["#f3e3b5"]), lambda: garland("bulbs", ["#fff6cf"], True)),
    ("l-beads", "Red beads", "lights", .62, lambda: garland("beads", [CHERRY, CREAM]), None),
    ("l-pearls", "Pearls", "lights", .62, lambda: garland("beads", ["#fffaf2", "#f6e7d4"]), None),
    ("l-poms", "Pom-pom garland", "lights", .62, lambda: garland("poms", [ROSE, CHERRY, CREAM]), None),
    ("h-red", "Red heart", "hearts", .12, lambda: heart(CHERRY, "#ff9aaa"), None),
    ("h-pink", "Pink heart", "hearts", .12, lambda: heart(ROSE, "#fff"), None),
    ("h-gingham", "Gingham heart", "hearts", .13, lambda: heart(PINK, "#fff", "gingham"), None),
    ("snow-blue", "Blue snowflake", "hearts", .12, lambda: snowflake("#9cc0e6", "#5b86b8"), None),
    ("snow-white", "White snowflake", "hearts", .12, lambda: snowflake("#fff", "#9cc0e6"), None),
    ("snow-gold", "Gold snowflake", "hearts", .12, lambda: snowflake(GOLD, GOLD_D), None),
]

CATEGORIES = [("baubles", "Baubles"), ("stars", "Stars"), ("bows", "Bows & bells"), ("lights", "Lights & garlands"),
              ("gifts", "Gifts"), ("treats", "Treats"), ("cozy", "Cozy things"), ("animals", "Animals"),
              ("nature", "Nature"), ("hearts", "Hearts & snow"), ("words", "Words")]


def cut_sheets(src: Path):
    from PIL import Image
    from PIL.Image import open as load  # a picture, not text: no encoding

    def save(im, name, longest):
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox())
        im.thumbnail((longest, longest), Image.LANCZOS)
        im.save(OUT / f"{name}.webp", "WEBP", quality=84, method=6)
        return round(im.height / im.width, 3)

    ratios = {}
    for key, _, name in CODEX_TREES:
        ratios[f"tree-{key}"] = save(load(src / f"{name}.png").convert("RGBA"), f"tree-{key}", 900)
    for sheet, cols, items in SHEETS:
        im = load(src / f"{sheet}.png").convert("RGBA")
        rows = math.ceil(len(items) / cols)
        cw, ch = im.width / cols, im.height / rows
        for i, (key, *_rest) in enumerate(items):
            r, c = divmod(i, cols)
            cell = im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch)))
            ratios[key] = save(cell, key, 480 if sheet == "sheet-words" else 320)
    (OUT / "ratios.json").write_text(json.dumps(ratios, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sheets", type=Path, help="the folder with Codex's tree-*.png and sheet-*.png")
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.sheets:
        cut_sheets(args.sheets)
    ratios = json.loads((OUT / "ratios.json").read_text(encoding="utf-8"))

    trees = [{"id": k, "label": label, "src": f"tree-{k}.webp", "ratio": ratios[f"tree-{k}"]} for k, label, _ in CODEX_TREES]
    for k, label, draw in SVG_TREES:
        (OUT / f"tree-{k}.svg").write_text(draw(), encoding="utf-8")
        trees.append({"id": k, "label": label, "src": f"tree-{k}.svg", "ratio": 1.4})
    stickers = []
    for k, label, cat, w, draw, lit in CODE_STICKERS:
        body = draw()
        (OUT / f"{k}.svg").write_text(body, encoding="utf-8")
        vw, vh = (float(n) for n in body.split('viewBox="0 0 ', 1)[1].split('"', 1)[0].split())
        item = {"id": k, "label": label, "cat": cat, "w": w, "src": f"{k}.svg", "ratio": round(vh / vw, 3)}
        if lit:
            (OUT / f"{k}-on.svg").write_text(lit(), encoding="utf-8")
            item["lit"] = f"{k}-on.svg"
        stickers.append(item)
    for _, _, items in SHEETS:
        stickers += [{"id": k, "label": label, "cat": cat, "w": w, "src": f"{k}.webp", "ratio": ratios[k]} for k, label, cat, w in items]
    order = {c: i for i, (c, _) in enumerate(CATEGORIES)}
    stickers.sort(key=lambda s: order[s["cat"]])  # stable: each category keeps the order above
    items = {"trees": trees, "categories": [{"id": c, "label": label} for c, label in CATEGORIES], "stickers": stickers}
    (OUT / "items.json").write_text(json.dumps(items, indent=1) + "\n", encoding="utf-8")
    print(f"{len(trees)} trees, {len(stickers)} stickers in {len(CATEGORIES)} categories -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
