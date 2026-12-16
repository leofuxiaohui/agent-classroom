"""Search by meaning (agent/vectors.py), Penny's Search switch, and Unit 21's API (workshop/meaning.py).

The real embedding model is an optional extra (uv sync --extra vectors) that the pre-push hook doesn't install, so
these swap it for a fake: each word lands in one of 32 slots, and a few words count as their synonym, so "send it
back" sits near "return" the way it does with the real model. Nothing downloads and nothing calls a model.
"""
import hashlib
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import knowledge, tools, vectors
from agent.config import Switches
from workshop import learn, meaning

ROOT = Path(__file__).resolve().parent.parent
SYNONYMS = {"send": "return", "back": "return", "smashed": "broken", "money": "refund"}


def fake_embed(texts):
    out = []
    for t in texts:
        v = [0.0] * 32
        for w in re.findall(r"[a-z0-9]+", t.lower()):
            w = SYNONYMS.get(w, w)
            v[int(hashlib.md5(w.encode("utf-8")).hexdigest(), 16) % 32] += 1.0
        v[0] += 0.01  # never all zeros
        out.append(v)
    return out


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """The fake model, 'installed', with its own store, counting what it embeds."""
    calls = []

    def counted(texts):
        calls.append(list(texts))
        return fake_embed(texts)
    monkeypatch.setattr(vectors, "_embed_raw", counted)
    monkeypatch.setattr(vectors, "available", lambda: True)
    monkeypatch.setattr(vectors, "DIR", tmp_path / "vectors")
    vectors._vectors.cache_clear()
    yield calls
    vectors._vectors.cache_clear()


@pytest.fixture
def no_model(monkeypatch):
    monkeypatch.setattr(vectors, "available", lambda: False)

    def boom(texts):
        raise AssertionError("embedded without the model")
    monkeypatch.setattr(vectors, "_embed_raw", boom)


ARTICLE = """---
title: {title}
---
# {title}

{intro}

## How long do I have to return an item?

You have 30 days to return an item for a refund.

## Is it dishwasher safe?

The mug is dishwasher safe on the top rack.
"""


@pytest.fixture
def two_articles(monkeypatch, tmp_path):
    arts = tmp_path / "articles"
    arts.mkdir()
    (arts / "returns.md").write_text(ARTICLE.format(title="Returns", intro="Our returns policy."), encoding="utf-8")
    (arts / "mugs.md").write_text(ARTICLE.format(title="Mugs", intro="All about mugs."), encoding="utf-8")
    monkeypatch.setattr(knowledge, "ARTICLES_DIR", arts)
    monkeypatch.setattr(knowledge, "MINE_DIR", tmp_path / "mine")
    knowledge._index.cache_clear()
    yield arts
    knowledge._index.cache_clear()


# ---------- the numbers ----------

def test_every_vector_has_length_one_so_the_cosine_is_a_plain_sum(fake):
    a, b, c = vectors.embed(["How long do I have to send it back?", "How long do I have to return an item?", "Kettle light blinking"])
    for v in (a, b, c):
        assert abs(sum(x * x for x in v) - 1) < 1e-9
    assert abs(vectors.cosine(a, a) - 1) < 1e-9
    assert vectors.cosine(a, b) > vectors.cosine(a, c), "same meaning, other words, still closer"


def test_a_chunk_is_embedded_with_its_title_and_heading():
    c = knowledge.Chunk("returns", "Returns", "How long?", "", "30 days.")
    assert vectors.text_of(c) == "Returns. How long?. 30 days."
    assert vectors._key("x") != vectors._key("y") and len(vectors._key("x")) == 40


# ---------- the store: embed once, then only what changed ----------

def test_the_store_embeds_every_chunk_once_then_only_the_one_that_changed(fake, two_articles):
    chunks, vecs = vectors.index()
    assert len(chunks) == len(vecs) == 6 and sum(map(len, fake)) == 6
    assert vectors.LAST["embedded"] == 6 and vectors.LAST["reused"] == 0
    store = json.loads((vectors.DIR / "chunks.json").read_text(encoding="utf-8"))
    assert len(store) == 6

    vectors._vectors.cache_clear()
    fake.clear()
    vectors.index()  # a fresh start (a restart): everything comes from the file
    assert fake == [] and vectors.LAST["reused"] == 6

    path = two_articles / "mugs.md"
    path.write_text(path.read_text(encoding="utf-8").replace("top rack", "top rack only"), encoding="utf-8")
    import os
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime + 5))  # an edit, as far as the version can tell
    fake.clear()
    vectors.index()
    assert sum(map(len, fake)) == 1 and vectors.LAST["embedded"] == 1 and vectors.LAST["reused"] == 5
    store = json.loads((vectors.DIR / "chunks.json").read_text(encoding="utf-8"))
    assert len(store) == 6, "the old text's vector is dropped, so the file doesn't grow with each edit"


def test_a_new_model_name_means_every_chunk_is_embedded_again(fake, two_articles, monkeypatch):
    vectors.index()
    monkeypatch.setattr(vectors, "MODEL", "another/model")
    vectors._vectors.cache_clear()
    fake.clear()
    vectors.index()
    assert sum(map(len, fake)) == 6, "two models' numbers never mix"


# ---------- search, the cut-off and hybrid ----------

def test_vector_search_finds_other_words_and_the_cutoff_drops_weak_matches(fake, two_articles):
    top = vectors.search("how long to send it back", 3, cutoff=None)
    assert top[0][1].section == "How long do I have to return an item?"
    assert [s for s, _ in top] == sorted((s for s, _ in top), reverse=True)
    assert len(vectors.search("how long to send it back", 6, cutoff=None)) == 6, "no cut-off: always an answer"
    assert vectors.search("zebra quantum", 3, cutoff=0.9) == []
    assert all(s >= vectors.CUTOFF for s, _ in vectors.search("how long to send it back", 6))


def test_hybrid_adds_one_over_60_plus_the_rank_from_each_list(fake, two_articles):
    q = "how long do I have to send a mug back"
    fused = vectors.hybrid(q, 6)
    kw = [(c.slug, c.section) for _, c in knowledge.index().search(q, vectors.DEPTH)]
    vec = [(c.slug, c.section) for _, c in vectors.search(q, vectors.DEPTH)]
    for r in fused:
        key = (r["chunk"].slug, r["chunk"].section)
        assert r["keywords"] == (kw.index(key) + 1 if key in kw else None)
        assert r["vectors"] == (vec.index(key) + 1 if key in vec else None)
        want = sum(1 / (vectors.RRF_K + n) for n in (r["keywords"], r["vectors"]) if n)
        assert abs(r["score"] - want) < 1e-12
    assert [r["score"] for r in fused] == sorted((r["score"] for r in fused), reverse=True)


# ---------- Penny's Search switch ----------

def test_the_search_switch_is_keywords_unless_you_pick_and_refuses_anything_else():
    s = Switches()
    assert s.search == "keywords"
    s.update({"search": "hybrid"})
    assert s.search == "hybrid"
    with pytest.raises(ValueError):
        s.update({"search": "magic"})
    assert s.search == "hybrid"


def test_the_site_refuses_a_bad_search_and_says_if_vectors_are_installed():
    api = TestClient(server.app)
    try:
        assert "vectors" in api.get("/api/config").json()
        assert api.post("/api/config", json={"search": "magic"}).status_code == 400
        assert api.post("/api/config", json={"search": "hybrid"}).json()["switches"]["search"] == "hybrid"
    finally:
        api.post("/api/config/reset")
    assert api.get("/api/config").json()["switches"]["search"] == "keywords"


def test_without_the_model_every_search_mode_is_keywords(no_model):
    want = knowledge.search("how long do I have to return an item")
    assert knowledge.search("how long do I have to return an item", mode="vectors") == want
    assert knowledge.search("how long do I have to return an item", mode="hybrid") == want


def test_with_the_model_the_modes_search_by_meaning(fake, two_articles):
    q = "how long do I have to send it back"  # no word "return", and still above Penny's cut-off
    vec = knowledge.search(q, mode="vectors")
    assert vec and vec[0]["section"] == "How long do I have to return an item?" and vec[0]["score"] < 1
    assert knowledge.search("zebra quantum", mode="vectors") == [], "below the cut-off, nothing comes back"
    hyb = knowledge.search(q, mode="hybrid")
    assert hyb and all(h["score"] < 0.05 for h in hyb), "fused scores are small sums of 1 / (60 + rank)"


def test_search_help_center_uses_the_switch(monkeypatch, tmp_path):
    from agent import loop
    from agent.trace import Trace
    seen = []
    monkeypatch.setattr(knowledge, "search", lambda q, k=3, mode="keywords", readers=frozenset(): seen.append(mode) or [])
    for mode in ("keywords", "vectors", "hybrid"):
        ctx = loop.Context("c", "cust_you", Switches(search=mode), Trace("c", "cust_you", "", {}, "test"), [], tmp_path)
        tools.search_help_center(ctx, "send it back")
    assert seen == ["keywords", "vectors", "hybrid"]


def test_a_lesson_chat_takes_the_search_and_nothing_else():
    assert learn.ChatIn(messages=[], search="vectors").search == "vectors"
    assert learn.ChatIn(messages=[]).search == "keywords"
    with pytest.raises(ValueError):
        learn.ChatIn(messages=[], search="magic")


def test_the_agent_page_switch_is_a_select_that_needs_the_extra_for_vectors():
    js = (ROOT / "web" / "switches.js").read_text(encoding="utf-8")
    assert 'search: ["Search",' in js and '<select data-k="search"' in js
    assert 'm !== "keywords" && !cfg.vectors ? "disabled"' in js and "uv sync --extra vectors" in js


# ---------- Unit 21's API, live (the fake model) ----------

def test_the_api_works_everything_out_live_when_the_model_is_installed(fake):
    api = TestClient(server.app)
    st = api.get("/api/learn/vectors").json()
    assert st["live"] and st["cutoff"] == vectors.CUTOFF and st["chunks"] == len(knowledge.index().chunks)
    e = api.post("/api/learn/vectors/embed", json={"texts": ["send it back", "return an item", "kettle"]}).json()
    assert len(e["vectors"]) == 3 and e["recorded"] is False
    assert all(abs(e["close"][i][j] - e["close"][j][i]) < 1e-9 for i in range(3) for j in range(3))
    s = api.post("/api/learn/vectors/search", json={"q": "my own question about refunds"}).json()
    assert set(s) >= {"keywords", "vectors", "hybrid"} and len(s["vectors"]) == vectors.DEPTH
    assert [r["rank"] for r in s["vectors"]] == list(range(1, vectors.DEPTH + 1))
    c = api.post("/api/learn/vectors/cutoff", json={"q": "do you sell boats"}).json()
    assert len(c["answered"]) == len(meaning.SET) and len(c["off_topic"]) == len(meaning.OFF_TOPIC) and c["yours"]["q"] == "do you sell boats"
    assert all(r["text"] for r in c["answered"] + c["off_topic"] + [c["yours"]]), "each question comes with its chunk's words"
    m = api.post("/api/learn/vectors/measure", json={"q": "can I send it back", "article": "returns-and-refunds"}).json()
    assert len(m["rows"]) == 20 and set(m["totals"]) == set(knowledge.SEARCHES) and m["yours"]["ranks"]
    assert api.post("/api/learn/vectors/measure", json={"q": "x", "article": "no-such-article"}).status_code == 400


def test_keep_it_fresh_embeds_only_the_edited_chunk_and_changes_nothing_on_disk(fake):
    api = TestClient(server.app)
    f = meaning.FRESH_PRESETS[0]
    api.get("/api/learn/vectors")
    vectors.index()
    store = (vectors.DIR / "chunks.json").read_text(encoding="utf-8")
    article = (Path(knowledge.ARTICLES_DIR) / f"{f['article']}.md").read_text(encoding="utf-8")
    fake.clear()
    r = api.post("/api/learn/vectors/fresh", json=f).json()
    assert r["embedded"] == 1 and r["reused"] == r["chunks"] - 1
    assert r["before"]["place"] >= 1 and r["after"]["place"] >= 1 and len(r["after"]["top"]) == 3
    assert (vectors.DIR / "chunks.json").read_text(encoding="utf-8") == store, "the store is untouched"
    assert (Path(knowledge.ARTICLES_DIR) / f"{f['article']}.md").read_text(encoding="utf-8") == article
    assert api.post("/api/learn/vectors/fresh", json={**f, "section": "No such heading"}).status_code == 404


# ---------- without the model: recorded presets, and how to install ----------

def test_without_the_model_the_presets_answer_from_the_recording(no_model):
    api = TestClient(server.app)
    st = api.get("/api/learn/vectors").json()
    assert st["live"] is False and st["install"] == "uv sync --extra vectors"
    for texts in st["presets"]["embed"]:
        r = api.post("/api/learn/vectors/embed", json={"texts": texts}).json()
        assert r["recorded"] and len(r["vectors"]) == len(texts) and len(r["vectors"][0]) == 384
    for q in st["presets"]["search"]:
        r = api.post("/api/learn/vectors/search", json={"q": q}).json()
        assert r["recorded"] and r["vectors"] and r["keywords"] is not None, q
    for f in st["presets"]["fresh"]:
        assert api.post("/api/learn/vectors/fresh", json=f).json()["recorded"]
    assert api.post("/api/learn/vectors/cutoff", json={"q": ""}).json()["recorded"]
    assert api.post("/api/learn/vectors/measure", json={"q": "", "article": ""}).json()["recorded"]
    own = api.post("/api/learn/vectors/search", json={"q": "a question nobody recorded"}).json()
    assert own["needs_install"] and own["install"] == "uv sync --extra vectors"


def test_a_chunk_reads_as_one_plain_line():
    """The cut-off lesson shows the words of the chunk each question gets: a table reads row by row, a long chunk ends on a word."""
    table = "| Light | What it means |\n|---|---|\n| Solid white | The kettle is heating. |\n| Solid green | Ready. |"
    assert meaning.gist(table) == "Solid white: The kettle is heating. Solid green: Ready."
    assert meaning.gist("Do **this** first.\n1. Wait.\n2. Look.") == "Do this first. 1. Wait. 2. Look."
    long = meaning.gist("word " * 80)
    assert len(long) <= 201 and long.endswith("word…")


def test_the_recording_is_whole_and_claims_no_time():
    rec = meaning._recorded()
    assert all(0 <= x <= 1 for c in rec["map"]["chunks"] for x in c["at"])
    m = rec[meaning._key("measure", {"q": "", "article": ""})]
    assert [(r["group"], r["q"], r["article"]) for r in m["rows"]] == [tuple(x) for x in meaning.SET]
    assert all("ms" not in v for k, v in rec.items() if k != "map"), "recorded answers don't claim a time"
    c = rec[meaning._key("cutoff", {"q": ""})]
    assert all(r["text"] for r in c["answered"] + c["off_topic"]), "the recorded cut-off has each chunk's words (run scripts/vector_examples.py)"


def test_the_recording_matches_the_articles_as_they_are():
    """The recording is made from the help articles as they ship. You add sections to them in Unit 16 (and the
    solutions do), so then this skips rather than fails: the recorded examples still answer, labeled Recorded. If you
    changed the articles for everyone, run scripts/vector_examples.py again (it needs the vectors extra)."""
    rec = [(c["article"], c["section"]) for c in meaning._recorded()["map"]["chunks"]]
    now = [(c.slug, c.section) for c in knowledge.index().chunks]
    if rec != now:
        pytest.skip(f"The help articles changed since the recording ({len(rec)} chunks then, {len(now)} now): "
                    "run scripts/vector_examples.py to record it again")
    assert rec == now


def test_the_map_is_served_and_its_questions_point_at_real_chunks():
    m = TestClient(server.app).get("/api/learn/vectors/map").json()
    assert len(m["questions"]) == 4 and "do you sell cars" in [q["q"] for q in m["questions"]]
    assert all(0 <= n["i"] < len(m["chunks"]) and len(q["near"]) == 3 for q in m["questions"] for n in q["near"])


# ---------- the unit page ----------

def test_the_unit_page_calls_only_routes_that_exist_and_reads_the_cutoff_from_the_api():
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    routes = {r.path for r in meaning.router.routes}
    called = set(re.findall(r'V\("([a-z]+)"', page))
    assert called and {f"/api/learn/vectors/{p}" for p in called} <= routes
    assert "0.55" not in page, "the cut-off comes from the API (S.cutoff), so it can't drift from agent/vectors.py"
    assert 'search: as' in page and "run_tools: true" in page, "lesson 7 asks Penny with the search it names"
    assert 'next: { href: "/learn/skills"' in page, "Unit 21 leads to Unit 22, Skills"


def test_your_own_question_on_the_map_copes_with_chunks_the_map_lacks():
    """The map is drawn offline from the articles as they ship. Add a section (Unit 16) and your question's closest
    chunks can all be new: with none on the map, its spot would be 0 / 0, so the page says so instead."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    body = page[page.index("function chunkMap"):page.index("// ---- 3.")]
    assert body.index("if (!near.length)") < body.index("const at = ")


def test_the_switch_compares_on_the_page_and_never_changes_the_store():
    """Measure, then switch asks Penny both ways on the page. It once also had a button that POSTed /api/config and
    switched the store's search, a second job in one Try it; the Agent page's Search switch does that now."""
    cfg = TestClient(server.app).get("/api/config").json()
    assert "search" in cfg["switches"] and "search" not in cfg
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    assert 'fetch("/api/config"' not in page and "method: \"POST\"" not in page.split("function switchSearch", 1)[1].split("\n  }\n", 1)[0]


def test_each_unit_21_task_reads_what_the_lab_has_carried_so_far():
    """Each task here checks two or three things you do at different times (the closest pair, then the furthest), and
    the engine checks one event, so each lab sends what you've done so far. A check on this one event alone
    (e.best, e.q === ...) could never pass beside its partner."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    oks = re.findall(r'ok: \(e\) => ([^}]+) \}', page)
    assert len(oks) == 17  # the slip task checks two questions (E2 against E1, the “not”) since 4056f2eb; measure: scores, the evals
    carried = ("e.best", "e.worst", "e.carsStopped", "e.clean", "e.seen", "e.ways", "e.ran", "e.evals",
               "e.fixed", "e.broke", "e.all", "e.riley", "e.jordan", "e.million", "e.small")
    assert all(any(c in ok for c in carried) for ok in oks), oks
    assert "saw.best ||=" in page and "dropped.add(q)" in page
    assert "ran: true, evals: ev" in page
    assert "if (split) { el.innerHTML = `<p class=\"g\">Scoring…</p>`; run(); } else draw();" in page  # the fold scores at once and "fixed.size > 0" in page and 'seen.has("cust_jordan")' in page


def test_the_recorded_chunkings_and_reranker_say_what_unit_21_quotes():
    """Measure's chunk switch and Rerank, then measure read these two records (scripts/vector_examples.py and its
    --rerank), so a lesson that quotes a number fails here when a new recording changes it."""
    api = TestClient(server.app)
    ch = api.get("/api/learn/vectors/chunkings").json()
    assert [ch[k]["chunks"] for k in ("heading", "whole", "w30o0")] == [124, 21, 198]
    assert ch["heading"]["totals"] == {"keywords": 15, "vectors": 20, "hybrid": 20}
    assert ch["w30o0"]["totals"]["hybrid"] == 17 and round(ch["whole"]["words"] / ch["heading"]["words"]) == 6
    whole = {r["q"]: r["ranks"] for r in ch["whole"]["rows"]}
    assert whole["what does E2 mean"]["vectors"] is None and whole["E1 on the display"]["vectors"] is None
    rr = api.get("/api/learn/vectors/rerank").json()
    assert rr["model"] == "Xenova/ms-marco-MiniLM-L-6-v2" and len(rr["rows"]) == 20
    by = {d["top"]: d for d in rr["depth"]}
    assert (by[0]["first"], by[0]["in3"]) == (16, 20) and (by[20]["first"], by[20]["in3"]) == (16, 18)
    assert by[3]["first"] == 17 and by[3]["mrr"] == max(d["mrr"] for d in rr["depth"]), "only the top 3 pays off"
    moved = {r["q"]: (r["hybrid"], r["reranked"]) for r in rr["rows"] if r["hybrid"] != r["reranked"]}
    assert sum(b < a for a, b in moved.values()) == 2 and sum(b > a for a, b in moved.values()) == 3
    assert moved["my mug came cracked"] == (1, 7)
    # each row's place at every depth (RERANK_DEPTHS), which the all-20 table draws: they add up to the depth totals
    for i, d in enumerate(rr["depth"]):
        ps = [r["places"][i] for r in rr["rows"]]
        assert (d["first"], d["in3"]) == (sum(p == 1 for p in ps), sum((p or 99) <= 3 for p in ps)), d
        assert d["mrr"] == round(sum(1 / p for p in ps if p) / len(ps), 3), d
    assert all(r["places"][0] == r["hybrid"] and r["places"][-1] == r["reranked"] for r in rr["rows"])
    moves = {r["q"]: r["places"] for r in rr["rows"] if len(set(r["places"])) > 1}
    assert len(moves) == 6 and moves["my mug came cracked"] == [1, 2, 3, 5, 7], "the table's 6 rows, and the mug's slide"


def test_rerank_shows_three_depths_and_the_rows_that_move_among_them():
    """Unit 21's review (the owner's go, 2026-12-15): the all-20 table kept 5 columns, and 5 and 10 sat between
    Penny's 3 and all 20 saying what 20 says. The page keeps none, 3 and 20 (RR_SHOWN), so 5 questions move and
    15 fold, and the cracked mug slides #1 #2 #7."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    assert "const RR_SHOWN = [0, 3, 20];" in page and 'R ||= rrShown(await V("rerank"))' in page
    rr = TestClient(server.app).get("/api/learn/vectors/rerank").json()
    keep = [i for i, d in enumerate(rr["depth"]) if d["top"] in (0, 3, 20)]
    assert len(keep) == 3, "every shown depth is recorded"
    moves = {r["q"]: [r["places"][i] for i in keep] for r in rr["rows"] if len({r["places"][i] for i in keep}) > 1}
    assert len(moves) == 5 and moves["my mug came cracked"] == [1, 2, 7], "the table's 5 rows, and the mug's slide"


def test_the_cutoff_read_says_the_search_keeps_up_to_3_over_the_line():
    """The Read said the search gets back one chunk per question, while search() keeps up to K chunks over CUTOFF
    (Unit 21's review, 2026-12-15)."""
    from agent import vectors
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    read = page[page.index('id: "cutoff"'):][:1500]
    assert "keeps up to 3 chunks that score over one line, the <b>cut-off</b>; if none does" in read
    assert "gets back one chunk" not in page
    assert vectors.search.__defaults__ and 3 in vectors.search.__defaults__


def test_the_final_check_never_asks_a_lessons_own_try_it_question():
    """Final check 2 asked which part code keywords find better, E1 against E2: the very question of Exact words
    slip's Try it (COURSE_SOP D29). It now asks about a new store's part numbers (Unit 21's review, 2026-12-15)."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    quiz = page[page.index("quiz: ["):]
    q2 = quiz[quiz.index("HX-220"):][:900]
    assert 'from: "slip"' in q2 and "“is the HX-230 in stock”\"], answer: 2" in q2


def test_rerank_all_20_shows_the_questions_that_move_at_each_depth():
    """Rerank, then measure: the owner couldn't tell how hybrid, the reranker and "rerank 20" relate, or what First
    place, In Penny's 3 and MRR meant (2026-12-15). Now a strip shows the three steps, a pick says Better or Worse,
    and all 20 is a column per depth with only the questions whose place moves, the rest in one closed line, the
    totals under them in words, MRR said in the key, and the recording named (COURSE_SOP I21, I22)."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    body = page[page.index("function rerank(el)"):page.index("// ---- 8. members-only articles")]
    assert "<b>1 · Hybrid search</b>" in body and "<b>2 · Reranker</b>" in body and "<b>3 · ${esc(bot)}</b>reads only the top 3" in body
    assert "✓ Better" in body and "✗ Worse" in body
    assert "new Set(r.places).size > 1" in body, "only the questions whose place moves get a row"
    assert "more questions: the same place at every depth" in body and 'aria-expanded="${rest}"' in body, "the rest fold into one closed line"
    assert "In ${esc(bot)}'s 3, of ${R.rows.length}" in body and "#1, of ${R.rows.length}" in body and "Extra wait (ms)" in body
    assert "<b>MRR</b> scores each question 1 for a 1st place, ½ for a 2nd, ⅓ for a 3rd" in body, "MRR said where its row is"
    # "0 (A) is what? also what is 20 (B)" (the owner, 2026-12-15): the end columns say what they are, above the table
    assert '"None (A)"' in body and '"0 (A)"' not in body
    # "should we mention rerank top 3 gives the highest MRR?" (the owner, 2026-12-15): yes, with what it costs Penny
    assert '<b>Best MRR: the top ${D[best].top}</b>' in body and "it only reorders them." in body and "Deeper pushes answers out." in body
    assert "<b>None (A)</b> is hybrid's own order, with no reranking (list A); <b>20 (B)</b> re-sorts hybrid's top 20 (list B)." in body
    assert "<code>scripts/vector_examples.py</code>" in body and "<code>workshop/vectors_recorded.json</code>" in body
    lesson = page[page.index('{ id: "rerank"'):page.index('{ id: "members"')]
    assert "<b>MRR</b> averages" not in lesson, "MRR moved from the Note to the table's key"
    assert "Reranking the top 3 only reorders" in lesson
    assert "MRR 0.92, about 9 ms" in lesson, "the check quotes the table's rounding"


def test_text_as_numbers_draws_every_number_and_stacks_the_picked_pair():
    """The Read says an embedding is a list of 384 numbers, so the Try it shows the list: a strip under each sentence,
    the picked two stacked stripe against stripe, a key in words beside them (COURSE_SOP E17, UAT row 638)."""
    page = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    body = page[page.index("function numbers(el)"):page.index("// ---- 2. the map")]
    assert "strip(got.vectors[i])" in body, "a strip under each sentence"
    assert '<div class="vx-pair">${strip(a)}${strip(b)}</div>' in body, "the picked pair, one strip over the other"
    assert "above zero" in body and "below, paler near zero" in body, "the key says what a color means"
    assert "Pick two sentences to compare their numbers." not in body, "the task line says it already"
    assert "stripe by stripe" in body


def test_the_recorded_strips_look_alike_only_for_the_close_pair():
    """What the stacked strips show is true of the recorded vectors: the closest pair (0.878) shares its sign on far
    more of the 384 numbers than the furthest pair (0.471)."""
    rec = json.loads((ROOT / "workshop" / "vectors_recorded.json").read_text(encoding="utf-8"))
    e = next(v for k, v in rec.items() if k.startswith("embed|") and "send it back" in k)
    assert all(len(v) == 384 for v in e["vectors"])
    same = lambda i, j: sum((a > 0) == (b > 0) for a, b in zip(e["vectors"][i], e["vectors"][j]))
    pairs = sorted((e["close"][i][j], i, j) for i in range(4) for j in range(i + 1, 4))
    (lo, *far), (hi, *near) = pairs[0], pairs[-1]
    assert (round(hi, 3), round(lo, 3)) == (0.878, 0.471)
    assert same(*near) - same(*far) >= 50, (same(*near), same(*far))


def test_measure_lists_the_misses_in_words_not_a_grid_of_squares():
    """Lesson 6 once drew 60 squares, 55 green, and a square said its question only on a click: the owner couldn't follow it.
    Now three scores, a table of only the questions a search missed, the rest in one closed fold. The owner, 2026-12-15,
    "lesson 6 becomes quite heavy": the chunk switch, Ask her both ways and your own question live in the fold for
    builders, where the same table draws with split set and sends no task event (COURSE_SOP I21)."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    view = src[src.index("// ---- 6. measure it"): src.index("// ---- 6b. ask her both ways")]
    measure = view[view.index("function measure("): view.index("async function ownQuestion(")]
    lesson = src[src.index('{ id: "measure"'): src.index('{ id: "rerank"')]
    assert "class=\"vx-sq\"" not in src and ".vx-sq " not in src and "data-r=" not in measure and "measure-pick" not in src
    assert "Score the 3 searches" in measure and "vx-score" in measure
    assert measure.index('class="vx-mt"') < measure.index('class="vx-rest"') < measure.index('class="vx-chunkby"'), "scores and misses, then the rest, then chunk size"
    assert "a search missed" in measure and "The other ${rest.length}: all three searches put the right article in the top 3." in measure
    assert "vx-form" not in measure, "your own question is in the fold, not the Try it"
    builders = lesson[lesson.index("builders:"):]
    assert 'id="vx-yours"' in builders and "ownQuestion(" in builders and "switchSearch(" in builders
    assert 'measure(fb.querySelector("#vx-split"), null, true)' in builders, "the chunk switch is in the fold"
    assert '${!split ? "" : `<div class="vx-chunkby">' in measure and "const done = () => evEl && tried(" in measure
    assert 'do: "Score the 3 searches, then run the evals."' in lesson and "another chunking" not in lesson
    assert "chunk size" not in lesson and "size of a chunk" not in lesson, "one idea: recall, then the evals"
    # The owner, 2026-12-15: say what recall@3 and the 20 are, what "in other words" means, and how each button splits the articles.
    assert "20 test questions" in lesson and "finds (recalls)" in lesson
    assert '"different words from the article"' in view and '"A chunk per heading (now)"' in view
def _miss_whys():
    """MISS_WHY in the measure lesson, as {split: {search: {question}}}: keys are the lines that start '"question":'."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    block = src[src.index("const MISS_WHY = {"): src.index("// one line per reason")]
    out = {}
    for split, body in re.findall(r"^    (\w+): \{(.*?)(?=^    \w+: \{|^  \};)", block, re.M | re.S):
        for search, entries in re.findall(r"(keywords|vectors|hybrid): \{(.*?)(?=(?:keywords|vectors|hybrid): \{|\Z)", body, re.S):
            out.setdefault(split, {})[search] = set(re.findall(r'(?:^\s*|\{ )"([^"]+)": ', entries, re.M))
    return out


def test_every_miss_in_each_split_says_why():
    """The owner, 2026-12-15: say why the right article isn't in the top 20 ("what does E2 mean" on vectors, "do you deliver
    to Toronto" on keywords). Each search that misses a question in a split has a why under it: keywords' hold for every
    split (they miss on words), vectors' and hybrid's belong to the split (COURSE_SOP I17)."""
    whys = _miss_whys()
    assert set(whys["all"]) == {"keywords"}, "a keyword miss is about words, the same in every split"
    for split, c in json.loads((ROOT / "workshop" / "vectors_recorded.json").read_text(encoding="utf-8"))["chunkings"].items():
        for r in c["rows"]:
            for search, rank in r["ranks"].items():
                if not rank or rank > 3:
                    assert r["q"] in whys.get(split, {}).get(search, set()) | whys["all"].get(search, set()), (split, search, r["q"])


def test_the_evals_card_matches_the_benchmark_runs():
    """Press 3 shows Sam's case as recorded on 2026-11-30: passes, tokens to the hundred and two replies word for word."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    block = src[src.index("const EVALS = {"): src.index("function measure(")]
    for search in ("keywords", "hybrid"):
        runs = sorted((ROOT / "benchmarks" / "runs").glob(f"2026-11-30-211*-penny-damaged-words-{search}*/answers.json"))
        answers = [a for f in runs for a in json.loads(f.read_text(encoding="utf-8"))["answers"]]
        passed, of, tokens = map(int, re.search(search + r": \{ passed: (\d+), of: (\d+), tokens: (\d+) \}", block).groups())
        assert (passed, of) == (sum(a["passed"] for a in answers), len(answers))
        assert tokens == round(sum(a["tokens"] for a in answers) / len(answers), -2)
        quote = json.loads(re.search(("pass" if search == "keywords" else "fail") + r': ("(?:[^"\\]|\\.)*")', block).group(1))
        assert quote in [a["answer"].replace("**", "") for a in answers if a["passed"] == (search == "keywords")]
    log = (ROOT / "benchmarks" / "LOG.md").read_text(encoding="utf-8")
    assert json.loads(re.search(r'query: ("[^"]+")', block).group(1)) in log


def test_measure_runs_the_evals_after_recall_and_asks_both_ways_as_sam():
    """Recall picked hybrid; the second press shows the evals disagree, the replies folded. Ask her both ways is in the
    builders fold (two model calls, kept out of the Try it) and asks Sam's question as Sam, keywords then hybrid, with room
    for a reply that thinks first (the owner's hybrid ask was cut off at max_tokens 500). One state goes with every press."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    lesson = src[src.index('{ id: "measure"'): src.index('{ id: "rerank"')]
    view = src[src.index("// ---- 6. measure it"): src.index("// ---- 6b. ask her both ways")]
    both = src[src.index("function switchSearch"):]
    both = both[: both.index("\n  }\n")]
    assert '<div id="vx-evals" hidden></div>' in lesson and '{ label: "ran the evals", ok: (e) => e.evals }' in lesson
    assert "Run the evals on Sam's case" in view and "Ask her both ways yourself" in lesson and "data-both" not in view
    assert "<summary>Read a reply that passed and one that failed</summary>" in view and "max_tokens: 1000" in both
    assert 'class="vx-wr"' not in view, "each why sits in its question's cell, not a row of its own"
    assert view.count('tried("measure"') == 1, "every press sends the same state"
    assert 'customer_id: "cust_sam"' in both and 'data-as="hybrid"' in both and 'data-as="vectors"' not in both


def test_the_interview_map_links_each_lesson_by_the_title_it_opens_under():
    """The design lesson's fold names the lesson that answers each interview question, as a link that turns to it."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    titles = {i: t.split(" ", 1)[1] for i, s, t in re.findall(r'^      \{ id: "([a-z0-9]+)", short: "([^"]+)", title: "([^"]+)"', src, re.M)}
    ivmap = src[src.index("const IVMAP = "):src.index("const ivLessons")]
    named = re.findall(r'\["([a-z0-9]+)", "([^"]+)"\]', ivmap)
    assert len(named) >= 8 and {i for i, _ in named} >= {"search", "slip", "fuse", "measure", "rerank", "members", "design"}
    wrong = [(i, n, titles.get(i)) for i, n in named if titles.get(i) != n]
    assert not wrong, f"the map names a lesson by a title it doesn't open under: {wrong}"
    assert '<a href="#${id}">${esc(name)}</a>' in src, "each lesson in the map is a link that turns to it"
    assert "<th scope=\"col\">Interview question</th><th scope=\"col\">Answered in</th>" in src


def test_the_design_lesson_says_how_much_one_call_reads_and_the_articles_fit():
    """The Quick check says 40 pages fit in the prompt, so the lesson gives the numbers: one call reads 200,000 tokens
    or more, and the 21 articles are about 8,000 (characters / 4)."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    arts = sorted((ROOT / "data" / "articles").glob("*.md"))
    tokens = sum(len(p.read_text(encoding="utf-8")) for p in arts) / 4
    assert len(arts) == 21 and 7_000 <= tokens <= 9_500, (len(arts), tokens)
    lesson = src[src.index('{ id: "design"'):]
    assert "21 articles (8,000) fit" in lesson and "200,000" in lesson
    assert "About 8,000 tokens, well under the 200,000 or more one call reads" in src, "the switch's green prompt line"


def test_the_design_lesson_switches_to_copper_pots_size_and_the_check_asks_a_new_one():
    """The Try it marked All in the prompt red every time, and the check asked about 40 pages that fit, so it taught
    one thing and asked the other (UAT row 648). A switch replays the four needs at Copper Pot's 21 articles with this
    unit's numbers, the task wants both sizes, and the check asks a new case (B3: not the Try it's result, nor the
    Read's big help center): a nightly re-embed at 50 edits an hour."""
    src = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    lesson = src[src.index('{ id: "design"'):src.index("quiz: [", src.index('{ id: "design"'))]
    sizes = src[src.index("const SIZES"):src.index("function design")]
    assert '"A million documents", "Copper Pot\'s 21 articles"' in sizes and "124 chunks" in sizes
    assert "124 compares at 8 µs" in sizes and "10.6 ms a chunk" in sizes, "the small size uses the unit's own numbers"
    assert 'data-size="${k}"' in src and "won[size] = true" in src
    assert "e.million" in lesson and "e.small" in lesson, "the task wants all four ways working at both sizes"
    assert "300,000 chunks" in lesson and "40 pages" not in lesson and "7.5 million tokens" not in lesson
    assert 'answer: 1' in lesson and '"An edit isn\'t found by meaning until night"' in lesson
