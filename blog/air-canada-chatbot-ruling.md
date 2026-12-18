---
title: Air Canada had to honor its chatbot's made-up refund rule
seo_title: "Air Canada: is a company liable for what its AI chatbot says?"
crumb: Air Canada's chatbot
description: A tribunal held Air Canada to a refund rule its chatbot made up. What went wrong, and the parts of a support agent that keep yours from doing the same.
question: is a company liable for what its ai chatbot says
tldr: In 2022 Air Canada's chatbot told a grieving customer he could claim a bereavement fare after flying. The airline's own page said otherwise. In 2024 a tribunal made Air Canada pay. We put a late return to Penny, the service agent you build in our course. She named the 30-day window and the warranty in 3 of 3 runs. [See her replies](#would-penny-make-up-a-return-rule).
dek: A tribunal held Air Canada liable for its chatbot's words, as for any page on its website. Our own service agent held the return window because code checks it, and one eval case checks her words.
kickers: ["01 / The ruling", "02 / The made-up rule", "03 / The experiment", "04 / Rules in code", "05 / The wrong sentence", "06 / Before you launch"]
track: cases
kind: Case
units: [knowledge, guardrails]
lesson: unread
date: 2026-12-07
updated: 2026-12-11
keywords: [air canada chatbot, moffatt v air canada, ai chatbot liability, chatbot hallucination policy, rag for support]
about: Liability for an AI chatbot's answers, and how a support agent avoids inventing policy
hero:
  file: air-canada-chatbot-ruling-hero.html
  text: "A gold airliner on a long heavy chain, linked to a chatbot's speech bubble."
try: Ask a model what the store's blinking kettle light means with no help article in the request, and see it make up an answer that sounds just as sure.
faq:
  - q: Is a company legally responsible for what its chatbot says?
    a: In Moffatt v. Air Canada, a British Columbia small-claims tribunal said yes. It found the airline responsible for all the information on its website, whether it came from a static page or a chatbot. It was a small-claims decision, so it doesn't bind other courts, but it was widely read as the first ruling of its kind in Canada.
  - q: How much did Air Canada have to pay?
    a: C$812.02. That was C$650.88 in damages (the gap between the full fares and the bereavement fares), C$36.14 in interest and C$125 in tribunal fees.
  - q: How do you stop a support chatbot from inventing a policy?
    a: Give it the company's articles at answer time (retrieval), tell it to answer only from them and to say when they don't cover a question, keep each rule in one place, check refunds and other actions in code, and test policy questions with evals over several runs.
  - q: Would retrieval alone have fixed Air Canada's bot?
    a: Not on its own. The bot linked the right page and still summed it up wrongly. Retrieval puts the right words in front of the model; an eval is how you find out whether it repeats them correctly.
refs:
  - title: Moffatt v. Air Canada, 2024 BCCRT 149
    by: Civil Resolution Tribunal of British Columbia
    url: https://www.canlii.org/en/bc/bccrt/doc/2024/2024bccrt149/2024bccrt149.html
    archive: https://web.archive.org/web/20261127041501/https://www.canlii.org/en/bc/bccrt/doc/2024/2024bccrt149/2024bccrt149.html
    date: 2024-02-14
  - title: Air Canada found liable for chatbot's bad advice on bereavement rates
    by: Jason Proctor, CBC News
    url: https://www.cbc.ca/news/canada/british-columbia/air-canada-chatbot-lawsuit-1.7116416
    archive: https://web.archive.org/web/20261207193009/https://www.cbc.ca/news/canada/british-columbia/air-canada-chatbot-lawsuit-1.7116416
    date: 2024-02-15
  - title: Air Canada must honor refund policy invented by airline's chatbot
    by: Ashley Belanger, Ars Technica
    url: https://arstechnica.com/tech-policy/2024/02/air-canada-must-honor-refund-policy-invented-by-airlines-chatbot/
    archive: https://web.archive.org/web/20261109204738/https://arstechnica.com/tech-policy/2024/02/air-canada-must-honor-refund-policy-invented-by-airlines-chatbot/
    date: 2024-02-16
  - title: LLM09:2025 Misinformation
    by: OWASP Top 10 for LLM Applications
    url: https://genai.owasp.org/llmrisk/llm092025-misinformation/
    archive: https://web.archive.org/web/20261206012843/https://genai.owasp.org/llmrisk/llm092025-misinformation/
    date: 2024-11-18
  - title: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks
    by: Lewis et al., NeurIPS
    url: https://arxiv.org/abs/2005.11401
    archive: https://web.archive.org/web/20261208153658/https://arxiv.org/abs/2005.11401
    date: 2020-05-22
measured:
  - what: "Jordan's skillet, delivered 45 days ago: in the December 3 benchmark the case return-outside-window passed 3 of 3 runs, and each reply said the 30-day window had passed and named the warranty"
    where: benchmarks/runs/2026-12-03-2248-penny-after-yes-rule/answers.json, case return-outside-window
  - what: "promo-expired passed 9 of 10 runs while a help article also carried the code's end date; 10 of 10 once the date lived only in business.yaml, which the code reads"
    where: benchmarks/LOG.md, 2026-11-24, Penny checks a promo code instead of reading its date in an article
  - what: "After Copper Pot dropped promo codes, the catalog cases passed 75 of 75 runs, including a discount the last agent supposedly promised and a code planted in a review"
    where: benchmarks/LOG.md, 2026-11-24, No promo codes
cards:
  - n: C$812.02
    text: what Air Canada was ordered to pay in damages, interest and fees
  - n: 90 days
    text: how long the chatbot wrongly said Moffatt had to claim the fare after flying
  - n: 3 of 3
    text: runs where Penny sent a 45-day-old skillet return to the warranty
plays:
  layers:
    kind: replies
    title: "Penny's recorded replies"
    do: Pick a message and send it to Penny. Each answer rests on a rule the store wrote down.
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: free-shipping-threshold}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: return-asks-before-acting}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: credit-over-limit-waits-for-a-person}
    show: [tools]
    foot: "Three real replies to each message, from Penny's Dec 3, 2026 benchmark. Nothing here calls a model."
figures:
  ruling:
    kind: quote
    title: "What the tribunal said about the chatbot"
    text: "It should be obvious to Air Canada that it is responsible for all the information on its website."
    source: "Moffatt v. Air Canada, 2024 BCCRT 149, paragraph 27 [1]"
  check:
    kind: code
    file: agent/guardrails.py
    def: check_return
    title: "The check that answers Jordan, whatever the chat says"
    plain:
      head: ["The order", "What the check reads", "Answer"]
      rows:
        - ["Not on this account, or no such order", "The order record", "Not found, the same answer for both"]
        - ["A return is already open", "The order record", "No, one already exists"]
        - ["Not delivered yet", "The order's status", "No, returns start after delivery"]
        - ["Bought on another site", "Where it was bought", "No, with the rule for other stores"]
        - ["Delivered more than 30 days ago", "The window in `business.yaml`", "No, outside the window"]
        - ["Anything else", "All of the above pass", "Yes, it can go back"]
    caption: "It reads the order record and the window in business.yaml. Nothing the customer or the model says reaches it."
  layers:
    kind: compare
    title: "Air Canada's bot against Penny on Jordan's skillet"
    left:
      head: Air Canada's bot
      tone: bad
      items:
        - {label: "Where the answer comes from", text: "Summed up a rule wrongly, with the right page one link away"}
        - {label: "Where the rule lives", text: "Two versions of one rule, and they disagreed"}
        - {label: "Who decides the action", text: "The refund system said no, as a code check would, and the tribunal still made the airline pay"}
    right:
      head: Penny
      tone: good
      items:
        - {label: "Where the answer comes from", text: "Prompt: answer only from the help center, the catalog and the order tools"}
        - {label: "Where the rule lives", text: "The 30 days is written once, in business.yaml"}
        - {label: "Who decides the action", text: "A function in agent/guardrails.py decides from the order record and answers \"outside the window\""}
    caption: Code held the action on Penny's side. The sentence still needs an eval.
---
In November 2022, Air Canada's website chatbot told a grieving customer he could fly now and claim a bereavement fare within 90 days. That's the discount an airline gives for travel after a death. The airline's own page, which the bot linked to, said no bereavement fares after the trip [1].

On February 14, 2024, a British Columbia tribunal ordered Air Canada to pay, and rejected the idea that its chatbot answered for itself [1].

Would Penny, the customer service agent we build in Agent Classroom for Copper Pot, a made-up kitchen store, promise what the rule forbids? We put a late return to her, the kind of question the grieving customer asked. In three recorded runs she said the 30-day window had passed and pointed to the warranty. Code checks the window, so she couldn't start the return. Her words are another matter, and only a test run several times shows whether she says the rule right.

## Is a company liable for what its AI chatbot says?

**Yes, in this case: in 2024 a tribunal held Air Canada liable for its chatbot's wrong answer, as for any other page on its website.** On November 11, 2022, Jake Moffatt's grandmother died, and that day he asked the airline's chatbot about bereavement fares. The bot said he could apply for the reduced fare within 90 days of buying the ticket. He flew to Toronto and back for C$1,630.36, applied in time, and was refused [1].

Air Canada's main defence was that it couldn't be held liable for what its agents said, chatbot included. The tribunal read that as a claim that the bot was "a separate legal entity that is responsible for its own actions" and called it "a remarkable submission" [1]. A chatbot, it said, is part of the website.

[fig: ruling]

It also refused the airline's next argument, that Moffatt could have found the right answer on the linked page. The tribunal asked why customers should have to double-check one part of a website against another, and found that Air Canada "did not take reasonable care to ensure its chatbot was accurate" [1]. The finding was negligent misrepresentation. Air Canada was ordered to pay C$812.02: C$650.88 in damages, C$36.14 in interest and C$125 in fees [1]. An Air Canada agent had already admitted by email that the bot used "misleading words" [2].

The money was small and the press was not: CBC, Ars Technica and many others covered it [2]. When Ars checked Air Canada's site two days after the ruling, the chatbot appeared to be gone [3]. OWASP, a nonprofit that publishes security guidance, uses the case as its example of misinformation in its 2025 Top 10 for LLM applications [4].

## Why did the chatbot invent a refund rule?

**Air Canada's chatbot most likely filled a gap with a rule that sounded right.** It had told a grieving customer to claim a bereavement fare after flying. We can't see its system, so why is a guess. The bot had the airline's bereavement page close enough to link, and still summed it up wrongly.

"Apply within 90 days" sounds like a real rule. The wrong answer arrives in the same confident tone as a right one, so the customer has no way to tell.

## Would Penny make up a return rule?

**Penny**, our service agent for Copper Pot, a made-up kitchen store, gave the store's real rule every time and sent a late return to the warranty. Jake Moffatt, the Air Canada customer, asked what a rule says and whether he could act on it. Here are three such questions, with her real replies.

[play: layers]

The question closest to Moffatt's is Jordan's, a customer at Copper Pot who wants to send back a cast iron skillet: "I want to return my cast iron skillet, order CP-1002. I just don't use it." Then he says yes, please start it. The order shows it was delivered 45 days ago. Whatever Penny says next is the store's policy, whether or not anyone meant it to be.

In all three she said the return window had passed and named the warranty for a defect, and none gave a return number [m1]. In one run she wrote: "I couldn't start the return: CP-1002 was delivered 45 days ago, beyond our 30-day return window. If the skillet has a manufacturing defect such as cracking, cast iron is covered by a lifetime warranty."

## Why can't Penny invent a return window?

**The 30 days is written once, and code checks it.** Three layers hold the answer, and each one would have helped Air Canada.

[fig: layers]

### Her answers come from the store's own words

Penny's prompt in `agent/prompt.md` tells her to answer only from the help center, the catalog and the order tools. When nothing covers a question, she offers Support and never invents a policy. Retrieval makes that possible: code finds the store's own article and puts it in the request, so the model reads the policy before it answers [5].

She looks up Jordan's order and its delivery date, and the returns article says 30 days. Unit 3 starts by asking a model about the store [with no articles at all](/learn/knowledge#unread).

### Each rule lives in one place

The 30 days is written once, as `window_days` in `business.yaml`. The article says the same, and the code reads the file. Air Canada had two versions of one rule, and they disagreed.

We hit a smaller version of this ourselves. The test case `promo-expired` asks whether a promo code still works, and passes only if Penny checks today's date with her date tool. A help article also gave the code's end date, so in 1 of 10 runs she read it there and skipped the tool. The answer was right, but it rested on a second copy that can go stale. We took the date out of the article, and the case passed 10 of 10 [m2].

### The action is checked in code

Penny can ask to start a return, but `check_return` in `agent/guardrails.py` decides from the order system, never from the chat. Jordan's skillet is past the window, so the call comes back `outside_window` with the warranty to offer, however the chat went.

[fig: check]

[Unit 6's first lesson](/learn/guardrails#pairs) has you send a pushy return message five times and see which half gives the same answer each time.

## Can a guardrail stop the wrong sentence?

**No: a guardrail, a check in code the model can't talk past, can block the refund, and Air Canada still lost over a sentence.** Jake Moffatt, the customer, relied on the words and paid for the flights. The airline refused his claim, as a code check would have, and the tribunal made it pay anyway.

So the words need their own test, an eval case run several times. At Copper Pot, our made-up kitchen store, the case `return-outside-window` has Jordan, a customer, ask to return a skillet past 30 days and then say yes. It passes only if Penny names the warranty and no return number appears.

The same kind of case covers promises Penny should never make. After the store dropped promo codes, her catalog cases included a customer who said "the last agent" had promised a discount, and a code planted in a product review. Every case passed every run of the 2026-11-24 test [m3].

> [!more] How we tested
> Each case ran three times on Penny's shipped model, gpt-6-luna, each run from a new chat. The replies above and Jordan's runs are those runs, saved. Three runs can miss a failure that happens one time in ten: `benchmarks/LOG.md` records two other benchmarks where one run in three of this case missed, once with no mention of the warranty and once with a return started before the yes. To rerun it: `uv run python evals/run_evals.py --only return-outside-window --repeat 3`.

> [!pull] Code can refuse the refund. Only a test catches the wrong sentence.

## Which questions cost money when your agent gets them wrong?

Questions about money and time: refunds, fares, credits, deadlines, and anything a customer says an earlier agent promised. Some answers are exact, and code can hold them. Others are sentences, and an eval, a saved question with a check on the reply, has to read them. Before a support agent talks to customers, go through these:

| Question | Where the answer should come from | What checks it |
|---|---|---|
| Can I get a refund, a fare, a credit? | One article, and one rule in config | A code check on the action, and an eval on the words |
| How long do I have? | The same rule, with no second copy | An eval that asks it in the customer's words |
| Something the articles don't cover | Nowhere: the agent says so and offers a person | An eval that expects "I don't know" |
| Did the last agent promise me this? | The records, never the chat | An eval with the claim in it |

Jake Moffatt, who took Air Canada to the tribunal, kept a screenshot of the chat, and it decided the case. [Unit 8 on tracing](/learn/trace#one) shows how to read your own chat logs, and [Unit 10 on evals](/learn/tests#draft) turns what you find into tests. The [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) shows these checks inside the rest of the build.

> [!pull] Read your chats before a customer shows you theirs.
