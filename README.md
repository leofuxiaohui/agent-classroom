# Agent Classroom

Build and test a real AI service agent, one part at a time.

**Take it in your browser at [agentclassroom.dev](https://agentclassroom.dev)**, with nothing to install, or run it on your own laptop with the quick start below.

It's the website of **Copper Pot**, a fictional home & kitchen store, with **Penny**, a service agent in a chat widget. Penny answers from the help articles and the catalog (prices, stock), looks up the signed-in customer's orders, starts returns, and hands off to a person on a built-in **Help desk**. Short units take her apart one part at a time, with real model calls to try. **Traces** shows every step she took: switch a part off and watch what breaks.

No agent framework. The whole agent is about 2,250 lines of commented Python in `agent/` (counting a stand-in help desk and a reply drafter for it), small enough to read in one sitting, because the point is to see how it works.

**Who it's for:** people who want to build and test AI agents (builders, PMs, developers, solution engineers, solo business owners) and learn by doing it, not by watching slides.

→ **Start at http://localhost:8800/units** once it's running: 25 units, about 11 hours in all (Units 0 to 15 are about 5½), at your own pace. Short on time? Take the ★ **core path**, about 2 hours: Unit 0, a few starred lessons from Units 1 to 6, the Agent page, Unit 8's first lesson, then Units 9 and 15. Some lessons ask for your own work, in the store or in the code; a **Your work** box checks it and earns a badge, and many add an optional coding challenge. [WORKSHOP.md](WORKSHOP.md) is the reading for the two code units, 16 and 17.
→ Then **[MAKE_IT_YOURS.md](MAKE_IT_YOURS.md)**: point the same agent at your own business (rules, help articles, orders) in three steps, and prove it with the same evals. Short on time? You can go straight there after the quick start; its first section says the one command you need.
→ Talk to Penny out loud: **[VOICE.md](VOICE.md)**. Press the mic in the chat (no setup), or give her a phone number with a Twilio trial.
→ New words? The **Glossary** page (http://localhost:8800/glossary) explains each one in plain language and links the unit that teaches it; the same words are in **[GLOSSARY.md](GLOSSARY.md)**.
→ Before real customers: **[GO_LIVE.md](GO_LIVE.md)**. One command checks what a machine can (`scripts/go_live.py`), and a checklist covers what only a person can decide.
→ Before a demo or release, run **[UAT.md](UAT.md)**: over 700 scenarios a person checks in the browser against the real model.

## Quick start (about 5 minutes)

You need an API key for any OpenAI-compatible model: OpenAI, OpenRouter, another OpenAI-compatible API, or a free local model through [Ollama](https://ollama.com) (no key).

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

Already have a `.env`? Press Enter at every question to keep it, or skip setup and run `uv run python scripts/doctor.py`.

You're ready when every line says `OK`. (A `WARN` is fine.) If a line says `FAIL`, it says what to do; fix that, then check again with `uv run python scripts/doctor.py`.

**4. Start the site.**

```bash
uv run uvicorn server:app --port 8800 --reload
```

Open http://localhost:8800/shop, click the chat bubble, and ask *"My kettle's light is blinking red and it won't heat. What does that mean?"* Then open **Traces** to see what Penny did, step by step.

**Kai, your coach.** Kai opens each unit. Press **Ask Kai** at the bottom of the sidebar on any workshop page to ask about agents or this workshop, by text or voice; paste a screenshot to show him a page. On the store it's a short **Store tour** instead. Kai runs on `KAI_MODEL` in `.env` (a small model is fine), or your main model if that's blank (`workshop/coach.py`).

**Or take it with your coding agent.** Open this folder in Claude Code or Codex and ask *"Where do I start?"*. [AGENTS.md](AGENTS.md) tells it to coach rather than do the work for you: hints before answers on the challenges, and it never touches your key. For a whole session, ask for the `coach` skill (`/coach` in Claude Code, `$coach` in Codex).

**Or plug the course into any agent.** The course is an MCP server too, read-only and with no sign-in: add `https://agentclassroom.dev/mcp` (or `http://localhost:8800/mcp`) as a remote MCP connector. Your agent gets the units, each lesson in words, the quick checks (it checks your pick and never gives the answer away), a search of the course and the glossary, and a *teach_unit* prompt. None of it calls a model. The code is `workshop/mcp_server.py`.

```bash
claude mcp add --transport http agent-classroom https://agentclassroom.dev/mcp   # Claude Code
codex mcp add agent-classroom --url https://agentclassroom.dev/mcp               # Codex
```

Can't add an MCP server (ChatGPT on a personal plan, for one)? Give your agent the course's pages instead. Every unit is also plain text at its address plus `.md`:

> Coach me through Agent Classroom, starting from https://agentclassroom.dev/learn/plan.md. Quote the lesson, send me to its page for the Try it, and don't give away a quick check's answer.

Run the behavior tests against the real model:

```bash
uv run python evals/run_evals.py              # 23 cases, about 2 min
uv run python evals/run_evals.py --repeat 3   # run each 3×: is it reliable or just lucky?
uv run python evals/run_evals.py --cases evals/catalog_cases.yaml --repeat 3   # shop questions: prices, colors, specs, reviews
```

### Works on

macOS, Linux and Windows. Before every push, a git hook runs the tests, setup and the doctor on a fresh clone (on macOS), and a person has walked through the whole workshop on macOS. GitHub CI runs the tests, setup and the doctor on Linux for every release and pull request here; Windows passed them too until November 2026, and no person has tried Windows yet. If something breaks for you, please open an issue.

## What's inside

An agent is a model plus a harness: the harness is all the code around the model. In this table, that's every row but Model.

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
| Voice | `agent/voice.py`, `phone.py` | The same Penny, out loud: the mic in the chat (the browser listens and speaks) and a phone line (Twilio webhooks). Voice adds a short note to the prompt and cleans answers for speaking ([VOICE.md](VOICE.md)). |
| Agent assist | `agent/assist.py` | **Draft with Penny** on the Help desk: Penny drafts the person's reply, the person edits and sends it. |
| Website | `server.py`, `web/` | The store (from `shop:` in `business.yaml`, products in `data/products.json`), the help center, the chat widget, the CRM and the Help desk. Then the course, grouped in the sidebar: Plan (Unit 0), Build (Units 1 to 7), Pilot (8 to 13), Launch (14 and 15) and Grow, Advanced for builders (16 to 24), in `web/learn/` with its API in `workshop/learn.py`; Watch (Traces, Review, Monitor: one answer, one chat, the whole week); and You (Learn, with your level and badges, the Certificate and the Glossary). |
| Blog | `blog/`, `seo.py` | A guide and one post per unit (0 to 15) at `/blog`, served as plain HTML with JSON-LD, plus a feed, `sitemap.xml`, `robots.txt` and `llms.txt`, so search engines and AI assistants can read the course. |
| Tests | `tests/` | Deterministic: guardrails, tools, search recall, loop limits, the hand-off loop through the API (fake model). |
| Workshop | `workshop/`, `scripts/check.py`, `challenges/`, `solutions/` | The story, the checks of your own work (`check.py N`, no model calls), the optional challenges (each a failing test to make pass), and one answer for each. |
| Evals | `evals/` | Behavior cases against the real model (`run_evals.py`, pass^k; `report.py` gives the score: passes X/Y, every time out of 3), code checks that run on every case (`code_checks.py`), one-question LLM judges checked against hand labels (`judges/`, `judge_check.py`), and 70 recorded conversations to practise on (30 from the pilot's first day in `day_one/`, 40 for the judge in `judges/`). |

The customers and orders in `data/orders.json` are made up. On the store you are **Riley Park**, a demo customer with a pan you can return (CP-1006) and a kettle on its way (CP-1007). The others are records in the CRM: **Maya** (a kettle she can return), **Jordan** (a skillet past the 30-day window) and **Sam** (a stand mixer bought on Amazon, and final-sale mugs). To chat as one of them, open Penny's ··· menu on the store and pick them under **Sign in as** (the cart and Orders follow, until **Back to Riley**), or pick them under **Test as** on the Agent page. Each customer's chat stays as you move between pages and across server restarts (`data/conversations.json`, gitignored). **New chat** in the ··· menu starts over.

## Status

- ✅ The agent, the store, traces and switches, the CRM, the Help desk, the 21-unit course with its checks of your work and its challenges, a capstone that swaps in your own store (`scripts/new_store.py`), a go-live check (`scripts/go_live.py`), voice on the web and the phone, tests, evals, and a pre-push hook that runs the checks on a fresh clone (`.githooks/pre-push`; the GitHub CI workflow is turned off)
- 🌍 Built, not deployed yet: a hosted site where each student gets their own copy, with limits on every model call ([docs/HOSTED.md](docs/HOSTED.md))
- 🗺️ Next: a hosted site where students only open a link, then a phone number anyone can call with a natural voice
- ⏭️ Optional: send hand-offs to a real help desk ([Chatwoot](https://www.chatwoot.com/), Zendesk, Salesforce) by replacing `create_ticket()`; [Langfuse](https://langfuse.com/) for hosted traces.

Copper Pot, its products, customers and help articles are fictional and written for this workshop.

## Contributing

This repo is published from the maintainer's working copy, one commit per release (each tagged with its date). Issues are welcome: a lesson that confused you, a bug, an idea. A pull request is welcome too; it's applied by hand in the working copy and credited, so it shows up here in the next release rather than as a merge. A few code comments cite rules in the maintainer's playbooks (`COURSE_SOP`, `HOME_SOP`, `BLOG_SOP`) or rows of [UAT.md](UAT.md); the playbooks themselves aren't published.

## License

Two licenses, one for each kind of thing in the repo:

- **The code is MIT** ([LICENSE](LICENSE)): the agent in `agent/`, the server, the pages' scripts, the tests, the scripts and the eval runner. Use it in your own store or product, at work too, and keep the copyright notice.
- **The course material is CC BY-NC-SA 4.0** ([LICENSE-COURSE.md](LICENSE-COURSE.md)): the units in `web/learn/`, the story and Kai's prompt, the challenges and their answers, Copper Pot's store (`business.yaml`, `data/`), the eval cases and recorded conversations, the art in `web/art/`, the blog posts in `blog/`, and the course docs. Read it, take the course, and share it or a changed copy (a translation, a unit rewritten for your team) for free, with credit and under the same license. Don't charge for it or host it in a paid product without asking.

The store you build in [MAKE_IT_YOURS.md](MAKE_IT_YOURS.md) is yours. [LICENSE-COURSE.md](LICENSE-COURSE.md) lists exactly which folders are which.
