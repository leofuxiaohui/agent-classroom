"""The RAG simulator: a free page at /tools/rag where anyone, with no course and no sign-up, watches retrieval-augmented
generation work one step at a time on Copper Pot's help center or on text they paste, then breaks it on purpose.

The page (web/tools/rag.html, rag.js, rag.css) cuts the articles and runs keyword search in the browser, from
web/tools/rag_data.json (built by scripts/build_rag_data.py). That file holds the sample questions' embeddings, and
their answers are recorded (web/tools/rag_answers.json, scripts/record_rag_answers.py), so the samples cost nothing.
This module serves the page and four small endpoints: how many live answers the visitor has left, an embedding for a
typed question or pasted text, a live reranking, and a live answer. The last two share one cap on the hosted site,
guardrails.RAG_RUNS_DAY a day.

The search and the prompt here are the browser's, line for line: the recorder uses them, and the tests check that they
pick the chunks the recorded answers name.
"""
import base64
import hashlib
import html
import json
import math
import os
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
from workshop import tool_quiz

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
# Reranking: a model reads the question with search's DEPTH best chunks and names the RERANK_KEEP that answer it best;
# the rest keep their order behind them. It reads the start of each chunk, RERANK_CHARS characters.
RERANK_KEEP, RERANK_CHARS = 3, 500
RERANK = (f"You rank help articles for a customer's question. Reply with the numbers of the {RERANK_KEEP} that best answer it, "
          "best first, like: 4, 1, 7")
# Who's asking. Everyone searches the public articles; Jordan, signed in with a business account, searches the private one too.
WHO = ("riley", "jordan")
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
    return [words(a["body"]) for a in articles()]


def cut_of(cut_id: str) -> dict | None:
    return next((c for c in data()["cuts"] if c["id"] == cut_id), None)


def chunk_text(cut_id: str, c: dict) -> str:
    return c["text"] if cut_id == "heading" else " ".join(_words(DATA_FILE.stat().st_mtime)[c["a"]][c["s"]:c["e"]])


def chunk_label(cut_id: str, c: dict) -> str:
    title = articles()[c["a"]]["title"]
    return f"{title} › {c['section']}" if cut_id == "heading" else f"{title} (words {c['s'] + 1}–{c['e']})"


def pool(cut_id: str, who: str = "riley") -> list[dict]:
    """The chunks this person's search may find: the public ones, then, for Jordan alone, the private article's. The code
    decides it before any search runs, so the model never sees a chunk this person may not read."""
    chunks = cut_of(cut_id)["chunks"]
    return chunks + data()["private"]["cuts"][cut_id]["chunks"] if who == "jordan" else chunks


def articles() -> list[dict]:
    """The public articles, then the private one: a chunk's "a" is its place in this list."""
    return data()["articles"] + [data()["private"]["article"]]


def embed_text(cut_id: str, c: dict) -> str:
    """What the embedding model reads for a chunk: its article's title (and heading), then its words."""
    title = articles()[c["a"]]["title"]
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


def fuse(kw: list[int], vec: list[int]) -> list[int]:
    """Hybrid: each list's top DEPTH, merged by reciprocal rank fusion. A tie keeps the order the lists were read in,
    keyword first, as agent/vectors.py does."""
    fused: dict[int, float] = {}
    for lst in (kw[:DEPTH], vec[:DEPTH]):
        for r, i in enumerate(lst):
            fused[i] = fused.get(i, 0) + 1 / (RRF_K + r + 1)
    return sorted(fused, key=lambda i: -fused[i])


def ranked(qi: int, cut_id: str, method: str, who: str = "riley") -> list[int]:
    """The chunks a sample question finds, best first, by keyword, meaning or hybrid search."""
    chunks, arts, sims = pool(cut_id, who), articles(), cut_of(cut_id)["sim"][qi]
    if who == "jordan":
        sims = sims + data()["private"]["cuts"][cut_id]["sim"][qi]
    docs = [tokenize(f"{arts[c['a']]['title']} {c['section']} {c['text']}" if cut_id == "heading"
                     else f"{arts[c['a']]['title']} {chunk_text(cut_id, c)}") for c in chunks]
    kw = [i for _, i in bm25(docs, data()["questions"][qi])]
    vec = [i for _, i in sorted(((s, i) for i, s in enumerate(sims)), reverse=True)]
    if method == "keyword":
        return kw
    if method == "meaning":
        return vec
    return fuse(kw, vec)


def rerank(q: str, parts: list[tuple[str, str]]) -> dict:
    """Ask the model which chunks answer the question best. {"picks": their places in parts, best first, ...}"""
    body = "\n\n".join(f"[{n}] {label}\n{text[:RERANK_CHARS]}" for n, (label, text) in enumerate(parts, 1))
    r = llm.chat([{"role": "system", "content": RERANK}, {"role": "user", "content": f"Question: {q}\n\n{body}"}],
                 max_tokens=30, think=False)
    said = [int(n) - 1 for n in re.findall(r"\d+", r.get("content") or "")]
    picks = [n for n in dict.fromkeys(said) if 0 <= n < len(parts)][:RERANK_KEEP]
    return {"picks": picks, "ms": r.get("latency_ms", 0), "in": r.get("input_tokens", 0)}


def reranked(ids: list[int], picks: list[int]) -> list[int]:
    """The reranker's picks first, then the rest in the order search left them."""
    return picks + [i for i in ids if i not in picks]


def eval_lists(ev: dict, cut_id: str) -> dict[str, list[list[int]]]:
    """Each search's list for every eval question (web/tools/rag_evals.json), as the page works it out."""
    chunks, arts = pool(cut_id), articles()
    raw = base64.b64decode(ev["sims"][cut_id])
    sims = [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]
    docs = [tokenize(f"{arts[c['a']]['title']} {c['section']} {c['text']}" if cut_id == "heading"
                     else f"{arts[c['a']]['title']} {chunk_text(cut_id, c)}") for c in chunks]
    out: dict[str, list[list[int]]] = {"keyword": [], "meaning": [], "hybrid": []}
    for n, q in enumerate(ev["questions"]):
        row = sims[n * len(chunks):(n + 1) * len(chunks)]
        kw = [i for _, i in bm25(docs, q)]
        vec = [i for _, i in sorted(((s, i) for i, s in enumerate(row)), reverse=True)]
        out["keyword"].append(kw), out["meaning"].append(vec), out["hybrid"].append(fuse(kw, vec))
    return out


def signature(qi: int, cut_id: str, ids: list[int], rule: bool, k: int) -> str:
    """The key of a recorded answer: the question, the cut, the chunks in the prompt and the rule (or no search at all)."""
    return f"{qi}|none" if k == 0 else f"{qi}|{cut_id}|{','.join(map(str, ids))}|{int(rule)}"


# ---- embeddings: a typed question, or pasted text ----------------------------------------------------------------
# On a laptop the small model in agent/vectors.py runs here, where it's installed. The hosted site has no room for it, so
# it asks the model provider for one that also gives 384 numbers. RAG_EMBED_MODEL names another.
API_MODEL, DIMS = "openai/text-embedding-3-small", 384
_embed_lock = threading.Lock()
_cut_vectors: dict[str, list[list[float]]] = {}
_pasted: OrderedDict = OrderedDict()  # the last few pasted texts' vectors, so a new question doesn't embed them again


def _api_model() -> str:
    return os.environ.get("RAG_EMBED_MODEL") or (API_MODEL if hosted.HOSTED else "")


def can_embed() -> bool:
    return vectors.available() or bool(_api_model())


def _embed_api(texts: list[str]) -> list[list[float]]:
    try:
        got = llm.client().embeddings.create(model=_api_model(), input=texts, dimensions=DIMS).data
    except Exception as e:
        print(f"rag embed: {type(e).__name__}")
        raise HTTPException(502, "The embedding model didn't answer. Try again in a moment.")
    out = [d.embedding for d in sorted(got, key=lambda d: d.index)]
    return [[x / size for x in v] for v in out for size in [math.sqrt(sum(x * x for x in v)) or 1.0]]


def _embed(texts: list[str]) -> list[list[float]]:
    if not vectors.available():
        return _embed_api(texts)
    with _embed_lock:
        return vectors.embed(texts)


def _sims(qv: list[float], vs: list[list[float]]) -> list[float]:
    return [round(vectors.cosine(qv, v), 3) for v in vs]


def _chunk_vectors(cut_id: str) -> list[list[float]]:
    if cut_id not in _cut_vectors:
        _cut_vectors[cut_id] = _embed([embed_text(cut_id, c) for c in pool(cut_id, "jordan")])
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
    who: str = Field("riley", pattern="^(riley|jordan)$")
    texts: list[str] = Field(default_factory=list, max_length=MAX_TEXTS)


@router.post("/api/tools/rag/embed")
def embed(body: EmbedIn):
    """A typed question's similarity to every chunk of a Copper Pot cut; or pasted chunks' map, and the question's
    similarity to each. {live: false} where there's no embedding model: the page falls back to keyword search."""
    if not can_embed():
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
    return {"live": True, "sim": _sims(qv, _chunk_vectors(body.cut)[:len(pool(body.cut, body.who))])}


# ---- a live answer ------------------------------------------------------------------------------------------
class Part(BaseModel):
    label: str = Field(max_length=160)
    text: str = Field(max_length=MAX_PART)


class AnswerIn(BaseModel):
    q: str = Field(min_length=1, max_length=MAX_Q)
    k: int = Field(3, ge=0, le=MAX_K)
    rule: bool = True
    cut: str = Field("", max_length=12)  # Copper Pot: the cut and the chunks search picked
    who: str = Field("riley", pattern="^(riley|jordan)$")  # whose search it was: only Jordan's can pick a private chunk
    ids: list[int] = Field(default_factory=list, max_length=MAX_K)
    parts: list[Part] | None = Field(None, max_length=MAX_K)  # pasted text: the chunks themselves


class RerankIn(BaseModel):
    q: str = Field(min_length=1, max_length=MAX_Q)
    cut: str = Field("", max_length=12)
    who: str = Field("riley", pattern="^(riley|jordan)$")
    ids: list[int] = Field(default_factory=list, max_length=DEPTH)
    parts: list[Part] | None = Field(None, max_length=DEPTH)


def _parts(body, most: int) -> list[tuple[str, str]]:
    """The chunks a request names, read from the help center here, never taken as sent; or the pasted ones."""
    if body.parts is not None:
        if len(body.parts) > most:
            raise HTTPException(400, "More chunks than top-k.")
        return [(p.label, p.text) for p in body.parts]
    if cut_of(body.cut) is None:
        raise HTTPException(400, "Unknown cut.")
    chunks = pool(body.cut, body.who)
    if len(body.ids) > most or len(set(body.ids)) != len(body.ids) or any(not 0 <= i < len(chunks) for i in body.ids):
        raise HTTPException(400, "Those aren't chunks search could pick.")
    return [(chunk_label(body.cut, chunks[i]), chunk_text(body.cut, chunks[i])) for i in body.ids]


def _live(call):
    """One of today's live runs, given back if the model doesn't answer."""
    hosted.rag_run()  # over today's count: OverLimit, a 429 with words the page shows (server.py)
    try:
        return call()
    except hosted.OverLimit:
        hosted.rag_refund()
        raise
    except Exception:
        hosted.rag_refund()
        raise HTTPException(502, "The model didn't answer. Try again in a moment; that run didn't count.")


@router.get("/api/tools/rag")
def status():
    """What the page says under Send: live answers left today (null on a laptop: no cap), and whether it can embed."""
    return {"hosted": hosted.HOSTED, "left": hosted.rag_runs_left(), "per_day": guardrails.RAG_RUNS_DAY,
            "embed": can_embed()}


@router.post("/api/tools/rag/answer")
def answer(body: AnswerIn):
    """Ask the model, with the prompt built here from the help center (or the pasted chunks), never taken as sent."""
    q = body.q.strip()
    if not q:
        raise HTTPException(400, "Ask a question first.")
    system, user = prompt(q, _parts(body, body.k), body.k, body.rule)
    r = _live(lambda: llm.chat([{"role": "system", "content": system}, {"role": "user", "content": user}], max_tokens=400, think=False))
    return {"answer": (r.get("content") or "").strip(), "model": r.get("model", ""), "ms": r.get("latency_ms", 0),
            "in": r.get("input_tokens", 0), "out": r.get("output_tokens", 0), "left": hosted.rag_runs_left(),
            "prompt_chars": len(system) + len(user)}


@router.post("/api/tools/rag/rerank")
def rerank_live(body: RerankIn):
    """A typed question's reranking: which of search's best chunks the model puts first, as places in the list sent."""
    q, parts = body.q.strip(), _parts(body, DEPTH)
    if not q or not parts:
        raise HTTPException(400, "Send a question and the chunks search found.")
    r = _live(lambda: rerank(q, parts))
    return {"picks": r["picks"], "ms": r["ms"], "left": hosted.rag_runs_left()}


# ---- the page ---------------------------------------------------------------------------------------------
TITLE = "RAG simulator, step by step"
DESCRIPTION = ("A free RAG simulator. Ask a help center a question and watch chunking, embeddings, keyword "
               "and vector search, reranking and the prompt. Then break each one.")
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
    ("Why does a RAG bot say \"I don't know\" when the answer is in the docs?", "Usually because search missed it: the chunk with the "
     "answer ranked below top-k, or shared no words with the question. Try \"Wrong chunk wins\" above, then look at step 4."),
    ("Keyword, vector or hybrid search?", "Keyword search (BM25) is exact and cheap but needs shared words. Vector search "
     "(embeddings) matches paraphrases but can drift. Hybrid merges both rankings. Penny, the agent you build in the "
     "course, starts on keyword search and gets vector and hybrid search in Unit 21."),
    ("How big should chunks be?", "Big enough to hold one whole answer, small enough that search can tell them apart. "
     "Help articles cut well at their headings, since each section answers one question. Try \"Chunks too small\" above."),
    ("What does a reranker do?", "It reads. Search only compares, so it's fast enough for thousands of chunks, but the right one can land at #12. "
     "A reranker is a model that reads the question with search's best 20 chunks and puts the ones that answer it first. It costs "
     "an extra model call on every question. Try \"Right chunk too low\" above."),
    ("How do I know my search is good?", "Test it. Write down real questions, note the right chunk for each, then count how often it lands "
     "in the top few. The Evals card above does it with 68 questions, on the settings you pick."),
    ("How do I keep private documents out of the answers?", "Take them out before the search, in code, by who is asking. A line in the prompt "
     "isn't enough: a model can't leak a chunk it never saw. Switch \"Who's asking\" in step 1 to see it."),
    ("Which model answers, and what does it cost?", "The sample settings play back answers recorded from a real model, so "
     "they're instant and free. Any other setting asks the model live on our server, so you don't need an API key. Each "
     "visitor gets {RUNS_DAY} live answers a day, and reranking your own question uses one of them."),
    ("Is the text I paste private?", "It's cut and searched in your browser. To embed it, its chunks go to our server and an embedding "
     "model, and the chunks in the prompt go to the model when you press Send. With reranking on, the best 20 go too. Nothing is saved, but don't paste anything private."),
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
    these name the agent's code, not this page's; only the reranker is the page's own (tests/test_rag_sim.py checks every one is found)."""
    at = lambda path, needle, name, words: [path, _line(path, needle), name, words]  # noqa: E731
    kn, vec = "agent/knowledge.py", "agent/vectors.py"
    return {1: [["data/articles/", None, "data/articles/", "the help articles"], at(kn, "def load_articles(", "load_articles()", "reads them"),
                at("agent/guardrails.py", "def may_read(", "may_read()", "who may read a private one")],
            2: [at(kn, "def _chunks(", "_chunks()", "cuts at each ## heading")],
            3: [at(vec, "def embed(", "embed()", "text to 384 numbers"), at(vec, "def cosine(", "cosine()", "how close two are")],
            4: [at(kn, "def search(", "search()", "picks the method"), at(kn, "    def search(self", "Index.search()", "keyword, BM25"),
                at(vec, "def search(", "vectors.search()", "vector"), at(vec, "def hybrid(", "hybrid()", "both, fused"),
                at("workshop/rag_sim.py", "def rerank(", "rerank()", "a model picks the best 3")],
            5: [at("agent/tools.py", "def search_help_center(", "search_help_center()", "sends the chunks to the model"),
                ["agent/prompt.md", None, "prompt.md", "the rule: answer only from them"]],
            6: [["evals/search_questions.yaml", None, "search_questions.yaml", "the 68 questions and their right chunks"]]}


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
    course = seo.tool_course(COURSE)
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
         "author": seo.author(base), "publisher": seo.publisher(base), **seo.modified("rag", "rag_sim.py")},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        seo._crumbs(base, ("Home", "/"), ("RAG simulator", PATH)))
    # The tool's styles come after the blog's, so a rule of the same weight in rag.css wins.
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra=seo.md_link(PATH), image=seo._og_tags(seo.tool_card("rag"), base),
                     ld=ld + f'<link rel="stylesheet" href="{_v("rag.css")}">')
    course, posts = _links()
    body = (TOOLS / "rag.html").read_text(encoding="utf-8")
    body = body[body.index("-->") + 3:].lstrip() if body.startswith("<!--") else body  # its note names the fields below
    body = body.replace("{RUNS_DAY}", runs).replace(
        "{SHARE}", seo.tool_share("rag")).replace("{QUIZ}", tool_quiz.section("rag")).replace("{COURSE}", course).replace("{POSTS}", posts).replace("{FAQ}", faq_html(faq))
    for n in range(1, 7):
        body = body.replace(f"{{CODE{n}}}", code_html(n))
    return (head + f"""<body>{seo._bar("tools")}<main class="rs" id="rs" data-data="{_v("rag_data.json")}" data-answers="{_v("rag_answers.json")}" data-evals="{_v("rag_evals.json")}">
{body}</main>{seo.FOOT}
<div class="stalebar" id="stalebar"><span id="staleText">Settings changed</span><button class="btn small" type="button" id="runBar">Ask again</button></div>
<div class="tip" id="tip"></div>
{seo.TOOL_SHARE_JS}<script src="{_v("rag.js")}" defer></script></body></html>""")


@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return seo.tool_page(request, render, PATH)  # Markdown to an agent that asks for it
