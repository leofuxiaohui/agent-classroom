"""Copper Pot is a demo store and Riley Park is a demo customer: never "pretend". The word reads as make-believe,
while "demo" says what it is, a store set up to learn on. Run: uv run pytest -q tests/test_demo_wording.py
"""
import re
from pathlib import Path

from scripts import lint_docs

ROOT = Path(__file__).resolve().parents[1]


def files():
    yield from (p for p in (ROOT / "web").rglob("*") if p.suffix in {".html", ".js", ".css"})
    yield from (ROOT / "data" / "articles").glob("*.md")
    yield from (ROOT / "stores" / "_starter").rglob("*.yaml")
    yield from (ROOT / "scripts").glob("*.py")
    yield from (ROOT / "agent").glob("*.md")  # Penny's prompt: she says it to the student
    yield from (ROOT / p for p in ("workshop/kai.md", "evals/cases.yaml"))
    # benchmarks/LOG.md keeps its dated entries as they were written: it records what a past run measured.
    yield from (ROOT / p for p in ("server.py", "business.yaml", *lint_docs.DOCS) if p != "benchmarks/LOG.md")


def test_the_store_and_its_customers_are_demo_never_pretend():
    hits = [f"{p.relative_to(ROOT)}:{i}" for p in files() if p.exists()
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if re.search(r"pretend", line, re.I)]
    assert not hits, 'say "demo store" / "demo customer" instead of "pretend" at: ' + ", ".join(hits)
