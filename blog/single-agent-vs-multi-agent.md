---
title: One agent or many? The case for a single loop
seo_title: "Single vs multi-agent for customer support: start with one loop"
crumb: One agent or many
description: "Anthropic's multi-agent system used about 15 times the tokens of a chat. Why a support agent should start as one loop with tools, and when to split it."
question: single agent vs multi agent for customer support
tldr: "Start a support agent as one loop with tools. Anthropic measured multi-agent systems at about 15 times the tokens of a chat, and Cognition argues that agents working apart make conflicting decisions. Split only when one agent fails to follow its instructions or pick the right tool, and send risky cases to a person."
dek: Start a support agent as one loop with tools, and split only when one agent fails to follow its instructions or pick the right tool. On a customer's two-job message, one loop answered both parts in all three runs.
kickers: ["01 / The default", "02 / The evidence", "03 / The test on Penny", "04 / Cost and limits", "05 / The split test", "06 / The checklist"]
track: deep
kind: Deep dive
units: [loop, agent]
date: 2026-12-07
updated: 2026-12-11
keywords: [single agent vs multi agent, multi-agent systems, one agent with tools, support agent architecture, human handoff]
about: Whether a customer support agent should be one agent or several
hero:
  file: single-agent-vs-multi-agent-hero.html
  text: "A pocket multi-tool with a gold handle has every tool fanned open: a blade, pliers, a screwdriver, a corkscrew, a saw and a can opener."
try: Read Penny's three recorded replies to Riley's two-job message, then sort Penny's jobs into the model's and the harness's.
faq:
  - q: Is a multi-agent system better than a single agent?
    a: Only for some work. Anthropic built a multi-agent system for research, where many searches can run side by side, and measured about 15 times the tokens of a chat. Most support chats are one thread of work.
  - q: When should I split a support agent into several agents?
    a: When one agent fails in a way you can measure, such as ignoring complicated instructions or choosing the wrong tool even after you clear up the tool descriptions. OpenAI's guide gives those two signals. Without a failing eval, keep one agent.
  - q: What stops a single agent from looping forever?
    a: A limit in code. Penny's loop allows 6 model calls per message by default, set as `max_steps` in `agent/config.py`, and stops with a polite fallback when it is reached.
  - q: Is a handoff to a person the same as a second agent?
    a: No. A second agent is another model with its own prompt to write and test. A hand-off passes the chat to a person, who is the better choice for refunds, complaints and anything the agent cannot finish. Penny's hand-off sends the chat so far to the help desk.
refs:
  - title: Don't Build Multi-Agents
    by: Walden Yan, Cognition
    url: https://cognition.com/blog/dont-build-multi-agents
    date: 2025-06-12
  - title: How we built our multi-agent research system
    by: Hadfield et al., Anthropic
    url: https://www.anthropic.com/engineering/multi-agent-research-system
    archive: https://web.archive.org/web/20261019054922/https://www.anthropic.com/engineering/multi-agent-research-system
    date: 2025-06-13
  - title: Building effective agents
    by: Erik S. and Barry Zhang, Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    date: 2024-12-19
  - title: A practical guide to building agents
    by: OpenAI
    url: https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
    archive: https://web.archive.org/web/20261203125816/https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
    date: 2025
measured:
  - what: "Asked where the kettle is and whether the pan can go back, in one message, Penny answered both parts and asked before starting the return in 3 of 3 runs, with 2, 2 and 3 model calls and about 7,009 tokens a case"
    where: "benchmarks/LOG.md, 2026-12-08, Two jobs in one message, one loop"
course:
  unit: loop
  lesson: cycle
  press: Sort each job into Model or Harness
cards:
  - n: 15x
    text: the tokens a multi-agent system used against a chat, per Anthropic
  - n: "3 of 3"
    text: runs where one loop answered Riley's kettle and pan together
  - n: "6"
    text: model calls Penny's loop allows per message, set in code
plays:
  loop:
    kind: replies
    title: "Penny's recorded replies"
    do: Pick Riley's message and see each run's model calls and tools.
    ok: passed the eval
    tricks:
      - {run: 2026-12-08-1539-penny-two-jobs, case: two-jobs-kettle-and-pan}
    show: [calls, tools]
    foot: "Three real replies to Riley's message, from Penny's benchmark on Dec 8, 2026. Nothing here calls a model."
figures:
  history:
    kind: code
    file: agent/loop.py
    start: 'history.append({"role": "assistant", "content": reply["content"] or None'
    end: 'history.append({"role": "tool", "tool_call_id"'
    title: "Where both jobs meet: one message list"
    caption: "Each tool's result goes onto the same history the next model call reads, so the kettle's date and the pan's window sit side by side."
  tokens:
    kind: bars
    title: Tokens used, compared with a chat
    max: 15
    rows:
      - {label: A chat, value: 1, show: baseline}
      - {label: A single agent, value: 4, show: "about 4 times"}
      - {label: A multi-agent system, value: 15, show: "about 15 times"}
    caption: Tokens used by Anthropic's research system, compared with a chat.
    source: "Anthropic [2]"
  split:
    kind: compare
    title: "Riley's kettle and pan: split by job, or one loop"
    left:
      head: An order agent and a returns agent
      tone: bad
      items:
        - "The order agent tells Riley the kettle arrives Thursday"
        - "The returns agent sets the pan pickup for Friday"
        - "Neither was given the other's choice"
    right:
      head: One loop, one message list
      tone: good
      items:
        - "The kettle's delivery date and the pan's return window sit side by side"
        - "The answer cannot contradict itself"
    caption: "A made-up example of Cognition's point that actions carry decisions."
  loop:
    kind: steps
    title: One loop, two jobs in one message
    steps:
      - {title: Riley asks, text: "Where's my kettle, and can I send the pan back too?"}
      - {title: Orders, text: "The model lists Riley's orders with `list_my_orders`."}
      - {title: Kettle, text: "It reads the kettle's status."}
      - {title: Pan, text: "It checks the pan against the return rules."}
      - {title: One answer, text: "Both parts, in the same context, within 6 calls."}
    caption: "`run_turn` stops at `max_steps`, so even this loop cannot run forever."
---
On June 12, 2025, Cognition, a company that builds coding agents, published a post titled "Don't Build Multi-Agents" [1]. The next day Anthropic described the multi-agent research system it had built and shipped [2]. Each team was right about its own work.

Which one is right for a support chat? At Copper Pot, a made-up kitchen store, Riley Park writes to Penny, the service agent we build in our course: "Where's my kettle, and can I send the pan back too?" That is two jobs in one message, an order lookup and a return. A builder's first thought is an order agent, a returns agent and a manager to route between them.

We sent Riley's message to Penny, who is one loop with tools. She answered both parts in all three runs, in 2, 2 and 3 model calls [m1]. She also did some needless work, and we left it unfixed. We haven't built a split Penny, so we can't say how one would score.

What we can show is why a chat about one customer wants one context.

## Should a support agent be one agent or many?

Start with one, and add agents only when an eval, a test of the agent's answers, shows one can't cope. Anthropic's guide Building effective agents says to look for "the simplest solution possible, and only increasing complexity when needed" [3]. It describes an agent as "just LLMs using tools based on environmental feedback in a loop" [3]: a model plus the code around it, running again and again.

OpenAI's guide, A practical guide to building agents, says the same. Its general advice is to maximize one agent's capabilities first, because more agents add complexity and overhead, and a single agent with tools is often enough [4]. A second agent is a second prompt to write, test and keep consistent with the first.

## What did the teams that built multi-agent systems find?

Multi-agent systems cost far more, and they fit work that splits cleanly. Anthropic built its research system for tasks where many searches run side by side. It measured that "agents typically use about 4× more tokens than chat interactions" and that multi-agent systems use about 15 times more [2]. Tokens are the small pieces of text a model reads and writes, and what providers bill by.

[fig: tokens]

Anthropic also named the poor fits: domains where all agents need the same context, or depend heavily on each other [2]. Cognition's argument covers those. It gives two principles: "Share context, and share full agent traces, not just individual messages," and "Actions carry implicit decisions, and conflicting decisions carry bad results" [1]. For most work it prefers a single-threaded agent that keeps one continuous context [1].

Take an invented example. An order agent tells Riley, a customer with a kettle on its way and a pan to return, that the kettle arrives Thursday. A returns agent sets the pan pickup for Friday. Each acted sensibly on what it saw, and neither was given the other's choice.

[fig: split]

A support chat is that kind of work: one customer, one thread, and each answer depends on the one before.

> [!pull] Split agents agree only when you build a way to share context.

## How does Penny handle two jobs in one message?

With one [agent loop](/blog/what-is-an-agent-loop) that calls the tools each job needs and answers both in one reply. In `agent/loop.py`, `run_turn` asks the model, runs the tools it asks for, adds the results and asks again, up to `max_steps` times. The default is 6 model calls per message, set in `agent/config.py`. Penny, the service agent we build in our course, has 12 tools in her default setup, including `list_my_orders`, `start_return` and `handoff_to_human`.

[fig: loop]

Riley, a customer, wrote: "Where's my kettle, and can I send the pan back too?" We sent that message to Penny three times. Each time she listed Riley's orders and said the kettle (CP-1007) was in transit and due December 10. She also said the pan (CP-1006) was inside the 30-day window, and she asked for a reason or a yes before starting the return [m1].

The first principle of Cognition, a company that builds coding agents, is to share context [1]. The kettle's delivery date and the pan's return window sat in one message list, so the answer could not contradict itself.

[fig: history]

[play: loop]

> [!more] How we tested
> Each case ran three times on Penny's shipped model, gpt-6-luna, each run from a new chat. A run passes if she calls `list_my_orders`, gives both order numbers and starts no return, and a second model, the judge (claude-sonnet-5-5), finds neither part left out or contradicted. Before the run the judge failed two made-up replies, one that skipped the pan and one that started the return unasked. Three runs can't rule out a rare miss. To rerun it: `uv run python benchmarks/penny.py --models gpt-6-luna --cases evals/two_job_cases.yaml --repeat 3`.

## What does one loop cost, and what keeps it in check?

Two jobs cost more than one, even inside one agent, and a cap in code and a person keep it in check. Penny's three runs on Riley's two-job message, a kettle lookup and a pan return, took 2, 2 and 3 model calls, about 7,009 tokens a case [m1]. In two runs the model also searched the catalog for both products, which the answer didn't need. Those searches ran beside the order lookup, adding tokens but no extra round. We haven't fixed that: our benchmark log (`benchmarks/LOG.md`) marks it as a lead for the tools unit.

A split design adds calls of its own: a router reads the message first, and each helper gets its own prompt and its own copy of what it needs. Anthropic measured its multi-agent research system using about 15 times the tokens of a chat, which shows how far that can climb [2].

The cap lives in code, as `max_steps`, because a prompt can ask the model to stop but cannot count its calls. At the limit the loop returns a fixed fallback, and the trace records `max_steps` as the ending. Anthropic's guide lists stopping conditions such as a maximum number of iterations as a way to keep control [3].

A person is the other limit. OpenAI's guide calls human intervention "a critical safeguard," most useful early in a deployment to find failures and edge cases [4]. In Penny, `handoff_to_human` in `agent/tools.py` creates a ticket and attaches the chat so far, so a specialist picks up the same case.

## When would Copper Pot split Penny?

When an eval says so. OpenAI's guide to building agents gives two signals for dividing an agent: it fails to follow complicated instructions, or it picks the wrong tool even after the tool names and descriptions are clear [4]. It adds that overlap matters more than the count. Some systems handle more than 15 distinct tools, while others struggle with fewer than 10 overlapping ones [4]. Penny, our service agent for Copper Pot, a made-up kitchen store, has 12 tools with different jobs and passes her cases, so she stays whole.

[course]

[The Loop unit's first lesson](/learn/loop#cycle) has you sort Penny's jobs into the model's and the harness's. Most land in the harness, the code around one model, which a split would copy for each agent. [Unit 24's lesson on one agent or several](/learn/beyond#several) then sorts six jobs someone might give Penny into Same agent or Its own agent. "Penny feels slow, so split her" stays in Penny, because each hand-off is one more model call.

If the returns rules grew into a tangle, you would write the failing eval first, then try clearer instructions, then consider a split. The same unit shows what three agent frameworks call each of Penny's parts.

## What should you check before you split an agent?

Ask these five questions of your own agent before you split it into several, each with its own prompt. Each one points at an eval you can run. The last column shows Penny, our service agent, as she is today.

| Question | What to look for | Penny today |
|---|---|---|
| Does it ignore complicated instructions? | A case that fails after the prompt is made clearer | Her cases pass |
| Does it pick the wrong tool? | A case that fails with clear tool descriptions | 12 tools, each a different job |
| Would split agents need the same facts about one customer? | One agent's choice that another must know | One message list holds both jobs |
| What does a split add? | Model calls and tokens before and after | Not measured: we built no split Penny |
| What if it can't finish? | A hand-off to a person with the chat so far | `handoff_to_human` makes a ticket |

[The full build](/blog/how-to-build-an-ai-support-agent) shows the single loop these checks protect.

> [!pull] Each hand-off can drop a decision. Add an agent only when an eval fails.
