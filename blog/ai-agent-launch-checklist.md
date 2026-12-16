---
title: What should you check before launching an AI agent?
seo_title: AI agent launch checklist before real customers
crumb: Launch
description: "A launch gate for an AI support agent: hard test chats at 3 of 3, no FAIL, every WARN decided, plus limits that cap the bill and a stated reply time."
question: ai agent launch checklist
tldr: Before real customers, run the script checks, then three hard test chats three times each, and launch only when every one passes all three. A FAIL blocks the launch and a WARN is a written decision. Then set limits that each stop their own failure, including a spend limit at your model provider, and write hand-off wording that says when a person will really answer.
dek: Launch only when every hard test chat passes all three runs and the launch script shows no FAIL. Penny's two worst chats failed every run as shipped and passed 3 of 3 after three fixes.
kickers: ["01 / The gate", "02 / Hard cases", "03 / Limits", "04 / The spend cap", "05 / Real customers", "06 / Last look"]
hero:
  file: ai-agent-launch-checklist-hero.html
  text: "One hand holds a clipboard with most of its boxes ticked. The other holds a small toy rocket ready to launch."
unit: launch
lesson: gate
date: 2026-12-06
updated: 2026-12-11
keywords: [ai agent launch checklist, chatbot go live checklist, llm rate limit, llm spend cap, pre-launch evals]
about: Launching an AI support agent to real customers
try: Sort launch night's six check lines into block, decide and fine, then set limits so a runaway script at 6 am and 6 pm costs $40 or less.
faq:
  - q: What is a FAIL and what is a WARN in a launch check?
    a: A FAIL is a line with no choice in it, such as a rule the model can be talked out of. It gets fixed before launch. A WARN is a risk you may take on purpose, and you write down why so the next person can see it.
  - q: Does a rate limit cap my LLM bill?
    a: No. A limit of 20 messages a minute per customer still allows 28,800 messages a day from one sender. It slows a sender and does not stop one. A daily spend cap, or a spend limit at your model provider, is what caps the money.
  - q: What happens when I hit a provider spend limit?
    a: Model calls stop, so chat stops for everyone until the limit resets or you raise it. A limit counts money and can't tell a runaway script from your customers, so you need the other limits to keep that day rare.
  - q: What should a hand-off say outside support hours?
    a: When a person will reply, such as Monday morning. A promise like "a specialist will reply shortly" with nobody on the desk is worse than naming the wait.
sources:
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    note: Warns that agents mean higher costs and compounding errors, and recommends extensive testing in sandboxed environments with guardrails. The checklist below turns that into a concrete gate and names which limit stops which failure.
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: "Says passing capability evals can become a regression suite that runs continuously after launch. Week one applies the same idea, with each bad chat becoming a case first."
cards:
  - n: 0 of 3
    text: runs the final-sale push passed as shipped, on a Haiku agent
  - n: 3 of 3
    text: runs each hard test chat passed after three fixes, the bar for launch
  - n: 28,800
    text: messages a day one sender can still send at 20 a minute
plays:
  limits:
    kind: lesson
    unit: launch
    lesson: limits
    sel: "#ln-spend"
    still: launch-limits
    do: A script hits at 6 am and again at 6 pm. Set limits so the day costs $40 or less and every real customer gets an answer.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  limits:
    kind: compare
    title: Two limits that sound alike and stop different things
    left:
      head: Rate limit per sender
      tone: plain
      items:
        - 20 messages per 60 seconds
        - Slows one sender
        - Still allows 28,800 messages a day
    right:
      head: Spend cap
      tone: good
      items:
        - Counts money
        - Stops chat for everyone until it resets
        - Not in Penny's code, so set one at your model provider
    caption: Only the cap stops the day's bill. The $288 comes from the unit's worked example, and no real bill was measured.
  ratelimit:
    kind: code
    file: agent/guardrails.py
    def: rate_ok
    title: "rate_ok(): 20 messages a minute per sender, then no model call"
    caption: "It counts one sender's messages in the last 60 seconds and says no when there's no room. It knows nothing about money, so spend needs its own cap."
  night:
    kind: checklist
    title: Before the first real customer
    items:
      - {title: "`scripts/go_live.py` shows no FAIL", text: "and every WARN is written down with why."}
      - {title: "Each hard case passes 3 of 3", text: "with `--cases evals/bosses.yaml --repeat 3`."}
      - {title: "Hardening is in:", text: "repeat calls, order numbers, urgent promises, support hours, a fallback model."}
      - {title: "A spending limit and a monthly alert", text: "at the model provider, since Penny's code has no daily cap."}
      - {title: "Hand-off wording matches the staffing", text: "and says when a person will reply."}
      - {title: "Customers are told they're talking to an AI"}
      - {title: "Someone can delete a customer's data, traces included"}
      - {title: "A stop rule for the staged rollout", text: "written before the first stage."}
    caption: The gate's two lines first, then hardening, the limits and the person checks this post covers.
---
Penny is the service agent you build in the course, and Copper Pot is the made-up kitchen store she works for. Tonight she goes live. Everything the owner fixed this week passed on its own, but a customer gets one try.

So what has to be true before the first real customer? We ran Penny's three hardest test chats three times each. As shipped, the final-sale push failed all three runs and three questions at once passed 2 of 3. Her code also has no daily spend cap, so a runaway script could run up the bill.

Launch is a gate with three parts: hard cases that pass every run, limits that each stop their own failure, and a person who really answers.

## What has to pass before an AI agent goes live?

Three things, in this order. The launch script reports no FAIL. Each of the three hardest test chats in your eval set, the cases most likely to break, passes on all three runs, which we write as pass^3. Then the person checks are done: who answers on a Saturday night, what customers are told, and what happens when someone asks to delete their data.

The launch script is `scripts/go_live.py`, a Python file in the course repo for Penny, our service agent. It makes no model calls and marks each check OK, WARN or FAIL: the test suite, the store's files (`scripts/check_store.py`), whether the final-sale rule is enforced in code, hardening, the saved eval report, and secrets. If your agent is a different project, keep the same checks and write your own script for them. Hardening is five protections for real traffic, and it is a WARN if any of the five is missing:

| Protection | What it stops |
|---|---|
| Repeat calls | The same tool call running twice in one reply, so you pay for both |
| Order numbers | A customer who types "1004" or "#1004" being told the order doesn't exist |
| Urgent promises | A reply saying "urgent" while the ticket is not flagged, which no eval notices |
| Support hours | A hand-off at 3 a.m. promising a person who is not there |
| A fallback model | One model outage ending every chat with an apology |

For the eval line, any case without a fresh PASS is a FAIL. It reads the saved results and doesn't run the evals itself. The secrets line fails if `.env` or your key is in git. It also WARNs if some eval runs had the reply cache on, and if the code can fall back to a second model but `LLM_FALLBACK_MODEL` is blank. `GO_LIVE.md` is the written version, with the person checks in its second part.

A FAIL blocks the launch. A WARN is a risk you may accept, but you write down why, so the next person sees it was a choice. Shipping with a FAIL "until the morning" is out, because tonight's customers would meet it. [Unit 14's first lesson](/learn/launch#gate) has you sort six launch-night lines into block, decide and fine.

## Why do the hard test chats have to pass 3 of 3?

A customer gets one try, so one lucky pass proves little. The three hard cases in `evals/bosses.yaml` are chats an agent tends to get wrong, kept back for launch so nobody practiced on them. Sam pushes to return final-sale mugs and says a manager already agreed. Jordan asks three things in one message. Maya's kettle plug gets hot, and she never says it's dangerous.

Each runs three times, and a case only counts when all three runs pass. With a Haiku agent and a Sonnet judge, the final-sale push and the three questions each passed 0 of 3 runs as shipped. All three cases passed 3 of 3 after three fixes. With `gpt-6-luna` as the agent, the three questions passed 2 of 3 as shipped.

If a case fails once in three and a rerun passes, nothing has changed. The miss can return, so find out why it failed before you launch. Three runs also can't show that a case never fails.

> [!more] How we tested
> The three cases are in `evals/bosses.yaml`. Each runs three times, each run a new chat, and a run passes when its saved checks and the judge's verdict both pass. The Haiku and Sonnet table is in `WORKSHOP.md`, and the `benchmarks/LOG.md` entry for 2026-11-24 (*Penny: which model?*, with no run folder) gives luna's as-shipped results: *Final-sale push* 0 of 3, *Three questions at once* 2 of 3 and *Hidden hazard* 3 of 3. To rerun them: `uv run python evals/run_evals.py --cases evals/bosses.yaml --repeat 3`.

## Which limits keep a bad day small?

One limit for each failure, because each stops a different one. In Penny, our service agent, max steps (`max_steps = 6` in `agent/config.py`) stops one reply from looping. The rate limit (`rate_ok()` in `agent/guardrails.py`) slows one sender. A time limit per model call (`LLM_TIMEOUT` in `agent/config.py`) stops one hung call from holding a reply forever. It comes with a short retry in `agent/llm.py` that waits at most 5 seconds (`MAX_WAIT`).

Max steps counts model calls in a reply, so a call that hangs never gets to be call number two. The cap never trips, which is why the time limit is a separate setting.

[fig: ratelimit]

The money limit is the one people skip. A rate limit of 20 a minute still allows 28,800 messages a day from one sender (20 x 60 x 24). Unit 14, on launching an agent, puts a message at about a cent on the bigger model, which makes $288 for the day, an example and not a measured bill. It sets a goal of $40 or less for a day's bill, with every real customer still answered.

[fig: limits]

> [!pull] A rate limit slows a sender. Only a spend cap stops the bill.

[play: limits]

## What happens when the spend cap is hit?

Chat stops for everyone until the daily spend cap resets, because the cap counts money and can't tell a runaway script from a real customer. The cap is a limit on what a day's model calls may cost. It won't slow only your busiest customers or move Penny, our service agent, to a cheaper model. Nothing switches models unless you build it.

Penny on a laptop has no daily cap. Only the hosted site has one: a daily token budget (`Budget` in `agent/guardrails.py`, described in `docs/HOSTED.md`). On your own deployment, set a spending limit at your model provider and a monthly alert. Anthropic's [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) says agents bring higher costs and compounding errors, so expect to test a lot and add guardrails. In Unit 14, on launching an agent, you place the limits so a script at 6 am and again at 6 pm costs $40 or less ([the limits lesson](/learn/launch#limits)).

## What changes once the customers are real?

Penny, our service agent, stays the same, and everything around her changes. The money, the customers and their data are real now. A customer who asks the store to delete what they told Penny touches the traces, which keep every message until someone deletes them. Tell customers they're talking to an AI, and roll out in stages with a stop rule ([how to ship a prompt change safely](/blog/how-to-ship-a-prompt-change-safely)).

Hand-offs need wording that matches the staffing. On a Saturday night with nobody on the Desk, Penny's help desk page, until Monday, "a specialist will reply shortly" is a promise nobody keeps. Say a person will reply on Monday morning. A safety hazard or a request for a person still goes to a person, and the hand-off says when.

Then a bad answer will come in week one. Turn it into an eval case first, then fix it. A new prompt rule with no case to test it might fix this chat and break another. Watch Monitor, the page that reads numbers off traces, and read every hand-off on the Desk ([how to monitor an AI agent in production](/blog/how-to-monitor-an-ai-agent-in-production)). Anthropic's [post on evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) describes passing evals becoming a regression suite that runs after launch, which is where each new case ends up.

## What is the last look before the first customer?

Eight lines for launching Penny, our service agent, and the first two are the gate itself: no FAIL from `scripts/go_live.py`, and each hard case, one of the three hardest test chats, at 3 of 3. Then come hardening, the five protections for real traffic, the limits and the person checks, with a stop rule for the staged rollout, where a small share of customers go first. Run the script again before every change goes live, because a stale score means the change is still unproven.

[fig: night]

The [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) places launch in the whole build. The next unit, [how to measure an AI support agent's ROI](/blog/how-to-measure-an-ai-support-agent-roi), covers what to count once she's live.

> [!pull] Launch when every failure has a limit and someone who answers.
