"""Unit 21, Vector search: the API its lessons call (/api/learn/vectors...). No model calls, only the embedding model.

With the vectors extra installed (uv sync --extra vectors), every answer is worked out live by agent/vectors.py, so
your own sentence or question works too. Without it, the preset examples still answer, from
workshop/vectors_recorded.json, which scripts/vector_examples.py writes by calling these same functions live; an
answer that comes from there says "recorded": true. Anything else says how to install it.

    POST /api/learn/vectors/embed     a few sentences as numbers, and how close each pair is
    POST /api/learn/vectors/search    one question, three ways: keywords, vectors and hybrid, each with ranks
    POST /api/learn/vectors/cutoff    the closest chunk, its words and score, for questions the help center answers and ones it can't
    POST /api/learn/vectors/measure   recall@3: the labeled questions, where each search ranks the right article
    POST /api/learn/vectors/fresh     add a line to one chunk: how many embed again, and how long (Design for a customer's 10 ms)
    POST /api/learn/vectors/members   one question for Riley or Jordan: every article's top 3, and the top 3 of what they may read
    GET  /api/learn/vectors/map       every chunk on a flat map (made offline with t-SNE), and where four questions land
    GET  /api/learn/vectors/chunkings recall@3 with the articles chunked three ways (recorded)
    GET  /api/learn/vectors/rerank    hybrid's top 20 reranked by a cross-encoder, and how deep to rerank (recorded)
    GET  /api/learn/vectors           is it live? the model, its size, Penny's cut-off and the last re-index
"""
import dataclasses
import json
import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent import guardrails, knowledge, tools, vectors
from agent.config import ROOT

router = APIRouter(prefix="/api/learn/vectors")
RECORDED_FILE = ROOT / "workshop" / "vectors_recorded.json"
INSTALL = "uv sync --extra vectors"

# The labeled questions for "Measure it": each with the article that answers it. The first group shares words with
# that article; the second says it in other words; the third names an exact code. tests/test_agent.py checks the
# first group on keyword search.
SET = [
    ("same", "kettle blinking red light", "gooseneck-kettle-guide"),
    ("same", "how long do I have to return something", "returns-and-refunds"),
    ("same", "is shipping free on a $60 order", "shipping-options-and-delivery-times"),
    ("same", "my pan smokes when I season it", "cast-iron-care-and-seasoning"),
    ("same", "air fryer black smoke", "air-fryer-guide"),
    ("same", "I bought it on Amazon, can I return it", "bought-from-another-seller"),
    ("same", "I was charged twice", "payments-and-billing"),
    ("same", "package says delivered but it's not here", "damaged-or-missing-items"),
    ("same", "is my toaster recalled", "product-safety"),
    ("other", "how long do I have to send it back", "returns-and-refunds"),
    ("other", "my mugs showed up smashed", "damaged-or-missing-items"),
    ("other", "can I swap it for another colour", "returns-and-refunds"),
    ("other", "how much to send it overnight", "shipping-options-and-delivery-times"),
    ("other", "my mug came cracked", "damaged-or-missing-items"),
    ("other", "the box never turned up", "damaged-or-missing-items"),
    ("other", "can I get my money back", "returns-and-refunds"),
    ("other", "do you deliver to Toronto", "shipping-options-and-delivery-times"),
    ("code", "what does E2 mean", "air-fryer-guide"),
    ("code", "E1 on the display", "air-fryer-guide"),
    ("code", "is the CP-T200 safe", "product-safety"),
]
# Questions the help center has no answer for, for "Always an answer".
OFF_TOPIC = ["do you sell cars", "do you sell lawn mowers", "what's the weather tomorrow", "who won the game last night",
             "can you write me a poem", "what's the capital of France"]
# The presets each lesson offers, so a basic install (no vectors extra) still has something to show.
EMBED_PRESETS = [["How long do I have to send it back?", "How long do I have to return an item?",
                  "Can I get my money back?", "My kettle light is blinking amber."],
                 ["Can I return a used item?", "Can I return an unused item?", "Is it dishwasher safe?", "Is it not dishwasher safe?"]]
SEARCH_PRESETS = ["how long do I have to send it back", "my mugs showed up smashed", "what does E2 mean", "my air fryer says E2", "do you sell cars",
                  "my kettle light keeps flashing orange", "can I return a used item", "can I return an unused item",
                  "is the CP-T200 safe", "what does E3 mean", "is the CP-T300 safe"]
FRESH_PRESETS = [{"article": "returns-and-refunds", "section": "How long do I have to return an item?",
                  "add": "Sending it back is the same as returning it: you have 30 days.","q": "how long do I have to send it back"}]


def _recorded() -> dict:
    try:
        return json.loads(RECORDED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _key(kind: str, body: dict) -> str:
    return f"{kind}|{json.dumps(body, sort_keys=True)}"


def _answer(kind: str, body: dict, live):
    """Work it out live when the model is installed; else the recorded answer for a preset; else say how to install."""
    if vectors.available():
        return {**live(), "recorded": False}
    got = _recorded().get(_key(kind, body))
    if got is None:
        return {"needs_install": True, "install": INSTALL, "recorded": False}
    return {**got, "recorded": True}


def _row(c: knowledge.Chunk, score: float, rank: int) -> dict:
    return {"article": c.slug, "title": c.title, "section": c.section, "url": f"/articles/{c.slug}", "score": score, "rank": rank}


@router.get("")
def status():
    chunks = knowledge.index().chunks
    return {"live": vectors.available(), "model": vectors.MODEL, "dims": 384, "chunks": len(chunks),
            "articles": len({c.slug for c in chunks}), "cutoff": vectors.CUTOFF, "depth": vectors.DEPTH, "rrf_k": vectors.RRF_K,
            "install": INSTALL, "last": dict(vectors.LAST),
            "presets": {"embed": EMBED_PRESETS, "search": SEARCH_PRESETS, "fresh": FRESH_PRESETS}}


class EmbedIn(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=4)


@router.post("/embed")
def embed(body: EmbedIn):
    texts = [t.strip()[:300] for t in body.texts]
    if not all(texts):
        raise HTTPException(400, "Every sentence needs some words")

    def live():
        vs = vectors.embed(texts)
        return {"texts": texts, "vectors": [[round(x, 4) for x in v] for v in vs],
                "close": [[round(vectors.cosine(a, b), 3) for b in vs] for a in vs]}
    return _answer("embed", {"texts": texts}, live)


class SearchIn(BaseModel):
    q: str = Field(..., min_length=1, max_length=200)
    k: int = Field(vectors.DEPTH, ge=1, le=vectors.DEPTH)


def search_three_ways(q: str, k: int = vectors.DEPTH) -> dict:
    """The same question through each search. Vectors here have no cut-off, so you see every score."""
    t = time.time()
    vec = vectors.search(q, k, cutoff=None)
    ms = round((time.time() - t) * 1000, 1)
    kw = knowledge.index().search(q, k)
    return {"q": q, "ms": ms, "cutoff": vectors.CUTOFF,
            "keywords": [_row(c, round(s, 2), i) for i, (s, c) in enumerate(kw, 1)],
            "vectors": [_row(c, round(s, 3), i) for i, (s, c) in enumerate(vec, 1)],
            "hybrid": [{**_row(r["chunk"], round(r["score"], 4), i), "from": {"keywords": r["keywords"], "vectors": r["vectors"]}}
                       for i, r in enumerate(vectors.hybrid(q, k), 1)]}


@router.post("/search")
def search(body: SearchIn):
    q = " ".join(body.q.split())
    return _answer("search", {"q": q, "k": body.k}, lambda: search_three_ways(q, body.k))


def gist(text: str, most: int = 200) -> str:
    """A chunk's words as one plain line for a list: a table's rows read "cell: cell.", its header row dropped."""
    lines = []
    for ln in text.splitlines():
        if ln.strip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):  # the |---|---| under a header: drop the header too
                lines.pop()
                continue
            lines.append(": ".join(c.rstrip(".") for c in cells if c) + ".")
        else:
            lines.append(ln)
    words = " ".join(" ".join(lines).replace("**", "").split())
    return words if len(words) <= most else words[:most].rsplit(" ", 1)[0].rstrip(",;:") + "…"


class CutoffIn(BaseModel):
    q: str = Field("", max_length=200)  # your own question, added to the dots


@router.post("/cutoff")
def cutoff(body: CutoffIn):
    q = " ".join(body.q.split())

    def top(question: str) -> dict:
        s, c = vectors.search(question, 1, cutoff=None)[0]
        return {"q": question, "score": round(s, 3), "section": c.section, "article": c.slug, "text": gist(c.text)}

    def live():
        return {"cutoff": vectors.CUTOFF, "answered": [{**top(x), "group": g} for g, x, _ in SET],
                "off_topic": [top(x) for x in OFF_TOPIC], "yours": top(q) if q else None}
    return _answer("cutoff", {"q": q}, live)


class MeasureIn(BaseModel):
    q: str = Field("", max_length=200)        # your own question...
    article: str = Field("", max_length=100)  # ...and the article that should answer it


def _rank(found: list, article: str) -> int | None:
    """Where the first chunk of the right article came, from 1; None if it's not in the list."""
    return next((i for i, c in enumerate(found, 1) if c.slug == article), None)


def ranks(q: str, article: str) -> dict:
    return {"keywords": _rank([c for _, c in knowledge.index().search(q, vectors.DEPTH)], article),
            "vectors": _rank([c for _, c in vectors.search(q, vectors.DEPTH)], article),
            "hybrid": _rank([r["chunk"] for r in vectors.hybrid(q, vectors.DEPTH)], article)}


@router.post("/measure")
def measure(body: MeasureIn):
    q, article = " ".join(body.q.split()), body.article.strip()
    if q and article not in {a["slug"] for a in knowledge.load_articles()}:
        raise HTTPException(400, "Pick the article that should answer it")

    def live():
        rows = [{"group": g, "q": x, "article": a, "ranks": ranks(x, a)} for g, x, a in SET]
        totals = {m: sum(1 for r in rows if (r["ranks"][m] or 99) <= 3) for m in knowledge.SEARCHES}
        return {"k": 3, "rows": rows, "totals": totals, "yours": {"q": q, "article": article, "ranks": ranks(q, article)} if q else None}
    return _answer("measure", {"q": q, "article": article}, live)


class FreshIn(BaseModel):
    article: str
    section: str
    add: str = Field(..., min_length=1, max_length=300)  # the line to add to that chunk
    q: str = Field(..., min_length=1, max_length=200)    # a question to search before and after


@router.post("/fresh")
def fresh(body: FreshIn):
    """Add a line to one chunk, in a copy (the articles don't change), and re-index the copy: only the chunk whose
    text changed is embedded again; the rest come from the stored vectors."""
    req = {"article": body.article, "section": body.section, "add": body.add.strip(), "q": " ".join(body.q.split())}
    if not any((c.slug, c.section) == (req["article"], req["section"]) for c in knowledge.index().chunks):
        raise HTTPException(404, "No such chunk")

    def live():
        chunks, vecs = vectors.index()
        i = next(i for i, c in enumerate(chunks) if (c.slug, c.section) == (req["article"], req["section"]))
        edited = dataclasses.replace(chunks[i], text=f"{chunks[i].text} {req['add']}")
        new = [edited if j == i else c for j, c in enumerate(chunks)]
        t = time.time()
        stored = {vectors._key(vectors.text_of(c)) for c in chunks}
        todo = [c for c in new if vectors._key(vectors.text_of(c)) not in stored]
        fresh_vecs = dict(zip((id(c) for c in todo), vectors.embed([vectors.text_of(c) for c in todo])))
        new_vecs = [fresh_vecs.get(id(c), v) for c, v in zip(new, vecs)]
        ms = round((time.time() - t) * 1000)
        qv = vectors.embed([req["q"]])[0]

        def top(cs, vs):
            scored = sorted(((vectors.cosine(qv, v), c) for c, v in zip(cs, vs)), key=lambda x: -x[0])
            place = next(r for r, (_, c) in enumerate(scored, 1) if (c.slug, c.section) == (req["article"], req["section"]))
            return {"top": [_row(c, round(s, 3), r) for r, (s, c) in enumerate(scored[:3], 1)], "place": place,
                    "score": round(next(s for s, c in scored if (c.slug, c.section) == (req["article"], req["section"])), 3)}
        return {**req, "chunks": len(new), "embedded": len(todo), "reused": len(new) - len(todo), "ms": ms,
                "before": top(chunks, vecs), "after": top(new, new_vecs)}
    return _answer("fresh", req, live)


@router.get("/map")
def chunk_map():
    """Made offline (scripts/vector_examples.py --map, which needs scikit-learn), so it's the same for everyone."""
    got = _recorded().get("map")
    if not got:
        raise HTTPException(404, "No map yet: run scripts/vector_examples.py --map")
    return got


class MembersIn(BaseModel):
    q: str = Field(..., min_length=1, max_length=200)
    customer: str = Field(..., max_length=40)


MEMBERS_ASK = ("cust_you", "cust_jordan")  # Riley, and Jordan's trade account


@router.post("/members")
def members(body: MembersIn):
    """A members-only article, two ways. A searches every article and leaves the rule to her prompt; B searches only what
    the signed-in account may read (guardrails.readers), as search_help_center does. Keyword search, so it's live on any install."""
    if body.customer not in MEMBERS_ASK:
        raise HTTPException(400, "Sign in as Riley or Jordan")
    q, who = " ".join(body.q.split()), tools.customer(body.customer)
    every, mine = knowledge.index(guardrails.EVERYONE), knowledge.index(guardrails.readers(who))

    def rows(index):
        return [{**_row(c, round(s, 2), i), "audience": c.audience, "url": "" if c.audience else f"/articles/{c.slug}"}
                for i, (s, c) in enumerate(index.search(q, 3), 1)]
    return {"q": q, "customer": who["id"], "name": who["name"], "account": who.get("account", ""),
            "a": rows(every), "b": rows(mine), "held": len(every.chunks) - len(mine.chunks)}


def _made(name: str, how: str):
    got = _recorded().get(name)
    if not got:
        raise HTTPException(404, f"Not recorded yet: run scripts/vector_examples.py {how}".strip())
    return got


@router.get("/chunkings")
def chunkings():
    """Recall@3 on the labeled questions with the articles cut three ways: by heading (what Penny uses), whole, and in
    30-word pieces. Recorded by scripts/vector_examples.py, as each needs its own embeddings."""
    return _made("chunkings", "")


@router.get("/rerank")
def rerank():
    """Hybrid's top 20 for each labeled question, reranked by a cross-encoder, and the same reranking at 3, 5, 10 and 20
    deep. Recorded by scripts/vector_examples.py --rerank, which needs the reranker (about 80 MB, a download)."""
    return _made("rerank", "--rerank")
