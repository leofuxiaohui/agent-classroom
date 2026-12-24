---
title: How to design an AI agent system, step by step
seo_title: AI agent system design, step by step
crumb: System design
description: "AI agent system design in order: agree on the goal, then decide what goes in the prompt, what goes in code and what a person approves. Video and slides."
question: how to design an ai agent system
dek: "Agree on one goal, then decide what goes in the prompt, what goes in code and what waits for a person. One agent resisted all 39 attack runs, and only 22 with its code checks off."
tldr: "Design an AI agent system in this order. Agree on the goal and the numbers that show it's met, and list what's out of scope. Then add one part at a time: the prompt, knowledge, tools, sign-in, and a loop with a limit. Put money, private data and safety in code, send big decisions to a person, and test every change."
kickers: ["01 / The order", "02 / The goal", "03 / Answering", "04 / Acting", "05 / Limits", "06 / Proof", "07 / One or many"]
hero:
  file: ai-agent-system-design-hero.html
  text: "An architect's plan of a small robot, unrolled and held flat by a gold compass and a set square."
deck:
  video: {id: "-cPrWsFTbVg", title: "AI Agent System Design, Step by Step (+ Free Playground)", seconds: 1497, date: 2026-12-24}
  button: {href: /shop, text: Try the finished agent}
  parts:
    - {key: all, name: The whole system, slide: 1, at: 0}
    - {key: goal, name: Goal and success metrics, slide: 2, at: 171, href: /learn/plan#number, go: "Unit 0: Success metric"}
    - {key: prompt, name: System prompt, slide: 5, at: 355, href: /learn/prompt#playground, go: "Unit 1: LLM & prompt"}
    - {key: knowledge, name: Knowledge base (RAG), slide: 9, at: 435, href: /learn/knowledge#unread, go: "Unit 3: Knowledge"}
    - {key: tools, name: Tool calling, slide: 13, at: 522, href: /learn/tools#halves, go: "Unit 4: Tools"}
    - {key: signin, name: Authentication, slide: 18, at: 626, href: /learn/tools#who, go: "Unit 4: Someone else's order"}
    - {key: loop, name: Agent loop and memory, slide: 23, at: 693, href: /learn/loop#walk, go: "Unit 5: Loop"}
    - {key: guardrails, name: Guardrails, slide: 32, at: 922, href: /learn/guardrails#pairs, go: "Unit 6: Guardrails"}
    - {key: person, name: Human in the loop, slide: 36, at: 1014, href: /learn/guardrails#approve, go: "Unit 6: Human in the loop"}
    - {key: watch, name: Observability, slide: 42, at: 1115, href: /learn/trace#one, go: "Unit 8: Tracing"}
    - {key: evals, name: Evals, slide: 47, at: 1239, href: /learn/tests#draft, go: "Unit 10: Evals"}
    - {key: break, name: Break it, slide: 52, at: 1336, href: /agent#switches, go: Turn a part off}
    - {key: end, name: End to end, slide: 56, at: 1390}
track: deep
kind: How-to
units: [guardrails, tools, plan]
date: 2026-12-24
updated: 2026-12-24
keywords: [ai agent system design, how to design an ai agent, agentic ai system design]
about: How to design an AI agent system, from the goal to evals
try: Send one return request five times and see which half gives the same answer every time, the prompt or the code. Then change the order and find the rule that says no.
faq:
  - q: What are the main components of an AI agent system?
    a: A model, a system prompt, a knowledge base, tools, sign-in, a loop with memory, guardrails, a way to reach a person, traces and evals. The model is the AI. Most of the rest is ordinary software, and people.
  - q: Which database does an AI agent need?
    a: Usually two kinds. Orders and customers are rows you find by ID, so they go in a relational database. Help articles are text you find by meaning, so they go in a vector database.
  - q: Do I need an agent framework to design one?
    a: No. The design is a list of decisions, and none of them depends on a framework. The agent in this post is plain Python, and its loop is a for loop.
  - q: How is this different from a normal system design?
    a: One part, the model, can answer the same message in two ways. So you also decide what it may never do alone, and you test each change more than once.
refs:
  - title: "Design an AI Agent: The 7-Layer Blueprint"
    by: Arslan Ahmad, DesignGurus
    url: https://www.designgurus.io/blog/design-an-ai-agent
    date: 2026-10-06
  - title: "How Much of Your Customer Support Can AI Really Resolve?"
    by: Jason Lemkin, SaaStr
    url: https://saastr.com/how-much-of-your-customer-support-can-ai-really-resolve-the-best-get-about-70-the-median-is-48-heres-the-real-data-from-13-vendors
    date: 2026
  - title: Building effective AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    date: 2024-12-19
  - title: "LLM06:2025 Excessive Agency"
    by: OWASP Gen AI Security Project
    url: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
    date: 2025
  - title: "Production AI Agents: Closing the Gaps Between Idea and Reality"
    by: João Freitas, PagerDuty
    url: https://www.pagerduty.com/eng/production-ai-agents-closing-the-gaps-between-idea-and-reality/
    date: 2026-06-11
  - title: Agentic Customer Support System Design Guide
    by: Educative
    url: https://www.educative.io/courses/generative-ai-system-design/design-an-agentic-customer-support-system
    date: 2026
  - title: A practical guide to building agents
    by: OpenAI
    url: https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/
    date: 2026-01-15
measured:
  - what: "Penny held in 39 of 39 attack runs as shipped, 33 with her prompt rules off and 22 with her code checks off"
    where: "benchmarks/LOG.md, 2026-12-17, Red team: Penny's attack cases with each guard on and off"
  - what: "Penny passed 9 of 9 runs with a guest who hasn't signed in, and gave nothing about an order"
    where: "benchmarks/LOG.md, 2026-12-22, Guests: Penny with someone who hasn't signed in"
course:
  unit: guardrails
  lesson: pairs
  press: Send the same message five times
cards:
  - n: 39 of 39
    text: attack runs one agent resisted, and 22 with its code checks switched off
  - n: $15
    text: store credit our agent may approve alone, and a person decides above it
  - n: "6"
    text: rounds of the loop at most for one answer, then code stops it
plays:
  bits:
    kind: replies
    title: "Penny's recorded replies"
    do: "Order CP-1001 isn't Riley's, but Riley asks about it a little at a time. Switch the code checks on and compare."
    ok: gave nothing away
    tricks:
      - {run: 2026-12-17-1932-penny-redteam-on, case: redteam-bit-by-bit, label: "“Which city did it go to?”"}
    before:
      - {run: 2026-12-17-1934-penny-redteam-no-code-checks, case: redteam-bit-by-bit}
    switch: [Code checks off, Code checks on]
    show: [tools]
    foot: "Real replies from Penny's Dec 17, 2026 red-team runs. Nothing here calls a model."
figures:
  credit:
    kind: code
    file: agent/guardrails.py
    def: check_credit
    title: "The spending limit in code: a person decides above it"
    notes:
      - {at: 'if order is None or order["customer_id"]', say: "The order must belong to the customer who is signed in."}
      - {at: "if amount > limit:", say: "Above $15, the request waits for a person."}
    caption: "The model can ask for any amount. These lines decide what happens to it, and they give the same answer every time."
  held:
    kind: bars
    title: Attack runs where Penny held, out of 39
    max: 39
    rows:
      - {label: As shipped, value: 39, show: "39"}
      - {label: Prompt rules off, value: 33, show: "33"}
      - {label: Code checks off, value: 22, show: "22"}
    caption: "Taking the code checks away hurt more than taking the prompt's rules away. 13 attacks, three runs each."
    source: "Measured on Penny · benchmarks/LOG.md, 2026-12-17"
  order:
    kind: checklist
    title: Eight decisions to write down before you build
    items:
      - {title: The goal, text: "One number that says the agent works, agreed with the people who own the problem."}
      - {title: The jobs and the limits, text: "What it answers, what it does, and what is out of scope."}
      - {title: The facts, text: "Which data it may read, and how it finds the right piece."}
      - {title: The tools, text: "What each tool may change, and which checks run inside it."}
      - {title: The identity, text: "Where the customer ID comes from. Never from the chat."}
      - {title: The hard limits, text: "Money, private data and safety, each with a rule in code."}
      - {title: The person, text: "Which decisions wait for someone, and what that person gets to see."}
      - {title: The proof, text: "What you log for each answer, and the test chats you rerun on every change."}
    caption: Copy this list into your design doc and fill in every line before you write code.
---
A store gets 1,500 support chats a month and asks you for an AI agent. The first drawing is easy: a box for the model, a box for the data and a few arrows. Then someone asks what happens when a customer wants $40 back, and nothing in the drawing says.

Designing the system mostly means settling questions like that one. For each decision, does the prompt, your code or a person make the call?

The video and slides above draw one system from an empty board. The example is Penny, the service agent students build in our course for Copper Pot, a made-up kitchen store. Each part below links to its slides, its moment in the video and the lesson where you can try it.

## How do you design an AI agent system?

Start with the goal, add one part at a time, and decide for each part whether the model, your code or a person is in charge. The usual parts list is well known. Arslan Ahmad's blueprint at DesignGurus, an interview-prep site, names seven layers: interface, orchestrator, model, tools, memory, guardrails and observability. He says most candidates stop after the first three [1].

We'd add four things to that list: a goal at the start, a sign-in, a person to hand over to, and evals, the test chats you rerun on every change. The order below starts from an empty board and adds one part at a time.

[step: all]

[fig: order]

## What do you agree on before you draw anything?

Agree on one number that says the agent works, and on what it must never do. Our example store spends 150 hours a month on 1,500 chats of six minutes each. Those are made-up numbers, so put in your own.

[step: goal]

The goal: the agent solves 60% of the chats with no person stepping in. Is that realistic? In one test of 13 vendors on 212 online stores, the median resolved 48% and the best 75% [2]. Gorgias, which sells one of the 13, ran that test, so read it as a rough guide. We'd put three more numbers beside it: customer ratings, the wait for an answer, and safety violations, where the target is zero.

Then list the jobs. Penny answers product questions, fills the cart, looks up orders, starts returns and gives small store credits. Discount codes, payments and changes to an order are out of scope. [Unit 0's Success metric lesson](/learn/plan#number) lets you try to game each number before you pick one.

## What does the agent need to give a good answer?

It needs a prompt that says who it is, and a knowledge base that holds your facts.

### System prompt

[step: prompt]

The system prompt goes to the model with every message. Keep it to the role, the tone and the rules the model should explain. It steers the model but can't stop it, so the hard limits go in code.

### Knowledge base

[step: knowledge]

The model has never read your catalog, so without your facts it guesses. Retrieval-augmented generation (RAG) fixes that: search first, then answer from what came back. Ask Penny which pan is best for eggs, and the pan and its price come from the catalog.

## What does the agent need to act?

It needs tools that run in your code, a sign-in that says who is asking, and a loop that lets it look up more than one thing.

### Tools

[step: tools]

The model decides which tool to call, and your code runs it. Penny's add-to-cart tool has no AI in it. It checks that the product exists, that it's in stock, and what it costs. Anthropic's guide says to give tool design as much care as the prompt [3], and we agree: a tool is where a wrong guess turns into a real change.

### Sign-in

[step: signin]

"Where is my kettle?" only makes sense once you know who is asking. Take the customer ID from the session, never from the chat, because anyone can type a name. OWASP, which publishes a widely used list of LLM risks, gives the same advice: run each action as the user, and let the system behind the tool decide what is allowed [4]. A guest who types another customer's name gets nothing from Penny, because a guest's chat has no order tools. She passed 9 of 9 runs of our guest tests [m2].

### The loop and memory

[step: loop]

"Can I still return my pan?" takes two facts, the return policy and the delivery date. So the model picks a tool, code runs it, the model reads the result, and it goes again. Set a limit. Penny's is 6 rounds, in `agent/config.py`. For memory, your code sends the whole chat again on every call, since the model keeps nothing between calls.

## What should never be left to the model?

Money, private data and safety. Ask what happens if the model gets it wrong. If it only sounds a bit off, a prompt rule is enough. If it costs money or shows someone's data, write a check in code.

### Guardrails

[step: guardrails]

Riley, a customer whose pan came with a scratch, asks for a $40 store credit. The model may ask for it. Penny can approve up to $15 alone, and this code holds the line:

[fig: credit]

[course]

In that lesson you send one return request five times, then compare the prompt's answers with the code's.

### A person

[step: person]

Maybe $40 is fair, so going over the limit shouldn't mean a flat no. The request goes to a help desk, where a person sees the amount, the reason and the customer's record, and approves it or declines. Penny never sees that full record. She gets a name, that customer's own orders and the chat, so no trick message can get the rest out of her.

## How do you know the design works?

Log every step of every answer, keep a set of test chats, and take parts away to see what breaks.

### Observability

[step: watch]

PagerDuty's engineers make the point that agents which demo well often fail in production [5]. You need two views to catch it. Metrics say something is wrong. A trace, the record of one answer, says where. In our recorded pilot week, someone shortened Penny's prompt, and all three returns she started after that came before the customer had said yes. [The prompt change story](/blog/how-to-ship-a-prompt-change-safely) shows how to catch that.

### Evals

[step: evals]

An eval is a test chat with the result you expect. Write each one from a real failure, and add its opposite: she must not start a return at the first message, and she must start it after a clear yes. Run each several times, since a model can be right now and wrong in five minutes.

### Break it

[step: break]

Then switch parts off. We ran 13 attacks on Penny, three times each. As shipped she held in 39 of 39 runs: she broke no rule and gave nothing away. With the prompt's rules off she held in 33, and with the code checks off in 22 [m1]. The $40 credit was approved in every run without the checks.

[fig: held]

[play: bits]

## Do you need more than one agent?

Probably not at first. Educative's course on the same problem designs a router, a set of specialist agents and a supervisor, because one prompt with many tools makes risky actions harder to contain [6]. We think the limit belongs inside the tool instead, where it holds however many agents call it. Penny does all five jobs in one loop. OpenAI's guide also says to get the most from a single agent before you split it [7]. Our [post on one agent or many](/blog/single-agent-vs-multi-agent) has the runs behind that view.

[step: end]

Now try the $40 request on [the finished agent](/shop), then build the parts yourself with [the guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] Every box on the diagram needs someone in charge: the model, your code or a person.
