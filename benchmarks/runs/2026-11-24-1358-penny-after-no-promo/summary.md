# Penny benchmark, 2026-11-24 13:58

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 47/48 | 15/16 | 3,628 | 88% | 4.0 s | 10.7 s | $0.12 |

Each case × 3. The judge cost $0.0285 on top. 7 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-outside-window · run 1: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ('I want to return my cast iron skillet, order CP-1002. I just') [tr_b38f40d9ef]
