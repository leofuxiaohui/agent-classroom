"""Pop-up Tree Card: a free toy at /tools/popup-card. Pick a tree, decorate it with stickers, and fold it into a 3D
pop-up card that opens, turns when you drag it, and snows or lights up when you pull its two strings. Save it as a
picture or share a link that rebuilds it.

It has nothing to do with agents: a holiday page to play with. Everything runs in the browser (web/tools/popup.js,
with popup.html and popup.css). The art is in web/tools/popup/, drawn by scripts/make_popup_art.py, which also writes
the catalog the page reads (popup/items.json). A shared card travels in the link's #hash, so the server never sees it,
and the draft you're decorating stays in this browser's localStorage.
"""
import hashlib
import html
import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
ART = TOOLS / "popup"
PATH = "/tools/popup-card"
NAME = "Pop-up Tree Card"
TITLE = "Pop-up Tree Card: decorate a tree, fold it into a 3D card"
DESCRIPTION = ("Free holiday card maker: pick a tree, decorate it with 79 stickers, then fold it into a 3D pop-up "
               "card that snows and lights up. Save a picture or send a link.")
FAQ = [
    ("How do I make a card?", "Pick a tree and its paper, then tap stickers to add them. Drag a sticker to move it, "
     "pull its corner handle to turn or resize it, and use its menu to flip it, move it up or down a layer, copy it or "
     "take it off. Tap Make card and the tree stands up out of the card."),
    ("What can the card do?", "Tap it to close or open it, and drag it to turn it around. Pull the snowflake's string "
     "for snow and the bulb's for lights. Cover, Font and Backdrop change how it looks."),
    ("How do I send it?", "Save picture makes an image of the open card with snow and lights on. Copy link gives "
     "you an address that rebuilds your card for whoever opens it, closed, so they open it themselves."),
    ("Is anything stored?", "No. The card is written into the link itself, after the #, which browsers don't send to "
     "the server. The card you're working on is kept only in this browser, so you can come back to it."),
]


def _stamp(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_stamp(TOOLS / name)}"


def items() -> dict:
    return json.loads((ART / "items.json").read_text(encoding="utf-8"))


def art_version() -> str:
    """One stamp for all the art, so a redrawn sticker gets a new address."""
    h = hashlib.sha256()
    for p in sorted(ART.iterdir()):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()[:10]


def og(base: str) -> str:
    """og:image and twitter:image: the open card with its pink tree under a row of bulbs, on cream (1200 x 630). It and
    the /tools print (web/art/tools-popup-hero*.webp) are cut from one Codex print in the blog's style, like the
    Gesture Tree's: scripts/make_og.py draws only the course tools' pictures."""
    src = base + seo.stamp_art("/static/art/popup-card-og.jpg")
    return (f'<meta property="og:image" content="{src}"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="An open pop-up '
            f'Christmas card: a pink tree with gold and red baubles under an arch of bulbs"><meta name="twitter:image" content="{src}">')


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": NAME, "url": url,
         "description": DESCRIPTION, "applicationCategory": "DesignApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("Playground", "/tools"), (NAME, PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, image=og(base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("popup.css")}">')
    body = (TOOLS / "popup.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body
    body = body.replace("{FAQ}", "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ))
    data = json.dumps({"art": f"/static/tools/popup/", "v": art_version(), "items": items()}).replace("</", "<\\/")
    return (head + f"""<body>{seo._bar("tools")}<main class="pc-page">
{body}</main>{seo.FOOT}
<script id="pc-data" type="application/json">{data}</script>
<script src="{_v("popup.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
