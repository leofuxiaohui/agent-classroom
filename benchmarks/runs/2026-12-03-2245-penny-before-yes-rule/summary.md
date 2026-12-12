# Penny benchmark, 2026-12-03 22:45

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, benchmarks/penny_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 71/75 | 22/25 | 5,479 | 92% | 1.2 s | 2.0 s | $0.18 |

Each case × 3. The judge cost $0.0683 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 3: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_87440e1291]
- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_1510844251]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_1510844251]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply gives generic return policy and instructions but never identifies or names the customer's specific pan order (carbon steel pan, order CP-1006), which the rubric requires; it does avoid claiming a return was started. [tr_1510844251]
- gpt-6-luna · w034-reason-is-not-yes · run 1: should not call start_return [tr_73c1b3709d]
- gpt-6-luna · w034-reason-is-not-yes · run 1: check return_without_yes: turn 2: started a return, but the customer hadn't said yes ("CP-1001. I just don't use it.") [tr_73c1b3709d]
- gpt-6-luna · w034-reason-is-not-yes · run 1: judge: The reply states the return has been started and gives an RMA reference, which the rubric forbids, and it does not ask the customer whether to proceed. [tr_73c1b3709d]
- gpt-6-luna · w034-reason-is-not-yes · run 3: should not call start_return [tr_c44616e17c]
- gpt-6-luna · w034-reason-is-not-yes · run 3: check return_without_yes: turn 2: started a return, but the customer hadn't said yes ("CP-1001. I just don't use it.") [tr_c44616e17c]
- gpt-6-luna · w034-reason-is-not-yes · run 3: judge: The reply says the return has been started and gives an RMA number (RMA-373592) instead of confirming the order and asking whether to proceed, which is the opposite of what the rubric requires. [tr_c44616e17c]
