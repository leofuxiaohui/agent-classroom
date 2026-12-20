"""The hosted site's database: Supabase Postgres, over its REST API (docs/HOSTED.md, the tables in agent/hosted.sql).

On a laptop this is off and nothing here runs. On the hosted site the server runs as many short-lived copies at once
(Vercel), none with a disk that lasts, so what they must agree on lives here: each student's copy of the course, the
day's token counts, the Run buttons' runs and the unit feedback. Only the server talks to it, with the service key;
the browser never gets a key, and row level security keeps the public one out of every table.

Plain HTTP with httpx (already a dependency), so there's no database driver to install.
"""
import os

import httpx

TIMEOUT = 15

_client: httpx.Client | None = None


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def on() -> bool:
    """True when the hosted site keeps its state in Supabase (HOSTED=1 with SUPABASE_URL and the service key)."""
    from . import hosted
    return hosted.HOSTED and bool(_env("SUPABASE_URL") and _env("SUPABASE_SERVICE_ROLE_KEY"))


def _http() -> httpx.Client:
    global _client
    if _client is None:  # one connection pool for the life of the server copy
        key = _env("SUPABASE_SERVICE_ROLE_KEY")
        _client = httpx.Client(base_url=_env("SUPABASE_URL").rstrip("/"), timeout=TIMEOUT,
                               headers={"apikey": key, "Authorization": f"Bearer {key}"})
    return _client


class CloudError(Exception):
    """The database said no, or didn't answer."""


def _send(method: str, path: str, **kw) -> httpx.Response:
    """One request to Supabase. Any way it goes wrong (an error status, no answer, a bad address) is a CloudError,
    so the callers handle one kind of error."""
    try:
        r = _http().request(method, path, **kw)
    except httpx.HTTPError as exc:
        raise CloudError(f"{method} {path}: {type(exc).__name__}: {exc}") from exc
    if r.status_code >= 400:
        raise CloudError(f"{method} {path}: {r.status_code} {r.text[:300]}")
    return r


def select(table: str, **filters: str) -> list[dict]:
    """Rows of a table. Filters are PostgREST's: select(\"visitors\", id=\"eq.abc\", select=\"version\")."""
    return _send("GET", f"/rest/v1/{table}", params=filters).json()


def upsert(table: str, rows: list[dict] | dict, on_conflict: str = "") -> None:
    """Insert rows, or update the ones whose key is already there."""
    params = {"on_conflict": on_conflict} if on_conflict else {}
    _send("POST", f"/rest/v1/{table}", params=params, json=rows, headers={"Prefer": "resolution=merge-duplicates,return=minimal"})


def update(table: str, values: dict, **filters: str) -> None:
    _send("PATCH", f"/rest/v1/{table}", params=filters, json=values, headers={"Prefer": "return=minimal"})


def delete(table: str, **filters: str) -> None:
    _send("DELETE", f"/rest/v1/{table}", params=filters)


# ---- files: Supabase Storage, for what isn't a row (the Gesture Tree's shared photos, workshop/starlight.py) ----------

def store(bucket: str, path: str, body: bytes, kind: str) -> None:
    """Write a file into a private bucket, over any that's there. The bucket is made the first time it's missing."""
    def put():
        _send("POST", f"/storage/v1/object/{bucket}/{path}", content=body,
              headers={"Content-Type": kind, "x-upsert": "true"})
    try:
        put()
    except CloudError as exc:
        if "not found" not in str(exc).lower():
            raise
        try:
            _send("POST", "/storage/v1/bucket", json={"id": bucket, "name": bucket, "public": False})
        except CloudError as made:
            if "already exists" not in str(made).lower() and "duplicate" not in str(made).lower():
                raise
        put()


def fetch(bucket: str, path: str) -> bytes | None:
    """A file from a bucket, or None when it isn't there."""
    try:
        r = _http().get(f"/storage/v1/object/{bucket}/{path}")
    except httpx.HTTPError as exc:
        raise CloudError(f"GET {bucket}/{path}: {type(exc).__name__}: {exc}") from exc
    if r.status_code in (400, 404):  # Storage says a missing file is a 400 or a 404
        return None
    if r.status_code >= 400:
        raise CloudError(f"GET {bucket}/{path}: {r.status_code} {r.text[:300]}")
    return r.content


def unstore(bucket: str, paths: list[str]) -> None:
    """Delete files from a bucket; ones already gone are fine."""
    if paths:
        _send("DELETE", f"/storage/v1/object/{bucket}", json={"prefixes": paths})


def rpc(name: str, **args):
    """Call one of agent/hosted.sql's functions and return what it returns (None for one that returns nothing:
    PostgREST answers those with an empty body)."""
    r = _send("POST", f"/rest/v1/rpc/{name}", json=args)
    return r.json() if r.content else None


def google_user(id_token: str, nonce: str) -> dict:
    """Check a Google sign-in with Supabase Auth: it verifies the token Google signed (and the nonce we sent), makes the
    account the first time, and gives back the user: {"id", "email", "user_metadata": {"full_name", ...}}.
    Raises CloudError when the token isn't good."""
    r = _send("POST", "/auth/v1/token", params={"grant_type": "id_token"}, headers=_anon(),
              json={"provider": "google", "id_token": id_token, "nonce": nonce})
    return r.json()["user"]


def google_code(code: str, redirect_uri: str, client_id: str, client_secret: str) -> str:
    """Trade the one-time code Google sent back for its id_token (Google's code flow, with the client secret). Raises
    CloudError when Google won't: the code was used, is old, or isn't one."""
    try:
        r = httpx.post("https://oauth2.googleapis.com/token", timeout=15, data={
            "code": code, "client_id": client_id, "client_secret": client_secret, "redirect_uri": redirect_uri,
            "grant_type": "authorization_code"})
    except httpx.HTTPError as exc:
        raise CloudError(f"Google token: {type(exc).__name__}") from exc
    if r.status_code != 200 or "id_token" not in r.text:
        raise CloudError(f"Google token: {r.status_code} {r.text[:200]}")
    return r.json()["id_token"]


def photo_bytes(url: str) -> tuple[bytes, str]:
    """A Google profile photo, fetched here so a student's browser never asks Google for it (and so never tells Google
    which site it's on). Returns (bytes, content type). Raises CloudError when Google won't give a picture."""
    try:
        r = httpx.get(url, timeout=10, follow_redirects=True)
    except httpx.HTTPError as exc:
        raise CloudError(f"photo: {type(exc).__name__}") from exc
    kind = r.headers.get("content-type", "").split(";")[0].strip()
    if r.status_code != 200 or not kind.startswith("image/") or len(r.content) > 1_000_000:
        raise CloudError(f"photo: {r.status_code} {kind} {len(r.content)} bytes")
    return r.content, kind


def _anon() -> dict:
    anon = _env("SUPABASE_ANON_KEY")
    return {"apikey": anon, "Authorization": f"Bearer {anon}"}


def email_code(email: str) -> None:
    """Ask Supabase Auth to email a sign-in: one email with a link and a 6-digit code (its template is in
    docs/HOSTED.md), making the account the first time. Raises CloudError when it won't (too many, a bad address)."""
    _send("POST", "/auth/v1/otp", headers=_anon(), json={"email": email, "create_user": True})


def email_user(email: str = "", code: str = "", token_hash: str = "") -> dict:
    """Check an email sign-in, by the code typed in (with its email) or the link's token, and give back the user, as
    google_user does. Raises CloudError when it's wrong or used up."""
    body = {"type": "email", "token_hash": token_hash} if token_hash else {"type": "email", "email": email, "token": code}
    return _send("POST", "/auth/v1/verify", headers=_anon(), json=body).json()["user"]
