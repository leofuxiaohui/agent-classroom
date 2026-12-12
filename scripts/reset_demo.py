"""Reset the demo to a clean state before a UAT run or a workshop.

The same reset as the Orders page's "Reset Riley's store" box (agent/demo.py): it clears carts, orders placed at
the checkout, started returns, hand-off tickets and saved chats, so CP-1006 can be returned again and the Help desk
is back to its two example tickets (data/helpdesk.seed.json). Traces are kept unless you pass --traces.

    uv run python scripts/reset_demo.py            # the store
    uv run python scripts/reset_demo.py --traces   # also clear the Traces page

Run from here, restart the server afterwards: it still holds the old chats in memory. (The box on /orders
needs no restart.) Then click New chat in the widget: your browser keeps its own copy of the chat.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import demo  # noqa: E402

for name in demo.reset():
    print("removed data/" + name)
if "--traces" in sys.argv:
    for path in sorted((ROOT / "traces").glob("*.jsonl")):
        path.unlink()
        print("removed", path.relative_to(ROOT).as_posix())
print("Demo reset. Orders in data/orders.json are untouched.")
