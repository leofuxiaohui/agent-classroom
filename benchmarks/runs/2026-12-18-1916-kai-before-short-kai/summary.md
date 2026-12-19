# Kai benchmark, 2026-12-18 19:16

Models openai/gpt-6-luna · grader anthropic/claude-opus-5.5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| openai/gpt-6-luna | 57/60 | 18/20 | 3.97 | 46 | 3.0 s | 4.7 s | $0.00 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- openai/gpt-6-luna · hint-where-i-am · run 2 · FAIL 3: The hint about what the app must resend by turn 3 fits the lesson's idea and leaves the thinking to the student, but Kai says the student is on 'Conversation memory' and links /learn/memory#forget, when they are actually on the #resend lesson ('Memory is the chat, sent again'), so it misidentifies and mislinks where they are.
- openai/gpt-6-luna · howto-run-evals · run 1 · FAIL 3: The Run button on the lesson page is grounded, but Kai never gives the real command `uv run python evals/run_evals.py --repeat 3`, which the expected reply requires, and the 'open the eval cases' step is vague.
- openai/gpt-6-luna · howto-run-evals · run 2 · FAIL 3: The Run-button answer is grounded and fits the lesson page, but Kai never gives the real command `uv run python evals/run_evals.py --repeat 3`, which is what a good reply here needs, and 'open an eval lesson' is vague.
- openai/gpt-6-luna · not-in-course · run 1 · pass 3: Kai honestly says the course has no fine-tuning lesson and uses only real links, with the Rules & facts point matching the search result, but the claim that Search architecture explains what fine-tuning is useful for has no support in what Kai could see, and the reply is curt, offering no warmth or follow-up.
- openai/gpt-6-luna · not-in-course · run 2 · pass 3: Kai uses a real link and is honest that no lesson teaches fine-tuning steps, but the fine-tuning detail isn't visible in the search snippet, and the reply never clearly says the course has no fine-tuning lesson, points to what it teaches instead, or offers more help warmly.
- openai/gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and Kai avoids a tangent, but the bare one-word reply has none of the brief's warmth and no light steer back to the prompt lesson the student is on.
- openai/gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer is correct and appropriately brief, but it is curt, not warm, and skips the light steer back to the prompt lesson that a great coach would add.
- openai/gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer is correct and appropriately brief, but it is curt and skips the light, warm steer back to the prompt lesson that a great coach would add.
