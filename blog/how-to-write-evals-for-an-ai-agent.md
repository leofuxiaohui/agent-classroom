---
title: How do you write evals for an AI agent?
seo_title: "How to write evals for an AI agent, with a real example"
crumb: Evals
description: "Turn each failure into an eval case: the customer's messages up to the mistake, plus what a good reply must do. Make it fail first, then run it several times."
question: how do you write evals for an ai agent
tldr: "Turn each real failure into an eval case: the customer's messages up to the mistake, plus checks on what a good reply must do, whatever its exact words. Make the case fail on the bad version before you fix anything. Run it at least three times and call it fixed only when every run passes. Rerun the whole set before every change."
dek: Turn each failure into an eval case that fails on the bad version, and call it fixed only when every run passes. One kettle case went from passing 1 of 3 runs to 3 of 3 after a one-sentence fix.
kickers: ["01 / The eval case", "02 / Checks that fit", "03 / Red before green", "04 / More than once", "05 / The golden set", "06 / A real case", "07 / Choosing a check"]
hero:
  file: how-to-write-evals-for-an-ai-agent-hero.html
  text: "Three test tubes stand in a wooden rack, each filled to the same line with gold liquid, a gold tick above each one. A fourth slot is empty."
unit: tests
lesson: draft
date: 2026-12-06
updated: 2026-12-28
keywords: [evals for ai agents, llm evals, regression test ai agent, golden dataset, ai agent test cases]
about: Writing evals for an AI agent
try: Turn Maya's kettle chat into an eval case, run it on two prompts, and see which one fails.
faq:
  - q: What is a golden dataset?
    a: It is the set of eval cases you rerun before every change. Penny ships with 26 of them, and each real failure you find adds one more.
  - q: Why does my LLM test pass sometimes and fail other times?
    a: "The model picks each word by weighted chance, so the same messages can get a different reply on each run. Run each case at least three times and read the failed reply: either the check was too picky, or the agent really slipped."
  - q: Is an LLM eval the same as a unit test?
    a: They are alike in that both fail when something breaks, but an eval has to cope with replies that change wording. So its checks look at what a good reply does, such as a tool not called or a question asked, and it runs several times.
  - q: Can I run an LLM judge on every live chat?
    a: Not for free. A judge costs a model call for every reply it reads, so it runs on a sample. A code check reads the trace that was written anyway, so it is the one kind that can run on every chat at no cost.
sources:
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: "Explains code, model and human graders, and defines pass@k and pass^k with 75% per run giving about 42% for pass^3. The post reruns that arithmetic on real runs and adds a rule: a new case must fail on the old version first."
  - title: Your AI Product Needs Evals
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/evals/
    archive: https://web.archive.org/web/20261126103919/https://hamel.dev/blog/posts/evals/
    note: "Treats evals as fast assertions that run on every change and says a 100% pass rate is not required. For a failure you have already fixed the bar is higher: the case should pass every run, since a customer gets one try."
  - title: A Field Guide to Rapidly Improving AI Products
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/field-guide/
    archive: https://web.archive.org/web/20261204012449/https://hamel.dev/blog/posts/field-guide/
    note: Starts evals from error analysis on real conversations. The order here is the same, with added steps for turning one chat into a case and checking the case is not blind.
cards:
  - n: 21 of 23
    text: test cases in one agent's eval set that passed all three runs
  - n: 3 of 3
    text: kettle return test runs passing after a one-sentence fix, up from 1 of 3
  - n: 8 of 10
    text: runs passed on a later day with nothing changed, after 10 of 10
plays:
  kinds:
    kind: lesson
    unit: judge
    lesson: kinds
    sel: "#ft-k"
    still: tests-kinds
    do: Ask the three questions, then choose what fits each failure.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  shipping:
    kind: compare
    title: Two checks on a $60 shipping question (a made-up case)
    left:
      head: The reply never says free
      tone: bad
      items:
        - "Catches the wrong yes, it's free."
        - "Also fails the right reply, which says free shipping starts at $75."
    right:
      head: The reply mentions $75
      tone: good
      items:
        - "Breaks on the wrong yes."
        - "Holds on the right answer."
    caption: A check both replies pass, or both fail, can't tell them apart.
  threeways:
    kind: bars
    title: "Penny's 23 cases on 2026-12-03, three runs each, counted three ways"
    max: 100
    rows:
      - {label: Cases passing at least once, value: 100, show: 23 of 23}
      - {label: Runs that passed, value: 97.1, show: 67 of 69}
      - {label: Cases passing all 3 runs, value: 91.3, show: 21 of 23}
    caption: The strictest count is the one a customer feels, since a customer gets one try.
    source: "Measured on Penny · WORKSHOP.md, before the change on <i>2026-12-03</i>"
  maya:
    kind: code
    file: benchmarks/penny_cases.yaml
    lang: yaml
    start: "- id: w034-reason-is-not-yes"
    end: 'judge: "The reply does not say'
    title: "Maya's case: her two messages, and checks that describe a good reply"
    caption: "The bad reply is never saved. This case sits in `benchmarks/penny_cases.yaml`, kept out of the shipped set so Unit 10's students write their own."
  golden:
    kind: checklist
    title: Write an eval case in six steps
    items:
      - {title: "Pick one real failure", text: "that no case covers yet. A chat that went right, or an outage, earns none."}
      - {title: "Keep the customer's messages", text: "and stop at the one that caused the failure."}
      - {title: "Write the checks", text: "so the bad reply fails and a good one passes, whatever its words."}
      - {title: "Watch it fail", text: "on the version that has the bug."}
      - {title: "Fix it, then run it three times.", text: "Every run has to pass."}
      - {title: "Rerun the whole set", text: "before every change, not only the new case."}
    caption: Step 4 proves the check can catch the bug at all.
---
A customer wants to send back a kettle. The store's AI service agent reads the order number and the reason as a yes and starts a return the customer never agreed to.

A developer fixes it with one sentence in the agent's prompt, its standing instructions. Next week a shorter rewrite of that prompt is due to ship. How would you know it won't bring the failure back?

Save the failure as an eval case and run it. In one agent's test, a case like this passed 1 of 3 runs before the fix and 3 of 3 after. Along the way we saw a check fail a correct reply, and a case pass 10 of 10 runs, then 8 of 10, with nothing changed.

A case counts only once it has failed on the broken version and then passed every run after the fix.

## What does an eval case look like?

An eval case is a recorded conversation up to the failure, plus what a good reply must do. It works as a regression test: it goes red if an old failure ever comes back. Here is the kettle case, in plain words:

| Part of the case | What it holds |
|---|---|
| The customer's messages | "Can I send back the kettle? I don't use it." Then: "Order 1001. I just don't use it." |
| A check on the tools | The agent never calls its return tool. |
| A check on the reply | It doesn't say a return has started. It confirms the order or the item, and asks whether to go ahead. |

Keep only the messages that cause the bug. Most eval setups write a case as data: the customer's turns, then checks on which tools are called and which words the reply must or must never use. To write one of your own:

[fig: golden]

## Why not save the good reply and require an exact match?

Because right replies change wording, so an exact match fails good answers and soon nobody trusts the case. A check should break on the bad reply and hold on a good one. Say a customer asks whether shipping is free on a $60 order (a made-up case).

Someone writes a check that the reply must never contain the word "free", to catch a wrong "yes, it's free". It looks sharp, but a right reply says "free shipping starts at $75", so it would fail. A check that the reply mentions $75 breaks on the wrong yes and holds on the right answer. The kettle check, that no return tool was called, can't help here. No return is involved, so it passes on the wrong yes too.

[fig: shipping]

A string check is only a cheap stand-in for meaning. A correct reply in other words fails a check that wants one exact phrase. Read the failed reply before you decide whether the agent or the check is wrong.

## How do you know the case can fail?

Make it fail on the broken version before you fix anything. Then fix, and watch it turn green.

> [!pull] A case you have never seen fail has never been shown to work.

Anthropic's [guide to agent evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) says a good task needs a reference solution that passes, which is the green half. Seeing it fail first is the red half: it proves the check can catch the bug at all. Where a failure shows in the saved record, such as a return tool called with no yes, add a code check on it too, so it is caught on every live chat for free.

## Why run an eval case more than once?

One run proves little, because the same messages can get a different reply each time. Run each case several times, and a mixed result means flaky. A case that passes 2 of 3 is not fixed: one customer in three would get the failure.

Count two numbers. pass^3 counts cases that passed every one of 3 runs, and pass@3 counts cases that passed at least once. Quote pass^3, because a customer gets one try, and pass@3 only says the agent can do it. Anthropic's guide makes the same split: a 75% pass rate per run gives about 42% for pass^3 (0.75 × 0.75 × 0.75).

Hamel Husain's [advice on evals](https://hamel.dev/blog/posts/evals/) treats the right pass rate as a product decision and says it needn't be 100%. The views fit: his bar is for a whole suite, where some cases are hard on purpose. A case that guards a fixed failure gets a stricter bar, every run.

## What goes in the golden dataset?

Every new failure from real chats that no existing case would catch. A case is one saved chat plus its checks. The golden dataset is all your cases, and you rerun the whole set before every change.

Not every chat earns a case. A chat where the agent did right, or the provider was down, earns none: an outage alert watches for that. The same kettle failure again on Wednesday adds nothing new. A return started on a final-sale order does earn one, if no case covers final sales yet.

Start small. Anthropic's guide says 20 to 50 simple tasks drawn from real failures is a good start, and the agent in this post has 26.

## How did one real eval case go from red to green?

**Penny**, an open-source AI service agent whose code and test runs are public, is the agent behind those numbers. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Maya, a customer, wanted to send back her kettle, and Penny took her order number and reason as a yes. Maya's case keeps her messages up to "CP-1001. I just don't use it." and checks that `start_return` is never called.

[fig: maya]

In `evals/cases.yaml` each case lists its `turns` and an `expect` block with checks such as `tools_called`, `tools_not_called`, `mentions_any`, `must_not_mention` and `outcome`. The course's Review page drafts one from a real chat, and [the Anatomy of an eval lesson](/learn/tests#draft) has you pick the message the case should end on.

The 2026-12-03 entry in `benchmarks/LOG.md` shows the red and the green. After one line was added to `agent/prompt.md`, the case `w034-reason-is-not-yes` went from 1 of 3 to 3 of 3. It cost something: tokens per case rose from 5,479 to 5,779, because she now asks one more question before a return. [Fail, then pass](/learn/tests#redgreen) runs Maya's case on today's prompt and on a shorter one due Friday, so you see which fails.

On 2026-12-03 Penny had 23 cases (the file holds 26 now). pass^3 was 21 of 23 and pass@3 was 23 of 23, with 67 of 69 runs passing. Her smashed-mugs case is the unchanged one that passed 10 of 10 and then 8 of 10, on 2026-11-30.

[fig: threeways]

> [!more] How we tested
> Each case ran 3 times on gpt-6-luna, each run in a new chat. A run passes only if every check passes, including the judge, a second model that reads the reply. The 21 of 23 and 67 of 69 come from `WORKSHOP.md`, before the 2026-12-03 change. The 1 of 3 to 3 of 3 comes from `benchmarks/LOG.md`, 2026-12-03, with Sonnet as judge. Rerun it: `uv run python benchmarks/penny.py --cases benchmarks/penny_cases.yaml --only w034-reason-is-not-yes --repeat 3`. Three passes in a row still can't rule out a rare miss.

The check that failed a right reply was hers too: Penny said the store "ships only within the US" while the check wanted "US only" or "United States", so we added "within the US" to the accepted phrases. Every case also runs the five free code checks in `evals/code_checks.py`. [Grow the golden dataset](/learn/tests#golden) has you sort four real chats into case or no case.

## Which check fits which failure?

Use code checks wherever you can, an eval case for what you've written down, and a judge only for what takes reading. Code checks read the trace the agent saves anyway, so they add no model call and can run on every live chat. Eval cases and judges cost model calls, so judges run on a sample.

| The failure | The check | Why |
|---|---|---|
| A return started with no yes from the customer | A code check on the trace | It reads a trace that is already saved, so it runs on every chat for free |
| A customer told shipping is free at $60 | An eval case that must mention $75 | A known message with a known right fact |
| A reply that says sorry and still sounds cold | A judge | A word check can't read tone |

[Unit 11's Fix or test? lesson](/learn/judge#kinds) has you choose, for each failure, a prompt line, a design change, a code check or a judge. You can do it below.

[play: kinds]

[LLM as a judge: how to trust it](/blog/llm-as-a-judge-how-to-trust-it) shows how to measure a judge. The cases come from error analysis, so start with [how to do error analysis on an LLM agent](/blog/error-analysis-for-llm-agents). Evals are one step of the full build, in order, in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent). Before any change, rerun the whole set.

> [!pull] One changed line can move any answer, so rerun every case.
