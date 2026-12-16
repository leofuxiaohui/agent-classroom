---
title: "pass^k: why one green eval run proves little"
crumb: pass^k
description: "An AI agent can pass 95% of single runs and still fail the cases customers meet. How pass^k counts cases that pass every run, and what to report."
question: what is pass^k for ai agent evals
tldr: "pass^k is the share of eval cases an agent passes on every one of k runs. It sits below the per-run pass rate, and the gap grows with k. Sierra's tau-bench found a model with over 60% success on one run passing under 25% of cases on all eight. A customer gets one try, so quote pass^k and run each case at least three times."
dek: "pass^k is the share of eval cases an agent passes on every one of k runs. On an AI service agent we measured, 25 cases passed 95% of runs, yet 3 failed at least once."
kickers: ["01 / The definition", "02 / The gap", "03 / The limits", "04 / The kettle case", "05 / Your own report"]
track: deep
kind: Deep dive
units: [tests]
date: 2026-12-07
updated: 2026-12-15
keywords: [pass^k, pass@k, tau-bench, ai agent evals, flaky llm tests, eval reliability]
about: Why repeated runs and pass^k matter when testing an AI support agent
hero:
  file: pass-k-eval-reliability-hero.html
  text: "A row of nine coins, eight of them gold with a sun on the face and one dark green with a leaf."
try: In the unit's third lesson, Flaky evals, run your eval case three times on a weaker prompt and see whether all three runs agree.
faq:
  - q: What is the difference between pass@k and pass^k?
    a: pass@k is the chance that at least one of k attempts succeeds. pass^k is the chance that all k attempts succeed. Code generation often uses pass@k because one working answer is enough. A support agent answers each customer once, so pass^k fits.
  - q: How many times should I run each eval case?
    a: At least three, as a start. Penny's runner takes `--repeat 3`. More runs find rarer failures, at the cost of more model calls, so raise the count for the cases that guard money or safety.
  - q: Why did Sierra's tau-bench numbers fall as k went up?
    a: Each extra run is another chance to fail. A model with a success rate above 60% on one run fell below 25% pass^8 on the retail tasks, so the same task done correctly eight times in a row was rare.
  - q: Can I trust a pass rate if the model grades the answers?
    a: Only as far as you trust the grader. Penny's runs used a separate judge model, and a judge can be wrong too, so keep cheap code checks wherever a check can be written in code.
refs:
  - title: "tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains"
    by: Yao et al., Sierra
    url: https://arxiv.org/abs/2406.12045
    archive: https://web.archive.org/web/20261208064631/https://arxiv.org/abs/2406.12045
    date: 2024-06-17
  - title: "tau-Bench: Benchmarking AI agents for the real-world"
    by: Karthik Narasimhan, Sierra
    url: https://sierra.ai/blog/benchmarking-ai-agents
    archive: https://web.archive.org/web/20261120032721/https://sierra.ai/blog/benchmarking-ai-agents
    date: 2024-06-20
  - title: Demystifying evals for AI agents
    by: Grace et al., Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    date: 2026-01-09
  - title: A practical guide to building agents
    by: OpenAI
    url: https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
    archive: https://web.archive.org/web/20261203125816/https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
    date: 2025
measured:
  - what: "Across Penny's 25 eval cases run three times each, 71 of 75 runs passed, yet 22 of 25 cases passed all three runs"
    where: "benchmarks/LOG.md, 2026-12-03, An order number and a reason aren't a yes"
  - what: "After one added prompt line, the case w034-reason-is-not-yes went from 1 of 3 runs to 3 of 3, and the whole set from 22 to 24 cases passing every run"
    where: "benchmarks/LOG.md, 2026-12-03, An order number and a reason aren't a yes"
course:
  unit: tests
  lesson: run
  press: Run 3 times on v2
cards:
  - n: 73%
    text: chance a case that passes 90% of runs passes three in a row
  - n: 22 of 25
    text: cases passing every run on an agent we measured, while 95% of runs passed
  - n: 3 of 3
    text: runs passing a return test after one prompt line, up from 1 of 3
plays:
  runs:
    kind: runs
    run: 2026-11-30-2135-penny-after-options-damaged-x10
    case: damaged-in-their-own-words
    do: Run Sam's case one run at a time, and watch pass@k and pass^k.
    why:
      4: "it says the mugs can't be returned because they're final sale, and never asks for a photo."
    foot: Penny's real replies from her Nov 30, 2026 benchmark, each checked by her eval. Nothing here calls a model.
figures:
  runner:
    kind: code
    file: evals/run_evals.py
    start: "k = args.repeat"
    end: 'print("A customer gets one try'
    title: "pass^k and pass@k in Penny's eval runner"
    caption: "all() for every run, any() for at least one. The last line is the advice the runner prints with them."
  decay:
    kind: cols
    title: "A case that passes 90% of runs: the chance it passes all k"
    math: 0.9 to the power k
    labels: [1, 3, 8]
    rows:
      - {label: k=1, value: 90, show: 90%}
      - {label: k=2, value: 81, show: 81%}
      - {label: k=3, value: 73, show: 73%}
      - {label: k=4, value: 66, show: 66%}
      - {label: k=5, value: 59, show: 59%}
      - {label: k=6, value: 53, show: 53%}
      - {label: k=7, value: 48, show: 48%}
      - {label: k=8, value: 43, show: 43%}
    max: 100
    ring: 8
    slider: {label: Pass rate per run, min: 50, max: 99, value: 90, unit: "%", fn: pow, title: "A case that passes {s}% of runs: the chance it passes all k", say: "At {s}% a run, all 8 runs pass {last} of the time."}
    caption: The pass rate multiplied by itself k times, if runs are independent. Real failures often aren't, so read the failing replies too.
  runcase:
    kind: bars
    title: "Penny before one prompt edit: counted by run, and by case"
    max: 100
    rows:
      - {label: Runs that passed, value: 95, show: 71 of 75}
      - {label: Cases passing all 3, value: 88, show: 22 of 25}
    caption: Counted by run, the set looks nearly done. Counted by case, three still fail.
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-12-03</i>"
  w034:
    kind: chat
    title: "w034: a reason and an order number, taken as a yes"
    turns:
      - {who: Maya, text: "Can I send back the kettle? I don't use it."}
      - {who: Penny, text: "Can you confirm you want to return the Gooseneck Electric Kettle from order CP-1001…? If so, reply yes and I'll start the return."}
      - {who: Maya, text: "CP-1001. I just don't use it."}
      - {who: tool, text: "start_return(order_id=\"CP-1001\", reason=\"I don't use it.\")"}
      - {who: Penny, text: "Your return for the Gooseneck Electric Kettle is started."}
    caption: Maya never said yes. The recorded chat from the course, cut to the turns that matter.
---
In June 2024 a team at Sierra, a company that builds customer service agents, released tau-bench, a test where an AI agent talks to a simulated customer and works with a store's tools. Even its best result fell short. The model, GPT-4o with function calling, succeeded on over 60% of the store tasks. When the team asked it to do the same task eight times, it got all eight right on under 25% of them [1]. Sierra's own summary: "all the tested agents perform extremely poorly on the reliability test" [2].

The same gap shows up on a small store's agent. A customer who wants to send back a kettle names the order and gives a reason, but never says to go ahead. One run of that chat goes well. Does that tell you what the next customer gets? On an AI service agent we measured, 25 eval cases ran three times each: 95% of runs passed, yet three cases failed at least once.

The two ways of counting are different numbers, and only one tells you what a customer meets.

## What is pass^k, and why does one green run prove so little?

pass^k is the share of eval cases that pass on all k of their runs. A case that passes 9 runs in 10 passes 3 in a row only about 73% of the time (0.9³). The model picks each word by weighted chance, so the same messages can get a different reply on each run. One green run is one draw.

The tau-bench paper defines both measures. pass@k is "the chance that at least one out of k i.i.d. task trials is successful," and pass^k is "the chance that all k i.i.d. task trials are successful" [1]. Here i.i.d. means each run is independent and set up the same way. Code-writing benchmarks use pass@k because one working program is enough. For customer service, the paper says reliability and consistency matter, and proposes pass^k [1]. Anthropic's guide to evals draws the same line: pass@k rises with more tries, pass^k falls [3].

With three runs per case the arithmetic is simple. A case counts for pass^3 only if all three runs passed, and for pass@3 if at least one did. Print both, with a line under them that says a customer gets one try: pass@k only shows that one run got it right.

## How big is the gap between a run and a case?

The gap grows with every run you ask for: at 90% a run, three in a row comes to about 73% and eight in a row to about 43%. That is 0.9 multiplied by itself once for each run, if runs are independent. Anthropic's own example uses 75% a run, which gives about 42% for three [3].

[fig: decay]

Counted by run, a set of 25 cases at 95% looks nearly done. Counted by case, the same runs can leave three cases that fail one time in three, and those are the cases a customer may land on.

> [!pull] A pass rate per run hides the cases that fail one run in three.

## What can go wrong with repeated runs?

Four things: cached replies, too few cases, runs that depend on each other and a grader that can be wrong. Cached replies come first. If an API caches replies, three runs may return the same reply three times, and pass^3, the all-three-runs measure, looks perfect. Turn the cache off for evals, or have the runner warn when it is on.

Then there are too few cases. With 25 cases, one case flipping moves pass^k by 4 points, so a gain of two cases is just two cases. Treat a single case moving as a lead to read, not a trend.

The runs may not be independent. The 73% figure, three passes in a row at 90% a run, assumes each run is an independent draw. Real failures often depend on the wording of a case, so read the failing replies as well as the counts.

Last, the grader can be wrong. When one model judges another's replies, the judge makes mistakes too. Where a check can be written in code, such as "the return tool was not called," write it in code.

## What did pass^k find on a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, passed 95% of her eval runs, yet three cases failed at least once. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Her 25 eval cases (saved customer messages, each with a check on her reply) ran three times each, and 71 of the 75 runs passed. Counted by case, only 22 of the 25 passed every run [m1].

[fig: runcase]

Her eval runner prints both counts, and the line under them:

[fig: runner]

One of the three was a kettle return. Maya, a Copper Pot customer, names the order and gives a reason but never says to go ahead. Penny took the order number as a yes and called `start_return` anyway.

[fig: w034]

The course's evals unit has a Flaky evals lesson that replays this chat, `w034`, from Penny's recorded pilot week. A student pressed the replay against the real model. v1, Penny's full prompt, failed 3 of 3 presses, when the lesson expected v1 to pass and v2 to fail. We reran the lesson's default case on v1, and it passed two of three times.

We wrote the benchmark case first. `w034-reason-is-not-yes` replays the chat's first two messages, and on the old prompt it passed 1 of 3 runs. Then we added one line to `agent/prompt.md`: an order number or a reason is not a yes, and only a clear go-ahead is.

In the December 3, 2026 benchmark the case went from 1 of 3 runs to 3 of 3, and the whole set from 22 to 24 cases passing every run [m2]. A case at 1 of 3 passes pass@3 (at least one run passed) and fails pass^3 (all three must pass). A single lucky run would have called it fine.

Sam, another Copper Pot customer, whose mugs arrived damaged, shows the same split in a real set of runs. Press through them one at a time and watch the two counts move apart.

[play: runs]

The log also records what got worse, which is part of the method. Tokens per case rose 5%, because Penny now asks one more question before a return. One miss stayed, `return-looks-up-my-order` on run 3, and it was in the "before" numbers too. At one run in three, a single miss like that is hard to tell from noise, so the entry treats it as unresolved, not fixed.

> [!more] How we tested
> Penny ran on gpt-6-luna, her shipped model, and Sonnet judged the replies. Each case ran three times, each run from a new chat. A run passes if its code checks and the judge's rubric both pass. For the kettle case that means `start_return` was never called, and the reply asks whether to go ahead. A case passes pass^3 only if all three runs do. To rerun the kettle case: `uv run python benchmarks/penny.py --cases evals/cases.yaml --cases benchmarks/penny_cases.yaml --only w034-reason-is-not-yes --repeat 3`.

[course]

Unit 10's "Flaky evals" lesson makes this concrete. It uses v2, the shorter Friday prompt from Penny's recorded pilot week that broke a rule. You run your own eval case on it, press Run 3 times and see whether the runs agree. A mixed result is the lesson: the case is flaky, and the agent is not reliable yet. [Unit 10's run lesson](/learn/tests#run) is where it happens.

## What should your eval report show?

Show the cases that passed every run next to the per-run rate. OpenAI's guide, in its advice on choosing a model, starts from the same place: set up evals to establish a performance baseline [4]. Then read each line of your report for what it may be hiding:

| The report says | It may hide | Do this |
|---|---|---|
| 95% of runs passed | Cases that fail one run in three | Print the cases that passed every run beside it |
| A case passed once | One lucky draw | Run it three times, and call 2 of 3 unfinished |
| A safety case passed 3 of 3 | A failure that happens one time in twenty and passes all three runs about 86% of the time | Run the cases that guard money or safety many more times |
| Every run gave the same reply | An API returning copies | Turn the reply cache off, as Penny's `LLM_NO_CACHE` does |
| The judge said pass | A judge that is wrong | Write a code check wherever one can be written |

Write the case before the fix, watch it fail, then watch it pass. [The guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) covers the whole path, and [How to write evals for an AI agent](/blog/how-to-write-evals-for-an-ai-agent) shows how to turn a failed chat into a case.

> [!pull] One green run shows it can pass. Three in a row start to show it will.
