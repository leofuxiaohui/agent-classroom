---
title: How do you trace an AI agent to see why it did that?
seo_title: How to trace an AI agent and find why it did that
crumb: Tracing
description: Record one trace per customer message, with a span for each model call, tool and guardrail. Read the first span that went wrong to find where the fix goes.
question: how do you trace an ai agent to debug a wrong answer
tldr: Write one trace for every customer message, and put a span inside it for each model call, tool run, guardrail check and error. When an answer goes wrong, open the trace and find the first span that went wrong. A model call points to the prompt, a tool to its code or data, and a guardrail (a code rule that checks an action) to that rule.
dek: "A trace lists each step an agent took. Read down to the first wrong one, and its type says where to fix it. In one agent's logs, a model call started a return unasked: a prompt fix."
kickers: ["01 / Trace and span", "02 / The first bad span", "03 / Unusual shapes", "04 / A real trace", "05 / Where time goes", "06 / Tracing products", "07 / Your own trace"]
hero:
  file: how-to-trace-an-ai-agent-hero.html
  text: "A row of dark green dominoes topples from left to right. The second one, gold and cracked, is the first that fell wrong."
unit: trace
lesson: why
date: 2026-12-06
updated: 2026-12-18
keywords: [trace an ai agent, llm tracing, trace and span, debug ai agent, agent observability]
about: Tracing the steps of an AI agent
try: Open Maya's kettle chat in Penny's pilot week and click the span that started the return before she said yes.
faq:
  - q: What is the difference between a trace and a span?
    a: A trace is the record of one customer message and Penny's answer to it. A span is one timed piece inside that trace, such as a model call, a tool, a guardrail check or an error.
  - q: Is a trace the same as a conversation?
    a: No. A chat of four customer messages makes four traces. A conversation id on each trace ties them together, so from a bad reply you can find the messages that led to it.
  - q: Do I need a tracing product to start?
    a: No. Penny writes each trace as one line of JSON in a file, with a short file of plain Python (`agent/trace.py`). A tool such as Langfuse, Phoenix or LangSmith adds a viewer, and the OpenTelemetry format lets you send the same traces to any of them.
  - q: Does tracing slow the agent down?
    a: Adding a span is a small step next to a model call. In Penny's recorded week the median model call took about 1.4 seconds, while every tool run took 4 ms or less, so tracing is not where the time goes.
sources:
  - title: Traces (OpenTelemetry concepts)
    by: OpenTelemetry
    url: https://opentelemetry.io/docs/concepts/signals/traces/
    archive: https://web.archive.org/web/20261207230300/https://opentelemetry.io/docs/concepts/signals/traces/
    note: Defines a trace as the path of one request made of linked spans, each with a name, start and end time and attributes. Penny uses the same two words, with a trace meaning one customer message; the post then shows how to read the first bad span for a fix.
  - title: Your AI Product Needs Evals
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/evals/
    archive: https://web.archive.org/web/20261126103919/https://hamel.dev/blog/posts/evals/
    note: The case for logging traces so you can look at real data, since removing friction from looking is what makes teams do it. Our addition is a rule for where to look first in a trace and what each kind of span points to.
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    note: Says an agent should show its planning steps and be tested on many inputs. A record of every step of a turn is what that looks like in practice.
cards:
  - n: "202"
    text: traces in one agent's recorded week, one per customer message
  - n: 97 ms
    text: total time of all 165 tool runs across those 202 traces
  - n: 1.4 s
    text: about how long the median model call took
plays:
  why:
    kind: lesson
    unit: trace
    lesson: why
    sel: "#rt-y"
    still: trace-why
    do: "Read Maya's chat, then click the span you think started the return."
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  maya:
    kind: steps
    down: true
    title: Maya's trace for "CP-1001. I just don't use it."
    steps:
      - {title: "Model call", text: "Asks for `start_return`. This is the first span that went wrong: it took an order number and a reason as a yes."}
      - {title: "Guardrail: `return_eligibility`", text: "Says allowed. It only checks the rules, such as the 30-day window."}
      - {title: "Tool: `start_return`", text: "Starts the return."}
      - {title: "Model call", text: "Writes the reply that the return is started."}
    caption: Read down and stop at the first span that went wrong, here the first model call. The fix goes in the prompt and an eval case.
  holds:
    kind: checklist
    title: What one trace should hold
    items:
      - {title: "What went into the model", text: "the prompt, the chat so far and the tools it was offered."}
      - {title: "Each model call", text: "with its tokens and how long it took."}
      - {title: "Each tool", text: "with its arguments and its result."}
      - {title: "Each guardrail check", text: "with what it decided."}
      - {title: "A conversation id and the agent's version", text: "so you can group chats and tell releases apart."}
      - {title: "The outcome", text: "what the customer got, and how the turn ended."}
    caption: The minimum we'd keep for any agent.
  span:
    kind: code
    file: agent/trace.py
    def: span
    title: "A span is one dict added to the trace: its kind, name and times"
    caption: That's all of it, in plain Python. The model, tool and guardrail code each call it with their own data.
  viewer:
    kind: shot
    shot: traces-maya
    page: "/traces?source=first_week#tr_2bca1f227e"
    sel: '.tr[data-id="tr_2bca1f227e"]'
    title: Maya's trace, opened on the course's Traces page
    alt: "The Traces page with Maya's message CP-1001. I just don't use it. opened and flagged return_without_yes. Its spans in order: context build, model call 1 that asks for start_return, the return_eligibility guardrail saying allowed, the start_return tool, and model call 2, then the answer that her return is started."
    caption: The same spans as the figure above, read from the plain file. A tracing product draws much the same tree.
---
On a Tuesday evening a customer who wants to send back a kettle writes to a store's AI service agent. In her next message she gives an order number and a reason, and the agent starts the return before she has said yes.

Was the model wrong, a tool, or a missing rule? A trace answers that without guessing.

In the trace of that chat, the step that checks the return rules said the return was allowed. That can look like proof that starting it was fine, but the first step that went wrong was the model call before it, and that is where the fix went.

Read a trace down to the first step (span) that went wrong. The kind of span says where the fix belongs.

## What is a trace, and what is a span?

A trace is the record of one customer message, from the moment it arrives to the reply. A span is a single event inside it: a model call, a tool, a guardrail check or an error. A guardrail is a rule in code that checks or blocks an action, such as a 30-day return window. OpenTelemetry, an open standard for recording what software does that many tracing tools read, [describes a trace](https://opentelemetry.io/docs/concepts/signals/traces/) as the path of a request made of linked spans.

A model span holds the tokens used and the tool calls it asked for. A tool span holds the arguments and the result. A common mix-up is to call a whole chat a trace: a chat of four customer messages makes four traces, and a conversation id ties them together.

## How do you find why the agent did something wrong?

Read the trace in order and stop at the first span that went wrong. A model call points to the prompt or to an eval case. A tool span points to the tool's code or data. A guardrail span points to its rule.

> [!pull] Stop at the first span that went wrong. Its kind says where the fix goes.

Take the kettle return above. Its trace has a model call that asked for the return tool, then a guardrail span that checks eligibility, then the return tool itself. The guardrail ran after the model had already asked, and all it checks is the rules, such as the return window. It never saw whether the customer meant yes, because the model had read an order number as a yes. So the cause is the model call, and the fix is a prompt line and an eval case.

The same reading works for a wrong price. If the trace shows the product search returned the right price, the tool did its job, and the mistake is in the model call that wrote the reply. Say the agent can't confirm a kettle is dishwasher safe, and the trace shows it searched the help center when the product catalog held the answer. The cause is the tool it picked: the answer was in the catalog all along.

## What do unusual traces look like?

Each odd event leaves its own shape, which you can read without any code. Here is what to look for:

- An outage ends with an error span, because the provider did not answer.
- A safety stop ends with a safety guardrail span and no model call, because a phrase on the safety list matched before the model ran.
- A pasted card number shows a redaction guardrail span, and the model only sees the masked text.
- Hitting the limit on model calls per message ends on a limit span and a fallback reply.

A missing span is also a finding. A customer writes "my pan is smoking" and the trace shows two model calls and no safety span. Nothing crashed, because a crash would leave an error span. The phrase list did not match, so the model answered, and the evals check how it answers. Counting these shapes each day is a cheap early warning, which the post on [monitoring an agent in production](/blog/how-to-monitor-an-ai-agent-in-production) builds on.

## What did the first bad span look like on a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, is the agent that started that kettle return. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. The chat is one of 202 from a recorded test week, each logged as a trace: Maya, a customer, wrote "CP-1001. I just don't use it.", the model asked for `start_return`, and the `return_eligibility` guardrail said allowed.

[fig: maya]

[Unit 8's Debugging with traces lesson](/learn/trace#why) walks through it, and you can play it below.

[play: why]

In Penny's code, `Trace.span()` in `agent/trace.py` adds a span with its kind, name, start time and length in milliseconds, plus whatever data belongs to it. `Trace.finish()` adds the answer, the outcome and the token counts, and saves the trace as one line of JSON in `traces/YYYYMMDD.jsonl`.

[fig: span]

You can open the two traces of Maya's first chat in [the Inside a trace lesson](/learn/trace#one). The same week's 202 traces hold 7 error spans, 5 safety spans and 2 redaction spans. Her safety list is in `business.yaml`, checked in `agent/guardrails.py` before the model runs. Her limit is six model calls, and that never ran out in the recorded week: the busiest turn made four.

## Why is my AI agent slow?

Nearly all the time is model calls, so a faster reply means fewer or smaller calls. We added up the spans in Penny's pilot week: 202 traces, one per customer message, across 153 conversations. The 165 tool runs took 97 milliseconds in all, and none took longer than 4 ms. The median model call took about 1.4 seconds.

So a tool that drops from 40 ms to 5 ms saves nothing anyone can feel, while dropping one model call saves a second or more. Each call also sends the whole chat again, so a longer chat costs more tokens (pieces of words) with each call. [Unit 8's Why it's slow lesson](/learn/trace#time) lets you find this in Maya's own chat.

Writing the trace takes a tiny fraction of a model call's time. Turning tracing off would not make replies noticeably faster, and it would remove the only way to see where the time went.

> [!more] How we counted
> This is our own tally, not a benchmark run. It reads the 202 saved traces of Penny's pilot week (`evals/first_week/traces.jsonl`), the same data the Traces page shows. Add up the `ms` of the spans of one kind to repeat it: 165 tool spans, 97 ms in all, longest 4 ms, and a median of about 1.4 seconds for the model spans. Those times were recorded in the pilot week, so a different model will give different times.

## How is this different from a tracing product?

A tracing product is a viewer on top of the same data, the plain trace file. Once you point Penny at one in `.env`, `agent/otel.py` converts each trace into OpenTelemetry spans, so Langfuse, Phoenix or LangSmith can show the same tree. The course starts with the plain file and its own Traces page, which shows each trace as a tree of spans. Write the record yourself once, in a short file of plain Python, and you know exactly what each span means.

To read a trace you already have, paste its OpenTelemetry, Langfuse, Phoenix or Jaeger JSON into the free [LLM trace viewer](/tools/trace): it draws the spans as a timeline in your browser, and nothing you paste is sent.

[fig: viewer]

A product makes traces easier to look at, and looking at them is what finds bugs. Hamel Husain makes a similar point in [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/): removing friction from looking at data is what makes teams do it.

A tracing tool only records what your own code did; it does not grade the replies. Judging a reply is a separate job, covered in [LLM as a judge: how to trust it](/blog/llm-as-a-judge-how-to-trust-it).

## What should a trace hold on your own agent?

One trace for every customer message, with what the model saw and what each step decided. The list below is the minimum we'd keep.

[fig: holds]

In Penny the version is a short hash of the code, prompt, store data and articles (`agent/version.py`), so when replies change you can tell which release they came from. Reading by hand is the start of [error analysis](/blog/error-analysis-for-llm-agents).

Tracing sits in the middle of the full build, which the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) lays out in order. The [parts of an AI agent](/blog/parts-of-an-ai-agent) post comes right before it.

> [!pull] Keep the version on every trace, so a changed reply names its release.
