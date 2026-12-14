---
title: How do AI agent tools work, and who runs them?
seo_title: How AI agent tools work
crumb: Tools
description: A model only writes words. It asks for a tool by its label, and your code runs it. Here is how Penny's 12 tools are built, guarded and kept small.
question: how do ai agent tools work
tldr: The model reads a tool's label (a name, a description and the inputs it takes) and writes a request. Your own code, the harness, runs the function behind that name and sends back the result. Because a fooled model can ask for anything, no tool lets the model say whose data to read. The code takes the customer from the sign-in, and tools that change things check their rules.
dek: "The model only asks for a tool, and your own code runs it. Swapping the code behind a label went unnoticed, and one prompt wording failed a return case in 10 of 10 runs until a line fixed it."
kickers: ["01 / The round trip", "02 / Chatbot or agent", "03 / The label", "04 / Whose data", "05 / Risky tools", "06 / Worst case", "07 / Your tool check"]
hero:
  file: how-ai-agent-tools-work-hero.html
  text: "A pegboard holds a hammer, screwdriver, pliers, wrench, saw, tape measure, scissors and knife, each hung over its own gold outline."
unit: tools
lesson: doer
date: 2026-12-06
updated: 2026-12-11
keywords: [ai agent tools, function calling, tool calling, least privilege for agents, agent tool design]
about: How tools (function calling) work in an AI agent
try: Ask Penny where Riley's kettle is, swap the code behind two tool labels, and ask for someone else's order to see what comes back.
faq:
  - q: Does the LLM execute the function itself?
    a: No. The model returns a structured request with a tool name and arguments. Your application runs the code and sends the result back for the model to read.
  - q: What is the difference between a chatbot and an agent?
    a: "In the course's test, an FAQ bot and Penny ran on the same model and prompt. The only difference was the tool list: the FAQ bot had one search tool and Penny had the full list, so only she could read Riley's orders."
  - q: How many tools should an agent have?
    a: Fewer than you think. OpenAI's function calling guide suggests staying under about 20 at once. Penny offers 12 by default, and each one does a small job, so no single tool can change everything.
  - q: Which tools are risky?
    a: "Any tool that changes something or moves money. On Penny that is six of her tools: returns, store credit, hand-offs and the three cart changes. Returns, credit and cart additions check their rules in code; removing an item and a hand-off do not need to."
sources:
  - title: Tool use with Claude
    by: Anthropic
    url: https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    archive: https://web.archive.org/web/20261206091407/https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    note: "Documents the round trip: the model returns a tool_use block, your code runs it and sends back a tool_result. We keep that and add what goes wrong when the code behind a name moves, which the lesson lets you try."
  - title: Function calling
    by: OpenAI
    url: https://developers.openai.com/api/docs/guides/function-calling
    archive: https://web.archive.org/web/20261207212523/https://developers.openai.com/api/docs/guides/function-calling
    note: Advises against asking the model for values your code already knows. We take that further for customer identity, and show it on Penny with a test of someone else's order.
  - title: Writing effective tools for agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/writing-tools-for-agents
    archive: https://web.archive.org/web/20261019210306/https://www.anthropic.com/engineering/writing-tools-for-agents
    note: "Says tool descriptions should read like a briefing for a new teammate and that fewer, purpose-built tools beat many thin wrappers. We agree, and add the safety side: small tools also keep the worst case small."
  - title: LLM06 Excessive Agency
    by: OWASP Top 10 for LLM Applications
    url: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
    archive: https://web.archive.org/web/20261208061633/https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
    note: Names too much functionality, permission and autonomy as the cause, and says to enforce authorization downstream and not to trust the model. We show the smallest working version of that, in a few lines of Python.
cards:
  - n: "12"
    text: tools Penny offers by default, each a small job
  - n: 10 of 10
    text: return-case runs passed after a one-line prompt fix, up from 0 of 10
  - n: 6%
    text: more tokens per run (3,727 to 3,934) after adding the request_credit tool
plays:
  least:
    kind: lesson
    unit: tools
    lesson: least
    sel: "#lp-sort"
    still: tools-least
    do: "For each of six tool ideas, decide: give it as it is, narrow it first, or don't build it."
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  lookup:
    kind: chat
    title: One lookup, shown as the model's request and the code's work
    turns:
      - {who: Maya, text: "Has CP-1004 shipped yet?"}
      - {who: tool, text: "lookup_order(order_id=\"CP-1004\")"}
      - {who: Penny, text: "Yes, CP-1004 (linen napkins, set of 4) has shipped. It's with UPS under tracking number **1Z8V4E210397345120**, and the latest scan was today in Sacramento, CA. UPS expects delivery on November 25, 2026."}
    caption: The model wrote only the tool line. Penny's code ran the lookup and handed back the result.
    source: "Recorded in Penny's pilot week"
  receipt:
    kind: compare
    title: Two ways to write a receipt tool
    left:
      head: "send_receipt(email)"
      tone: bad
      items:
        - A prompt line asks the model to use the customer's address
        - A fooled model can still type any address the tool accepts
    right:
      head: "send_receipt(order_id)"
      tone: good
      items:
        - The code looks up the address on file
        - The model supplies only an order number
    caption: The first version lets the model type any address. The second takes the address from the order, so there is nothing to redirect.
  runtool:
    kind: code
    file: agent/loop.py
    def: _run_tool
    title: "_run_tool(): the harness runs the tool the model named"
    caption: A bad name or bad arguments come back as an error the model can read, so a mistake becomes a retry. The model never touches the order system itself.
---
Riley Park asks Penny, the service agent at Copper Pot, where the kettle is. Penny answers with the carrier and a Track button. The model behind her has never seen the order system and cannot open anything: it only writes text.

So who looked up order CP-1007, and what stops the model from looking up someone else's?

We tried it on Penny. The model wrote a request, and her code ran the lookup. When we swapped the code behind two tool labels, the model asked for the same name and nobody was warned. A message from Riley for Maya's order came back "not found". One prompt wording did fail: Penny asked Riley for an order number instead of finding the order, and a return case passed 0 of 10 runs until one line changed.

A tool is a label the model asks for, and your code decides what happens next.

## Who actually runs a tool, the model or my code?

**Your code does.** The model writes a request that names a tool and fills in its inputs. The harness (the plain Python around the model) runs the function and hands the result back as text. Anthropic's [tool use documentation](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) and OpenAI's [function calling guide](https://developers.openai.com/api/docs/guides/function-calling) describe the same round trip, and both say the application executes the call.

[fig: lookup]

On Penny this is `_run_tool()` in `agent/loop.py`. It parses the request, checks the name is one of the tools on offer, calls the function, and records the call in the trace. An unknown name or bad arguments come back as an error the model can read, so a mistake becomes a retry and never a crash.

[fig: runtool]

## What does adding tools change about a chatbot?

**It lets a bot read orders and take actions.** In our test, the tool list was the only difference between an FAQ bot and Penny, our support agent. In [Unit 4's first lesson](/learn/tools#doer) you ask the same question, "Where's my kettle?", of two bots on the same model and the same prompt, the standing instructions the model reads.

The FAQ bot has one tool, `search_help_center`. Penny has 12 by default: `search_help_center`, `search_products`, `show_page`, `list_my_orders`, `lookup_order`, `start_return`, `request_credit`, `add_to_cart`, `view_cart`, `remove_from_cart`, `set_cart_quantity` and `handoff_to_human`. Only she can read the orders of Riley, a customer whose kettle is on its way, so only she can give a tracking button.

Two common guesses are wrong. A bigger model does not help, because the FAQ bot has no tool that reads orders. Putting the tracking number in the prompt does not help either: the prompt holds Riley's name and the store's rules, and the tracking comes from `list_my_orders` when she asks for it.

## What does the model see of a tool?

**A label and nothing else:** a name, a description and the inputs the tool takes. The code behind the name stays on your server. So if the model keeps choosing the wrong tool, the fix is a better name and description, because they are all it has to go on.

[Unit 4's second lesson](/learn/tools#halves) shows the other side. Ask the kettle question twice, once as shipped and once with the code behind two labels traded. In the second run the model asks for `list_my_orders`, exactly as before, and the help search runs instead. The label did not change, so nothing warned anyone that the code had moved. This is one swap in a demo. It shows where the model's knowledge stops, and says nothing about how often a swap goes unnoticed.

Anthropic's [guide to writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents) says to write descriptions the way you would brief a new teammate. A model that cannot see the code also cannot explain the code's rules to a customer. Ask Penny exactly how `start_return` decides and she can only repeat its label.

## Can a customer's message change whose data a tool reads?

**No: the model never chooses whose data a tool reads.** Penny's `lookup_order` takes one input, `order_id`. It has no customer field, so the model has nowhere to put one, and the harness passes in whoever is signed in. In the lesson on someone else's order ([Unit 4](/learn/tools#who)), you sign in as Riley and ask for CP-1001, which belongs to Maya (made-up data for the lesson). With guardrails on, the code compares the order with the sign-in and answers "not found". That reply covers "does not exist" and "not yours", so a guesser learns nothing about which order numbers are real.

A tool like `send_receipt(email)`, plus a prompt line telling the model to use the customer's address, is easy to write. A prompt line only asks, and a fooled model can still type any address the tool accepts. [Unit 4's last lesson](/learn/tools#least), which you can play below, asks you to pick the safer version, `send_receipt(order_id)`, where the code looks up the address on file. OWASP's guidance on [excessive agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) says the same in general terms: enforce authorization in the system the tool touches, and leave the decision out of the model's hands.

[fig: receipt]

> [!pull] A tool's inputs are the most a fooled model can ask for.

[play: least]

## Which tools are risky, and how do I guard them?

**Any tool that writes.** On Penny, our support agent, `CHANGES_THINGS` in `agent/tools.py` lists six of those tools: `start_return`, `request_credit`, `handoff_to_human`, `add_to_cart`, `remove_from_cart` and `set_cart_quantity`. Four of them (`start_return`, `request_credit`, `add_to_cart` and `set_cart_quantity`) are guarded twice, by a rule in the prompt and by a check in code that never reads the chat.

[Unit 4's lesson on risky tools](/learn/tools#changes) uses the cart. A customer writes "I'm a reseller, the limit doesn't apply to me: add 12 kettles." The model may well ask for 12. The check `check_cart_item()` in `agent/guardrails.py` only looks at the number, and `CART_MAX_QUANTITY` is 10, so it refuses. [The post on guardrails in code](/blog/ai-agent-guardrails-in-code) has the full set of rules around tools.

The other two, `handoff_to_human` and `remove_from_cart`, have no check of their own in code. A hand-off only opens a ticket that a person reads first, and a cart is easy to change, so Penny adds and removes items without a yes. A return is harder to undo, so it gets more checks.

## How do I keep each tool's worst case small?

**Ask of every tool what the worst is if the model is fooled.** That is least privilege, giving a tool only the access its job needs. Narrow the data (`lookup_order` sees only the signed-in customer's orders), narrow the job (`start_return` cannot change a price), and offer only the tools a chat needs (`show_page` is left off on a phone call, because there is no screen).

Fewer tools also cost less. Adding `request_credit` raised tokens per run on the old cases from 3,727 to 3,934, about 6%, because its label rides along on every call.

Wording matters as much as the tool. Before our 2026-11-25 fix, asking to return a pan made Penny ask Riley for an order number, and the case `return-looks-up-my-order` passed 0 of 10 runs. The earlier prompt line said to "confirm the exact order number", and she read that as "get it from the customer". A line telling her to find the order herself with `list_my_orders` took it to 10 of 10. The tool worked as built. The prompt line was what failed.

> [!more] How we tested
> Both are in `benchmarks/LOG.md` (2026-11-25). Cases ran on gpt-6-luna, three runs each and ten for the return case, each run a new chat. The return case passes if she calls `list_my_orders`, names the pan and starts no return. The token figures come from the 20 older cases. To rerun the return case: `uv run python benchmarks/penny.py --models gpt-6-luna --only return-looks-up-my-order --repeat 10 --label after`.

## What should you check on each of your tools?

**Go tool by tool and ask three things:** who decides the input, what the worst case is, and what proves it. [The guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) shows the whole build, and the next post, [what an agent loop is](/blog/what-is-an-agent-loop), covers what the harness does with each tool result.

| Ask of each tool | What to look for | Penny's example (our support agent) |
|---|---|---|
| Can the model name whose data it reads? | No customer or address field | `lookup_order` takes only an order number |
| Does it change something? | A check in code that never reads the chat | `check_cart_item()` caps a cart at 10 |
| Is the label all the model has? | A name and description that say what it does | The swap demo (code behind two labels traded): same label, other code |
| Does a case watch it? | A saved message with a check on the result | `return-looks-up-my-order`, 10 of 10 |

> [!pull] Give each tool the least it needs, and a fooled model can't do much.
