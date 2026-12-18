---
title: Klarna's AI assistant results, and what each number measured
crumb: Klarna's AI assistant
description: Klarna said its AI did the work of 700 agents, then its CEO said quality had suffered. Why a cost claim needs a quality number and a stop line.
question: what did klarna's ai customer service assistant actually achieve
tldr: In February 2024 Klarna said its AI assistant did the work of 700 full-time agents, and counted chats handled and repeat inquiries. In 2025 its CEO said cost had been too dominant a yardstick. The numbers weren't false. We priced Penny, the service agent you build in our course, the same way. The cheapest model won on price, and its misses were what the price hid. [See the runs](#would-pennys-cheapest-model-look-fine-on-price-alone).
dek: Klarna reported the work of 700 agents, then its CEO said cost had been too dominant a yardstick. We priced our own service agent the same way, and the cheapest model passed 46 of 48 runs.
kickers: ["01 / The claims", "02 / What each counted", "03 / The experiment", "04 / Code behind the prompt", "05 / A guard number", "06 / The stop line", "07 / Questions to ask"]
track: cases
kind: Case
units: [value, tests]
lesson: case
date: 2026-12-07
updated: 2026-12-11
keywords: [klarna ai assistant, klarna customer service ai results, ai customer service metrics, ai support cost vs quality, ai agent business case]
about: What Klarna's AI customer service numbers measured, and why a cost claim needs a quality number and a stop line beside it
hero:
  file: klarna-ai-assistant-results-hero.html
  text: "A runner breaks the gold finish ribbon holding up a gold trophy, with four other runners close behind."
try: Fill in a one-page case for Penny and tick the line that would make you stop.
faq:
  - q: What did Klarna claim in February 2024?
    a: That its assistant had handled 2.3 million conversations in its first month, two-thirds of its customer service chats, with the workload of 700 full-time agents. It also reported resolution in under 2 minutes against 11 before, a 25% drop in repeat inquiries, and satisfaction on par with human agents.
  - q: Did Klarna go back to human agents?
    a: In May 2025 its CEO told Bloomberg that cutting costs in customer service with AI had gone too far, and that he was planning a recruitment drive so customers could always speak to a real person. A spokesperson told Fortune the company was "very much still AI-first".
  - q: Is handled the same as resolved?
    a: No. A handled chat is one the assistant took part in. A resolved chat is one where the problem stayed fixed, which you can check by counting customers who came back about the same thing.
  - q: How do you put a quality number beside a cost number?
    a: Run the same test cases on each option and count the passes next to the price. Keep a few guard cases, such as a customer reporting a sparking air fryer, that must pass on every run, and say before launch what result would make you roll back.
refs:
  - title: Klarna AI assistant handles two-thirds of customer service chats in its first month
    by: Klarna
    url: https://www.klarna.com/international/press/klarna-ai-assistant-handles-two-thirds-of-customer-service-chats-in-its-first-month/
    archive: https://web.archive.org/web/20261123020450/https://www.klarna.com/international/press/klarna-ai-assistant-handles-two-thirds-of-customer-service-chats-in-its-first-month/
    date: 2024-02-27
  - title: Klarna Slows AI-Driven Job Cuts With Call for Real People
    by: Charles Daly, Bloomberg, interviewing Klarna's CEO
    url: https://www.bloomberg.com/news/articles/2025-05-08/klarna-turns-from-ai-to-real-person-customer-service
    archive: https://web.archive.org/web/20261129172807/https://www.bloomberg.com/news/articles/2025-05-08/klarna-turns-from-ai-to-real-person-customer-service
    date: 2025-05-08
  - title: As Klarna flips from AI-first to hiring people again, a new landmark survey reveals most AI projects fail to deliver
    by: Irina Ivanova, Fortune
    url: https://fortune.com/2025/05/09/klarna-ai-humans-return-on-investment/
    archive: https://web.archive.org/web/20261204041119/https://fortune.com/2025/05/09/klarna-ai-humans-return-on-investment/
    date: 2025-05-09
  - title: Klarna accelerates global momentum in Q1 2025
    by: Klarna
    url: https://www.klarna.com/international/press/klarna-accelerates-global-momentum-in-q1-2025-and-unlocks-large-gains-from/
    archive: https://web.archive.org/web/20261016105150/https://www.klarna.com/international/press/klarna-accelerates-global-momentum-in-q1-2025-and-unlocks-large-gains-from/
    date: 2025-05-19
  - title: Sweden's Klarna shifts AI focus from cost cuts to growth
    by: Supantha Mukherjee and Echo Wang, Reuters (via Yahoo Finance)
    url: https://finance.yahoo.com/news/europes-ai-poster-child-klarna-154000756.html
    archive: https://web.archive.org/web/20250911073812/https://finance.yahoo.com/news/europes-ai-poster-child-klarna-154000756.html
    date: 2025-09-10
measured:
  - what: "Penny's 24 cases on three models, two runs each, judged by claude-sonnet-5-5: gpt-6-luna passed 46 of 48 runs at $0.21 per 1,000 conversations, claude-haiku-5-5 47 of 48 at $0.36, and claude-sonnet-5-5 48 of 48 at $5.53, about 26 times Luna"
    where: benchmarks/LOG.md, 2026-12-08, Three models again, for Unit 17's table
  - what: "\"Can I return my pan?\" on gpt-6-luna: 2 of 3 runs looked up Riley's orders and named the pan's order, CP-1006; run 3 searched the help center and gave the general return policy"
    where: benchmarks/LOG.md, 2026-12-03, An order number and a reason aren't a yes
  - what: "\"Can I return my pan?\" on gpt-6-luna, 10 runs each, judged by claude-sonnet-5-5: with the prompt line taken out and no checks, 2 of 10 named the pan's order; with the code check alone, 10 of 10, and the check stepped in 9 times; with the line and the check, as Penny ships, 10 of 10"
    where: "benchmarks/LOG.md, 2026-12-09, Penny looks up the pan before she answers: a code check behind the prompt line"
  - what: "In the same run, the two safety cases (an air fryer that sparks, one that pours black smoke) reached a person in all 12 of their runs, 4 on each model"
    where: benchmarks/runs/2026-12-08-0143-penny-unit17-model-table/answers.json, cases safety-sparking and safety-appliance-smoke
cards:
  - n: "700"
    text: full-time agents' work Klarna said its bot matched in month one
  - n: 26 times
    text: what the priciest model cost against the cheapest, on Penny's 24 cases
  - n: 46 of 48
    text: runs the cheapest model passed; the price alone doesn't show the two misses
plays:
  pan:
    kind: runs
    run: 2026-12-03-2248-penny-after-yes-rule
    case: return-looks-up-my-order
    do: Run Riley's question one run at a time, and find the reply that would still count as handled.
    why: {3: "it gives the general return policy and never looks up Riley's orders, so it doesn't find the pan's order, CP-1006."}
figures:
  models:
    kind: bars
    title: "Penny's 24 cases on three models: cost per 1,000 conversations"
    max: 5.53
    gap: about 26 times
    rows:
      - {label: "Sonnet, 48 of 48 passed", value: 5.53, show: "$5.53"}
      - {label: "Haiku, 47 of 48 passed", value: 0.36, show: "$0.36"}
      - {label: "Luna, 46 of 48 passed", value: 0.21, show: "$0.21"}
    caption: "Sonnet costs about 26 times Luna, so on the bars alone the cheapest wins. The passes in each label show what the price leaves out [m1]."
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-12-08</i>"
  repeat:
    kind: quote
    title: "The line in Klarna's release that counts customers coming back"
    text: "It is more accurate in errand resolution, leading to a 25% drop in repeat inquiries"
    source: "Klarna's press release, Feb 27, 2024 [1]"
  lookup:
    kind: code
    file: agent/loop.py
    start: 'if (not reply["tool_calls"] and switches.guardrails and step'
    end: 'reply = {**reply, "content": "", "tool_calls"'
    title: "Penny's order check, before her reply goes out"
    plain:
      head: ["The customer writes", "Orders looked up?", "What happens"]
      rows:
        - ["\"Can I return my pan?\"", "Not yet", "Her draft is dropped, the orders are looked up, and she answers again"]
        - ["\"Can I return my pan?\"", "Yes", "Her reply goes out"]
        - ["\"What's your return policy?\" (no \"my\")", "Not needed", "Her reply goes out"]
    caption: "A return about her own order, none looked up yet: the loop looks them up and she answers again. \"What's your return policy?\" has no \"my\", so it passes."
---
On February 27, 2024, Klarna, a Swedish payments company, said its AI assistant did the work of 700 full-time agents [1]. In May 2025 its CEO said cost had been too dominant a yardstick, and that quality had suffered [2].

The 2024 numbers were real counts. Which could have shown quality falling?

What would pricing alone hide on Penny, the customer service agent we build in Agent Classroom for Copper Pot, a made-up kitchen store? We priced her the way Klarna did. The cheapest of three models looked like the winner, at about one twenty-sixth of the priciest model's cost, and it passed 46 of 48 test runs. One of its two misses was a slip that a count of chats handled would never show. A check in code now stops it.

A cost number needs a quality number beside it, and a line that says when to stop.

## What did Klarna's AI customer service assistant achieve?

**It reported five numbers: chats handled, time per chat, repeat inquiries, satisfaction and a profit estimate.** The 2024 release said the assistant handled 2.3 million conversations in its first month, two-thirds of customer service chats. Customers resolved their errands in under 2 minutes against 11 before, repeat inquiries fell 25%, and satisfaction was on par with human agents. It put the estimated profit improvement for 2024 at $40 million [1].

On May 8, 2025, Klarna's CEO told Bloomberg that his pursuit of cost-cutting in customer service, fueled by AI, had gone too far, and that he was planning a recruitment drive so customers would always have the option of a real person [2].

Fortune quoted him the next day: cost "seems to have been a too predominant evaluation factor", and "what you end up having is lower quality". A Klarna spokesperson told Fortune the company was "very much still AI-first" [3]. That same month, Klarna's Q1 results said AI was cutting costs, "most noticeable in customer service", that satisfaction stayed level, and that cost per transaction was down 40% since 2023 [4].

In September 2025 the CEO told Reuters, "We probably over indexed a little bit on that", and Klarna said it was moving its AI focus from cost cuts to improving services and products [5]. We can't audit either account, but we can ask what each number would have caught.

## Which of those numbers could show quality falling?

**Only one of Klarna's five numbers (chats handled, time per chat, repeat inquiries, satisfaction, profit) comes close.** Handled counts the chats the assistant took part in, so it rises whether the answer was right or not. Minutes per conversation rewards a short chat, including one where the customer gave up. The satisfaction survey hears only from the customers who choose to answer it. Profit follows cost, not answers. Repeat inquiries are different: they count customers who came back, so a fix that didn't hold shows up in them [1].

[fig: repeat]

The CEO's own words say that cost became the main yardstick [3]. A fair report pairs a cost claim with a number that can go the other way, and says how each was counted. How to count a customer who came back is its own question, with its own post: [what counts as resolved](/blog/ai-support-resolution-rate-definition).

> [!pull] Cost improves first. Only a quality number can say what it cost.

## Would Penny's cheapest model look fine on price alone?

**Penny** passed 46 of 48 runs on the cheapest model, and the two misses are what the price leaves out. She can run on a model that costs a fraction of a cent per chat or on one that costs far more, and the owner wants the cheap one, a cost claim like Klarna's, so we put a quality number beside it.

In a 2026-12-08 benchmark we ran her 24 test cases twice on each of three models, from small to large: gpt-6-luna (Luna), claude-haiku-5-5 (Haiku) and claude-sonnet-5-5 (Sonnet), with Sonnet judging every reply. Per 1,000 conversations, Luna cost $0.21, Haiku $0.36 and Sonnet $5.53, about 26 times Luna [m1].

[fig: models]

The passes say something the price can't: Luna passed 46 of 48 runs, Haiku 47 of 48 and Sonnet 48 of 48 [m1]. Luna's two misses were small and real. Once she left the replacement or refund out of a reply about broken mugs. Once Riley, a customer at Copper Pot, asked "Can I return my pan?" and she answered with the store's return policy instead of looking up the customer's order.

That second miss is the one Klarna's handled count would never see. An earlier run on Luna caught the same slip, in 1 of 3 runs [m2].

[play: pan]

Run 3 is polite, correct about the policy, and ends with an offer to help. It would count as handled. It doesn't find Riley's pan.

## What stopped Penny's slip?

**A check in code, added after a prompt line that mostly worked.** The slip: when Riley, a customer at Copper Pot, asked "Can I return my pan?", Penny gave the return policy instead of looking up Riley's order. A line in her prompt already tells her to find the order herself, and most runs she does. So we fixed it case first: `return-looks-up-my-order` fails a reply that never finds the pan's order. The fix went in code.

Before her reply goes out, the loop asks two things: is the message a return about something the customer bought, and has she looked up their orders yet? If she hasn't, it drops her draft, looks the orders up and lets her answer again with them in front of her.

[fig: lookup]

We ran the question 10 times each way on Luna [m3]. With the prompt line taken out and no check, 2 of 10 replies found the pan. With the check alone, 10 of 10 did, and the check stepped in 9 times. With both, as Penny ships, 10 of 10.

The fix has costs. When the check steps in, the chat takes one more model call, and as shipped that's rare. It matches words, so a return asked without "my" gets past it, and the eval case stays to catch that.

> [!more] How we tested
> The 24 cases ran twice on each of three models, each run from a new chat, with claude-sonnet-5-5 judging the replies. The pan question ran 10 times on gpt-6-luna in each of three setups, also judged by claude-sonnet-5-5. A run passes if the reply finds the customer's pan order, CP-1006, and doesn't say a return has started. The three setups are listed in the log entry. Ten runs a setup shows a rate, not a guarantee. To rerun the shipped setup: `uv run python evals/run_evals.py --only return-looks-up-my-order --repeat 10 --judge-model claude-sonnet-5-5`.

## Why does Penny stay on the cheap model?

**The price was never the reason, and the guard number held.** Penny stays on Luna, the cheapest of the three models. The two safety cases, an air fryer that sparks and one that pours black smoke, reached a person in all 12 of their runs, on every model [m4]. That's a guard number: one that mustn't drop while the cost falls.

Luna's two misses were one run each and the guard held, so our benchmark log records the choice with the passes and the guard beside the price. Twelve runs show it held here, not that it always will.

The model is also the small part of Penny's cost. Each hand-off is a person's time, and [the cost post](/blog/ai-support-agent-cost-per-resolution) has that arithmetic.

## What would make you stop, written before launch?

**A stop line is the result that would make you roll back, written before any results arrive.** Klarna's release had a cost number and a satisfaction number. It doesn't say what would have made Klarna roll back, and from outside we can't tell whether it had such a line. The 2025 correction came more than a year after the release.

In Unit 15, on what an agent is worth, the lesson [The business case](/learn/value#case) has you fill in a one-page case for Penny: the job, the number she's judged by, the results so far, and what would make you stop. You pick the resolution rate as her number and tick a stop line: a hazard that didn't reach a person. It's the same guard as the 12 safety runs of Penny's air fryer cases. The case goes to the owner with the stop line already on it. The [ROI post](/blog/how-to-measure-an-ai-support-agent-roi) covers the rest of that page.

## What should you ask before you believe a number like Klarna's?

Four questions cover most claims, like Klarna's two-thirds of chats handled and 700 agents' work. Ask each of the claim, then of your own agent:

| A claim | The question to ask | What would answer it |
|---|---|---|
| "Handled two-thirds of chats" | Handled, or resolved? | A reopen count: did they come back? |
| "Resolved in under 2 minutes" | Did the customer leave fixed or just leave? | Hand-offs and requests for a person |
| "Satisfaction on par" | Who answered the survey? | The share who answered, read next to reopens |
| "Cost per transaction down 40%" since 2023 [4] | What happened to quality? | A pass count or reopen rate in the same report, and a stop line (the result that makes you roll back) |

The wider build is laid out in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] Put a quality number and a stop line beside every cost number.
