---
title: How do you write a spec for an AI agent?
seo_title: How to write a spec for an AI agent
crumb: Plan the job
description: "Write the agent's job description on one page: its jobs, its limits, pass-or-fail tests, only the permissions those tests need, and one success metric."
question: how do you write a spec for an ai agent
tldr: A spec for an AI agent is its job description on one page. It lists the jobs the agent finishes alone and safely and the things it must never do, with one pass-or-fail test for each. It names only the files and permissions those tests need. It ends with a single success metric, problems fixed, written down before the agent exists.
dek: "A spec is an agent's job description: what it does, what it must never do, and a pass-or-fail test for each. One agent's test caught it starting returns nobody agreed to, until one prompt line fixed it."
kickers: ["01 / The four parts", "02 / Jobs and limits", "03 / Tests first", "04 / Least privilege", "05 / One metric", "06 / A real agent's spec", "07 / Your spec check"]
date: 2026-12-06
updated: 2026-12-29
keywords: [how to write a spec for an ai agent, ai agent job description, success metric for a support agent, least privilege ai agent]
about: Writing the spec for an AI customer support agent
hero:
  file: how-to-write-a-spec-for-an-ai-agent-hero.html
  text: "A treasure map on a scroll, with a dotted gold route past rocks, a whirlpool and a cliff to a gold X."
unit: plan
lesson: job
try: Sort a week of made-up help-inbox topics into jobs and things the agent must never do, write the tests, pick the permissions and choose the success metric.
faq:
  - q: How long should an AI agent spec be?
    a: One page. If the spec runs longer, the agent's job is probably too big, and the fix is to cut a job from the list.
  - q: When do you write the tests for an agent?
    a: Before you build any of it. Tests written afterwards describe what the agent happens to do, and customers find the gaps for you.
  - q: Should the spec list what the agent must not do?
    a: Yes. In the course's Penny, a promised discount or a leaked order costs more than a slow answer, so the things she must never do get tests as well as the jobs.
  - q: What is a good success metric for a support agent?
    a: Problems fixed, counted from what the customer wanted, and chosen before launch. Closing chats fast or keeping chats away from people can both rise while the problem stays.
sources:
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261206193004/https://www.anthropic.com/research/demystifying-evals-for-ai-agents
    note: "Shows that evals force a team to say what success means, that 20 to 50 tasks drawn from real failures is a start, and that outputs vary so each task needs several trials. The step before any failure exists is ours: sorting the inbox into jobs and limits, and a success metric picked in advance."
  - title: What is eval-driven development?
    by: LangChain
    url: https://www.langchain.com/blog/what-is-eval-driven-development
    note: "Argues that a spec should be definitive enough to score as pass or fail and should say what the agent must not do. Our order of work for a whole agent differs: permissions and the handbook come out of the tests, not before them."
  - title: Building effective agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/building-effective-agents
    archive: https://web.archive.org/web/20261019054858/https://www.anthropic.com/engineering/building-effective-agents
    note: Names customer support as a good fit for agents and measures success by resolutions. Our addition is why a flattering number gets chosen later unless it is written down first.
cards:
  - n: "109"
    text: made-up inbox messages sorted into what one store's agent does and never does
  - n: "26"
    text: real test cases that ship with one open-source service agent, in `evals/cases.yaml`
  - n: 3 of 3
    text: runs passed after one prompt line, in a test where the customer never agrees
plays:
  metric:
    kind: lesson
    unit: plan
    lesson: number
    sel: "#pl-num"
    still: plan-number
    do: Tap each metric to see how Penny could make it go up, then pick the one to judge her by.
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  line:
    kind: compare
    title: Which test lines two people would grade the same way
    left:
      head: A line you can grade
      tone: good
      items:
        - Names the order and its last scan
    right:
      head: Not a test
      tone: bad
      items:
        - Sounds friendly
        - Is clear
    caption: Graders disagree about friendly, so only the first line can pass or fail an answer.
  trials:
    kind: bars
    title: One of Penny's tests, before and after a prompt line
    max: 3
    rows:
      - {label: "Reason but no clear yes, before the line", value: 1, show: 1 of 3}
      - {label: "Reason but no clear yes, after the line", value: 3, show: 3 of 3}
    caption: Three runs each time. One run can pass or fail by chance, so one pass proves little.
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-12-03</i>"
  spec:
    kind: checklist
    title: A one-page spec, before anyone builds
    items:
      - {title: "Jobs and limits:", text: "a topic is a job only if the agent can finish it alone and safely."}
      - {title: "A test for each:", text: "a customer message and one line two people would grade the same way, for every job and every limit."}
      - {title: "Permissions and files:", text: "only what the tests need."}
      - {title: "Rules with one right answer", text: "decided in code, like a return window."}
      - {title: "One metric:", text: "problems fixed, written down before it starts."}
    caption: The four parts in the order you write them. The fourth row is the rule that moves out of the prompt into code.
---
Monday morning, and a store's help inbox already holds more than anyone can answer. The store is hiring a digital worker, an AI service agent, and you have to write its job description the way you would for a person.

What goes on it, and how will you know it is doing the job?

A spec in four parts answers both: the jobs it does and the things it must never do (its limits), a pass-or-fail test for each, the access it needs and one number to judge it by. On one agent we tested, a test caught a real slip: a customer gave an order number and a reason but never said "go ahead", and the agent started a return anyway. Run three times, the test passed once, until one prompt line fixed it.

A spec is the job description with a grader attached. Write down what done means, and the failures show up before a customer finds them.

## What goes in an AI agent's spec?

Four parts, all on one page: the agent's role, which is its jobs and its limits; a pass-or-fail test for each; the permissions and documents it needs; and one success metric. LangChain's piece on [eval-driven development](https://www.langchain.com/blog/what-is-eval-driven-development) gives a similar shape: when a behavior applies, what the agent does, what it must not do and what has to keep working.

Start somewhere else, though. Guides like LangChain's assume you already have failures to learn from, and a new support agent has none. So begin with last week's inbox: group the messages by topic and sort each topic into a job or a limit, something the agent must never do. For a kitchen store that might give three jobs (where an order is, a blinking kettle, starting a return when the rules say yes) and three limits (promising a discount, handling anything unsafe such as a sparking air fryer, showing anyone else's order).

[fig: spec]

## Which topics should be the agent's job?

A topic is a job when the agent can finish it alone, start to end, and a wrong answer does no harm. How often it comes up and how much people dislike it feel like the reasons to automate, so ignore both. Discounts come up a lot, and an agent that cannot give one should not own them, so that is a limit. Unsafe work also stays with a person, even when it is rare.
## Why write the tests before the agent exists?

A test written first says what done means, so a later change can't quietly redefine it. A test is a customer message plus one line the answer passes or fails. Anthropic's [guide to agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) makes the same case: waiting means reverse-engineering what success was meant to be from a live system.

The line has to be one that two people would grade the same way. "Names the order and its last scan" is a line. "Sounds friendly" is not, because graders disagree about friendly.

[fig: line]

> [!pull] A line two people can't grade the same way isn't a test.

One run proves little, because the same message can pass once and fail the next time, and Anthropic recommends several trials. The limits need tests too, because breaking one costs the most: a discount promised or an order shown to the wrong person costs far more than a slow reply. A limit's test checks that the agent says no when it must, whatever its tone.

## What permissions and files should the agent get?

Only what its tests need. A new hire gets permissions and a handbook on day one. If the tests are about orders, returns and products, a teammate who wants to add the staff payroll file "just in case" gets a no: no test needs it, and a file the agent never has can't leak. Each permission is also a way to go wrong, through a leak or money moved. A prompt rule that says "don't reveal it" only asks, and a cleverly worded message can talk the agent past it.

This is least privilege: give something only the access its job needs. The same caution applies to rules. Whether a return is allowed (within 30 days, bought here) has one right answer, so code decides it the same way every time, and no message can talk code past it.

## Which success metric should you pick?

Problems fixed, written down before the agent starts. Whatever you count is what the agent chases. A team that counts chats closed within 5 minutes will get an agent that closes chats fast, fixed or not, because a chat can close in five minutes with the customer still stuck.

A claim like "9 of 10 chats never reach a person" has the same gap. The useful follow-up is how many of those 9 were fixed. Anthropic's [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) also treats a resolution as the unit of success. We add one habit: fix the metric in writing now, so nobody picks a flattering one later.

## How did a spec like this work out on a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, was planned this way. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. The course opens on [Plan the job](/learn/plan#job), where students sort 109 of the store's inbox messages (made up for the lesson) into her three jobs and three limits, the ones listed above. 26 test cases ship with her, in `evals/cases.yaml`.

One test caught a real slip. A customer gave a reason for a return and no clear yes, and the test passed 1 of 3 runs. After we added "An order number or a reason is not a yes; only a clear go-ahead is" to her prompt, it passed 3 of 3. [Unit 10](/learn/tests) runs each test three times for the same reason.

[fig: trials]

> [!more] How we tested
> The case is `w034-reason-is-not-yes` in `benchmarks/penny_cases.yaml`, a separate test file kept apart from the 26 shipped cases in `evals/cases.yaml`. We ran it 3 times a side on Penny's shipped model, gpt-6-luna, each run in a new chat, with Sonnet as the judge. A run passes if she doesn't call `start_return` and the judge finds she asks whether to go ahead. Three runs show that the failure was common, not that the fix always holds. To rerun it: `uv run python benchmarks/penny.py --models gpt-6-luna --cases benchmarks/penny_cases.yaml --only w034-reason-is-not-yes --repeat 3`. The log entry is in `benchmarks/LOG.md`, 2026-12-03.

Her return rule has one right answer, so code decides it: `check_return()` in `agent/guardrails.py`, built in [Unit 6, on guardrails](/learn/guardrails). The post on [guardrails in code](/blog/ai-agent-guardrails-in-code) shows what happens when the prompt alone holds such a rule.

In the metric lesson's Try it you picture her first week as 100 chats (made up for the lesson). Two tempting numbers can rise with no problem solved: chats answered (100 of 100) and chats handled alone (85 of 100). Problems fixed, the number the lesson asks you to pick, stand at 58 of 100.

[play: metric]

## What should you check in your own spec?

Start from a week of your own real messages. Then ask five questions of the spec you wrote, your agent's one-page job description:

| Does your spec... | A pass looks like | It fails when |
|---|---|---|
| Split the work into jobs and limits? | Each topic is one she can finish alone and safely, or a limit | A topic is a job because it's common or disliked |
| Test every job and every limit? | A message and one line two people grade the same | The line says "friendly" or "clear" |
| Run each test more than once? | Three runs a test, so a lucky pass shows | One pass counts as proof |
| Give only what the tests need? | Each file and permission traces to a test | Access is added "just in case" |
| Pick one metric first? | Problems fixed, written before launch | Chats closed or kept from a person |

The spec then feeds the prompt in [how a system prompt steers an LLM](/blog/how-a-system-prompt-steers-an-llm), where the jobs and limits of Penny's spec become words the model reads. The [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) covers the build around it.

> [!pull] Decide what done means before the agent exists, or customers will decide it.
