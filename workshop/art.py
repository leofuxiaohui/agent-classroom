"""Art: pieces that aren't about agents, at /art (the owner, 2026-12-19: "a new tab called Art where we can store art
work which is not very agent related"). Today the Gesture Tree (/art/gesture-tree) and the Pop-up Tree Card
(/art/popup-card); they lived under /tools first, and those addresses redirect here, keeping a shared card's #hash.

Art sits beside Playground in every bar (seo._bar, web/landing.html): where a pointer can hover, a box under it names
each piece with a small tile and a line, and the phone menu folds them under it, as Playground's tools are. Unlike the
tools' engraved prints, each piece shows how it really looks (the owner): web/art/art-<key>.webp on its card,
art-<key>-thumb.webp in the menus and art-<key>-og.jpg when its link is shared, all three screenshots of the live
page taken by scripts/uat/art_shots.py.
"""
import html

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

import seo
from workshop import gesture_tree, popup_card

router = APIRouter()
PATH = "/art"
TITLE = "Art: holiday toys you play with in the browser"
DESCRIPTION = ("Free pieces to play with, not about agents: a 3D Christmas tree you steer with your hand, and a pop-up "
               "tree card you decorate, fold and send.")
# (path, name, what it is, its open button, its key, the menu's short line). The key names its pictures, web/art/art-<key>*.
PIECES = [(gesture_tree.PATH, "Gesture Tree", "A Christmas tree of 8,000 lights you steer with your hand in front of your "
           "camera. Open your palm to scatter them, make a fist to gather them, point at a gift to open its photo.",
           "Play with it", "tree", "Steer a tree of lights by hand"),
          (popup_card.PATH, "Pop-up Tree Card", "Pick a tree, decorate it with stickers, and fold it into a 3D card that "
           "snows and lights up. Save it as a picture or send it as a link.", "Make a card", "popup",
           "Decorate a card, fold it, send it")]
# Where each piece lived before (2026-12-19): a 301 to its new address. A browser keeps the #hash a shared card is in.
OLD = {"/tools/gesture-tree": gesture_tree.PATH, "/tools/popup-card": popup_card.PATH}


def thumb(key: str) -> str:
    """A piece's square tile for the menus (96 px, shown at 32 or 36)."""
    return seo.stamp_art(f"/static/art/art-{key}-thumb.webp")


def og(key: str, base: str, alt: str) -> str:
    """og:image and twitter:image for a piece's page: a screenshot of it (1200 x 630)."""
    src = base + seo.stamp_art(f"/static/art/art-{key}-og.jpg")
    return (f'<meta property="og:image" content="{src}"><meta property="og:image:width" content="1200">'
            f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="{html.escape(alt)}">'
            f'<meta name="twitter:image" content="{src}">')


def _card(path: str, name: str, desc: str, go: str, key: str, _line: str) -> str:
    small, big = (seo.stamp_art(f"/static/art/art-{key}{w}.webp") for w in ("-600", ""))
    pic = (f'<img class="bl-pic" alt="" src="{small}" srcset="{small} 600w, {big} 1200w" '
           'sizes="(max-width: 700px) calc(100vw - 32px), 520px" width="600" height="450" decoding="async">')
    return (f'<li><a href="{path}">{pic}<span><b>{html.escape(name)}</b><span class="bl-stat">{html.escape(desc)}</span></span></a>'
            f'<p class="bl-open"><a class="bl-btn" href="{path}">{html.escape(go)} <span aria-hidden="true">→</span></a></p></li>')


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Art", "url": url, "description": DESCRIPTION,
         "publisher": seo.publisher(base), "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": n, "url": f"{base}{path}", "name": name}
             for n, (path, name, *_) in enumerate(PIECES, 1)]}},
        seo._crumbs(base, ("Home", "/"), ("Art", PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="",
                     image=og("popup", base, "An open pop-up Christmas card with a pink tree under an arch of lit bulbs"), ld=ld)
    cards = "".join(_card(*p) for p in PIECES)
    return (head + f"""<body>{seo._bar("art")}<main class="bl-wrap bl-tools bl-art">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Art</nav>
<h1>Art</h1>
<ul class="bl-list bl-grid">{cards}</ul></main>{seo.FOOT}</body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))


@router.get("/tools/gesture-tree")
@router.get("/tools/popup-card")
def moved(request: Request):
    return RedirectResponse(OLD[request.url.path], status_code=301)
