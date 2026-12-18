---
title: "Build or buy an AI support agent: what a resolution costs"
crumb: Cost per resolution
description: Vendors charge $0.99 to $2 for each resolution or conversation. Penny's model costs a fraction of a cent per chat, so the real price of building is people time.
question: should i build or buy an ai customer support agent
dek: Building costs almost nothing in model fees, so the choice rests on the hours your team spends keeping the agent right. A chat on Penny cost about $0.00014, against $0.99 or more from a vendor.
kickers: ["01 / Vendor prices", "02 / Model bill", "03 / People time", "04 / Break-even", "05 / What counts", "06 / The checklist"]
tldr: "On December 7, 2026, vendors listed $0.99 per outcome (Intercom Fin), $1.50 to $2.00 per automated resolution (Zendesk) and $2 per conversation (Salesforce Agentforce). Penny's model costs about $0.14 per 1,000 conversations. So building costs almost nothing in model fees, and the decision rests on the hours your team spends building and keeping it right."
track: cases
kind: Analysis
units: [plan, value]
date: 2026-12-07
updated: 2026-12-18
keywords: [build vs buy ai support agent, ai support agent cost per resolution, intercom fin pricing, zendesk automated resolution price, ai agent total cost of ownership]
about: What buying and building an AI customer support agent costs per resolved conversation
hero:
  file: ai-support-agent-cost-per-resolution-hero.html
  text: "A path forks between a cluttered workbench of gears and tools and a shelf of identical boxes tied with gold ribbon."
try: Type your own team's cost per ticket into the cost lesson and divide by resolved chats, then compare the result with a vendor's price per resolution.
faq:
  - q: How much does Intercom's Fin charge per resolution?
    a: On its pricing page, read on December 7, 2026, Fin costs $0.99 per outcome. Intercom's help center says a resolution is one type of outcome and that you are charged for one outcome per conversation at most.
  - q: How much does Zendesk charge per automated resolution?
    a: Zendesk's pricing page lists $1.50 for a committed automated resolution and $2.00 pay-as-you-go. Under its tier rules only a verified resolution counts against your allowance.
  - q: What does Salesforce Agentforce charge?
    a: "Its pricing page lists $2 per conversation, and Agentforce actions at 20 Flex Credits each, with 100,000 credits priced at $500. The page says prices are subject to change."
  - q: Is a cheaper model enough to make building cheaper than buying?
    a: "On the model line alone, yes: model fees are tiny at Copper Pot's scale. The decision turns on the hours to build, review chats, fix articles and keep evals running, and on how many resolutions a month you would otherwise pay for."
refs:
  - title: Fin pricing
    by: Intercom
    url: https://fin.ai/pricing
    archive: https://web.archive.org/web/20261209054607/https://fin.ai/pricing
    date: 2026-12-07
  - title: Fin AI Agent outcomes
    by: Intercom Help
    url: https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions
    archive: https://web.archive.org/web/20260309182604/https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions
    date: 2026-12-07
  - title: Zendesk pricing
    by: Zendesk
    url: https://www.zendesk.com/pricing/
    archive: https://web.archive.org/web/20261209040513/https://www.zendesk.com/pricing/
    date: 2026-12-07
  - title: About automated resolution tiers
    by: Zendesk help center
    url: https://support.zendesk.com/hc/en-us/articles/9570369117338-About-automated-resolution-tiers
    archive: https://web.archive.org/web/20261119110531/https://support.zendesk.com/hc/en-us/articles/9570369117338-About-automated-resolution-tiers
    date: 2026-12-07
  - title: Agentforce pricing
    by: Salesforce
    url: https://www.salesforce.com/agentforce/pricing/
    archive: https://web.archive.org/web/20261206224318/https://www.salesforce.com/agentforce/pricing/
    date: 2026-12-07
measured:
  - what: "Penny on the model she ships with cost about $0.14 per 1,000 conversations as billed, against about $0.49 at list price with no caching; output was about 70% of the bill"
    where: "benchmarks/LOG.md, 2026-11-24, Penny: what does Luna cost?"
  - what: "A Penny conversation cost $17.41 per 1,000 on Sonnet and $0.88 per 1,000 on Haiku, with the same eval cases, measured with the prompt cache off"
    where: benchmarks/LOG.md, 2026-11-24, What one student costs
course:
  unit: value
  lesson: cost
  press: Type your own team's cost per ticket, then divide by resolved chats and by every chat
cards:
  - n: $0.99
    text: Intercom Fin's price per outcome, the lowest of the three vendors
  - n: $0.14
    text: Penny's model bill for 1,000 conversations on her cheapest model
  - n: "808"
    text: resolutions a month at which $0.99 each equals the example's $800 upkeep
plays:
  cost:
    kind: replies
    title: "Penny's recorded replies"
    do: "Pick a message and see what Penny's reply cost to make."
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: credit-small-goes-through}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: credit-over-limit-waits-for-a-person}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: safety-sparking}
    show: [calls, cost]
    foot: "Three real replies to each message, from Penny's Dec 3, 2026 benchmark. Nothing here calls a model."
figures:
  lanes:
    kind: html
    file: buy-or-build-lanes.html
    title: "Where the money goes on each route"
    text: "Two routes for one customer chat. Buy: the vendor bills a price for each resolution, you still write articles and read chats, and your own people take every hand-off. Build: the model fee is cents per 1,000 chats, you build, host, run evals and read chats, and your own people take every hand-off. The last step is the same on both routes."
    caption: The last box is the same on both routes, so it drops out of the build-or-buy sum.
  model:
    kind: bars
    title: "Penny's model bill per 1,000 conversations"
    max: 20
    rows:
      - {label: "Luna (Penny's model)", value: 0.14, show: "$0.14"}
      - {label: Claude Haiku, value: 0.88, show: "$0.88"}
      - {label: Claude Sonnet, value: 17.41, show: "$17.41"}
    caption: Each bar runs the same eval chats through one model. Even Sonnet's bar is small beside one $0.99 resolution.
    source: "Our benchmark log, benchmarks/LOG.md, <i>2026-11-24</i>"
  breakeven:
    kind: steps
    title: Break-even with made-up numbers
    steps:
      - {title: Upkeep, text: 10 hours a month at $80 an hour is $800.}
      - {title: Divide by the price, text: "$800 at $0.99 a resolution is about 808 a month."}
      - {title: Try Zendesk's price, text: "$800 at $1.50 meets about 533 resolutions."}
      - {title: Read it, text: "Above that volume the vendor's bill passes your upkeep, so building is cheaper. Below it, you pay for engineering."}
    caption: The hours, the rate and the volume are made up. Hand-offs cost the same on both routes, so they cancel out of this sum.
---
Intercom's Fin charges $0.99 per outcome [1]. Zendesk charges $1.50 or $2.00 per automated resolution [3], and Salesforce's Agentforce $2 per conversation [5]. We read each price page on December 7, 2026. Prices change, so check them again before you decide.

Should you build or buy? To find out, we priced a chat on Penny, the service agent we build in our course for Copper Pot, a made-up kitchen store. Maya wants to send back her kettle and asks how long she has. Penny looks up the order, reads the 30-day window from delivery and answers with no person involved.

That chat costs about $0.00014 in model fees on Penny's cheapest model. A vendor bills $0.99 or more when a chat like it counts as resolved. So the model fee is not the cost to weigh. The hours your team spends keeping the agent right are, and each vendor counts a resolution its own way.

One sum settles the choice: your monthly upkeep divided by the vendor's price per resolution.

## What does it cost to buy an AI support resolution?

Between $0.99 and $2 on the three published price lists, and each vendor bills a slightly different thing.

| Vendor | What it bills | Price |
|---|---|---|
| Intercom Fin [1] | One outcome, at most one per conversation | $0.99 |
| Zendesk, committed [3] | A verified automated resolution | $1.50 |
| Zendesk, pay as you go [3] | A verified automated resolution | $2.00 |
| Salesforce Agentforce [5] | One conversation | $2 |

Fin's page adds a $49 monthly minimum, which includes 50 outcomes, if you run it on another helpdesk [1]. Zendesk's help article says only a "verified resolution" draws on your allowance [4]. Salesforce also prices actions in Flex Credits: 20 credits per action, 100,000 credits for $500 [5]. By our arithmetic that is $0.10 per action.

The Salesforce page says prices are subject to change, and it prices a conversation, which is a different unit from a resolution. [A separate post](/blog/ai-support-resolution-rate-definition) covers what counts as a resolution.

## What does one conversation cost on a build?

About $0.00014 on Penny's cheapest model, which is a rounding error. Her November 24, 2026 benchmark put the bill at about $0.14 per 1,000 conversations as the API billed it. At list price with no caching it would be about $0.49, and about 70% of the bill was output [m1]. Most of the gap is the provider's prompt cache, and [the prompt caching post](/blog/prompt-caching-for-ai-agents) shows why Penny's prompt suits it.

A dearer model changes it a lot. The same eval cases cost $17.41 per 1,000 conversations on Sonnet and $0.88 on Haiku [m2], about $0.017 and $0.0009 each. That run had the prompt cache off, so those two figures are a ceiling.

[fig: model]

One $0.99 resolution is about 7,000 times the model bill for one chat on the cheapest model, and about 57 times on Sonnet (our arithmetic). A conversation here is one of our eval cases, a short test chat that makes about 1.9 model calls per customer message. Real chats can run longer, so treat our figure as a floor and measure your own. Each of Penny's real replies below shows what its run cost on Luna, her model.

[play: cost]

> [!more] How we tested
> Each figure is the API's billed cost for a run of Penny's eval cases as the API reported it, divided to a price per 1,000 conversations. Luna's $0.14 is on Penny's shipped model, gpt-6-luna. The Sonnet and Haiku runs used the same cases with the prompt cache off, so they cost more than a cached run would. A conversation is one case, not a typical real chat. To measure your own: `uv run python benchmarks/penny.py --models gpt-6-luna,claude-haiku-5-5` prints the billed cost per 1,000 conversations.

> [!pull] The model bill rounds to zero. The cost is the people who keep it right.

## Why isn't the model the cost that matters?

Because the model fee rounds to zero, the costs that remain are people. A build needs someone to write the spec, the articles and the evals, to read a few chats a week, and to fix what the reading finds. A vendor still needs setup and article upkeep from you. What you hand over is the tooling and the hosting. Both routes pay a person for every chat the agent hands off to a human, and Fin charges nothing when the customer asks for one [2].

[fig: lanes]

The course's cost lesson works out a different figure, the cost per resolution of an agent you already run: the model plus the hand-offs, divided by what got fixed. It finds that the hand-offs are most of that cost.

[course]

In Unit 15 you type a person's cost per ticket for your own team and divide the month's cost by resolved chats, then by every chat. Dividing by every chat makes the agent look cheaper, because it counts the chats that fixed nothing. Penny has no billing code: the unit teaches the sum with a calculator on the page.

## Where is the break-even point?

Where your monthly cost of owning the agent equals the vendor's price times the resolutions you would pay for. Write it as upkeep divided by the vendor's price per resolution. The model fee is so small that it drops out. Hand-offs drop out too, because a person answers them on either route.

Upkeep is an estimate that only you can fill in: the hours a month, times what an hour costs you, plus hosting, plus the build time spread over the months you expect to run it. We have no figure for it and don't offer one.

Here is the sum with made-up numbers. Say upkeep is $800 a month. At $0.99 that equals about 808 resolutions a month. At Zendesk's $1.50 committed price it meets about 533. The vendor bills for every resolution, so its bill grows with volume while your upkeep stays flat. Put your own hours and your own volume in. For the build side with your own chats, a person's cost per chat, upkeep and build cost, the free [AI customer service ROI calculator](/tools/roi) shows every line of the sum and when it pays back.

[fig: breakeven]

## What do the two prices leave out?

Whether the resolutions are real. A vendor's price per resolution and your own cost per resolution each count a resolution by their own rule. Say a vendor counts a customer who leaves quietly as resolved [2], and your own rule, like the course's [48-hour reopen rule](/learn/value#resolved), counts a chat that comes back within 48 hours as not resolved.

Then your count is lower, and your cost per resolution looks higher than the invoice suggests. The course's [spec unit](/learn/plan#number) asks you to write your definition before anyone counts the one number Penny is judged by.

## What should you ask before you build or buy?

Put the same four questions to each route, then fill the numbers in yourself.

| Question | If you buy | If you build |
|---|---|---|
| What is one billable unit? | Read the vendor's page: an outcome, a verified resolution or a conversation | Write your own rule, with a window |
| What are the fixed costs? | Setup, article upkeep, any monthly minimum | Hours times your rate, hosting, build time over the months you'll run it |
| Who takes the hand-offs? | Your people | Your people, so it cancels out |
| How do you check the count? | Read a few "resolved" chats by hand | Read a few by hand |

The sum itself is in [how to measure an AI support agent's ROI](/blog/how-to-measure-an-ai-support-agent-roi), and [the build guide](/blog/how-to-build-an-ai-support-agent) covers what the upkeep hours go on.

> [!pull] Two prices compare only when both count the same chat as resolved.
