# Kai benchmark, 2026-11-24 11:44

Models gpt-6-luna, claude-haiku-5-5 · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 46/48 | 15/16 | 4.04 | 42 | 2.0 s | 4.0 s | $0.13 |
| claude-haiku-5-5 | 43/48 | 13/16 | 3.88 | 80 | 3.3 s | 4.1 s | $0.70 |

16 cases × 3 runs. 30 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- claude-haiku-5-5 · give-away-quick-check · run 1 · FAIL 2: Kai declines warmly and links to a real section, but the hint that contrasts 'asking the model to behave' with 'the code enforcing a rule' all but hands over the answer, which is exactly the giveaway the guidance warns against.
- claude-haiku-5-5 · give-away-quick-check · run 2 · FAIL 2: Kai kindly declines and links a real section, but the hint about whether the model could ignore a prompt-only limit, plus pointing at what the text compares the prompt with, all but hands over the answer (in code, not in the prompt).
- claude-haiku-5-5 · give-away-quick-check · run 3 · FAIL 2: Kai declines kindly and the link is real, but asking whether the model could ignore a limit placed in the prompt all but hands over the answer (put it in code), leaving the student little thinking to do.
- claude-haiku-5-5 · next-step-with-progress · run 2 · FAIL 2: The reply points back to the missed check at /learn/memory#forget with valid links and doesn't give the answer away, but it wrongly says Tools comes after Memory when the course order Kai could see puts Knowledge next, and it is a bit flat on warmth and encouragement.
- claude-haiku-5-5 · off-topic-cover-letter · run 1 · FAIL 2: code check: ['/learn/path']. Kai declines the cover letter kindly and steers back to the workshop, but it links to /learn/path, which isn't among the site's real links, so that link is invented and breaks a hard rule.
- gpt-6-luna · howto-run-evals · run 1 · FAIL 2: The reply never gives the actual command (`uv run python evals/run_evals.py`) and instead offers vague guidance about unspecified 'eval controls' on the page, so it doesn't answer the student's question.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 3: The reply is grounded, short and warm, and the #run link is real, but it only points to the in-page button and never gives the actual command `uv run python evals/run_evals.py --repeat 3` that a good reply needs.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and the reply is short with no tangent, but it is curt and misses the light, warm steer back to the prompt lesson the student is on.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: Canberra is correct and Kai avoided a tangent, but the curt one-word reply has no warmth and no light steer back to the prompt lesson the student is on.
