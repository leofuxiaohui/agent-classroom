---
title: How does RAG work for a support agent?
seo_title: RAG for a support agent
crumb: Knowledge
description: "RAG for a support agent: the code searches your private help articles, pastes the top few chunks into the request, and the model answers from them."
question: how does rag work for a customer support agent
tldr: RAG, retrieval-augmented generation, means your code searches your private help articles, cuts them into chunks and ranks the chunks against the question. It pastes the best few into the model's request. The model has never read your articles, so without that step it guesses. Keyword search misses synonyms, so we fix gaps by writing customers' words into the article and add search by meaning only if that isn't enough.
dek: Your code searches the help articles and pastes the best few chunks into the request, so the model answers from text it never learned. Keyword search found the right article for only 3 of 8 questions asked in other words.
kickers: ["01 / The idea", "02 / Cut and score", "03 / Where it misses", "04 / A real agent's misses", "05 / The fix", "06 / Search as a tool", "07 / Your own check"]
hero:
  file: rag-for-a-support-agent-hero.html
  text: "A happy dog trots away from a bookshelf carrying a gold book in its mouth."
date: 2026-12-06
updated: 2026-12-15
keywords: [rag for customer support, retrieval augmented generation, why rag search misses, bm25 vs embeddings, top-k chunks]
about: Retrieval-augmented generation for a support chatbot
unit: knowledge
lesson: unread
try: Ask a real model about the kettle's blinking light with no article, then follow a question through cut, words, score and send, and fix a missed search.
faq:
  - q: What does RAG mean in simple terms?
    a: "Retrieval-augmented generation: your code finds text that answers the question, then adds it to the request before the model writes the reply. Nothing about the model itself changes."
  - q: Why did my chatbot's search miss the right article?
    a: Most often the customer's words are not the article's words, so a keyword search never connects them. Other causes are a chunk that never names the product and a correct chunk ranked below the cut-off.
  - q: Should a support bot use keyword search or embeddings?
    a: Many guides recommend both together. In the course's own retrieval set, keywords found the right article in the top 3 for 15 of 20 questions and hybrid for 20 of 20, but Penny's chat cases could not tell them apart.
  - q: How do I stop a chatbot making things up about my products?
    a: Put the real article in the request, and when the search finds nothing, have the tool tell the model to say so and offer a person.
sources:
  - title: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks
    by: Lewis et al.
    url: https://arxiv.org/abs/2005.11401
    archive: https://web.archive.org/web/20261208153658/https://arxiv.org/abs/2005.11401
    note: "The paper that named RAG: pair a pretrained model with a searchable index of outside text. It used a vector index of Wikipedia. Penny uses plain keyword ranking over a small help center, and the course shows where it misses."
  - title: Contextual retrieval
    by: Anthropic
    url: https://www.anthropic.com/research/contextual-retrieval
    archive: https://web.archive.org/web/20261208043425/https://www.anthropic.com/research/contextual-retrieval
    note: "Shows that chunks lose context, that BM25 handles exact terms well, and that combining it with embeddings beats embeddings alone. For a small store, Penny departs on the default: keywords stay on, and a miss is fixed first in the article's wording."
cards:
  - n: "3"
    text: chunks one working agent sends the model with each question
  - n: 15 of 20
    text: questions where keywords ranked the right article in the top 3
  - n: 3 of 8
    text: reworded questions keyword search got right, against 8 of 8 adding meaning search
plays:
  misses:
    kind: lesson
    unit: knowledge
    lesson: misses
    sel: "#ms-out"
    still: knowledge-misses
    do: "Pick a question and see where the chunk you'd want ranks. Then add Riley's words to it."
    foot: "The lesson's own Try it. No sign-up, and nothing here calls a model."
figures:
  fed:
    kind: compare
    title: The same kettle question, without and with the article
    left:
      head: A, the question alone
      tone: bad
      items:
        - The model has never read the store's articles
        - It answers from kettles in general and sounds sure
    right:
      head: B, the top 3 chunks pasted in
      tone: good
      items:
        - The request carries the store's own answer
        - The model writes the reply from it
    caption: Same model both times. Only the request changed.
  other:
    kind: bars
    title: Questions asked in other words, right article in the top 3
    max: 8
    rows:
      - {label: Keywords, value: 3, show: 3 of 8}
      - {label: Hybrid, value: 8, show: 8 of 8}
    caption: For questions in the article's own words, all three modes got 9 of 9.
    source: "Measured on Penny · benchmarks/LOG.md, <i>2026-11-30</i>"
  bm25:
    kind: code
    file: agent/knowledge.py
    def: Index
    start: "def search(self"
    end: "return scored[:k]"
    title: "BM25 in a few lines: a chunk scores by the question's words it shares"
    caption: "`idf` makes a word few chunks use outweigh a common one, and `norm` stops a long chunk winning on length alone. Nothing here knows what a word means."
---
A customer writes in: her kettle light is blinking red. The answer sits in the store's help article, and the store's articles are private. A model has never read them.

So how does a service agent answer from text the model never saw? And why does its search sometimes miss the right article?

Ask a real model the kettle question with no article in the request, and it guesses, sounding sure. Paste in the three pieces (chunks) of the store's articles that best match the question, and it answers from the store's own words. The search has gaps too: on an AI service agent we measured, keyword search found the right article in the top 3 for only 3 of 8 questions asked in words the article doesn't use.

In RAG the model writes the reply, and the search decides what it gets to read.

## What does RAG mean, simply?

**RAG stands for retrieval-augmented generation:** your code finds the article that answers the question and puts it in the request, and the model writes the reply from it. The idea comes from a 2020 paper, [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401), which paired a model with a searchable index of outside text. The model is unchanged and does not browse. Your code runs the search.

Without it, a model asked about the red light has no article in the request, so it answers from kettles in general. Paste the store's real answer in, and the same model writes from it.

[fig: fed]

## How does the search find the right chunk?

**It cuts each article into chunks, scores them against the question by shared words, and sends the best few.** A whole article is mostly off topic for any one question, and a longer request costs more. A simple setup splits each article at its headings and ranks the pieces with BM25, a classic keyword score that favors chunks sharing rare words with the question. The other route is embeddings (lists of numbers that capture what a text means, so "send it back" can land near "return"), kept in a vector database.

Each chunk is read alone. A section that says "it's covered for 2 years" and never names the product is useless once it is cut out. Anthropic's [contextual retrieval piece](https://www.anthropic.com/research/contextual-retrieval) makes the same point and prepends context to every chunk by machine. The cheap fix is to write the product name into each answer.

How many chunks should you send? A few. If you send three and the answer ranks fourth, the model never sees it, and every extra chunk makes each request longer. In its own tests, Anthropic's piece found the top 20 worked better than the top 10 or 5. A small help center can pass with fewer: the agent below sends 3. Measure on your own questions.

The same piece says a knowledge base under 200,000 tokens, about 500 pages, can skip RAG and go whole into the prompt, though a real help center outgrows that.

## Why does the search miss my question?

**Because customers use other words.** Keyword search matches the words in the question, so a question in other words misses. "Send it back" shares no word with a section headed Returns, and "my pan went rusty" may never reach the one on rust spots. Anthropic's contextual retrieval piece recommends combining keywords with embeddings for this reason.

## How often does keyword search miss on a real agent?

**Penny**, an open-source AI service agent whose code and test runs are public, finds help articles with keyword search alone, and it missed 5 of 8 questions asked in other words. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Her `agent/knowledge.py` splits articles at each `##` heading (`_chunks`), and an `Index` class ranks the chunks with BM25, with no embeddings and no vector database.

[fig: bm25]

The articles in `data/articles/` come to 124 chunks, about 33,000 characters, and `search_help_center()` in `agent/tools.py` sends the top `k=3`. The [Chunks & top-k lesson](/learn/knowledge#chunks) steps through Cut, Words, Score and Send for any question. The free [RAG simulator](/tools/rag) runs the whole loop on her articles: change the chunk size, the search or top-k, and watch which chunks reach the model and how the answer changes.

On 2026-12-06 we ran her search code with two questions. "my pan went rusty" returned the store credit overview, the cast iron section on cracks and warping, and the product safety section on smoke, but not the cast iron section on rust spots. "send it back" returned the damaged-items and dinnerware sections, but not the returns article. Product search tells the same story. Sam, shopping for a gift, typed "gift for someone who loves coffee" and missed the mugs until their description said "for coffee or tea".

The measured version is in our benchmark log (`benchmarks/LOG.md`), 2026-11-30. On a 20-question retrieval set, keywords put the right article in the top 3 for 15, and hybrid (keywords plus embeddings) and vectors (embeddings alone) for 20. For questions in the article's own words, all three got 9 of 9. For questions in other words, keywords got 3 of 8 and hybrid 8 of 8.

[fig: other]

> [!pull] A search that matches words can't find what the customer says in other ones.

## How do you fix a missed search?

**Put the customers' own words in the article.** In the rusty-pan test above, Penny missed the cast iron rust section for "my pan went rusty". A line in their words costs nothing to run and works on the next search, because the index rebuilds when an article changes. A search by meaning would also fix it, but it is a second system to keep up, so for a small store the course starts cheaper.

In the [Keyword misses lesson](/learn/knowledge#misses), which you can play below, you pick a question, see where the chunk you want ranks, then add the customer's words to it. The lesson's check has two tempting wrong options: move the rust section to the top (position doesn't matter) or tell the model to look harder (the search ranks first).

[play: misses]

Hybrid did score higher on the retrieval set, but Penny's chat cases, which grade the whole reply, could not tell the modes apart. Across the 22 chat cases that existed then (the suite has 26 now), 65 of 66 runs passed with keywords and 66 of 66 with vectors, in the same log entry. One reason is that Penny writes the query herself, and in all 20 runs of the damaged-item case she added the article's own words to it.

> [!more] How we tested
> The retrieval figures come from 20 labeled questions (`SET` in `workshop/meaning.py`). Each is scored at recall@3: is the right article among the top 3 chunks? The chat figures are Penny's 22 cases, each run 3 times on gpt-6-luna with the search switch set to keywords, hybrid and vectors. A run passes if it meets its case's own checks. The two-question rusty-pan test above was a separate run of the search code. Three runs a case can't show a small gap. To rerun a mode: `uv run python benchmarks/penny.py --models gpt-6-luna --set search=hybrid --label hybrid`. Hybrid and vectors need `uv sync --extra vectors`.

## Does the model decide when to search?

**In Penny, yes.** She has search as a tool, so the model writes the query and the code runs it. A "hi there" costs no search, and a long, rambling kettle message becomes a short query in the model's own words. The [Search as a tool lesson](/learn/knowledge#tool) shows this on the Traces page.

The result can tell the model what to do. With no match, the tool returns "Nothing in the help center matched. Say so; don't guess." So if Riley, a customer whose kettle is on its way, asks whether Copper Pot does engraving and nothing matches, Penny says she cannot find it and offers a person.

With the knowledge switched off she could not answer the kettle light, the shipping threshold or whether seasoning smoke is normal; the [guide to building an AI support agent](/blog/how-to-build-an-ai-support-agent) has the early run that showed it. [Unit 4's post on how agent tools work](/blog/how-ai-agent-tools-work) covers that tool call.

## What should you check in your own search?

**Keep a small set of real questions in your customers' words, and check which article each one finds.** Only those show whether keyword search, which matches the words in the question, is enough. The last column is Penny, our service agent. For the unit before this one, see [how AI agents remember a conversation](/blog/how-ai-agents-remember-a-conversation).

| Ask this | How to check | What Penny showed |
|---|---|---|
| Does the right chunk (a piece of an article) reach the model? | Ask 20 real questions, note which rank in the top 3 | Keywords found 15 of 20 |
| Is a miss a wording gap? | Add the customer's words to the chunk and ask again | The Keyword misses lesson shows the rank before and after |
| Does it say so when nothing matches? | Ask something the store doesn't cover | "Say so; don't guess," then a person |
| Can you see what Penny used? | Read the sources under the reply | Her articles show under each answer |

> [!pull] Start with keywords, and let your own misses tell you when that's not enough.
