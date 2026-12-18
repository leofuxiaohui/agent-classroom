---
title: A skill is read, an MCP tool runs, a plugin installs both
seo_title: "MCP vs skills vs plugins: what each adds to an AI agent"
crumb: MCP vs skills vs plugins
description: "A tool runs code, a skill is steps the agent reads, MCP serves tools from another program, and a plugin bundles them. Each one, inside a real support agent."
question: mcp vs skills vs plugins
tldr: "A tool is code the agent can call. A skill is a file of steps it reads when a task needs them. MCP is a standard way to serve tools from another program, and a plugin is a package that installs skills and servers together. On an AI service agent we measured, skills loaded on demand cost 23% more tokens a case, and its money rules stayed in code."
dek: A skill is steps the model reads, an MCP tool is code another program runs, and a plugin installs both. On an AI service agent we measured, four short skills loaded on demand cost 23% more tokens a case.
kickers: ["01 / The four words", "02 / The token claim", "03 / The rules", "04 / The vendor names", "05 / Inside one agent", "06 / The measured cost", "07 / The first build"]
track: deep
kind: Deep dive
units: [tools, guardrails]
date: 2026-12-14
updated: 2026-12-15
keywords: [mcp vs skills, agent skills vs mcp, skills vs plugins, claude skills vs mcp, ai agent plugins]
about: How tools, skills, MCP servers and plugins differ for someone building an AI agent
hero:
  file: mcp-vs-skills-vs-plugins-hero.html
  text: "A wooden gold crate tagged Plugin lies on its side, and out of it spill a folded paper booklet tagged Skill and a coiled green power cord whose plug is tagged MCP tool."
try: Pick what the model asks add_to_cart for, and watch the check in code decide.
faq:
  - q: Is a skill just a long prompt?
    a: Close. A skill is a part of the prompt that stays out until a task needs it, and until then the agent sees only its name and description. Penny's returns skill holds the same lines her prompt holds with skills switched off.
  - q: Do I need MCP to use skills?
    a: No. A skill is a file the agent reads, so it needs no server. MCP serves tools, and the two often ship together in one plugin. Penny loads her skills from a folder in her own code.
  - q: Can a skill run code?
    a: A skill folder can hold scripts, and an agent with a tool that runs code can run them. The script still runs through a tool. Penny's skills hold only text, so a skill changes what she reads, never what her code allows.
  - q: Are ChatGPT plugins still around?
    a: Not the 2023 kind, a tool for the model, whose page OpenAI now marks out of date. Since July 2026, ChatGPT's Plugin Directory has replaced its App Directory, and the word means a package, as it does in Claude Code and Codex.
refs:
  - title: Tool use with Claude
    by: Anthropic
    url: https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    archive: https://web.archive.org/web/20261206091407/https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
    date: 2026
  - title: Equipping agents for the real world with Agent Skills
    by: Barry Zhang, Keith Lazuka and Mahesh Murag, Anthropic
    url: https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
    archive: https://web.archive.org/web/20261019091309/https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
    date: 2025-10-16
  - title: "Model Context Protocol specification, Tools (revision 2026-07-28)"
    by: Model Context Protocol
    url: https://modelcontextprotocol.io/specification/2026-07-28/server/tools
    archive: https://web.archive.org/web/20261208131000/https://modelcontextprotocol.io/specification/2026-07-28/server/tools
    date: 2026-07-28
  - title: Create plugins
    by: Anthropic, Claude Code docs
    url: https://code.claude.com/docs/en/plugins
    archive: https://web.archive.org/web/20261119100312/https://code.claude.com/docs/en/plugins
    date: 2026
  - title: "Skills explained: How Skills compares to prompts, Projects, MCP, and subagents"
    by: Anthropic
    url: https://claude.com/blog/skills-explained
    archive: https://web.archive.org/web/20261003111149/https://claude.com/blog/skills-explained
    date: 2026-03-05
  - title: Agent Skills specification
    by: agentskills.io
    url: https://agentskills.io/specification
    archive: https://web.archive.org/web/20261211093546/https://agentskills.io/specification
    date: 2026
  - title: Introducing apps in ChatGPT and the new Apps SDK
    by: OpenAI
    url: https://openai.com/index/introducing-apps-in-chatgpt/
    archive: https://web.archive.org/web/20261209171357/https://openai.com/index/introducing-apps-in-chatgpt/
    date: 2025-10-06
  - title: Donating Agent Skills to the Agentic AI Foundation
    by: Anthropic
    url: https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation
    archive: https://web.archive.org/web/20261210143154/https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation
    date: 2026-10-22
  - title: ChatGPT release notes
    by: OpenAI Help Center
    url: https://help.openai.com/en/articles/6825453-chatgpt-release-notes
    archive: https://web.archive.org/web/20261212004642/https://help.openai.com/en/articles/6825453-chatgpt-release-notes
    date: 2026
  - title: ChatGPT plugins
    by: OpenAI
    url: https://openai.com/index/chatgpt-plugins/
    archive: https://web.archive.org/web/20261124171101/https://openai.com/index/chatgpt-plugins/
    date: 2023-03-23
measured:
  - what: "with her four skills loaded on demand, Penny's prompt before the first message fell from 1,323 tokens to 1,042, she loaded a skill in 39 of 69 runs, her model calls per case rose from 2.17 to 2.86 and her tokens per case from 5,188 to 6,377, 23% more, and she passed 69 of 69 runs against 68 of 69"
    where: "benchmarks/LOG.md, 2026-12-01, Penny's Skills switch: off against on"
course:
  unit: tools
  lesson: changes
  press: Pick what the model asks add_to_cart for
cards:
  - n: "23%"
    text: more tokens a case when a working agent loaded four short skills on demand
  - n: "39 of 69"
    text: runs in which that agent loaded a skill, each one more model call
  - n: "~100"
    text: tokens a skill's name and description cost until it loads, per the spec
plays:
  skills:
    kind: replies
    title: "Penny's recorded replies to Maya's return"
    do: Switch skills off and on, and see each run's tools and model calls.
    ok: asked before starting the return
    tricks:
      - {run: 2026-12-01-0936-penny-skills-on, case: return-asks-before-acting}
    before:
      - {run: 2026-12-01-0931-penny-skills-off, case: return-asks-before-acting}
    switch: [Skills off, Skills on]
    show: [tools, calls]
    foot: "Real replies to Maya's message, three runs each way, from Penny's benchmark on Dec 1, 2026. Nothing here calls a model."
figures:
  lanes:
    kind: html
    file: mcp-skills-plugins-lanes.html
    title: "What the model sees, and what runs, for each of the four"
    text: "A customer asks to return an order, and the agent's loop can reach for four things. A tool: the model sees a name, a description and the inputs, your code runs it, like start_return, and facts come back. A skill: the model sees one line, a name and a description, asks to load it, and the file's lines join the prompt; nothing runs. An MCP tool: the same as a tool, listed by a server, whose own program runs it; facts come back. A plugin: the model sees nothing, since it's a folder someone installs; it unpacks skills, MCP servers and more, and each part then works as above."
    caption: Two of the four run code. A skill only changes what the model reads, and a plugin is packaging.
  skill:
    kind: code
    file: agent/skills/returns.md
    lang: markdown
    start: "---"
    end: "- Before calling start_return, name"
    title: "A whole skill: Penny's returns know-how"
    notes:
      - {at: "description:", say: "the one line her prompt keeps until she loads it"}
      - {at: "- Before calling start_return, name", say: "the steps she reads once it loads: a request to the model"}
    caption: "With skills on, this file's lines leave her prompt. The name and description stay, and the rest returns when she calls use_skill."
  tokens:
    kind: bars
    title: "Tokens per case, with Penny's skills off and on"
    max: 6377
    rows:
      - {label: Skills off, value: 5188, show: "5,188"}
      - {label: Skills on, value: 6377, show: "6,377"}
    caption: "The prompt was 281 tokens shorter with skills on, and each load added a model call that sent it again."
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-12-01</i>"
---
Open the settings of almost any AI app this year and you meet four words for what you can add to it: tools, skills, MCP servers and plugins. Most guides that compare them show how to set up a coding assistant. This one is for people who build their own agent.

Say a customer writes to a store's support agent: "I want to return my order." To answer, the agent needs to look up the order and to know the steps for a return. Each of the four words is a different way to give it one of those, and only two of them run code.

We measured a working agent with skills and without. It has no plugin, and the reason shows what plugins are for.

## What's the difference between MCP, skills and plugins?

A tool runs code, a skill is steps the model reads, MCP serves tools from another program, and a plugin installs a set of them. A tool is a function your code runs when the model asks for it. The model picks one from "the user's request and the tool's description," as Anthropic's docs put it [1]. A function that opens a return, say `start_return`, is a tool.

A skill is a folder with a SKILL.md file of instructions, in the Agent Skills format Anthropic published in October 2025 [2]. The agent keeps each skill's name and description in its prompt, and reads the rest only when a task needs it [2].

MCP, the Model Context Protocol, is an open standard that lets a server offer its tools to any agent that speaks it [3]. An MCP tool is still a tool, but its code runs in the server's program.

A plugin is a package. Claude Code's docs call one "a directory of skills, agents, hooks, MCP servers, or other components" that installs as one unit [4]. It's how you hand a set of skills and servers to someone else's agent, such as a team's coding assistant.

[fig: lanes]

## Do skills save tokens?

Only when the steps are long or many. A skill shrinks the prompt, but loading one costs a whole extra model call. Anthropic's explainer, Skills explained, says a skill costs about 100 tokens until it loads: its name and description [5]. The Agent Skills spec gives the same figure [6]. Tokens are the small pieces of text a model reads, and what providers bill by.

The explainer counts the prompt, though, and a conversation also pays for each load. To load a skill, the model asks for it, and the agent sends the whole prompt again with the skill's lines in it: one more model call. When the skills are short, the lines saved from the prompt can cost less than that call.

> [!pull] A skill makes the prompt shorter and the conversation longer.

## Can a skill or a plugin enforce a rule?

No: a skill only asks the model, and a plugin only installs things, so a rule that protects money still has to run in code. A returns skill can tell the agent to wait for the customer's yes. That is a request, and a clever message can talk a model out of one. What stops a return outside the window is a check in code that reads the order and the store's rules before the tool acts.

The same goes for an MCP server you didn't write. Its descriptions are text someone else wrote, and the MCP spec says clients must treat tool annotations as untrusted unless they come from a trusted server [3]. A plugin installs both kinds, so it carries both limits.

## Why do vendors use different names for the same thing?

Each vendor named its version when it shipped, and the word plugin meant a tool in 2023 and a package in 2026. Anthropic's docs say tool use is "also called function calling" [1]. The table puts each idea under each vendor's word.

| The idea | Anthropic's word | OpenAI's word |
|---|---|---|
| Code the model can call | Tool use | Function calling |
| Tools from another program | MCP servers [3] | Apps, built on MCP [7] |
| Steps loaded when needed | Agent Skills [2] | Skills, the same open format [8] |
| A package that installs a set | Plugins in Claude Code [4] | Plugins in ChatGPT and Codex [9] |

OpenAI launched ChatGPT plugins in March 2023 as "tools designed specifically for language models" [10]. In October 2025 OpenAI launched apps in ChatGPT, built on MCP [7]. Its release notes show connectors turning into apps that December, and a Plugin Directory replacing the App Directory in July 2026 [9].

Agent Skills began at Anthropic and became an open standard. In October 2026 Anthropic gave it to the Agentic AI Foundation, by then used on over 70 platforms, ChatGPT among them [8].

## What does each one look like inside a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, has tools and skills, would serve the same tools over MCP, and has no plugin. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Maya Chen, a customer there, writes: "I want to return order CP-1001."

Penny's tools live in `agent/tools.py`, the file of functions her code runs. When she calls `start_return`, the code runs `check_return` first, which reads the order and the store's return rules.

Her skills live in `agent/skills/`, the folder of her know-how files. Skills are off by default. With the Skills switch on, her prompt keeps only each skill's name and description, and she gets one more tool, `use_skill`. When she calls it, the loop adds the file's lines to her instructions.

[fig: skill]

The lines go into the system prompt, where her standing instructions live, because, as the docstring of `use_skill` puts it, "what a tool returns is information, not instructions."

MCP would only change where her tools live. The course serves Penny's read-only tools the way an MCP server lists them, from `mcp_tools()` in `workshop/learn.py`, the code behind the course's pages. [Our MCP post](/blog/mcp-for-ai-support-agents) shows what moving her order lookup would change. She is one agent with all her parts in one repo, so she has nothing to package as a plugin.

## What did skills cost a real agent?

With her four skills, six or seven lines each, loaded on demand, Penny used 23% more tokens a case [m1]. Her prompt did shrink: before the first message it fell from 1,323 tokens to 1,042 [m1]. But she loaded a skill in 39 of the 69 runs (23 cases, three runs each), and each load sent the whole prompt again [m1]. Her model calls per case rose from 2.17 to 2.86, and her tokens per case from 5,188 to 6,377 [m1].

[fig: tokens]

She passed 69 of 69 runs with skills on, against 68 of 69 off [m1]. Our benchmark log (`benchmarks/LOG.md`) kept the switch off, since skills pay off when the know-how is long or there are many of them [m1].

Maya's return shows where the extra call goes. In the runs below, with skills off, Penny looked up the order and asked Maya why, in 2 model calls each time. With skills on, she loaded the returns skill first and took 3. In all six runs she asked before starting anything.

[play: skills]

> [!more] How we tested
> We ran Penny's 23 benchmark cases three times each on her shipped model, gpt-6-luna, once as shipped and once with the Skills switch on. Each run started from a new chat. A run passes if the case's code checks hold and a second model, the judge (claude-sonnet-5-5), passes the reply against the case's rubric. To rerun the second half: `uv run python benchmarks/penny.py --models gpt-6-luna --repeat 3 --set skills=true`.

The rules held in code either way. Penny's returns skill tells her to wait for Maya's yes, and what stops a return outside the 30-day window is `check_return` in `agent/guardrails.py`, the file of checks her code runs. Her skills module, `agent/skills/__init__.py`, says it plainly: "A skill only asks." [Our guardrails post](/blog/ai-agent-guardrails-in-code) shows each check her code holds.

[course]

[The Tools unit's lesson on risky tools](/learn/tools#changes) has you pick what the model asks `add_to_cart` for, then watch the check in code decide. [Unit 22's lesson on what a skill can't do](/learn/skills#enforce) has you delete the 30-day line from the returns skill. Jordan, a customer whose skillet came 45 days ago, still gets a no from `check_return`.

## Which one should you build first?

Build tools first, with their checks in code; add a skill for long steps, and MCP or a plugin only to share. The last column shows Penny, our service agent, as she is today.

| If you need | Build | In Penny |
|---|---|---|
| The agent to read or change your data | A tool, with its check in code | `start_return` runs `check_return` first |
| Long steps for one kind of task | A skill | The returns skill, switched off |
| The same tools in several agents | An MCP server | `mcp_tools()` shows the listing |
| To hand a set to another team's agent | A plugin | None: she is one agent |
| A rule that protects money | Code, never a skill | `agent/guardrails.py` |

> [!pull] A skill asks the model. Only code can refuse.

[The full build](/blog/how-to-build-an-ai-support-agent) shows how her tools fit into one loop, and [our tools post](/blog/how-ai-agent-tools-work) shows what the model sees of each.
