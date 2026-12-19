"""Sign in with Google, so a student's copy of the course and their progress follow them to any browser (docs/HOSTED.md).

Only on the hosted site, with Supabase (agent/cloud.py) and a Google client set up; on a laptop every route here is a
404 and the page shows no sign-in. Nobody has to sign in: a visitor's copy works as before, kept for VISITOR_DAYS.

    GET  /auth/google/start?next=/learn/llm   off to Google's account picker
    GET  /auth/google?code=...&state=...      where Google sends you back: checked here, your copy is now your account's
    GET  /api/me                              signed in or not, and as whom (name, email, Google photo)
    GET  /api/me/photo                        that photo, from here: your face, if you pick it (web/faces.js)
    PUT  /api/me/name                         the name you go by (Edit name); blank goes back to Google's
    POST /api/auth/email                      email me a sign-in: one email with a link and a 6-digit code
    POST /api/auth/email/verify               the code, typed in
    GET  /auth/email?t=...                    the email's link
    POST /api/auth/signout                    this browser starts a fresh copy; your account keeps its own
    GET  /api/me/progress                     your course progress, as saved for your account
    PUT  /api/me/progress                     save it (web/account.js sends the browser's own, merged)

How the sign-in goes (our own button, not Google's: Google's button can fail to open on phones):
1. /auth/google/start makes a nonce and a state, keeps them in a short signed cookie, and sends you to Google with
   the nonce's hash. Google's screen names agentclassroom.dev, because it sends you back there, not to Supabase.
2. Google sends you to /auth/google with a one-time code and the state (Google's code flow). The state must match the
   cookie's; the server trades the code, with the client secret, for an id_token (Google-signed, naming you and the
   nonce's hash), so the token never shows in an address. It used to come back in the address's #part (the implicit
   flow), and Chrome took a page with a Google token in its address for phishing: "Dangerous site" (2026-12-19).
3. Supabase Auth checks Google's signature and the nonce and gives back the account, and you go on to where you
   were. If the account has a copy already, this browser switches to it; else the copy you were using becomes
   the account's. Progress in the browser merges with the account's either way (web/account.js), so a student who
   started before signing in keeps it.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, Field

from . import cloud, hosted
from .config import ROOT

router = APIRouter()

PROGRESS = ROOT / "data" / "course-progress.json"  # in each copy, through hosted.own()
COOKIE = "signin"  # the nonce, state and return address, for the few minutes a sign-in takes
SIGNIN_SECONDS = 600
# What the browser may save: its course progress, never anything else it keeps (web/account.js sends only these).
NAME_MAX = 40  # characters of a display name
KEY = re.compile(r"(learn|kai|later)\.[\w.:@/-]{1,120}|cl\.face")  # the course's keys, and the face you picked
MAX_KEYS, MAX_VALUE, MAX_BYTES = 5000, 20_000, 1_000_000


def client_id() -> str:
    return os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()


def client_secret() -> str:
    return os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()


def email_on() -> bool:
    """Sign-in by email is offered: EMAIL_SIGNIN=1, set once the emails go out through our own sender (Resend), with
    the template that has the code (docs/HOSTED.md). Supabase's stock email has only a link, to the wrong page."""
    return os.environ.get("EMAIL_SIGNIN", "").strip() == "1"


def enabled() -> bool:
    """Sign-in is offered: the hosted site, with the database and a Google client (its id and secret)."""
    return cloud.on() and bool(client_id()) and bool(client_secret())


def _site(request: Request) -> str:
    return (os.environ.get("SITE_URL") or str(request.base_url)).rstrip("/")


def _local(path: str) -> str:
    """A return address on this site only: a path, never another site (//evil.example would be one)."""
    return path if re.fullmatch(r"/(?!/)[\w\-./?=&%#]*", path or "") else "/"


def _seal(data: dict) -> str:
    """The sign-in's cookie: its data in base64url (no character a cookie must quote) and a signature of it."""
    text = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")
    return text + "." + hmac.new(hosted.SECRET, b"signin:" + text.encode(), hashlib.sha256).hexdigest()


def _open(cookie: str) -> dict | None:
    """The data in a sign-in cookie this server sealed in the last SIGNIN_SECONDS, else None."""
    text, _, mac = (cookie or "").strip('"').rpartition(".")
    if not text or not hmac.compare_digest(mac, hmac.new(hosted.SECRET, b"signin:" + text.encode(), hashlib.sha256).hexdigest()):
        return None
    data = json.loads(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))
    return data if time.time() - data.get("at", 0) < SIGNIN_SECONDS else None


def _need() -> hosted.Visitor:
    if not enabled():
        raise HTTPException(404, "Not here: sign-in is for the hosted site.")
    v = hosted.current()
    if v is None:
        raise HTTPException(400, "No visitor.")
    return v


@router.get("/auth/google/start")
def start(request: Request, next: str = "/"):
    _need()
    nonce, state = secrets.token_urlsafe(24), secrets.token_urlsafe(16)
    query = urllib.parse.urlencode({
        "client_id": client_id(), "redirect_uri": _site(request) + "/auth/google", "response_type": "code",
        "scope": "openid email profile", "nonce": hashlib.sha256(nonce.encode()).hexdigest(), "state": state,
        "prompt": "select_account"})
    resp = RedirectResponse("https://accounts.google.com/o/oauth2/v2/auth?" + query, status_code=303)
    resp.set_cookie(COOKIE, _seal({"nonce": nonce, "state": state, "next": _local(next), "at": time.time()}),
                    max_age=SIGNIN_SECONDS, httponly=True, samesite="lax",
                    secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))
    return resp


@router.get("/auth/google")
def back_from_google(request: Request, code: str = "", state: str = "", error: str = ""):
    """Google sends you back here. Every way it ends is a redirect: on to where you were, or to /signin, which says
    what went wrong in plain words."""
    v = _need()
    def fail(why: str) -> RedirectResponse:
        resp = RedirectResponse("/signin?error=" + why, status_code=303)
        resp.delete_cookie(COOKIE)
        return resp
    if error:  # closed Google's window or said no
        return fail("cancelled" if error == "access_denied" else "failed")
    sealed = _open(request.cookies.get(COOKIE, ""))
    if not code or not sealed or not hmac.compare_digest(sealed["state"], state[:64]):
        return fail("stale")  # started too long ago, or in another tab
    try:
        user = cloud.google_user(cloud.google_code(code[:512], _site(request) + "/auth/google", client_id(), client_secret()),
                                 sealed["nonce"])
    except cloud.CloudError:
        return fail("failed")
    meta = user.get("user_metadata") or {}
    who = {"email": user.get("email") or "", "name": (meta.get("full_name") or meta.get("name") or "")[:80],
           "picture": photo(meta.get("avatar_url") or meta.get("picture") or "")}
    _attach(v, user, who, request)
    from . import telemetry
    telemetry.record("signin", request)
    resp = RedirectResponse(sealed["next"], status_code=303)
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Referrer-Policy"] = "no-referrer"  # the code stays off the next page's Referer
    resp.delete_cookie(COOKIE)
    return resp


def _attach(v: hosted.Visitor, user: dict, who: dict, request: Request) -> None:
    """This browser is now the account's: its copy becomes the account's, or, when the account has one already, the
    browser switches to that one (hosted.middleware). `who` is what the sign-in told us (an email sign-in knows only
    the email, so it leaves a name and photo from Google as they are)."""
    hosted._signed.pop(v.id, None)  # its share of the model budget changes now (hosted.signed_in), not in a minute
    theirs = cloud.select("visitors", user_id=f"eq.{user['id']}", select="id")
    if theirs and theirs[0]["id"] != v.id:
        request.state.visitor_id = theirs[0]["id"]
        cloud.update("visitors", {**who, "seen_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{theirs[0]['id']}")
    else:
        cloud.upsert("visitors", {"id": v.id, "user_id": user["id"], **who}, on_conflict="id")


# ---- Sign in with email: one email with a link and a 6-digit code, no password --------------------------------------
EMAIL = re.compile(r"[^@\s<>\"']{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
EMAILS_A_DAY = 5      # sign-in emails one browser may ask for in a day
EMAILS_IP_DAY = 10    # one address: a script gets a new cookie each time, not a new address
EMAILS_ALL_DAY = 400  # and the whole site (Resend's free plan sends 3,000 a month)
CODES_A_DAY = 10      # codes tried for one email in a day: a guess at 6 digits stays about 1 in 100,000
CODES_IP_DAY = 30     # codes tried from one address in a day


class EmailStart(BaseModel):
    email: str = Field(max_length=254)
    next: str = Field(default="/", max_length=500)


class EmailCode(BaseModel):
    email: str = Field(max_length=254)
    code: str = Field(max_length=12)


def _need_email() -> hosted.Visitor:
    v = _need()
    if not email_on():
        raise HTTPException(404, "Sign-in by email isn't on here.")
    return v


def _cookie(resp, request: Request, data: dict) -> None:
    resp.set_cookie(COOKIE, _seal({**data, "at": time.time()}), max_age=SIGNIN_SECONDS, httponly=True, samesite="lax",
                    secure=request.url.scheme == "https" or bool(os.environ.get("TRUST_PROXY")))


@router.post("/api/auth/email")
def email_start(body: EmailStart, request: Request):
    """Send the sign-in email. It says the same whether or not the address has an account."""
    v = _need_email()
    email = body.email.strip().lower()
    if not EMAIL.fullmatch(email):
        raise HTTPException(400, "That doesn't look like an email address.")
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if cloud.rpc("bump", p_day=day, p_kind="signin_email", p_who=v.id, p_n=1) > EMAILS_A_DAY or \
            cloud.rpc("bump", p_day=day, p_kind="signin_email:ip", p_who=hosted.hashed(v.ip), p_n=1) > EMAILS_IP_DAY or \
            cloud.rpc("bump", p_day=day, p_kind="signin_email", p_who="all", p_n=1) > EMAILS_ALL_DAY:
        raise HTTPException(429, "That's a lot of sign-in emails for one day. Try Google, or come back tomorrow.")
    try:
        cloud.email_code(email)
    except cloud.CloudError as exc:
        if " 429 " in str(exc):
            raise HTTPException(429, "Wait a minute before asking for another email.")
        raise HTTPException(502, "We couldn't send the email just now. Try again, or use Google.")
    resp = JSONResponse({"sent": True})
    _cookie(resp, request, {"email": email, "next": _local(body.next)})  # the link opens /auth/email in this browser
    return resp


@router.post("/api/auth/email/verify")
def email_verify(body: EmailCode, request: Request):
    """The 6-digit code from the email, typed in."""
    v = _need_email()
    email, code = body.email.strip().lower(), re.sub(r"\D", "", body.code)
    if len(code) != 6:
        raise HTTPException(400, "The code has 6 digits.")
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if cloud.rpc("bump", p_day=day, p_kind="signin_code", p_who=hosted.hashed(email), p_n=1) > CODES_A_DAY or \
            cloud.rpc("bump", p_day=day, p_kind="signin_code:ip", p_who=hosted.hashed(v.ip), p_n=1) > CODES_IP_DAY:
        raise HTTPException(429, "That's a lot of codes tried for one day. Try Google, or come back tomorrow.")
    try:
        user = cloud.email_user(email=email, code=code)
    except cloud.CloudError:
        raise HTTPException(401, "That code didn't work. Check it, or send a new one.")
    _attach(v, user, {"email": user.get("email") or email}, request)
    sealed = _open(request.cookies.get(COOKIE, "")) or {}
    resp = JSONResponse({"next": sealed.get("next") or "/", "email": user.get("email") or email})
    resp.delete_cookie(COOKIE)
    return resp


@router.get("/auth/email")
def email_link(request: Request, t: str = ""):
    """The link in the email: signs in the browser that opens it, then back to where the sign-in started."""
    v = _need_email()
    sealed = _open(request.cookies.get(COOKIE, "")) or {}
    try:
        if not re.fullmatch(r"[\w-]{10,200}", t):
            raise cloud.CloudError("no token")
        user = cloud.email_user(token_hash=t)
    except cloud.CloudError:
        return RedirectResponse("/signin?error=expired", status_code=303)
    _attach(v, user, {"email": user.get("email") or ""}, request)
    resp = RedirectResponse(sealed.get("next") or "/units", status_code=303)
    resp.delete_cookie(COOKIE)
    return resp


def photo(url: str) -> str:
    """Google's photo address, or "" for anything else: the pages load it as an <img>, so only Google's photo host, and
    only a whole address (one cut short would show a broken picture)."""
    url = url or ""
    u = urllib.parse.urlparse(url)
    return url if len(url) <= 500 and u.scheme == "https" and (u.hostname or "").endswith(".googleusercontent.com") else ""


def clean_name(text: str) -> str:
    """A name to show: one line, no markup, at most NAME_MAX characters. "" means use Google's."""
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f<>]", "", text or "")).strip()[:NAME_MAX]


@router.get("/api/me")
def me():
    if not enabled():
        return {"offered": False}
    v = hosted.current()
    rows = cloud.select("visitors", id=f"eq.{v.id}", select="email,name,user_id,picture,display_name") if v else []
    if rows and rows[0]["user_id"]:
        r = rows[0]
        return {"offered": True, "signed_in": True, "email": r["email"], "name": r.get("display_name") or r["name"] or "",
                "google_name": r["name"] or "", "picture": photo(r.get("picture") or "")}
    return {"offered": True, "signed_in": False, "email": email_on()}


@router.get("/api/me/photo")
def my_photo():
    """Your Google photo, from our own address: picked as your face (web/faces.js), it shows on many pages, and those
    pictures carry no no-referrer of their own. Only the photo kept on your account, never an address the page gives."""
    v = _need()
    rows = cloud.select("visitors", id=f"eq.{v.id}", select="user_id,picture")
    url = photo(rows[0].get("picture") or "") if rows and rows[0].get("user_id") else ""
    if not url:
        raise HTTPException(404, "No photo.")
    try:
        body, kind = cloud.photo_bytes(url)
    except cloud.CloudError:
        raise HTTPException(404, "Google didn't give the photo.")
    return Response(body, media_type=kind, headers={"Cache-Control": "private, max-age=86400"})


class Name(BaseModel):
    name: str = Field(max_length=200)


@router.put("/api/me/name")
def set_name(body: Name):
    """The name you go by on the site and on the Help desk (one name: web/account.js keeps the desk's in step)."""
    v = _need()
    rows = cloud.select("visitors", id=f"eq.{v.id}", select="user_id,name")
    if not rows or not rows[0]["user_id"]:
        raise HTTPException(401, "Sign in first.")
    name = clean_name(body.name)
    cloud.update("visitors", {"display_name": name or None}, id=f"eq.{v.id}")
    return {"name": name or rows[0]["name"] or ""}


@router.post("/api/auth/signout")
def sign_out(request: Request):
    _need()
    request.state.visitor_id = hosted.new_id()  # a fresh copy here; the account keeps its own, to sign in to again
    return {"ok": True}


def _progress_file() -> Path:
    return hosted.own(PROGRESS)


@router.get("/api/me/progress")
def get_progress():
    _need()
    f = _progress_file()
    return {"keys": json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}}


class Progress(BaseModel):
    keys: dict[str, str]


@router.put("/api/me/progress")
def put_progress(body: Progress):
    _need()
    keys = {k: v for k, v in body.keys.items() if KEY.fullmatch(k) and len(v) <= MAX_VALUE}
    text = json.dumps(keys, ensure_ascii=False, separators=(",", ":"))
    if len(keys) > MAX_KEYS or len(text) > MAX_BYTES:
        raise HTTPException(413, "That's more progress than one course holds.")
    f = _progress_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return {"saved": len(keys)}
