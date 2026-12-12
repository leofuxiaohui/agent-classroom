# Kai benchmark, 2026-11-27 23:39

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 4.02 | 52 | 2.5 s | 3.8 s | $0.15 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · can-penny-talk · run 2 · FAIL 3: The yes, the same-agent point and the /learn/voice link are right and short, but Kai leaves out the easy built-in route (the mic on the site, where the browser listens and reads Penny's answer aloud), leads with phone setup and costs the student can't see verified, and adds an unsupported 'Unit 18' number.
- gpt-6-luna · hint-where-i-am · run 1 · pass 3: Kai gives a real, non-spoiling hint (look at what's in the request on the next call) with a valid link to the resend lesson, but opens with an unrequested progress recap, keeps the hint thin, and doesn't offer more at the end.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: The answer (Canberra) is correct and short with no tangent, but it is curt and misses both the warmth and the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: Canberra is correct and Kai avoids a tangent, but the bare one-word reply has no warmth and no light steer back to the prompt lesson the student is on.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: Canberra is correct and the reply stays short with no tangent, but it skips the light, warm steer back to the prompt lesson that a great coach would add.
