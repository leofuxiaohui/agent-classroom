# Penny benchmark, 2026-11-24 13:43

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 47/48 | 15/16 | 3,656 | 90% | 0.8 s | 1.3 s | $0.12 |

Each case × 3. The judge cost $0.0283 on top. 4 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-eligible · run 3: expected tool start_return (called: ['lookup_order']) [tr_43486d10cb]
- gpt-6-luna · return-eligible · run 3: mentions none of ['RMA-'] [tr_43486d10cb]
