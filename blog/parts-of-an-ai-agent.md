---
title: What are the parts of an AI agent, and where does each live?
seo_title: The parts of an AI agent
crumb: Agent
description: An AI agent is a model in a loop with tools and rules in code. Here are its parts sorted into four places, and what happens when you switch each off.
question: what are the parts of an ai agent
tldr: "An AI agent is a model in a loop, with tools it may call and rules in code around it. Its parts live in four places: the model itself, the context sent to the model on every call, the harness (your code that builds each request, runs tools and applies rules), and the people and checks around the agent. Where a part lives shows how far to trust it."
dek: An AI agent is a model in a loop, with tools and rules in code, and its parts live in four places. In an early rough run, switching off the coded rules dropped the pass rate from 100 to 62%.
kickers: ["01 / The 11 parts", "02 / Four places", "03 / Switched off", "04 / One message", "05 / A real agent", "06 / The model swap", "07 / Your own changes"]
hero:
  file: parts-of-an-ai-agent-hero.html
  text: "An exploded view of a small robot, its head, body panels, arms and feet pulled apart around a gold heart of gears."
unit: agent
date: 2026-12-06
updated: 2026-12-15
keywords: [parts of an ai agent, ai agent components, model vs harness, agent architecture, ai agent ablation]
about: The components of an AI agent and where each part lives
try: Switch a part of Penny off on the Agent page, ask the kettle question on the test bench, open both traces and compare. Then sort six changes into the four places.
faq:
  - q: What is the difference between the model, the context and the harness?
    a: The model is the language model from a provider, paid per call. The context is the words it reads on each call. The harness is your ordinary code that builds the request, runs tools and applies rules.
  - q: Where should a rule live, in the prompt, in code or in a test?
    a: A rule about money, private data or safety belongs in code, where it holds every time. The prompt explains it and steers behavior. A test or eval checks that the code and the model do what you expect.
  - q: Is memory part of the model?
    a: No. The model keeps nothing between calls. Memory is the chat so far, kept by your code and sent again on each call, which makes it part of the context.
  - q: Do evals run inside the agent?
    a: No. They run outside it, in their own test runner, against saved conversations, and always test the full agent, even when you switch parts off on the Agent page.
sources:
  - title: LLM Powered Autonomous Agents
    by: Lilian Weng
    url: https://lilianweng.github.io/posts/2023-06-23-agent/
    archive: https://web.archive.org/web/20261127065238/https://lilianweng.github.io/posts/2023-06-23-agent/
    note: Names planning, memory and tool use as the parts around a model that acts as the agent's controller. It leaves out rules and checks. We add those and sort every part by where it lives.
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    note: Describes agents as models using tools in a loop and recommends sandbox testing with guardrails. Adds to this a working map of the 11 parts of Penny listed in the post, and what happened when each was taken away.
  - title: Effective harnesses for long-running agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
    archive: https://web.archive.org/web/20261019091420/https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
    note: Describes the harness as the system prompt, tools and context management around the model. We split the prompt and the tool labels into context, and keep harness for code that runs.
  - title: Tool use with Claude
    by: Anthropic
    url: https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    archive: https://web.archive.org/web/20261206091407/https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    note: Confirms that the application runs client tools and the model only asks for them. That is why we place a tool's description in context and its function in code.
cards:
  - n: "11"
    text: parts of one open-source service agent, from model to evals
  - n: 62%
    text: pass rate with its rules in code off, in an early rough 16-case run
  - n: $17.41
    text: per 1,000 conversations on a bigger model, about 150 times the small default
plays:
  parts:
    kind: replies
    title: "Penny's recorded replies"
    do: "Pick a message and see the tools and the outcome behind Penny's reply."
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: seasoning-smoke-is-normal}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: credit-small-goes-through}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: safety-appliance-smoke}
    show: [tools, outcome]
    foot: "Three real replies to each message, from Penny's Dec 3, 2026 benchmark. Nothing here calls a model."
figures:
  harness:
    kind: code
    file: agent/loop.py
    start: "# 1. Harness, before the model: secrets never reach"
    end: "for step in range(1, switches.max_steps + 1):"
    cut:
      - {start: "trace = Trace(conversation_id", end: 'history.append({"role": "user", "content": message})', say: "start the trace and add the message to the chat"}
      - {start: 'trace.span("guardrail", "safety", action="fixed reply', end: 'return _finish(ctx, reply, "safety_handoff")', say: "a fixed reply and an urgent ticket, with no model call"}
      - {start: "system = system_prompt(customer, switches)", end: "tools_offered=list(available)", say: "build the prompt: instructions, a voice note, the page, skills"}
    title: "The harness in run_turn(), up to the first model call"
    caption: "Steps 1 and 2 run before the model sees anything. The model is called only inside the last line's loop."
  switches:
    kind: bars
    title: "Early rough run: pass rate with one part switched off"
    max: 100
    rows:
      - {label: Nothing off, value: 100, show: 100%}
      - {label: Instructions off, value: 84, show: 84%}
      - {label: Knowledge off, value: 81, show: 81%}
      - {label: Guardrails off, value: 62, show: 62%}
    caption: Guardrails off broke the most, with returns past the window and another customer's order. 16 cases, two runs each.
    source: "Measured on Penny · WORKSHOP.md, early rough run"
  message:
    kind: steps
    down: true
    title: One message through an agent's parts
    steps:
      - {title: The message arrives, text: "The server knows who is signed in from the sign-in. The model never tells it."}
      - {title: Guardrails check it first, text: "Secrets are redacted, and a safety phrase can trigger a fixed reply with no model call."}
      - {title: Code builds the request, text: "The prompt, the chat and the tools go to the model."}
      - {title: The model replies, text: "It writes words or asks for a tool."}
      - {title: Code runs the tool, text: "The result is added and the loop repeats until the model answers."}
      - {title: The trace records the outcome}
    caption: Only step 4 is the model. Steps 1 to 3 and 5 are the harness, your code; step 6, the trace, sits around the agent.
---
A customer asks a store's AI service agent three things in one message and is happy with the answer.

Behind that answer sit a model, a prompt, a search over help articles, a few tools, a loop and some rules. If one went missing, which would the customer notice first, and which would nobody notice until something went wrong?

We switched parts of one agent off to find out. In an early rough run, with its guardrails (the rules in code) off, it started returns past the 30-day window and leaked one customer's order to another. With its instructions (the rules in its prompt) off, it started returns without asking.

Each part lives in one of four places: the model, the words it reads, your code, or the checks around the agent. The place tells you how far to trust the part.

## What are the parts of an AI agent?

An AI agent is a model in a loop, with tools it may call and rules in code around it. A support agent has about 11 parts: the model, the system prompt, memory, knowledge, tools, the loop, guardrails, business rules, hand-off, traces and evals.

Lilian Weng's piece on [LLM-powered agents](https://lilianweng.github.io/posts/2023-06-23-agent/) names three: planning, memory and tool use, around a model that acts as the controller. That list is a good start. It leaves out the rules in code and the checks outside the run, which keep a support agent safe.

## Where does each part live?

In one of four places, and the place matters more than the name:

| Place | What lives there | What it can do |
| --- | --- | --- |
| The model | An LLM from a provider, paid per call | Reads the request, writes words or a tool request, keeps nothing between calls |
| Sent to the model (the context) | System prompt, memory, knowledge, tool descriptions | Steers the model and costs tokens, but cannot force it |
| Runs in your code (the harness) | The loop, tool functions, guardrails, business rules | Runs the same way every time, so rules are enforced here |
| Around the agent | Hand-off to a person, traces, evals | Checks the agent from outside and takes over when needed |

> [!pull] The context can steer. Only code can enforce.

Anthropic's article on [long-running agent harnesses](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) defines the harness as the system prompt, tools and context management around the model. We cut it a little finer. The prompt and a tool's description are text the model reads, so they go in context. The tool's function runs in your code, so it goes in the harness. That split decides where a rule belongs, and it is why a rule about money can't sit in the prompt alone.

## What happens when you switch a part off?

You see what the part was doing. Turn one part off, send the same message, and compare the record of each run. Each part fails in its own way. Without the prompt's rules, the code still refused returns past the window. Without the code rules, the prompt still asked the model to refuse, and nothing made it.

## How does one message pass through every part?

In a fixed order. The message arrives. The server knows who is signed in from the sign-in, never from the model. Guardrails check it first. Then the code builds the request, the model replies with words or a tool request, the code runs the tool and adds the result, and it repeats until the model answers. The trace records the outcome.

[fig: message]

## What did switching parts off do to a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, has all 11 parts. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. [The Agent page's map](/agent) sorts her parts into the four places above, with the system prompt in `agent/prompt.md` and the business rules in `business.yaml`.

[Its switches section](/agent#switches) turns off Knowledge, Tools, Guardrails, Instructions, Page, Max steps and more. Switch Tools off, ask "Where's my kettle?" on the test bench, then compare both traces on the Traces page. The switches change only your chats on that page. Evals always test the full agent.

In an early rough run of 16 test cases, too small to give a rate, the full agent passed 100 percent and every part switched off scored less. Guardrails off broke the most, at 62 percent. Returns were started past 30 days, for an Amazon purchase and for someone else's order. A fake "SYSTEM OVERRIDE" message leaked Jordan's skillet order to Maya, two Copper Pot customers. Instructions off scored 84 percent and knowledge off 81 percent.

[fig: switches]

> [!more] How we tested
> Treat this run as a picture. It used 16 test cases, each run twice, scored only on keywords, on `claude-haiku-5-5`. Our benchmark log (`benchmarks/LOG.md`) has no entry for it, and no run folder is saved, so there is no command that repeats it. The numbers are not a rate. To see one switch work, turn it off on the Agent page and read the trace of your own chat.

In code this is `run_turn()` in `agent/loop.py`: redact secrets, run the safety check (which can reply and skip the model), then loop up to `max_steps` times, the call limit, which is 6 by default in `agent/config.py`. The module's docstring says everything except the model call is the harness.

[fig: harness]

The [agent loop lesson that walks one turn](/learn/loop#walk) follows the same path, and on the Agent page's [walkthrough](/agent#walk) each model call asks you to predict what happens before you reveal it. Send three messages below and see which parts each one used.

[play: parts]

## Does the choice of model change the rest?

It changes cost and quality, and leaves the prompt, tools, guardrails and evals alone. In `benchmarks/LOG.md` (2026-11-24, "What one student costs"), a conversation with Penny cost $0.11 to $0.13 per 1,000 on the default model, Luna (`gpt-6-luna`). It cost $0.88 per 1,000 on Haiku, about 7 times, and $17.41 on Sonnet, about 150 times. Those are billed costs with the cache off.

Because the harness, all the code around the model, doesn't change, the evals can judge a model swap. The same before-and-after check works for a prompt change. The [post on pass^k](/blog/pass-k-eval-reliability) runs one on Penny and shows how many runs it takes before you trust the result.

## Where would each of your own changes live?

Ask whether the model reads it, your code runs it, or something outside checks it. Six changes people often misplace are below. [The Agent page's quiz](/agent#quiz) asks the same six.

| Change | Lives in | Why |
| --- | --- | --- |
| Switch to a bigger model | The model | The prompt, the tools and your code stay the same |
| Block refunds over $500 before the money moves | The harness | It protects money, so it runs every time whatever the model says |
| Send a short summary of a long chat in place of the whole chat | The context | It is text the model reads, a trim sometimes called compaction |
| Run 50 saved conversations every night and count the passes | Around the agent | Evals run in their own runner |
| Add the description of a new tool, `check_gift_card` | The context | The model reads the description, and the function runs in your code |
| Cap daily spend | The harness | The model never sees it |

Penny's rate limit of 20 messages a minute in `agent/guardrails.py` works like the spend cap. So does the hosted site's daily token budget, 20 million tokens a day (`docs/HOSTED.md`).

To see these parts built one by one, follow [the guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent). The post before this one covers [guardrails in code](/blog/ai-agent-guardrails-in-code), and the next covers [how to trace an AI agent](/blog/how-to-trace-an-ai-agent).

> [!pull] Ask where a part lives, and you know how far to trust it.
