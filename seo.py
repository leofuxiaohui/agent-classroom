"""The blog, and what helps search engines and AI agents find the course: plain HTML they can read without JS.

Most crawlers, and every AI agent that fetches a page for a user, read the HTML the server sends and run no JavaScript.
The unit pages build their lessons in the browser (web/learn/lesson.js), so to a crawler they're nearly empty. The
blog says each unit's idea in plain HTML and links into the lesson that lets you try it.

    /blog                 every post, the pillar guide first
    /blog/<slug>          one post: answer first, then the detail, a FAQ, and a link to try it in its unit
    /blog/<slug>.md       the same post as Markdown, for agents (each page links to it as rel="alternate")
    /learn/<unit>.md      a unit's lessons in words, for agents that run no JavaScript (also by Accept: text/markdown)
    /tools/<tool>.md      a free tool in words: what it does, what its page draws, its questions (workshop/free_tools.py)
    /units.md, /glossary.md, /about.md   the roadmap, the glossary and About in words
                          (each of these copies also answers at the page's own address to Accept: text/markdown)
    /blog/feed.xml        an Atom feed
    /sitemap.xml          the public pages, with the date each one last changed (on the hosted site, from the file of
                          dates scripts/deploy.py bakes in, since the server has no git)
    /robots.txt           everyone may read; /api/ and /phone/ are off limits; where the sitemap is
    /llms.txt             a short map of the site for language models (llmstxt.org)
    /llms-full.txt        every post and every free tool in full, in one Markdown file

The posts are Markdown files in blog/ with YAML front matter (see blog/README.md for the fields). The site's address
comes from SITE_URL in .env (for example https://agentclassroom.dev), or from the request when it isn't set.
"""
import hashlib
import html
import itertools
import json
import math
import os
import re
import textwrap
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import markdown
import yaml
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response

from workshop import blog_deck, blog_story  # they import nothing of ours, so they can sit at the top

ROOT = Path(__file__).resolve().parent
BLOG = ROOT / "blog"
COURSE_NAME = "Agent Classroom"  # the course: server.APP_NAME, the certificate, Kai and Penny say this one
SITE_NAME = COURSE_NAME  # the site (agentclassroom.dev): the corners, the blog, the share pictures, search data. One name since 2026-12-14 (the owner)
SITE_LINE = "A free, hands-on course: build an AI service agent, break it, and prove it works."
PUBLISHER = {"@type": "Organization", "name": SITE_NAME}
OWNER, LINKEDIN = "Ran Fu", "https://www.linkedin.com/in/ran-fu/"  # who writes the posts and made the course: /about
SF_AUTHOR = "https://www.salesforce.com/blog/author/ran-fu/"  # Ran's posts on the Salesforce blog
# The course's MCP server in the directories (published 2026-12-21). awesome-remote-mcp-servers lists a server only if
# a page of its own site links its Glama connector, so llms.txt does.
MCP_REGISTRY_NAME = "io.github.leofuxiaohui/agent-classroom"
MCP_REGISTRY_ENTRY = f"https://registry.modelcontextprotocol.io/v0.1/servers?search={MCP_REGISTRY_NAME}"
GLAMA_CONNECTOR = f"https://glama.ai/mcp/connectors/{MCP_REGISTRY_NAME}"
X_URL, INSTAGRAM, GITHUB_ME = "https://x.com/ran_fu_maker", "https://www.instagram.com/agent.classroom/", "https://github.com/leofuxiaohui"
# About me's four named pills (the owner, 2026-12-20: LinkedIn, X, Instagram, GitHub): name, address, class (the logo's color), logo
FIND_ME = [
    ("LinkedIn", LINKEDIN, "ab-li", "M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.23 0H1.77C.79 0 0 .77 0 1.730v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"),
    ("X", X_URL, "ab-x", "M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.25 6.93zm-1.29 19.49h2.04L6.49 3.24H4.3z"),
    ("Instagram", INSTAGRAM, "ab-ig", "M12 2.16c3.2 0 3.58.01 4.85.07 3.25.15 4.77 1.69 4.92 4.92.06 1.27.07 1.65.07 4.85s-.01 3.58-.07 4.85c-.15 3.23-1.66 4.77-4.92 4.92-1.27.06-1.64.07-4.85.07s-3.58-.01-4.85-.07c-3.26-.15-4.77-1.7-4.92-4.92C2.17 15.58 2.16 15.2 2.16 12s.01-3.58.07-4.85C2.38 3.92 3.9 2.38 7.15 2.23 8.42 2.17 8.8 2.16 12 2.16zM12 0C8.74 0 8.33.01 7.05.07 2.7.27.27 2.69.07 7.05.01 8.33 0 8.74 0 12s.01 3.67.07 4.95c.2 4.36 2.62 6.78 6.98 6.98C8.33 23.99 8.74 24 12 24s3.67-.01 4.95-.07c4.35-.2 6.78-2.62 6.98-6.98.06-1.28.07-1.69.07-4.95s-.01-3.67-.07-4.95c-.2-4.35-2.62-6.78-6.98-6.98C15.67.01 15.26 0 12 0zm0 5.84a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm6.41-11.85a1.44 1.44 0 1 0 0 2.88 1.44 1.44 0 0 0 0-2.88z"),
    ("GitHub", GITHUB_ME, "ab-gh", "M12 .3a12 12 0 0 0-3.8 23.38c.6.12.83-.26.83-.57L9 21.07c-3.34.72-4.04-1.61-4.04-1.61-.55-1.39-1.34-1.76-1.34-1.76-1.08-.74.09-.73.09-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.8 1.3 3.49 1 .1-.78.42-1.31.76-1.6-2.67-.31-5.47-1.34-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.14-.3-.54-1.52.1-3.18 0 0 1-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.28-1.55 3.29-1.23 3.29-1.23.64 1.66.24 2.88.12 3.18a4.65 4.65 0 0 1 1.23 3.22c0 4.61-2.8 5.62-5.48 5.92.42.36.81 1.1.81 2.22l-.01 3.29c0 .32.21.7.82.58A12 12 0 0 0 12 .3"),
]
HOME_LINE = ("Learn evals, tracing, guardrails and error analysis by building an AI service agent. "
             "Free and hands-on.")  # the home page's description, in the owner's words (HOME_SOP.md): the skills first, 2026-12-20
# Kai, the coach, on every page's tab: the default Look's (Cream paper) face. A browser takes the SVG; the .ico is for
# Bing and the other crawlers that read no SVG, and the 180 px PNG for a phone's home screen (scripts/make_icons.py).
FAVICON = ('<link rel="icon" href="/favicon.ico" sizes="32x32">'
           '<link rel="icon" type="image/svg+xml" href="/static/art/kai-paper.svg">'
           '<link rel="apple-touch-icon" href="/static/art/kai-180.png">')
LOGO = "/static/art/kai-512.png"  # Kai in search data: Google wants a logo 112 px or more, as a picture it can index
REQUIRED = ("title", "description", "question", "tldr", "date", "updated")
WPM = 230  # reading speed for "N min read"
OG = ROOT / "web" / "og"  # the share pictures, 1200 x 630, drawn by scripts/make_og.py
OG_SIZE = (1200, 630)

router = APIRouter()

# Two kinds of post. A unit post (`unit:`) explains one unit of the course, in order, Units 0 to 15. A track post
# (`track:`) goes past the course: a real company's case or what an agent costs, or a deep dive into how a part works
# or what's changing (a story, how an Art piece was made, is one too). It shows the idea on Penny, quotes a lesson, and backs each outside claim with a numbered reference.
TRACKS = {  # in the order of /blog, the newest posts' group first; key: (name on the page, what the track is for)
    "deep": ("Deep dives", "How the parts work, what's changing, what we measured, and how I made my art."),
    "cases": ("Case studies", "What happened at real companies, what an agent costs, and how vendors count what it did."),
}
UNIT_TRACK = ("units", "Unit by unit", "The whole course in one guide, then one post per unit.")
KINDS = ("Case", "Trend", "Standard", "Analysis", "How-to", "Deep dive", "Story")
CITE = re.compile(r"(?<![\w\]!])\[(\d{1,2})\](?![(\[:])")  # [3] in a track post's body: reference 3
OURS = re.compile(r"\[m(\d)\]")                              # [m1]: the first of `measured:`
COURSE = re.compile(r"^\[course\]$", re.M)                   # a line of its own: the "From the course" box


# ---- the posts ------------------------------------------------------------------

def _split(text: str) -> tuple[dict, str]:
    """A post's front matter and its Markdown body."""
    if not text.startswith("---\n"):
        raise ValueError("a post starts with --- front matter")
    head, _, body = text[4:].partition("\n---\n")
    return yaml.safe_load(head) or {}, body.strip() + "\n"


@lru_cache(maxsize=1)
def _load(stamp: float) -> tuple[dict, ...]:
    posts = []
    for path in sorted(BLOG.glob("*.md")):
        if path.name == "README.md":
            continue
        try:
            meta, body = _split(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:  # most often a value with ": " in it that isn't in quotes
            raise ValueError(f"blog/{path.name}: front matter isn't valid YAML. Put a value with \": \" in quotes.\n{e}") from e
        meta = {**meta, "slug": path.stem, "body": body, "path": path}
        for k in ("date", "updated"):
            if isinstance(meta.get(k), str):
                meta[k] = date.fromisoformat(meta[k])
        units = core_units()
        if meta.get("unit"):
            n, name = units[meta["unit"]]  # a KeyError here means the front matter names no real unit
            meta["unit_n"], meta["unit_name"] = n, name
        keys = [meta["unit"]] if meta.get("unit") else meta.get("units") or []
        meta["unit_list"] = [(k, *units[k]) for k in keys]  # [(key, number, name)], the units a post links
        if meta.get("track"):
            meta["track_name"] = TRACKS[meta["track"]][0]  # a KeyError: the track isn't one of TRACKS
        if meta.get("course"):
            meta["course_lesson"] = lesson_idea(meta["course"]["unit"], meta["course"]["lesson"])
        meta["press"] = _press(meta, units)
        meta["words"] = len(re.findall(r"\w+", PLAY.sub("", FIG.sub("", OURS.sub("", CITE.sub("", COURSE.sub("", body)))))))
        meta["minutes"] = max(1, math.ceil(meta["words"] / WPM))
        posts.append(meta)
    # The pillar first, then the unit posts by unit number, then the track posts by track, newest first: by the date the
    # list shows (the publish date), then the last update. By kind first, a post out today sat fourth in its track.
    order = list(TRACKS)
    newest = lambda p, k: -p[k].toordinal() if p.get("track") else 0
    posts.sort(key=lambda p: (not p.get("pillar"), bool(p.get("track")), p.get("unit_n", 99),
                              order.index(p["track"]) if p.get("track") else 0, newest(p, "date"), newest(p, "updated"), p["slug"]))
    return tuple(posts)


NEW_DAYS = 14  # how long the newest posts wear New on the /blog list


def new_posts(today: date | None = None) -> set[str]:
    """The posts the /blog list tags New: the ones out on the newest publish date, while it's no more than NEW_DAYS old.
    Not "out this week": the blog launched with every post inside four days, so that tags all of them."""
    ps = posts()
    last = max((p["date"] for p in ps), default=None)
    if last is None or ((today or date.today()) - last).days > NEW_DAYS:
        return set()
    return {p["slug"] for p in ps if p["date"] == last}


def author(base: str) -> dict:
    """The person behind every post, for JSON-LD: a name, the About page and LinkedIn, so search and AI answers can tell who wrote it."""
    return {"@type": "Person", "name": OWNER, "url": f"{base}/about", "sameAs": [LINKEDIN, X_URL, GITHUB_ME, SF_AUTHOR]}


def publisher(base: str) -> dict:
    return {**PUBLISHER, "url": f"{base}/", "logo": {"@type": "ImageObject", "url": f"{base}{LOGO}"}}


def lessons(unit: str) -> list[tuple[str, str, str]]:
    """Every lesson in a unit as (id, title, idea), read from web/learn/<unit>.html; a lesson with no `idea:` gives ""."""
    page = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'\{ id: "([\w-]+)", short:', page)]
    out = []
    for n, (at, lid) in enumerate(starts, 1):
        block = page[at:starts[n][0] if n < len(starts) else len(page)]
        title = re.search(r'\btitle: "([^"]+)"', block)
        idea = re.search(r'''\bidea: (["'`])(.*?)(?<!\\)\1''', block, re.S)
        out.append((lid, re.sub(r"^[^\w]+", "", title.group(1)).strip() if title else lid,
                    html.unescape(idea.group(2).replace("\\'", "'").replace('\\"', '"')) if idea else ""))
    return out


def lesson_idea(unit: str, lesson: str) -> tuple[int, str, str]:
    """A lesson's number in its unit, its title (no emoji) and its `idea:`, read from web/learn/<unit>.html, so the
    "From the course" box on a post always quotes the lesson as it is today."""
    page = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'\{ id: "([\w-]+)", short:', page)]
    for n, (at, lid) in enumerate(starts, 1):
        if lid != lesson:
            continue
        block = page[at:starts[n][0] if n < len(starts) else len(page)]
        title = re.search(r'\btitle: "([^"]+)"', block).group(1)
        idea = re.search(r'''\bidea: (["'`])(.*?)(?<!\\)\1''', block, re.S)
        if not idea:
            raise ValueError(f"{unit}#{lesson} has no idea: line to quote")
        return n, re.sub(r"^[^\w]+", "", title).strip(), html.unescape(idea.group(2).replace("\\'", "'").replace('\\"', '"'))
    raise ValueError(f"no lesson #{lesson} in web/learn/{unit}.html")


def _press(meta: dict, units: dict) -> dict | None:
    """What a post's Try box and its Learn by doing link open: the lesson the post names (`lesson:`, a lesson of its first
    unit), else its `course:` lesson, else its first unit. A reader who came to do the thing lands on it, not on the
    unit's first page (BLOG_SOP T6; big proposal 8, the owner's go, 2026-12-13). The Agent page has no lessons, so it
    opens at its top."""
    if meta.get("lesson"):
        unit, lesson = meta["unit_list"][0][0], meta["lesson"]
    elif meta.get("course"):
        unit, lesson = meta["course"]["unit"], meta["course"]["lesson"]
    elif meta["unit_list"]:
        unit, lesson = meta["unit_list"][0][0], None
    else:
        return None
    n, name = units[unit]
    if unit == "agent":
        return {"unit": unit, "n": n, "name": name, "lesson": None, "href": "/agent", "label": f"Open Unit {n}: {name}"}
    if not lesson:
        return {"unit": unit, "n": n, "name": name, "lesson": None, "href": f"/learn/{unit}", "label": f"Open Unit {n}: {name}"}
    ids = [lid for lid, _, _ in lessons(unit)]
    if lesson not in ids:
        raise ValueError(f"blog/{meta['slug']}.md: lesson: {lesson} isn't a lesson of web/learn/{unit}.html")
    ln, title = ids.index(lesson) + 1, lessons(unit)[ids.index(lesson)][1]
    return {"unit": unit, "n": n, "name": name, "lesson": (ln, title), "href": f"/learn/{unit}#{lesson}",
            "label": f"Open Unit {n}, Lesson {ln}: {title}", "short": f"Open Lesson {ln}: {title}"}


def core_units() -> dict[str, tuple[int, str]]:
    """The units the Basic certificate covers, 0 to 15, as key: (number, name), numbered as the sidebar numbers them."""
    from workshop import learn  # here, so this module loads without the course
    order = learn.PLAN + learn.LESSONS + [("agent", "Agent")] + learn.AFTER_LAUNCH + learn.LAUNCH
    return {k: (n, name) for n, (k, name) in enumerate(order)}


def posts() -> tuple[dict, ...]:
    """Every post, read again when a file in blog/ changes."""
    stamp = max((p.stat().st_mtime for p in BLOG.glob("*.md")), default=0)
    return _load(stamp)


def post(slug: str) -> dict | None:
    return next((p for p in posts() if p["slug"] == slug), None)


def pillar() -> dict | None:
    return next((p for p in posts() if p.get("pillar")), None)


def track_line(p: dict) -> str:
    """A track post's kind and track, as "Trend · Deep dives", or just the track when it says the kind already
    ("Case studies", not "Case · Case studies")."""
    name = p["track_name"]
    return name if name.lower().startswith(p["kind"].lower()) else f"{p['kind']} · {name}"


def base_url(request: Request | None = None) -> str:
    """The site's public address: SITE_URL in .env, else the address this request came in on."""
    url = os.environ.get("SITE_URL", "").strip()
    if not url and request is not None:
        url = str(request.base_url)
    return (url or "http://localhost:8800").rstrip("/")


def _md(text: str) -> str:
    return markdown.markdown(text, extensions=["tables", "fenced_code", "toc", "sane_lists"],
                             extension_configs={"toc": {"permalink": False}})


def _inline(text: str) -> str:
    """One line of Markdown (a TL;DR, an FAQ answer) as HTML, without the <p> around it."""
    out = _md(text).strip()
    return out[3:-4] if out.startswith("<p>") and out.endswith("</p>") and out.count("<p>") == 1 else out


def _plain(text: str) -> str:
    """Markdown down to plain words, for JSON-LD and meta tags."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[*_`]", "", text).strip()


def _md_plain(text: str) -> str:
    """Markdown down to plain words for the .md copy, keeping code: `check_return` stays `check_return`, not checkreturn."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"\*+", "", text).strip()


def _when(d: date) -> str:
    """Dec 10, 2026: the byline's date, written like every other date on the page (the sources, the measurements)."""
    return f"{d:%b} {d.day}, {d.year}"


def _ld(*things: dict) -> str:
    return "".join(f'<script type="application/ld+json">{json.dumps(t, ensure_ascii=False).replace("</", "<\\/")}</script>'
                   for t in things)


# ---- the HTML -------------------------------------------------------------------

CSS = """
/* Cream paper, the course's look (web/skins.css), on plain cream (no dot grid, the owner 2026-12-10): ink outlines, hard ink shadows, a rounded
   title font, stickers for labels. Every block is the same card: white, an ink outline, a shadow. */
:root { --ink: #1f1f27; --muted: #55525e; --line: #ddd3bf; --bg: #faf6ee; --card: #fff; --brand: #0d7c6d;
  --brand-soft: #e2f4fb; --code: #f3eee2; --sun: #ffd95e; --rose: #ffc4c4; --mint: #a6efc1;
  --pw: 2.5px; --pw2: 2px; --sd: 4px 4px 0 var(--ink); --sd2: 3px 3px 0 var(--ink);
  --round: ui-rounded, "SF Pro Rounded", "Arial Rounded MT Bold", system-ui, sans-serif; color-scheme: light; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.65 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
a { color: var(--brand); }
img { max-width: 100%; }
.bl-bar { position: sticky; top: 0; z-index: 5; background: #fffdf8; border-bottom: var(--pw) solid var(--ink);
  padding-top: env(safe-area-inset-top, 0px); }
.bl-top { display: flex; align-items: center; gap: 18px; max-width: 1080px; margin: 0 auto; padding: 0 20px; min-height: 58px; }
.bl-brand { display: inline-flex; align-items: center; gap: 7px; font-family: var(--round); font-weight: 700; color: var(--ink);
  text-decoration: none; margin-right: auto; white-space: nowrap; }
.bl-brand img { width: 28px; height: 28px; flex: none; display: block; }
.bl-top nav { display: flex; gap: 18px; font-size: 15px; }
.bl-top nav a { color: var(--muted); text-decoration: none; } .bl-top nav a:hover, .bl-top nav a[aria-current] { color: var(--ink); }
/* The fold: a chevron at the bar's end hides the bar, for room to read or play; a tab at the top brings it back. The
   choice is kept (localStorage bl-fold) on every page with this bar. A post's progress line stays. */
.bl-fold, .bl-unfold { display: inline-flex; align-items: center; justify-content: center; border: 1.5px solid var(--ink);
  background: #fffdf8; color: var(--ink); cursor: pointer; padding: 0; }
.bl-fold { width: 34px; height: 34px; flex: none; border-radius: 10px; margin-left: -6px; }
.bl-fold:hover, .bl-unfold:hover { background: #f6efdc; }
.bl-fold svg, .bl-unfold svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
.bl-unfold { display: none; position: fixed; top: 0; right: 18px; z-index: 6; gap: 6px; height: 30px; padding: 0 12px 0 8px;
  border-top: 0; border-radius: 0 0 12px 12px; box-shadow: var(--sd2); font: 700 13px/1 var(--round); }
.bl-unfold img { width: 18px; height: 18px; }
.bl-folded .bl-bar { border-bottom: 0; } .bl-folded .bl-bar .bl-top { display: none; }
.bl-folded .bl-unfold { display: inline-flex; }
@media (pointer: coarse) { .bl-unfold { height: 40px; } }
/* On a phone the chevron is a 28px mark with a 40x44 tap, so logo, button and chevron fit from 320 up (UAT rows 701, 848) */
@media (max-width: 560px) { .bl-fold { width: 28px; height: 28px; margin-left: -6px; position: relative; }
  .bl-fold::after { content: ""; position: absolute; left: -6px; right: -6px; top: 50%; height: 44px; transform: translateY(-50%); }
  .bl-top .bl-btn { padding: 0 9px; }
  /* folded, the tab sits above the page's first row (a tool's Share pill) instead of on it */
  .bl-unfold { height: 36px; right: 12px; } .bl-unfold::after { content: ""; position: absolute; inset: 0 0 auto; height: 44px; }
  .bl-folded body { padding-top: 10px; } }
.bl-top nav .bl-gh { display: inline-flex; align-items: center; } .bl-top nav .bl-gh .vz-gitmark { width: 20px; height: 20px; }  /* the GitHub mark after About me, as the home bar (BLOG_SOP F7) */
/* Tools opens a box of the tools where a pointer can hover; a phone's tap opens /tools, which lists them */
.bl-dd { position: relative; } .bl-dd-menu { display: none; }
@media (hover: hover) {
  .bl-dd > a::after { content: ""; display: inline-block; width: 5px; height: 5px; margin: 0 1px 3px 7px; border: solid currentColor;
    border-width: 0 1.5px 1.5px 0; transform: rotate(45deg); }
  .bl-dd-menu { flex-direction: column; position: absolute; left: -14px; top: calc(100% + 14px); min-width: 230px; padding: 6px;
    background: #fffdf8; border: 1.5px solid var(--ink); border-radius: 12px; box-shadow: 4px 5px 0 var(--ink); }  /* shut, it takes no room */
  .bl-dd-menu::before { content: ""; position: absolute; left: 0; right: 0; top: -16px; height: 16px; }  /* the pointer's bridge from Tools */
  .bl-dd:hover .bl-dd-menu, .bl-dd:focus-within .bl-dd-menu { display: flex; }
  .bl-top nav .bl-dd-menu a { display: grid; grid-template-columns: 36px auto; column-gap: 12px; align-content: center; min-height: 40px;
    padding: 5px 10px; border-radius: 8px; color: var(--ink); font-weight: 600; white-space: nowrap; }
  .bl-dd-t { grid-row: span 2; align-self: center; width: 36px; height: 36px; border-radius: 9px; border: 1.5px solid var(--ink);
    background: #f6efdc; }  /* the tool's card print, cut square; its name and line sit beside it */
  .bl-dd-menu b { font-weight: inherit; line-height: 1.25; }
  .bl-dd-menu a small { font-size: 13px; font-weight: 500; line-height: 1.25; color: var(--muted); }
  .bl-top nav .bl-dd-menu a:hover, .bl-top nav .bl-dd-menu a:focus-visible { background: #f6efdc; }
}
.bl-btn { display: inline-flex; align-items: center; min-height: 44px; padding: 0 20px; border-radius: 999px; background: var(--brand);
  border: var(--pw) solid var(--ink); box-shadow: var(--sd2); color: #fff; font-weight: 650; text-decoration: none; white-space: nowrap; }
.bl-btn:hover { background: #0c625b; }
.bl-wrap { max-width: 1080px; margin: 0 auto; padding: 24px 20px 64px; }
.bl-crumb { font-size: 14px; color: var(--muted); margin: 0 0 18px; }
.bl-crumb a { color: var(--muted); }
.bl-post { display: grid; grid-template-columns: minmax(0, 1fr) 260px; gap: 48px; align-items: start; }
.bl-post article { min-width: 0; max-width: 720px; }
h1 { font-size: clamp(30px, 4.4vw, 42px); line-height: 1.15; margin: 0 0 12px; }
/* the course's title font on every heading and card title */
:is(h1, article h2, .vz-title, .bl-list b, .bl-feature b, .bl-track, .bl-try h2, .vz-cards b, .vz-steps b, .bl-n) { font-family: var(--round); font-weight: 700; }
/* one card for every block: white, an ink outline, a hard shadow */
:where(.bl-tldr, .vz-cards > div, .bl-try, .bl-play, .bl-course, .bl-next a, .bl-feature, .bl-grid li, .bl-list:not(.bl-grid) > li > a, .vz-fig, details.vz-toc, .vz-aside) {
  background: var(--card); border: var(--pw) solid var(--ink); border-radius: 14px; box-shadow: var(--sd); }
/* the label on a card is a sticker, the course's lesson badge, not a caps eyebrow */
:is(.bl-tldr > b, .bl-course > small, .bl-play > small, .bl-feature small, .vz-aside > b) { display: inline-block; width: fit-content; text-transform: none;
  letter-spacing: 0; font-family: var(--round); font-weight: 700; font-size: 13.5px; line-height: 1.5; color: var(--ink); background: var(--sun);
  border: var(--pw2) solid var(--ink); border-radius: 999px; padding: 1px 11px; margin: 0 0 8px; }
.bl-by { color: var(--muted); font-size: 14.5px; margin: 0 0 8px; max-width: 68ch; }
.bl-by a { color: var(--ink); }
article .bl-by { margin-bottom: 24px; }  /* a post's byline sits right over the short answer */
.bl-tldr { background: var(--brand-soft); padding: 14px 18px; margin: 0 0 28px; }
/* a sub line under the title, in place of the In short card (dek:, BLOG_SOP A4) */
.bl-dek { margin: -4px 0 14px; max-width: 690px; font-size: 1.2rem; line-height: 1.5; color: #485855; }
/* a small label over a body heading (kickers:, BLOG_SOP R15) */
article h2[data-kick]::before { content: attr(data-kick); display: block; margin-bottom: 6px; color: var(--brand);
  font: 800 11px/1.4 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; letter-spacing: .13em; text-transform: uppercase; }
.bl-tldr p { margin: 0; }
article h2 { font-size: 26px; line-height: 1.25; margin: 40px 0 10px; }
article h3 { font-size: 20px; margin: 28px 0 6px; }
article p, article li { max-width: 68ch; }
article blockquote { margin: 20px 0; padding: 4px 18px; border-left: 3px solid var(--line); color: #334155; }
article code { background: var(--code); border-radius: 4px; padding: 1px 4px; font-size: .9em; }
article code.bl-tight { padding-right: 1px; margin-right: 1px; }  /* the stop after it sits close */
article pre { background: #1f1f27; color: #f3eee2; border-radius: 12px; box-shadow: var(--sd2); padding: 14px 16px; overflow-x: auto; font-size: 14px; line-height: 1.5; }
article pre code { background: none; padding: 0; color: inherit; }
/* A table is a white card with a line between rows and none between columns (the owner, 2026-12-10, BLOG_SOP R5) */
.bl-table { overflow-x: auto; margin: 18px 0; border: 1px solid var(--line); border-radius: 12px; background: #fff; }
article table { border-collapse: separate; border-spacing: 0; font-size: 15px; line-height: 1.45; min-width: 100%; }
article th, article td { border-top: 1px solid var(--line); padding: 12px 14px; text-align: left; vertical-align: top; }
article thead th { border-top: 0; padding-bottom: 10px; font-size: 12px; font-weight: 700; color: var(--muted); letter-spacing: .06em; text-transform: uppercase; }
article tbody td:first-child { font-weight: 650; }
.bl-stack tbody td:first-child { width: 27%; }
article td code { overflow-wrap: anywhere; }
.bl-pill, .bl-stack td[data-k]::before { font-family: var(--round); font-size: 12.5px; font-weight: 700; letter-spacing: 0; text-transform: none; color: var(--ink);
  border: 1.5px solid var(--ink); border-radius: 999px; padding: 0 9px; white-space: nowrap; }
.bl-pill.k-ask, .bl-stack td.k-ask::before { background: var(--sun); }
.bl-pill.k-hold, .bl-stack td.k-hold::before { background: var(--mint); }
.bl-pill.k-prove, .bl-stack td.k-prove::before { background: var(--brand-soft); }
/* Share (BLOG_SOP F13): a pill at the end of the byline, and a row after the Try it card. web/share.js opens the phone's
   share sheet on a touch screen, else the menu; the row's links are plain links to each site's own share page */
.bl-sh { display: inline-flex; align-items: center; gap: 6px; height: 30px; padding: 0 12px; margin-left: 4px; vertical-align: middle;
  border: 2px solid var(--ink); border-radius: 999px; background: var(--card); color: var(--ink); font: inherit; font-size: 14px; font-weight: 650; line-height: 1;
  box-shadow: 2px 2px 0 var(--ink); cursor: pointer; white-space: nowrap; }
.bl-sh:hover { background: #eef7f4; } .bl-sh[aria-expanded=true] { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--ink); }
.bl-sh svg, .bl-share svg { width: 15px; height: 15px; flex: none; }
/* On a touch screen the pill keeps its 30 points but takes a 44-point tap: it sits by the author's link (UAT row 696) */
@media (pointer: coarse) { .bl-sh { position: relative; } .bl-sh::after { content: ""; position: absolute; inset: 50% 0 auto; height: 44px; transform: translateY(-50%); } }
/* The mobile UAT (UAT row 751). A touch screen zooms the page in on a tap in a box under 16px and stays zoomed, as style.css says;
   the trail's links (19 points tall) and the GitHub mark (20 wide) get a 44-point tap area without moving. */
@media (pointer: coarse) { input, textarea, select { font-size: 16px !important; }
  .bl-crumb a, .bl-top nav a { position: relative; } .bl-crumb a::after, .bl-top nav a::after { content: ""; position: absolute; inset: 50% 0 auto; height: 44px; transform: translateY(-50%); }
  .bl-top nav .bl-gh { padding-inline: 12px; margin-inline: -12px; } }
/* A free tool's title and its Share pill (seo.tool_share): the pill beside the title, under it when there's no room */
.tl-title { display: flex; flex-wrap: wrap; align-items: center; column-gap: 16px; row-gap: 4px; }
.tl-title .bl-sh { margin-left: 0; flex: none; text-decoration: none; }
.tl-title .tl-gh { width: 30px; padding: 0; justify-content: center; box-sizing: border-box; } .tl-gh svg { width: 17px; height: 17px; fill: currentColor; }
/* a phone puts the pill under the title: room under it, so its shadow clears the lede */
@media (max-width: 640px) { .tl-title { row-gap: 8px; margin-bottom: 10px; } }
.bl-share { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 20px; margin: 30px 0;
  padding: 16px 0; border-block: 2px solid var(--line); }
.bl-share > p { margin: 0; font-size: 16px; } .bl-share > p b { font-weight: 750; }
.bl-sh-row { display: flex; flex-wrap: wrap; gap: 8px; }
.bl-sh-row > *, .bl-sh-sys { display: inline-flex; align-items: center; gap: 7px; min-height: 38px; padding: 0 13px; border: 2px solid var(--ink);
  border-radius: 999px; background: var(--card); color: var(--ink); text-decoration: none; font: inherit; font-size: 14px; font-weight: 600; line-height: 1.2;
  box-shadow: 2px 2px 0 var(--ink); cursor: pointer; box-sizing: border-box; }
.bl-sh-row > *:hover, .bl-sh-sys:hover { background: #eef7f4; }
.bl-sh-row .sh-in { display: inline-grid; place-items: center; width: 18px; height: 18px; border-radius: 3px; background: #0a66c2; color: #fff;
  font: 800 12px/1 system-ui, sans-serif; }
.bl-sh-row .sh-gl { width: 18px; text-align: center; font-size: 16px; font-weight: 700; }
.bl-sh-sys { flex: 1 1 100%; justify-content: center; min-height: 44px; font-size: 15px; }
.bl-share.sys .bl-sh-row, .bl-share:not(.sys) .bl-sh-sys { display: none; }  /* its display would show a hidden one */
.bl-try { padding: 18px 20px; margin: 36px 0; box-shadow: 4px 4px 0 #bfeee5, 4px 4px 0 var(--pw) var(--ink); }
.bl-try h2 { margin: 0 0 6px; font-size: 21px; }
.bl-try p { margin: 0 0 14px; }
/* the button names its lesson (T6): on a phone a long one wraps to two lines, never past the screen's edge, and its
   corners stay round where a pill's ends would bulge (one line still reads as a pill) */
.bl-try .bl-btn { white-space: normal; max-width: 100%; padding-block: 8px; line-height: 1.3; border-radius: 22px; }
/* a Try it in the post ([play: name]): the course's Try it card, with a mint sticker. Its buttons wait for the script */
.bl-play { padding: 16px 18px 14px; margin: 28px 0; box-shadow: 4px 4px 0 #bfeee5, 4px 4px 0 var(--pw) var(--ink); }
.bl-play > small { background: var(--mint); }
.bl-play p { margin: 0; }
.bl-play [hidden] { display: none !important; }
.bl-play .pl-do { font-weight: 650; margin: 0 0 12px; }
.bl-play .pl-pre { position: relative; border: var(--pw2) solid var(--ink); border-radius: 10px; overflow: hidden; background: #fff; max-height: 300px; }
.bl-play .pl-pre::after { content: ""; position: absolute; inset: auto 0 0; height: 90px; background: linear-gradient(transparent, #fff); }
.bl-play .pl-pre img { display: block; width: 100%; height: auto; opacity: .45; filter: saturate(.5); }
.bl-play .pl-pre .bl-btn { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); z-index: 1; }
.bl-play button.bl-btn { font: inherit; font-weight: 700; cursor: pointer; }
.bl-play button.bl-btn:disabled { cursor: progress; background: var(--muted); }
.bl-play iframe { display: block; width: 100%; height: 300px; border: var(--pw2) solid var(--ink); border-radius: 10px; background: #fff; }
.bl-play iframe.pl-loading { position: absolute; left: -10000px; top: 0; height: 900px; }
.bl-play .pl-foot { font-size: 14px; color: var(--muted); margin: 10px 0 0; }
.bl-play .pl-foot a { color: var(--brand); font-weight: 650; }
.bl-play .pl-chips { display: flex; flex-direction: column; gap: 8px; margin: 0 0 12px; }
.bl-play .pl-chips button { font: inherit; font-size: 15px; line-height: 1.4; text-align: left; padding: 8px 12px; border-radius: 10px; background: #fff;
  color: var(--ink); border: var(--pw2) solid var(--line); cursor: pointer; min-height: 44px; }
.bl-play .pl-chips button:hover { border-color: var(--ink); }
.bl-play .pl-chips button[aria-pressed="true"] { border-color: var(--ink); background: var(--brand-soft); }
.bl-play .pl-chips b { margin-right: 4px; }
/* before or after the fix: two halves of one line, on a phone too */
.bl-play .pl-when { display: flex; gap: 8px; margin: 0 0 10px; }
.bl-play .pl-when button { flex: 1 1 0; min-width: 0; font: inherit; font-size: 15px; font-weight: 650; min-height: 44px; padding: 0 12px;
  border-radius: 999px; background: #fff; color: var(--ink); border: var(--pw2) solid var(--line); cursor: pointer; }
.bl-play .pl-when button:hover { border-color: var(--ink); }
.bl-play .pl-when button[aria-pressed="true"] { border-color: var(--ink); background: var(--ink); color: #fff; }
.bl-play .pl-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.bl-play .pl-ghost { font: inherit; font-weight: 650; min-height: 44px; padding: 0 16px; border-radius: 999px; background: #fff; color: var(--ink);
  border: var(--pw2) solid var(--ink); cursor: pointer; }
.bl-play .pl-chat { display: grid; gap: 8px; margin: 0 0 10px; }
/* Penny's bubble is a div: a reply of several paragraphs (a poem) can't sit in a p */
.bl-play .pl-chat > * { padding: 9px 13px; border-radius: 14px; max-width: 92%; font-size: 15px; line-height: 1.45; }
.bl-play .pl-chat b { display: block; font-size: 13px; }
.bl-play .pl-me { justify-self: end; background: var(--code); border-bottom-right-radius: 4px; }
.bl-play .pl-pn { justify-self: start; background: var(--brand-soft); border-bottom-left-radius: 4px; }
.bl-play .pl-pn p { margin: 0 0 6px; } .bl-play .pl-pn p:last-child { margin: 0; }
.bl-play .pl-pn.pl-bad { background: #fde8e8; box-shadow: inset 3px 0 0 #b91c1c; }
/* a saved reply went to Penny as it came and never ran: dashed, so the turns that ran stand out */
.bl-play .pl-pn.pl-saved { background: #fff; outline: 1.5px dashed var(--line); outline-offset: -1.5px; color: var(--muted); }
.bl-play .pl-pn small { display: block; margin-top: 6px; font-size: 13px; color: var(--muted); }
.bl-play .pl-out:empty { display: none; }
.bl-play .pl-out .pl-row { margin: 0 0 4px; }
.bl-play .pl-meta { font-size: 14px; color: var(--muted); }
.bl-play .pl-meter { display: flex; flex-wrap: wrap; gap: 6px; list-style: none; margin: 0 0 8px; padding: 0; }
.bl-play .pl-meter li { font-size: 13.5px; padding: 2px 9px; border: 1.5px solid var(--line); border-radius: 999px; background: #fffdf6; }
.bl-play .pl-receipt { margin: 12px 0 0; padding: 10px 13px; border: var(--pw2) dashed var(--ink); border-radius: 10px; background: #fffdf6; }
.bl-play .pl-receipt div { display: flex; justify-content: space-between; gap: 10px; font-weight: 700; }
.bl-play .pl-receipt small { display: block; color: var(--muted); font-size: 13.5px; margin-top: 4px; }
.bl-play .pl-runs { display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: 6px; list-style: none; padding: 0; margin: 0 0 12px; max-width: none; }
.bl-play .pl-runs li { aspect-ratio: 1; display: grid; place-items: center; border-radius: 8px; border: var(--pw2) solid var(--line); font-size: 13px;
  font-weight: 700; color: var(--muted); background: #fff; max-width: none; }
.bl-play .pl-runs li.ok { background: #d9f7e4; border-color: #15803d; color: #14532d; }
.bl-play .pl-runs li.no { background: #fde8e8; border-color: #b91c1c; color: #7f1d1d; }
.bl-play .pl-why { font-size: 14px; color: var(--muted); margin: 0 0 10px; }
.bl-play .pl-tally { display: flex; flex-wrap: wrap; gap: 6px 14px; font-weight: 650; font-size: 15px; }
.bl-play .pl-key { font-size: 13.5px; color: var(--muted); margin: 2px 0 12px; }
.bl-faq h3 { font-size: 18px; margin: 22px 0 4px; }
.bl-faq p { margin: 0; }
.bl-further ul { padding-left: 20px; } .bl-further li { margin: 10px 0; } .bl-further small { color: var(--muted, #5b6470); font-size: 15px; }
.bl-src { color: var(--muted, #5b6470); font-size: 14px; }
.bl-side { position: sticky; top: 82px; font-size: 14px; }
.bl-side h2 { font-size: 11.5px; letter-spacing: .13em; text-transform: uppercase; color: var(--muted); margin: 0 0 10px; font-weight: 800; }
.bl-side a { text-decoration: none; } .bl-side a:hover { text-decoration: underline; }  /* a list of links: no wall of underlines */
/* On this page as a rail: a thin line on the left, numbered sections, and a brand bar on the one you're reading */
.bl-side .vz-toc { margin: 0; }
.bl-side .vz-toc ol { list-style: none; margin: 0; padding: 0 0 0 16px; border-left: 1.5px solid var(--line); counter-reset: sec; }
.bl-side .vz-toc li { position: relative; margin: 0; padding: 6px 0; line-height: 1.35; }
.bl-side .vz-toc li:not(.vz-toc-x) { counter-increment: sec; }
.bl-side .vz-toc li:not(.vz-toc-x) a::before { content: counter(sec, decimal-leading-zero) ". "; font-variant-numeric: tabular-nums; }
.bl-side .vz-toc a { color: var(--muted); display: block; }
.bl-side .vz-toc a[aria-current] { color: var(--brand); font-weight: 800; }
.bl-side .vz-toc a[aria-current]::after { content: ""; position: absolute; left: -17.5px; top: 4px; bottom: 4px; width: 3px; border-radius: 2px; background: var(--brand); }
.bl-learn { border-top: 1.5px solid var(--line); margin-top: 16px; padding-top: 14px; }
.bl-learn a { color: var(--brand); font-weight: 700; }
.bl-next { display: flex; gap: 14px; flex-wrap: wrap; margin: 36px 0 0; }
.bl-next a { flex: 1 1 240px; padding: 12px 16px; text-decoration: none; }
.bl-next small { display: block; color: var(--muted); font-size: 13px; }
.bl-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 14px; }
.bl-list a { display: block; padding: 16px 18px; text-decoration: none; color: var(--ink); }
:is(.bl-list:not(.bl-grid) > li > a, .bl-grid li, .bl-next a, .bl-feature):hover { box-shadow: 6px 6px 0 var(--ink); }
.bl-list b { display: block; font-size: 19px; line-height: 1.3; margin-bottom: 4px; }
.bl-list span { color: var(--muted); font-size: 15px; }
.bl-list small { display: block; color: var(--brand); font-weight: 650; font-size: 13px; margin-bottom: 4px; }
.bl-list .bl-pillar a { background: var(--brand-soft); }
.bl-chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0 22px; }
.bl-chips a { display: inline-flex; align-items: center; min-height: 40px; padding: 0 16px; border-radius: 999px; border: var(--pw2) solid var(--ink);
  background: var(--card); color: var(--ink); text-decoration: none; font-size: 15px; box-shadow: 2px 2px 0 var(--ink); }
.bl-chips a:hover { background: var(--sun); }
.bl-chips b { font-weight: 600; color: var(--muted); margin-left: 6px; } .bl-chips i { font-style: normal; font-weight: 700; margin-left: 6px; }
.bl-feature { display: grid; grid-template-columns: minmax(0, 1fr) 200px; gap: 22px; align-items: center; background: var(--brand-soft);
  padding: 20px 22px; margin: 0 0 14px; text-decoration: none; color: var(--ink); }
.bl-feature b { display: block; font-size: 24px; line-height: 1.25; margin-bottom: 6px; }
.bl-feature span { color: var(--muted); }
.bl-feature img { width: 100%; height: auto; aspect-ratio: 3 / 1; object-fit: cover; border-radius: 10px; border: var(--pw2) solid var(--ink); background: #f6efdc; }
.bl-feature:has(img) { grid-template-columns: minmax(0, 1fr) 330px; }
.bl-track { font-size: 22px; margin: 34px 0 2px; scroll-margin-top: 76px; }
.bl-track + p { color: var(--muted); margin: 0 0 14px; }
.bl-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
@media (min-width: 561px) and (max-width: 785px) {  /* the Christmas card maker (/art/christmas-card): its editor needs the bar's room */
  body:has(#maker) .bl-top nav { display: none; }
}
.bl-tools > .bl-grid { margin-top: 24px; }  /* the free tools page (/tools): its cards under the title */
/* .bl-art: a page of cards that show the thing itself in motion, Art (/art) and, since 2027-01-01, Tools (/tools) */
.bl-art .bl-grid .bl-pic { aspect-ratio: 4 / 3; }  /* each piece or tool as it really looks, a screenshot */
/* the Art page keeps the two columns on a laptop too: its four pieces sit two and two, no hole (2026-12-20) */
/* its clips (workshop/art.py CLIPS, web/art-clips.js): over the picture, the same size, a click still goes to the piece.
   A clip is 16:10 in a 4:3 frame, so it shows whole, and a blurred copy of its still fills the bands above and below. */
.bl-art .bl-grid li { position: relative; }
.bl-art :is(.ac-clip, .ac-tabs) { position: absolute; top: 0; left: 0; right: 0; aspect-ratio: 4 / 3; pointer-events: none; }
.bl-art .ac-clip { display: block; overflow: hidden; background: var(--ink); border-bottom: var(--pw2) solid var(--ink); }
.bl-art .ac-clip[hidden] { display: none; }
.bl-art .ac-clip img { position: absolute; inset: 0; width: 100%; height: 100%; }
.bl-art .ac-bg { object-fit: cover; filter: blur(14px) brightness(.85); scale: 1.15; }
.bl-art .ac-fg { object-fit: contain; }
.bl-art .ac-tabs { display: flex; flex-wrap: wrap; align-items: flex-end; align-content: flex-end; gap: 6px; padding: 0 12px 14px; }
.bl-art .ac-tabs button { pointer-events: auto; position: relative; min-height: 30px; padding: 0 12px; border: 0; border-radius: 999px;
  font: 600 13px/1 var(--round, inherit); color: #fff; background: rgba(20, 22, 26, .66); backdrop-filter: blur(6px); cursor: pointer; }
.bl-art .ac-tabs button::after { content: ""; position: absolute; inset: -6px -3px; }  /* a bigger tap than it looks */
.bl-art .ac-tabs button:hover { background: rgba(20, 22, 26, .84); }
.bl-art .ac-tabs button[aria-pressed="true"] { background: #fff; color: var(--ink); }
.bl-art .ac-tabs button:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
/* Tools' screens are full of words, so their labels sit in a row of their own under the picture, not over it, and the
   playing one is yellow: over it they hid the words and buttons the clip is about (2027-01-01) */
.bl-ui .bl-grid .bl-pic { margin-bottom: 56px; }
.bl-ui .ac-tabs { translate: 0 42px; padding: 0 18px; flex-wrap: nowrap; }
.bl-ui .ac-tabs button { color: var(--ink); background: #f1ecdf; backdrop-filter: none; white-space: nowrap; }
.bl-ui .ac-tabs button:hover { background: #e6dfcd; }
.bl-ui .ac-tabs button[aria-pressed="true"] { background: var(--sun); box-shadow: inset 0 0 0 2px var(--ink); }
.bl-ui .ac-tabs button:focus-visible { outline-color: var(--ink); }
.bl-tools .bl-open { margin: auto 0 0; padding-top: 16px; }  /* its open button at the card's foot */
.bl-tools .bl-open .bl-btn, .bl-tools .bl-open .bl-btn span { color: #fff; }  /* over .bl-list a and .bl-list span */
.bl-tools .bl-open .bl-btn span { font-size: inherit; }
.bl-tools .bl-open .bl-btn { display: inline-flex; gap: 6px; padding: 0 20px; }
.bl-art .bl-open { display: flex; align-items: center; justify-content: space-between; gap: 10px; }  /* Play on the left, the GitHub mark in the lower right corner */
.bl-art .bl-open .bl-story { display: inline-flex; align-items: center; min-height: 44px; margin-left: auto; padding: 0; color: var(--ink);
  font-size: 15px; white-space: nowrap; text-decoration: underline; text-underline-offset: 3px; }  /* the post on how it was made; the X logo and the GitHub mark follow */
.bl-art .bl-open .bl-onx { display: inline-grid; place-items: center; flex: none; width: 44px; height: 44px; margin: 0 -10px; padding: 0; border-radius: 50%; color: var(--ink); }  /* the same article on X, so a reader can reply */
.bl-art .bl-open .bl-onx:hover { background: rgba(0, 0, 0, .06); }
.bl-art .bl-open .bl-onx svg { width: 20px; height: 20px; fill: currentColor; }
.bl-art .bl-open .bl-story:hover { text-decoration-thickness: 2px; }
@media (max-width: 480px) { .bl-art .bl-open:has(.bl-story) { flex-wrap: wrap; justify-content: flex-start; row-gap: 6px; padding-top: 6px; }
  .bl-art .bl-open .bl-story { order: -2; margin: 0; } .bl-art .bl-open .bl-onx { order: -1; margin: 0 calc(100% - 160px) 0 -10px; }
  .bl-art .bl-open:not(:has(.bl-onx)) .bl-story { flex: 0 0 100%; }  /* a tool's guide has no X logo to fill its line */
  .bl-art .bl-open:has(.bl-story) .bl-code { margin-left: auto; } }  /* a phone: its own line over Play, so the row fits at 360 */
.bl-art .bl-open .bl-code { display: inline-grid; place-items: center; flex: none; width: 44px; height: 44px; margin-right: -10px; padding: 0; border-radius: 50%;
  background: none; color: var(--ink); text-decoration: none; }  /* each piece's own repo: just the mark, quieter than Play. No .bl-list a padding, which set it 6px low; the mark, not its tap, ends at the card's padding */
.bl-art .bl-open .bl-code:hover { background: rgba(0, 0, 0, .06); }
.bl-art .bl-open .bl-code .vz-gitmark { width: 24px; height: 24px; fill: currentColor; }
.bl-grid li { padding: 16px 18px; display: flex; flex-direction: column; overflow: hidden; }
/* the post's hero print across the top of its card, edge to edge, an ink line under it (BLOG_SOP P11) */
.bl-grid .bl-pic { display: block; width: calc(100% + 36px); max-width: none; height: auto; aspect-ratio: 3 / 1; object-fit: cover;
  margin: -16px -18px 14px; border-bottom: var(--pw2) solid var(--ink); background: #f6efdc; }
/* a track card: the title and its read time, then the units where you try it */
.bl-grid li > a { display: block; background: none; border: 0;
  border-radius: 0; box-shadow: none; padding: 0; color: var(--ink); }
.bl-grid li > a:hover { box-shadow: none; }
.bl-grid li > a b:hover { text-decoration: underline; }
.bl-grid li > a > span { color: var(--ink); font-size: inherit; }
.bl-grid .bl-meta { color: var(--muted); font-weight: 400; font-size: 13.5px; margin: 6px 0 0; }
/* the post's first key number and what it counts, the reason to open it */
.bl-grid .bl-stat { display: block; margin: 10px 0 0; font-size: 14.5px; line-height: 1.4; color: var(--muted); font-weight: 400; }
.bl-grid .bl-stat em { display: block; font-style: normal; font-family: var(--round); font-weight: 700; font-size: 24px; line-height: 1.1;
  color: var(--brand); margin: 0 0 2px; font-variant-numeric: tabular-nums; }
.bl-by i { font-style: normal; color: var(--brand); font-weight: 650; }
.bl-grid b { font-size: 18px; margin: 0; }
.bl-new, :is(.bl-list, .bl-ulist) .bl-new { display: inline-block; font-size: 12.5px; font-weight: 700; line-height: 1.45; padding: 0 8px; margin-right: 8px; border-radius: 999px;
  background: var(--sun); color: var(--ink); border: 1.5px solid var(--ink); vertical-align: 2px; }  /* the newest posts (seo.new_posts) */
/* Unit by unit: a numbered list in two columns, read down the first, then the second */
.bl-ulist { list-style: none; padding: 0; margin: 0; columns: 2; column-gap: 32px; }
.bl-ulist li { break-inside: avoid; border-top: 1.5px solid var(--line); }
.bl-ulist a { display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: 12px; align-items: start; padding: 12px 4px; text-decoration: none; color: var(--ink); }
.bl-ulist a:hover b { text-decoration: underline; }
.bl-n { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: var(--card); color: var(--ink);
  border: var(--pw2) solid var(--ink); font-size: 15px; }
.bl-ulist small { display: block; color: var(--muted); font-size: 13px; margin-bottom: 2px; }
.bl-ulist small i { font-style: normal; color: var(--brand); font-weight: 650; }
.bl-ulist b { display: block; font-size: 16.5px; line-height: 1.35; }
.bl-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.bl-units { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 12px; }
.bl-units a { font-size: 13px; padding: 3px 10px; border-radius: 999px; background: #dff6e7; color: var(--ink); border: 0;
  text-decoration: none; font-weight: 600; }  /* soft tags: the card's ink border is the one outline */
.bl-units a:hover { text-decoration: underline; }
.bl-cite { font-size: .72em; line-height: 0; margin-left: 1px; } .bl-cite a { text-decoration: none; font-weight: 650; }
.bl-ours { display: inline-block; font-size: 13px; font-weight: 650; line-height: 1.5; color: var(--ink); background: #fff3c4; border: 1.5px solid var(--ink); border-radius: 999px;
  padding: 0 8px; margin-left: 2px; text-decoration: none; }
.bl-course { padding: 14px 18px; margin: 22px 0; box-shadow: 4px 4px 0 #ffe7a3, 4px 4px 0 var(--pw) var(--ink); }
.bl-course > small { background: var(--rose); }
article .bl-course blockquote { margin: 0 0 8px; padding: 0; border: 0; color: var(--ink); font-size: 18px; font-weight: 650; line-height: 1.4; }
.bl-refs ol { padding-left: 26px; } .bl-refs li { margin: 8px 0; scroll-margin-top: 76px; } .bl-refs .bl-src { display: block; }
.bl-refs ul { padding-left: 20px; }
.bl-refs li:target { background: #fff3c4; border-radius: 8px; padding: 4px 8px; margin-left: -8px; outline: 2px solid var(--ink); }
.bl-back { display: inline-block; margin-left: 8px; font-size: 13px; font-weight: 650; }
.bl-refs .bl-src a { white-space: nowrap; }
@media (max-width: 560px) { .bl-refs .bl-src a:not(.bl-arch) { white-space: normal; overflow-wrap: anywhere; } }  /* a long run path is wider than a phone; archived copy stays whole */
.bl-post article { position: relative; }  /* a card opens in place: its top and left are from here */
/* the card is slim: a thin line, a soft shadow and a small point at the number it came from (the owner, 2026-12-10, R12) */
.bl-card { position: absolute; z-index: 30; box-sizing: border-box; padding: 12px 14px 11px; background: #fff; border: 1px solid var(--line); border-radius: 10px;
  box-shadow: 0 10px 28px rgba(31, 31, 39, .13), 0 1px 3px rgba(31, 31, 39, .08); font-size: 14px; line-height: 1.45; text-indent: 0; text-align: left; white-space: normal; }
.bl-card::before { content: ""; position: absolute; top: -6px; left: var(--caret, 18px); width: 10px; height: 10px; background: #fff;
  border-left: 1px solid var(--line); border-top: 1px solid var(--line); transform: rotate(45deg); }
.bl-card p { margin: 0 0 6px; } .bl-card p:last-child { margin: 0; }
.bl-card .bl-k { font-size: 12.5px; color: var(--muted); margin-bottom: 4px; } .bl-card .bl-k b { color: var(--ink); }
.bl-card .bl-t { font-weight: 600; line-height: 1.4; margin-bottom: 8px; }
.bl-card .bl-src { display: inline; color: inherit; }
.bl-card .bl-go { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 6px; margin: 0; font-size: 13.5px; }
.bl-card .bl-go a { font-weight: 600; }
.bl-card .bl-go .bl-ref-jump { margin-left: auto; font-weight: 500; color: var(--muted); }
a.bl-file { color: inherit; text-decoration: underline dotted 1.5px; text-underline-offset: 3px; }
a.bl-file::after { content: " ↗"; font-size: 12px; }
.vz-pills { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 8px; }
.vz-pill { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; min-height: 32px; box-sizing: border-box; border: 1.5px solid var(--ink); border-radius: 999px;
  font: 650 13px/1 system-ui, sans-serif; color: var(--ink); background: #fff; text-decoration: none; cursor: pointer; }
.vz-pill[hidden] { display: none; }
.vz-pill[aria-pressed="true"] { background: #e6f4ef; } .vz-pill[aria-pressed="true"]::before { content: "✓"; }
.vz-code .ln.on { background: rgba(52, 211, 153, .22); } .vz-code .ln.on::before { color: #b6f0d6; font-weight: 650; }
.vz-parts { list-style: none; padding: 0; margin: 10px 0 0; display: grid; gap: 4px; font-size: 14px; }
.vz-parts li { margin: 0; }
.vz-parts b { display: inline-block; min-width: 38px; font: 650 12px/1.6 ui-monospace, monospace; background: #e6f4ef; color: #0f5a4a; border-radius: 6px; text-align: center; margin-right: 6px; }
.vz-bare .vz-parts { display: none; } .vz-bare .vz-code .ln.on { background: none; } .vz-bare .vz-code .ln.on::before { color: #8f8a9c; font-weight: 400; }
.bl-arch { white-space: nowrap; }  /* "archived copy" never breaks across two lines */
.bl-try .bl-units { padding-top: 0; margin-top: 12px; }
.bl-foot { border-top: var(--pw) solid var(--ink); background: #fffdf8; color: var(--muted); font-size: 14px; text-align: center;
  padding: 24px 20px calc(28px + env(safe-area-inset-bottom, 0px)); }
.bl-foot nav { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 22px; margin: 0 0 10px; font-size: 15px; }
.bl-foot nav a { color: var(--ink); text-decoration: none; display: inline-flex; align-items: center; min-height: 32px; }
.bl-foot nav a:hover { color: var(--brand); text-decoration: underline; }
.bl-foot .bl-ghl { justify-content: center; min-width: 32px; } .bl-foot .vz-gitmark { width: 20px; height: 20px; }  /* the GitHub mark alone, named for screen readers (the owner, 2026-12-20) */
.bl-foot p { margin: 0 auto; max-width: 720px; }
/* Pictures in a post (FIG, figure_html): plain HTML and CSS, so the words stay text on a phone and to a crawler */
.vz-fig { margin: 24px 0 28px; padding: 16px 18px 14px; }
/* a fold is a quiet row: words the size of the text, a small chevron, and what opens there in grey (the owner, 2026-12-10, F12) */
.vz-fold { margin: 20px 0 24px; border: 1px solid var(--line); border-radius: 10px; background: rgba(255, 255, 255, .6); }
.vz-fold > summary { cursor: pointer; list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 2px 10px; padding: 11px 14px;
  font-size: 15px; font-weight: 600; color: var(--ink); border-radius: 10px; }
.vz-fold > summary::-webkit-details-marker { display: none; }
.vz-fold > summary::before { content: ""; flex: none; width: 6px; height: 6px; margin-right: 2px; border-right: 2px solid var(--brand);
  border-bottom: 2px solid var(--brand); transform: rotate(-45deg); }
.vz-fold[open] > summary::before { transform: rotate(45deg); }
.vz-fold > summary::after { content: attr(data-note); margin-left: auto; font-size: 13px; font-weight: 500; color: var(--muted); }
.vz-fold > summary:hover { background: rgba(13, 124, 109, .05); }
.vz-fold[open] > summary { border-bottom: 1px solid var(--line); border-radius: 10px 10px 0 0; }
.vz-fold > .vz-fig { margin: 0; border: 0; border-radius: 0 0 10px 10px; }
@media (max-width: 560px) { .vz-fold > summary::after { flex-basis: 100%; margin-left: 18px; } }
@media (prefers-reduced-motion: no-preference) { .vz-fold > summary::before { transition: transform .15s; } }
.vz-fig figcaption { color: var(--muted); font-size: 14.5px; line-height: 1.5; margin-top: 12px; }
.vz-fig figcaption b, .vz-fig figcaption strong { color: var(--ink); }
.vz-title { font-size: 17px; line-height: 1.35; margin: 0 0 12px; display: flex; align-items: center; gap: 10px; }
.vz-face { width: 44px; height: 44px; flex: none; }  /* a paper face beside the title (face:); Penny's is her own avatar */
.vz-src { display: block; font-size: 13px; color: var(--muted); margin-top: 6px; }
/* code (kind: code): the real lines, numbered as in the file, comments in their own color; it scrolls, the page doesn't */
.vz-code { margin: 0; padding: 12px 0; font-size: 13.5px; line-height: 1.55; border-radius: 10px; box-shadow: none; border: var(--pw2) solid var(--ink); }
.vz-code code { display: block; }
/* every line wraps, and its wrapped part hangs under its own indent, two spaces in (--i: the line's leading spaces), so
   a long key line never hides its end off the box's edge; a prompt's prose hangs flush under its text */
.vz-code .ln { display: block; min-height: 1.55em; padding-right: 16px; white-space: pre-wrap; overflow-wrap: anywhere;
  --h: calc(4.5em + (var(--i, 0) + 2) * 1ch); padding-left: var(--h); text-indent: calc(-1 * var(--h)); }
.vz-code .ln::before { content: attr(data-n); display: inline-block; width: 3.4em; padding-right: 1.1em; text-align: right; text-indent: 0; color: #8f8a9c; user-select: none; }
.vz-code .cm { color: var(--mint); }
.vz-code .fold { background: #2c2b36; }
.vz-code:is([data-lang="markdown"], [data-lang="text"]) .ln { --h: calc(4.5em + var(--i, 0) * 1ch); }
@media (max-width: 600px) { .vz-code { font-size: 12px; } .vz-code .ln::before { width: 2.6em; padding-right: .8em; }
  .vz-code .ln { --h: calc(3.4em + (var(--i, 0) + 2) * 1ch); } .vz-code:is([data-lang="markdown"], [data-lang="text"]) .ln { --h: calc(3.4em + var(--i, 0) * 1ch); } }
.vz-fbar { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; padding: 7px 12px; font-size: 13.5px; color: var(--muted);
  border: var(--pw2) solid var(--ink); border-bottom: 0; border-radius: 10px 10px 0 0; background: var(--card, #fff); }
.vz-fbar > span { flex: 1 1 14em; min-width: 0; overflow-wrap: anywhere; }
.vz-fbar b { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; color: var(--ink); }
.vz-fbar a { font-weight: 650; white-space: nowrap; display: inline-flex; align-items: center; gap: .35em; }
.vz-gitmark { width: 1.1em; height: 1.1em; flex: none; fill: currentColor; }
.vz-fbar + .vz-code { border-radius: 0 0 10px 10px; }
.vz-fbar + .bl-table { margin-top: 0; border: var(--pw2) solid var(--ink); border-radius: 0 0 10px 10px; }
.vz-gh { display: block; width: fit-content; font-size: 13.5px; margin-top: 6px; }
.vz-gh code { font-size: 12.5px; }
/* a real screenshot (kind: shot): the page itself, in an ink frame, a link to it */
.vz-shot { display: block; border: var(--pw2) solid var(--ink); border-radius: 10px; overflow: hidden; line-height: 0; background: #fff; }
.vz-shot img { display: block; width: 100%; height: auto; }
/* a primary source's own screenshots (kind: source): side by side on a laptop, one above the other on a phone */
.vz-source { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 12px; align-items: start; }
.vz-source a { display: block; border: var(--pw2) solid var(--ink); border-radius: 10px; overflow: hidden; line-height: 0; background: #fff; }
.vz-source img { display: block; width: 100%; height: auto; }
@media (max-width: 600px) { .vz-source { grid-template-columns: minmax(0, 1fr); } }
.vz-is-source .vz-source { max-width: 600px; }  /* a post's own screenshot, at the size it shows on its site */
/* a checklist (kind: checklist): boxes a reader can tick as they go; nothing is saved */
.vz-check { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
article .vz-check li { max-width: none; margin: 0; }
.vz-check label { display: flex; gap: 12px; align-items: flex-start; padding: 10px 12px; border: var(--pw2) solid var(--ink); border-radius: 10px; cursor: pointer; line-height: 1.5; }
.vz-check input { flex: none; width: 22px; height: 22px; margin: 1px 0 0; accent-color: var(--brand); }
.vz-check label:has(input:checked) { background: #eefbf2; }
.vz-check label:has(input:checked) b { text-decoration: line-through; text-decoration-thickness: 2px; }
/* an excerpt from the primary document (kind: quote) */
article .vz-quote { margin: 0; padding: 4px 0 4px 18px; border-left: 5px solid var(--sun); color: var(--ink); font-size: 18px; line-height: 1.55; }
.vz-quote p { margin: 0; max-width: none; }
.vz-src .bl-ours { font-size: 12px; }
.vz-paths { display: grid; gap: 10px; }  /* the two-paths figure: one start, two lanes of three boxes */
.vz-start { text-align: center; border: 1.5px solid var(--ink); border-radius: 10px; padding: 8px 10px; background: #ffe7a3; font-size: 14.5px; }
.vz-lane { display: grid; grid-template-columns: 110px 1fr 24px 1fr 24px 1fr; align-items: center; gap: 6px; }
.vz-lane > b { font-family: var(--round); font-size: 14px; }
.vz-lane > div { border: 1.5px solid var(--ink); border-radius: 10px; padding: 8px 10px; background: var(--card); font-size: 14px; line-height: 1.4; height: 100%; box-sizing: border-box; }
.vz-lane > .vz-end { font-weight: 650; background: #e6f4ef; }
.vz-lane > span { text-align: center; font-weight: 700; }
@media (max-width: 600px) { .vz-lane { grid-template-columns: 1fr; gap: 4px; } .vz-lane > b { margin-top: 6px; } .vz-lane > span { transform: rotate(90deg); line-height: 1; justify-self: center; } }
/* justify-self: a full-width arrow turned on its end stood 300 points tall over the boxes above and below it (UAT row 696) */
.vz-row { margin: 0 0 12px; }
.vz-row > small { display: block; font-size: 13.5px; color: var(--muted); margin-bottom: 4px; }
.vz-track { display: flex; gap: 3px; }
.vz-seg { flex: var(--w) 1 0; min-width: 0; border-radius: 6px; padding: 6px 7px; font-size: 12.5px; line-height: 1.25; overflow-wrap: break-word; hyphens: manual; }
.vz-hit { background: #bfeee5; border: var(--pw2) solid var(--ink); color: #0b4f4a; font-weight: 600; }
.vz-miss { background: #fff; border: var(--pw2) dashed var(--ink); color: var(--ink); }
.vz-stop { position: relative; }
.vz-stop::before { content: ""; position: absolute; left: -4px; top: -6px; bottom: -6px; width: 3px; background: #b42318; border-radius: 2px; }
.vz-note { font-size: 13px; color: #b42318; font-weight: 650; margin-top: 4px; }
.vz-legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: var(--muted); margin: 2px 0 0; }
.vz-legend i { display: inline-block; width: 14px; height: 11px; border-radius: 3px; vertical-align: -1px; margin-right: 5px; }
.vz-bars { display: grid; grid-template-columns: fit-content(40%) minmax(0, 1fr) auto; gap: 8px 10px; align-items: center; font-size: 14.5px; line-height: 1.3; }
@media (max-width: 600px) {  /* a phone: each label on its own line, so the bar keeps the width */
  .vz-bars { grid-template-columns: minmax(0, 1fr) auto; gap: 2px 10px; }
  .vz-bars > span { grid-column: 1 / -1; margin-top: 6px; }
}
.vz-bars .vz-bar { height: 14px; border-radius: 999px; background: var(--brand); width: max(3px, var(--v)); }
.vz-bars .vz-bar.vz-zero { width: 0; }  /* a zero draws nothing; any other value at least a stub */
.vz-bars .vz-track2 { position: relative; border: var(--pw2) solid var(--ink); border-radius: 999px; background: var(--card); padding: 2px; }
/* gap: the space between the lowest bar and the highest, shaded on the lowest bar's track, with a sticker under it */
.vz-gap { position: absolute; top: 2px; bottom: 2px; left: calc(2px + (100% - 4px) * var(--a)); width: calc((100% - 4px) * (var(--b) - var(--a)));
  border-radius: 0 999px 999px 0; border: 2px dashed var(--ink); border-left: 0;
  background: repeating-linear-gradient(135deg, var(--sun) 0 5px, #fff3c4 5px 10px); }
.vz-gap b { position: absolute; top: calc(100% + 9px); left: -6px; transform: rotate(-2deg); z-index: 1; white-space: nowrap;
  font-family: var(--round); font-weight: 700; font-size: 13.5px; line-height: 1.4; color: var(--ink); background: var(--sun);
  border: var(--pw2) solid var(--ink); border-radius: 999px; padding: 2px 10px; box-shadow: var(--sd2); }
.vz-gap-r b { left: auto; right: -6px; }  /* a gap on the right half: the sticker ends where the gap does */
.vz-is-bars:has(.vz-gap) figcaption { margin-top: 38px; }
.vz-bars b { font-variant-numeric: tabular-nums; white-space: nowrap; }
.vz-cols { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 6px; align-items: end; height: 170px;
  border-bottom: var(--pw2) solid var(--ink); padding-top: 20px; }
.vz-cols div { position: relative; height: var(--v); min-height: 3px; background: #bfeee5; border: var(--pw2) solid var(--ink); border-bottom: 0; border-radius: 6px 6px 0 0; }
.vz-cols div.on { background: var(--brand); }
.vz-cols span { position: absolute; top: -20px; left: -6px; right: -6px; text-align: center; font-size: 13px; font-weight: 700; color: var(--ink);
  white-space: nowrap; font-variant-numeric: tabular-nums; }
.vz-ks { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 6px; text-align: center; font-size: 12.5px;
  line-height: 1.3; color: var(--muted); margin-top: 4px; }
.vz-steps { list-style: none; margin: 0; padding: 0; counter-reset: vz; display: grid; gap: 18px; }
.vz-steps li { counter-increment: vz; position: relative; background: var(--card); border: var(--pw2) solid var(--ink); border-radius: 12px; box-shadow: var(--sd2);
  padding: 9px 12px 9px 48px; font-size: 14.5px; line-height: 1.4; max-width: none; }
.vz-steps li::before { content: counter(vz); position: absolute; left: 10px; top: 9px; box-sizing: border-box; width: 26px; height: 26px; border-radius: 50%;
  background: var(--sun); color: var(--ink); border: var(--pw2) solid var(--ink); font-family: var(--round); font-size: 12.5px; font-weight: 700;
  line-height: 1; display: grid; place-items: center; }
/* the arrow sits in the middle of the gap, clear of the card above and its shadow */
.vz-steps li + li::after { content: "↓"; position: absolute; left: 18px; top: -19px; color: var(--ink); font-size: 17px; font-weight: 800; line-height: 1; }
.vz-steps b { display: block; color: var(--ink); } .vz-steps span { color: var(--muted); }
.vz-steps li[data-color] { border-top-width: 9px; } .vz-steps li[data-color="green"] { border-top-color: #22c55e; }
.vz-steps li[data-color="blue"] { border-top-color: #3b82f6; } .vz-steps li[data-color="red"] { border-top-color: #ef4444; }
.vz-steps li[data-color="red"] > b { color: #c81e1e; }
.vz-steps.vz-h { grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); grid-auto-flow: column; gap: 26px; }
.vz-steps.vz-h li { padding: 38px 10px 10px; }
.vz-steps.vz-h li::before { left: 10px; top: 9px; }
.vz-steps.vz-h li + li::after { content: "→"; left: -23px; top: 12px; }
.vz-chat { display: grid; gap: 8px; font-size: 14.5px; line-height: 1.45; }
.vz-msg { max-width: 82%; border-radius: 12px; padding: 7px 12px 8px; border: var(--pw2) solid var(--ink); }
.vz-msg small { display: block; font-size: 12px; font-weight: 700; color: var(--muted); }
.vz-msg p { margin: 0; }
.vz-c { justify-self: end; background: var(--card); border-bottom-right-radius: 4px; }
.vz-a { justify-self: start; background: var(--brand-soft); border-bottom-left-radius: 4px; }
.vz-a small { color: var(--brand); }
.vz-t { justify-self: start; font-size: 12.5px; color: var(--muted); padding-left: 12px; border-left: 2px dashed var(--ink); overflow-wrap: anywhere; }
.vz-t code { background: none; padding: 0; font-size: 12.5px; }
.vz-compare { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 14.5px; line-height: 1.45; }
.vz-side { border-radius: 12px; padding: 10px 14px; border: var(--pw2) solid var(--ink); background: var(--card); box-shadow: var(--sd2); }
.vz-side ul { margin: 6px 0 0; padding-left: 18px; } .vz-side li { margin: 3px 0; }
.vz-bad { border-style: dashed; box-shadow: none; } .vz-bad > b { color: #9b2c1f; }
.vz-good { background: #bfeee5; } .vz-good > b { color: #0b4f4a; }
/* compare rows ({label, text}): each side spans its date, head and rows, so a row lines up with the other side's */
.vz-rows .vz-side { display: grid; grid-template-rows: subgrid; grid-row: span var(--n); row-gap: 0; align-content: start; }
.vz-rows .vz-side ul { display: contents; }
.vz-rows .vz-side > b { font-family: var(--round); font-size: 17px; line-height: 1.3; padding-bottom: 6px; }
.vz-date { justify-self: start; font-size: 12px; font-weight: 650; color: var(--ink); background: var(--sun);
  border: 1.5px solid var(--ink); border-radius: 999px; padding: 0 9px; margin-bottom: 6px; }
.vz-cell { list-style: none; margin: 0; padding: 7px 0; border-top: 1.5px dashed var(--line); }
.vz-cell small { display: block; font-size: 12px; font-weight: 650; color: var(--muted); }
.vz-cell span { display: block; }
.vz-cell:last-child { font-weight: 650; }
/* a pull quote (> [!pull]): the post's own line, bold, on a brand rule at the left (BLOG_SOP R14) */
article .vz-pull { margin: 25px 0 30px; border-left: 4px solid var(--brand); padding: 5px 0 5px 19px; font-weight: 740;
  font-size: 1.19rem; line-height: 1.5; letter-spacing: -.015em; color: var(--ink); }
/* the post's drawn picture under the byline (hero:, BLOG_SOP P11) */
.bl-hero { margin: 0 0 30px; background: #f1eee2;
  border: 1.5px solid #35423c; border-radius: 18px; box-shadow: 0 4px 0 #243631; overflow: hidden; }
.bl-hero > img { display: block; width: 100%; height: auto; }
/* a hero's word tags (BLOG_SOP P12): text over the print, each with a dotted line to its object; the post only */
.bl-hero:has(.bl-tag) { position: relative; }
.bl-hero .bl-tag-lines { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
.bl-hero .bl-tag-lines line { stroke: #243631; stroke-width: 1.5; stroke-dasharray: 3 3; vector-effect: non-scaling-stroke; }
.bl-hero .bl-tag-dot { position: absolute; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%; background: #243631; }
.bl-hero .bl-tag { position: absolute; background: #fffdf5; color: var(--ink); border: 1.5px solid #243631; border-radius: 7px;
  box-shadow: 2px 2px 0 #243631; font-size: 12px; line-height: 1.2; padding: 4px 8px; white-space: nowrap; }
.bl-hero .bl-tag b { display: block; font-size: 13px; font-weight: 700; color: var(--brand); }
/* where a guardrail lives: three layers, ask, hold and prove */
.vz-layers { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; font-size: 14px; line-height: 1.42; }
/* each box spans four shared rows, so the three "In Penny" lines start on one line */
.vz-layer { border: var(--pw2) solid var(--ink); border-radius: 12px; padding: 10px 13px 12px; background: var(--card); box-shadow: var(--sd2); display: grid; grid-row: span 4; grid-template-rows: subgrid; row-gap: 6px; }
.vz-layer > small { justify-self: start; font-family: var(--round); font-weight: 700; font-size: 12.5px; border: 1.5px solid var(--ink); border-radius: 999px; padding: 0 9px; background: var(--code); }
.vz-layer > b { font-family: var(--round); font-size: 17px; line-height: 1.25; }
.vz-layer > p { margin: 0; max-width: none; }
.vz-layer > p.vz-in { font-size: 13px; color: var(--muted); border-top: 1.5px dashed var(--line); padding-top: 6px; }
.vz-layer > p.vz-in i { font-style: normal; font-weight: 650; color: var(--ink); }
.vz-layer.vz-hold { background: #bfeee5; } .vz-layer.vz-hold > small { background: var(--mint); }
.vz-layer.vz-ask > small { background: var(--sun); } .vz-layer.vz-prove > small { background: var(--brand-soft); }
.vz-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 0 0 26px; }
.vz-cards div { padding: 12px 14px; font-size: 14.5px; line-height: 1.4; color: var(--muted); }
.vz-cards b { display: block; font-size: 28px; line-height: 1.1; color: var(--brand); margin-bottom: 4px; font-variant-numeric: tabular-nums; }
.vz-toc { font-size: 15px; margin: 0 0 24px; }
.vz-toc h2, .vz-toc summary { font-size: 13px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin: 0 0 6px; font-weight: 700; }
.vz-toc ol { margin: 0; padding-left: 22px; } .vz-toc li { margin: 4px 0; line-height: 1.35; }
.vz-toc-in { display: none; } .vz-toc-in .vz-toc-own, .vz-where .vz-toc-own { list-style: none; padding-left: 0; }
details.vz-toc { padding: 10px 14px; }
details.vz-toc summary { margin: 0; cursor: pointer; min-height: 28px; display: flex; align-items: center; list-style: none; }
details.vz-toc summary::-webkit-details-marker { display: none; }
details.vz-toc summary::after { content: "▾"; margin-left: auto; font-size: 16px; color: var(--brand); }
details.vz-toc[open] summary { margin-bottom: 6px; } details.vz-toc[open] summary::after { content: "▴"; }
.vz-src i { font-style: normal; white-space: nowrap; }
/* Reading aids (the "reading aids" section below): answer-first bold, asides, glossary popovers, # links, the
   progress bar, "where am I" and a figure's slider */
.vz-lead { font-weight: 700; }
.vz-aside { margin: 20px 0; padding: 12px 18px; background: var(--brand-soft); }
.vz-aside p { margin: 0; }
.vz-more summary { cursor: pointer; min-height: 28px; display: flex; align-items: center; list-style: none; }
.vz-more summary::-webkit-details-marker { display: none; }
.vz-more summary::after { content: "▾"; margin-left: auto; font-size: 16px; color: var(--brand); }
.vz-more[open] summary { margin-bottom: 6px; } .vz-more[open] summary::after { content: "▴"; }
.vz-term { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: help;
  text-decoration: underline dotted var(--brand) 2px; text-underline-offset: 3px; }
.vz-term:hover, .vz-term:focus-visible { color: var(--brand); }
.vz-pop { max-width: min(20rem, calc(100vw - 32px)); margin: auto; padding: 12px 14px; background: var(--card); color: var(--ink);
  border: var(--pw2) solid var(--ink); border-radius: 12px; box-shadow: var(--sd); font-size: 14.5px; line-height: 1.5; }
.vz-pop b { display: block; } .vz-pop a { display: inline-block; margin-top: 4px; font-size: 13.5px; }
.vz-course .vz-k { display: block; margin-bottom: 4px; font-size: 12.5px; color: var(--muted); } .vz-course .vz-k b { display: inline; color: var(--ink); }
.vz-course .vz-go { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; margin-top: 8px; font-size: 13.5px; color: var(--muted); }
.vz-course .vz-go a { margin: 0; font-weight: 650; }
@supports (anchor-name: --a) {  /* under the word, flipped if it would leave the screen; else the browser centres it. Fixed,
     not absolute: an absolute card checks the page's top screenful, so far down a page it never flipped (2026-12-14) */
  .vz-pop { position: fixed; inset: auto; top: anchor(bottom); left: anchor(left); margin: 6px 0 0;
    position-try-fallbacks: flip-inline, flip-block; width: min(20rem, calc(100vw - 32px)); }
  @media (max-width: 600px) {  /* a phone has no room to flip: the box spans the screen, 16px in, under the word */
    .vz-pop { position: fixed; left: 16px; right: 16px; width: auto; max-width: none; position-try-fallbacks: flip-block; }
  }
}
article h2 { scroll-margin-top: 76px; }
.vz-nb { white-space: nowrap; }
.vz-hash { margin-left: 8px; color: var(--muted); opacity: .5; text-decoration: none; font-weight: 400; }
.vz-hash:hover, .vz-hash:focus-visible { opacity: 1; color: var(--brand); }
.vz-prog { position: absolute; left: 0; right: 0; bottom: -2px; height: 3px; background: var(--brand); transform-origin: 0 50%;
  transform: scaleX(var(--p, 0)); pointer-events: none; }
@supports (animation-timeline: scroll()) {
  .vz-prog { animation: vz-grow linear both; animation-timeline: scroll(root); }
  @keyframes vz-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
}
.vz-here { display: none; }
.vz-where { margin: 0; inset: auto 16px auto 16px; top: 100px; max-height: calc(100vh - 140px); overflow-y: auto; padding: 12px 16px;
  background: var(--card); color: var(--ink); border: var(--pw) solid var(--ink); border-radius: 14px; box-shadow: var(--sd); font-size: 15px; }
.vz-where h2 { font-size: 13px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin: 0 0 6px; }
.vz-where ol { margin: 0; padding-left: 22px; } .vz-where li { margin: 6px 0; line-height: 1.35; }
.vz-where a[aria-current] { color: var(--ink); font-weight: 700; text-decoration: none; }
@media (max-width: 900px) {
  .vz-here:not([hidden]) { display: flex; align-items: center; gap: 8px; width: 100%; min-height: 40px; padding: 0 16px; margin: 0;
    border: 0; border-top: 1.5px solid var(--line); background: none; font: inherit; font-size: 14px; color: var(--ink); text-align: left; cursor: pointer; }
  .vz-here small { color: var(--muted); font-size: 13px; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .vz-here span { flex: 1; min-width: 0; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .vz-here i { font-style: normal; color: var(--brand); white-space: nowrap; font-size: 13px; }
  .vz-here i::after { content: " ▾"; }
  article h2, .bl-refs li { scroll-margin-top: 112px; }  /* under the sticky where-am-I bar, not behind it */
}
.vz-try { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin: -4px 0 14px; padding: 8px 12px; border-radius: 12px;
  background: #fff3c4; border: var(--pw2) dashed var(--ink); font-size: 14.5px; }
.vz-try[hidden] { display: none; }
.vz-try label { font-weight: 650; }
.vz-try input { flex: 1 1 140px; min-height: 32px; accent-color: var(--brand); }
.vz-try output { font-weight: 700; font-variant-numeric: tabular-nums; min-width: 3.5ch; }
.vz-try p { flex-basis: 100%; margin: 0; color: var(--muted); font-size: 14px; }
.vz-try p:empty { display: none; }
.vz-ring { position: absolute; pointer-events: none; overflow: visible; fill: none; stroke: #c2410c; stroke-width: 2.2; stroke-linecap: round; }
.vz-ring path { vector-effect: non-scaling-stroke; }
.vz-cols .vz-ring { top: -30px; left: -12px; width: calc(100% + 24px); height: 34px; }
.vz-ringed { position: relative; }
.vz-ringed .vz-ring { top: -7px; left: -10px; width: calc(100% + 20px); height: calc(100% + 14px); }
@media (min-width: 901px) { .bl-side { max-height: calc(100vh - 100px); overflow-y: auto; scrollbar-width: thin; } }
@media (max-width: 900px) {
  .vz-toc-in { display: block; } .vz-toc-side { display: none; }
  .bl-post { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .bl-side { display: none; }  /* On this page folds under the top, and the end card opens the unit */
}
@media (max-width: 700px) {
  .bl-feature, .bl-feature:has(img) { grid-template-columns: 1fr; } .bl-feature img { order: -1; } .bl-feature b { font-size: 21px; }
  .bl-grid { grid-template-columns: 1fr; }
  .bl-ulist { columns: 1; }
}
@media (max-width: 560px) {
  body { font-size: 16.5px; }
  .vz-fig { padding: 14px 12px 12px; }
  .vz-seg { font-size: 11.5px; padding: 5px 5px; }
  /* one row per number, and every label starts where the widest number ends: the number never wraps or runs into its label */
  .vz-cards { grid-template-columns: max-content minmax(0, 1fr); gap: 8px 12px; }
  .vz-cards div { grid-column: 1 / -1; display: grid; grid-template-columns: subgrid; align-items: center; }
  .vz-cards b { font-size: 24px; margin: 0; white-space: nowrap; }
  .vz-compare { grid-template-columns: 1fr; }
  .vz-layers { grid-template-columns: 1fr; }
  article .vz-pull { font-size: 1.12rem; }
  .bl-hero { margin-bottom: 25px; }
  .bl-hero .bl-tag { font-size: 11px; padding: 2px 6px; border-radius: 5px; box-shadow: 1.5px 1.5px 0 #243631; }
  .bl-hero .bl-tag b { font-size: 11.5px; }
  .bl-hero .bl-tag i { display: none; }
  .bl-dek { font-size: 1.08rem; }
  article h2[data-kick]::before { font-size: 10px; letter-spacing: .08em; }
  .vz-msg { max-width: 92%; }
  .vz-steps.vz-h { grid-auto-flow: row; grid-template-columns: 1fr; gap: 18px; }
  .vz-steps.vz-h li { padding: 9px 12px 9px 48px; } .vz-steps.vz-h li::before { left: 10px; top: 9px; }
  .vz-steps.vz-h li + li::after { content: "↓"; left: 18px; top: -19px; } .vz-steps.vz-h li[data-color] + li::after { top: -26px; }
  .bl-top { gap: 12px; padding: 0 16px; } .bl-top nav { display: none; }
  /* the blog's front page keeps its links on a phone, as a short row under the logo; a post's bar has its On this page
     line there instead, and its foot has the links */
  .bl-hub .bl-top { flex-wrap: wrap; row-gap: 0; }
  .bl-hub .bl-top nav { display: flex; order: 3; flex: 1 0 100%; gap: 22px; font-size: 14px; margin-top: -6px; padding-bottom: 6px; }
  .bl-hub .bl-top nav a { display: inline-flex; align-items: center; min-height: 32px; }
  .bl-hub ~ main .bl-track { scroll-margin-top: 108px; }
  .bl-grid b { font-size: 17px; }
  .bl-grid .bl-stat em { font-size: 22px; }
  .bl-btn { min-height: 44px; padding: 0 16px; font-size: 15px; }  /* 44: the hub's Start the free course sits by the logo */
  .bl-wrap { padding: 18px 16px 48px; }
  article h2 { font-size: 23px; }
  article th, article td { padding: 10px 8px; }  /* a table that stays a grid keeps room for its words */
  /* a table of 3 or 4 columns turns into one card per row, each answer under its column's name (BLOG_SOP R5) */
  .bl-stack thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  .bl-stack table, .bl-stack tbody, .bl-stack tr, .bl-stack td { display: block; width: auto; min-width: 0; }
  .bl-stack tr { padding: 14px 14px 12px; border-top: 1px solid var(--line); }
  .bl-stack tbody tr:first-child { border-top: 0; }
  .bl-stack td, .bl-stack tbody td:first-child { width: auto; border: 0; padding: 0; margin: 0 0 8px; }
  .bl-stack tbody td:first-child { font-size: 16px; margin-bottom: 10px; }
  .bl-stack td:last-child { margin-bottom: 0; }
  .bl-stack td[data-k]::before { content: attr(data-k); display: table; margin-bottom: 3px; }
  .bl-stack td[data-k]:not([class])::before { border: 0; padding: 0; font-size: 12px; color: var(--muted); letter-spacing: .06em; text-transform: uppercase; }
}
/* The bar's button gets shorter on a narrow phone, as the home page's does, so logo and button fit without a sideways
   scroll: "Start the course" at 390, "Start" under 390 (its aria-label keeps the whole name) */
@media (max-width: 400px) { .bl-top .bl-btn .bl-free { display: none; } }
@media (max-width: 389px) { .bl-top .bl-btn .bl-rest { display: none; } }  /* 389: room for the fold chevron */
/* The same cross-fade as the app's pages on a phone (web/style.css), so a link from the landing page into the blog
   finishes its transition instead of aborting it. */
@media (max-width: 860px) and (prefers-reduced-motion: no-preference) {
  @view-transition { navigation: auto; }
  ::view-transition-old(root), ::view-transition-new(root) { animation-duration: .18s; }
}
"""


HERO_LINES = ("Build it.", "Break it.", "Pass the evals.")  # the home page's hero, as its h1 says (tests/test_blog.py)
HERO_LEDE = "Learn AI by building it."  # the start of the hero's lede


def og_card(p: dict | str | None) -> dict:
    """What a share picture shows: the file name, its title (the alt text says it too), and for a post its hero print.
    The home and blog cards are the hero's three lines. scripts/make_og.py draws it and stamps og_stamp into the JPEG,
    so tests/test_blog.py can tell a stale one."""
    if p is None or p == "home":  # the blog's own picture, and the course's: the home page, Learn, the glossary and About
        return {"name": "blog" if p is None else "home", "kind": "hero", "lines": HERO_LINES, "lede": HERO_LEDE,
                "title": " ".join(HERO_LINES), **({"chip": "Blog"} if p is None else {})}
    s = hero_srcs(p)
    return {"name": p["slug"], "kind": "post", "title": p["title"], "print": s[1].split("/static/art/", 1)[1] if s else ""}


def tool_card(key: str) -> dict:
    """A free tool's share picture, laid out as a post's: its print from /tools in the frame, its own line under it and
    a chip that says what it is ("Free game"), from workshop/free_tools.py CARDS."""
    from workshop import free_tools  # it imports this module, so not at the top
    title, chip = free_tools.CARDS[key]
    pic = stamp_art(f"/static/art/tools-{key}-hero.webp").split("/static/art/", 1)[1]
    return {"name": f"tool-{key}", "kind": "post", "title": title, "chip": chip, "print": pic}


# Words a page writes into its HTML for crawlers and AI agents that run no script, hidden once the head marks the page
# `js` (as server.SSR does for the course's pages): the page's script then draws over them.
SSR = '<script>document.documentElement.classList.add("js")</script><style>.js .ssr{display:none}</style>'


def fill_ssr(body: str, fills: dict[str, str]) -> str:
    """Put each fill inside the element with that id, right after its opening tag, as class="ssr". A free tool's script
    sets the box's innerHTML, so what it draws replaces these words. An id that isn't there is skipped, and the tool's
    tests catch it."""
    for i, words in fills.items():
        m = re.search(rf'<(\w+)\b[^>]*\bid="{re.escape(i)}"[^>]*>', body)
        if m:
            tag = "span" if m.group(1) in ("p", "span", "b", "i", "h2", "h3") else "div"
            body = body[:m.end()] + f'<{tag} class="ssr">{words}</{tag}>' + body[m.end():]
    return body


def md_link(path: str) -> str:
    """The head's pointer to a page's Markdown copy, for agents (the posts', the units' and the free tools')."""
    return f'<link rel="alternate" type="text/markdown" href="{path}.md">\n'


# The hosted site has no git: scripts/deploy.py writes each file's last commit day here, in the copy it uploads.
FILE_DATES = ROOT / "file_dates.json"


@lru_cache(maxsize=1)
def baked_dates() -> dict[str, str] | None:
    """scripts/deploy.py's {path: day of its last commit}, or None where there's no such file (a checkout, a download)."""
    try:
        return json.loads(FILE_DATES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=64)
def changed_on(*paths: str) -> date | None:
    """The day any of these files (relative to the repo) last changed: the last commit that touched one; on the hosted
    site, the day deploy.py wrote down for it; in a download with no git, the newest file's date. The sitemap gives it
    as lastmod, and a free tool's page as its dateModified. Vercel stamps every file 2018-10-20, so the hosted site
    never falls back to a file's date: no date there beats a wrong one."""
    import subprocess
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", *paths], cwd=ROOT, capture_output=True,
                             text=True, timeout=5).stdout.strip()
        if out:
            return date.fromisoformat(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    baked = baked_dates()
    if baked is not None:
        days = [baked[p] for p in paths if p in baked]
        return date.fromisoformat(max(days)) if days else None
    times = [(ROOT / p).stat().st_mtime for p in paths if (ROOT / p).is_file()]
    return datetime.fromtimestamp(max(times), timezone.utc).date() if times else None


# What deploy.py dates: every file changed_on is asked about (the units' pages, the free tools, the glossary).
DATED = ("web/learn", "web/tools", "workshop", "GLOSSARY.md")


def file_dates(repo) -> dict[str, str]:
    """{path: day of the last commit that touched it} for the files under DATED, from one `git log` in `repo`."""
    import subprocess
    out = subprocess.run(["git", "log", "--format=%x00%cs", "--name-only", "--", *DATED], cwd=repo, capture_output=True,
                         encoding="utf-8", check=True).stdout
    days: dict[str, str] = {}
    for block in out.split("\0")[1:]:
        day, *names = block.strip().splitlines()
        for name in filter(None, map(str.strip, names)):
            days.setdefault(name, day)  # newest first, so the first day seen is the last change
    return days


def unit_changed(key: str) -> date | None:
    """A unit's last change: its page in web/learn/ (the unit 7 Agent page has none of its own there)."""
    return changed_on(f"web/learn/{key}.html")


def tool_changed(key: str, module: str) -> date | None:
    """A free tool's last change: its module in workshop/ and its files in web/tools/ (<key>.* and <key>_*)."""
    files = sorted(f.relative_to(ROOT).as_posix() for f in (ROOT / "web" / "tools").glob(f"{key}[._]*"))
    return changed_on(f"workshop/{module}", *files)


def modified(key: str, module: str) -> dict:
    """A free tool's dateModified, for its WebApplication data, when it has one."""
    d = tool_changed(key, module)
    return {"dateModified": d.isoformat()} if d else {}


def og_cards() -> list[dict]:
    """Every share picture scripts/make_og.py draws: the blog's, the course's, one per free tool and one per post."""
    from workshop import free_tools
    return ([og_card(None), og_card("home")] + [tool_card(t[-1]) for t in free_tools.TOOLS]
            + [og_card(p) for p in posts()])


def og_stamp(card: dict) -> str:
    """The site's name (a rename makes every picture stale), what else is on the card, and the title. A post's print
    carries its ?v= hash, so a redrawn print makes its card stale too."""
    extra = " / ".join(filter(None, [card.get("print"), card.get("chip"), card.get("lede")]))
    return f"{SITE_NAME} | {card['kind']} | {extra} | {card['title']}"


def _og_tags(card: dict, base: str) -> str:
    """og:image and twitter:image, when the picture has been drawn."""
    if not (OG / f"{card['name']}.jpg").is_file():
        return ""
    src, alt = f"{base}/static/og/{card['name']}.jpg", html.escape(f"{SITE_NAME}: {card['title']}")
    w, h = OG_SIZE
    return (f'<meta property="og:image" content="{src}"><meta property="og:image:width" content="{w}">'
            f'<meta property="og:image:height" content="{h}"><meta property="og:image:alt" content="{alt}">'
            f'<meta name="twitter:image" content="{src}"><meta name="twitter:image:alt" content="{alt}">')


def _head(title: str, description: str, canonical: str, *, kind: str = "website", extra: str = "", ld: str = "",
          image: str = "", telemetry: bool = True) -> str:
    t, d = html.escape(title), html.escape(description)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta property="og:site_name" content="{SITE_NAME}"><meta property="og:type" content="{kind}">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">{image}<meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">
<link rel="alternate" type="application/atom+xml" title="{SITE_NAME} blog" href="/blog/feed.xml">
{extra}{FAVICON}<style>{CSS}</style>{ld}{_telemetry() if telemetry else ""}</head>"""


def _telemetry() -> str:
    from agent import telemetry  # the hosted site's usage script (agent/telemetry.py); "" on a laptop
    return telemetry.tags()


def _tools_menu() -> str:
    """Each free tool by its short name, its tile and a line of what you do there, in one list (free_tools.MENU), for
    the box under Tools in the bar: where a pointer can hover (a laptop), pointing at it or tabbing to it shows them,
    and Tools still opens /tools. The tile's alt is empty: the name beside it, in the same link, says where it goes."""
    from workshop import free_tools  # it imports this module, so not at the top

    def item(path, name, line):
        pic = stamp_art(f"/static/art/tools-{path.rsplit('/', 1)[-1]}-thumb.webp")
        return (f'<a href="{path}"><img class="bl-dd-t" src="{pic}" alt="" width="36" height="36"><b>{html.escape(name)}</b>'
                f'<small>{html.escape(line)}</small></a>')
    return "".join(item(*i) for i in free_tools.MENU)


def _art_menu() -> str:
    """Each piece on the Art page (workshop/art.py) with its tile, a screenshot of it, and a line, for the box under Art."""
    from workshop import art  # it imports this module, so not at the top
    return "".join(f'<a href="{path}"><img class="bl-dd-t" src="{art.thumb(key)}" alt="" width="36" height="36"><b>{html.escape(name)}</b>'
                   f'<small>{html.escape(line)}</small></a>' for path, name, _, _, key, line in art.PIECES)


# The bar's fold (.bl-fold): set before the page paints, so a folded bar never flashes open on the next page.
FOLD_JS = """<script>(function(){var d=document.documentElement,k="bl-fold";try{if(localStorage.getItem(k)==="1")d.classList.add("bl-folded")}catch(e){}
function set(on){d.classList.toggle("bl-folded",on);try{on?localStorage.setItem(k,"1"):localStorage.removeItem(k)}catch(e){}
var b=document.querySelector(on?".bl-unfold":".bl-fold");if(b)b.focus({preventScroll:true})}
document.querySelector(".bl-fold").addEventListener("click",function(){set(true)});
document.querySelector(".bl-unfold").addEventListener("click",function(){set(false)})})()</script>"""


def _bar(active: str = "", extra: str = "", hub: bool = False) -> str:
    """The header bar; `extra` goes in it under the links (a post's progress bar and its "where am I" line). `hub` (the
    blog's front page) keeps the links on a phone, as a row of their own."""
    cur = ' aria-current="page"'
    return f"""<header class="bl-bar{' bl-hub' if hub else ''}"><div class="bl-top"><a class="bl-brand" href="/"><img src="/static/art/kai-paper.svg" alt="" width="28" height="28">{SITE_NAME}</a>
<nav aria-label="Site"><a href="/"{cur if active == "home" else ""}>Home</a><span class="bl-dd"><a href="/tools"{cur if active == "tools" else ""}>Tools</a><span class="bl-dd-menu">{_tools_menu()}</span></span><span class="bl-dd"><a href="/art"{cur if active == "art" else ""}>Art</a><span class="bl-dd-menu">{_art_menu()}</span></span><a href="/blog"{cur if active == "blog" else ""}>Blog</a><a href="/about"{cur if active == "about" else ""}>About me</a><a class="bl-gh" href="{REPO}" rel="noopener" aria-label="The course's code on GitHub" title="The course's code on GitHub">{GH_MARK}</a></nav>
<a class="bl-btn" href="/learn/plan" aria-label="Start the free course">Start<span class="bl-rest">&nbsp;the <span class="bl-free">free </span>course</span></a>
<button class="bl-fold" type="button" aria-label="Hide the top bar" title="Hide the top bar"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 10 8 5.5l4.5 4.5"/></svg></button></div>{extra}</header>
<button class="bl-unfold" type="button" aria-label="Show the top bar" title="Show the top bar"><img src="/static/art/kai-paper.svg" alt="" width="18" height="18">Menu<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 6 8 10.5 12.5 6"/></svg></button>{FOLD_JS}"""


# Who's who, in each .md copy (posts and units), which an AI assistant reads without the site around it. The pages
# don't show it: the owner cut it from under the byline (BLOG_SOP E14).
CAST = ('<p class="bl-cast"><a href="/units">Agent Classroom</a> is a free course where you build Penny, an AI support '
        'agent for Copper Pot, a made-up kitchen store. Riley, Maya, Sam and Jordan are its made-up customers.</p>')


CUSTOMER = re.compile(r"\b(?:Riley|Maya|Sam|Jordan)\b")


def names_a_customer(text: str) -> bool:
    """A post's .md copy says who's who only if it names one of the made-up customers: the bold Penny line says the rest
    (the owner, 2026-12-18, after the Before vs After: four posts named four customers they never mention)."""
    return bool(CUSTOMER.search(text))


def cast_text(base: str) -> str:
    """The who's-who line for the .md copy, which readers and AI assistants read without the page around it."""
    return re.sub(r"<[^>]+>", "", CAST.replace('<a href="/units">Agent Classroom</a>', f"[Agent Classroom]({base}/units)"))


REPO = "https://github.com/leofuxiaohui/agent-classroom"  # the course's code, open: a code figure links its lines
# The GitHub mark (16 by 16, in the text's colour), beside the word GitHub on a code figure's bar, as on the course's code
# boxes (web/learn/code.js) and the home page's bar (web/landing.html).
X_MARK = f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{next(p[3] for p in FIND_ME if p[0] == "X")}"/></svg>'  # the X logo, as on About me
GH_MARK = '<svg class="vz-gitmark" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/></svg>'
FOOT = (f'<footer class="bl-foot"><nav aria-label="Footer"><a href="/">Home</a><a href="/units">Course</a><a href="/tools">Tools</a><a href="/art">Art</a>'
        f'<a href="/about">About me</a><a class="bl-ghl" href="{REPO}" rel="noopener" aria-label="The course&#39;s code on GitHub" title="The course&#39;s code on GitHub">{GH_MARK}</a></nav><p>{COURSE_NAME} is {html.escape(SITE_LINE[0].lower() + SITE_LINE[1:])}</p></footer>')
# (the owner, 2026-12-20: no Glossary or RSS feed in the foot, and GitHub is its mark alone; the feed stays in each page's head)
# (the foot no longer says Copper Pot is made up, the owner 2026-12-14: the store's Demo store pill and Penny say so)


# ---- pictures in a post ------------------------------------------------------------------------------------------
# A post's `figures:` front matter holds its pictures, and a line `[fig: name]` in the body puts one there. They're
# plain HTML and CSS, so a crawler reads every label and the phone gets real text, not a shrunk image. `cards:` is
# the row of key numbers under the short answer. blog/README.md lists the kinds and their fields.
FIG = re.compile(r"^\[fig: ([\w-]+)\]$", re.M)
FIGURES = BLOG / "figures"  # a one-off picture that no kind fits: blog/figures/<name>.html, used with kind: html
FIG_KINDS = ("bars", "cols", "steps", "chat", "compare", "html", "code", "shot", "checklist", "quote", "source")
CODE_MAX = 24  # a code figure is the few lines that show the point, not the file
DOCQ = '"' * 3  # a docstring's quotes
SHOTS = ROOT / "web" / "blog-shots"  # a shot figure's picture: <shot>-laptop.jpg and <shot>-phone.jpg (scripts/blog_shots.py)
SOURCES = ROOT / "web" / "blog-sources"  # a source figure's pictures: the news's own screenshots, as its author posted them
FACES = ("riley", "maya", "jordan", "sam", "kai", "penny")  # face: one of these sits beside a figure's title
STEP_COLORS = ("green", "blue", "red")  # color: a step card's top bar, as the course's three piles


def face_src(who: str) -> str:
    """A cast member's paper face in web/art. Penny's avatar never takes a skin, so hers is her own."""
    return "/static/art/penny.svg" if who == "penny" else f"/static/art/{who}-paper.svg"


def _num(v) -> str:
    return f"{v:g}" if isinstance(v, (int, float)) else str(v)


def code_span(f: dict) -> tuple[int, int, list[tuple[int | None, str]]]:
    """The lines a code figure shows, read from the real file each time the post renders, so a snippet can't go stale.
    `def:` is a Python function or class (decorators and all); `start:` is text on the first line (inside `def:`, if
    both are given), and `end:` text on the last one, or `count:` lines. Each `cut:` ({start, end, say}) folds the
    lines from start to end into one line that says what they do. Returns the first and last line numbers, and the
    shown lines as (number, text), number None for a fold."""
    import ast
    lines = (ROOT / f["file"]).read_text(encoding="utf-8").splitlines()
    lo, hi = 1, len(lines)
    if f.get("def"):
        node = next(n for n in ast.walk(ast.parse("\n".join(lines)))
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == f["def"])
        lo, hi = (node.decorator_list[0].lineno if node.decorator_list else node.lineno), node.end_lineno
    find = lambda text, after: next(i for i in range(after, len(lines) + 1) if text in lines[i - 1])
    a = find(f["start"], lo) if f.get("start") else lo
    b = find(f["end"], a) if f.get("end") else a + f["count"] - 1 if f.get("count") else hi
    shown, n = [], a
    for c in sorted(f.get("cut") or [], key=lambda c: find(c["start"], a)):
        x = find(c["start"], a)
        y = find(c["end"], x)
        shown += [(i, lines[i - 1]) for i in range(n, x)]
        pad = lines[x - 1][:len(lines[x - 1]) - len(lines[x - 1].lstrip())]
        shown.append((None, f"{pad}# ... {y - x + 1} lines: {c['say']}"))
        n = y + 1
    shown += [(i, lines[i - 1]) for i in range(n, b + 1)]
    lead = min((len(t) - len(t.lstrip()) for _, t in shown if t.strip()), default=0)  # a method starts at the margin
    return a, b, [(i, t[lead:]) for i, t in shown]


def code_url(f: dict) -> str:
    a, b, _ = code_span(f)
    return f"{REPO}/blob/main/{f['file']}#L{a}-L{b}"


def code_notes(f: dict) -> list[tuple[int, str]]:
    """A code figure's `notes:` ({at, say}) as (line number, note): `at` is text on the line, found in order, so a
    note follows its line when the file moves. A StopIteration: a note's text isn't on a shown line after the last."""
    shown = [(n, x) for n, x in code_span(f)[2] if n is not None]
    out, k = [], 0
    for note in f.get("notes") or []:
        k = next(i for i in range(k, len(shown)) if note["at"] in shown[i][1])
        out.append((shown[k][0], note["say"]))
        k += 1
    return out


def _code_line(line: str, lang: str) -> str:
    """One line of code, escaped, with its comment (the plain words in this codebase) in its own color. Brackets are
    entities, so `rows[1]` in the code never turns into reference 1."""
    hashes = lang in ("python", "yaml", "bash", "toml")
    cut = -1
    if hashes:
        quote = None
        for i, ch in enumerate(line):
            if quote:
                quote = None if ch == quote else quote
            elif ch in "\"'":
                quote = ch
            elif ch == "#":
                cut = i
                break
    esc = lambda t: html.escape(t).replace("[", "&#91;").replace("]", "&#93;")
    return esc(line) if cut < 0 else esc(line[:cut]) + f'<span class="cm">{esc(line[cut:])}</span>'


def _jpeg_size(path: Path) -> tuple[int, int]:
    """A JPEG's width and height from its frame header, so a shot reserves its room before it loads."""
    b = path.read_bytes()
    i = 2
    while i < len(b):
        marker, size = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + size
    raise ValueError(f"{path}: no frame header")


def _png_size(path: Path) -> tuple[int, int]:
    """A PNG's width and height from its header, so a source picture reserves its room before it loads."""
    b = path.read_bytes()[:24]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")


def _fig_inner(f: dict) -> str:
    kind, e = f["kind"], html.escape
    if kind in ("bars", "cols"):
        rows = f["rows"]
        top = f.get("max") or max(float(r["value"]) for r in rows) or 1
        pct = lambda r: f"{min(100, float(r['value']) / top * 100):.1f}%"
        show = lambda r: e(_num(r.get("show", r["value"])))
        ring = lambda k: RING if f.get("ring") == k else ""
        data = lambda r: (f' data-value="{_num(r["value"])}"' + (f' data-per="{_num(r["per"])}"' if "per" in r else "")) if f.get("slider") else ""
        if kind == "bars":
            vals = [min(1.0, float(r["value"]) / top) for r in rows]
            # gap: shade the space between the lowest bar and the highest on the lowest bar's track (the last row),
            # with the words in a sticker under it, on the side the shading leans to so it stays inside the figure
            gap = (lambda k: f'<span class="vz-gap{" vz-gap-r" if min(vals) + max(vals) > 1 else ""}" '
                   f'style="--a:{min(vals):.3f};--b:{max(vals):.3f}"><b>{e(f["gap"])}</b></span>'
                   if f.get("gap") and k == len(rows) else "")
            return f'<div class="vz-bars" data-max="{_num(top)}">' + "".join(
                f'<span>{_inline(r["label"])}</span><div class="vz-track2"><div class="vz-bar{' vz-zero' if float(r['value']) == 0 else ''}" style="--v:{pct(r)}" '
                f'title="{e(_plain(r["label"]))}: {show(r)}"{data(r)}></div>{gap(k)}</div><b{' class="vz-ringed"' if ring(k) else ''}>{show(r)}{ring(k)}</b>'
                for k, r in enumerate(rows, 1)) + "</div>"
        on = set(f.get("labels") or range(1, len(rows) + 1))  # the columns that print their value
        n = len(rows)
        return (f'<div class="vz-cols" style="--n:{n}" data-max="{_num(top)}">' + "".join(
            f'<div class="{"on" if k in on else ""}" style="--v:{pct(r)}" title="{e(_plain(r["label"]))}: {show(r)}"{data(r)}>'
            + (f"<span>{show(r)}</span>" if k in on else "") + ring(k) + "</div>" for k, r in enumerate(rows, 1))
            + f'</div><div class="vz-ks" style="--n:{n}">' + "".join(f"<span>{e(_plain(r['label']))}</span>" for r in rows)
            + "</div>")
    if kind == "steps":
        s = f["steps"]
        color = lambda x: f' data-color="{x["color"]}"' if x.get("color") else ""  # a top bar, as the course's piles
        return (f'<ol class="vz-steps{" vz-h" if len(s) <= 4 and not f.get("down") else ""}">' + "".join(
            f'<li{color(x)}><b>{_inline(x["title"])}</b>' + (f'<span>{_inline(x["text"])}</span>' if x.get("text") else "") + "</li>"
            for x in s) + "</ol>")
    if kind == "chat":
        def turn(t):
            who = t["who"]
            side = "vz-a" if who == "Penny" else "vz-t" if who.startswith("tool") else "vz-c"
            if side == "vz-t":
                return f'<div class="vz-t"><code>{e(t["text"])}</code></div>'
            return f'<div class="vz-msg {side}"><small>{e(who)}</small><p>{_inline(t["text"])}</p></div>'
        return '<div class="vz-chat">' + "".join(turn(t) for t in f["turns"]) + "</div>"
    if kind == "compare":  # an item is a line, or {label, text}: a labeled row that lines up with the other side's
        li = lambda i: (f'<li class="vz-cell"><small>{_inline(i["label"])}</small><span>{_inline(i["text"])}</span></li>'
                        if isinstance(i, dict) else f"<li>{_inline(i)}</li>")
        col = lambda c: (f'<div class="vz-side vz-{c.get("tone", "plain")}">'
                         + (f'<small class="vz-date">{_inline(str(c["date"]))}</small>' if c.get("date") else "")
                         + f'<b>{_inline(c["head"])}</b><ul>' + "".join(li(i) for i in c["items"]) + "</ul></div>")
        sides = (f["left"], f["right"])
        if any(isinstance(i, dict) for c in sides for i in c["items"]):  # rows: each side spans its own head and rows
            n = max(len(c["items"]) + 1 + bool(c.get("date")) for c in sides)
            return f'<div class="vz-compare vz-rows" style="--n:{n}">{col(f["left"])}{col(f["right"])}</div>'
        return f'<div class="vz-compare">{col(f["left"])}{col(f["right"])}</div>'
    if kind == "code" and f.get("plain"):  # a PM post: the code's rules as a table, under the same file bar (BLOG_SOP P13)
        return _file_bar(f) + _table(plain_table(f["plain"]))
    if kind == "code":
        a, b, lines = code_span(f)
        lang = f.get("lang", "python")
        out, doc = [], False
        noted = {n for n, _ in code_notes(f)}
        for n, x in lines:
            opens = lang == "python" and (doc or x.lstrip().startswith(DOCQ))
            body = f'<span class="cm">{_code_line(x, "")}</span>' if opens else _code_line(x, lang)
            if opens:  # a docstring is the code's plain words too: it stays open until its closing quotes
                doc = x.count(DOCQ) % 2 == (0 if doc else 1)
            cls = "ln" + (" fold" if n is None else "") + (" on" if n in noted else "")
            i = len(x) - len(x.lstrip(" "))  # a wrapped line hangs under its own indent (the CSS's --i)
            hang = f' style="--i:{i}"' if i else ""
            out.append(f'<span class="{cls}" data-n="{"" if n is None else n}"{hang}>{body}</span>')
        parts = "".join(f"<li><b>{n}</b> {_inline(say)}</li>" for n, say in code_notes(f))
        return (_file_bar(f) + f'<pre class="vz-code" data-lang="{lang}"><code>' + "".join(out) + "</code></pre>"  # no newlines: each line is a block
                + (f'<ol class="vz-parts">{parts}</ol>' if parts else ""))
    if kind == "shot":
        src = f"/static/blog-shots/{f['shot']}"
        w, h = _jpeg_size(SHOTS / f"{f['shot']}-laptop.jpg")
        return (f'<a class="vz-shot" href="{e(f["page"])}"><picture><source media="(max-width: 600px)" srcset="{src}-phone.jpg">'
                f'<img src="{src}-laptop.jpg" alt="{e(f["alt"])}" width="{w}" height="{h}" loading="lazy"></picture></a>')
    if kind == "source":  # a screenshot of the post itself, as it shows on its site, so it reads as theirs and not ours; it links the post
        def pic(x):
            w, h = _png_size(SOURCES / x["file"])
            return (f'<a href="{e(f["link"])}" rel="noopener"><img src="/static/blog-sources/{e(x["file"])}" alt="{e(x["alt"])}" '
                    f'width="{w}" height="{h}" loading="lazy"></a>')
        return f'<div class="vz-source" style="--n:{len(f["images"])}">' + "".join(pic(x) for x in f["images"]) + "</div>"
    if kind == "checklist":
        return '<ul class="vz-check">' + "".join(
            f'<li><label><input type="checkbox"><span><b>{_inline(x["title"])}</b>'
            + (f' {_inline(x["text"])}' if x.get("text") else "") + "</span></label></li>" for x in f["items"]) + "</ul>"
    if kind == "quote":
        return f'<blockquote class="vz-quote"><p>{_inline(f["text"])}</p></blockquote>'
    return (FIGURES / f["file"]).read_text(encoding="utf-8").strip()  # kind: html


def plain_table(t: dict) -> str:
    """A code figure's `plain:` (head, rows) as a table: the case, what the code checks, what happens, the last in bold."""
    th = "".join(f"<th>{_inline(h)}</th>" for h in t["head"])
    tr = "".join("<tr>" + "".join(f"<td>{'<b>' + _inline(c) + '</b>' if i == len(r) - 1 else _inline(c)}</td>"
                                  for i, c in enumerate(r)) + "</tr>" for r in t["rows"])
    return f'<table class="vz-plain"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'  # a class, so _tables() leaves it in its one box


def _file_bar(f: dict) -> str:
    """On top of a code figure, as on the course's code boxes (COURSE_SOP F24): the file, the function and the lines it
    shows, and the one link to them on GitHub (the mark, then GitHub ↗). It names the function or class only when the lines open on it."""
    a, b, lines = code_span(f)
    head = next((x for n, x in lines if n is not None and not x.lstrip().startswith("@")), "")  # the first line, past decorators
    m = re.match(r"\s*(?:async\s+)?(def|class) (\w+)\b", head)
    what = "" if not m else f"class {html.escape(m[2])}, " if m[1] == "class" else f"{html.escape(m[2])}(), "
    return (f'<div class="vz-fbar"><span><b>{html.escape(f["file"])}</b> · {what}lines {a} to {b}</span>'
            f'<a href="{code_url(f)}" rel="noopener" aria-label="View on GitHub">{GH_MARK}GitHub ↗</a></div>')


def _pills(f: dict) -> str:
    """Over a code figure with `notes:`: a pill that hides or shows them (the script shows it; with no script the
    notes just stay). The GitHub link is in the file bar, once."""
    if f["kind"] != "code" or not f.get("notes") or f.get("plain"):
        return ""
    return '<div class="vz-pills"><button type="button" class="vz-pill vz-notes" aria-pressed="true" hidden>Show what each part does</button></div>'


def figure_html(name: str, f: dict) -> str:
    """One picture, as one HTML block (no blank lines, so Markdown leaves it alone)."""
    cap = f.get("caption", "")
    src = f'<span class="vz-src">{_inline(f["source"])}</span>' if f.get("source") else ""
    if f["kind"] == "shot":
        src += f'<a class="vz-gh" href="{html.escape(f["page"])}">Open it: {html.escape(f["page"])}</a>'
    out = (f'<figure class="vz-fig vz-is-{f["kind"]}" id="fig-{name}"><p class="vz-title">'
           + (f'<img class="vz-face" src="{face_src(f["face"])}" alt="" width="44" height="44">' if f.get("face") else "")
           + f'<span>{_inline(f["title"])}</span></p>'
           + (_slider(name, f) if f.get("slider") else "") + _pills(f) + f'{_fig_inner(f)}' + (f"<figcaption>{' '.join(x for x in (_inline(cap) if cap else '', src) if x)}</figcaption>" if cap or src else "") + "</figure>")
    if f.get("fold"):  # folded shut under one line (the owner, 2026-12-10: the X screenshots stay one click away)
        note = f' data-note="{html.escape(f["fold_note"])}"' if f.get("fold_note") else ""  # what opens there, in grey after it
        out = f'<details class="vz-fold"><summary{note}>{_inline(f["fold"])}</summary>{out}</details>'
    return re.sub(r"\n\s*\n", "\n", out)


def figure_text(f: dict) -> str:
    """The same picture in words, for the .md copy and llms-full.txt: an agent gets the numbers, not a hole."""
    kind = f["kind"]
    lines = [f"**Figure: {_md_plain(f['title'])}**", ""]
    if kind in ("bars", "cols"):
        lines += [f"- {_md_plain(r['label'])}: {_num(r.get('show', r['value']))}" for r in f["rows"]]
    elif kind == "steps":
        lines += [f"{n}. {_md_plain(x['title'])}" + (f": {_md_plain(x['text'])}" if x.get("text") else "") for n, x in enumerate(f["steps"], 1)]
    elif kind == "chat":
        lines += [f"> {t['who']}: {_md_plain(t['text'])}" + "  " for t in f["turns"]]
    elif kind == "compare":
        say = lambda i: f"{_md_plain(i['label'])}: {_md_plain(i['text'])}" if isinstance(i, dict) else _md_plain(i)
        lines += [f"- {_md_plain(c['head'])}" + (f" ({c['date']})" if c.get("date") else "") + ": "
                  + "; ".join(say(i) for i in c["items"]) for c in (f["left"], f["right"])]
    elif kind == "code":
        a, b, code = code_span(f)
        lines += [f"From `{f['file']}`, lines {a} to {b} ({code_url(f)}):", "", f"```{f.get('lang', 'python')}", *(x for _, x in code), "```"]
        lines += ["", *(f"- Line {n}: {_md_plain(say)}" for n, say in code_notes(f))] if f.get("notes") else []
        if f.get("plain"):  # the page shows the table; an agent gets it and the code
            t = f["plain"]
            lines += ["", "In plain words:", "", "| " + " | ".join(_md_plain(h) for h in t["head"]) + " |",
                      "|" + "---|" * len(t["head"]), *("| " + " | ".join(_md_plain(c) for c in r) + " |" for r in t["rows"])]
    elif kind == "shot":
        lines.append(f"Screenshot of {f['page']}: {f['alt']}")
    elif kind == "source":
        lines += [f"- Screenshot {n} of {f['link']}: {x['alt']}" for n, x in enumerate(f["images"], 1)]
    elif kind == "checklist":
        lines += [f"- [ ] {_md_plain(x['title'])}" + (f" {_md_plain(x['text'])}" if x.get("text") else "") for x in f["items"]]
    elif kind == "quote":
        lines.append(f"> {_md_plain(f['text'])}")
    else:
        lines.append(f.get("text") or re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", _fig_inner(f))).strip())
    tail = " ".join(x for x in (_md_plain(f.get("caption", "")), _md_plain(f.get("source", ""))) if x)
    return "\n".join(lines + ([f"", tail] if tail else []))


def _figures(p: dict, body: str, *, text: bool = False, base: str = "") -> str:
    """Each [fig: name] line as its picture (a KeyError: the name isn't in the post's `figures:`)."""
    figs = p.get("figures") or {}
    body = blog_story.body(p, blog_deck.steps(p, body, text=text, base=base), plain=text)
    def one(m):
        f = figs[m.group(1)]
        return "\n" + (figure_text(f) if text else figure_html(m.group(1), f)) + "\n"
    return _plays(p, FIG.sub(one, body), text=text, base=base)


# ---- a Try it in a post ------------------------------------------------------------------------------------------
# A post's `plays:` front matter holds what a reader can press, and a line `[play: name]` in the body puts one there.
# Nothing on the page calls a model. kind: lesson opens the course's own Try it in a frame, on press; kind: replies
# and kind: runs play back Penny's answers from a benchmark run in benchmarks/runs/ (committed, so each reply can be
# traced), with the customer's message read from the eval case. blog/README.md lists the fields.
PLAY = re.compile(r"^\[play: ([\w-]+)\]$", re.M)
PLAY_KINDS = ("lesson", "tool", "replies", "runs")
RUNS = ROOT / "benchmarks" / "runs"
STILLS = ROOT / "web" / "blog-play"  # a lesson play's still: <still>-laptop.jpg and <still>-phone.jpg (scripts/blog_play_stills.py)


def recorded(run: str, case: str) -> list[dict]:
    """A case's answers in a committed benchmark run, in run order (a KeyError: no such case in that run)."""
    a = json.loads((RUNS / run / "answers.json").read_text(encoding="utf-8"))
    got = sorted((x for x in a["answers"] if x["case"] == case), key=lambda x: x["run"])
    if not got:
        raise KeyError(f"no case {case} in benchmarks/runs/{run}")
    return got


def case_files() -> list[Path]:
    """Where a play's eval case can live: the shipped sets in evals/, and the benchmark's own in benchmarks/."""
    return sorted((ROOT / "evals").glob("*cases.yaml")) + sorted((ROOT / "benchmarks").glob("*cases.yaml"))


@lru_cache(maxsize=None)
def eval_case(case: str) -> tuple[str, str]:
    """An eval case's first message and the first name of who sends it, as the eval sends it."""
    names = {c["id"]: c["name"].split()[0] for c in json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["customers"]}
    for path in case_files():
        for c in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            if c.get("id") == case and c.get("turns"):
                return c["turns"][0], names[c["customer"]]
    raise KeyError(f"no eval case {case} in evals/ or benchmarks/")


def _run_day(run: str) -> str:
    d = date.fromisoformat(run[:10])
    return f"{d:%b} {d.day}, {d.year}"


METER = ("tools", "calls", "wait", "cache", "cost", "outcome")  # what a replies play may show under each reply, from the run's own record
OUTCOME = {"answered": "Penny answered", "handed_off": "handed to a person", "safety_handoff": "handed to a person by the safety check"}


def meter(x: dict, show: list[str]) -> list[str]:
    """One recorded run's numbers, as the short lines a replies play shows under Penny's reply."""
    out = []
    for k in show:
        if k == "tools":
            t = x.get("tools_called") or []
            out.append("Tools: " + ", ".join(dict.fromkeys(t)) if t else "No tool called")
        elif k == "calls":
            n = x.get("calls", 0)
            out.append(f"{n} model call{'' if n == 1 else 's'}" if n else "No model call: code answered first")
        elif k == "wait" and x.get("calls"):
            out.append(f"{x['model_seconds']:.1f} s of model time")
        elif k == "cache" and x.get("tokens_in"):
            out.append(f"{x['cached']:,} of {x['tokens_in']:,} tokens in from cache ({round(100 * x['cached'] / x['tokens_in'])}%)")
        elif k == "cost":
            out.append(f"${x['cost']:.5f}" if x.get("cost") else "$0: no model call")
        elif k == "outcome":
            out.append("Outcome: " + OUTCOME.get(x.get("outcome"), str(x.get("outcome"))))
    return out


def play_turns(x: dict, tools: bool) -> list[dict] | None:
    """A recorded run of a chat (a case of several turns, or one with saved history), every turn as a replies play
    shows it: the customer's words, Penny's reply, whether it was saved (sent as it came, never run), the tools that
    turn called, and which turn failed: the one a check names ("turn 1: ..."), else the last. None for one turn."""
    chat = x.get("chat") or []
    if len(chat) < 2:
        return None
    bad = None
    if not x["passed"]:
        m = re.search(r"\bturn (\d+):", " ".join(x.get("failures") or []))
        bad = int(m.group(1)) - 1 if m and int(m.group(1)) <= len(chat) else len(chat) - 1
    said = lambda t: "Tools: " + ", ".join(dict.fromkeys(t)) if t else "No tool called"
    return [{"me": html.escape(c["customer"]), "html": _inline(c["reply"]), "saved": bool(c.get("saved")), "bad": k == bad,
             "tools": html.escape(said(c.get("tools"))) if tools and not c.get("saved") else ""} for k, c in enumerate(chat)]


def _play_chat(who: str, said: str, r: dict) -> str:
    """The chat a replies play shows for one run: the message and Penny's reply, or every turn of a recorded chat. The
    play's script builds the same markup (BLOG_JS), so a reader with no script sees what a press would show."""
    e = html.escape
    if not r.get("turns"):
        return f'<p class="pl-me"><b>{e(who)}</b>{e(said)}</p><div class="pl-pn{"" if r["ok"] else " pl-bad"}"><b>Penny</b>{r["html"]}</div>'
    return "".join(f'<p class="pl-me"><b>{e(who)}</b>{t["me"]}</p><div class="pl-pn{" pl-bad" if t["bad"] else ""}{" pl-saved" if t["saved"] else ""}">'
                   f'<b>Penny{" · saved, not run" if t["saved"] else ""}</b>{t["html"]}'
                   f'{f"<small>{t["tools"]}</small>" if t["tools"] else ""}</div>' for t in r["turns"])


def _play_html(name: str, f: dict) -> str:
    e, kind = html.escape, f["kind"]
    foot = f'<p class="pl-foot">{_inline(f["foot"])}</p>' if f.get("foot") else ""
    if kind == "lesson":
        n, title, _ = lesson_idea(f["unit"], f["lesson"])
        href = f"/learn/{f['unit']}#{f['lesson']}"
        still = f"/static/blog-play/{f['still']}"
        return (f'<section class="bl-play" id="play-{name}" data-kind="lesson" data-src="{href}" data-sel="{e(f["sel"])}">'
                f'<small>Play it here · Unit {core_units()[f["unit"]][0]}, Lesson {n}: {e(title)}</small>'
                f'<p class="pl-do">{_inline(f["do"])}</p><div class="pl-pre"><picture>'
                f'<source media="(max-width: 600px)" srcset="{still}-phone.jpg"><img src="{still}-laptop.jpg" alt="" loading="lazy"></picture>'
                f'<button type="button" class="bl-btn" hidden>▶ Play here</button></div>'
                f'<p class="pl-foot">{_inline(f["foot"]) + " " if f.get("foot") else ""}<a href="{href}">Open the whole lesson →</a></p></section>')
    if kind == "tool":  # a free tool's own bench, loaded on press; its live box and its page around it stay out
        still = f"/static/blog-play/{f['still']}"
        return (f'<section class="bl-play" id="play-{name}" data-kind="tool" data-src="{f["src"]}" data-sel="{e(f["sel"])}">'
                f'<small>Play it here · {e(f["name"])}</small><p class="pl-do">{_inline(f["do"])}</p><div class="pl-pre"><picture>'
                f'<source media="(max-width: 600px)" srcset="{still}-phone.jpg"><img src="{still}-laptop.jpg" alt="" loading="lazy"></picture>'
                f'<button type="button" class="bl-btn" hidden>▶ Play here</button></div>'
                f'<p class="pl-foot">{_inline(f["foot"])} <a href="{f["src"]}">Open the whole&nbsp;tool&nbsp;→</a></p></section>')
    if kind == "replies":
        # `before:` (the same cases, recorded before a fix) adds a Before / After switch, Before picked first
        before = f.get("before") or []
        assert not before or [t["case"] for t in before] == [t["case"] for t in f["tricks"]], "before: lists the tricks' cases, in order"
        chips, first, show = [], None, f.get("show") or []

        def rec(t):  # a chat of several turns shows each turn's tools under its reply, not the run's under the chat
            out = []
            for x in recorded(t["run"], t["case"]):
                turns = play_turns(x, "tools" in show)
                out.append({"html": _inline(x["answer"]), "ok": bool(x["passed"]),
                            "meter": [e(m) for m in meter(x, [s for s in show if not (turns and s == "tools")])]} | ({"turns": turns} if turns else {}))
            return out
        for k, t in enumerate(f["tricks"]):
            said, who = eval_case(t["case"])
            runs, was = rec(t), rec(before[k]) if before else None
            first = first or (said, who, was or runs)
            label = _inline(t["label"]) if t.get("label") else f'<b>{e(who)}</b> “{e(said)}”'
            chips.append(f'<button type="button" aria-pressed="{"true" if k == 0 else "false"}" data-who="{e(who)}" data-me="{e(e(said))}" '
                         f'data-runs="{e(json.dumps(runs))}"{f' data-before="{e(json.dumps(was))}"' if was else ""}>{label}</button>')
        said, who, runs = first
        b4, aft = f.get("switch") or ["Before the fix", "After the fix"]
        when = (f'<div class="pl-when" role="group" aria-label="{e(f"{b4} or {aft}") if f.get("switch") else "Before or after the fix"}">'
                f'<button type="button" aria-pressed="true" data-when="before">{e(b4)}</button>'
                f'<button type="button" aria-pressed="false" data-when="runs">{e(aft)}</button></div>') if before else ""
        good = sum(r["ok"] for r in runs)
        r0 = f.get("receipt")
        receipt = (f'<div class="pl-receipt"><div><span>{e(r0["line"])}</span><span>{e(r0["price"])}</span></div>'
                   f'<small>{_inline(r0["note"])}</small></div>') if r0 else ""
        m0 = "".join(f"<li>{m}</li>" for m in runs[0]["meter"])
        return (f'<section class="bl-play" id="play-{name}" data-kind="replies" data-ok="{e(f["ok"])}">'
                f'<small>Play it here · {e(f["title"])}</small><p class="pl-do">{_inline(f["do"])}</p>{when}'
                f'<div class="pl-chips" role="group" aria-label="Pick a message">{"".join(chips)}</div>'
                f'<div class="pl-row pl-send" hidden><button type="button" class="bl-btn">Send it to Penny</button></div>'
                f'<div class="pl-out" aria-live="polite"><div class="pl-chat">{_play_chat(who, said, runs[0])}</div>{f'<ul class="pl-meter">{m0}</ul>' if m0 else ""}'
                f'<p class="pl-meta">Run 1 of {len(runs)} · '
                f'{"all " + str(len(runs)) if good == len(runs) else f"{good} of {len(runs)}"} {e(f["ok"])}</p></div>'
                f'{receipt}{foot}</section>')
    # kind: runs, one case run again and again
    said, who = eval_case(f["case"])
    runs = recorded(f["run"], f["case"])
    data = [{"html": _inline(x["answer"]), "ok": bool(x["passed"]), "why": _inline(f["why"][x["run"]]) if not x["passed"] else ""} for x in runs]
    n, bad = len(data), next((k for k, x in enumerate(data) if not x["ok"]), None)
    tiles = "".join(f'<li class="{"ok" if x["ok"] else "no"}"><span aria-hidden="true">{"✓" if x["ok"] else "✗"}</span>'
                    f'<span class="bl-sr">Run {k} {"passed" if x["ok"] else "failed"}</span></li>' for k, x in enumerate(data, 1))
    shown = (f'<div class="pl-chat"><div class="pl-pn pl-bad"><b>Penny, run {bad + 1} · failed</b>{data[bad]["html"]}</div></div>'
             f'<p class="pl-why">Why it failed: {data[bad]["why"]}</p>') if bad is not None else ""
    every = all(x["ok"] for x in data)
    return (f'<section class="bl-play" id="play-{name}" data-kind="runs" data-runs="{e(json.dumps(data))}">'
            f'<small>Play it here · {n} recorded runs</small><p class="pl-do">{_inline(f["do"])}</p>'
            f'<div class="pl-chat"><p class="pl-me"><b>{e(who)}</b>{e(said)}</p></div>'
            f'<ol class="pl-runs" aria-label="The {n} runs">{tiles}</ol><div class="pl-out" aria-live="polite">{shown}</div>'
            f'<p class="pl-tally"><span>pass@{n} ✓</span><span>pass^{n} {"✓" if every else "✗"}</span></p>'
            f'<p class="pl-key">pass@k: at least one of k runs passed. pass^k: all k passed.</p>'
            f'<div class="pl-row pl-send" hidden><button type="button" class="bl-btn">Run once</button>'
            f'<button type="button" class="pl-ghost">Run all {n}</button></div>{foot}</section>')


def play_text(f: dict, base: str = "") -> str:
    """The same play in words, for the .md copy and llms-full.txt: the replies themselves, not a dead button."""
    kind = f["kind"]
    if kind == "tool":
        return f"**Play it here:** {_md_plain(f['do'])} The {f['name']}: {base}{f['src']}"
    if kind == "lesson":
        n, title, _ = lesson_idea(f["unit"], f["lesson"])
        return f"**Play it here:** {_md_plain(f['do'])} The lesson's own Try it (Lesson {n}, {title}): {base}/learn/{f['unit']}#{f['lesson']}"
    if kind == "replies":
        lines = [f"**Play it here: {_md_plain(f['title'])}.** {_md_plain(f['do'])}", ""]
        before = f.get("before") or []
        b4, aft = [x.lower() for x in f.get("switch") or ["Before the fix", "After the fix"]]
        for k, t in enumerate(f["tricks"]):
            said, who = eval_case(t["case"])
            sets = ([(recorded(before[k]["run"], t["case"]), b4 + ", ")] if before else []) + [(recorded(t["run"], t["case"]), aft + ", " if before else "")]
            if len(sets[0][0][0].get("chat") or []) > 1:  # a chat: each set's first run, turn by turn
                lines += [f"{_md_plain(t['label'])}:", ""] if t.get("label") else []
                for runs, tag in sets:
                    chat, good = runs[0]["chat"], sum(bool(x["passed"]) for x in runs)
                    for n, c in enumerate(chat, 1):
                        head = (f" ({tag}run 1 of {len(runs)}, {good} of {len(runs)} {f['ok']})" if n == len(chat)
                                else " (saved, not run)" if c.get("saved") else "")
                        used = f" [tools: {', '.join(dict.fromkeys(c['tools']))}]" if "tools" in (f.get("show") or []) and c.get("tools") else ""
                        lines += [f"> {who}: {_md_plain(c['customer'])}  ", f"> Penny{head}: {_md_plain(c['reply'])}{used}  "]
                    lines[-1] = lines[-1].rstrip()
                    lines.append("")
                continue
            lines.append(f"> {who}: {said}  ")
            for runs, tag in sets:
                lines += [f"> Penny ({tag}run 1 of {len(runs)}, {sum(bool(x['passed']) for x in runs)} of {len(runs)} {f['ok']}): "
                          f"{_md_plain(runs[0]['answer'])}  "]
            lines[-1] = lines[-1].rstrip()
            lines.append("")
            if f.get("show"):
                lines += ["(" + "; ".join(meter(runs[0], f["show"])) + ")", ""]
        if not f.get("receipt"):
            return "\n".join(lines).rstrip()
        return "\n".join(lines + [f"{f['receipt']['line']}: {f['receipt']['price']}. {_md_plain(f['receipt']['note'])}"])
    said, who = eval_case(f["case"])
    runs = recorded(f["run"], f["case"])
    lines = [f"**Play it here: {len(runs)} recorded runs.** {_md_plain(f['do'])}", "", f"> {who}: {said}", "",
             "Runs: " + " ".join(f"{x['run']} {'passed' if x['passed'] else 'failed'}" + ("," if k < len(runs) else ".") for k, x in enumerate(runs, 1))]
    for x in runs:
        if not x["passed"]:
            lines += ["", f"> Penny, run {x['run']} (failed): {_md_plain(x['answer'])}", "", f"Why it failed: {_md_plain(f['why'][x['run']])}"]
    return "\n".join(lines)


def _plays(p: dict, body: str, *, text: bool = False, base: str = "") -> str:
    """Each [play: name] line as its card (a KeyError: the name isn't in the post's `plays:`)."""
    plays = p.get("plays") or {}
    return PLAY.sub(lambda m: "\n" + (play_text(plays[m.group(1)], base) if text else _play_html(m.group(1), plays[m.group(1)])) + "\n", body)


def _cards(p: dict) -> str:
    """The numbers under In short. A Case post keeps them as data (the list and the Markdown copy use them) but
    doesn't show them: its top holds only the story and the question (BLOG_SOP E9)."""
    if not p.get("cards") or p.get("kind") in ("Case", "Story"):
        return ""
    return ('<div class="vz-cards" aria-label="The numbers">' + "".join(
        f'<div><b>{html.escape(_num(c["n"]))}</b><span>{_inline(c["text"])}</span></div>' for c in p["cards"]) + "</div>")


FAQ_TITLE = "Frequently asked questions"


def _toc(body_html: str, faq: bool) -> tuple[str, str]:
    """"On this page" from the post's H2s: a list at the top of the side column on a laptop, folded under the short
    answer on a phone (CSS shows one of the two)."""
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body_html)
    if faq:
        heads.append(("faq", FAQ_TITLE))
    if len(heads) < 3:
        return "", ""
    # the post's own sections are numbered (01, 02, ...) by a CSS counter on a laptop; the FAQ isn't one of them
    own = any(re.match(r"Step \d", t) for _, t in heads)  # a talk's headings carry their own numbers (BLOG_SOP P14)
    lis = "".join(f'<li{" class=vz-toc-x" if own or i == "faq" else ""}><a href="#{i}">{t}</a></li>' for i, t in heads)
    ol = '<ol class="vz-toc-own">' if own else "<ol>"
    return (f'<nav class="vz-toc vz-toc-side" aria-label="On this page"><h2>On this page</h2>{ol}{lis}</ol></nav>',
            f'<details class="vz-toc vz-toc-in"><summary>On this page · {len(heads)} sections</summary>{ol}{lis}</ol></details>')


def _unit_link(p: dict) -> str:
    return "/agent" if p.get("unit") == "agent" else f"/learn/{p['unit']}"


# A column named for a guardrail layer wears that layer's color, as in Where a guardrail lives (BLOG_SOP R5)
LAYER_PILLS = {"Prompt": "k-ask", "Code": "k-hold", "Eval case": "k-prove"}
STACK_COLS = (3, 4)  # on a phone a table of 3 or 4 columns becomes one card per row; 2 fit, 5 or more scroll


def _table(t: str) -> str:
    """One table, in its box: each body cell carries its column's name (data-k), shown as its label on a phone."""
    heads = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", t.split("</thead>")[0], re.S)]
    if not heads:
        return f'<div class="bl-table">{t}</div>'
    cls = ["" if i == 0 else LAYER_PILLS.get(h, "") for i, h in enumerate(heads)]
    cols = iter(range(len(heads)))

    def head(m):
        i = next(cols, 0)
        inner = f'<span class="bl-pill {cls[i]}">{m.group(2)}</span>' if cls[i] else m.group(2)
        return f"{m.group(1)}{inner}</th>"

    def row(m):
        cells = iter(range(len(heads)))

        def cell(c):
            i = next(cells, 0)
            if i == 0:
                return c.group(0)
            k = f' class="{cls[i]}"' if cls[i] else ""
            return f'<td{k} data-k="{html.escape(heads[i])}"{c.group(1)}>'
        return re.sub(r"<td([^>]*)>", cell, m.group(0))

    top, body = t.split("</thead>", 1) if "</thead>" in t else (t, "")
    top = re.sub(r"(<th[^>]*>)(.*?)</th>", head, top, flags=re.S)
    body = re.sub(r"<tr>.*?</tr>", row, body, flags=re.S)
    stack = " bl-stack" if len(heads) in STACK_COLS else ""
    return f'<div class="bl-table{stack}">{top}{"</thead>" + body if body else ""}</div>'


def _tables(body_html: str) -> str:
    """Each table in its own box: a wide one scrolls on its own on a phone, not the page, and one of 3 or 4 columns
    reads as a card per row there (BLOG_SOP R5)."""
    return re.sub(r"<table>.*?</table>", lambda m: _table(m.group(0)), body_html, flags=re.S)


# ---- reading aids ------------------------------------------------------------------------------------------------
# What makes a long post easy to read and skim (BLOG_SOP.md, R rules): the answer in bold under each question, an
# aside for a detour, the first use of a jargon word explained in a popover, a # link on each heading, and on the page
# a progress bar and "where am I". All server-rendered: the words stay in the HTML, and the .md copy stays plain.
# > [!aside] Title, then > lines: a side note. > [!more] Title: the same, folded shut (a method note, say)
ASIDE = re.compile(r"^> \[!(aside|more)\] (.+)\n((?:^>.*(?:\n|$))*)", re.M)
# > [!pull] One line: a pull quote, the post's own line set large so a skimmer gets the point (BLOG_SOP R14)
PULL = re.compile(r"^> \[!pull\] (.+)$", re.M)


def _asides(body: str, *, text: bool = False) -> str:
    """Each `> [!aside] Title` block as a boxed side note, and each `> [!more] Title` as one that opens on a press
    (or, for the .md copy, either as a quote that starts with the title)."""
    def one(m):
        kind, title = m.group(1), m.group(2)
        inner = re.sub(r"^> ?", "", m.group(3), flags=re.M).strip()
        if text:
            return f"> **{title}:** " + inner.replace("\n", "\n> ") + "\n"
        if kind == "more":
            box = f'<details class="vz-aside vz-more"><summary><b>{_inline(title)}</b></summary>{_md(inner)}</details>'
        else:
            box = f'<aside class="vz-aside"><b>{_inline(title)}</b>{_md(inner)}</aside>'
        return "\n" + re.sub(r"\n\s*\n", "\n", box) + "\n"
    pull = (lambda m: f"> {m.group(1)}") if text else (lambda m: f'<p class="vz-pull">{_inline(m.group(1))}</p>')
    return ASIDE.sub(one, PULL.sub(pull, body))


_END = re.compile(r"(?<!\be\.g)(?<!\bi\.e)(?<!\bvs)[.?!][\"”’)]?(?:\u2060?<sup class=\"bl-cite\">.*?</sup>)*(?= [A-Z0-9“\"<]|$)")


def _first_sentence(p_html: str) -> int:
    """Where the first sentence of a paragraph ends (an index into the HTML), outside any link or code; 0 if none."""
    depth, i = 0, 0
    while i < len(p_html):
        if p_html[i] == "<":
            j = p_html.index(">", i)
            tag = p_html[i:j + 1]
            if not tag.endswith("/>") and not tag.startswith("<br"):
                depth += -1 if tag.startswith("</") else 1
            i = j + 1
            continue
        if depth == 0 and p_html[i] in ".?!":
            m = _END.match(p_html, i)
            if m and (m.end() < len(p_html)):
                return m.end()
        i += 1
    return 0


def _leads(body_html: str) -> str:
    """The first sentence under each question (an H2) in bold: the headings ask, so that sentence is the answer, and
    a skimmer reads the post as questions and answers. Only a short sentence that has more after it. A paragraph that
    opens on a whole sentence the author bolded already has its answer in bold: that sentence is the lead, and the one
    after it stays plain (it used to be bolded too, as the first sentence outside a tag; BLOG_SOP A3, 2026-12-13)."""
    def one(m):
        p = m.group(2)
        own = re.match(r"<strong>((?:(?!</?strong>).)*)</strong>", p, re.S)
        said = own and re.sub(r"<[^>]+>", "", own.group(1)).strip()
        if said and re.search(r"[.?!][\"”’)]?$", said):
            if len(said.split()) > LEAD_WORDS:
                return m.group(0)
            return f'{m.group(1)}<p><strong class="vz-lead">{own.group(1)}</strong>{p[own.end():]}</p>'
        end = _first_sentence(p)
        if not end or len(re.sub(r"<[^>]+>", "", p[:end]).split()) > LEAD_WORDS:
            return m.group(0)
        return f'{m.group(1)}<p><strong class="vz-lead">{p[:end]}</strong>{p[end:]}</p>'
    return re.sub(r'(<h2 id="[^"]+">(?:(?!</h2>).)*</h2>\s*)<p>(.*?)</p>', one, body_html, flags=re.S)


LEAD_WORDS = 28
# The glossary words a reader from a search may not know. Only these get a popover, the first time a post uses one,
# and only TERMS_MAX a post: a page of dotted words reads worse than none. A word in the post's own title is skipped,
# since the post is there to explain it.
TERMS = ("A/B test", "Agent framework", "Alert fatigue", "BM25", "Canary", "Chunk", "Code check", "Containment",
         "Context engineering", "Cosine", "Cost per resolution", "CRM", "CSAT", "Embedding", "Endpoint", "Error analysis",
         "Eval", "Fallback model", "False negative", "False positive", "Golden dataset", "Guardrails", "Hand-off", "Hazard",
         "Human in the loop", "Hybrid search", "Indirect prompt injection", "Keyword search", "Least privilege", "LLM",
         "MCP", "Offline eval", "OpenTelemetry", "Progressive disclosure", "Prompt cache", "Prompt injection", "RAG",
         "Rate limit", "Redaction", "Regex", "Reranker", "Resolution rate", "Retrieval", "Rollback", "Rubric", "Schema",
         "SDK", "Span", "Spend cap", "Stop rule", "System prompt", "Token", "Tool call", "Tool description", "Trace",
         "Unit test", "Vector database", "Vector search", "Webhook", "Zero-shot")
TERMS_MAX = 6
_SKIP = {"a", "code", "h1", "h2", "h3", "h4", "figure", "sup", "aside", "table", "pre", "button", "strong", "b", "blockquote"}


def _glossary_terms(words: tuple = TERMS) -> list[dict]:
    from server import _glossary  # the same words as the Glossary page (GLOSSARY.md)
    by = {g["word"].lower(): g for g in _glossary()}
    return [by[t.lower()] for t in words if t.lower() in by]


def _course_pop(gid: str) -> str:
    """The card for the course's name in a post (the owner, 2026-12-11): what it is, in one line, and the way in."""
    from workshop import learn  # here, so this module loads without the course
    n = len(learn.UNITS) + 1  # every unit with a page, and the Agent page
    return (f'<div id="{gid}" popover class="vz-pop vz-course" role="note" style="position-anchor:--{gid}">'
            f'<span class="vz-k"><b>{COURSE_NAME}</b> · our course</span>'
            "A free course where you build Penny, an AI service agent for a made-up kitchen store, then break her and prove she works."
            f'<span class="vz-go"><a href="/learn/plan">Start the free course →</a><span>{n} units</span></span></div>')


def _penny_pop(gid: str) -> str:
    """The card for Penny on About (the owner, 2026-12-14): who she is and where to talk to her. Her avatar wears no skin."""
    return (f'<div id="{gid}" popover class="vz-pop vz-course" role="note" style="position-anchor:--{gid}">'
            '<span class="vz-k"><img src="/static/art/penny.svg" alt="" width="22" height="22"><b>Penny</b> · the agent you build</span>'
            "She answers the store's customers: orders, returns, products and help pages, with a few tools and the rules in code."
            '<span class="vz-go"><a href="/shop">Ask her in the store →</a></span></div>')


# Not glossary words: each has a card of its own. Every post gets the course's; About gets Penny's too.
COURSE_TERM = {"word": COURSE_NAME, "id": "course", "pop": _course_pop}
PENNY_TERM = {"word": "Penny", "id": "penny", "pop": _penny_pop}


def _terms(body_html: str, title: str, words: tuple = TERMS, cards: tuple = (COURSE_TERM,)) -> tuple[str, str]:
    """The first use of each glossary word in the body as a button that opens its meaning in a popover. The popovers
    go after the body, not inside the sentence, so a crawler and the .md copy read the paragraph as written. The
    `cards` (the course's own name in a post) get one too, outside the TERMS_MAX count, if the body names them in
    plain text. About passes its own short `words` and Penny's card."""
    title = title.lower()
    left = [g for g in _glossary_terms(words) if g["word"].lower() not in title]
    left += [c for c in cards if c["word"].lower() not in title]
    pops, out, stack, n = [], [], [], 0  # n: the glossary words so far
    for part in re.split(r"(<[^>]+>)", body_html):
        if part.startswith("<"):
            name = re.match(r"</?([a-z0-9]+)", part)
            if name and not part.endswith("/>") and name.group(1) not in ("br", "img", "hr", "input"):
                if part.startswith("</"):
                    if name.group(1) in stack:
                        del stack[len(stack) - 1 - stack[::-1].index(name.group(1)):]
                else:
                    stack.append(name.group(1))
            out.append(part)
            continue
        if not part.strip() or not left or _SKIP & set(stack) or not {"p", "li"} & set(stack):
            out.append(part)
            continue
        pieces = [part]  # plain text, and the buttons put in so far (which no later word may match inside)
        for g in sorted(left, key=lambda g: -len(g["word"])):  # "Offline eval" before "Eval"
            course = "pop" in g  # a card of its own, not a glossary word
            if not course and n >= TERMS_MAX:
                continue
            w = re.escape(g["word"])
            rx = re.compile(rf"\b({w})\b" if course else rf"\b({w}s?)\b" if g["word"].isupper() else rf"(?i)\b({w}(?:s|es)?)\b")
            for k, piece in enumerate(pieces):
                m = None if piece.startswith(("<button", '<span class="vz-nb">')) else rx.search(piece)
                if m:
                    break
            if not m:
                continue
            left.remove(g)
            n += not course
            gid = f"g-{g['id']}"
            btn = (f'<button type="button" class="vz-term" popovertarget="{gid}" '
                   f'style="anchor-name:--{gid}">{m.group(1)}</button>')
            # A button is a box of its own, so a line could break between it and the comma after it: glue them
            glue = re.match(r"[,.;:!?)\u2019\u201d]+", piece[m.end():])
            glue = glue.group(0) if glue else ""
            pieces[k:k + 1] = [piece[:m.start()], f'<span class="vz-nb">{btn}{glue}</span>' if glue else btn,
                               piece[m.end() + len(glue):]]
            pops.append(g["pop"](gid) if course else
                        f'<div id="{gid}" popover class="vz-pop" role="note" style="position-anchor:--{gid}"><b>{g["html"]}</b> '
                        f'{g["meaning"]} <a href="/glossary#{g["id"]}">In the glossary</a></div>')
        part = "".join(pieces)
        out.append(part)
    return "".join(out), (f'<div class="vz-pops">{"".join(pops)}</div>' if pops else "")


def _hashes(body_html: str) -> str:
    """A # link at the end of each H2, to copy a link to that section. It's glued to the heading's last word (.vz-nb),
    so a long heading never leaves the # alone on a line of its own."""
    def one(m):
        hid, inner = m.group(1), m.group(2)
        link = f'<a class="vz-hash" href="#{hid}" aria-label="Link to this section">#</a>'
        last = re.search(r"(\S+)$", inner)
        if last and "<" not in last.group(1) and ">" not in last.group(1):
            return f'<h2 id="{hid}">{inner[:last.start()]}<span class="vz-nb">{last.group(1)}{link}</span></h2>'
        return f'<h2 id="{hid}">{inner}{link}</h2>'
    return re.sub(r'<h2 id="([^"]+)">(.*?)</h2>', one, body_html)


# A figure's `ring:` circles one column or bar (counting from 1) by hand: the number the caption is about. A fixed
# path with a little overshoot, so it looks drawn and not boxed; no library.
RING = ('<svg class="vz-ring" viewBox="0 0 120 44" preserveAspectRatio="none" aria-hidden="true">'
        '<path d="M64 4C33 2 6 9 5 22c-1 13 27 19 58 18 30-1 53-8 52-20C114 8 90 3 58 5c-9 1-17 3-22 6"/></svg>')


def _slider(name: str, f: dict) -> str:
    """A figure's `slider:` as a range input: move it and the chart, its title and its live line work the numbers out
    again (BLOG_JS). Hidden until the script runs, so a reader with no script never meets a dead control."""
    s, e = f["slider"], html.escape
    attrs = " ".join(f'data-{k}="{e(str(s[k]))}"' for k in ("fn", "unit", "prefix", "digits", "title", "say") if k in s)
    return (f'<div class="vz-try" hidden {attrs}><label for="vz-in-{name}">{_inline(s["label"])}</label>'
            f'<input id="vz-in-{name}" type="range" min="{s["min"]}" max="{s["max"]}" step="{s.get("step", 1)}" value="{s["value"]}">'
            f'<output for="vz-in-{name}">{_num(s["value"])}{e(s.get("unit", ""))}</output><p aria-live="polite"></p></div>')


BLOG_JS = """
(() => {
  // the sections On this page lists, the FAQ included, so the list lights the one you're in and N of M counts them all
  const heads = [...document.querySelectorAll('article h2[id]')].filter(h => !h.closest('.bl-further, .bl-refs, .bl-try'));
  const side = [...document.querySelectorAll('.vz-toc-side a, .vz-where a')];
  const here = document.querySelector('.vz-here'), bar = document.querySelector('.vz-prog');
  const scroll = !CSS.supports('animation-timeline: scroll()');
  function spy() {  // the section you're in: the last heading above the top third of the screen
    let n = -1;
    heads.forEach((h, k) => { if (h.getBoundingClientRect().top < innerHeight * 0.3) n = k; });
    const foot = document.getElementById('refs');  // past the last section: the references are no section of the list
    if (foot && foot.getBoundingClientRect().top < innerHeight * 0.3) n = -1;
    const id = n >= 0 ? heads[n].id : null;
    side.forEach(a => a.getAttribute('href') === '#' + id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    if (here) {
      here.hidden = n < 0;
      if (n >= 0) { here.querySelector('small').textContent = (n + 1) + ' of ' + heads.length;
        here.querySelector('span').textContent = heads[n].textContent.replace(/#$/, ''); }
    }
    if (bar && scroll) { const d = document.documentElement; bar.style.setProperty('--p', d.scrollTop / Math.max(1, d.scrollHeight - innerHeight)); }
  }
  addEventListener('scroll', spy, {passive: true}); addEventListener('resize', spy); spy();
  document.querySelectorAll('.vz-where a').forEach(a => a.addEventListener('click', () => a.closest('[popover]').hidePopover()));
  document.querySelectorAll('.vz-try').forEach(t => {  // a figure's slider: work the numbers out again
    const fig = t.closest('figure'), input = t.querySelector('input'), out = t.querySelector('output');
    const d = t.dataset, digits = +(d.digits || 0), base = +fig.querySelector('[data-max]').dataset.max;
    const rows = [...fig.querySelectorAll('[data-value]')].map(c => ({c, v0: +c.dataset.value, per: c.dataset.per}));
    const fmt = v => (d.prefix || '') + v.toFixed(digits) + (d.unit && d.fn === 'pow' ? d.unit : '');
    const title = fig.querySelector('.vz-title > span'), say = t.querySelector('p');
    function draw() {
      const s = +input.value;
      const vals = rows.map((r, k) => d.fn === 'pow' ? 100 * Math.pow(s / 100, k + 1) : r.per !== undefined ? s / 100 * +r.per : r.v0);
      const top = Math.max(base, ...vals);
      out.textContent = s + (d.unit || '');
      rows.forEach((r, k) => {
        r.c.style.setProperty('--v', Math.min(100, vals[k] / top * 100) + '%');
        if (d.fn !== 'pow' && r.per === undefined) return;
        const show = fmt(vals[k]);
        r.c.title = r.c.title.replace(/: [^:]*$/, ': ' + show);
        const label = r.c.querySelector('span') || r.c.closest('.vz-track2')?.nextElementSibling;
        if (label) label.firstChild.textContent = show;
      });
      if (d.title) title.textContent = d.title.replace('{s}', s);
      if (d.say) say.textContent = d.say.replace('{s}', s).replace('{last}', fmt(vals[vals.length - 1]));
    }
    t.hidden = false; input.addEventListener('input', draw); draw();
  });
  document.querySelectorAll('.bl-play[data-kind="tool"]').forEach(card => {  // a free tool's bench: hide the page around it
    const pre = card.querySelector('.pl-pre'), go = pre.querySelector('button'); go.hidden = false;
    go.addEventListener('click', () => {
      go.disabled = true; go.textContent = 'Loading the tool…';
      const f = document.createElement('iframe'); f.title = card.querySelector('small').textContent; f.src = card.dataset.src;
      f.className = 'pl-loading'; f.style.width = pre.offsetWidth + 'px'; f.setAttribute('scrolling', 'no'); pre.after(f);
      f.addEventListener('load', () => {
        const d = f.contentDocument, s = d.querySelector(card.dataset.sel);
        if (!s) { f.remove(); go.outerHTML = '<a class="bl-btn" href="' + card.dataset.src + '">Open the tool →</a>'; return; }
        for (let n = s; n !== d.body; n = n.parentElement) for (const x of n.parentElement.children) if (x !== n && !/^(SCRIPT|STYLE|LINK)$/.test(x.tagName)) x.style.display = 'none';
        const css = d.createElement('style');
        css.textContent = 'html,body{background:#fff!important;margin:0!important;padding:0!important;min-width:0;min-height:0!important}main{margin:0!important;padding:12px!important;max-width:none!important}#askRow,#own,#gate,#cover,#src,#n2,#suiteQ,#bykind,#st3 h2,#trPanel{display:none!important}.rt-flow,.rt-play{margin:0!important}#trPanel,.rt-pen{min-height:0!important;position:static!important}.rt-nums{grid-template-columns:1fr!important}';
        d.head.append(css);
        const box = d.querySelector('main'), fit = () => { f.style.height = Math.ceil(box.getBoundingClientRect().height) + f.offsetHeight - f.clientHeight + 'px'; };
        new f.contentWindow.ResizeObserver(fit).observe(box); f.className = ''; f.style.width = ''; pre.remove(); fit();
      }, {once: true});
    });
  });
  document.querySelectorAll('.bl-play[data-kind="lesson"]').forEach(card => {  // the course's own Try it, loaded on press
    const pre = card.querySelector('.pl-pre'), go = pre.querySelector('button');
    go.hidden = false;
    go.addEventListener('click', () => {
      go.disabled = true; go.textContent = 'Loading the lesson…';
      const keep = {};  // the course's saved progress, as it was: playing here isn't doing the lesson
      try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); keep[k] = localStorage.getItem(k); } } catch (e) {}
      const f = document.createElement('iframe');
      f.title = card.querySelector('small').textContent; f.src = card.dataset.src; f.className = 'pl-loading';
      f.style.width = pre.offsetWidth + 'px'; f.setAttribute('scrolling', 'no');
      pre.after(f);
      let tries = 0;
      const trim = () => {
        const d = f.contentDocument, w = f.contentWindow, s = d && d.querySelector(card.dataset.sel);
        if (!s || !s.children.length) {
          if (++tries < 60) return setTimeout(trim, 100);
          f.remove(); go.outerHTML = '<a class="bl-btn" href="' + card.dataset.src + '">Open the lesson →</a>'; return;
        }
        try {
          const ls = w.localStorage;
          for (let i = ls.length - 1; i >= 0; i--) { const k = ls.key(i); if (!(k in keep)) ls.removeItem(k); }
          for (const k in keep) if (ls.getItem(k) !== keep[k]) ls.setItem(k, keep[k]);
          w.Storage.prototype.setItem = w.Storage.prototype.removeItem = () => {};
        } catch (e) {}
        const box = s.closest('.du-try') || s;
        box.classList.remove('du-later');
        // the frame's line is the outline, as on the still: the lesson's own border inside it would draw a second one
        box.style.cssText += ';margin:0;border:0;border-radius:0;box-shadow:none';
        d.body.replaceChildren(box); d.body.style.cssText = 'margin:0;padding:0;background:#fff;min-width:0';
        d.documentElement.style.cssText = 'background:#fff';
        const fit = () => { f.style.height = box.offsetHeight + f.offsetHeight - f.clientHeight + 'px'; };  // plus the frame's own line
        new w.ResizeObserver(fit).observe(box);
        f.className = ''; f.style.width = ''; pre.remove(); fit();
      };
      f.addEventListener('load', trim, {once: true});
    });
  });
  document.querySelectorAll('.bl-play[data-kind="replies"]').forEach(card => {  // Penny's recorded replies to each message
    const chips = [...card.querySelectorAll('.pl-chips button')], send = card.querySelector('.pl-send');
    const out = card.querySelector('.pl-out'), receipt = card.querySelector('.pl-receipt');
    const whens = [...card.querySelectorAll('.pl-when button')];  // before or after the fix, if the play has both
    let pick = 0, run = 0, sent = false, when = whens.length ? 'before' : 'runs';
    whens.forEach(b => b.addEventListener('click', () => {
      whens.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      when = b.dataset.when; run = 0; if (sent) show();
    }));
    function show() {
      const c = chips[pick], runs = JSON.parse(c.dataset[when]), r = runs[run], n = runs.length, good = runs.filter(x => x.ok).length;
      // a recorded chat shows every turn (play_turns in seo.py): saved replies marked, each turn's tools under its reply
      const turns = r.turns || [{me: c.dataset.me, html: r.html, bad: !r.ok}];
      out.innerHTML = '<div class="pl-chat">' + turns.map(t => '<p class="pl-me"><b>' + c.dataset.who + '</b>' + t.me + '</p><div class="pl-pn'
        + (t.bad ? ' pl-bad' : '') + (t.saved ? ' pl-saved' : '') + '"><b>Penny' + (t.saved ? ' · saved, not run' : '') + '</b>' + t.html
        + (t.tools ? '<small>' + t.tools + '</small>' : '') + '</div>').join('') + '</div>' + (r.meter && r.meter.length ? '<ul class="pl-meter">' + r.meter.map(m => '<li>' + m + '</li>').join('') + '</ul>' : '')
        + '<div class="pl-row"><span class="pl-meta">Run ' + (run + 1) + ' of ' + n + ' · '
        + (good === n ? 'all ' + n : good + ' of ' + n) + ' ' + card.dataset.ok + '</span>'
        + (n > 1 ? '<button type="button" class="pl-ghost">Next run</button>' : '') + '</div>';
      const next = out.querySelector('button');
      if (next) next.addEventListener('click', () => { run = (run + 1) % n; show(); out.querySelector('button').focus(); });
      if (receipt) receipt.hidden = false;
    }
    chips.forEach((c, k) => c.addEventListener('click', () => {
      chips.forEach(x => x.setAttribute('aria-pressed', String(x === c)));
      pick = k; run = 0; if (sent) show();
    }));
    send.querySelector('button').addEventListener('click', () => {
      sent = true; send.hidden = true; show(); (out.querySelector('button') || chips[pick]).focus();
    });
    out.replaceChildren(); if (receipt) receipt.hidden = true; send.hidden = false;
  });
  document.querySelectorAll('.vz-notes').forEach(b => {  // a code figure's notes: on, or the bare lines
    const fig = b.closest('figure'); b.hidden = false;
    b.addEventListener('click', () => { const on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', String(on)); fig.classList.toggle('vz-bare', !on); });
  });
  // A card in place (BLOG_SOP R12): a [n] shows its source, "Measured on Penny" where the number comes from. Without
  // the script both links jump to the list; with it, the card has that jump, and the list a way back.
  const esc = t => t.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  let card = null, from = null, pinned = false, shut = 0;
  function close(back) {
    if (!card) return;
    card.remove(); card = null; from.setAttribute('aria-expanded', 'false');
    if (back) from.focus();
    from = null; pinned = false;
  }
  function jump(src, href) {  // the list item gets a link back to the sentence you were reading
    document.querySelectorAll('.bl-back').forEach(b => b.remove());
    const li = document.querySelector(href);
    if (!li) return;
    const b = document.createElement('a'); b.href = '#'; b.className = 'bl-back'; b.textContent = '↑ Back to where you were';
    b.addEventListener('click', e => { e.preventDefault(); b.remove(); src.scrollIntoView({block: 'center'}); src.focus({preventScroll: true}); });
    li.append(b);
  }
  function cardFor(a) {
    if (a.closest('.bl-cite')) {
      const n = a.getAttribute('href').slice(5), li = document.getElementById('ref-' + n);
      if (!li) return '';
      const go = li.querySelector('a'), arch = li.querySelector('.bl-arch');
      return '<p class="bl-k"><b>[' + n + ']</b> ' + esc(li.dataset.meta || '') + '</p><p class="bl-t">“' + esc(go.textContent) + '”</p>'
        + '<p class="bl-go"><a href="' + esc(go.href) + '" rel="noopener">Open the article ↗</a>'
        + (arch ? '<span aria-hidden="true">·</span><a href="' + esc(arch.href) + '" rel="noopener">archived copy ↗</a>' : '')
        + '<a class="bl-ref-jump" href="#ref-' + n + '" data-jump>In the references</a></p>';
    }
    const li = document.querySelector(a.getAttribute('href'));
    if (!li) return '';
    const what = li.cloneNode(true), src = what.querySelector('.bl-src');
    if (src) src.remove();
    what.querySelectorAll('.bl-back').forEach(b => b.remove());
    return '<p class="bl-k"><b>Measured on Penny</b></p><p>' + what.innerHTML.trim() + '</p>'
      + '<p class="bl-go">' + (src ? src.innerHTML : '')
      + '<a class="bl-ref-jump" href="' + a.getAttribute('href') + '" data-jump>See all our measurements</a></p>';
  }
  function open(a) {
    if (from === a) return;
    close();
    const inner = cardFor(a);
    if (!inner) return;
    from = a; a.setAttribute('aria-expanded', 'true');
    card = document.createElement('div'); card.className = 'bl-card'; card.id = 'bl-card';
    card.setAttribute('role', 'group'); card.setAttribute('aria-label', a.closest('.bl-cite') ? 'Reference ' + a.textContent : 'Measured on Penny');
    card.innerHTML = inner;
    (a.closest('.bl-cite') || a).after(card);
    const w = Math.min(360, innerWidth - 32), op = card.offsetParent.getBoundingClientRect(), r = a.getBoundingClientRect();
    card.style.width = w + 'px';
    card.style.left = (Math.max(16, Math.min(r.left - 16, innerWidth - 16 - w)) - op.left) + 'px';
    card.style.top = (r.bottom - op.top + 9) + 'px';
    card.style.setProperty('--caret', Math.max(12, Math.min(w - 22, r.left + r.width / 2 - card.getBoundingClientRect().left - 5)) + 'px');  // points at the number
    card.addEventListener('mouseenter', () => clearTimeout(shut));
    card.addEventListener('mouseleave', () => { if (!pinned) shut = setTimeout(close, 250); });
    card.querySelectorAll('[data-jump]').forEach(x => x.addEventListener('click', () => { const s = from; close(); jump(s, x.getAttribute('href')); }));
  }
  const hover = matchMedia('(hover: hover) and (pointer: fine)').matches;
  document.querySelectorAll('article .bl-cite a, article a.bl-ours').forEach(a => {
    a.setAttribute('aria-expanded', 'false'); a.setAttribute('aria-controls', 'bl-card');
    a.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      if (from === a && pinned) { close(); return; }
      open(a); pinned = true;
    });
    if (hover) {
      a.addEventListener('mouseenter', () => { clearTimeout(shut); shut = setTimeout(() => open(a), 120); });
      a.addEventListener('mouseleave', () => { clearTimeout(shut); if (!pinned) shut = setTimeout(close, 250); });
    }
  });
  document.addEventListener('click', e => { if (card && !card.contains(e.target) && !from.contains(e.target)) close(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && card) close(true); });
  document.querySelectorAll('.bl-play[data-kind="runs"]').forEach(card => {  // one case run again and again
    const runs = JSON.parse(card.dataset.runs), n = runs.length, tiles = [...card.querySelectorAll('.pl-runs li')];
    const out = card.querySelector('.pl-out'), tally = card.querySelector('.pl-tally'), key = card.querySelector('.pl-key');
    const [once, all] = card.querySelectorAll('.pl-send button');
    let k = 0;
    function draw(say) {
      tiles.forEach((t, i) => {
        const r = i < k ? runs[i] : null;
        t.className = r ? (r.ok ? 'ok' : 'no') : '';
        t.firstChild.textContent = r ? (r.ok ? '✓' : '✗') : String(i + 1);
        t.lastChild.textContent = 'Run ' + (i + 1) + (r ? (r.ok ? ' passed' : ' failed') : ' not run yet');
      });
      const r = say === undefined ? null : runs[say];
      out.innerHTML = r ? '<div class="pl-chat"><div class="pl-pn' + (r.ok ? '' : ' pl-bad') + '"><b>Penny, run ' + (say + 1) + ' · '
        + (r.ok ? 'passed' : 'failed') + '</b>' + r.html + '</div></div>' + (r.ok ? '' : '<p class="pl-why">Why it failed: ' + r.why + '</p>') : '';
      const some = runs.slice(0, k).some(x => x.ok), every = runs.slice(0, k).every(x => x.ok);
      tally.hidden = key.hidden = !k;
      tally.innerHTML = '<span>pass@' + k + ' ' + (some ? '✓' : '✗') + '</span><span>pass^' + k + ' ' + (every ? '✓' : '✗') + '</span>';
      once.textContent = k < n ? (k ? 'Run again' : 'Run once') : 'Start over';
      all.hidden = k >= n;
    }
    once.addEventListener('click', () => { if (k >= n) { k = 0; draw(); } else { k++; draw(k - 1); } });
    all.addEventListener('click', () => { k = n; const bad = runs.findIndex(x => !x.ok); draw(bad < 0 ? n - 1 : bad); once.focus(); });
    card.querySelector('.pl-send').hidden = false; draw();
  });
})();
// Share (BLOG_SOP F13, web/share.js): the pill by the byline and the row after the Try it card. A phone gets one button
// for its share sheet; Copy link puts the post's address on the clipboard.
(() => {
  if (!window.Share) return;
  const post = { url: location.origin + location.pathname, title: document.querySelector('article h1')?.textContent.trim() || document.title };
  document.querySelectorAll('[data-share]').forEach(b => Share.button(b, post));
  document.querySelectorAll('.bl-share').forEach(row => {
    if (Share.sys()) { row.classList.add('sys'); row.querySelector('.bl-sh-sys').hidden = false; }
    row.querySelector('[data-copy]')?.addEventListener('click', e => Share.copy(post.url, e.currentTarget));
  });
})();
"""


def _ref_when(d) -> str:
    """A reference's date as the page shows it: 2024-02-14 is Feb 14, 2024; "2024-02" is Feb 2024; else as written."""
    if isinstance(d, date):
        return f"{d:%b} {d.day}, {d.year}"
    s = str(d or "")
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return f"{date.fromisoformat(s + '-01'):%b %Y}"
    return s


def _course_box(p: dict) -> str:
    """The "From the course" box: the lesson's idea, word for word, and a link that opens that lesson."""
    c = p["course"]
    n, title, idea = p["course_lesson"]
    unit_n, _ = core_units()[c["unit"]]
    href = f"/learn/{c['unit']}#{c['lesson']}"
    press = c.get("press") or f"Open the lesson: {title}"
    return (f'<aside class="bl-course"><small>From the course · Unit {unit_n}, Lesson {n}: {html.escape(title)}</small>'
            f'<blockquote>“{_inline(idea)}”</blockquote><a href="{href}">{html.escape(press)} →</a></aside>')


def _track_body(p: dict) -> str:
    """A track post's body: [n] becomes a numbered link to reference n, [m1] the "Measured on Penny" label for
    `measured:` 1, and a [course] line the "From the course" box."""
    body = COURSE.sub(lambda m: "\n" + _course_box(p) + "\n", _figures(p, _asides(p["body"])))
    body = CITE.sub(lambda m: f'<sup class="bl-cite"><a href="#ref-{m.group(1)}" aria-label="reference {m.group(1)}">[{m.group(1)}]</a></sup>', body)
    # glued to its word: no gap before it, and a word joiner (U+2060, no width) so it never wraps to a line of its own,
    # even after a quote mark or a bracket, where the browser may break
    body = re.sub(r' *(<sup class="bl-cite">)', "\u2060\\1", body)
    body = OURS.sub(lambda m: f'<a class="bl-ours" href="#ours-{m.group(1)}">Measured on Penny</a>', body)
    return _tables(_md(body))


PATHLIKE = re.compile(r"[\w.-]+(?:/[\w.-]+)*/?")


def repo_link(path: str) -> str | None:
    """A file or folder of this repo as its page on GitHub, or None when it isn't one (a name like `chat()`)."""
    path = path.strip()
    if not PATHLIKE.fullmatch(path) or ("/" not in path and "." not in path) or path.startswith("."):
        return None
    f = ROOT / path.rstrip("/")
    if f.is_file():
        return f"{REPO}/blob/main/{path}"
    return f"{REPO}/tree/main/{path.rstrip('/')}" if f.is_dir() and path.rstrip("/") else None


KEEP = re.compile(r"(<a\b.*?</a>|<pre\b.*?</pre>|<h[1-6]\b.*?</h[1-6]>|<figcaption\b.*?</figcaption>|<p class=\"vz-title\".*?</p>)", re.S)


def _file_links(body_html: str) -> str:
    """A file named in prose, `agent/tools.py`, opens on GitHub (BLOG_SOP R13). Not in a link, a code block, a
    heading or a figure's own lines, and only for a file that's there."""
    def one(m: re.Match) -> str:
        url = repo_link(html.unescape(m.group(2)))
        return f'<a class="bl-file" href="{url}" rel="noopener">{m.group(0)}</a>' if url else m.group(0)
    return "".join(part if k % 2 else re.sub(r'<code( class="bl-tight")?>([^<]+)</code>', one, part)
                   for k, part in enumerate(KEEP.split(body_html)))


def gh_anchor(heading: str) -> str:
    """The anchor GitHub gives a Markdown heading: lower case, spaces to hyphens, other punctuation dropped."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


@lru_cache(maxsize=None)
def log_entries() -> dict[tuple[str, str], dict]:
    """benchmarks/LOG.md by (date, title): each entry's GitHub anchor and the run folders its Runs: line names."""
    out, cur = {}, None
    for line in (ROOT / "benchmarks" / "LOG.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"## (\d{4}-\d{2}-\d{2}) · (.+)", line):
            cur = out[(m.group(1), m.group(2).strip())] = {"anchor": gh_anchor(line[3:]), "runs": []}
        elif cur is not None and line.startswith("Runs:") and not cur["runs"]:
            for m in re.finditer(r"\[([^\]]+)\]\((?:benchmarks/)?runs/([^)/]+)/?\)|`(?:benchmarks/)?runs/([^`/]+)/?`", line):
                name = m.group(2) or m.group(3)
                if (ROOT / "benchmarks" / "runs" / name).is_dir():
                    cur["runs"].append((m.group(1) or re.sub(r"^\d{4}-\d{2}-\d{2}-\d{4}-", "", name), name))
    return out


def measured_entry(m: dict) -> dict | None:
    """A `measured:` item whose `where:` is a LOG entry ("benchmarks/LOG.md, date, title"): that entry, else None."""
    w = re.fullmatch(r"benchmarks/LOG\.md, (\d{4}-\d{2}-\d{2}), (.+)", m["where"].strip())
    if not w:
        return None
    date, title = w.group(1), w.group(2).strip()
    if (date, title) not in log_entries():
        title = title.strip('"')
    return {"date": date, "title": title, **log_entries()[(date, title)]}


def _ours_src(m: dict) -> str:
    """Where a measurement comes from, as links: a LOG entry and its runs, else the first file it names."""
    e = measured_entry(m)
    if e:
        runs = ", ".join(f'<a href="{REPO}/tree/main/benchmarks/runs/{name}" rel="noopener">{html.escape(label)}</a>' for label, name in e["runs"])
        return (f'<span class="bl-src">{_ref_when(date.fromisoformat(e["date"]))} · <a class="bl-log" href="{REPO}/blob/main/benchmarks/LOG.md#{e["anchor"]}" rel="noopener">'
                f'The log entry ↗</a>' + (f' · Runs: {runs}' if runs else "") + "</span>")
    where = html.escape(m["where"])
    for tok in re.findall(r"[\w./-]+", m["where"]):
        if url := repo_link(tok.rstrip(".,")):
            t = tok.rstrip(".,")
            where = where.replace(t, f'<a href="{url}" rel="noopener">{t}</a>', 1)
            break
    return f'<span class="bl-src">{where}</span>'


def _archived(r: dict) -> str:
    """A link to the Wayback Machine's copy (`archive:`), so a source that moves or goes still reads as it did."""
    return f' · <a class="bl-arch" href="{html.escape(r["archive"])}" rel="noopener">archived copy</a>' if r.get("archive") else ""


def _refs(p: dict) -> str:
    refs = "".join(
        f'<li id="ref-{n}" data-meta="{html.escape(" · ".join(x for x in (r.get("by", ""), _ref_when(r.get("date"))) if x))}">'
        f'<a href="{html.escape(r["url"])}" rel="noopener">{html.escape(r["title"])}</a>'
        f'<span class="bl-src">{html.escape(" · ".join(x for x in (r.get("by", ""), _ref_when(r.get("date"))) if x))}{_archived(r)}</span></li>'
        for n, r in enumerate(p.get("refs", []), 1))
    ours = "".join(f'<li id="ours-{n}">{_inline(m["what"])} {_ours_src(m)}</li>' for n, m in enumerate(p.get("measured", []), 1))
    if not refs and not ours:  # a post from the owner's talk: only what the talk says (BLOG_SOP P14)
        return ""
    return ('<section class="bl-refs"><h2 id="refs">References</h2>' + (f"<ol>{refs}</ol>" if refs else "")
            + (f'<h2 id="ours">Our measurements</h2><ol class="bl-ours-list">{ours}</ol>' if ours else "") + "</section>")


def _unit_chips(p: dict) -> str:
    return '<div class="bl-units">' + "".join(
        f'<a href="{"/agent" if k == "agent" else f"/learn/{k}"}">Unit {n} · {html.escape(name)}</a>' for k, n, name in p["unit_list"]) + "</div>"



SHARE_JS = (ROOT / "web" / "share.js").read_text(encoding="utf-8")  # the menu and the phone's share sheet, inlined
_UP = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
       'stroke-linejoin="round"><path d="M12 15V4m-4 4 4-4 4 4M6 12v7h12v-7"/></svg>')
_LINK = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
         'stroke-linejoin="round"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>')


def share_links(url: str, title: str) -> list[tuple[str, str, str]]:
    """A post's share links, the same as web/share.js makes for its menu: each site's own share page, with the post's
    address (LinkedIn and X show its share picture) and its title. No script of theirs on our page."""
    q = lambda t: quote(t, safe="")  # noqa: E731
    return [("li", "Post on LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={q(url)}"),
            ("x", "Post on X", f"https://x.com/intent/post?text={q(title)}&url={q(url)}"),
            ("bsky", "Post on Bluesky", f"https://bsky.app/intent/compose?text={q(title + ' ' + url)}")]


def _share_btn() -> str:
    """Share at the end of a post's byline (BLOG_SOP F13): web/share.js opens the menu or the phone's share sheet."""
    return f' · <button type="button" class="bl-sh" data-share aria-haspopup="menu" aria-expanded="false">{_UP}Share</button>'


def tool_share(key: str) -> str:
    """What sits beside a free tool's title, {SHARE} in its page: the GitHub mark, which opens the tool's own code so people
    see it's open source (the owner, 2026-12-30), the Share pill, as a post's is by its byline (BLOG_SOP F13), and Quiz
    where the tool has one. TOOL_SHARE_JS gives Share the tool's address and its card's line (free_tools.CARDS)."""
    from workshop import free_tools, tool_quiz  # free_tools imports this module, so not at the top
    title = html.escape(free_tools.CARDS[key][0])
    name = html.escape(next(t[1] for t in free_tools.TOOLS if t[-1] == key))
    return (f'<a class="bl-sh tl-gh" href="{REPO}/blob/main/web/tools/{key}.js" rel="noopener" title="Open source: the code on GitHub" '
            f'aria-label="{name}: the code on GitHub">{GH_MARK}</a>'
            f'<button type="button" class="bl-sh" data-share data-title="{title}" aria-haspopup="menu" '
            f'aria-expanded="false">{_UP}Share</button>{tool_quiz.pill(key)}')


def tool_course(course) -> str:
    """A free tool's Learn why list of lessons, {COURSE}: each (href, "Unit 3, lesson 1: Why models hallucinate", what)
    reads "Why models hallucinate (Unit 3, lesson 1): what", the lesson's title as the link. Its unit first gave each
    line two colons (the RAG simulator's review, 2026-12-18)."""
    def li(href, name, what):
        where, title = name.split(": ", 1)
        return f'<li><a href="{href}">{html.escape(title)}</a> ({html.escape(where)}): {html.escape(what)}</li>'
    return "".join(li(*c) for c in course)


# web/share.js and the pill's binding, on each free tool's page before its own script: a game's end-screen Share calls
# Share.press with its own words. A tool that keeps its state in the address (the ROI calculator's numbers) sets
# window.shareUrl, asked at the press, so the link opens on that state.
TOOL_SHARE_JS = "<script>" + SHARE_JS + """
(() => {
  if (!window.Share) return;
  document.querySelectorAll('.tl-title [data-share]').forEach(b => Share.button(b, () => ({
    url: window.shareUrl ? window.shareUrl() : location.origin + location.pathname, title: b.dataset.title || document.title })));
})();
</script>"""


def share_row(url: str, title: str) -> str:
    """After the Try it card (before the FAQ when a post has none): Copy link and the three posts in a row, or on a
    phone one button for its share sheet (BLOG_SOP F13)."""
    icon = {"li": '<span class="sh-in" aria-hidden="true">in</span>', "x": '<b class="sh-gl" aria-hidden="true">𝕏</b>',
            "bsky": '<span class="sh-gl" aria-hidden="true">🦋</span>'}
    row = "".join(f'<a href="{html.escape(href)}" data-to="{k}" target="_blank" rel="noopener nofollow">{icon[k]}{label}</a>'
                  for k, label, href in share_links(url, title))
    return (f'<section class="bl-share" aria-label="Share this post"><p><b>Found this useful?</b> Pass it to someone building an agent.</p>'
            f'<div class="bl-sh-row"><button type="button" data-copy>{_LINK}Copy link</button>{row}</div>'
            f'<button type="button" class="bl-sh-sys" data-share hidden>{_UP}Share this post</button></section>')


def render_post(p: dict, base: str) -> str:
    url = f"{base}/blog/{p['slug']}"
    all_posts = posts()
    units = [q for q in all_posts if q.get("unit")]
    # Before and after: the unit posts go in unit order, a track post's neighbours are the posts in its track
    series = [q for q in all_posts if q.get("track") == p["track"]] if p.get("track") else units
    i = next((k for k, q in enumerate(series) if q["slug"] == p["slug"]), None)
    prev_ = series[i - 1] if i else None
    next_ = series[i + 1] if i is not None and i + 1 < len(series) else None
    guide = pillar()
    crumbs = [("Home", f"{base}/"), ("Blog", f"{base}/blog"), (p["title"], url)]
    ld = [{
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["description"],
        "datePublished": p["date"].isoformat(), "dateModified": p["updated"].isoformat(),
        "author": author(base), "publisher": publisher(base),
        "mainEntityOfPage": url, "url": url, "inLanguage": "en", "wordCount": p["words"],
        "keywords": ", ".join(p.get("keywords", [])), "isPartOf": {"@type": "Blog", "name": f"{SITE_NAME} blog", "url": f"{base}/blog"},
        **({"about": {"@type": "Thing", "name": p["about"]}} if p.get("about") else {}),
        "isAccessibleForFree": True,
        **({"image": {"@type": "ImageObject", "url": f"{base}/static/og/{p['slug']}.jpg", "width": OG_SIZE[0], "height": OG_SIZE[1]}}
           if (OG / f"{p['slug']}.jpg").is_file() else {}),
        **({"citation": [{"@type": "CreativeWork", "name": c["title"], "url": c["url"],
                          **({"publisher": {"@type": "Organization", "name": c["by"]}} if c.get("by") else {})}
                         for c in p.get("refs") or p["sources"]]} if p.get("refs") or p.get("sources") else {}),
        **({"articleSection": p["track_name"]} if p.get("track") else {}),
    }, {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": n, "name": name, "item": href} for n, (name, href) in enumerate(crumbs, 1)],
    }]
    if p.get("faq"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": _plain(f["a"])}} for f in p["faq"]]})
    if p.get("pillar"):
        ld.append({"@context": "https://schema.org", "@type": "Course", "name": COURSE_NAME,
                   "description": SITE_LINE, "provider": publisher(base), "url": f"{base}/units",
                   "isAccessibleForFree": True, "inLanguage": "en",
                   "hasPart": [{"@type": "CreativeWork", "name": q["unit_name"], "url": f"{base}{_unit_link(q)}"} for q in units]})
    extra = (f'<link rel="alternate" type="text/markdown" href="/blog/{p["slug"]}.md">'
             f'<meta property="article:published_time" content="{p["date"].isoformat()}">'
             f'<meta property="article:modified_time" content="{p["updated"].isoformat()}">')
    body = _track_body(p) if p.get("track") else _tables(_md(_figures(p, _asides(p["body"]))))
    body = blog_story.prompts(body) if p.get("story") else _leads(body)  # a story's first lines aren't answers to bold
    body = re.sub(r"<code>([^<]*)</code>(?=[.,;:!?)])", r'<code class="bl-tight">\1</code>', body)  # no gap before a stop
    body = _file_links(body)
    toc_side, toc_in = _toc(body, bool(p.get("faq")))
    body, pops = _terms(body, p["title"])
    body = _hashes(body)
    body = _kickers(body, p.get("kickers") or [])
    where = ""  # on a phone, the section you're in, under the header bar; it opens On this page
    if toc_in:
        lis = re.search(r"<ol.*</ol>", toc_in).group(0)
        where = ('<button type="button" class="vz-here" popovertarget="vz-where" hidden><small></small><span></span><i>On this page</i></button>'
                 f'<nav id="vz-where" popover class="vz-where" aria-label="On this page"><h2>On this page</h2>{lis}</nav>')
    # The Try box opens the lesson the post names, not the unit's first page (T6): p["press"], from _press
    try_it, go = "", p.get("press")
    if p.get("story"):  # it sends a reader to the piece, not to a unit
        go = {"href": story_piece(p)[0], "label": f"Open the {story_piece(p)[1]}"}
    elif p.get("track") and go:
        rest = [u for u in p["unit_list"] if u[0] != go["unit"]]
        try_it = (f'<section class="bl-try"><h2>Try it in the course</h2><p>{_inline(p.get("try", "Each unit lets you do this on a working agent, in your browser."))}</p>'
                  f'<a class="bl-btn" href="{go["href"]}">{html.escape(go["label"])}</a>'
                  + (_unit_chips({"unit_list": rest}) if rest else "") + "</section>")
    elif p.get("unit") and go:
        # the box's heading names the unit, so its button names only the lesson: short enough for one line on a phone
        try_it = (f'<section class="bl-try"><h2>Try it in Unit {p["unit_n"]}: {html.escape(p["unit_name"])}</h2>'
                  f'<p>{_inline(p.get("try", "Read less, press more: the unit lets you do this on a working agent, in your browser."))}</p>'
                  f'<a class="bl-btn" href="{go["href"]}">{html.escape(go.get("short", go["label"]))}</a></section>')
    faq = ""
    if p.get("faq"):
        faq = (f'<section class="bl-faq"><h2 id="faq">{FAQ_TITLE}</h2>'
               + "".join(f'<h3>{html.escape(f["q"])}</h3><p>{_inline(f["a"])}</p>' for f in p["faq"]) + "</section>")
    further = ""
    if p.get("sources"):  # the popular pieces the post builds on (BLOG_SOP.md step 2.4), with what it adds
        further = ('<section class="bl-further"><h2 id="further">Further reading</h2><ul>' + "".join(
            f'<li><a href="{html.escape(c["url"])}" rel="noopener">{html.escape(c["title"])}</a>'
            + (f' <span class="bl-src">{html.escape(c["by"])}{_archived(c)}</span>' if c.get("by") else "")
            + (f'<br><small>{_inline(c["note"])}</small>' if c.get("note") else "") + "</li>"
            for c in p["sources"]) + "</ul></section>")
    if p.get("track"):
        further = _refs(p)
    tag = lambda q: q["kind"] if q.get("track") else f"Unit {q['unit_n']}"
    nxt = ""
    if prev_ or next_:
        nxt = f'<nav class="bl-next" aria-label="More in {html.escape(p.get("track_name", "the series"))}">' + (
            f'<a href="/blog/{prev_["slug"]}"><small>← {tag(prev_)}</small>{html.escape(prev_["title"])}</a>' if prev_ else "") + (
            f'<a href="/blog/{next_["slug"]}"><small>{tag(next_)} →</small>{html.escape(next_["title"])}</a>' if next_ else "") + "</nav>"
    # The side column: On this page, then one link to the unit the post uses. No list of other posts: it would only
    # grow (the owner, 2026-12-10); the blog's front page and the prev/next links under the post carry them (BLOG_SOP F11).
    learn = f'<a href="{go["href"]}">{html.escape(go["label"])} →</a>' if go else ""
    side = (f'<aside class="bl-side">{toc_side}'
            + (f'<div class="bl-learn"><h2>{"Try it" if p.get("story") else "Learn by doing"}</h2>{learn}</div>' if learn else "") + "</aside>")
    deck = p.get("deck")
    if deck:
        ld.append(blog_deck.ld(p, url, base))
        extra += blog_deck.CSS
    if p.get("story"):
        extra += blog_story.CSS
    tags = {"BlogPosting": "post", "BreadcrumbList": "crumbs", "FAQPage": "faq", "Course": "course", "VideoObject": "video"}
    for thing in ld:
        thing.pop("@context", None)
        thing["@id"] = f"{url}#{tags[thing['@type']]}"
    graph = {"@context": "https://schema.org", "@graph": ld}
    head = (f'<h1>{html.escape(p["title"])}</h1>' + (f'<p class="bl-dek">{_inline(p["dek"])}</p>' if p.get("dek") else "")
            + '\n<p class="bl-by">' + (f'<i>{html.escape(p["kind"])}</i> · ' if p.get("kind") else "")
            + f'By <a href="/about" rel="author">{OWNER}</a> · <time datetime="{p["date"].isoformat()}">{_when(p["date"])}</time> · {p["minutes"]} min read{_share_btn()}</p>')
    return (_head(f'{p.get("seo_title") or p["title"]} | {SITE_NAME}', p["description"], url, kind="article", extra=extra, ld=_ld(graph),
                  image=_og_tags(og_card(p), base))
            + f"""<body>{_bar("blog", '<div class="vz-prog" aria-hidden="true"></div>' + where)}<main class="bl-wrap">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/blog">Blog</a> › {html.escape(p.get("crumb") or p["title"])}</nav>
{blog_deck.top(p, head) if deck else ""}<div class="bl-post"><article>
{"" if deck else head}
{"" if p.get("dek") else f'<div class="bl-tldr"><b>In short</b><p>{_inline(p["tldr"])}</p></div>'}{_hero(p)}{_cards(p)}{toc_in}
{body}{try_it}{share_row(url, p["title"])}{faq}{further}{nxt}{pops}
</article>{side}</div></main>{FOOT}<script>{SHARE_JS}{BLOG_JS}</script>{blog_deck.JS if deck else ""}{blog_story.JS if p.get("story") else ""}</body></html>""")


def story_piece(p: dict) -> tuple[str, str]:
    """The Art piece a story post is about: its address and its name (`story:` is the piece's key in workshop/art.py)."""
    from workshop import art  # it imports this module, so not at the top
    return next((path, name) for path, name, _, _, key, _ in art.PIECES if key == p["story"])


def _kickers(body: str, kicks: list) -> str:
    """A small label over each body heading, in order (kickers: ["01 / The $1 deal", ...], BLOG_SOP R15): it rides on the
    h2 as data-kick and CSS draws it, so the On this page list, the # links and the heading's own words stay as they
    were. The post's test checks there is one per heading."""
    hs = iter(kicks)
    def one(m):
        k = next(hs, None)
        return m.group(0) if k is None else f'<h2 id="{m.group(1)}" data-kick="{html.escape(k)}">'
    return re.sub(r'<h2 id="([^"]+)">', one, body)


def _hero(p: dict) -> str:
    """The post's drawn picture under the short answer, or under the byline when the post has a sub line (hero: {file,
    text}): HTML/SVG from blog/figures/, its words for a screen reader (BLOG_SOP P11). A drawing, never a stock photo,
    and no credit line under it (the owner, 2026-12-10)."""
    h = p.get("hero")
    if not h or p.get("deck"):  # a post with a video opens on it; its print is for the /blog card and the share picture
        return ""
    art = stamp_art((FIGURES / h["file"]).read_text(encoding="utf-8").strip())
    return f'<div class="bl-hero" role="img" aria-label="{html.escape(h["text"])}">{art}</div>\n'


@lru_cache(maxsize=256)
def _art_hash(name: str, mtime_ns: int) -> str:
    return hashlib.sha1((ROOT / "web" / "art" / name).read_bytes()).hexdigest()[:8]


def stamp_art(text: str) -> str:
    """Every /static/art/<file> URL in text, with ?v= and a hash of the file: a redrawn hero print gets a new URL, so a
    browser that cached the old one fetches the new one (it kept showing the old Air Canada print, 2026-12-12). A hash,
    not the file's time, so the URL is the same on every clone and in the public copy."""
    def one(m):
        f = ROOT / "web" / "art" / m[1]
        return f"{m[0]}?v={_art_hash(m[1], f.stat().st_mtime_ns)}" if f.is_file() else m[0]
    return re.sub(r"/static/art/([\w.-]+\.(?:webp|png|jpe?g|svg))(?!\?)", one, text)


def hero_srcs(p: dict) -> tuple[str, str] | None:
    """The 720- and 1440-wide copies of a post's hero print, read from its hero: file (BLOG_SOP P11)."""
    h = p.get("hero")
    if not h:
        return None
    m = re.search(r'srcset="(\S+) 720w, (\S+) 1440w"', stamp_art((FIGURES / h["file"]).read_text(encoding="utf-8")))
    return (m[1], m[2]) if m else None


def hero_img(p: dict, cls: str = "", eager: bool = False) -> str:
    """A post's hero print on the /blog list. alt is empty: the card's title, in the same link, says where it goes."""
    s = hero_srcs(p)
    if not s:
        return ""
    klass = f' class="{cls}"' if cls else ""
    lazy = "" if eager else ' loading="lazy"'
    return (f'<img{klass} alt="" src="{s[0]}" srcset="{s[0]} 720w, {s[1]} 1440w" '
            f'sizes="(max-width: 700px) calc(100vw - 32px), 520px" width="720" height="240"{lazy} decoding="async">')


def list_stat(p: dict) -> dict:
    """The key number a /blog card shows: the post's first one its title doesn't already say."""
    return next((k for k in p["cards"] if _num(k["n"]) not in p["title"]), p["cards"][0])


def render_index(base: str) -> str:
    url = f"{base}/blog"
    guide = pillar()
    fresh = new_posts()
    new = lambda p: '<span class="bl-new">New</span>' if p["slug"] in fresh else ""

    shown = itertools.count()  # cards in page order: the first row (two on a laptop) is on the first screen

    def card(p: dict) -> str:  # a track post: the section names its kind
        # The post's own hero print across the top (the owner, 2026-12-12: each post's subject now tells the cards apart;
        # before, the only picture was the share card, its title again). Then a key number, and one plain date, the day it
        # was first published (the owner, 2026-12-11: the last update put one rewrite's day on every card).
        k, d = list_stat(p), p["date"]
        when = f'<time datetime="{d.isoformat()}">{d:%b} {d.day}, {d.year}</time>'
        return (f'<li><a href="/blog/{p["slug"]}">{hero_img(p, "bl-pic", eager=next(shown) < 2)}<span><b>{new(p)}{html.escape(p["title"])}</b>'
                f'<span class="bl-stat"><em>{html.escape(_num(k["n"]))}</em> {_inline(k["text"])}</span>'
                f'<small class="bl-meta">{when} · {p["minutes"]} min read</small></span></a>{_unit_chips(p) if p["unit_list"] else ""}</li>')

    def unit_row(p: dict) -> str:  # a unit post: its number, the unit's name, the question
        return (f'<li><a href="/blog/{p["slug"]}"><span class="bl-n"><span class="bl-sr">Unit </span>{p["unit_n"]}</span><span>'
                f'<small>{new(p)}<i>{html.escape(p["unit_name"])}</i> · {p["minutes"]} min</small><b>{html.escape(p["title"])}</b></span></a></li>')

    groups = [(k, name, blurb, [p for p in posts() if p.get("track") == k]) for k, (name, blurb) in TRACKS.items()]
    groups.append((*UNIT_TRACK, [p for p in posts() if p.get("unit")]))
    groups = [g for g in groups if g[3]]
    # each chip says how many posts it jumps to, and that it jumps down the page
    chips = "".join(f'<a href="#{k}" aria-label="{html.escape(name)} {len(ps)} posts">{html.escape(name)}<b>{len(ps)}</b><i aria-hidden="true">↓</i></a>'
                    for k, name, _, ps in groups)
    feature = ""
    if guide:
        img = hero_img(guide)  # its hero print, not its share card (the title again, in small type)
        feature = (f'<a class="bl-feature" href="/blog/{guide["slug"]}"><div><small>Start here · The guide · {guide["minutes"]} min read</small>'
                   f'<b>{html.escape(guide["title"])}</b><span>{html.escape(guide["description"])}</span></div>{img}</a>')
    items = "".join(f'<h2 class="bl-track" id="{k}">{html.escape(name)}</h2><p>{html.escape(blurb)}</p>'
                    + (feature if k == UNIT_TRACK[0] else "")  # the guide heads the units it links
                    + (f'<ol class="bl-ulist">{"".join(unit_row(p) for p in ps)}</ol>' if k == UNIT_TRACK[0] else
                       f'<ul class="bl-list bl-grid">{"".join(card(p) for p in ps)}</ul>') for k, name, blurb, ps in groups)
    ld = _ld({"@context": "https://schema.org", "@type": "Blog", "name": f"{SITE_NAME} blog", "url": url, "description": SITE_LINE,
              "publisher": publisher(base),
              "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{base}/blog/{p['slug']}",
                            "datePublished": p["date"].isoformat(), "dateModified": p["updated"].isoformat()} for p in posts()]})
    title = "AI support agents: cases, trends, costs and how they work"
    desc = ("Deep dives on AI customer support agents: real cases, trends and standards, costs and ROI, and how the parts work, "
            "each shown on an agent you build.")
    return (_head(f"{title} | {SITE_NAME} blog", desc, url, extra='<link rel="alternate" type="text/plain" href="/llms.txt">', ld=ld,
                  image=_og_tags(og_card(None), base))
            + f"""<body>{_bar("blog", hub=True)}<main class="bl-wrap">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Blog</nav>
<h1>Blog</h1>
<p class="bl-by">Real cases, costs and how AI support agents work. Most posts link the unit where you try it.</p>
<nav class="bl-chips" aria-label="Jump to a track">{chips}</nav>{items}</main>{FOOT}</body></html>""")


# ---- the routes -----------------------------------------------------------------

@router.get("/blog", response_class=HTMLResponse)
def blog_index(request: Request):
    return HTMLResponse(render_index(base_url(request)))


@router.get("/blog/feed.xml")
def blog_feed(request: Request):
    base = base_url(request)
    ps = sorted(posts(), key=lambda p: p["updated"], reverse=True)
    stamp = lambda d: datetime(d.year, d.month, d.day, tzinfo=timezone.utc).isoformat()
    esc = lambda s: html.escape(str(s), quote=True)
    entries = "".join(f"""<entry><title>{esc(p["title"])}</title><link href="{base}/blog/{p["slug"]}"/><id>{base}/blog/{p["slug"]}</id>
<published>{stamp(p["date"])}</published><updated>{stamp(p["updated"])}</updated><summary>{esc(p["description"])}</summary></entry>""" for p in ps)
    xml = f"""<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>{SITE_NAME} blog</title>
<subtitle>{esc(SITE_LINE)}</subtitle><link href="{base}/blog/feed.xml" rel="self"/><link href="{base}/blog"/><id>{base}/blog</id>
<updated>{stamp(ps[0]["updated"]) if ps else stamp(date.today())}</updated><author><name>{SITE_NAME}</name></author>{entries}</feed>"""
    return Response(xml, media_type="application/atom+xml")


def _after_first_section(body: str, line: str) -> str:
    """The body with `line` just before its second ## heading (outside code), or at its end if it has fewer.

    The course line goes here, not under the byline: an answer engine that met it first read the post as a course
    pitch and passed it over, cited in 3 of 9 runs with it on top and 5 of 9 with it here (BLOG_SOP F4, 2026-12-13)."""
    lines, fence, seen = body.split("\n"), False, 0
    for i, l in enumerate(lines):
        fence ^= l.startswith("```")
        if not fence and l.startswith("## "):
            seen += 1
            if seen == 2:
                return "\n".join(lines[:i] + [line, ""] + lines[i:])
    return f"{body}\n\n{line}"


def post_markdown(p: dict, base: str) -> str:
    """A post as one Markdown file: title, the short answer, the body, the FAQ, and where to try it."""
    body = _figures(p, _asides(p["body"], text=True), text=True, base=base).strip()
    if p.get("track"):
        if p.get("course"):
            n, title, idea = p["course_lesson"]
            c = p["course"]
            body = COURSE.sub(f"> From the course, Unit {core_units()[c['unit']][0]}, Lesson {n} ({title}): \"{idea}\" "
                              f"{base}/learn/{c['unit']}#{c['lesson']}", body)
        body = OURS.sub("(measured on Penny)", body)
    out = [f"# {p['title']}", "", f"> {p['tldr']}", ""]
    if p.get("cards"):
        out += [f"- **{_num(c['n'])}** {_md_plain(c['text'])}" for c in p["cards"]] + [""]
    out += [
           f"By {OWNER} ({base}/about). Published {p['date'].isoformat()}, updated {p['updated'].isoformat()}. Source: {base}/blog/{p['slug']}", "",
           _after_first_section(body, cast_text(base)) if names_a_customer("\n".join(out) + body) else body]
    go = p.get("press")
    where = go and (f"Unit {go['n']}, Lesson {go['lesson'][0]} ({go['lesson'][1]})" if go["lesson"] else f"Unit {go['n']}, {go['name']}")
    if p.get("track") and go:
        out += ["", f"## Try it in the course", "", f"{_md_plain(p.get('try', ''))} {where}: {base}{go['href']}".strip()]
    elif p.get("unit") and go:
        out += ["", f"## Try it in Unit {p['unit_n']}: {p['unit_name']}", "", f"{_md_plain(p.get('try', ''))} {where}: {base}{go['href']}".strip()]
    if p.get("faq"):
        out += ["", f"## {FAQ_TITLE}"] + [f"\n### {f['q']}\n\n{f['a']}" for f in p["faq"]]
    if p.get("sources"):
        out += ["", "## Further reading", ""] + [f"- [{c['title']}]({c['url']})" + (f" (archived copy: {c['archive']})" if c.get("archive") else "")
                                                     + (f": {c['note']}" if c.get("note") else "") for c in p["sources"]]
    if p.get("refs"):
        out += ["", "## References", ""] + [
            f"{n}. [{r['title']}]({r['url']})" + "".join(f", {x}" for x in (r.get("by"), _ref_when(r.get("date"))) if x)
            + (f" (archived copy: {r['archive']})" if r.get("archive") else "")
            for n, r in enumerate(p["refs"], 1)]
    if p.get("measured"):
        out += ["", "## Our measurements", ""] + [f"- {m['what']} ({m['where']})" for m in p["measured"]]
    return "\n".join(out).rstrip() + "\n"


@router.get("/blog/{slug}.md")
def blog_post_md(slug: str, request: Request):
    p = post(slug)
    if p is None:
        raise HTTPException(404, "No such post")
    return _md_response(p, base_url(request))


def _md_response(p: dict, base: str) -> PlainTextResponse:
    """The Markdown copy: the same words as the page, kept out of the index so it never competes with it."""
    return markdown_response(post_markdown(p, base), f"{base}/blog/{p['slug']}")


def markdown_response(text: str, canonical: str) -> PlainTextResponse:
    """A page's Markdown copy for agents: noindex, pointing at the page it copies, so it never competes with it."""
    return PlainTextResponse(text, media_type="text/markdown; charset=utf-8", headers={
        "X-Robots-Tag": "noindex", "Link": f"<{canonical}>; rel=\"canonical\"", "Vary": "Accept"})


def wants_markdown(request: Request) -> bool:
    """An agent asked for Markdown at the page's own address (Accept: text/markdown)."""
    return "text/markdown" in request.headers.get("accept", "")


def tool_page(request: Request, render, path: str) -> Response:
    """A free tool's page, or its words (free_tools.markdown) to an agent that asks for Markdown at the same address."""
    base = base_url(request)
    if wants_markdown(request):
        from workshop import free_tools  # it imports the tools, which import this module
        key = next(k for k, m in free_tools.MODULES.items() if m.PATH == path)
        return markdown_response(free_tools.markdown(key, base), f"{base}{path}")
    return HTMLResponse(render(base), headers={"Vary": "Accept"})


@router.get("/blog/{slug}", response_class=HTMLResponse)
def blog_post(slug: str, request: Request):
    p = post(slug)
    if p is None:
        raise HTTPException(404, "No such post")
    # An agent that asks for Markdown gets it at the same address
    if "text/markdown" in request.headers.get("accept", ""):
        return _md_response(p, base_url(request))
    return HTMLResponse(render_post(p, base_url(request)), headers={"Vary": "Accept"})


@router.get("/system-design")
def system_design():
    """The short address the YouTube video gives out."""
    return RedirectResponse("/blog/ai-agent-system-design", status_code=301)


# Pages worth finding, besides the blog: the front door, the course map, each unit, the glossary and the free tools.
# The Help desk, CRM, Traces, Monitor and Review are tools with made-up data, so they stay out of the sitemap.
def public_pages() -> list[str]:
    from workshop import art, learn  # here, so this module loads without the course
    return ["/", "/units", "/learn/plan", *(f"/learn/{k}" for k, _ in learn.LESSONS), "/agent",
            *(f"/learn/{k}" for k, _ in learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW), "/glossary", "/about", "/tools", "/tools/rag", "/tools/roi", "/tools/trace", "/tools/redteam", "/tools/decide", "/tools/detective", "/tools/chef",
            "/art", *(p for p, *_ in art.PIECES if p.startswith("/"))]


# The store (Copper Pot, made up) and its help articles: crawlers may read them and follow their links, but they stay
# out of search results and the sitemap, so a made-up shop with prices never shows up as a real one (the owner, 2026-12-18).
STORE = ("/shop", "/articles/")
INDEX = "index, follow, max-snippet:-1, max-image-preview:large"
NOINDEX = "noindex, follow"


def kept_out(path: str) -> bool:
    return path == "/shop" or path.startswith(("/shop/", *STORE[1:]))


# IndexNow (indexnow.org): tells Bing, Yandex, Naver and Seznam which pages changed, so they crawl them now. The key is
# public by design: it sits at /<key>.txt, which proves the pings come from this site. scripts/indexnow.py sends them.
INDEXNOW_KEY = "a312460e96f44be599be560759faaaf9"


@router.get(f"/{INDEXNOW_KEY}.txt", response_class=PlainTextResponse)
def indexnow_key():
    return INDEXNOW_KEY


@router.get("/sitemap.xml")
def sitemap(request: Request):
    base = base_url(request)
    rows = [(f"{base}/blog", max((p["updated"] for p in posts()), default=None))]
    rows += [(f"{base}/blog/{p['slug']}", p["updated"]) for p in posts()]
    from workshop import free_tools  # it imports this module, so not at the top
    days = {m.PATH: free_tools.updated(k) for k, m in free_tools.MODULES.items()}  # a tool's last commit
    days["/glossary"] = changed_on("GLOSSARY.md")
    rows += [(f"{base}{path}", days[path] if path in days else
              unit_changed(path.removeprefix("/learn/")) if path.startswith("/learn/") else None) for path in public_pages()]
    xml = "".join(f"<url><loc>{html.escape(u)}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>" for u, d in rows)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    + xml + "</urlset>", media_type="application/xml")


# Search engines, AI search, and agents fetching a page for a person are all welcome: the course is free and the
# point is to be found, in answers and in models alike.
AI_AGENTS = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "ClaudeBot", "Claude-SearchBot",
             "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended", "CCBot"]


# Not pages: the API, the phone line, and the team's tools, which show made-up customers and change as you work.
PRIVATE = ["/api/", "/phone/", "/desk", "/crm", "/traces", "/monitor", "/review", "/feedback", "/cart", "/checkout", "/orders", "/lab"]


@router.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Kai at 16, 32 and 48 px, where Bing and other crawlers look for a site's icon without reading the page."""
    return FileResponse(ROOT / "web" / "art" / "kai.ico", media_type="image/x-icon", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    base = base_url(request)
    named = "\n".join(f"User-agent: {a}" for a in AI_AGENTS)
    return (f"# {SITE_NAME}: a free course. Search engines, AI search and AI agents may read every page.\n"
            f"{named}\nUser-agent: *\nAllow: /\n" + "".join(f"Disallow: {path}\n" for path in PRIVATE) + f"\nSitemap: {base}/sitemap.xml\n")


def llms_txt(base: str) -> str:
    from workshop import learn
    guide = pillar()
    lines = [f"# {SITE_NAME}", "", f"> {COURSE_NAME}: {SITE_LINE[0].lower()}{SITE_LINE[1:]} Students build Penny, a small service agent in plain Python with no framework, "
             "for Copper Pot, a made-up home and kitchen store, and learn each part by switching it off and watching what breaks.", "",
             f"The course has {len(core_units())} core units (0 to {len(core_units()) - 1}) and {len(learn.GROW)} advanced ones. The blog has case studies and deep dives, "
             "with numbered references, and one post per unit. Each post "
             "links the unit where you try it in the browser. Every post is also available as Markdown at the same URL with .md added, "
             "and so is every unit: its lessons in words (each Read, Try it, takeaway and quick check), since the page runs them in the browser. "
             "So is every free tool: what it does, what its page draws and its questions. "
             f"An agent can also take the course through its MCP server at {base}/mcp (Streamable HTTP, read-only, no sign-in): "
             "the units, each lesson in words, the quick checks, a search of the course and the glossary.", "",
             "## For agents", "",
             f"- [MCP server]({base}/mcp): take the course from your own agent: the units, each lesson in words, the quick checks, "
             f"a search of the course and the glossary. Streamable HTTP, read-only, no sign-in. In Claude Code: "
             f"`claude mcp add --transport http agent-classroom {base}/mcp`",
             f"- The same server in the directories: [Glama]({GLAMA_CONNECTOR}) and the "
             f"[official MCP Registry]({MCP_REGISTRY_ENTRY}), as `{MCP_REGISTRY_NAME}`",
             f"- [Every post and every free tool in one file]({base}/llms-full.txt)",
             "- Any page of the course, the blog or the free tools as Markdown: add .md to its address, or ask for it with "
             "`Accept: text/markdown`", ""]
    if guide:
        lines += ["## Start here", "", f"- [{guide['title']}]({base}/blog/{guide['slug']}.md): {guide['description']}", ""]
    for k, (name, blurb) in TRACKS.items():
        ps = [p for p in posts() if p.get("track") == k]
        if ps:
            lines += [f"## {name}", "", blurb, ""] + [f"- [{p['title']}]({base}/blog/{p['slug']}.md): {p['description']}" for p in ps] + [""]
    lines += ["## The blog, one post per unit", ""]
    lines += [f"- [Unit {p['unit_n']}: {p['title']}]({base}/blog/{p['slug']}.md): {p['description']}" for p in posts() if p.get("unit")]
    lines += ["", "## The course", "", f"- [Roadmap]({base}/units.md): every unit in order, with what each one teaches",
              f"- [Glossary]({base}/glossary.md): every term the course uses, and the unit that teaches it",
              f"- [About]({base}/about.md): who made the course, {OWNER}",
              f"- [Tools]({base}/tools): the free tools and games below, each on one page",
              f"- [RAG simulator]({base}/tools/rag.md): a free tool to see chunking, search and the prompt in RAG, and break each on purpose",
              f"- [ROI calculator]({base}/tools/roi.md): a free tool to work out what an AI customer service agent saves, costs to run, and when it pays back",
              f"- [Trace simulator]({base}/tools/trace.md): a free tool to send an AI agent a message and watch her trace draw itself, span by span, then make a tool fail or a guardrail block",
              f"- [Red-team simulator]({base}/tools/redteam.md): a free tool to attack an AI service agent with the tricks in her evals, switch her two guards off and on, see her real replies, then decide if she's safe to ship",
              f"- [Decision model simulator]({base}/tools/decide.md): a free tool to race a decision model against an LLM judge on the same AI agent replies, then set the cut-offs that send only the unsure few to the judge",
              f"- [Trace Detective]({base}/tools/detective.md): a free game: read an AI agent's traces, find the span that caused each complaint, and say where the fix goes",
              f"- [Context Chef]({base}/tools/chef.md): a free game: pack an AI agent's context window with just what each customer asks, and watch what spills",
              f"- [The code on GitHub]({REPO}): the agent, the site and the course, to clone and run",
              f"- [Unit 0: Plan the job]({base}/learn/plan.md)"]
    lines += [f"- [Unit {i}: {name}]({base}/learn/{k}.md)" for i, (k, name) in enumerate(learn.LESSONS, 1)]
    lines += [f"- [Unit 7: Agent]({base}/agent): all the parts together, with a switch for each"]
    lines += [f"- [Unit {i}: {name}]({base}/learn/{k}.md)" for i, (k, name) in enumerate(learn.AFTER_LAUNCH + learn.LAUNCH, 8)]
    lines += ["", "## Optional", "", f"- [Every post and every free tool in one file]({base}/llms-full.txt)"]
    lines += [f"- [Unit {i}: {name}]({base}/learn/{k}.md): advanced" for i, (k, name) in enumerate(learn.GROW, 16)]
    return "\n".join(lines) + "\n"


@router.get("/llms.txt", response_class=PlainTextResponse)
def llms(request: Request):
    return PlainTextResponse(llms_txt(base_url(request)), media_type="text/markdown; charset=utf-8")


@router.get("/llms-full.txt", response_class=PlainTextResponse)
def llms_full(request: Request):
    base = base_url(request)
    from workshop import free_tools  # it imports this module, so not at the top
    docs = [post_markdown(p, base) for p in posts()] + [free_tools.markdown(k, base) for k in free_tools.MODULES]
    return PlainTextResponse(f"# {SITE_NAME}: every post and every free tool\n\n> {COURSE_NAME}: {SITE_LINE[0].lower()}{SITE_LINE[1:]}\n\n"
                             + "\n\n---\n\n".join(docs), media_type="text/markdown; charset=utf-8")


# ---- the course's pages: what search and AI agents read before any script runs ----------------------------------
# server.page() puts page_meta() in the head of the home page, Learn, each unit, the Agent page, the glossary and the
# store. A unit page and the glossary also get their words written into the HTML (unit_outline, glossary_list): the
# page's script then draws over them, so a student sees the same page, and a crawler that runs no script reads the
# lessons and the terms. `.ssr` is hidden once the head's script has marked the page `js`.

def page_meta(title: str, description: str, path: str, base: str, *, card: dict | None = None, ld: tuple = ()) -> str:
    """A description, the canonical address, Open Graph and X tags with a share picture, and JSON-LD."""
    t, d, url = html.escape(title), html.escape(description), f"{base}{path}"
    image = _og_tags(card or og_card("home"), base)
    return (f'<meta name="description" content="{d}">\n<link rel="canonical" href="{url}">\n'
            f'<meta name="robots" content="{NOINDEX if kept_out(path) else INDEX}">\n'
            f'<meta property="og:site_name" content="{SITE_NAME}"><meta property="og:type" content="website">'
            f'<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{url}">\n'
            f'<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">{image}'
            f'<meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">\n' + _ld(*ld))


def _crumbs(base: str, *rows: tuple[str, str]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": name, "item": f"{base}{path}"} for n, (name, path) in enumerate(rows, 1)]}


def home_meta(title: str, base: str) -> str:
    """The home page: who runs the site (Organization, with its founder) and the site itself (WebSite)."""
    org = {"@context": "https://schema.org", "@type": "Organization", "@id": f"{base}/#org", "name": SITE_NAME, "url": f"{base}/",
           "logo": {"@type": "ImageObject", "url": f"{base}{LOGO}", "width": 512, "height": 512}, "description": HOME_LINE,
           "founder": author(base), "sameAs": [REPO]}
    site = {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{base}/#site", "name": SITE_NAME, "url": f"{base}/",
            "description": HOME_LINE, "inLanguage": "en", "publisher": {"@id": f"{base}/#org"}}
    return page_meta(title, HOME_LINE, "/", base, ld=(org, site))


# What a search result and a browser tab call the home page, Learn and each unit. "Learn", "Memory" and "Tools" said
# nothing to someone who searched (2026-12-26). On the page and in the sidebar a unit keeps its short name (learn.UNITS).
HOME_TITLE = f"{COURSE_NAME}: free hands-on course and playground for AI evals"  # the owner's words, 2026-12-26
UNIT_TITLES = {
    "plan": "Plan an AI agent, hands-on", "prompt": "System prompts for AI agents, hands-on",
    "memory": "AI agent memory, hands-on", "knowledge": "RAG for AI agents, hands-on", "tools": "AI agent tools, hands-on",
    "loop": "The AI agent loop, hands-on", "guardrails": "AI agent guardrails, hands-on",
    "agent": "Inside an AI agent: switch each part off", "trace": "AI agent tracing, hands-on",
    "errors": "AI agent error analysis, hands-on", "tests": "AI agent evals, hands-on", "judge": "LLM as a judge, hands-on",
    "watch": "AI agent monitoring, hands-on", "change": "Release a prompt change, hands-on",
    "launch": "Launch an AI agent, hands-on", "value": "AI agent ROI, hands-on",
    "fix": "AI agent code in plain Python, hands-on", "prove": "AI agent testing and CI, hands-on",
    "host": "Deploy an AI agent, hands-on", "connect": "MCP and APIs for AI agents, hands-on",
    "voice": "AI voice agents, hands-on", "vectors": "Vector search and embeddings, hands-on",
    "skills": "AI agent skills, hands-on", "observe": "AI agent observability, hands-on",
    "beyond": "Multi-agent systems, hands-on",
}


def units_title(n: int) -> str:
    """Learn's title in search and on its tab."""
    return f"Free AI agent course: {n} hands-on units"


def unit_post(unit: str) -> dict | None:
    """The blog post that explains a unit, if it has one (Units 0 to 15 do)."""
    return next((p for p in posts() if p.get("unit") == unit), None)


def _unit_desc(unit: str, n: int, name: str) -> str:
    p = unit_post(unit)
    if p:
        return p["description"]
    return textwrap.shorten(f"Unit {n} of {COURSE_NAME}, {name}, an advanced unit: "
                            + "; ".join(title for _, title, _ in lessons(unit)) + ".", 160, placeholder="…")


def unit_meta(unit: str, n: int, name: str, base: str, *, title: str) -> str:
    """A unit's page: its post's description and share picture, and the unit as a LearningResource with its lessons."""
    path, p = ("/agent" if unit == "agent" else f"/learn/{unit}"), unit_post(unit)
    desc = _unit_desc(unit, n, name)
    res = {"@context": "https://schema.org", "@type": "LearningResource", "name": f"Unit {n} · {name}", "description": desc,
           "url": f"{base}{path}", "inLanguage": "en", "isAccessibleForFree": True, "learningResourceType": "interactive lesson",
           "author": author(base), "isPartOf": {"@type": "Course", "name": COURSE_NAME, "url": f"{base}/units", "description": SITE_LINE,
                                                "provider": publisher(base)}}
    if unit != "agent":
        res["hasPart"] = [{"@type": "LearningResource", "name": t, "url": f"{base}{path}#{lid}"} for lid, t, _ in lessons(unit)]
    if p:
        res["subjectOf"] = {"@type": "BlogPosting", "headline": p["title"], "url": f"{base}/blog/{p['slug']}"}
    alt = "" if unit == "agent" else f'<link rel="alternate" type="text/markdown" href="{path}.md">\n'  # seo.unit_markdown
    return alt + page_meta(title, desc, path, base, card=og_card(p) if p else None,
                           ld=(res, _crumbs(base, ("Home", "/"), ("Course", "/units"), (f"Unit {n} · {name}", path))))


def unit_outline(unit: str, n: int, name: str) -> str:
    """The unit in words, inside #lesson: its name, the post's short answer, the list of lessons, then each lesson's
    Read, Try it, Takeaway and quick check, as the .md copy has them (the answer stays on the page). A unit drawn only
    by lesson.js was about 280 words to a crawler that runs no scripts, so search and AI answers saw a table of contents."""
    p, e = unit_post(unit), html.escape
    rows = "".join(f'<li><a href="/learn/{unit}#{lid}">{e(title)}</a>{": " + e(re.sub(r"<[^>]+>", "", idea)) if idea else ""}</li>'
                   for lid, title, idea in lessons(unit))
    parts = []
    for lid, title, fields, bullets, q in _unit_lessons(unit)[1]:
        parts.append(f'<h3 id="ssr-{e(lid)}"><a href="/learn/{unit}#{lid}">{e(title)}</a></h3>'
                     + "".join(_md(f"**{label}.** {text}") for label, text in fields)
                     + (f'<ul>{"".join(f"<li>{_inline(b)}</li>" for b in bullets)}</ul>' if bullets else "")
                     + (f"<p><strong>Quick check.</strong> {_inline(q)}</p>" if q else ""))
    return (f'<div class="ssr"><nav aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/units">Course</a> › Unit {n}</nav>'
            f'<h1>Unit {n} · {e(name)}</h1>' + (f'<p>{_inline(p["tldr"])}</p>' if p else "")
            + f'<h2>The lessons</h2><ol>{rows}</ol>'
            + (f'<h2>Each lesson in words</h2>{"".join(parts)}' if parts else "")
            + (f'<p>Read more: <a href="/blog/{p["slug"]}">{e(p["title"])}</a></p>' if p else "") + "</div>")


_GAP = re.compile(r"\$\{(?:[^{}]|\{[^{}]*\})*\}")  # a ${…} in a unit file, one level of braces inside
_KNOWN = re.compile(r"\$\{(?:esc\()?(?:bot|store|P\.values\.\w+)\)?\}|\$\{link\(")  # the ones coach._plain fills in


def _unit_words(s: str) -> str:
    """A bit of a unit file as the words the page shows: the counts it fills in, code kept as `code`, no tags, closed up."""
    from workshop.coach import _plain
    from agent import tools
    from agent.config import Switches
    s = s.replace("${TOOLS.length}", str(len(tools.available(Switches()))))  # the Agent page's own list (server.agent_state)
    s = _GAP.sub(lambda m: m.group(0) if _KNOWN.match(m.group(0)) else "\x00", s)  # a value only the browser knows
    s = re.sub(r"<code\b[^>]*>(.*?)</code>", r"`\1`", s, flags=re.S)  # a code name kept as plain words in the page (data-cp) is still code
    s = re.sub(r"</b>\s*<small\b", "</b>: <small", s)  # a card's bold label and its line: "The Haggler: Sam pushes…"
    s = re.sub(r"<h4\b[^>]*>(.*?)</h4>", "\x02**\\1**", s, flags=re.S)  # a side-by-side card's name, then its facts
    s = re.sub(r"<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>", "\x01\\1: \\2", s, flags=re.S)  # "Serves: shoppers", one a line
    s = re.sub(r"</?(?:b|i|em|strong|span|a)\b[^>]*>", "", s)  # inline tags go without a space: "an agent's", not "an agent 's"
    s = re.sub(r"<li\b[^>]*>", "\x01", re.sub(r"<p\b[^>]*>|<br\s*/?>", "\x02", s))  # list items and paragraphs keep their breaks
    out = []
    for part in re.split(r"([\x01\x02])", _plain(s)):
        part = re.sub(r"\s+([.,;:!?)])", r"\1", re.sub(r"(?<![\w`])\(\s*\)", "", part)).strip()
        # A sentence that needs one of those values ("real customers send \x00 messages") is left out, not printed with a hole
        part = " ".join(x for x in re.split(r"(?<=[.!?])\s+", part) if "\x00" not in x).strip() if part not in "\x01\x02" else part
        out.append(part)
    text = "".join(out)
    text = re.sub(r"\x02+", "\n\n", re.sub(r"[\x01\x02]*\x01\s*", "\n- ", text))  # an item, else a paragraph
    text = re.sub(r"\n- (?=\n|$)", "", text).strip()
    return re.sub(r"(?m)^(?!- )(.+)\n(?=- )", r"\1\n\n", text)  # a list starts after a blank line


def _unit_field(block: str, name: str, *, raw: bool = False) -> str:
    """`name: "…"`, `name: `…`` or `name: () => `…`` in a unit file, as the page's words (or as written, with raw)."""
    m = re.search(rf"\b{name}:\s*(?:\(\)\s*=>\s*)?(\"(?:[^\"\\]|\\.)*\"|`(?:[^`\\]|\\.)*`)", block, re.S)
    if not m:
        return ""
    text = m.group(1)[1:-1].replace('\\"', '"')
    return text if raw else _unit_words(text)


def _unit_lessons(unit: str) -> tuple[str, list[tuple[str, str, list[tuple[str, str]], list[str], str]]]:
    """A unit file's own fields (its head) and each lesson in words: (id, title, [(Read|Try it|Takeaway, text)],
    the note's bullets, the quick check's question). unit_markdown and unit_outline both write from this."""
    from workshop import coach
    source = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    head, _ = coach._split(source)
    head = head[head.find("Lesson.start("):]  # the unit's own fields, not a helper's above it
    out = []
    for lid, b in coach._lesson_blocks(source):
        fields = [(label, _unit_field(b, f)) for label, f in (("Read", "body"), ("Try it", "do"), ("Takeaway", "idea"))]
        bullets = [x for x in (_unit_words(li) for li in re.split(r"<li>", _unit_field(b, "note", raw=True))) if x]
        out.append((lid, re.sub(r'^[^\w]+', '', _unit_field(b, 'title') or lid), [(k, v) for k, v in fields if v],
                    bullets, _unit_field(b, "q")))
    return head, out


def unit_markdown(unit: str, n: int, name: str, base: str) -> str:
    """A unit as one Markdown file, for agents that run no JavaScript: its scene, what you'll be able to do, and each
    lesson's Read, Try it, Takeaway and quick check (the question only: the answer stays on the page)."""
    from workshop import coach
    head, blocks = _unit_lessons(unit)
    mins, p = coach.lesson_minutes(unit), unit_post(unit)
    title = _unit_field(head, "title")
    out = [f"# Unit {n} · {title if title.startswith(name) else f'{name}: {title}'}", ""]
    if p:
        out += [f"> {p['tldr']}", ""]
    out += [f"Part of {COURSE_NAME}, a free course by {OWNER} ({base}/about). {len(blocks)} lessons, about {sum(mins)} minutes. "
            f"The page runs each Try it in the browser: {base}/learn/{unit}", "", cast_text(base), ""]
    for label, f in (("The scene", "pov"), ("The idea", "lead")):
        if _unit_field(head, f):
            out += [f"**{label}.** {_unit_field(head, f)}", ""]
    can = re.search(r"\bcan:\s*\[(.*?)\]", head, re.S)
    if can:
        out += ["## What you'll be able to do", ""] + [
            f"- {_unit_words(c[1:-1])}" for c in re.findall(r'"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`', can.group(1))] + [""]
    for k, (lid, title, fields, bullets, q) in enumerate(blocks, 1):
        out += [f"## Lesson {k} of {len(blocks)}: {title}", "", f"{base}/learn/{unit}#{lid}", ""]
        for label, text in fields:
            out += [f"**{label}.** {text}", ""]
        if bullets:
            out += [f"- {x}" for x in bullets] + [""]
        if q:
            out += [f"**Quick check.** {q}", ""]
    if p:
        out += ["## Read more", "", f"- [{p['title']}]({base}/blog/{p['slug']}.md): {p['description']}", ""]
    out += [f"The code: {REPO}"]
    return "\n".join(out).rstrip() + "\n"


GLOSSARY_LINE = "Plain-English meanings for the {n} terms an AI service agent course uses, from agent loop to pass^k, each linked to the unit that teaches it."


def glossary_meta(words: list[dict], base: str, *, title: str) -> str:
    """The glossary as a DefinedTermSet: every term, its meaning and its own address (/glossary#<id>)."""
    url = f"{base}/glossary"
    terms = {"@context": "https://schema.org", "@type": "DefinedTermSet", "@id": f"{url}#terms", "name": f"{COURSE_NAME} glossary",
             "url": url, "inLanguage": "en", "hasDefinedTerm": [
                 {"@type": "DefinedTerm", "name": w["word"], "description": w["text"], "url": f"{url}#{w['id']}",
                  "inDefinedTermSet": f"{url}#terms"} for w in words]}
    return md_link("/glossary") + page_meta(title, GLOSSARY_LINE.format(n=len(words)), "/glossary", base,
                     ld=(terms, _crumbs(base, ("Home", "/"), ("Glossary", "/glossary"))))


def glossary_list(words: list[dict]) -> str:
    """Every term in #gl-out, with the same ids the page's script gives them, so /glossary#<id> lands either way."""
    e = html.escape
    rows = "".join(f'<dt id="{e(w["id"])}"><a href="#{e(w["id"])}">{e(w["word"])}</a></dt><dd>{e(w["text"])}'
                   + (f' In the course: {e(", ".join(w["aka"]))}.' if w.get("aka") else "")
                   + (f' <a href="{e(w["unit"]["href"])}">Unit {w["unit"]["n"]} · {e(w["unit"]["name"])}</a>' if w.get("unit") else "")
                   + "</dd>" for w in words)
    return f'<dl class="ssr">{rows}</dl>'


# ---- About: who made the course -------------------------------------------------------------------------------------

ABOUT_LINE = ("Ran Fu made Agent Classroom, a free course on building and testing an AI service agent, "
              "and is a product builder and leader at Salesforce, working on building agents, evals and "
              "making agents better in production.")
# Ran's public talks and posts, newest first: (kind, title, where, url). A recording on Salesforce+ where there is
# one, else the session page.
ABOUT_WORK = [
    ("Talk", "Explore the Agent Development Lifecycle With Agent Script", "Dreamforce 2026",
     "https://www.salesforce.com/plus/experience/dreamforce_2026/series/developers_at_dreamforce_2026/episode/episode-s1e5"),
    ("Post", "How Indeed Builds, Tests, and Deploys Agents Without Ever Opening a Browser", "Salesforce blog, 2026",
     "https://www.salesforce.com/blog/indeed-agentforce/"),
    ("Talk", "Test Voice and Multi-Turn Agent Conversations", "TDX 2026",
     "https://www.salesforce.com/plus/experience/tdx_2026/series/developers_at_tdx_2026/episode/episode-s1e16"),
    ("Talk", "Multi-Agent Session Tracing for Observability & Optimization", "TDX 2026",
     "https://reg.salesforce.com/flow/plus/tdx26/sessioncatalog/page/catalog/session/1775251789144001QrDY"),
    ("Talk", "Use Coding Agents to Build Your Agentforce", "TDX 2026",
     "https://www.salesforce.com/plus/experience/tdx_2026/series/developers_at_tdx_2026/episode/episode-s1e50"),
    ("Webinar", "What's New with Agentforce Studio", "Salesforce webinar, 2026",
     "https://www.salesforce.com/eu/events/webinars/whats-new-with-agentforce-studio/"),
    ("Talk", "Create Advanced Agent Tests with Low-Code and Pro-Code Tools", "Dreamforce 2025",
     "https://reg.salesforce.com/flow/plus/df25/sessioncatalog/page/catalog/session/1748986521125001hZKV"),
    ("Post", "Agentforce Testing Center: The Top 3 Use Cases for Agent Evaluation", "Salesforce blog, 2025",
     "https://www.salesforce.com/blog/agentforce-testing-center-usecase-blog/"),
]
ABOUT_CSS = """
.ab-head { display: flex; gap: 24px; align-items: center; margin: 8px 0 22px; }
.ab-head img { width: 132px; height: 132px; border-radius: 50%; border: 2.5px solid var(--ink); box-shadow: 4px 4px 0 var(--ink);
  object-fit: cover; flex: none; background: #fff; }
.ab-head h1 { margin: 0; }
.ab-head p { margin: 6px 0 0; color: var(--muted); }
.ab-head .ab-say { position: relative; display: inline-flex; flex-direction: column; align-items: flex-start; gap: 10px;
  max-width: 520px; margin: 16px 0 0; padding: 14px 18px 16px; border: 2px solid var(--ink); border-radius: 18px;
  background: #fff; box-shadow: 4px 4px 0 var(--ink); }
.ab-head .ab-say::before { content: ""; position: absolute; left: -12px; top: 18px; width: 18px; height: 18px; background: #fff;
  border-left: 2px solid var(--ink); border-bottom: 2px solid var(--ink); transform: rotate(45deg); }
.ab-in { display: inline-flex; align-items: center; gap: 8px; flex: none; min-height: 38px; padding: 0 16px 0 12px;
  border: 2px solid var(--ink); border-radius: 999px; background: #fff; color: var(--ink); font-weight: 600; font-size: .92rem;
  text-decoration: none; box-shadow: 2px 2px 0 var(--ink); transition: background .15s, transform .15s, box-shadow .15s; }
.ab-in:hover { background: #f3eee3; transform: translate(-1px, -1px); box-shadow: 3px 3px 0 var(--ink); }
.ab-in svg { width: 18px; height: 18px; fill: #0a66c2; flex: none; }
.ab-in.ab-x svg, .ab-in.ab-gh svg { fill: var(--ink); } .ab-in.ab-ig svg { fill: #d62976; }
.ab-find { display: flex; flex-wrap: wrap; gap: 10px; }
.ab-head .ab-say span { margin: 0; font-size: 1rem; color: var(--ink); }
@media (prefers-reduced-motion: reduce) { .ab-in, .ab-in:hover { transition: none; transform: none; } }
.ab-body { max-width: 680px; }
.ab-body p { margin: 0 0 14px; }
.ab-body h2 { font-size: 1.15rem; margin: 30px 0 10px; }
.vz-k img { width: 22px; height: 22px; margin-right: 6px; vertical-align: -6px; }  /* Penny, on her card */
.ab-work { list-style: none; padding: 0; margin: 0 0 14px; display: grid; gap: 10px; }
.ab-work li { display: grid; grid-template-columns: 74px 1fr; gap: 2px 12px; align-items: baseline; }
.ab-work b { font-size: .72rem; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); font-weight: 700; }
.ab-work span { grid-column: 2; color: var(--muted); font-size: .92rem; }
/* the two ways into evals, after the paragraph that says you write one (the owner's pick, 2026-12-14) */
.ab-more { display: flex; flex-wrap: wrap; gap: 8px 10px; align-items: center; margin: -2px 0 18px; }
.ab-more span { color: var(--muted); font-size: .95rem; }
.ab-more a { display: inline-flex; align-items: center; min-height: 44px; padding: 0 14px; border-radius: 999px; background: #fff;
  border: var(--pw2) solid var(--ink); box-shadow: var(--sd2); color: var(--ink); font-weight: 650; font-size: .95rem; text-decoration: none; }
.ab-more a:hover { background: #f3eee3; }
.ab-go { display: flex; flex-wrap: wrap; gap: 10px; margin: 22px 0 6px; }
.ab-go .bl-ghost { background: #fff; color: var(--ink); } .ab-go .bl-ghost:hover { background: #f3eee3; }
@media (max-width: 560px) { .ab-in { min-height: 44px; padding: 0 18px 0 14px; } .ab-find { display: grid; grid-template-columns: 1fr 1fr; align-self: stretch; } .ab-head { flex-direction: column; align-items: flex-start; gap: 14px; } .ab-head img { width: 112px; height: 112px; }
  .ab-head .ab-say::before { left: 26px; top: -11px; transform: rotate(135deg); }
  .ab-work li { grid-template-columns: 1fr; } .ab-work span { grid-column: 1; } }
"""


def _work(w: tuple) -> str:
    kind, title, where, url = w
    return f'<li><b>{kind}</b><div><a href="{url}" rel="noopener">{html.escape(title)}</a></div><span>{html.escape(where)}</span></li>'


# The words on About that get a card (the owner, 2026-12-14): the two the story rests on, then the course and Penny.
ABOUT_TERMS = ("Eval", "Trace")


def _about_story() -> tuple[str, str]:
    """About's story, writing and buttons, with its words' cards (the dotted words, as in a post)."""
    return _terms(_about_html(), f"About {OWNER}", ABOUT_TERMS, (COURSE_TERM, PENNY_TERM))


def _about_html() -> str:
    """About's story, writing and buttons, as plain HTML: the page adds the words' cards, about_markdown reads it."""
    return f"""<p>By day I'm a product builder and leader at Salesforce. I work across the whole life of an AI agent: building it,
writing the evals that check it, and making it better once real customers are talking to it. Sooner or later, almost every
team I meet asks me the same thing: how do we know it works? <b>My answer is always the same: evals.</b></p>
<p>If you've built an agent, you've probably had this moment. The demo goes great. It answers questions, looks up orders and
sounds friendly. Then real people start using it. Someone asks for a refund the policy doesn't allow, and it says yes.
Someone gives their order number early on, and five messages later it's forgotten. Someone asks something simple, and it
grabs the wrong tool. I've watched this happen to a lot of teams, and most tutorials stop right before it does.</p>
<p>So I built {COURSE_NAME} around what comes after the demo. You build Penny, a small service agent for a made-up kitchen
store, in plain Python with no framework in the way. Then you break her on purpose, read the trace to see why, and write
an eval that proves your fix holds. She's small enough to read end to end, so nothing is hidden.</p>
<p class="ab-more"><span>New to evals?</span><a href="/learn/tests">Unit 10 · Evals →</a><a href="/blog/how-to-write-evals-for-an-ai-agent">How do you write evals for an AI agent? →</a></p>
<p>I made it for the people I keep meeting, at work and outside it: developers building their first agent, product managers
who have to say whether one is ready, and shop owners wondering if one could answer their customers at 2 a.m. You don't
need to be an AI expert. If you can read a little Python, or want to learn, you can finish it.</p>
<p>I care about this because agents are about to talk to a lot of people for a lot of businesses, and the ones people trust
will be the ones somebody tested. Models and frameworks change every few months. <b>Reading the trace, writing the case and
proving the fix will still be the job.</b></p>
<p>This is a personal project, not a Salesforce product, and the views here are my own.</p>
<h2>Writing and talks</h2>
<ul class="ab-work">{"".join(_work(w) for w in ABOUT_WORK)}</ul>
<div class="ab-go"><a class="bl-btn" href="/learn/plan">Start the free course</a><a class="bl-btn bl-ghost" href="/blog">Read the blog</a></div>
"""


def _html_md(s: str, base: str) -> str:
    """A page's simple HTML (paragraphs, bold, links, headings, list items) as Markdown, with site links made whole."""
    s = s.replace("</a><a ", "</a> · <a ")  # links side by side, as buttons, keep a gap
    s = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: f"[{m[2]}]({base + m[1] if m[1].startswith('/') else m[1]})", s, flags=re.S)
    s = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n\n## \1\n\n", s, flags=re.S)
    s = re.sub(r"<li[^>]*>(.*?)</li>", lambda m: "\n- " + re.sub(r"\s*<[^>]+>\s*", " ", m[1].replace("</b>", ":</b>")).strip(), s, flags=re.S)
    s = re.sub(r"</?b>", "**", s)
    s = re.sub(r"</p>|</div>", "\n\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"[ \t]*\n[ \t]*(?=\S)(?!- |#)", " ", s)  # a paragraph's wrapped lines join; a list item or heading stays
    s = re.sub(r" +([,.;:!?])", r"\1", re.sub(r" {2,}", " ", s))  # no gap before a stop, where a tag stood
    s = "\n".join(line.strip() for line in s.splitlines())
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def about_markdown(base: str) -> str:
    """/about as Markdown, for agents: who made the course and why, and the writing and talks."""
    story = _about_html().replace("</div><span>", "</div><span>, ")  # a talk's title, then where it was
    return f"# About {OWNER}\n\n> {ABOUT_LINE}\n\n{_html_md(story, base)}\n"


def units_markdown(units: list[tuple[str, str, str]], base: str) -> str:
    """The roadmap (/units) as Markdown: every unit in order, by group, with its line and its lessons' Markdown copy."""
    from workshop import learn
    names = {v: k for k, v in learn.UNIT_GROUPS.items()}
    out = [f"# {COURSE_NAME}: every unit, in order", "", f"> {SITE_LINE}", "",
           f"A free course by {OWNER} ({base}/about). Each unit is a few short lessons you do in the browser, and each "
           "unit's lessons are also in words at its address with .md added. "
           f"An agent can take the course through its MCP server at {base}/mcp (Streamable HTTP, read-only, no sign-in)."]
    group = None
    for n, (g, href, name) in enumerate(units):
        if g != group:
            group = g
            out += ["", f"## {names.get(g, g)}", ""]
        key = href.rsplit("/", 1)[-1]
        out.append(f"- [Unit {n} · {name}]({base}{href if key == 'agent' else href + '.md'}): {_unit_desc(key, n, name)}")
    return "\n".join(out) + "\n"


def glossary_markdown(words: list[dict], base: str) -> str:
    """/glossary as Markdown: each term, what it means, the course's own word for it and the unit that teaches it."""
    out = [f"# Glossary: every term {COURSE_NAME} uses", "", f"{len(words)} terms, with the unit that teaches each. "
           f"The page: {base}/glossary", ""]
    for w in words:
        aside = re.sub(r"<[^>]+>", "", w["aside"]).strip()
        line = f"- **{w['word']}**{' ' + aside if aside else ''}: {html.unescape(w['text']).strip()}"
        if w["aka"]:
            line += " In the course: " + ", ".join(f"“{a}”" for a in w["aka"]) + "."
        if w["unit"]:
            u = w["unit"]
            line += f" Taught in [Unit {u['n']} · {u['name']}]({base}{u['href']})."
        out.append(line)
    return "\n".join(out) + "\n"


def render_about(base: str) -> str:
    find_me = "".join(f'<a class="ab-in {cls}" href="{href}" rel="me noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>{name}</a>'
                      for name, href, cls, d in FIND_ME)
    story, pops = _about_story()
    url = f"{base}/about"
    person = {**author(base), "@id": f"{url}#ran", "image": f"{base}/static/art/ran.jpg", "jobTitle": "Product builder and leader",
              "worksFor": {"@type": "Organization", "name": "Salesforce"}, "description": ABOUT_LINE}
    ld = _ld({"@context": "https://schema.org", "@type": "ProfilePage", "url": url, "name": f"About {OWNER}",
              "mainEntity": person, "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": f"{base}/"}},
             _crumbs(base, ("Home", "/"), ("About me", "/about")))
    return (_head(f"About {OWNER} | {SITE_NAME}", ABOUT_LINE, url, kind="profile", extra=md_link("/about") + f"<style>{ABOUT_CSS}</style>", ld=ld,
                  image=_og_tags(og_card("home"), base))
            + f"""<body>{_bar("about")}<main class="bl-wrap">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › About me</nav>
<div class="ab-head"><img src="/static/art/ran.jpg" alt="Ran Fu" width="400" height="400">
<div><h1>Hey, I'm Ran 👋</h1><p>I make AI agents work after the demo. This course shows you how.</p>
<p class="ab-say"><span>I'd love to hear what you think of the course.</span><span class="ab-find">{find_me}</span></p></div></div>
<div class="ab-body">{story}
</div>{pops}</main>{FOOT}</body></html>""")


@router.get("/about", response_class=HTMLResponse)
def about(request: Request):
    base = base_url(request)
    if wants_markdown(request):
        return markdown_response(about_markdown(base), f"{base}/about")
    return HTMLResponse(render_about(base), headers={"Vary": "Accept"})


@router.get("/about.md")
def about_md(request: Request):
    base = base_url(request)
    return markdown_response(about_markdown(base), f"{base}/about")


# ---- Privacy and Terms: what the hosted site keeps, and its few rules (web/legal/*.md) --------------------------------
# Google's sign-in screen links both (agent/accounts.py). Plain pages in the blog's frame, read from Markdown.
LEGAL = ROOT / "web" / "legal"


def render_legal(slug: str, base: str) -> str:
    meta, body = _legal(slug)
    url = f"{base}/{slug}"
    return (_head(f"{meta['title']} | {SITE_NAME}", meta["description"], url)
            + f"""<body>{_bar()}<main class="bl-wrap bl-legal">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › {html.escape(meta['title'])}</nav>
<h1>{html.escape(meta['title'])}</h1><p class="bl-by">Updated <time datetime="{meta['updated']}">{_when(meta['updated'])}</time></p>
{markdown.markdown(body)}</main>{FOOT}</body></html>""")


def _legal(slug: str) -> tuple[dict, str]:
    text = (LEGAL / f"{slug}.md").read_text(encoding="utf-8")
    _, head, body = text.split("---", 2)
    return yaml.safe_load(head), body


@router.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    return HTMLResponse(render_legal("privacy", base_url(request)))


@router.get("/terms", response_class=HTMLResponse)
def terms(request: Request):
    return HTMLResponse(render_legal("terms", base_url(request)))

# ---- Sign in: why, the Google button, what we keep, and that no account is needed (agent/accounts.py) -------------
# The home bar's Sign in pill opens it (web/landing.html), on the hosted site only; your own copy says why it has none.
GOOGLE_G = '<svg viewBox="0 0 18 18" aria-hidden="true" width="16" height="16"><path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/><path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.33-1.58-5.04-3.7H.96v2.33A9 9 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.96 10.72a5.4 5.4 0 0 1 0-3.44V4.95H.96a9 9 0 0 0 0 8.1l3-2.33z"/><path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58A9 9 0 0 0 .96 4.95l3 2.33C4.67 5.16 6.66 3.58 9 3.58z"/></svg>'
SIGNIN_CSS = """<style>
.si-wrap { display: grid; place-items: start center; padding-top: 40px; min-height: 60vh; }
.si-card { width: 100%; max-width: 460px; box-sizing: border-box; }
.si-card.in { padding: 32px 32px 24px; background: #fff; border: 2.5px solid var(--ink); border-radius: 20px; box-shadow: 5px 6px 0 var(--ink); text-align: center; }
.si-card h1 { margin: 0 0 8px; font-size: 30px; line-height: 1.15; }
.si-lead { margin: 0 0 16px; font-size: 17px; line-height: 1.5; color: #3b3e3b; }
.si-btn { display: inline-flex; align-items: center; justify-content: center; width: 100%; min-height: 48px; box-sizing: border-box; margin: 0 0 10px; border-radius: 999px; font-size: 16px; font-weight: 650; text-decoration: none; }
.si-btn.main { background: var(--brand, #0f7a6a); color: #fff; border: 2.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); }
.si-btn.ghost { background: #fff; color: var(--ink); border: 1.5px solid var(--ink); }
.si-out { color: var(--brand, #0f7a6a); font-weight: 650; }
.si-out { border: 0; background: none; padding: 8px; font: inherit; font-size: 15px; text-decoration: underline; cursor: pointer; }
.si-face { width: 72px; height: 72px; border-radius: 50%; border: 2px solid var(--ink); background: #fde9c8; display: block; margin: 0 auto 12px; }
.si-noscript { padding: 24px; border: 2px solid var(--ink); border-radius: 16px; background: #fff; text-align: center; }
@media (max-width: 520px) { .si-wrap { padding-top: 16px; } .si-card.in { padding: 24px 18px 18px; border-radius: 16px; } .si-card h1 { font-size: 26px; } }
</style>"""
SIGNIN_JS = r"""<script src="/static/signin-box.js"></script><script>
(() => {
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const q = new URLSearchParams(location.search);
  const next = /^\/(?!\/)[\w\-./?=&%#]*$/.test(q.get("next") || "") ? q.get("next") : "/units";
  const why = { cancelled: "You closed Google's sign-in, so nothing changed.", expired: "That sign-in link has run out or was used already. Try again below.",
                failed: "Google's sign-in didn't go through.", stale: "That sign-in was started too long ago, or in another tab. Try again." }[q.get("error")];
  // The sign-in box's steps, on this page: Google, or email with a link and a code (web/signin-box.js).
  fetch("/api/me").then((r) => (r.ok ? r.json() : {})).catch(() => ({})).then((me) => {
    if (!me.signed_in) return window.SignInBox.mount($("#si-box"), { next, error: why, email: !!me.email });
    let look = ""; try { look = localStorage.getItem("cl.face") || ""; } catch {}
    if (!/^you(-[a-z]+)?$/.test(look)) look = "you";
    const face = `/static/art/${look}-paper.svg`;  // your Google photo, else the face you picked on Your progress
    $("#si-card").classList.add("in");
    $("#si-card").innerHTML = `<img class="si-face" src="${esc(me.picture || face)}" referrerpolicy="no-referrer" alt="" width="72" height="72"><h1 id="si-h">You're signed in</h1>`
      + `<p class="si-lead">Your progress is saved to ${esc(me.name || "your account")} <span style="white-space:nowrap">(${esc(me.email)})</span>. Sign in with the same account on another browser and it's there too.</p>`
      + `<a class="si-btn main" href="${esc(next)}">Continue the course</a><a class="si-btn ghost" href="/you">Your progress</a>`
      + `<button type="button" class="si-out" id="si-out">Sign out</button>`;
    $(".si-face").addEventListener("error", (e) => { e.target.src = face; }, { once: true });
    $("#si-out").addEventListener("click", async () => { await fetch("/api/auth/signout", { method: "POST" }).catch(() => {}); location.reload(); });
  });
})();
</script>"""


def render_signin(base: str) -> str:
    head = _head(f"Sign in | {SITE_NAME}", "Sign in with Google or email to keep your course progress on any browser or phone.",
                 f"{base}/signin").replace("index, follow, max-snippet:-1, max-image-preview:large", "noindex")
    return (head + SIGNIN_CSS + f"""<body>{_bar()}<main class="bl-wrap si-wrap">
<section class="si-card" id="si-card" aria-labelledby="sbx-h">
<div id="si-box"><div class="si-noscript"><h1 id="sbx-h">Save your progress</h1><p>Sign in needs JavaScript on. <a href="/auth/google/start?next=%2Funits">Sign in with Google</a></p><p><a href="/privacy">Privacy</a> · <a href="/terms">Terms</a></p></div></div>
</section></main>{FOOT}{SIGNIN_JS}</body></html>""")


@router.get("/signin", response_class=HTMLResponse)
def signin(request: Request):
    from agent import accounts
    if not accounts.enabled():  # your own copy: nothing to sign in to, and nothing to lose
        return HTMLResponse(render_signin_here(base_url(request)))
    return HTMLResponse(render_signin(base_url(request)), headers={"Cache-Control": "no-store"})


def render_signin_here(base: str) -> str:
    head = _head(f"Sign in | {SITE_NAME}", "Sign-in is on the hosted course.", f"{base}/signin").replace(
        "index, follow, max-snippet:-1, max-image-preview:large", "noindex")
    return (head + SIGNIN_CSS + f"""<body>{_bar()}<main class="bl-wrap si-wrap"><section class="si-card" aria-labelledby="si-h">
<img class="si-kai" src="/static/art/kai-paper.svg" alt="" width="64" height="64"><h1 id="si-h">No sign-in here</h1>
<p class="si-lead">This copy of the course runs on your own machine, so your progress already stays here, in this browser. Sign-in is on the hosted course, to carry it between devices.</p>
<a class="si-btn main" href="/units">Continue the course</a></section></main>{FOOT}</body></html>""")
