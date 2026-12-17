# The hosted site: one server, a copy of the course per student

**Status:** built, not deployed yet. Everything in this repo runs on your own laptop for one person, and with `HOSTED=1` the same app serves many students from one server, each on their own copy. This page says what that switch changes and how to run it. The code is in `agent/hosted.py`, with tests in `tests/test_hosted.py`. Read it as a worked example of the [GO_LIVE.md](../GO_LIVE.md) questions, asked about a real deployment.

The idea: students open a link and start, with nothing to install and no key to bring. The owner pays for the model with one key, kept on the server.

## Why the laptop version can't go online as it is

Each of these is fine for one learner, and a problem for a crowd:

| On a laptop (one learner) | With many students | What `HOSTED=1` does |
|---|---|---|
| The Agent page's switches are global: one `POST /api/config` changes Penny for everyone | Student A turns guardrails off, and student B's Penny hands out RMA numbers for final-sale items | Each visitor has their own switches |
| One set of carts, returns, tickets, traces and chats | Students read and change each other's work on Traces, Help desk, CRM and Review | Each visitor has their own folder |
| Saving a help article in a lesson changes what search reads | One student's edit reaches every student's Penny | The saved copy is the visitor's own |
| No limits: every message is a model call on your key | One script spends the month's budget in an hour | Limits per visitor, per IP and for the site, on every model call |

## What `HOSTED=1` changes

With the switch off, nothing changes: every function in `agent/hosted.py` hands back what it was given. On:

### 1. A copy per visitor

- **A visitor id.** The first request sets a random id in an HTTP-only cookie, signed with `VISITOR_SECRET`. No accounts and no sign-up: the id is all that separates two students, and the signature means nobody can type in someone else's id. A made-up or changed cookie gets a new id.
- **A folder per visitor**, `data/visitors/<id>/`, laid out like the repo. `hosted.own(path)` is the one function that maps a shared path to the visitor's copy, and the modules that write files ask it where to write:
  - carts, returns, tickets, credits and chats (`data/`);
  - traces (`traces/`);
  - the Run buttons' eval runs (`evals/results/`) and your eval cases;
  - your copy of a help article (`data/mine/articles/`);
  - the Agent page's switches.
- **Everything stays on.** The lessons, Traces, Help desk, CRM, Review and the Agent page all work, each on the student's own copy. A visitor sees only their own eval runs; another visitor's run is a 404.
- **Unit feedback** is kept per student, under a hash of the id, so two students' answers don't overwrite each other. So is the answer to *What do you do?* on Unit 0's end card: one pick, and for *Something else* up to 40 characters, with any email or phone number masked before it's kept.
- **Threads.** A request knows its visitor through a context variable. A thread started inside a request doesn't inherit it, so the eval runs and the lessons' parallel calls go through `hosted.carry(fn)`.

### 2. Limits before every model call

`agent/llm.py` is the one place every model call goes through: the chat, the lessons, the Run buttons' evals and Ask Kai. It asks `hosted.allow()` before each call and records the tokens with `hosted.spend()` after it. The limits are in `agent/guardrails.py`, with tests:

| Limit | Value | When it's hit |
|---|---|---|
| Chat messages per visitor | 20 in 10 minutes, 200 a day | 429: *"You've been chatting a lot. Try again in a few minutes."* |
| Tokens per visitor | 1,000,000 a day (about 5 eval runs and 100 chat answers) | 429, until midnight UTC |
| Tokens per IP address | 3,000,000 a day, so a new cookie doesn't start a new budget (a classroom on one network shares an address) | 429, until midnight UTC |
| Tokens for the whole site | 20,000,000 a day: the most the owner pays in a day | Every model call stops until midnight UTC; the pages still work |

The site's limit is checked first: when it's spent, nobody's own budget matters. The laptop's limits stay on too: 20 messages a minute per customer, 4,000 characters a message, and 6 model calls a turn. Eval runs go at most 3 at a time for the whole site, one per visitor.

A page may ask for a model only from the ones you set up: `LLM_MODEL` and `LLM_MODELS`. Any other name gets a 400 (`model_allowed` in `agent/guardrails.py`), because the limits above count tokens, not dollars, and a dearer model would cost you more under the same limit. So keep `LLM_MODELS` to the models you're willing to pay for: the Pick a model Run uses the first one.

The counts live in memory, so **run one worker**. After a restart, the site's total for the day is read back from `data/usage.json`, so a restart doesn't hand out a second day's budget.

### 3. Expiry

A visitor's folder is deleted 30 days after their last visit, long enough for a course a student comes back to. A sweep runs at most once an hour. Each visit keeps the folder and renews the cookie. A first visit that saves nothing (a search engine's crawler) leaves no folder, and the sweep removes a folder that holds no file an hour after its last visit.

### 4. The owner's cost view

`/owner` shows tokens today against the site's daily budget, dollars spent today, visitors today, copies kept, and a table by day: visitors, model calls, tokens and cost. The numbers are in `data/usage.json` (90 days), with visitors counted by a hash, never by id. Dollars show only when the API sends a cost with each call (OpenRouter does); otherwise the page says *not sent*.

Only the owner can open it. Open `/owner?key=<OWNER_KEY>` once: it sets a cookie that holds a signature of the key, not the key, and takes the key out of the address bar. Without `OWNER_KEY` set, `/owner` is a 404 for everyone. The unit feedback page, `/feedback`, has the same lock. On a laptop both are yours, and `/owner` says nothing is counted there.

## Run it

Set these in the host's secret settings (they're in `.env.example`):

| Setting | What it's for |
|---|---|
| `HOSTED=1` | Turns all of the above on |
| `VISITOR_SECRET` | Signs the cookies. A long random string; without it, every restart gives every student a new, empty copy |
| `OWNER_KEY` | Opens `/owner` and `/feedback` |
| `TRUST_PROXY=1` | Behind a proxy (most hosts), read the student's IP from `X-Forwarded-For`, and mark cookies secure |
| `SITE_URL` | The public https address, no path. Canonical links, the sitemap, `llms.txt` and the Markdown copies start with it; unset, they take the address the proxy passes on, which can be an internal one. `scripts/doctor.py` warns when it's missing |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | The model, as on a laptop |

Then start one worker:

```bash
HOSTED=1 uv run uvicorn server:app --host 0.0.0.0 --port 8800 --workers 1
```

## Still to do, with the owner's accounts

1. **A credit limit on the model key itself**, at the provider, as a backstop if the app's own limit has a bug.
2. **Deploy:** one small container with HTTPS, the key in the host's secret store, one worker, and a disk that keeps `data/` between restarts. Then [GO_LIVE.md](../GO_LIVE.md) Part 2, all of it.
3. **Run the evals on the hosted model**, and re-measure the numbers WORKSHOP.md quotes.

## Not in scope

Accounts and real sign-in, more than one server process, and keeping a copy past 30 days. A real store needs the first two (see [GO_LIVE.md](../GO_LIVE.md)). A course doesn't.
