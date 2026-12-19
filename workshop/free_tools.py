"""The free tools page at /tools: one card for each tool, its print, what it does and a button that opens it.

Tools in every top bar opens it (seo._bar, web/landing.html), and on a laptop a box under Tools names each tool from
TOOLS; each tool's page marks Tools as here. A card's link comes from the tool's own module, so it can't drift. The
lede and the unit chips are gone (the owner, 2026-12-16): the page is the title and a card for each tool. Each card opens on
its print, web/art/tools-<key>-hero.webp, in the blog's green-and-gold style, as the /blog cards do (seo.hero_img).
"""
import html

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

import seo
from workshop import chef, decide_sim, detective, rag_sim, redteam, roi_calc, trace_sim
from workshop import gesture_tree, popup_card  # holiday toys: their own cards on /tools, not in the menus

router = APIRouter()
PATH = "/tools"
TITLE = "Free tools and games for building AI customer service agents"
DESCRIPTION = ("Free tools for building an AI customer service agent: RAG, trace and red-team simulators, an ROI "
               "calculator, and games on reading traces and packing context.")
# (path, name, what you do there, its open button, its print)
TOOLS = [(rag_sim.PATH, "RAG simulator", "Ask a store's help center a question and watch each step, from chunking and "
          "search to the prompt and the model's answer. Then break it on purpose.", "Try the simulator", "rag"),
         (roi_calc.PATH, "ROI calculator", "See what an AI customer service agent would save you, what it costs to run "
          "and when it pays back. Use your own numbers: every line of the sum is on the page.", "Open the calculator", "roi"),
         (trace_sim.PATH, "Trace simulator", "Send an AI agent a message and watch each model call, tool and guardrail "
          "land on a timeline with its time and cost. Then make a tool fail or a guardrail block, and compare the two runs.",
          "Try the simulator", "trace"),
         (redteam.PATH, "Red-team simulator", "Try to trick an AI service agent with a fake manager, a role-play or a "
          "poisoned review. Turn her guards off and on, read her real replies, and decide whether she's safe to ship.",
          "Try the simulator", "redteam"),
         (decide_sim.PATH, "Decision model simulator", "Grade the same agent replies two ways. A decision model gives a "
          "probability in 0.45 s; an LLM judge writes a verdict and a reason in 1.1 s. Then set cut-offs so only the unsure "
          "few go to the judge.", "Try the simulator", "decide"),
         (detective.PATH, "Trace Detective", "A game with seven complaints about an AI agent. Read the trace behind each "
          "one, find the span that caused it, and say whether the fix goes in code, the prompt or the help articles.",
          "Play the game", "detective"),
         (chef.PATH, "Context Chef", "A game: pack an AI agent's context window with just what each customer's question "
          "needs. Leave out a fact and she guesses. Put in too much and the oldest part spills out.", "Play the game", "chef")]

# The Playground menu in every bar (seo._tools_menu, and the home page's box and phone menu, which say the same): short
# names under two headings, the owner's (2026-12-19), each with a line of what you do there and its card print as a tile
# (web/art/tools-<key>-thumb.webp, cut by scripts/make_tool_thumbs.py), the owner's pick of layout C the same day. Each
# card, its page's heading and its title keep the full names people search. tests/test_free_tools.py checks it holds
# every tool once.
MENU = [("Simulators", [(rag_sim.PATH, "RAG", "Watch a search find the answer"), (trace_sim.PATH, "Trace", "Each step on a timeline"),
                        (redteam.PATH, "Red team", "Try to trick the agent"), (decide_sim.PATH, "Decision model", "Grade replies two ways"),
                        (roi_calc.PATH, "ROI", "What an agent saves you")]),
        ("Games", [(detective.PATH, "Trace Detective", "Find the step that broke"),
                   (chef.PATH, "Context Chef", "Pack just what she needs")])]

# Each tool's share picture (seo.tool_card; scripts/make_og.py draws web/og/tool-<key>.jpg): its print, a line that
# says what you get, and a chip for what it is. A change here makes the picture stale until make_og redraws it.
CARDS = {"rag": ("RAG simulator: watch every step, then break it", "Free tool"),
         "roi": ("What would an AI support agent save you?", "Free calculator"),
         "trace": ("Trace simulator: watch an AI agent's trace draw itself", "Free tool"),
         "redteam": ("Red-team simulator: attack an AI agent, see what holds", "Free tool"),
         "decide": ("Decision model vs LLM judge: who should grade?", "Free tool"),
         "detective": ("Trace Detective: find where the AI agent went wrong", "Free game"),
         "chef": ("Context Chef: pack an AI agent's context window", "Free game")}


# Toys for the season, after the tools on /tools: a card each, marked bl-toy, but not in MENU or the home page's menus
# (like the Christmas card and the Starlight Tree by the heading). Each brings its own share picture.
TOYS = [(gesture_tree.PATH, "Gesture Tree", "A Christmas tree of 8,000 lights you steer with your hand in front of your "
         "camera. Open your palm to scatter them, make a fist to gather them, point at a gift to open its photo.",
         "Play with it", "tree"),
        (popup_card.PATH, "Pop-up Tree Card", "Pick a tree, decorate it with stickers, and fold it into a 3D card that "
         "snows and lights up. Save it as a picture or send it as a link.", "Make a card", "popup")]

def _pic(key: str) -> str:
    """The card's print: a card catalog lifting one gold card (RAG), a coin plant beside an hourglass (ROI), a seismograph
    drum drawing a turn's spans (Trace simulator), a gold padlock in a ring of keys that don't fit (Red-team simulator), a brass gauge with green ends and a gold middle band, the blog post's print (Decision model simulator), a lens over a trace's span strips with one strip gold (Trace Detective), a glass jug filled in layers to one gold line
    (Context Chef), a tree of lights over gifts (Gesture Tree), an open pop-up card with a pink tree (Pop-up Tree Card). alt is empty: the card's title, in the same link, says where it goes."""
    small, big = (seo.stamp_art(f"/static/art/tools-{key}-hero{w}.webp") for w in ("-720", ""))
    return (f'<img class="bl-pic" alt="" src="{small}" srcset="{small} 720w, {big} 1440w" '
            'sizes="(max-width: 700px) calc(100vw - 32px), 520px" width="720" height="240" decoding="async">')


def _card(path: str, name: str, desc: str, go: str, pic: str, toy: bool = False) -> str:
    li = '<li class="bl-toy">' if toy else "<li>"
    return (f'{li}<a href="{path}">{_pic(pic)}<span><b>{html.escape(name)}</b><span class="bl-stat">{html.escape(desc)}</span></span></a>'
            f'<p class="bl-open"><a class="bl-btn" href="{path}">{html.escape(go)} <span aria-hidden="true">→</span></a></p></li>')


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": TITLE, "url": url, "description": DESCRIPTION,
         "publisher": seo.publisher(base), "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": n, "url": f"{base}{path}", "name": name}
             for n, (path, name, *_) in enumerate(TOOLS, 1)]}},
        seo._crumbs(base, ("Home", "/"), ("Playground", PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="", image=seo._og_tags(seo.og_card("home"), base), ld=ld)
    cards = "".join(_card(*t) for t in TOOLS) + "".join(_card(*t, toy=True) for t in TOYS)
    return (head + f"""<body>{seo._bar("tools")}<main class="bl-wrap bl-tools">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Playground</nav>
<h1>Playground</h1>
<ul class="bl-list bl-grid">{cards}</ul></main>{seo.FOOT}</body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))


# ---- each tool in words, for agents that run no script: /tools/<key>.md, and all of them in /llms-full.txt -----------
MODULES = {"rag": rag_sim, "roi": roi_calc, "trace": trace_sim, "redteam": redteam, "decide": decide_sim,
           "detective": detective, "chef": chef}


def updated(key: str):
    """When a tool last changed (seo.tool_changed): its sitemap lastmod and its page's dateModified."""
    return seo.tool_changed(key, f"{MODULES[key].__name__.rsplit('.', 1)[-1]}.py")


def markdown(key: str, base: str) -> str:
    """A tool as Markdown: what it is and does, what the page shows when it's drawn by a script (the red-team and
    decision model simulators), its questions, and where the course and the blog teach it."""
    m = MODULES[key]
    path, name, what, *_ = next(t for t in TOOLS if t[-1] == key)
    faq = m.faq() if callable(getattr(m, "faq", None)) else m.FAQ
    by = {p["slug"]: p for p in seo.posts()}
    d = updated(key)
    out = [f"# {m.TITLE}", "", f"> {m.DESCRIPTION}", "",
           f"{name}, a free tool from {seo.SITE_NAME}: {what} It runs in the browser at {base}{path}"
           + (f" (last changed {d.isoformat()})." if d else "."), ""]
    if hasattr(m, "markdown"):
        out += [m.markdown(), ""]
    out += ["## Questions", ""] + [f"### {q}\n\n{a}\n" for q, a in faq]
    out += ["## In the free course", ""] + [f"- [{t}]({base}{href}): {w}" for href, t, w in m.COURSE]
    out += ["", "## On the blog", ""] + [f"- [{by[s]['title']}]({base}/blog/{s}.md)" for s in m.POSTS if s in by]
    return "\n".join(out) + "\n"


@router.get("/tools/{key}.md")
def tool_md(key: str, request: Request):
    if key not in MODULES:
        raise HTTPException(404, "No such tool")
    base = seo.base_url(request)
    return PlainTextResponse(markdown(key, base), media_type="text/markdown; charset=utf-8", headers={
        "X-Robots-Tag": "noindex", "Link": f'<{base}{MODULES[key].PATH}>; rel="canonical"'})
