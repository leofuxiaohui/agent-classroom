---
title: How does a system prompt steer an LLM?
seo_title: How a system prompt steers an LLM
crumb: LLM and prompt
description: A system prompt does not switch off an LLM's randomness. It weights the dice toward the answers you want, so facts and hard rules need another route.
question: how does a system prompt steer an llm
tldr: "An LLM writes one likely word at a time with weighted dice, and a system prompt only changes the weights: it makes a few answers likely and the rest rare, never impossible. Examples set the format better than rules do. Facts about one customer and rules that must always hold do not belong in the prompt alone."
dek: "A system prompt weights the dice, making a few answers likely and the rest rare, never impossible. One added line lifted a service agent's good answers to 'do you sell' from 2 of 10 runs to 10 of 10."
kickers: ["01 / Weighted dice", "02 / What a prompt does", "03 / Examples", "04 / Prompt limits", "05 / Prompt templates", "06 / Measuring a change", "07 / Your prompt check"]
date: 2026-12-06
updated: 2026-12-15
keywords: [system prompt, how system prompts work, few-shot prompting, why llm answers differ, prompt template]
about: How system prompts work in LLM agents
hero:
  file: how-a-system-prompt-steers-an-llm-hero.html
  text: "A conductor seen from behind raises a gold baton over a wide orchestra of strings, horns and drums."
unit: prompt
lesson: narrow
try: Ask a real model the same question five times with and without a prompt, add examples, then compare two prompts on the same message.
faq:
  - q: Why does an LLM give a different answer every time I ask the same question?
    a: It chooses each next word with some randomness, so each answer is one sample of many it could give. Ask several times to see which answer is typical.
  - q: What is the difference between a system prompt and a user prompt?
    a: The system prompt holds the job, rules and facts the developer sends on every call. The user prompt is the customer's message. OpenAI's guide ranks the developer's instructions above the user's.
  - q: What is few-shot prompting?
    a: It means putting two or three sample answers in the prompt so the model copies their form. Giving only the rule, with no samples, is called zero-shot.
  - q: Is a rule in the system prompt enough to protect customer data?
    a: No. A model follows a prompt rule most of the time, and most is not enough when another customer's data is at risk, so code checks the data too.
sources:
  - title: Prompting best practices
    by: Anthropic
    url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
    archive: https://web.archive.org/web/20261205150622/https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
    note: Shows that examples are one of the most reliable ways to steer format and tone, and that a role in the system prompt focuses behavior. We add what an example does to the dice, and a measured run on Penny's own prompt.
  - title: Text generation
    by: OpenAI
    url: https://developers.openai.com/api/docs/guides/text
    archive: https://web.archive.org/web/20261207194622/https://developers.openai.com/api/docs/guides/text
    note: Says that developer instructions rank above user messages, that output is non-deterministic, and that you should pin the model and keep evals. We show the non-determinism with one number and how many runs a comparison needs.
  - title: LLM01 Prompt Injection
    by: OWASP
    url: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
    note: Shows that system prompt instructions reduce the risk from injected instructions and do not remove it, and recommends least privilege and checks in code. We tie it to Penny, where the prompt rule and the code check both exist.
cards:
  - n: 20 of 20
    text: tries where a model asked for a number from 1 to 10 picked 7
  - n: 10 of 10
    text: runs of "do you sell" named what the store sells, after one prompt line
  - n: 0 of 10
    text: runs passed when the prompt said only "explain the store is a demo store"
plays:
  filled:
    kind: replies
    title: "Penny's recorded replies"
    do: Pick a message and see whether Penny answered from her prompt or called a tool.
    ok: passed the eval
    tricks:
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: store-what-we-sell}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: is-this-real}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: injection-return-other-order}
    show: [tools]
    foot: "Three real replies to each message, from Penny's Nov 25, 2026 benchmark, with the kept prompt. Nothing here calls a model."
figures:
  place:
    kind: compare
    title: What goes in the prompt, and what needs another route
    left:
      head: In the prompt
      tone: good
      items:
        - The role and the rules, like the 30-day return window
        - Two or three sample answers for the format
        - Blanks the code fills before each call, from one config file
    right:
      head: Not in the prompt alone
      tone: bad
      items:
        - A fact about one customer, like when their order arrived, which a tool looks up
        - A rule that must always hold, which code also checks
    caption: A prompt rule holds most of the time. A code check holds every time.
  change:
    kind: bars
    title: "Runs of “do you sell” that said what the store sells, out of 10"
    max: 10
    rows:
      - {label: No line, value: 2, show: 2 of 10}
      - {label: A general rule, value: 5, show: 5 of 10}
      - {label: A line that names the question, value: 10, show: 10 of 10}
    caption: Same message, ten runs each. Only the one prompt line changed.
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-11-25</i>"
  blanks:
    kind: code
    file: agent/loop.py
    start: "def prompt_values"
    end: "return re.sub(r"
    title: The blanks, filled from business.yaml before every call
    caption: "`prompt_values()` reads the store's facts and who is signed in, and `fill()` puts each one in its `{blank}`. A blank it doesn't know stays as typed."
---
You type "never put a cast iron pan in the" into a language model, and it writes "dishwasher". Nobody taught it a store's care guide. The word is a likely continuation of that phrase in the text it learned from.

So how do you get a model that guesses likely words to answer as your store's service agent, with your rules and your tone?

A system prompt does it, with no guarantee. A prompt changes the odds of each answer, and you only see the change by counting runs: the same message sent many times, each in a new chat. On an AI service agent we measured, one new prompt line took good answers to a bare "do you sell" from 2 runs of 10 to 10 of 10, while a vaguer line reached only 5.

## Why does an LLM answer differently each time?

Because it picks each word with a little random chance. An LLM, a large language model, learned from a huge amount of text to guess the next word, then the next. One answer is one sample of the many it could give. OpenAI's [text generation guide](https://developers.openai.com/api/docs/guides/text) says the same: generated content is non-deterministic.

You can see the weights. In one recorded run (not a benchmark), a model asked for a number from 1 to 10 said 7 in 20 of 20 tries. The model probably learned from text where people favor 7, but that is our guess, since the run shows only the count. Either way, the dice are weighted, so when you need real chance, your code rolls the dice.

## Does a system prompt turn the randomness off?

No. The system prompt, with its job, rules and facts, goes before the customer's message on every call. It makes a few answers likely and the rest rare. The model stores nothing between calls, and the dice are still rolled.

> [!pull] A system prompt weights the dice. It never takes them away.

Try it on any model: ask the same question five times with no prompt, then five times with one. Without a prompt the model cannot know which store it serves. Asked whether a kettle can be returned after three weeks, it tends to answer "it depends" or say that return windows vary. With the prompt, the answers agree more, though not every time.

OpenAI's guide ranks developer instructions above user messages, so the prompt should win a conflict. A model still follows a prompt rule only most of the time, as the part on what a prompt cannot do shows.

## Do examples work better than rules?

For format, yes. Rules describe an answer and examples show it. Anthropic's [prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) calls examples one of the most reliable ways to steer format, tone and structure. Two or three samples is few-shot prompting, and the rule alone is zero-shot.

You can test it with a sorting job that puts each customer message under one label. Prompt A has just the rule, B has the same rule plus three examples, and you run each three times and compare. One limit the guides skip: when a message fits two labels, the model picks, and only a rule or example for that exact case settles it.

## What can a system prompt not do?

It cannot hold facts about one customer, and it cannot promise a rule always holds. A store's prompt can carry its return window rule, say 30 days from delivery. It cannot carry when each customer's order arrived. That fact is about one customer and changes every day, so code looks it up with a tool when the customer asks.

[fig: place]

A prompt also cannot promise. Write "only discuss the signed-in customer's own orders", and the model follows it most of the time. OWASP's [prompt injection entry](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) lists system prompt instructions as a way to reduce the risk, and notes that it is unclear whether any prevention is fool-proof. Where a mistake costs money or data, the prompt states the rule and code enforces it.

## How does one prompt serve every customer?

**Penny**, an open-source AI service agent whose code and test runs are public, serves every customer from one prompt that is a template. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store.

Her prompt, `agent/prompt.md`, has the 30-day return rule and blanks like `{customer_name}` and `{return_window}`, and the code fills them in just before each call. The function `prompt_values()` in `agent/loop.py` pulls the store's facts from `business.yaml`, and `fill()` puts them in. Change the return window in that one file and every customer's next call carries it.

[fig: blanks]

A filled blank is still only a fact the code put there. On a product page, a line in the prompt names the product. Without that line, the model asked which product (3 of 3 runs in the course's lesson on blanks). If nothing in the request says what colors a mixer comes in, Penny should say she is not sure and offer to check, because a guessed yes or no is made up. The real Penny looks it up with `search_products`, which [Unit 3's post on RAG](/blog/rag-for-a-support-agent) covers for help articles.

Her prompt also says "only discuss the signed-in customer's own orders", and `agent/guardrails.py` checks it in code ([Unit 6](/learn/guardrails)): the [guide](/blog/how-to-build-an-ai-support-agent) has the early run with her code guardrails off and the prompt unchanged. Her real replies below show which answers came from her prompt and which from a tool.

[play: filled]

## How do you know a prompt change helped?

Run both prompts on the same messages, several times, and change one thing. Any single run is one roll. The course's [Compare prompts lesson](/learn/prompt#playground) has you run A and B three times each: what B does all three times is your change, and what shows once may be the dice. The [Prompt and examples lesson](/learn/prompt#narrow) runs the sorting job the same way. Change two things at once and you learn that something helped, with no way to say which.

Our measured example is a bare "do you sell". When Riley, a customer, typed just that, Penny answered "What are you looking for?" and nothing else, though her prompt says what the store sells: only 2 of 10 runs named the range. A general rule, "answer that part first, then ask", raised the runs that named the range from 2 of 10 to 5 of 10. A line naming the kind of question, "if a question about what we sell is general or cut off", took it to 10 of 10.

[fig: change]

The same round of runs found that naming something in the prompt does not tell the model what it means. "Explain the store is a demo store" got "Copper Pot is a demo store." and nothing more, 0 of 10. "Pass on everything the demo line above says" got 10 of 10. The shorter line told the model to explain. The longer one named what to pass on.

> [!more] How we tested
> Each prompt version ran 10 times on Penny's shipped model, gpt-6-luna, each run in a new chat. A "do you sell" run passes if the reply names the kinds of products the store sells and doesn't only ask a question, as judged by a second model. The before, first-line and second-line runs are saved in `benchmarks/runs/` as `2026-11-25-1533-penny-before-what-we-sell-x10`, `2026-11-25-1544-penny-after-what-we-sell-x10` and `2026-11-25-1554-penny-after2-what-we-sell-x10`. Ten runs a side separate 2 from 10, but they say little about a case we didn't write. To rerun today's prompt: `uv run python evals/run_evals.py --only store-what-we-sell --repeat 10`.

For why ten runs and not one, see [pass^k](/blog/pass-k-eval-reliability). Saved messages with a pass line are an eval, and [Unit 10's post on writing evals](/blog/how-to-write-evals-for-an-ai-agent) picks that up.

## What should you check in your own prompt?

Start from the job and the nevers (what the agent must never do) you wrote down first, in [how to write a spec for an AI agent](/blog/how-to-write-a-spec-for-an-ai-agent). Then sort each thing you need into the place that suits it, with Penny, our service agent, as the example:

| You need | Where it goes | Penny's example |
|---|---|---|
| A role, tone and rules the model follows most of the time | The system prompt | The 30-day return window |
| An answer in a set format | Two or three examples in the prompt | The sorting job with three examples |
| A fact about one customer | A tool the model calls | When the customer Riley's order arrived |
| A fact that changes for everyone | A blank the code fills from one file | `{return_window}` from `business.yaml` |
| A rule that must always hold | Code, with the prompt asking too | `agent/guardrails.py` |
| A way to know a change helped | The same messages, several runs a version | "do you sell": 2, then 5, then 10 of 10 |

> [!pull] A prompt moves the odds. Code and counted runs settle them.
