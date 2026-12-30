"""COURSE_SOP F18, 2026-12-07 (UAT.md rows 480 to 486): the five bigger ideas of the e2e course review, as built.
A phone gets shorter Try-its, a second Try it waits for the first, one look for every on/off control, chunks that
alternate two greys, and no words under 13px on the units hub. The browser side is scripts/uat/course_big_ideas.py."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
ENGINE = (LEARN / "lesson.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def page(name):
    return (LEARN / name).read_text(encoding="utf-8")


def test_observe_runs_folds_the_rest_on_a_phone():
    """Row 480: Skills A/B listed 14 cases, about 3 screens on a phone. The changed cases go first and five show."""
    o = page("observe.html")
    assert "@media (max-width: 600px) { .ob-grid tr.ob-rest { display: none; } p.ob-more { display: block; }" in o
    assert ".sort((a, b) => changed(b) - changed(a)), SHOW = 5" in o
    assert "data-all>Show the other ${rows.length - SHOW} ▾" in o


def test_a_spans_fold_shows_on_a_laptop():
    """Row 372: `.ob-more { display: none; }` was written for the phone's Show the other button, and the span's fold
    (its rows past the fifth: parent, status) shares the class, so a laptop never showed it (found 2026-12-13)."""
    o = page("observe.html")
    assert '<details class="ls-peek ob-more"><summary>Show the other' in o
    hidden = re.findall(r"([^{}]*)\{[^{}]*display:\s*none[^{}]*\}", o.split("</style>")[0])
    assert not [s for s in hidden if re.search(r"(^|[\s,])\.ob-more\s*$", s.strip())], "only p.ob-more hides, never a bare .ob-more"
    assert "p.ob-more { display: none; }" in o


def test_find_the_worsts_lines_never_borrow_a_hidden_class():
    """Row 372: Find the worst counted its hidden rows in a p.ob-more, which lesson 1 hides on a laptop for its phone
    button, so no one saw that 194 turns sat below or that the columns sort (found 2026-12-16). Every p.ob-more holds
    that button; the table's lines have classes of their own."""
    o = page("observe.html")
    for p in re.findall(r'<p class="ob-more">(.{0,80})', o):
        assert p.startswith('<button type="button" class="ls-btn" data-all>'), p
    assert '<p class="ob-left">…and ${nf(r.length - SHOW_ROWS)} more' in o
    assert "in the order they came: press Duration or Tokens to sort" in o
    assert '${by === k ? (down ? "▼" : "▲") : "⇅"}' in o


def test_find_the_worst_shows_the_metadata_a_filter_reads():
    """Row 372: the Note says outcome and version ride in the root span's metadata; a turn opens on it, the top one at
    first, with the filter's label marked, so the lesson shows what the filter reads."""
    o = page("observe.html")
    assert "Its root span's metadata" in o and "return k === hl ? `<mark>${kv}</mark>` : kv;" in o
    assert "Press a turn to open the metadata its root span carries." in o
    assert "you'd open the turns one by one" not in o, "/traces sorts and filters too"


def test_send_it_live_says_what_off_and_hangs_mean():
    """Row 372: "off" and "hangs" read the same until a line under the picker tells them apart, and A and B say in plain
    words when the spans go (the owner couldn't follow A vs B or off vs hang, 2026-12-16)."""
    o = page("observe.html")
    assert '<p class="ob-why" aria-live="polite">${WHY[at](m, M)}</p>' in o
    for lead in ("<b>Up:</b>", "<b>Off:</b> nothing is listening", "<b>Hangs:</b> the tool takes the call and never answers"):
        assert lead in o, lead
    # A and B draw their steps in order: the send in A's line before the reply, on a branch under the reply in B's
    # (owner, 2026-12-16: "visualization is more easy to follow than words")
    assert '<div class="ob-flow line">${writes}${send("wait", `customer waits ${secs(m.inline)}`)}${to}${reply(m.inline)}</div>' in o
    assert '<div class="ob-flow">${writes}${reply(m.background)}<span class="ob-side">' in o and "while the customer reads" in o
    assert "ob-track" not in o and "Each bar is how long" not in o
    # the send is as long as its time, on one scale for A, B and every state (owner, 2026-12-16: "why scale don't change?")
    assert 'const send = (cls, note) => `<span class="ob-step ${cls}"${len(m.inline)}>' in o
    assert "container-type: inline-size" in o and "width: max(11em, calc(var(--s) * var(--k)))" in o
    assert "the turn only queues it</span>" not in o and "the turn waits for the send" not in o


def test_observability_names_phoenix_only_where_it_is_optional():
    """Row 372: the unit runs on the site's own receiver, so the Intro, the map, Send it live and every quick check say
    "tracing tool"; Phoenix stays in Trace export's optional address and fold, the builders' folds and tool lists (owner,
    2026-12-16: "we are not using Phoenix")."""
    o = page("observe.html")
    for gone in ("This unit sends them to Phoenix", "Phoenix takes", "What does Phoenix show", "Phoenix shows two turns",
                 "Phoenix was down", '"t": "Phoenix or Langfuse"', "Phoenix does the same on its Traces tab"):
        assert gone not in o, gone
    assert "a tracing tool built into this site, so you install nothing" in o


def test_traces_orders_by_the_worst_too():
    """Row 658: /traces' Order sorts by Slowest and Most tokens as well as by time."""
    t = (Path(__file__).resolve().parents[1] / "web" / "traces.html").read_text(encoding="utf-8")
    assert '<option value="slow">Slowest first</option><option value="tokens">Most tokens first</option>' in t
    assert "slow: (t) => t.duration_ms || 0, tokens: (t) => (t.input_tokens || 0) + (t.output_tokens || 0)" in t


def test_judge_break_is_one_table_on_a_phone():
    """Row 481: two 2x2 grids were a screen each. A phone gets one A/B table, the struck rule a tap away, one case open."""
    j = page("judge.html")
    assert ".jj-abt { display: table; margin: 0 0 12px; } .jj-ab { display: none; }" in j
    assert ".jj-cutb:not(.open) > .jj-cuttxt { display: none; }" in j and 'class="ls-btn jj-showrule" data-rule' in j
    assert 'const top = matchMedia("(max-width: 600px)").matches ? 1 : 2;' in j


def test_watch_monitor_keeps_a_cards_buttons_on_one_row():
    """Row 482: What to watch's three buttons per card wrapped to two rows on a phone."""
    assert "@media (max-width: 600px) { #wl-watch .ls-pick { flex-wrap: nowrap; gap: 4px; }" in CSS


def test_a_second_try_it_waits_for_the_task():
    """Row 483: Guardrails' A person steps in had two Try-its open at once. The second waits, with Open it now."""
    assert 'lb.waits && s.task && !taskState(L, s).done' in ENGINE
    assert '<button type="button" class="du-unshut" data-unwait>Open it now</button>' in ENGINE
    assert "It opens once the Try it above is done." in ENGINE
    tried = ENGINE.split("    state.done = true;", 1)[1].split("\n  }\n", 1)[0]
    assert "unwait();" in tried, "finishing the task opens the waiting Try it"
    assert '.du-try.du-wait > :not(.du-lbl, .du-do, .du-wait-bar) { display: none; }' in CSS
    g = page("guardrails.html")
    approve = g.split('{ id: "approve"', 1)[1].split('{ id: "', 1)[0]
    assert approve.count("waits: true") == 1 and '{ kind: "on the site", waits: true' in approve
    # opening it isn't trying it: Open it now doesn't count as touching the Try it
    assert 'e.target.closest?.("[data-unwait]")) return;' in ENGINE


def test_beyond_splits_the_framework_map_into_its_own_lesson():
    """Row 168: One agent or several? held two Try-its (a sort and the framework map). The map is its own lesson.
    Row 518: those four lessons left Unit 19 for Unit 24, Beyond one agent, so Unit 19 keeps one arc.
    Rows 535, 536: Unit 19 gains Retry without doubling, and Unit 24 closes on A client's first ask."""
    assert re.findall(r'\{ id: "(\w+)", short:', page("connect.html")) == ["seam", "inputs", "api", "fails", "retry", "mcp", "trust"]
    c = page("beyond.html")
    ids = re.findall(r'\{ id: "(\w+)", short:', c)
    assert ids == ["workflow", "several", "names", "framework", "foryou", "case"]  # Workflow or agent? opens it (2026-12-10)
    several = c.split('{ id: "several"', 1)[1].split('{ id: "names"', 1)[0]
    assert "fwMap(" not in several and 'id="rs-fw"' not in several
    names = c.split('{ id: "names"', 1)[1].split('{ id: "framework"', 1)[0]
    assert 'short: "🧭 Framework names", title: "🧭 What frameworks call it"' in names
    # its check is a name no card shows, middleware, so it answers with the guardrails (Unit 24 review, 2026-12-16)
    assert "fwMap(el.querySelector(\"#rs-fw\"))" in names and "agent/guardrails.py" in names
    # Loop's builders fold names it by the title it opens under (row 314)
    assert '<a href="/learn/beyond#names">Unit 24, lesson 3: What frameworks call it</a>' in page("loop.html")


def test_every_on_off_control_is_a_pill():
    """Row 484: Golden tests, Read a trace (and Errors, which shares it) and Search had three looks for one control."""
    assert '<div class="gd-tabs ls-pick" role="group"' in page("tests.html")
    for name in ("trace.html", "errors.html"):
        assert '<div class="rt-tabs ls-pick" role="group" aria-label="A message">' in page(name), name
    assert '<div class="sr-tabs ls-pick" role="tablist">' in page("vectors.html")
    assert '.ls-pick button[aria-pressed="true"], .ls-pick button[aria-selected="true"] {' in CSS
    # a tab's ✓ has its room before you open it, so pressing a tab moves nothing
    assert '.rt-ok:empty::before { content: "✓"; visibility: hidden; }' in CSS
    # the underline styles are gone
    assert "border-bottom: 2px solid transparent" not in CSS.split(".sr-tabs", 1)[1].split("\n", 1)[0]
    assert ".rt-tab[aria-selected" not in CSS and ".gd-tab[" not in page("tests.html")


def test_knowledge_chunks_alternate_two_greys():
    """Row 485: five chunk colours read as five meanings. Chunks alternate two greys; the label stays dark."""
    k = page("knowledge.html")
    assert 'const TONES = ["#57534e", "#a8a29e"];' in k and "--c:${TONES[k % 2]}" in k
    assert ".kn-doc .kn-cut { color: #57534e; }" in k


def test_the_units_hub_has_no_words_under_13px():
    """Row 486: 123 bits of text on the laptop hub (66 on a phone) were 11 to 12.8px. Scoped to the hub; the check covers
    the whole page, as the first one, six regions, missed How to learn's strip and the cast (8 left)."""
    u = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
    rule = u.split("/* No words under 13px on the hub", 1)[1].split("}", 1)[0]
    for sel in (".un-next small", ".un-row .mn", ".un-fold"):
        assert sel in rule, sel
    assert "font-size: 13px;" in rule
    # Your level, the badges, the hard cases and the story moved to Your progress (UAT row 615), with the same floor.
    you = (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    rule = you.split("/* No words under 13px here", 1)[1].split("}", 1)[0]
    for sel in ("#me .me-tile small", "#shelf .sc-badge small", "#bosses .sc-detail", "section.ww .ww-tag", "#cast .sc-cast-a"):
        assert sel in rule, sel
    assert "font-size: 13px;" in rule
    assert ".un-path-l {" in u and "font-size: 13px; font-weight: 800" in u  # the picker's label too (How to learn went, 2026-12-12)
