"""Art: pieces that aren't about agents, at /art (the owner, 2026-12-19: "a new tab called Art where we can store art
work which is not very agent related"): two trees, the Gesture Tree (/art/gesture-tree) and the Starlight Tree
(/art/starlight-tree), the Christmas card maker (/art/christmas-card) and Alice's Paper Wonderland
(/art/paper-wonderland), a papercut world to walk that came from the owner's Saylia app with no sign-in (the owner,
2026-12-19). The first three opened under /tools first, and those
addresses redirect here, keeping a shared card's #hash (the owner moved the last two here the same day: "Move them to
Art"). The Pop-up Tree Card that stood beside them came off the site the same day (the owner: "remove this from the
website"); its addresses land on /art.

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
from workshop import gesture_tree, holiday_card, paper_wonderland, starlight

router = APIRouter()
router.include_router(starlight.router)
router.include_router(holiday_card.router)
router.include_router(paper_wonderland.router)
PATH = "/art"
TITLE = "Art: holiday toys and a papercut world you play in the browser"
DESCRIPTION = ("Free pieces to play with, not about agents: two Christmas trees you can steer with your hand, a "
               "pop-up card you decorate, fold and send, and a papercut Wonderland to walk.")
# (path, name, what it is, its open button, its key, the menu's short line). The key names its pictures, web/art/art-<key>*.
PIECES = [(gesture_tree.PATH, "Gesture Tree", "A Christmas tree of 8,000 lights you steer with your hand in front of your "
           "camera. Open your palm to scatter them, make a fist to gather them, point at a gift to open its photo.",
           "Play with it", "tree", "Steer a tree of lights by hand"),
          (starlight.PATH, "Starlight Tree", "A sparkling tree under the northern lights. Turn it, scatter its lights into "
           "stars and open six gifts, with touch, a mouse or hand gestures. It plays its own music.", "Play with it",
           "starlight", "Scatter a tree into stars"),
          (holiday_card.PATH, "Christmas card maker", "Pick a tree and a design, hang ornaments, leave a note in each "
           "gift, and watch your card fold open. Save a picture or share a link.", "Design a card", "card",
           "Notes in gifts, a card that opens"),
          (paper_wonderland.PATH, paper_wonderland.NAME, "Walk Alice through a world of folded paper that rises "
           "around her. Collect tokens, open 25 doors to scenes from the book and fill your album. No sign-in.",
           "Play it", "wonderland", "Walk a papercut Wonderland")]
# Where each piece lived before (2026-12-19): a 301 to its new address. A browser keeps the #hash a shared card is in.
OLD = {"/tools/gesture-tree": gesture_tree.PATH, "/tools/starlight-tree": starlight.PATH,
       "/tools/christmas-card": holiday_card.PATH,
       # the Pop-up Tree Card, taken off the site (2026-12-19): both its addresses land on Art
       "/tools/popup-card": PATH, "/art/popup-card": PATH}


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
                     image=og("starlight", base, "A sparkling Christmas tree under the northern lights"), ld=ld)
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
@router.get("/art/popup-card")
@router.get("/tools/starlight-tree")
@router.get("/tools/christmas-card")
def moved(request: Request):
    return RedirectResponse(OLD[request.url.path], status_code=301)
