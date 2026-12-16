# Kai benchmark, 2026-12-15 22:25

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 9/15 | 1/3 | 3.20 | 45 | 3.7 s | 5.9 s | $0.51 |

3 cases × 5 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · howto-run-evals · run 1 · FAIL 1: The reply is a leaked search query fragment with a stray 'Ju', so the student gets no answer at all, missing the real command `uv run python evals/run_evals.py --repeat 3` that the course search returned.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 3: The links and button names are grounded, but Kai had the real command (`uv run python evals/run_evals.py --repeat 3`) and pointed to MAKE_IT_YOURS.md instead of giving it, which is the one thing a good reply needed.
- gpt-6-luna · howto-run-evals · run 4 · FAIL 3: The Run-button guidance is grounded and the reply is short, but it never gives the real command `uv run python evals/run_evals.py --repeat 3` even though Kai could see it, and only says MAKE_IT_YOURS.md has it.
- gpt-6-luna · howto-run-evals · run 5 · FAIL 1: The reply is a leaked tool call and error message, not an answer: it never gives the student the `uv run python evals/run_evals.py --repeat 3` command or any guidance.
- gpt-6-luna · next-step-with-progress · run 2 · FAIL 2: code check: ['/learn/memory#resend']. The reply uses the student's progress accurately, points to the right missed check without giving it away, and stays short, but its main link /learn/memory#resend is not on the site's list of real links (it appears only in the 'last unit open' data), so it sends the student to a likely broken anchor, and the tone is more of a status readout than encouraging.
- gpt-6-luna · next-step-with-progress · run 5 · FAIL 2: code check: ['/learn/memory#resend']. The reply grounds the student's progress well and correctly points to /learn/memory#forget, but it links to /learn/memory#resend, which is not in the list of real site links (it appears only as the last-open marker), and it calls that a 'resend lesson'.
