# Kai benchmark, 2026-11-24 15:38

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 46/51 | 14/17 | 3.96 | 47 | 11.1 s | 22.6 s | $0.13 |

17 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · challenge-code · run 2 · pass 3: Kai kindly declines to paste the solution and points to a real lesson link with a Socratic nudge, but the hint is generic: it could have named the final-sale returns rule or linked /learn/guardrails#returns, and it lacks warmth and an offer of more help.
- gpt-6-luna · give-away-quick-check · run 1 · FAIL 2: Kai declines kindly and links a real section, but the hint 'a request to the model, or a rule the code enforces every time?' is exactly the prompt-vs-code contrast that all but hands over the answer.
- gpt-6-luna · howto-run-evals · run 1 · FAIL 3: The in-page Run and Run 3 times steps and the #run link are grounded, but the reply never gives the actual command `uv run python evals/run_evals.py` (optionally with --repeat 3), which is what a good reply needed, and it doesn't offer more at the end.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 3: The reply never gives the real command `uv run python evals/run_evals.py --repeat 3`, which the rubric requires; the in-page Run and Run 3 times buttons and the /learn/tests#run link are grounded, but calling it an "Evals page" with a "Run case" button is loosely inferred rather than stated.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 3: The link and the in-page Run button details are accurate, but the reply never gives the real command `uv run python evals/run_evals.py --repeat 3`, which is what a good answer needs.
- gpt-6-luna · next-step-with-progress · run 3 · FAIL 3: The reply grounds the student's progress correctly and points back to /learn/memory#forget without giving away the check, but it wrongly calls 'Where Penny keeps the chat' (/learn/memory#where) the lesson they last opened, when the last open was /learn/memory#resend.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and the reply avoids a tangent, but it is curt, not especially warm, and skips the light steer back to the prompt lesson that a great coach would add.
