<div align="center">

# Agent Classroom

**Build a real AI service agent in plain Python. Break it. Prove it works.**

A free, hands-on course: 25 units, no agent framework, and an agent small enough to read in one sitting.

[**▶ Take it in your browser**](https://agentclassroom.dev) · [Run it on your laptop](#quick-start-about-5-minutes) · [The course](#the-course) · [Blog](https://agentclassroom.dev/blog)

[![Tests](https://github.com/leofuxiaohui/agent-classroom/actions/workflows/ci.yml/badge.svg)](https://github.com/leofuxiaohui/agent-classroom/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
![No framework](https://img.shields.io/badge/agent%20framework-none-2E7D6B)
[![Code: MIT](https://img.shields.io/badge/code-MIT-informational)](LICENSE)
[![Course: CC BY-NC-SA 4.0](https://img.shields.io/badge/course-CC%20BY--NC--SA%204.0-lightgrey)](LICENSE-COURSE.md)

![Penny answers a customer on the store, then Traces shows every step she took](docs/readme/demo.webp)

</div>

## What you'll build

**Penny**, the service agent on the website of **Copper Pot**, a made-up home & kitchen store. She answers from the help articles and the catalog (prices, stock), looks up the signed-in customer's orders, starts returns, and hands off to a person on a built-in **Help desk**. The course follows her from her first prompt to launch, one part at a time, with real model calls:

- **Build it.** Give Penny instructions, knowledge, memory and tools.
- **Break it.** Challenge her with difficult requests. Discover why she fails.
- **Prove it.** Run evals, compare results and measure improvements.
- **Run it.** Watch real chats for speed, errors and hand-offs, and act on alerts.

**Traces** shows every step she took: switch a part off and watch what breaks.

The whole agent is about 2,250 lines of commented Python in `agent/` (counting a stand-in help desk and a reply drafter for it), because the point is to see how it works.

**Who it's for:** people who want to build and test AI agents (builders, PMs, developers, solution engineers, solo business owners) and learn by doing it, not by watching slides.

## How Penny works

```mermaid
flowchart LR
    you(["Customer"]) --> loop["agent/loop.py<br/>the loop"]
    loop <--> model["agent/llm.py<br/>any OpenAI-compatible model"]
    loop <--> tools["agent/tools.py<br/>12 tools: help center, catalog,<br/>orders, returns, cart, hand-off"]
    tools --> data[("data/<br/>articles, products, orders")]
    guard["agent/guardrails.py<br/>rules in code"] -. checks every tool call<br/>and answer .-> loop
    loop --> trace["agent/trace.py<br/>every step"] --> traces(["Traces page"])
    tools -- hand-off --> desk(["Help desk<br/>a person answers"])
    loop --> answer(["Answer"])
```

An agent is a model plus a harness: the harness is all the code around the model. In this picture, that's everything but the model. [What's inside](#whats-inside) lists every part and its file.

## The course

```mermaid
flowchart LR
    plan["<b>Plan</b><br/>Unit 0"] --> build["<b>Build</b><br/>Units 1 to 7<br/>prompt, memory, knowledge,<br/>tools, loop, guardrails"]
    build --> pilot["<b>Pilot</b><br/>Units 8 to 13<br/>tracing, error analysis,<br/>evals, judges, monitoring"]
    pilot --> launch["<b>Launch</b><br/>Units 14 and 15<br/>launch, ROI"]
    launch --> grow["<b>Advanced</b><br/>Units 16 to 24<br/>the code, deploy, MCP,<br/>voice, vector search"]
```

| Path | What it covers | Time |
|---|---|---|
| ★ **Core path** | Unit 0, a few starred lessons from Units 1 to 6, the Agent page, Unit 8's first two lessons, then Units 9 and 15 | about 2 hours |
| **Basic certificate** | Units 0 to 15, in the browser | about 5½ hours |
| **Advanced certificate** | all 25 units, Units 16 to 24 in the code | about 11 hours |

Each lesson is the same four blocks: read a short scene, try it on the live agent, read the takeaway, answer a quick check. Some lessons ask for your own work, in the store or in the code; a **Your work** box checks it and earns a badge, and many add an optional coding [challenge](challenges/README.md). [WORKSHOP.md](WORKSHOP.md) is the reading for the two code units, 16 and 17.

Short on time? Take the ★ core path, about 2 hours: Unit 0, a few starred lessons from Units 1 to 6, the Agent page, Unit 8's first two lessons, then Units 9 and 15.

## Quick start (about 5 minutes)

You need an API key for any OpenAI-compatible model: OpenAI, OpenRouter, another OpenAI-compatible API, or a free local model through [Ollama](https://ollama.com) (no key). Or skip all of this and [take it in your browser](https://agentclassroom.dev).

**1. Install uv** (once). It installs Python and everything else for you.

```bash
# macOS or Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then open a new terminal so it can find `uv`.

**2. Get the code.**

```bash
git clone https://github.com/leofuxiaohui/agent-classroom.git
cd agent-classroom
```

**3. Connect a model.** Setup asks which provider you use and lists the models it serves. Your key is hidden as you type. Setup writes `.env` and then checks everything:

```bash
uv run python scripts/setup.py
```

You're ready when every line says `OK`. (A `WARN` is fine.) If a line says `FAIL`, it says what to do; fix that, then check again with `uv run python scripts/doctor.py`.

**4. Start the site.**

```bash
uv run uvicorn server:app --port 8800 --reload
```

Open http://localhost:8800/shop, click the chat bubble, and ask *"My kettle's light is blinking red and it won't heat. What does that mean?"* Then open **Traces** to see what Penny did, step by step. The course starts at http://localhost:8800/units.

## Learn your way

- **Kai, your coach.** Kai opens each unit. Press **Ask Kai** at the bottom of the sidebar on any workshop page to ask about agents or this workshop, by text or voice. Kai runs on `KAI_MODEL` in `.env` (a small model is fine), or your main model if that's blank.
- **With your coding agent.** Open this folder in Claude Code or Codex and ask *"Where do I start?"*. [AGENTS.md](AGENTS.md) tells it to coach rather than do the work for you. For a whole session, ask for the `coach` skill (`/coach` in Claude Code, `$coach` in Codex).
- **In any agent, over MCP.** The course is a read-only MCP server with no sign-in: the units, each lesson in words, the quick checks (it never gives an answer away), a search and the glossary.

  ```bash
  claude mcp add --transport http agent-classroom https://agentclassroom.dev/mcp   # Claude Code
  codex mcp add agent-classroom --url https://agentclassroom.dev/mcp               # Codex
  ```

  No MCP? Every unit is also plain text at its address plus `.md`, such as https://agentclassroom.dev/learn/plan.md.
- **New words?** The [Glossary](GLOSSARY.md) explains each one in plain language and names the unit that teaches it.

## Then make it yours

- **[MAKE_IT_YOURS.md](MAKE_IT_YOURS.md):** point the same agent at your own business (rules, help articles, orders) in three steps, and prove it with the same evals.
- **[VOICE.md](VOICE.md):** talk to Penny out loud: press the mic in the chat (no setup), or give her a phone number with a Twilio trial.
- **[GO_LIVE.md](GO_LIVE.md):** before real customers. One command checks what a machine can (`scripts/go_live.py`), and a checklist covers what only a person can decide.

Run the behavior tests against the real model:

```bash
uv run python evals/run_evals.py              # 23 cases, about 2 min
uv run python evals/run_evals.py --repeat 3   # run each 3×: is it reliable or just lucky?
```

## What's inside

<details>
<summary>Every part of Penny and the site, and its file</summary>

| Part | File | What it does |
|---|---|---|
| Loop | `agent/loop.py` | One customer message → model ⇄ tools → answer. The whole agent. |
| Model | `agent/llm.py` | One function that calls any OpenAI-compatible API. Swap models in `.env`. |
| Business | `business.yaml`, `stores/` | The store's facts and rules (return window, sales channels, safety words, tone). `STORE=stores/<name>` in `.env` runs your own store instead ([MAKE_IT_YOURS.md](MAKE_IT_YOURS.md)). |
| Context | `agent/prompt.md` | The support playbook the model follows. |
| Context | `agent/knowledge.py`, `data/articles/` | 21 help articles, split into sections and ranked with BM25 keyword search. |
| Tools | `agent/tools.py`, `data/products.json` | 12 tools: search the help center, search the product catalog (prices and stock), show a store page, list and look up orders, start a return, ask for store credit, add to, view, change and remove from the cart, and hand off to a person. The customer comes from the session, never from the model. |
| Guardrails | `agent/guardrails.py` | Rules in code: safety stop, secret redaction, return eligibility, store credit (over $15 waits for a person's yes on the Help desk), the cart's limits, and holding back tool text that gives Penny orders (`drop_orders`). |
| Observability | `agent/trace.py` | One trace per message: every model call, tool call and guardrail decision. |
| Hand-off | `agent/helpdesk.py` | A tiny help desk standing in for Chatwoot or Zendesk: queue, claim, reply, hand back. The agent reaches it only through `create_ticket()`. |
| Voice | `agent/voice.py`, `phone.py` | The same Penny, out loud: the mic in the chat (the browser listens and speaks) and a phone line (Twilio webhooks) ([VOICE.md](VOICE.md)). |
| Agent assist | `agent/assist.py` | **Draft with Penny** on the Help desk: Penny drafts the person's reply, the person edits and sends it. |
| Website | `server.py`, `web/` | The store, the help center, the chat widget, the CRM and the Help desk; the course in `web/learn/` with its API in `workshop/learn.py`; Traces, Review and Monitor to watch one answer, one chat or the whole week. |
| Blog | `blog/`, `seo.py` | A guide and one post per unit (0 to 15) at `/blog`, plus a feed, `sitemap.xml`, `robots.txt` and `llms.txt`. |
| Tests | `tests/` | Deterministic: guardrails, tools, search recall, loop limits, the hand-off loop through the API (fake model). |
| Workshop | `workshop/`, `scripts/check.py`, `challenges/`, `solutions/` | The story, the checks of your own work (`check.py N`, no model calls), the optional [challenges](challenges/README.md) (each a failing test to make pass), and one answer for each. |
| Evals | `evals/` | Behavior cases against the real model (`run_evals.py`, pass^k), code checks that run on every case (`code_checks.py`), one-question LLM judges checked against hand labels (`judges/`, `judge_check.py`), and 70 recorded conversations to practise on. |

The customers and orders in `data/orders.json` are made up. On the store you are **Riley Park**, with a pan you can return (CP-1006) and a kettle on its way (CP-1007). **Maya**, **Jordan** and **Sam** are other customers; chat as one of them from **Sign in as** in Penny's ··· menu, or **Test as** on the Agent page.

</details>

### Works on

macOS, Linux and Windows. Before every push, a git hook runs the tests, setup and the doctor on a fresh clone, on the maintainer's Mac and Windows PC, and GitHub CI runs them on Linux for every release here. A person has walked through the whole workshop on macOS. If something breaks for you, please [open an issue](https://github.com/leofuxiaohui/agent-classroom/issues).

## Contributing

This repo is published from the maintainer's working copy, one commit per release, each tagged with its date. Issues are welcome: a lesson that confused you, a bug, an idea. A pull request is welcome too; it's applied by hand in the working copy and credited, so it shows up here in the next release rather than as a merge. A few code comments cite rules in the maintainer's playbooks (`COURSE_SOP`, `HOME_SOP`, `BLOG_SOP`) or rows of the acceptance tests (`UAT.md`); the playbooks themselves aren't published.

## License

- **The code is MIT** ([LICENSE](LICENSE)): the agent in `agent/`, the server, the pages' scripts, the tests, the scripts and the eval runner. Use it in your own store or product, at work too, and keep the copyright notice.
- **The course material is CC BY-NC-SA 4.0** ([LICENSE-COURSE.md](LICENSE-COURSE.md)): the units, the story and Kai's prompt, the challenges and their answers, Copper Pot's store, the eval cases and recorded conversations, the art and the blog posts. Share it or a changed copy for free, with credit and under the same license. Don't charge for it or host it in a paid product without asking.

Copper Pot, its products, customers and help articles are fictional and written for this workshop. The store you build in [MAKE_IT_YOURS.md](MAKE_IT_YOURS.md) is yours.

**Also from Agent Classroom, for fun:** four art pieces you play in the browser, each with its own repo: the [Gesture Tree](https://github.com/leofuxiaohui/gesture-tree), the [Christmas card maker](https://github.com/leofuxiaohui/christmas-card-maker), [Alice's Paper Wonderland](https://github.com/leofuxiaohui/paper-wonderland) and [Jingle Bell Jazz](https://github.com/leofuxiaohui/jingle-bell-jazz).
