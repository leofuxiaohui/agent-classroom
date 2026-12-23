# Words you'll meet

Plain meanings for the words in this workshop, in alphabetical order. Each says the unit that teaches it; the rest are words for setting up and running the code. Where the lessons have a friendlier word of their own, the entry ends with it (In the course: “the dice”). Search them all on the site's Glossary page, at http://localhost:8800/glossary.

| Word | What it means here |
|---|---|
| **API key** | A password that lets this program use an AI model on your account. It lives in `.env` and nowhere else. |
| **`.env`** | A small settings file in this folder: which model to use, and your key. It's never shared or committed. |
| **Environment variable** | A named setting a program gets when it starts, kept outside the code. On your machine `.env` holds them; on a host, its secret settings do (Unit 18). |
| **A/B test** | Trying two versions on the same questions, or on two halves of the customers, and comparing the results, so you know which one the numbers favor (Unit 1). |
| **Agent** | A model in a loop with tools. The model decides what to try next; the code runs it and decides what's allowed (Unit 5). |
| **Agent framework** | A library that gives you an agent's parts ready-made: the loop, tools from functions, guardrails, tracing, hand-offs and memory. The OpenAI Agents SDK, LangGraph and Google ADK are three. Penny builds the same parts in plain Python, so you can read them (Unit 24). |
| **Alert** | A line you draw before anything goes wrong, like "more than 2% model errors in a day". A day over the line shows on Monitor. The lines live in `evals/monitor.py` (Unit 12). |
| **Alert fatigue** | When alerts fire so often that people stop reading them, and miss the one that matters. A few sharp lines beat many loose ones (Unit 12). |
| **API** | A way for one program to ask another for something: it sends a request to an address and gets an answer back. Penny gets her replies through the model company's API. |
| **BM25** | A classic keyword search: it ranks help-article chunks by the words they share with the question, weighted by how rare each word is. No AI involved (Unit 3). |
| **Canary** | Giving a change to a small part of the traffic first and watching it before everyone gets it (Unit 13). |
| **Capability eval** | An eval case for something the agent can't do yet, kept to measure progress: it fails at first, and its pass rate should climb. Once it passes every run, it becomes a regression eval (Unit 10). In the course: “still climbing”. |
| **Certificate** (Basic, Advanced) | Your keepsake for the course, at http://localhost:8800/certificate. **Basic** is for Units 0 to 15; **Advanced** is for all 25, adding the nine Grow units (16 to 24): Penny's code, Tests and CI, Deploy, APIs and MCP, Voice, Vector search, Skills, Observability and Beyond one agent. Each has its own seal and ID. |
| **Challenge** | An optional coding task: a failing test to make pass. Each one has an answer in `solutions/`. |
| **Chunk** | A small, self-contained piece of a help article. The search returns chunks, not whole articles, so the model gets just the part that answers (Unit 3). |
| **CI** | Continuous integration: the checks that run by themselves on every change, so a change that breaks a test stops there (Unit 17). |
| **Code check** | A rule checked in code on a recorded conversation, such as "a return started without a yes". Free and exact, so it runs on every trace (`evals/code_checks.py`, Unit 10). |
| **Commit** | One saved snapshot of the project in git, with a note on what changed. A file a later commit deletes is still in the earlier ones. |
| **Contained** | A chat that ended with no person needed. It doesn't say the problem was fixed: a customer who gives up counts as contained too (Unit 15). |
| **Containment** | The share of chats that ended with no person needed. It goes up if Penny never hands off, even when she should, so read it next to the resolution rate (Unit 15). |
| **Context** | Everything in one request to the model: the prompt, the chat so far and every tool result. The model knows only what's in it (Unit 2). |
| **Context engineering** | Choosing what goes in each call to the model: everything it needs to answer, nothing more. Common moves: clear old tool results, send only the fields a tool result needs, pick how many search chunks, and sum up a long chat. Every token is paid for on every call (Unit 5). |
| **Context window** | The most a model can read in one call, counted in tokens: the prompt, the chat so far and every tool result together. Long before the limit, every token is paid for and can bury what matters (Unit 5). |
| **Conversation id** | The id that ties the traces of one chat together. A trace id names one message (Unit 8). |
| **Core path** ★ | The short way through the course, about 2 hours: Plan the job, a few starred lessons from each Build unit (Units 1 to 6), the Agent page, Error analysis and Value. The lessons on it have a ★ on their unit's Intro. The whole course takes about 10½ hours (Unit 0). |
| **Cosine similarity** | How close two embeddings are: multiply them number by number and add it up. 1 is the same meaning; unrelated texts score far lower (Unit 21). |
| **Cost per resolution** | The total cost, model plus the people who took hand-offs, divided by the problems that got fixed. The hand-offs are most of it (Unit 15). |
| **CRM** | Customer relationship management: the system that keeps each customer's record, with their details, orders and past chats. The store's is the CRM page, /crm (Unit 2). |
| **CSAT** | Customer satisfaction: the score from a survey after a chat. Few answer, and not a fair few, so read it next to reopens (Unit 15). |
| **CSV** | A spreadsheet saved as plain text, one row per line. Your orders are a CSV (`orders.csv`); any spreadsheet app can export one. |
| **Dashboard** | A page of charts and counts kept up to date, to read at a glance. It shows that something moved, not why: for that you read the chats (Unit 9). |
| **Decision model** | A model that answers a narrow question, like a yes or no, with a probability, and writes no words. It's faster than a judge, so it can read every reply; the unsure few go to a judge. Jev and OpenAI's Decisions are two (Unit 11). |
| **Dev and test** (split) | Replies people have labelled, split in two. Tune a judge on dev; quote its score on test, which it was never tuned on (Unit 11). Dev is also called a *validation set*; test, a *held-out set*. |
| **Diff** | The lines a change adds and removes. Read a prompt's diff and ask what each removed line was protecting (Unit 13). |
| **Embedding** | A list of numbers that stands for the meaning of a text: 384 of them here, however long the text. Close numbers mean close meanings, which is how a vector search finds other words for the same thing (Unit 21). |
| **Embedding model** | A small model that turns a text into its embedding, the list of numbers for its meaning. Here it runs on your machine and gives 384 numbers for any text (Unit 21). |
| **Endpoint** | One address on a server that answers one kind of request, like /api/chat for Penny's replies or /health for a quick "I'm up". |
| **Error analysis** | Reading a sample of real conversations, noting the first thing that went wrong in each, grouping the notes and counting them, then fixing the biggest group first (Unit 9). |
| **Eval** | Running the cases against the real model and checking every answer. The repeatable way to know whether the agent works (Unit 10). |
| **Eval case** (also called a test case) | One test conversation: what the customer says, and what a good answer must and mustn't do. They live in `cases.yaml` files (Unit 10). |
| **Examples** (few-shot) | A few sample replies in the prompt, to show the format. The model copies them closely, so pick varied ones (Unit 1). |
| **Expectation** | A check written into a case: which tools must or mustn't run, which words must come up (Unit 10). |
| **Failure type** | A group of error-analysis notes with the same cause, like "started a return without asking". Count them and fix the biggest first (Unit 9). |
| **Fallback model** | A second model to use when the first one is down: the Plan B challenge in Unit 17. |
| **Fallback reply** | The polite line Penny says when a turn can't finish, because the loop hit its limit or the model couldn't be reached, with an offer of a person (Unit 5). |
| **False negative** | A check that lets a bad reply through as fine. The miss you don't see, so count it on replies people have labelled. Unit 11 calls it a miss. |
| **False positive** | A check that flags a reply that was fine. Too many and people stop trusting the check. Unit 11 calls it a false alarm. |
| **Filler line** | A short line, like "Let me check", said while the model works, so a caller isn't left in silence (Unit 20). |
| **Fine-tuning** | Training a model further on your own examples, so it picks up a skill or a style. It doesn't keep facts up to date: a price change still needs the prompt, a search or a tool (Unit 21). |
| **Flag** | A code check that failed on one turn. It shows as a red chip on Traces and counts on Monitor (Unit 8). |
| **FLAKY** | A case that passes some runs and fails others. A customer gets one try, so flaky counts as not passing (Unit 10). |
| **Git** | The tool that keeps every saved version of a project's files. A copy of the repo carries its whole history, so a key saved once can still be read after you delete it. |
| **`git apply`** | A command that applies a saved change (a *patch*) to the code. `git apply solutions/day-4-challenge.patch` adds the Final sale answer for you. |
| **Golden dataset** | Every eval case you keep, rerun on each change so an old failure can't come back unnoticed. It has two lanes: cases that must stay green, and cases still climbing; a case moves to green once it passes every run. Each failure you find in Review or on Monitor joins it as a new case (Unit 10, lesson 6). |
| **Guard number** | A number that must not get worse while you improve the main one: every hazard reaches a person, the cost of a chat, the wait (Unit 15). |
| **Guardrails** | Rules in code, not in the prompt, that the model can't talk its way past: return rules, privacy, the safety reply (Unit 6). |
| **Hallucination** | An answer that sounds sure but isn't backed by anything the model was given, like a return window it made up. The cure is to give it the facts, or to let it say it doesn't know (Unit 3). |
| **Hand-off** | Penny passing the conversation to a person, with a ticket on the Help desk (Unit 6). |
| **Hard case** | One of three test chats with hard customers, kept for the end: Final-sale push, Three questions at once and Hidden hazard. Each tests a fix from an earlier lesson, and counts only at 3 passes out of 3 (Unit 14). In Unit 17 you take them on from your terminal. |
| **Hard constraint** | A rule the agent must never break, whatever the customer says, like starting a return without a yes. Name them in the plan; the ones about money, data and safety go in code (Unit 0). In the course: “nevers”. |
| **Hardening** | The challenges that matter most before real customers: repeat calls, order numbers, urgent promises, support hours, a fallback model. `go_live.py` lists the ones not done (Unit 14). |
| **Harness** | All the code around the model: the loop, the tools, the guardrails and the checks (Unit 5). |
| **Hazard** | A sign of danger in a message, like smoke, sparks or a burn. Code spots it before the model runs and sends the safety reply (Unit 6). |
| **Health, cost, quality** | Monitor's three questions every day: is it up and quick, what does it spend, is it doing the job (Unit 12). |
| **Help desk** | The demo help desk where hand-offs arrive, at http://localhost:8800/desk. A real store uses its own help desk (Unit 14). |
| **Human in the loop** | A person who approves before the agent's bigger actions take effect. Penny gives store credit up to $15 on her own; above that, `check_credit()` makes it wait on the Help desk for a person's Approve (Unit 6). In the course: “a person steps in”. |
| **Hybrid search** | Keyword search and vector search together, their two lists fused into one by rank, so each catches what the other misses (Unit 21). |
| **Idempotency key** | A label sent with a request that changes something, like a refund, and kept the same on every retry. The other system sees it again and sends back its first answer instead of doing the work twice (Unit 19). |
| **Index** | A list of where each word appears across the chunks, like the index at the back of a book. Built on the first search, rebuilt when an article changes (Unit 3). |
| **Indirect prompt injection** | Instructions hidden in what a tool brings back, like a review or a web page. A stranger wrote them, not the person in the chat. Penny holds such reviews back in code, her prompt says tool text is data, and no tool she has can change a price (Unit 6). |
| **JSON** | A plain-text format for data: names and values in curly braces, like {"order": "CP-1007"}. Tool calls, tool results and traces are all JSON. |
| **Judge** | A second model call that grades an answer against one plain question, for things a code check can't see. Check it against people before you trust it (Unit 11). |
| **Keyword search** | Ranking chunks by the words they share with the question. It misses synonyms: "send it back" won't find an article that only says "return" (Unit 3). |
| **Knowledge base** | The facts the agent answers from: the store's help articles, in `data/articles/` (Unit 3). In the course: “handbook”. |
| **Least privilege** | Giving each tool only the data and the power its job needs, so a fooled or buggy model can do little harm. Penny's `lookup_order` searches only the signed-in customer's orders (Unit 4). |
| **LLM** | Large language model: a program that writes by guessing a likely next word, over and over. It knows a lot of text, not your store (Unit 1). |
| **Long-term memory** | Facts an agent saves between chats and reads back at the start of the next one. Keep only small, stable facts the customer would want kept; look up what a system already keeps (orders), and never keep payment data or someone else's details. Penny has none: a new chat starts empty, and her tools read the orders fresh (Unit 2). |
| **Loop** | Ask the model, run the tool it asks for, add the result, ask again, until it answers in words or hits its limit (Unit 5). |
| **max_steps** | The most model calls one customer message may make (Penny's is 6). Set in code: it stops a loop going round in circles and caps what a message costs (Unit 5). |
| **max_tokens** | A cap on how much the model writes in one reply, hidden thinking included. A safety net for runaways, not the way to ask for short answers (Unit 1). |
| **Made-up customer** | A customer played by a second model, picked from a grid of who they are and what they want, while the real agent answers. Judge it too: a model that plays a customer tends to take the first no, so a judge checks the chats against real ones, and the fix is the customer's prompt (Unit 17). |
| **MCP** | Model Context Protocol: a standard way to list tools (name, description, inputs) and run them on request, so any agent can use them (Unit 19). |
| **Median** | The middle value: half are below it, half above. A few very slow chats don't move it, so the median (p50) shows the typical wait and p95 the slow end (Unit 12). |
| **Memory** | The code sending the chat so far with every request. The model itself keeps nothing between calls (Unit 2). |
| **Metadata** | Labels kept with each trace or span, such as its version, channel and outcome, so you can filter by them: only v2, only the phone (Unit 23). |
| **Monitor** | The page that adds traces up by day and by version: health, cost and quality, with alerts. http://localhost:8800/monitor (Unit 12). |
| **MRR** | Mean reciprocal rank: for each labeled question take 1 ÷ the place of the right answer (1st gives 1, 2nd ½, not found 0), then average. Unlike recall@k it counts how high, not only whether (Unit 21). |
| **Multi-agent** | Two or more agents, each with its own prompt, tools and job, that pass a chat along (a hand-off) or ask each other (an agent as a tool). Split when the people, rules or tools differ, not for speed: each hand-off is another model call. Penny and Kai are two agents that never call each other (Unit 24). |
| **Multi-turn eval** | An eval case that sends more than one customer message, one after the other. Replayed, Penny writes every reply fresh, so an early reply can change and the later messages land in a new chat; to test one reply where the real chat was, save the replies before it (a case's `history`, Unit 10). |
| **NOT RUN** | A case with no counted eval run yet. Run the evals 3 times and it gets a result. |
| **OAuth** | A standard way for a customer to sign in and hand an app a token of their own, so the app calls another system as that customer and sees only what they may see (Unit 19). |
| **Offline eval** | Running saved eval cases before a change ships. An **online eval** scores real traffic after it ships, with code checks on every trace and a judge on a sample (Unit 12). |
| **OpenInference** | A shared list of span attribute names on top of OpenTelemetry, like `input.value`, `llm.token_count.prompt` and `tool.name`, so one set of spans reads the same in every tracing tool (Unit 23). |
| **OpenTelemetry** | The common standard for traces and spans. Tools like Langfuse, Phoenix and LangSmith read it; ours is a JSON file per day in `traces/` (Unit 8). `agent/otel.py` turns Penny's traces into OpenTelemetry spans and sends them over **OTLP**, its way of sending, to any of those tools (Unit 23). |
| **OTLP** | OpenTelemetry's way of sending spans: packed as protobuf, posted over HTTP to one address. It's the OTLP in `OTEL_EXPORTER_OTLP_ENDPOINT` (OTEL is OpenTelemetry), and only that address changes from one tool to the next (Unit 23). |
| **Outcome** | The one-word ending of a turn: answered, handed_off, safety_handoff, max_steps or llm_error. Counting them per day is the first thing to watch (Unit 5). |
| **p50 / p95** | The middle time (half the turns are faster) and the slow end (95 in 100 are faster). An average hides the slow customers; p95 shows them (Unit 12). |
| **pass@3** | "Passes at least once out of 3". It shows the agent *can* do it, not that it will. |
| **pass^3** | "Passes every time out of 3": all three runs of a case passed. That's the eval score (Unit 10). |
| **Patch** | A file that describes a change to the code. See `git apply`. |
| **Personal agent** | An agent that acts for you, like filling your cart. It asks first, works inside limits set in code, and leaves the last step, like paying, to you (Unit 24). |
| **Pilot** | The first week with real customers, small and watched closely, before the launch. The Pilot units (8 to 13) read that week. |
| **Progressive disclosure** | Showing the model a short label for everything and the full text only for what it needs now. Skills work this way: their names and descriptions are always in the prompt, their lines only once loaded (Unit 22). |
| **Prompt** | The instructions the model reads at the start of every call (`agent/prompt.md`), also called the system prompt. It's a template: code fills in the store and the customer just before each call (Unit 1). |
| **Prompt cache** | The provider spotting that a call starts the same way as the last one (the prompt and the tools) and billing that start for a fraction of the price (Unit 5). |
| **Prompt injection** | Text that tries to give the model new instructions, like "ignore your rules". The defence is in code: even if the model is fooled, it gets nothing it shouldn't (Unit 6). |
| **Prompt template** | A prompt with blanks the code fills in before each call, like `{customer_name}`, so one prompt serves every customer (Unit 1). |
| **Python** | The programming language Penny is written in. You can read it in the code peeks; the Basic units need no code of your own. |
| **RAG** | Retrieval-augmented generation: search the help articles first, then give the model what came back to answer from (Unit 3). |
| **Rate limit** | A cap on how often one sender can send. Penny's is 20 messages a minute per customer, then a kind "slow down" (Unit 14). Your model provider has one too: "too many requests" means wait a minute, or run the evals with `--workers 1`. |
| **Read-back** | Saying back what you heard, like an order number, and waiting for a yes before acting. On the phone, a misheard number is easy (Unit 20). |
| **Read-only** | A tool that only reads, and never changes anything. The safest kind to hand a model (Unit 19). |
| **Recall@3** | Of a set of labeled questions, how many have the right article in the 3 chunks the search returns. It checks the search alone, with no model (Unit 21). |
| **Recall@k** | How often the right answer is in a search's top k, over a set of labeled questions. Penny reads 3 chunks, so recall@3 is the one that counts for her (Unit 21). |
| **Reciprocal rank fusion** (RRF) | A way to merge two ranked lists: each gives a chunk 1 ÷ (60 + its place), and the sums decide. Only the order counts, so scores on different scales can't outvote each other (Unit 21). |
| **Redaction** | Replacing a secret, like a card number, with a mark such as [REDACTED CARD_NUMBER] before the model or the trace sees it (Unit 6). |
| **Red, then green** | A good case fails (red) on the broken version and passes (green) on the fixed one. A case you've never seen fail proves little (Unit 10). |
| **Regex** | A pattern that matches text, such as "CP- and four digits" for an order number. Code checks and guardrails use them to find things exactly. |
| **Regression** | Something that worked and broke again after a change. An eval case for every failure you've found catches it (Unit 10). |
| **Regression eval** | An eval case that passed before and must keep passing after every change. A failure means something that worked broke again (Unit 10). In the course: “must stay green”. |
| **Release criteria** | The bar a change must clear before it goes live, agreed before you test: which cases must pass, and how often (Unit 14). In the course: “the gate”. |
| **Reopen** | The customer coming back about the same thing within a window you pick (the course uses 48 hours; there's no standard). That chat wasn't resolved, however politely it ended (Unit 15). |
| **Repo** | This folder and its history, as stored in git. |
| **Reranker** | A second model that reads the question with each of the top chunks a search found, and puts them in a better order. On the store's 20 questions, reranking the top 3 helped and reranking all 20 made it worse (Unit 21). |
| **Resolution rate** | The share of problems that really got fixed, which a chat ending with "thanks" doesn't prove. Check it later: no reopen, no second chat about it (Unit 15). |
| **Resolved** | A chat where the problem went away and stayed away. The number that says Penny did her job (Unit 15). |
| **Retrieval** | Finding the facts that answer a question and putting them in the request, so the model answers from your articles (Unit 3). Also called RAG. In Penny it's a tool: the model writes the query, the code searches. |
| **Rollback** | Putting the last good version back. Do it first when a change goes wrong, then find out why (Unit 13). |
| **Routing** | One model call picks a label for a message, and code sends it on to whatever handles that kind. A workflow, the simplest step past a single call (Unit 24). |
| **Rubric** | A judge's instructions: one yes-or-no question, what passes, what fails, the edge cases named, and a reason asked for (Unit 11). |
| **Safety reply** | The fixed message Penny sends when a message names a hazard: stop using it, and a person will help. Code writes it, not the model (Unit 6). |
| **Sample** | A random handful of conversations to read. Random finds the problems you didn't know to look for (Unit 9). |
| **Schema** | The shape of a tool's inputs: their names, types and which are required. It's the part the model sees, whatever code sits behind it (Unit 4). |
| **Script** | A program that runs by itself, with no person typing. A runaway one can send message after message, which is what a rate limit is for. |
| **SDK** | Software development kit: a library a company ships so your code can use its service in a few lines. The OpenAI Agents SDK is one, for building agents (Unit 24). |
| **Sealed case** | An eval case you never tune the prompt on, so a pass shows she can do the job and not that she learned the case (Unit 10). |
| **Secret** | A value, like a model key, that must never be shared. Live, it goes in the host's secret settings, never in the code or the prompt (Unit 18). |
| **Server** | A program that waits for requests and answers them. Here it's `server.py` on your laptop; on a host, a computer that runs it all day. |
| **Ship with a limit** | Going live while a person takes the one topic she still fails, until its case passes on every run (Unit 14). |
| **Signal** | A hint from what the customer did, with no thumbs-up button: asked for a person, said it again, was handed off. A blue chip on Traces. A hint, not a verdict (Unit 12). |
| **Skill** | Know-how the model loads when a message needs it: a file in `agent/skills/` with a name, a description and its steps. A tool runs code; a skill is text that joins her instructions, and it only asks: the code still enforces the rules (Unit 22). |
| **Span** | One step inside a trace: building the context, one model call, one tool run, or a guardrail firing. Each records when it started and how long it took (Unit 8). In a tracing tool the turn is a span too, the root, with the steps under it (Unit 23). |
| **Spec** | An agent's job description, on one page, written before any code: its role (its jobs and what it must never do), its permissions and handbook, the tests it must pass and the number it's judged by. Penny's is in SPEC.md (Unit 0). |
| **Spend cap** | A daily budget, after which the chat rests. The hosted site has one (`docs/HOSTED.md`); the laptop app doesn't, so a spend limit at the provider is the backstop (Unit 14). |
| **Stages** (rollout) | Releasing to your team first, then a few percent of customers, then more, then everyone, reading Monitor at each stage (Unit 13). |
| **STALE** | A case whose last run tested an older version of the agent. You changed something since, so run it again (GO_LIVE.md). |
| **Stateless** | A model call keeps nothing from the one before, so the app sends the chat again each time. Memory is code, not the model (Unit 2). In the course: “memory off”. |
| **Stop rule** | The number that makes you roll back, written down before anyone meets the new version (Unit 13). |
| **Streaming** | Sending a reply in pieces as it's written, so the first words arrive before the last. On the phone, Penny starts speaking on the first sentence (Unit 20). |
| **Structured output** | A model reply in a fixed shape, like JSON with named fields, that your code can read. Many model APIs can hold the reply to a schema; check it in code anyway (Unit 4). |
| **Success metric** | The one number you judge an agent by, written down before it starts. Penny's is problems fixed: no new message about it within 2 days (Unit 0). |
| **System prompt** | The instructions sent ahead of every chat: who the agent is, what it may do and how it should sound. Penny's is `agent/prompt.md` (Unit 1). In the course: “job description”. |
| **Temperature** | A setting some models take for how much the next-word guess varies. Others, like Penny's, refuse it. Either way the same question can get different answers (Unit 1). In the course: “the dice”. |
| **Terminal** | The window where you type commands: Terminal on a Mac, PowerShell on Windows. |
| **Test** | A check on code with no model in it, run by `uv run pytest`: the same result every time. Rules in code get tests; behaviour gets evals (Unit 6). |
| **Text-to-speech** | Turning a written reply into a voice. Speech-to-text is the other way, for what the caller says (Unit 20). |
| **Ticket** | A record of one problem for a person to pick up: who, what's wrong and what was tried. Penny's hand-off opens one on the Help desk (Unit 4). |
| **Timeout** | How long the code waits for another system before giving up. Time out fast, and hand the error back as data (Unit 19). |
| **Token** | The piece of text a model counts, roughly ¾ of a word. You pay per token, so tokens are cost (Unit 1). |
| **Tokens per turn** | How many tokens one customer message uses, on average. Times your model's price, it's the cost of a message (Unit 12). |
| **Tool** | Something the model can ask the code to do: search the help center, look up an order, start a return, hand off (Unit 4). |
| **Tool call** | A message from the model asking your code to run a tool, with its inputs. Your code runs it and sends back the result (Unit 4). |
| **Tool description** | The text that tells the model what a tool is for. It's a prompt too: with a vague one, the model picks the wrong tool, or none (Unit 4). |
| **Trace** | The record of one customer message and everything Penny did to answer it: every model call, tool call and result, in order. A conversation is several traces that share a conversation id (Unit 8). |
| **Twilio** | A phone service for programs: it answers Penny's phone number, passes each caller's words to the code and reads her replies back (Unit 20). |
| **UAT** | User acceptance testing: a person tries the agent in the browser and decides whether the answers are good ([UAT.md](UAT.md)). |
| **Unit test** | A small, fast check in code on one piece of the program, with no model: the same input gives the same answer every time. Penny's are in `tests/` (Unit 6). |
| **Uptime** | The share of time a site is up and answering. An uptime checker asks /health again and again and tells you when it stops answering (Unit 18). |
| **uv** | The tool that installs Python and this project's packages, and runs its commands (`uv run …`). |
| **Vector database** | A store built to search embeddings fast, for millions of chunks. Here a plain list is enough: 124 chunks take milliseconds, where a million would take about 8 seconds a search (Unit 21). |
| **Vector search** | Search by meaning instead of words: it compares embeddings, so "send it back" can find "return". Penny uses keyword search until you switch it (Unit 21). |
| **Version** | Which agent answered: every trace records it (v1, v2...), so Monitor can compare them (Unit 13). |
| **WARN / FAIL** | What `go_live.py` reports. A FAIL blocks the launch; a WARN is a risk you decide on, on purpose, and write down (Unit 14). |
| **Waterfall** | A trace drawn as bars, one per span, placed where each step started and as long as it took. Model calls take almost all the time (Unit 8). |
| **Webhook** | A web address another service calls when something happens. Twilio calls one for each turn of a phone call (Unit 20). |
| **`--workers`** | How many eval conversations run at once. Fewer is slower but gentler on rate limits. |
| **Workflow** | Fixed steps in code, the same every time, for a rule with one right answer, like a return. An agent picks its own next step; use a model only where judgement is needed (Unit 6). |
| **YAML** | A plain-text settings format: `name: value`, with lists as lines starting `- `. Spaces at the start of a line matter. `business.yaml` and the case files are YAML. |
| **Your work** | The box at the end of some Try its that checks what you did on the site, like a help page you added or a rule you set. Its button checks your work and earns a badge (Unit 3). |
| **Zero data retention** | A model provider's promise, often on request, to keep none of your inputs or replies once a call is done (Unit 23). |
| **Zero-shot** | Asking with the instructions alone, no worked examples. Two or three examples is few-shot (Unit 1). |

To edit any of these files, open them in any text editor (TextEdit in plain-text mode, Notepad, VS Code). Nothing here needs a special program.
