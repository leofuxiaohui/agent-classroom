"""The Agent page's test bench keeps a chat of its own (UAT row 360).

Both pages saved Penny's chat under one key per customer, cl.chat.<customer>, and sent its conversation id. Testing as
Riley on the bench carried on Riley's store chat: Penny answered a test with the store's history, the bench showed
store answers with Open trace, and New chat on one page wiped the other. The bench now saves under
cl.chat.bench.<customer>; a fresh chat has no conversation id, so the server starts a new conversation for it.
"""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


def widget():
    return (WEB / "widget.js").read_text(encoding="utf-8")


def test_the_bench_saves_its_chat_under_its_own_key():
    key = re.search(r"const key = \(c\) => (.+);", widget()).group(1)
    assert key == '(onAgent ? "cl.chat.bench." : "cl.chat.") + c'


def test_every_read_and_write_of_the_chat_goes_through_that_key():
    js = widget()
    code = "\n".join(l for l in js.splitlines() if not l.lstrip().startswith("//"))
    assert code.count('"cl.chat.') == 2  # only in key()
    assert "localStorage.setItem(key(customer)" in js and "localStorage.getItem(key(customer))" in js


def test_a_fresh_chat_has_no_conversation_so_the_server_starts_one():
    assert re.search(r"const fresh = \(\) => \(\{ conversation: null,", widget())


def test_the_demo_reset_still_clears_both_chats():
    # Both keys start cl.chat., which the reset on Orders clears.
    assert 'k.startsWith("cl.chat.")' in (WEB / "cart.js").read_text(encoding="utf-8")
