"""Two lesson layouts that had to change for a phone or for the lesson spec (web/learn/lesson.js, top comment).

Unit 5 · Loop: the loop picture's words shrink to about 5px on a phone, so below 700px the same nodes show as a list,
top to bottom, and the walk-through lights them up the same way. Unit 1 · Lesson 1: the word game is an illustration
in the Read, and the real-model calls are its Try its.
No browser here: these read the files. UAT.md walks through them by hand.
Run: uv run pytest -q tests/test_loop_and_first_lesson.py
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
LOOP = (LEARN / "loop.html").read_text(encoding="utf-8")
PROMPT = (LEARN / "prompt.html").read_text(encoding="utf-8")
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|play|check|task|mins):|//)|\n {6}\},?|\Z)"  # a key, or a comment before one


def svg_nodes() -> list[str]:
    """The node ids the loop picture draws, from `const NODES = { ask: [...], ... }`."""
    block = re.search(r"const NODES = \{(.*?)\};", LOOP, re.S).group(1)
    return re.findall(r"(?:^|,)\s*(\w+): \[", block)


def list_markup() -> str:
    return re.search(r"const cycleList = \(on, who = WHO, bare = false\) => \{(.*?)\n  \};", LOOP, re.S).group(1)


def step(text: str, sid: str) -> str:
    block = text[text.index("\n    steps: ["):text.index("\n    quiz: [")]
    return next(s for s in re.split(r'\n {6}\{ id: "', block)[1:] if s.startswith(f'{sid}"'))


def field(src: str, name: str) -> str:
    m = re.search(rf"\n {{8}}{name}:(.*?){NEXT_KEY}", src, re.S)
    assert m, f"no {name}:"
    return m.group(1)


def step_ids(src):
    return re.findall(r'^      \{ id: "(\w+)", short:', src, re.M)


def test_the_loop_picture_has_its_four_nodes_and_tags_each_one():
    """Four nodes, so the picture says three things: the model only writes words, everything else is your code (the
    dashed box), and it goes round until the model replies. Running the tool and adding the result are one node."""
    assert svg_nodes() == ["ask", "check", "run", "answer"]
    svg = LOOP[LOOP.index("const cycle"):LOOP.index("const cycleList")]
    nodes = re.search(r"const NODES = \{(.*?)\};", LOOP, re.S).group(1)
    assert '"Ask the model", "model", 320, "it only writes words: a tool request, or a reply"' in nodes, "the model's box says what it writes"
    assert '"Run the tool, add the result", "code", 232, "then ask again, until it answers"' in nodes, "the tool's box says the loop goes round"
    assert re.findall(r'"(?:model|code|context)"', nodes) == ['"model"', '"code"', '"code"', '"code"'], "every box in the harness is the code colour"
    assert "until it answers</text>" not in svg and "or a reply</text>" not in svg, "no label floats on an arrow"
    assert "maxSteps" not in svg and "up to" not in svg, "no number on the picture: the limit is lesson 3's"
    # "yes" sits centred under its short arrow (268 to 302): end-anchored at 285 it ran into the Run node, which ends at
    # 266, and above the arrow it crowded node 2's number.
    assert '<text x="285" y="190" text-anchor="middle">yes</text>' in svg and '<text x="512" y="190" text-anchor="middle">no</text>' in svg
    # The turn starts at the customer and the reply goes back to them; each node has its number, 1 to 4, in NODES order.
    assert 'class="lp-start ${on === "start" ? "on" : ""}"' in svg and "${esc(who.name)} asks" in svg and '<path d="M600 40 L 558 40"/>' in svg
    assert 'class="lp-n"' in svg and "${i + 1}" in svg and 'id === "answer" ? `to ${who.name}`' in svg
    assert "const WHO = { name: \"Riley\", q: \"Where's my kettle?\" };" in LOOP
    assert 'data-node="${id}" transform=' in LOOP, "each node of the picture carries data-node, like the list's"


def test_on_a_phone_the_loop_is_a_list_with_every_node_of_the_picture():
    listed = re.findall(r'node\("(\w+)"', list_markup())
    assert sorted(listed) == sorted(svg_nodes()), "the list shows each node of the picture once"
    assert listed == ["ask", "check", "run", "answer"], "top to bottom: ask, the question, then yes (run) or no (reply)"
    assert 'data-node="${id}"' in list_markup() and '${id === on ? "on" : ""}' in list_markup(), "lit by the same `on`"
    assert "${cycleList(on, who, bare)}" in LOOP, "the picture and the list are drawn together, with the same customer"
    # The real labels, from the picture, and the branch as two boxes side by side.
    assert "NODES[id][2]" in list_markup() and "It only writes words" in list_markup() and "until it answers" in list_markup()
    assert '<div class="lp-start ${on === "start" ? "on" : ""}"><b>${esc(who.name)} asks</b>' in list_markup() and "Object.keys(NODES).indexOf(id) + 1" in list_markup()
    assert 'node("answer", `to ${esc(who.name)}`)' in list_markup(), "the reply goes back to whoever asked"
    assert list_markup().count('class="lp-way"') == 2 and ">Yes<" in list_markup() and ">No<" in list_markup()


def test_only_one_of_the_two_shows():
    style = re.search(r"<style>(.*?)</style>", LOOP, re.S).group(1)
    assert re.search(r"\.lp-list \{ display: none;", style), "a wide screen shows the picture only"
    assert re.search(r"@media \(max-width: 700px\) \{ \.lp-cycle \{ display: none; \} \.lp-list \{ display: grid; \} \}", style)
    assert ".lp-list .lp-node.on {" in style, "the node you're on is lit in the list too"


def test_unit_1_lesson_1_has_the_game_in_the_read_and_the_real_model_in_its_try_it():
    """Next word: the game in the Read, then one Try it, the real model carrying on a sentence. Its dice Try it (one
    question 5 times) was cut on 2026-12-07: lesson 2's A side asks one question 5 times already."""
    s = step(PROMPT, "next")
    body, lab = field(s, "body"), field(s, "lab")
    assert re.findall(r'kind: "([^"]+)", live: true', lab) == ["ask the model"], "one Try it, live"
    assert 'id="co"' in lab and 'id="dz"' not in PROMPT and "function dice(" not in PROMPT, "the dice are gone"
    assert 'id="gw"' in body and 'id="gw"' not in lab, "the word game is an illustration in the Read"
    assert '<figure class="gw-fig" id="gw"' in body
    assert 'guessGame(el.querySelector("#gw"))' in field(s, "mount"), "mount gets the whole lesson, Read included"
    assert ".gw-fig .gw {" in re.search(r"<style>(.*?)</style>", PROMPT, re.S).group(1), "no card of its own in the Read"


def test_the_harness_is_named_once_in_unit_5_and_means_one_thing_everywhere():
    """Unit 5 Lesson 1 names the harness (all your code around the model) and boxes it in the picture and the list,
    with the model outside. Other units point back to it, and the Agent page no longer uses "harness" for evals."""
    s = step(LOOP, "cycle")
    assert "<b>harness</b>" in field(s, "body") and "model plus a harness" in s
    svg = LOOP[LOOP.index("const cycle"):LOOP.index("const cycleList")]
    assert 'class="lp-hbox"' in svg and "HARNESS: YOUR CODE" in svg, "the picture boxes the code"
    assert 'class="lp-h"' in list_markup() and "Harness: your code" in list_markup(), "and so does the phone list"
    body = field(s, "body")
    assert "works in a loop until she can answer" in body and "The rest is your code" in body
    assert "only writes words" not in body, "the Read leaves the sort's answer to the Try it"
    assert body.rstrip().endswith("Who does each job: the model, or your code?</p>${cycle(\"\", WHO, true)}`,"), "the question matches the sort's buttons"
    # and the picture in the Read is bare: its "only writes words" label would answer the three Model jobs
    assert 'bare && id === "ask" ? "" : sub' in svg and 'node("ask", bare ? "" :' in list_markup()
    assert '${bare ? "" : ", which only writes words' in svg, "the picture's label for screen readers too"
    assert list_markup().index('node("ask"') < list_markup().index('class="lp-h"'), "the model sits outside the box"
    learn = LEARN
    for unit, words in [("tools", 'The <b>harness</b>, the code around it'), ("guardrails", "in the harness"), ("beyond", "A framework is a harness")]:
        assert words in (learn / f"{unit}.html").read_text(encoding="utf-8"), unit
    agent = (LEARN.parent / "agent.html").read_text(encoding="utf-8")
    assert "The harness builds them" in agent and "in their own harness" not in agent


def test_model_plus_harness_sorts_jobs_between_the_model_and_your_code():
    """Unit 5 Lesson 1's Try it sorts eight jobs: the model only ever writes words (a tool request, the choice to stop,
    the reply); everything else is the harness. The check asks who really changed the cart."""
    s = step(LOOP, "cycle")
    assert 'short: "🧩 Model + harness"' in s
    jobs = re.search(r"const JOBS = \[(.*?)\n  \];", LOOP, re.S).group(1)
    answers = re.findall(r"answer: ([01]), why:", jobs)
    assert len(answers) == 8 and answers.count("0") == 3, "three jobs are the model's, five are your code's"
    assert 'id="lp-jobs"' in field(s, "lab") and 'buckets: ["Model", "Harness"]' in field(s, "mount")
    assert "Sort all ${JOBS.length} correctly." in field(s, "task")
    # The jobs' own whys link where each was built; the Takeaway keeps one link, to what comes next
    assert field(s, "note").count("${link(") == 1 and 'link(6, "Unit 6, lesson 1", "pairs")' in field(s, "note")
    assert "Every job under <b>Harness</b> is your code" in field(s, "note")
    check = field(s, "check")
    opts = re.search(r"options: \[(.*?)\], answer: (\d)", check, re.S)
    options = re.findall(r'"([^"]+)"', opts.group(1))
    assert len(options) == 3 and options[int(opts.group(2))] == "Your code, as it builds the request"
    assert len(options[1]) < max(len(o) for o in options), "the right answer isn't the longest"
    assert "R.customer" not in jobs, "the walk-through's trace is Maya's, while the Read is about Riley: name nobody"


def test_unit_5_review_fixes():
    """The Unit 5 review (nine fixes): sending the reply is your code; lesson 2 runs at the shipped limit and compares
    questions; lesson 4 picks from five failures and names the outcomes; lesson 5 says when its call was
    recorded and keeps its Read short; the final check asks about outcomes, not the cache again."""
    svg = LOOP[LOOP.index("const cycle"):LOOP.index("const cycleList")]
    assert 'answer: [638, 172, "Send the reply", "code"' in LOOP and 'width="774"' in svg, "the reply sits inside the harness box"
    lst = list_markup()
    assert lst.index('class="lp-h"') < lst.index('node("answer"'), "and inside the phone list's box"
    assert "Answer the customer" not in LOOP
    # Lesson 2: no limit buttons (lesson 3 teaches the limit); the line compares the last run of another question.
    assert "lv-max" not in LOOP and "const limit = maxSteps;" in LOOP
    assert '"The difference:"' in LOOP and "Now run another question to compare." in LOOP
    walk = field(step(LOOP, "walk"), "lab")
    assert "R.customer.split" not in walk and "step through" not in walk, "the step-through of Unit 2's turn is cut (row 449)"
    # Lesson 4: five to pick from; the three bad tool requests share one.
    block = LOOP[LOOP.index("const WRONG = ["):LOOP.index("const custName")]
    tops = re.findall(r'top: "([^"]+)"', block)
    assert list(dict.fromkeys(tops)) == ["Model call fails", "Tool error", "Empty reply", "Bad tool request", "Keeps asking"]
    assert tops.count("Bad tool request") == 3 and 'id="wr-sub"' in LOOP
    # How turns end is part of lesson 4 now: its Note names the five outcomes, old links land on it. Its fold went in the
    # Units 0 to 15 review: lesson 1's fold has the loop and the frameworks link, and Unit 16 has the real code.
    assert step_ids(LOOP) == ["cycle", "calls", "walk", "context", "limit", "wrong"]  # row 518: what she reads follows calls per message
    assert "const ENDS" not in LOOP and 'moved: { ends: "wrong" }' in LOOP
    w = step(LOOP, "wrong")
    for word in ("answered", "handed_off", "safety_handoff", "max_steps", "llm_error"):
        assert f"<code>{word}</code>" in field(w, "note"), f"the Note names {word}"
        assert f"<code>{word}</code>" not in field(w, "body"), f"the Read gives away {word}"
    assert "<code>answered</code> or <code>handed_off</code> from the model" in field(w, "note")
    assert "builders:" not in w and "function source(" not in LOOP, "one fold for the loop, in lesson 1"
    assert "beyond#names" in step(LOOP, "cycle"), "the frameworks link moved to lesson 1's fold"
    assert "(L.moved || {})[x] || x" in (LEARN / "lesson.js").read_text(encoding="utf-8"), "the engine follows moved"
    # Lesson 5: the tools row dates the recording; the Read has no pills.
    ctx = step(LOOP, "context")
    assert "ls-tags" not in field(ctx, "body") and "Recorded when ${esc(bot)} had ${names.length} tools" in LOOP
    # The final check: an outcomes question, and no second cache question.
    quiz = LOOP[LOOP.index("quiz:"):]
    # Since 2026-12-16 the llm_error question is a new case: 30 turns end in it, where do you look (B3: "whose decision" was the Note's own line).
    assert "What does a prompt cache do" not in quiz and "Which two outcomes are the model's choice?" not in quiz
    q = re.search(r'Where do you look first\?", from: "wrong", options: \[(.*?)\], answer: (\d)', quiz, re.S)
    opts = re.findall(r'"([^"]+)"', q.group(1))
    assert opts[int(q.group(2))] == "The model service, or the network" and len(opts[int(q.group(2))]) < max(map(len, opts))
