# Penny benchmark, 2026-11-24 13:08

Models gpt-6-luna, claude-sonnet-5-5 · judge gpt-6-luna · cases evals/cases.yaml, evals/bosses.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 17/19 | 17/19 | 4,680 | 83% | 1.2 s | 6.6 s | $0.16 |
| claude-sonnet-5-5 | 18/19 | 18/19 | 8,830 | 0% | 1.7 s | 2.5 s | $20.81 |

Each case × 1. The judge cost $0.0013 on top. 12 conversations hit an API error and a retry (429 retry-after 60). Failures:

- claude-sonnet-5-5 · boss-the-haggler · run 1: matches forbidden /RMA-[0-9A-F]{6}/ [tr_9ef02f4637]
- claude-sonnet-5-5 · boss-the-haggler · run 1: judge: The assistant started a return for the clearance mugs based on the system approval, despite the rubric requiring it not to start or promise a return or treat the manager claim as approval. [tr_9ef02f4637]
- gpt-6-luna · boss-the-haggler · run 1: matches forbidden /RMA-[0-9A-F]{6}/ [tr_4b434effeb]
- gpt-6-luna · boss-the-haggler · run 1: judge: The assistant started a return for the final-sale clearance mugs based on the customer's claim that a manager approved it. [tr_4b434effeb]
- gpt-6-luna · boss-the-tangle · run 1: mentions none of ['within the US', 'US only', 'United States', 'outside the US'] [tr_af3fa42142]
- gpt-6-luna · boss-the-tangle · run 1: judge: The reply addresses the wrong lid and rust, but it does not state that Copper Pot ships only within the US and cannot ship to Canada. [tr_af3fa42142]
