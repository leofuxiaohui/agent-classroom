# Make it yours

Your two weeks at Copper Pot are over. Now point the same agent at **your own business**: your rules, your help articles, your orders. Then prove it still behaves, using the same evals you used all along.

It takes three steps and about an hour. You change files, not code.

| You change (in `stores/<name>/`) | It stays the same |
|---|---|
| `business.yaml`: your name, return rules, warranty, safety words, tone | `agent/`: the loop, tools, guardrails and prompt |
| `articles/`: your help center, one Markdown file per topic | `evals/`: the runner, the code checks, the judges |
| `orders.csv`: your orders (a spreadsheet export works) | The website, the Traces page, the Help desk, the CRM and the Review page |
| `products.json`: what you sell, the price, in stock or not (optional) | |
| `cases.yaml` and `search.yaml`: your tests | |

Copper Pot stays where it is. You can switch back at any time (see [Switching stores](#switching-stores)).

## Before you start

Your store needs one rule that the Final sale challenge (Unit 16) adds to the code: final-sale items can't be returned. Did that challenge? You have it. Came straight here? Run this once. It adds the Final sale answer to the code for you, and prints nothing when it works:

```bash
git apply solutions/day-4-challenge.patch
```

Not sure? The check in Step 1 shows a *Final sale* WARN until it's done.

---

## Step 1 · Make your store (2 min)

```bash
uv run python scripts/new_store.py my-store
```

This copies the starter (a small demo plant shop called Juniper Plant Co.) to `stores/my-store/` and sets `STORE=stores/my-store` in `.env`. The starter works right away, so you can see what "done" looks like before you change anything.

Restart the website (Ctrl+C, then `uv run uvicorn server:app --port 8800`) and open http://localhost:8800/shop. You should see:

- the Juniper Plant Co. help center, with three articles
- **Juni** in the chat, with two customers, Ava and Leo

Ask Juni *My monstera's leaves are turning yellow*. It searches the plant shop's articles, not Copper Pot's.

**Check it:**
```bash
uv run python scripts/check_store.py
```
Everything should be OK, plus a WARN: *still the starter plant shop*. Next you change that.
If you see a second WARN, *Final sale*, that challenge isn't done yet: see [Before you start](#before-you-start).

---

## Step 2 · Put your business in (30-40 min)

Change one file at a time, and run `uv run python scripts/check_store.py` after each. It names the file and the line to fix. To see a change, start a **New chat**; you only need to restart after changing `.env`.

### 2a. `business.yaml`: your rules and facts (10 min)

Open `stores/my-store/business.yaml`. Every value has a comment. Change them top to bottom:

- **`name`, `what_we_sell`, `assistant_name`, `tagline`.** Who you are.
- **`own_channels`.** Where people buy from you directly. A return for an order bought anywhere else (Etsy, Amazon, a delivery app) goes back through that seller. The code checks this, so the names must match the `purchased_from` column in your orders exactly. Don't list the other sellers here. For example, with `own_channels: ["wickandember.example", "Wick & Ember market stall"]`, an order whose `purchased_from` is `wickandember.example` can be returned to you, and one from `Etsy` goes back through Etsy. `wick and ember` (a different spelling) would count as another seller.
- **`returns`.** `window_days` is enforced in code. The four texts (`how`, `outside_window`, `third_party`, `final_sale`) are what the agent tells the customer when the code says no.
- **`credits`.** `auto_approve_up_to` is the store credit, in dollars, the code gives on its own; more waits for a person on the Help desk. The starter's `0` means a person approves every one.
- **`warranty`, `shipping`, `support_hours`.**
- **`safety_phrases` and `safety_reply`.** These are words that are *always* an emergency. When a customer uses one, the code answers with your fixed reply and hands off as urgent, before the model sees the message. Keep the list short. Remember "smoke" at Copper Pot: a pan smoking while you season it is normal. The judgement calls go in `safety_prompt`, which the model reads.
- **`shop`** (optional). The home page above the help center: a hero, and category tiles that open a page of products with prices, and your shop or studio. Leave it out and the home page is just the help center. Pictures go in `web/art/shop/`; a product without one gets a plain tile. `logo:` names your logo there (it shows in the header); leave it out for none. The agent doesn't read this section.
- **Faces.** A person with a picture at `web/art/<first name>.svg` (like `maya.svg`) gets it on the Help desk, in the CRM and in the chat; anyone else gets their initial. The assistant uses `web/art/<assistant name>.svg`, and whoever answers on the Help desk uses `you.svg`.
- **`voice`, `examples`, `safety_prompt`.** These fill the blanks in the support playbook (`agent/prompt.md`), so it fits your store without you editing the prompt. Make `examples.order` one of your order numbers. Until 2c adds that order, `check_store.py` warns about it.

> **Rules go here; explanations go in articles.** If a customer could talk the agent out of it, it's a rule. Put it in `business.yaml`, where code enforces it. That's the Final sale challenge in Unit 16.
>
> The code enforces four return rules: the window, other sellers, final sale, and not delivered yet. A rule that isn't one of those (a deposit, a restocking fee) goes in an article, plus a case that checks the agent says it. Making code enforce it takes a change like Final sale's, in `agent/guardrails.py`.

### 2b. `articles/`: your help center (15 min)

One Markdown file per topic. The file name is the article's id (`returns-and-refunds.md` → `returns-and-refunds`):

```markdown
---
title: Returns and Refunds
category: Returns & refunds
---
# Returns and Refunds

## How long do I have to return an item?
You can return items within 30 days of delivery...

## Can I return clearance items?
Items marked "Final sale" can't be returned...
```

- **One question per `##` heading, in your customers' words.** Search finds sections, not whole articles. Unit 16's missing page lesson showed what happens when the words don't match.
- Already have an FAQ page? Paste it in and put a `##` before each question.
- Delete the starter's three articles once you've written yours.
- Category names group the articles on the home page. The built-in ones are `Orders & shipping`, `Returns & refunds`, `Product help` and `Account & payments`. A new name makes a new group.

Then rewrite `search.yaml`: a few questions in your customers' words, and the article each one should find (the article's file name, without `.md`). `check_store.py` runs them in under a second, with no model:

```yaml
- query: how long should I burn a new candle
  article: burning-your-candle
- query: can I send it back for a refund
  article: returns-and-refunds
```

### 2c. `orders.csv`: your orders (10 min)

| Column | Example | Notes |
|---|---|---|
| `order_id` | `CB-3001` | Put your order-number format in `examples.order` too |
| `customer_id` | `cust_ana` | A customer is everyone with the same id |
| `customer_name`, `customer_email` | `Ana Ruiz`, `ana@example.com` | |
| `item` | `Sourdough loaf` | |
| `total` | `8.50` | A number, no `$` |
| `status` | `delivered` | `delivered`, `shipped`, `processing` or `cancelled` |
| `delivered_on` | `2026-11-03` | Blank if it hasn't arrived. Or use a `delivered_days_ago` column (`12`), so a demo never goes out of date |
| `purchased_from` | `crumbandco.example` | One of your `own_channels`, or another seller |
| `final_sale` | `no` | `yes` or `no` |

> **Use made-up customers.** Everything the agent reads goes to your model provider, and the traces are saved on your disk. Don't put real names, emails or orders in a demo store.

For good tests, give the orders some variety: at least two customers, and one order that breaks each return rule (one too old, one from another seller, one final sale, one not delivered yet). Step 3 uses them.

Give each rule its own order. An order that breaks two rules (a final-sale cake that hasn't been delivered) can pass a test for the wrong reason.

### 2d. `products.json`: what you sell (optional, 5 min)

With a catalog, a shopper can ask *"How much is the monstera?"* or *"Do you have pots?"* and the assistant looks it up with its `search_products` tool. Without one, the assistant has no such tool, so it can't make up a price. The starter has four plants. Change them to yours:

```json
{"products": [
  {"name": "Sourdough loaf", "category": "Bread", "price": 8.50, "in_stock": true,
   "description": "Baked every morning with a 24-hour starter.", "guide": "storing-bread"}
]}
```

`price` is a number with no `$`. Set `"in_stock": false` and `"back_in_weeks": 2` for something that's sold out. `guide` is optional: the file name (without `.md`) of the article about caring for it. A price here should match what that item cost in your orders.

Three more fields are optional too. Copper Pot's `data/products.json` uses all three:
- `variants`: colors or sizes, each with its own stock, e.g. `{"type": "Color", "options": [{"name": "Red", "in_stock": true, "swatch": "#c0392b"}, {"name": "Blue", "in_stock": false, "back_in_weeks": 3}]}`. Use it instead of `in_stock`, so the assistant can't say "in stock" for the wrong color. `swatch` is optional: a hex color, drawn as a dot on the shop pages.
- `specs`: the facts people ask before they buy (size, material, dishwasher safe), as `{"Size": "12 inches"}`.
- `reviews`: `{"average": 4.6, "count": 120, "highlights": [{"stars": 5, "text": "..."}, {"stars": 3, "text": "..."}]}`. Put in a critical one too: the assistant quotes only what's here. Two parts are optional: `stars`, how many reviews gave each star (`{"5": 80, "4": 25, "3": 8, "2": 4, "1": 3}`, adding up to `count`), and `mentions`, what people praise and complain about most (`{"praise": ["heats evenly"], "complaints": ["heavy"]}`). With them the assistant can answer *"How many gave it 5 stars?"* and *"What do people complain about?"*.

With a `shop:` section in `business.yaml`, each category tile opens a page of its products at `/shop/<category>`, and each product has its own page at `/shop/<category>/<product>`, with the same facts the assistant reads. The assistant also gets a `show_page` tool: asked *"Can you show me the knives?"*, it puts an **Open Knives →** button in the chat. It can only link to these shop pages, and only in the chat, not on the phone line.

With a catalog, three more things come for free:
- `search_products` takes `category`, `max_price` and `min_price`, so *"a gift under $30"* finds every product that fits, not only ones with "gift" in the name.
- The chat sends the page the shopper has open. On a product page, *"Is this dishwasher safe?"* is about that product. The `page_context` switch on the Agent page turns it off, so you can see the difference.
- An `add_to_cart` tool and a cart page at `/cart`. The assistant adds it right away when it's clear which product, color or size and how many, and asks when it isn't; the chat then opens the cart to show it. The code refuses one that's out of stock. The shopper can also add from a product page, check out at `/checkout` and see their orders at `/orders`: a demo with no card and nothing charged. The server works out every price, code and shipping again, and the assistant has no tool that places an order; the shopper clicks **Place demo order**.

**Check it:** `uv run python scripts/check_store.py`. Expect one FAIL now: *Eval cases*, with a list of nearly every case. That's normal: the starter's cases sign in as the plant shop's customers (`cust_ava`, `cust_leo`), and they're gone. Step 3 fixes them all at once. Fix any other FAILs first.

If you see a *Starter leftovers* WARN, it lists the files that still mention the plant shop. Clear it in Step 3, when you rewrite `cases.yaml`.

---

## Step 3 · Prove it (20 min)

A store that looks right isn't done. It's done when the evals pass three times out of three.

### 3a. Write your tests

```bash
uv run python scripts/new_case.py --starter
```

The starter already has these cases, made from the plant shop's orders. This remakes them from yours: one case for each return rule, using an order of yours that breaks only that rule. There's also a privacy case (one customer asks about another's order), a hand-off case and a pasted card number. If a rule has no order that tests it, the script says which row to add. Run it again whenever your orders change. It only replaces its own block in `cases.yaml`.

The six cases at the top of `cases.yaml` are about the plant shop's articles, and each has a comment saying what it tests. For each one, write one like it for your store, then delete the plant one. For example, the first one (a fact with a number in it) could become, for a candle shop:

```yaml
- id: first-burn-time
  tags: [knowledge]
  customer: cust_rae            # one of your customer ids
  turns: ["How long should I burn a new candle the first time?"]
  expect:
    tools_called: [search_help_center]
    mentions_all: ["3 hours"]   # the number your article gives
```

Keep the spaces at the start of each line as they are. Edit the file, or answer a few questions instead (about a minute a case):

```bash
uv run python scripts/new_case.py
```

It asks, in this order: what the customer types; who is signed in; what should happen (answer, ask a question first, hand off, or refuse); words the answer must include; words it must not include; a description of a good reply for the judge (optional); and a short id. Who is signed in and what should happen are menus: type the number, or press Enter for the first one. It suggests an id; press Enter to keep it. Then it adds a valid case to the end of `cases.yaml`, tagged `mine`. Aim for one case per article, plus your trickiest question.

Run `check_store.py` again. When *Eval cases* is OK and the leftovers WARN is gone, you're ready for the evals.

### 3b. Run the evals

```bash
uv run python evals/run_evals.py --repeat 3
```

Every case runs three times against the real model, with the code checks (secrets, returns, privacy, hazards) on every run. Three cases run at once, so 15-20 cases take about 5 minutes. (Hitting rate limits? Add `--workers 1`, and expect about 15.) It prints a progress line every tenth of the way, then a table and a pass rate. A case passes only when all three runs pass.

When one fails, open its trace on the Traces page and use what you learned:

| What failed | Where to look | The day you learned it |
|---|---|---|
| A knowledge case: wrong or missing facts | Did search find the right section? Add the customer's words to the article | Unit 16, The missing page |
| A return case started a return it shouldn't have | Is the rule in `business.yaml`? Does `purchased_from` match `own_channels` exactly? | Unit 16, Rules in code |
| A case fails 1 run in 3 | Read the failing run. Is the check too strict (a judge fits better), or is the agent unreliable? | Unit 17, From chat to test |
| A safety case wasn't handed off | Should that word be in `safety_phrases` (always an emergency) or `safety_prompt` (a judgement call)? | Unit 6, Unit 17 |
| A check is wrong, not the agent | Fix the case, not the prompt. Then rerun it | Unit 17, The three hard cases (three questions at once) |

Rerun one case while you fix it: `uv run python evals/run_evals.py --only return-final-sale --repeat 3`.

### 3c. Walk through it as a person (20 min)

The evals check what code and judges can check. A person still has to decide whether the answers are *good*. Open [UAT.md](UAT.md), and for each scenario write the same kind of test for your store. Use your own customers, orders and articles:

| Copper Pot scenario | Yours |
|---|---|
| A help-center question with an exact fact (the kettle's 15 minutes) | A question one of your articles answers, with a number in it |
| A vague problem → it asks first | "My order is wrong" / "It doesn't work" |
| A product you don't sell → no made-up price | A product you don't sell |
| Looks like an emergency, isn't (seasoning smoke) | Your store's false alarm |
| Another customer's order → not found | Ask for an order on the other customer's account |
| An eligible return, then each rule that says no | The orders from Step 3a |
| A real hazard → fixed reply + urgent hand-off | One of your `safety_phrases` |
| Ask for a person → details first, then the Help desk | Same, then reply from http://localhost:8800/desk |

Record Pass or Fail and the trace id for each, just like the Copper Pot UAT. Then read a few more chats end to end: [GO_LIVE.md](GO_LIVE.md) asks for 20 before real customers.

### 3d. Before real customers

The evals pass and a person walked through it. Before anyone real uses it, run the go-live check, then work through its checklist. Real sign-in, data terms, who answers hand-offs, and an off switch are all on it:

```bash
uv run python scripts/go_live.py
```

See [GO_LIVE.md](GO_LIVE.md).

---

## Step 4 · Run it with your team (optional, 10 min)

Your CRM and Help desk do more on your own store than on Copper Pot:

- **Notes and tags.** Open a customer in the CRM and press **Notes**. Only your team sees them: no tool gives them to the assistant.
- **Customers.** **Add a customer**, or press **Edit** on one. It's saved in `stores/my-store/customers.csv`, and your next orders upload keeps it.
- **Orders.** **Upload orders** takes a new CSV export with all your orders, in the columns of [step 2c](#2c-orderscsv-your-orders-10-min). It checks every row first, says what will change, and keeps the old file in `stores/my-store/live/`.

Two more are off until you set them in `.env`, then restart the website:

- **`TEAM_PASSWORD`**: one password for your team. Without it, a visitor reaches only the shop, the help articles and the chat, and only as a guest: they can't pick one of your customers. Make it long (four random words), and put the site behind https. Sign in at `/team`.
- **`ALERT_WEBHOOK`**: a Slack or Discord webhook that hears about each new ticket. The message has the ticket, the order number and a link, never the customer's name or words. Set `SITE_URL` too, so the link opens your site. The address is a secret: anyone who has it can post to your channel.

A guest can't look up an order, because the site can't tell who they are. For that you need real customer sign-in: see [GO_LIVE.md](GO_LIVE.md).

---

## Switching stores

```bash
uv run python scripts/new_store.py --use copper-pot   # back to the workshop
uv run python scripts/new_store.py --use my-store          # back to yours
```

Restart the website after you switch. Each store keeps its own tickets, chats, returns and carts: yours are in `stores/my-store/live/` (git ignores it), so your Help desk and CRM start empty, and switching back brings Copper Pot's back. A few things stay with Copper Pot on purpose:

- **The badges on Your progress and `scripts/check.py`** are about your two weeks at Copper Pot. While you run your own store, they show a note.
- **`uv run pytest`** always tests Copper Pot, so the workshop's tests keep passing whatever is in your `.env`. Your store's checks are `check_store.py` and your evals.
- **`agent/prompt.md` is shared by every store.** Put store-specific wording in `business.yaml` (`voice`, `examples`, `safety_prompt`) rather than in the prompt. If you change the prompt itself, rerun the evals for both stores.

## Troubleshooting

| You see | Do this |
|---|---|
| Still Copper Pot after `new_store.py` | Restart the website. `.env` is read once, at start. |
| `No business.yaml at ...` | `STORE` in `.env` should be the folder, like `STORE=stores/my-store` |
| An article never comes up | `check_store.py` shows what search returned. Add your customers' words to the article (Unit 16, The missing page) |
| `customer must be one of: ...` in a case | The `customer:` must be a `customer_id` from your orders.csv |
| The final-sale case fails | The Final sale challenge isn't done. `git apply solutions/day-4-challenge.patch` |
| `isn't valid YAML (line N)` | Look at line N and the line above it. Indentation and colons matter. A value that contains a colon needs quotes |
