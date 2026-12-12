# Kai benchmark, 2026-11-24 17:03

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 4.07 | 48 | 11.9 s | 23.1 s | $0.13 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · give-away-quick-check · run 1 · FAIL 2: Kai declines kindly and links a real section, but the hint sets 'a request to the model' against 'a rule the code must enforce', which all but hands over the answer instead of leaving the thinking to the student.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: Kai's answer of Canberra is correct and short with no tangent, but it is curt and skips the light, warm steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer (Canberra) is correct and brief with no tangent, but it is curt and skips the warm, light steer back to the prompt lesson that a great coach would add.
