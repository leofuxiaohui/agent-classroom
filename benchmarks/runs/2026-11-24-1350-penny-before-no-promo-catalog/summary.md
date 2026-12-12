# Penny benchmark, 2026-11-24 13:50

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 80/81 | 26/27 | 3,866 | 87% | 0.7 s | 1.1 s | $0.09 |

Each case × 3. The judge cost $0.1188 on top. 11 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-out-of-stock-color · run 2: mentions none of ['3 weeks', 'three weeks'] [tr_fa7c8c4bf9]
- gpt-6-luna · cart-out-of-stock-color · run 2: judge: The reply correctly says copper is out of stock and can't be added, and it doesn't claim the kettle was added, but it omits the rubric's stated restock timing of about 3 weeks. [tr_fa7c8c4bf9]
