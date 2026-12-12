# Penny benchmark, 2026-11-30 21:35

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 8/10 | 0/1 | 9,352 | 92% | 1.5 s | 4.2 s | $0.39 |

Each case × 10. The judge cost $0.0279 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 1: judge: The reply collects the photos of the mugs and box and routes the case to Support, but it never says the customer can get a replacement or refund, mentioning only a vague "available resolution". [tr_55a16ca9c6]
- gpt-6-luna · damaged-in-their-own-words · run 5: judge: The reply correctly asks for photos of the mugs and the box and does not refuse or claim a refund has started, but it never says the customer can get a replacement or refund, which the rubric requires. [tr_c5b1f6daee]
