"""A seasonal extra on /tools. The browser assembles the card, including any personal message in a shared link."""
import hashlib
import json
from functools import lru_cache

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT
from workshop import popup_card

router = APIRouter()
PATH = "/tools/christmas-card"
TITLE = "Pop-up Christmas card maker"
DESCRIPTION = ("Decorate a tree, write a greeting and watch your Christmas card fold open. "
               "Save a picture or share a link that anyone can open. No sign-in needed.")
TOOLS = ROOT / "web" / "tools"
SCRIPTS = ("card-paper-ornaments.js", "card-trimmings.js", "card-woodland.js",
           "card-gallery.js", "card-covers.js", "card-story-trees.js", "card-atelier-trees.js",
           "card-backdrops.js", "card-art.js", "card-chimes.js", "card-stage.js", "card-share.js", "card.js")


@lru_cache(maxsize=1)
def _catalog() -> str:
    """Reuse the tree and ornament files from Pop-up Tree Card, including its cache stamp."""
    catalog = {"items": popup_card.items(), "v": popup_card.art_version()}
    return json.dumps(catalog, separators=(",", ":")).replace("<", "\\u003c")


def _asset(name: str) -> str:
    stamp = hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]
    return f"/static/tools/{name}?v={stamp}"


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    base = seo.base_url(request)
    url = base + PATH
    ld = seo._ld({"@context": "https://schema.org", "@type": "WebApplication", "name": TITLE, "url": url,
                  "description": DESCRIPTION, "applicationCategory": "DesignApplication", "operatingSystem": "Any",
                  "offers": {"@type": "Offer", "price": 0, "priceCurrency": "USD"}},
                 seo._crumbs(base, ("Home", "/"), ("Playground", "/tools"), (TITLE, PATH)))
    # Shared links can contain names. Use a generic picture for social previews and leave out analytics scripts.
    picture = base + seo.stamp_art("/static/art/holiday-cards.jpg")
    image = (f'<meta property="og:image" content="{picture}"><meta name="twitter:image" content="{picture}">'
             '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
             '<meta property="og:image:alt" content="Two Christmas cards with decorated paper trees">')
    # Don't flash the editor and site navigation while loading a folded gift.
    initial = """<style>.opening-card body{visibility:hidden}</style>
<script>if (location.hash.startsWith("#card=")) {
  document.documentElement.classList.add("opening-card");
  window.addEventListener("load", () => document.documentElement.classList.remove("opening-card"));
}</script>"""
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, image=image, telemetry=False,
                     extra=initial, ld=ld + f'<link rel="stylesheet" data-card-asset href="{_asset("card.css")}">')
    body = (TOOLS / "card.html").read_text(encoding="utf-8")
    symbols = (TOOLS / "card-stickers.svg").read_text(encoding="utf-8")
    scripts = "".join(f'<script data-card-asset src="{_asset(name)}" defer></script>' for name in SCRIPTS)
    gallery = f'<script type="application/json" id="card-gallery">{_catalog()}</script>'
    return (head + f'<body>{seo._bar("tools")}' + gallery + body.replace("{STICKERS}", symbols)
            + seo.FOOT + scripts + '</body></html>')
