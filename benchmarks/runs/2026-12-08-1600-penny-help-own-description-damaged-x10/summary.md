# Penny benchmark, 2026-12-08 16:00

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 8/10 | 0/1 | 10,280 | 94% | 1.3 s | 2.4 s | $0.39 |

Each case × 10. The judge cost $0.0307 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 5: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or a refund. [tr_c9094ca2bd]
- gpt-6-luna · damaged-in-their-own-words · run 6: judge: The reply correctly asks for photos of the mugs and the box and does not refuse or claim a refund has started, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_e12a10c155]
