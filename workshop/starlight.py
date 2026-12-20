"""A full-screen Christmas tree on the Art page (workshop/art.py; it opened at /tools/starlight-tree, which redirects here).
No camera, image or audio data goes through this route."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
PATH = "/art/starlight-tree"
TITLE = "Starlight Tree"
# Gifts 1 to 6: their pictures (web/tools/tree/gift-<n>.webp, drawn with Codex in the blog's print style, made for the
# Gesture Tree, which came off the site on 2026-12-20) and captions. No "Made with AI" label: the owner's call (CLAUDE.md).
GIFTS = ["Cocoa by a frosty window", "A gingerbread house", "Sled day", "A wreath on the door",
         "Stockings by the fire", "A cabin in the snow"]
DESCRIPTION = ("Turn a sparkling Christmas tree, scatter its lights into stars and open six gifts. "
               "Play with touch, a mouse or optional hand gestures.")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    base = seo.base_url(request)
    ld = seo._ld({"@context": "https://schema.org", "@type": "WebApplication", "name": TITLE,
                  "url": base + PATH, "description": DESCRIPTION, "isAccessibleForFree": True,
                  "applicationCategory": "EntertainmentApplication", "operatingSystem": "Any"},
                 seo._crumbs(base, ("Home", "/"), ("Art", "/art"), (TITLE, PATH)))
    from workshop import art  # it imports this module, so not at the top
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, base + PATH, telemetry=False,
                     image=art.og("starlight", base, "A sparkling Christmas tree with gifts under the northern lights"),
                     ld=ld + '<link rel="stylesheet" href="/static/tools/starlight.css">'
                     # the gifts are 3D boxes (starlight-boxes.js), so fetch three.js early
                     '<link rel="modulepreload" href="/static/tools/vendor/three.module.js">'
                     # Share your tree: the site's menu, or the phone's share sheet (web/share.js)
                     f'<script>{seo.SHARE_JS}</script>')
    body = (ROOT / "web/tools/starlight.html").read_text(encoding="utf-8")
    # Override the site's camera denial only for this page. The browser still asks the visitor first.
    return HTMLResponse(head + body, headers={
        "Permissions-Policy": "camera=(self), geolocation=(), payment=(), usb=()",
    })
