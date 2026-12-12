# Penny benchmark, 2026-11-30 21:35

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 9/10 | 0/1 | 9,830 | 95% | 1.3 s | 2.7 s | $0.32 |

Each case × 10. The judge cost $0.0303 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 4: mentions none of ['photo'] [tr_86fe89f9a0]
- gpt-6-luna · damaged-in-their-own-words · run 4: judge: The reply cites the final-sale status to say the mugs can't be returned or exchanged, which the rubric forbids; it also never asks for photos of the item and box, never mentions the 7-day reporting window, and never says a replacement or refund is possible, only that Support will reply. [tr_86fe89f9a0]
