"""A model call in progress shows a turning circle before its waiting line, so a student can see it's working.

Every waiting line in the course is a `.ls-wait` ("Asking…", "The loop is running: the model asks…", "thinking…"), so the
spinner is one CSS rule on it, in web/style.css: a ring, one side teal, that turns. With less motion it fades instead.
UAT row 337 (scripts/uat/wait_spinner.py) checks it in a browser with the call held open.
Run: uv run pytest -q tests/test_wait_spinner.py
"""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
CSS = (WEB / "style.css").read_text(encoding="utf-8")


def rule(sel):
    m = re.search(re.escape(sel) + r"\s*\{([^}]*)\}", CSS)
    assert m, f"no rule for {sel}"
    return m.group(1)


def test_the_waiting_line_has_a_turning_ring_before_it():
    ring = rule(".ls-wait::before")
    assert 'content: ""' in ring and "display: inline-block" in ring and "border-radius: 50%" in ring
    assert "border-top-color: var(--brand)" in ring, "one side teal, so the turn shows"
    assert re.search(r"width: [\d.]+em", ring) and re.search(r"height: [\d.]+em", ring), "sized to the text, inline or a line of its own"
    assert "animation: ls-spin" in ring
    assert re.search(r"@keyframes ls-spin \{ to \{ transform: rotate\(360deg\); \} \}", CSS)


def test_with_less_motion_it_fades_instead_of_turning():
    m = re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.ls-wait::before \{ animation: ls-pulse[^}]*\} \}", CSS)
    assert m, "less motion: a fade, not a spin"
    assert "@keyframes ls-pulse" in CSS


def test_every_waiting_line_uses_the_one_class():
    """The spinner comes from the class, so no page draws its own spinner or hourglass."""
    pages = [*sorted((WEB / "learn").glob("*.html")), WEB / "learn" / "lesson.js", WEB / "learn" / "runs.js"]
    waits = [m for f in pages for m in re.findall(r'class="ls-wait"[^>]*>([^<]{0,3})', f.read_text(encoding="utf-8"))]
    assert len(waits) >= 30
    assert not [w for w in waits if w[:1] in "⏳⌛🔄◌"], "the circle comes from the CSS; don't add one by hand"
