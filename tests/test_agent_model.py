"""The Agent page runs Penny on one model, with no picker: comparing models is Unit 17's job.

- The Model switch shows the model from .env (LLM_MODEL) as text, not a dropdown of LLM_MODELS.
- A model still set from before shows with a button back to the default.
- The rings quiz doesn't name two models the page can no longer pick.
UAT row 350 (scripts/uat/agent_model.py) checks it in a browser.
Run: uv run pytest -q tests/test_agent_model.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWITCHES = (ROOT / "web" / "switches.js").read_text(encoding="utf-8")
AGENT = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_the_model_is_shown_not_picked():
    assert 'data-k="model"' not in SWITCHES, "the Agent page has no model dropdown"
    assert '<span class="sw-fixed"><code>${esc(v || cfg.default_model)}</code>' in SWITCHES
    assert "MODELS" not in SWITCHES


def test_a_leftover_model_has_a_way_back():
    assert "data-model-reset" in SWITCHES
    assert 'e.target.closest("[data-model-reset]")) set({ model: "" })' in SWITCHES
    assert ".sw :is([data-prompt-reset], [data-model-reset]) { min-height: 36px; }" in CSS, "tall enough to tap"


def test_the_quiz_names_no_models():
    assert "Haiku to Sonnet" not in AGENT
    assert '["Switching Penny to a bigger model", "model",' in AGENT
