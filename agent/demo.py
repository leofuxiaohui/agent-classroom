"""Start the demo store over. The one reset behind the Orders page's "Reset Riley's store" box and
scripts/reset_demo.py.

It clears what using the store leaves behind, for every customer (tickets and chats aren't kept per customer):
carts, orders placed at the checkout, started returns, store credits, Help desk tickets (the desk starts again from the two
examples in data/helpdesk.seed.json), the CRM's notes and tags, and saved chats, on disk and in the server's memory, so no restart is needed.
The order system's own orders (data/orders.json) stay, so Riley has the pan to return and the kettle on its way again.

It never touches what you learned (lessons and XP live in your browser), traces, Review labels or eval results.
"""
from . import conversations, helpdesk, hosted, notes, tools


def files() -> list:
    """Every file the store writes as people use it."""
    data = tools.data_dir_now()  # on the hosted site, this visitor's copy: a reset never touches anyone else's
    desk, chats = hosted.own(helpdesk.DEFAULT_DIR), hosted.own(conversations.DEFAULT_DIR)
    return [data / tools.CART_FILE, data / tools.PLACED_FILE, data / "returns.jsonl", data / "tickets.jsonl",
            desk / "helpdesk.json", desk / "credits.json", chats / "conversations.json",
            notes.path()]


def reset() -> list[str]:
    """Delete them and forget the chats held in memory. Returns the names of the files it removed."""
    conversations.forget()
    removed = []
    for path in files():
        if path.exists():
            path.unlink()
            removed.append(path.name)
    return removed
