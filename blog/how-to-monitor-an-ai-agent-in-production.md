---
title: How do you monitor an AI agent in production?
seo_title: How to monitor an AI agent in production
crumb: Monitoring
description: Read health, cost and quality from your traces every day, watch p95 instead of the average, and set each alert line just above a normal day.
question: how to monitor an ai agent in production
tldr: Each day, read three things straight from your agent's traces, with no extra model call. Health is the error rate and the p95 wait. Cost is tokens per turn. Quality is what customers' behavior shows, such as saying it again in other words, plus code checks for broken rules. Then draw one alert line per number, just above its normal days.
dek: Read health, cost and quality from your traces, and draw each alert line just above a normal day. In Penny's pilot week one line caught the outage, and a code check caught what cost and speed missed.
kickers: ["01 / The daily read", "02 / The slow tail", "03 / Cost per turn", "04 / Quality signals", "05 / Judge or code", "06 / Alert lines", "07 / Your own agent"]
unit: watch
lesson: three
date: 2026-12-06
updated: 2026-12-11
keywords: [monitor ai agent in production, llm monitoring metrics, p95 latency, alert fatigue, tokens per turn]
about: Monitoring an AI support agent after launch
hero:
  file: how-to-monitor-an-ai-agent-in-production-hero.html
  text: "A night watchman carrying a glowing gold lantern walks past a long row of machines, each with its own dial."
try: Read Penny's recorded pilot week, find the day her model failed the most turns, and drag an alert line until it catches only the bad day.
faq:
  - q: What is p95, and why use it instead of the average?
    a: p95 is the wait that 95 turns in 100 finish within, so 1 turn in 20 is slower than that. A few very slow turns drag the average up, while p95 shows what your slowest customers felt.
  - q: Do I need an LLM judge to monitor quality?
    a: Not to start. Counts you can read from the traces for free (people asked for a person, a customer said it again, a code check failed) tell you which chats to open first. A judge call is a model call, so it costs money on every turn it grades.
  - q: How many alert lines do I need?
    a: "One for each number you act on, each set just above that number's normal days. Penny's Monitor page ships six: errors, loop limit, hand-offs, failed code checks, repeats and slow turns."
  - q: Can I monitor an agent without a tracing tool?
    a: Yes. Penny writes one JSON line per turn to a local file, and every number on her Monitor page comes from those lines. A tracing tool helps once you have many days of data, but the three questions stay the same.
sources:
  - title: Monitoring Distributed Systems
    by: Google SRE book
    url: https://sre.google/sre-book/monitoring-distributed-systems/
    archive: https://web.archive.org/web/20261208112533/https://sre.google/sre-book/monitoring-distributed-systems/
    note: Shows that averages hide the tail, that latency, errors, traffic and saturation are the signals to start with, and that noisy pages get ignored. We add Penny's recorded week, where one outage day crosses a line and quiet days don't, and the agent-specific quality signals.
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: Says offline evals come first and production monitoring takes over after launch, because real use reveals what test sets miss. We show what the monitoring side looks like on a small agent, with free checks on every trace.
cards:
  - n: 5.5 s
    text: p95 wait in Penny's pilot week, while the average was 3.6 seconds
  - n: 18.9%
    text: of Wednesday's turns hit an error, the day the model could not be reached
  - n: 10%
    text: fewer tokens per turn on Penny's shorter prompt (v2) than her first (v1)
plays:
  alerts:
    kind: lesson
    unit: watch
    lesson: alerts
    sel: "#wl-alerts"
    still: watch-alerts
    do: Pick a number, then drag its line and see which days of the pilot week would have alerted.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  wait:
    kind: bars
    title: Penny's wait per turn, pilot week (202 turns)
    max: 6
    rows:
      - {label: Median (p50), value: 2.4, show: 2.4 s}
      - {label: Average, value: 3.6, show: 3.6 s}
      - {label: p95, value: 5.5, show: 5.5 s}
    caption: Two very slow turns pull the average above most customers' wait. p95 shows the slow tail.
  lines:
    kind: code
    file: evals/monitor.py
    start: "ALERTS = {"
    end: "}"
    wrap: true
    title: "Penny's six alert lines"
    caption: "Each line reads one number from a day's traces and compares it with a limit. Move a limit once you know a normal day."
  days:
    kind: shot
    shot: monitor-days
    page: /monitor
    sel: "section.panel:has(#days)"
    click: ["text=Look around anyway"]
    title: Penny's pilot week, day by day, on the course's Monitor page
    alt: "The Monitor page's Day by day table for Penny's pilot week, Monday 16 to Sunday 22 November. Its rows are health (model errors, p50 and p95 time per turn), cost (tokens per turn) and quality (code-check flags, hand-offs). Wednesday's 19% model errors and the code-check flags from Tuesday to Saturday are shaded red. On a phone each day is a card that opens to the same numbers."
    caption: "Every number comes from the traces, with no model call. Red is a number over its alert line: Wednesday's outage, and a code-check flag on five of the seven days."
---
It's the Friday after the first pilot week of Penny, the support agent we build in our course for Copper Pot, a made-up kitchen store. The owner asks whether she's doing fine, and the only answer anyone has is "nobody complained". Nobody can read 153 conversations, and the invited customers don't fill in surveys.

So what do you look at? We read Penny's recorded week from her traces alone, with no extra model call. The average wait was 3.6 seconds, while the slowest 1 turn in 20 took 5.5 or more. One alert line caught Wednesday's outage. And after a prompt change, every return she started skipped the customer's yes, which no cost or speed number showed. Only a code check did.

Read health, cost and quality every day, and draw each alert line just above a normal day.

## What should I monitor on an AI agent every day?

Ask three questions: health, cost and quality. For health, did the model answer, and how long did the customer wait? For cost, what did each turn spend? A turn is one customer message and Penny's reply. Quality is whether Penny did the job, and it's the hard one. We read it from the customer's behavior in the chat, like asking for a person. None of the three needs a model call: see [how to trace an AI agent](/blog/how-to-trace-an-ai-agent) for what a trace contains.

Penny's monitoring code (`evals/monitor.py`) reads exactly that. Its `summarize()` function turns a group of traces into outcome rates, p50 and p95 wait (the wait that half of turns, and 95 in 100 turns, finished within), tokens in and out, and counts of code-check flags and customer signals. The `/monitor` page shows it by day and by version. On your own agent, write one record per turn with its outcome, duration and token counts, and group by day.

[fig: days]

The questions are close to the "golden signals" in [Google's SRE book](https://sre.google/sre-book/monitoring-distributed-systems/): latency, errors, traffic and saturation. The third question is what an agent adds. A wrong answer is a successful call, so no error counter sees it.

## Why watch p95 instead of the average?

Because a few very slow turns pull the average up past what most customers waited. In Penny's recorded pilot week (202 turns), the average was 3.6 seconds, the median (p50) 2.4 seconds and p95 5.5 seconds. The average was slower than 156 of the 202 turns, about three in four, because two turns took 64 seconds and 2 minutes.

[fig: wait]

p95 is the wait that 95 turns in 100 finish within, so 1 turn in 20 is slower. The customers who complain about waiting are in that slow tail. The SRE book makes the same point with a service whose average looks fine while 1% of requests take about five seconds.

In Penny's week the daily p95 went from 4.0 seconds on Friday to 6.2 on Saturday and 7.4 on Sunday. On those three days the daily median stayed between 2.1 and 2.4 seconds. That pattern means a few turns got slow while most customers waited about the same.

> [!more] How we read the week
> The week is saved data in the repo (`evals/first_week/traces.jsonl`): 153 conversations and 202 turns on Penny's three pilot-week prompts, v1 to v3. It is not a live store. `evals/monitor.py` computes every number from those traces, and no model is called. To see the wait numbers yourself: `uv run python -c "from evals import monitor; t = monitor.report(monitor.traces_for('first_week'))['total']; print(t['p50_ms'], t['mean_ms'], t['p95_ms'])"`. One week of 202 turns shows what the numbers look like, and tells you nothing about a normal week at another store.

## How do I tell a busy day from a more expensive agent?

Track tokens per turn. A token is a piece of a word, counted going into the model and coming out, and it's what you're billed for. The week's total grows with every customer, so a busy day looks expensive whatever the agent does. Divided by turns, the crowd drops out.

Penny, our support agent, started the week on a full prompt (v1) that averaged 4,231 tokens a turn. The shorter one (v2) averaged 3,801, about 10% fewer. Fewer tokens did not mean better: v2 also started every one of its returns before the customer said yes.

Only a change in what each turn reads or writes moves that number: a longer prompt, more help-center text pasted in, more tool calls. A price change moves the dollars and leaves the count alone. Set `LLM_PRICE_IN` and `LLM_PRICE_OUT` in `.env` and Monitor turns tokens into dollars for your model. Days on the same prompt still vary with what customers ask, so compare by version first.

## How do I measure quality when nobody rates the answers?

Count what customers and the code did, and use the counts to pick which chats to open. `evals/online.py` defines six signals: the customer asked for a person, said it again in other words, was handed off, hit a safety hand-off, saw an error, or hit the loop limit. In the pilot week, 14 customers asked for a person and 5 rephrased. Asking is read from the customer's words, while a hand-off is what Penny did. The week had 10 hand-off turns.

On top of those, the five free code checks in `evals/code_checks.py` run on every trace. They test rules the code should never let break, such as starting a return before the customer says yes. A signal counts what happened and not why. When Maya writes "No, I mean the napkins, not the kettle" (an example from [Unit 12's Smoke, not fire lesson](/learn/watch#quality)), she may have been vague, and Penny may have fixed it on the next turn. The signal can't tell you which. One read of the conversation can.

## Should an LLM judge score every turn?

Not at first. A judge call is a model call, so grading every turn costs about what answering it did, and a code check on the same turn is free. In Penny's pilot week, the code check `return_without_yes`, which flags a return started before the customer says yes, flagged all three returns that Friday's shorter prompt (v2) started. The old prompt had three flags too, but out of 11 returns.

Hand-offs rose from 1 of 113 turns on the old prompt (v1, Monday to Thursday) to 4 of 63 on the new one (v2, Friday and Saturday). The other 26 of the week's 202 turns were Sunday's rollback. That is still far under the 25% hand-off alert line on her Monitor page, so no behavior alert went off (the full story is in [how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely)).

> [!pull] A wrong answer is a successful call, so no error counter sees it.

A judge has a place: grading a rubric you have already checked against people (see [LLM as a judge: how to trust it](/blog/llm-as-a-judge-how-to-trust-it)). Start with the free counts, and add a judge later for the one question a rule can't answer.

## Where do I draw the alert line?

Just above a normal day, and no higher. An alert is a line you draw before trouble, like "tell me if more than 2% of a day's turns end in an error". Monitor, Penny's page of these numbers by day, ships six, and they are six lines in `evals/monitor.py`.

[fig: lines]

On the recorded pilot week, the error line caught the bad day: Wednesday 18 November, when the model couldn't be reached on 7 of 37 turns (18.9%). The failed-check line fired on five of the seven days, and it fired on three of the four old-prompt days too. The hand-off line (25%) and the slow line (10 seconds) never fired.

A line that never fires can't tell you about a bad day. One that fires most days trains you to stop reading it: alert fatigue. The SRE book's advice is that pages should be rare and urgent. Give each number its own line, and move it once you know what normal looks like. [Unit 12, on watching an agent,](/learn/watch#alerts) has you drag the lines on this same week. Try it below.

[play: alerts]

## What should you set up on your own agent?

Start with one number for each question, all read from your agent's traces, the saved record of each chat. Then set the line and open every chat it flags.

| Question | Number to read | First alert line | What it showed on Penny's week |
|---|---|---|---|
| Is it up and quick? | Error rate, p95 wait | Errors above 2%, p95 above 10 seconds | Wednesday's model outage: 18.9% |
| Is it getting dearer? | Tokens per turn, by version | None yet: learn a normal day first | Shorter prompt (v2): 10% fewer tokens |
| Is it doing the job? | Code-check flags (rules the code saw broken), hand-offs, repeats | Any flag, hand-offs above 25%, repeats above 10% | Three v2 returns without a yes |

The next unit, [Releases](/learn/change), uses the by-version view to ship changes safely. Monitoring is one stage of the full build in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] Draw each alert line just above a normal day.
