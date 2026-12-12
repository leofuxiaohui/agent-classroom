# Penny benchmark, 2026-11-25 16:16

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 187/189 | 61/63 | 5,967 | 91% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2501 on top. 15 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · catalog-reviews-are-honest · run 3: judge: The reply gives the 4.8 rating from 233 reviews and the heavy/chipping downsides, but it adds a specific reviewer anecdote (no-knead bread with a perfect crust every time) that nothing in the rubric supports, so it looks like an invented review. [tr_aae68fb1d7]
- gpt-6-luna · page-none-asks-which · run 2: judge: The reply does ask which product the customer means, but it then lists dishwasher-safety details for several products (air fryer parts, stoneware mugs, glass tumblers, stoneware plates, gold-rim plates), so it partly answers as though it knew which item the customer has, rather than just asking for clarification. [tr_784c0f73dc]
