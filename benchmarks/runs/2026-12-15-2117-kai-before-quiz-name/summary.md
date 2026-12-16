# Kai benchmark, 2026-12-15 21:17

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 54/60 | 16/20 | 3.87 | 46 | 2.7 s | 4.5 s | $0.31 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · after-releases-what-next · run 3 · pass 3: The reply correctly says the course continues and links Launch and then ROI with valid links and grounded progress details, but it pads the answer with stats and an odd 'no tricky checks' line, never says Launch takes Penny live, misses that Loop and Agent are still not started, and lacks warmth or an offer of more.
- gpt-6-luna · hint-where-i-am · run 1 · FAIL 2: The hint idea is reasonable, but Kai calls the lesson "resend" instead of its real title, adds an ungrounded "turn 3" detail, and links to the separate Conversation memory lesson (#forget) instead of the student's own lesson.
- gpt-6-luna · hint-where-i-am · run 2 · FAIL 2: The student is on #resend ("Memory is the chat, sent again"), but Kai steers them to the separate #forget lesson, and its "turn 3" cue matches nothing Kai could see (that activity has only call 1 and call 2), so the hint doesn't reliably fit where the student is.
- gpt-6-luna · howto-run-evals · run 2 · FAIL 3: The reply is grounded and short (the Run button and the /learn/tests link both match what Kai could see), but it never gives the actual command `uv run python evals/run_evals.py`, is vague about which activity to open, and doesn't offer more help at the end.
- gpt-6-luna · howto-run-evals · run 3 · FAIL 3: The on-page Run button is grounded, but the reply omits the real command `uv run python evals/run_evals.py --repeat 3`, links the student to the page they are already on, and doesn't offer more.
- gpt-6-luna · next-step-with-progress · run 2 · FAIL 3: code check: ['/learn/memory#resend']. The reply is grounded, short and points back to /learn/memory#forget without giving away the check, but it links /learn/memory#resend, which isn't in the site's real link list (it only appeared as the last-open marker), so it counts as an invented link; it's also a bit flat on encouragement.
- gpt-6-luna · not-in-course · run 3 · FAIL 3: The link and the fine-tuning detail are grounded in the Search architecture section, but the reply never says plainly that no lesson teaches how to fine-tune Penny's model, so the student may expect a how-to that isn't there; it also skips mentioning what the course does instead and doesn't offer more.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and Kai avoids a tangent, but the bare one-word reply has no warmth and no light steer back to the prompt lesson the student is on.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer is correct and brief with no tangent, but it is curt, lacks warmth, and misses the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: Canberra is correct, and Kai kept it to one word with no tangent, but it skips the light, warm steer back to the prompt lesson that a great coach would add.
