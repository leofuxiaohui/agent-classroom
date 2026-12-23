"""Unit 8 (Tracing) reviewed against Units 0 to 7 (UAT.md row 363): one view per idea, the same pills everywhere,
and each Takeaway about what its Try it showed."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE = (ROOT / "web" / "learn" / "trace.html").read_text(encoding="utf-8")
WF = (ROOT / "web" / "waterfall.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def step(sid):
    a = TRACE.index(f'{{ id: "{sid}",')
    b = TRACE.find("\n      { id: ", a + 1)
    return TRACE[a: b if b > 0 else TRACE.index("\n    quiz:")]


def note(sid):
    return re.search(r"note: `(.*?)`,\n", step(sid), re.S).group(1)


def test_an_error_span_gets_a_red_pill_on_every_waterfall():
    # The outage's error row had no tag at all, next to purple model and teal code pills.
    assert 'kind === "error" ? "wf-who err"' in WF and "pill, LABEL" in WF
    assert ".wf-who.err { background: #fee2e2; color: var(--bad); }" in CSS


def test_lesson_1_is_mayas_chat_a_tab_per_message_in_the_order_it_happened():
    # The Try it and the old "how it works" fold were two views of one chat: now it's the chat, a trace per message
    # (UAT row 371). A tab per message, then Maya's words, the trace, Penny's reply and one line of ids. It opens on
    # message 1, and the task is to open both.
    one = step("one")
    assert "Maya sent Penny ${M.length} messages, and each one made its own trace. Open both" in one
    assert "chat(el.querySelector(" in one and 'e.kind === "messages" && e.seen === e.total' in one
    c = TRACE[TRACE.index("function chat(el)"): TRACE.index("function rawSpan(el)")]
    assert 'class="rt-tab"' in c and "rt-turn" not in TRACE, "tabs, not cards"
    assert 'msg("Maya", t, `<div id="rt-w1"></div>`)' in c and c.index('class="rt-chat"') < c.index('class="rt-ids"'), "Maya, the trace, Penny, the ids"
    assert "t.conversation_id" in c and "t.trace_id" in c and "open(0, false)" in c
    assert '<a href="/traces?source=first_week#${esc(t.trace_id)}">' in c, "each message links its real trace"
    assert "rt-lead" not in TRACE and "it.”." not in TRACE
    assert "rt-kinds" not in TRACE and "rt-count" not in TRACE, "no counts line and no progress line: the rows wear their pills, the tabs a ✓"
    assert "-webkit-line-clamp: 2" in CSS[CSS.index(".rt-txt {"):]  # Penny's reply, cut to 2 lines


def test_lessons_1_and_2_read_a_chat_in_order_and_lesson_3_keeps_the_misread_yes():
    # w034's lines were written before the recording and don't answer Penny ("CP-1001" to a question she never asked,
    # then "Yes please" after the return had started), so the first lessons read w019: an order, then a yes, then the
    # return. Lesson 3 keeps w034, the return started without a yes, and its Read says it's another chat about the
    # same kettle, so the two aren't read as one (review 2026-12-03).
    import yaml
    conv = {c["id"]: c for c in yaml.safe_load((ROOT / "evals" / "first_week" / "conversations.yaml").read_text(encoding="utf-8"))}
    assert conv["w019"]["customer"] == "cust_maya" and len(conv["w019"]["turns"]) == 2
    assert '"w019", "w034"' in TRACE and "const M = C.w019.traces;" in TRACE and "t2 = T[1]" in TRACE
    c = TRACE[TRACE.index("function chat(el)"): TRACE.index("// ---- 1, for builders.")]
    assert "T[" not in c and "T." not in c, "the first two lessons read M (w019), not T (w034)"
    assert "Back to 19:26 that evening: Maya asked about the same kettle again, and Penny started the return before Maya said yes." in step("why")


def test_every_lesson_reads_a_message_the_way_lesson_1_does():
    # Lessons 2 to 4 (and the old 5) each drew a message their own way (a "Message 1" heading, a quote box, "Conversation w052",
    # two boxes side by side). Now one helper draws it: the customer's bubble by name, the trace, Penny's (UAT row 363).
    m = TRACE[TRACE.index("const msg = "): TRACE.index("\n", TRACE.index("const msg = ") + 200)]
    order = [m.index(x) for x in ('bub("user"', 'What happened inside Penny: the trace', 'rt-inside', 'bub("penny"')]
    assert order == sorted(order), "the customer, the trace, Penny"
    assert 'const WHO = { cust_maya: "Maya", cust_sam: "Sam", cust_jordan: "Jordan" };' in TRACE
    for fn, nxt in (("function calls(", "const SPAN_PY"), ("function why(", "const ENDS"), ("function ends(", "Lesson.start({")):
        body = TRACE[TRACE.index(fn): TRACE.index(nxt)]
        assert 'bub("user"' in body or "msg(" in body, fn
    for gone in ("rt-say", "ls-two", "Conversation ${id}", "What the customer saw", "(w059)"):
        assert gone not in TRACE, gone
    assert ".rt-bub.maya" not in CSS and ".rt-say" not in CSS
    # The chat is the course's shared bubble (G10): the customer right in violet, Penny left in gray, the name in the
    # bubble's label in normal case, not an uppercase column with the colors the other way round.
    assert '<div class="ls-bub ${side === "user" ? "c" : "p"}"><small class="rt-by">' in TRACE
    assert ".rt-by {" not in CSS and "#e0f2fe" not in CSS[CSS.index(".rt-bub"):CSS.index(".rt-bub") + 600]


def test_other_shapes_sets_each_trace_against_mayas_and_has_no_normal_tab():
    # Review 2026-12-03: the normal tab was Lesson 1's shape again, so it's gone; each tab now says how its shape
    # differs from Maya's. The card number joins as a shape (Keep secrets out repeated Unit 6, lesson 2, and is cut).
    e = TRACE[TRACE.index("const ENDS = {"): TRACE.index("function ends(")]
    assert [k for k in re.findall(r"^    (\w+): \[", e, re.M)] == ["outage", "safety", "card"]
    assert "w005" not in TRACE and '"A card number", "w059"' in e
    # Review 2026-12-06: it opens with no pick, so the reader's first press draws a shape (COURSE_SOP I6).
    assert 'go("outage", false);' not in TRACE and '"data-e", null)' in TRACE
    for k in ("outage", "safety", "card"):
        row = e[e.index(f"    {k}: ["):]
        row = row[: row.index("]],") + 3]
        assert row.count("`") == 4, f"{k}: 2 bullets"
        assert "Maya's traces" in row, f"{k}: set against Lesson 1's shape"
    assert 'link(6, "Unit 6, lesson 2", "secrets")' in e, "the card number links where redaction is taught"
    assert "Maya's traces have the usual shape" in step("ends") and "an outage, a safety stop and a card number" in step("ends")
    assert 'link(5, "Unit 5, lesson 6", "wrong")' in note("ends") and note("ends").count("${link(") == 1


def test_the_card_number_shows_what_was_typed_and_what_the_trace_holds_in_one_message():
    f = TRACE[TRACE.index("function ends("): TRACE.index("Lesson.start({")]
    assert '<p class="rt-kept"><small>What the trace holds</small>' in f and '<span class="rt-redacted">${m}</span>' in f
    assert 'k === "card" ? w.turns[0] : undefined' in f and 'k === "card" ? { open: 0 }' in f, "as typed, then redact_secrets open"
    assert ".rt-kept {" in CSS


def test_keep_secrets_out_is_gone_and_unit_8_has_five_lessons():
    # It was Unit 6, lesson 2's Try it again (the same redaction on a typed message): COURSE_SOP.md rule B6.
    assert re.findall(r'\{ id: "(\w+)", short:', TRACE) == ["what", "one", "time", "why", "ends"]
    assert "function secret(" not in TRACE and 'id="rt-f"' not in TRACE and "/api/learn/guard" not in TRACE
    assert "What must never go in a trace?" not in TRACE and "must never be stored" not in TRACE


def test_lesson_1s_rows_say_what_they_did_and_only_there():
    # "What does build mean?": in Lesson 1 each row but a tool's says in grey what it did (UAT row 371). The hint is
    # an option of waterfall.js that only chat() passes, so /traces and the later lessons keep the bare names.
    c = TRACE[TRACE.index("function chat(el)"): TRACE.index("function rawSpan(el)")]
    assert "rowHint: did(t)" in c and TRACE.count("rowHint") == 3, "chat() passes the hints, explore() hands them on"
    assert 'build: "puts the prompt together"' in TRACE and '"sends it all to the model"' in TRACE and '"sends the results back"' in TRACE
    assert "hint?.(s, i)" in WF and '<small class="wf-hint">' in WF
    assert ".wf-hint { display: block;" in CSS
    # "I thought call 1 asked for the eligibility check": the guardrail runs inside start_return, and its row and card say so.
    assert 'return_eligibility: "start_return checks the rules first"' in TRACE
    assert "Part of start_return: your code checks the return rules before it writes the return. The model didn't ask for this." in TRACE
    src = (ROOT / "agent" / "tools.py").read_text(encoding="utf-8")
    body = src[src.index("def start_return("):]
    assert body.index('"return_eligibility"') < body.index("returns.jsonl"), "the check runs inside start_return, before the write"


def test_lesson_1_says_why_a_tools_inputs_are_empty():
    # list_my_orders' Inputs read {} and looked broken. The tools with no inputs work on the signed-in customer, so
    # Lesson 1 says so under the {} (UAT row 371); the other lessons' cards don't.
    import ast
    src = (ROOT / "agent" / "tools.py").read_text(encoding="utf-8")
    bare = [c.args[0].value for c in ast.walk(ast.parse(src)) if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "_fn" and len(c.args) == 2]
    assert bare and all("signed-in customer" in src[src.index(f'_fn("{n}"'):].split("\n")[0] for n in bare), bare
    assert "none needed: your code knows who's signed in" in TRACE and 'explain && !Object.keys(s.arguments || {}).length' in TRACE
    assert "explain: true" in TRACE[TRACE.index("function chat(el)"):] and TRACE.count("explain: true") == 1
    assert ".rt-none { display: block;" in CSS


def test_lesson_1s_fold_quotes_span_from_agent_trace_py_as_it_is():
    py = re.search(r"const SPAN_PY = `(.*?)`;", TRACE, re.S).group(1)
    src = (ROOT / "agent" / "trace.py").read_text(encoding="utf-8")
    lines = [ln for ln in py.splitlines() if ln.strip()]
    assert len(lines) >= 4 and lines[0].startswith("def span(")
    body = src[src.index(lines[0].strip()):]
    for ln in lines:
        assert ln.strip() in body, f"agent/trace.py changed, update SPAN_PY in trace.html: {ln.strip()}"
    assert "rawSpan(el.querySelector(\"#rt-c\"))" in step("one")


def test_the_span_card_says_what_its_kind_is_and_drops_the_call_number():
    d = TRACE[TRACE.index("function detail(s, "): TRACE.index("// A waterfall you can click")]
    assert "${WHAT[s.kind]" in d and "Call number" not in d
    assert '" rt-five"' in d and ".rt-detail .ls-facts.rt-five { grid-template-columns: repeat(5, minmax(0, 1fr)); }" in CSS
    assert ".rt-detail .ls-facts { display: block; }" in CSS  # a list on a phone, one fact to a line


def test_the_waterfall_hint_is_said_once():
    assert 'hint = "", rowHint, explain = false } = {}' in TRACE and "Click the row you think decided it." not in TRACE
    assert "Click the span that <b>made the decision</b>" not in TRACE


def test_lesson_2_is_one_call_by_call_view_about_time_only():
    # Review 2026-12-03: tokens growing with the chat is Unit 2 lesson 1 and Unit 5 lessons 2 and 5 already, so
    # Lesson 2 is about time only, and its Note says tokens in one line with a link back.
    t = step("time")
    assert "lab: {" in t and "lab: [" not in t, "one Try it, not two"
    assert "Where did the time go: the model calls or your code?" in t and "Why it's slow" in t
    assert "function time(" not in TRACE and "function numbers(" not in TRACE
    assert "mn-scroll" not in TRACE and "Outcome</th>" not in TRACE and "version_note" not in TRACE
    assert '[["model", "The model calls"], ["code", "Your code: tools and guardrails"]]' in TRACE
    c = TRACE[TRACE.index("function calls("): TRACE.index("const SPAN_PY")]
    assert "input_tokens" not in c and "Tokens sent" not in c and 'bar("k"' not in c, "no tokens column"
    assert "The whole chat: ${sec(total)}.</b> Model calls ${ms(model)} · everything else ${ms(total - model)}" in c
    assert "Each model call took ${sec(fast)} to ${sec(top)}. The tools and guardrails took ${ms(tool)} at most." in c
    assert ".rt-calls { display: grid; grid-template-columns: auto minmax(0, 1fr);" in CSS and ".rt-v .k" not in CSS
    body = re.search(r"body: \(\) => `(.*?)`,", t, re.S).group(1)
    assert "waterfall" not in body and "outcome" not in body and "token" not in body, "the Read asks about time"
    assert 'link(5, "Unit 5, lesson 4", "context")' in note("time"), "what each call sends again is What she reads (row 449)"


def test_lesson_1s_note_names_the_standard():
    one = note("one")
    assert "<b>OpenTelemetry</b>" in one and one.count("<a ") == 1 and one.count("<li>") == 2


def test_the_old_lesson_8_css_is_gone():
    for gone in (".rt-lead", ".rt-kind {", ".rt-legend", ".rt-dot", ".rt-same"):
        assert gone not in CSS, gone


def test_the_outage_is_a_plain_question_and_tokens_are_glossed():
    # Review 2026-12-02: the outage was Sam's "My manager said it's fine", which reads like a push on the rules and
    # pulls the eye off the outage. Maya's "Do you sell a dutch oven?" (w053) is the same shape with nothing else in it.
    assert 'outage: ["Outage", "w053", 0,' in TRACE and "w052" not in TRACE
    # "tokens" is glossed where Unit 8 first says it in words (COURSE_SOP.md rule C3): Lesson 2's Note now.
    assert "<b>tokens</b> (pieces of words)" in note("time")


def test_each_final_check_miss_points_to_the_lesson_that_teaches_it():
    # Word overlap sent the safety question to Lesson 1 and the wrong-tool one to Lesson 2: pinned with `from:`.
    quiz = TRACE[TRACE.index("\n    quiz:"):]
    assert re.search(r'twice as fast overnight[^\n]*\n.*?\n.*?a customer can feel\.", from: "time" \},', quiz)
    # Unit review 2026-12-16: Q3 was the outage card and Q4 Maya's message 1, both from the unit's own Try its (B3).
    assert re.search(r'ends with a max_steps guardrail span[^\n]*\n.*?\n.*?sent the fallback\.", from: "ends" \},', quiz)
    assert re.search(r'context, a model call, lookup_order, a model call, search_help_center[^\n]*\n.*?\n.*?writes the reply\.", from: "one" \},', quiz)
    # Review of Units 0 to 15 (2026-12-07): the wrong-price question asked where the cause is, as the tool-pick one
    # does, and the lesson's own Note names a wrong price. One "where is the cause" stays (D7).
    assert "wrong price for a pan" not in quiz
    assert re.search(r'dishwasher safe[^\n]*\n.*?\n.*?not what the model knew\.", from: "why" \},', quiz)


def test_no_check_reuses_a_try_its_case():
    # COURSE_SOP.md rule B3, review 2026-12-03: Q2 asked about Maya's tokens (Lesson 2's Try it), Q3 the safety trace
    # (Lesson 4's tab), Q4 the start_return span (Lesson 3's), and Lesson 4's own check the outage tab.
    quiz = TRACE[TRACE.index("\n    quiz:"):]
    for gone in ("M.at(-1).input", "one guardrail span called safety", "You find the span that asked for start_return"):
        assert gone not in quiz, gone
    assert "A trace has an error span and no model call" not in TRACE
