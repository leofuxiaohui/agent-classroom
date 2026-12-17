"""The Help desk at a glance (UAT.md row 687): a ticket's tracker, the hand-off's checks as tiles, a waiting
credit on a gauge. The page draws them in the browser (scripts/uat/desk_glance.py checks them there); these
tests keep what the drawing leans on."""
import re

from agent import helpdesk
from server import ROOT

DESK = (ROOT / "web" / "desk.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_the_tracker_reads_the_words_the_desk_writes(tmp_path):
    t = helpdesk.create("c1", "cust_maya", "Kettle stops", "CP-1001", False, "", [], data_dir=tmp_path)
    helpdesk.claim(t["id"], "Alex", data_dir=tmp_path)
    helpdesk.close(t["id"], back_to="Penny", data_dir=tmp_path)
    helpdesk.reopen(t["id"], "Alex", data_dir=tmp_path)
    said = [m["text"] for m in helpdesk.get(t["id"], data_dir=tmp_path)["messages"] if m["from"] == "system"]
    assert said == ["Alex joined the chat.", "Alex handed the chat back to Penny.", "Alex reopened the chat."]
    # the same tests the tracker runs on those lines
    assert 'm.text.endsWith(" joined the chat.")' in DESK and 'm.text.includes(" handed the chat back to ")' in DESK
    took = re.compile(r" (joined|reopened) the chat\.$")
    assert "/ (joined|reopened) the chat\\.$/" in DESK and [bool(took.search(s)) for s in said] == [True, False, True]


def test_one_rule_for_late_in_the_queue_and_on_the_tracker():
    assert DESK.count("10 * 60000") == 1 and DESK.count("> LATE") == 2


def test_where_a_ticket_is_is_said_once():
    head = DESK[DESK.index('<div class="hd-head">'):DESK.index('<div class="hd-track"')]
    assert "state(t" not in head and "handed off" not in head  # the tracker shows both
    assert 'id="claim2"' not in DESK and "Claim the ticket to reply" not in DESK  # Claim is up top
    assert 'id="reopen2"' in DESK  # a closed ticket still says who answers next
    # the tracker uses the pills' words (web/team.js state())
    for words in ('"Waiting"', "`With ${esc(who)}`", "`Back with ${esc(BOT)}`"):
        assert words in DESK
    # before you type a name you are "Support", as the examples' agent is: an example still never says "With you"
    assert 't.agent === myName() && !t.example ? "you"' in DESK


def test_the_checks_are_tiles_and_keep_their_sentences():
    assert 'class="hd-chk"' in DESK and "hd-check" not in DESK and "hd-check" not in CSS
    assert "hd-summary" not in DESK and "hd-summary" not in CSS
    for sentence in ("No order number yet. Ask for it.", "isn't on this account", "Answer this first.", "don't ask again"):
        assert sentence in DESK  # each tile's title keeps the whole sentence
    assert '<div class="hd-said">${face(BOT' in DESK and '<span class="ai-tag">AI</span> ${esc(t.summary)}' in DESK


def test_the_gauge_replaces_the_rule_only_while_a_credit_waits():
    assert "${waiting.length ? \"\" : `<p class=\"hd-sub\">" in DESK
    assert '${c.status === "waiting" ? gauge(c) : ""}' in DESK
    # the scale breaks at the limit, so "Penny: yes" and "you decide" fit on an $18 order and a $299 one
    assert "const CUT = 35;" in DESK and "CUT + (100 - CUT) * (c.amount - limit) / (top - limit)" in DESK
