---
title: How does an AI agent remember a conversation?
seo_title: How AI agents remember a conversation
crumb: Memory
description: A model keeps nothing between calls. The agent's code resends the whole chat every time, which is why long chats cost more and trimming loses facts.
question: how does an ai agent remember a conversation
tldr: An AI agent remembers a conversation because its code sends the earlier messages, and each tool result, to the model again on every call. The model itself keeps nothing. That is why every turn costs a little more, why long chats must be trimmed, and why trimming by age can drop a fact the customer needs.
dek: "An agent remembers because its code resends the whole chat on every call; the model keeps nothing. In a made-up chat, keeping only the newest four messages dropped the product, so the model couldn't tell what 'it' meant."
kickers: ["01 / Stateless calls", "02 / Cost per call", "03 / Tool results", "04 / Trimming", "05 / A real agent's memory", "06 / Across chats", "07 / Your memory check"]
date: 2026-12-06
updated: 2026-12-15
keywords: [ai agent memory, llm stateless, conversation history, context window trimming, long-term memory for ai agents]
about: Conversation memory in AI agents
hero:
  file: how-ai-agents-remember-a-conversation-hero.html
  text: "A scribe at a small desk writes with a quill on a long gold scroll that runs off the desk and across the floor."
unit: memory
lesson: forget
try: Switch Penny's memory off and on, watch the model's request grow, trim a long chat, and sort six facts into remember, look up or forget.
faq:
  - q: Does ChatGPT or any chat model really have no memory?
    a: Yes, it has no memory of its own. Within a call it reads whatever is in the request and nothing else. Chat apps feel like they remember because the app sends the earlier messages along each time. A feature like ChatGPT's saved memory is a separate thing. The app stores notes and adds them to the request.
  - q: Is a bigger context window the fix for a long chat?
    a: Not on its own. A longer window costs more on every call, and the Lost in the Middle paper shows models use the middle of a long input worse than its ends. The course pins the facts that matter, like an order number. We have not measured pinning against a longer window.
  - q: Should an agent summarize old messages or cut them?
    a: Cutting is cheap and predictable but drops facts by age. Summarizing keeps more but costs a call and the summary can omit a detail, so pin exact values like an order number.
  - q: What is short-term and long-term memory in an AI agent?
    a: Short-term memory is the chat so far, which the code resends on every call. Long-term memory is what the code saves and adds to a later chat, like a preference. Penny has only short-term memory, so a new chat starts empty and she looks an order up again.
sources:
  - title: Short-term memory
    by: LangChain docs
    url: https://docs.langchain.com/oss/python/langchain/short-term-memory
    archive: https://web.archive.org/web/20261126091812/https://docs.langchain.com/oss/python/langchain/short-term-memory
    note: Shows an agent that knows the user's name on the same thread and says it doesn't once the earlier messages are deleted, and names trimming and summarizing as the fixes for a long chat. We add the chat's tool results and a rule for which facts to keep.
  - title: Conversation state
    by: OpenAI
    url: https://developers.openai.com/api/docs/guides/conversation-state
    archive: https://web.archive.org/web/20261207195011/https://developers.openai.com/api/docs/guides/conversation-state
    note: Explains that each request is stateless, that the context window is a token cap per request, and that chaining responses does not cut billing. We show the same loop in plain Python and name what the second call in a turn adds.
  - title: Lost in the Middle
    by: Liu et al.
    url: https://arxiv.org/abs/2307.03172
    archive: https://web.archive.org/web/20261208043548/https://arxiv.org/abs/2307.03172
    note: "Finds that models use information at the start or end of a long input better than the middle. We add the trimming side: a fact that is cut cannot be used at all, so pin what matters. That is our own claim, not something the paper tests."
cards:
  - n: "1,323"
    text: tokens (about 1,000 words) of instructions one agent resends with every message
  - n: "11"
    text: messages in a made-up skillet chat, trimmed to show what the model loses
  - n: "4"
    text: newest messages kept in a made-up mixer chat, which lost the product "it" meant
plays:
  trim:
    kind: lesson
    unit: memory
    lesson: long
    sel: "#tr-box"
    still: memory-long
    do: Slide to keep fewer of Jordan's 11 messages, and see what the model loses.
    foot: The lesson's own Try it, on a recorded chat. No sign-up, and nothing calls a model.
figures:
  maya:
    kind: chat
    title: Maya's second message names no order, and Penny still answers
    turns:
      - {who: Maya, text: "Where is my order?"}
      - {who: tool, text: "list_my_orders()"}
      - {who: Penny, text: "You have two orders on the account. The **linen napkins (CP-1004)** are on their way: UPS last scanned them in Sacramento, CA today, and the expected delivery date is November 25, 2026. …"}
      - {who: Maya, text: "No, I mean the napkins. Where are they?"}
      - {who: Penny, text: "The napkins (order CP-1004) are in transit. UPS last scanned them in **Sacramento, CA** today, November 23, … The expected delivery date is **November 25, 2026**."}
    caption: The second reply makes no new lookup. The code sent the first exchange along with the new message.
    source: "Recorded in Penny's pilot week"
  trim:
    kind: compare
    title: Two ways to handle a long chat (a made-up stand-mixer example)
    left:
      head: Keep the newest 4 messages
      tone: bad
      items:
        - Message 1 names the stand mixer and message 12 asks how heavy it is
        - "'It' now has no product"
        - Cheap and predictable, but it drops facts by age
    right:
      head: Pin the facts or send a summary
      tone: good
      items:
        - Pin a name or an order number so it always goes along
        - Or send a summary that carries the number
        - A summary needs another call and can omit a detail
  resend:
    kind: code
    file: agent/loop.py
    start: "for step in range(1, switches.max_steps"
    end: 'history.append({"role": "tool", "tool_call_id"'
    cut:
      - {start: "except Exception as exc", end: "tool_requests=[", say: "a failed call ends on the fallback; a good one gets its span"}
      - {start: 'if not reply["tool_calls"]:', end: 'return _finish(ctx, answer, "handed_off"', say: "no tool asked for: code checks the reply, and the turn ends"}
    title: Each call sends the prompt and the whole history, and each result joins it
    caption: "Call 2 is the next pass of this loop. It sends the same list again, now with the tool request and its result on the end."
---
A customer types just "and the pan?" into a store's chat, and the AI service agent answers about the carbon steel pan on their order, as if it remembered.

How did it know what "the pan" meant, and what happens when the chat runs to fifty messages?

The model remembered nothing: the agent's code sent it the whole chat again. In a made-up chat, keeping only the newest four messages left "it" with no product to point at.

So memory is a list the code builds before each call. This post covers what that means for cost, for long chats and for what an agent keeps between chats. It is one of six parts in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

## Does the model remember earlier messages?

No. Each message you send starts a call, one request to the model and its reply, and the model keeps nothing from one call to the next. The agent's code stores the chat and sends the earlier messages along with the new one. OpenAI's [conversation state guide](https://developers.openai.com/api/docs/guides/conversation-state) says each request is stateless and the app has to supply the context. LangChain's [short-term memory guide](https://docs.langchain.com/oss/python/langchain/short-term-memory) shows an agent that knows the user's name while the history goes along, and says it doesn't once the earlier messages are deleted.

> [!pull] The model forgets everything. The code decides what it gets to remember.

## Why does a long chat cost more with every message?

Because each request resends the prompt and every earlier message. You pay by the token, about three quarters of a word. The reply does not grow. The input does, and it is counted again on every call.

A system prompt, the standing instructions the agent sends first, goes out on every call before the first customer message. At a thousand words, that is about 1,300 tokens paid again each time.

## What does a tool call do to the chat?

It adds to the chat, the list of messages the code keeps, and the addition travels with every later call in the turn. A turn is one customer message and the reply, and it can hold more than one call. When the model asks for a tool, like finding an order, the code runs it and calls the model again.

The second call reads everything from scratch too, so it costs more than the first: the tool result rides along with the prompt and the history. If a turn makes three lookups one after another, the first result goes out three times. A failed lookup is a result like any other: when the order system finds no order, the second call gets the model's request and "not found". If the code dropped it, the model could never tell the customer the number was wrong.

## What happens when the chat gets too long?

Agents send only the newest messages, and the model can't use anything the code dropped. Every model has a limit on how much it can read at once, and a long chat costs more each turn anyway. The LangChain guide names two fixes: cut old messages, or summarize them. OpenAI's [cookbook on session memory](https://developers.openai.com/cookbook/examples/agents_sdk/session_memory) weighs them. Cutting adds no model calls but lets earlier IDs and decisions vanish, and summarizing keeps more but needs another call and can drop a detail.

A made-up chat shows the loss. A customer names the stand mixer in message 1 and asks "how heavy is it?" in message 12. Keeping the newest 4 messages leaves "it" with no product. All 12 short messages fit far under any model's limit, so the model could have read them all: the cut came from the trimming setting in the code.

[fig: trim]

Papers like [Lost in the Middle](https://arxiv.org/abs/2307.03172) show models use the middle of a long input worse than its ends, and some builders conclude that a longer window is the fix. A safer choice is to pin the facts that matter, like a name or an order number, or send a summary that carries the number. A longer window costs more on every call and still uses the middle less well. We have not measured pinning against a longer window.

## How does a real agent's memory work, call by call?

**Penny**, an open-source AI service agent whose code and test runs are public, remembers this way. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Her memory is `run_turn()` in `agent/loop.py`: it takes the history, appends the new message, and calls `llm.chat` with the system prompt plus the history. The chats themselves are stored by `agent/conversations.py`.

In her recorded pilot week, a week of test chats with made-up customers, Maya's second message named no order. Penny still answered it with no new lookup, because the first lookup's result came along with the history. In [the course's first memory lesson](/learn/memory#forget) you tell the model your name in call 1, then ask for it in call 2 two ways: as a new request, and with call 1 sent along. Only the second knows.

[fig: maya]

Her system prompt alone is 1,323 tokens, about 1,000 words. Her trace, the saved record of each chat, counts the earlier messages each call sent (`history_messages`), and the Traces page shows it. The [Two calls, one turn lesson](/learn/loop#calls) has you follow one turn through both calls and watch what each sends.

> [!more] How we tested
> The 1,323 tokens is the prompt before the first message with the Skills switch off, which is the default. It comes from the 23-case benchmark run of 2026-12-01 on Penny's shipped model, gpt-6-luna, saved in `benchmarks/runs/2026-12-01-0931-penny-skills-off`. It is a size, not a pass rate, so it needs only the one count. With the Skills switch on, her four skills load only when needed, and the prompt measures 1,042 tokens. The trace of any chat shows the sizes of your own calls.

[fig: resend]

The [Context trimming lesson](/learn/memory#long) uses Jordan's 11-message chat about a chipped skillet (made up for the lesson). Slide it yourself below to see what the model loses.

[play: trim]

## What should an agent remember across chats?

Penny carries nothing from one chat into the next. The code saves each chat (the newest 200) so a customer can pick it up again, but a new chat starts empty. When Riley, a customer whose kettle is on its way, asks days later whether the kettle is here, Penny looks the order up right then.

Memory across chats is a choice you make fact by fact, and in the [Long-term memory lesson](/learn/memory#across) you sort six things Riley said into look it up, keep or forget. [What a support agent should remember, and what it should forget](/blog/what-should-an-ai-agent-remember) goes through those three piles, what the law asks of a saved profile, and what a stale fact does to an answer. Memory also feeds the next unit, where the model finds an answer it was never trained on: [how RAG works for a support agent](/blog/rag-for-a-support-agent). The unit before it covered [how a system prompt steers an LLM](/blog/how-a-system-prompt-steers-an-llm).

## What should you check in your own agent's memory?

Read one real trace from your agent, then ask five questions of what it sent:

| Ask | If the answer is no | Penny's version |
|---|---|---|
| Does each call carry what the answer needs? | "It" and "the order" lose their meaning | `run_turn()` sends the history and each tool result |
| Do you know what call 10 of a chat costs? | The bill grows with each turn unseen | `history_messages` in the trace |
| Which facts survive a trim? | A name or order number goes by age | Pin them, or send a summary that carries them |
| Is a failed lookup sent along? | The model can't say the number was wrong | "Not found" is a result like any other |
| What do you keep between chats? | A stale fact answers today's question | Nothing: she looks up Riley's order again |

> [!pull] Whatever the code cuts, the model never sees.
