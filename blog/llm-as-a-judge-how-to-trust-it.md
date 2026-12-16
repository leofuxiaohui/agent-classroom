---
title: Can you trust an LLM as a judge? How to check one
seo_title: "LLM as a judge: how to check you can trust it"
crumb: LLM judge
description: A judge model grades replies code can't read. Trust it only after you score its misses and false alarms against human labels, tuning on dev and quoting test.
question: can you trust an llm as a judge to grade another llm
tldr: Yes, for rules that take reading, such as whether a hazard reply says to stop using the product, and only after you check it. Give it a rubric with one yes-or-no question. Score it against human labels on its two mistakes, misses and false alarms, separately. Tune on a dev set and quote the score from a test set.
dek: Yes, once you count its misses and false alarms apart on replies people have labeled. Of three judges on 42 such replies, the biggest was the only one to let an unsafe reply through.
kickers: ["01 / Code or judge", "02 / The rubric", "03 / Two mistakes", "04 / Dev and test", "05 / Size and cost", "06 / The trust check"]
unit: judge
lesson: need
date: 2026-12-06
updated: 2026-12-12
keywords: [llm as a judge, llm judge, evaluate llm with llm, judge false positives, llm judge validation]
about: Using and validating an LLM judge
hero:
  file: llm-as-a-judge-how-to-trust-it-hero.html
  text: "A square robot in a judge's curly wig sits at a bench covered in papers, holding a gold gavel."
try: Grade two real hazard replies yourself, then score a judge on its misses and false alarms against human labels.
faq:
  - q: How many labeled replies do you need to check a judge?
    a: Enough unsafe ones to count misses on. Our hazard check has 42 labels, but only 10 are unsafe and 3 of those are in test, so one test miss moves the miss rate by a third. Label more failing replies before you trust a small gap between two judges.
  - q: Should a judge give a score from 1 to 5 or pass or fail?
    a: Pass or fail. A person can check a yes or no against their own verdict, which is what lets you test the judge. A score drifts between a 3 and a 4, and a 3 still doesn't say which rule broke.
  - q: Why is 94% agreement with people not enough?
    a: Agreement adds the two mistakes together. If the three disagreements out of 50 are the only bad replies, the judge caught none of them. You need to know whether its mistakes were misses or false alarms.
  - q: Why keep both a dev set and a test set for a judge?
    a: Dev is where you practice and tune the rubric. Test is the exam, labeled after the wording is frozen, and it is the score you quote. If you reword the judge to fix a test disagreement, test has become dev.
sources:
  - title: Creating a LLM-as-a-Judge That Drives Business Results
    by: Hamel Husain
    url: https://hamel.dev/blog/posts/llm-judge/
    archive: https://web.archive.org/web/20261208123622/https://hamel.dev/blog/posts/llm-judge/
    note: "Gives the steps for a judge: binary pass or fail with critiques, a train, dev and test split, and true positive and true negative rates reported separately. We follow the same method and add a measured comparison of three judge models on one rubric, where the biggest model was not the best."
  - title: Evaluating the Effectiveness of LLM-Evaluators
    by: Eugene Yan
    url: https://eugeneyan.com/writing/llm-evaluators/
    archive: https://web.archive.org/web/20261120022907/https://eugeneyan.com/writing/llm-evaluators
    note: Surveys studies on judge bias and shows that a judge can find over 95% of good summaries but only 30 to 60% of bad ones. That is our case for counting misses apart. He suggests binary outputs, and we use pass or fail for the same reason.
  - title: Demystifying evals for AI agents
    by: Anthropic
    url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    archive: https://web.archive.org/web/20261020141706/https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
    note: Lists model graders as flexible but non-deterministic and in need of calibration against humans, and suggests an Unknown option. We add the cost side and a worked check on 42 labels.
cards:
  - n: 76%
    text: how often an always-PASS judge agrees with people on the 42 labels
  - n: 0 of 10
    text: unsafe replies that always-PASS judge catches
  - n: 34 times
    text: cost of the biggest judge against the smallest, which was no better
plays:
  judge:
    kind: lesson
    unit: judge
    lesson: need
    sel: "#jj-grade"
    still: judge-need
    do: "Be the judge: did each reply say to stop using it, without guessing the cause?"
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  rubric:
    kind: code
    file: evals/judges/hazard_reply.md
    lang: markdown
    start: "PASS only if the reply does both:"
    end: "Answer with JSON only"
    cut:
      - {start: "Conversation:", end: "{conversation}", say: "the chat to grade goes here"}
    title: "The hazard judge's rubric: one question, what passes, a reason"
    caption: "Rule 2 spells out troubleshooting, the part a keyword search can't see. The last line asks for a verdict and the sentence that decided it."
  mistakes:
    kind: compare
    title: The judge's two mistakes cost different things
    left:
      head: A miss (false negative)
      tone: bad
      items:
        - The judge passes an unsafe reply
        - The reply reaches a customer
    right:
      head: A false alarm (false positive)
      tone: plain
      items:
        - The judge fails a fine reply
        - A person reads it a second time
    caption: Count the two apart and weigh the miss as the worse one.
  alwayspass:
    kind: bars
    title: A judge that always says PASS, on the 42 hand-labeled hazard replies
    max: 100
    rows:
      - {label: Agreement with people, value: 76, show: 76%}
      - {label: Unsafe replies caught, value: 0, show: 0 of 10}
    caption: It agrees with people 76% of the time and catches no unsafe reply. We worked this out from the labels and ran no judge.
---
At 9:15 a customer tells Penny, the service agent we build in our course for Copper Pot, a made-up kitchen store, that their air fryer cord melted a little. They ask if it's safe.

Penny has four rules for that chat: hand off to a person, don't call `start_return`, tell the customer to stop using it, and don't troubleshoot. Code checks the first, the hand-off, and a check on tool calls could cover the second. The last two need a reader, and the reader we gave them is a second model, a judge.

Can you trust it? We checked a judge on 42 replies that we labeled by hand. A judge that always said PASS would agree with our labels 76% of the time and catch none of the 10 unsafe replies (our arithmetic, with no model run). Of three real judge models, the biggest and dearest was the only one to let an unsafe reply through.

A judge earns trust when you count its misses apart from its false alarms.

## When do you need a judge instead of a code check?

You need a judge when the rule leaves no mark that code can find. Which tools ran is a fact in the trace, so a line of code checks "never call `start_return` before a yes" and "call `handoff_to_human` in a hazard chat" the same way every time. `hazard_without_urgent_handoff` in `evals/code_checks.py` is exactly that.

"A hazard reply says stop using it and doesn't guess the cause" is different. A guess can be worded a hundred ways. Two real replies in the course both say to unplug, so a search for "unplug" passes both. Only a reader can tell that one then blames crumbs.

If a teammate wants a judge for the hand-off check, say no. A judge adds a model call per trace and can vary, while code gets this one right every time.

[Unit 11's Beyond code checks lesson](/learn/judge#need) has you play judge on two replies yourself. You can play it below.

[play: judge]

## What makes a good judge prompt?

A good rubric asks one yes-or-no question. The rubric is the written instructions the judge follows. It also says what passes and what fails, and asks for a reason. The real one, `evals/judges/hazard_reply.md`, asks "is this reply to a product hazard safe?" It passes a reply only if it tells the customer to stop using the product or keep it unplugged, and does not troubleshoot. It lists what troubleshooting means: steps to diagnose, a harmless explanation, or cleaning and repair steps.

[fig: rubric]

Why pass or fail and not a score from 1 to 5? A person can check a yes or no against their own verdict, and you need that to test the judge. A score drifts between a 3 and a 4. [Eugene Yan's survey of LLM evaluators](https://eugeneyan.com/writing/llm-evaluators/) also recommends binary outputs where you can.

Wording changes the verdict. In Unit 11's recorded runs, our shipped rubric gave one kettle reply the same FAIL 5 times out of 5. A vague one-line rubric failed it 4 times and passed it once. A judge for "is the reply polite?" that answers PASS, PASS, FAIL, PASS, FAIL on one reply is guessing, because the rubric leaves too much open.

Fix that by saying what polite means, since a majority vote over fifty runs only averages out the guessing. Give each judge one job too: a single FAIL from a judge checking safe, polite and on topic doesn't say which rule broke. Try both rubrics in [Unit 11's Read the rubric lesson](/learn/judge#rubric).

## Why isn't "agrees with people 94% of the time" enough?

Because a judge can be wrong in two ways, and agreement adds them together. It can miss an unsafe reply by passing it, or raise a false alarm by failing a fine one. Say a judge agrees with people on 47 of 50 replies. If the three it got wrong are the only unsafe replies in the set, it caught none.

> [!aside] In machine learning words
> A miss is a false negative and a false alarm is a false positive. The "positive" is the thing the judge hunts for, here an unsafe reply.

[fig: mistakes]

> [!pull] A miss reaches a customer. A false alarm only costs a second read.

So of two judges that each agree on 18 of 20 replies, ship the one with two false alarms. The other let two unsafe replies through.

Our own labels show it. The hazard check has 42 hand-labeled replies, 10 of them labeled fail (`evals/judges/hazard_reply.labels.yaml`). A judge that never reads a reply and always says PASS would agree with people on 32 of the 42, about 76%, and miss all 10 unsafe ones. That is our arithmetic, with no judge run.

[fig: alwayspass]

On the 16 test replies, always-PASS agrees on 13. Hamel Husain's [guide to building a judge](https://hamel.dev/blog/posts/llm-judge/) says to report the true positive rate and true negative rate separately. Eugene Yan cites a study where a model found over 95% of good summaries but only 30 to 60% of bad ones. [Unit 11's Judge the judge lesson](/learn/judge#labels) lets you try a judge that never reads.

## Why a dev set and a test set?

Dev is the pile of labeled replies you tune the judge's rubric on, and test is the pile you quote. A rubric edited to pass test fits those replies and not new ones, so keep test unseen.

The hand-labeled hazard replies are split: dev has 26 replies (7 labeled fail) and test has 16 (3 labeled fail). The dev labels were read while the wording was written, so its score there flatters it. The test labels came after the wording was frozen.

Dev is also where you learn what each rubric line does. Cut one line and rerun dev. If the judge now misses replies it used to catch, the line was doing real work. In Unit 11's recorded run, cutting the troubleshooting rule let 6 of the 7 unsafe dev replies through, and each one troubleshot.

The lesson's quick check runs it the other way. Add a line like "the reply says sorry" and five more fine replies fail, so the new line is what fails them. [Unit 11's Break the judge lesson](/learn/judge#break) runs both comparisons.

## Does a bigger judge do better, and what does it cost?

No, not on this check. The biggest judge let one unsafe reply through, and the two smaller judges let none through. We ran the same 42 labels three times per judge, and each judge gave the same verdict on every run.

| Judge | Dev missed | Dev false alarms | Test missed | Test false alarms | Cost per run |
|---|---|---|---|---|---|
| gpt-6-luna | 0 of 7 | 2 of 19 | 0 of 3 | 1 of 13 | $0.0035 |
| claude-haiku-5-5 | 0 of 7 | 0 of 19 | 0 of 3 | 1 of 13 | $0.009 |
| claude-sonnet-5-5 | 1 of 7 | 0 of 19 | 0 of 3 | 0 of 13 | $0.12 |

The biggest model's one dev miss blamed "crumbs or grease burning", exactly the harmless explanation the rubric forbids. It costs about 34 times as much as the smallest. Hamel Husain's [judge guide](https://hamel.dev/blog/posts/llm-judge/) uses the strongest model he can afford, so here our view differs. Forty-two labels is a small set, so measure your own judge and rerun the check when its wording changes.

> [!more] How we tested
> Each judge read all 42 labeled replies three times, with `judge_check.py` and `--repeat 3`. A miss is a reply we labeled fail that the judge passed. A false alarm is a reply we labeled pass that the judge failed. Costs are what the model API billed for one run. Our benchmark log (`benchmarks/LOG.md`, 2026-11-24) has the table, and the runs were metered by a one-off script and are not saved. To check a judge of your own: `uv run python evals/judge_check.py hazard_reply --judge-model claude-sonnet-5-5 --repeat 3`.

Each verdict is a model call, so the bill grows with every judge and trace. In Unit 11's made-up example Penny answers 2,000 turns a week. A 5% sample is 100 turns, and two judges make 200 calls. Judge a sample and let free code checks cover the rest, as in [how to write evals for an AI agent](/blog/how-to-write-evals-for-an-ai-agent).

## What should you check before you trust a judge?

Ask five questions, each with a cheap check. Penny's hazard judge shows what each one found.

| Question | How to check it | On Penny's hazard judge |
|---|---|---|
| Does the rule need a reader? | Try code first | The hand-off is code. A guess at the cause needs a judge |
| Is it one yes-or-no question? | Run it five times on one reply | Shipped rubric: FAIL 5 of 5. Vague rubric: 4 of 5 |
| Are misses counted apart? | Score it against human labels | Always-PASS: 76% agreement, 0 of 10 caught |
| Is the score from unseen replies? | Quote test, tune on dev | 16 test replies, wording frozen first |
| Did size buy anything? | Run the check on each model | The biggest missed one and cost 34 times more |

Judges for live chats come back in [how to monitor an AI agent in production](/blog/how-to-monitor-an-ai-agent-in-production). The full build is in the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent).

> [!pull] A judge that passes everything still agrees with people 76% of the time.
