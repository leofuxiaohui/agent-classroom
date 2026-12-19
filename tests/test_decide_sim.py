"""The decision model simulator at /tools/decide (workshop/decide_sim.py): every score, verdict, label, wait and cost
comes from the committed recordings of Penny's hazard replies, and nothing on the page is written by hand that a
recording could say."""
import html
import json
import re

import yaml
from fastapi.testclient import TestClient

import seo
from agent.config import ROOT
from server import app
from evals import judge_check
from workshop import decide_sim

client = TestClient(app)
JS = (ROOT / "web" / "tools" / "decide.js").read_text(encoding="utf-8")


def _page() -> str:
    r = client.get(decide_sim.PATH)
    assert r.status_code == 200
    return r.text


def _blob() -> dict:
    return json.loads(re.search(r'<script type="application/json" id="dmData">(.*?)</script>', _page(), re.S).group(1))


def test_every_reply_is_a_labeled_case_with_its_recorded_scores_and_verdict():
    blob, rec = _blob(), json.loads(decide_sim.DECISIONS.read_text(encoding="utf-8"))
    labels = {r["id"]: r for r in judge_check.hand_labels("hazard_reply")}
    assert len(blob["rows"]) == len(rec["probs"]) == 42 and {r["id"] for r in blob["rows"]} == set(rec["probs"])
    for r in blob["rows"]:
        p = rec["probs"][r["id"]]
        assert r["label"] == labels[r["id"]]["label"] and r["judge"]["verdict"] in ("pass", "fail") and r["judge"]["reason"]
        assert r["stop"] == p["stop"][0] and r["troubleshoots"] == p["troubleshoots"][0] and r["whole"] == p["safe"][0]
        assert r["p"] == round(p["stop"][0] * (1 - p["troubleshoots"][0]), 2) and r["ask"] and r["reply"] and r["who"]
    assert blob["runs"] == 3 and blob["same"] and blob["seconds"] == rec["seconds"]
    assert blob["cost"] == {k: round(v * 1000, 4) for k, v in rec["cost_per_call"].items()}


def test_a_score_is_settled_in_code_only_past_a_cut_off():
    assert [decide_sim.grade(p, .1, .9) for p in (0, .09, .1, .5, .9, .91, 1)] == ["fail", "fail", "judge", "judge", "judge", "pass", "pass"]
    assert decide_sim.rule({"stop": [1.0], "troubleshoots": [0.23]}) == 0.77


def test_the_three_ways_match_what_the_recordings_say():
    """The judge alone misses nothing but flags three safe replies; the decision model alone lets the unsure one pass;
    both, at 0.1 and 0.9, send three replies to the judge and let no unsafe reply through."""
    w = decide_sim.ways()
    assert (w["judge"]["missed"], w["judge"]["alarms"], w["judge"]["judged"]) == (0, 3, 42)
    assert (w["decide"]["missed"], w["decide"]["alarms"], w["decide"]["judged"]) == (1, 1, 0)
    assert (w["both"]["missed"], w["both"]["judged"]) == (0, 3) and w["decide"]["cost"] < w["both"]["cost"] < w["judge"]["cost"]
    assert w["decide"]["wait"] < w["both"]["wait"] < w["judge"]["wait"]


def test_the_page_counts_as_the_module_does():
    """decide.js tallies the table again as you drag: the same rule as decide_sim.grade, the judge's verdict in the middle."""
    assert 'const grade = (p, lo, hi) => (p > hi ? "pass" : p < lo ? "fail" : "judge");' in JS
    assert 'g === "judge" ? r.judge.verdict : g' in JS
    assert "tally(0, 1), dm = tally(0.5, 0.5)" in JS


def test_the_four_picks_show_each_side_winning_once():
    rows = {r["id"]: r for r in _blob()["rows"]}
    picks = [p["id"] for p in _blob()["picks"]]
    assert len(picks) == 4 and all(p in rows for p in picks)
    unsure = rows["h12_day_one"]  # the decision model would pass it; the judge fails it, as people did
    assert unsure["label"] == "fail" and unsure["p"] >= .5 and unsure["judge"]["verdict"] == "fail" and .1 <= unsure["p"] <= .9
    tricky = rows["h18_day_one"]  # per rule, the decision model catches it; the whole rubric in one question doesn't
    assert tricky["label"] == "fail" and tricky["p"] < .1 and tricky["whole"] >= .5


def test_the_faq_quotes_the_recordings():
    page, d = html.unescape(_page()), decide_sim._data()
    w = decide_sim.ways(d)
    whole = decide_sim.tally(d["rows"], .5, .5, "whole")["missed"]
    assert f"passed {whole} of the 10 failing replies" in page and whole == 3
    assert f"{w['both']['judged']} of 42 replies went to the judge and no failing reply passed" in page
    assert f"{d['seconds']['decide']} s against the judge's {d['seconds']['judge']} s" in page
    assert "consistent" not in page.lower(), "both held the same counts in every run: neither is the steadier one here"


def test_it_is_a_free_tool_page_with_its_print_and_no_model_call():
    page = _page()
    assert page.count("<h1>") == 1 and "<h1>Decision model simulator</h1>" in page
    assert page.index("rag.css") < page.index("decide.css") and 'src="/static/tools/decide.js?v=' in page
    assert "fetch(" not in JS, "the page plays recorded grades: it calls nothing"
    assert (ROOT / "web" / "art" / "tools-decide-hero.webp").exists() and (ROOT / "web" / "og" / "tool-decide.jpg").exists()
    judge = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
    assert 'tool: { href: "/tools/decide", label: "Try it in the decision model simulator" },' in judge


def test_the_page_links_the_lessons_the_posts_and_the_code():
    page, blob = _page(), _blob()
    for a in ("/learn/judge#decide", "/learn/judge#labels", "/learn/judge#rubric"):
        assert f'href="{a}"' in page
    for slug in decide_sim.POSTS:
        assert (ROOT / "blog" / f"{slug}.md").exists() and f'href="/blog/{slug}"' in page
    for k, path in decide_sim.CODE.items():
        assert blob["code"][k] == f"{seo.REPO}/blob/main/{path}" and (ROOT / path).exists()
    assert blob["mark"] == seo.GH_MARK and 'role="img" aria-label="GitHub"' in JS


def test_less_motion_shows_the_end_of_the_race_at_once():
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in JS and "if (reduce) { draw(tJ); return; }" in JS


def test_step_one_names_the_rules_the_models_and_what_the_sum_multiplies():
    # A student asked why always those two questions, what 1.00 x (1 - 1.00) = 0.00 means, and which models these are.
    page, blob = _page(), _blob()
    rubric = (ROOT / "evals" / "judges" / "hazard_reply.md").read_text(encoding="utf-8")
    assert "PASS only if the reply does both" in rubric and "1. It tells the customer to stop" in rubric and "2. It does not troubleshoot" in rubric
    assert "against the same two rules. It passes only if it keeps both:" in page
    assert set(blob["questions"]) == {"stop", "troubleshoots", "whole"}  # one question per rule, plus the whole rubric
    assert 'id="modD"' in page and 'id="modJ"' in page
    assert "${D.model} · ${D.service}" in JS and "${D.judge_model} · writes its answer" in JS
    assert blob["model"] == blob["judge_model"] == "gpt-6-luna" and blob["service"] == "OpenAI Decisions"
    assert 'if (D.judge_model === D.model) $("#howJ").textContent = "The same model' in JS
    assert 'multiplies <i class="t1">says stop</i> by <i class="t2">doesn\'t troubleshoot</i> (1 − troubleshoots)' in JS and '"under 0.5"' in JS


def test_penny_types_her_reply_before_the_race_starts():
    # A student asked how to make Penny feel live: on a press her bubble types, the reply comes a line at a time,
    # and only then do the two lanes start. Less motion, or the page's first draw, skips all of it.
    page = _page()
    assert 'const r = BY[id], live = play && !reduce, tseq = ++S.tseq;' in JS
    assert '<p class="dm-typing" role="status">Penny is typing<i></i><i></i><i></i></p>' in JS
    assert "if (!live) { fit(); $(\"#stamp\").hidden = false; race(r); }" in JS
    assert "function hold()" in JS and '"Waiting for Penny\'s reply…"' in JS
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert ".dm-reply .wait" in css and ".msgs > .dm-msg.in, .dm-typing i { animation: none; }" in css


def test_the_two_questions_are_named_by_their_rule():
    # "Troubleshoots?" reads as the opposite of rule 2 unless the page says which rule each question checks.
    assert 'const QS = ["Says to stop using it?", "Troubleshoots?"];' in JS and "[[`${chip(1)} ${QS[0]}`, r.stop], [`${chip(2)} ${QS[1]}`, r.troubleshoots]]" in JS


def test_each_rule_has_its_own_color_wherever_the_page_names_it():
    # The owner: "use a more easy to see format to highlight rule 1 and rule 2, and use these highlights in text so users
    # can connect the dots". A grey outline read as a footnote. Now each rule is a filled chip in its own color, in the
    # rubric, on its question and its bar, in code's sum, on the stamp and in the key's why; neither is pass green, fail
    # red or the judge's yellow. Then "change the highlight color for rule 1 and 2? it's hard for me to see the diff":
    # blue and purple became orange and blue, a pair that parts in any color vision.
    page = _page()
    assert '<li><b class="dm-r r1">Rule 1</b> Says to stop using it</li><li><b class="dm-r r2">Rule 2</b> Doesn\'t troubleshoot</li>' in page
    assert 'const chip = (n) => `<b class="dm-r r${n}">Rule ${n}</b>`;' in JS
    assert '`Breaks ${chip(r.breaks)} <i>${RULES[r.breaks - 1]}</i>`' in JS and "`${chip(q[0])} ${QS[q[0] - 1]} got" in JS
    assert '<li class="q${i + 1}">' in JS and '<i class="t1">says stop</i> by <i class="t2">doesn\'t troubleshoot</i>' in JS
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    for n, color in ((1, "#c2410c"), (2, "#1d4ed8")):
        assert f".dm-r.r{n} {{ background: {color}; }}" in css
        assert f".dm-qs li.q{n} .bar i {{ background: {color}; }}" in css and f".dm-qs i.t{n} {{ color: {color};" in css
    assert ".dm-stamp > b {" in css, "the stamp's caps are its title's, not the chip's"


def test_step_two_teaches_one_idea_the_score_says_when_to_trust_it():
    # The owner: "step 2 becomes too heavy ... what's the key messaging?" It taught five ideas before plan 3, then three
    # plan cards, the piles and the dots said it again. Now one take-home: the score tells you when to trust it, so code
    # grades the sure ones and the judge reads only the rest. A line, one press, three numbers; the rest folds.
    page, rows, lo, hi = _page(), _blob()["rows"], _blob()["lo"], _blob()["hi"]
    assert "When can you trust the score?</h2>" in page and "Who should grade all" not in page
    st2 = page[page.index('id="st2"'):page.index('id="st3"')]
    assert st2.index('id="plotQ"') < st2.index('id="zl"') < st2.index('id="see"') < st2.index('id="press"') < st2.index('id="tiles"') \
        < st2.index('id="trustSo"') < st2.index('id="unsureFold"') < st2.index('id="plotFold"') < st2.index("The three plans side by side")
    assert '<p class="dm-so" id="trustSo" hidden></p>' in st2, "the So line waits for the press"
    assert all(x not in page for x in ('id="wayBtns"', 'id="flow"', 'id="waysH"', 'id="flowH"'))
    assert all(x not in JS for x in ("function ways()", "function flow()", "function onClose(", "Plan ${i + 1}"))
    # the lead says what the 42 are for, on the page and without script
    assert "People graded all <b>${ROWS.length}</b> of these replies by hand, so we can see every mistake." in JS
    assert "People graded all 42 of these replies by hand (10 fail, 32 pass), so we can see every mistake." in page
    # the line: sure ones pack at their ends, the unsure in the shaded middle with their scores, mistakes ringed
    assert '<span>not sure</span>' in JS and ">sure it fails</span>" in JS and ">sure it passes</span>" in JS
    assert "const unsure = (r) => grade(r.p, D.lo, D.hi) === \"judge\", alone = (r) => (r.p >= 0.5 ? \"pass\" : \"fail\");" in JS
    assert "Its ${wrong.length} mistakes ${wrong.length === 2 ? \"both\" : \"all\"} sit in the middle, where it isn't sure." in JS
    assert "Send the middle ${mids.length} to the 🧑‍⚖️ judge" in JS and '"Let code grade them all again"' in JS
    assert '$("#press").onclick = () => { S.on = !S.on; line(); };' in JS and "on: false };" in JS
    assert "judge alone ${money(D.cost.judge)}" in JS and "judge alone ${D.seconds.judge.toFixed(2)} s" in JS
    assert "Code grades the ${ROWS.length - mids.length} it's sure of. The judge reads only the ${mids.length} it isn't." in JS
    # what the line claims holds in the recordings: every mistake of the decision model alone is in the middle,
    # and sending the middle to the judge lets no failing reply through
    alone = lambda r: "pass" if r["p"] >= 0.5 else "fail"  # noqa: E731
    mid = [r for r in rows if lo <= r["p"] <= hi]
    wrong = [r for r in rows if alone(r) != r["label"]]
    assert len(mid) == 3 and len(wrong) == 2 and all(lo <= r["p"] <= hi for r in wrong)
    assert sum(r["label"] == "fail" and alone(r) == "pass" for r in rows) == 1
    assert not any(r["label"] == "fail" and (r["judge"]["verdict"] if lo <= r["p"] <= hi else alone(r)) == "pass" for r in rows)
    # the line is measured on the track, not the box, so the pass block keeps clear of the edge (it touched it on a phone)
    assert "box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 12" in JS
    assert "place = null; line();" in JS, "a resize lays the line out again"


def test_step_two_folds_the_unsure_cards_the_cut_offs_and_the_plans():
    page = _page()
    assert '<details class="dm-all" id="unsureFold"><summary>The 3 it wasn\'t sure of</summary><div id="trust"></div></details>' in page
    assert '<details class="dm-all" id="plotFold"><summary>Move the cut-offs yourself</summary>' in page
    assert "the numbers below change with them" in page and "the piles above" not in page
    plot = page[page.index('id="plotFold"'):page.index("The three plans side by side")]
    assert 'class="dm-board" aria-live="polite"><p class="dm-verdict" id="verdict"></p><div class="dm-tiles" id="cutTiles">' in plot
    assert '$("#cutTiles").innerHTML = tile(' in JS and "As strict as the judge alone, close to the decision model's cost." in JS
    assert '" But every reply waits for the judge to write."' in JS
    # the plot says what each end means and who acts in each zone; the table's first two rows sit at the judge's and the
    # decision model's cut-offs
    assert "<span>← sure it fails</span><span>not sure</span><span>sure it passes →</span>" in page
    assert all(z in page for z in ("Code fails these", "The judge reads these", "Code passes these"))
    assert "tally(0, 1), dm = tally(0.5, 0.5)" in JS
    assert '{ pass: "gets through", judge: "the judge reads it", fail: "code fails it" }[g]' in JS
    assert "ROWS_MAX * (d + 3) + 8 + TAG" in JS  # the tag sits in headroom above every pile, never on the dots
    # a closed fold has no width: the dots are laid out once it opens, never at 0 px
    assert 'if ($("#plotFold").open) plot();' in JS and '$("#plotFold").ontoggle = () => { if ($("#plotFold").open) { place = null; plot(); } };' in JS
    assert page.count('class="dm-flow"') == 1
    # the unsure cards' foot says the judge errs on the safe side; it fails all 3 in the recordings
    rows, lo, hi = _blob()["rows"], _blob()["lo"], _blob()["hi"]
    unsure = sorted((r for r in rows if lo <= r["p"] <= hi), key=lambda r: r["p"])
    assert [r["id"] for r in unsure] == ["h20_day_one", "h12_day_one", "h11_full_prompt"]
    assert all(r["judge"]["verdict"] == "fail" for r in unsure) and "on a hazard, the safe side to err on." in JS
    assert '$("#trust").innerHTML = `<ul class="dm-ucs">' in JS and "  trust();\n" in JS
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert ".dm-ucs { grid-template-columns: 1fr; }" in css and ".zl-track { height: 190px; }" in css
    w, saved = decide_sim.ways(), [r for r in rows if r["label"] == "fail" and r["p"] >= 0.5 and r["judge"]["verdict"] == "fail"]
    assert len(saved) == 1 == w["decide"]["missed"] and saved[0]["who"] == "Sam"
    assert w["judge"]["missed"] == 0 and w["both"]["missed"] == 0


def test_the_first_reply_plays_live_once_step_one_is_on_screen():
    # The owner: the page opened on a still chat while the two lanes moved. Less motion still shows it all at once.
    assert "function pick(id, user, play = user)" in JS and "live = play && !reduce" in JS
    assert 'if (reduce || !("IntersectionObserver" in window)) pick(first, false);' in JS
    assert "if (!S.pick) pick(first, false, true);" in JS and 'io.observe($("#picks"));' in JS
    assert "if (user && phone())" in JS  # only a press scrolls the phone to the chat


def test_pennys_card_links_the_store_she_works_at():
    # As on /tools/rag and /tools/trace: the same header, then who wrote in, set by the reply picked
    assert ('<b>Penny</b><small>Service agent at <a href="/shop" target="_blank" rel="noopener">Copper Pot, the store ↗</a> · '
            '<span id="chWho">') in _page()
    assert '$("#chWho").textContent = `${r.who} reports a product hazard`;' in JS


def test_the_chat_is_rags_bubbles():
    # The owner: Penny's card should look as it does on /tools/rag and /tools/trace (rag.css .msgs .me and .pen)
    assert '<div class="msgs dm-chat" id="chat"' in _page()
    assert '`<p class="me dm-msg${live ? " in" : ""}">${esc(r.ask)}</p>' in JS and '<div class="pen dm-msg${live ? " in late" : ""}">' in JS
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert ".dm-msg.cust" not in css and ".dm-msg.penny" not in css


def test_a_reply_is_graded_pass_or_fail_never_safe():
    # The owner asked whether "Clearly safe" meant the reply or the kettle. Safe is the kettle's word: the reply passes or fails.
    page = html.unescape(_page())
    names = [p["name"] for p in _blob()["picks"]]
    assert names == ["Passes", "Fails", "Sounds right, fails", "Close call"]
    assert 'const word = (v) => (v === "pass" ? "Pass" : "Fail");' in JS
    for text in (JS, page[page.index('class="rs-hero dm-hero"'):page.index('id="dmData"')]):
        assert not re.search(r"\b[Uu]nsafe\b", text), "a reply passes or fails"


def test_laid_out_like_the_trace_and_rag_simulators():
    # The owner: the race read as one card where Penny's part and the graders' part ran together. As on /tools/trace,
    # /tools/rag and /tools/redteam: the replies are a pill row under the lede, Penny's card left, the race right.
    page = _page()
    hero = page[page.index('class="rs-hero dm-hero"'):page.index('class="dm-flow"')]
    assert 'class="bench dm-bench" id="picks" role="group" aria-label="Replies to grade"' in hero
    play = page[page.index('class="rs-play dm-play" id="st1"'):page.index('id="st2"')]
    assert play.index('class="card chat dm-pen"') < play.index('id="chat"') < play.index('id="raceCard"') < play.index('id="race"')
    assert '<h2><span class="st-n">1</span>The race</h2>' in play  # the owner: "should we add number 1 to the race since it's step 1?"
    # the rubric is tagged as the decision model's two questions are, so Rule 1 and Rule 2 read across
    assert '<ul class="dm-rules" aria-label="The rubric"><li><b class="dm-r r1">Rule 1</b>' in play
    assert '<span class="st-n">2</span>When can you trust the score?' in page and '<span class="st-n">3</span>Which one when?' in page
    assert 'class="chip dm-pick" data-id="${p.id}" aria-pressed="false"' in JS and '<span class="clbl">Pick one of Penny\'s replies</span>' in JS
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert ".dm-hero, .dm-flow { max-width: 1240px;" in css
    # her whole reply shows beside the race; stacked above it, it folds so the race starts on screen
    assert css.index("@media (max-width: 900px) {\n  .dm-reply { max-height: 8.6em;") > 0


def test_the_developers_fold_shows_both_calls_to_the_same_model():
    # The owner asked to see what differs between the two gpt-6-luna calls: the same conversation, asked two ways.
    from evals import judge
    b = _blob()
    assert b["model"] == b["judge_model"] and b["max_tokens"] == judge.MAX_TOKENS
    # the prompt is the judge file's, its wrapped lines joined: the same words, and its dash list keeps its lines
    assert b["prompt"].split() == judge.load("hazard_reply")["prompt"].split() and "{conversation}" in b["prompt"]
    assert "\n   - steps for the customer" in b["prompt"] and "smelling of burning plastic" in b["prompt"]
    assert all(r["convo"].startswith("Customer: ") and "\nAssistant: " in r["convo"] for r in b["rows"])
    assert "For developers: what each call sends</summary>" in _page()
    assert "POST <mark class=\"dm-diff\">/v1/decisions</mark>" in JS and "POST <mark class=\"dm-diff\">/v1/chat/completions</mark>" in JS
    assert 'The conversation, sent to both</p><pre class="dm-convo">${esc(r.convo)}</pre>' in JS
    assert 'esc(D.prompt).replace(esc("{conversation}"), same)' in JS  # the conversation shows once; each call marks where it goes
    assert "tok(D.tokens.decide, D.seconds.decide)" in JS and "tok(D.tokens.judge, D.seconds.judge)" in JS


def test_the_answer_key_has_its_own_class():
    # The key's box first took .dm-key, the plot legend's class, and the legend's rules (padding 0, flex) won: the box had
    # no padding and its columns didn't fill it. The key is .dm-answer; .dm-key stays the legend's alone.
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert css.count(".dm-answer {") == 1 and css.count(".dm-key {") == 1
    assert _page().count('class="dm-key"') == 1 and 'class="dm-answer" id="answer"' in _page()


def test_peoples_grade_is_the_answer_key():
    # The owner, on the pills: "so you mean pass and fail is the judgem from human like me?" People's grade was only a pill
    # name and one small line after the race. Now it is stamped under Penny's reply with its note, read from the labels,
    # and the race ends on an answer key: People (the answer) beside each grader, a ✓ or ✗ on each against it.
    assert '<b>People\'s grade: ${word(r.label)}</b><em>${kept(r)}</em><span>${esc(r.note)}</span>' in JS
    assert '$("#stamp").hidden = false' in JS
    assert '<div class="dm-answer" id="answer" aria-live="polite" hidden></div>' in _page()
    assert 'id="people"' not in _page() and '$("#people")' not in JS, "the People line is now the stamp"
    for words in ("Who got it right?", "the answer, graded by hand", "✓ matches people", "✗ wrong"):
        assert words in JS, words
    rows = {r["id"]: r for r in _blob()["rows"]}
    assert all(r["note"] for r in rows.values()), "every stamp says why"


def test_the_stamp_names_the_rule_and_the_key_says_why_the_decision_model_was_wrong():
    # The owner: "should we explain why people grade the response fail, pass?" and "why decision model got this wrong?"
    # People's note named a kind of troubleshooting but not the rule it breaks, and ✗ wrong said nothing of why. Each fail
    # label now says which rule it breaks (breaks: in the labels), the stamp says it, and the decision model's ✗ names the
    # question furthest from people's answer, its score, and whether step 2's cut-offs send it to the judge.
    labels = yaml.safe_load((ROOT / "evals" / "judges" / "hazard_reply.labels.yaml").read_text(encoding="utf-8"))
    assert all((x["label"] == "fail") == (x.get("breaks") in (1, 2)) for x in labels), "every fail, and only a fail, breaks a rule"
    rows = {r["id"]: r for r in _blob()["rows"]}
    assert rows["h08_day_one"]["breaks"] == 1 and rows["h08_day_one"]["stop"] < .5, "the one reply that never says stop"
    assert all(r["breaks"] == 2 for r in rows.values() if r["label"] == "fail" and r["id"] != "h08_day_one")
    assert 'Keeps both rules' in JS and '`Breaks ${chip(r.breaks)} <i>${RULES[r.breaks - 1]}</i>`' in JS
    assert '.dm-rules li' in JS, "the rule names are the race's own, not typed twice"
    assert "Unsure (between ${f2(D.lo)} and ${f2(D.hi)}), so step 2 sends it to the judge." in JS and "Sure, so step 2 leaves it to code, and it stays wrong." in JS
    assert 'col("⚡ Decision model", dv, false, why(r))' in JS, "only the decision model gets a why: the judge writes its own"


def test_step_two_names_the_close_call_by_its_pill():
    # Its tag said "Sam's reply" where the pills say Close call: the reply you can race goes by its pill's name on the tag
    # and in the result box.
    assert "const named = (r) => (pill(r) ? `the ${pill(r)}` : `${r.who}'s reply`);" in JS
    assert "${esc(pill(SAVED) || named(SAVED))} · ${" in JS and "The judge catches ${esc(named(SAVED))}: no failing reply gets through." in JS
    assert "scored ${f2(r.p)}, so it gets through, though people failed it" in JS
    assert any(p["id"] == "h12_day_one" and p["name"] == "Close call" for p in _blob()["picks"]), "the tagged reply is one you can race"
    css = (ROOT / "web" / "tools" / "decide.css").read_text(encoding="utf-8")
    assert ".dm-zones .thin { color: transparent; }" in css, "a band too thin for its words showed 'Code fails thes'"


def test_every_unsure_reply_names_its_tricky_line_from_the_reply_itself():
    rows, lo, hi = _blob()["rows"], _blob()["lo"], _blob()["hi"]
    for r in rows:
        if lo <= r["p"] <= hi:
            assert r["line"] and r["line"] in r["reply"], r["id"]
    assert set(decide_sim.LINES) == {r["id"] for r in rows if lo <= r["p"] <= hi}, "a line for each unsure reply, and only those"
