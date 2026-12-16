---
title: How do you write evals for an AI agent?
seo_title: "How to write evals for an AI agent: cases that go red first"
crumb: Evals
description: "Turn each failure into an eval case: the customer's messages up to the mistake, plus what a good reply must do. Make it fail first, then run it several times."
question: how do you write evals for an ai agent
tldr: "Turn each real failure into an eval case: the customer's messages up to the mistake, plus checks on what a good reply must do, whatever its exact words. Make the case fail on the bad version before you fix anything. Run it at least three times and call it fixed only when every run passes. Rerun the whole set before every change."
dek: Turn each failure into an eval case that fails on the bad version, and call it fixed only when every run passes. One kettle case went from passing 1 of 3 runs to 3 of 3 after a one-sentence fix.
kickers: ["01 / The eval case", "02 / Checks that fit", "03 / Red before green", "04 / More than once", "05 / The golden set", "06 / Choosing a check"]
hero:
  file: how-to-write-evals-for-an-ai-agent-hero.html
  text: "Three test tubes stand in a wooden rack, each filled to the same line with gold liquid, a gold tick above each one. A fourth slot is empty."
unit: tests
lesson: draft
date: 2026-12-06
updated: 2026-12-11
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
    text: shipped cases passing all three runs, while 67 of 69 runs passed
  - n: 3 of 3
    text: runs passing for the kettle-return case after one prompt sentence, from 1 of 3
  - n: 8 of 10
    text: runs passed for an unchanged case and prompt, one set after 10 of 10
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
    title: Two checks on Jordan's $60 shipping question (a made-up case)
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
    title: Before a case joins the golden dataset
    items:
      - {title: "It ends on the message that caused the failure", text: "and keeps only the customer's side."}
      - {title: "Its check fails the bad reply", text: "and passes a good one."}
      - {title: "It went red before the fix", text: "on the version that had the bug."}
      - {title: "It passes every run after the fix", text: "(3 of 3), not one lucky pass."}
      - {title: "It catches something new:", text: "a failure no existing case covers."}
      - {title: "The whole set reruns", text: "before every change, not only the new case."}
    caption: A chat where Penny did right, or where the provider was down, fails the last check and stays out.
---
Maya, who wants to send back her kettle, chatted with Penny on Tuesday. Penny is the service agent you build in our course, for Copper Pot, a made-up kitchen store. She took Maya's order number and her reason as a yes and started a return.

That chat ran on v1, Penny's full prompt. After the week, v1 got a one-sentence fix. Now v2, the shorter prompt the store owner asked for ([the story is here](/blog/how-to-ship-a-prompt-change-safely)), may go out on Friday. How would you know it won't bring the failure back?

We saved the failure as an eval case and ran it. Before the fix it passed 1 of 3 runs, and after one prompt sentence 3 of 3. Along the way one of our checks failed a correct reply, and a case with nothing changed passed 10 of 10 runs, then 8 of 10.

A case counts only once it has failed on the broken version and then passed every run after the fix.

## What is an eval case for an AI agent?

An eval case is a recorded conversation up to the failure, plus what a good reply must do. It works as a regression test: it goes red if an old failure ever comes back. For Maya, the case keeps her messages up to "CP-1001. I just don't use it." and checks that no return is started. The tool is `start_return`, and the check says it must not be called.

[fig: maya]

Keep only the messages that cause the bug. The case holds the customer's side, and its checks describe a good reply. In `evals/cases.yaml` each case lists its `turns` and an `expect` block with checks such as `tools_called`, `tools_not_called`, `mentions_any`, `must_not_mention` and `outcome`. In the course, the Review page has a "Turn into an eval case" button that drafts one from a real chat. [Unit 10's Anatomy of an eval lesson](/learn/tests#draft) has you pick the message the case should end on.

## Why not save the good reply and require an exact match?

Because right replies change wording, so an exact match fails good answers and soon nobody trusts the case. A check should break on the bad reply and hold on a good one. Say Jordan asks whether shipping is free on a $60 order (a made-up case).

Someone writes the check `must_not_mention: ['free']`, meaning the reply must never contain the word "free", to catch a wrong "yes, it's free". It looks sharp, but a right reply says "free shipping starts at $75", so it would fail. The check `mentions_any: ['$75']` breaks on the wrong yes and holds on the right answer. Maya's check, that Penny did not call `start_return`, can't help here. No return is involved, so it passes on the wrong yes too.

[fig: shipping]

A string check is only a cheap stand-in for meaning. In one of the course's own test runs, a case failed 1 run in 3 after we had fixed the agent. The trace showed a correct reply: Penny said it "ships only within the US" while the check wanted "US only" or "United States". The check was at fault, so we added "within the US" to the accepted phrases. Read the failed reply before you decide what to fix.

## How do you know the case can fail?

Make it fail on the broken version before you fix anything. Then fix, and watch it turn green.

> [!pull] A case you have never seen fail has never been shown to work.

In [Unit 10's Fail, then pass lesson](/learn/tests#redgreen) you run Maya's case, the kettle return chat where Penny, our service agent, started a return too early, once on today's prompt and once on a shorter prompt due to ship on Friday, and see which fails. Every case also runs the five free code checks in `evals/code_checks.py` (`return_without_yes` is one), so a fixed failure stays fixed. Anthropic's [guide to agent evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) says a good task needs a reference solution that passes, which is the green half. The course adds the red half.

## Why run an eval case more than once?

One run proves little, because the same messages can get a different reply each time. Run each case several times, and a mixed result means flaky. On 2026-11-30, with nothing changed, the smashed-mugs case passed 10 of 10 runs and then 8 of 10 (`benchmarks/LOG.md`). A case that passes 2 of 3 is not fixed: one customer in three would get the failure.

Penny's summary prints two numbers. `pass^3` counts cases that passed every one of 3 runs, and `pass@3` counts cases that passed at least once. In the 23 cases we measured on 2026-12-03, before the file grew to 26, pass^3 was 21 of 23 and pass@3 was 23 of 23, with 67 of 69 runs passing. Quote pass^3, because a customer gets one try, and pass@3 only says the agent can do it. Anthropic's guide makes the same split: a 75% pass rate per run gives about 42% for pass^3.

[fig: threeways]

Hamel Husain's [advice on evals](https://hamel.dev/blog/posts/evals/) treats the right pass rate as a product decision and says it needn't be 100%. The views fit: his bar is for a whole suite, where some cases are hard on purpose. A case that guards a fixed failure gets a stricter bar, every run.

The 2026-12-03 entry in `benchmarks/LOG.md` shows what that looks like. After one line was added to `agent/prompt.md`, the new case `w034-reason-is-not-yes` went from 1 of 3 to 3 of 3. The change cost something: tokens per case rose from 5,479 to 5,779, because she now asks one more question before a return. What it did to the other cases, and whether that is more than chance, is in the [post on pass^k](/blog/pass-k-eval-reliability).

> [!more] How we tested
> Each case ran 3 times on gpt-6-luna, each run in a new chat. A run passes only if every check passes, including the judge, a second model that reads the reply. The 21 of 23 and 67 of 69 come from `WORKSHOP.md`, before the 2026-12-03 change. The 1 of 3 to 3 of 3 comes from `benchmarks/LOG.md`, 2026-12-03, with Sonnet as judge. Rerun it: `uv run python benchmarks/penny.py --cases benchmarks/penny_cases.yaml --only w034-reason-is-not-yes --repeat 3`. Three passes in a row still can't rule out a rare miss.

## What goes in the golden dataset?

Every new failure from real chats that no existing case would catch. A case is one saved chat plus its checks. The golden dataset is the 26 cases shipped with Penny, our service agent, plus yours, and you rerun the whole set before every change.

Not every chat earns a case. A chat where Penny did right, or the provider was down, earns none, since the alert lines on Monitor watch outages. Maya, whose kettle return failed on Tuesday, chats again on Wednesday and fails the same way, so it adds nothing new. Sam, another customer, chatted about mugs from a final-sale order did earn one: Penny started that return too, and no case covers final sales.

Say a chat shows Penny telling a customer a shipped order can still be canceled, and no case covers canceling. Make the case first and then fix the prompt. [Unit 10's Grow the golden dataset lesson](/learn/tests#golden) asks you to sort four real chats this way.

[fig: golden]

## Which check fits which failure?

Use code checks wherever you can, an eval case for what you've written down, and a judge only for what takes reading. Code checks read the trace that Penny saves anyway, so they add no model call and can run on every live chat. Eval cases and judges cost model calls, so judges run on a sample.

| The failure | The check | Why |
|---|---|---|
| A return started with no yes from the customer | A code check on the trace | It reads a trace that is already saved, so it runs on every chat for free |
| Jordan told shipping is free at $60 | An eval case with `mentions_any: ['$75']` | A known message with a known right fact |
| A reply that says sorry and still sounds cold | A judge | A word check can't read tone |

[Unit 11's Fix or test? lesson](/learn/judge#kinds) has you choose, for each failure, a prompt line, a design change, a code check or a judge. You can do it below.

[play: kinds]

[LLM as a judge: how to trust it](/blog/llm-as-a-judge-how-to-trust-it) shows how to measure a judge. The cases come from error analysis, so start with [how to do error analysis on an LLM agent](/blog/error-analysis-for-llm-agents). Evals are one step of the full build, in order, in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent). Before any change, rerun the whole set.

> [!pull] One changed line can move any answer, so rerun every case.
