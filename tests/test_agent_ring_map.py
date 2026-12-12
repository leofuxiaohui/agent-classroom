"""The Agent page's ring map, section 1 (UAT row 359): the review's fixes stay fixed.

- The model ring says how you reach it (the provider's API, paid per call), not "rented" or "over the internet".
- The prompt part is the System prompt, agent/prompt.md. A part card doesn't repeat its ring ("Model · the model").
- Parts in two rings are plain pills; the dashed box names both rings, each in its ring's colour.
- Business rules gets Unit 1's ✓ without counting as a unit, and a tapped part's card opens under its own row.
Run: uv run pytest -q tests/test_agent_ring_map.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def part(pid: str) -> str:
    return re.search(rf'\{{ id: "{pid}", .*? \}},\n', PAGE).group(0)


def test_the_model_ring_says_the_providers_api():
    model = re.search(r"model: \{ name: \"The model\", (.*?) \},\n", PAGE).group(1)
    assert 'sub: "an LLM from a provider, paid per call"' in model
    assert "Your code calls it through the provider's API." in model and "keeps nothing between calls" in model
    for old in ("rented", "over the internet", "A general model"):
        assert old not in PAGE, old


def test_the_prompt_part_is_the_system_prompt():
    p = part("prompt")
    assert 'name: "System prompt"' in p and 'line: "agent/prompt.md: standing instructions, sent first on every call."' in p
    assert "Standing orders" not in PAGE
    # A file name that starts a part's line shows as code: agent/prompt.md, business.yaml.
    assert r'esc(p.line).replace(/^([\w/]+\.(?:md|yaml)):/, "<code>$1</code>:")' in PAGE
    assert part("rules").split('line: "', 1)[1].startswith("business.yaml:")


def test_a_card_does_not_repeat_its_ring():
    assert '.filter((r) => r.replace(/^the /, "") !== p.name.toLowerCase())' in PAGE
    assert '${rings.length ? ` · ${rings.join(" and ")}` : ""}' in PAGE


def test_two_ring_parts_are_plain_and_the_box_names_both_rings():
    assert ".ag-part.split {" not in CSS and "linear-gradient(90deg, #dbeafe 50%, #ccfbf1 50%)" not in CSS
    assert '<b class="context">Sent to the model</b> and <b class="code">runs in your code</b>: the model reads one half' in PAGE
    assert "In both rings:" not in PAGE
    # The same blue and teal as the rings themselves.
    assert ".ag-both > p b.context { color: #1d4ed8; }" in CSS and ".ag-both > p b.code { color: #0f766e; }" in CSS
    # Only the two ring names are coloured; the rest of the heading, and a card inside a ring, stay ink.
    assert ".ag-both > p { margin: 0; font-size: 12.5px; color: var(--ink); }" in CSS and ".ag-pick { margin-top: 8px; color: var(--ink);" in CSS
    assert ".r.context { background: #dbeafe; color: #1d4ed8; }" in CSS and ".r.code { background: #ccfbf1; color: #0f766e; }" in CSS


def test_business_rules_gets_unit_1s_tick_but_is_not_a_unit():
    assert 'tick: "prompt"' in part("rules") and "lesson:" not in part("rules")
    assert "(p.lesson || p.tick) && done(p.lesson || p.tick)" in PAGE
    assert 'PARTS.filter((p) => p.lesson && p.id !== "model").filter((p) => done(p.lesson)).length' in PAGE, "the count of 6 stays"


def test_the_card_opens_under_the_tapped_row():
    assert '<p class="ag-sub ag-hint">Tap a part to see what it does and where you learn it.</p>' in PAGE
    assert '<div class="ag-pick" id="ag-pick" aria-live="polite" hidden></div>' in PAGE
    click = PAGE.split("} else if (t.dataset.part) {", 1)[1].split("\n    }", 1)[0]
    assert 'if (picked) t.closest(".ag-chips").after(card);' in click and "card.hidden = !picked;" in click
