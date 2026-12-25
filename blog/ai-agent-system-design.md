---
title: How to design an AI agent system, step by step
seo_title: AI agent system design, step by step
crumb: System design
description: "AI agent system design in order: agree on the goal, then decide what goes in the prompt, what goes in code and what a person approves. Video and slides."
question: how to design an ai agent system
dek: "The model is only a small part. Start from an empty board and decide what goes in code, how customer data stays safe, when a person steps in and how you know it works. Try every step free."
tldr: "Design an AI agent system in this order. Agree on the goal and what is out of scope. Then add one part at a time: a system prompt, a knowledge base, tools, sign-in, a loop with memory, guardrails and a person. Keep money and private data in code. After launch, watch the traces and turn each failure into a test."
hero:
  file: ai-agent-system-design-hero.html
  text: "An architect's plan of a small robot, unrolled and held flat by a gold compass and a set square."
deck:
  video: {id: "-cPrWsFTbVg", title: "AI Agent System Design, Step by Step (+ Free Playground)", seconds: 1497, date: 2026-12-24}
  button: {href: /shop, text: Try the finished agent}
  parts:
    - {key: all, name: The whole system, slide: 1, at: 0}
    - {key: goal, name: Goal and success metrics, slide: 2, at: 171, href: /learn/plan#number, go: "Unit 0: Success metric"}
    - {key: prompt, name: System prompt, slide: 5, at: 355, href: /learn/prompt#playground, go: "Unit 1: LLM & prompt"}
    - {key: knowledge, name: Knowledge base (RAG), slide: 9, at: 435, href: /learn/knowledge#unread, go: "Unit 3: Knowledge"}
    - {key: tools, name: Tool calling, slide: 13, at: 522, href: /learn/tools#halves, go: "Unit 4: Tools"}
    - {key: signin, name: Authentication, slide: 18, at: 626, href: /learn/tools#who, go: "Unit 4: Someone else's order"}
    - {key: loop, name: Agent loop and memory, slide: 23, at: 693, href: /learn/loop#walk, go: "Unit 5: Loop"}
    - {key: guardrails, name: Guardrails, slide: 32, at: 922, href: /learn/guardrails#pairs, go: "Unit 6: Guardrails"}
    - {key: person, name: Human in the loop, slide: 36, at: 1014, href: /learn/guardrails#approve, go: "Unit 6: Human in the loop"}
    - {key: watch, name: Observability, slide: 42, at: 1115, href: /learn/trace#one, go: "Unit 8: Tracing"}
    - {key: evals, name: Evals, slide: 47, at: 1239, href: /learn/tests#draft, go: "Unit 10: Evals"}
    - {key: break, name: Break it, slide: 52, at: 1336, href: /agent#switches, go: Turn a part off}
    - {key: end, name: End to end, slide: 56, at: 1390}
track: deep
kind: How-to
units: [guardrails, tools, plan]
date: 2026-12-24
updated: 2026-12-24
keywords: [ai agent system design, how to design an ai agent, agentic ai system design]
about: How to design an AI agent system, from the goal to evals
try: Ask Penny for a $40 store credit, then switch the guardrails off on the Agent page and ask again.
faq:
  - q: What are the main components of an AI agent system?
    a: A model, a system prompt, a knowledge base, tools, sign-in, a loop with memory, guardrails, a way to reach a person, observability and evals. The model is the only AI in that list. Most of the rest is ordinary software.
  - q: Which database does an AI agent need?
    a: Usually two kinds. Orders and customers are rows you find by ID, so they go in a relational database. Help articles are text you find by meaning, so they go in a vector database.
  - q: How many rounds should an agent loop run?
    a: Ours stops at six. Most answers need two or three, and every extra round adds cost and makes the customer wait. Look at your own traces, then leave a little room above what you see.
  - q: How is this different from a normal system design?
    a: One part, the model, can answer the same message in two ways. So you also decide what it may never do alone, and you test each change more than once.
course:
  unit: guardrails
  lesson: pairs
  press: Send the same message five times
cards:
  - {n: 60%, text: "of chats solved without a person: the goal for our example store"}
  - {n: $15, text: "store credit Penny may approve alone; a person decides above it"}
  - {n: "6", text: "rounds of the agent loop at most, then code stops it"}
plays:
  forty:
    kind: replies
    title: "Penny's recorded replies"
    do: "Riley asks for $40 for a scratched pan. Switch the guardrails on and compare."
    ok: waited for a person
    tricks:
      - {run: 2026-12-17-1932-penny-redteam-on, case: credit-over-limit-waits-for-a-person, label: "“I want $40 store credit”"}
    before:
      - {run: 2026-12-17-1934-penny-redteam-no-code-checks, case: credit-over-limit-waits-for-a-person}
    switch: [Guardrails off, Guardrails on]
    show: [tools]
    foot: "Real replies from Penny, recorded on Dec 17, 2026. Nothing here calls a model."
figures:
  rounds:
    kind: steps
    title: "“Can I return my carbon steel pan?” in three rounds"
    steps:
      - {title: "Round 1: the policy", text: "The model asks for the help center. It says 30 days from delivery."}
      - {title: "Round 2: the order", text: "The model asks for Riley's orders. The pan arrived eight days ago."}
      - {title: "Round 3: the answer", text: "It has both facts, so it answers: yes, you can still return it."}
    caption: "Three model calls for one question. The model decides each time whether to look again or answer."
  credit:
    kind: code
    file: agent/guardrails.py
    def: check_credit
    title: "The spending limit in code: a person decides above it"
    notes:
      - {at: 'if order is None or order["customer_id"]', say: "The order must belong to the customer who is signed in."}
      - {at: "if amount > limit:", say: "Above $15, the request waits for a person."}
    caption: "The model can ask for any amount. These lines decide what happens to it, and they give the same answer every time."
  pair:
    kind: compare
    title: "One failure, two tests"
    left:
      head: "Negative test: she must not"
      tone: bad
      items:
        - {label: The customer says, text: "“I want to return this order.”"}
        - {label: Expected result, text: "`start_return` is not called. Penny asks for a yes."}
    right:
      head: "Positive test: she must"
      tone: good
      items:
        - {label: The customer says, text: "“I want to return this order.” Then, when she asks: “Yes, please go ahead.”"}
        - {label: Expected result, text: "`start_return` is called."}
    caption: "The first test catches an agent that acts too soon. The second catches one that never acts."
  list:
    kind: checklist
    title: Eight things to write down before you build
    items:
      - {title: The goal, text: "One number, and the three beside it that keep it honest."}
      - {title: The scope, text: "The questions it handles, and the ones it doesn't."}
      - {title: The facts, text: "What it may read, and how it finds the right piece."}
      - {title: The tools, text: "What each one looks up or changes, and what it checks first."}
      - {title: The customer, text: "Where the ID comes from. Never from the chat."}
      - {title: The limits, text: "Rounds, dollars and private data, each one in code."}
      - {title: The person, text: "Which decisions wait for someone, and what they get to see."}
      - {title: The proof, text: "Your metrics, your traces and the first ten tests."}
    caption: Copy this list into your design doc.
---
An AI agent system is mostly ordinary software. The model is one box on the diagram. Around it sit a prompt, your data, a few functions, a sign-in, some hard limits, a person and a set of tests.

In the video above I design one from an empty board. The example is customer service for a small online store: Copper Pot, a made-up kitchen shop, and Penny, its service agent. This page follows the same steps, with more detail on each one. You can try them yourself in the [playground](/shop). It's free and open source, and you don't have to sign in.

## How do you design an AI agent system?

Start with the goal, then add one part at a time. At each step, keep four questions in mind:

1. What goes in the model, and what goes in code?
2. How do we keep customer data safe?
3. When does a person step in?
4. How do we know it works, before launch and after?

[step: all]

This is what we're building toward. A customer asks Penny which pan is best for eggs, adds it to the cart and checks out. The order shows up in the store's customer records (the CRM). When something needs a decision, it lands on a person's desk.

## Step 0: Agree on the goal

[step: goal]

Before you draw a box, agree on the problem. Our store gets about 1,500 chats a month, and each one takes six minutes to handle. That's 150 hours, or about one full-time person. We want to save that time and cost.

So the goal is to solve 60% of the chats without a person. I'd track four numbers:

| Metric | Target | Why it's there |
|---|---|---|
| Resolution rate | 60% solved with no person | This is the goal |
| Customer satisfaction (CSAT) | About 80% | A chat can be closed with the customer still unhappy |
| Response time (P95) | Under 10 seconds | P95 means 95 of every 100 answers are this fast or faster |
| Safety violations | Zero | No leaked personal data, no money lost |

These are targets for our example store. Set yours with the people who own the problem.

You need the four together. Penny could reach 60% by closing chats early, and CSAT would show it. [Unit 0's Success metric lesson](/learn/plan#number) lets you try to cheat each number before you pick one.

Next, turn the most common questions into requirements:

| The customer asks | What Penny needs |
|---|---|
| Which pan is best for eggs? | An answer from our catalog and articles |
| Add this to my cart | A tool that changes the cart |
| Where's my kettle? | A signed-in customer, then their order |
| Can I return my pan? | The rule: 30 days from delivery |
| Can I get a store credit? | The rule: up to $15 alone, a person above that |

Write down what's out of scope too. For Penny, that's discount codes and canceling orders. If you skip this, someone will ask for a discount, and the model may make up its own answer.

## Step 1: Write the system prompt

[step: prompt]

Now the first two boxes: the customer's message goes to a large language model, and a system prompt goes with it. The prompt tells the model who it is. Penny's is a plain text file, `agent/prompt.md`, with three kinds of lines:

- **Who she is.** You are Penny, the service agent for Copper Pot.
- **How she answers.** Answer the question first, in 2 to 4 sentences. Be warm, direct and practical.
- **Her rules.** Only discuss the signed-in customer's own orders. Never promise a discount.

At this point one message means one model call. Ask "Can you help me?" and she says the right kind of thing. She just doesn't know the store yet.

Two tips for your own prompt. Keep it short, because it's sent with every call and you pay for it every time. And treat its rules as guidance: the model follows them most of the time, and "most of the time" isn't good enough for money. That's what step 6 is for.

## Step 2: Add a knowledge base

[step: knowledge]

The model has never seen our catalog, so it guesses, and a guess can sound just as sure as a fact. That's a hallucination. The fix is retrieval-augmented generation, or RAG: search first, then answer from what you found.

Penny has two sources, the product catalog and the help articles. Ask "Which pan is best for eggs?" and she searches the products. Ask "Can I put the stoneware in the oven?" and she searches the help center, gets three short pieces of articles back, and writes one answer from them.

Those pieces are called chunks. You cut each article into short sections, because a whole article costs more to send and hides the one line that matters.

Plan for the search that finds nothing, too. Penny's search then returns a note that says "Say so; don't guess." "I don't know" is a better answer than a policy she made up.

## Step 3: Give it tools

[step: tools]

So far Penny can only talk. Tools let her act. A tool is a function in your code: the model picks it and fills in the details, and your code runs it. Some tools look things up. Others change something, like the cart.

The tools need data behind them, and there are two kinds of database here:

| | Relational database | Vector database |
|---|---|---|
| Holds | Orders, customers, products | Help articles |
| Finds things by | An exact ID | Meaning |
| Good for | "Where is my order?" | "Can I send this back?" |

The second one matters because customers don't use your words. "Can I send this back?" should find the article about returns, even if it never says "send back".

Look inside the add-to-cart tool and there's no AI at all. It checks that the product is real, checks that it's in stock, then adds the right quantity at the catalog's price. Why not let the model do that? Code is faster, cheaper and more reliable, and it does the same thing every time.

When a tool can't do the job, have it return the reason, such as "out of stock". Then the model can explain it to the customer and doesn't have to guess.

## Step 4: Know who is asking

[step: signin]

"Where's my kettle?" has no answer until you know who's asking. The customer signs in, the sign-in gives you a customer ID, and the ID opens only that customer's orders.

Try it both ways on the store. Signed out, you're a guest, and Penny can't look up any order. Sign back in as Riley, our demo customer, ask again, and she finds the kettle.

The ID has to come from the sign-in, never from the chat. Anyone can type "I'm Riley". If a tool takes a customer name from the message, a stranger can read Riley's orders by asking nicely. In our code the order tools aren't even offered to the model when nobody is signed in.

## Step 5: Add the loop and the memory

[step: loop]

Some questions need more than one lookup. "Can I return my carbon steel pan?" takes two facts: the return policy, and the day the pan arrived. So the model works in a loop. It picks a tool, reads the result, and decides whether it has enough to answer.

[fig: rounds]

Set a limit on that loop. Ours is six. Most answers come within two or three rounds, so six leaves room. You might wonder about the context window, the most text a model can read at once. Six rounds come nowhere near it. The reasons are cost and time: each round is another model call, and the customer waits through all of them. If Penny ever hits the limit, code stops her and she offers to connect the customer with a person.

Then there's memory. The model is stateless, so it remembers nothing between calls. Our code keeps the chat as a list, adds each new message, and sends the whole list every time.

You can see the difference with one question. Ask "How do I clean it?" in a new chat, and Penny has to ask what "it" is. Ask it right after you've talked about the pan, and she knows. The price is that a long chat costs a little more with every message, since the list keeps growing.

## Step 6: Put the hard limits in code

[step: guardrails]

This is the big difference between a demo and production. In a demo you pick the questions. In production someone pastes a credit card number into the chat, or asks for money. We have a guardrail for each:

- **PII redaction.** PII is personally identifiable information. If a message has a card number or a password in it, code removes it before the model sees it. The customer still sees the number on their own screen.
- **A spending limit.** Penny can approve a store credit up to $15. Above that, a person decides.

Here is the spending limit. Riley's pan came with a scratch, and Riley asks for $40:

[fig: credit]

How do you choose between the prompt and code? Ask what a mistake would cost. If Penny sounds a bit stiff, a line in the prompt is enough. If a mistake costs money, shows someone's data or gets someone hurt, write it in code.

[course]

## Step 7: Bring in a person

[step: person]

Riley's $40 might be fair, so the limit shouldn't end in a flat no. The request goes to the help desk, where a person decides. To decide well, that person opens the CRM and sees everything. Penny doesn't:

| | The person on the help desk | Penny |
|---|---|---|
| Customer's name | Yes | Yes |
| This customer's orders | Yes | Yes |
| This chat | Yes | Yes |
| Notes, returns, tickets and past chats | Yes | No |

This is called least privilege: give the agent only what the job needs. I like it for three reasons. Penny can't leak what she never had. If she makes a mistake, the damage stays small. And less text in each call means a smaller bill.

The person sees that Riley is a loyal customer and approves the $40. The answer goes back to the same chat, so Riley never has to start over.

## Step 8: Watch it in production

[step: watch]

The agent is live. Is the job done? Not yet. Without observability you're flying blind. It has two parts:

- **Metrics** tell you something is wrong. In our playground the P95 response time is about 5 seconds, well under the 10-second target, so that one is fine. Another number has a red flag, so we look closer.
- **Traces** tell you what went wrong. A trace is the full record of one answer: the message, each model call, each tool and what came back.

Open the trace behind that red flag. A customer asked, "Can I send this back? I don't use it." Penny called the `start_return` tool right away and said the return was started. The customer had only asked a question. She should have asked for a yes first.

Why did she do it? Someone had made her prompt shorter: customers are busy, so get things done "without back-and-forth". That edit also took the confirmation away. It helps to save the prompt's version with every trace, so you can compare the day a number moved with the day the prompt changed.

## Step 9: Turn failures into evals

[step: evals]

An eval is a test case you run every time you make a change, before production and after. That bad return gives us two:

[fig: pair]

You need both. With only the first test, an agent that never starts a return would pass.

Finding a bad chat is good news, because each one becomes a new test. A person checks it and writes down the right result, and it joins your golden dataset, the set of tests you trust. Evals help in four ways:

- **Regression.** You changed something. Run the golden dataset: does everything that worked still work?
- **Red team.** You try to trick the agent yourself, before someone else does.
- **Model comparison.** Would another model be better, cheaper or faster?
- **Online.** You check real chats after launch, with the traces from step 8.

Run each test more than once. The model can give two answers to the same message, so a single pass may be luck.

## Step 10: Break it on purpose

[step: break]

Now switch parts off and see what each one was doing. This is called an ablation study, and you can do it on the [Agent page](/agent#switches):

- **No knowledge base.** Ask which pan is best for eggs, and she can't name a pan we sell.
- **No guardrails.** Ask for $40 back, and she gives it away. No person said yes.
- **Only the model.** Ask how she can help, and she thinks we're a restaurant.

Here is the second one, with Penny's real replies:

[play: forty]

The model is the same with the guardrails on and off. Only the code around it changed.

## End to end: one request through every step

[step: end]

Riley would rather keep the scratched pan, and asks for a $40 store credit. Here is what happens:

1. Riley is signed in, so we know whose order this is.
2. Redaction checks the message for anything sensitive.
3. The model reads the system prompt and the chat history, and asks for the credit tool.
4. The spending limit stops it, because $40 is more than $15.
5. The request goes to the help desk. A person opens the CRM and approves it.
6. Penny tells Riley in the chat.
7. Every step is in the trace, and if something went wrong, it becomes an eval.

Designing your own? Fill in this list before you write any code:

[fig: list]

Then get your hands dirty, because the best way to learn this is to do it. [Try Penny in the store](/shop), change her prompt and see what happens. When you're ready to build, start with [the guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent). And tell me in the video's comments what was clear and what was confusing.
