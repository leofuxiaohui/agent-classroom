"""Day 2 challenge: customers don't use your words.

The mission fixed "you sent me the wrong item": the new section says "wrong item", so keyword search
finds it. But customers say the same thing in other words, and BM25 only matches words.

Make all of these find the "What if I received the wrong item?" section (recall@3), without breaking
the other search tests in tests/test_agent.py.

Two ways, cheapest first:
  - put the customers' words in the section itself (data/articles/damaged-or-missing-items.md);
  - or expand the query in agent/knowledge.py (a small synonyms table).
Check:  uv run python scripts/check.py 2
"""
import pytest

from agent import knowledge


@pytest.mark.parametrize("query", [
    "you sent me the wrong item",           # the mission
    "this isn't what I ordered",
    "you mixed up my order",
    "I got a different mug than the one I bought",
])
def test_the_wrong_item_section_is_found(query):
    hits = knowledge.search(query, k=3)
    found = [(h["article"], h["section"]) for h in hits]
    assert any(a == "damaged-or-missing-items" and "wrong" in s.lower() for a, s in found), f"top 3 for {query!r}: {found}"
