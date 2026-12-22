"""Short links: agentclassroom.dev/s/<8 letters> for a share link that carries the thing it shares (the owner,
2026-12-20: "why the link copy is so long? can we make it shorter so more user friendly? ... apply this rule for all
the share links in our site").

Three shares put what they share in the address: a Christmas card (#card=, about 600 characters), a Gesture Tree (its
colors, gifts and words after the #) and the ROI calculator (its numbers after the ?). When one is shared, the page
sends that address here first (POST /api/link) and shares /s/<code> instead; opening it sends the browser on to the
long address, # and all, so a chat's preview still shows the page's own title. The code is the address's own hash, so
the same card always gets the same link and saving it twice keeps one row. It holds what the long link held, never who
made it: only whether the owner did (a browser with the owner cookie), so the Art numbers can leave the owner's own out. Only those three kinds of address are kept, so it can't be used to point anywhere else.

A share that can't reach this (the card's own public repo, a saved card file, the server down) shares the long link.
Kept in Supabase's links table on the hosted site (agent/hosted.sql), in data/links.json on a laptop."""
import base64
import hashlib
import json
import re
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from agent import cloud, hosted
from agent.config import ROOT

router = APIRouter()
FILE = ROOT / "data" / "links.json"
# The long addresses a short link may stand for: the card (holiday_card.FOR_YOU), the tree (starlight.FOR_YOU) and
# the ROI calculator (roi_calc.PATH). Their characters are what the pages write: base64url, or URLSearchParams.
KINDS = [re.compile(r"/art/christmas-card/for-you#card=[\w-]{1,24576}"),
         re.compile(r"/art/gesture-tree/for-you(\?new-year)?#[\w.~%&=+*-]{1,4000}"),
         re.compile(r"/tools/roi\?[\w.~%&=+*-]{1,2000}"),
         re.compile(r"/art/jingle-bell-jazz/for-you#jam=[\w-]{1,8000}")]  # a jam (web/tools/jazz/share.js)
CODE = re.compile(r"[0-9A-Za-z]{8}")
IP_A_DAY, ALL_A_DAY = 300, 20000  # on the hosted site: links made per address and in all, a day


class Long(BaseModel):
    url: str = Field(max_length=25000)


def code_of(path: str) -> str:
    """Eight letters and digits from the address's SHA-256: 62^8, so two addresses never share one in practice."""
    n = int.from_bytes(hashlib.sha256(path.encode("utf-8")).digest()[:8], "big")
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    out = ""
    for _ in range(8):
        n, r = divmod(n, 62)
        out += digits[r]
    return out


def _load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _keep(code: str, path: str, owner: bool = False) -> None:
    if cloud.on():
        # The owner's mark is sent only when it's the owner: a student sharing the same card later leaves it as it was.
        cloud.upsert("links", {"code": code, "path": path, **({"owner": True} if owner else {})}, on_conflict="code")
        return
    links = _load()
    if links.get(code) == path:
        return
    links[code] = path
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(links, indent=0), encoding="utf-8")
    tmp.replace(FILE)


def _find(code: str) -> str | None:
    if cloud.on():
        rows = cloud.select("links", code=f"eq.{code}", select="path")
        return rows[0]["path"] if rows else None
    return _load().get(code)


@router.post("/api/link")
def make(body: Long, request: Request):
    """{"url": "/art/christmas-card/for-you#card=..."} -> {"code": "k7Qm2xPa", "url": "/s/k7Qm2xPa"}."""
    path = body.url
    if not any(kind.fullmatch(path) for kind in KINDS):
        raise HTTPException(400, "Only a card, a tree, a jam or the ROI calculator's link can be made short.")
    code = code_of(path)
    if cloud.on():
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if cloud.rpc("bump", p_day=day, p_kind="link:ip", p_who=hosted.hashed(hosted.client_ip(request)), p_n=1) > IP_A_DAY \
                or cloud.rpc("bump", p_day=day, p_kind="link", p_who="all", p_n=1) > ALL_A_DAY:
            raise HTTPException(429, "That's a lot of links for one day. Share the long one.")
    try:
        _keep(code, path, owner=hosted.is_owner(request))
    except (cloud.CloudError, OSError):
        raise HTTPException(503, "The short link couldn't be saved. Share the long one.")
    return JSONResponse({"code": code, "url": "/s/" + code}, headers={"Cache-Control": "no-store"})


@router.get("/s/{code}")
def go(code: str):
    """Send the browser on to the long address. The same code always means the same address, so a CDN may keep it."""
    if not CODE.fullmatch(code):
        raise HTTPException(404)
    try:
        path = _find(code)
    except cloud.CloudError:
        raise HTTPException(503, "This link can't be opened just now. Try again in a minute.")
    if not path or not any(kind.fullmatch(path) for kind in KINDS):
        raise HTTPException(404)
    return RedirectResponse(path, status_code=302,
                            headers={"Cache-Control": "public, max-age=3600, s-maxage=31536000", "Referrer-Policy": "no-referrer"})
