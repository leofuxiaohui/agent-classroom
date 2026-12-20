"""Alice's Paper Wonderland: a papercut world to walk, at /art/paper-wonderland on the Art page (workshop/art.py). It
came from the owner's Saylia app, where it sat behind an admin sign-in; here anyone plays, signed in or not (the owner,
2026-12-19: "move this papercut game to agentclassroom.dev under art ... no sign in required").

Everything runs in the browser. web/tools/wonderland/wonderland.js is one built file: the game's React overlays, its
engine (a fork of Papertrails, MIT, LICENSE-PAPERTRAILS.txt beside it) and three.js, bundled with esbuild from the
Saylia source. Its sprite atlas, paper textures and the 25 book scenes sit beside it. Progress is kept in the
browser's localStorage; nothing is sent to this site.
"""
import hashlib

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
DIR = ROOT / "web" / "tools" / "wonderland"
PATH = "/art/paper-wonderland"
NAME = "Alice's Paper Wonderland"
TITLE = "Alice's Paper Wonderland: walk a papercut world in your browser"
DESCRIPTION = ("Walk Alice through a world of folded paper that rises around her. Collect tokens, open 25 doors to "
               "scenes from the book and fill your album.")


def _url(name: str) -> str:
    """/static/tools/wonderland/<name> with its hash, so a rebuilt bundle is never served stale (server.asset's ?v=)."""
    return f"/static/tools/wonderland/{name}?v={hashlib.sha1((DIR / name).read_bytes()).hexdigest()[:10]}"


def render(base: str) -> str:
    ld = seo._ld({"@context": "https://schema.org", "@type": "VideoGame", "name": NAME, "url": base + PATH,
                  "description": DESCRIPTION, "isAccessibleForFree": True, "gamePlatform": "Web",
                  "applicationCategory": "Game"},
                 seo._crumbs(base, ("Home", "/"), ("Art", "/art"), (NAME, PATH)))
    from workshop import art  # it imports this module, so not at the top
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, base + PATH,
                     image=art.og("wonderland", base, "Alice and the White Rabbit in a papercut world"),
                     ld=ld + f'<link rel="stylesheet" href="{_url("wonderland.css")}">')
    # The game fills the window; the page behind it is the game's dusk paper, so nothing white flashes while it loads.
    return head + f"""<body style="margin:0;background:#2a1c12;overflow:hidden">
<main><h1 class="sr-only">{NAME}</h1>
<div id="wonderland" style="position:fixed;inset:0"></div></main>
<noscript><p style="color:#fff0d6;padding:24px">This game needs JavaScript. <a href="/art" style="color:#ffd27a">Back to Art</a></p></noscript>
<script type="module" src="{_url("wonderland.js")}"></script></body></html>"""


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
