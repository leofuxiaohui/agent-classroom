"""The ROI calculator: a free page at /tools/roi where anyone works out what an AI customer service agent saves,
what it costs to run and keep up, when it pays back its build, and the resolution rate it needs to break even.

The sum runs in the browser (web/tools/roi.js, with roi.html and roi.css; roi_csv.js writes the spreadsheet), so nothing a visitor types leaves the page.
Another site can show it in a frame: /tools/roi/embed is the form, the result and the sum, kept out of search, and
the page's *Put this calculator on your site* card gives the code to paste (embed_code), with a plain link under the
frame, since a frame's own links don't count for the page around it.
This module only serves it, with what search engines and AI assistants read: the title, the FAQ (on the page and as a
FAQPage) and the links to the course and the blog. The starting numbers are Copper Pot's: round guesses, except the
model's cost per chat, which is gpt-6-luna's as measured in WORKSHOP.md's model table (tests/test_roi_calc.py checks
the table and the FAQ's numbers against the sum).
"""
import hashlib
import html
from functools import lru_cache
from urllib.parse import urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT
from workshop import tool_quiz

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/roi"
RUN = "2026-12-08-0143-penny-unit17-model-table"  # the benchmark run the cost table quotes (WORKSHOP.md)

TITLE = "AI customer service ROI calculator"
DESCRIPTION = ("A free calculator for what an AI customer service agent saves, costs to run and keep up, and when it pays "
               "back. Type your numbers and see every line of the sum.")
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
    course = seo.tool_course(COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


EMBED = f"{PATH}/embed"


def embed_code(base: str) -> str:
    """What a site pastes to show the calculator: the frame, a plain link under it that names the tool, and a few lines
    that let the frame grow to fit, from the height the frame sends (render_embed). Without the script it still shows,
    at its starting height, and scrolls inside."""
    src, page, origin = f"{base}{EMBED}", f"{base}{PATH}", "{0.scheme}://{0.netloc}".format(urlsplit(base))
    return (f'<iframe src="{src}" title="{TITLE}" width="100%" height="1500" loading="lazy" '
            f'style="border:0;max-width:1080px"></iframe>\n'
            f'<p><a href="{page}">{TITLE}</a> from {seo.SITE_NAME}</p>\n'
            f'<script>addEventListener("message",function(e){{if(e.origin==="{origin}"&&e.data&&e.data.roiHeight)'
            f'document.querySelector(\'iframe[src="{src}"]\').height=e.data.roiHeight}})</script>')


def _calc(body: str) -> str:
    """The form, the result and the sum, from the page's body: what the frame shows."""
    return body[body.index('<div class="calc">'):body.index('<div class="two">')].rstrip()


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": TITLE, "url": url, "description": DESCRIPTION,
         "applicationCategory": "BusinessApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
         "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("roi", "roi_calc.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("ROI calculator", PATH)))
    # The tool's styles come after the blog's, so a rule of the same weight in roi.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra=seo.md_link(PATH), image=seo._og_tags(seo.tool_card("roi"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("roi.css")}">')
    course, posts = _links()
    body = (TOOLS / "roi.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    for k, v in {"{COURSE}": course, "{POSTS}": posts, "{CODE}": f"{seo.REPO}/blob/main/web/tools/roi.js",
                 "{RUN}": f"{seo.REPO}/tree/main/benchmarks/runs/{RUN}", "{SHARE}": seo.tool_share("roi"), "{QUIZ}": tool_quiz.section("roi"),
                 "{EMBED}": html.escape(embed_code(base)), "{EMBED_SRC}": EMBED,
                 "{FAQ}": "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ)}.items():
        body = body.replace(k, v)
    # The bar marks Tools as here, as a post marks Blog (HOME_SOP D7).
    return (head + f"""<body>{seo._bar("tools")}<main class="roi" id="roi">
{body}</main>{seo.FOOT}
<button type="button" class="roi-pb" id="pb"><span><span id="pbNet"></span><small id="pbPay"></small></span><span class="go">See how ↓</span></button>
{seo.TOOL_SHARE_JS}<script src="{_v("roi_csv.js")}" defer></script><script src="{_v("roi.js")}" defer></script></body></html>""")


def render_embed(base: str) -> str:
    """The calculator alone, for a frame on another site: no bar, foot, share, links or questions, its links opening
    a new tab, and its height sent to the page around it as it changes. Search engines skip it; the page is /tools/roi."""
    page = f"{base}{PATH}"
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, page,
                     extra='<base target="_blank">\n', ld=f'<link rel="stylesheet" href="{_v("roi.css")}">')
    head = head.replace('content="index, follow, max-snippet:-1, max-image-preview:large"', 'content="noindex, follow"')
    body = (TOOLS / "roi.html").read_text(encoding="utf-8")
    calc = _calc(body.replace("{RUN}", f"{seo.REPO}/tree/main/benchmarks/runs/{RUN}"))
    link = f'<a class="em-open" href="{page}" rel="noopener">'
    return (head + f"""<body class="roi-embed"><main class="roi" id="roi">
<p class="em-top"><b>{html.escape(TITLE)}</b>{link}Open the full page ↗</a></p>
{calc}
<p class="em-by">Runs in your browser: nothing you type leaves this page. The free {link}{html.escape(TITLE)}</a> from {seo.SITE_NAME}.</p>
</main>
<button type="button" class="roi-pb" id="pb" hidden><span><span id="pbNet"></span><small id="pbPay"></small></span></button>
<script>
// The links follow your numbers, as the page's address does; the page around the frame hears how tall it is.
const emLinks = () => setTimeout(() => {{ for (const a of document.querySelectorAll("a.em-open")) a.href = shareUrl(); }});
addEventListener("input", emLinks); addEventListener("click", emLinks);
if (parent !== window) {{
  const tell = () => parent.postMessage({{ roiHeight: Math.ceil(document.getElementById("roi").getBoundingClientRect().bottom + scrollY) }}, "*");
  new ResizeObserver(tell).observe(document.getElementById("roi"));
}}
</script><script src="{_v("roi_csv.js")}" defer></script><script src="{_v("roi.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return seo.tool_page(request, render, PATH)  # Markdown to an agent that asks for it


@router.get(EMBED, response_class=HTMLResponse)
def embed(request: Request):
    return HTMLResponse(render_embed(seo.base_url(request)), headers={"X-Robots-Tag": "noindex"})
