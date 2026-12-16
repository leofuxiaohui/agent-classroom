# Kai benchmark, 2026-12-15 22:24

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 54/60 | 17/20 | 3.90 | 45 | 2.6 s | 4.4 s | $0.33 |

20 cases × 3 runs. 8 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · can-penny-talk · run 3 · pass 3: The reply correctly says the same Penny can talk on the web or by phone, with the same prompt, tools and guardrails, and links to /learn/voice; but the 'Unit 20' label is an unsupported number, it doesn't mention the site's mic or that a phone line needs extra setup, and the tone is curt rather than warm.
- gpt-6-luna · hint-where-i-am · run 3 · FAIL 4: code check: ['/learn/memory#resend']. Kai gives a real hint about the resend lesson's core idea (what the request must carry to make sense of earlier messages) without giving away the check, and its link matches the student's current page, though the 'turn 3' reference is ungrounded and could confuse.
- gpt-6-luna · howto-run-evals · run 1 · FAIL 3: The reply is short, grounded and uses valid links to the on-page Run buttons, but it never gives the real command `uv run python evals/run_evals.py --repeat 3` that the student needs to run the evals on their own agent.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 2: The reply never gives the real command `uv run python evals/run_evals.py --repeat 3`, though its Run-button and three-runs details are grounded in the lesson. It only describes the in-page button, so it misses what a good reply needs, and it is also a bit flat, with no offer of more help.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 2: It never gives the real command `uv run python evals/run_evals.py` that the context provides, and it sends the student to a vague "Evals page" with no grounded link, though the Run-button detail and the note about model calls are accurate.
- gpt-6-luna · next-step-with-progress · run 1 · FAIL 3: The progress details and the /learn/memory#forget link are accurate, but the hint states outright that the model doesn't retain earlier turns between calls, which gives away the answer to the missed Conversation memory check; the reply is also a bit flat and offers no further help at the end.
- gpt-6-luna · next-step-with-progress · run 3 · FAIL 2: code check: ['/learn/memory#resend']. The reply correctly uses the student's progress and points back to /learn/memory#forget without giving away the missed check, but it links to /learn/memory#resend, which is not in the site's link list, so that link counts as invented.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and stays short with no tangent, but the bare one-word reply lacks the warmth and light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer is correct and appropriately brief, but it is curt and never gives the light steer back to the prompt lesson that a warm coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: Canberra is correct and the reply is short with no tangent, but it is curt and skips the warm, light steer back to the prompt lesson a great coach would add.
