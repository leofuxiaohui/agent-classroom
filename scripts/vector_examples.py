"""Record Unit 21's preset examples into workshop/vectors_recorded.json, so the unit works on a basic install too.

It calls the same functions the lessons' API does (workshop/meaning.py), live, with the embedding model, and keeps
each answer under the request that asked for it. Run it again after you change a help article or a preset.

    uv sync --extra vectors
    uv run python scripts/vector_examples.py           # the examples; keeps the map that's there
    uv run --with scikit-learn python scripts/vector_examples.py --map   # and draw the map again (t-SNE)
    uv run python scripts/vector_examples.py --rerank  # and rerank again (downloads the reranker, about 80 MB)

The map: t-SNE squeezes 384 numbers to 2 so every chunk can sit on a page. It keeps each chunk's near neighbors
near, but distances across the map mean little, which is why the lesson lists the real scores next to it.
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import knowledge, vectors  # noqa: E402
from workshop import meaning  # noqa: E402

RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2"  # a cross-encoder: it reads the question and a chunk together
RERANK_DEPTHS = [0, 3, 5, 10, 20]           # how many of hybrid's top it reranks; 0 is no reranker
MAP_QUESTIONS = ["how long do I have to send it back", "my mugs showed up smashed", "what does E2 mean", "do you sell cars"]


def draw_map(old: dict) -> dict:
    try:
        import numpy as np
        from sklearn.manifold import TSNE
    except ImportError:
        print("No scikit-learn, so the map stays as it was. Run with: uv run --with scikit-learn python scripts/vector_examples.py --map")
        return old.get("map", {})
    chunks, vecs = vectors.index()
    qv = vectors.embed(MAP_QUESTIONS)
    points = TSNE(2, perplexity=12, metric="cosine", init="pca", random_state=7).fit_transform(np.array(list(vecs) + qv))
    xs, ys = points[:, 0], points[:, 1]
    lo_x, hi_x, lo_y, hi_y = xs.min(), xs.max(), ys.min(), ys.max()
    at = lambda i: [round(float((xs[i] - lo_x) / (hi_x - lo_x)), 4), round(float((ys[i] - lo_y) / (hi_y - lo_y)), 4)]  # noqa: E731
    out = {"chunks": [{"article": c.slug, "title": c.title, "section": c.section, "at": at(i)} for i, c in enumerate(chunks)], "questions": []}
    for j, q in enumerate(MAP_QUESTIONS):
        near = sorted(((vectors.cosine(qv[j], v), i) for i, v in enumerate(vecs)), reverse=True)[:3]
        out["questions"].append({"q": q, "at": at(len(chunks) + j), "near": [{"i": i, "score": round(s, 3)} for s, i in near]})
    return out


def _first(found: list, article: str) -> int | None:
    return next((i for i, c in enumerate(found, 1) if c.slug == article), None)


def _cuts() -> dict:
    """The same 21 articles cut three ways: by heading (Penny's), whole, and in 30-word pieces."""
    arts = knowledge.load_articles()
    body = lambda a: re.sub(r"^# .*\n", "", a["body"]).strip()  # noqa: E731
    pieces = []
    for a in arts:
        words = body(a).replace("## ", "").split()
        pieces += [knowledge.Chunk(a["slug"], a["title"], f"w{i}", a["url"], " ".join(words[i:i + 30])) for i in range(0, len(words), 30)]
    return {"heading": ("Headings (now)", list(knowledge.index().chunks)),
            "whole": ("Whole articles", [knowledge.Chunk(a["slug"], a["title"], "All", a["url"], body(a)) for a in arts]),
            "w30o0": ("30-word pieces", pieces)}


def chunkings() -> dict:
    """Recall@3 for each cut, the way the live searches do it: keywords to DEPTH, vectors at the cut-off, fused by rank."""
    qv = dict(zip([q for _, q, _ in meaning.SET], vectors.embed([q for _, q, _ in meaning.SET])))
    out = {}
    for key, (name, chunks) in _cuts().items():
        idx, vecs = knowledge.Index(chunks), vectors.embed([vectors.text_of(c) for c in chunks])
        rows, words = [], 0
        for g, q, a in meaning.SET:
            kw = [c for _, c in idx.search(q, vectors.DEPTH)]
            scored = sorted(((vectors.cosine(qv[q], v), c) for c, v in zip(chunks, vecs)), key=lambda x: -x[0])
            vec = [c for s, c in scored if s >= vectors.CUTOFF][:vectors.DEPTH]
            fused: dict = {}
            for found in (kw, vec):
                for r, c in enumerate(found, 1):
                    fused.setdefault((c.slug, c.section), [c, 0.0])[1] += 1 / (vectors.RRF_K + r)
            hyb = [c for c, _ in sorted(fused.values(), key=lambda x: -x[1])]
            words += sum(len(c.text.split()) for c in hyb[:3])
            rows.append({"group": g, "q": q, "ranks": {"keywords": _first(kw, a), "vectors": _first(vec, a), "hybrid": _first(hyb, a)}})
        totals = {m: sum(1 for r in rows if (r["ranks"][m] or 99) <= 3) for m in knowledge.SEARCHES}
        out[key] = {"name": name, "chunks": len(chunks), "words": round(words / len(rows)), "totals": totals, "rows": rows}
    return out


def rerank() -> dict:
    """Hybrid's top 20 for each labeled question, read again by a cross-encoder, and how deep a reranker pays."""
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    enc = TextCrossEncoder(RERANKER, cache_dir=str(vectors.DIR / "model"))
    list(enc.rerank("warm up", ["a", "b"]))  # the first call loads it; don't count that
    found = {q: [r["chunk"] for r in vectors.hybrid(q, vectors.DEPTH)] for _, q, _ in meaning.SET}
    depth, at = [], {q: [] for _, q, _ in meaning.SET}
    for n in RERANK_DEPTHS:
        places, ms = [], []
        for _, q, a in meaning.SET:
            head, tail = found[q][:n], found[q][n:]
            t = time.time()
            scores = list(enc.rerank(q, [vectors.text_of(c) for c in head])) if n else []
            ms.append((time.time() - t) * 1000)
            places.append(_first([head[i] for i in sorted(range(len(head)), key=lambda i: -scores[i])] + tail, a))
            at[q].append(places[-1])
        depth.append({"top": n, "first": sum(p == 1 for p in places), "in3": sum((p or 99) <= 3 for p in places),
                      "mrr": round(sum(1 / p for p in places if p) / len(places), 3), "ms": round(sorted(ms)[len(ms) // 2], 1)})
    rows = []
    for g, q, a in meaning.SET:
        chunks = found[q]
        scores = list(enc.rerank(q, [vectors.text_of(c) for c in chunks]))
        order = sorted(range(len(chunks)), key=lambda i: -scores[i])
        rows.append({"group": g, "q": q, "article": a, "hybrid": _first(chunks, a), "reranked": _first([chunks[i] for i in order], a),
                     "places": at[q],  # the right article's place when the reranker reads hybrid's top n, for each n in RERANK_DEPTHS
                     "hybrid5": [[c.title, c.section, c.slug == a] for c in chunks[:5]],
                     "top5": [[chunks[i].title, chunks[i].section, chunks[i].slug == a, i + 1] for i in order[:5]]})
    return {"model": RERANKER, "size_mb": 80, "measured": time.strftime("%Y-%m-%d"), "rows": rows, "depth": depth}


def main() -> None:
    if not vectors.available():
        sys.exit(f"The embedding model isn't installed. Run: {meaning.INSTALL}")
    mine = [p for p in knowledge.article_paths() if p.parent == Path(knowledge.MINE_DIR)]
    if mine:
        sys.exit(f"You have your own copy of {len(mine)} article(s) in data/mine/articles. Record from the shipped ones: move them aside first.")
    old = meaning._recorded()
    rec = {}
    for texts in meaning.EMBED_PRESETS:
        rec[meaning._key("embed", {"texts": texts})] = meaning.embed(meaning.EmbedIn(texts=texts))
    for q in meaning.SEARCH_PRESETS:
        rec[meaning._key("search", {"q": q, "k": vectors.DEPTH})] = meaning.search(meaning.SearchIn(q=q))
    rec[meaning._key("cutoff", {"q": ""})] = meaning.cutoff(meaning.CutoffIn())
    rec[meaning._key("measure", {"q": "", "article": ""})] = meaning.measure(meaning.MeasureIn())
    for f in meaning.FRESH_PRESETS:
        rec[meaning._key("fresh", f)] = meaning.fresh(meaning.FreshIn(**f))
    for v in rec.values():
        v.pop("recorded", None)
        v.pop("ms", None)  # a time from this machine; recorded answers don't claim one
    rec["map"] = draw_map(old) if "--map" in sys.argv or "map" not in old else old["map"]
    rec["chunkings"] = chunkings()
    if "--rerank" in sys.argv or "rerank" not in old:
        rec["rerank"] = rerank()
    else:
        rec["rerank"] = old["rerank"]
    meaning.RECORDED_FILE.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(rec)} answers to {meaning.RECORDED_FILE.relative_to(meaning.ROOT)}")


if __name__ == "__main__":
    main()
