"""Gesture Tree: a free holiday toy at /tools/gesture-tree (spec: docs/GESTURE_TREE.md). A Christmas tree of glowing
points that you steer with your hand in front of the camera, or with a mouse or a finger: open your hand and it bursts
into stars, close it and they fly back, point at one of six gifts to open it and a photo pops out.

It has nothing to do with agents (the owner, 2026-12-19). Everything runs in the browser: web/tools/tree.js draws the
scene with three.js (web/tools/vendor/, served from this site), tree_hands.js reads the camera, and tree_music.js plays
the carol. The camera is off until the visitor presses Use my hand; only then does the page load MediaPipe's gesture
model from MediaPipe's own servers (too big for /static, which on Vercel goes through the Python function). The video
never leaves the browser, and a photo you put in a gift stays in its localStorage. This page alone may ask for the
camera: the site's header denies it everywhere else (server.security_headers).

From 7 January to 30 November the same tree is a winter one: "Let it snow", with glass baubles for the gifts.
"""
import hashlib
import html
import json
from functools import lru_cache

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PHOTOS = TOOLS / "tree"
PATH = "/tools/gesture-tree"
NAME = "Gesture Tree"
TITLE = "Gesture Tree: a 3D Christmas tree you control with your hand"
DESCRIPTION = ("A free 3D Christmas tree of 8,000 lights. Open your hand and it bursts into stars, make a fist and "
               "it comes back, point at a gift to open it.")
COURSE: list = []  # a holiday toy: no lesson or post to learn from (its Markdown copy leaves those parts out)
POSTS: list = []
# The camera's permission, for this page only: the rest of the site says camera=() (server.security_headers).
POLICY = "camera=(self), geolocation=(), payment=(), usb=()"
# The six gifts' photos (web/tools/tree/gift-<n>.webp), drawn with Codex in the blog's print style, and their captions.
# They carry no "Made with AI" label: the owner's call (2026-12-19), noted in CLAUDE.md.
GIFTS = ["Cocoa by a frosty window", "A gingerbread house", "Sled day", "A wreath on the door",
         "Stockings by the fire", "A cabin in the snow"]
FAQ = [
    ("How do I play with my hand?", "Press Use my hand and let the browser use your camera. Hold your hand up: open it "
     "and the tree bursts into stars, make a fist and they fly back. Point one finger to move a gold dot, and hold it "
     "on a gift for a moment to open it. Show two fingers and move them left or right to turn the tree. A thumb up "
     "starts or stops the music."),
    ("Can I play without a camera?", "Yes. Drag to turn the tree, scroll or pinch to zoom, press Scatter and Gather, "
     "and click or tap a gift to open it. On a keyboard the arrow keys turn it, S scatters, G gathers, M plays music, "
     "and Tab reaches each gift."),
    ("Does my video go anywhere?", "No. Each camera frame is read in your browser to find your hand, then thrown away. "
     "Nothing is recorded or sent. To find hands, the page loads MediaPipe's gesture model (about 8 MB) from "
     "MediaPipe's servers, and only after you press Use my hand."),
    ("Can I put my own photos in the gifts?", "Yes. Open a gift and press Use my photo. It's shrunk and kept only in "
     "this browser, so it's still there next time; Put back brings the drawing back. Nothing is uploaded."),
    ("What's the music?", "O Christmas Tree, a carol old enough to be free for anyone, played as a music box by your "
     "browser, so there's no sound file to load. It never starts by itself. In ⋯ you can play a song from your own "
     "device instead, and set the volume."),
    ("Why is it slow on my phone?", "Drawing thousands of glowing points takes a good graphics chip. The page starts "
     "with 4,000 on a phone and drops to fewer when frames take too long. In ⋯ you can set how many lights to draw."),
]


@lru_cache(maxsize=32)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    """A file in web/tools/ by its content's hash, so a changed file gets a new address."""
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


# The Share pill's line. The share picture is web/art/gesture-tree-og.jpg, cut from the card's print by hand, like the
# Christmas card's (workshop/holiday_card.py): scripts/make_og.py draws only the course tools' pictures.
CARD = ("Gesture Tree: a Christmas tree you steer with your hand", "Free toy")


def og(base: str) -> str:
    """og:image and twitter:image: the tree of lights, its gifts and an open hand, on cream (1200 x 630)."""
    src = base + seo.stamp_art("/static/art/gesture-tree-og.jpg")
    return (f'<meta property="og:image" content="{src}"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="A Christmas tree of '
            f'gold lights over two gifts, the lights trailing to an open hand"><meta name="twitter:image" content="{src}">')


def share() -> str:
    """The Share pill beside the heading, as seo.tool_share draws every tool's, with this card's line."""
    return (f'<button type="button" class="bl-sh" data-share data-title="{html.escape(CARD[0])}" aria-haspopup="menu" '
            f'aria-expanded="false">{seo._UP}Share</button>')


def gifts() -> list[dict]:
    return [{"src": _v(f"tree/gift-{n}.webp"), "caption": c} for n, c in enumerate(GIFTS, 1)]


def data() -> dict:
    """What tree.js needs: its modules' addresses (stamped, so a change reloads them) and the gifts."""
    return {"three": "/static/tools/vendor/three.module.js", "hands": _v("tree_hands.js"),
            "music": _v("tree_music.js"), "gifts": gifts()}


def markdown() -> str:
    """The page's play list and gifts, for the Markdown copy (free_tools.markdown)."""
    rows = ["| With your hand | With a mouse or a finger | It does |", "|---|---|---|",
            "| Open hand | Scatter | The tree bursts into a slow cloud of stars |",
            "| Fist | Gather | The stars fly back into the tree |",
            "| Point one finger | Move the pointer | A gold dot follows your fingertip; hold it on a gift to open it |",
            "| Two fingers, move left or right | Drag | The tree turns that way |",
            "| Thumb up | Music | Music on or off |"]
    return "## How to play\n\n" + "\n".join(rows) + "\n\nThe six gifts hold: " + ", ".join(GIFTS).lower() + "."


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": NAME, "url": url,
         "description": DESCRIPTION, "applicationCategory": "EntertainmentApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript and WebGL", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("tree", "gesture_tree.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("Playground", "/tools"), (NAME, PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, image=og(base),  # no .md copy: that's for the course tools
                     ld=ld + "".join(f'<link rel="stylesheet" href="{_v(n)}">' for n in ("games.css", "tree.css"))
                     + '<link rel="modulepreload" href="/static/tools/vendor/three.module.js">')
    body = (TOOLS / "tree.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields
    for k, v in {"{SHARE}": share(), "{CODE}": f"{seo.REPO}/blob/main/web/tools/tree.js",
                 "{FAQ}": "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ)}.items():
        body = body.replace(k, v)
    game = json.dumps(data()).replace("</", "<\\/")
    return (head + f"""<body>{seo._bar("tools")}<main class="gm-page tr-page">
{body}</main>{seo.FOOT}
<script id="tr-data" type="application/json">{game}</script>
{seo.TOOL_SHARE_JS}<script type="module" src="{_v("tree.js")}"></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)), headers={"Permissions-Policy": POLICY})
