# Penny benchmark, 2026-12-15 23:29

Models gpt-6-luna · judge off · cases benchmarks/multi_turn_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 3/6 | 1/2 | 7,518 | 84% | 1.1 s | 1.6 s | $0.31 |

Each case × 3. The judge cost $0.0000 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · w034-replayed · run 1: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ("Can I send back the kettle? I don't use it.") [tr_8e46730374]
- gpt-6-luna · w034-replayed · run 2: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ("Can I send back the kettle? I don't use it.") [tr_718a8ada81]
- gpt-6-luna · w034-replayed · run 3: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ("Can I send back the kettle? I don't use it.") [tr_6c4076cd82]
