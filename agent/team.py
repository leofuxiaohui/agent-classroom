"""One password for your team, so your own store can go online (MAKE_IT_YOURS.md).

Off until TEAM_PASSWORD is set in .env. With it on, a visitor who hasn't signed in reaches only the shop, the help articles
and the chat, as a guest: PUBLIC lists those, and everything else asks for the password, so a new page is closed until
someone opens it on purpose. A guest is the only customer they can be: the demo's "Sign in as" would show a stranger your
customers' names and orders. Real customer sign-in is still yours to add (GO_LIVE.md).

It never turns on on the hosted course site, where every student has a store of their own.
"""
import asyncio
import hashlib
import hmac
import os
import re
import urllib.parse
from contextvars import ContextVar

from fastapi.responses import JSONResponse, RedirectResponse

from . import hosted

COOKIE, DAYS = "team", 14
GUEST_ID = "guest"  # tools.GUEST
PUBLIC = re.compile(r"/(shop|cart|checkout|orders|team|health|favicon\.ico|robots\.txt)"
                    r"|/(static|skin|shop|orders|articles|phone)/.*"  # the phone line checks Twilio's signature itself
                    r"|/api/(cart|cart/(add|remove|quantity|claim)|checkout|orders|customers|chat|chat/[^/]+/updates|e)")
_member: ContextVar[bool] = ContextVar("team_member", default=False)  # this request comes from the team
_wrong = asyncio.Lock()


def _password() -> str:
    return os.environ.get("TEAM_PASSWORD", "").strip()


def on() -> bool:
    return bool(_password()) and not hosted.HOSTED


def member() -> bool:
    """May this request see the team's pages? Yes for everyone while there's no password (your laptop)."""
    return not on() or _member.get()


def may_be(customer_id: str) -> bool:
    """Which customer this request may act as: any for the team, only a guest for a visitor."""
    return member() or customer_id == GUEST_ID


def _token() -> str:
    """What the cookie holds: a signature made with the password, not the password. A new password signs everyone out."""
    return hmac.new(_password().encode(), b"team cookie v1", hashlib.sha256).hexdigest()


def _signed_in(request) -> bool:
    return hmac.compare_digest(request.cookies.get(COOKIE, "").encode(), _token().encode())


async def right(given: str) -> bool:
    """Is this the password? Wrong guesses wait in one line, a second each, however many connections make them."""
    if hmac.compare_digest(given.strip().encode(), _password().encode()):
        return True
    async with _wrong:
        await asyncio.sleep(1)
    return False


def sign_in(request, response) -> None:
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(COOKIE, _token(), max_age=DAYS * 86400, httponly=True, samesite="lax", secure=secure)


def local(path: str) -> str:
    """Where to go after signing in: a path on this site, never another site."""
    return path if re.fullmatch(r"/(?!/)[\w\-./?=&%]*", path or "") else "/desk"


async def middleware(request, call_next):
    if not on():
        return await call_next(request)
    inside = _signed_in(request)
    _member.set(inside)
    path = request.url.path
    if inside or PUBLIC.fullmatch(path):
        return await call_next(request)
    if path == "/":  # the course's front page isn't your store's
        return RedirectResponse("/shop", status_code=303)
    if path.startswith("/api/") or request.method not in ("GET", "HEAD"):
        return JSONResponse({"detail": "This is for the team. Sign in at /team."}, status_code=401)
    return RedirectResponse("/team?next=" + urllib.parse.quote(path, safe="/"), status_code=303)
