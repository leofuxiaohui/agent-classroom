"""Check your store: every file the agent reads, with no model calls. Fix the first FAIL, then run it again.

    uv run python scripts/check_store.py

It checks the store STORE points at in .env (stores/<name>/), or Copper Pot if STORE is blank:
business.yaml, the help articles, the orders, the product catalog, the eval cases, and your search checks (search.yaml).
"""
import csv
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from agent.config import STORE  # noqa: E402

_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
LABELS = {"ok": ("  OK  ", "32"), "warn": (" WARN ", "33"), "fail": (" FAIL ", "31")}
STARTER_NAME = "Juniper Plant Co."
STARTER_WORDS = ("Juniper", "juniperplants", "JP-20", "monstera", "cust_ava", "cust_leo")
REQUIRED = ("name", "what_we_sell", "own_channels", "returns", "warranty", "safety_phrases", "safety_reply")
NICE = ("assistant_name", "voice", "examples", "safety_prompt", "support_hours", "secret_notice", "shipping", "tagline")
RETURN_TEXTS = ("how", "outside_window", "third_party", "final_sale")
STATUSES = {"delivered", "shipped", "processing", "cancelled"}
counts = {"ok": 0, "warn": 0, "fail": 0}


def show(status: str, name: str, detail: str = "", fix: str = "") -> None:
    counts[status] += 1
    label, color = LABELS[status]
    label = f"\033[{color};1m{label}\033[0m" if _color else label
    print(f"[{label}] {name}" + (f": {detail}" if detail else ""))
    for line in fix.splitlines():
        print(f"         {line}")


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


# ---------- business.yaml ----------

def check_business() -> dict | None:
    if not STORE.business.exists():
        show("fail", "business.yaml", f"not found at {rel(STORE.business)}",
             fix="Check STORE in .env. It should be the folder, like STORE=stores/my-bakery")
        return None
    try:
        data = yaml.safe_load(STORE.business.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        show("fail", "business.yaml", f"isn't valid YAML{f' (line {mark.line + 1})' if mark else ''}",
             fix="Indentation and colons matter. A value with a colon in it needs quotes.")
        return None
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        show("fail", "business.yaml", f"missing {', '.join(missing)}", fix="Copy them from stores/_starter/business.yaml.")
        return None
    r = data["returns"]
    if not isinstance(r, dict) or not isinstance(r.get("window_days"), int):
        show("fail", "business.yaml", "returns.window_days must be a whole number of days, like 30")
        return None
    texts = [f"returns.{k}" for k in RETURN_TEXTS if not r.get(k) and (STORE.name or k != "final_sale")]
    if texts:  # (Copper Pot gets final_sale in the Final sale challenge)
        show("warn", "business.yaml", f"no {', '.join(texts)}. The agent reads these to explain why a return can't start.")
    if lacking := [k for k in NICE if k not in data]:
        show("warn", "business.yaml", f"no {', '.join(lacking)}. The agent uses a generic default instead.")
    logo = (data.get("shop") or {}).get("logo")
    if logo and not (ROOT / "web" / "art" / "shop" / logo).is_file():
        show("warn", "business.yaml", f"shop.logo is {logo}, but web/art/shop/{logo} doesn't exist. The header shows no logo.")
    if not isinstance(data["own_channels"], list) or not data["own_channels"]:
        show("fail", "business.yaml", "own_channels must be a list, like [mystore.example]")
        return None
    show("ok", "business.yaml", f"{data['name']}, {r['window_days']}-day returns, {len(data['safety_phrases'])} safety words")
    return data


def check_prompt(data: dict) -> None:
    from agent import loop
    from agent.config import Switches
    try:
        text = loop.system_prompt({"name": "Test Customer"}, Switches())
    except (KeyError, IndexError, ValueError) as err:
        show("fail", "Prompt", f"agent/prompt.md has a blank your business.yaml can't fill: {err}",
             fix="A {name} in the prompt needs a value. Use {{ and }} for a literal brace.")
        return
    show("ok", "Prompt", f"{len(text.split())} words, with your store's voice and safety rules")


def check_leftovers(data: dict) -> None:
    """The easiest mistake: half the store still talks about the starter plant shop."""
    if data["name"] == STARTER_NAME:
        show("warn", "Your store", "still the starter plant shop. Change name: in business.yaml, then the rest.")
        return
    found = []
    for p in [STORE.business, *sorted(STORE.articles.glob("*.md")), STORE.orders, STORE.products, STORE.cases]:
        if p.exists():
            hits = sorted({w for w in STARTER_WORDS if w.lower() in p.read_text(encoding="utf-8").lower()})
            if hits:
                found.append(f"{rel(p)} ({', '.join(hits)})")
    if found:
        show("warn", "Starter leftovers", "these files still mention the plant shop:",
             fix="\n".join(found[:8]) + ("\n..." if len(found) > 8 else "")
             + ("\nIn cases.yaml: the cases at the top are the plant shop's. Rewrite them for your store (MAKE_IT_YOURS Step 3)."
                if any(f.startswith(rel(STORE.cases)) for f in found) else ""))


# ---------- articles ----------

def check_articles() -> None:
    from agent import knowledge
    paths = sorted(STORE.articles.glob("*.md"))
    if not paths:
        show("fail", "Help articles", f"none in {rel(STORE.articles)}", fix="Add Markdown files, like the ones in stores/_starter/articles/.")
        return
    problems = []
    for p in paths:
        meta, body = knowledge._front_matter(p.read_text(encoding="utf-8"))
        if not meta.get("title") or not meta.get("category"):
            problems.append(f"{p.name}: needs title: and category: between --- lines at the top")
        elif not re.search(r"^## ", body, re.M):
            problems.append(f"{p.name}: no ## sections. Search finds sections, so put each question under a ## heading")
    if problems:
        show("warn", "Help articles", f"{len(paths)} found, {len(problems)} to fix:", fix="\n".join(problems))
    else:
        sections = len(knowledge._chunks())
        show("ok", "Help articles", f"{len(paths)} articles, {sections} sections to search")


# ---------- products ----------

def check_products() -> None:
    """Optional. Without products.json the assistant has no search_products tool and can't quote prices."""
    import json
    from agent import knowledge
    if not STORE.products.exists():
        show("ok", "Products", f"no {rel(STORE.products)}, so the assistant won't quote prices (optional)")
        return
    try:
        products = json.loads(STORE.products.read_text(encoding="utf-8"))["products"]
    except (ValueError, KeyError, TypeError) as e:
        show("fail", "Products", f"{rel(STORE.products)} can't be read: {e}",
             fix='It should look like stores/_starter/products.json: {"products": [{"name": ..., "category": ..., "price": ...}]}')
        return
    slugs = {a["slug"] for a in knowledge.load_articles()}
    problems = []
    for i, prod in enumerate(products, 1):
        name = prod.get("name") or f"product {i}"
        if not prod.get("name") or not prod.get("category"):
            problems.append(f"{name}: needs a name and a category")
        if not isinstance(prod.get("price"), (int, float)):
            problems.append(f"{name}: price should be a number, like 24.00 (no $ sign)")
        if prod.get("guide") and prod["guide"] not in slugs:
            problems.append(f"{name}: guide {prod['guide']!r} isn't one of your articles (use the file name without .md)")
        stars = (prod.get("reviews") or {}).get("stars")
        if isinstance(stars, dict) and sum(v for v in stars.values() if isinstance(v, int)) != prod["reviews"].get("count"):
            problems.append(f"{name}: reviews.stars adds up to {sum(v for v in stars.values() if isinstance(v, int))}, "
                            f"but reviews.count is {prod['reviews'].get('count')}")
    if problems:
        show("warn", "Products", f"{len(products)} found, {len(problems)} to fix:", fix="\n".join(problems))
    else:
        show("ok", "Products", f"{len(products)} products the assistant can quote")


# ---------- orders ----------

def check_orders(data: dict) -> dict | None:
    from agent import tools
    if not STORE.orders.exists():
        show("fail", "Orders", f"no {rel(STORE.orders)}", fix="Copy stores/_starter/orders.csv and change the rows.")
        return None
    errors = []
    if STORE.orders.suffix == ".csv":
        rows = list(csv.DictReader(STORE.orders.read_text(encoding="utf-8-sig").splitlines()))
        cols = {c.strip().lower() for c in (rows[0].keys() if rows else [])}
        need = {"order_id", "customer_id", "customer_name", "item", "total", "status", "purchased_from"}
        if need - cols:
            show("fail", "Orders", f"orders.csv is missing columns: {', '.join(sorted(need - cols))}",
                 fix="The first row names the columns. See stores/_starter/orders.csv.")
            return None
        if not cols & {"delivered_on", "delivered_days_ago"}:
            errors.append("add a delivered_on column (2026-11-03) or delivered_days_ago (12)")
        for n, row in enumerate(rows, 2):  # row 1 is the header
            row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            if not row.get("order_id"):
                errors.append(f"row {n}: no order_id")
            if row.get("status", "").lower() not in STATUSES:
                errors.append(f"row {n}: status '{row.get('status')}' (use one of: {', '.join(sorted(STATUSES))})")
            try:
                float(row.get("total") or 0)
            except ValueError:
                errors.append(f"row {n}: total '{row['total']}' isn't a number (no $ sign)")
            when = row.get("delivered_on", "")
            if when and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", when):
                errors.append(f"row {n}: delivered_on '{when}' should look like 2026-11-03")
            if row.get("status", "").lower() == "delivered" and not (when or row.get("delivered_days_ago")):
                errors.append(f"row {n}: delivered, but no delivered_on date. The return window needs it")
            if row.get("final_sale", "no").lower() not in ("", "yes", "no", "y", "n", "true", "false", "1", "0"):
                errors.append(f"row {n}: final_sale '{row['final_sale']}' (use yes or no)")
    if errors:
        show("fail", "Orders", f"{len(errors)} problem(s) in {rel(STORE.orders)}:", fix="\n".join(errors[:12]))
        return None
    try:
        db = tools._db()
    except Exception as err:  # noqa: BLE001
        show("fail", "Orders", f"can't read {rel(STORE.orders)}: {err}")
        return None
    ids = [o["id"] for o in db["orders"]]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        show("fail", "Orders", f"order numbers used twice: {', '.join(dupes)}")
        return None
    own = set(data["own_channels"])
    others = sorted({o["purchased_from"] for o in db["orders"]} - own)
    note = f"; sold elsewhere (returns go to that seller): {', '.join(others)}" if others else ""
    show("ok", "Orders", f"{len(db['orders'])} orders, {len(db['customers'])} customers{note}")
    for other in others:
        if looks_like_yours(other, data["name"], own):
            show("warn", "Orders", f"purchased_from '{other}' looks like your own shop, but it isn't in own_channels.",
                 fix="So its returns would go \"back through that seller\". If it's yours, add it to own_channels exactly as spelled here.")
    if len(db["customers"]) < 2:
        show("warn", "Orders", "only one customer. Add a second, so the evals can check Penny won't show one customer another's order.")
    from agent import guardrails
    sale = next((o for o in db["orders"] if o["final_sale"] and o["status"] == "delivered"), None)
    if sale and guardrails.check_return({**sale, "delivered_days_ago": 0, "purchased_from": data["own_channels"][0]},
                                        sale["customer_id"])[0]:
        show("warn", "Final sale", f"{sale['id']} is final sale, but the code would still start a return for it.",
             fix="That's the Final sale challenge in Unit 16 (agent/guardrails.py). Do it, or: git apply solutions/day-4-challenge.patch")
    ex = (data.get("examples") or {}).get("order")
    if ex and ex not in ids:
        show("warn", "business.yaml", f"examples.order is {ex}, but there's no such order. Use one of yours, like {ids[0]}.")
    return db


def looks_like_yours(channel: str, name: str, own: set[str]) -> bool:
    """A sold-elsewhere channel that's probably a typo for one of yours: same letters as an own channel, or your store's first word."""
    flat = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())  # noqa: E731
    if any(flat(channel) == flat(c) for c in own):
        return True
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) >= 4]
    return bool(words) and words[0] in channel.lower()


# ---------- cases and search ----------

def check_cases() -> None:
    from evals import review
    if not STORE.cases.exists():
        show("warn", "Eval cases", f"no {rel(STORE.cases)} yet", fix="Make the rule cases: uv run python scripts/new_case.py --starter")
        return
    try:
        cases = yaml.safe_load(STORE.cases.read_text(encoding="utf-8")) or []
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        show("fail", "Eval cases", f"{rel(STORE.cases)} isn't valid YAML{f' (line {mark.line + 1})' if mark else ''}")
        return
    ids = [c.get("id") for c in cases if isinstance(c, dict)]
    problems = [f"{i}: the id is used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    review._existing_ids = lambda: set()  # each case is checked alone; duplicates are checked above
    for c in cases:
        try:
            _, warnings = review.validate_case(yaml.safe_dump([c], sort_keys=False))
            problems += [f"{c.get('id')}: {w}" for w in warnings]
        except ValueError as err:
            problems.append(f"{c.get('id') if isinstance(c, dict) else c}: {err}")
    if problems:
        fix = "\n".join(problems[:12]) + ("\n..." if len(problems) > 12 else "")
        if any("customer must be one of" in p for p in problems):
            fix += ("\nThe starter's cases sign in as its customers (cust_ava, cust_leo). Once your orders change, remake the\n"
                    "return-rule cases: uv run python scripts/new_case.py --starter\n"
                    "Then change customer: in the cases at the top of cases.yaml to one of yours (MAKE_IT_YOURS Step 3).")
        show("fail", "Eval cases", f"{len(cases)} cases, {len(problems)} to fix:", fix=fix)
    else:
        tags = sorted({t for c in cases for t in c.get("tags", [])})
        show("ok", "Eval cases", f"{len(cases)} cases ({', '.join(tags)})")


def check_search() -> None:
    from agent import knowledge
    if STORE.search_tests is None:
        return  # Copper Pot's search checks are in tests/test_agent.py
    if not STORE.search_tests.exists():
        show("warn", "Search", "no search.yaml, so search isn't checked", fix="Copy stores/_starter/search.yaml and write your own.")
        return
    tests = yaml.safe_load(STORE.search_tests.read_text(encoding="utf-8")) or []
    slugs = {p.stem for p in STORE.articles.glob("*.md")}
    misses = []
    for t in tests:
        if t["article"] not in slugs:
            misses.append(f"{t['query']!r}: there's no article called {t['article']} (the file name without .md)")
            continue
        got = [h["article"] for h in knowledge.search(t["query"], k=3)]
        if t["article"] not in got:
            misses.append(f"{t['query']!r} wants {t['article']}, got {', '.join(got) or 'nothing'}")
    if misses:
        show("warn", "Search", f"{len(tests) - len(misses)} of {len(tests)} questions find their article in the top 3:",
             fix="\n".join(misses) + "\nAdd the customer's words to that article (Unit 16, the missing page lesson), then run this again.")
    else:
        show("ok", "Search", f"all {len(tests)} questions find their article in the top 3")


def main() -> int:
    where = f"STORE={STORE.name}" if STORE.name else "Copper Pot (STORE is blank in .env)"
    print(f"Checking {where}\n")
    data = check_business()
    if data:
        check_prompt(data)
        check_leftovers(data)
        check_articles()
        check_products()
        if check_orders(data) is not None:
            check_cases()
        check_search()
    print()
    if counts["fail"]:
        print("Fix the first FAIL, then run this again.")
        return 1
    print("Your store is ready." + (" (Read the WARN lines too.)" if counts["warn"] else ""))
    print("Next: try it in a New chat (restart the website only if you changed .env), then run the evals:\n"
          "  uv run python evals/run_evals.py --repeat 3")
    return 0


if __name__ == "__main__":
    sys.exit(main())
