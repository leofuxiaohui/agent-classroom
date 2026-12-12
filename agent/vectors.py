"""Search by meaning: vector search over the same chunks keyword search uses, and hybrid (both lists fused).

An embedding model turns a piece of text into 384 numbers, so texts that mean the same land close together even
when they share no word: "send it back" sits near "return an item". Closeness is the cosine: multiply the two lists
number by number and add it up (the model's vectors have length 1, so that sum is the cosine).

The model is small (BAAI/bge-small-en-v1.5, about 64 MB) and runs on this machine through fastembed: no key and no
API. It's optional: `uv sync --extra vectors` installs it, and the model downloads into data/vectors/model the first
time it runs. Without it, `available()` is False and Penny's search stays on keywords.

Each chunk's vector is kept in data/vectors/chunks.json under a hash of the text it was made from, so when an article
changes, only the chunks whose text changed are embedded again (Unit 21, "Design for a customer").
No numpy: it's a few loops you can read, and 124 chunks take about a millisecond.
"""
import hashlib
import importlib.util
import json
import math
import time
from functools import lru_cache

from . import guardrails, knowledge
from .config import ROOT

MODEL = "BAAI/bge-small-en-v1.5"
DIR = ROOT / "data" / "vectors"
# Vector search always finds something: the closest chunk to "do you sell cars?" still scores 0.63. Below this line
# it says it found nothing, as keyword search does when no word matches. It sits under the lowest real match in the
# labeled questions (0.59, "the box never turned up"), so it drops only clear nonsense ("who won the game last
# night", 0.48); "cars" gets through, and the model has to say the chunks don't answer it. A line high enough to stop
# "cars" would lose real questions too. Unit 21, "Always an answer", has you try it.
CUTOFF = 0.55
# Hybrid search fuses the top DEPTH of each list by rank (reciprocal rank fusion): each list gives a chunk
# 1 / (RRF_K + its rank), and the sums decide. 60 is the usual constant: it keeps one list's #1 from deciding alone.
DEPTH, RRF_K = 20, 60

_model = None
LAST = {"embedded": 0, "reused": 0, "seconds": 0.0}  # what the last re-index did, shown on /api/learn/vectors


def available() -> bool:
    """Is the embedding model installed? (uv sync --extra vectors)"""
    return importlib.util.find_spec("fastembed") is not None


def _embed_raw(texts: list[str]) -> list[list[float]]:
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(MODEL, cache_dir=str(DIR / "model"))
    return [[float(x) for x in v] for v in _model.embed(list(texts))]


def embed(texts: list[str]) -> list[list[float]]:
    """Each text as a list of numbers with length 1. Tests swap _embed_raw for a fake, so they never download."""
    out = []
    for v in _embed_raw(texts):
        size = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / size for x in v])
    return out


def cosine(a: list[float], b: list[float]) -> float:
    """How close two texts are: 1 is the same meaning, near 0 is unrelated. Both vectors have length 1."""
    return sum(x * y for x, y in zip(a, b))


def text_of(c: knowledge.Chunk) -> str:
    """What gets embedded for a chunk: its article's title and its heading say what it's about, as in keyword search."""
    return f"{c.title}. {c.section}. {c.text}"


def _key(text: str) -> str:
    return hashlib.sha1(f"{MODEL}\n{text}".encode("utf-8")).hexdigest()


def _load_store() -> dict:
    path = DIR / "chunks.json"
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        return {}


def _save_store(store: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = DIR / "chunks.tmp"
    tmp.write_text(json.dumps(store), encoding="utf-8")
    tmp.replace(DIR / "chunks.json")


@lru_cache(maxsize=1)
def _vectors(version: tuple) -> tuple:
    """Every chunk's vector, for this version of the articles. Embeds only chunks whose text is new.
    Members-only chunks too: each is embedded once, and index() holds it back from anyone who may not read it."""
    chunks = knowledge.index(guardrails.EVERYONE).chunks
    store, start = _load_store(), time.time()
    keys = [_key(text_of(c)) for c in chunks]
    todo = [i for i, k in enumerate(keys) if k not in store]
    if todo:
        for i, v in zip(todo, embed([text_of(chunks[i]) for i in todo])):
            store[keys[i]] = [round(x, 6) for x in v]
        # Keep only the vectors of chunks that still exist, so the file doesn't grow with every edit.
        store = {k: store[k] for k in keys}
        _save_store(store)
    LAST.update(embedded=len(todo), reused=len(chunks) - len(todo), seconds=round(time.time() - start, 2))
    return tuple(chunks), tuple(tuple(store[k]) for k in keys)


def index(readers: frozenset = frozenset()) -> tuple:
    """(chunks, vectors) for the articles as they are now, re-embedding what changed since the last search.
    readers: the members-only audiences this chat may read (guardrails.readers); by default the help center alone."""
    chunks, vecs = _vectors(knowledge._articles_version())
    keep = [i for i, c in enumerate(chunks) if guardrails.may_read(c.audience, readers)]
    return tuple(chunks[i] for i in keep), tuple(vecs[i] for i in keep)


def search(query: str, k: int = 3, cutoff: float | None = CUTOFF,
           readers: frozenset = frozenset()) -> list[tuple[float, knowledge.Chunk]]:
    """The k chunks closest in meaning to the question, closest first, leaving out any below the cut-off."""
    chunks, vecs = index(readers)
    q = embed([query])[0]
    scored = sorted(((cosine(q, v), c) for c, v in zip(chunks, vecs)), key=lambda x: -x[0])
    return [(s, c) for s, c in scored if cutoff is None or s >= cutoff][:k]


def hybrid(query: str, k: int = 3, readers: frozenset = frozenset()) -> list[dict]:
    """Keyword search and vector search, each to DEPTH, fused by rank. Each result says where each list put it."""
    by_key = lambda c: (c.slug, c.section)  # noqa: E731
    lists = {"keywords": [c for _, c in knowledge.index(readers).search(query, DEPTH)],
             "vectors": [c for _, c in search(query, DEPTH, readers=readers)]}
    fused: dict = {}
    for name, found in lists.items():
        for rank, c in enumerate(found, 1):
            row = fused.setdefault(by_key(c), {"chunk": c, "score": 0.0, "keywords": None, "vectors": None})
            row["score"] += 1 / (RRF_K + rank)
            row[name] = rank
    return sorted(fused.values(), key=lambda r: -r["score"])[:k]
