---
title: How do you ship a prompt change safely?
seo_title: How to ship an AI prompt change safely
crumb: Releases
description: A shorter prompt cut cost and wait, and still broke a rule. Run the evals first, release in stages with a stop rule, and roll back before you patch.
question: how to ship a prompt change safely
tldr: Treat a prompt change like a code change. Read each cut line and ask what rule it protected. Run every eval case you have on the old and the new prompt before anyone meets it. Release to a small share of customers with a stop rule written beforehand, label every trace with a version, and if the rule fires, roll back first and patch later.
dek: Treat a prompt change like a code change. Run every eval case on both versions, release to a small share with a stop rule, and roll back first. One agent's shorter prompt cut tokens 10% and still started returns early.
kickers: ["01 / What dashboards miss", "02 / Evals first", "03 / Canary and stop rule", "04 / Version labels", "05 / Roll back first", "06 / A real release", "07 / The release check"]
unit: change
lesson: diff
date: 2026-12-06
updated: 2026-12-15
keywords: [ship prompt change, canary release llm, prompt rollback, prompt versioning, llm regression testing]
about: Releasing prompt, model and tool changes for an AI support agent
hero:
  file: how-to-ship-a-prompt-change-safely-hero.html
  text: "A bare foot reaches down from a diving board and touches the pool's water, sending out small gold ripples."
try: Run the kettle return case on Friday's shorter prompt, roll v2 out in stages with a stop rule, and watch what Sunday's rollback did to the flagged turns.
faq:
  - q: What is a canary release for an AI agent?
    a: A canary sends a change to a small share of real customers first and watches it before growing the share. Google's SRE workbook defines canarying as a partial, time-limited deployment of a change that you evaluate before deciding whether to go on.
  - q: When should I roll back a prompt change?
    a: When the number you chose beforehand goes over its line, even slightly. Write the line before the first stage, then a bad number meets a decision you already made. Roll back first and look for the cause afterwards.
  - q: Do I need to rerun every eval after a small prompt edit?
    a: Yes. The agent reads the whole prompt on every turn, so a greeting tweak can change how a returns case goes. A run costs a few cents.
  - q: Can I change the model and a tool at the same time?
    a: You can, but if returns get worse you can't tell which change did it. Ship one change at a time so a bad number points at one cause.
sources:
  - title: Canarying Releases
    by: Google SRE workbook
    url: https://sre.google/workbook/canarying-releases/
    archive: https://web.archive.org/web/20261203033657/https://sre.google/workbook/canarying-releases/
    note: "Defines a canary as a partial, time-limited deployment that you evaluate before going on, which is the idea behind our staged release. For an agent a prompt edit is a deployment too, and the number to watch is a broken rule as well as an error count."
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: Backs running evals as a gate on changes and keeping failures as test cases. Our example is the case where it matters, a shorter prompt that passed every dashboard number.
  - title: Your AI product needs evals
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/evals/
    archive: https://web.archive.org/web/20261126103919/https://hamel.dev/blog/posts/evals/
    note: "Starts evals with cheap, assertion-style tests that run on every change. The release side is our addition: versions on every trace, a staged rollout and a stop rule."
cards:
  - n: 10%
    text: fewer tokens per turn on a shorter prompt, which also answered faster
  - n: 3 of 63
    text: turns on the shorter prompt started a return before the customer said yes
  - n: 67 of 69
    text: test runs passing after a fix, down from 68, so the fix was dropped
plays:
  stages:
    kind: lesson
    unit: change
    lesson: release
    sel: "#cs-stage"
    still: change-release
    do: Pick a stop rule, then roll v2 out a stage at a time, and roll back when your rule says so.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  dashboard:
    kind: compare
    title: "Friday's shorter prompt v2: what the dashboard and the check showed"
    left:
      head: Cost and speed, v1 to v2
      tone: good
      items:
        - Tokens a turn fell from 4,231 to 3,801, about 10% fewer
        - The median wait fell from 2.6 to 2.3 seconds
    right:
      head: The code check and hand-offs
      tone: bad
      items:
        - "The code check for a return started without the customer's yes flagged 3 of v2's 63 turns, all on the customer's first message"
        - Hand-offs to a person went from 1 of 113 turns to 4 of 63
    caption: Both gains were real. Only the check showed a returns rule had broken.
  version:
    kind: code
    file: agent/version.py
    start: "def _files"
    end: 'return _cache["value"]'
    title: "version(): one short hash of everything the agent reads"
    caption: "Change one word of the prompt or one line of `business.yaml` and the hash changes, so every trace says which version answered it."
  release:
    kind: checklist
    title: A prompt change, start to finish
    items:
      - {title: "Read the diff", text: "line by line, and ask what each cut line made her do."}
      - {title: "Run every eval case", text: "on the old and the new version, a few times each."}
      - {title: "Write the stop rule", text: "before the first stage, while you're calm."}
      - {title: "Release in stages:", text: "your team, 5%, 25%, then everyone."}
      - {title: "Read Monitor by version:", text: "every trace carries `version()`."}
      - {title: "Over the line? Roll back first:", text: "the old text has real customers behind it."}
      - {title: "Add the failure as a case", text: "and then ship the fix as a new change, with evals and stages again."}
    caption: The last step is how the 2026-12-03 kettle case went from 1 of 3 runs to 3 of 3.
---
On Friday a store owner asked for a snappier AI service agent. A shorter prompt was cheaper and faster, and the dashboard said ship it. By Saturday night the agent had started returns nobody had agreed to, and nothing on the dashboard showed it.

What changed, and how do you catch it first next time? That weekend comes from one agent's recorded test week. The shorter prompt used about 10% fewer tokens and answered faster, and a code check, a few lines of code that read each saved chat for one broken rule, flagged all 3 returns it started, each before the customer said yes.

A prompt change is a release. Cost and speed improve whenever a prompt gets shorter, so a check, a stop rule and a way back have to come first.

## Why can't cost and speed tell me a prompt change is safe?

Because they improve whenever a prompt gets shorter, whatever the cut lines did. In that recorded week, the full prompt (v1, 369 words) averaged 4,231 tokens a turn. A token is a piece of a word, and a turn is one customer message and the agent's reply. The shorter one (v2, 193 words) averaged 3,801, about 10% fewer. The median wait fell from 2.6 to 2.3 seconds. Both are real gains.

[fig: dashboard]

> [!pull] Cost and speed improve when a prompt shrinks. Neither says what the cut lines did.

The same holds for a smaller model or a tool change. So read the diff line by line and ask what each cut line made the agent do. If a teammate merges "Confirm the order and wait for a yes" with "Never promise a refund amount", the question is whether the new line still says both. Token counts can't answer that.

## What should I run before customers meet the change?

Every eval case you have, on the old and the new version of the prompt. That set is your golden dataset: the eval cases you've written, each a fixed customer message plus a rule to check. Build at least one case so the bad version fails it, for example a customer whose kettle plug got hot, where the shorter prompt starts the return before the customer agrees.

With a live model, the old prompt can slip too, so each case runs a few times. Run all of it, even for a small edit. The agent reads the whole prompt on every turn, so rewording the greeting can move a returns case. A run costs a few cents, and a return nobody asked for costs a customer's trust. Hamel Husain's [post on evals](https://hamel.dev/blog/posts/evals/) makes the same point about cheap tests that run on every change.

## What is a canary, and where do I set the stop rule?

A canary is a release to a small share of real customers, which you watch before you grow it. Google's SRE workbook defines [canarying](https://sre.google/workbook/canarying-releases/) as a partial, time-limited deployment that you evaluate to decide whether to go on. Evals can't cover the questions nobody thought to write, so a model that passes every case still gets a small first stage.

The stop rule is a number that means you roll back once the new version goes over it. Write it before the first stage, while you're calm. Say yours is 4% of turns with a failed check, and the first stage, 5% of customers, shows 4.3%. A teammate may say it's close and to give it one more stage. The next stage is five times as many customers, and arguing about the line now is what the rule was for. Roll back.

## How do I compare two versions after launch?

Label every trace with a version, and read your numbers by version. A good label is a short hash of everything the agent reads: its code, its prompt and the store's files. Change one word and the label changes, so you compare before with after, and not one day with another, which mixes in whatever customers asked that day.

Then line the two versions up on the same numbers: tokens a turn, wait, hand-offs and every code check. Look hardest at a rule that was rare before and is common now. A new failure can hide inside an old count.

## Should I patch the prompt or roll back first?

Roll back first. Fixing forward is tempting because the fix is one edit away. Put the old prompt text back instead, then write the fix. The old text has real customers behind it, and a fix written tonight has none.

Rolling back takes a minute and stops the harm. Patching forward keeps the bad version serving customers while you write, test and release the fix. Each return started without a yes in that time is a customer you must reach. The patch is also a second untested change on top of the first, so if the numbers move you won't know which change did it.

After the rollback, add the failure as a case to your golden dataset. Then ship the fix as a new change, with evals and a staged rollout again. A fix also has to pass the cases it wasn't written for.

## What happened when one real agent's prompt got shorter?

**Penny**, an open-source AI service agent whose code and test runs are public, is the agent from the opening. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. The week is her recorded pilot week, saved data in the repo and not a live store. v1 ran Monday to Thursday (113 turns), v2 on Friday and Saturday (63 turns) and v3, v1's text put back, on Sunday (26 turns).

Her version label comes from `agent/version.py`: `version()` returns the hash, every trace records it, and her `/monitor` page groups traces by it.

[fig: version]

The code check for returns without a yes (`return_without_yes` in `evals/code_checks.py`) flagged three of v2's turns, every return v2 started. All three started a return on the customer's first message, before Penny had asked whether to go ahead, so the customer could not say no. v3 had none. v1 had three flags of its own, out of 11 returns, but on later turns: Penny asked first, then took an unclear answer as a yes. A return started before she asks is the failure v2 added, which is why 3 of 63 matters next to v1's three in 113.

Hand-offs, chats passed to a person, also rose on v2, from 1 of 113 turns to 4 of 63, and each one costs staff time. For how to read those flags, see [how to monitor an AI agent in production](/blog/how-to-monitor-an-ai-agent-in-production).

In [Unit 10's second lesson](/learn/tests#redgreen) you run the kettle case on both prompts. It comes from a chat with Maya, a customer whose plug got hot, and our benchmark log (`benchmarks/LOG.md`) shows v1 failing that kind of case in some runs. Unit 13 releases in stages: your team, 5%, 25% and everyone. The 5% stage uses the recorded week's numbers, the others are made up around them, and [Unit 13's last lesson](/learn/change#back) is the rollback. You can run the stages below.

[play: stages]

Our benchmark log has the same loop twice on Penny's shipped prompt: a line added for one failing case, then every case rerun to see what else moved.

| Change to the prompt | Its own case | The full suite | Decision |
|---|---|---|---|
| 2026-12-03: "an order number or a reason is not a yes" | 1 of 3 runs to 3 of 3 | Nothing else got worse, and cost rose about a cent per 1,000 chats | Kept |
| 2026-11-30: name "a replacement or a refund" for smashed mugs | 8 of 10 runs to 10 of 10 (keyword search) | 68 of 69 to 67 of 69, and about 250 more tokens a case | Dropped |

The first case came from a return chat with Maya: Penny took an order number and a reason for a yes. The second line fixed its own case and lost two runs elsewhere, so we dropped it. A run or two either way can be chance, which the [post on pass^k](/blog/pass-k-eval-reliability) measures.

> [!more] How we tested
> Each case ran three times on Penny's shipped model, gpt-6-luna, with a second model, Sonnet, as judge. A run passes if its saved checks and the judge's verdict both pass. The case like Maya's kettle chat is in `benchmarks/penny_cases.yaml`, and the runs are saved in `benchmarks/runs/2026-12-03-2245-penny-before-yes-rule` and the folder after it. To rerun it: `uv run python evals/run_evals.py --cases benchmarks/penny_cases.yaml --only w034-reason-is-not-yes --repeat 3`. The dropped line's runs are in the 2026-11-30 entry of `benchmarks/LOG.md`. Three passing runs can still miss a failure that comes once in ten.

## What should you check before every prompt change?

Seven steps, in order, for any change to Penny's prompt.

[fig: release]

Releases are one step in the full build, laid out in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent). Once you can change safely, [the launch checklist](/blog/ai-agent-launch-checklist) covers what has to be true before the first real customer.

> [!pull] Every prompt change gets a check, a stop rule and a way back.
