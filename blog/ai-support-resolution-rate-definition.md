---
title: "What counts as resolved: the number AI support is billed on"
crumb: What counts as resolved
description: Intercom and Zendesk bill a resolution by their own rules, and silence can count as resolved. Here is what that means and how to count your own.
question: what counts as a resolution in ai customer support
dek: There is no standard, and each vendor defines a resolution as a billing rule. In Penny's pilot week, 79% of 153 chats drew no complaint, which doesn't show the problem stayed fixed.
kickers: ["01 / No standard", "02 / Two rules", "03 / Stayed fixed", "04 / The pilot week", "05 / The 48 hours", "06 / Your definition"]
tldr: There is no standard. Intercom counts a customer who confirms the answer worked, or who leaves without asking for more help. Zendesk waits out a 72-hour conversation window and checks the transcript. Both are billing rules, and a customer who never came back is not proof the problem stayed fixed. Write your own definition, with a window, before you compare vendors.
track: cases
kind: Analysis
units: [launch, value]
date: 2026-12-07
updated: 2026-12-11
keywords: [what counts as a resolution ai support, ai agent resolution rate definition, intercom fin resolution definition, zendesk automated resolution, assumed resolution]
about: How AI support vendors define a billable resolution, and how to define one that holds
hero:
  file: ai-support-resolution-rate-definition-hero.html
  text: "A worker on a ladder hangs a gold card with a question mark on a big flip scoreboard whose other panel is blank."
try: In the unit's last lesson, Watch your Penny, sort the signals her Monitor page shows into what you read every day, once a week, and never on their own, then ask which of them a billed resolution would hide.
faq:
  - q: How does Intercom define a resolution?
    a: Its help center counts a confirmed resolution, where the customer confirms the answer was satisfactory, and an assumed one, where they exit the conversation without asking for more help. Fin must have given an actual answer, and you are charged for at most one outcome per conversation.
  - q: How long does Zendesk wait before it counts an automated resolution?
    a: Under the tiers introduced on May 18, 2026, a messaging or email conversation ends 72 hours after its first message. Before the tiers, email counted after 72 hours of inactivity and messaging after 2 hours by default, adjustable up to 72.
  - q: Does a vendor refund a resolution that comes back?
    a: Intercom's help center says it does. If a customer returns to a resolved conversation for more help, the resolution is deducted and not charged. We found no matching sentence in the Zendesk pages we read.
  - q: Is there an industry standard for resolution rate?
    a: We found none. Each vendor writes its own rule in its help center, and a rule can change, as Zendesk's did in 2026.
refs:
  - title: Fin AI Agent outcomes
    by: Intercom Help
    url: https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions
    archive: https://web.archive.org/web/20260309182604/https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions
    date: 2026-12-07
  - title: Fin pricing
    by: Intercom
    url: https://fin.ai/pricing
    archive: https://web.archive.org/web/20261209054607/https://fin.ai/pricing
    date: 2026-12-07
  - title: About automated resolution tiers
    by: Zendesk help center
    url: https://support.zendesk.com/hc/en-us/articles/9570369117338-About-automated-resolution-tiers
    archive: https://web.archive.org/web/20261119110531/https://support.zendesk.com/hc/en-us/articles/9570369117338-About-automated-resolution-tiers
    date: 2026-12-07
  - title: About the automated resolutions platform (prior to resolution tiers)
    by: Zendesk help center
    url: https://support.zendesk.com/hc/en-us/articles/5352026794010-About-the-automated-resolutions-platform-prior-to-resolution-tiers
    archive: https://web.archive.org/web/20261123235927/https://support.zendesk.com/hc/en-us/articles/5352026794010-About-the-automated-resolutions-platform-prior-to-resolution-tiers
    date: 2026-12-07
measured:
  - what: "On the recorded pilot week (153 conversations, 202 customer messages), 185 of 202 turns ended answered, 14 turns had the customer asking for a person and 5 had a rephrase; by our count 138 conversations had every turn answered, and 121 of those also had neither mark"
    where: evals/monitor.py, run on the recorded pilot week in evals/first_week/traces.jsonl, 2026-12-07
course:
  unit: launch
  lesson: monitor
  press: Sort Penny's numbers into every day, once a week, or not on their own
cards:
  - n: 79%
    text: "of 153 pilot-week chats: every turn answered, no complaint sign"
  - n: 72 hours
    text: how long Zendesk waits before it sorts a conversation
  - n: 48 hours
    text: the course's reopen window, a choice any team can change
plays:
  ended:
    kind: replies
    title: "Penny's recorded replies"
    do: Pick a message, send it, and ask yourself whether the problem is fixed.
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: vague-problem-asks-first}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: handoff-collects-details-first}
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: seasoning-smoke-is-normal}
    show: [outcome]
    foot: "Three real replies to each message, from Penny's Dec 3, 2026 benchmark. Nothing here calls a model."
figures:
  assumed:
    kind: quote
    title: "How Intercom defines an assumed resolution"
    text: "exit the conversation without requesting further assistance"
    source: "Intercom's help center, on a customer who leaves without more help [1]"
    caption: "Nothing in the rule says whether the customer was helped."
  rules:
    kind: compare
    title: What a vendor bills against what the course counts
    left:
      head: A vendor's billing rule
      tone: plain
      items:
        - "Intercom: the customer confirms, or leaves without asking for more help"
        - "Intercom: one outcome a conversation at most, and a return visit is deducted"
        - "Zendesk: 72 hours after the first message, then a transcript check"
        - "Zendesk: only a verified resolution draws on your allowance"
    right:
      head: The course's count in Unit 15
      tone: good
      items:
        - "An actual answer to the question"
        - "No ask for a person afterward"
        - "No chat back about the same thing within 48 hours"
        - "A window you pick before you see the results"
    caption: A bill needs a clear rule. A count of fixed problems needs to know the customer stayed fixed.
  pilot:
    kind: bars
    title: "Penny's recorded pilot week: how many chats look resolved"
    max: 153
    rows:
      - {label: Conversations, value: 153, show: "153"}
      - {label: Every turn answered, value: 138, show: "138"}
      - {label: "Answered, no person asked for, no rephrase", value: 121, show: "121"}
    caption: 121 of 153 is the 79%. It counts chats where no one complained, and nothing here counts reopens.
    source: "evals/monitor.py on the recorded pilot week, <i>2026-12-07</i>"
---
Intercom's Fin bills $0.99 each time it resolves a conversation, and Zendesk bills $1.50 to $2.00 for an automated resolution, as [what a resolution costs](/blog/ai-support-agent-cost-per-resolution) shows. Both bills depend on one word, and each vendor defines it in its own help center.

We took that word to Penny, the service agent we build in our course for Copper Pot, a made-up kitchen store. Jordan chats with her about a cast iron skillet that has no return window left, hears about the warranty, writes "ok" and closes the window. Is that a resolution?

We counted her recorded pilot week, 153 chats from a small group of invited customers. In 121 of them every turn was answered and no one asked for a person or said it again. That is 79%, and nothing we have can say how many of the 121 stayed fixed.

A bill needs a rule customers accept. A count of fixed problems also needs to know whether the customer stayed fixed.

## What counts as a resolution in AI customer support?

Whatever the vendor's help center says, because there is no shared standard. We found none, and the two largest definitions we read differ. Intercom counts two kinds. A confirmed resolution is when the customer "confirms the answer was satisfactory". An assumed one is when they leave without asking for more help [1]. Zendesk, since May 18, 2026, sorts conversations into three tiers (assisted escalation, contained and verified) and bills only the top one, the verified resolution, where an automated check of the transcript finds the AI resolved it [3].

[fig: assumed]

## How do Intercom and Zendesk decide a chat was resolved?

Intercom reads what Fin said, and Zendesk reads a transcript after a clock runs out. Intercom's rule needs an actual answer from Fin. A greeting alone doesn't count, a customer asking for a human doesn't count, and a clarifying question followed by silence is "not a billable outcome" [1]. You are charged for at most one outcome per conversation, "even if multiple questions are answered" [2]. Its help center sets no fixed number of hours for the assumed resolution.

Zendesk's messaging and email conversations end 72 hours after the first message, and then an automated check of the transcript sorts them. "Assisted escalation" means a human finished it. "Contained" means the AI handled it to the end without another request. "Verified" means it "successfully resolved the interaction" [3]. Only verified resolutions draw on your allowance. Before the tiers, email counted after 72 hours of inactivity and messaging after 2 hours by default, adjustable to 72, and a human reply on the ticket disqualified it [4].

[fig: rules]

## Does a billed resolution mean the problem stayed fixed?

Not necessarily, and the vendors' own rules show it. A billed resolution is a chat the vendor charges for as resolved. Intercom reverses the charge if the customer comes back to a resolved conversation: that resolution "will be deducted and not charged" [1]. The rule exists because an assumed resolution can be wrong, and the transcript looks the same either way.

Zendesk's tier check, its automated sort of a transcript into tiers, reads the conversation, so it can catch an answer that plainly didn't fix the problem. It can't see what happens after the 72-hour window. We found no sentence on reopens in the Zendesk pages we read, so a rule may exist that we didn't see.

> [!pull] A customer who went quiet might be helped, or might have given up.

Each reply below from Penny, the service agent we build in our course, ends with the outcome her trace records. None of them says whether the problem stayed fixed.

[play: ended]

## How many of Penny's pilot-week chats count as resolved?

About 79% of the 153 chats in the recorded pilot week of Penny, our service agent, look resolved, close to what Intercom calls an assumed resolution, and looser than the truth by an amount no one can tell. The pilot week is saved with the course in `evals/first_week/`: 153 conversations and 202 customer messages, which we call turns. Monitor, the course's script for reading numbers off traces, gives two tallies that overlap [m1].

Outcomes: 185 of the 202 turns ended `answered`, and the other 17 ended in a hand-off, a safety hand-off or a model error. Marks: 14 turns had the customer asking for a person, and 5 were a rephrase, the customer saying it again in other words. The marks sit on top of the outcomes, so 185 + 14 + 5 is not a total. Of the 14 person-asks, 12 came on turns that still ended `answered`, and so did all 5 rephrases.

Counting by conversation, 138 of the 153 had every turn answered, and 121 of those also had neither mark. That is 121 of 153, or 79%.

[fig: pilot]

That 79% counts customers who raised no complaint. It is close to an assumed resolution and short of a resolution rate. Nothing in the repo counts reopens, so the week can't say how many of the 121 came back. Monitor shows what happened inside a chat. It doesn't show the 48 hours after it.

> [!more] How we tested
> Monitor reads the recorded pilot week and calls no model. Open `/monitor` on the course site, which shows that week by default. Each number comes from fields a trace already has: the outcome of each turn, plus two free marks for a customer asking for a person and for a rephrase. The count of 138 and 121 conversations is ours: a conversation counts when every one of its turns ended `answered` and none carries a mark. It is one recorded week, not a live run.

[course]

The course practices this reading in Unit 14's last lesson, where you sort Penny's Monitor numbers into every day, once a week, and not on their own. A count of "no one complained" means something only next to another number, so it belongs in the last group.

## Why does the course use 48 hours?

Because our course on building a service agent had to pick a window for counting reopens, and it picked one a student can count by hand. In [Unit 15's first lesson](/learn/value#resolved), in the unit on what an agent is worth, a chat back about the same thing within 48 hours is a reopen and does not count as a resolution.

The lesson calls the window a choice with no standard behind it. A longer one catches more problems that were never fixed, and some new problems too. Zendesk's 72 hours and Intercom's window with no set hours are different choices for different jobs.

Pick yours before you see the results. Otherwise you can slide the window until the number looks good.

## What should your own definition say?

Four lines, one sentence each. Then count a few conversations the dashboard calls resolved, by hand. The right column fills the lines in for Penny's pilot count, the 121 of 153 chats that Monitor, the course's script for reading numbers off traces, counted as answered with no complaint.

| Line | What it says | Penny's pilot count |
|---|---|---|
| What the agent did | It gave an actual answer to the question | Every turn ended `answered` |
| What the customer must not do | Ask for a person, or write back about the same thing | No person-ask, no rephrase |
| For how long | A window you pick before you see the results | None: no reopens counted |
| Who counts it | A named person or script, and a hand check | Monitor's script, with no hand check yet |

If you buy, ask the vendor for the same four lines and compare them with yours. The measuring sums are in [how to measure an AI support agent's ROI](/blog/how-to-measure-an-ai-support-agent-roi), and [the build guide](/blog/how-to-build-an-ai-support-agent) shows where the definition sits, before any code.

> [!pull] A resolved count means little until it says how long the fix must last.
