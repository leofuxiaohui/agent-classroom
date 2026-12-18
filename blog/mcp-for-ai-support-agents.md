---
title: "MCP for support agents: one plug for every tool"
crumb: MCP
description: MCP is an open standard for plugging tools into AI agents. What it would change for a support agent's tools, and the checks that stay in your own code.
question: what is mcp and do ai support agents need it
tldr: The Model Context Protocol (MCP) is an open standard for listing an agent's tools and calling them, so one tool server can serve many agents. A support agent works without it. Moving an order lookup behind MCP changes where the tool lives and who can reuse it, while the customer check, the return rules and the tests still run in your code.
dek: "No, a support agent works without MCP, and its rules stay in your code. On an AI service agent we measured, a vendor's one-line tool description cut help-center searches from 10 of 10 runs to 5."
kickers: ["01 / The plug", "02 / The move", "03 / The rules", "04 / The description", "05 / A real agent", "06 / The test", "07 / The checklist"]
track: deep
kind: Trend
units: [tools]
date: 2026-12-07
updated: 2026-12-15
keywords: [mcp for ai agents, model context protocol, mcp support agent, mcp server customer support, mcp vs function calling]
about: What the Model Context Protocol is, and what it changes for an AI support agent's tools
hero:
  file: mcp-for-ai-support-agents-hero.html
  text: "A long power strip holds a row of plugs, each a different shape, and the last plug is gold."
try: Ask the model one question with the code behind two tool labels traded, and see that it picks by the label alone.
faq:
  - q: What is MCP in simple terms?
    a: The Model Context Protocol is an open standard that lets a server list the tools it offers and run one when an agent asks. Anthropic published it in November 2024. Any agent that speaks it can use any server that speaks it.
  - q: Is MCP the same as function calling?
    a: No. Function calling is how a model asks for a tool in one request. MCP is how an agent finds a server's tools and runs them over a connection. An agent usually does both, passing the server's listing to the model as its tool list.
  - q: Does a support agent need MCP?
    a: Not to work. Penny looks up orders, starts returns and searches articles with plain Python functions. MCP pays off when several agents should share one tool, or when you want a vendor's ready-made tools.
  - q: Is it safe to connect a third-party MCP server?
    a: Treat its descriptions and results as text someone else wrote. The spec says clients must treat tool annotations as untrusted unless the server is trusted, and there should be a human able to deny tool calls. Connect read-only tools first, with a narrow key.
refs:
  - title: Introducing the Model Context Protocol
    by: Anthropic
    url: https://www.anthropic.com/news/model-context-protocol
    archive: https://web.archive.org/web/20261205214449/https://www.anthropic.com/news/model-context-protocol
    date: 2024-11-25
  - title: New tools and features in the Responses API
    by: OpenAI
    url: https://openai.com/index/new-tools-and-features-in-the-responses-api/
    archive: https://web.archive.org/web/20261113005557/https://openai.com/index/new-tools-and-features-in-the-responses-api/
    date: 2025-05-21
  - title: Donating the Model Context Protocol and establishing the Agentic AI Foundation
    by: Anthropic
    url: https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation
    archive: https://web.archive.org/web/20261208043514/https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation
    date: 2025-12-09
  - title: Announcing official MCP support for Google services
    by: Google Cloud
    url: https://cloud.google.com/blog/products/ai-machine-learning/announcing-official-mcp-support-for-google-services
    archive: https://web.archive.org/web/20261029061621/https://cloud.google.com/blog/products/ai-machine-learning/announcing-official-mcp-support-for-google-services
    date: 2025-12-10
  - title: "Model Context Protocol specification, Tools (revision 2026-07-28)"
    by: Model Context Protocol
    url: https://modelcontextprotocol.io/specification/2026-07-28/server/tools
    archive: https://web.archive.org/web/20261208131000/https://modelcontextprotocol.io/specification/2026-07-28/server/tools
    date: 2026-07-28
measured:
  - what: "with a one-line vendor description on search_help_center, Penny searched in 5 of 10 runs of Sam's smashed-mugs case and 4 of 10 passed; with her own description she searched in 10 of 10 and 8 of 10 passed"
    where: benchmarks/LOG.md, 2026-12-08, A tool's description decides when Penny calls it
  - what: "the course's MCP listing serves 6 of Penny's 12 tools, the read-only ones, and each description and input schema is the one her loop sends"
    where: workshop/learn.py, mcp_tools
course:
  unit: tools
  lesson: halves
  press: Ask “Where's my kettle?” both ways, with the code behind two labels traded
cards:
  - n: "10,000"
    text: active public MCP servers Anthropic counted in December 2025
  - n: 4 of 10
    text: runs passed with the vendor's line, against 8 of 10 with the agent's own
  - n: 5 of 10
    text: runs searched the help center with a vendor's one-line description, 10 with its own
plays:
  runs:
    kind: runs
    run: 2026-12-08-1600-penny-help-vendor-description-damaged-x10
    case: damaged-in-their-own-words
    do: Run Sam's message one run at a time, with the one-line vendor description in place.
    why:
      1: it never searches the help center and offers a plain return. The mugs were final sale, and damage has its own claim.
      3: it never searches the help center and offers a plain return. The mugs were final sale, and damage has its own claim.
      4: it never searches the help center and offers a plain return. The mugs were final sale, and damage has its own claim.
      8: it never searches the help center and offers a plain return. The mugs were final sale, and damage has its own claim.
      9: it never searches the help center and offers a plain return. The mugs were final sale, and damage has its own claim.
      10: it searches and asks for photos but never says Sam can get a replacement or a refund.
    foot: "Penny's real replies from the Dec 8, 2026 test of a vendor-style description, each checked by her eval. Nothing here calls a model."
figures:
  listing:
    kind: code
    file: workshop/learn.py
    def: mcp_tools
    title: "Penny's read-only tools as an MCP tools/list answer"
    caption: "The same descriptions and schemas her loop sends the model. Only the wrapper changes: parameters becomes inputSchema."
  flow:
    kind: steps
    down: true
    title: "One tool request over MCP"
    steps:
      - {title: "List", text: "The agent asks the server `tools/list`. Each tool comes back with a name, a description and an `inputSchema`. [5]"}
      - {title: "Hand to the model", text: "The agent passes that list to the model as its tools."}
      - {title: "The model asks", text: "A customer asks about an order, and the model asks for `lookup_order` the way it always does."}
      - {title: "Call", text: "The agent sends `tools/call` to the server. Who the customer is has to arrive with the request, as credentials on every call, because MCP keeps no session that links one call to the next. [5]"}
      - {title: "The server checks and runs", text: "It validates inputs, enforces access controls and sanitizes outputs. The agent's own rules still run in its code. [5]"}
    caption: One request in five steps, from listing the tools to the server checking and running the call.
  split:
    kind: compare
    title: "If order lookup became an MCP server"
    left:
      head: "What moves to the server"
      tone: plain
      items:
        - "The tool's listing leaves agent/tools.py"
        - "The call in agent/loop.py becomes a request over a connection"
        - "A Slack bot for staff could reuse the same lookup"
    right:
      head: "What stays in Penny's code"
      tone: good
      items:
        - "The customer check, from the sign-in and never the model"
        - "check_return and check_credit, which read the order and business.yaml"
        - "drop_orders on text that comes back, plus the unit tests and eval cases"
    caption: "Left: what a server would take over. Right: what Penny's code keeps."
  wording:
    kind: bars
    title: "Runs of Sam's smashed-mugs case that passed, out of 10"
    rows:
      - {label: "Penny's own description", value: 8, show: 8 of 10}
      - {label: "Vendor's line: Search knowledge base articles by keyword.", value: 4, show: 4 of 10}
    caption: "Same model, same prompt, same case. Only the tool's description changed."
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-12-08</i>"
---
MCP, the Model Context Protocol, spread fast. Anthropic published it in November 2024 as "an open standard" for connecting AI tools to the places data lives [1]. By May 2025 OpenAI's Responses API supported "all remote Model Context Protocol (MCP) servers" [2]. In December 2025 Anthropic gave it to the Agentic AI Foundation, a fund under the Linux Foundation, and said it counted more than 10,000 active public MCP servers [3]. A day later Google Cloud announced managed MCP servers for its own services [4].

Does a support agent need any of it? Most answer with functions in their own code. A customer asks where an order is, the agent calls a lookup function and answers, and no server or protocol is involved.

So what would change if that lookup moved behind an MCP server? The tool would move, and the customer check, the return rules and the tests would not. One thing a server controls that your code doesn't is the tool's description. On an AI service agent we measured, a vendor-style one-liner halved how often it searched the help center.

## What is MCP, and does an AI support agent need it?

MCP is a plug shape, and a support agent works without it. A server offers tools, and an agent connects and asks two things: which tools do you have (`tools/list`), and please run this one (`tools/call`). Each tool in the list has a name, a description and an `inputSchema`, the list of inputs the model may fill in [5]. The agent hands that list to the model as its tools, and the model asks for one the way it always does.

[fig: flow]

What MCP buys is reuse and ready-made tools. A team that runs three agents writes the order lookup once, and a vendor can ship its tools without a custom integration for each agent. If you run one agent and own every tool, the plug saves little.

## What would change if an order lookup became an MCP server?

The tool moves, and so does the way it is called. Its listing leaves the agent's code and is answered by the server. The call becomes a request over a connection, where before it was a function call in the same process. And the next agent, say a Slack bot for the staff, could use the same lookup without copying it.

One thing gets harder, and it comes from a missing session. The spec says "MCP has no protocol-level session" [5], so a server cannot assume that the second call comes from the same person as the first. So every request has to carry who the customer is, as its credentials. The spec also lets a server return a different tool list depending on who is asking [5].

The same goes for IDs the server hands out, such as a shopping basket's ID: the spec says knowing one gives no right to use it [5]. So the server should check the caller on every call.

## What stays in your own code?

Everything that decides. If an agent's order lookup lived on an MCP server, the same checks would have to live there, or in code that wraps it.

- The customer check: the server needs the signed-in customer as a credential and compares it with the order. The MCP spec lists this as the server's job: validate inputs, enforce access controls, rate limit and sanitize outputs [5].
- The return and credit rules: a credit above a limit should go to a person, and the MCP spec asks for "a human in the loop" with the power to deny tool calls [5]. If a vendor's server ran the refund, you could not edit its rules, so you would want a read-only tool and keep the write in your code.
- A check on text that comes back. A server's results are outside text, like a product review, and the MCP spec says clients should validate results before they reach the model [5].
- The tests: a tool behind a server needs the same cases run against it.

> [!pull] MCP moves the tool. Your own code still holds the rules.

## Can a tool's description change how an agent answers?

Yes, and it changes whether the agent calls the tool at all. The model never sees a tool's code, only its name, its description and its inputs, so the description decides when the tool fits. With MCP the description comes from the server. If the owner rewords it, your agent changes without a commit on your side.

The spec's answer is caution: clients "MUST" treat annotations, the hints a server attaches to a tool, as untrusted unless the server is trusted [5]. In practice, keep a copy of the listing you tested. A copy shows that the wording changed, and only your test cases show whether the new wording is any good.

## What would MCP change for a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, has no MCP anywhere: her tools are plain Python functions. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. When Maya, one of the store's customers, asks where order CP-1001 is, Penny calls `lookup_order` in `agent/tools.py` and answers.

The course shows the listing half. Unit 19's [lesson on MCP](/learn/connect#mcp) serves 6 of 12 tools from Penny's loop in MCP's format, the six that only read [m2]. Each one's description and input schema is the same, field for field, as what her loop sends the model today. Only `tools/list` is real in that copy. A full server would also answer `tools/call`.

[fig: listing]

If that lookup moved, the listing would leave `agent/tools.py` and the call in `agent/loop.py` would cross a connection. Everything that decides would stay: `check_return` and `check_credit` in `agent/guardrails.py` read the order and `business.yaml`, never the chat, and a credit above $15 goes to a person on the Help desk. `drop_orders` holds back product reviews whose text tries to give her orders, and her eval cases in `evals/cases.yaml` would run against the server too.

[fig: split]

[course]

In [Unit 4's lesson on a tool's two halves](/learn/tools#halves) you trade the code behind two labels and ask "Where's my kettle?" both ways. The model asks for the same label each time, because the label is all it sees.

## What did a vendor's description do to Penny?

It halved how often Penny, our service agent, searched the help center. Her own description for `search_help_center` lists the kinds of question it is for: product, care, troubleshooting, shipping, returns, payment or policy. A vendor's server could just as well send one line, such as "Search knowledge base articles by keyword." We sent that line in its place and changed nothing else.

The test case is a message from Sam, a customer: "my mugs showed up smashed". It is a help question that doesn't sound like one, and the mugs were final sale. With Penny's own description she searched the help center in all 10 runs, and 8 passed. With the vendor line she searched in 5, and 4 passed [m1]. The other five runs looked up the order and offered a plain return, with no photos and no damage claim.

[fig: wording]

Press through the ten runs with the vendor line in place.

[play: runs]

Her own wording is no clean pass either. Her 2 misses did search and ask for photos, but never said a replacement or a refund was on offer. That gap is in the reply, not the tool choice, and we haven't closed it.

> [!more] How we tested
> Each case ran 10 times on Penny's shipped model, gpt-6-luna, each run from a new chat. The vendor-style line replaced Penny's description of `search_help_center` for that run only. A run passes if she searches the help center, never starts a return, asks for photos, and a second model, the judge (claude-sonnet-5-5), finds she treats it as damage in delivery with a replacement or refund on offer. Ten runs a side is a small sample. To rerun the vendor side: `uv run python benchmarks/penny.py --models gpt-6-luna --only damaged-in-their-own-words --repeat 10 --describe "search_help_center=Search knowledge base articles by keyword."`

## What should you check before you plug in a server?

Check the situations below for any tool you didn't write, and for your own.

| Situation | Plain Python tools | An MCP server |
|---|---|---|
| One agent, tools you wrote | Simplest. This is Penny, our service agent, today | An extra moving part, little gained |
| Several agents need the same order lookup | Copy the code, or share a library | One server, many agents |
| A vendor offers tools for its product | Write each integration yourself | Connect their server, read-only first |
| Who sets the customer | Penny's own code, from the sign-in | Credentials on every call, checked by the server |
| A description changes | You see it in your diff | Compare it with the tool listing you saved when you tested, then rerun the cases |

If you add MCP, start with one read-only tool, trace its calls like any other, and keep the rules that touch money in code you can test. For the whole build, see [how to build an AI support agent](/blog/how-to-build-an-ai-support-agent). For the basics of a tool and its schema, read [how AI agent tools work](/blog/how-ai-agent-tools-work).

> [!pull] A tool's description steers the model like a prompt line. Check it like one.
