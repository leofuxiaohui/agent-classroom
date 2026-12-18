---
title: How do you measure an AI support agent's ROI?
seo_title: How to measure an AI support agent's ROI
crumb: Value
description: Count resolved chats and reopens instead of containment, read CSAT as the few who answer, divide cost by fixes, and write the stop line first in the case.
question: how to measure ai support agent roi
tldr: Count the problems your agent fixed, not the chats it finished. A chat back about the same thing within 48 hours is a reopen. Read CSAT as the voice of the few who answer. Divide model plus hand-off cost by resolved chats for cost per resolution. Write a one-page case with the stop line first, plus guard numbers, figures that must not drop, such as safety chats reaching a person.
dek: Count the problems the agent fixed, not the chats it finished, and divide model plus hand-off cost by resolved chats. In a made-up example week, 80% looked contained and only 70% were resolved.
kickers: ["01 / Resolved or ended", "02 / Containment", "03 / CSAT", "04 / Cost per fix", "05 / A real agent", "06 / The case"]
hero:
  file: how-to-measure-an-ai-support-agent-roi-hero.html
  text: "A long seesaw balances level, with a tall stack of gold coins at one end and five people in headsets at the other."
unit: value
lesson: resolved
date: 2026-12-06
updated: 2026-12-15
keywords: [ai support agent roi, resolution rate vs containment, csat bias chatbot, cost per resolution, reopen rate]
about: Measuring whether an AI support agent pays off
try: Mark four chats that all ended looking resolved as reopens or not by the 48-hour rule, then put your own team's cost per ticket into the cost per resolution sum.
faq:
  - q: What is the difference between resolution rate and containment?
    a: Containment is the share of chats that never reached a person. Resolution rate is the share where the problem was fixed. In the lesson's made-up week, 80% were contained and 70% resolved, so 10 points of customers gave up or came back. Report resolution with containment beside it.
  - q: Why is CSAT misleading for a chatbot?
    a: Few customers answer the survey, and the ones who do lean to strong feelings. An average of 4.6 from 8% of customers is true of that 8% and silent about the other 92%. These two numbers are examples from the lesson and are made up.
  - q: How long should the reopen window be?
    a: Long enough to catch the problems that weren't fixed, and set before you see the numbers. The course uses 48 hours, which is its own choice. A longer window catches more unfixed problems, and more new ones too.
  - q: What goes first in an AI agent business case?
    a: "The stop line: what would make you roll back. Written before launch, it already says what to do in a bad week, before anyone has a number to defend."
sources:
  - title: "ROI of AI Customer Service: 2026 Benchmarks & Data"
    by: Fin (Intercom)
    url: https://fin.ai/learn/roi-ai-customer-service-agents-benchmarks
    archive: https://web.archive.org/web/20260721012042/https://fin.ai/learn/roi-ai-customer-service-agents-benchmarks
    note: A vendor page that says the return depends on autonomous resolution rate and not on deflection or containment, which we agree with. We differ by showing how to count a resolution yourself with a reopen rule and by writing the stop line before any ROI claim. Treat its vendor benchmarks with care.
  - title: Positivity Bias in Customer Satisfaction Ratings
    by: Park, Cha and Rhim (The Web Conference 2018)
    url: https://arxiv.org/abs/1803.03346
    archive: https://web.archive.org/web/20251214182423/https://arxiv.org/abs/1803.03346
    note: A study of more than 170,000 Samsung chat sessions, where only 16.2% of customers answered the survey and the answers were mostly positive. Its model of the silent sessions says most would have scored lower. We pair CSAT with reopens, which count the silent customers too.
cards:
  - n: 70%
    text: resolved in a made-up example week, against 80% contained
  - n: 48 hours
    text: the window in which a return chat about the same thing is a reopen
  - n: $0.25
    text: added per chat by hand-offs, in a made-up example at $5 a ticket
plays:
  reopen:
    kind: lesson
    unit: value
    lesson: resolved
    sel: "#vl-reopen"
    still: value-resolved
    do: Read what each customer did next, mark each chat a reopen or not by the 48-hour rule, and watch the resolution rate.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  reopen:
    kind: steps
    title: "Maya's napkins: a chat that ended and was not resolved"
    steps:
      - {title: "Maya asks where her napkins are", text: "Penny says Thursday and the chat closes."}
      - {title: "30 hours later", text: "They still have not come, so Maya files a ticket."}
      - {title: "Inside the 48-hour window", text: "The first chat counts as a reopen."}
    caption: Made-up customer from the lesson. A dashboard sees the first chat end with thanks and nothing later, so it counts a fix.
  contained:
    kind: bars
    title: One made-up example week, counted two ways
    max: 100
    rows:
      - {label: Contained, value: 80, show: 80%}
      - {label: Resolved, value: 70, show: 70%}
    gap: 10-point gap
    caption: The 10-point gap is customers who left stuck or came back. Made-up numbers.
  cost:
    kind: bars
    title: Cost added per conversation, model and hand-offs (made-up ticket cost)
    max: 0.25
    math: "$0.14 per 1,000 conversations is $0.00014 each; 1 chat in 20 handed off at $5 a ticket is $0.25"
    rows:
      - {label: Model, value: 0.00014, show: "$0.00014"}
      - {label: Hand-offs, value: 0.25, show: "$0.25", per: 5}
    ring: 2
    slider: {label: Chats handed off, min: 1, max: 20, value: 5, unit: "%", prefix: "$", digits: 2, say: "At {s}% handed off, hand-offs add {last} a conversation."}
    caption: Worked out from one agent's measured $0.14 per 1,000 conversations and an invented $5 ticket. The hand-offs are most of the cost.
---
A month after launch, the dashboard says your AI service agent handled every chat it touched. The owner asks a harder question: how many problems did it fix, and is it worth what it costs?

The service agent we measured for this post cost about $0.14 in model fees per 1,000 test conversations. Against a person's time that is tiny, so the hand-offs decide the bill.

So count the problems the agent fixed. Some numbers below are made-up examples, and each says so where it appears. The measured ones name their source.

## How do I tell a resolved chat from one that only ended?

Count a chat as resolved only if the customer doesn't come back about the same thing within a window, say 48 hours. A dashboard sees a chat end with "thanks" and can't see what happens later. If the same customer writes back about the same problem inside the window, the first chat was a reopen.

No standard sets the window; 48 hours is a common pick. A longer window catches more problems that were never fixed, but it also counts more customers who come back with a fresh problem. If you pick the window after you've seen the results, you can make the number say what you want, so choose it first.

Take a customer who asks where their napkins are, gets "Thursday" and closes the chat. They file a ticket 30 hours later because the napkins still haven't come. The first chat was a reopen. Leave it out and the resolution rate credits the agent with a fix that never happened.

## Why does containment make an agent look better than it is?

Containment counts every chat that never reached a person, including the ones where the customer gave up. In a made-up example week, 80% of chats were contained and 70% resolved. The 10-point gap is customers who left stuck or came back. Report the resolved number with contained beside it, because the gap between them is the news.

[fig: contained]

> [!pull] Containment counts the chats that ended. Resolution counts the problems that got fixed.

Fin is Intercom's AI support agent, and its page on [AI customer service ROI](https://fin.ai/learn/roi-ai-customer-service-agents-benchmarks) says the return depends on autonomous resolution and not on deflection or containment. It's a vendor's page, so read its benchmarks with that in mind. We add a rule for counting a resolution that you can check in code.

## What does a CSAT score tell me?

It tells you how the customers who answered feel. CSAT is a 1 to 5 score from the survey after a chat, and often fewer than 1 in 10 customers answer it. Take a made-up example: 8% answer, averaging 4.6. The 4.6 is true of that 8% and silent about the other 92%, and the stuck customers mostly don't answer.

Those who do answer lean to strong feelings, delighted or angry. A [study of more than 170,000 Samsung chat sessions](https://arxiv.org/abs/1803.03346) found that only 16.2% of customers answered the survey. Most of those answers were positive. The customers who stayed silent would likely have scored lower. So read CSAT next to the reopens, which count the silent customers too. Read the low scores word for word, because they say what to fix. The 4.6 is a real signal from a small group, and it doesn't prove the rest are happy.

## How do I calculate cost per resolution?

Add the month's model cost and the cost of the chats the agent hands to a person, then divide by the chats it resolved. Divide by every chat and you get cost per chat, which counts the chats that fixed nothing as if they were worth something. The ROI comparison is cost per resolution against what a person costs to resolve the same chat.

The hand-offs are most of the cost. At the measured $0.14 per 1,000 conversations, the model is $0.00014 a conversation. To see the size of it, take a made-up ticket cost: a person handling a ticket costs $5. Suppose 1 chat in 20 is handed off. Then the hand-offs add $5 ÷ 20 = $0.25 a conversation, over a thousand times the model. To use your own figures, multiply your handed-off share by your cost per ticket, or put them in the free [ROI calculator](/tools/roi), which shows every line of the sum.

[fig: cost]

A good hand-off, with the order number already asked for, saves more than a cheaper model could.

## How do these numbers look on one real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, is the agent whose cost opened this post. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. The made-up example week, the 8% who answer the survey and the 48-hour window all come from [Unit 15's first lesson](/learn/value#resolved). It gives you four chats that all ended looking resolved, and you mark each as a reopen or not. In the lesson, the napkins customer is Maya.

[fig: reopen]

[play: reopen]

The course's code does not compute these numbers yet. No script in its repo computes resolution rate, reopens, CSAT or cost per resolution: the unit's calculators do that sum on the page. Monitor counts hand-offs and the `rephrased` signal, a customer asking the same thing again, but not reopens (see [how to monitor an AI agent in production](/blog/how-to-monitor-an-ai-agent-in-production)). So read a few repeat chats by hand, and make each one an eval case.

In Penny's recorded pilot week (153 conversations, 202 turns), 14 customers asked for a person and 5 rephrased. 10 of the 202 turns ended in a hand-off, close to the made-up 1 in 20.

> [!more] How we tested
> The $0.14 comes from the 2026-12-01 entry in `benchmarks/LOG.md`: Penny on `gpt-6-luna`, 23 cases run three times each with the Skills switch off, as billed with the reply cache on. The run folder is `benchmarks/runs/2026-12-01-0931-penny-skills-off`. To rerun the 23 cases: `uv run python evals/run_evals.py --repeat 3`. Eval chats are short, so a live bill may differ. The $5 ticket and the 1 in 20 are invented, and no real store's bill was measured.

Put your own team's cost per ticket into [the cost lesson's sum](/learn/value#cost) and compare.

## What goes in the business case, and what goes first?

Four lines on one page, plus guard numbers, the figures that mustn't drop while another rises. The lines are the job Penny, our service agent, is there to do, the number she's judged by, the results so far, and what would make you stop. Write the stop line first. Written before launch, it already says what to do in a bad week, before anyone has a number to defend. It's the same stop rule as in [how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely).

Containment, the share of chats that never reach a person, rises if she never hands off. So one guard number says every hazard chat, a chat about something dangerous such as a customer reporting a kettle that sparks, still reaches a person. Another says reopens aren't climbing. Cheaper per fix settles the case only if those hold.

| Line | What goes on it | Penny's example |
|---|---|---|
| Stop line | The number that makes you roll back, written first | Reopens climbing past the level you set before launch |
| The job | The one problem she is there to fix | Returns and order questions at Copper Pot |
| Judged by | The number she's judged by | Resolved chats, with containment beside it |
| Results so far | What that number says now | 70% resolved against 80% contained, in the made-up week |
| Guard numbers | Figures that must not drop | Hazard chats reaching a person, reopens not climbing |

[The case lesson](/learn/value#case) has you fill one in. Measuring value is the last step of the build, and the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) shows the steps before it. Its unit closes the core course; the Advanced units open with [fixing it in code](/learn/fix). [The launch checklist](/blog/ai-agent-launch-checklist) covers what has to hold on launch night.

> [!pull] Cheaper per fix wins only while hazard chats still reach a person.
