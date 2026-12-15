"""The docs tell the truth: links, paths, commands and counts all match the repo (scripts/lint_docs.py)."""
import importlib.util

from agent.config import ROOT

spec = importlib.util.spec_from_file_location("lint_docs", ROOT / "scripts" / "lint_docs.py")
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)


def test_the_docs_check_out():
    """Changed a doc or renamed a file? Run: uv run python scripts/lint_docs.py"""
    assert lint.lint() == {}


def test_the_lint_catches_each_kind_of_mistake():
    readme = ROOT / "README.md"
    assert len(lint.check_links(readme, "[a](NOPE.md) [b](WORKSHOP.md#no-such-day) [c](#quick-start-about-5-minutes)")) == 2
    assert lint.check_paths("`agent/nope.py` and `agent/loop.py` and `stores/<name>/`") == ["`agent/nope.py`: no such file or folder"]
    found = lint.check_commands("`uv run python evals/run_evals.py --repeat 3 --nope`\n`uv run python scripts/gone.py`\n"
                                "`git apply solutions/day-42-challenge.patch`")
    assert len(found) == 3 and any("--nope" in f for f in found)
    assert lint.check_counts("We have 19 help articles.", {"help articles": 18}) == ["says 19 help articles, but there are 18"]
    assert lint.check_counts("over 600 scenarios", {"scenarios": 615}) == [], "a growing count may round down"
    assert lint.check_counts("over 600 scenarios", {"scenarios": 600}) == ["says over 600 scenarios, but there are 600: say over 500"]
    assert lint.check_counts("over 600 scenarios", {"scenarios": 712}) == ["says over 600 scenarios, but there are 712: say over 700"]


def test_headings_become_github_anchors():
    assert lint.slug("Day 3 · Not your order (25 min)") == "day-3--not-your-order-25-min"
    assert lint.slug("Step 1 · Make your store (2 min)") == "step-1--make-your-store-2-min"
