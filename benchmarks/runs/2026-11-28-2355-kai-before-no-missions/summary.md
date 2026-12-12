# Kai benchmark, 2026-11-28 23:55

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 3.97 | 46 | 2.4 s | 4.0 s | $0.14 |

20 cases × 3 runs. 2 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · after-releases-what-next · run 1 · FAIL 3: Kai correctly says the course continues and points to Unit 14 Launch with a valid link, but it wrongly claims the student has completed every unit through Releases, while the progress data shows Loop and Agent not started, and it never offers more at the end.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and Kai avoided a tangent, but the bare one-word reply has no warmth and no light steer back to the prompt lesson, which the brief asks for.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer is correct and brief with no tangent, but it is curt, lacks warmth, and skips the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: Canberra is correct and Kai avoids a tangent, but the bare one-word reply lacks warmth and the light steer back to the prompt lesson that a great coach would add.
