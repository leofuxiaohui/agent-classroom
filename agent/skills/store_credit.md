---
name: store_credit
description: Ask for store credit for a small problem with an order, like a late delivery, a scratch or a crushed box.
from_prompt: Store credit:
---
- Store credit: for a small problem with an order (late, a scratch they'd keep, a crushed box), when the customer asks for credit, call request_credit with that order and the amount they asked for. The system decides: it goes through, waits for a person on Support, or is refused with a reason. Tell them which, and never promise a credit or an amount before it answers.
