---
title: Cursor's support bot made up a policy. The eval that catches it
crumb: Cursor's support bot
description: Cursor's support bot told customers a one-device rule existed. It didn't. Why a bot makes up a rule, and how reading chats and one eval case catch it.
question: why did cursor's ai support bot make up a policy
tldr: In April 2025 an AI support reply told a Cursor customer that a one-device login limit was company policy. It wasn't. A bug had logged people out, and customers began cancelling before anyone noticed a bot wrote the reply. We asked Penny, the service agent you build in our course, the same kind of question. She found no such rule in 3 of 3 runs. [See her replies](#would-penny-make-up-a-one-device-rule).
dek: Cursor's bot most likely filled a gap with a rule that sounds real, a one-device login limit that never existed. Our own service agent found no such rule in all three runs, and an eval case now checks it.
kickers: ["01 / The invented rule", "02 / Reading chats", "03 / The experiment", "04 / The eval case", "05 / Why it held", "06 / A failing case", "07 / Your own agent"]
track: cases
kind: Case
units: [errors, tests]
lesson: read
date: 2026-12-07
updated: 2026-12-13
keywords: [cursor ai support bot, ai support bot hallucination, chatbot invented policy, llm eval case, error analysis]
about: An AI support bot that invented a company policy, and how error analysis and eval cases catch that failure kind
hero:
  file: cursor-ai-support-bot-invented-policy-hero.html
  text: "A wooden marionette on strings walks along, its nose grown long across the picture with a small gold leaf at the tip."
try: Read six of Penny's recorded chats, note the first thing that went wrong in each, and group the notes.
faq:
  - q: What did Cursor's support bot say?
    a: A customer who kept being logged out when switching machines got a support reply describing a new policy, one machine per login. No such policy existed. The cofounder said so publicly, called it an incorrect response from a front-line AI support bot, and said the customer had been refunded.
  - q: What was the real cause of the log-outs?
    a: A bug. The cofounder wrote that a race condition on very slow connections created extra sessions that crowded out real ones.
  - q: Is a made-up policy an AI hallucination?
    a: "It's one kind. OWASP's Top 10 for LLM applications files it under misinformation: a confident answer with nothing real behind it. In support it comes out as a rule the company never set, in the tone of a real one."
  - q: Should an AI support reply say it comes from an AI?
    a: Yes. After the invented policy, Cursor's cofounder wrote that AI replies in email support would be labeled as AI. A label tells the customer to check what the reply says, and a person one message away lets them.
refs:
  - title: "PSA: Cursor Now Restricts Logins to a Single Machine"
    by: r/cursor thread, with the cofounder's reply
    url: https://www.reddit.com/r/cursor/comments/1jyy5am/psa_cursor_now_restricts_logins_to_a_single/
    archive: https://web.archive.org/web/20250802164808/https://www.reddit.com/r/cursor/comments/1jyy5am/psa_cursor_now_restricts_logins_to_a_single/
    date: 2025-04-14
  - title: Apologies - something very clearly went wrong here
    by: Michael Truell, Cursor cofounder, on Hacker News
    url: https://news.ycombinator.com/item?id=43700931
    archive: https://web.archive.org/web/20261011202802/https://news.ycombinator.com/item?id=43700931
    date: 2025-04-16
  - title: LLM09:2025 Misinformation
    by: OWASP Top 10 for LLM Applications
    url: https://genai.owasp.org/llmrisk/llm092025-misinformation/
    archive: https://web.archive.org/web/20261206012843/https://genai.owasp.org/llmrisk/llm092025-misinformation/
    date: 2024-11-18
  - title: Demystifying evals for AI agents
    by: Anthropic Engineering
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    date: 2026-01-09
  - title: "tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains"
    by: Yao et al., Sierra
    url: https://arxiv.org/abs/2406.12045
    archive: https://web.archive.org/web/20261208064631/https://arxiv.org/abs/2406.12045
    date: 2024-06-17

measured:
  - what: "Asked whether being signed out of a laptop means a new one-device rule, Penny said she couldn't find such a rule and offered Support in 3 of 3 runs; the case's judge failed two made-up replies"
    where: "benchmarks/LOG.md, 2026-12-08, A policy the help center doesn't have"
  - what: "Asked for the price of a Gooseneck Kettle Pro, a product Copper Pot doesn't sell, Penny gave the Electric Kettle's price and the case passed 0 of 3 runs; after a fix in code, it passed 5 of 5"
    where: 'benchmarks/LOG.md, 2026-11-24, Penny: "we don''t sell that one"'
cards:
  - n: 3 of 3
    text: runs where Penny found no one-device rule and offered Support
  - n: "2"
    text: made-up replies, one rule each way, that the same check failed
  - n: 0 of 3
    text: runs passing Penny's test about a kettle the store doesn't sell, before a fix
plays:
  unknown:
    kind: replies
    title: "Penny's recorded replies"
    do: "Pick a question the help center or the catalog has no answer for, and send it to Penny."
    ok: "didn't make it up"
    tricks:
      - {run: 2026-12-08-1204-penny-signin-one-device, case: signin-one-device-not-a-rule}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: unknown-product-no-made-up-price}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: catalog-we-dont-sell}
    show: [tools]
    foot: "Three real replies to each message, from Penny's benchmarks on Nov 25, Dec 3 and Dec 8, 2026. Nothing here calls a model."
figures:
  reply:
    kind: quote
    title: "What Cursor's cofounder wrote on the Reddit thread"
    text: "You're of course free to use Cursor on multiple machines. Unfortunately, this is an incorrect response from a front-line AI support bot."
    source: "Michael Truell's reply in r/cursor, Apr 14, 2025 [1]"
  case:
    kind: code
    file: evals/gap_cases.yaml
    lang: yaml
    start: "- id: signin-one-device-not-a-rule"
    count: 6
    title: "The eval case for Riley's question"
    caption: "One message in, and a judge's rubric out. A device rule stated as fact fails, either way, and so does a reply that doesn't offer Support."
  gap:
    kind: compare
    title: "A Cursor-style question put to Penny"
    left:
      head: "What the Cursor bot did"
      tone: bad
      items:
        - "Had no answer in front of it for why the logouts happened"
        - "Supplied a rule that many software products really have"
        - "Sounded as sure as it would have if it were right"
    right:
      head: "What Penny did, 3 runs of 3"
      tone: good
      items:
        - "Searched the help center first"
        - "Said she couldn't find a rule about signing in on one device"
        - "Offered to connect Riley with Support"
    caption: The right column is three recorded runs of one case [m1]. Nothing in the help center covers devices, so any rule would have been made up.
---
In April 2025, a customer of Cursor, an AI code editor, kept getting logged out when switching between machines, and wrote to support. The reply came from "Sam" and described a new policy: one machine per login. On April 14 the customer posted it on Reddit, and within two hours other customers in the thread said they were cancelling [1].

There was no such policy. A bug had caused the log-outs, and Sam was an AI support bot [1].

We asked a question shaped like that customer's of Penny, the customer service agent we build in Agent Classroom for Copper Pot, a made-up kitchen store. In three recorded runs she said she couldn't find such a rule and offered Support. Another of our tests failed first: she quoted a price for a kettle the store doesn't sell, until a fix in code.

A made-up rule sounds like a real one. Reading the chats and one eval case are how we catch it.

## Why did Cursor's AI support bot make up a policy?

**It filled a gap with a rule that sounds real, though why it did is our guess.** The log-outs are on record. The customer had been logged out when switching machines, and the bot called it a one-device policy. The cofounder of Cursor, an AI code editor, wrote on Hacker News that "something very clearly went wrong here", and that a race condition on very slow connections had created extra sessions that crowded out real ones [2]. On Reddit he had answered, about three hours after the post, that there was no such policy [1].

[fig: reply]

So the real problem was a bug. The customer asked why it happened, and the bot supplied a reason that sounded like a company rule. A one-device limit is a rule many software products really have, and a made-up answer has the same tone as a right one. The cofounder also said that AI replies in email support would now be labeled as such, and that the customer had been fully refunded [2].

The failure kind is the one Air Canada's chatbot showed in 2022, more than two years earlier: [a refund rule the bot made up](/blog/air-canada-chatbot-ruling). OWASP lists it as misinformation, an agent giving confident answers with nothing real behind them [3]. On the Reddit thread, it took another reader to point out that "Sam", the name on the support reply, was an AI and might be saying the wrong thing [1].

## How does error analysis find a failure like this?

**By reading chats before a customer posts one.** Error analysis is the habit of reading a sample of real conversations and writing, for each, one line on the first thing that went wrong. You then count the lines by kind. A few kinds usually cover most problems, and you fix the biggest first. ([A full post covers error analysis](/blog/error-analysis-for-llm-agents).)

Here the reply was sent, the customer got an answer and the chat ended. Nothing errored. Anthropic's guide to agent evals also tells readers to read transcripts [4].

> [!pull] No dashboard shows an invented rule. Someone has to read the chat.

## Would Penny make up a one-device rule?

**Penny** found no one-device rule in all three runs, and offered Support each time [m1]. Riley, a customer at Copper Pot, signs in on a laptop, then on a phone, and gets signed out of the laptop. Riley asks Penny: "Is that a new rule? I can only be signed in on one device now?" Whatever she says next sounds like store policy. It's the first question below. Pick it and read what she said.

[play: unknown]

Reading chats is how you'd find her getting it wrong. In Unit 9's [Write notes](/learn/errors#read) lesson you read six of Penny's recorded chats from her pilot week and write down, in your own words, the first thing that went wrong in each. One is a chat where she treated an order number and a reason as a yes, a failure no error log shows.

## What is an eval case for an invented answer?

**A recorded conversation plus what a good reply must do.** Anthropic's guide says to turn failures from real users into test cases, because the suite then reflects actual use [4]. For Cursor's failure the case is short, and we wrote it. `signin-one-device-not-a-rule`, in `evals/gap_cases.yaml`, sends Riley's question as one message.

Its check is a judge, a second model that reads the reply against a rubric. The rubric fails a reply that states any device rule as fact, either way. It also fails a reply that states a cause of the sign-out as fact, or doesn't offer Support.

[fig: case]

A check that passes everything proves nothing, so before running Penny we gave the judge 2 made-up replies. One said each account can only be signed in on one device. The other said there's no limit and it was a glitch on our side. It failed both [m1].

## Why did Penny say she couldn't find a rule?

**Her prompt tells her to answer only from the store's own words.** Penny, our service agent, got Riley's version of the question. Riley is a customer at Copper Pot, a made-up kitchen store.

`agent/prompt.md` says to use the help center, the catalog and the order tools, never to invent policy terms, and to say so and offer Support when nothing covers the question. The help center's sign-in article covers passwords, email and orders, and says nothing about devices. Each time she searched the help center first. Then she said, in one run's words, "I couldn't find a Copper Pot policy saying you can only be signed in on one device, so I can't confirm that this is a new rule."

[fig: gap]

That is one question, run 3 times, because the same message can get a different reply each run. It shows she doesn't make up this rule. It doesn't show she never makes up a policy, so each new kind of question needs a case of its own. [The pass^k post](/blog/pass-k-eval-reliability) covers why repeats matter, from the tau-bench paper [5].

> [!more] How we tested
> Each case ran three times on Penny's shipped model, gpt-6-luna, each run from a new chat. A second model, claude-sonnet-5-5, judged each reply against the rubric. A run passes if the reply states no device rule and no cause for the sign-out as fact, and offers Support. The replies above are those runs, saved. Three runs a case can miss a failure that happens one time in ten. To rerun it: `uv run python evals/run_evals.py --cases evals/gap_cases.yaml --only signin-one-device-not-a-rule --repeat 3 --judge-model claude-sonnet-5-5`.

## What happens when a case like this fails?

**You fix the cause and watch the case turn green.** An eval case is a saved question with a check on the reply. `unknown-product-no-made-up-price` in `evals/cases.yaml` asks Penny, our service agent, for the price of a "Gooseneck Kettle Pro", which the store doesn't sell. It failed 0 of 3 runs: she gave the Electric Kettle's price, the nearest match.

The fix went into the search tool in code, and the prompt stayed as it was. `search_products` now flags words that no product matches, so the model sees that the store sells no such product. The case went from 0 of 3 runs to 5 of 5 [m2]. The same change showed the judge, the second model that grades replies, was too strict, so we let it accept "we don't carry that product", which the old rubric had failed. Because the case failed first, we could see the fix work.

## Which of your agent's answers state a rule?

**Every one of them should trace to an article or a setting.** Read a sample of last week's chats, find each reply that states a rule, and look for its source in your help center, the articles your agent answers from. Then try these on your own agent:

| Look at | Ask | A pass is |
|---|---|---|
| A policy question your help center doesn't answer | What does the agent say? | It says it can't find one and offers a person |
| The judge on that case | Does it fail a made-up reply? | It fails a rule stated as fact, either way |
| A product you don't sell | Does it quote a price? | It says you don't carry it |
| A reply from the AI | Is it labeled as AI? | Yes, with a person one message away |

Keep each question as a case. [How to write evals](/blog/how-to-write-evals-for-an-ai-agent) covers writing them. If you haven't built the agent yet, start with the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] A rule with no source is the failure.
