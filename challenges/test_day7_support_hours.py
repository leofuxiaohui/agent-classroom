"""Day 7 challenge: don't promise a person at 3 a.m.

When Penny hands off, it tells the customer "a specialist will reply here". The Help desk is staffed Monday to
Friday, 9 to 5 Pacific (support_hours in business.yaml), but nothing in the code checks the clock, so
on a Saturday night the customer waits and wonders.

Make helpdesk.support_is_open(now) answer from business.yaml: the timezone, the days, open and close.
Open is inclusive, close isn't (17:00 is closed). `now` is an aware datetime in any timezone; None means
the current time. Once it works, the hand-off note in tools.handoff_to_human tells the customer when
Support opens (that part is already written).

Where: agent/helpdesk.py. Hint: zoneinfo.ZoneInfo(...) and now.astimezone(...).
Check:  uv run python scripts/check.py 7
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from agent import business, helpdesk, tools
from agent.config import Switches
from agent.loop import Context
from agent.trace import Trace

PT = ZoneInfo("America/Los_Angeles")


@pytest.mark.parametrize("when, is_open", [
    (datetime(2026, 11, 23, 10, 0, tzinfo=PT), True),         # Monday 10 a.m.
    (datetime(2026, 11, 23, 9, 0, tzinfo=PT), True),          # opening time
    (datetime(2026, 11, 23, 8, 59, tzinfo=PT), False),        # a minute early
    (datetime(2026, 11, 27, 16, 59, tzinfo=PT), True),        # Friday, a minute before close
    (datetime(2026, 11, 27, 17, 0, tzinfo=PT), False),        # closing time
    (datetime(2026, 11, 28, 3, 0, tzinfo=PT), False),         # Saturday 3 a.m.
    (datetime(2026, 11, 29, 12, 0, tzinfo=PT), False),        # Sunday noon
    (datetime(2026, 11, 23, 18, 0, tzinfo=timezone.utc), True),   # 10 a.m. Pacific, written in UTC
    (datetime(2026, 11, 24, 2, 0, tzinfo=timezone.utc), False),   # Monday 6 p.m. Pacific, Tuesday in UTC
])
def test_open_and_closed(when, is_open):
    assert helpdesk.support_is_open(when) is is_open, when.isoformat()


def test_the_hours_come_from_business_yaml(monkeypatch):
    always = {**business.load(), "support_hours": {"timezone": "UTC", "days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                                                  "open": "00:00", "close": "23:59", "text": "all day"}}
    monkeypatch.setattr(business, "load", lambda: always)
    assert helpdesk.support_is_open(datetime(2026, 11, 28, 3, 0, tzinfo=PT)), "a store open every day is open on Saturday"


def test_the_handoff_note_says_when_support_opens(monkeypatch, tmp_path):
    saturday = datetime(2026, 11, 28, 3, 0, tzinfo=PT)
    real = helpdesk.support_is_open
    monkeypatch.setattr(helpdesk, "support_is_open", lambda now=None: real(now or saturday))
    ctx = Context("c1", "cust_maya", Switches(), Trace("c1", "cust_maya", "", {}, "fake"), [], tmp_path)
    note = tools.handoff_to_human(ctx, summary="kettle won't heat")["note"]
    assert "closed" in note and business.get("support_hours")["text"] in note
