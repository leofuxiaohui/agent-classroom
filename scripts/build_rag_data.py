"""Build the RAG simulator's data file, web/tools/rag_data.json (the page at /tools/rag, workshop/rag_sim.py).

It holds what the page needs to run in the browser with no server work: the help articles, nine ways to cut them into
chunks (by heading, and by 20, 40, 80 or 160 words with 0% or 25% overlap), each sample question's similarity to every
chunk, a 2D map of the chunks by meaning, and the chunks that hold each sample question's answer. The members-only
article (data/articles/members/) sits apart, under "private": only Jordan, signed in with a business account, searches it.
A second file, web/tools/rag_evals.json, holds the 68 search evals (evals/search_questions.yaml); the page loads it on a press.

Run it after you change an article or a sample question, then record the answers again (scripts/record_rag_answers.py):
    uv run --extra vectors --with scikit-learn python scripts/build_rag_data.py
tests/test_rag_sim.py fails while the file is out of date with data/articles/.
"""
import base64
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "tools" / "rag_data.json"
EVALS_OUT, EVALS_IN = ROOT / "web" / "tools" / "rag_evals.json", ROOT / "evals" / "search_questions.yaml"

# The sample questions: four that work, four that the "Break it on purpose" presets use (web/tools/rag.js), one that only
# a private article answers, and one whose answer ranks too low until a reranker reads the list.
QUESTIONS = ["Can I return a pan I already used?", "How do I season a cast iron pan?", "My air fryer says E2",
             "Do gift cards expire?", "My mugs showed up smashed", "What time does the Seattle store open?",
             "My kettle light keeps flashing orange", "How do I start a return?",
             "What discount do business accounts get?", "How do I get my skillet ready the first time?"]
# The sections that hold each question's answer, by article and heading: the page marks them ★. None for store hours.
GOLD = [[("returns-and-refunds", "How long do I have to return an item?")],
        [("cast-iron-care-and-seasoning", "How do I season my Copper Pot cast iron pan?")],
        [("air-fryer-guide", "What does error code E2 mean?")],
        [("gift-cards", "Do Copper Pot gift cards expire?")],
        [("damaged-or-missing-items", "What if my Copper Pot item arrived damaged or defective?"),
         ("damaged-or-missing-items", "Do I need to send back broken glass or ceramics?")],
        [],
        [("gooseneck-kettle-guide", "What do the indicator light colors mean on the Copper Pot Gooseneck Electric Kettle?"),
         ("gooseneck-kettle-guide", "Why is my kettle's light blinking amber?")],
        [("returns-and-refunds", "How do I start a return?")],
        [],  # only the private article has it: PRIVATE_GOLD
        [("cast-iron-care-and-seasoning", "How do I season my Copper Pot cast iron pan?")]]
PRIVATE_GOLD = {8: ["What discounts do trade accounts get?"]}  # question number: its sections in the private article
# A color on the map for each group of articles.
TOPICS = {"Orders & delivery": ["change-or-cancel-an-order", "damaged-or-missing-items", "furniture-delivery-and-assembly",
                                "shipping-options-and-delivery-times", "tracking-your-order"],
          "Returns & money": ["account-and-sign-in", "bought-from-another-seller", "gift-cards", "payments-and-billing",
                              "price-adjustments", "returns-and-refunds", "store-credit", "warranty-claims"],
          "Care guides": ["cast-iron-care-and-seasoning", "dinnerware-and-stoneware-care", "knife-care-and-sharpening",
                          "stainless-and-nonstick-cookware-care"],
          "Appliances": ["air-fryer-guide", "gooseneck-kettle-guide", "product-safety", "stand-mixer-guide"]}
SIZES, OVERLAPS = (20, 40, 80, 160), (0, 25)


def shipped_articles() -> list[dict]:
    """The help center as it ships (data/articles/), never a student's edited copy (data/mine/articles/)."""
    from agent import knowledge
    return [knowledge._read(p) for p in sorted(Path(knowledge.ARTICLES_DIR).glob("*.md"))]


def private_article() -> dict:
    from agent import knowledge
    return knowledge._read(knowledge.ARTICLES_DIR / "members" / "trade-pricing.md", members=True)


def source_hash(articles: list[dict]) -> str:
    """What the data file was built from: the test compares it with data/articles/ now."""
    h = hashlib.sha256()
    for a in articles:
        h.update(f"{a['slug']}\n{a['title']}\n{a['body']}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def words(body: str) -> list[str]:
    return re.sub(r"^#+ ", "", body, flags=re.M).split()


def heading_chunks(articles: list[dict]) -> list[dict]:
    """Penny's own chunks (agent/knowledge.py: one per ## heading, plus the intro), with each one's word span."""
    out = []
    for i, a in enumerate(articles):
        body = re.sub(r"^# .*\n", "", a["body"]).strip()
        parts = re.split(r"^## ", a["body"], flags=re.M)
        intro = re.sub(r"^# .*\n", "", parts[0]).strip()
        mine = ([{"a": i, "section": "Overview", "text": intro}] if intro else [])
        for part in parts[1:]:
            heading, _, text = part.partition("\n")
            mine.append({"a": i, "section": heading.strip(), "text": text.strip()})
        starts, n = [], 0
        for line in body.split("\n"):
            if line.startswith("## "):
                starts.append(n)
            n += len(words(line))
        if intro:
            starts = [0] + starts
        starts.append(n)
        assert len(starts) == len(mine) + 1, a["slug"]
        for c, s, e in zip(mine, starts, starts[1:]):
            c["s"], c["e"] = s, e
        out += mine
    return out


def size_chunks(articles: list[dict], size: int, ov: int) -> list[dict]:
    step = max(1, size - size * ov // 100)
    out = []
    for i, a in enumerate(articles):
        w = words(re.sub(r"^# .*\n", "", a["body"]).strip())
        s = 0
        while s < len(w):
            e = min(len(w), s + size)
            out.append({"a": i, "s": s, "e": e})
            if e == len(w):
                break
            s += step
    return out


def build() -> dict:
    import numpy as np
    from sklearn.manifold import TSNE

    from agent import knowledge, vectors

    arts = shipped_articles()
    slugs = [a["slug"] for a in arts]
    topic = {s: t for t, ss in TOPICS.items() for s in ss}
    assert set(topic) == set(slugs), f"every article needs a topic: {set(slugs) ^ set(topic)}"
    articles = [{"slug": a["slug"], "title": a["title"], "body": re.sub(r"^# .*\n", "", a["body"]).strip(),
                 "topic": topic[a["slug"]]} for a in arts]
    # the heading cut must be Penny's: same chunks, same order, as agent/knowledge.py makes them from the shipped files
    head = heading_chunks(arts)
    knowledge.MINE_DIR = ROOT / "data" / "no-copies"
    penny = [c for c in knowledge._chunks() if not c.audience]
    assert [(slugs[c["a"]], c["section"], c["text"]) for c in head] == [(c.slug, c.section, c.text) for c in penny]

    qv = np.array(vectors._embed_raw(QUESTIONS))  # bge vectors have length 1, so a dot product is the cosine
    cuts = [("heading", "By heading", head, [f"{arts[c['a']]['title']}. {c['section']}. {c['text']}" for c in head])]
    for size in SIZES:
        for ov in OVERLAPS:
            ch = size_chunks(arts, size, ov)
            ws = [words(a["body"]) for a in articles]
            cuts.append((f"{size}-{ov}", f"{size} words, {ov}% overlap", ch,
                         [f"{articles[c['a']]['title']}. {' '.join(ws[c['a']][c['s']:c['e']])}" for c in ch]))
    out = []
    for cid, label, chunks, texts in cuts:
        v = np.array(vectors._embed_raw(texts))
        sims = qv @ v.T
        xy = TSNE(n_components=2, random_state=7, init="pca", metric="cosine",
                  perplexity=min(30, max(5, len(chunks) // 6))).fit_transform(v)
        xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
        qxy = []
        for row in sims:
            top = np.argsort(-row)[:5]
            w = np.exp((row[top] - row[top].max()) * 20)
            qxy.append([round(float(x), 3) for x in (xy[top] * w[:, None]).sum(0) / w.sum()])
        out.append({"id": cid, "label": label, "chunks": chunks, "sim": [[round(float(x), 3) for x in r] for r in sims],
                    "xy": [[round(float(x), 3), round(float(y), 3)] for x, y in xy], "qxy": qxy})
        print(f"{cid}: {len(chunks)} chunks")
    index = {(slugs[c["a"]], c["section"]): i for i, c in enumerate(head)}
    gold = [[index[g] for g in gs] for gs in GOLD]
    private = private_part(arts, articles, qv, cuts, out)
    evals = evals_part(head, slugs, cuts)
    return {"source": source_hash(arts + [private_article()]), "model": vectors.MODEL, "private": private, "evals": evals, "questions": QUESTIONS, "articles": articles,
            "topics": list(TOPICS), "gold": gold, "cuts": out}


def near(xy, sims) -> list[float]:
    """A place on a map already drawn: among the five chunks closest in meaning, the closest counting most."""
    import numpy as np
    top = np.argsort(-sims)[:5]
    w = np.exp((sims[top] - sims[top].max()) * 20)
    return [round(float(x), 3) for x in (np.array(xy)[top] * w[:, None]).sum(0) / w.sum()]


def private_part(arts, articles, qv, cuts, out) -> dict:
    """The members-only article, cut the same nine ways: its chunks come after the public ones, for Jordan alone."""
    import numpy as np

    from agent import vectors
    a, n = private_article(), len(arts)
    art = {"slug": a["slug"], "title": a["title"], "body": re.sub(r"^# .*\n", "", a["body"]).strip(),
           "topic": "Returns & money", "audience": a["audience"]}
    head, ws, parts = heading_chunks([a]), words(art["body"]), {}
    for (cid, _, _, public), cut in zip(cuts, out):
        ch = head if cid == "heading" else size_chunks([a], *map(int, cid.split("-")))
        texts = [f"{a['title']}. {c['section']}. {c['text']}" if cid == "heading" else f"{a['title']}. {' '.join(ws[c['s']:c['e']])}" for c in ch]
        v, pub = np.array(vectors._embed_raw(texts)), np.array(vectors._embed_raw(public))
        parts[cid] = {"chunks": [{**c, "a": n} for c in ch], "sim": [[round(float(x), 3) for x in r] for r in qv @ v.T],
                      "xy": [near(cut["xy"], pub @ x) for x in v]}
    at = {c["section"]: i for i, c in enumerate(head)}
    return {"article": art, "cuts": parts, "gold": {q: [at[s] for s in ss] for q, ss in PRIVATE_GOLD.items()}}


def eval_questions() -> list[dict]:
    import yaml
    return yaml.safe_load(EVALS_IN.read_text(encoding="utf-8"))


def evals_part(head, slugs, cuts) -> dict:
    """The search evals: each question, the heading chunks that answer it, and its similarity to every chunk of every cut
    (16-bit numbers in base64, about a tenth of the same list written out)."""
    import numpy as np

    from agent import vectors
    qs = eval_questions()
    at = {f"{slugs[c['a']]} > {c['section']}": i for i, c in enumerate(head)}
    qv = np.array(vectors._embed_raw([x["q"] for x in qs]))
    sims = {cid: base64.b64encode((np.clip(qv @ np.array(vectors._embed_raw(texts)).T, 0, 1) * 65535).round().astype("<u2").tobytes()).decode()
            for cid, _, _, texts in cuts}
    return {"questions": [x["q"] for x in qs], "gold": [[at[s] for s in x["a"]] for x in qs], "sims": sims}


if __name__ == "__main__":
    data = build()
    evals = data.pop("evals")
    old = json.loads(EVALS_OUT.read_text(encoding="utf-8")) if EVALS_OUT.exists() else {}
    evals["picks"] = old.get("picks", {}) if old.get("questions") == evals["questions"] else {}  # record_rag_answers.py fills these
    EVALS_OUT.write_text(json.dumps(evals, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"wrote {EVALS_OUT.relative_to(ROOT)}: {EVALS_OUT.stat().st_size // 1024} KB")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size // 1024} KB, {sum(len(c['chunks']) for c in data['cuts'])} chunks")
