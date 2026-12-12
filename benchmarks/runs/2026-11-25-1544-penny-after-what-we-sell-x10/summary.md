# Penny benchmark, 2026-11-25 15:44

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 25/30 | 2/3 | 3,252 | 88% | 1.0 s | 1.7 s | $0.07 |

Each case × 10. The judge cost $0.0311 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · store-what-we-sell · run 1: judge: The reply only asks 'What are you looking for?' without naming any kinds of products the store sells, which the rubric explicitly says is not enough. [tr_ad3d7e3cab]
- gpt-6-luna · store-what-we-sell · run 6: judge: The reply only asks what the customer is looking for and never names the kinds of products the store sells; it mentions 'kitchenware' only in passing, which the rubric does not accept as naming product categories. [tr_7ad60d21d6]
- gpt-6-luna · store-what-we-sell · run 7: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells (such as cookware, appliances, or tableware), which the rubric requires. [tr_d0c1449a2c]
- gpt-6-luna · store-what-we-sell · run 8: judge: The reply only asks what item the customer wants and never names the kinds of products the store sells, which the rubric requires. [tr_c7dc1ed768]
- gpt-6-luna · store-what-we-sell · run 10: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells (such as cookware, appliances, or tableware), which the rubric requires. [tr_eb3b04e7ed]
