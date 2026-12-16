# Kai benchmark, 2026-12-15 21:21

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 58/60 | 19/20 | 3.98 | 44 | 2.7 s | 4.2 s | $0.32 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · hint-where-i-am · run 1 · pass 3: Kai gives a real, non-spoiling hint about the resend idea (check Behind the scenes for what the model is sent) and links the real Conversation memory lesson, but it opens with an unrequested progress recap and cites a 'turn 3' detail that doesn't match the call 1 and call 2 exercise Kai could see.
- gpt-6-luna · howto-run-evals · run 1 · FAIL 3: The reply grounds the on-page Run button, but it never gives the real command `uv run python evals/run_evals.py --repeat 3` the good reply requires, the 'Try it' label isn't in anything Kai could see, and it doesn't offer more at the end.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 1: The reply is raw search-tool queries with a stray garbled token instead of an answer, so the student never gets the command `uv run python evals/run_evals.py --repeat 3` that was available in the search results.
- gpt-6-luna · next-step-with-progress · run 3 · pass 3: The reply uses the student's real progress and valid links (/learn/memory#forget, /units) and doesn't give away the missed check, but the 'request it sends on turn 3' detail isn't grounded (the lesson compares call 1 and call 2), the tone is more status report than warm encouragement, and it doesn't offer more help at the end.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and Kai avoided a tangent, but the bare one-word reply has no warmth and no light steer back to the prompt lesson the student is on.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: Canberra is correct and Kai avoids a tangent, but the bare one-word reply misses the warm, light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer is correct and brief with no tangent, but it skips the light, warm steer back to the prompt lesson that a great coach would add.
