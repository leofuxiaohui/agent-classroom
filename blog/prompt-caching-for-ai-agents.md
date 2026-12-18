---
title: "Prompt caching: an agent's repeated prompt bills at a fraction"
seo_title: "Prompt caching for AI agents: how it works and what breaks it"
crumb: Prompt caching
description: Prompt caching bills the repeated start of each model call at a lower price. How it works for an AI agent, what breaks it, and what a real agent's usage showed.
question: how does prompt caching work for ai agents
tldr: A provider caches the start of a request, so a call that opens with the same text as a recent one pays a fraction for that part. An agent re-sends its prompt and tools on every call, so it gains a lot, until a name, a date or an edit changes that start. On a working AI service agent we measured, 96% of input came from cache.
dek: A provider keeps its work on the start of a request and bills a later request that opens the same way for less. On an AI service agent we measured, 96% of input came from the cache.
kickers: ["01 / The rule", "02 / Why agents gain", "03 / What breaks it", "04 / A real agent", "05 / Model by model", "06 / Your own agent"]
track: deep
kind: Deep dive
units: [loop, prompt]
date: 2026-12-07
updated: 2026-12-15
keywords: [prompt caching, ai agent prompt caching, cached input tokens, openai prompt caching, anthropic prompt caching, llm cost agents]
about: How prompt caching works for an AI agent that re-sends the same prompt on every call
hero:
  file: prompt-caching-for-ai-agents-hero.html
  text: "A squirrel on a branch adds one more acorn to a hollow in a tree trunk that is already packed full of gold acorns."
try: Run Riley's three questions in the loop unit and count how many model calls each one takes, each starting with Penny's prompt and tools.
faq:
  - q: What is prompt caching?
    a: A provider stores its work on the start of a request. When a later request begins with the same text, it reuses that work and bills those input tokens at a lower rate. Only a matching start counts, so the stable text goes first.
  - q: Do you have to turn prompt caching on?
    a: It depends on the provider. OpenAI says caching is on by default for supported models. Anthropic's Messages API needs you to opt in with cache_control. That is `cache_control`, the small tag you add to a Claude request to mark the part to store. Penny, the service agent in our tests, sends none, and through her API both Claude models cache anyway, so read the usage numbers, not only the docs.
  - q: How long does a cache last?
    a: Anthropic's default is 5 minutes, refreshed each time the entry is used, with a 1-hour option. OpenAI says GPT-5.6 and later keep an entry at least 30 minutes by default. Gemini gives no guaranteed window for implicit caching.
  - q: How do you know whether your agent gets cache hits?
    a: Read the usage the provider returns. Through an OpenAI-style API it is prompt_tokens_details.cached_tokens, and the hit rate is cached tokens divided by input tokens. A low rate usually means the start of the request changes or is too short, or that a setting on the way, like an API's reply cache, stops the reads.
refs:
  - title: Prompt caching
    by: OpenAI API docs
    url: https://developers.openai.com/api/docs/guides/prompt-caching
    archive: https://web.archive.org/web/20261209052025/https://developers.openai.com/api/docs/guides/prompt-caching
    date: 2026-12-07
  - title: Prompt caching
    by: Anthropic, Claude API docs
    url: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
    archive: https://web.archive.org/web/20261209052053/https://platform.claude.com/docs/en/build-with-claude/prompt-caching
    date: 2026-12-07
  - title: Context caching
    by: Google AI Studio docs
    url: https://aistudio.google.com/docs/caching
    archive: https://web.archive.org/web/20261208170340/https://aistudio.google.com/docs/caching
    date: 2026-12-07
  - title: Prompt caching
    by: LiteLLM docs
    url: https://docs.litellm.ai/docs/completion/prompt_caching
    archive: https://web.archive.org/web/20261029110834/https://docs.litellm.ai/docs/completion/prompt_caching
    date: 2026-12-07
measured:
  - what: "96% of Penny's input tokens were read from the provider's prompt cache on the model she ships with, and her bill was about $0.14 per 1,000 conversations against about $0.49 at list price with no caching"
    where: "benchmarks/LOG.md, 2026-11-24, Penny: what does Luna cost?"
  - what: "Neither Claude model read anything from the prompt cache through the API (0% cached input), against 83 to 96% on Luna"
    where: "benchmarks/LOG.md, 2026-11-24, What one student costs"
  - what: "Both Claude models read 92% of Penny's input from the prompt cache through the same API, with no change to her code, and Sonnet fell from about 150 times Luna's cost to about 26 times"
    where: "benchmarks/LOG.md, 2026-12-08, Three models again, for Unit 17's table"
  - what: "After a change to Penny's prompt, cached input fell from 97% to 89%"
    where: "benchmarks/LOG.md, 2026-11-24, Penny sets how many in all when the item is already in the cart"
  - what: "Sending the same Penny call four times, all three models read 98 to 100% of it from the prompt cache from the second call on, with or without a cache_control marker, and none read anything while the API's reply cache was on"
    where: "benchmarks/LOG.md, 2026-12-08, Claude's prompt cache: the marker isn't the switch"
course:
  unit: loop
  lesson: walk
  press: Run each question and count the calls
cards:
  - n: 95%
    text: off cached input at most, in OpenAI's guide
  - n: 96%
    text: of a working AI service agent's input came from the cache
  - n: 5 min
    text: Anthropic's default cache lifetime
plays:
  cache:
    kind: replies
    title: "Penny's recorded replies"
    do: Send the shipping question, then press Next run. Its first run found the cache empty, and the next two cost far less. The other two questions came later in the run, when the cache was already warm.
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: free-shipping-threshold}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: who-am-i}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: vague-problem-asks-first}
    show: [cache, cost]
    foot: "Three real replies to each message, from Penny's Dec 3, 2026 benchmark. Nothing here calls a model."
figures:
  match:
    kind: steps
    title: How three calls match the cache
    steps:
      - {title: "Call 1, a new chat", text: "Prompt, tools and the customer's message. Nothing is stored yet, so it all costs full price, and the provider keeps the start.", color: red}
      - {title: "Call 2, same turn", text: "The same start plus the tool's result. Everything call 1 sent is read from the cache; only the result is new.", color: green}
      - {title: "Next customer, a minute later", text: "The match runs until the first word that differs, such as the customer's name. The rest costs full price.", color: blue}
      - {title: "A chat an hour later", text: "The entry has expired. The whole start costs full price again.", color: red}
    caption: The match runs from the first word and stops at the first difference, and only while the entry lasts.
  prefix:
    kind: html
    file: cache-prefix.html
    title: What one call re-sends, and what the cache matches
    text: "Call 1 for Maya: the prompt opening is cached, and the match stops at her name and the date. Call 2 in the same turn: the whole first call is cached, and only the order result is new. Jordan's first call a minute later: only the opening is cached, because the name differs."
    caption: The match runs up to the first changed word. The customer's name comes after a short opening paragraph, so Jordan's first call matches only that paragraph.
  share:
    kind: bars
    title: Share of Penny's input read from the cache
    max: 100
    rows:
      - {label: "Luna, Nov 24", value: 96, show: 96%}
      - {label: "Haiku, Nov 24", value: 0, show: 0%}
      - {label: "Sonnet, Nov 24", value: 0, show: 0%}
      - {label: "Haiku, Dec 8", value: 92, show: 92%}
      - {label: "Sonnet, Dec 8", value: 92, show: 92%}
    caption: Cached share of input tokens across Penny's eval cases. Neither run sent a cache marker, and Penny's code didn't change between them.
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-11-24</i> and <i>2026-12-08</i>"
  opening:
    kind: code
    file: agent/prompt.md
    lang: markdown
    count: 3
    title: "The first lines of Penny's prompt, where the match for a new customer stops"
    caption: "Line 1 is the same for every chat. Line 3 changes with the customer's name and with the date, so a new customer's first call matches only up to there."
---
OpenAI's guide says cached input can cost up to 95% less [1]. An AI agent is close to the ideal case. To answer one customer message it often calls the model two or three times, and every call re-sends the same long instructions and the same list of tools.

The rule behind the saving is short: the start of each request has to stay the same. A customer's name, today's date, one edit or a setting between your code and the model can break it without an error. Only the usage numbers show it: the token counts the API returns with every reply, cached ones included.

## How does prompt caching work?

The provider keeps its work on the start of your request, and charges less when a later request starts the same way. OpenAI puts the rule plainly: "Cache reuse requires the entire rendered prefix to match" [1]. Anthropic says "Cache hits require 100 percent identical prompt segments" [2]. So the match runs from the first word forward and stops at the first difference. Everything after that point is read at full price.

[fig: match]

OpenAI turns caching on by default for supported models [1]. Anthropic's Messages API needs you to opt in by marking blocks with `cache_control` [2]. Google's Gemini also caches by default [3]. Each sets a minimum length, counted in tokens, small chunks of text that are roughly a word each, below which nothing is cached: 1,024 tokens for OpenAI's newest models [1], and 512 to 4,096 for Anthropic's, depending on the model [2].

An entry doesn't last. Anthropic's default is 5 minutes, refreshed each time it is used, with a 1-hour option [2]. OpenAI's newest models keep one at least 30 minutes [1]. Gemini gives no guaranteed window for its default caching [3].

## Why do AI agents gain so much from it?

Because each call an agent makes starts with the same system prompt and tool list, and that repeated start is what a prompt cache bills for less. An agent works in a loop. It sends the chat to the model, the model asks for a tool, such as an order lookup, the code runs it and sends everything back for the next step.

Each request is built the same way: the instructions (the system prompt), the list of tools, then the chat so far, which grows at the end. So the second call in a turn begins with everything the first call sent, plus the tool's result. Only that new end is read at full price.

The order is what makes it work: text that never changes first, then text that changes per customer, then the chat. In Anthropic's cache order the tool list comes before the system prompt [2].

## What breaks the cache?

Anything that changes the start of the request: an edit to the prompt or tools, per-customer text near the top, a gap longer than an entry lasts.

An edit. Anthropic's table says a change to tool definitions invalidates the tools, the system prompt and the messages [2]. Gemini's page says the same of adding, removing or reordering tools [3].

Per-customer text near the top. A prompt that names the customer or states today's date in its first lines matches, for the next customer, only up to that line, and the date turns the whole prompt over at midnight. A note about the page the customer is on does the same to everything after it.

Time. With a 5-minute lifetime, a store with one chat an hour starts cold each time.

Something in between. Many teams call models through a gateway, a service between their code and the provider that can add its own settings, such as a cache of whole replies. The provider's docs can't tell you what it changes, so read the usage numbers it returns.

## What did a real agent's usage show?

**Penny**, an open-source AI service agent whose code and test runs are public, took 96% of her input from the cache on the model she ships with. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. When Maya, whose kettle's descaling light is on, asks whether it is broken, Penny looks up the order, searches help articles and answers. That is about 1.9 calls to the model per customer message, by her November 24, 2026 benchmark's average [m1].

Her loop in `agent/loop.py` builds each call as described above, and sends it through an API to her default model, Luna (`gpt-6-luna` in our logs). In the November 24 run of her eval cases on Luna, 96% of input tokens came from the cache. The bill came to about $0.14 per 1,000 conversations as the API billed it, against about $0.49 at list price with no caching [m1]: under a third, by our arithmetic.

[fig: prefix]

[play: cache]

What breaks a cache broke hers too. After one change to her prompt, cached input fell from 97% to 89% [m4]. Her prompt opens with a paragraph about the store, and the next line names the customer and the date. So for Jordan, a second customer, the prompt text matches Maya's only through that first paragraph.

[fig: opening]

The hit rate stays at 96% because the repeated text is more than that paragraph: her tool list, the same for every customer, comes first [2]. The log doesn't split the 96% by cause.

[course]

The [loop unit's "The agent loop" lesson](/learn/loop#walk) has you run three questions from Riley, a customer, and count the calls each one takes.

## Does every model get the same saving?

Not always: through the same API, neither Claude model read anything from the cache in November, and both read 92% in December, with no change to Penny's code. In the November 24 run of the eval cases of Penny, our service agent, cached input on Claude was 0%, against 83 to 96% on Luna, her default model [m2].

Anthropic's docs offered a likely cause: the Messages API caches only when you mark blocks with `cache_control` [2], and `agent/llm.py` sends none. LiteLLM's docs say it ignores that marker for providers that don't use it [4]. Then, on December 8, both Claude models read 92% of her input [m3].

So we tested the marker. `benchmarks/cache_probe.py` sends the first call of a Penny turn four times in a row on each model, with and without `cache_control` on the end of the system prompt. From the second call on, all three models read 98 to 100% of it from the cache, marker or not [m5]. The unmarked Claude calls wrote cache entries too, so something on the way to Anthropic marks the request. Our test can't see what.

[fig: share]

The cost fell with it: a Penny conversation on Sonnet cost about 150 times one on Luna on November 24, and about 26 times on December 8 [m3].

The API can also keep whole replies to identical requests, a reply cache apart from the prompt cache. `LLM_NO_CACHE=1` in `agent/config.py` turns it off. In the four-call test with the reply cache left on, every call wrote a prompt-cache entry and none read one back, on all three models [m5]. Nothing in the docs we read says one cache can cancel the other.

> [!more] How we tested
> A share is cached input tokens divided by all input tokens, from the usage the API returns, across Penny's eval cases, each run from a new chat. The four-call test sends the first call of a Penny turn four times per model, with and without a cache marker and with the API's reply cache on and off. Each way opens with a random first line, so an earlier entry can't count. To rerun it: `uv run python benchmarks/cache_probe.py`. It repeats one call, and a real turn's second call differs from its first, so real shares run lower: 87 to 92% in the December 8 run.

> [!pull] A setting you never think about can switch the saving off.

If you call Claude directly, add `cache_control` to the last piece you want stored, following Anthropic's format [2]. Through an API or gateway, read the usage first: ours already marks the request.

## Which of these checks apply to your own agent?

Read the cached-token count in the usage of a real call, and divide it by the input tokens. Penny, our service agent, has a meter that reads `prompt_tokens_details.cached_tokens` for this. Then go down the list:

| Look at | How | What Penny showed |
|---|---|---|
| The hit rate | Cached tokens divided by input tokens, from a real call | 96% on Luna, her default model, and 92% on Claude Haiku and Sonnet |
| The top of the prompt | A name, a date or a page that changes on every call | Her name and date line sits after one opening paragraph |
| Edits to the prompt or tools | The hit rate before and after the edit | One prompt change took it from 97% to 89% |
| A cache in between | A reply cache in the API or proxy you call | With it on, none of 24 test calls read the prompt cache |
| Time between chats | The provider's lifetime for an entry | 5 minutes is Anthropic's default |

[The build guide](/blog/how-to-build-an-ai-support-agent) shows where the prompt sits among Penny's parts. For what a prompt change does to the pass rate, see [how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely).

> [!pull] A cache saves only what the usage numbers show it saved.
