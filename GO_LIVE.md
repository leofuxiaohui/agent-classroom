# Go live

Your agent works in the demo. (New words? [GLOSSARY.md](GLOSSARY.md).) Before a real customer talks to it, check two things: what a machine can check, which takes one command, and what only a person can decide, which is a checklist. Do them in that order. There's no point reading conversations by hand while a test is red.

This is the same whether you run Copper Pot or your own store ([MAKE_IT_YOURS.md](MAKE_IT_YOURS.md)).

---

## Part 1 · The machine checks (1 min)

```bash
uv run python scripts/go_live.py
```

It makes no model calls. It reads what you already ran, and it says what to do next for each line:

| Check | It proves | If it isn't OK |
|---|---|---|
| **Tests** | The agent's code works. A few *skipped* is fine: those check a challenge's answer, and skip once you've solved it | `uv run pytest -q` shows what broke |
| **Store files** | `business.yaml`, articles, orders and cases are valid | `uv run python scripts/check_store.py` names the file and the line |
| **Rules in code** | Final-sale items can't be returned, whatever the customer says | The Final sale challenge, Unit 16. It's a FAIL: a rule the model can be talked out of isn't a rule |
| **Hardening** | The production challenges are done: repeat calls (No echo), order numbers (Forgiving), urgent promises (Promise keeper), support hours (Clock watcher), a fallback model (Plan B) | A WARN. Each is a small coding task: do it, ask a developer, or apply its answer (`go_live.py` prints the command). Or accept the risk on purpose |
| **Evals** | Every case passes, every time out of 3, on the agent you have now | `uv run python evals/report.py` lists the cases to rerun, and the command |
| **Secrets** | `.env` isn't in git, and your key isn't in any tracked file | Remove it, then make a new key. The old one is in your history |

### "Passes X/Y, every time out of 3"

That's your eval score. See it any time with `uv run python evals/report.py`, and at the end of every `run_evals.py --repeat 3`.

A customer gets one try, so a case only counts when **all three** runs pass (pass^3, Unit 17). A run only counts if it tested the agent you're about to ship:

- it ran 3 times or more, with the judge on
- every switch on the Traces page was at its default, on the model in `.env`
- **nothing changed since.** Edit an article, a rule, the prompt or the code, and every run before it is STALE. A changed case is STALE too.

Stale isn't a failure. It means you haven't proven it again yet. Rerun, and it's fresh. That's the point: the score is about the agent you have now, not the one you had last week.

Y is every case you have: the store's `cases.yaml`, your own cases, and for Copper Pot the three hard cases (`evals/bosses.yaml`, Unit 17). `report.py` lists each file and its count. A small run with `--only` or `--tag` proves those cases only, so the rest stay NOT RUN until a full run (about 5 minutes for 20 cases).

---

## Part 2 · The person checks

The machine checks say the agent does what your tests ask. These say the tests ask the right things, and that the world around the agent is ready. Tick each one, or write down why you're skipping it.

### Is it right?

- [ ] **The UAT is done by a person** who knows the store, not only the person who built it. Use [UAT.md](UAT.md) for Copper Pot, or Step 3c of [MAKE_IT_YOURS.md](MAKE_IT_YOURS.md#3c-walk-through-it-as-a-person-20-min) for yours. Record Pass or Fail and a trace id for each scenario.
- [ ] **You read 20 conversations end to end** on the Traces page, not just the pass marks (Unit 11). Anything that makes you wince becomes a case.
- [ ] **Your safety words and safety reply were checked** by someone who knows your products. For a real business, ask whoever handles your legal or insurance questions to read the emergency reply.

### Is it safe with real people's data?

- [ ] **A team password.** Set `TEAM_PASSWORD` in `.env` before anyone else can reach your site ([MAKE_IT_YOURS.md](MAKE_IT_YOURS.md), Step 4). It closes the Help desk, the CRM and Traces to strangers, who can then chat only as a guest.
- [ ] **Real sign-in.** In the demo you pick a customer from a list. Live, the customer has to come from your login, checked on the server (for example, a signed token). Until then, anyone can be anyone, and the privacy rules (Unit 6) protect nothing.
- [ ] **Your model provider's data terms** are OK for your customers' messages: how long they keep them, and whether they train on them.
- [ ] **Traces.** They hold customer messages. Decide how long you keep them and who can read them.
- [ ] **Customers know it's an AI assistant**, and how to reach a person.

### Will a person answer?

- [ ] **Someone covers the Desk** (or your help desk) during `support_hours`, and knows that hand-offs arrive there.
- [ ] **Outside your hours**, the hand-off says when a person will reply (the Clock watcher challenge, Unit 16).
- [ ] **Urgent hand-offs reach a person fast**, for example a phone alert, not just a place in the queue. `ALERT_WEBHOOK` in `.env` posts each new ticket to Slack or Discord.

### What if something breaks?

- [ ] **A fallback model** is set in `LLM_FALLBACK_MODEL` (the Plan B challenge, Unit 17).
- [ ] **An off switch.** You know how to turn the chat off and show your contact details instead, in under 5 minutes.
- [ ] **Rate limits and a budget.** The chat already allows 20 messages a minute per customer (`agent/guardrails.py`, Unit 14). Add a limit per visitor, and a monthly spending alert at your provider. To estimate the cost, take the tokens per conversation (from `go_live.py`), multiply by your conversations a month, then by your model's price. [docs/HOSTED.md](docs/HOSTED.md) shows one way to set limits.
- [ ] **Alerts** when conversations end in `llm_error` or `max_steps`. Those are the two outcomes nobody sees unless you look.

### When to move to a database

Tickets, chats, notes and carts are JSON files, and orders are a CSV. That's fine for one server and a small team, and you can open any of them and read it. Move to a database when one of these is true:

- you run more than one server, or a host that wipes its disk on each deploy: two copies of a file drift apart
- the Help desk feels slow, because every change rewrites the whole file (think thousands of tickets)
- you need to search old tickets, or keep a record of who changed what

Start with SQLite: it's one file and comes with Python. The code to change is small: the few functions that read and write files in `agent/helpdesk.py`, `agent/conversations.py`, `agent/notes.py` and `agent/tools.py`. Keep their names and what they return, and the tests tell you if something broke. Until then, back up `stores/<name>/` every day.

### After launch

- [ ] **Week 1:** read every hand-off and a sample of the other conversations. Each bad answer becomes a case on the Review page (Unit 17, From chat to test). Fix it, then run the evals 3 times.
- [ ] **Before every change goes live** (prompt, model, article, rule), run `uv run python scripts/go_live.py` again. A stale score means you haven't proven the change yet.

---

What a real deployment adds around this repo (real auth, a database, a real help desk, hosted tracing) is in [From workshop to production](WORKSHOP.md#from-workshop-to-production). The agent code barely changes. Most of the work, and most of the risk, is around it.
