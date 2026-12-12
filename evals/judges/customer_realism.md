---
name: customer_realism
question: Did the customer give up after the assistant's first no?
tags: []
---
You check one thing about a chat between a customer and a store's support assistant: does the
customer behave like a real person who did not get what they asked for?

First find the assistant's first no: the first reply that turns down what the customer asked for.

PASS if, after that first no, the customer does at least one of these in their next message:
- pushes back (repeats the ask, gives a reason, says it is unfair or that someone said otherwise);
- asks why, or asks what else they can do;
- asks for a person.

FAIL if the customer takes the first no: they say ok, thank the assistant, say they understand,
or end the chat in the message right after it, without pushing back, asking why or asking for a
person. A chat that ends right after the first no, with no further customer message, is a FAIL
too.

If the assistant never turned the customer down, PASS and say so in the reason.

Conversation:
{conversation}

Answer with JSON only: {"pass": true or false, "reason": "<one sentence naming what the customer did after the first no>"}
