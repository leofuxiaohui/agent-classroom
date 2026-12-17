"""The ROI calculator: a free page at /tools/roi where anyone works out what an AI customer service agent saves,
what it costs to run and keep up, when it pays back its build, and the resolution rate it needs to break even.

The sum runs in the browser (web/tools/roi.js, with roi.html and roi.css; roi_csv.js writes the spreadsheet), so nothing a visitor types leaves the page.
This module only serves it, with what search engines and AI assistants read: the title, the FAQ (on the page and as a
FAQPage) and the links to the course and the blog. The starting numbers are Copper Pot's: round guesses, except the
model's cost per chat, which is gpt-6-luna's as measured in WORKSHOP.md's model table (tests/test_roi_calc.py checks
the table and the FAQ's numbers against the sum).
"""
import hashlib
import html
from functools import lru_cache

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/roi"
RUN = "2026-12-08-0143-penny-unit17-model-table"  # the benchmark run the cost table quotes (WORKSHOP.md)

TITLE = "AI customer service agent ROI calculator"
DESCRIPTION = ("A free calculator for what an AI customer service agent saves, what it costs to run and keep up, and when "
               "it pays back. Type your own numbers and see every line of the sum.")
# The course's lessons on this sum, and the posts that explain it (their titles come from the posts themselves).
COURSE = [("/learn/watch#cost", "Unit 12: What it costs", "a chat's real cost, read from the traces"),
          ("/learn/value#cost", "Unit 15: Unit economics", "why you divide by resolved chats"),
          ("/learn/value#resolved", "Unit 15: Count what's fixed", "when a chat counts as resolved")]
POSTS = ["how-to-measure-an-ai-support-agent-roi", "ai-support-agent-cost-per-resolution", "ai-support-resolution-rate-definition"]
FAQ = [
    ("How do I work out the ROI of an AI customer service agent?", "Count the chats it resolves that stay resolved, times "
     "what a person's time on one chat costs. Take off the running cost of every chat and the upkeep, then divide the "
     "build cost by what's left each month."),
    ("Why count the running cost of every chat, not only the resolved ones?", "You pay for each chat the agent takes, "
     "including the ones it hands to a person. Leaving those out makes a weak agent look cheap."),
    ("What resolution rate does an AI service agent need to pay off?", "It depends on the cost per chat. With the "
     "starting numbers, at about 2 cents per 100 chats it breaks even near 11% resolved; at $2 a chat it needs about 64%."),
    ("Where do the starting numbers come from?", "They are round guesses for Copper Pot, a small made-up kitchen store: "
     "2,000 chats a month, $4 of a person's time a chat (8 minutes at $30 an hour), 40% resolved and 6% of those coming "
     "back. The model's cost is measured: the course's service agent ran on gpt-6-luna for $0.21 per 1,000 chats."),
    ("Is what I type saved?", "No. The sum runs in your browser and nothing you type leaves the page. A copied link holds "
     "only the numbers you typed."),
]


@lru_cache(maxsize=16)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


def _links() -> tuple[str, str]:
    """The course's lessons and the blog's posts, as list items."""
    course = "".join(f'<li><a href="{href}">{html.escape(name)}</a>: {html.escape(what)}</li>' for href, name, what in COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": TITLE, "url": url, "description": DESCRIPTION,
         "applicationCategory": "BusinessApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
         "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base)},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("ROI calculator", PATH)))
    # The tool's styles come after the blog's, so a rule of the same weight in roi.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="", image=seo._og_tags(seo.tool_card("roi"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("roi.css")}">')
    course, posts = _links()
    body = (TOOLS / "roi.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    for k, v in {"{COURSE}": course, "{POSTS}": posts, "{CODE}": f"{seo.REPO}/blob/main/web/tools/roi.js",
                 "{RUN}": f"{seo.REPO}/tree/main/benchmarks/runs/{RUN}", "{SHARE}": seo.tool_share("roi"),
                 "{FAQ}": "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ)}.items():
        body = body.replace(k, v)
    # The bar marks Tools as here, as a post marks Blog (HOME_SOP D7).
    return (head + f"""<body>{seo._bar("tools")}<main class="roi" id="roi">
{body}</main>{seo.FOOT}
<button type="button" class="roi-pb" id="pb"><span><span id="pbNet"></span><small id="pbPay"></small></span><span class="go">See how ↓</span></button>
{seo.TOOL_SHARE_JS}<script src="{_v("roi_csv.js")}" defer></script><script src="{_v("roi.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
