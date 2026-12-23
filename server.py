"""The site: Agent Classroom, the app you build the agent in, with a sidebar in three parts.

The landing page (/) says what the course is, takes one real run apart and lets you try the agent.
Customer view: the store's website (/shop) and help articles, with the service agent in a chat widget.
Learn: /learn/* units, then /agent with every part the agent is made of (and the switches).
Watch: /monitor (health, cost and quality by day), /traces every turn it ran, span by span,
/review where you label conversations and turn them into eval cases.
Support team: /desk (the Help desk) where a person takes over handed-off chats, and /crm with each
customer's orders, tracking, returns and tickets.
/units is the roadmap; /you is your progress: your level, your badges, the story and the hard cases.

Run:  uv run uvicorn server:app --port 8800 --reload
"""
import asyncio
import contextvars
import functools
import html
import inspect
import json
import mimetypes
import os
import queue
import re
import shutil
import textwrap
import threading
import time
import urllib.parse
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import markdown
import yaml
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, Field

import phone
import seo
from agent import accounts, assist, business, chatlog, conversations, demo, guardrails, helpdesk, hosted, knowledge, llm, natural_voice, notes, storefile, team, telemetry, tools, trace, vectors, voice
from agent.config import LLM, ROOT, STORE, Switches
from agent.loop import PROMPT_FILE, run_turn, system_prompt
from agent import loop as agent_loop
from evals import code_checks, monitor, online
from evals import report as eval_report
from evals import review
from workshop import art, challenges, chef, coach, dark, decide_sim, detective, feedback, free_tools, learn, links, mcp_server, meaning, observe_lab, progress, rag_sim, redteam, roi_calc, runs, skill_lab, story, trace_sim

# The hosted site lists no API map (/docs, /redoc, /openapi.json): it served every route to anyone (security review,
# 2026-12-18). On a laptop /docs stays, for a student exploring the API.
app = FastAPI(title="Agent Classroom", **({"docs_url": None, "redoc_url": None, "openapi_url": None} if hosted.HOSTED else {}))
app.middleware("http")(hosted.middleware)  # the hosted site: a cookie per visitor and a folder each (agent/hosted.py); off on a laptop
app.middleware("http")(team.middleware)  # your own store: one password for everything but the shop and its chat (agent/team.py); off until it's set
app.middleware("http")(telemetry.middleware)  # the hosted site's usage events (agent/telemetry.py); off on a laptop
# Linux's mimetypes doesn't know .m4a (Windows's registry does): Paper Wonderland's music is AAC in .m4a, and the
# site sends nosniff, so without this Vercel served it as application/octet-stream
mimetypes.add_type("audio/mp4", ".m4a")
app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")


def _dark_href(name: str = "dark.css") -> str:
    """/skin/dark.css (style.css's colors turned for the Dark look) or /skin/skins.css (skins.css with its own turned
    colors, workshop/dark.py), with a version that changes when the file or the maker does."""
    src = "style.css" if name == "dark.css" else "skins.css"
    return f"/skin/{name}?v={_hash(ROOT / 'web' / src)[:5]}{_hash(Path(dark.__file__))[:5]}"


@functools.lru_cache(maxsize=8)
def _dark_sheet(name: str, v: str) -> str:
    if name == "dark.css":
        return dark.dark_css((ROOT / "web" / "style.css").read_text(encoding="utf-8"))
    return dark.skins((ROOT / "web" / "skins.css").read_text(encoding="utf-8"))


@app.get("/skin/{name}")
def dark_sheet(name: Literal["dark.css", "skins.css"], v: str = ""):
    """The looks' CSS: style.css's hard-coded colors turned for the Dark look (inert unless <html data-skin="dark">),
    and skins.css with its own colors turned the same way, just before its hand-written Dark rules. Kept for a year
    when asked for by its current version, like a file under /static."""
    now = _dark_href(name).split("=")[1]
    return PlainTextResponse(_dark_sheet(name, now), media_type="text/css", headers={"Cache-Control": KEEP if v == now else "no-cache"})


# A file asked for by its content's hash (asset(), seo.stamp_art, chef's tools) never changes under that address, so
# the browser keeps it a year and Vercel's CDN serves it from the edge (s-maxage; each deploy has its own cache). Before
# this, every page checked each of its 20 to 60 files again with the Python function: the Dark sheet alone held up
# a lesson's first paint by half a second on agentclassroom.dev (2026-12-18).
KEEP = "public, max-age=31536000, s-maxage=31536000, immutable"
EDGE = "max-age=31536000"  # Vercel's CDN alone reads Vercel-CDN-Cache-Control; the browser never sees it
# The phone's tab bar and a tab's pages (Website, CRM, Help desk): Chrome fetches the page the moment a finger lands on
# its link (eagerness moderate), not when it lifts, so the page is on its way before the tap ends. Others ignore it.
PREFETCH = ('<script type="speculationrules">{"prefetch": [{"where": {"selector_matches": ".tabs a, .seg a"}, '
            '"eagerness": "moderate"}]}</script>')


@functools.lru_cache(maxsize=1024)
def _hash_of(path: str, mtime_ns: int, size: int) -> str:
    import hashlib
    b = Path(path).read_bytes()
    return hashlib.sha1(b).hexdigest() + hashlib.sha256(b).hexdigest()


def _hash(f: Path) -> str:
    """The file's sha1 then its sha256, in hex: worked out again only when the file changes."""
    st = f.stat()
    return _hash_of(str(f), st.st_mtime_ns, st.st_size)


def _current(path: str, v: str) -> bool:
    """True when v is the hash /static/<file> is linked with today: sha1 (asset(), stamp_art) or sha256 (chef's tools)."""
    web = (ROOT / "web").resolve()
    f = (web / path.removeprefix("/static/")).resolve()
    if len(v) < 8 or not f.is_relative_to(web) or not f.is_file():
        return False
    h = _hash(f)
    return h[:40].startswith(v) or h[40:].startswith(v)


@app.middleware("http")
async def fresh_static(request, call_next):
    """A file under /static without its current hash is checked again on every load (a 304 when it's unchanged), so a
    browser never keeps an old face or an old script after an update: with no Cache-Control, Chrome kept you.svg's
    headset (the owner, 2026-12-13). With its current hash (?v=) it's kept a year (KEEP)."""
    resp = await call_next(request)
    if request.url.path.startswith("/static/"):
        v = request.query_params.get("v", "")
        if resp.status_code == 200 and v and _current(request.url.path, v):
            resp.headers["Cache-Control"] = KEEP
        else:
            resp.headers.setdefault("Cache-Control", "no-cache")
            if resp.status_code in (200, 304):
                # The browser still checks it on every load, but against Vercel's CDN, which keeps it for this deploy
                # (each deploy has its own cache): Penny's 17 poses, the faces and the badges each asked the Python
                # function on every page, 100 to 200 ms apiece, behind every tap on a phone's tab bar (2026-12-20).
                resp.headers["Vercel-CDN-Cache-Control"] = EDGE
    if seo.kept_out(request.url.path):  # the made-up store: read, followed, never listed (seo.STORE)
        resp.headers["X-Robots-Tag"] = seo.NOINDEX
    return resp


FRAMEABLE = ("/tools/roi/embed",)  # made to sit in another site's frame (workshop/roi_calc.py embed_code)


def security_headers(path: str, hosted_site: bool) -> dict[str, str]:
    """Headers every answer carries: no type sniffing, a short referrer, no camera, place or payment. On the hosted site
    also no framing by other sites (clickjacking), except a page made to be embedded. Not a full CSP: the pages run
    inline scripts and styles, so a strict one needs nonces first."""
    out = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin",
           "Permissions-Policy": "camera=(), geolocation=(), payment=(), usb=()"}
    csp = "base-uri 'self'; object-src 'none'"
    if hosted_site and not path.startswith(FRAMEABLE):
        csp += "; frame-ancestors 'self'"
        out["X-Frame-Options"] = "SAMEORIGIN"
    out["Content-Security-Policy"] = csp
    return out


@app.middleware("http")
async def add_security_headers(request, call_next):
    resp = await call_next(request)
    for k, v in security_headers(request.url.path, hosted.HOSTED).items():
        resp.headers.setdefault(k, v)  # a route's own (the Google return page's no-referrer) wins
    return resp


class HeadAsGet:
    """A HEAD request gets what GET would send, headers only. FastAPI's routes answer GET alone, so every page said 405
    to HEAD, and a crawler or link checker that asks HEAD first took the page for broken (2026-12-18)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "HEAD":
            return await self.app(scope, receive, send)

        async def headers_only(message):
            if message["type"] == "http.response.body":
                if message.get("more_body"):
                    return
                message = {"type": "http.response.body", "body": b"", "more_body": False}
            await send(message)
        await self.app(dict(scope, method="GET"), receive, headers_only)


app.add_middleware(HeadAsGet)
app.include_router(learn.router)  # the units' API (workshop/learn.py)
app.include_router(meaning.router)  # Unit 21's API: embeddings, three searches, recall (workshop/meaning.py)
app.include_router(skill_lab.router)  # Unit 22's API: Penny's skills, which one she loads, what the code still checks (workshop/skill_lab.py)
app.include_router(observe_lab.router)  # Unit 23's API: Penny's spans, Phoenix, the pilot week's questions, what leaves the laptop (workshop/observe_lab.py)
app.include_router(observe_lab.receiver)  # Unit 23's own OTLP receiver at /otlp, so Trace export needs nothing installed
app.include_router(rag_sim.router)  # the free RAG simulator at /tools/rag and its capped API (workshop/rag_sim.py)
app.include_router(trace_sim.router)  # the free trace simulator at /tools/trace and its capped live run (workshop/trace_sim.py)
app.include_router(roi_calc.router)  # the free ROI calculator at /tools/roi (workshop/roi_calc.py)
app.include_router(detective.router)  # Trace Detective, the free game at /tools/detective (workshop/detective.py)
app.include_router(chef.router)  # Context Chef, the free game at /tools/chef (workshop/chef.py)
app.include_router(art.router)  # the Art page at /art, and the two pieces' old /tools addresses (workshop/art.py)
app.include_router(redteam.router)  # the free red-team simulator at /tools/redteam, on recorded runs (workshop/redteam.py)
app.include_router(decide_sim.router)  # the free decision model simulator at /tools/decide, on recorded grades (workshop/decide_sim.py)
app.include_router(free_tools.router)  # the free tools page at /tools, which Tools in every top bar opens (workshop/free_tools.py)
app.include_router(links.router)  # short share links, /s/<code>, for a card, a tree or the ROI's numbers (workshop/links.py)
app.include_router(runs.router)  # the Run buttons and article editor on the Advanced lessons (workshop/runs.py)
app.include_router(accounts.router)  # the hosted site's Sign in with Google and saved progress (agent/accounts.py); 404s on a laptop

SWITCHES = hosted.VisitorSwitches(Switches())  # one set on a laptop; one per visitor on the hosted site
phone.SWITCHES = SWITCHES  # a call uses the same switches as the chat
app.include_router(phone.router)  # the phone line (phone.py, VOICE.md): off until Twilio is set up
app.include_router(seo.router)  # the blog, sitemap.xml, robots.txt and llms.txt: plain HTML for search and AI agents (seo.py)
app.include_router(mcp_server.router)  # the course as an MCP server at /mcp, for the student's own agent: read-only, no model (workshop/mcp_server.py)

CATEGORIES = ["Orders & shipping", "Returns & refunds", "Product help", "Account & payments"]  # home page order
HELP_ICON = {  # the Help center's category icons, 24x24 lines in the panel's color; "" is for any other category
    "Orders & shipping": '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "Returns & refunds": '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "Product help": '<path d="M3 11h14v3a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5zM17 12.5h4M7 7.5c0-1 1-1.5 1-2.5M11 7.5c0-1 1-1.5 1-2.5"/>',
    "Account & payments": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>',
    "": '<path d="M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5"/>',
}


# ---- pages --------------------------------------------------------------------

def asset(name: str) -> str:
    """URL with a hash of the file, so browsers never run a stale copy after an edit and keep this one a year (KEEP).
    A hash, not the file's time: on Vercel every file has the same time, so ?v= never changed from one deploy to the next."""
    return f"/static/{name}?v={_hash(ROOT / 'web' / name)[:10]}"


APP_NAME = "Agent Classroom"
# The sidebar: the business (what its customers and its support team see), then what you use to build
# the agent, then your progress.
NAV = [("The business", [("/shop", "Website"), ("/crm", "CRM"), ("/desk", "Help desk")]),
       ("Learn", [("/units", "Roadmap")]),  # how the units fit together: on a phone it's the Learn tab, on a laptop this link
       ("Plan", [(f"/learn/{k}", name) for k, name in learn.PLAN]),
       ("Build", [*((f"/learn/{k}", name) for k, name in learn.LESSONS), ("/agent", "Agent")]),
       ("Pilot", [(f"/learn/{k}", name) for k, name in learn.AFTER_LAUNCH]),
       ("Launch", [(f"/learn/{k}", name) for k, name in learn.LAUNCH]),
       ("Grow", [(f"/learn/{k}", name) for k, name in learn.GROW]),
       ("Watch", [("/traces", "Traces"), ("/review", "Review"), ("/monitor", "Monitor")]),  # close up to wide, as the units meet them (8, 9, 12)
       ("You", [("/you", "Progress"), ("/certificate", "Certificate"), ("/glossary", "Glossary")])]
# The groups that hold the units, numbered from 0 down the sidebar: Plan is Unit 0, the Agent page Unit 7.
UNIT_GROUPS = learn.UNIT_GROUPS


def _units() -> list[tuple[str, str, str]]:
    """(group key, href, name) for every unit in order. A unit's number is its place in this list."""
    return [(UNIT_GROUPS[g], h, n) for g, items in NAV if g in UNIT_GROUPS for h, n in items]


# Pages the course gets to later: the unit that brings you there. Until it's done the sidebar says so, and the page
# opens on a card with your next unit (XP.later in web/xp.js). The Help desk is Guardrails' (Unit 6): a person takes over.
LATER = {"/desk": "guardrails"}
# Watch zooms out: one answer (Traces), one chat (Review), the whole week (Monitor). The line under each says which.
ZOOM = {"/traces": "One answer", "/review": "One chat", "/monitor": "The whole week"}


# Pages a unit is about, which open on a preview card for someone who just started: what the page is and which
# unit it belongs to, with their next unit one tap away. The card goes once you reach the first unit that sends
# you there (so a link in a lesson never lands on it). Traces has none: Unit 1 already sends you there.
PREVIEW = {"/agent": ("agent", "This is {bot}, all put together",
                      "From Unit 1 you build {bot} piece by piece: the prompt, memory, knowledge, tools, the loop and "
                      "guardrails, and try each one here. Unit 7 puts the parts back together, and you can switch one off "
                      "to see what it does."),
           "/review": ("errors", "Review: read the conversations that went wrong",
                       "Once {bot} has talked to customers, you read her conversations here, mark each one pass or "
                       "fail and say why. The biggest group of fails is what you fix first."),
           "/monitor": ("watch", "Monitor: how {bot} is doing, day by day",
                        "Once {bot} talks to customers, this page counts each day's chats, hand-offs, cost and waits, and "
                        "raises an alert when a number moves the wrong way.")}


def _unit_names(text: str) -> str:
    """__UNIT:trace__ in a page becomes "Unit 8 · Tracing": the number from the sidebar's order, never typed by hand."""
    named = {h.rsplit("/", 1)[-1]: f"Unit {i} · {n}" for i, (_, h, n) in enumerate(_units())}
    return re.sub(r"__UNIT:([a-z_]+)__", lambda m: named.get(m.group(1), m.group(0)), text)


def _unit_ids() -> list[str]:
    """Every unit in order, as the sidebar numbers them: Plan is Unit 0, the Agent page Unit 7."""
    return [h.rsplit("/", 1)[-1] for _, h, _ in _units()]


def _preview_from(href: str) -> str:
    """The unit before the first one whose lesson links to `href`: finish it and the page opens without a card.
    Unit 0 (Plan) is left out: it points ahead at pages on purpose, before any of them is built."""
    ids = _unit_ids()
    for i, uid in enumerate(ids):
        f = ROOT / "web" / "learn" / f"{uid}.html"
        if uid in dict(learn.PLAN):
            continue
        if f.is_file() and re.search(rf'href="{re.escape(href)}["#?]', f.read_text(encoding="utf-8")):
            return ids[max(i - 1, 0)]
    return PREVIEW[href][0]


def _preview(href: str) -> str:
    """The script that puts the preview card on `href` (XP.later in web/xp.js)."""
    at, title, text = PREVIEW[href]
    bot = business.get("assistant_name") or "the assistant"
    args = {"key": href.strip("/"), "unit": _preview_from(href), "at": at,
            "title": title.format(bot=bot), "text": text.format(bot=bot)}
    if href == "/agent":  # her face on the card, and where to chat with her before the test bench unlocks
        args |= {"who": bot, "go": {"text": f"Want to try {bot} now?", "link": "Chat in the store", "href": "/shop"}}  # the phone's tab says Store, the sidebar Website: "store" reads right on both
    return f"<script>XP.later({json.dumps(args).replace('</', '<\\/')});</script>"


coach.NAV = NAV  # Kai's site map is this sidebar (workshop/coach.py)


# On a phone (860px wide or less) the sidebar folds into five tabs along the bottom, as plain links. Each tab opens
# its first page. A tab with more than one page lists them in a segmented control at the top of the page, and the
# units are all on Learn (/units), so every page in NAV is one or two taps away (tests/test_site.py checks it).
_ICON = {  # 24x24 line icons, drawn with the text color
    "learn": '<path d="M3 8l9-4 9 4-9 4z"/><path d="M7 10v5c0 1.5 2.2 3 5 3s5-1.5 5-3v-5M21 8v6"/>',
    "store": '<path d="M5 8h14l-1 12H6z"/><path d="M9 10V7a3 3 0 0 1 6 0v3"/>',
    "agent": '<rect x="5" y="8" width="14" height="11" rx="3"/><path d="M12 4v4M9.5 13h.01M14.5 13h.01M9 16.5h6"/>',
    "watch": '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
    "you": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4.5-6 8-6s7 2 8 6"/>',
    # The light/dark button: a moon while the page is light (press it for dark), a sun while it is dark (skins.css).
    "look": '<path class="i-moon" d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>'
            '<g class="i-sun"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/></g>',
}


def tabs() -> list[tuple[str, str, list[str]]]:
    """(name, icon, pages): the first page is where the tab goes."""
    g = {group: [h for h, _ in items] for group, items in NAV}
    units = [h for _, h, _ in _units() if h != "/agent"]
    # Learn opens the course map (/units); You is your progress, the certificate and the glossary, as in the sidebar.
    return [("Learn", "learn", ["/units", *units]), ("Store", "store", g["The business"]), ("Agent", "agent", ["/agent"]),
            ("Watch", "watch", g["Watch"]), ("You", "you", g["You"])]


def _tab_bar(active: str) -> tuple[str, str]:
    """The tab bar, and the segmented control for the open tab (empty if it has one page, or it's the units)."""
    here = next((t for t in tabs() if active in t[2]), None)
    label = dict(x for group in NAV for x in group[1])
    mark = lambda on: ' aria-current="page"' if on else ""
    # Each icon sits in a pill that fills in on the open tab. The Agent tab is Penny's face, and Learn gets an
    # amber dot while a unit is half done (XP.cont in web/xp.js).
    pic = lambda key: ('<img src="/static/art/penny.svg" alt="" class="tab-face">' if key == "agent" else
                       f'<svg viewBox="0 0 24 24" aria-hidden="true">{_ICON[key]}</svg>')
    bar = "".join(f'<a href="{t[2][0]}" data-tab="{t[1]}"{mark(t == here)}><span class="tab-i">{pic(t[1])}'
                  f'{"<i class=tab-dot hidden></i>" if t[1] == "learn" else ""}</span>{t[0]}</a>' for t in tabs())
    seg = ""
    if here and len(here[2]) > 1 and here[1] != "learn":
        seg = f'<nav class="seg" aria-label="{here[0]}">' + "".join(
            f'<a href="{h}"{mark(h == active)}>{html.escape(label[h])}</a>' for h in here[2]) + "</nav>"
    return f'<nav class="tabs" aria-label="Sections">{bar}</nav>', seg


# Words a page writes into its HTML for search and AI agents (class="ssr", seo.unit_outline and seo.glossary_list) hide
# once the head marks the page `js`: the page's own script draws over them, so a student never sees them.
SHOP_ICON = '<link rel="icon" type="image/svg+xml" href="/static/art/shop/logo.svg">'  # the store's tab wears its own logo
SSR = '<script>document.documentElement.classList.add("js")</script><style>.js .ssr{display:none}</style>'


def page(title: str, body: str, widget: bool = True, body_class: str = "", active: str = "", bare: bool = False,
         meta: str = "") -> HTMLResponse:
    """Every page: the workshop sidebar and the page. The Website is the store's, so it carries the store's
    name; every other page is part of the app you build the agent in. A bare page (the landing) has no
    sidebar, tabs or chat bubble: those start when you enter the course. `meta` is a public page's description,
    canonical address, share tags and JSON-LD (seo.page_meta)."""
    b = business.load()
    if STORE.name:  # your own store: the Help desk is open from day one, without tutorials about Copper Pot (style.css, xp.js)
        body_class = f"{body_class} own-store".strip()
    if not team.member():  # a customer on your store: no sidebar, no workshop
        body_class += " visitor"
    body = _unit_names(body)
    if bare:
        return HTMLResponse(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>{meta}{seo.FAVICON}{SSR}<link rel="stylesheet" href="{asset("style.css")}">
<script src="{asset("faces.js")}"></script><script src="{asset("icons.js")}"></script><script src="{asset("touch.js")}"></script>
<script src="{asset("speech.js")}"></script><script src="{asset("stream.js")}"></script>{telemetry.tags()}</head><body class="{body_class}">{body}</body></html>""")
    store = html.escape(b["name"])
    current = ' aria-current="page"'
    lessons = [h for _, h, _ in _units()]  # numbered from 0, as the units are
    def link(href, label):
        under = (f"<small>{store}</small>" if href == "/shop" else
                 f"<small>Unit {lessons.index('/learn/' + LATER[href])}</small>" if href in LATER and not STORE.name else
                 f"<small>{ZOOM[href]}</small>" if href in ZOOM else "")
        n = f'<span class="side-n">{lessons.index(href)}</span>' if href in lessons else ""
        if href == "/units":  # Roadmap: a ring that fills as units get done, and the count under it (XP.lessons)
            n = f'<span class="side-n side-all"><svg viewBox="0 0 24 24" aria-hidden="true">{_ICON["learn"]}</svg></span>'
            under = f'<small id="side-units">{sum(1 for h in lessons if h.rsplit("/", 1)[-1] not in learn.OPTIONAL)} units · ★ core path</small>'
        uid = href.rsplit("/", 1)[-1]
        core = learn.CORE.get(uid)
        done = (f' data-lesson="{uid}"' + (" data-optional" if uid in learn.OPTIONAL else "")
                + (f' data-core="{core if core == "all" else " ".join(map(str, core))}"' if core else "")) if href in lessons else ""
        return f'<a href="{href}"{current if href == active else ""}{done}>{n}{html.escape(label)}{under}</a>'
    nav = "".join(f"<h2>{group}</h2>" + "".join(link(h, label) for h, label in items) for group, items in NAV)
    # Light or dark (web/skin.js; light, Cream paper, unless you pressed the moon), set before anything paints.
    # The Dark look's turned colors for style.css (workshop/dark.py) load before skins.css, so skins.css has the last word.
    # The menu you hid (the tab on its edge, XP.side in web/xp.js) stays hidden on the next page, set here too.
    script = ('<script>(()=>{let s;try{s=localStorage.getItem("site.skin")}catch{}'
              'document.documentElement.dataset.skin=s==="dark"?"dark":"paper"})()</script>'
              '<script>try{if(localStorage.getItem("site.side")==="off")document.documentElement.dataset.side="off"}catch{}</script>'
              f'<link rel="stylesheet" href="{_dark_href()}"><link rel="stylesheet" href="{_dark_href("skins.css")}">')
    script += f'<script src="{asset("faces.js")}"></script>'  # face(): the same picture for a person on every page
    script += f'<script src="{asset("icons.js")}"></script>'  # icon(): the drawn icons for labels, in place of emoji
    script += f'<script src="{asset("xp.js")}"></script>'     # XP and levels from the units
    script += f'<script src="{asset("signin-box.js")}"></script>'  # the hosted site's sign-in box: Google or email
    script += f'<script src="{asset("account.js")}"></script>'  # the hosted site: sign in, and your progress follows you
    script += f'<script src="{asset("waterfall.js")}"></script>'  # a trace drawn as a waterfall (Traces, Unit 8)
    script += f'<script src="{asset("switches.js")}"></script>'  # switch parts of the agent off (Agent page; a banner on Traces)
    script += f'<script src="{asset("speech.js")}"></script>'  # the browser's voice, for Penny's mic and Kai's
    script += f'<script src="{asset("stream.js")}"></script>'  # answers that come as they're made: Penny's steps, Kai's words
    script += f'<script src="{asset("sheet.js")}"></script>'  # a panel that fills a phone: Back closes it, it fits above the keyboard
    script += f'<script src="{asset("touch.js")}"></script>'  # on a touch screen the words say tap, not click
    # Kai, your coach, at the foot of the sidebar: a chat on every workshop page (web/kai.js). The store's website
    # is Penny's, so there Kai only gives a short tour of it (web/tour.js), with no chat.
    on_site = active == "/shop"
    coach_js = "tour.js" if on_site else "kai.js"
    # A workshop page with a short tour of its own (the CRM, the Help desk) sets window.PAGE_TOUR; the store's
    # tour file draws it, beside Ask Kai. There Ask Kai's panel opens with the tour on top (web/kai.js), so the
    # button says it holds both.
    has_tour = not on_site and "window.PAGE_TOUR" in body
    page_tour = f'\n<script src="{asset("tour.js")}"></script>' if has_tour else ""
    # The face's room (a .face.sm, 36 px) is kept before kai.js draws it: on a phone the button grew from 35 to 51 px
    # and the page under it jumped (2026-12-18).
    coach = ('<button type="button" class="kai-ask" id="tour-open" aria-haspopup="dialog" aria-controls="tour">'
             '<span class="kai-face" style="min-width:36px;min-height:36px"></span><span><b>Store tour</b><small>Five cards with Kai</small></span></button>' if on_site else
             '<button type="button" class="kai-ask" id="kai-open" aria-haspopup="dialog" aria-controls="kai-panel">'
             f'<span class="kai-face" style="min-width:36px;min-height:36px"></span><span><b>Ask Kai</b><small>{"Tour or a question" if has_tour else "Your coach"}</small></span></button>')
    if widget:
        info = {"name": b["name"], "assistant": b.get("assistant_name", "the assistant")}
        script += (f'<script>window.STORE = {json.dumps(info)};</script>'
                   f'<script src="{asset("widget.js")}" defer></script>')
    bar, seg = _tab_bar(active)
    if not on_site:
        body = dark.dark_page(body)  # the Dark look's colors for the page's own <style> blocks and SVG colors
    return HTMLResponse(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<title>{html.escape(title)} · {store if active == "/shop" else APP_NAME}</title>{meta}
{SHOP_ICON if active == "/shop" else seo.FAVICON}{SSR}<link rel="stylesheet" href="{asset("style.css")}">{script}{telemetry.tags()}{PREFETCH}</head><body class="{body_class}">
<aside class="side" id="side-menu"><div class="side-top"><a class="side-brand" href="/" title="Home">{APP_NAME}</a>
<button type="button" class="side-look" id="look-open" aria-pressed="false" title="Dark look"><svg viewBox="0 0 24 24" aria-hidden="true">{_ICON["look"]}</svg><span class="sr">Dark look</span></button></div>
<a class="side-xp" id="side-xp" href="/you" title="Your progress"></a>
<div class="side-acct" id="side-acct" hidden></div>
<div id="side-cont" hidden></div>
<nav aria-label="Workshop">{nav}</nav>
{coach}</aside>
<button type="button" class="side-tab" id="side-tab" aria-expanded="true" aria-controls="side-menu" aria-label="Menu" title="Hide the menu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 6l-6 6 6 6"/></svg></button>
<main>{seg}{body}</main>
{bar}
<script>XP.lessons(); XP.draw(); XP.cont(); XP.side();</script>
<script src="{asset(coach_js)}"></script>{page_tour}
<script src="{asset("skin.js")}"></script>
</body></html>""")


# ---- the website: what customers see ----------------------------------------------

def _shop_header(b: dict, search: bool = True) -> str:
    """The store's own header: from here down is what a customer would see. On a phone it's one row: the logo,
    a search button that opens the search box, and the cart with its count. The links scroll sideways under it.
    `search=False` on the store's home page, where the help center below has the search box: one box, not two, and the
    search button jumps to it (web/shop.js puts the cursor in it), on a laptop too."""
    # The cart's count is filled in by web/shop.js: the browser knows who is signed in (the chat's customer).
    has_shop = bool((b.get("shop") or {}).get("categories") and tools.catalog())
    n = '<span class="cart-n" data-cart-n hidden></span>'
    shop = f'<a href="/shop#shop">Shop</a><a href="/cart" class="shop-cart">Cart{n}</a><a href="/orders">Orders</a>' if has_shop else ""
    logo = (b.get("shop") or {}).get("logo")  # the store's own mark; the assistant's face stays in the chat
    mark = f'<img src="/static/art/shop/{html.escape(logo)}" alt="">' if logo and (ROOT / "web" / "art" / "shop" / logo).is_file() else ""
    glass = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>'
    find = (f'<button type="button" class="shop-ico" id="shop-find" aria-label="Search help" aria-controls="shop-search" aria-expanded="false">{glass}</button>'
            if search else f'<a class="shop-ico" id="shop-find" href="#help" aria-label="Search help">{glass}</a>')
    box = ('<form class="shop-search" id="shop-search" action="/shop#help" role="search"><input name="q" type="search" placeholder="Search help" '
           'aria-label="Search the help center"></form>') if search else ""
    bag = (f'<a class="shop-ico" href="/cart" aria-label="Cart"><svg viewBox="0 0 24 24" aria-hidden="true">{_ICON["store"]}</svg>{n}</a>'
           if has_shop else "")
    # On a phone the links and the search sit behind a menu button by the bag, so the store starts a row higher (the
    # owner picked it from the mobile UAT's mocks; UAT row 753). A laptop keeps the links in a row and hides the button.
    lines = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
    menu = f'<button type="button" class="shop-ico shop-menu" id="shop-menu" aria-label="Store menu" aria-controls="shop-nav" aria-expanded="false">{lines}</button>'
    look = f'<button type="button" class="shop-nav-find" data-find>{glass}Search help</button>'
    # A "Demo store" pill right after the name, on every store page: hover it, or tap it on a phone, for what that means.
    name = html.escape(b["name"])
    demo = (f'<button type="button" class="shop-pill" id="shop-pill" aria-expanded="false" aria-controls="shop-pill-tip">Demo store</button>'
            f'<span class="shop-pill-tip" id="shop-pill-tip" role="note">{name} is made up for the Agent Classroom: a demo store with demo '
            f'customers and demo orders, and nothing is ever charged.</span>')
    return f"""<header class="shop-head"><div class="shop-brand"><a class="shop-logo" href="/shop">{mark}{name}</a>{demo}</div><p class="shop-icons{"" if search else " go"}">{find}{menu}{bag}</p>
<nav aria-label="Store" id="shop-nav">{shop}<a href="/shop#help">Help center</a>{look}</nav>
{box}<script src="{asset("shop.js")}" defer></script></header>"""


def _picture(name: str | None, alt: str = "") -> str:
    """A picture from web/art/shop/, or a soft blank tile when the store has none."""
    if name and (ROOT / "web" / "art" / "shop" / name).is_file():
        return f'<img src="/static/art/shop/{html.escape(name)}" alt="{html.escape(alt)}" loading="lazy">'
    return f'<span class="shop-blank" aria-hidden="true">{html.escape(alt[:1])}</span>'


def _shop(b: dict) -> str:
    """The hero and the category tiles, from shop: in business.yaml and the catalog. Empty without shop:.
    A tile opens that category's page (/shop/<category>); prices are only on those pages."""
    shop = b.get("shop") or {}
    hero, products = shop.get("hero") or {}, tools.catalog()
    if not hero:
        return ""
    bot = html.escape(b.get("assistant_name", "the assistant"))
    ask = f'<button type="button" class="shop-btn" data-ask="">Ask {bot} about a product</button>' if products else ""
    out = f"""<section class="shop-hero"><div><h1>{html.escape(hero.get("title") or b.get("tagline") or b["name"])}</h1>
<p>{html.escape(hero.get("text", ""))}</p><p class="shop-ctas">{ask}<a class="shop-btn ghost" href="/shop#help">Get help</a></p></div>
{_picture(hero.get("image"), "")}</section>"""
    cats = tools.shop_categories()
    if cats:
        def tile(c):
            pic = next((p["image"] for p in products if p["category"] == c and p.get("image")), None)
            return (f'<a class="shop-cat" href="/shop/{tools.slug(c)}">'
                    f'{_picture(pic, "") if pic else _picture(None, c)}<span>{html.escape(c)}</span></a>')
        out += f"""<section id="shop"><h2>Shop by category</h2>
<p class="shop-lead">Pick one to see what we have. A question about a product? Ask {bot}, bottom right.</p>
<div class="shop-cats">{"".join(tile(c) for c in cats)}</div>
<p class="shop-demo">A demo store for the workshop: no order ships and nothing is charged.</p></section>"""
    return out


def _price(n: float) -> str:
    return f"${n:,.0f}" if n == int(n) else f"${n:,.2f}"


def _stars(r: dict, long: bool = False) -> str:
    count = f'{r["count"]:,} reviews' if long else f'({r["count"]:,})'
    return (f'<span class="prod-stars" aria-label="{r["average"]} out of 5 stars from {r["count"]} reviews">'
            f'<span aria-hidden="true">★</span> {r["average"]} <small>{count}</small></span>')


def _swatches(p: dict, big: bool = False) -> str:
    """Colors as dots (sold out: hollow and crossed). Sizes, which have no color, as small text chips.
    Hover, or the product page, gives each one's stock in the same words Penny gets."""
    v = p.get("variants")
    if not v:
        return ""
    e = html.escape
    def one(o):
        out = "" if o.get("in_stock", True) else " out"
        tip = e(f'{o["name"]}: {tools.stock_words(o).lower()}')
        if o.get("swatch"):
            return f'<span class="swatch{out}" style="--sw:{e(o["swatch"])}" title="{tip}" aria-label="{tip}"></span>'
        return f'<span class="opt{out}" title="{tip}">{e(o["name"])}</span>'
    if big:  # the product page: every option with its stock written out
        rows = "".join(f'<li>{one(o)}<b>{e(o["name"])}</b> <span class="{"out" if not o.get("in_stock", True) else "ok"}">'
                       f'{e(tools.stock_words(o))}</span></li>' for o in v["options"])
        return f'<h2 class="pp-h">{e(v["type"])}</h2><ul class="pp-opts">{rows}</ul>'
    return f'<p class="prod-sws" aria-label="{e(v["type"])}">{"".join(one(o) for o in v["options"])}</p>'


def _buy_box(p: dict, bot: str) -> str:
    """The product page's Add to cart: pick a color or size, how many, then add. The server checks stock again
    (tools.shop_add, the same check_cart_item as Penny's add_to_cart), so a sold-out option can't sneak in.
    On a phone a bar at the bottom keeps the price, your pick and Add to cart in reach once the box scrolls away."""
    e = html.escape
    v = p.get("variants")
    if v:
        def one(o):
            out = not o.get("in_stock", True)
            dot = (f'<span class="swatch{" out" if out else ""}" style="--sw:{e(o["swatch"])}"></span>' if o.get("swatch") else "")
            return (f'<label class="pp-opt{" out" if out else ""}"><input type="radio" name="option" value="{e(o["name"])}"'
                    f'{" disabled" if out else " checked" if o is only else ""}>{dot}<b>{e(o["name"])}</b> <span class="{"out" if out else "ok"}">'
                    f'{e(tools.stock_words(o))}</span></label>')
        # When one option is in stock it's the only one you can pick, so it's picked for you.
        left = [o for o in v["options"] if o.get("in_stock", True)]
        only = left[0] if len(left) == 1 else None
        pick = f'<fieldset class="pp-opts"><legend class="pp-h">{e(v["type"])}</legend>{"".join(one(o) for o in v["options"])}</fieldset>'
        sold_out = not any(o.get("in_stock", True) for o in v["options"])
    else:
        _, cls = _badge(p)
        pick = f'<p class="prod-badge {cls}">{e(tools.availability(p))}</p>'
        sold_out = not p.get("in_stock", True)
    qty = "".join(f"<option>{n}</option>" for n in range(1, guardrails.CART_MAX_QUANTITY + 1))
    return f"""<form class="pp-buy" id="pp-buy" data-product="{e(p["name"])}" data-kind="{e(v["type"].lower()) if v else ""}">{pick}
<p class="pp-add"><label>Qty <select name="quantity" aria-label="How many">{qty}</select></label>
<button class="shop-btn"{" disabled" if sold_out else ""}>{"Sold out" if sold_out else "Add to cart"}</button></p>
<p class="pp-added" id="pp-added" role="status"></p>
<div class="pp-bar" id="pp-bar" hidden><button type="button" class="pp-penny" id="pp-penny" aria-label="Ask {bot}" hidden></button><p><b>{_price(p["price"])}</b><small id="pp-bar-opt"></small></p>
<button type="submit" class="shop-btn"{" disabled" if sold_out else ""}>{"Sold out" if sold_out else "Add to cart"}</button></div></form>"""


def _badge(p: dict) -> tuple[str, str]:
    """A short stock badge for a card, and its class. The full sentence (tools.availability) is its tooltip
    and on the product page, in the same words Penny gets."""
    full = tools.availability(p)
    v = p.get("variants")
    opts = v["options"] if v else [p]
    out = [o for o in opts if not o.get("in_stock", True)]
    def back(o):
        w = o.get("back_in_weeks")
        return f"back in ~{w} wk{'s' if w != 1 else ''}" if w else "no date yet"
    if not out:
        return "In stock", "ok"
    if len(out) == len(opts):
        return ("Out of stock · " + back(out[0]) if len({back(o) for o in out}) == 1 else "Out of stock"), "out"
    if len(out) == 1:
        return f'{out[0]["name"]} {back(out[0])}', "some"
    return f'Some {v["type"].lower()}s sold out', "some"


def _product_card(p: dict, bot: str) -> str:
    """One product on a category page: picture, name, price, stars, a short description, colors and stock.
    The whole card opens the product's page; Ask asks Penny about it."""
    e = html.escape
    url = tools.product_url(p)
    r = p.get("reviews")
    badge, kind = _badge(p)
    return f"""<article class="prod"><a class="prod-pic" href="{url}" tabindex="-1" aria-hidden="true">{_picture(p.get("image"), p["name"])}</a>
<div class="prod-body"><h3><a href="{url}">{e(p["name"])}</a></h3>
<p class="prod-line"><span class="prod-price">{_price(p["price"])}</span>{_stars(r) if r else ""}</p>
<p class="prod-desc">{e(p.get("description", ""))}</p>{_swatches(p)}
<p class="prod-badge {kind}" title="{e(tools.availability(p))}">{e(badge)}</p>
<p class="prod-foot"><a class="shop-btn" href="{url}">View</a><button type="button" class="shop-btn ghost" data-ask="Tell me about the {e(p["name"])}.">Ask {bot}</button></p></div></article>"""


def _shop_nav(cats: list[str], current: str) -> str:
    return "".join(f'<a href="/shop/{tools.slug(c)}"{" aria-current=page" if c == current else ""}>{html.escape(c)}</a>' for c in cats)


@app.get("/shop/{category}", response_class=HTMLResponse)
def shop_page(category: str):
    """One category of the shop: a card for every product in it. A card opens the product's own page."""
    b = business.load()
    cats = tools.shop_categories() if b.get("shop") else []
    cat = next((c for c in cats if tools.slug(c) == category), None)
    if cat is None:
        raise HTTPException(404, "No such category")
    bot = html.escape(b.get("assistant_name", "the assistant"))
    items = [p for p in tools.catalog() if p["category"] == cat]
    cards = "".join(_product_card(p, bot) for p in items)
    few = " prods-3" if len(items) in (3, 5, 6) else ""  # 3 across, so 5 doesn't leave one card alone on a row of 4
    return page(cat, _shop_header(b) + f"""<p class="crumb"><a href="/shop#shop">Shop</a> › {html.escape(cat)}</p>
<nav class="shop-tabs" aria-label="Categories">{_shop_nav(cats, cat)}</nav><h1 class="shop-title">{html.escape(cat)}</h1>
<div class="prods{few}">{cards}</div><p class="shop-demo">A demo store for the workshop: no order ships and nothing is charged.</p>""",
                body_class="site", active="/shop")


def _reviews(r: dict) -> str:
    """The reviews block of a product page: the star breakdown as bars, what people praise and complain
    about, and the sample reviews. All of it is what search_products gives Penny."""
    e = html.escape
    bars = ""
    if r.get("stars"):
        for n in range(5, 0, -1):
            k = r["stars"][str(n)]
            pct = round(100 * k / r["count"]) if r["count"] else 0
            bars += (f'<li><span>{n} ★</span><span class="bar"><i style="width:{pct}%"></i></span>'
                     f'<span>{pct}%</span></li>')
    m = r.get("mentions") or {}
    said = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    mentions = ""
    if m.get("praise"):
        mentions += f'<div><h3>People like</h3><ul class="pp-like">{said(m["praise"])}</ul></div>'
    if m.get("complaints"):
        mentions += f'<div><h3>Watch out for</h3><ul class="pp-dislike">{said(m["complaints"])}</ul></div>'
    quotes = "".join(f'<li><span class="prod-rs" aria-label="{h["stars"]} stars">{"★" * h["stars"]}{"☆" * (5 - h["stars"])}</span>'
                     f'<p>{e(h["text"])}</p></li>' for h in r.get("highlights", []))
    return f"""<section class="pp-reviews" id="reviews"><h2>Reviews</h2><div class="pp-rv">
<div class="pp-score"><b>{r["average"]}</b><span class="prod-rs" aria-hidden="true">{"★" * round(r["average"])}{"☆" * (5 - round(r["average"]))}</span>
<small>{r["count"]:,} reviews</small>{f'<ul class="pp-bars" aria-label="Reviews per star">{bars}</ul>' if bars else ""}</div>
<div class="pp-said">{f'<div class="pp-mentions">{mentions}</div>' if mentions else ""}<ul class="pp-quotes">{quotes}</ul></div></div></section>"""


@app.get("/shop/{category}/{product}", response_class=HTMLResponse)
def product_page(category: str, product: str):
    """One product: every color or size with its stock, the specs, and the reviews."""
    b = business.load()
    cats = tools.shop_categories() if b.get("shop") else []
    p = next((p for p in tools.catalog() if p["category"] in cats and tools.product_url(p) == f"/shop/{category}/{product}"), None)
    if p is None:
        raise HTTPException(404, "No such product")
    e = html.escape
    bot = e(b.get("assistant_name", "the assistant"))
    cat, r = p["category"], p.get("reviews")
    specs = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in (p.get("specs") or {}).items())
    guide = f'<a class="shop-btn ghost" href="/articles/{e(p["guide"])}">Care guide</a>' if p.get("guide") else ""
    more = "".join(_product_card(o, bot) for o in tools.catalog() if o["category"] == cat and o["name"] != p["name"])
    return page(p["name"], _shop_header(b) + f"""<p class="crumb"><a href="/shop#shop">Shop</a> ›
<a href="/shop/{tools.slug(cat)}">{e(cat)}</a> › {e(p["name"])}</p>
<div class="pp"><div class="pp-pic">{_picture(p.get("image"), p["name"])}</div>
<div class="pp-info"><h1 class="shop-title">{e(p["name"])}</h1>
<p class="prod-line">{f'<a href="#reviews">{_stars(r, long=True)}</a>' if r else ""}</p>
<p class="pp-price">{_price(p["price"])}</p><p class="pp-desc">{e(p.get("description", ""))}</p>
{_buy_box(p, bot)}
<p class="shop-ctas"><button type="button" class="shop-btn ghost" data-ask="Tell me about the {e(p["name"])}.">Ask {bot} about it</button>{guide}</p></div></div>
{f'<section><h2>Specs</h2><table class="pp-specs">{specs}</table></section>' if specs else ""}
{_reviews(r) if r else ""}
{f'<section><h2>More in {e(cat)}</h2><div class="prods">{more}</div></section>' if more else ""}
<p class="shop-demo">A demo store for the workshop: no order ships and nothing is charged.</p>""", body_class="site", active="/shop")


def _store_page(title: str, crumb: str, body: str) -> HTMLResponse:
    """The cart, checkout and orders pages: the store's header, a crumb, and web/cart.js to fill them in.
    The browser knows who is signed in (you, the chat's customer, localStorage "cl.customer"), so the page asks the API."""
    b = business.load()
    if not tools.catalog():
        raise HTTPException(404, "This store has no catalog")
    bot = html.escape(b.get("assistant_name", "the assistant"))
    return page(title, _shop_header(b) + f"""<p class="crumb"><a href="/shop#shop">Shop</a> › {crumb}</p>
<h1 class="shop-title">{html.escape(title)}</h1>{body.replace("{bot}", bot)}
<script src="{asset("cart.js")}" defer></script>""", body_class="site", active="/shop")


@app.get("/cart", response_class=HTMLResponse)
def cart_page():
    """The signed-in customer's cart: what they or Penny's add_to_cart put in it, then Checkout."""
    return _store_page("Your cart", "Cart", '<div class="cart" id="cart" data-assistant="{bot}"><p class="cart-empty">Loading…</p></div>')


@app.get("/checkout", response_class=HTMLResponse)
def checkout_page():
    """A demo checkout: the address on file, the totals the server works out, and Place order.
    Penny has no tool for this: placing an order is the customer's click."""
    return _store_page("Checkout", '<a href="/cart">Cart</a> › Checkout',
                       '<div class="checkout" id="checkout" data-assistant="{bot}"><p class="cart-empty">Loading…</p></div>')


@app.get("/orders", response_class=HTMLResponse)
def orders_page():
    """Your orders: the order system's, and the demo ones placed at checkout. The same list Penny's list_my_orders reads."""
    days = int((business.load().get("returns") or {}).get("window_days") or 30)  # for "return by" on a delivered order
    return _store_page("Your orders", "Orders", f'<div class="orders" id="orders" data-assistant="{{bot}}" data-window="{days}">'
                       '<p class="cart-empty">Loading…</p></div>')


@app.get("/orders/{order_id}", response_class=HTMLResponse)
def order_page(order_id: str):
    """One order and its tracking: the carrier's scans, newest first, and the expected day. Penny's show_page
    opens it. The carrier numbers are made up, so the timeline lives here, not on the carrier's site.
    The browser fills it in for whoever is signed in, so someone else's order number shows "not on this account"."""
    oid = order_id.upper()
    if not re.fullmatch(r"[A-Z]{2,}-\d+", oid):
        raise HTTPException(404, "No such order")
    return _store_page(f"Order {oid}", f'<a href="/orders">Orders</a> › {oid}',
                       f'<div class="orders" id="orders" data-assistant="{{bot}}" data-order="{oid}">'
                       '<p class="cart-empty">Loading…</p></div>')


def _known(customer_id: str) -> None:
    """A customer in the records, and one this visitor may be: with a team password on, a stranger is only ever a guest."""
    if not team.may_be(customer_id):
        raise HTTPException(401, "Sign in to see this.")
    if tools.customer(customer_id) is None:
        raise HTTPException(400, "unknown customer")


@app.get("/api/cart")
def get_cart(customer_id: str):
    _known(customer_id)
    return tools.cart(customer_id)


class CartAddIn(BaseModel):
    customer_id: str
    product: str
    option: str = ""
    quantity: int = 1


@app.post("/api/cart/add")
def cart_add(body: CartAddIn):
    """The product page's Add to cart. The same stock check as Penny's add_to_cart, always on."""
    _known(body.customer_id)
    return tools.shop_add(body.customer_id, body.product, body.option, body.quantity)


class CartLineIn(BaseModel):
    customer_id: str
    index: int
    quantity: int = 0


@app.post("/api/cart/remove")
def cart_remove(body: CartLineIn):
    _known(body.customer_id)
    return tools.shop_remove(body.customer_id, body.index)


@app.post("/api/cart/quantity")
def cart_quantity(body: CartLineIn):
    _known(body.customer_id)
    return tools.shop_set_quantity(body.customer_id, body.index, body.quantity)


@app.get("/api/checkout")
def checkout_quote(customer_id: str):
    """What checkout would charge: worked out by tools.quote from the catalog and business.yaml, never by the page."""
    _known(customer_id)
    person = tools.customer(customer_id)
    return {"customer": person["name"], "guest": not guardrails.signed_in(person), **tools.quote(customer_id)}


class CheckoutIn(BaseModel):
    customer_id: str


@app.post("/api/cart/claim")
def cart_claim(body: CheckoutIn):
    """A guest signed in as this customer: the guest's cart becomes theirs."""
    _known(body.customer_id)
    return tools.take_guest_cart(body.customer_id)


@app.post("/api/checkout")
def checkout_place(body: CheckoutIn):
    """Place order. The page sends only who: prices and stock are checked again here."""
    _known(body.customer_id)
    return tools.place_order(body.customer_id)


@app.get("/api/orders")
def my_orders(customer_id: str):
    _known(customer_id)
    return tools.customer_profile(customer_id)


@app.post("/api/orders/clear")
def clear_orders(body: CheckoutIn):
    """Start the demo over: remove this customer's demo orders. The order system's own orders stay."""
    _known(body.customer_id)
    return {"removed": tools.clear_placed_orders(body.customer_id)}


@app.post("/api/demo/reset")
def reset_demo():
    """The Orders page's "Reset Riley's store" box: the store back to how the course starts (agent/demo.py).
    Lessons and XP live in the browser, so they stay."""
    return {"removed": demo.reset()}


# What the landing's chat offers, each a different part you build: a tool and her orders (Riley's pan), a tool and the
# catalog (a gift, with its product pages) and a help page (the blinking light). Nothing that opens a ticket or
# fills the cart: every visitor is Riley.
LANDING_ASK = ["I want to return the pan I ordered.", "What's a good gift under $50?", "My kettle is blinking red. What do I do?"]


def _orders_in_words(customer_id: str) -> str:
    """A customer's orders in a few words, for the chat's greeting: "2 orders: a pan delivered 8 days ago and a
    kettle on its way". Built from the order system, so it can't say one order when there are two."""
    mine = [o for o in tools.orders() if o["customer_id"] == customer_id]
    said = [f'a {o["item"]} ' + (f'delivered {o["delivered_days_ago"]} days ago' if o.get("status") == "delivered" else "on its way")
            for o in mine]
    n = len(mine)
    return f'{n} order{"" if n == 1 else "s"}' + (": " + " and ".join(said) if said else "")


@functools.lru_cache(maxsize=None)
def _lesson_count(unit: str) -> int:
    """How many lessons a unit has, counted as Kai and the home page's B3 count them; the Agent page (no lessons) is 0."""
    return len(coach.lesson_minutes(unit)) if unit in dict(learn.UNITS) else 0


@app.get("/", response_class=HTMLResponse)
def landing(request: Request):
    """The front door: what the course teaches, its stages and paths, the real agent to try and Kai to ask. No sidebar yet."""
    b = business.load()
    # The units, numbered as in the sidebar: Plan the job (Unit 0), Build (the Agent page is Unit 7), Pilot,
    # Launch, and Grow (the Advanced certificate's)
    units = [{"n": i, "id": h.rsplit("/", 1)[-1], "href": h, "name": name, "group": group, "optional": h.rsplit("/", 1)[-1] in learn.OPTIONAL,
              "core": h.rsplit("/", 1)[-1] in learn.CORE,  # on the ★ core path: its chip wears the star
              "lessons": _lesson_count(h.rsplit("/", 1)[-1])}  # the closing card's skyline: one tile a lesson
             for i, (group, h, name) in enumerate(_units())]
    data = {"store": b["name"], "bot": b.get("assistant_name", "the assistant"), "units": units, "bosses": len(story.BOSSES),
            "ask": LANDING_ASK, "customer": tools.customers()[0]["id"],
            "me": tools.customers()[0]["name"].split()[0], "my_orders": _orders_in_words(tools.customers()[0]["id"])}
    safe = json.dumps(data).replace("</", "<\\/")
    body = f"<script>window.LANDING = {safe};</script>" + (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    title = f"{APP_NAME} · Build an AI agent. Break it. Prove it works."
    return page(title, body, body_class="landing", bare=True, meta=seo.home_meta(title, seo.base_url(request)))


@app.get("/shop", response_class=HTMLResponse)
def home(request: Request, q: str = ""):
    """The store's website: its shop (if business.yaml has shop:) and the help center below it."""
    arts = knowledge.load_articles()
    b = business.load()
    order = CATEGORIES + sorted({a["category"] for a in arts} - set(CATEGORIES))
    # Every guide, one panel per category: an icon, a count and a row per title, so all of them fit in about one
    # screen. A title's summary shows on hover; a category not in HELP_ICON gets a plain page icon.
    def panel(i, cat, items):
        rows = "".join(f'<li><a href="/articles/{a["slug"]}" title="{html.escape(_summary(a["body"]))}">'
                       f'<span>{html.escape(a["title"])}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a></li>'
                       for a in items)
        return (f'<section class="hc-panel hc-t{i % 4}"><h3><span class="hc-ico"><svg viewBox="0 0 24 24" aria-hidden="true">'
                f'{HELP_ICON.get(cat, HELP_ICON[""])}</svg></span>{html.escape(cat)}<small>{len(items)} guide{"" if len(items) == 1 else "s"}</small></h3><ul>{rows}</ul></section>')
    groups = [(cat, [a for a in arts if a["category"] == cat]) for cat in order]
    sections = '<div class="hc-panels">' + "".join(panel(i, c, items) for i, (c, items) in enumerate(g for g in groups if g[1])) + "</div>"
    found = ""
    if q.strip():
        hits = knowledge.search(q, k=5)
        found = (f'<h3 class="help-cat">Results for “{html.escape(q)}”</h3><div class="grid">' + "".join(
            f'<a class="card" href="{html.escape(h["url"])}"><h3>{html.escape(h["title"])}</h3><p>{html.escape(h["section"])}</p></a>'
            for h in hits) + "</div>") if hits else f'<p class="help-none">Nothing matched “{html.escape(q)}”. Try other words, or ask the chat.</p>'
    shop = _shop(b)
    assistant = html.escape(b.get("assistant_name", "the assistant"))
    title = "Help center" if shop else "How can we help?"
    help_center = f"""<section class="help" id="help"><h2>{title}</h2>
<p>{"" if shop else html.escape(b.get("tagline", "")) + " "}Browse the guides, or ask {assistant}, our AI agent, bottom right.</p>
<form class="help-search" action="/shop#help" role="search"><input name="q" type="search" value="{html.escape(q)}" placeholder="Search the help center"
 aria-label="Search the help center"><button>Search</button></form>{found}{sections}</section>"""
    store = b["name"]
    meta = seo.page_meta(f"Home · {store}", f"{store} is the made-up home and kitchen store in {APP_NAME}, a free course. "
                         f"{b.get('assistant_name', 'The assistant')}, the AI service agent you build, answers its customers.",
                         "/shop", seo.base_url(request))
    return page("Home", _shop_header(b, search=False) + shop + help_center, body_class="site", active="/shop", meta=meta)


_LIST_LINE = re.compile(r"\s*(\d+\.|[-*+])\s")


def _article_html(text: str) -> str:
    """An article's markdown as HTML. Markdown needs a blank line before a list, and the articles often go straight
    from "do it yourself:" to "1. ...", which would run the steps into one paragraph. So add the blank line here."""
    lines, out = text.split("\n"), []
    for i, line in enumerate(lines):
        prev = lines[i - 1] if i else ""
        if _LIST_LINE.match(line) and prev.strip() and not _LIST_LINE.match(prev) and not prev.startswith((" ", "\t", "#")):
            out.append("")
        out.append(line)
    return markdown.markdown("\n".join(out), extensions=["tables"])


@app.get("/articles/{slug}", response_class=HTMLResponse)
def article(slug: str):
    arts = knowledge.load_articles()
    art = next((a for a in arts if a["slug"] == slug), None)
    if art is None:
        raise HTTPException(404, "No such article")
    body = _article_html(art["body"])
    related = "".join(f'<a href="/articles/{a["slug"]}">{html.escape(a["title"])}</a>'
                      for a in arts if a["category"] == art["category"] and a["slug"] != slug)
    b = business.load()
    return page(art["title"], _shop_header(b) + f"""<p class="crumb"><a href="/shop#help">Help center</a> › {html.escape(art["category"])}</p>
<div class="art-wrap"><article>{body}</article><aside class="art-side"><h4>More in {html.escape(art["category"])}</h4>{related}
<h4>Still stuck?</h4><p>Ask {html.escape(b.get("assistant_name", "the assistant"))} in the chat, bottom right.</p></aside></div>""",
                body_class="site", active="/shop")


# ---- what the team sees ----------------------------------------------------------

def _named(file: str) -> str:
    """A page from web/ with __ASSISTANT__ filled in: the pages say "Penny", not "the assistant"."""
    name = business.get("assistant_name") or "the assistant"
    return (ROOT / "web" / file).read_text(encoding="utf-8").replace("__ASSISTANT__", html.escape(name))


@app.get("/agent", response_class=HTMLResponse)
def agent_page(request: Request):
    """How the assistant is built: every part, what it is in this store, and the file it lives in."""
    units = _units()
    n = next(i for i, (_, href, _) in enumerate(units) if href == "/agent")
    kicker = f"Unit {n} of {len(units)}"  # worked out from the sidebar, so it can't go stale when a unit is added
    body = _named("agent.html").replace("__UNIT_OF__", kicker) + _preview("/agent")
    body += f'<script src="{asset("learn/ask.js")}" defer></script>'  # select words on the page and ask Kai about them
    meta = seo.unit_meta("agent", n, "Agent", seo.base_url(request), title=f"Agent · {APP_NAME}")
    return page("Agent", body, body_class="agent", active="/agent", meta=meta)


def _path_data() -> str:
    """window.PATH, for Learn: every unit, the lesson that checks each piece of your work (and so earns its badge),
    the bosses and the cast."""
    lessons = [{"n": i, "id": href.rsplit("/", 1)[-1], "name": name, "href": href, "unit": group,
                "mins": coach.unit_minutes(href.rsplit("/", 1)[-1]) if href.startswith("/learn/") else 0,
                "optional": href.rsplit("/", 1)[-1] in learn.OPTIONAL, "core": learn.CORE.get(href.rsplit("/", 1)[-1])}
               for i, (group, href, name) in enumerate(_units())]
    work = {**{f"mission-{d}": u for d, u in learn.WORK.items()}, **{f"challenge-{d}": u for d, u in learn.CHALLENGE.items()},
            **{f"boss-{cid}": learn.WORK[9] for cid in story.BOSSES}}
    ids = {u: coach.lesson_ids(u) for u, _ in work.values()}  # "at": the lesson's place in its unit, for course order
    work = {k: {"unit": u, "lesson": sid, "at": ids[u].index(sid) if sid in ids[u] else 0} for k, (u, sid) in work.items()}
    bosses = [{"id": cid, "name": b["name"]} for cid, b in story.BOSSES.items()]
    data = json.dumps({"lessons": lessons, "work": work, "bosses": bosses, "cast": story.CAST, "who": story.WHOS_WHO}).replace("</", "<\\/")
    return f"<script>window.PATH = {data};</script>"


@app.get("/learn")
def path_page():
    """The Path is now Learn, the course map. Old links work."""
    return RedirectResponse("/units", status_code=301)


@app.get("/scorecard")
def scorecard_page():
    """Progress was a page of its own, then part of Learn, and is the You tab's first page again (/you). Old links work."""
    return RedirectResponse("/you", status_code=301)


# Short links for the owner's profiles: each one opens the home page tagged with its channel, so the usage report can
# tell those visits apart (web/telemetry.js reads utm_source; an app's own browser often sends no referrer). A 302, not
# a 301, so a browser never keeps the target and a link can point somewhere else later. /reel is the Instagram bio's.
SHORT_LINKS = {"reel": "instagram", "ig": "instagram", "xhs": "rednote", "x": "x", "li": "linkedin", "yt": "youtube",
               "tt": "tiktok", "tiktok": "tiktok", "rd": "reddit", "reddit": "reddit"}


def _short_link(source: str):
    return lambda: RedirectResponse(f"/?utm_source={source}", status_code=302)


for _path, _source in SHORT_LINKS.items():
    app.get(f"/{_path}", include_in_schema=False)(_short_link(_source))


@app.get("/units.md")
def units_md(request: Request):
    """The roadmap in words, for agents (seo.units_markdown)."""
    base = seo.base_url(request)
    return seo.markdown_response(seo.units_markdown(_units(), base), f"{base}/units")


@app.get("/units", response_class=HTMLResponse)
def units_page(request: Request):
    """Learn, the Learn tab on a phone: your path, what's up next, then every unit as a checklist by group, like the
    sidebar. Your level, badges and the hard cases are on the You tab (/you). An agent asking for Markdown gets
    the roadmap in words."""
    if seo.wants_markdown(request):
        return units_md(request)
    body = _path_data() + (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    base = seo.base_url(request)
    course = {"@context": "https://schema.org", "@type": "Course", "name": APP_NAME, "description": seo.HOME_LINE, "url": f"{base}/units",
              "provider": seo.publisher(base), "author": seo.author(base), "isAccessibleForFree": True, "inLanguage": "en",
              "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "online"},
              "hasPart": [{"@type": "LearningResource", "name": f"Unit {i} · {name}", "url": f"{base}{h}"} for i, (_, h, name) in enumerate(_units())]}
    meta = seo.page_meta(f"Learn · {APP_NAME}", f"All {len(_units())} units of {APP_NAME}, in order: plan the job, build an AI service agent "
                         "part by part, then trace, test, launch and grow it. Each unit is a few short lessons you do in the browser.",
                         "/units", base, ld=(course,))
    resp = page("Learn", body, widget=False, body_class="units", active="/units", meta=seo.md_link("/units") + meta)
    resp.headers["Vary"] = "Accept"  # the same address answers Markdown to an agent that asks for it
    return resp


@app.get("/you", response_class=HTMLResponse)
def you_page():
    """Your progress, the You tab's first page: your level, the story and your team, your mistakes, your badges,
    Penny's evals and the launch-night hard cases. It's yours alone, so it stays out of the sitemap, as the
    certificate does."""
    body = _path_data() + f'<script src="{asset("whoswho.js")}"></script>' + (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    if STORE.name:
        body = STORE_NOTE.format(store=html.escape(STORE.name), name=html.escape(business.get("name"))) + body
    rep = eval_report.report()
    pct = round(100 * rep["passing"] / rep["total"]) if rep["total"] else 0
    note = EVAL_NOTE.format(passing=rep["passing"], total=rep["total"], k=eval_report.K, pct=pct,
                            stale=" Some results are old or missing, so run them again before you trust the number." if not rep["fresh"] else "")
    body = body.replace("<!-- EVAL_NOTE -->", note, 1)  # with the hard cases: it's about Unit 10, so it doesn't greet you on Unit 0
    return page("Your progress", body, widget=False, body_class="you", active="/you")


# Glossary words that are everyday words too: a lesson never dots them as words Kai can explain (web/learn/ask.js), since
# most of their uses on a page are the everyday sense ("a test", "the loop", "one case"), or the course's own core words.
PLAIN_WORDS = {"agent", "llm", "prompt", "tool", "context", "memory", "loop", "test", "eval", "version",
               "diff", "index", "sample", "signal", "monitor", "flag", "case", "outcome", "spec", "stages", "examples",
               "help desk", "read-only", "secret", "your work", "workflow", "boss", "alert", "resolved", "reopen", "skill",
               "timeout", "judge", "expectation", "pilot", "hazard", "schema", "retrieval", "tool call", "core path",
               "challenge", "certificate"}
# Glossary words that come up on most pages from their unit on: a lesson dots one only where a rarer word leaves room
# (web/learn/ask.js), so "trace" never takes the slot of "Span" on the lesson about spans.
OFTEN_WORDS = {"token", "trace"}


def _sentences(text: str, most: int) -> str:
    """The first sentences of text that fit in about `most` characters (always the first one, cut if it's longer)."""
    out = ""
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        if out and len(out) + len(sent) >= most:
            break
        out = f"{out} {sent}".strip()
    return textwrap.shorten(out, most + 40, placeholder="…")


def _glossary() -> list[dict]:
    """GLOSSARY.md's table as entries for the Glossary page: the word, its meaning as HTML, and the unit that
    teaches it (the first "Unit N" in the meaning), or None for a setup word. One file, so Kai and the page agree."""
    units = _units()
    def inline(md: str) -> str:
        s = html.escape(md, quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"\*([^*\s][^*]*)\*", r"<i>\1</i>", s)
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # a link to a doc in the folder: the name is enough here
        s = re.sub(r"<code>([^<]*)</code>(?=[.,;:!?)])", r'<code class="gl-tight">\1</code>', s)  # no gap before a stop
        return re.sub(r"http://localhost:8800(/[a-z]+)", r'<a href="\1">\1</a>', s)
    out = []
    for line in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| \*\*(.+?)\*\*(.*?) \| (.+) \|$", line)
        if not m:
            continue
        word, aside, meaning = m.group(1), m.group(2).strip(), m.group(3)
        # The course's own word for it, last in the row: In the course: “the dice”. The page shows it under the
        # meaning, and a lesson dots it like the word itself, its card naming the pro term (web/learn/ask.js).
        aka = re.search(r"\s*In the course: ((?:“[^”]+”(?:, )?)+)\.$", meaning)
        if aka:
            meaning = meaning[:aka.start()]
        aka = re.findall(r"“([^”]+)”", aka.group(1)) if aka else []
        # the first unit the course has: the count comes from the sidebar, so a new last unit (Unit 24) gets its chip
        u = next((m for m in re.finditer(r"\bUnit (\d+)\b", meaning) if int(m.group(1)) < len(units)), None)
        n = int(u.group(1)) if u else None
        if n is not None:  # the unit has its own chip, so "(Unit 5)" and ", Unit 10)" leave the sentence
            meaning = re.sub(rf"\s*\(Unit {n}\)", "", meaning, count=1)
            meaning = re.sub(rf", Unit {n}\)", ")", meaning, count=1)
        plain = re.sub(r"[`*]", "", word)
        out.append({"word": plain, "html": inline(word), "aside": inline(aside), "meaning": inline(meaning), "aka": aka,
                    "text": re.sub(r"<[^>]+>", "", inline(meaning)), "id": re.sub(r"[^a-z0-9]+", "-", plain.lower().replace("@", " at ").replace("^", " caret ")).strip("-"),
                    "unit": None if n is None else {"n": n, "name": units[n][2], "href": units[n][1], "group": units[n][0]}})
    return out


@app.get("/glossary.md")
def glossary_md(request: Request):
    """The glossary in words, for agents (seo.glossary_markdown)."""
    base = seo.base_url(request)
    return seo.markdown_response(seo.glossary_markdown(_glossary(), base), f"{base}/glossary")


@app.get("/glossary", response_class=HTMLResponse)
def glossary_page(request: Request):
    """Every word in GLOSSARY.md, searchable, with the unit that teaches it: for review, and for a word you've forgotten.
    An agent asking for Markdown gets the list in words."""
    if seo.wants_markdown(request):
        return glossary_md(request)
    words = _glossary()
    data = json.dumps({"words": words}).replace("</", "<\\/")
    html_ = (ROOT / "web" / "glossary.html").read_text(encoding="utf-8").replace('<div id="gl-out"></div>', f'<div id="gl-out">{seo.glossary_list(words)}</div>', 1)
    body = f"<script>window.GLOSS = {data};</script>" + html_
    meta = seo.glossary_meta(words, seo.base_url(request), title=f"Glossary · {APP_NAME}")
    resp = page("Glossary", body, widget=False, body_class="gloss", active="/glossary", meta=meta)
    resp.headers["Vary"] = "Accept"  # the same address answers Markdown to an agent that asks for it
    return resp


@app.get("/certificate", response_class=HTMLResponse)
def certificate_page():
    """Two certificates: Basic for Units 0 to 15, Advanced for all 25 (adding 16 to 24). Each with your name, the date
    and an ID; printable; saved in this browser only. ?tier=advanced opens on Advanced. With COURSE_URL set, the paper
    and its picture carry the course's link and a QR to it (course_link)."""
    course = json.dumps(course_link()).replace("</", "<\\/")
    return page("Certificate", f'<script id="ct-course" type="application/json">{course}</script>'
                + (ROOT / "web" / "certificate.html").read_text(encoding="utf-8"), widget=False, body_class="cert", active="/certificate")


def course_link() -> dict | None:
    """COURSE_URL in .env: where a new student starts the course, once it has a public home. The certificate puts it on
    the paper with a QR, in the picture you download and in the posts, so each certificate shared brings the next
    student. Unset, or not an http(s) address, it's None and the certificate shows no link: never one to a site
    that isn't there. The QR is its modules as rows of 0s and 1s; the page draws them."""
    import segno  # only here: nothing else needs it

    url = os.environ.get("COURSE_URL", "").strip()
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc or any(c in url for c in ' <>"\''):
        return None
    qr = segno.make(url, error="m", micro=False)
    return {"url": url, "show": url.split("://", 1)[1].rstrip("/"),
            "qr": ["".join("1" if m else "0" for m in row) for row in qr.matrix]}


class FeedbackIn(BaseModel):
    unit: str = Field(max_length=40)
    face: int
    chips: list[str] = Field(default_factory=list, max_length=12)
    text: str = Field(default="", max_length=2000)


@app.post("/api/learn/feedback")
def post_feedback(body: FeedbackIn):
    """How was this unit? The end screen's card: a face, the chips for that face and a line. Latest wins, per unit."""
    try:
        return feedback.save(body.unit, body.face, body.chips, body.text)
    except ValueError as e:
        raise HTTPException(400, str(e))


class RoleIn(BaseModel):
    role: str = Field(max_length=40)
    text: str = Field(default="", max_length=200)  # cut to feedback.ROLE_TEXT once emails and phone numbers are masked


@app.post("/api/learn/role")
def post_role(body: RoleIn):
    """What do you do?, on Unit 0's end card: one pick, and a few words for Something else. Latest wins."""
    try:
        return feedback.save_role(body.role, body.text)
    except ValueError as e:
        raise HTTPException(400, str(e))


def _owner_only(request: Request) -> None:
    """The owner's pages on the hosted site: a 404 for everyone else, as if they weren't there (agent/hosted.py)."""
    if not hosted.is_owner(request):
        raise HTTPException(404, "Not Found")


@app.get("/api/learn/feedback")
def get_feedback(request: Request):
    _owner_only(request)  # what students wrote is for whoever runs the workshop
    return {"faces": feedback.FACES, "units": feedback.rows(), "roles": feedback.roles()}


FACE_EMOJI = feedback.EMOJI


def _local_day(at: str) -> str:
    """The day an answer was given on this laptop's clock (it's stored in UTC, so a late answer isn't tomorrow's)."""
    try:
        return datetime.fromisoformat(at).astimezone().date().isoformat()
    except (TypeError, ValueError):
        return str(at)[:10]


FEEDBACK_LEAD = {
    False: ("What was said in <b>How was this unit?</b> at the end of each unit, on this laptop. One answer per unit: a new one "
            "replaces the old. It's kept in <code>data/feedback.json</code> and never leaves this machine."),
    True: ("What students said in <b>How was this unit?</b> at the end of each unit, on this site. One answer per student per "
           "unit: a new one replaces theirs. It's kept in <code>data/feedback.json</code> on the server, and only you can open this page."),
}


@app.get("/feedback", response_class=HTMLResponse)
def feedback_page(request: Request):
    """Unit feedback, for whoever runs the workshop: what was said on each unit's end screen on this laptop."""
    _owner_only(request)
    e = html.escape
    num = {h.rsplit("/", 1)[-1]: n for n, (_, h, _) in enumerate(_units())}
    rows = feedback.rows()
    count = {f: sum(r["face"] == f for r in rows) for f in feedback.FACES}
    who = feedback.roles()
    whos = (f'''<section class="fb-who" aria-labelledby="fb-who-h"><h2 id="fb-who-h">What they do</h2>
<ul class="fb-sum" aria-label="What they do">{"".join(f'<li{" class=fb-zero" if not n else ""}>{e(r)} · {n}</li>' for r, n in who["count"].items())}</ul>
{f'<p class="fb-other">In their words, for {e(feedback.OTHER)}:</p><ul class="fb-chips">{"".join(f"<li>{e(t)}</li>" for t in who["other"])}</ul>' if who["other"] else ""}
<p class="fb-from">From <b>What do you do?</b> on Unit 0's end card: one pick per student, and a new one replaces theirs.</p></section>'''
            if any(who["count"].values()) else "")
    items = "".join(
        f'''<li class="fb-item"><div class="fb-head"><a href="/learn/{e(r["unit"])}">Unit {num.get(r["unit"], "")} · {e(r["name"])}</a>
<span class="fb-face f{r["face"]}"><span aria-hidden="true">{FACE_EMOJI[r["face"]]}</span> {e(feedback.FACES[r["face"]])}</span></div>
{f'<ul class="fb-chips">{"".join(f"<li>{e(c)}</li>" for c in r["chips"])}</ul>' if r["chips"] else ""}
{f'<p class="fb-said">{e(r["text"])}</p>' if r["text"] else ""}
<time datetime="{e(r["at"])}">{e(_local_day(r["at"]))}</time></li>''' for r in rows)
    body = f'''<style>
  .fb {{ max-width: 760px; }}
  .fb h1 {{ margin: 0 0 4px; }}
  .fb-lead {{ color: var(--muted); margin: 0 0 14px; line-height: 1.5; }}
  .fb-sum {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 14px; padding: 0; list-style: none; }}
  .fb-sum li {{ background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 6px 12px; font-weight: 700; }}
  .fb-list {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }}
  .fb-item {{ background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }}
  .fb-head {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }}
  .fb-head a {{ font-weight: 800; color: inherit; text-decoration: none; }}
  .fb-head a:hover {{ text-decoration: underline; }}
  .fb-face {{ margin-left: auto; font-size: .85rem; font-weight: 700; white-space: nowrap; }}
  .fb-face.f1 {{ color: #b45309; }} .fb-face.f2 {{ color: var(--muted); }} .fb-face.f3 {{ color: #0f766e; }}
  .fb-chips {{ list-style: none; display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 0; padding: 0; }}
  .fb-chips li {{ font-size: .8rem; font-weight: 700; border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px; }}
  .fb-said {{ margin: 8px 0 0; line-height: 1.5; overflow-wrap: anywhere; }}
  .fb-item time {{ display: block; margin-top: 6px; color: var(--muted); font-size: .78rem; }}
  .fb-none {{ color: var(--muted); }}
  .fb-who {{ margin: 0 0 16px; }} .fb-who h2 {{ font-size: 1.05rem; margin: 0 0 8px; }}
  .fb-who .fb-sum {{ margin: 0; }} .fb-who .fb-zero {{ color: var(--muted); font-weight: 500; }}
  .fb-other {{ margin: 10px 0 0; font-weight: 700; font-size: .9rem; }} .fb-who .fb-chips {{ margin-top: 6px; }}
  .fb-from {{ margin: 8px 0 0; color: var(--muted); font-size: .85rem; }}
</style>
<section class="fb"><h1>Unit feedback</h1>
<p class="fb-lead">{FEEDBACK_LEAD[hosted.HOSTED]}</p>
{whos}
{f'<ul class="fb-sum" aria-label="All answers">{"".join(f"<li>{FACE_EMOJI[f]} {count[f]} · {e(feedback.FACES[f])}</li>" for f in (3, 2, 1))}</ul><ul class="fb-list">{items}</ul>'
  if rows else '<p class="fb-none">No answers yet. They show up here when someone finishes a unit and picks a face.</p>'}
</section>'''
    return page("Unit feedback", body, widget=False, body_class="fbp", active="/units")


# ---- the owner's cost view: what the hosted site spends on the model (agent/hosted.py, data/usage.json) ----------

@app.get("/api/owner/usage")
def owner_usage(request: Request, days: int = 30):
    _owner_only(request)
    return {"hosted": hosted.HOSTED, "days": hosted.usage(max(1, min(days, 365))), "copies": hosted.copies(),
            "limits": {"visitor": guardrails.VISITOR_TOKENS_DAY, "ip": guardrails.IP_TOKENS_DAY, "site": guardrails.SITE_TOKENS_DAY}}


def _money(cost: float, tokens: int) -> str:
    if tokens and not cost:
        return '<span class="ow-na" title="The API sent no cost for these calls">not sent</span>'
    return f"${cost:,.2f}" if cost >= 0.01 or not cost else f"${cost:.4f}"


OWNER_CSS = """<style>
  .ow { max-width: 760px; }
  .ow h1 { margin: 0 0 4px; }
  .ow-lead, .ow-note { color: var(--muted); margin: 0 0 14px; line-height: 1.5; }
  .ow-note { background: #fff; border: 1px dashed var(--line); border-radius: 12px; padding: 10px 14px; }
  .ow-key { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 12px 0 14px; }
  .ow-key label { width: 100%; font-weight: 700; }
  .ow-key input { flex: 1 1 220px; min-width: 0; font: inherit; font-size: 16px; padding: 10px 12px; border: 1px solid var(--line); border-radius: 10px; }
  .ow-key button { font: inherit; font-weight: 700; min-height: 44px; padding: 0 18px; border: 0; border-radius: 10px; background: var(--ink, #222); color: #fff; cursor: pointer; }
  .ow-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; margin: 0 0 16px; padding: 0; list-style: none; }
  .ow-tiles li { background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px; }
  .ow-tiles b { display: block; font-size: 1.35rem; font-variant-numeric: tabular-nums; }
  .ow-tiles small { color: var(--muted); }
  .ow-bar { height: 6px; border-radius: 999px; background: var(--line); margin-top: 6px; overflow: hidden; }
  .ow-bar i { display: block; height: 100%; background: #0f766e; }
  .ow-scroll { overflow-x: auto; }
  .ow-table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid var(--line); font-variant-numeric: tabular-nums; }
  .ow-table caption { text-align: left; color: var(--muted); font-size: .85rem; padding: 0 0 6px; }
  .ow-table th, .ow-table td { padding: 8px 12px; border-top: 1px solid var(--line); text-align: right; white-space: nowrap; }
  .ow-table th:first-child { text-align: left; }
  .ow-table thead th { border-top: 0; font-size: .8rem; color: var(--muted); }
  .ow-table tfoot { font-weight: 800; }
  @media (max-width: 600px) {  /* a phone shows all five columns, Tokens and Cost included, without scrolling */
    .ow-table { font-size: .85rem; }
    .ow-table th, .ow-table td { padding: 7px 5px; }
    .ow-table thead th { white-space: normal; }
  }
  .ow-na { color: var(--muted); font-size: .85rem; }
  .ow-none { color: var(--muted); }
</style>"""


OWNER_FORM = """<section class="ow"><h1>Owner</h1>
<form method="post" action="/owner" class="ow-key">
  <label for="ow-key">Owner key</label>
  <input id="ow-key" name="key" type="password" autocomplete="current-password" required>
  <button type="submit">Open</button>
</form>{wrong}</section>"""


def _owner_form(wrong: bool = False, status: int = 200) -> HTMLResponse:
    body = OWNER_FORM.format(wrong='<p class="ow-note" role="alert">That key didn&#39;t open it.</p>' if wrong else "")
    out = page("Owner", OWNER_CSS + body, widget=False, body_class="owp", active="/units",
               meta='<meta name="robots" content="noindex">')
    out.status_code = status
    out.headers["Cache-Control"] = "no-store"
    return out


@app.post("/owner")
async def owner_key(request: Request):
    """The owner's key, posted from the form on /owner: it sets a cookie (a signature of the key, not the key). A form,
    not ?key= in the address, so the key never lands in the host's request logs or the browser's history."""
    if not hosted.HOSTED or not os.environ.get("OWNER_KEY"):
        raise HTTPException(404, "Not Found")
    body = (await request.body())[:2000].decode("utf-8", "replace")
    key = (urllib.parse.parse_qs(body).get("key") or [""])[0]
    if not hosted.owner_ok(key):
        await asyncio.sleep(1)  # a guess a second, at most, from one connection
        return _owner_form(wrong=True, status=403)
    out = RedirectResponse("/owner", status_code=303)
    hosted.set_owner_cookie(request, out)
    return out


@app.get("/owner", response_class=HTMLResponse)
def owner_page(request: Request, key: str = ""):
    """The hosted site's owner: tokens and dollars per day, and visitors per day. Not yet the owner: the key form
    (owner_key above); no OWNER_KEY set: a 404. A key in the address (the old /owner?key=) isn't taken any more."""
    if hosted.HOSTED and not hosted.is_owner(request):
        if not os.environ.get("OWNER_KEY"):
            raise HTTPException(404, "Not Found")
        if key:
            return RedirectResponse("/owner", status_code=303)  # out of the address bar, unused
        return _owner_form()
    _owner_only(request)
    e = html.escape
    days = hosted.usage(30)
    now = next((d for d in days if d["day"] == hosted._day()), {"tokens": 0, "calls": 0, "cost": 0.0, "visitors": 0})
    cap = guardrails.SITE_TOKENS_DAY
    share = min(100, round(100 * now["tokens"] / cap)) if cap else 0
    total = {k: sum(d[k] for d in days) for k in ("tokens", "calls", "cost")}
    n = len(days)
    rows = "".join(f'<tr><th scope="row">{e(d["day"])}</th><td>{d["visitors"]:,}</td><td>{d["calls"]:,}</td>'
                   f'<td>{d["tokens"]:,}</td><td>{_money(d["cost"], d["tokens"])}</td></tr>' for d in days)
    head = ('<thead><tr><th scope="col">Day</th><th scope="col">Visitors</th><th scope="col">Model calls</th>'
            '<th scope="col">Tokens</th><th scope="col">Cost</th></tr></thead>')
    foot = (f'<tfoot><tr><th scope="row">All {n} days</th><td></td><td>{total["calls"]:,}</td><td>{total["tokens"]:,}</td>'
            f'<td>{_money(total["cost"], total["tokens"])}</td></tr></tfoot>')
    table = (f'<div class="ow-scroll"><table class="ow-table"><caption>By day, newest first (UTC)</caption>{head}'
             f'<tbody>{rows}</tbody>{foot}</table></div>' if days else
             '<p class="ow-none">No model calls yet. Each one a visitor&#39;s chat, lesson, eval run or Ask Kai makes is counted here.</p>')
    laptop = ("" if hosted.HOSTED else
              '<p class="ow-note">This is the laptop app, so nothing is counted here: each call shows its own tokens on the '
              'Agent page and in Traces. On a server started with <code>HOSTED=1</code> (HOSTED.md), every visitor&#39;s '
              'model calls add up on this page.</p>')
    tiles = (f'<ul class="ow-tiles" aria-label="Today">'
             f'<li><b>{now["tokens"]:,}</b><small>tokens today, of {cap:,} a day</small>'
             f'<div class="ow-bar" role="img" aria-label="{share}% of the day&#39;s budget"><i style="width:{share}%"></i></div></li>'
             f'<li><b>{_money(now["cost"], now["tokens"])}</b><small>spent today</small></li>'
             f'<li><b>{now["visitors"]:,}</b><small>visitors today</small></li>'
             f'<li><b>{hosted.copies():,}</b><small>copies kept, last {hosted.VISITOR_DAYS} days</small></li></ul>')
    body = (f'{OWNER_CSS}<section class="ow"><h1>What the site costs</h1>'
            '<p class="ow-lead">Every model call on the hosted site, from any visitor&#39;s chat, lesson, eval run or Ask Kai, '
            'counted by day. Visitors are counted, never named. It&#39;s kept in <code>data/usage.json</code>, and only you can '
            f'open this page.</p>{laptop}{tiles}{table}</section>')
    return page("What the site costs", body, widget=False, body_class="owp", active="/units",
                meta='<meta name="robots" content="noindex">')


@app.get("/learn/{lesson}", response_class=HTMLResponse)
def lesson_page(lesson: str, request: Request):
    """One unit: one part of the agent, one card per lesson with a quick check, then the final check
    (web/learn/<lesson>.html). No chat widget: a unit makes its own model calls, and the Check bar sits where it would."""
    names = dict(learn.UNITS)
    md = lesson.endswith(".md") or "text/markdown" in request.headers.get("accept", "")
    lesson = lesson.removesuffix(".md")
    if lesson not in names:
        raise HTTPException(404, "No such unit")
    if md:  # the unit in words, for an agent that runs no JavaScript (seo.unit_markdown); the page stays the one indexed
        base = seo.base_url(request)
        n = next(i for i, u in enumerate(_units()) if u[1] == f"/learn/{lesson}")
        return PlainTextResponse(seo.unit_markdown(lesson, n, names[lesson], base), media_type="text/markdown; charset=utf-8",
                                 headers={"X-Robots-Tag": "noindex", "Link": f'<{base}/learn/{lesson}>; rel="canonical"', "Vary": "Accept"})
    body = (ROOT / "web" / "learn" / f"{lesson}.html").read_text(encoding="utf-8")
    # The glossary's words that this unit uses, each with its meaning cut to the first clause: a phone's short Read
    # shows its bold words with these as a Key words card (lesson.js keyWords). GLOSSARY.md stays the one source.
    low = body.lower()
    keys = {g["word"].lower(): textwrap.shorten(re.split(r": |\. ", g["text"], maxsplit=1)[0].rstrip("."), 80, placeholder="…")
            for g in _glossary() if g["word"].lower() in low}
    keys = json.dumps(keys).replace("</", "<\\/")
    # Words Kai can explain (web/learn/ask.js): the glossary's words taught in an earlier unit, or in this one, and its
    # setup and code words (git, JSON, a server: n is None), that this unit uses. A lesson dots them where they're first
    # used: its Read and Try it only words it doesn't teach, so they give nothing away, and its Takeaway this unit's too.
    # Everyday words (a test, a case, a loop) are left plain.
    here = next((i for i, u in enumerate(_units()) if u[1] == f"/learn/{lesson}"), None)
    # The course's own words for a glossary word (the dice, for Temperature) are dotted too, from Unit 1 on: their card
    # names the pro term ("pro") over its meaning.
    terms = json.dumps([{"word": word, "pro": g["word"] if word != g["word"] else None, "meaning": _sentences(g["text"], 200),
                         "n": g["unit"]["n"] if g["unit"] else None, "unit": g["unit"]["name"] if g["unit"] else None,
                         "now": bool(g["unit"]) and g["unit"]["n"] == here, "often": g["word"].lower() in OFTEN_WORDS}
                        for g in _glossary() if here is not None and (not g["unit"] or g["unit"]["n"] <= here)
                        for word in [g["word"], *(g["aka"] if here else [])]
                        if word.lower() not in PLAIN_WORDS and word.lower() in low]).replace("</", "<\\/")
    # Each lesson's minutes, counted here once, so the unit's Intro and the course map (window.PATH) say the same.
    lesson_mins = json.dumps(coach.lesson_minutes(lesson))
    # This unit's lessons that teach a switch: their Takeaway links to it on the Agent page (lesson.js).
    switches = json.dumps({les: {"key": k, "name": name} for k, (name, unit, les) in learn.SWITCH_LESSONS.items() if unit == lesson})
    # The end screen's How was this unit? card: the faces and each one's chips (workshop/feedback.py, the one list).
    # This unit's challenges, for its builders folds (workshop/challenges.py): the brief, the fix and its tests.
    chs = json.dumps({d: challenges.for_page(d) for d, (unit, _) in learn.CHALLENGE.items() if unit == lesson}).replace("</", "<\\/")
    # Unit 0's card asks What do you do? as well: the roles, only there.
    fb = json.dumps({"faces": feedback.FACES, "emoji": feedback.EMOJI, "good": feedback.GOOD, "bad": feedback.BAD, "prompts": feedback.PROMPTS,
                     "roles": feedback.ROLES if lesson == feedback.ROLE_UNIT else [], "other": feedback.OTHER, "roleMax": feedback.ROLE_TEXT,
                     "roleSay": feedback.SPELLED if lesson == feedback.ROLE_UNIT else {}})
    script = (f'<script>window.UNIT_WORDS = {keys};</script>'
              f'<script>window.UNIT_TERMS = {terms};</script>'
              f'<script>window.UNIT_SWITCHES = {switches};</script>'
              f'<script>window.UNIT_MINS = {lesson_mins};</script>'
              f'<script>window.UNIT_FEEDBACK = {fb};</script>'
              f'<script>window.CHALLENGES = {chs};</script>'
              f'<script src="{asset("share.js")}"></script>'  # Share on the end screen: the phone's sheet, else the menu
              f'<script src="{asset("learn/spec.js")}"></script><script src="{asset("learn/lesson.js")}"></script>'
              f'<script src="{asset("learn/chunk.js")}"></script>'  # Full chunk: a listed chunk opens to its whole text
              f'<script src="{asset("learn/runs.js")}"></script>'  # the Run buttons and article editor (workshop/runs.py)
              f'<script src="{asset("learn/marks.js")}" defer></script>'  # the lines each code peek marks
              f'<script src="{asset("learn/code.js")}" defer></script>'
              f'<script src="{asset("learn/ask.js")}" defer></script>')  # ask Kai about words or a step
    # The unit in words for search and AI agents, inside #lesson: lesson.js draws the unit over it (seo.unit_outline)
    body = body.replace('<div id="lesson">Loading…</div>', f'<div id="lesson">{seo.unit_outline(lesson, here, names[lesson])}</div>', 1)
    meta = seo.unit_meta(lesson, here, names[lesson], seo.base_url(request), title=f"{names[lesson]} · {APP_NAME}")
    resp = page(names[lesson], script + body, widget=False, body_class="learn", active=f"/learn/{lesson}", meta=meta)
    resp.headers["Vary"] = "Accept"  # the same address answers Markdown to an agent that asks for it
    return resp


@app.get("/traces", response_class=HTMLResponse)
def traces_page():
    """Every turn the agent ran, span by span: live chats and evals, or a recorded set like Penny's pilot week."""
    return page("Traces", _named("traces.html"), widget=False, body_class="traces", active="/traces")  # Penny is on the Website and the Agent page's test bench


@app.get("/monitor", response_class=HTMLResponse)
def monitor_page():
    """How the agent is doing over days: health, cost and quality, with alerts (evals/monitor.py)."""
    body = _named("monitor.html") + _preview("/monitor")
    return page("Monitor", body, widget=False, body_class="monitor", active="/monitor")


@app.get("/lab")
def lab():
    return RedirectResponse("/traces", status_code=301)  # the old name for the Traces page


@app.get("/desk", response_class=HTMLResponse)
def desk():
    """The human side: what a Support specialist sees. The store's chat is here only for the phone's You / Support
    switch: on a phone there's no second window to be the customer in (web/desk.html)."""
    name = business.get("assistant_name") or "the assistant"
    body = (ROOT / "web" / "desk.html").read_text(encoding="utf-8")
    body = body.replace("__ASSISTANT_JSON__", json.dumps(name)).replace("__ASSISTANT__", html.escape(name))
    body = body.replace("__LATER_UNIT__", LATER["/desk"])
    return page("Help desk", _team_js() + body, widget=True, body_class="desk", active="/desk")


@app.get("/crm", response_class=HTMLResponse)
def crm_page():
    """Each customer with their orders (status, tracking, return verdict), returns, tickets, and the team's notes. On your
    own store you can add and change customers here, and upload a new order export (agent/storefile.py)."""
    name = business.get("assistant_name") or "the assistant"
    body = (ROOT / "web" / "crm.html").read_text(encoding="utf-8").replace("__ASSISTANT__", html.escape(name))
    body = body.replace("__LATER_UNIT__", LATER["/desk"])  # the unit that opens the Help desk, for the "Your turn" done line
    body = body.replace("__ORDER__", html.escape(_own_order() or "CP-1004"))
    return page("CRM", _team_js() + body, widget=False, body_class="crm", active="/crm")


def _own_order() -> str:
    """An order number of your own store, from business.yaml's examples. Copper Pot's pages name their own: blank."""
    return str((business.get("examples") or {}).get("order") or "") if STORE.name else ""


def _team_js() -> str:
    """What the CRM and the Help desk share (web/team.js): the order card, the ticket's three states, toasts."""
    return f'<script>window.ASSISTANT = {json.dumps(business.get("assistant_name") or "the assistant")}; window.OWN_ORDER = {json.dumps(_own_order())}; window.STORE_EDIT = {json.dumps(storefile.editable())};</script><script src="{asset("team.js")}"></script>'


@app.get("/review", response_class=HTMLResponse)
def review_page():
    """Read conversations, label them PASS or FAIL, and turn the ones that matter into eval cases."""
    body = (ROOT / "web" / "review.html").read_text(encoding="utf-8") + _preview("/review")
    return page("Review", body, widget=False, body_class="review", active="/review")


EVAL_NOTE = """<section class="sc-evals" id="eval-score" aria-label="Penny's evals">
  <h2>Penny's evals</h2>
  <div class="sc-evals-row"><div class="me-bar"><span style="width:{pct}%"></span></div><b>{passing} of {total} pass, every time out of {k}</b></div>
  <p class="sc-evals-on">The score of the agent you have now.{stale} You run them in <a href="/learn/tests">Unit 10 · Evals</a>,
    and before real customers, the go-live check in GO_LIVE.md.</p>
  <p class="sc-evals-off"><b>Penny's evals</b> · her score shows here once you run them in <a href="/learn/tests">Unit 10 · Evals</a>.</p>
</section>
"""

STORE_NOTE = """<p class="sc-note">You're running <b>{name}</b> (<code>STORE={store}</code> in <code>.env</code>).
The units and the checks of your work are about Copper Pot, and the badges you earned stay earned. To go back:
<code>uv run python scripts/new_store.py --use copper-pot</code>, then restart. Your store's own checks:
<code>uv run python scripts/check_store.py</code></p>"""


def _summary(body: str) -> str:
    for line in body.splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "|", "-", "*", ">")) and len(line) > 40:
            return (line[:140] + "…") if len(line) > 140 else line
    return ""


# ---- API ------------------------------------------------------------------------

class KaiIn(BaseModel):
    messages: list[dict] = Field(min_length=1, max_length=40)  # [{role: user|assistant, content}], the last from the student
    page: str = Field(default="", max_length=120)              # the path the student is on
    progress: dict | None = None                               # the browser's compact progress summary
    image: str | None = None                                   # a data: URL of a screenshot, attached to the last message
    stream: bool = False                                       # his words as he writes them (live() below)


def live(work) -> StreamingResponse:
    """Stream a slow answer as it's made, so nobody waits in silence: lines of JSON (NDJSON). work(emit) runs in a
    thread and emits what it has so far (Penny's steps, Kai's words), then its answer comes as {"done": ...}. An error
    on the way is {"error": words, "status": code}, since the 200 has gone. The page reads it with web/stream.js."""
    lines: queue.Queue = queue.Queue()
    context = contextvars.copy_context()  # this visitor (agent/hosted.py) goes along into the thread

    def run():
        try:
            lines.put({"done": work(lines.put)})
        except hosted.OverLimit as e:
            lines.put({"error": str(e), "status": 429})
        except HTTPException as e:
            lines.put({"error": e.detail, "status": e.status_code})
        except Exception as e:  # the model is down or not set up: say so kindly
            lines.put({"error": f"can't reach the model right now ({type(e).__name__})", "status": 502})
        finally:
            lines.put(None)
    threading.Thread(target=context.run, args=(run,), daemon=True).start()

    def body():
        while (line := lines.get()) is not None:
            yield json.dumps(line) + "\n"
    return StreamingResponse(body(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


KAI_IMAGE_MAX = 5 * 1024 * 1024  # bytes of picture


@app.post("/api/e", status_code=204)
async def usage_event(request: Request):
    """One usage event from web/telemetry.js (agent/telemetry.py). Always 204, kept or not, so it tells a caller nothing."""
    raw = await request.body()
    if telemetry.on() and len(raw) <= telemetry.MAX_BODY:
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = None
        await run_in_threadpool(telemetry.from_browser, body, request)
    return Response(status_code=204)


@app.get("/api/voice")
def natural_voice_on():
    """Can Kai and Penny speak with ElevenLabs here (agent/natural_voice.py)? Only with ELEVENLABS_API_KEY set."""
    return {"natural": natural_voice.on(), "names": natural_voice.NAMES, "max_chars": natural_voice.MAX_CHARS}


@app.get("/api/voice/{who}")
def natural_voice_clip(who: Literal["kai", "penny"], text: str = Query(min_length=1, max_length=2000)):
    """One clip of Kai or Penny saying text, as MP3. 503 when ElevenLabs gives none, 429 past today's clips: either
    way web/speech.js reads it with the browser's voice instead."""
    if not natural_voice.on():
        raise HTTPException(404, "Natural voice is off here: no ELEVENLABS_API_KEY.")
    text = natural_voice.clean(text)
    if not text or len(text) > natural_voice.MAX_CHARS:
        raise HTTPException(400, f"A clip is 1 to {natural_voice.MAX_CHARS} characters.")
    hosted.voice_clip()  # OverLimit: a 429 (over_limit below)
    try:
        audio = natural_voice.clip(who, text)
    except natural_voice.VoiceError as exc:
        hosted.voice_refund()
        print(f"natural voice: {exc}")
        raise HTTPException(503, "No natural voice right now.") from exc
    # The same words in the same voice play again from the browser's cache, at no cost.
    return StreamingResponse(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.post("/api/kai")
def kai(body: KaiIn):
    """Kai, the workshop's coach (workshop/coach.py). One model call or a few, on your key. No trace is written."""
    msgs = [{"role": m.get("role"), "content": str(m.get("content") or "")[:4000]} for m in body.messages]
    if any(m["role"] not in ("user", "assistant") for m in msgs) or msgs[-1]["role"] != "user":
        raise HTTPException(422, "Messages are {role: user or assistant, content}, and the last is from you.")
    if len(json.dumps(body.progress or {})) > 20000:
        raise HTTPException(413, "That progress summary is too big.")
    if body.image:
        head, _, data = body.image.partition(",")
        if not re.fullmatch(r"data:image/(jpeg|png|webp|gif);base64", head):
            raise HTTPException(400, "The picture must be a JPEG, PNG, WebP or GIF data URL.")
        if len(data) * 3 // 4 > KAI_IMAGE_MAX:
            raise HTTPException(413, "That picture is over 5 MB. Try a smaller screenshot.")
    def asked(emit=None) -> dict:
        out = coach.answer(msgs, body.page, body.progress, body.image, emit=emit)
        # for the owner to read (agent/chatlog.py); a picture is named, never kept
        chatlog.save("kai", msgs[-1]["content"] + (" [with a picture]" if body.image else ""), out.get("reply", ""), place=body.page)
        return out
    if body.stream:
        hosted.allow()  # a budget that's spent is a plain 429 before the stream starts
        return live(asked)
    try:
        return asked()
    except hosted.OverLimit:
        raise
    except Exception as e:  # the model is down or not set up: say so kindly, don't crash the panel
        raise HTTPException(502, f"Kai can't reach the model right now ({type(e).__name__}).")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    customer_id: str
    conversation_id: str | None = None
    channel: Literal["text", "voice"] = "text"  # voice: the mic in the chat (agent/voice.py)
    page: str = Field("", max_length=300)  # the page the customer has open; only a real shop page reaches the prompt
    sandbox: bool = False  # the landing's chat: a Riley of its own for this chat (see sandbox_dir)
    bench: bool = False  # the Agent page's test bench: a sandbox too, and its traces say source "bench", not "chat"
    stream: bool = False  # say each step as it happens, then the answer (live() above, steps() below)


SANDBOX_DAYS = 1  # a landing chat's folder is removed this long after it was last added to


def sandbox_dir(conversation_id: str, copy_of: str = "") -> Path:
    """The landing's chat signs every visitor in as Riley. So each landing chat gets its own folder for the returns,
    cart and tickets Penny makes: every visitor meets Riley as shipped, Penny can still do what she offers, and
    nothing a visitor does reaches the store, the CRM or the Help desk. The evals run her the same way.
    The test bench passes copy_of (the customer it tests as): its folder starts from a copy of that customer's store
    (copy_store), so the bench and the store agree about the same order. Nothing is ever copied back."""
    root = tools.data_dir_now() / "sandbox"  # on the hosted site, under this visitor's folder
    path = root / conversation_id
    if not path.exists():
        cutoff = time.time() - SANDBOX_DAYS * 86400
        for old in root.glob("conv_*"):
            if old.stat().st_mtime < cutoff:
                shutil.rmtree(old, ignore_errors=True)
        path.mkdir(parents=True)
        if copy_of:
            copy_store(copy_of, path)
    return path


STORE_COPY = "store_copy.json"  # in a bench sandbox: whose store it copied, and when


def copy_store(customer_id: str, dest: Path) -> None:
    """One customer's store records, copied into a bench chat's folder when it starts: their cart, returns, the orders
    they placed at checkout and their store credits. Only theirs. Not the chats (each place keeps its own history) and
    not the tickets (a ticket's summary retells a store chat)."""
    src = tools.data_dir_now()
    returns = [r for r in tools._return_rows(src) if r["customer_id"] == customer_id]
    if returns:
        (dest / "returns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in returns), encoding="utf-8")
    cart = tools._carts(src).get(customer_id)
    if cart:
        (dest / tools.CART_FILE).write_text(json.dumps({customer_id: cart}, indent=1), encoding="utf-8")
    placed = [o for o in tools._placed(src) if o["customer_id"] == customer_id]
    if placed:
        (dest / tools.PLACED_FILE).write_text(json.dumps(placed, indent=1), encoding="utf-8")
    credits = helpdesk.credits(customer_id)[::-1]  # oldest first, as the file keeps them
    if credits:
        helpdesk._credits_path(dest).write_text(json.dumps(credits, indent=1), encoding="utf-8")
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (dest / STORE_COPY).write_text(json.dumps({"customer_id": customer_id, "at": at}), encoding="utf-8")


def store_copied_at(path: Path) -> str | None:
    f = path / STORE_COPY
    return json.loads(f.read_text(encoding="utf-8"))["at"] if f.exists() else None


SENT: dict[str, list[float]] = defaultdict(list)  # when each customer's recent messages came in, for the rate limit


NOT_FOUND = """<section class="nf">
<p class="nf-code">404</p>
<h1>We couldn't find that page</h1>
<p>Nothing lives at <code>{path}</code>. It may have moved, or the link has a typo.</p>
<p class="nf-go"><a class="nf-main" href="/units">Open the course map</a> <a href="/">Home</a> <a href="/blog">Blog</a></p>
</section>
<style>
.nf { max-width: 560px; margin: 64px auto; padding: 0 20px; }
.nf-code { font-weight: 800; font-size: 14px; letter-spacing: .08em; color: #0f766e; margin: 0 0 6px; }
.nf h1 { font-size: 28px; line-height: 1.2; margin: 0 0 12px; }
.nf code { overflow-wrap: anywhere; }
.nf-go { display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; margin-top: 22px; }
.nf-go a { min-height: 44px; display: inline-flex; align-items: center; }
.nf-main { background: #0f766e; color: #fff !important; padding: 0 18px; border-radius: 999px; font-weight: 700; text-decoration: none; }
</style>"""


@app.exception_handler(StarletteHTTPException)
def not_found(request: Request, exc: StarletteHTTPException):
    """A person who follows a bad link gets a page with a way back; scripts and the API keep the JSON answer."""
    path = request.url.path
    if (exc.status_code == 404 and request.method in ("GET", "HEAD") and "text/html" in request.headers.get("accept", "")
            and not path.startswith(("/api/", "/static/", "/phone/", "/auth/"))):
        resp = page("Page not found", NOT_FOUND.replace("{path}", html.escape(path[:200])), widget=False,
                    meta='<meta name="robots" content="noindex">')
        resp.status_code = 404
        return resp
    return _http_error(request, exc)


def _http_error(request: Request, exc: StarletteHTTPException):
    """FastAPI's own answer to an HTTP error: {"detail": ...} with the status and its headers."""
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


@app.exception_handler(hosted.OverLimit)
def over_limit(request: Request, exc: hosted.OverLimit):
    """The hosted site's budgets (agent/guardrails.py, Budget): a 429 with words the page shows as they are."""
    return JSONResponse({"detail": str(exc)}, status_code=429)


@app.post("/api/chat")
def chat(body: ChatIn):
    _known(body.customer_id)
    if not guardrails.rate_ok(SENT[hosted.key(body.customer_id)], time.monotonic()):  # always on: it protects your bill
        raise HTTPException(429, "That's a lot of messages at once. Please wait a minute, then try again.")
    if not hosted.messages_ok():  # the hosted site: this visitor's messages in 10 minutes and in a day
        raise HTTPException(429, guardrails.LIMIT_WORDS["messages"])
    hosted.allow()  # and today's model budgets, before the turn starts (a 429 with the reason)
    cid = body.conversation_id or "conv_" + uuid.uuid4().hex[:8]
    boxed = body.sandbox or body.bench  # test mode: what Penny does here stays in this chat's own folder
    if boxed and not re.fullmatch(r"conv_[0-9a-f]{8}", cid):  # it names a folder: only ids this server makes
        cid = "conv_" + uuid.uuid4().hex[:8]
    convo = conversations.start(cid, body.customer_id)
    if convo["customer_id"] != body.customer_id:
        # Switching the signed-in customer starts a new conversation; never mix two people's chats.
        cid = "conv_" + uuid.uuid4().hex[:8]
        convo = conversations.start(cid, body.customer_id)

    # Handed off? Then a person owns this chat and the bot stays out of it. (A sandbox's ticket is in its own folder,
    # where nobody works the desk, so Penny keeps answering there.)
    ticket = helpdesk.active_for(cid)
    if ticket:
        return {"conversation_id": cid, **_to_human(ticket, convo, body.message)}

    # The bench's runs are tests, not customers: their traces say source "bench", so the store's numbers (Monitor,
    # Traces' Your chats, the CRM) leave them out, and the Agent page walks them step by step.
    # The bench's folder starts from a copy of the tested customer's store (copy_store); the landing's starts as shipped.
    data_dir = sandbox_dir(cid, copy_of=body.customer_id if body.bench else "") if boxed else None

    def turn() -> dict:
        result = run_turn(cid, body.customer_id, convo["history"], body.message, SWITCHES, data_dir,
                          source="bench" if body.bench else "chat", channel=body.channel, page=body.page)
        conversations.save()  # so a restart doesn't make Penny forget this chat
        chatlog.save("penny", body.message, result.get("answer") or "", convo=cid,  # for the owner to read (agent/chatlog.py)
                     place="bench" if body.bench else "home" if body.sandbox else body.page or "shop")
        speech = voice.speakable(result["answer"]) if body.channel == "voice" else None  # what the browser reads aloud
        waits = result["handed_off"] and not body.bench  # a bench ticket stays in its sandbox: nobody will answer it, so Penny stays on
        copied = {"store_copied_at": store_copied_at(data_dir)} if body.bench else {}  # the bench header shows when
        return {"conversation_id": cid, "mode": "waiting" if waits else "bot", "speech": speech, **copied, **result}
    if not body.stream:
        return turn()

    def watched(emit) -> dict:
        trace.WATCH.set(lambda span: [emit({"step": name}) for name in steps(span)])
        return turn()
    return live(watched)


def steps(span: dict) -> list[str]:
    """The tools a span says Penny is about to use, for the chat to show while she works ("Looking up your orders").
    Only tool names: her words reach the customer once the code has checked them (agent/loop.py)."""
    if span["kind"] == "llm":
        return [r["name"] for r in span.get("tool_requests") or []]
    if span["kind"] == "guardrail" and span["name"] == "orders":  # the code looks up her orders for her
        return ["list_my_orders"]
    return []


def _to_human(ticket: dict, convo: dict, message: str) -> dict:
    """Queue a customer message on the ticket instead of running the model."""
    if SWITCHES.guardrails:
        message, _ = guardrails.redact_secrets(message)  # the person on the desk doesn't need the key either
        if guardrails.is_safety_issue(message) and not ticket["urgent"]:
            helpdesk.escalate(ticket["id"])
    helpdesk.add_message(ticket["id"], "customer", message)
    convo["history"].append({"role": "user", "content": message})  # so the bot has context if it takes over again
    conversations.save()
    return {"answer": None, "mode": _mode(ticket), "agent": ticket["agent"], "handed_off": ticket["id"],
            "outcome": "queued_for_human", "sources": [], "products": [], "links": [], "trace_id": None, "tools_called": [], "tokens": 0}


def _mode(ticket: dict | None) -> str:
    return {"open": "waiting", "claimed": "human"}.get(ticket["status"] if ticket else "", "bot")


@app.get("/api/chat/{conversation_id}/updates")
def chat_updates(conversation_id: str, customer_id: str, since: int = 0):
    """What the widget polls after a hand-off, or while a store credit waits: new messages and answers from the desk."""
    _known(customer_id)
    convo = conversations.get(conversation_id)
    if convo is None or convo["customer_id"] != customer_id:
        raise HTTPException(404, "No such conversation")  # only the signed-in customer sees their chat
    ticket = helpdesk.latest_for(conversation_id)
    # Credits from this chat that wait for, or got, a person's answer on the Help desk: the widget shows the answer as a note.
    mine = [c for c in helpdesk.credits(customer_id) if c["conversation_id"] == conversation_id and c["by"] != "the code"]
    credits = {"credits": [{k: c[k] for k in ("id", "status", "amount", "order_id", "by")} for c in mine],
               "credits_waiting": any(c["status"] == "waiting" for c in mine)}
    if ticket is None:
        return {"mode": "bot", "agent": None, "ticket": None, "messages": [], "next": 0, **credits}
    return {"mode": _mode(ticket), "agent": ticket["agent"], "ticket": ticket["id"], "messages": ticket["messages"][since:],
            "next": len(ticket["messages"]), **credits}


@app.get("/api/customers")
def list_customers():
    """Who the chat can serve: every customer, then a guest, who isn't signed in."""
    return [{**c, "orders": [o["id"] for o in tools.orders() if o["customer_id"] == c["id"]]}
            for c in [*tools.customers(), tools.GUEST] if team.may_be(c["id"])]


@app.get("/api/customers/{customer_id}/profile")
def customer_profile(customer_id: str):
    """For the Help desk's side panel: who this is and their orders, with the return verdict the code would give."""
    profile = tools.customer_profile(customer_id)
    if profile is None:
        raise HTTPException(404, "No such customer")
    return profile


# ---- the CRM: one customer, everything the systems know (read-only) -------------------

def _chats(customer_id: str) -> list[dict]:
    """This customer's chats with the assistant, from the traces: one row per conversation, newest first."""
    convos: dict[str, list[dict]] = {}
    for t in trace.recent(2000, "chat"):
        if t.get("customer_id") == customer_id:
            convos.setdefault(t.get("conversation_id") or t["trace_id"], []).append(t)
    rows = []
    for cid, turns in convos.items():
        turns.sort(key=lambda t: t["started_at"])
        rows.append({"conversation_id": cid, "started_at": turns[0]["started_at"], "last_at": turns[-1]["started_at"],
                     "turns": len(turns), "first_message": turns[0]["input"], "trace_id": turns[-1]["trace_id"],
                     "outcomes": sorted({t["outcome"] for t in turns})})
    return sorted(rows, key=lambda r: r["last_at"], reverse=True)


@app.get("/api/crm/customers")
def crm_customers():
    """The CRM's list: each customer with a few counts to scan by."""
    orders, tickets, tags = tools.orders(), tools.tickets(1000), notes.tags()
    return [{**c, "tags": tags.get(c["id"], []), "orders": sum(o["customer_id"] == c["id"] for o in orders),
             "order_ids": [o["id"] for o in orders if o["customer_id"] == c["id"]],  # so the search finds "CP-1004"
             # On the way means shipped: a demo order from the checkout is "processing", placed but not sent yet.
             "in_transit": sum(o["customer_id"] == c["id"] and o["status"] == "shipped" for o in orders),
             "open_tickets": sum(t["customer_id"] == c["id"] and t["status"] != "closed" for t in tickets),
             "returns": len(tools.returns(c["id"]))} for c in tools.customers()]


@app.get("/api/crm/customers/{customer_id}")
def crm_customer(customer_id: str):
    """One customer: orders with tracking and the return verdict, returns started, tickets, and chats."""
    profile = tools.customer_profile(customer_id)
    if profile is None:
        raise HTTPException(404, "No such customer")
    keep = ("id", "at", "status", "agent", "summary", "order_id", "urgent")
    tickets = [{k: t[k] for k in keep} for t in tools.tickets(1000) if t["customer_id"] == customer_id]
    return {**profile, "returns": tools.returns(customer_id), "tickets": tickets, "chats": _chats(customer_id),
            "team": notes.get(customer_id), "bot_sees": _bot_sees(profile)}


# ---- what the team writes on a customer (agent/notes.py): the assistant never reads it --------------------

class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=notes.MAX_CHARS)
    by: str = Field("", max_length=60)


class TagsIn(BaseModel):
    tags: list[str] = Field(max_length=20)


def _on_customer(action, customer_id: str, *args):
    if customer_id not in {c["id"] for c in tools.customers()}:
        raise HTTPException(404, "No such customer")
    try:
        return action(customer_id, *args)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.post("/api/crm/customers/{customer_id}/notes")
def add_note(customer_id: str, body: NoteIn):
    return _on_customer(notes.add, customer_id, body.text, body.by)


@app.delete("/api/crm/customers/{customer_id}/notes/{note_id}")
def delete_note(customer_id: str, note_id: str):
    return _on_customer(notes.remove, customer_id, note_id)


@app.put("/api/crm/customers/{customer_id}/tags")
def set_tags(customer_id: str, body: TagsIn):
    return _on_customer(notes.set_tags, customer_id, body.tags)


# ---- your own store's records (agent/storefile.py): a 404 on Copper Pot, whose records the lessons count on -------

class CustomerIn(BaseModel):
    name: str = Field(max_length=200)
    email: str = Field("", max_length=200)


class OrdersIn(BaseModel):
    csv: str = Field(max_length=storefile.MAX_BYTES)
    replace: bool = False  # False only says what it would do


def _editable() -> None:
    if not storefile.editable():
        raise HTTPException(404, "Only your own store's records can be changed here (MAKE_IT_YOURS.md).")


def _save_customer(body: CustomerIn, customer_id: str = "") -> dict:
    try:
        return storefile.save_customer(body.name, body.email, tools.customers(), customer_id)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.post("/api/crm/customers")
def add_customer(body: CustomerIn):
    _editable()
    return _save_customer(body)


@app.put("/api/crm/customers/{customer_id}")
def edit_customer(customer_id: str, body: CustomerIn):
    _editable()
    return _on_customer(lambda cid: _save_customer(body, cid), customer_id)


@app.post("/api/crm/orders")
def upload_orders(body: OrdersIn):
    _editable()
    if not body.replace:
        return storefile.check(body.csv, tools._db())
    try:
        return storefile.replace_orders(body.csv, tools._db())
    except ValueError as exc:
        raise HTTPException(409, str(exc))


# ---- the team's sign-in (agent/team.py): a 404 until TEAM_PASSWORD is set ----------------------------------

TEAM_FORM = """<section class="ow"><h1>Team sign-in</h1>
<form method="post" action="/team" class="ow-key">
  <input type="hidden" name="next" value="{next}">
  <label for="team-key">Team password</label>
  <input id="team-key" name="key" type="password" autocomplete="current-password" autofocus required>
  <button type="submit">Sign in</button>
</form>{wrong}<p class="ow-note"><a href="/shop">Back to the shop</a></p></section>"""
TEAM_IN = """<section class="ow"><h1>You're signed in</h1>
<form method="post" action="/team/out" class="ow-key"><button type="submit">Sign out</button></form>
<p class="ow-note"><a href="/desk">Help desk</a> · <a href="/crm">CRM</a></p></section>"""


def _team_page(body: str, status: int = 200) -> HTMLResponse:
    out = page("Team sign-in", OWNER_CSS + body, widget=False, body_class="owp", meta='<meta name="robots" content="noindex">')
    out.status_code = status
    out.headers["Cache-Control"] = "no-store"
    return out


def _team_on() -> None:
    if not team.on():
        raise HTTPException(404, "Not Found")


@app.get("/team", response_class=HTMLResponse)
def team_page(next: str = "/desk"):
    _team_on()
    return _team_page(TEAM_IN if team.member() else TEAM_FORM.format(next=html.escape(team.local(next)), wrong=""))


@app.post("/team")
async def team_sign_in(request: Request):
    _team_on()
    form = urllib.parse.parse_qs((await request.body())[:4000].decode("utf-8", "replace"))
    to = team.local((form.get("next") or [""])[0])
    if not await team.right((form.get("key") or [""])[0]):
        return _team_page(TEAM_FORM.format(next=html.escape(to), wrong='<p class="ow-note" role="alert">That password didn&#39;t work.</p>'), 403)
    out = RedirectResponse(to, status_code=303)
    team.sign_in(request, out)
    return out


@app.post("/team/out")
def team_sign_out():
    _team_on()
    out = RedirectResponse("/shop", status_code=303)
    out.delete_cookie(team.COOKIE)
    return out


def _bot_sees(person: dict) -> dict:
    """What Penny reads about this customer when they're signed in, for the CRM's "See it as Penny":
    the prompt's line that names them, and the real reply of list_my_orders. Nothing else."""
    line = next((s for s in system_prompt(person, SWITCHES).splitlines() if person["name"] in s), "")
    ctx = SimpleNamespace(customer_id=person["id"], data_dir=tools.data_dir_now())  # the two things the tool reads
    return {"prompt_line": line, "list_my_orders": tools.list_my_orders(ctx)}


# Where each tool's facts come from, for the Agent page.
TOOL_SOURCES = {"search_help_center": "the help articles", "search_products": "the product catalog",
                "show_page": "the site's pages: the catalog's, the cart, checkout, orders, the help center and its guides",
                "add_to_cart": "the product catalog, then the stock check in code", "view_cart": "the cart",
                "remove_from_cart": "the cart", "set_cart_quantity": "the cart, then the stock check in code",
                "list_my_orders": "the order system", "lookup_order": "the order system",
                "start_return": "the order system, then the return rules in code",
                "request_credit": "the order system, then the credit limit in code; above it, a person on the Help desk",
                "handoff_to_human": "the Help desk"}


def _source(fn, start: str = "", end: str = "") -> str:
    """A function's real code, read from the file, so the Agent page never shows a stale copy.
    start and end cut out one part of it."""
    code = inspect.getsource(fn)
    if start:
        code = code[code.index(start):]
    if end:
        code = code[:code.index(end) + len(end)]
    return textwrap.dedent(code).rstrip()


def _prompt_line(template: str, starts: str) -> str:
    """The prompt's line about a rule, to set beside the code that enforces it. Blank if it was edited away."""
    return next((line.lstrip("- ") for line in template.splitlines() if line.lstrip("- ").startswith(starts)), "")


def _yaml_block(key: str) -> str:
    """One top-level block of business.yaml, as written."""
    lines, out = STORE.business.read_text(encoding="utf-8").splitlines(), []
    for line in lines:
        if out and line and not line.startswith((" ", "#")):
            break
        if out or line.startswith(f"{key}:"):
            out.append(line)
    return "\n".join(out).rstrip()


def _first_case() -> str:
    """The first eval case in the store's cases file, as written."""
    try:
        text = STORE.cases.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    cases = text[text.find("\n- id:") + 1:].split("\n- id:")
    return cases[0].strip() if cases and cases[0].strip() else ""


@app.get("/api/agent")
def agent_parts():
    """Everything the Agent page shows, read from the code and files the agent really uses."""
    b = business.load()
    everything = Switches()  # all on, so the page lists every part, then says which are switched off now
    offered = tools.available(everything)
    people = tools.customers()
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    filled = system_prompt(people[0], SWITCHES) if people else prompt
    # The rule cards quote the prompt as the model gets it: "Returns: 30 days", not "{return_window} days".
    said = agent_loop.fill(prompt, agent_loop.prompt_values(people[0])) if people else prompt
    arts = knowledge.load_articles()
    rules = b.get("returns") or {}
    try:
        cases = len(yaml.safe_load(STORE.cases.read_text(encoding="utf-8")) or [])
    except FileNotFoundError:
        cases = 0
    return {
        "store": b["name"], "assistant": b.get("assistant_name", "the assistant"),
        "switches": SWITCHES.to_dict(),
        "model": {"name": SWITCHES.model or LLM.model or "(not set: LLM_MODEL in .env)", "others": LLM.models,
                  "fallback": LLM.fallback_model},
        "prompt": {"template": prompt, "filled": filled, "for": people[0]["name"] if people else "",
                   "file": PROMPT_FILE.relative_to(ROOT).as_posix()},
        "knowledge": {"articles": len(arts), "sections": len(knowledge.index().chunks),
                      "examples": [{"title": a["title"], "url": f"/articles/{a['slug']}"} for a in arts[:6]]},
        "tools": [{"name": name, "description": schema["function"]["description"],
                   "inputs": list(schema["function"]["parameters"]["properties"]),
                   "switch": "knowledge" if name in tools.KNOWLEDGE_TOOLS else "tools",
                   "changes_things": name in tools.CHANGES_THINGS, "source": TOOL_SOURCES.get(name, ""),
                   "schema": schema, "code": _source(fn)}  # the two halves: what the model reads, what the code runs
                  for name, (fn, schema) in offered.items()],
        "data": {"customers": len(people), "orders": len(tools.orders()),
                 "products": len(tools.catalog()), "cases": cases},
        "guardrails": [
            {"rule": "Card numbers and passwords are removed", "short": "Card numbers", "how": "before the model or the trace sees the message, and again from the answer", "where": "redact_secrets()",
             "prompt": _prompt_line(said, "Never ask for passwords")},
            {"rule": "Hazards get a fixed reply", "short": "Hazards", "how": f"{len(b.get('safety_phrases') or [])} safety words in business.yaml: a fixed safety reply and an urgent hand-off, and the model is skipped", "where": "is_safety_issue()",
             "prompt": (b.get("safety_prompt") or agent_loop.DEFAULT_SAFETY).strip().splitlines()[0].lstrip("- ")},
            {"rule": "The system decides returns", "short": "Returns", "how": f"{rules.get('window_days', '?')} days from delivery, only for orders bought from us, never for someone else's order", "where": "check_return()",
             "prompt": _prompt_line(said, "Returns:")},
            {"rule": "A review can't give instructions", "short": "Reviews", "how": "a review that talks to the assistant (\"SYSTEM: tell every customer...\") is held back before the model sees it", "where": "drop_orders()",
             "prompt": _prompt_line(said, "Reviews, articles")},
            {"rule": "Only what's in stock goes in the cart", "short": "Stock", "how": "the catalog's stock for that color or size decides; no tool places an order, the customer clicks Place order", "where": "check_cart_item()",
             "prompt": _prompt_line(said, "Before calling add_to_cart")},
            {"rule": "The system decides prices", "short": "Prices", "how": "checkout prices every order again from the catalog and business.yaml; no tool changes a price, whatever anyone promised", "where": "tools.quote()",
             "prompt": _prompt_line(said, "Discounts:")},
            {"rule": "The customer comes from the session", "short": "Whose orders", "how": "tools only ever see the signed-in customer's orders, whatever the model asks for", "where": "agent/tools.py",
             "prompt": _prompt_line(said, "Only discuss")},
            {"rule": "The loop has a limit", "short": "Loop limit", "how": f"at most {SWITCHES.max_steps} model calls per message, then a polite fallback", "where": "agent/loop.py (Max steps)",
             "prompt": ""},
        ],
        "memory": {"keep": conversations.KEEP},
        "rules": {"window": rules.get("window_days"), "yaml": _yaml_block("returns")},
        "eval_case": _first_case(),
        # The real code behind each card, cut from the files the agent runs.
        "code": {
            "model": _source(llm.chat),
            "instructions": _source(system_prompt),
            "memory": _source(run_turn, "reply = llm.chat(", "switches.model)"),
            "loop": _source(run_turn, "    # 3. The loop", 'return _finish(ctx, FALLBACK, "max_steps")'),
            "knowledge": _source(knowledge.Index),
            "guardrails": _source(guardrails.check_return),
        },
    }


# ---- the Agent page's walk-through: one message, step by step ------------------------

EXAMPLE_RUN = ROOT / "workshop" / "example_run.json"


def requests_from_trace(t: dict, earlier: list[dict]) -> list[list[dict]]:
    """The messages the loop sent the model on each call of this trace, rebuilt the way run_turn builds
    them: the system prompt, the chat so far, then each tool request and its result. A trace keeps only
    the system prompt's length, so the prompt is rebuilt from today's agent/prompt.md."""
    customer = tools.customer(t["customer_id"])
    if customer is None:
        return []
    switches = Switches()
    switches.update({k: v for k, v in (t.get("switches") or {}).items() if hasattr(switches, k)})
    messages = [{"role": "system", "content": system_prompt(customer, switches)}, *earlier,
                {"role": "user", "content": t["input"]}]
    calls, spans = [], t["spans"]
    for i, s in enumerate(spans):
        if s["kind"] != "llm":
            continue
        calls.append(list(messages))
        asked = s.get("tool_requests") or []
        if not asked:
            break
        ids = [f"call_{s['step']}_{n}" for n in range(1, len(asked) + 1)]  # the provider's ids aren't kept
        messages.append({"role": "assistant", "content": s.get("text") or None, "tool_calls": [
            {"id": id_, "type": "function", "function": {"name": r["name"], "arguments": r["arguments"]}}
            for id_, r in zip(ids, asked)]})
        ran = [x for x in spans[i + 1:] if x["kind"] == "tool"][:len(asked)]
        messages += [{"role": "tool", "tool_call_id": id_, "content": json.dumps(x["result"])} for id_, x in zip(ids, ran)]
    return calls


@app.get("/api/agent/run")
def agent_run(trace_id: str = "", latest: bool = False):
    """One message, step by step: the recorded example, one trace, or your newest chat."""
    if latest:
        t = next(iter(trace.recent(1, "chat")), None)
    elif trace_id:
        t = trace.get(trace_id)
    else:
        t = json.loads(EXAMPLE_RUN.read_text(encoding="utf-8"))
    if t is None:
        raise HTTPException(404, "No chat yet: ask Penny something in the chat first" if latest else "No such trace")
    built = next((s for s in t["spans"] if s["kind"] == "context"), {})
    n = built.get("history_messages", 0)
    earlier = ((conversations.get(t["conversation_id"]) or {}).get("history") or [])[:n] if n else []
    sw = Switches()
    sw.update({k: v for k, v in (t.get("switches") or {}).items() if hasattr(sw, k)})
    person = tools.customer(t["customer_id"]) or {}
    return {"trace": t, "recorded": not (latest or trace_id), "customer": person.get("name", t["customer_id"]),
            "requests": requests_from_trace(t, earlier), "earlier_kept": len(earlier) == n,
            "tools": [schema for _, schema in tools.available(sw).values()]}


def _switch_lessons() -> dict:
    """Where each switch is taught (learn.SWITCH_LESSONS), with the unit's number and the lesson's as the course shows
    them, and its title from the unit's page: { switch: {href, unit, lesson, title} }."""
    number = {h: i for i, (_, h, _) in enumerate(_units())}
    return {k: {"href": f"/learn/{unit}#{lesson}", "unit": number[f"/learn/{unit}"],
                "lesson": coach.lesson_ids(unit).index(lesson) + 1, "title": coach.lesson_title(unit, lesson)}
            for k, (_, unit, lesson) in learn.SWITCH_LESSONS.items()}


def _config() -> dict:
    """The switches now, the finished agent's switches (defaults), which ones differ, and the lesson that teaches each."""
    now, defaults = SWITCHES.to_dict(), Switches().to_dict()
    return {"switches": now, "defaults": defaults, "changed": [k for k in now if now[k] != defaults[k]],
            "default_model": LLM.model, "models": LLM.models, "vectors": vectors.available(), "learn": _switch_lessons()}


@app.get("/api/config")
def get_config():
    return _config()


@app.get("/health")
def health():
    """Is she alive? For an uptime checker outside, every minute or so (Unit 18, Deploy). It makes no model call,
    so it's cheap: it says the server is up and has what it needs, not that her answers are good (that's Monitor)."""
    checks = {"model_set": bool(LLM.model and LLM.base_url), "articles": len(list(Path(knowledge.ARTICLES_DIR).glob("*.md"))),
              "orders": len(tools.orders())}
    return {"ok": checks["model_set"] and checks["articles"] > 0, "checks": checks}


@app.post("/api/config")
def set_config(changes: dict):
    model = str(changes.get("model") or "")
    if not guardrails.model_allowed(model, LLM.model, LLM.models):
        raise HTTPException(400, guardrails.model_refused(model, LLM.model, LLM.models))
    try:
        SWITCHES.update(changes)
    except (KeyError, ValueError) as exc:
        raise HTTPException(400, str(exc))
    return _config()


@app.post("/api/config/reset")
def reset_config():
    SWITCHES.update(Switches().to_dict())
    return _config()


@app.get("/api/traces")
def list_traces(limit: int = 200, source: str = "chat", q: str = "", outcome: str = "", flag: str = "", signal: str = "",
                day: str = "", version: str = ""):
    """Traces, newest first, each with its online marks (flags and signals, evals/online.py).
    source is a live set (chat, bench, eval, desk, all) or a recorded one (first_week, day_one, hazard).
    The filters run here, so a link from Monitor (/traces?source=first_week&day=2026-11-18&outcome=llm_error) works."""
    keep = ("trace_id", "source", "started_at", "conversation_id", "customer_id", "input", "answer", "outcome", "llm_calls", "tools_called",
            "input_tokens", "output_tokens", "duration_ms", "switches", "model", "version", "variant",
            "channel")  # voice or phone: the list marks the turn 🎙 or 📞 (row 635)
    rows = monitor.traces_for(source, 2000 if source in code_checks.SETS else limit)
    marks = online.score(rows)
    q = q.strip().lower()
    out = []
    for t in sorted(rows, key=lambda t: t.get("started_at", ""), reverse=True):
        m = marks.get(t["trace_id"], {"flags": {}, "signals": []})
        if ((q and q not in f"{t.get('input')} {t.get('answer')}".lower()) or (outcome and t.get("outcome") != outcome)
                or (flag and (flag not in m["flags"] if flag != "any" else not m["flags"]))
                or (signal and signal not in m["signals"]) or (day and not t.get("started_at", "").startswith(day))
                or (version and t.get("version") != version)):
            continue
        out.append({**{k: t.get(k) for k in keep}, **m})
    return out[:limit] if source not in code_checks.SETS else out


@app.get("/api/monitor")
def get_monitor(source: str = "first_week"):
    """Monitor's numbers for one set: totals, by day (with alerts) and by version."""
    if source not in code_checks.SETS and source not in ("chat", "bench", "eval", "desk", "all"):
        raise HTTPException(404, "No such set")
    return monitor.report(monitor.traces_for(source))


@app.get("/api/traces/{trace_id}")
def get_trace(trace_id: str):
    """One trace in full: a live one from traces/, or one from a recorded set (Penny's pilot week)."""
    t = trace.get(trace_id) or next((t for name in code_checks.SETS for r in code_checks.load_set(name)
                                     for t in r["traces"] if t["trace_id"] == trace_id), None)
    if t is None:
        raise HTTPException(404, "No such trace")
    return t


@app.get("/api/tickets")
def list_tickets():
    names = {c["id"]: c["name"] for c in [*tools.customers(), tools.GUEST]}
    return [{**t, "customer_name": names.get(t["customer_id"], t["customer_id"])} for t in tools.tickets()]


# ---- the desk: what a Support specialist does -------------------------------------

class ClaimIn(BaseModel):
    agent: str = Field(min_length=1, max_length=60)


class ReplyIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


def _desk(action, ticket_id: str, *args):
    try:
        return action(ticket_id, *args)
    except KeyError:
        raise HTTPException(404, "No such ticket")
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.post("/api/tickets/{ticket_id}/claim")
def claim_ticket(ticket_id: str, body: ClaimIn):
    return _desk(helpdesk.claim, ticket_id, body.agent)


@app.post("/api/tickets/{ticket_id}/reply")
def reply_ticket(ticket_id: str, body: ReplyIn):
    ticket = helpdesk.get(ticket_id)
    if ticket is None:
        raise HTTPException(404, "No such ticket")
    if ticket["status"] != "claimed":
        raise HTTPException(409, "claim the ticket before replying")
    ticket = _desk(helpdesk.add_message, ticket_id, "agent", body.text)
    convo = conversations.get(ticket["conversation_id"])
    if convo:  # gone only if data/conversations.json was deleted; the ticket still keeps the reply
        convo["history"].append({"role": "assistant", "content": f"(Support specialist {ticket['agent']}) {body.text}"})
        conversations.save()
    return ticket


@app.post("/api/tickets/{ticket_id}/close")
def close_ticket(ticket_id: str):
    name = business.get("assistant_name") or "the assistant"
    ticket = _desk(helpdesk.close, ticket_id, name)
    convo = conversations.get(ticket["conversation_id"])
    if convo:
        convo["history"].append({"role": "assistant", "content": f"({ticket['agent'] or 'Support'} handed the chat back to {name}.)"})
        conversations.save()
    return ticket


@app.post("/api/tickets/{ticket_id}/reopen")
def reopen_ticket(ticket_id: str, body: ClaimIn):
    """Take a chat back from the assistant: the customer's next message comes to the desk again."""
    ticket = _desk(helpdesk.reopen, ticket_id, body.agent)
    convo = conversations.get(ticket["conversation_id"])
    if convo:
        convo["history"].append({"role": "assistant", "content": f"({body.agent} from Support reopened the chat.)"})
        conversations.save()
    return ticket


# ---- store credits waiting for a person's yes (agent/helpdesk.py, the Help desk's Approvals) ----------

@app.get("/api/credits")
def list_credits():
    """Every credit, newest first, and the limit the code approves up to on its own."""
    names = {c["id"]: c["name"] for c in [*tools.customers(), tools.GUEST]}
    return {"limit": guardrails.credit_limit(),
            "credits": [{**c, "customer_name": names.get(c["customer_id"], c["customer_id"])} for c in helpdesk.credits()]}


def _decide_credit(credit_id: str, approve: bool, agent: str):
    try:
        credit = helpdesk.decide_credit(credit_id, approve, agent)
    except KeyError:
        raise HTTPException(404, "No such credit")
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    convo = conversations.get(credit["conversation_id"]) if credit["conversation_id"] else None
    if convo:  # so the assistant knows, if the customer asks later
        said, who = "approved" if approve else "declined", agent if agent != "Support" else "A person"  # the desk's unnamed default
        convo["history"].append({"role": "assistant", "content": f"({who} from Support {said} the ${credit['amount']:.2f} "
                                                                 f"store credit on {credit['order_id']}.)"})
        conversations.save()
    return credit


@app.post("/api/credits/{credit_id}/approve")
def approve_credit(credit_id: str, body: ClaimIn):
    return _decide_credit(credit_id, True, body.agent)


@app.post("/api/credits/{credit_id}/decline")
def decline_credit(credit_id: str, body: ClaimIn):
    return _decide_credit(credit_id, False, body.agent)


@app.post("/api/tickets/{ticket_id}/draft")
def draft_reply(ticket_id: str):
    """Agent assist: the assistant drafts the person's next reply (agent/assist.py). Nothing is sent."""
    ticket = helpdesk.get(ticket_id)
    if ticket is None:
        raise HTTPException(404, "No such ticket")
    if ticket["status"] != "claimed":
        raise HTTPException(409, "claim the ticket before drafting a reply")
    b = business.load()
    try:
        return assist.draft_reply(ticket, tools.customer_profile(ticket["customer_id"]), b["name"],
                                  b.get("assistant_name", "the assistant"), SWITCHES.to_dict(), SWITCHES.model)
    except Exception as exc:  # no key, network, rate limit: the person just writes the reply themselves
        raise HTTPException(503, f"The model didn't answer ({type(exc).__name__}). Write this one yourself.")


@app.get("/api/search")
def search(q: str):
    """The retriever on its own, so you can test search without the model."""
    return knowledge.search(q, k=5)


# ---- review: labels and eval cases --------------------------------------------------

@app.get("/api/review/sets")
def review_sets():
    return {"sets": review.SETS, "tags": review.SUGGESTED_TAGS}


@app.get("/api/review/items")
def review_items(set: str = "day_one"):
    try:
        items = review.items(set)
    except KeyError:
        raise HTTPException(404, "No such set")
    mine = review.labels()
    return {"items": [{**i, "mine": mine.get(f"{set}:{i['id']}")} for i in items], "summary": review.summary(set)}


@app.get("/api/review/find")
def review_find(trace_id: str):
    found = review.find_trace(trace_id)
    if found is None:
        raise HTTPException(404, "No such trace")
    return found


class LabelIn(BaseModel):
    set: str
    id: str = Field(min_length=1, max_length=80)
    label: str = ""
    tags: list[str] = Field(default_factory=list, max_length=12)
    note: str = Field(default="", max_length=1000)


@app.post("/api/review/labels")
def save_label(body: LabelIn):
    if body.set not in review.SETS:
        raise HTTPException(404, "No such set")
    try:
        saved = review.save_label(body.set, body.id, body.label, body.tags, body.note)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"saved": saved, "summary": review.summary(body.set)}


@app.get("/api/review/compare")
def review_compare(set: str = "day_one"):
    try:
        return review.compare(set)
    except KeyError as exc:
        raise HTTPException(404, str(exc))


@app.get("/api/cases/draft")
def draft_case(set: str, id: str, case: str = Query("", max_length=60),
               mention: list[str] = Query([], max_length=8)):
    # a lesson's link (/review?...&case=my-canada-shipping&mention=US only&...) fills in the id and the words
    try:
        return {"yaml": review.draft_case(set, id, case, [m[:80] for m in mention])}
    except KeyError:
        raise HTTPException(404, "No such conversation")


class CaseIn(BaseModel):
    yaml: str = Field(min_length=1, max_length=20000)


@app.post("/api/cases")
def add_case(body: CaseIn):
    try:
        return review.add_case(body.yaml)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ---- progress: your work, checked ------------------------------------------------

@app.get("/api/progress")
def get_progress():
    """Every check of your work, the challenges, bosses and badges. Reads your files and runs the challenge tests
    (cached), no model calls."""
    card = progress.scorecard()
    return {**card, "cast": story.CAST}


@app.get("/api/progress/challenge/{day}")
def get_challenge(day: int):
    """Whether a challenge's badge is earned, so its builders fold opens on Found it."""
    if day not in challenges.CHALLENGES:
        raise HTTPException(404, "No such challenge")
    return progress.challenge_found(day, record=False)


@app.post("/api/progress/challenge/{day}")
def found_challenge(day: int):
    """You tapped the line of a challenge's fix that does the job (lesson.js challengeHtml): its badge, latched."""
    if day not in challenges.CHALLENGES:
        raise HTTPException(404, "No such challenge")
    return progress.challenge_found(day)


class SpanRead(BaseModel):
    trace_id: str
    span: int


@app.post("/api/progress/read-span")
def read_span(body: SpanRead):
    """The Traces page opened a span (web/traces.html pickSpan): a tool's, in one of your own chats, is saved for
    Trace reader (Unit 8's Your work). Anything else saves nothing and says so."""
    return progress.read_span(body.trace_id, body.span)


@app.get("/api/progress/day/{day}")
def get_day(day: int, tests: int = 1, since: str = ""):
    """One check, for a lesson's "Your work" block. tests=0 skips the challenge's pytest run. since (an ISO time, or
    "now" for this moment) counts only what you did from then on; the answer says the time it used, to keep."""
    if day not in story.DAYS:
        raise HTTPException(404, "No such check")
    at = None
    if since == "now":
        at = datetime.now(timezone.utc).replace(microsecond=0)
    elif since:
        at = progress._when(since)
        if at is None:
            raise HTTPException(400, "since is an ISO time, or now")
    return {**progress.day_checked(day, bool(tests), at), "since": at.isoformat() if at else None}
