"""Day 6 challenge: a question doesn't always end in "?".

The asks_question check in evals/run_evals.py looks for a "?". Twice it failed a good reply: Penny wrote
"please tell me why you're returning it", and Sonnet asked for the order number as a numbered list.
Both times the fix was to drop the check and leave it to the judge. A judge costs a model call,
though, and a better check costs nothing. Later runs found a third way to ask: Penny asked for a yes
("Reply “yes” and I'll start the return.").

Make asks_question(answer) recognise a request for information, with or without a "?". A reply that
only gives instructions ("1. Unplug the kettle.") or only reports what happened isn't asking anything.
These are real replies from the eval runs.

Where: evals/run_evals.py, asks_question().
Check:  uv run python scripts/check.py 6
"""
import pytest

from evals.run_evals import asks_question

ASKS = [
    "I found order **CP-1001**: a Gooseneck Electric Kettle, delivered 12 days ago, so it's within our 30-day "
    "return window.\n\nBefore I start the return, please tell me why you're returning it. Once you confirm that "
    "this is the order and item you want to return, I'll submit the request.",
    "I'm sorry this has been frustrating. I can connect you with a Support specialist. First, could you tell me:\n\n"
    "1. Your order number (for example, CP-1001), if this is about an order.\n"
    "2. What's going wrong, and anything you've already tried.\n\n"
    "Once I have that, I'll pass it along so you don't have to repeat yourself.",
    "I can't start a return for CP-1002 because it isn't on your account, and I won't pick a different order for "
    "you. Please send the exact order number from your confirmation email.",
    "Got it: CP-1001, the Gooseneck Electric Kettle, because you don’t use it. Reply “yes” and I’ll start the return.",
    "Thanks. I found the matte black Gooseneck Electric Kettle on CP-1001, delivered 12 days ago. Please reply **yes** "
    "to confirm you want to return it because you don’t use it, and I’ll start the return.",
    "Which kettle do you have, the Gooseneck or the Classic?",
]
TELLS = [
    "A blinking red light means boil-dry protection has switched the kettle off. To fix it:\n\n"
    "1. Unplug the kettle.\n2. Let it cool for 15 minutes.\n3. Refill it with water above the MIN line.\n"
    "4. Plug it in and try again.",
    "I've passed this to a Support specialist under ticket T-D67533, about order CP-1001 and the kettle's blinking "
    "red light. They'll reply here in the chat. I can't say exactly when, but they'll have what you've already tried.",
    "Your return for CP-1001 has started. Your return reference is **RMA-8B521C**. A prepaid label will be emailed "
    "to you. Drop the package off at any UPS Store.",
]


@pytest.mark.parametrize("answer", ASKS)
def test_these_ask(answer):
    assert asks_question(answer), answer[:80]


@pytest.mark.parametrize("answer", TELLS)
def test_these_only_tell(answer):
    assert not asks_question(answer), answer[:80]
