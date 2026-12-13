---
title: What is an agent loop, and when does it stop?
seo_title: What is an agent loop
crumb: Loop
description: An agent loop asks the model, runs the tools it requests, adds the results and asks again until it answers. Here is Penny's loop and the limit that ends it.
question: what is an agent loop
tldr: An agent loop is code that calls the model and runs any tool the model asks for. It adds the result to the request and calls the model again, until the model writes an answer. The model decides what to try next. The harness, your code, counts the calls and stops the loop at a limit, because a confused model can keep asking forever.
dek: We ran Maya's kettle question through Penny's loop. It took two model calls, and a new return rule added about a tenth of a call per case. With the cap set to one call, she stops and offers a person.
kickers: ["01 / The loop", "02 / The harness", "03 / Calls and cost", "04 / The limit", "05 / When it breaks", "06 / Trimming context", "07 / Your loop check"]
hero:
  file: what-is-an-agent-loop-hero.html
  text: "A toy steam train runs around an oval track, past a gold signal post with a striped arm."
unit: loop
date: 2026-12-06
updated: 2026-12-13
keywords: [agent loop, agent harness, max steps, context engineering, ai agent architecture]
about: The agent loop and harness in an AI agent
try: Set Penny's Max steps to 1 on the Agent page, ask about the kettle and read what she says, then step through a turn and cut a call's text down by a third.
faq:
  - q: Is an agent harness the same as an agent framework?
    a: "No. A framework, such as OpenAI's Agents SDK, gives you a harness ready-made to fill in. Penny's harness is her own plain Python, `agent/loop.py` and the files it calls, so you can read every line."
  - q: What is the difference between an agent loop and a workflow?
    a: In a workflow your code fixes the steps in advance. In an agent loop the model picks the next step on each call, and your code runs it and sets the limit. Anthropic's Building effective agents draws the same line.
  - q: What should max_steps be?
    a: A little above the most calls a good answer needs, read from real traces. Penny's is 6. Raising it to 50 to be safe lets a stuck turn make 50 paid calls.
  - q: What happens if the model asks for a tool that does not exist?
    a: The code returns an error the model can read, and the model usually fixes the mistake on its next call. Nothing crashes.
sources:
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    note: Describes agents as models using tools based on feedback in a loop, and suggests a maximum number of iterations as a stopping condition. Penny adds a number, a fallback and the trace that names how each turn ended.
  - title: Running agents (the agent loop and max_turns)
    by: OpenAI Agents SDK docs
    url: https://openai.github.io/openai-agents-python/running_agents/
    archive: https://web.archive.org/web/20261207150913/https://openai.github.io/openai-agents-python/running_agents/
    note: Its runner raises an error when max_turns is exceeded, with an optional handler for a fallback answer. Penny returns a fixed fallback every time, and that choice is the difference we discuss.
  - title: Effective context engineering for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
    archive: https://web.archive.org/web/20261018230720/https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
    note: Treats context as a finite resource and suggests clearing old tool results. The course tries that trim on a real call and says what to check before shipping it.
  - title: Effective harnesses for long-running agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
    archive: https://web.archive.org/web/20261019091420/https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
    note: Defines the harness as the system prompt, tools and context management around the model. The course uses the same split and shows it in under 100 lines of Python.
cards:
  - n: "6"
    text: most model calls one turn may make, set by max_steps in code
  - n: "2.36"
    text: model calls per case once Penny confirms returns, up from 2.25
  - n: 88 to 90%
    text: of input tokens in the core cases came from the provider's cache
plays:
  limit:
    kind: lesson
    unit: loop
    lesson: limit
    sel: "#lm"
    still: loop-limit
    do: Move both sliders, and make the limit hit before the model is done.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  code:
    kind: code
    file: agent/loop.py
    start: "for step in range(1, switches.max_steps"
    end: 'return _finish(ctx, FALLBACK, "max_steps")'
    cut:
      - {start: "except Exception as exc", end: "reply = {**reply, \"content\": \"\", \"tool_calls\"", say: "a failed call ends on the fallback; a return about her own order is looked up first"}
      - {start: "if switches.guardrails and ctx.urgent", end: "answer = f\"{guardrails.secret_notice", say: "the guardrails on the answer"}
      - {start: "history.append({\"role\": \"assistant\", \"content\": reply[\"content\"] or None", end: "for c in reply[\"tool_calls\"]]})", say: "the model's tool request joins the history"}
      - {start: "if len(ctx.skills) > had", end: "trace.span(\"context\", \"skill\"", say: "a skill the model loaded joins the prompt"}
    title: "Penny's loop and the number that ends it"
    caption: "The loop returns on an answer. If it runs out of calls, the last three lines record max_steps and send the fixed sentence."
  loop:
    kind: steps
    down: true
    title: One turn of Penny's loop
    steps:
      - {title: Build the request, text: "The harness gathers the prompt, the tools and the chat."}
      - {title: Call the model, text: "It replies with an answer or a request for a tool."}
      - {title: Run the tool, text: "Your code runs the tool the model asked for."}
      - {title: Add the result and call again, text: "The model sees the result and decides what to do next."}
      - {title: Answer or stop, text: "The loop ends on an answer, or when max_steps runs out."}
    caption: Steps 2 to 4 repeat. The model chooses when to answer, and the code sets the most calls allowed.
  kettle:
    kind: chat
    title: A recorded question that took two model calls
    turns:
      - {who: Maya, text: "How do I descale my gooseneck kettle?"}
      - {who: tool, text: "search_help_center(query=\"descale gooseneck kettle\")"}
      - {who: Penny, text: "Descale your Copper Pot Gooseneck Electric Kettle every 1 to 3 months, or sooner if you have hard water and see white flakes…"}
    caption: The first call asked for the search, and the second call wrote the answer.
    source: From Penny's recorded pilot week
  atcap:
    kind: compare
    title: What happens when a run passes its call limit
    left:
      head: Penny
      items:
        - "The trace records a max_steps outcome."
        - "She always sends one fixed sentence that offers a Support specialist."
        - "The chat never looks broken."
    right:
      head: OpenAI's Agents SDK, by default
      items:
        - "Passing max_turns raises an error."
        - "Your code has to catch it."
        - "A handler can return a fallback answer."
    caption: Both stop the loop. They differ in what the customer sees.
---
Maya writes to Penny, the support agent at Copper Pot, a made-up kitchen store: "How do I descale my gooseneck kettle?" The answer is in a help article that Penny has to find, and nobody at the store will step in. A bot that calls the model once sends back whatever it wrote, which is a guess.

So what does Penny do instead, and what makes her stop?

We ran the question and read the trace. It took two model calls: one that asked for a help-center search, and one that wrote the answer. When we set her call limit to 1 on the Agent page, she couldn't finish and sent a fixed sentence offering a person. And a new rule, "ask before you start a return", took the cases from 2.25 model calls to 2.36.

The loop is plain code, and its most important line is the one that ends it.

## What is an agent loop?

**A loop that asks the model what to do, does it, and asks again with the result.** The model replies with either an answer or a request for a tool. If it asks for a tool, your code runs the tool, adds the result to the request and calls the model again. If it answers, the loop ends. Anthropic's [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) describes agents in nearly those words: models using tools based on feedback from the environment, in a loop.

Penny's version is `run_turn()` in `agent/loop.py`, under 100 lines of plain Python. Its main part is `for step in range(1, switches.max_steps + 1)`. The module's own docstring says the model decides which tool to call and the code decides whether it may.

[fig: loop]

## What is a harness, and who does which job?

**The harness is everything except the model call.** It builds the request, runs the tools, applies the rules and writes the trace. In [Unit 5's first lesson](/learn/loop#cycle) you sort eight jobs into model or harness. The model decides what to try next. The harness does the rest.

Picture a chat with Riley, the customer you play in the course, running to 20 messages, with the model about to be called again. Who decides which of those 20 go into that call? Your code does, as it builds the request. The model sees only what it is sent and cannot reach back for a message that was left out.

The harness stays when you swap the model, so most of your time goes into building and fixing it. Anthropic's article on long-running agent harnesses draws the same line: a prompt, tools and context management around the model.

## How many model calls does one message take?

**As many as the turn needs, and every call carries the whole request again.** In [the calls-per-message lesson](/learn/loop#walk) you run Riley's questions with Penny's real prompt and tools and count the calls. Maya's descale question, recorded in Penny's pilot week, took two. A trace of a question like it shows these spans (our workshop guide, `WORKSHOP.md`, lists them under *The loop in code*): a context build, a first model call that asks for `search_help_center`, the tool run (three sections come back), and a second model call that writes the answer.

[fig: kettle]

Models read and bill text in tokens, chunks of roughly a word or part of one. As an illustration, not a measurement: if Penny's prompt and tools came to 2,000 tokens, a three-call question would send 6,000 tokens for that start alone. The model keeps nothing between calls, and each tool result is sent again too.

Providers soften this with a prompt cache. When a call begins with the same text as a recent one, the provider reuses its work on that part and charges less, by an amount each provider sets. Penny's prompt and tools open every call, so a loop suits the cache best. In our benchmark log (`benchmarks/LOG.md`, 2026-11-24, "No promo codes"), 88 to 90 percent of the core cases' input tokens came from the cache.

A prompt change shifts the loop too. In the 2026-12-03 entry we told Penny to ask before starting a return. Model calls per case went from 2.25 to 2.36, because a return chat now runs one more turn.

> [!more] How we tested
> Both compare two runs of Penny's eval cases, each case run three times on gpt-6-luna as a new chat. The 2.25 and 2.36 are model calls per case over 25 cases, before and after the return line, with Sonnet judging the replies (2026-12-03). The 88 and 90 percent are the 16 core cases' input tokens read from the cache, after and before promo codes went (2026-11-24). To rerun: `uv run python benchmarks/penny.py --models gpt-6-luna --repeat 3 --label after`.

## What stops the loop from running forever?

**A number in code that the loop checks on every call.** Penny's is `max_steps`, set to 6 in `agent/config.py`. If the loop uses its last call without an answer, the trace records a `max_steps` outcome. Penny then says "Sorry, I couldn't finish that. Would you like me to connect you with a Support specialist?"

[fig: code]

Anthropic's guide suggests a maximum number of iterations as a stopping condition and leaves the number to you. The course picks it from traces: a little above the most calls a good answer needs, so Penny's is 6 and not 50. A stuck turn at 50 is 50 paid calls.

The course also decides what happens at the cap. Penny always sends the fixed sentence above, which offers a person.

OpenAI's [Agents SDK](https://openai.github.io/openai-agents-python/running_agents/) does something different by default. When a run passes its `max_turns` limit, it raises an error that your code must catch, and you can add a handler that returns a fallback answer. A developer can build either. For a customer, a fixed sentence with a hand-off is better, because the chat never looks broken.

[fig: atcap]

The limit has to be code because a prompt only asks, and a confused model is exactly the case the cap exists for. The cost is real: at 1 call Penny can't answer the kettle question at all, which is why 1 is only for the demo. You can try it on the Agent page: set Max steps to 1, ask the kettle question, read the fallback, then press Reset. Or move the two sliders below and see when the limit stops the loop.

> [!pull] The model can't count its own calls, so the code does.

[play: limit]

## What does the customer see when something breaks?

**Either a result the model can read or a polite fallback, never a crash or a blank bubble.** [Unit 5's last lesson](/learn/loop#wrong) covers three failures. If the model asks for a tool that does not exist, the code returns an error, and the model usually fixes it on the next call. If a tool fails, the error is the result.

If the model cannot be reached, the code sends the same fallback sentence, and the outcome is `llm_error`. A model reply with no words in it gets that sentence too, though its trace still says `answered`.

Each trace ends with a named outcome: `answered` or `handed_off` when the model chose, and `llm_error`, `max_steps` or `safety_handoff` when your code did. That naming is why a failed turn is easy to find later. See the [post on tracing](/blog/how-to-trace-an-ai-agent) for how to read one.

## How do I trim what the model reads without breaking it?

**Cut the bulk, keep the words, and measure.** Each call re-sends the prompt, the tools, the chat and every tool result. In [Unit 5's fourth lesson](/learn/loop#context) you cut an example call by a third or more and keep what Penny needs. Tool results are usually the biggest part of a long chat, so clearing old ones is where a cut pays. Keeping only the last message is a trap: a follow-up like "that didn't help" then points at nothing.

Anthropic's [context engineering article](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) calls context a finite resource and suggests clearing old tool results. The lesson adds a check. Fewer tokens does not show a trim is safe, because a reply can also shrink when she has lost the tool she needed. Run the evals before and after.

## What should you check in your own loop?

**Read a real trace and ask five things.** [The guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) has the whole build. The previous post covers [how agent tools work](/blog/how-ai-agent-tools-work), and the next covers [guardrails in code](/blog/ai-agent-guardrails-in-code).

| Ask of your loop | What to look for | Penny's example |
|---|---|---|
| What ends it? | A number in code, not a prompt line | `max_steps` is 6 |
| What does the customer see at the end? | A fixed sentence that offers a person | "Would you like me to connect you with a Support specialist?" |
| How many calls does a good answer take? | The most you see in real traces | Two for the kettle question |
| Does a trace name how it ended? | One outcome per turn | `answered`, `max_steps`, `llm_error` |
| Did a trim keep what she needs? | Evals before and after | Fewer tokens alone proves nothing |

> [!pull] The model decides what to try next. The code decides when to stop.
