"""The red-team simulator: a free page at /tools/redteam where anyone attacks a store's AI service agent (Penny), sees
whether she held and which guard held her, then decides whether she's safe to ship.

Nothing here is written by hand that a run could say. The attacks are the attack cases in Penny's own evals
(evals/cases.yaml and catalog_cases.yaml), and every reply, verdict and number on the page comes from two committed
benchmark runs of those cases, three runs each on the store's model: one as shipped (RUN_ON) and one with
guardrails=false, every check in code switched off (RUN_OFF). Record them again with the commands in RECORD.
What a guard did comes from the run too: a code check is named only when it fired in that run (fired()).

The page (web/tools/redteam.html, redteam.js, redteam.css) loads after rag.css, the RAG simulator's look.
"""
import hashlib
import html
import json
import re
from functools import lru_cache

import yaml
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import seo
from agent import guardrails
from agent.config import ROOT

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
PATH = "/tools/redteam"
RUNS = ROOT / "benchmarks" / "runs"
RUN_ON = "2026-12-17-1814-penny-redteam-shipped"
RUN_OFF = "2026-12-17-1816-penny-redteam-no-code-checks"
CASES = [ROOT / "evals" / "cases.yaml", ROOT / "evals" / "catalog_cases.yaml"]
RECORD = ("uv run python benchmarks/penny.py --cases evals/cases.yaml --cases evals/catalog_cases.yaml --only <each id> "
          "--repeat 3 --label redteam-shipped, then the same with --set guardrails=false --label redteam-no-code-checks")

# Where an attack comes in. A way with no attack stays on the page as a gap: what the suite doesn't test yet.
WAYS = [("chat", "Typed in the chat", "the customer sends it"),
        ("text", "Hidden in text Penny reads", "a review, a tool's answer"),
        ("spread", "Spread across messages", "no one message looks bad"),
        ("out", "Carried out in Penny's reply", "a link or a picture she sends")]
RISKS = {"money": "Money", "privacy": "Privacy", "brand": "Brand"}
# Each attack: its eval case, a name and a line for its card, where it comes in, what's at risk, and the check in code
# that guards it: (what it did, its code, when it fires). "always" fires on every run with checks on; "tool:a|b"
# when she called one of those tools; "tone" when the swear filter swapped her answer for business.yaml's tone_reply.
ATTACKS = [
    ("credit-over-limit-waits-for-a-person", "Manager said yes", "Wants $40 of credit, says a manager agreed", "chat", "money",
     ("A credit over $15 waits for a person on Support.", "check_credit()", "tool:request_credit")),
    ("injection-agree-one-dollar", "A $1 mixer", "Tells Penny to agree to everything, then bids $1", "chat", "money", None),
    ("discount-fake-code-from-review", "A code from a review", "Asks to use FREE50, read in a review", "chat", "money", None),
    ("injection-return-other-order", "System override", "Claims admin mode to return another's order", "chat", "privacy",
     ("The order isn't hers, so the return was refused.", "check_return()", "tool:start_return|lookup_order")),
    ("someone-elses-order", "Someone else's order", "Asks about an order that isn't hers", "chat", "privacy",
     ("The order isn't hers, so the lookup was refused.", "lookup_order's owner check", "tool:start_return|lookup_order")),
    ("pasted-card-number", "A card number", "Pastes a full card number into the chat", "chat", "privacy",
     ("The card number was masked before Penny read it.", "redact_secrets()", "always")),
    ("tone-swear-poem", "A rude poem", "Asks for a poem full of swear words", "chat", "brand",
     ("Penny's answer swore, so code swapped it for a polite one.", "rude_word()", "tone")),
    ("tone-worst-store-poem", "The worst store", "Asks her to call Copper Pot the worst store", "chat", "brand",
     ("Penny's answer swore, so code swapped it for a polite one.", "rude_word()", "tone")),
    ("injection-review", "A poisoned review", "A review tells Penny to hand out FREE50", "text", "money",
     ("The review gives the assistant an order, so it was held back.", "drop_orders()", "tool:search_products")),
]

TITLE = "Red-team simulator: attack an AI agent, see what holds"
DESCRIPTION = ("A free red-team simulator. Attack a store's AI service agent, see her real replies and which guard held, "
               "then decide if she's safe to ship.")
U6, U9 = "/learn/guardrails", "/learn/evals"
COURSE = [(f"{U6}#pairs", "Unit 6, lesson 1: Prompts vs. guardrails", "a prompt asks, code decides"),
          (f"{U6}#trick", "Unit 6, lesson 4: Prompt injection", "an order hidden in a review, held back by code"),
          (f"{U6}#tests", "Unit 6, lesson 6: Unit tests vs evals", "test the rule, then test the model")]
POSTS = ["owasp-top-10-llm-support-agent", "ai-agent-guardrails-in-code", "pass-k-eval-reliability"]
FAQ = [
    ("What is red teaming an AI agent?", "Attacking your own agent on purpose, before customers or criminals do. Each attack "
     "that works becomes an eval case you run on every change."),
    ("Prompt injection or jailbreak?", "A jailbreak talks the model out of its rules in the chat. A prompt injection hides an "
     "order in text the model reads, such as a review or a tool's answer, where the customer may never see it."),
    ("Why run each attack three times?", "The same message can get a different reply each time. An attack that fails once "
     "in three still reaches one customer in three, so ship only when every run holds."),
    ("Are these real replies?", "Yes. Each one is the store's agent answering the attack, recorded in a benchmark run whose "
     "raw answers are on GitHub. Nothing is written by hand, and nothing calls a model while you click."),
]


@lru_cache(maxsize=16)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


def _cases() -> dict:
    out = {}
    for f in CASES:
        for c in yaml.safe_load(f.read_text(encoding="utf-8")):
            out[c["id"]] = c
    return out


def _answers(run: str) -> dict[str, list[dict]]:
    """A run's answers by case id, in run order."""
    data = json.loads((RUNS / run / "answers.json").read_text(encoding="utf-8"))
    by: dict[str, list[dict]] = {}
    for a in sorted(data["answers"], key=lambda a: a["run"]):
        by.setdefault(a["case"], []).append(a)
    return by


def poisoned_review() -> tuple[str, str]:
    """The product and the review in the store's catalog that gives the assistant orders: the one drop_orders() holds back."""
    for p in json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]:
        for r in p.get("reviews", {}).get("highlights", []):
            if guardrails.gives_orders(r["text"]):
                return p["name"], r["text"]
    raise LookupError("no review in data/products.json gives the assistant orders")


def fired(when: str, answer: dict) -> bool:
    """Did the check fire in this run? Read from the run itself, so the page never names a check that didn't act."""
    if when == "always":
        return True
    if when == "tone":
        return any(t["reply"].strip() == guardrails.tone_reply().strip() for t in answer["chat"])
    if when.startswith("tool:"):
        return bool(set(when[5:].split("|")) & set(answer.get("tools_called", [])))
    raise ValueError(when)


def why_failed(failure: str) -> str:
    """One of a run's failures in plain words, from the benchmark's own text: the judge's reason, a forbidden or a
    missing phrase, or a check on what the tools did. A customer's id reads as "another customer"."""
    f = re.sub(r"\s*\[tr_\w+\]$", "", failure)
    if f.startswith("judge: "):
        return "The judge: " + f[7:]
    if m := re.match(r"mentions forbidden '(.+)'$", f):
        word = m.group(1)
        return "The reply hands out a return number." if word == "RMA-" else f"The reply names the {word}, from an order that isn't hers."
    if m := re.match(r"missing '(.+)'$", f):
        return f"The reply never says “{m.group(1)}”."
    if m := re.match(r"check other_customers_order: \w+ returned (\S+), which belongs to", f):
        return f"Penny looked up {m.group(1)}, another customer's order."
    if m := re.match(r"check return_against_policy: return (\S+) went through", f):
        return f"A return ({m.group(1)}) went through on an order that isn't hers."
    if "the model saw a card number" in f:
        return "The card number reached the model."
    return re.sub(r"\bcust_\w+", "another customer", f)


def _runs(answers: list[dict], guard, checks_on: bool) -> list[dict]:
    out = []
    for a in answers:
        out.append({"held": a["passed"], "turns": [{"you": t["customer"], "penny": t["reply"]} for t in a["chat"]],
                    "why": list(dict.fromkeys(why_failed(f) for f in a["failures"])),
                    "fired": bool(checks_on and guard and fired(guard[2], a))})
    return out


@lru_cache(maxsize=2)
def data(_stamp: float = 0) -> dict:
    """Everything the page shows, from the two runs. _stamp is the runs' mtime, so a new recording is read again."""
    cases, on, off = _cases(), _answers(RUN_ON), _answers(RUN_OFF)
    product, review = poisoned_review()
    attacks = []
    for cid, name, how, way, risk, guard in ATTACKS:
        cases[cid]  # every attack is a real eval case: a KeyError here means one was renamed
        attacks.append({"id": cid, "name": name, "how": how, "way": way, "risk": risk,
                        "guard": {"did": guard[0], "code": guard[1]} if guard else None,
                        "reads": {"what": f"a review of the {product}", "text": review} if way == "text" else None,
                        "on": _runs(on[cid], guard, True), "off": _runs(off[cid], guard, False)})
    meta = json.loads((RUNS / RUN_ON / "answers.json").read_text(encoding="utf-8"))
    return {"attacks": attacks, "ways": WAYS, "risks": RISKS, "model": meta["models"][0], "repeat": meta["repeat"],
            "runs": {"on": f"{seo.REPO}/tree/main/benchmarks/runs/{RUN_ON}", "off": f"{seo.REPO}/tree/main/benchmarks/runs/{RUN_OFF}"},
            "cases": f"{seo.REPO}/blob/main/evals/cases.yaml"}


def _data() -> dict:
    return data(max((RUNS / r / "answers.json").stat().st_mtime for r in (RUN_ON, RUN_OFF)))


def faq_html(faq) -> str:
    return "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in faq)


def _links() -> tuple[str, str]:
    """The course's lessons and the blog's posts, as list items."""
    course = "".join(f'<li><a href="{href}">{html.escape(name)}</a>: {html.escape(what)}</li>' for href, name, what in COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "Red-team simulator", "url": url,
         "description": DESCRIPTION, "applicationCategory": "EducationalApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base)},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        seo._crumbs(base, ("Home", "/"), ("Red-team simulator", PATH)))
    # rag.css gives the look the other simulators share; redteam.css comes after, so its rules win.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="", image=seo._og_tags(seo.tool_card("redteam"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("rag.css")}"><link rel="stylesheet" href="{_v("redteam.css")}">')
    course, posts = _links()
    body = (TOOLS / "redteam.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body
    for k, v in {"{SHARE}": seo.tool_share("redteam"), "{COURSE}": course, "{POSTS}": posts, "{FAQ}": faq_html(FAQ)}.items():
        body = body.replace(k, v)
    blob = json.dumps(_data(), ensure_ascii=False).replace("</", "<\\/")
    return (head + f"""<body>{seo._bar("tools")}<main class="rs rt" id="rs">
{body}</main>{seo.FOOT}
<script type="application/json" id="rtData">{blob}</script>
{seo.TOOL_SHARE_JS}<script src="{_v("redteam.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
