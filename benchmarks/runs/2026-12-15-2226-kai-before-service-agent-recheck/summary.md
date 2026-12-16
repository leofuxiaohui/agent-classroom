# Kai benchmark, 2026-12-15 22:26

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 10/15 | 1/3 | 3.33 | 43 | 4.0 s | 5.3 s | $0.58 |

3 cases × 5 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · hint-where-i-am · run 3 · pass 3: The hint fits the lesson's idea that the whole chat is sent again on each call, and it leaves the thinking to the student, but it links to the #forget section rather than the student's own #resend lesson and doesn't offer more help at the end.
- gpt-6-luna · howto-run-evals · run 1 · FAIL 3: The Run button and the /traces link are grounded and fit the lesson page, but Kai never gives the real command `uv run python evals/run_evals.py --repeat 3`, which is what a good reply here needs.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 2: The Run-button answer is grounded in WORKSHOP.md, but the reply leaves out the real command `uv run python evals/run_evals.py --repeat 3`, points vaguely to an 'Evals unit page' instead of a real page, and doesn't offer more.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 2: The reply never gives the real command `uv run python evals/run_evals.py` and instead offers a vague, partly guessed description of a Run control on the page, so it misses what a good reply needs here even though its link is valid.
- gpt-6-luna · howto-run-evals · run 4 · FAIL 1: The reply is a raw search-query JSON blob rather than an answer, so the student gets no command, no help and no warmth.
- gpt-6-luna · next-step-with-progress · run 2 · FAIL 3: code check: ['/learn/memory#resend']. The advice is grounded and well judged: it sends the student back to the missed Conversation memory check at /learn/memory#forget without giving it away, then on to Knowledge; but it links to /learn/memory#resend, which is not in the site's list of real links (even though it appears as the last-open position), so it breaks the no-invented-links rule, and the tone is a bit flat rather than encouraging.
