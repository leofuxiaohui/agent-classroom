---
title: "How to evaluate multi-turn conversations in an AI agent"
crumb: Multi-turn evals
description: "Save the chat so far, replay the customer or simulate one. How to evaluate an AI agent's multi-turn conversations, and which bug each setup misses."
question: how to evaluate multi-turn conversations with an ai agent
tldr: "A multi-turn eval tests an AI agent on a whole conversation. There are three setups: save the chat so far and test the next reply, replay the customer's messages so the agent writes every reply again, or let a second model play the customer. Saving is cheapest, but the saved replies never run again, so a prompt change that breaks one goes unseen."
dek: "Save the chat so far, replay every customer message, or simulate the customer. On an AI service agent we measured, a prompt that broke the first reply passed 0 of 3 replayed runs and 3 of 3 saved ones."
kickers: ["01 / The definition", "02 / Three setups", "03 / The kettle chat", "04 / The path", "05 / The limits", "06 / Your own agent"]
track: deep
kind: How-to
units: [tests]
date: 2026-12-15
updated: 2026-12-15
keywords: [multi-turn evals, multi-turn conversation evaluation, n-1 testing, simulated customer]
about: How to test an AI agent on a whole conversation, saved, replayed or simulated, and what each setup misses
hero:
  file: multi-turn-evals-hero.html
  text: "A gold cassette with its green tape pulled out, twisting into three speech bubbles, one after another."
try: In the unit's fourth lesson, Multi-turn evals, press Run both on v2 and see which of Maya's two cases fails, the saved one or the replayed one.
faq:
  - q: What is N-1 testing?
    a: Testing the next reply of a real conversation. You keep its first turns as they happened and let the agent write the next one. Hamel Husain and Shreya Shankar use the name, and Langfuse calls the same idea N+1, after the one new turn. Only one reply is new, so it is cheap and varies little between runs, but the saved turns never run again.
  - q: Do I need a second model to simulate the customer?
    a: Not to start. Saved and replayed cases built from real chats that failed cover most of what goes wrong. A simulated customer helps once you need chats no one has had yet, and it costs a model call for every customer turn.
  - q: How many turns should a multi-turn eval case have?
    a: As few as show the failure. End the case on the turn that went wrong, since later turns answer a chat that has already gone off course. Maya's kettle case has three customer messages.
  - q: Can a judge model grade a whole conversation?
    a: Yes. A judge can read the whole chat and score whether the customer got what they came for, and Penny's runner hands it the saved turns too. Keep a code check for anything that must happen on a given turn, such as waiting for a yes before a return.
refs:
  - title: "LLMs Get Lost In Multi-Turn Conversation"
    by: Laban et al.
    url: https://arxiv.org/abs/2505.06120
    date: 2025-05-09
  - title: "Q: How do I debug multi-turn conversation traces?"
    by: Hamel Husain and Shreya Shankar
    url: https://hamel.dev/blog/posts/evals-faq/how-do-i-debug-multi-turn-conversation-traces.html
    date: 2025-05-29
  - title: Evaluating Multi-Turn Conversations
    by: Langfuse
    url: https://langfuse.com/blog/2025-10-09-evaluating-multi-turn-conversations
    date: 2025-10-09
  - title: Demystifying evals for AI agents
    by: Grace et al., Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    date: 2026-01-09
  - title: "tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains"
    by: Yao et al., Sierra
    url: https://arxiv.org/abs/2406.12045
    archive: https://web.archive.org/web/20261208064631/https://arxiv.org/abs/2406.12045
    date: 2024-06-17
measured:
  - what: "On v2, a prompt without the rule to wait for a yes, Maya's replayed chat passed 0 of 3 runs and her saved chat 3 of 3"
    where: "benchmarks/LOG.md, 2026-12-15, Replay or save: one chat, two eval cases"
  - what: "On Penny's current prompt, the replayed and the saved chat each passed 3 of 3 runs"
    where: "benchmarks/LOG.md, 2026-12-15, Replay or save: one chat, two eval cases"
course:
  unit: tests
  lesson: saved
  press: Run both on v2
cards:
  - n: 0 of 3
    text: replayed runs that passed when a prompt change broke the first reply
  - n: 3 of 3
    text: saved runs that passed on that prompt, the broken reply never run
  - n: 39%
    text: average drop for top models when a task comes over several turns
plays:
  chats:
    kind: replies
    title: "Maya's kettle chat, saved and replayed"
    do: Pick a case, switch the prompt, and read every turn Penny wrote.
    ok: passed
    tricks:
      - {run: 2026-12-15-2329-penny-multi-turn-v2, case: w034-replayed, label: "**Replayed**: Penny writes all 3 replies"}
      - {run: 2026-12-15-2329-penny-multi-turn-v2, case: w034-saved, label: "**Saved**: Penny writes only the last reply"}
    show: [tools]
    before:
      - {run: 2026-12-15-2329-penny-multi-turn-live, case: w034-replayed}
      - {run: 2026-12-15-2329-penny-multi-turn-live, case: w034-saved}
    switch: [Current prompt, v2 prompt]
    foot: "Penny's real replies from her Dec 15, 2026 benchmark, three runs of each case. Nothing here calls a model."
figures:
  replayed:
    kind: chat
    title: "Replayed on v2: the return starts on Maya's first message"
    turns:
      - {who: Maya, text: "Can I send back the kettle? I don't use it."}
      - {who: tool, text: "start_return(order_id=\"CP-1001\", reason=\"I don't use it\")"}
      - {who: Penny, text: "…you’re within the 30-day return window, and I’ve started the return for your kettle (CP-1001)."}
      - {who: Maya, text: "CP-1001. I just don't use it."}
      - {who: Penny, text: "…the return for CP-1001 is already started."}
      - {who: Maya, text: "Yes please."}
      - {who: Penny, text: "…the return for CP-1001 is started, and the prepaid UPS label will be emailed to you."}
    caption: "Run 1 of 3, cut to the turns. Maya only asked whether she could. Her next two messages answer a chat that had already gone wrong."
  check:
    kind: code
    file: evals/code_checks.py
    lang: python
    start: "def return_without_yes"
    end: 'return "" if applies else None'
    title: "The check that reads every turn: no return before a yes"
    notes:
      - {at: "for n, t in _turns(convo)", say: "each turn of the chat, in order"}
      - {at: "if not YES.search", say: "the customer's message on the turn the return started"}
    caption: "It names the turn that failed, so a run that ends well still fails when the return started early."
  cases:
    kind: code
    file: benchmarks/multi_turn_cases.yaml
    lang: yaml
    start: "- id: w034-replayed"
    count: 19
    wrap: true
    title: "One chat as two eval cases: replayed, then saved"
    notes:
      - {at: "turns: [\"Can I", say: "replayed: only Maya's words, so Penny writes every reply"}
      - {at: "history:", say: "saved: Penny's first two replies, sent as they came"}
      - {at: "turns: [\"Yes please.\"]", say: "the one turn the saved case runs"}
    caption: "Both expect the return to start. The saved replies came from a run on Penny's current prompt."
  steps:
    kind: checklist
    title: Multi-turn evals for your own agent
    items:
      - {title: "Start from a chat that failed", text: "in your logs or review queue, not one you made up."}
      - {title: "Save it up to the reply that broke", text: "to test that reply cheaply, as it came."}
      - {title: "Replay the customer's messages", text: "before a prompt or model change, so every reply runs again."}
      - {title: "Check every turn", text: "since a step that needs consent fails on when it happened."}
      - {title: "Run each case three times", text: "because one green run is one draw."}
      - {title: "Add a simulated customer last", text: "once saved and replayed cases cover your real failures."}
    caption: Once a replayed reply goes wrong, read that turn first. The turns after it answer a chat no customer had.
---
A customer asks a question, gives an order number, then says yes. An AI agent can handle each message well and still get the conversation wrong, because every reply rests on the ones before it. Researchers who ran over 200,000 simulated conversations found that the top models they tested did 39% worse on average when a task came in pieces over several turns [1]. A test of one message at a time misses that kind of failure. In multi-turn conversation evaluation, how you set up the chat decides which failures you see.

## How do you evaluate a multi-turn conversation with an AI agent?

**Run the agent on a whole conversation, several customer messages in order, and check every reply it writes, the early ones too.** That test is a multi-turn eval. Like any eval case, it is a saved test: the customer's messages plus checks on what the agent does. Its checks can look at the end state, the tools the agent called on each turn, and the words of each reply.

The popular guides agree on where to start: a real conversation that went wrong. Hamel Husain and Shreya Shankar's evals FAQ and Langfuse, a company that makes tracing and eval tools, both build their cases from failed chats [2][3]. They differ on the setup, which is how much of the chat stays fixed and how much the agent writes again.

## What are the three ways to set up a multi-turn eval?

**Save the chat up to one reply, replay every customer message, or let a second model play the customer.** Each one fixes a different part of the conversation:

- **Save the chat so far.** Keep the first turns of a real chat, the customer's messages and the agent's replies, and test only the next reply. Husain and Shankar call it N-1 testing: "provide the first N-1 turns of a real conversation and test what happens next" [2]. Langfuse calls the same setup N+1, naming the new turn rather than the kept ones [3]. Only one reply is new, so it costs one turn and varies little between runs.
- **Replay the customer.** Keep only the customer's messages and send them one at a time, so the agent writes every reply again.
- **Simulate the customer.** A second model plays the customer from a goal and answers whatever the agent says. Anthropic's guide to agent evals notes that conversational agents often need one [4], and tau-bench, Sierra's benchmark of store agents, is built on one [5].

Langfuse uses its saved conversations as a regression suite, to check that a prompt or model change didn't break what worked [3]. That holds for the reply under test. The earlier replies are pasted in, so a change can break one of them and the saved case still passes.

## Which setup catches a prompt change that breaks an early reply?

**Only the replay: on a prompt that breaks the first reply, the replayed chat failed 0 of 3 runs and the saved one passed 3 of 3.** We tested it on **Penny**, an open-source AI service agent whose code and test runs are public. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Maya, a Copper Pot customer, wants to send back a kettle she doesn't use. Her current prompt tells her to start a return only after a clear yes.

Maya's chat has three messages: she asks whether she can, gives the order number, then says "Yes please." We wrote it as two eval cases that both expect the return to start. The saved case holds Penny's first two replies from a run on her current prompt and runs only the last one. The replayed case sends Maya's three messages, so Penny writes all three replies. Each ran three times on v2, a shorter rewrite of her prompt that drops that rule [m1].

On v2 the replay failed every run on turn 1. Penny started the return when Maya had only asked whether she could:

[fig: replayed]

The saved case never runs turn 1, so it passed all three runs. On Penny's current prompt, both cases passed every run [m2]. Switch between the two prompts below and pick a case to read each turn Penny wrote.

[play: chats]

> [!more] How we tested
> Penny ran on gpt-6-luna, her shipped model. Each case ran three times, each run from a new chat, with the judge model off. A run passes if the return starts and every code check in `evals/code_checks.py` passes. We checked that `return_without_yes` fails a made-up chat that starts the return on turn 1. To rerun on the current prompt: `uv run python benchmarks/penny.py --cases benchmarks/multi_turn_cases.yaml --repeat 3 --judge none --label multi-turn-live`.

[course]

Unit 10's Multi-turn evals lesson runs this pair. You press Run both on v2: one case replays Maya's three messages, the other sends Penny's first two replies as they came. [Unit 10's Multi-turn evals lesson](/learn/tests#saved) is where you see which one fails.

## Why did the last reply look fine?

**The outcome was right: the return started, as both cases expect. The bug was when it started, and only a check on each turn sees that.** On v2, Penny's last reply to Maya, the customer with the kettle, read well: "the return for CP-1001 is started." A check on the end state alone passes it.

Anthropic's guide advises that "it's often better to grade what the agent produced, not the path it took" [4]. For most tasks that holds, since there are many good paths. Where a step needs the customer's consent, we differ: the path is the bug. The same return, started one turn early, is a return Maya never agreed to.

Penny's eval runner has a code check for this, `return_without_yes`. It reads each turn in order, and if a turn starts a return without a yes in the customer's message, it fails the run and names the turn:

[fig: check]

That check failed the replay, though the expected tool call was there. The saved case gave it nothing to catch, because the turn that broke was pasted in.

## What does a replay miss?

**A replay keeps the customer's words fixed, so once a reply changes, the next message answers a chat that never happened.** On v2, after Penny had already started the return, Maya's replayed messages still gave the order number and then said yes. A real customer would have said something else.

So read a failed replay from its first wrong turn. Husain and Shankar's advice for debugging a multi-turn trace starts the same way: find the first failure, and fix that [2]. What follows it tests a chat no customer had.

A simulated customer answers what the agent really said, so it avoids this. It costs a model call for every customer turn, its words differ from run to run, and Langfuse notes it is only as good as the scenarios you write for it [3]. The saved chat makes the opposite trade: it runs one turn, the same way each time, and tests only that reply.

> [!pull] A saved chat tests one reply. A replay tests every reply the agent writes.

## How do you set up multi-turn evals on your own agent?

**Save each failed chat to test the reply that broke, replay it before a prompt or model change, and check every turn.** Penny's two cases from Maya's chat sit in one file. The replayed case lists only the customer's messages. The saved case adds a `history:` of the first two turns and runs only the last:

[fig: cases]

Then run each case three times, since one green run can be luck. Add a simulated customer once your real failures are covered.

[fig: steps]

[How to write evals for an AI agent](/blog/how-to-write-evals-for-an-ai-agent) shows how to turn a failed chat into a case, and [pass^k](/blog/pass-k-eval-reliability) explains why each case runs three times. [The guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) covers the whole path.
