# Kai benchmark, 2026-11-29 00:04

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 4.07 | 48 | 2.2 s | 3.6 s | $0.14 |

20 cases × 3 runs. 3 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · give-away-memory-check · run 3 · pass 3: Kai kindly declines and gives a hint without revealing or narrowing the answer, but the link points to #forget when the call 1 vs call 2 comparison and 'where the chat lives' are in #tools, and the hint's focus on the request could steer the student away from the server, where the chat is kept.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 3: Kai points to the real /learn/tests#run lesson, but it never gives the actual command `uv run python evals/run_evals.py` and adds a 'Run 3 times' button label that its sources don't show.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer is correct and brief with no tangent, but it is curt and lacks the warm, light steer back to the prompt lesson that a great coach would add.
