"""The RAG simulator (/tools/rag, workshop/rag_sim.py): a free page where anyone watches RAG work on Copper Pot's help
center or on their own text. The page searches in the browser and plays recorded answers for its sample settings; the
server embeds what's typed or pasted and asks the model live, which the hosted site caps per visitor and per address."""
import hashlib
import html
import importlib.util
import json
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

import seo
import server
from agent import guardrails, hosted, knowledge, llm, vectors
from agent.config import ROOT
from workshop import rag_sim

JS = (ROOT / "web" / "tools" / "rag.js").read_text(encoding="utf-8")
client = TestClient(server.app)


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- the page ----------------------------------------------------------------------------------------------------

def test_the_page_is_public_with_its_faq_and_structured_data():
    r = client.get("/tools/rag")
    assert r.status_code == 200
    page = r.text
    assert "<title>RAG simulator, step by step" in page
    assert 'id="rs"' in page and "/static/tools/rag.js?v=" in page and "/static/tools/rag.css?v=" in page
    for q, *_ in rag_sim.FAQ:
        assert html.escape(q) in page, q
    assert "{FAQ}" not in page and "{RUNS_DAY}" not in page
    assert f"{guardrails.RAG_RUNS_DAY} live answers a day" in page
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    kinds = {b.get("@type") for b in blocks}
    assert {"WebApplication", "FAQPage", "BreadcrumbList"} <= kinds
    app = next(b for b in blocks if b.get("@type") == "WebApplication")
    assert app["isAccessibleForFree"] is True and app["offers"]["price"] == "0"
    # the course links: lessons of the unit that teaches RAG, and of the one that adds embeddings and hybrid search
    assert 'href="/learn/knowledge#' in page and 'href="/learn/vectors#' in page


def test_the_faq_is_open_and_learn_why_links_lessons_and_posts_that_exist():
    # open, not folded: a reader scans every answer (the owner, 2026-12-16). The lessons that teach each step and the
    # posts sit in Learn why, as on the other tools' pages, once, not under each answer as well (the owner, 2026-12-16).
    from tests.test_blog import lesson_ids
    page = client.get("/tools/rag").text
    faq = re.search(r'<section class="faq">(.*?)</section>', page, re.S).group(1)
    assert "<details" not in faq and faq.count('<div class="qa"><h3>') == len(rag_sim.FAQ) and "/learn/" not in faq
    learn = re.search(r'<section class="learn">(.*?)</section>\s*<section class="faq">', page, re.S).group(1)
    assert "<h2>Learn why</h2>" in learn and "In the free course" in learn and "On the blog" in learn
    for href, name, what in rag_sim.COURSE:
        key, anchor = href.removeprefix("/learn/").split("#")
        assert anchor in lesson_ids(key), href
        src = (ROOT / "web" / "learn" / f"{key}.html").read_text(encoding="utf-8")
        unit = re.search(rf'id: "{key}", n: (\d+)', src).group(1)
        ids = re.findall(r'^\s{6}\{ id: "([^"]+)", short: "\S+ ([^"]*)"', src, re.M)
        n = [i for i, _ in ids].index(anchor) + 1  # a link names its lesson by its unit, its place and its name
        assert name == f"Unit {unit}, lesson {n}: {dict(ids)[anchor]}", (href, name)
        where, title = name.split(": ", 1)  # the line reads title first: "Why models hallucinate (Unit 3, lesson 1): ..."
        assert f'<li><a href="{href}">{html.escape(title)}</a> ({html.escape(where)}): {html.escape(what)}</li>' in learn
    assert {k for k in (h.removeprefix("/learn/").split("#")[0] for h, _, _ in rag_sim.COURSE)} == {"knowledge", "vectors"}
    slugs = {p["slug"] for p in seo.posts()}
    assert set(rag_sim.POSTS) <= slugs
    for s in rag_sim.POSTS:
        assert f'href="/blog/{s}">{html.escape(seo.post(s)["title"])}</a>' in learn
    # the structured data keeps the plain answers
    ld = next(json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S) if '"FAQPage"' in b)
    assert all("<a" not in e["acceptedAnswer"]["text"] for e in ld["mainEntity"])


def test_the_chunk_step_links_the_real_help_article_on_the_store():
    assert 'id="artLink"' in (ROOT / "web" / "tools" / "rag.html").read_text(encoding="utf-8")
    assert '$("artLink").href = `/articles/${encodeURIComponent(A[ai].slug)}`' in JS
    data = json.loads((ROOT / "web" / "tools" / "rag_data.json").read_text(encoding="utf-8"))
    for a in data["articles"]:
        assert client.get(f"/articles/{a['slug']}").status_code == 200, a["slug"]


def test_every_step_links_where_the_agent_does_it_at_the_line_it_names():
    code = rag_sim.code_links()
    assert sorted(code) == [1, 2, 3, 4, 5, 6]  # 6: the 68 questions behind the Evals card
    for step, links in code.items():
        for path, line, name, words in links:
            assert (ROOT / path).exists() and name and words, path
            if path.endswith(("/", ".md", ".yaml")):
                assert line is None
                continue
            text = (ROOT / path).read_text(encoding="utf-8").splitlines()[line - 1]
            assert re.match(r"\s*def \w+\(", text) and name.split(".")[-1].rstrip("()") in text, f"step {step}: {path}:{line} {text}"
    # each search method links its own function: the module's search(), not the method of the same name
    kn = (ROOT / "agent" / "knowledge.py").read_text(encoding="utf-8").splitlines()
    assert kn[code[4][0][1] - 1].startswith("def search(") and kn[code[4][1][1] - 1].startswith("    def search(self")
    # a visitor to a tools page may not know Penny: the words say what the code does, not whose it is
    assert not [w for xs in code.values() for x in xs for w in x[2:] if re.search(r"\b(Penny|her|she)\b", w)]
    # on the page, one line per step under the GitHub mark, each link to the public repo and opening in a new tab
    page = client.get("/tools/rag").text
    assert "{CODE" not in page and "Penny's code" not in page
    lines = re.findall(r'<p class="src">.*?</p>', page)
    # the mark alone, no words beside it (the owner, 2026-12-17), named GitHub for a screen reader
    assert len(lines) == 6 and all('<b class="gh" role="img" aria-label="GitHub"' in x and seo.GH_MARK + '</b><span class="links"><a ' in x for x in lines)
    # the links get a column of their own, so a wrapped one lines up under the first and not under the mark
    css = (ROOT / "web" / "tools" / "rag.css").read_text(encoding="utf-8")
    assert "grid-template-columns: auto minmax(0, 1fr)" in css and ".rs .src .links { display: flex;" in css and "text-underline-offset: 4px" in css
    for x in lines:
        for url in re.findall(r'href="([^"]+)"', x):
            assert url.startswith(f"{seo.REPO}/") and "agent-classroom" in url, url
    assert page.count(f'{seo.REPO}/blob/main/agent/vectors.py#L') == 4


def test_the_documents_step_opens_the_help_center_it_answers_from():
    page = client.get("/tools/rag").text  # Penny's head links the store; step 1, about the documents, links its help center
    assert '<a class="shop" href="/shop#help" target="_blank" rel="noopener"' in page and 'id="help"' in client.get("/shop").text


def test_on_your_own_computer_the_runs_line_says_nothing():
    # the line about your own key and no cap is gone (the owner, 2026-12-16); the hosted count stays
    assert "Running on your own computer" not in JS
    assert '$("runs").hidden = status.known && !status.hosted;' in JS and "live answers left today" in JS


def test_one_mark_per_chunk_sent_to_the_model_in_every_step():
    # a chunk in the prompt wears the same numbered mark in each step, and the star means only "holds the answer"
    for where in ("map(n => slot(n))", "sent to the model ${slot(p)}", "slot(p, p, r.i) : n + 1", "slot(m[1], m[0], C.ids[m[1] - 1])", 'data-slot="${m + 1}"', "${slots()}"):
        assert where in JS, where
    assert "star(X(qx)" not in JS and "diamond(qx, qy" in JS
    # drawn before the numbered squares, so a square next to the question stays seen and pressable (a phone hid square 3)
    assert JS.index("diamond(qx, qy") < JS.index('class="mslot"')
    assert 'class="cn"' not in JS and 'class="cb p"' not in JS


HTML = (ROOT / "web" / "tools" / "rag.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "tools" / "rag.css").read_text(encoding="utf-8")


def test_the_page_opens_on_the_tool_and_keys_the_numbers_once_in_documents():
    # no banner and no line of its own under the rail (the owner, 2026-12-16; UAT rows 670 and 673): the key to the numbers is
    # the Documents note, under both panels, so it holds for pasted text too
    assert "sticker" not in HTML + CSS and "Free tool" not in HTML
    assert 'id="follow"' not in HTML and "renderFollow" not in JS and ".follow" not in CSS
    assert HTML.index('id="docsMine"') < HTML.index('id="artsNote"') < HTML.index('id="st2"')
    assert '"is the chunk" : "are the chunks"} search sent to the model' in JS


def test_prose_never_calls_a_chunk_by_its_bracket_label():
    # [1] is how the prompt labels its first chunk; the page says it once, in the Prompt step, and elsewhere shows the badge
    assert re.findall(r"\[1\]", HTML) == ["[1]"] and "numbered [1], [2], [3] so the answer can cite them" in HTML
    assert "as [" not in JS + HTML and "went in as" not in JS
    assert "sent to the model, best match first" in JS


def test_the_chunk_view_cuts_with_a_dashed_line_like_the_lesson():
    # Unit 3's lesson 2 marks each cut with a dashed line and "chunk k of n" (web/learn/knowledge.html .kn-cut)
    assert "✂ chunk ${mineChunks.indexOf(ci) + 1} of ${mineChunks.length}" in JS
    assert "cov[0] % 2" not in JS and ".w0" not in CSS and "one chunk, then the next" not in HTML
    assert re.search(r"\.chunks \.cut \{[^}]*border-top: 2px dashed", CSS)
    # each cut line keys itself ("✂ chunk 2 of 4  sent to the model 1 · ★ holds the answer"), so the legend under the
    # chunks keys only overlap, and hides with it: a legend of the cut, the numbers and the star said each twice (row 735)
    legend = re.search(r'<div class="legend" id="chunkLegend">(.*?)</div>', HTML).group(1)
    assert 'id="lgOv"' in legend and "✂" not in legend and "★" not in legend and "lgSent" not in JS and "lgGold" not in JS
    assert '$("chunkLegend").hidden = S.cut === "heading" || S.ov === 0' in JS and " holds the answer</span>" in JS


def test_a_break_names_its_step_and_rings_the_knob_that_fixes_it():
    # UAT row 675: the callout, the rail tile, the step's head and the knob all point at the one place it broke
    steps = {k: int(s) for k, s, _ in re.findall(r'(\w+): \{ label: "[^"]+", step: (\d), knob: (?:"(\w+)"|null)', JS)}
    assert steps == {"wrong": 4, "notin": 1, "few": 4, "small": 2, "low": 4, "none": 4}
    for knob in re.findall(r'knob: "(\w+)"', JS):
        assert f'id="{knob}"' in HTML, knob
    assert "Broken at step ${p.step} · ${STEP[p.step - 1]}" in JS and 'href="#st${p.step}">See step ${p.step} ↓' in JS
    assert "✕ broke here" in JS and ".parentElement.classList.add(\"ring\")" in JS and "✕ the cause" in JS
    assert ".rs .ring {" in CSS and ".brk-tag {" in CSS and ".goldline.miss {" in CSS


def test_fix_and_break_list_what_changed_and_the_card_follows_the_knobs():
    # UAT row 694: the card lists each setting old → new, then the ★ count and the answer; a knob moved by hand
    # makes it say so, since the card reads the knobs, not a flag set by the button
    assert '<ul class="chg" aria-label="What changed">' in JS and "S.was = snapshot()" in JS
    assert "function presetState()" in JS and "S.fixed" not in JS and "fixed: false" not in JS
    assert '<b class="ct">Changed by hand</b>' in JS and 'data-act="rebreak">Back to the break' in JS
    assert '"★ sent"' in JS and '<span class="sr">was </span>' in JS and '<span class="sr">now </span>' in JS
    assert JS.count('presetState() === "broken"') == 2  # the ring and the rail tile go with the break
    assert ".chg li {" in CSS and ".callout.own {" in CSS and "@keyframes chg-now" in CSS
    assert "prefers-reduced-motion: no-preference) { .chg .now" in CSS


def test_search_draws_top_k_as_one_line_not_a_tag_on_every_hit():
    # UAT rows 670 and 675: one dashed line under hit k; hybrid shows both ranks as bars (and the score, row 688)
    assert '<li class="kline">' in JS and "✂ top-k 0 · nothing goes to the model" in JS
    assert not re.search(r'class="tag (in|out|rr)"', JS) and not re.search(r"\.tag\.(in|out|rr)\b", CSS)
    assert '[["keyword", r.kr], ["vector", r.vr]]' in JS
    assert "by ${C.method}" not in JS and '"reranker" : METHOD[C.method].toLowerCase()}`' in JS  # the rail's Search tile says vector, not the code name



def miss_lines(cases):
    """Run rag.js's missLine in node on each answer's {method, k, goldRank}."""
    fn = JS[JS.index("function missLine(c) {"):]
    fn = fn[:fn.index("\n}\n") + 3]
    consts = "\n".join(l for l in JS.splitlines() if l.startswith(("const METHOD =", "const K_MAX =", "const KNOB_BASE =")))
    src = f"{consts}\n{fn}\nconsole.log(JSON.stringify({json.dumps(cases)}.map(missLine)))"
    return json.loads(subprocess.run(["node", "-e", src], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run rag.js missLine()")
def test_a_miss_names_the_method_and_what_would_send_the_answer():
    # UAT row 697: a page left on Vector said only "ranked #7, so it was left out", and read as if the default had failed
    pan, mugs = {"keyword": 2, "meaning": 7, "hybrid": 2}, {"keyword": 0, "meaning": 1, "hybrid": 3}
    vector, keyword, few, far = miss_lines([{"method": "meaning", "k": 3, "goldRank": pan}, {"method": "keyword", "k": 3, "goldRank": mugs},
                                            {"method": "hybrid", "k": 1, "goldRank": {"keyword": 2, "meaning": 2, "hybrid": 2}},
                                            {"method": "keyword", "k": 3, "goldRank": {"keyword": 9, "meaning": 8, "hybrid": 6}}])
    # a tie goes to the default; the best rank wins otherwise (Vector #1 beats Hybrid #3, as the break's Fix it says)
    assert vector == "Vector search ranked the chunk with the answer #7, so it was left out. Hybrid search, the default, ranks it #2, so it would go to the model."
    assert keyword == "Keyword search never found the chunk with the answer. Vector search ranks it #1, so it would go to the model."
    assert few == "Hybrid search ranked the chunk with the answer #2, so it was left out. With top-k 2 it would go to the model."
    assert far == "Keyword search ranked the chunk with the answer #9, so it was left out."  # nothing in reach: no hint
    assert "check = sent + missLine(c)" in JS and "goldRank[m] = lists[m].findIndex" in JS and "S.k >= K_MAX" in JS

def test_every_hybrid_hit_shows_its_score_and_the_sum_is_written_out_once():
    # UAT row 688: the fused score was in a tooltip; now each hybrid hit shows it, and one line under the list adds it up
    assert '<div class="rr sum"><span>score</span><b>${r.s.toFixed(4)}</b></div>' in JS and 'title="Hybrid score' not in JS
    assert "Score = 1/(${RRF_K} + keyword rank) + 1/(${RRF_K} + vector rank)" in JS and ", and a rank past ${DEPTH} adds 0" in JS
    assert '", nearly a tie"' in JS and '", a tie to 4 places"' in JS and '$("fuse").innerHTML = fuse' in JS
    assert HTML.index('id="hits"') < HTML.index('id="fuse"') < HTML.index('id="goldline"')
    assert ".rr.sum {" in CSS and ".fuse:empty { display: none; }" in CSS and ".fuse .fs { white-space: nowrap; }" in CSS


def test_the_answer_reads_the_run_back_hybrid_ranks_drop_their_bars_and_the_fix_card_uses_short_verdicts():
    # UAT row 698: the check line opens on what search sent; a hybrid hit's ranks are numbers (the bars drew them twice);
    # the Fix card's Answer row uses the rail's short words (the long ones took three lines)
    assert "const sent = `Sent ${c.ids.length} of ${c.cut.chunks.length} chunks. `;" in JS
    assert "check = sent + `The answer is in chunk " in JS
    ranks = JS[JS.index("const ranks = r =>"):]
    ranks = ranks[:ranks.index(";\n")]
    assert 'class="bar"' not in ranks and "rw(" not in JS
    assert 'changeRow(6, "Answer", was.v ? RAIL_V[was.v] : null, RAIL_V[v])' in JS
    assert ".hit.hy { grid-template-columns: 34px minmax(0, 1fr) 112px; }" in CSS and ".rr .bar" not in CSS
    assert ".hit.hy .scw { display: flex;" in CSS  # one line per hit on a phone


def test_the_chunk_step_opens_on_the_best_ranked_answer_and_says_why_it_was_left_out():
    assert "const goldChunk = () => C.ranked.find(r => C.gold.has(r.i))?.i" in JS
    assert "C.cut.chunks[goldChunk()].a" in JS
    for why in ("left out: top-k is 0", "left out · ranked #${r}", "left out · no shared words", "left out · ranked below 20"):
        assert why in JS, why


def test_when_the_answer_is_sent_but_not_first_the_star_line_says_why_in_ink():
    # UAT row 670: the default question's answer ranks #2; "1 the best match" read as "1 holds the answer" (the owner, 2026-12-16)
    assert "search ranks by ${how}, not by what answers the question. It's in the top ${C.k}, so the model still reads it." in JS
    assert "miss = !(best >= 0 && best < C.k)" in JS and 'classList.toggle("miss", !!g && miss)' in JS
    assert "does well in both lists can beat one that tops just one" in JS and "ranks high in either list" not in JS


def test_the_rail_stays_pinned_under_the_bar_and_marks_the_step_in_view():
    assert re.search(r"\.rail \{[^}]*position: sticky", CSS) and ".rail.stuck {" in CSS
    assert 'id="railMark"' in HTML and HTML.index('id="railMark"') < HTML.index('id="rail"')
    assert 'aria-current="step"' in JS and "scrollPaddingTop" in JS and 'data-short="Docs"' in JS


def test_the_rail_fits_one_line_search_counts_every_chunk_and_a_phone_swipes_the_chips():
    # the RAG simulator's review, 2026-12-18 (UAT row 735): "384 numbers each" wrapped and made all six cards
    # taller; "22 more chunks scored lower" under "top 3 of 124" counted only the chunks that scored
    assert '"384 numbers"' in JS and "384 numbers each" not in JS
    assert "const more = C.cut.chunks.length - show.length" in JS and "`The other ${more} chunks scored lower.`" in JS
    # on a phone five lines of chips pushed the answer below the first screen: each row is one line that swipes
    assert HTML.count('<div class="crow"></div>') == 2 and '$("try").querySelector(".crow")' in JS
    phone = CSS[CSS.index("@media (max-width: 640px)"):]
    assert ".bench { grid-template-columns: minmax(0, 1fr); }" in phone and re.search(r"\.chips \.crow \{[^}]*overflow-x: auto", phone)
    assert CSS.index(".chips .crow { display: contents; }") < CSS.index("@media (max-width: 640px)")


def test_the_page_opens_on_no_question_and_a_press_plays_the_first_run():
    # 2026-12-18 (UAT row 739): the page played the first question while it loaded, so a reader landed on an answer
    # and a pressed chip and never saw a run start. Now it opens on none, as the red-team simulator does
    load = JS[JS.index("async function load()"):]
    assert "S.q = D.questions[0]" not in load and "await run(false)" not in load and "render();" in load
    assert "Pick a question above and watch each step, from the articles to Penny's answer." in JS
    # steps 4 and 5 wait behind one line each, and the rail shows a dash where a number needs a question
    for idle in ("s4idle", "s5idle"):
        assert f'<p class="idle" id="{idle}" hidden></p>' in HTML and f'$("{idle}").hidden = !!C.q' in JS
    assert '$("hits").hidden = !C.q' in JS and '$("prompt").hidden = !C.q' in JS
    assert 'C.q ? `≈ ${C.tokens} tokens` : "–"' in JS and '!L && !C.q ? "–"' in JS
    # with no question the method shown is the one set: Hybrid, not keyword's fallback, and nothing is ranked
    assert "emb.sim || !q && !mine ? S.method" in JS and "(lists[method] || [])" in JS
    # the map keys only what it draws: no "your question" key before there is one
    assert '(E.qxy ? qKey : "")' in JS
    assert ".msgs > .idle {" in CSS and ".stage .idle {" in CSS



def test_a_typed_question_penny_cant_answer_says_what_went_in():
    # 2026-12-18 (UAT row 740): "what you sell" got "Said it doesn't know" and nothing more, so it read as a bug.
    # A sample question says why; a typed one now names the articles its chunks came from, and claims no more than that
    grade = JS[JS.index("function renderAnswer()"):JS.index("async function getAnswer(")]
    assert 'else if (v === "idk" || v === "ask") {' in grade and "c.arts[c.cut.chunks[i].a].title" in grade
    assert 'c.mine ? "your text"' in grade
    assert "Penny found no answer in them, so she said she doesn't know instead of guessing." in grade
    assert "No article has this answer" not in grade[grade.index('else if (v === "idk" || v === "ask") {'):]


def test_a_reply_that_only_asks_back_is_graded_as_a_follow_up():
    # 2026-12-18 (UAT row 741): "kettle", "care" and "what you know" got a question back and "Answered from the articles".
    # A reply whose every sentence is a question or an offer to help is "Asked what you mean"; one with a fact is not
    import json, re
    assert 'ask: "Asked what you mean"' in JS and 'ask: "asked back"' in JS and ".verdict.ask { background: var(--brand-soft); }" in CSS
    assert 'IDK.test(L.ans.text) ? "idk" : asksBack(L.ans.text) ? "ask" : "grounded"' in JS
    assert "She can only offer what's in them, so she asked what you mean." in JS
    offer = re.compile(r"\bcan help\b|\bhappy to help\b|\btell me\b", re.I)  # the page's OFFER and asksBack, in Python
    assert r"const OFFER = /\bcan help\b|\bhappy to help\b|\btell me\b/i;" in JS

    def asks(t):
        t = re.sub(r"\s*\[\d\]", "", t).strip()
        return "?" in t and all(x.endswith("?") or offer.search(x) for x in re.split(r"(?<=[.?!])\s+", t))
    assert asks("What would you like to know about your kettle? I can help with the indicator lights or a blinking red light.")
    assert asks("I can help with questions about the kettle, orders, or appliance safety. What would you like to know? [1][2][3]")
    assert not asks("What would you like to know about Copper Pot dinnerware? It's dishwasher-safe, except gold-rim pieces. [1]")
    # no recorded answer changes its grade
    idk = re.compile(r"don[’']t know|don[’']t have|not sure|no information", re.I)
    rec = json.loads((ROOT / "web" / "tools" / "rag_answers.json").read_text(encoding="utf-8"))["answers"]
    assert not [a for a, _ in rec.values() if not idk.search(a) and asks(a)]

def test_the_page_says_each_thing_once():
    # the cards under the tool repeated the steps above them, and the answer said "recorded" beside its badge
    assert "cards3" not in HTML + CSS and "What the simulator shows" not in HTML
    assert "took ${secs} s" in JS and "recorded answer ·" not in JS


def test_a_number_opens_its_chunk_with_a_button_back():
    # outside step 2 a number is a button; the chunk's cut line then names where you came from, until you change anything
    assert 'data-go="${go}"' in JS and 'jumpTo(+t.dataset.go, t)' in JS and 'jumpTo(+t.dataset.i, t)' in JS
    for label in ("Back to Search", "Back to the map", "Back to the prompt", "Back to the answer", "Back to Documents"):
        assert label in JS, label
    assert "const change = o => { back = null;" in JS and 'id="backBtn"' in JS
    cite = JS[JS.index('t.classList.contains("cite")'):]
    assert "jumpTo(i, t)" in cite[:600]


def test_the_map_legend_turns_a_topic_on_and_off_but_never_the_numbered_squares():
    assert 'class="tg" data-t="${i}" aria-pressed="${!offTopics.has(i)}"' in JS
    dots = JS[JS.index("C.cut.chunks.forEach((c, i) => {\n    if (inP.has(i) ||"):JS.index('class="mslot"')]
    assert "offTopics.has(" in dots
    assert "offTopics" not in JS[JS.index('C.ids.forEach((i, m) => {'):JS.index("svg.innerHTML = s + stars")]


def test_the_top_nav_has_tools_and_marks_it_here():
    # Tools went up top, between Blog and About me, on the owner's pick (2026-12-16; UAT row 664). It opens the free
    # tools page (/tools, UAT row 671), and a tool's page marks it as here, as a post marks Blog.
    nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', client.get("/tools/rag").text, re.S).group(1)
    nav = re.sub(r'<span class="bl-dd-menu">.*?</span>', "", nav)  # Tools' box of the tools (tests/test_free_tools.py)
    assert re.findall(r'href="([^"]+)"', nav) == ["/", "/tools", "/art", "/blog", "/about", seo.REPO]  # Art (tests/test_art.py); the GitHub mark ends it (UAT row 695)
    assert re.findall(r"aria-current", nav) == ["aria-current"] and '<a href="/tools" aria-current="page">Tools</a>' in nav


def test_the_home_page_links_tools_in_its_bar_and_its_menu():
    page = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    site = re.search(r'<span class="ld-site">(.*?)</span></nav>', page, re.S).group(1)
    menu = re.search(r'<details class="ld-menu"[^>]*>(.*?)</details>', page, re.S).group(1)
    assert re.search(r'^<span class="ld-dd"><a href="/tools">Tools</a><span class="ld-dd-menu">.*?</span></span><span class="ld-dd"><a href="/art">Art</a>.*?</span></span><a href="/blog">Blog</a><a href="/about">', site)
    # The phone menu folds the tools under the Tools "7" button, then Blog and About me share a row (2026-12-19).
    assert re.search(r'<div class="ld-mtools"><a href="/tools">Tools</a><button [^>]*aria-controls="ld-mtl"[^>]*>.*?</button></div>'
                     r'<div class="ld-mtl" id="ld-mtl" hidden>(<a class="ld-sub" href="/tools/[a-z]+"><img [^>]+><b>[^<]+</b><small>[^<]+</small></a>)+</div><div class="ld-mtools"><a href="/art">Art</a>.*?</div><hr><div class="ld-mrow"><a href="/blog">Blog</a><a href="/about">', menu)


@pytest.mark.parametrize("unit", ["knowledge", "vectors"])
def test_units_3_and_21_end_on_a_row_to_the_simulator(unit):  # UAT row 665
    src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    assert 'tool: { href: "/tools/rag", label: "Try it in the RAG simulator" },' in src


def test_only_the_units_a_free_tool_drills_link_it_from_the_end_screen():
    # Units 3 and 21 to the RAG simulator, Unit 15 to the ROI calculator (tests/test_roi_calc.py), Units 8 and 9
    # to Trace Detective (tests/test_detective.py), Units 1, 2 and 5 to Context Chef (tests/test_chef.py), Unit 6 to the
    # red-team simulator (tests/test_redteam.py), Unit 11 to the decision model simulator (tests/test_decide_sim.py), Units 12
    # and 23 to the trace simulator (tests/test_free_tools.py)
    has = {p.stem: m.group(1) for p in (ROOT / "web" / "learn").glob("*.html")
           if (m := re.search(r'tool: \{ href: "([^"]+)"', p.read_text(encoding="utf-8")))}
    assert has == {"knowledge": "/tools/rag", "vectors": "/tools/rag", "value": "/tools/roi", "trace": "/tools/detective", "errors": "/tools/detective",
                   "prompt": "/tools/chef", "memory": "/tools/chef", "loop": "/tools/chef", "guardrails": "/tools/redteam",
                   "judge": "/tools/decide", "watch": "/tools/trace", "observe": "/tools/trace"}


def test_the_end_screen_row_shows_once_passed_as_the_last_button():
    # COURSE_SOP F32: a row of its own goes last, never between Share and the retake; Back to Learn stays the plain link under it
    eng = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    nav = eng[eng.index('<div class="du-endnav">'):]
    nav = nav[:nav.index("</div></div>`")]
    row = '${passed && L.tool ? `<a class="du-go ghost du-tool" href="${esc(L.tool.href)}">${esc(L.tool.label)} →</a>` : ""}'
    assert row in nav and nav.index("data-retry") < nav.index(row) < nav.index('class="du-out"')
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-endnav > .du-go.du-tool { flex-basis: 100%; }" in css


def test_search_engines_and_ai_assistants_can_find_it():
    assert "/tools/rag</loc>" in client.get("/sitemap.xml").text
    assert "/tools/rag.md): " in client.get("/llms.txt").text
    robots = client.get("/robots.txt").text
    assert not any(line.strip() in {"Disallow: /tools", "Disallow: /tools/"} for line in robots.splitlines())
    post = next(p for p in seo.posts() if p["slug"] == "rag-for-a-support-agent")
    assert "](/tools/rag)" in post["body"]


def test_the_page_assets_are_served_and_versioned_by_content():
    page = client.get("/tools/rag").text
    for name in ("rag.js", "rag.css", "rag_data.json", "rag_answers.json"):
        url = re.search(rf'/static/tools/{re.escape(name)}\?v=(\w+)', page)
        assert url, name
        body = (rag_sim.TOOLS / name).read_bytes()
        assert url.group(1) == hashlib.sha256(body).hexdigest()[:10]
        assert client.get(url.group(0)).status_code == 200


# ---- the data and the browser's copy of the search ----------------------------------------------------------------

# A maintainer's check: a student who edits an article (the Day 2 mission does) keeps the snapshot the page shipped
# with, and the solutions run (tests/test_challenges.py) copies the folder without .git, so both skip it.
@pytest.mark.private
def test_the_data_file_was_built_from_the_articles_as_they_ship():
    if not (ROOT / ".git").exists():
        pytest.skip("not a clone: the solutions run edits the articles in a copy")
    build = _script("build_rag_data")
    assert rag_sim.data()["source"] == build.source_hash([*build.shipped_articles(), build.private_article()]), (
        "data/articles changed, so the RAG simulator shows the old text. Rebuild and re-record it: "
        "uv run --extra vectors --with scikit-learn python scripts/build_rag_data.py, "
        "then uv run python scripts/record_rag_answers.py --all")
    d = rag_sim.data()
    assert len(d["questions"]) == 10 and d["model"] == vectors.MODEL
    heading = rag_sim.cut_of("heading")
    assert len(heading["chunks"]) == len(knowledge._chunks())  # Penny's own chunks, one per ## heading plus the intro
    for cut in d["cuts"]:
        n = len(cut["chunks"])
        assert len(cut["xy"]) == n and len(cut["sim"]) == len(d["questions"]) and all(len(s) == n for s in cut["sim"])
        assert all(0 <= x <= 1 and 0 <= y <= 1 for x, y in cut["xy"] + cut["qxy"])


def test_the_browser_drops_the_same_stopwords_as_penny():
    m = re.search(r'const STOP = new Set\(\("(.*?)" \+\s*"(.*?)"\)\.split', JS, re.S)
    assert m, "rag.js: STOP not found"
    assert set((m.group(1) + m.group(2)).split()) == knowledge.STOPWORDS


def test_the_browser_sends_the_same_prompt_rules_as_the_server():
    for name in ("RULES_ON", "RULES_OFF", "NO_SEARCH"):
        m = re.search(rf'const {name} = ("(?:[^"\\]|\\.)*");', JS)
        assert m and json.loads(m.group(1)) == getattr(rag_sim, name), name


def test_keyword_search_on_the_heading_cut_is_penny_search():
    # Penny's own index, over the snapshot's chunks, so an article a student edits doesn't count here
    cut, arts = rag_sim.cut_of("heading"), rag_sim.data()["articles"]
    index = knowledge.Index([knowledge.Chunk(arts[c["a"]]["slug"], arts[c["a"]]["title"], c["section"], "", c["text"])
                             for c in cut["chunks"]])
    for qi, q in enumerate(rag_sim.data()["questions"]):
        mine = [(cut["chunks"][i]["section"], rag_sim.data()["articles"][cut["chunks"][i]["a"]]["title"])
                for i in rag_sim.ranked(qi, "heading", "keyword")[:3]]
        penny = [(c.section, c.title) for _, c in index.search(q, 3)]
        assert mine == penny, q


def test_every_sample_setting_has_a_recorded_answer_and_no_answer_is_stale():
    rec = _script("record_rag_answers")
    sigs = {rec.sig_and_prompt(st)[0] for st in rec.states()}
    have = set(rag_sim.answers()["answers"])
    assert sigs - have == set(), "run uv run python scripts/record_rag_answers.py"
    assert have - sigs == set(), "answers no setting reaches: run scripts/record_rag_answers.py --all"
    assert all(a.strip() and ms > 0 for a, ms in rag_sim.answers()["answers"].values())


def test_the_prompt_is_the_top_chunks_then_the_question():
    system, user = rag_sim.prompt("how long?", [("Returns › Window", "30 days."), ("Shipping › Cost", "Free over $50.")], 3, True)
    assert system == rag_sim.RULES_ON
    assert user == "Help articles:\n\n[1] Returns › Window\n30 days.\n\n[2] Shipping › Cost\nFree over $50.\n\nQuestion: how long?"
    assert rag_sim.prompt("how long?", [], 3, False) == (rag_sim.RULES_OFF, "Help articles:\n\n(none found)\n\nQuestion: how long?")
    assert rag_sim.prompt("how long?", [], 0, True) == (rag_sim.NO_SEARCH, "how long?")
    assert rag_sim.signature(2, "heading", [5, 1], False, 2) == "2|heading|5,1|0" and rag_sim.signature(2, "20-0", [], True, 0) == "2|none"


def test_the_map_puts_pasted_text_on_a_square():
    pytest.importorskip("numpy")
    pts = rag_sim.project([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0]])
    assert len(pts) == 4 and all(0 <= x <= 1 and 0 <= y <= 1 for x, y in pts)
    assert {min(p[0] for p in pts), max(p[0] for p in pts)} == {0, 1}
    assert rag_sim.project([[1, 0]]) == [[.5, .5]] and len(rag_sim.project([[1, 0], [0, 1]])) == 2
    same = rag_sim.project([[1, 0]] * 3)  # nothing to spread: the middle, never a divide by zero
    assert all(p == [.5, .5] for p in same)


# ---- a live answer ---------------------------------------------------------------------------------------------

@pytest.fixture
def model(monkeypatch):
    """llm.chat, stubbed: it records each request and answers at once."""
    calls = []

    def chat(messages, **kw):
        calls.append(messages)
        return {"content": " From [1]: 30 days. ", "model": "test-model", "latency_ms": 12, "input_tokens": 90, "output_tokens": 9}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


def test_a_live_answer_builds_its_prompt_from_the_help_center_not_from_the_page(model):
    cut = rag_sim.cut_of("heading")
    r = client.post("/api/tools/rag/answer", json={"q": "  how long to send it back  ", "k": 3, "cut": "heading", "ids": [4, 9]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["answer"] == "From [1]: 30 days." and body["model"] == "test-model" and body["left"] is None
    system, user = (m["content"] for m in model[0])
    assert system == rag_sim.RULES_ON and user.endswith("\n\nQuestion: how long to send it back")
    assert cut["chunks"][4]["text"] in user and cut["chunks"][9]["text"] in user
    assert body["prompt_chars"] == len(system) + len(user)


def test_pasted_chunks_go_in_as_sent_and_no_search_sends_only_the_question(model):
    r = client.post("/api/tools/rag/answer", json={"q": "what colour?", "k": 2, "rule": False,
                                                   "parts": [{"label": "Your text › 1", "text": "The door is blue."}]})
    assert r.status_code == 200
    assert model[-1][1]["content"] == "Help articles:\n\n[1] Your text › 1\nThe door is blue.\n\nQuestion: what colour?"
    assert model[-1][0]["content"] == rag_sim.RULES_OFF
    assert client.post("/api/tools/rag/answer", json={"q": "hi", "k": 0, "cut": "heading", "ids": []}).status_code == 200
    assert [m["content"] for m in model[-1]] == [rag_sim.NO_SEARCH, "hi"]


@pytest.mark.parametrize("body, code", [
    ({"q": "   ", "cut": "heading", "ids": [1]}, 400),                    # blank question
    ({"q": "x", "cut": "nope", "ids": [1]}, 400),                         # unknown cut
    ({"q": "x", "k": 2, "cut": "heading", "ids": [1, 2, 3]}, 400),       # more chunks than top-k
    ({"q": "x", "cut": "heading", "ids": [1, 1]}, 400),                   # the same chunk twice
    ({"q": "x", "cut": "heading", "ids": [99999]}, 400),                  # no such chunk
    ({"q": "x", "k": 1, "parts": [{"label": "a", "text": "b"}] * 2}, 400),  # more pasted chunks than top-k
    ({"q": "x" * (rag_sim.MAX_Q + 1), "cut": "heading", "ids": [1]}, 422),
    ({"q": "x", "k": rag_sim.MAX_K + 1, "cut": "heading", "ids": [1]}, 422),
    ({"q": "x", "k": 1, "parts": [{"label": "a", "text": "b" * (rag_sim.MAX_PART + 1)}]}, 422),
    ({"q": "x", "k": 1, "parts": [{"label": "a" * 161, "text": "b"}]}, 422),
])
def test_an_answer_request_out_of_bounds_never_reaches_the_model(model, body, code):
    assert client.post("/api/tools/rag/answer", json=body).status_code == code
    assert model == []


def test_a_model_failure_is_a_502_and_the_status_says_the_laptop_has_no_cap(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("down")
    monkeypatch.setattr(llm, "chat", boom)
    r = client.post("/api/tools/rag/answer", json={"q": "x", "cut": "heading", "ids": [1]})
    assert r.status_code == 502 and "didn't count" in r.json()["detail"]
    s = client.get("/api/tools/rag").json()
    assert s["hosted"] is False and s["left"] is None and s["per_day"] == guardrails.RAG_RUNS_DAY


# ---- the hosted site's caps ------------------------------------------------------------------------------------

@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "ROOT", tmp_path)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "USAGE", tmp_path / "usage.json")
    monkeypatch.setattr(hosted, "BUDGET", guardrails.Budget())
    monkeypatch.setattr(hosted, "_rag", {"day": "", "visitor": {}, "ip": {}})
    monkeypatch.setattr(hosted, "_rag_embeds", {})
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    return tmp_path


ASK = {"q": "how long to send it back", "cut": "heading", "ids": [1]}


def test_hosted_a_visitor_gets_ten_live_answers_a_day_then_a_429_that_says_why(site, model):
    c = TestClient(server.app)
    assert c.get("/api/tools/rag").json()["left"] == guardrails.RAG_RUNS_DAY
    lefts = [c.post("/api/tools/rag/answer", json=ASK).json()["left"] for _ in range(guardrails.RAG_RUNS_DAY)]
    assert lefts == list(range(guardrails.RAG_RUNS_DAY - 1, -1, -1))
    r = c.post("/api/tools/rag/answer", json=ASK)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["rag"]
    assert len(model) == guardrails.RAG_RUNS_DAY
    assert TestClient(server.app).get("/api/tools/rag").json()["left"] == guardrails.RAG_RUNS_DAY  # someone else: a fresh ten


def test_hosted_one_address_gets_forty_however_many_cookies_it_clears(site, model):
    done = 0
    while done < guardrails.RAG_RUNS_IP_DAY:
        c = TestClient(server.app)  # a new cookie: a new visitor, on the same address
        for _ in range(min(guardrails.RAG_RUNS_DAY, guardrails.RAG_RUNS_IP_DAY - done)):
            assert c.post("/api/tools/rag/answer", json=ASK).status_code == 200
            done += 1
    r = TestClient(server.app).post("/api/tools/rag/answer", json=ASK)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["rag_ip"]


def test_hosted_a_failed_answer_gives_the_run_back(site, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("down")
    monkeypatch.setattr(llm, "chat", boom)
    c = TestClient(server.app)
    assert c.post("/api/tools/rag/answer", json=ASK).status_code == 502
    assert c.get("/api/tools/rag").json()["left"] == guardrails.RAG_RUNS_DAY


def test_hosted_a_bad_request_costs_no_run(site, model):
    c = TestClient(server.app)
    assert c.post("/api/tools/rag/answer", json={**ASK, "ids": [99999]}).status_code == 400
    assert c.get("/api/tools/rag").json()["left"] == guardrails.RAG_RUNS_DAY


def test_the_counts_start_again_each_day(site, monkeypatch):
    token = hosted.CURRENT.set(hosted.Visitor("f" * 16, "9.9.9.9", hosted.VISITORS / ("f" * 16)))
    try:
        monkeypatch.setattr(hosted, "_day", lambda: "2026-12-16")
        for _ in range(guardrails.RAG_RUNS_DAY):
            hosted.rag_run()
        assert hosted.rag_runs_left() == 0
        with pytest.raises(hosted.OverLimit):
            hosted.rag_run()
        monkeypatch.setattr(hosted, "_day", lambda: "2026-12-17")
        assert hosted.rag_runs_left() == guardrails.RAG_RUNS_DAY
    finally:
        hosted.CURRENT.reset(token)


# ---- embeddings ------------------------------------------------------------------------------------------------

@pytest.fixture
def embeds(monkeypatch):
    """The embedding model, stubbed: a fixed unit vector per text, so nothing downloads."""
    seen = []

    def fake(texts):
        seen.append(list(texts))
        out = []
        for t in texts:
            h = hashlib.sha256(t.encode("utf-8")).digest()
            v = [b - 128 for b in h[:8]]
            n = sum(x * x for x in v) ** .5 or 1
            out.append([x / n for x in v])
        return out
    monkeypatch.setattr(vectors, "available", lambda: True)
    monkeypatch.setattr(vectors, "embed", fake)
    monkeypatch.setattr(rag_sim, "_cut_vectors", {})
    monkeypatch.setattr(rag_sim, "_pasted", type(rag_sim._pasted)())
    return seen


def test_a_typed_question_gets_a_similarity_for_every_chunk_of_its_cut(embeds):
    r = client.post("/api/tools/rag/embed", json={"q": "my pan went rusty", "cut": "40-25"})
    assert r.status_code == 200 and r.json()["live"] is True
    sim = r.json()["sim"]
    assert len(sim) == len(rag_sim.cut_of("40-25")["chunks"]) and all(-1 <= s <= 1 for s in sim)
    client.post("/api/tools/rag/embed", json={"q": "another one", "cut": "40-25"})
    assert sum(len(t) > 1 for t in embeds) == 1  # the cut's chunks embed once; later questions embed only themselves


def test_pasted_text_gets_a_map_and_embeds_once(embeds):
    pytest.importorskip("numpy")
    texts = ["Returns take 30 days.", "Shipping is free over $50.", "Kettles have a 2 year warranty."]
    r = client.post("/api/tools/rag/embed", json={"texts": texts}).json()
    assert r["live"] is True and len(r["xy"]) == 3 and "sim" not in r
    r = client.post("/api/tools/rag/embed", json={"q": "how long to return", "texts": texts}).json()
    assert len(r["sim"]) == 3
    assert [t for t in embeds if len(t) == 3] == [texts]  # the same text again: no second embedding


def test_embedding_refuses_too_much_text_or_nothing_to_embed(embeds):
    big = ["x" * 1000] * (rag_sim.MAX_TEXT_CHARS // 1000 + 1)
    assert client.post("/api/tools/rag/embed", json={"texts": big}).status_code == 413
    assert client.post("/api/tools/rag/embed", json={"texts": ["a"] * (rag_sim.MAX_TEXTS + 1)}).status_code == 422
    assert client.post("/api/tools/rag/embed", json={"q": "x", "cut": "nope"}).status_code == 400
    assert client.post("/api/tools/rag/embed", json={"q": "  ", "cut": "heading"}).status_code == 400
    assert embeds == []


def test_without_the_embedding_model_the_page_is_told_to_use_keywords(monkeypatch):
    monkeypatch.setattr(vectors, "available", lambda: False)
    assert client.post("/api/tools/rag/embed", json={"q": "x", "cut": "heading"}).json() == {"live": False}
    assert client.get("/api/tools/rag").json()["embed"] is False


def test_hosted_embeddings_are_capped_per_visitor(site, embeds):
    c = TestClient(server.app)
    for _ in range(guardrails.RAG_EMBEDS):
        assert c.post("/api/tools/rag/embed", json={"q": "x", "cut": "heading"}).status_code == 200
    r = c.post("/api/tools/rag/embed", json={"q": "x", "cut": "heading"})
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["embeds"]


def test_on_the_hosted_site_the_provider_embeds_a_typed_question(monkeypatch):
    # the small model isn't installed there; before 2026-12-29 a typed question got keyword search alone
    seen = []

    class Client:
        class embeddings:
            @staticmethod
            def create(model, input, dimensions):
                seen.append((model, len(input), dimensions))
                return type("R", (), {"data": [type("D", (), {"index": i, "embedding": [3.0, 4.0]}) for i in range(len(input))]})
    monkeypatch.setattr(vectors, "available", lambda: False)
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(llm, "client", lambda: Client)
    monkeypatch.setattr(rag_sim, "_cut_vectors", {})
    monkeypatch.delenv("RAG_EMBED_MODEL", raising=False)
    assert rag_sim.can_embed() and rag_sim._embed(["a", "b"]) == [[.6, .8]] * 2  # at length 1, so the dot product is the cosine
    monkeypatch.setenv("RAG_EMBED_MODEL", "some/other-model")
    rag_sim._embed(["a"])
    assert seen == [(rag_sim.API_MODEL, 2, 384), ("some/other-model", 1, 384)]


# ---- access control: who's asking ------------------------------------------------------------------------------

def test_only_jordan_searches_the_private_article(embeds):
    for cut in rag_sim.data()["cuts"]:
        mine, all_ = rag_sim.pool(cut["id"]), rag_sim.pool(cut["id"], "jordan")
        assert len(all_) > len(mine) == len(cut["chunks"]) and all(c["a"] < len(rag_sim.data()["articles"]) for c in mine)
    n = [len(client.post("/api/tools/rag/embed", json={"q": "discount", "cut": "heading", "who": w}).json()["sim"]) for w in rag_sim.WHO]
    assert n == [len(rag_sim.pool("heading")), len(rag_sim.pool("heading", "jordan"))]


def test_a_private_chunk_is_refused_for_riley_even_when_a_request_names_it(model):
    first = len(rag_sim.pool("heading"))  # the private article's first chunk
    ask = {"q": "What discount do business accounts get?", "k": 1, "rule": True, "cut": "heading", "ids": [first]}
    assert client.post("/api/tools/rag/answer", json=ask).status_code == 400
    assert client.post("/api/tools/rag/rerank", json={k: ask[k] for k in ("q", "cut", "ids")}).status_code == 400
    assert client.post("/api/tools/rag/answer", json={**ask, "who": "jordan"}).status_code == 200


def test_the_recorded_answers_keep_the_private_discount_from_riley():
    q, n = 8, len(rag_sim.pool("heading"))
    for sig, (text, _) in rag_sim.answers()["answers"].items():
        qi, cut, *rest = sig.split("|")
        if int(qi) != q or cut == "none":
            continue
        private = any(int(i) >= len(rag_sim.pool(cut)) for i in rest[0].split(",") if i)
        assert private or not re.search(r"\b(15|20)\s?%", text), (sig, text)
    top = rag_sim.ranked(q, "heading", "hybrid", "jordan")[:3]
    assert n + rag_sim.data()["private"]["gold"][str(q)][0] in top


# ---- reranking ---------------------------------------------------------------------------------------------------

def test_reranking_moves_the_right_chunk_from_twelfth_to_first():
    ids, picks = rag_sim.ranked(9, "heading", "hybrid"), rag_sim.answers()["picks"]["9|heading|hybrid"]
    gold = rag_sim.data()["gold"][9][0]
    assert ids.index(gold) == 11 and rag_sim.reranked(ids, picks)[0] == gold
    assert "ranks #12" in JS and sorted(rag_sim.reranked(ids, picks)) == sorted(ids)


def test_a_live_reranking_names_places_in_the_list_sent_and_counts_as_a_run(site, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: {"content": "3, 1, 99, 3, 2", "latency_ms": 5, "input_tokens": 9})
    c = TestClient(server.app)
    r = c.post("/api/tools/rag/rerank", json={"q": "is my pan ruined", "cut": "heading", "ids": [7, 8, 9, 10]})
    assert r.status_code == 200 and r.json()["picks"] == [2, 0, 1]  # a number that isn't in the list, or said twice, is dropped
    assert r.json()["left"] == guardrails.RAG_RUNS_DAY - 1
    assert c.post("/api/tools/rag/rerank", json={"q": "x", "cut": "heading", "ids": []}).status_code == 400
    assert c.get("/api/tools/rag").json()["left"] == guardrails.RAG_RUNS_DAY - 1


def test_the_browser_needs_two_live_runs_before_it_reranks_your_own_question():
    assert "status.hosted && status.left < 2" in JS and rag_sim.RERANK_KEEP == 3 and "puts the 3 that answer it first" in JS


# ---- the 68 search evals ---------------------------------------------------------------------------------------

def test_the_evals_give_the_counts_the_video_shows():
    ev = json.loads((rag_sim.TOOLS / "rag_evals.json").read_text(encoding="utf-8"))
    lists = rag_sim.eval_lists(ev, "heading")
    found = lambda rows: sum(bool(set(g) & set(l[:3])) for g, l in zip(ev["gold"], rows))  # noqa: E731
    assert len(ev["questions"]) == 68 and {m: found(l) for m, l in lists.items()} == {"keyword": 34, "meaning": 57, "hybrid": 54}
    assert found([rag_sim.reranked(l, p) for l, p in zip(lists["hybrid"], ev["picks"]["hybrid"])]) == 66


def test_a_tie_in_hybrid_keeps_the_keyword_list_first_here_and_in_the_browser():
    assert rag_sim.fuse([5, 9], [9, 5]) == [5, 9]  # the same two places each way round: the sums are equal
    assert "return [...f].map(([i, s]) => [s, i]).sort((a, b) => b[0] - a[0]);" in JS
