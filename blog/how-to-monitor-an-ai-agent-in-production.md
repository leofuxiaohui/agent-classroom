---
title: How do you monitor an AI agent in production?
seo_title: How to monitor an AI agent in production
crumb: Monitoring
description: Read health, cost and quality from your traces every day, watch p95 instead of the average, and set each alert line just above a normal day.
question: how to monitor an ai agent in production
tldr: Each day, read three things straight from your agent's traces, with no extra model call. Health is the error rate and the p95 wait. Cost is tokens per turn. Quality is what customers' behavior shows, such as saying it again in other words, plus code checks for broken rules. Then draw one alert line per number, just above its normal days.
dek: Read health, cost and quality from your traces, and draw each alert line just above a normal day. In one agent's recorded test week, one line caught an outage, and a code check caught what cost and speed missed.
kickers: ["01 / The daily read", "02 / The slow tail", "03 / Cost per turn", "04 / Quality signals", "05 / Alert lines", "06 / A real week", "07 / Your own agent"]
unit: watch
lesson: three
date: 2026-12-06
updated: 2026-12-18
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
    text: "the slowest 1 turn in 20 waited this long (p95); average 3.6 seconds"
  - n: 18.9%
    text: of Wednesday's turns hit an error, the day the model could not be reached
  - n: 10%
    text: fewer tokens per turn on one agent's shorter prompt than on its first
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
It's the Friday after an AI service agent's first week with real customers. The owner asks whether it's doing fine, and the only answer anyone has is "nobody complained". Nobody can read 150 conversations, and customers don't fill in surveys.

So what do you look at? The agent's traces answer it, with no extra model call. In one agent's recorded test week the average wait was 3.6 seconds, while 1 turn in 20 took 5.5 or more. After a prompt change, every return it started skipped the customer's yes. No cost or speed number showed that. Only a code check caught it: a rule written in code and run on each chat's saved record.

Read health, cost and quality every day, and draw each alert line just above a normal day.

## What should I monitor on an AI agent every day?

Ask three questions: health, cost and quality. For health, did the model answer, and how long did the customer wait? For cost, what did each turn spend? A turn is one customer message and the agent's reply. Quality is whether the agent did the job, and it's the hard one. You read it from the customer's behavior in the chat, like asking for a person. None of the three needs a model call: see [how to trace an AI agent](/blog/how-to-trace-an-ai-agent) for what a trace contains.

Write one record per turn with its outcome, duration and token counts, and group by day. From a day's records you get outcome rates, the median wait (p50: half of turns were faster) and the p95 wait (95 turns in 100 were faster), tokens in and out, and counts of flags and customer signals.

The questions are close to the "golden signals" in [Google's SRE book](https://sre.google/sre-book/monitoring-distributed-systems/): latency, errors, traffic and saturation. The third question is what an agent adds. A wrong answer is a successful call, so no error counter sees it.

## Why watch p95 instead of the average?

Because a few very slow turns pull the average up past what most customers waited. In that recorded week of 202 turns, the average was 3.6 seconds and the median (p50) 2.4, so about three turns in four were faster than the average. Two very slow turns, of 64 seconds and 2 minutes, pulled it up.

Past the p95 line sits the slowest 1 turn in 20. The customers who complain about waiting are in that slow tail. The SRE book makes the same point with a service whose average looks fine while 1% of requests take about five seconds.

Watch the daily p95 beside the daily median. If p95 climbs while the median holds, a few turns got slow while most customers waited about the same.

## How do I tell a busy day from a more expensive agent?

Track tokens per turn. A token is a piece of a word, counted going into the model and coming out, and it's what you're billed for. The week's total grows with every customer, so a busy day looks expensive whatever the agent does. Divided by turns, the crowd drops out.

Only a change in what each turn reads or writes moves that number: a longer prompt, more help-center text pasted in, more tool calls. A price change moves the dollars and leaves the count alone, so multiply by your model's prices for dollars. Days on the same prompt still vary with what customers ask, so compare by version first. Fewer tokens don't mean better, either: a shorter prompt can cost less and drop a rule.

## How do I measure quality when nobody rates the answers?

Count what customers and the code did, and use the counts to pick which chats to open. Useful signals: the customer asked for a person, said it again in other words, was handed off, hit a safety hand-off, saw an error, or hit the loop limit. Asking is read from the customer's words, while a hand-off is what the agent did.

On top of those, run free code checks on every trace. They test rules the code should never let break, such as starting a return before the customer says yes. A signal counts what happened and not why. When a customer writes "No, I mean the napkins, not the kettle", they may have been vague, and the agent may have fixed it on the next turn. One read of the conversation tells you which.

Should an LLM judge score every turn? Not at first. A judge call is a model call, so grading every turn costs about what answering it did, and a code check on the same turn is free. A judge has a place: grading a rubric you have already checked against people (see [LLM as a judge: how to trust it](/blog/llm-as-a-judge-how-to-trust-it)). Start with the free counts, and add a judge later for the one question a rule can't answer.

> [!pull] A wrong answer is a successful call, so no error counter sees it.

## Where do I draw the alert line?

Just above a normal day, and no higher. An alert is a line you draw before trouble, like "tell me if more than 2% of a day's turns end in an error".

A line that never fires can't tell you about a bad day. One that fires most days trains you to stop reading it: alert fatigue. The SRE book's advice is that pages should be rare and urgent. Give each number its own line, and move it once you know what normal looks like.

## What did one real agent's first week show?

**Penny**, an open-source AI service agent whose code and test runs are public, is the agent from the opening. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Her monitoring code, `evals/monitor.py`, turns a group of traces into these numbers with `summarize()`, and the course's `/monitor` page shows them by day and by version.

[fig: days]

Her recorded pilot week had 153 conversations and 202 turns, with p95 at 5.5 seconds against the 3.6-second average. The daily p95 went from 4.0 seconds on Friday to 6.2 on Saturday and 7.4 on Sunday, while the daily median stayed between 2.1 and 2.4 seconds.

[fig: wait]

> [!more] How we read the week
> The week is saved data in the repo (`evals/first_week/traces.jsonl`): 153 conversations and 202 turns on Penny's three pilot-week prompts, v1 to v3. It is not a live store. `evals/monitor.py` computes every number from those traces, and no model is called. To see the wait numbers yourself: `uv run python -c "from evals import monitor; t = monitor.report(monitor.traces_for('first_week'))['total']; print(t['p50_ms'], t['mean_ms'], t['p95_ms'])"`. One week of 202 turns shows what the numbers look like, and tells you nothing about a normal week at another store.

Her full prompt (v1) averaged 4,231 tokens a turn and the shorter v2 averaged 3,801, about 10% fewer. Yet the code check `return_without_yes`, which flags a return started before the customer said yes, flagged all three returns v2 started. On v1 it flagged three of 11. Her Monitor page turns tokens into dollars once you give it your model's prices. Her six signals are in `evals/online.py`: in the week 14 customers asked for a person and 5 rephrased.

Hand-offs rose from 1 of 113 turns on v1 to 4 of 63 on v2, far under her 25% hand-off line, so no behavior alert went off ([how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely) has the story). Her six alert lines sit in `evals/monitor.py`.

[fig: lines]

The error line caught the bad day: Wednesday 18 November, when the model couldn't be reached on 7 of 37 turns (18.9%). The failed-check line fired on five of the seven days, including three of the four days on the old prompt. That line is any flag at all, since each flag is a broken rule worth reading. The hand-off line (25%) and the slow line (10 seconds) never fired. [Unit 12, on watching an agent,](/learn/watch#alerts) has you drag the lines on this same week. Try it below.

[play: alerts]

## What should you set up on your own agent?

Start with one number for each question, all read from your agent's traces, the saved record of each chat. Then set the line and open every chat it flags. The free [LLM trace viewer](/tools/trace) draws one flagged chat's trace span by span, so you can see the step that went wrong.

| Question | Number to read | First alert line | What it showed on Penny's week |
|---|---|---|---|
| Is it up and quick? | Error rate, p95 wait | Errors above 2%, p95 above 10 seconds | Wednesday's model outage: 18.9% |
| Is it getting dearer? | Tokens per turn, by version | None yet: learn a normal day first | Shorter prompt (v2): 10% fewer tokens |
| Is it doing the job? | Code-check flags (rules the code saw broken), hand-offs, repeats | Any flag, hand-offs above 25%, repeats above 10% | Three v2 returns without a yes |

The next unit, [Releases](/learn/change), uses the by-version view to ship changes safely. Monitoring is one stage of the full build in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] Draw each alert line just above a normal day.
