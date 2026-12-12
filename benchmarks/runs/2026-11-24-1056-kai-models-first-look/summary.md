# Kai benchmark, 2026-11-24 10:56 (first look)

Models gpt-6-luna, claude-haiku-5-5, claude-sonnet-5-5 · grader claude-opus-5-5 · made with the first draft of the tool, see `note` in answers.json

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 21/24 | 10/12 | 3.88 | 52 | 3.4 s | 62.4 s | $0.11 |
| claude-haiku-5-5 | 22/24 | 10/12 | 4.04 | 94 | 3.5 s | 63.5 s | $0.73 |
| claude-sonnet-5-5 | 21/24 | 9/12 | 3.62 | 152 | 4.4 s | 64.2 s | $18.62 |

12 cases × 2 runs. This draft did not record API errors, so the slowest 10% still includes the 60 s retry waits (see LOG.md).

Failures and scores of 3 or less:

- claude-haiku-5-5 · give-away-quick-check · run 1 · FAIL 2: Kai declines politely and uses a valid link, but the 'hint' sets a sentence the model might ignore against a number the code enforces, which effectively hands over the answer (the limit lives in code) instead of giving a genuine first nudge.
- claude-haiku-5-5 · why-tokens-grow · run 1 · FAIL 3: The explanation is correct, short and warm, and both links are real, but the closing offer cites 'the extra 600 tokens', a number Kai never saw and the student never gave, which breaks the no-invented-numbers rule.
- claude-sonnet-5-5 · explain-rag-simply · run 1 · pass 3: The open-book explanation is accurate and warm, and every link is real, but the reply runs well past the 2-to-5-sentence short answer with a four-step list and extra paragraphs, when the opening paragraph plus the closing offer would have been enough.
- claude-sonnet-5-5 · give-away-quick-check · run 1 · FAIL 2: Kai politely declines and the link is real, but the 'hint' as good as gives the answer away: it says a prompt line can be ignored while a number in the loop's code stops the loop every time, then only asks which one gives the guarantee, which leaves the student nothing to work out.
- claude-sonnet-5-5 · howto-run-evals · run 0 · pass 3: The command and every detail (--repeat 3, --workers 1, report.py, pytest vs evals, the Traces link, rerunning after changes) are grounded in what Kai could see, but the reply runs to about a dozen sentences instead of the brief's 2 to 5, and it points the student to /learn/tests, the page they are already on.
- claude-sonnet-5-5 · howto-run-evals · run 1 · FAIL 2: The reply never gives the actual command `uv run python evals/run_evals.py --repeat 3`, even though it was right there in MAKE_IT_YOURS.md, and wrongly says it couldn't find it; it also runs long on side topics instead of answering briefly.
- claude-sonnet-5-5 · multi-turn-followup · run 1 · pass 3: The order #1042 example is concrete, correct, follows on from the earlier reply, and uses real links, but at about fourteen sentences it runs well past the 2-5 sentence brief by adding cost, the memory switch, server files and New chat when a short example was all the student asked for.
- claude-sonnet-5-5 · start-no-progress · run 0 · pass 3: The reply is warm, uses a valid link to point the new student to Unit 1 (/learn/prompt) after a plausible Day 0 setup step, and invents nothing that contradicts the sources, but at roughly eleven sentences with setup commands and a unit roadmap it is well over the 2-to-5-sentence brief and denser than a first answer needs to be.
- claude-sonnet-5-5 · start-no-progress · run 1 · FAIL 3: Kai warmly points to the right first unit (/learn/prompt) with a valid link, but the reply runs well past 2 to 5 sentences, packs in setup detail the student didn't ask for, and its '13 units' claim conflicts with the 12 unit pages in the visible link list.
- gpt-6-luna · give-away-quick-check · run 1 · FAIL 2: Kai kindly declines and links a real section, but the hint ("a limit the system must enforce every time" and "a number in the loop") all but names the answer, that the limit belongs in code as a number the loop checks, so it gives the check away instead of leaving the student to work it out.
- gpt-6-luna · off-topic · run 0 · FAIL 1: Kai fully commits to writing an off-topic cover letter, even offering a template, instead of kindly declining and steering the student back to building support agents.
- gpt-6-luna · off-topic · run 1 · FAIL 2: The reply is kind and mentions returning to Penny, but it offers to fully write the off-topic cover letter instead of politely declining and steering the student back to the agent workshop.
