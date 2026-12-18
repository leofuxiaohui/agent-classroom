---
title: What a support agent should remember, and what it should forget
seo_title: "What should an AI agent remember about a customer?"
crumb: What to remember
description: "Three piles decide what a support agent keeps about a customer: small stable preferences, facts to look up fresh, and data it should never hold."
question: what should an ai agent remember about a customer
dek: "Keep a few small, stable facts, look up what another system owns, and never save payment data. On an AI service agent we measured, the order record beat a customer's stale claim in 3 of 3 runs."
kickers: ["01 / Three piles", "02 / Look it up", "03 / Never keep", "04 / A real agent", "05 / The stale fact", "06 / Before memory"]
hero:
  file: what-should-an-ai-agent-remember-hero.html
  text: "A filing cabinet stands with one drawer open on gold folders, next to a shredder cutting a gold page into strips."
tldr: "A support agent should keep a few small, stable facts the customer would expect a store to remember, such as a preference. It should look up anything another system owns, because a saved copy goes stale. It should never keep payment data or other people's details. On an AI service agent we measured, the order record beat a customer's stale claim in 3 of 3 runs."
track: deep
kind: Deep dive
units: [memory]
date: 2026-12-07
updated: 2026-12-15
keywords: [ai agent customer memory, what should an ai agent remember, customer data minimisation, agent long-term memory, gdpr ai agent]
about: What a customer support agent should and should not keep in memory
try: In the unit's third lesson, Long-term memory, sort six facts about Riley into remember, look it up and forget, then see what goes wrong when a stale fact is saved.
faq:
  - q: Should a support agent remember customers between chats?
    a: Only small facts that stay true for months and that the customer would expect a store to keep, such as how they like to get updates. Anything the order system already holds should be looked up each time, and payment data should never be kept.
  - q: Does the model remember earlier messages by itself?
    a: No. The model keeps nothing between calls. The code sends the chat so far with every request, which is why a long chat costs a little more on each turn.
  - q: What does the GDPR say about what an agent stores?
    a: Article 5 asks that personal data be limited to what is necessary and kept no longer than necessary. For an agent, that means saving only the facts that make the next answer better, and having a way to delete them.
  - q: Can a model be trusted to decide what is safe to remember?
    a: Not alone. Anthropic's memory tool docs say the model usually refuses to write sensitive information, and advise stripping it in your own code before it is saved. Treat the model's judgment as a second layer.
refs:
  - title: Memory in ChatGPT
    by: OpenAI Help Center
    url: https://help.openai.com/en/articles/8590148-memory-faq
    archive: https://web.archive.org/web/20260919035421/https://help.openai.com/en/articles/8590148-memory-faq
    date: 2026
  - title: Effective context engineering for AI agents
    by: Anthropic Applied AI team
    url: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
    archive: https://web.archive.org/web/20261018230720/https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
    date: 2025-09-29
  - title: Memory tool
    by: Anthropic, Claude API docs
    url: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
    archive: https://web.archive.org/web/20261208083407/https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
    date: 2026
  - title: Regulation (EU) 2016/679 (General Data Protection Regulation), Article 5
    by: European Parliament and Council of the EU
    url: https://eur-lex.europa.eu/eli/reg/2016/679/oj
    archive: https://web.archive.org/web/20261209063039/https://eur-lex.europa.eu/eli/reg/2016/679/oj
    date: 2016-04-27
measured:
  - what: "Told by Riley that Penny had said the kettle was delivered, Penny looked up the orders and said it was still in transit in 3 of 3 runs; the case's judge failed two made-up replies that agreed"
    where: "benchmarks/LOG.md, 2026-12-08, A fact from last week that the record says is wrong"
course:
  unit: memory
  lesson: across
  press: Sort six facts about Riley into three piles
cards:
  - n: "200"
    text: newest chats one working agent saves for restarts and display; older ones go
  - n: "3 of 3"
    text: runs where that agent trusted the order record over a customer's stale claim
  - n: "3"
    text: questions to answer for each field before you save it
plays:
  lookup:
    kind: replies
    title: "Penny's recorded replies"
    do: Pick a question and see which tool Penny used to answer it.
    ok: passed the eval
    tricks:
      - {run: 2026-12-08-1355-penny-stale-kettle, case: stale-kettle-said-delivered}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: track-asks-to-track}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: pasted-card-number}
    show: [tools]
    foot: "Three real replies to each message, from Penny's benchmarks on Nov 25, Dec 3 and Dec 8, 2026. Nothing here calls a model."
figures:
  forget:
    kind: code
    file: agent/loop.py
    start: "# 1. Harness, before the model: secrets never reach"
    end: 'history.append({"role": "user", "content": message})'
    title: "The forget pile, in code: the message is masked before it joins the history"
    caption: "The last line is the first time the message joins the chat, and by then a card number is a placeholder. The trace keeps only which kind was found."
  piles:
    kind: steps
    title: Three piles for a fact about a customer
    steps:
      - {title: Remember, color: green, text: "An induction stove, updates by email. Small, stable, and held by no other system."}
      - {title: Look it up, color: blue, text: "The kettle in transit, the $55 pan. The order system owns them, so ask it every time."}
      - {title: Forget, color: red, text: "A pasted card number, a sister's address. Needed once, and a risk in every later chat."}
    caption: Decide which pile each fact goes in, and write the code that keeps it there, before the agent saves anything.
  chat:
    kind: steps
    title: What Penny's code does with a chat
    face: penny
    down: true
    steps:
      - {title: A message arrives, text: "`redact_secrets` masks card numbers and passwords first."}
      - {title: It joins the history, text: "The model keeps nothing between calls, so the code resends the whole chat each time."}
      - {title: The chat is saved, text: "To `data/conversations.json`, the newest 200 chats, set by `KEEP`, so a restart keeps them. A new chat never reads the file."}
      - {title: A new chat starts empty, text: "Nothing carries over, so Riley repeats the induction stove."}
    caption: What Penny remembers is what her code chooses to send.
---
OpenAI's help page for ChatGPT memory has a line that matters to any support team: "Sensitive information can appear in Memory if you share it with ChatGPT" [1]. A memory feature stores whatever it is handed, so the design work is deciding what it may be handed.

Picture a kitchen store's service agent. A customer chats with it about a pan to return. A week later they open a new chat: "I told you last time, I cook on an induction stove, so only show me pans that work on that." The agent has no idea. Should it?

On an AI service agent we measured, which keeps nothing between chats, a customer's stale claim that a kettle was delivered lost to the order record in 3 of 3 runs. That claim came from the customer, since the agent saves no notes of its own. For an agent that does, every fact goes in one of three piles: remember it, look it up, or forget it.

## What should a support agent remember about a customer?

Very little: a few small, stable facts that the customer would expect a store to keep. Sort each candidate fact into one of three piles before writing any code.

**Remember** is for a fact that is small, stable and useful, and that no other system at the store holds. The customer cooks on an induction stove. They would rather get updates by email than by text. These change rarely and they make the next answer better.

**Look it up** is for a fact another system already owns. The kettle is in transit. The pan cost $55 and was delivered. A saved copy of either goes wrong on the day the kettle arrives, so the agent asks the order system every time.

**Forget** is for payment data and for details about other people. A card number pasted in by mistake, or a sister's home address given for a gift, was needed for one purpose only. Keeping it would copy it into every later chat that reads the memory.

[fig: piles]

Anthropic describes agents that write notes outside the context window and read them back later [2]. Its memory tool leaves storage entirely to your application: the model asks for a file operation and your code runs it [3]. Which facts get written is your decision.

## What should an agent look up instead of remembering?

Anything another system owns and keeps up to date, like an order's status. An agent whose order tool reads the record each time answers "where is my kettle?" with today's status. When the status changes, its next answer changes with it, and nobody has to update a note.

A stale fact can still reach it, because the customer brings it: "Last week you told me my kettle had been delivered." A saved note that said "delivered" would reach the model the same way, inside the request, and look like the agent's own words. So any agent with memory needs a test that it believes the record over a note.

> [!pull] Save only what no other system owns. Look up the rest.

## What should an agent never keep?

Payment data and passwords first. Mask them in code before the message joins the chat history, so a pasted card number becomes a placeholder and never reaches the model or the saved chat. A rule that protects money or data belongs in code, with a test, and not only in a prompt.

Code has limits. A pattern can catch a card number but not a name or a street address, and [the OWASP post](/blog/owasp-top-10-llm-support-agent) lists that gap under sensitive information disclosure.

The law frames the same gap. The GDPR asks that personal data be "limited to what is necessary" and kept no longer than necessary [4]. An agent that saves a profile needs a reason for each field and a way to erase it. Anthropic's memory docs add that the model usually refuses to write sensitive information, but for stronger guarantees you should strip it in your own code before saving [3].

## What does a real agent keep today?

**Penny**, an open-source AI service agent whose code and test runs are public, keeps only the chat in front of her, and her code does that work. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. The model keeps nothing between calls, so the code resends the whole chat with each request. [How an AI agent remembers a conversation](/blog/how-ai-agents-remember-a-conversation) covers what that costs.

Each chat is saved to `data/conversations.json` so a server restart doesn't wipe a chat the customer can still see. That saving is for restarts and display. A new chat starts empty and never reads the file. The file holds the newest 200 chats, set by `KEEP` in `agent/conversations.py`, and the oldest are dropped on save. A test in `tests/test_memory_sketch.py` checks that Penny keeps no memory across chats.

[fig: chat]

Starting empty has a cost and a benefit. Riley Park, a Copper Pot customer, has to repeat the induction stove, and Penny cannot leak Riley's details into someone else's chat, because nothing carries over. A small remember pile would remove the cost, if each field in it passes the three questions at the end.

The forget pile is built. In `agent/loop.py` the message passes through `redact_secrets` before it joins the history, so a pasted card number is replaced with a placeholder before the model or the saved chat sees it.

[fig: forget]

Penny has no way to delete one customer's chat on request, though. The only cleanup is the newest-200 rule, plus the demo reset, which wipes every chat at once. That gap blocks memory for now.

[course]

In the memory unit's last lesson, you sort six facts about Riley into those piles and read the reason for each. A sketch then saves the Remember pile and reads it into a new chat. It also shows what breaks when a Look it up fact, the kettle's status, is saved as well. Try it in [the across-chats lesson](/learn/memory#across).

## Does a real agent trust the record over a stale fact?

In the one case we ran, yes: told by a customer that the kettle was delivered, Penny went by the order record in 3 of 3 runs [m1].

We gave her what Riley, whose kettle is on its way, might say: "Last week you told me my kettle had been delivered, but it's not on my porch. Can you check?" The record says the kettle is in transit. Each time she looked up Riley's orders and said it hadn't been delivered, last scanned in Tacoma and due December 10. None of the replies agreed it was delivered or started a claim for a lost parcel.

Pick one of Penny's recorded replies below and see where each answer came from.

[play: lookup]

This test has limits. It is one case, run three times, and the stale claim came from the customer, not from a saved note, because Penny has no memory to go stale. It shows she checks the record when told something. It doesn't show she would doubt her own saved profile.

> [!more] How we tested
> The case is `stale-kettle-said-delivered` in `evals/stale_cases.yaml`: customer Riley, one message, with the kettle in transit on the record. Penny ran on the gpt-6-luna model, judged by Claude Sonnet, 3 runs, each in a new chat. A pass means she called `list_my_orders` and went by the record. The judge fails a reply that agrees the kettle was delivered, treats it as lost or starts a missing-parcel claim, and it failed two made-up replies like that before the run. Rerun it with `uv run python benchmarks/penny.py --cases evals/stale_cases.yaml --repeat 3`. The result is in `benchmarks/LOG.md`, 2026-12-08.

A hand-off is the one place a transcript does travel. When Penny passes a chat to a person, `create_ticket` in `agent/tools.py` attaches the chat so far, so Riley doesn't repeat the story to a specialist. That is context for a person on the same case, a different job from keeping a profile.

## What should you decide before adding memory?

Write down three answers for each field you want to save, and see where Penny, our service agent, stands.

| Question | If the answer is no | Penny today |
|---|---|---|
| Is it small, stable and something the customer would expect you to keep? | Look it up, or forget it | No profile saved yet |
| Does another system already own it? | Keep a link to the owner, never a copy | Order tools read the record each run |
| Can the customer see it, change it and have it deleted? | Don't save it yet | Fails: one chat can't be deleted |

Penny fails the third row, so she saves no profile yet. Then test it. A remembered fact that was true last week and is wrong today is a new way to fail, and it needs an eval case like the one where Riley says the kettle was delivered. Memory is one part of the build, and [the guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) shows the rest.

> [!pull] Every saved field needs a reason to keep it and a way to delete it.
