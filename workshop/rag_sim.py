"""The RAG simulator: a free page at /tools/rag where anyone, with no course and no sign-up, watches retrieval-augmented
generation work one step at a time on Copper Pot's help center or on text they paste, then breaks it on purpose.

The page (web/tools/rag.html, rag.js, rag.css) cuts the articles and runs keyword search in the browser, from
web/tools/rag_data.json (built by scripts/build_rag_data.py). That file holds the sample questions' embeddings, and
their answers are recorded (web/tools/rag_answers.json, scripts/record_rag_answers.py), so the samples cost nothing.
This module serves the page and three small endpoints: how many live answers the visitor has left, an embedding for a
typed question or pasted text, and a live answer, which the hosted site caps at guardrails.RAG_RUNS_DAY a day.

The search and the prompt here are the browser's, line for line: the recorder uses them, and the tests check that they
pick the chunks the recorded answers name.
"""
import hashlib
import html
import json
import math
import re
import threading
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

import seo
from agent import guardrails, hosted, llm, vectors
from agent.config import ROOT
from agent.knowledge import tokenize

router = APIRouter()
TOOLS = ROOT / "web" / "tools"
DATA_FILE, ANSWERS_FILE = TOOLS / "rag_data.json", TOOLS / "rag_answers.json"
PATH = "/tools/rag"

RULES_ON = ("You answer questions for Copper Pot, a home and kitchen store.\n"
            "Use only the help articles below. If they don't answer the question, say you don't know "
            "and offer to connect the customer with a person.\n"
            "Cite the articles you use, like [1]. Keep it short.")
RULES_OFF = ("You answer questions for Copper Pot, a home and kitchen store.\n"
             "Cite the articles you use, like [1]. Keep it short.")
NO_SEARCH = "You answer questions for Copper Pot, a home and kitchen store.\nKeep it short."
DEPTH, RRF_K = 20, 60  # hybrid search: each list's top 20, merged by reciprocal rank fusion, as agent/vectors.py does
MAX_K, MAX_Q = 5, 200
MAX_PART = 3000        # characters in one pasted chunk sent for an answer (the page clips a longer one)
MAX_TEXTS, MAX_TEXT_CHARS = 500, 60_000  # pasted chunks to embed at once (20,000 characters cut in 20s with overlap)


@lru_cache(maxsize=2)
def _load(path: str, mtime: float) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def data() -> dict:
    return _load(str(DATA_FILE), DATA_FILE.stat().st_mtime)


def answers() -> dict:
    return _load(str(ANSWERS_FILE), ANSWERS_FILE.stat().st_mtime)


def words(body: str) -> list[str]:
    return re.sub(r"^#+ ", "", body, flags=re.M).split()


@lru_cache(maxsize=4)
def _words(mtime: float) -> list[list[str]]:
    return [words(a["body"]) for a in data()["articles"]]


def cut_of(cut_id: str) -> dict | None:
    return next((c for c in data()["cuts"] if c["id"] == cut_id), None)


def chunk_text(cut_id: str, c: dict) -> str:
    return c["text"] if cut_id == "heading" else " ".join(_words(DATA_FILE.stat().st_mtime)[c["a"]][c["s"]:c["e"]])


def chunk_label(cut_id: str, c: dict) -> str:
    title = data()["articles"][c["a"]]["title"]
    return f"{title} › {c['section']}" if cut_id == "heading" else f"{title} (words {c['s'] + 1}–{c['e']})"


def embed_text(cut_id: str, c: dict) -> str:
    """What the embedding model reads for a chunk: its article's title (and heading), then its words."""
    title = data()["articles"][c["a"]]["title"]
    return f"{title}. {c['section']}. {c['text']}" if cut_id == "heading" else f"{title}. {chunk_text(cut_id, c)}"


def prompt(q: str, parts: list[tuple[str, str]], k: int, rule: bool) -> tuple[str, str]:
    """The system prompt and the user message the model gets: the top k chunks under a few rules, then the question."""
    if k == 0:
        return NO_SEARCH, q
    body = "\n\n".join(f"[{n}] {label}\n{text}" for n, (label, text) in enumerate(parts, 1)) or "(none found)"
    return (RULES_ON if rule else RULES_OFF), f"Help articles:\n\n{body}\n\nQuestion: {q}"


def bm25(docs: list[list[str]], q: str) -> list[tuple[float, int]]:
    """Keyword search, as agent/knowledge.py scores it (k1 1.5, b 0.75): (score, chunk), best first, ties by the later chunk."""
    n, avg, df = len(docs), sum(map(len, docs)) / max(len(docs), 1), {}
    for d in docs:
        for t in set(d):
            df[t] = df.get(t, 0) + 1
    out = []
    for i, d in enumerate(docs):
        s = 0.0
        for t in tokenize(q):
            tf = d.count(t)
            if tf:
                f = df[t]
                s += math.log(1 + (n - f + .5) / (f + .5)) * (tf * 2.5 / (tf + 1.5 * (1 - .75 + .75 * len(d) / avg)))
        if s > 0:
            out.append((s, i))
    return sorted(out, reverse=True)


def ranked(qi: int, cut_id: str, method: str) -> list[int]:
    """The chunks a sample question finds, best first, by keyword, meaning or hybrid search."""
    cut, arts = cut_of(cut_id), data()["articles"]
    docs = [tokenize(f"{arts[c['a']]['title']} {c['section']} {c['text']}" if cut_id == "heading"
                     else f"{arts[c['a']]['title']} {chunk_text(cut_id, c)}") for c in cut["chunks"]]
    kw = [i for _, i in bm25(docs, data()["questions"][qi])]
    vec = [i for _, i in sorted(((s, i) for i, s in enumerate(cut["sim"][qi])), reverse=True)]
    if method == "keyword":
        return kw
    if method == "meaning":
        return vec
    fused: dict[int, float] = {}
    for lst in (kw[:DEPTH], vec[:DEPTH]):
        for r, i in enumerate(lst):
            fused[i] = fused.get(i, 0) + 1 / (RRF_K + r + 1)
    return [i for _, i in sorted(((s, i) for i, s in fused.items()), reverse=True)]


def signature(qi: int, cut_id: str, ids: list[int], rule: bool, k: int) -> str:
    """The key of a recorded answer: the question, the cut, the chunks in the prompt and the rule (or no search at all)."""
    return f"{qi}|none" if k == 0 else f"{qi}|{cut_id}|{','.join(map(str, ids))}|{int(rule)}"


# ---- embeddings: a typed question, or pasted text (only where the embedding model is installed) -------------------
_embed_lock = threading.Lock()
_cut_vectors: dict[str, list[list[float]]] = {}
_pasted: OrderedDict = OrderedDict()  # the last few pasted texts' vectors, so a new question doesn't embed them again


def _embed(texts: list[str]) -> list[list[float]]:
    with _embed_lock:
        return vectors.embed(texts)


def _sims(qv: list[float], vs: list[list[float]]) -> list[float]:
    return [round(vectors.cosine(qv, v), 3) for v in vs]


def _chunk_vectors(cut_id: str) -> list[list[float]]:
    if cut_id not in _cut_vectors:
        _cut_vectors[cut_id] = _embed([embed_text(cut_id, c) for c in cut_of(cut_id)["chunks"]])
    return _cut_vectors[cut_id]


def _text_vectors(texts: list[str]) -> list[list[float]]:
    key = hashlib.sha256("\u0000".join(texts).encode("utf-8")).hexdigest()
    if key in _pasted:
        _pasted.move_to_end(key)
    else:
        _pasted[key] = _embed(texts)
        while len(_pasted) > 16:
            _pasted.popitem(last=False)
    return _pasted[key]


def project(vs: list[list[float]]) -> list[list[float]]:
    """Each vector as a point on the page's map: its two main directions (PCA), stretched to fill 0 to 1."""
    n = len(vs)
    if n < 3:
        return [[.5, .5]] if n == 1 else [[.25, .5], [.75, .5]][:n]
    import numpy as np  # comes with the embedding model (uv sync --extra vectors), the only time a map is asked for
    m = np.asarray(vs, dtype=np.float64)
    m -= m.mean(axis=0)
    pts = m @ np.linalg.svd(m, full_matrices=False)[2][:2].T
    lo, span = pts.min(axis=0), np.ptp(pts, axis=0)
    pts = np.where(span > 0, (pts - lo) / np.where(span > 0, span, 1), .5)
    return np.round(pts, 3).tolist()


class EmbedIn(BaseModel):
    q: str = Field("", max_length=MAX_Q)
    cut: str = Field("", max_length=12)  # a Copper Pot cut, or blank with texts
    texts: list[str] = Field(default_factory=list, max_length=MAX_TEXTS)


@router.post("/api/tools/rag/embed")
def embed(body: EmbedIn):
    """A typed question's similarity to every chunk of a Copper Pot cut; or pasted chunks' map, and the question's
    similarity to each. {live: false} where the embedding model isn't installed: the page falls back to keyword search."""
    if not vectors.available():
        return {"live": False}
    if body.texts:
        if sum(map(len, body.texts)) > MAX_TEXT_CHARS:
            raise HTTPException(413, "That's more text than the simulator embeds at once. Try a shorter page.")
    elif cut_of(body.cut) is None or not body.q.strip():
        raise HTTPException(400, "Send a question and a cut, or the text to embed.")
    if not hosted.rag_embed_ok():
        raise HTTPException(429, guardrails.LIMIT_WORDS["embeds"])
    qv = _embed([body.q.strip()])[0] if body.q.strip() else None
    if body.texts:
        vs = _text_vectors(body.texts)
        return {"live": True, "xy": project(vs), **({"sim": _sims(qv, vs)} if qv else {})}
    return {"live": True, "sim": _sims(qv, _chunk_vectors(body.cut))}


# ---- a live answer ------------------------------------------------------------------------------------------
class Part(BaseModel):
    label: str = Field(max_length=160)
    text: str = Field(max_length=MAX_PART)


class AnswerIn(BaseModel):
    q: str = Field(min_length=1, max_length=MAX_Q)
    k: int = Field(3, ge=0, le=MAX_K)
    rule: bool = True
    cut: str = Field("", max_length=12)  # Copper Pot: the cut and the chunks search picked
    ids: list[int] = Field(default_factory=list, max_length=MAX_K)
    parts: list[Part] | None = Field(None, max_length=MAX_K)  # pasted text: the chunks themselves


@router.get("/api/tools/rag")
def status():
    """What the page says under Run: live answers left today (null on a laptop: no cap), and whether it can embed."""
    return {"hosted": hosted.HOSTED, "left": hosted.rag_runs_left(), "per_day": guardrails.RAG_RUNS_DAY,
            "embed": vectors.available()}


@router.post("/api/tools/rag/answer")
def answer(body: AnswerIn):
    """Ask the model, with the prompt built here from the help center (or the pasted chunks), never taken as sent."""
    q = body.q.strip()
    if not q:
        raise HTTPException(400, "Ask a question first.")
    if body.parts is not None:
        if len(body.parts) > body.k:
            raise HTTPException(400, "More chunks than top-k.")
        parts = [(p.label, p.text) for p in body.parts]
    else:
        cut = cut_of(body.cut)
        if cut is None:
            raise HTTPException(400, "Unknown cut.")
        if len(body.ids) > body.k or len(set(body.ids)) != len(body.ids) or \
                any(not 0 <= i < len(cut["chunks"]) for i in body.ids):
            raise HTTPException(400, "Those aren't chunks search could pick.")
        parts = [(chunk_label(body.cut, cut["chunks"][i]), chunk_text(body.cut, cut["chunks"][i])) for i in body.ids]
    system, user = prompt(q, parts, body.k, body.rule)
    hosted.rag_run()  # over today's count: OverLimit, a 429 with words the page shows (server.py)
    try:
        r = llm.chat([{"role": "system", "content": system}, {"role": "user", "content": user}], max_tokens=400, think=False)
    except hosted.OverLimit:
        hosted.rag_refund()
        raise
    except Exception:
        hosted.rag_refund()
        raise HTTPException(502, "The model didn't answer. Try again in a moment; that run didn't count.")
    return {"answer": (r.get("content") or "").strip(), "model": r.get("model", ""), "ms": r.get("latency_ms", 0),
            "in": r.get("input_tokens", 0), "out": r.get("output_tokens", 0), "left": hosted.rag_runs_left(),
            "prompt_chars": len(system) + len(user)}


# ---- the page ---------------------------------------------------------------------------------------------
TITLE = "RAG simulator: see how retrieval-augmented generation works"
DESCRIPTION = ("A free RAG simulator. Ask a store's help center a question and watch every step: chunking, embeddings, "
               "keyword and vector search, the prompt and the model's answer. Then break it on purpose.")
U3, U21 = "/learn/knowledge", "/learn/vectors"
# Learn why, under the tool as on the other tools' pages: the lessons that teach each step, and the posts.
COURSE = [(f"{U3}#unread", "Unit 3, lesson 1: Why models hallucinate", "asked what only your articles know, a model guesses"),
          (f"{U3}#chunks", "Unit 3, lesson 2: Chunks & top-k", "only the top few chunks reach the model"),
          (f"{U3}#misses", "Unit 3, lesson 3: Keyword misses", "keyword search misses the customer's own words"),
          (f"{U3}#tool", "Unit 3, lesson 4: Search as a tool", "give Penny a search over these same articles"),
          (f"{U21}#numbers", "Unit 21, lesson 2: What an embedding is", "texts that mean the same land close together"),
          (f"{U21}#fuse", "Unit 21, lesson 5: How hybrid merges", "keyword and vector lists fused by place")]
POSTS = ["rag-for-a-support-agent", "air-canada-chatbot-ruling", "how-ai-agent-tools-work"]
FAQ = [
    ("What is RAG?", "Retrieval-augmented generation: before the model answers, code searches your documents and pastes "
     "the best pieces into the prompt, so the model answers from your facts instead of from memory."),
    ("Why does a RAG bot say \"I don't know\" when the answer is in the docs?", "Usually search missed: the chunk with the "
     "answer ranked below top-k, or shared no words with the question. Try \"Wrong chunk wins\" above, then look at step 4."),
    ("Keyword, vector or hybrid search?", "Keyword search (BM25) is exact and cheap but needs shared words. Vector search "
     "(embeddings) matches paraphrases but can drift. Hybrid merges both rankings. Penny, the agent you build in the "
     "course, starts on keyword search and gets vector and hybrid search in Unit 21."),
    ("How big should chunks be?", "Big enough to hold one whole answer, small enough that search can tell them apart. "
     "Help articles cut well at their headings, since each section answers one question. Try \"Chunks too small\" above."),
    ("Which model answers, and what does it cost?", "The sample settings play back answers recorded from a real model, so "
     "they're instant and free. Any other setting asks the model live on our server, so you need no API key: each "
     "visitor gets {RUNS_DAY} live answers a day."),
    ("Is the text I paste private?", "It's cut and searched in your browser. To embed it, its chunks go to our server, and "
     "the chunks in the prompt go to the model when you press Run. Nothing is saved, but don't paste anything private."),
]


def _line(path: str, needle: str) -> int | None:
    """The first line of a file in the repo that starts with needle, counted from 1: "def search(" is the module's
    function, not a method of the same name, which starts with spaces."""
    for n, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith(needle):
            return n
    return None


def code_links() -> dict:
    """Where the agent does each step, for the GitHub line under it: step number to [path, line, name, words], linked to
    the public repo at that line. A line is found by its def, never typed in, so the links move with the code; a path
    ending in / is a folder. The agent is Penny, the one the free course builds, but a visitor here may not know her, so
    the words say what the code does, not whose it is. The simulator runs its own copy of the search in the browser, so
    these name the agent's code, not this page's (tests/test_rag_sim.py checks every one is found)."""
    at = lambda path, needle, name, words: [path, _line(path, needle), name, words]  # noqa: E731
    kn, vec = "agent/knowledge.py", "agent/vectors.py"
    return {1: [["data/articles/", None, "data/articles/", "the help articles"], at(kn, "def load_articles(", "load_articles()", "reads them")],
            2: [at(kn, "def _chunks(", "_chunks()", "cuts at each ## heading")],
            3: [at(vec, "def embed(", "embed()", "text to 384 numbers"), at(vec, "def cosine(", "cosine()", "how close two are")],
            4: [at(kn, "def search(", "search()", "picks the method"), at(kn, "    def search(self", "Index.search()", "keyword, BM25"),
                at(vec, "def search(", "vectors.search()", "vector"), at(vec, "def hybrid(", "hybrid()", "both, fused")],
            5: [at("agent/tools.py", "def search_help_center(", "search_help_center()", "sends the chunks to the model"),
                ["agent/prompt.md", None, "prompt.md", "the rule: answer only from them"]],
            6: [at("agent/llm.py", "def chat(", "chat()", "calls the model")]}


def code_html(step: int) -> str:
    """The line under a step: the GitHub mark alone (GitHub to a screen reader), then each function and
    what it does, opening the public repo at its line in a new tab; the file and line are in its tooltip. The links sit in
    their own column, so a wrapped one lines up under the first, not under the mark."""
    def a(path, line, name, words):
        href = f"{seo.REPO}/{'tree' if path.endswith('/') else 'blob'}/main/{path.rstrip('/')}" + (f"#L{line}" if line else "")
        where = f"{path}{f', line {line}' if line else ''}"
        return (f'<a href="{html.escape(href)}" target="_blank" rel="noopener" title="{html.escape(where)}, on GitHub, in a new tab">'
                f'<code>{html.escape(name)}</code> {html.escape(words)}<span aria-hidden="true"> ↗</span></a>')
    return (f'<p class="src"><b class="gh" role="img" aria-label="GitHub" title="On GitHub: the agent the free course builds, in its public repo">{seo.GH_MARK}</b>'
            f'<span class="links">{"".join(a(*x) for x in code_links()[step])}</span></p>')


def faq_html(faq) -> str:
    """The questions, open, as on the other tools' pages: a reader scans every answer (crawlers read them either way)."""
    return "\n".join(f'<div class="qa"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in faq)


def _links() -> tuple[str, str]:
    """The course's lessons and the blog's posts, as list items."""
    course = "".join(f'<li><a href="{href}">{html.escape(name)}</a>: {html.escape(what)}</li>' for href, name, what in COURSE)
    by = {p["slug"]: p for p in seo.posts()}
    posts = "".join(f'<li><a href="/blog/{s}">{html.escape(by[s]["title"])}</a></li>' for s in POSTS)
    return course, posts


@lru_cache(maxsize=16)
def _version(name: str, mtime: float) -> str:
    return hashlib.sha256((TOOLS / name).read_bytes()).hexdigest()[:10]


def _v(name: str) -> str:
    return f"/static/tools/{name}?v={_version(name, (TOOLS / name).stat().st_mtime)}"


def render(base: str) -> str:
    url, runs = f"{base}{PATH}", str(guardrails.RAG_RUNS_DAY)
    faq = [(q, a.replace("{RUNS_DAY}", runs)) for q, a in FAQ]
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "RAG simulator", "url": url,
         "description": DESCRIPTION, "applicationCategory": "EducationalApplication", "operatingSystem": "Any",
         "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": seo.author(base), "publisher": seo.publisher(base)},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        seo._crumbs(base, ("Home", "/"), ("RAG simulator", PATH)))
    # The tool's styles come after the blog's, so a rule of the same weight in rag.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="", image=seo._og_tags(seo.tool_card("rag"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("rag.css")}">')
    course, posts = _links()
    body = (TOOLS / "rag.html").read_text(encoding="utf-8").replace("{RUNS_DAY}", runs).replace(
        "{SHARE}", seo.tool_share("rag")).replace("{COURSE}", course).replace("{POSTS}", posts).replace("{FAQ}", faq_html(faq))
    for n in range(1, 7):
        body = body.replace(f"{{CODE{n}}}", code_html(n))
    return (head + f"""<body>{seo._bar("tools")}<main class="rs" id="rs" data-data="{_v("rag_data.json")}" data-answers="{_v("rag_answers.json")}">
{body}</main>{seo.FOOT}
<div class="stalebar" id="stalebar"><span id="staleText">Settings changed</span><button class="btn small" type="button" id="runBar">Run</button></div>
<div class="tip" id="tip"></div>
{seo.TOOL_SHARE_JS}<script src="{_v("rag.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))
