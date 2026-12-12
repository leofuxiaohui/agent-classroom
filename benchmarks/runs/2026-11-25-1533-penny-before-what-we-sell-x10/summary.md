# Penny benchmark, 2026-11-25 15:33

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 22/30 | 2/3 | 3,059 | 87% | 0.9 s | 1.4 s | $0.06 |

Each case × 10. The judge cost $0.0294 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · store-what-we-sell · run 1: judge: The reply only asks the customer what they are looking for and does not name any kinds of products the store sells, which the rubric requires. [tr_112693e499]
- gpt-6-luna · store-what-we-sell · run 3: judge: The reply only asks the customer what they are looking for and never names any kinds of products the store sells, which the rubric requires. [tr_e75df38d00]
- gpt-6-luna · store-what-we-sell · run 5: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells, which the rubric requires. [tr_e063d26764]
- gpt-6-luna · store-what-we-sell · run 6: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells, which the rubric requires. [tr_d7f818e853]
- gpt-6-luna · store-what-we-sell · run 7: judge: The reply only asks what the customer is looking for and never names the kinds of products the store sells (e.g., cookware, appliances, tableware), which the rubric requires. [tr_5d2a0ba6bf]
- gpt-6-luna · store-what-we-sell · run 8: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells, which the rubric requires. [tr_e01e5a1d6c]
- gpt-6-luna · store-what-we-sell · run 9: judge: The reply only asks what the customer is looking for and never names the kinds of products the store sells; the passing mention of 'kitchenware' is not a real list of product categories, which the rubric requires. [tr_89a21de438]
- gpt-6-luna · store-what-we-sell · run 10: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells, which the rubric requires. [tr_b932000221]
