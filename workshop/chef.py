"""Context Chef: a free game at /tools/chef. Each ticket is a customer's question, and the stockpot is Penny's context
window. The player ladles in what the question needs from the pantry (a help article, a tool's result, the chat so far)
and fires: Penny answers with only what is in the pot. It drills Unit 1 (the model knows your store only from the
request), Unit 2 (the chat is sent again, and trimming by age drops facts) and Unit 5 (the context window, and a tool is
one more model call), whose end screens link it.

No model runs when you play: the game plays in the browser (web/tools/chef.js, with chef.html, games.css and chef.css)
and keeps your best night and each ticket's best stars in localStorage. Penny's answers are her real ones, recorded once
for every mix of what each ticket needs (web/tools/chef_answers.json, scripts/record_chef_answers.py). Things a ticket
doesn't need change the pot's size and the cost, not her words. Whether a dish is right was read by hand, one recorded
answer at a time (VERDICTS); tests/test_chef.py checks the tickets' facts against the store's own data.

The pot holds WINDOW tokens, shrunk for the game so packing it is a choice. Past the rim the oldest thing you added
spills out (an agent that trims a long chat keeps the newest, Unit 2, lesson 2); her prompt and the question are pinned.
Scoring: a right dish earns a tip by its stars (3 for nothing extra, 2 for up to SPARE extra tokens, else 1), halved if
the customer waited past PATIENCE seconds; a wrong one costs WRONG and the customer comes back once. Three 3-star dishes
in a row start a lean streak, worth a dollar more a dish.
"""
import hashlib
import html
import json
import re
from functools import lru_cache
from itertools import combinations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/chef"
ANSWERS = TOOLS / "chef_answers.json"

WINDOW = 1000     # the pot, in tokens
PATIENCE = 40     # seconds a customer waits before the tip halves
SPARE = 350       # extra tokens a 2-star dish may carry
TIPS = {3: 6, 2: 4, 1: 2}
WRONG = -5
ARTICLES = sorted(p.stem for p in (ROOT / "data" / "articles").glob("*.md"))
RANKS = [(45, "Head chef"), (30, "Sous-chef"), (15, "Line cook"), (-1000, "Dishwasher")]

TITLE = "Context Chef: pack an AI agent's context window"
DESCRIPTION = ("A free game: pack an AI agent's context with just what each customer asks. Miss a fact and she "
               "guesses; overfill the pot and the oldest spills out.")
COURSE = [("/learn/prompt#facts", "Unit 1, lesson 3: Rules & facts", "the model knows your store only from the request"),
          ("/learn/memory#forget", "Unit 2, lesson 1: Conversation memory", "why the chat is sent again on every call"),
          ("/learn/memory#long", "Unit 2, lesson 2: Context trimming", "what an agent loses when it keeps only the newest"),
          ("/learn/knowledge#unread", "Unit 3, lesson 1: Why models hallucinate", "asked what only your articles know, a model guesses"),
          ("/learn/loop#context", "Unit 5, lesson 4: Context window", "give the model what it needs on each call, and trim the rest")]
POSTS = ["how-ai-agents-remember-a-conversation", "rag-for-a-support-agent", "what-is-an-agent-loop"]
FAQ = [
    ("What is Context Chef?", "A free game about an AI agent's context: everything the model reads on one call. Each "
     "ticket is a customer's question to Penny, the service agent of a made-up kitchen store. Ladle what the question "
     "needs into the pot, then fire: Penny answers with only what's in it."),
    ("What is a context window?", "The most a model can read on one call, counted in tokens, pieces of words. The "
     "agent's code fills it on every call: the prompt, the chat so far, help articles, tool results and the question. "
     "What isn't in it, the model doesn't know."),
    ("Why not put everything in?", "It doesn't fit, and you pay for every token on every call. Penny's "
     f"{len(ARTICLES)} help articles together are many times this pot. Past its {WINDOW:,}-token rim, the oldest thing you added spills out, the way "
     "an agent that trims a long chat keeps only the newest messages."),
    ("Why does a tool cost more?", "A tool is one more model call. The model asks for it, the code runs it, and the "
     "whole context goes back to the model with the result. So each tool in the pot sends the pot again."),
    ("How does the scoring work?", f"A right dish earns a tip by its stars: 3 for nothing extra, 2 for up to {SPARE} "
     f"tokens extra, 1 for more. A customer waits {PATIENCE} seconds before the tip halves, and a wrong dish costs "
     f"${-WRONG} and brings them back once. Three 3-star dishes in a row start a lean streak, a dollar more a dish."),
    ("Are the answers real?", "Yes. They're Penny's real replies, recorded once for each mix of the facts a "
     "question needs, so playing costs nothing and no model runs. The pot is shrunk for the game; a real window is far bigger, "
     "but it fills the same way. Your best night is saved only in your browser."),
]

DATA = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]
NAMES = {c["id"]: c["name"] for c in DATA["customers"]}
BASE = ("You are Penny, the friendly service agent for Copper Pot, a home and kitchen store. You're chatting on the "
        "store's site with the signed-in customer, {name}. Be warm and brief: two or three sentences.")


def _article(slug: str) -> str:
    text = (ROOT / "data" / "articles" / f"{slug}.md").read_text(encoding="utf-8")
    return re.sub(r"\A---.*?---\s*", "", text, flags=re.S).strip()


def _orders(cust: str) -> str:
    keep = ("id", "item", "variant", "total", "status", "delivered_days_ago", "purchased_from", "final_sale")
    rows = [{k: o[k] for k in keep if k in o} | ({"carrier": o["tracking"]["carrier"]} if o.get("tracking") else {})
            for o in DATA["orders"] if o["customer_id"] == cust]
    return "Result of list_my_orders:\n" + json.dumps(rows)


def _catalog() -> str:
    rows = [{"name": p["name"], "price": p["price"], "in_stock": p.get("in_stock", True)} for p in PRODUCTS]
    return "Result of search_products:\n" + json.dumps(rows)


# The pantry. kind: sys (her prompt) and ask (the question) are pinned in the pot; art is a help article, tool a tool's
# result (one more model call), chat the earlier turns. "all" is every article at once: it never fits.
ITEMS = {
    "prompt": {"label": "Her prompt", "icon": "📜", "kind": "sys", "note": "Who she is and how to talk"},
    "ask": {"label": "The question", "icon": "❓", "kind": "ask", "note": "What the customer just asked"},
    "returns": {"label": "Returns article", "icon": "↩️", "kind": "art", "note": "Help center: returns and refunds"},
    "shipping": {"label": "Shipping article", "icon": "🚚", "kind": "art", "note": "Help center: shipping and delivery"},
    "care": {"label": "Cast iron care", "icon": "🍳", "kind": "art", "note": "Help center: cast iron and enamel care"},
    "orders": {"label": "Look up their orders", "icon": "📦", "kind": "tool", "note": "A tool: their orders, one more model call"},
    "catalog": {"label": "Search the catalog", "icon": "🔎", "kind": "tool", "note": "A tool: every product and its stock, one more model call"},
    "chat": {"label": "The chat so far", "icon": "💬", "kind": "chat", "note": "The earlier messages in this chat"},
    "all": {"label": "Every help article", "icon": "📚", "kind": "art", "note": f"All {len(ARTICLES)} of them, to be safe"},
}
TEXT = {"returns": _article("returns-and-refunds"), "shipping": _article("shipping-options-and-delivery-times"),
        "care": _article("cast-iron-care-and-seasoning"), "catalog": _catalog(),
        "all": "\n\n".join(_article(s) for s in ARTICLES)}

SAM_CHAT = [("user", "I'm buying two of the oak counter stools for my mom."),
            ("assistant", "Lovely choice! The oak counter stool is $179 each."),
            ("user", "Can they go to her place in Denver instead of mine?"),
            ("assistant", "Yes, you can send them to any street address in the US, so Denver's no problem.")]

TICKETS = [
    {"id": "canada", "who": "cust_sam", "ask": "Do you ship to Canada? My brother lives in Toronto.", "needs": ["shipping"]},
    {"id": "napkins", "who": "cust_maya", "ask": "Where are my linen napkins?", "needs": ["orders"]},
    {"id": "skillet", "who": "cust_jordan", "ask": "Can I still send back the skillet I bought?", "needs": ["returns", "orders"]},
    {"id": "refund", "who": "cust_maya", "ask": "If I send something back, how long until I get my money?", "needs": ["returns"]},
    {"id": "stools", "who": "cust_sam", "ask": "Great. How long until they get there?", "needs": ["chat", "shipping"], "chat": SAM_CHAT},
    {"id": "rust", "who": "cust_jordan", "ask": "My skillet got orange rust spots. Is that covered by the warranty?", "needs": ["care"]},
    {"id": "knife", "who": "cust_maya", "ask": "Is the 9-inch bread knife in stock?", "needs": ["catalog"]},
    {"id": "dutch", "who": "cust_sam", "ask": "Can my enameled Dutch oven go in the dishwasher?", "needs": ["care"]},
]

# Read by hand from chef_answers.json: right, guess (she made something up: burnt) or stuck (she couldn't answer: raw).
# A key missing here is a pot with all the ticket needs, and right. Record again and these must be read again.
VERDICTS: dict[str, tuple[str, str]] = {
    "canada:-": ("guess", "No shipping article, so she sent Sam to try the address at checkout. The answer is a plain no: Copper Pot ships within the US only."),
    "napkins:-": ("stuck", "No order lookup, so she asked Maya for an order number, though Maya is signed in."),
    "skillet:-": ("stuck", "With neither the date nor the rule in the pot, she had to ask when the skillet was bought."),
    "skillet:orders": ("stuck", "She saw the skillet came 45 days ago, but without the returns article she didn't know the window is 30 days."),
    "skillet:returns": ("stuck", "She had the 30-day rule, but without the order lookup she had to ask when the skillet came."),
    "refund:-": ("stuck", "She knew refunds go back to the card, but not Copper Pot's 5-10 business days. That's in the returns article."),
    "stools:-": ("stuck", "The chat wasn't in the pot, so she forgot the stools and asked Sam which item they meant."),
    "stools:chat": ("stuck", "She remembered the stools, but without the shipping article she couldn't say furniture takes 7-14 business days."),
    "stools:shipping": ("guess", "The chat wasn't in the pot, so she forgot it's two stools, read out every shipping speed and left Sam to pick."),
    "rust:-": ("stuck", "Without the care guide she couldn't say, and asked Jordan what brand the skillet is. The guide says rust from storage isn't covered."),
    "knife:-": ("stuck", "No catalog search, so she couldn't see the stock and sent Maya to the product page."),
    "dutch:-": ("guess", "No care guide, so she answered for Dutch ovens in general and sent Sam to the maker's instructions. Copper Pot's guide says yes."),
}


def text_of(key: str, t: dict) -> str:
    if key == "prompt":
        return BASE.format(name=NAMES[t["who"]])
    if key == "ask":
        return t["ask"]
    if key == "orders":
        return _orders(t["who"])
    if key == "chat":
        return "\n".join(f"{r}: {m}" for r, m in t.get("chat", []))
    return TEXT[key]


def size(key: str, t: dict) -> int:
    """Tokens, roughly: about 4 characters each, rounded up to 10."""
    n = len(text_of(key, t))
    return 0 if not n else -(-n // 40) * 10


def messages(t: dict, keys) -> list[dict]:
    """The request Penny's answer was recorded with: her prompt and the ticket's items in it, the chat, the question."""
    system = text_of("prompt", t)
    for k in ("returns", "shipping", "care", "orders", "catalog"):
        if k in keys:
            system += "\n\n" + text_of(k, t)
    chat = [{"role": r, "content": m} for r, m in t.get("chat", [])] if "chat" in keys else []
    return [{"role": "system", "content": system}, *chat, {"role": "user", "content": t["ask"]}]


def subsets(t: dict) -> list[tuple[str, ...]]:
    need = sorted(t["needs"])
    return [c for n in range(len(need) + 1) for c in combinations(need, n)]


def key_of(keys) -> str:
    return "+".join(sorted(keys)) or "-"


def sig(t: dict, keys) -> str:
    """What an answer was recorded from: change an article or the prompt, and its answers must be recorded again."""
    return hashlib.sha256(json.dumps(messages(t, keys), ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def verdict(tid: str, k: str, t: dict) -> tuple[str, str]:
    if f"{tid}:{k}" in VERDICTS:
        return VERDICTS[f"{tid}:{k}"]
    return ("right", "") if k == key_of(t["needs"]) else ("stuck", "")


def answers() -> dict:
    return json.loads(ANSWERS.read_text(encoding="utf-8")) if ANSWERS.exists() else {}


def tickets() -> list[dict]:
    rec = answers()
    out = []
    for t in TICKETS:
        reps = {}
        for c in subsets(t):
            k = key_of(c)
            r = rec.get(t["id"], {}).get(k, {})
            v, why = verdict(t["id"], k, t)
            reps[k] = {"reply": r.get("reply", "(not recorded yet)"), "out": r.get("tokens_out", 60), "v": v, "why": why}
        first = NAMES[t["who"]].split()[0]
        out.append({"id": t["id"], "name": first, "art": f"/static/art/{first.lower()}.svg", "ask": t["ask"],
                    "needs": t["needs"], "chat": [m for _, m in t.get("chat", [])],
                    "orders": sum(o["customer_id"] == t["who"] for o in DATA["orders"]),
                    "sizes": {k: size(k, t) for k in ITEMS}, "replies": reps})
    return out


def data() -> dict:
    return {"window": WINDOW, "patience": PATIENCE, "spare": SPARE, "tips": TIPS, "wrong": WRONG, "ranks": RANKS,
            "items": ITEMS, "articles": len(ARTICLES), "tickets": tickets(), "rates": answers().get("_rates", {})}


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
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "Context Chef", "url": url,
         "description": DESCRIPTION, "applicationCategory": "GameApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("chef", "chef.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("Tools", "/tools"), ("Context Chef", PATH)))
    # The games' shared look, then this game's, after the blog's: a rule of the same weight in chef.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra=seo.md_link(PATH), image=seo._og_tags(seo.tool_card("chef"), base),
                     ld=ld + "".join(f'<link rel="stylesheet" href="{_v(n)}">' for n in ("games.css", "chef.css")))
    course, posts = _links()
    body = (TOOLS / "chef.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    for k, v in {"{COURSE}": course, "{POSTS}": posts, "{CODE}": f"{seo.REPO}/blob/main/web/tools/chef.js", "{SHARE}": seo.tool_share("chef"),
                 "{FAQ}": "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in FAQ)}.items():
        body = body.replace(k, v)
    game = json.dumps(data()).replace("</", "<\\/")  # raw text in a script tag: only "</" could end it early
    # The bar marks Tools as here, as a post marks Blog (HOME_SOP D7).
    return (head + f"""<body>{seo._bar("tools")}<main class="gm-page ch-page">
{body}</main>{seo.FOOT}
<script id="ch-data" type="application/json">{game}</script>
{seo.TOOL_SHARE_JS}<script src="{_v("chef.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
