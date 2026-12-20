"""A full-screen Christmas tree on the Playground. No camera, image or audio data goes through this route."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
PATH = "/tools/starlight-tree"
TITLE = "Starlight Tree"
DESCRIPTION = ("Turn a sparkling Christmas tree, scatter its lights into stars and open six gifts. "
               "Play with touch, a mouse or optional hand gestures.")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    base = seo.base_url(request)
    ld = seo._ld({"@context": "https://schema.org", "@type": "WebApplication", "name": TITLE,
                  "url": base + PATH, "description": DESCRIPTION, "isAccessibleForFree": True,
                  "applicationCategory": "EntertainmentApplication", "operatingSystem": "Any"},
                 seo._crumbs(base, ("Home", "/"), ("Playground", "/tools"), (TITLE, PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, base + PATH, telemetry=False,
                     ld=ld + '<link rel="stylesheet" href="/static/tools/starlight.css">')
    body = (ROOT / "web/tools/starlight.html").read_text(encoding="utf-8")
    # Override the site's camera denial only for this page. The browser still asks the visitor first.
    return HTMLResponse(head + body, headers={
        "Permissions-Policy": "camera=(self), geolocation=(), payment=(), usb=()",
    })
