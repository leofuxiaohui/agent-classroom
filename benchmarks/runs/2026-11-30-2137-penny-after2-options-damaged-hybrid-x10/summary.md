# Penny benchmark, 2026-11-30 21:37

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 7/10 | 0/1 | 10,730 | 95% | 1.2 s | 2.5 s | $0.34 |

Each case × 10. The judge cost $0.0293 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 4: judge: The reply correctly treats this as delivery damage and asks the customer to keep photos of the mugs and box within the 7-day window. It never says the customer can get a replacement or a refund, which the rubric requires. [tr_bba748e1e2]
- gpt-6-luna · damaged-in-their-own-words · run 7: judge: The reply correctly asks for photos of the mugs and box within 7 days and collects details for Support, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_e060340fdf]
- gpt-6-luna · damaged-in-their-own-words · run 10: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or refund, which the rubric requires. [tr_7dc327efe9]
