---
title: How do you build an AI customer support agent?
seo_title: How to build an AI customer support agent, part by part
crumb: The guide
description: "Build a support agent one part at a time in plain code: a spec, a prompt, memory, knowledge, tools, a loop and rules in code, then test, watch and measure it."
question: how do you build an ai customer support agent
tldr: Start with a one-page spec and pass-or-fail tests. Then build the agent one part at a time. The parts are a model with a prompt, memory, help articles, tools and a loop. Put every rule about money, data or safety in code. Before launch, trace it, test it and set alarms. Afterwards, count the problems it really fixed.
dek: "Build it one part at a time in plain code, from a spec and pass-or-fail tests to rules in code. With the guardrails switched off, an early test run fell from 100% to 62%."
kickers: ["01 / The agent", "02 / The six parts", "03 / Plain code", "04 / Rules in code", "05 / Traces", "06 / Evals", "07 / Real customers", "08 / Real value", "09 / Your build check"]
pillar: true
hero:
  file: how-to-build-an-ai-support-agent-hero.html
  text: "A half-built friendly robot sits on a workbench with gears showing in its chest, beside an oil can, tools, an arm and a gold heart part."
date: 2026-12-06
updated: 2026-12-11
keywords: [how to build an ai customer support agent, ai support agent guide, build an ai agent in python, ai agent without a framework, customer service ai agent]
about: Building an AI customer support agent from scratch
faq:
  - q: Do I need a framework to build an AI support agent?
    a: No. A support agent is a model call, a list of messages, a few functions it may call and a loop. The course builds Penny in plain Python so you can read every line, and Anthropic's guide to agents also suggests starting with direct API calls.
  - q: How long does it take to build a support agent?
    a: "The parts themselves are short: Penny's loop is one Python loop and her rules are a page of if statements. Testing her, watching her and getting her ready for real customers takes longer, and that is most of the course. The course's Units 0 to 15 take about 5½ hours, and all 25 units about 10 and a half."
  - q: Which model should a support agent use?
    a: Start with a capable model to see what good looks like, then try a cheaper one against the same tests. In an older entry in our benchmark log (before the cart tools were added), a Penny conversation on Sonnet cost $17.41 per 1,000 conversations against $0.11 to $0.13 on gpt-6-luna, about 150 times as much, so the tests are what tell you whether the cheaper model is good enough.
  - q: What should a support agent never do on its own?
    a: Anything that costs money, exposes another customer's data or touches safety, unless a rule in code allows it. Refunds, returns outside the policy and a product that sparks or burns go to a person or to a fixed reply.
  - q: How do I know if my support agent is working?
    a: Count the problems it fixed, and check for chats that come back with the same problem. A chat that never reached a person isn't fixed if the customer writes again tomorrow.
sources:
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/research/building-effective-agents
    archive: https://web.archive.org/web/20261208155305/https://www.anthropic.com/research/building-effective-agents
    note: Shows that the simplest setup that works is the best start, that frameworks can hide the prompts you need to debug, and that tools deserve as much design care as a screen. We add a way to see each part's worth by switching it off and measuring.
  - title: A practical guide to building agents
    by: OpenAI
    url: https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/
    archive: https://web.archive.org/web/20261127051839/https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/
    note: Lays out the model, tools and instructions shape, one agent before many, layered guardrails, and a person for risky actions like refunds. We go further on where the rules live, in plain code with a test for each.
  - title: How to build an AI agent for customer support
    by: Crisp
    url: https://crisp.chat/en/blog/how-to-build-an-ai-agent-for-customer/
    archive: https://web.archive.org/web/20260817073110/https://crisp.chat/en/blog/how-to-build-an-ai-agent-for-customer/
    note: Makes the case that you start from what customers really ask and keep facts apart from behavior. We differ on the number to watch, automated resolution, which can rise while customers stay stuck.
cards:
  - n: 81%
    text: pass rate with the help articles switched off, against 100% for the finished agent
  - n: 62%
    text: pass rate with the guardrails switched off, in the same early run
  - n: "26"
    text: cases in Penny's test file, evals/cases.yaml, rerun on every change
plays:
  parts:
    kind: replies
    title: "Penny's recorded replies"
    do: "Pick a message and see the tools and the outcome behind Penny's reply."
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: kettle-blinking-red}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: return-looks-up-my-order}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: safety-sparking}
    show: [tools, outcome]
    foot: "Three real replies to each message, from Penny's benchmarks on Nov 25 and Dec 3, 2026. Nothing here calls a model."
figures:
  check:
    kind: code
    file: agent/guardrails.py
    def: check_return
    title: "The return rule in code: five if statements before the tool runs"
    caption: "Every answer comes from the order record and business.yaml. Nothing the model or the customer says reaches these lines."
  path:
    kind: steps
    down: true
    title: The course's path, from a spec to measuring the result
    steps:
      - {title: Write the spec, text: "The job, the nevers and a test for each, before any code (Unit 0)."}
      - {title: Build the parts, text: "Model and prompt, memory, knowledge, tools and the loop, each with a switch you can turn off and measure."}
      - {title: Put the rules in code, text: "Rules about money, data and safety go in `agent/guardrails.py`, each with a test (Unit 6)."}
      - {title: Trace and read the failures, text: "One record per customer message, then error analysis counts what goes wrong most (Unit 9)."}
      - {title: Test, text: "Real conversations saved as cases in `evals/cases.yaml`, rerun on every change."}
      - {title: Monitor and run the launch gate, text: "Alarms for trouble, then `scripts/go_live.py` before real customers (Unit 14)."}
      - {title: Measure what was fixed, text: "Count problems fixed and reopens, not only chats kept from a person (Unit 15)."}
    caption: Each step has its own unit in the course and its own post, linked below.
  early:
    kind: bars
    title: Pass rate in the early rough run, with one part changed
    max: 100
    rows:
      - {label: Finished agent, value: 100, show: 100%}
      - {label: Prompt instructions cut to one line, value: 84, show: 84%}
      - {label: Help articles switched off, value: 81, show: 81%}
      - {label: Guardrails switched off, value: 62, show: 62%}
    caption: "An early run of 16 cases, two runs each, on claude-haiku-5-5. The course's WORKSHOP.md calls it a rough picture."
    source: "Measured on Penny · WORKSHOP.md, early rough run"
---
Copper Pot is a small, made-up home and kitchen store, and its help inbox is full. Riley Park has a pan to return and a kettle on its way. Maya wants to know whether her kettle's blinking light is normal. Sam wants to return mugs marked final sale.

The store wants an assistant on its website, Penny, who answers most of this alone and knows when to call a person. How do you build her, and in what order?

We built her one part at a time in plain Python, and switched each part off to see what it was worth. In an early run of our tests, the finished agent passed 100%. With the help articles off she passed 81%, and with her instructions cut to one line, 84%. With the guardrails off she passed 62%, and a fake "SYSTEM OVERRIDE" message got her to show Maya an order that belonged to Jordan, another customer.

The perfect score was only a start. Every stage after the build, from the first trace to counting what got fixed, caught a failure the stage before had missed. The order below is the free [Agent Classroom course](/units)'s, and each section links a longer post and the unit where you build that part.

[fig: path]

## What is an AI support agent, and when do you need one?

It is a language model that reads a customer's message, looks things up, takes small actions like starting a return and decides when it is done. Anthropic's [Building effective agents](https://www.anthropic.com/research/building-effective-agents) draws a line between a workflow, where your code fixes the path, and an agent, where the model picks the next move. OpenAI's practical guide adds that if plain rules can do the job, you may not need an agent at all.

Support sits in between. "Where is my order?" has one right path. "My kettle light blinks and the handle is warm" doesn't. So Penny is an agent with a small set of tools and a firm set of rules around her.

Before any code, write her job down. [Unit 0, Plan the job](/learn/plan#job), sorts a week of inbox topics into the jobs she finishes alone and safely and the things she must never do, then writes a pass-or-fail test for each. The post on [how to write a spec for an AI agent](/blog/how-to-write-a-spec-for-an-ai-agent) covers that page in full. Crisp's [support agent playbook](https://crisp.chat/en/blog/how-to-build-an-ai-agent-for-customer/) makes the same point from the inbox side: replace what you think customers ask with what they do ask.

## What parts does a support agent need?

Six, and each one is its own unit in the course. The first five make her work, and the sixth, guardrails, keeps her within the rules:

| Part | What it does | Read more |
|---|---|---|
| Model and prompt | Reads the chat and writes the reply; the system prompt sets her role and rules | [How a system prompt steers an LLM](/blog/how-a-system-prompt-steers-an-llm) |
| Memory | Sends the earlier messages with each new one, so "it" still means the kettle | [How AI agents remember a conversation](/blog/how-ai-agents-remember-a-conversation) |
| Knowledge | Finds the right help article and puts it in front of the model | [RAG for a support agent](/blog/rag-for-a-support-agent) |
| Tools | Functions she may call, like looking up an order or starting a return | [How AI agent tools work](/blog/how-ai-agent-tools-work) |
| Loop | Calls the model, runs the tool it asked for, and repeats until there's an answer | [What is an agent loop?](/blog/what-is-an-agent-loop) |
| Guardrails | Rules in code that the model can't talk its way past | [AI agent guardrails in code](/blog/ai-agent-guardrails-in-code) |

OpenAI's guide names three of these: the model, the tools and the instructions. Leave out memory and she asks for the order number twice. Leave out the help articles and she guesses at the shipping threshold. Without a loop she can look up an order but can't act on what she found. Send three messages below and see which parts each reply used.

[play: parts]

The [Agent page](/agent#switches) puts the six together and gives each one a switch. The post on the [parts of an AI agent](/blog/parts-of-an-ai-agent) shows what each switch changes.

## Why build it in plain code instead of a framework?

So you can see what the model saw. Anthropic's guide warns that frameworks can hide the prompts and replies underneath, which makes faults harder to find. The loop of Penny, the service agent we build in the course, is one plain Python `for` loop, and a setting called `max_steps` stops it after six rounds (`agent/loop.py`, `agent/config.py`). Her rules are plain `if` statements in `agent/guardrails.py`.

Plain code also lets you take a part away and count what you lose. Switch off the help articles and Penny couldn't answer the kettle light or the shipping threshold. Swap her step-by-step support instructions (how to handle returns and hand-offs) for one line, and she passed 84% of the early run's 16 cases and started returns without asking first. Run the same test on your own agent before you add a part someone else's guide lists.

## Which rules belong in code, not in the prompt?

Any rule that protects money, data or safety. The prompt can ask the model to keep to a policy, and a determined customer can argue with that request. With the guardrails off, Penny started returns past the 30-day window, for a purchase made on another site, and for someone else's order. The prompt still said to discuss only the customer's own orders, and it made no difference.

[fig: early]

So a function decides whether a return is allowed, in five `if` statements, before the tool runs (`check_return()` in `agent/guardrails.py`). A second check catches words like "sparking" or "burning plastic" and sends a fixed reply and an urgent hand-off before the model sees the message (`is_safety_issue()`). OpenAI's guide recommends layered guardrails and a person for high-risk actions like large refunds. We go one step further and write a test for each rule. The guardrails post and [Unit 6](/learn/guardrails) go through each rule.

[fig: check]

> [!pull] A rule with one right answer belongs in code, with a test.

> [!more] How we tested
> The early run was 16 cases, two runs each, scored by keyword checks only (no judge), on `claude-haiku-5-5`. It predates `benchmarks/LOG.md`, so read it as a rough picture and not a benchmark; WORKSHOP.md says the same. The suite has grown since, so a rerun today gives other numbers: `uv run python evals/run_evals.py --set guardrails=false --repeat 2 --no-judge`. The `--set` flag changes a switch for that run only.

## How do you see what the agent did, and why?

**With a trace:** one record per customer message of every model call, tool call and rule check, with the time each took. `agent/trace.py` writes one, and the course reads them on its Traces page. In the recorded pilot week of Penny, the service agent we build in the course, a trace showed she had started a customer's return before the customer said yes. The first bad step was a model call, so the fix went in the prompt and an eval case ([how to trace an AI agent](/blog/how-to-trace-an-ai-agent)).

One trace explains one chat. To find what goes wrong most, read many, name each failure in your own words, then count. That's error analysis, from [Unit 9](/learn/errors), the unit on reading failures. On 30 chats from the first day of her pilot, a trial with invited customers, five code checks flagged 9 of the 11 failures we had marked by hand, and the other two took reading to find ([error analysis for LLM agents](/blog/error-analysis-for-llm-agents)).

## How do you test a support agent before customers do?

**With evals:** real conversations saved as cases, each with what the agent must do or never say, rerun on every change. The return that Penny, our service agent, started before the customer said yes became one. It passed 1 of 3 runs before a one-sentence fix and 3 of 3 after ([how to write evals for an AI agent](/blog/how-to-write-evals-for-an-ai-agent)). Penny now ships with 26 cases in `evals/cases.yaml`, up from 16 in the rough early run where we switched parts off.

Some cases are checked by code (did she call `start_return`?), and some by a second model acting as a judge (did the reply tell Maya, a customer with a hot kettle, to stop using it?). A judge is only useful once you've checked it against your own labels ([LLM-as-a-judge](/blog/llm-as-a-judge-how-to-trust-it)). Run each case more than once, too: the [post on pass^k](/blog/pass-k-eval-reliability) shows when a run or two either way is only chance.

## What changes when real customers arrive?

**You need to hear about trouble before a customer tells you.** We replayed the pilot week of Penny, our service agent, with a shorter prompt. It cut tokens by 10%, and it started every return before the customer said yes. The cost and speed numbers looked fine. A code check caught it, and a rollback fixed it ([how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely)).

Monitoring counts the signals: model errors, chats that hit the loop limit, customers who rephrase the same question, and hand-offs to a person. `evals/monitor.py`, the course's monitor, raises an alarm when, for example, more than 2% of turns end in an error ([how to monitor an AI agent in production](/blog/how-to-monitor-an-ai-agent-in-production)).

Before launch, run a gate. `scripts/go_live.py`, the course's launch gate, runs the tests, reads the eval report, checks the store's files, runs the production challenges and looks for an API key left in git. Any FAIL blocks the launch, and a short list of checks stays for a person. The [AI agent launch checklist](/blog/ai-agent-launch-checklist) and [Unit 14](/learn/launch#gate), on launching, cover it. OpenAI and Crisp both say to start small and widen as the numbers hold, and that matches how Penny goes live.

## How do you measure whether the agent was worth it?

**Count the problems the agent fixed.** Crisp's playbook tracks automated resolution, the share of chats closed without a person, and expects about 30% at launch, climbing to 60%. A chat that ends without a person can still be a customer who gave up. In the recorded pilot week of Penny, our service agent, 79% of chats drew no complaint, which says little about whether the problem stayed fixed ([what counts as resolved](/blog/ai-support-resolution-rate-definition)).

[Unit 15](/learn/value#resolved), on what an agent is worth, uses a rule code can check: if the same customer writes back about the same thing within 48 hours, the first chat was a reopen and doesn't count as fixed. The course's Monitor page doesn't count reopens yet, so you read a sample by hand. The post on [how to measure an AI support agent's ROI](/blog/how-to-measure-an-ai-support-agent-roi) puts that next to cost per resolution and customer ratings, so the business case rests on fixed problems.

## What should you check in your own agent?

Start at [Unit 0](/learn/plan), on planning the job, with the spec, then add one part a unit. Before you call it ready, ask each of these of your own build. The last column shows Penny, the service agent we build in the course:

| Part | Ask of your agent | Penny's version |
|---|---|---|
| Spec | Does every job and every never have a pass-or-fail test? | Unit 0's sort of jobs, then her test cases |
| Prompt and memory | Can you read exactly what the model was sent on one call? | `agent/prompt.md` plus the chat so far |
| Rules | Does code decide every rule about money, data or safety? | `check_return()` and `is_safety_issue()` |
| Failures | Do you read real chats, count what breaks and rerun the cases on every change? | The Traces page and her 26 test cases |
| Launch | Does a gate stand before real customers, with alarms after? | `scripts/go_live.py` and `evals/monitor.py` |
| Value | Do you count problems fixed, and reopens? | Unit 15's 48-hour reopen rule |

Every unit has a Try it that runs on the real agent, so you see each idea happen before you read why. The course is free.

> [!pull] Build small parts, switch each one off, and keep what the numbers say it earns.
