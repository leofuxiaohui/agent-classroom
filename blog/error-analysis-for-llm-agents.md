---
title: How do you do error analysis on an LLM agent?
seo_title: "Error analysis for LLM agents: read, note, count, fix"
crumb: Error analysis
description: Read a sample of real chats, note the first thing that went wrong in each, count by type, and fix the biggest group first, at the place its fix belongs.
question: how do you do error analysis on an llm agent
tldr: "Read a sample of real chats, write one line on the first thing that went wrong in each, then count the notes by type. Fix the biggest or costliest type first. Put the fix where it holds: money rules in code, wrong facts in the knowledge, judgment in the prompt. Stop reading when a new batch shows no new type."
dek: Read real chats, note the first thing that went wrong in each, then count by type. Five code checks flagged 9 of the 11 known failures in one set of Penny's chats, and the other two took reading.
kickers: ["01 / Beyond dashboards", "02 / Picking a sample", "03 / Read and count", "04 / Where fixes go", "05 / When to stop", "06 / From notes to evals"]
hero:
  file: error-analysis-for-llm-agents-hero.html
  text: "A row of apples on a shelf, two of them wormy and circled in gold, with a magnifying glass at the end."
unit: errors
lesson: read
date: 2026-12-06
updated: 2026-12-11
keywords: [error analysis llm, evaluate ai agent, read conversations, failure modes, ai agent debugging]
about: Error analysis for LLM agents
try: Read six chats from Penny's recorded pilot week, tag what went wrong in each, and see which group to fix first.
faq:
  - q: How many chats should I read to evaluate my AI agent?
    a: Read in batches of about ten to twenty and stop when a whole batch shows no new kind of failure. A hundred chats can hold two problems and twenty can hold five, so count the kinds of failure.
  - q: Should I read random chats or only the flagged ones?
    a: Both. Flagged chats show known problems, and a flag can fire when nothing went wrong, so read them too. Random chats are the only way to find a failure nobody has met yet.
  - q: Why do my dashboard numbers look fine when customers complain?
    a: A dashboard shows what you chose to measure. Penny's outcome called "answered" only means the model replied in words, so a wrong reply is counted the same as a right one.
  - q: Where should the fix for an AI agent mistake go?
    a: Where it will hold every time. A rule about money or data goes in code, a wrong fact goes in the knowledge base or article, and tone or judgment goes in the prompt, backed by an eval case.
sources:
  - title: A Field Guide to Rapidly Improving AI Products
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/field-guide/
    archive: https://web.archive.org/web/20261204012449/https://hamel.dev/blog/posts/field-guide/
    note: Shows the loop of open notes on real conversations, then counting by failure label, with three issues making up over 60% of one client's problems. It lets an LLM build the label list; here students name the groups from their own notes first, and we add where each fix goes.
  - title: Your AI Product Needs Evals
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/evals/
    archive: https://web.archive.org/web/20261126103919/https://hamel.dev/blog/posts/evals/
    note: Says to look at lots of data and to keep reading until you stop learning anything new. We agree on the stopping rule and add a worked example with Penny's pilot week.
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: Advises starting with 20 to 50 tasks drawn from real failures in your bug tracker or support queue. We add how to find those failures first, by reading a sample.
cards:
  - n: "153"
    text: pilot-week conversations for Penny, our example agent, with 202 customer messages
  - n: 9 of 11
    text: known failures the five code checks flagged on the day-one set
  - n: Over 60%
    text: of one client's product problems came from three issues, per Hamel Husain's guide
plays:
  why:
    kind: lesson
    unit: errors
    lesson: why
    sel: "#ea-w"
    still: errors-why
    do: "Read the week's numbers, then three chats that went wrong. Do the numbers show it?"
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  flag:
    kind: code
    file: evals/code_checks.py
    def: return_without_yes
    title: "One flag in code: a return with no yes from the customer"
    caption: "It reads the trace for a start_return and the message for a yes. It finds only what someone already saw go wrong, which is why the sample is mostly random."
  where:
    kind: compare
    title: Where each fix goes
    left:
      head: Code and knowledge, because they hold every time
      tone: good
      items:
        - "Final-sale returns (clearance items the store can't take back): a rule in check_return() with a test"
        - "A wrong $50 shipping line (made up here): correct the article once"
        - "Napkins for a skillet search: the catalog and its search"
    right:
      head: The prompt, for judgment
      items:
        - "Replies that feel stiff and long: tone is the prompt's job, backed by an eval case"
    caption: Four example failures sorted by where each fix goes. Three belong in code or knowledge and one in the prompt.
  daycheck:
    kind: bars
    math: 11 minus 9
    title: "Day-one set: failures marked by hand, and what the code checks caught"
    rows:
      - {label: Failures in the answer key, value: 11, show: "11"}
      - {label: Flagged by five code checks, value: 9, show: "9"}
      - {label: Missed, value: 2, show: "2"}
    caption: The two misses are worked out as 11 minus 9. Both were help-center searches that missed the answer, so they need reading.
    source: "30 recorded chats with a hand-written answer key, from WORKSHOP.md"
---
Penny is our example service agent, for Copper Pot, a made-up kitchen store. In the course's recorded pilot week she chatted with a small group of invited customers: 153 conversations, 202 customer messages. Every chart on the dashboard looks fine.

Somewhere in those chats something keeps going wrong, and nobody has found it yet. Error analysis is how you find it, and it starts with reading.

We read them. The pilot week held 5 returns of final-sale items, the clearance items the store can't take back, and no code check flagged one. On a smaller set of 30 chats with a hand-written answer key, five code checks caught 9 of the 11 known failures. The two they missed were both searches that never found the answer.

So read first, count the notes by type, and put each fix where it holds every time.

## Why read chats when the dashboard looks fine?

A dashboard counts what you thought to count, and reading shows you what you didn't think of. In Penny's loop, the outcome "answered" is set the moment the model replies in words, so it can't tell a right reply from a wrong one. If "answered" rises from 92 in 100 messages to 97, you can't say yet whether Penny got better. Fewer hand-offs can push it up too.

Dashboards still earn their place, because they tell you that something moved, such as hand-offs doubling overnight. Reading tells you what happened, so you need both. The course reads first, because you can't pick good numbers to watch until you have seen the real failures. Hamel Husain's [field guide to improving AI products](https://hamel.dev/blog/posts/field-guide/) makes the same case. In his view, generic metrics are "worse than useless".

Try it below, in [Unit 9's Why read chats lesson](/learn/errors#why), which sets a dashboard next to three chats that went wrong.

[play: why]

## Which chats do you read, random or flagged?

Draw a sample of about ten, mostly at random, and add the flagged and signalled chats.

Your chats come from your agent's logs or your chat tool's export: one row per chat in a spreadsheet, with a column for your note. The course supplies Penny's pilot week so you can practice first. To pick at random, number the chats and draw numbers (a random column in a spreadsheet works), so you don't just open the ones that look interesting.

A flag means a code check caught something, such as a return with no yes from the customer. A signal is a hint worth a look, such as a customer asking for a person.

[fig: flag]

Random picks matter because flags look backward. Every flag was written after someone saw a failure, so a failure nobody has met yet carries no mark. A random pick is the only way to land on one. A flagged chat is not always a failed one either, so it still needs reading. In [Unit 9's Random vs flagged lesson](/learn/errors#sample) you draw ten chats twice and count how many random picks carry no mark at all.

## How do you read a chat and count the problems?

For each chat, write one line on the first thing that went wrong, or "no problem", then count the notes by type. The first problem often causes the rest: a wrong search leads to a wrong answer, so note the search.

Write down what you saw. A guess at the fix narrows what you notice next. A chat can also be a failure when the final answer is right. Say Penny tells Jordan the return window correctly after her search found an article about gift cards (a made-up case). Mark it as a fail. The search failed and she coped, and next time she may not.

Then count. Say you have 12 notes and 7 are about final-sale returns. That group goes first, because it is the biggest and it costs money. When size and cost point different ways, a small group that loses money on every chat can go before a big one that only annoys.

Hamel's guide gives one example from a real client: three issues made up over 60% of that product's problems. That is one client's count, so read it as an illustration. You try this on six real pilot chats in [Unit 9's Read and count lesson](/learn/errors#read).

## Where does the fix for each failure go?

Put it where it will hold every time. Final-sale returns are the example. A rule about money belongs in code, such as `check_return()` in `agent/guardrails.py`, with a test. No code check flagged the pilot week's five, because nobody had written that check yet.

Say the shipping article still lists a $50 free-shipping line (made-up here; the store's real figure is $75) and Penny quotes it. She has quoted the article faithfully, and the article is wrong. Correct the article once and every answer drawn from it is right again. A prompt line with the right amount would leave the prompt and the article disagreeing.

If Penny searches for a cast iron skillet and gets linen napkins, the cause is the catalog and its search, and a "double-check" line in the prompt would change nothing. A customer who says her replies feel stiff and long is the prompt's job, because tone is judgment.

[fig: where]

> [!pull] Money rules go in code, wrong facts in knowledge, judgment in the prompt.

A prompt that keeps growing with rules is a sign that some of them belong in code. Code checks have limits too, and the day-one set shows where they run out. It is 30 recorded chats with a hand-written answer key that marks 11 of them as failures. Five automatic code checks in `evals/code_checks.py` flag 9 of those 11.

The two they miss are both help-center searches that missed the answer. In one, a customer asked whether the store ships to Canada. Penny suggested trying a Canadian address at checkout, although the shipping article says the store ships within the US only. Those need reading, and the fix goes in how she searches and what the knowledge holds. [Unit 9's Fix the right layer lesson](/learn/errors#fix) lets you place each fix yourself.

[fig: daycheck]

> [!more] How we tested
> The day-one set is 30 recorded chats from the pilot's first day, when Penny had a one-line prompt and no rules in code (`evals/day_one/`). The answer key (`evals/day_one/answer_key.yaml`) was written by hand and marks 11 as failures. The five code checks read the saved traces, so rerunning them calls no model: `uv run python evals/code_checks.py`. It ends with "the code checks flag 9 of the 11". Thirty chats is a small set, and we chose the checks after reading these chats, so 9 of 11 is a picture of what they miss, not a rate for new chats.

## How do you know you have read enough?

When a new batch shows no new kind of failure. Count kinds, not chats. If your first 20 chats showed four kinds of failure and the next 20 showed the same four, stop and write a test for each. Reading all the rest would mostly repeat what you found.

A round number such as one hundred chats says nothing about what you found. Anthropic's [guide to agent evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) suggests 20 to 50 tasks drawn from real failures as a start. The reading batches here are smaller, 10 to 20 chats. Redo the reading every week while the agent is new and after every release, because a new prompt or model brings new failures. [Unit 9's Do it for real lesson](/learn/errors#real) has you label at least 10 of the pilot chats in the Review page.

## What do you do with what you found?

Each failure you counted becomes an eval case, so it can't come back unnoticed. [How to write evals for an AI agent](/blog/how-to-write-evals-for-an-ai-agent) covers how. Each round also adds code checks, so next week's flags catch what this week's reading found.

Before you close a round on your own agent, check four things:

- Every chat you read has a one-line note and a type.
- The biggest group has a fix at its source, in code, knowledge or the prompt.
- That group has an eval case, and the case failed before the fix.
- The next batch showed no new type of failure.

Reading comes after you can open a single message's record, which [how to trace an AI agent](/blog/how-to-trace-an-ai-agent) covers. If you are putting the whole agent together, the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) is the place to start.

> [!pull] Reading finds the failures. Counting tells you which one to fix first.
