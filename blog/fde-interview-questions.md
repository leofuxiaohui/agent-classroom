---
title: "How to prepare for an FDE interview by building one agent"
crumb: FDE interviews
description: "The rounds of a forward-deployed engineer (FDE) interview, the AI questions each one asks, and a lesson where you build each answer on one agent."
question: how to prepare for a forward deployed engineer interview
dek: "Prepare by building the answer to each AI question on one agent, then bring what you measured. On Penny, our service agent, whole articles meant 816 words read a question, 6 times as many as chunks."
kickers: ["01 / The rounds", "02 / The case round", "03 / System design", "04 / The coding round", "05 / Your story"]
hero:
  file: fde-interview-questions-hero.html
  text: "An iron key ring holds keys of many shapes, and one ornate key in the middle is gold."
tldr: "Prepare for a forward-deployed engineer (FDE) interview by building the answer to each AI question on one agent, then bring the numbers you measured. The loop mixes coding, AI system design, a case round, often a client simulation, and a behavioral round. One guide puts the case round at about 30% of the decision, with the lowest pass rate."
track: deep
kind: How-to
units: [plan, guardrails, tests]
date: 2026-12-09
updated: 2026-12-29
keywords: [forward deployed engineer interview, fde interview questions, fde case study interview, ai system design interview, applied ai engineer interview]
about: How to prepare for the rounds of a forward-deployed engineer interview, and the AI agent questions they ask
try: Sort a week of Penny's help inbox into her jobs and the things she must never do, then pick the one number she's judged by, the case round's first two moves.
faq:
  - q: What is a forward-deployed engineer?
    a: An engineer who works inside a client's team to ship a product on the client's own systems. At an AI company that means turning a client's ask into a working agent or workflow, measuring it and handing it over.
  - q: How is an FDE interview different from a software engineer's?
    a: It adds a case round and often a client simulation, and many of its coding questions come from products, such as a rate limiter or a retry. Its behavioral round leans on ownership and working through ambiguity.
  - q: Do I need an agent framework for an FDE interview?
    a: Not for the questions these guides list. They ask how you'd split the work, prove it works and keep it safe. A framework writes the loop and the schemas, while the rules, the tools and the tests stay yours, and those are what the rounds probe.
  - q: Will an FDE interview ask about RAG?
    a: Often. Aced's coding list includes a small RAG pipeline over a folder of documents, and design rounds ask how you'd search a client's documents. Unit 21 builds Penny's search and measures it.
refs:
  - title: "Forward Deployed Engineer Interview: The Definitive 2026 Guide"
    by: Aced
    url: https://www.aced.io/blog/forward-deployed-engineer-interview-the-definitive-2026-guide-fde
    date: 2026-12
  - title: "Forward Deployed Engineer interview questions (2026): every round, with real examples"
    by: A10X
    url: https://a10x.dev/blog/forward-deployed-engineer-interview-questions
    date: 2026
  - title: "OpenAI Forward Deployed Engineer Interview (questions, process, prep)"
    by: Timothy Agbola, IGotAnOffer
    url: https://igotanoffer.com/en/advice/openai-forward-deployed-engineer-interview
    date: 2026-09-21
  - title: "Forward deployed AI engineer: the job, the work and who hires"
    by: Szymon Paluch
    url: https://szymonpaluch.com/blog/posts/forward-deployed-ai-engineer
    archive: https://web.archive.org/web/20261204125936/https://szymonpaluch.com/blog/posts/forward-deployed-ai-engineer
    date: 2026-10
  - title: "45+ AI Engineer Interview Questions & Answers (2026 Guide)"
    by: Aced
    url: https://www.aced.io/blog/ai-engineer-interview-questions
    date: 2026
  - title: AI system design questions
    by: AI Engineering Field Guide on GitHub
    url: https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/04-ai-system-design.md
    archive: https://web.archive.org/web/20261010182705/https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/04-ai-system-design.md
    date: 2026-03-03
  - title: Forward deployed engineer job posting
    by: Anthropic
    url: https://job-boards.greenhouse.io/anthropic/jobs/5302966008
    archive: https://web.archive.org/web/20260928125204/https://job-boards.greenhouse.io/anthropic/jobs/5302966008
    date: 2026
  - title: Forward-deployed engineer role guide
    by: AI Engineer Interview Questions on GitHub
    url: https://github.com/ombharatiya/AI-Engineer-Interview-Questions/blob/main/15-role-guides/forward-deployed-engineer.md
    date: 2026-11-05
measured:
  - what: "When her search returns whole articles, Penny reads 816 words a question, 6 times as many as with chunks"
    where: "web/learn/vectors.html, lesson Measure, then switch"
course:
  unit: plan
  lesson: number
  press: Pick the number to watch
cards:
  - n: 30%
    text: of the hiring decision rides on the case round
  - n: 40%
    text: of candidates passing that case round, the lowest of the five rounds
  - n: "816"
    text: words a question Penny reads from whole articles, 6 times her chunks
plays:
  job:
    kind: lesson
    unit: plan
    lesson: job
    sel: "#pl-inbox"
    still: plan-job
    do: "Sort last week's help inbox, topic by topic: a job Penny finishes on her own, or something she must never do."
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  prep:
    kind: checklist
    title: Your FDE prep on one agent, in order
    items:
      - {title: "Pick the number first", text: "Choose the one number the agent is judged by, before you build anything. It's the case round's first move."}
      - {title: "Split a client's ask", text: "Give each job the least it needs: code for fixed steps, an agent for words that vary, a person for risk."}
      - {title: "Run the evals more than once", text: "Count the cases that pass every run, and make that count the gate for a change."}
      - {title: "Pick the model on cost", text: "The cheapest model that passes your evals, with a bigger one only for the turns that need it."}
      - {title: "Put a person before a risky write", text: "The model asks, code checks the limit, and a person says yes above it."}
      - {title: "Make a write safe to retry", text: "Send the same idempotency key on every try, so a lost reply can't make two returns."}
      - {title: "Measure the search", text: "Test recall and words read before you switch, and keep the numbers for the interview."}
    caption: Each step is a lesson with a Try it in the browser. Do them in this order and you have an answer for each round.
  retry:
    kind: code
    file: agent/llm.py
    def: retry_wait
    title: "Penny's backoff: what the server asked for, else doubling, capped"
    caption: "Safe here because a model call changes nothing. There's no jitter: add it when many clients could fail and retry at the same moment."
---
The interviewer reads you one line: "We're a bike shop. We get 200 emails a week, and we want AI on them." Then they wait. A forward-deployed engineer (FDE) hears asks like that on a client's first day, so the case round opens with one. Aced, an interview-prep site, calls it the hardest round in its guide [1]. A10X, another prep site, puts it at about 30% of the hiring decision, with a pass rate of about 40%, the lowest of the five rounds it lists [2]. Those are the guides' own figures, and we found no outside check of them.

The guides list the questions, and few say how to rehearse the answers. You can read a strong answer and still freeze when the interviewer waits. If you haven't built an agent yet, [the guide to building one](/blog/how-to-build-an-ai-support-agent) starts there.

So we took each round's AI questions and built the answer on Penny, the service agent you build in this course for Copper Pot, a made-up kitchen store. Practice on one agent like her, and you walk in with what you measured and what you changed. Ours gave us one number worth quoting: when her search returned whole articles, she read 816 words a question, 6 times as many as when it returned chunks, short pieces of each article [m1].

## What does a forward-deployed engineer interview ask?

It tests whether you can turn a vague ask into a small system that works, and prove that it works. The three guides we read name the rounds differently:

- Aced's interview guide: coding, system design, a case round, a client simulation and a behavioral round, sometimes a take-home [1].
- A10X's guide: a take-home and a deep-dive on production AI come before the case study [2].
- OpenAI's loop, as IGotAnOffer, a third prep site, describes it: coding, system design, an AI deep-dive and a behavioral round [3].

The AI questions land in the same three rounds everywhere: case, design and coding. The client simulation and the behavioral round test how you work with people, and this post leaves those to the three guides.

## How do you answer the case round?

Say it in order: clarify the ask, agree on a number, split the jobs, then propose a small first release. Aced's framework runs the same way. Clarify the problem, name the stakeholders and success metrics, and map the inputs. Then break the problem into parts and propose a walking skeleton, the thinnest version that runs end to end [1]. Szymon Paluch, in a post about the job itself, says to agree on what success means before the first prompt, and to write the eval set before you tune anything [4].

In [Unit 24's case round lesson](/learn/beyond#case) a bike shop's emails become three jobs. "Is my bike ready? Ticket 4471." is the same steps every time, so plain code answers it. A booking in the customer's own words goes to an agent that asks, checks the diary and books. A rider who crashed and wants a refund goes to a person, with the agent's summary. What ships first is drafts the owner sends, with 30 test emails as the gate to the next step.

| Question | A strong answer | Where to practice |
|---|---|---|
| What do you do first? | Ask what the emails are about and what good looks like, before naming a tool | [Unit 24: A client's first ask](/learn/beyond#case) |
| How will you know it works? | One number tied to the goal, like drafts the owner sends unedited | [Unit 0: Success metric](/learn/plan#number) |
| Agent or code? | Code for fixed steps, an agent for words that vary, a person for judgment and risk | [Unit 24: A client's first ask](/learn/beyond#case) |
| What ships first? | Drafts a person sends, with a test set as the gate to the next step | [Unit 14: The launch gate](/learn/launch#gate) |

You practice both halves of that split on Penny first. In Unit 0 you sort a week of her help inbox into the jobs she finishes alone and the ones she must never do:

[play: job]

The number comes next, before she has a prompt:

[course]

In that lesson you tap each metric to see how Penny could game it. Then you pick the one that rises only when a problem goes away, the number you'd agree with a client first.

## What do the AI system design questions test?

They ask how you'd run an agent for real: a test set as the gate, safe actions, private data and a model chosen on cost. Aced's AI engineer guide covers cost and speed (token budgets, caching, smaller models) and safety (out-of-scope asks, a person as the fallback, tools behind approval, a judge checked against human labels) [5]. The AI Engineering Field Guide adds model tiering and warns about prompt injection [6]. Anthropic's FDE posting lists MCP servers (a standard way to hand an agent tools), sub-agents and agent skills among the work [7].

| Question | A strong answer | Where to practice |
|---|---|---|
| How do you know a prompt change is safe? | A fixed eval set, run several times, as the gate. Count the cases that pass every run, the measure called [pass^k](/blog/pass-k-eval-reliability) | [Unit 10: Flaky evals](/learn/tests#run) |
| Which model would you pick? | The cheapest that passes your evals, with the hard turns routed to a bigger one | [Unit 17: Model benchmarking](/learn/prove#model) |
| Can you trust an LLM judge? | Only once it agrees with people on cases you labeled yourself | [Unit 11: Judge the judge](/learn/judge#labels) |
| How does the agent act safely? | The model picks, code checks: the least access, a person's yes before a risky write, a trail | [Unit 6: Human in the loop](/learn/guardrails#approve) |
| Where does customer data go? | Mask what you can before a trace leaves, and read the model provider's terms on retention | [Unit 23: Trace redaction](/learn/observe#redact) |
| How would you design the search? | Chunks, a hybrid search and a recall test, measured before you switch | [Unit 21: Search architecture](/learn/vectors#design) |

The search row has the 816-word number behind it, from Unit 21's Measure lesson.

> [!pull] Quote the number with the test that found it, and they see you measure.

## What does the coding round ask an FDE to build?

Often a small piece of a product: a rate limiter, a retry on a flaky API, a small search over documents. Aced lists those three, plus parsing messy files and a streaming consumer [1]. The GitHub role guide describes a small service that calls an LLM API, handles its failures and cleans messy data [8].

Aced's flaky-API question asks for exponential backoff with jitter [1]. On a read, that's enough, and it's what Penny does when the model API is busy:

[fig: retry]

A write needs more than backoff. Say the return system saved Riley's return, a customer who wants to send a pan back, and its reply was lost on the way. The code sees a timeout, and a blind retry makes a second return. An idempotency key fixes it: one ID your code makes for the action and sends on every try, so the system knows the second call is the first one again.

Penny's own `start_return` writes a new reference on every call, and only `check_return`, run first, stops a second return on one order. A refund sent to a payment system has no such check on your side, so it needs the key.

| Question | A strong answer | Where to practice |
|---|---|---|
| A call to the return system times out. Retry? | Reads, yes. A write, only with the same idempotency key, so it can't happen twice | [Unit 19: Retry without doubling](/learn/connect#retry) |
| The system is down. What does the user see? | A time limit, a plain "I can't check right now" and a person on offer | [Unit 19: When it's down](/learn/connect#fails) |
| Where does the order number come from? | The model picks it; code checks it belongs to the signed-in customer | [Unit 19: Check the inputs](/learn/connect#inputs) |

## What should you bring from the agent you built?

Numbers you measured yourself, each with what you changed, what got worse and what you decided. A case or design round that asks "how would you know?" is easier to answer with a number you found than with one you read. Szymon Paluch's point, from his post about the forward-deployed engineer job, holds here too: a demo nobody uses is a failure [4], so the strongest story ends with a number someone acted on.

Work through the list below on Penny, and each round has a story behind it.

[fig: prep]

> [!more] How we tested
> The count comes from the Measure lesson in `web/learn/vectors.html`: 20 labeled questions over Penny's 21 help articles, with the search returning the 3 pieces she reads. The lesson cuts the articles three ways: whole, in chunks, or in 30-word pieces. It counts how often the right article is in the 3, and the words she reads. It makes no language-model call. Switch the chunking in the lesson and the numbers change. Twenty questions is a small set.

Our own limit: we have not been through these loops, and the guides disagree on details such as the rounds' order. Treat the list as practice. It doesn't predict your interview.

> [!pull] Bring the number you measured, and what you changed because of it.
