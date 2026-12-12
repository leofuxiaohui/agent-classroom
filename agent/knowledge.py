"""Context: search the help center.

Each article is split into sections (one per `##` heading), and sections are
ranked with BM25, a classic keyword-search formula: you can read every line of
it, and it is good enough to show the real lesson, which is that the answer can
only be as good as what search finds. Search by meaning (embeddings) is in
agent/vectors.py, and Penny's Search switch picks keywords, vectors or both.
"""
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import guardrails, hosted
from .config import ROOT, STORE

ARTICLES_DIR = STORE.articles
# Your copy of an article. What you save in the article editor on a lesson page (POST /api/learn/article) goes here
# and is read in place of the shipped article of the same name; the shipped one stays as it was, so putting it back
# is one delete. Only an article that ships can have a copy: the editor changes articles, it doesn't add them.
MINE_DIR = ROOT / "data" / "mine" / "articles"


def article_paths() -> list[Path]:
    """Every help article's file: your copy where you saved one, else the shipped one."""
    mine = hosted.own(Path(MINE_DIR))  # on the hosted site, this visitor's copies (agent/hosted.py)
    return [mine / p.name if (mine / p.name).is_file() else p for p in sorted(Path(ARTICLES_DIR).glob("*.md"))]


# Members-only articles sit in a folder of their own (data/articles/members/), each naming who may read it in its
# front matter (`audience: trade`). They're not on the help center's pages, and a search reads one only for an
# account that agent/guardrails.may_read lets read it, before it ranks anything, so in anyone else's chat the text
# never reaches the model (Unit 21, "Members-only articles"). Everything else here reads only the public articles.
MEMBERS = "members"


def members_paths() -> list[Path]:
    return sorted((Path(ARTICLES_DIR) / MEMBERS).glob("*.md"))
STOPWORDS = set(
    "a an and are as at be but by can do does for from how i if in is it its my of on or so that the this to "
    "was what when where which who why will with you your me we our not no".split()
)


@dataclass
class Chunk:
    slug: str
    title: str
    section: str
    url: str
    text: str
    audience: str = ""  # who may read it: "" is everyone, "trade" a members-only article for trade accounts


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOPWORDS]


def _front_matter(raw: str) -> tuple[dict, str]:
    meta = {}
    if raw.startswith("---"):
        head, _, raw = raw[3:].partition("\n---")
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta, raw.strip()


def _read(path: Path, members: bool = False) -> dict:
    meta, body = _front_matter(path.read_text(encoding="utf-8"))
    # A members-only article that names no audience is for no one, not for everyone: a missing line can't leak it.
    audience = (meta.get("audience") or "members") if members else ""
    return {"slug": path.stem, "title": meta.get("title", path.stem), "category": meta.get("category", "Help"),
            "url": meta.get("url", ""), "body": body, "audience": audience}


def load_articles() -> list[dict]:
    """The help center's articles, which anyone may read. The members-only ones are in members_articles()."""
    return [_read(path) for path in article_paths()]


def members_articles() -> list[dict]:
    return [_read(path, members=True) for path in members_paths()]


def _chunks(readers: frozenset = frozenset()) -> list[Chunk]:
    """Every chunk these readers may see: the help center's, plus each members-only article they may read."""
    chunks = []
    for art in load_articles() + [a for a in members_articles() if guardrails.may_read(a["audience"], readers)]:
        parts = re.split(r"^## ", art["body"], flags=re.M)
        intro = re.sub(r"^# .*\n", "", parts[0]).strip()
        if intro:
            chunks.append(Chunk(art["slug"], art["title"], "Overview", art["url"], intro, art["audience"]))
        for part in parts[1:]:
            heading, _, text = part.partition("\n")
            chunks.append(Chunk(art["slug"], art["title"], heading.strip(), art["url"], text.strip(), art["audience"]))
    return chunks


class Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        # The title and section heading count too: they say what the chunk is about.
        self.docs = [tokenize(f"{c.title} {c.section} {c.text}") for c in chunks]
        self.avg_len = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df: dict[str, int] = {}
        for doc in self.docs:
            for term in set(doc):
                df[term] = df.get(term, 0) + 1
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[float, Chunk]]:
        terms = tokenize(query)
        scored = []
        for chunk, doc in zip(self.chunks, self.docs):
            score = 0.0
            for term in terms:
                tf = doc.count(term)
                if tf:
                    norm = tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(doc) / self.avg_len))
                    score += self.idf.get(term, 0) * norm
            if score > 0:
                scored.append((score, chunk))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]


def _articles_version() -> tuple:
    """Changes whenever an article is added, removed or edited, or your copy of one is saved or put back."""
    return tuple((str(p), p.stat().st_mtime) for p in article_paths() + members_paths())


def index(readers: frozenset = frozenset()) -> Index:
    """The search index, rebuilt when an article changes, so an edit shows up in the next search. readers: the
    members-only audiences this chat may read (guardrails.readers); by default none, so the help center alone.
    Each set of readers gets an index of its own, so a chunk they can't read isn't even counted in the ranking."""
    return _index(_articles_version(), frozenset(readers))


@lru_cache(maxsize=8)
def _index(version: tuple, readers: frozenset) -> Index:
    chunks = _chunks(readers)
    if not chunks:
        raise RuntimeError(f"No articles in {ARTICLES_DIR}. Add Markdown help articles there (see MAKE_IT_YOURS.md).")
    return Index(chunks)


SEARCHES = ("keywords", "vectors", "hybrid")  # Penny's Search switch (agent/config.py); vectors need the extra


def _hit(c: Chunk, score: float) -> dict:
    # A members-only article has no page on the help center, so there's no link to give.
    return {"article": c.slug, "title": c.title, "section": c.section, "url": "" if c.audience else f"/articles/{c.slug}",
            "score": score, "text": c.text[:1500]}


def search(query: str, k: int = 3, mode: str = "keywords", readers: frozenset = frozenset()) -> list[dict]:
    """The k best chunks for a question. mode: "keywords" (BM25, above), "vectors" (by meaning, agent/vectors.py)
    or "hybrid" (both lists, fused by rank). Without the vectors extra installed, every mode is keywords.
    readers: the members-only audiences this chat may read, from the signed-in account (guardrails.readers)."""
    if mode in ("vectors", "hybrid"):
        from . import vectors
        if vectors.available():
            if mode == "vectors":
                return [_hit(c, round(s, 3)) for s, c in vectors.search(query, k, readers=readers)]
            return [_hit(r["chunk"], round(r["score"], 4)) for r in vectors.hybrid(query, k, readers=readers)]
    return [_hit(c, round(s, 2)) for s, c in index(readers).search(query, k)]
