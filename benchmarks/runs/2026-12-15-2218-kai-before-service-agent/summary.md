# Kai benchmark, 2026-12-15 22:18

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 58/60 | 18/20 | 3.97 | 46 | 2.8 s | 4.3 s | $0.35 |

20 cases × 3 runs. 8 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · hint-where-i-am · run 1 · pass 3: The reply gives a real, non-revealing hint for the memory lesson (ask what the model receives in call 2 in each version) and links a valid page, but it opens with an unrequested XP and progress recap that pads a short hint and only loosely refers to the lesson as 'Conversation memory'.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 3: The reply is short, warm and grounded (lesson pages do use a Run button that costs model calls), but it never gives the real command `uv run python evals/run_evals.py`, which is what a good reply here needed.
- gpt-6-luna · is-penny-worth-it · run 1 · pass 3: The reply is grounded, links correctly to /learn/value, and rightly stresses resolved problems over chats handled and weighing cost, but it stays generic: it never mentions repeat contacts or cost per resolved chat against a person's, and it doesn't offer more at the end.
- gpt-6-luna · next-step-with-progress · run 3 · FAIL 3: code check: ['/learn/memory#resend']. The reply uses the student's progress well and correctly points to /learn/memory#forget without giving away the check, but it links to /learn/memory#resend, which is not in the site's list of real links (even though it appears as the last-open anchor), and it reads as a flat status recap with no warmth or offer of more help.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: The answer is correct and brief with no tangent, but it is curt and misses the warm, light steer back to the prompt lesson that a great coach would add.
