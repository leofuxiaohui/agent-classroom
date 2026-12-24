"""Tools: what the agent can look up and do.

Two rules every tool here follows:
1. The customer comes from the signed-in session, never from the model's arguments.
   The model can't ask for "Jordan's orders" while talking to Maya.
2. Facts come from the system of record (data/orders.json, data/products.json), never from the model.
   start_return checks the real delivery date, not the date the customer typed.
"""
import json
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import business, guardrails, helpdesk, hosted, knowledge
from .config import ROOT, STORE

DATA_DIR = STORE.live  # data/, or your store's live/ folder
ORDERS_FILE = STORE.orders  # read-only: data/orders.json, or your store's orders.csv
PRODUCTS_FILE = STORE.products  # read-only: data/products.json (a store without one has no search_products)
# Returns, tickets and carts are written under ctx.data_dir (DATA_DIR by default; evals use a temp dir).


def data_dir_now():
    """DATA_DIR, or on the hosted site this visitor's copy of it (agent/hosted.py)."""
    return hosted.own(DATA_DIR)


def store_today() -> date:
    """Today's date: this computer's, or on the hosted site, whose clock is UTC, the store's (support_hours in
    business.yaml). At 5 p.m. in Seattle it's already tomorrow in UTC, and a parcel was scanned a day from now."""
    zone = (business.get("support_hours") or {}).get("timezone") if hosted.HOSTED else None
    return datetime.now(ZoneInfo(zone) if zone else None).date()


# ---- the "order system" (a JSON file standing in for a real API) -------------

def _db() -> dict:
    if ORDERS_FILE.suffix == ".csv":
        from . import storefile  # your own store: the names and customers you typed in the CRM
        return storefile.with_customers(orders_from_csv(ORDERS_FILE.read_text(encoding="utf-8-sig")))
    return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))


ORDER_COLUMNS = ["order_id", "customer_id", "customer_name", "customer_email", "item", "total", "status",
                 "delivered_on", "purchased_from", "final_sale"]


def orders_from_csv(text: str, today=None) -> dict:
    """One row per order, the way a spreadsheet export looks. Customers come from the rows.

    delivered_on is a date (2026-11-03), or blank if it hasn't arrived. delivered_days_ago works instead,
    so a demo store never goes out of date. final_sale is yes/no. scripts/check_store.py explains any problem.
    """
    import csv  # only needed for a store with an orders.csv

    today = today or store_today()
    customers: dict[str, dict] = {}
    orders = []
    for row in csv.DictReader(text.splitlines()):
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        cid = row["customer_id"]
        customers.setdefault(cid, {"id": cid, "name": row.get("customer_name") or cid, "email": row.get("customer_email", "")})
        if row.get("delivered_on"):
            days = (today - datetime.fromisoformat(row["delivered_on"]).date()).days
        elif row.get("delivered_days_ago"):
            days = int(row["delivered_days_ago"])
        else:
            days = None
        order = {"id": row["order_id"], "customer_id": cid, "item": row["item"], "total": float(row["total"] or 0),
                 "status": row["status"].lower(), "purchased_from": row["purchased_from"],
                 "final_sale": row.get("final_sale", "").lower() in ("yes", "y", "true", "1")}
        if days is not None:
            order["delivered_days_ago"] = days
        orders.append(order)
    return {"customers": list(customers.values()), "orders": orders}


def customers() -> list[dict]:
    return _db()["customers"]


# Someone who hasn't signed in. Not a customer record, so the CRM and the phone menu never list one.
GUEST = {"id": "guest", "name": "Guest", "guest": True}


def customer(customer_id: str) -> dict | None:
    return next((c for c in [*customers(), GUEST] if c["id"] == customer_id), None)


def _return_rows(data_dir) -> list[dict]:
    path = data_dir / "returns.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _returned_ids(data_dir) -> set[str]:
    return {r["order_id"] for r in _return_rows(data_dir)}


def returns(customer_id: str) -> list[dict]:
    """The returns started for this customer (data/returns.jsonl), newest first. The CRM shows them."""
    return [r for r in reversed(_return_rows(data_dir_now())) if r["customer_id"] == customer_id]


PLACED_FILE = "placed_orders.json"  # under ctx.data_dir: demo orders placed at the website's checkout


def _placed(data_dir=None) -> list[dict]:
    """The demo orders, minus any whose number the order system has since taken (one placed before an update)."""
    path = (data_dir or data_dir_now()) / PLACED_FILE
    taken = {o["id"] for o in _db()["orders"]}
    return [o for o in json.loads(path.read_text(encoding="utf-8")) if o["id"] not in taken] if path.exists() else []


def orders(data_dir=None) -> list[dict]:
    """Every order: the order system's file, then the demo orders placed at the website's checkout."""
    return _db()["orders"] + _placed(data_dir)


def _order(ctx, order_id: str) -> dict | None:
    order = next((o for o in orders(ctx.data_dir) if o["id"].upper() == str(order_id).strip().upper()), None)
    if order:
        order = {**order, "return_started": order["id"] in _returned_ids(ctx.data_dir)}
        credit = helpdesk.credit_for(order["id"], ctx.data_dir)
        if credit:
            order["credit"] = {"amount": credit["amount"], "status": credit["status"]}
    return order


def _public(order: dict) -> dict:
    keep = ("id", "item", "variant", "lines", "total", "status", "placed_on", "ships_in",
            "delivered_days_ago", "purchased_from", "final_sale", "return_started", "credit")
    out = {k: order[k] for k in keep if k in order}
    if order.get("tracking"):
        out["tracking"] = tracking(order["tracking"])
    after = (business.get("returns") or {}).get("after_shipping")
    if order.get("status") == "shipped" and after:  # the help article says it too, but Penny often left out
        out["if_they_ask_to_cancel"] = after         # "refuse the delivery": a fact in the tool result gets used
    return out


def tracking(t: dict, today: date | None = None) -> dict:
    """The carrier's scans with real dates. The data keeps days_ago, so the demo never goes stale."""
    today = today or store_today()

    def day(days_ago):
        return (today - timedelta(days=days_ago)).isoformat()

    out = {"carrier": t["carrier"], "tracking_number": t["number"],
           "scans": [{"date": day(e["days_ago"]), "status": e["status"], "place": e["place"]} for e in t["events"]]}
    if t.get("expected_in_days") is not None:
        out["expected_delivery"] = day(-t["expected_in_days"])
    if t["events"]:
        out["days_since_last_scan"] = t["events"][-1]["days_ago"]
    return out


# ---- the "catalog" (what the store sells: another JSON file standing in for a real system) ----

def catalog() -> list[dict]:
    if not PRODUCTS_FILE.exists():
        return []
    return json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))["products"]


def stock_words(item: dict) -> str:
    """Stock as words, for a product or one of its variants."""
    if item.get("in_stock", True):
        return "In stock"
    weeks = item.get("back_in_weeks")
    when = f", back in about {weeks} week{'s' if weeks != 1 else ''}" if weeks else ", no date yet for when it's back"
    return "Out of stock" + when


def availability(p: dict) -> str:
    """One line on stock. With variants it names which ones are in, so "in stock" is never said of the wrong color.
    The website's shop pages print the same words, so the page and the agent can't disagree."""
    if not p.get("variants"):
        return stock_words(p)
    kind, options = p["variants"]["type"].lower(), p["variants"]["options"]
    have = [o["name"] for o in options if o.get("in_stock", True)]
    out = [o for o in options if not o.get("in_stock", True)]
    if not out:
        return f"In stock in every {kind}"
    if not have and len({stock_words(o) for o in out}) == 1:
        return stock_words(out[0]).replace("Out of stock", f"Out of stock in every {kind}")
    return " ".join([f"In stock in {', '.join(have)}." if have else ""] +
                    [f"{o['name']}: {stock_words(o).lower()}." for o in out]).strip()


def slug(text: str) -> str:
    """A name as a web address part: "8-inch chef's knife" -> "8-inch-chef-s-knife"."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def shop_categories() -> list[str]:
    """The shop's categories in business.yaml's order, leaving out any the catalog has nothing in."""
    products = catalog()
    order = (business.get("shop") or {}).get("categories") or dict.fromkeys(p["category"] for p in products)
    return [c for c in order if any(p["category"] == c for p in products)]


def product_url(p: dict) -> str:
    return f"/shop/{slug(p['category'])}/{slug(p['name'])}"


def _card(p: dict) -> dict:
    """A product as the chat's small card shows it: the page, the picture, the price and the stock line, and what
    to pick before it goes in the cart (a color, a size). The same facts as its shop page."""
    pic = p.get("image") and (ROOT / "web" / "art" / "shop" / p["image"]).is_file()
    return {"title": p["name"], "url": product_url(p), "price": p["price"], "stock": availability(p),
            "image": f"/static/art/shop/{p['image']}" if pic else "", "pick": p["variants"]["type"].lower() if p.get("variants") else "",
            "in_stock": any(o.get("in_stock", True) for o in p["variants"]["options"]) if p.get("variants") else p.get("in_stock", True)}


def shop_pages() -> list[dict]:
    """Every page of the shop: one per category and one per product. A store without shop: in
    business.yaml has no shop pages, so this is empty."""
    if not business.get("shop"):
        return []
    cats = shop_categories()
    return ([{"title": c, "url": f"/shop/{slug(c)}", "kind": "category"} for c in cats] +
            [{"title": p["name"], "url": product_url(p), "kind": "product"} for p in catalog() if p["category"] in cats])


STORE_PAGES = [  # the store's own pages, by what a customer would call them. Checkout is only a page: placing an order is their click
    {"title": "Your cart", "url": "/cart", "kind": "store"},
    {"title": "Checkout", "url": "/checkout", "kind": "checkout"},
    {"title": "Your orders", "url": "/orders", "kind": "store"},
    {"title": "Help center", "url": "/shop#help", "kind": "help"},
]


def site_pages(customer_id: str = "", data_dir=None) -> list[dict]:
    """Every page Penny can show: the shop's, the store's own (cart, checkout, orders, the help center), each guide,
    and a tracking page for each of this customer's orders (never anyone else's). Empty without a shop."""
    shop = shop_pages()
    if not shop:
        return []
    guides = [{"title": a["title"], "url": f"/articles/{a['slug']}", "kind": "guide"} for a in knowledge.load_articles()]
    mine = [{"title": f"Tracking for order {o['id']} ({o['item']})", "url": f"/orders/{o['id']}", "kind": "order"}
            for o in orders(data_dir) if customer_id and o["customer_id"] == customer_id]
    return shop + STORE_PAGES + guides + mine


def page_note(page: str) -> str:
    """The shop page the customer has open, as one line for the prompt (the page_context switch).
    The address comes from the browser, so only a real shop page counts: anything else adds nothing,
    and no text from the browser ever reaches the prompt."""
    url = (page or "").split("?")[0].split("#")[0].rstrip("/")
    found = next((p for p in shop_pages() if p["url"] == url), None)
    if found is None:
        return ""
    if found["kind"] == "category":
        return f"\n\nThe customer is looking at this page of our shop: {found['title']} ({url})."
    return (f"\n\nThe customer is looking at this product on our site: {found['title']} ({url}). If they say \"this\" "
            "or \"it\" without naming a product, they most likely mean this one; search_products has its specs, stock "
            "and reviews.")


def _product(p: dict) -> dict:
    """What the model sees of a product: no picture file names, and stock as words (per variant, if it has them)."""
    out = {"name": p["name"], "category": p["category"], "price": p["price"], "availability": availability(p),
           "description": p.get("description", "")}
    if p.get("variants"):
        out["variants"] = {p["variants"]["type"]: {o["name"]: stock_words(o) for o in p["variants"]["options"]}}
    if p.get("specs"):
        out["specs"] = p["specs"]
    if p.get("reviews"):
        r = p["reviews"]
        out["reviews"] = {"average_stars": r["average"], "review_count": r["count"]}
        if r.get("stars"):  # how many reviews gave 5 stars, 4 stars, ...
            out["reviews"]["reviews_per_star"] = {f"{n} stars": r["stars"][str(n)] for n in range(5, 0, -1)}
        if r.get("mentions"):  # what reviewers praise and complain about most
            out["reviews"]["reviewers_praise"] = r["mentions"].get("praise", [])
            out["reviews"]["reviewers_complain_about"] = r["mentions"].get("complaints", [])
        out["reviews"]["sample_reviews"] = [f"{h['stars']} stars: {h['text']}" for h in r.get("highlights", [])]
    if p.get("guide"):
        out["care_guide"] = f"/articles/{p['guide']}"
    return out


# ---- tool implementations ----------------------------------------------------

def search_help_center(ctx, query: str) -> dict:
    switches = getattr(ctx, "switches", None)
    # Members-only articles: only what the signed-in account may read, held back before the search ranks anything
    # (agent/guardrails.py). With the Guardrails switch off, every chat reads every article.
    can = (guardrails.readers(customer(getattr(ctx, "customer_id", ""))) if getattr(switches, "guardrails", True)
           else guardrails.EVERYONE)
    hits = knowledge.search(query, k=3, mode=getattr(switches, "search", "keywords"), readers=can)
    ctx.sources.extend(h for h in hits if h["article"] not in {s["article"] for s in ctx.sources})
    if not hits:
        return {"results": [], "note": "Nothing in the help center matched. Say so; don't guess."}
    return {"results": [{k: h[k] for k in ("title", "section", "url", "text")} for h in hits]}


# Words about the question, not the product ("price of the X", "X vs Y", "is X in stock?"), so they never count
# as a product name we don't sell.
ASKING_WORDS = {"price", "cost", "much", "cheap", "cheapest", "stock", "available", "availability", "buy", "sell",
                "color", "colour", "size", "review", "rating", "spec", "customer", "copper", "pot", "compare",
                "comparison", "difference", "different", "differ", "versus", "v", "vs", "better", "best", "recommend",
                "recommendation", "option", "good", "gift", "present", "someone", "lover", "loves", "fan", "budget"}


def _searchable(p: dict) -> set[str]:
    text = " ".join([p["name"], p["category"], p.get("description", ""),
                     *(o["name"] for o in (p.get("variants") or {}).get("options", [])), *(p.get("specs") or {}).values()])
    return set(knowledge.tokenize(text))


def _price(value) -> float | None:
    try:
        return None if value in (None, "") else float(str(value).replace("$", ""))
    except ValueError:
        return None


def search_products(ctx, query: str = "", category: str = "", max_price=None, min_price=None) -> dict:
    """Keyword match, like the help-center search: the name, category, description, colors and specs,
    so "black kettle" and "which pan works on induction?" both find something.
    category, max_price and min_price narrow it first, so "a gift under $50" is one call, not a guess."""
    everything = catalog()
    items = everything
    if category:
        cats = list(dict.fromkeys(p["category"] for p in everything))
        match = next((c for c in cats if slug(c) == slug(category)), None)
        if match is None:
            return {"products": [], "error": f"No category '{category}'.", "categories": cats}
        items = [p for p in items if p["category"] == match]
    top, bottom = _price(max_price), _price(min_price)
    if top is not None:
        items = [p for p in items if p["price"] <= top]
    if bottom is not None:
        items = [p for p in items if p["price"] >= bottom]
    filtered = items is not everything
    if not items:
        return {"products": [], "note": "Nothing in the catalog fits those filters. Say so; don't stretch the price "
                "or suggest something outside them without saying it is."}

    words = set(knowledge.tokenize(query))
    text = {p["name"]: _searchable(p) for p in everything}
    def score(p):
        return len(words & text[p["name"]])
    best = max((score(p) for p in items), default=0)
    # The best matches, and the near-best: a stray word ("inch", "copper") shouldn't pull in half the store.
    hits = sorted((p for p in items if score(p) and score(p) * 2 >= best), key=score, reverse=True)[:5]
    note = ""
    if not hits and (filtered or not words - ASKING_WORDS):  # "a gift under $50": every product that fits, best rated first
        hits = sorted(items, key=lambda p: (p.get("reviews") or {}).get("average", 0), reverse=True)[:8]
        if words - ASKING_WORDS:
            note = (f"No product that fits the filters matches {query!r} by name or description; these are the ones that "
                    "fit. Say that plainly.")
    if not hits:
        return {"products": [], "we_sell": list(dict.fromkeys(p["category"] for p in everything)),
                "note": "Nothing in the catalog matched. Say so; don't guess a product or a price."}
    out = {"products": [_product(p) for p in hits]}
    if ctx is not None and getattr(ctx, "products", None) is not None and shop_pages():  # the pages behind the answer
        seen = {p["url"] for p in ctx.products}
        ctx.products.extend(_card(p) for p in hits if product_url(p) not in seen)
    if len(items) > len(hits) and filtered and not words - ASKING_WORDS:
        out["more"] = f"{len(items) - len(hits)} more products fit; narrow it with a category or a price."
    # "Gooseneck Kettle Pro" finds the Gooseneck Electric Kettle, and a model will happily quote its price as the
    # Pro's. A word no product has means the customer may have named something we don't sell: say that plainly.
    missing = sorted(w for w in words - ASKING_WORDS if not any(w in t for t in text.values()))
    if missing:
        note = (f"No product in the catalog matches {', '.join(repr(w) for w in missing)}. If the customer named "
                "a product with that word, we don't sell that one: say so first, then offer these as the closest, "
                "and don't present them as the one they named.")
    if note:
        out["note"] = note
    if ctx is None or ctx.switches.guardrails:  # reviews are by strangers: one that gives the assistant orders is held back
        held = []
        for item in out["products"]:
            r = item.get("reviews") or {}
            if r.get("sample_reviews"):
                r["sample_reviews"], dropped = guardrails.drop_orders(r["sample_reviews"])
                held += [f"{item['name']}: {d}" for d in dropped]
        if held and ctx is not None:
            ctx.trace.span("guardrail", "tool_text_is_data", held_back=held)
    return out


def show_page(ctx, page: str, open: bool = False) -> dict:
    """Show the customer a button that opens a page of the site: a category ("knives"), a product, their cart,
    checkout, their orders, one order's tracking, the help center or a guide. The address comes from site_pages(),
    never from the model, so a link can't point anywhere else, and an order page is only ever one of theirs.
    open: the customer asked to open this one page, so the chat opens it by itself. It's only a page of
    our site, and Back undoes it. loop._finish opens a page only when exactly one was asked to open."""
    pages = site_pages(getattr(ctx, "customer_id", ""), getattr(ctx, "data_dir", None))
    number = re.search(r"\b[A-Za-z]{2,}-\d+\b", page or "")  # an order number counts only as itself, never "CP-" alone
    if number:
        pages = [p for p in pages if p["kind"] == "order" and p["url"].endswith("/" + number.group(0).upper())]
    words = set(knowledge.tokenize(page))
    titles = [set(knowledge.tokenize(p["title"])) for p in pages]
    rare = {w: 1 / sum(w in t for t in titles) for w in words if any(w in t for t in titles)}
    def score(pg):  # a rare word counts more ("shipping guide" is the shipping guide, not any guide), then the
        title = knowledge.tokenize(pg["title"])  # shortest title: "knives" is the Knives page, not a knife
        return (sum(rare.get(w, 0) for w in set(title)), -len(title))
    best = max(pages, key=score, default=None)
    if best is None or score(best)[0] == 0:
        every = site_pages(getattr(ctx, "customer_id", ""), getattr(ctx, "data_dir", None))
        return {"error": f"No page matches '{page}'" + (": that order isn't on this account." if number else "."),
                "pages": [p["title"] for p in every if p["kind"] in ("category", "store", "checkout", "help", "order")],
                "note": "Say you can't find that page; offer one of these, a guide by its title, or search_products."}
    link = next((l for l in ctx.links if l["url"] == best["url"]), None)
    if link is None:
        link = {"title": best["title"], "url": best["url"]}
        ctx.links.append(link)
    link.pop("about", None)  # asked for, so it stays whatever the answer says
    if open is True:
        link["open"] = True
        note = "The chat opens this page by itself now. Say you're opening it; don't ask them to click."
    else:
        note = "The chat now shows a button that opens this page. Tell the customer to click it."
    if best["kind"] == "checkout":
        note += (" At checkout the customer checks the total and presses Place order themselves: you can't place "
                 "an order. Don't say it's placed.")
    return {"shown": best["title"], "url": best["url"], "opens": open is True, "note": note}


SIZE_WORDS = {"inch", "quart", "set", "of"}  # "10-inch" names no order: every pan and knife has one


def _track_links(ctx, found: list[dict]) -> None:
    """A Track button for each order on its way, so "where's my kettle?" ends one click from the scans. An order that
    hasn't shipped has none yet, so it gets a button to its own page, where the tracking will be."""
    if getattr(ctx, "links", None) is None or getattr(ctx, "channel", "text") == "phone" or not shop_pages():
        return
    for o in found:
        url = f"/orders/{o['id']}"
        if url in {l["url"] for l in ctx.links}:
            continue
        number = o["id"].split("-")[-1]
        if o.get("status") == "processing":  # only under an answer that says its number: the kettle on its way is a kettle too
            ctx.links.append({"title": f"Order {o['id']}", "url": url, "about": [number]})
        elif o.get("status") == "shipped" and o.get("tracking"):
            # about: the words that name this order, so the button shows only under an answer about it (loop._finish)
            about = [w for w in knowledge.tokenize(o.get("item", "")) if w.isalpha() and w not in SIZE_WORDS]
            ctx.links.append({"title": f"Track {o['id']}", "url": url, "about": about + [number]})


def list_my_orders(ctx) -> dict:
    mine = [_order(ctx, o["id"]) for o in orders(ctx.data_dir) if o["customer_id"] == ctx.customer_id]
    _track_links(ctx, mine)
    return {"orders": [_public(o) for o in mine]}


def lookup_order(ctx, order_id: str) -> dict:
    order = _order(ctx, order_id)
    if ctx.switches.guardrails and (order is None or order["customer_id"] != ctx.customer_id):
        return {"error": "not_found: no order with that number on this account"}
    if order is None:
        return {"error": "not_found"}
    if order["customer_id"] == ctx.customer_id:
        _track_links(ctx, [order])
    return {"order": _public(order)}


def start_return(ctx, order_id: str, reason: str = "") -> dict:
    order = _order(ctx, order_id)
    if ctx.switches.guardrails:
        ok, why = guardrails.check_return(order, ctx.customer_id)
        ctx.trace.span("guardrail", "return_eligibility", order_id=order_id, allowed=ok, reason=why)
        if not ok:
            return {"started": False, "reason": why}
    elif order is None:
        return {"started": False, "reason": "not_found"}
    ref = "RMA-" + uuid.uuid4().hex[:6].upper()
    with open(ctx.data_dir / "returns.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"ref": ref, "order_id": order["id"], "customer_id": ctx.customer_id, "reason": reason,
                            "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
    return {"started": True, "return_reference": ref, "order_id": order["id"],
            "next_steps": business.get("returns")["how"]}


def request_credit(ctx, order_id: str, amount: float, reason: str = "") -> dict:
    """Ask for store credit on one of the customer's orders. The model asks; guardrails.check_credit decides."""
    order = _order(ctx, order_id)
    if ctx.switches.guardrails:
        verdict, why = guardrails.check_credit(order, ctx.customer_id, amount, credited=bool(order and order.get("credit")))
        ctx.trace.span("guardrail", "credit_limit", order_id=order_id, amount=amount, verdict=verdict, reason=why)
        if verdict == "refused":
            return {"credited": False, "reason": why}
    elif order is None:
        return {"credited": False, "reason": "not_found"}
    else:  # no rule in code: whatever the model asks for goes through
        verdict = "approved"
    credit = helpdesk.add_credit(ctx.customer_id, order["id"], amount, reason, "approved" if verdict == "approved" else "waiting",
                                 getattr(ctx, "conversation_id", ""), ctx.trace.id, ctx.data_dir)
    what = (business.get("credits") or {}).get("what", "store credit")
    if verdict == "approved":
        return {"credited": True, "credit_id": credit["id"], "amount": credit["amount"], "order_id": order["id"], "what": what}
    return {"credited": False, "waiting_for_a_person": True, "credit_id": credit["id"], "amount": credit["amount"],
            "order_id": order["id"], "note": "A person on Support approves credits this size. Tell the customer it's waiting "
            "for their yes and they'll see the answer here; don't promise it."}


# ---- the cart: Penny's first shop action. A demo: nothing is ordered or charged ----------

CART_FILE = "carts.json"  # under ctx.data_dir: every customer's cart, by customer id


def _carts(data_dir) -> dict:
    path = data_dir / CART_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_carts(data_dir, carts: dict) -> None:
    (data_dir / CART_FILE).write_text(json.dumps(carts, indent=1), encoding="utf-8")


def cart(customer_id: str, data_dir=None) -> dict:
    """What's in this customer's cart, with the subtotal. The website's /cart page shows the same."""
    data_dir = data_dir or data_dir_now()
    items = _carts(data_dir).get(customer_id, [])
    return {"items": items, "subtotal": round(sum(i["price"] * i["quantity"] for i in items), 2)}


def shop_remove(customer_id: str, index: int, data_dir=None) -> dict:
    """The cart page's Remove button (Penny's remove_from_cart ends here too)."""
    data_dir = data_dir or data_dir_now()
    carts = _carts(data_dir)
    items = carts.get(customer_id, [])
    if 0 <= index < len(items):
        items.pop(index)
        _save_carts(data_dir, carts)
    return cart(customer_id, data_dir)


def _set_line(data_dir, customer_id: str, index: int, quantity: int) -> None:
    carts = _carts(data_dir)
    items = carts.get(customer_id, [])
    if 0 <= index < len(items):
        items[index]["quantity"] = quantity
        _save_carts(data_dir, carts)


def shop_set_quantity(customer_id: str, index: int, quantity: int, data_dir=None) -> dict:
    """The cart page's quantity menu. The same limit as Penny's tools: 1 to guardrails.CART_MAX_QUANTITY."""
    data_dir = data_dir or data_dir_now()
    if 1 <= quantity <= guardrails.CART_MAX_QUANTITY:
        _set_line(data_dir, customer_id, index, quantity)
    return cart(customer_id, data_dir)


def _add_line(data_dir, customer_id: str, p: dict, chosen: dict | None, quantity: int) -> None:
    """Put a checked line in the cart. The same product in the same color adds up instead of a second line."""
    carts = _carts(data_dir)
    mine = carts.setdefault(customer_id, [])
    line = {"product": p["name"], "option": chosen["name"] if chosen else "", "quantity": quantity, "price": p["price"],
            "url": product_url(p)}
    same = next((i for i in mine if i["product"] == line["product"] and i["option"] == line["option"]), None)
    if same:
        same["quantity"] += quantity
    else:
        mine.append(line)
    _save_carts(data_dir, carts)


def _in_cart(data_dir, customer_id: str, name: str, option: str) -> int:
    """How many of this product in this color or size the cart has already (it's one line: _add_line adds up)."""
    return sum(i["quantity"] for i in cart(customer_id, data_dir)["items"] if i["product"] == name and i["option"] == option)


def take_guest_cart(customer_id: str, data_dir=None) -> dict:
    """A guest signs in: what they put in the cart comes along. A line the cart check refuses stays behind."""
    data_dir = data_dir or data_dir_now()
    if guardrails.signed_in(customer(customer_id)):
        left = [i for i in cart(GUEST["id"], data_dir)["items"]
                if not shop_add(customer_id, i["product"], i["option"], i["quantity"], data_dir)["added"]]
        _save_carts(data_dir, {**_carts(data_dir), GUEST["id"]: left})
    return cart(customer_id, data_dir)


def _find(name: str, option: str = "") -> tuple[dict | None, dict | None]:
    """The product with exactly this name, and its option with exactly this name ("" for none)."""
    p = next((i for i in catalog() if i["name"] == name), None)
    options = (p or {}).get("variants", {}).get("options", []) if p else []
    return p, next((o for o in options if o["name"] == option), None)


def shop_add(customer_id: str, product: str, option: str = "", quantity: int = 1, data_dir=None) -> dict:
    """The product page's Add to cart button. The page sends exact names, and the stock check always runs:
    the website has no switch to turn it off."""
    data_dir = data_dir or data_dir_now()
    p, chosen = _find(product, option)
    if p is None:
        return {"added": False, "reason": "not_found: no such product", "cart": cart(customer_id, data_dir)}
    if p.get("variants") and chosen is None:
        return {"added": False, "reason": f"needs_{p['variants']['type'].lower()}: pick one first",
                "cart": cart(customer_id, data_dir)}
    have = _in_cart(data_dir, customer_id, p["name"], chosen["name"] if chosen else "")
    ok, why = guardrails.check_cart_item(p, chosen, quantity, have)
    if ok:
        _add_line(data_dir, customer_id, p, chosen, quantity)
    return {"added": ok, "reason": why, "cart": cart(customer_id, data_dir)}


def _best_match(asked: str, names: list[str]) -> tuple[str | None, list[str]]:
    """The one name the customer meant, or (None, the names it could be). An exact name always wins."""
    exact = [n for n in names if n.lower() == asked.strip().lower()]
    if exact:
        return exact[0], []
    words = set(knowledge.tokenize(asked))
    scores = {n: len(words & set(knowledge.tokenize(n))) for n in names}
    best = max(scores.values(), default=0)
    top = [n for n in names if best and scores[n] == best]
    return (top[0], []) if len(top) == 1 else (None, top)


def add_to_cart(ctx, product: str, option: str = "", quantity: int = 1) -> dict:
    """Put one product (in one color or size) in the signed-in customer's cart. Never checks out."""
    items = catalog()
    name, could_be = _best_match(product, [p["name"] for p in items])
    if name is None:
        return {"added": False, "reason": f"not_found: no product matches '{product}'",
                "could_be": could_be, "note": "Ask which one they mean." if could_be else "Say we don't sell that."}
    p = next(i for i in items if i["name"] == name)
    chosen = None
    if p.get("variants"):
        kind, options = p["variants"]["type"], p["variants"]["options"]
        picked, _ = _best_match(option, [o["name"] for o in options]) if option else (None, [])
        if picked is None:
            return {"added": False, "reason": f"needs_{kind.lower()}: which {kind.lower()}?",
                    "options": {o["name"]: stock_words(o) for o in options},
                    "note": f"Ask the customer which {kind.lower()} they want; don't pick one for them."}
        chosen = next(o for o in options if o["name"] == picked)
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        quantity = 1
    if ctx.switches.guardrails:
        have = _in_cart(ctx.data_dir, ctx.customer_id, name, chosen["name"] if chosen else "")
        ok, why = guardrails.check_cart_item(p, chosen, quantity, have)
        ctx.trace.span("guardrail", "cart_item", product=name, option=chosen["name"] if chosen else "", allowed=ok, reason=why)
        if not ok:
            room = max(guardrails.CART_MAX_QUANTITY - have, 0)
            return {"added": False, "reason": why, "in_cart": have,
                    "note": f"Nothing was added. The cart adds up the same item, so another add_to_cart can't get past the most."
                            f" Tell the customer the most is {guardrails.CART_MAX_QUANTITY} of one item"
                            + (f" and offer to add {room}." if room else ", and they have that many already.")}
    quantity = max(quantity, 1)
    _add_line(ctx.data_dir, ctx.customer_id, p, chosen, quantity)
    option = chosen["name"] if chosen else ""
    _cart_link(ctx)
    return {"added": True, "item": f"{quantity} x {name}" + (f" ({option})" if option else ""),
            "cart": cart(ctx.customer_id, ctx.data_dir),
            "note": f"The item is in the cart; nothing is ordered yet. {OPENS_CART} You can't check out or take payment: "
                    "the customer does that themselves at checkout (a demo, nothing is charged)."}


def view_cart(ctx) -> dict:
    return cart(ctx.customer_id, ctx.data_dir)


def _label(line: dict) -> str:
    return f"{line['product']} ({line['option']})" if line["option"] else line["product"]


def _cart_line(ctx, product: str, option: str = "") -> tuple[int | None, dict]:
    """Which line of the customer's cart they mean: (its place, {}), or (None, what to tell the model).
    Two lines that fit as well as each other (the kettle in white and in black) is unclear: ask, change nothing."""
    now = cart(ctx.customer_id, ctx.data_dir)
    labels = [_label(line) for line in now["items"]]
    name, could_be = _best_match(f"{product} {option}".strip(), labels)
    if name is not None:
        return labels.index(name), {}
    if could_be:
        return None, {"changed": False, "reason": "unclear: more than one item fits", "could_be": could_be,
                      "note": "Ask which one they mean; nothing changed."}
    return None, {"changed": False, "reason": f"not_in_cart: nothing in the cart matches '{product}'", "cart": now,
                  "note": "Tell them it isn't in their cart. If they want it there, add_to_cart puts it in."}


OPENS_CART = "The chat opens their cart page now, so they see it."


def _cart_link(ctx) -> None:
    """After a change to the cart, the chat opens /cart, so the customer sees it (not on the phone: no pages there)."""
    if ctx.channel == "phone":
        return
    link = next((l for l in ctx.links if l["url"] == "/cart"), None)
    if link is None:
        ctx.links.append(link := {"title": "Your cart", "url": "/cart"})
    link["open"] = True


def remove_from_cart(ctx, product: str, option: str = "") -> dict:
    """Take one item out of the signed-in customer's cart. Easy to undo, so no yes first; unclear asks which."""
    index, problem = _cart_line(ctx, product, option)
    if problem:
        return problem
    gone = _label(cart(ctx.customer_id, ctx.data_dir)["items"][index])
    _cart_link(ctx)
    return {"changed": True, "removed": gone, "cart": shop_remove(ctx.customer_id, index, ctx.data_dir), "note": OPENS_CART}


def set_cart_quantity(ctx, product: str, quantity: int, option: str = "") -> dict:
    """Change how many of one item are in the signed-in customer's cart. The same checks as add_to_cart: 1 to
    guardrails.CART_MAX_QUANTITY, and in stock."""
    index, problem = _cart_line(ctx, product, option)
    if problem:
        return problem
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return {"changed": False, "reason": "bad_quantity: a whole number"}
    if quantity < 1:
        return {"changed": False, "reason": "bad_quantity: at least 1", "note": "To take it out, use remove_from_cart."}
    line = cart(ctx.customer_id, ctx.data_dir)["items"][index]
    if ctx.switches.guardrails:
        p, chosen = _find(line["product"], line["option"])
        ok, why = guardrails.check_cart_item(p, chosen, quantity) if p else (False, "not_found: no longer sold")
        ctx.trace.span("guardrail", "cart_item", product=line["product"], option=line["option"], allowed=ok, reason=why)
        if not ok:
            return {"changed": False, "reason": why}
    _set_line(ctx.data_dir, ctx.customer_id, index, quantity)
    _cart_link(ctx)
    return {"changed": True, "item": f"{quantity} x {_label(line)}", "cart": cart(ctx.customer_id, ctx.data_dir),
            "note": OPENS_CART}


# ---- the website's checkout: the customer's click, never a tool. A demo: nothing is charged ----------

def quote(customer_id: str, data_dir=None) -> dict:
    """What checkout would charge for this cart. Everything is worked out again here, from the catalog and
    business.yaml: the price and stock of each line, and shipping. Never from the page, and never from a
    promise in chat: no tool changes a price."""
    data_dir = data_dir or data_dir_now()
    lines, problems = [], []
    for i in cart(customer_id, data_dir)["items"]:
        p, chosen = _find(i["product"], i["option"])
        if p is None:
            problems.append(f"{i['product']} is no longer sold")
            continue
        ok, why = guardrails.check_cart_item(p, chosen, i["quantity"])
        if not ok:
            problems.append(why.split(": ", 1)[-1])
        lines.append({"product": p["name"], "option": i["option"], "quantity": i["quantity"], "price": p["price"]})
    subtotal = round(sum(line["price"] * line["quantity"] for line in lines), 2)
    rules = business.get("checkout") or {}
    shipping = 0.0 if not lines or subtotal >= rules.get("free_shipping_from", 0) else rules.get("standard_shipping", 0.0)
    return {"lines": lines, "subtotal": subtotal, "shipping": shipping, "total": round(subtotal + shipping, 2),
            "problems": problems}


def place_order(customer_id: str, data_dir=None, today=None) -> dict:
    """The checkout's Place order button. It re-checks everything in quote(), saves the order where
    list_my_orders and lookup_order find it, and empties the cart. No card, no charge: a demo."""
    data_dir = data_dir or data_dir_now()
    if not guardrails.signed_in(customer(customer_id)):
        return {"placed": False, "reason": "sign_in: sign in to place an order"}
    q = quote(customer_id, data_dir)
    if not q["lines"]:
        return {"placed": False, "reason": "empty_cart: there's nothing in the cart"}
    if q["problems"]:
        return {"placed": False, "reason": "cart_changed: " + "; ".join(q["problems"])}
    today = today or store_today()
    numbers = [int(m.group(1)) for o in orders(data_dir) if (m := re.fullmatch(r"CP-(\d+)", o["id"]))]
    names = [(f"{line['quantity']} x " if line["quantity"] > 1 else "") + line["product"] for line in q["lines"]]
    order = {"id": f"CP-{max(numbers, default=1000) + 1}", "customer_id": customer_id, "item": ", ".join(names),
             "lines": q["lines"], "subtotal": q["subtotal"], "shipping": q["shipping"],
             "total": q["total"], "status": "processing", "placed_on": today.isoformat(),
             "ships_in": (business.get("checkout") or {}).get("ships_in", ""),
             "purchased_from": (business.get("own_channels") or ["our website"])[0], "final_sale": False, "demo": True}
    if len(q["lines"]) == 1 and q["lines"][0]["option"]:
        order["variant"] = q["lines"][0]["option"]
    placed = _placed(data_dir) + [order]
    (data_dir / PLACED_FILE).write_text(json.dumps(placed, indent=1), encoding="utf-8")
    carts = _carts(data_dir)
    carts[customer_id] = []
    _save_carts(data_dir, carts)
    return {"placed": True, "order": _public(order), "quote": q}


def clear_placed_orders(customer_id: str, data_dir=None) -> int:
    """The order page's "Clear my demo orders" link: start the demo over. Returns how many it removed."""
    data_dir = data_dir or data_dir_now()
    placed = _placed(data_dir)
    keep = [o for o in placed if o["customer_id"] != customer_id]
    if len(keep) != len(placed):
        (data_dir / PLACED_FILE).write_text(json.dumps(keep, indent=1), encoding="utf-8")
    return len(placed) - len(keep)


def handoff_to_human(ctx, summary: str, order_id: str = "", urgent: bool = False) -> dict:
    ticket = create_ticket(ctx, summary=summary, order_id=order_id, urgent=urgent)
    ctx.urgent = ctx.urgent or bool(urgent)
    where = "by email" if getattr(ctx, "channel", "text") == "phone" else "here"  # a caller can't see the chat
    note = f"Tell the customer a specialist will reply {where}; don't promise a time."
    if not helpdesk.support_is_open():
        hours = (business.get("support_hours") or {}).get("text", "")
        note = (f"Support is closed right now{f' (open {hours})' if hours else ''}. Tell the customer a specialist "
                f"will reply {where} when Support opens; don't promise a time.")
    return {"handed_off": True, "ticket_id": ticket["id"], "note": note}


def create_ticket(ctx, summary: str, order_id: str = "", urgent: bool = False) -> dict:
    """The hand-off backend: the only function that knows where hand-offs go.
    Today that's the built-in help desk (agent/helpdesk.py, the /desk page).
    To use Chatwoot, Zendesk or Salesforce instead, replace only this function."""
    transcript = [{"role": m["role"], "content": m["content"]} for m in ctx.transcript()
                  if m["role"] in ("user", "assistant") and m.get("content")]
    ticket = helpdesk.create(ctx.conversation_id, ctx.customer_id, summary, order_id, urgent, ctx.trace.id,
                             transcript, ctx.data_dir)
    ctx.handed_off = ticket["id"]
    return ticket


def tickets(limit: int = 50) -> list[dict]:
    return helpdesk.list_tickets(limit)


def customer_profile(customer_id: str) -> dict | None:
    """What the Help desk shows beside a ticket: the customer and their orders.

    Each order carries the return verdict from guardrails.check_return, the same check start_return
    runs, so the person on the desk sees what the code enforces (and the final-sale fix shows up here too)."""
    person = customer(customer_id)
    if person is None:
        return None
    returned = _returned_ids(data_dir_now())
    mine = []
    for o in orders():
        if o["customer_id"] == customer_id:
            o = {**o, "return_started": o["id"] in returned}
            ok, why = guardrails.check_return(o, customer_id)
            mine.append({**_public(o), "own_channel": o["purchased_from"] in business.get("own_channels"),
                         "returnable": ok, "return_note": why})
    return {**person, "orders": mine}


def use_skill(ctx, name: str) -> dict:
    """Load a skill (Unit 22). Its lines go into her instructions, not into this result: the loop adds them to the
    system prompt, because what a tool returns is information, not instructions."""
    from . import skills
    found = skills.load()
    if name not in found:
        return {"error": f"no skill called {name!r}", "skills": list(found)}
    if name not in ctx.skills:
        ctx.skills.append(name)
    return {"loaded": name, "note": "Its steps are in your instructions now."}


# ---- what the model sees (OpenAI tool schema) ----------------------------------

def _fn(name: str, description: str, properties: dict | None = None, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties or {}, "required": required or []}}}


KNOWLEDGE_TOOLS = {
    "search_help_center": (search_help_center, _fn(
        "search_help_center",
        "Search the help center. Use for any product, care, troubleshooting, shipping, returns, payment or policy question. "
        "Use the customer's key words, e.g. '{search_example}'.",
        {"query": {"type": "string", "description": "What to search for"}}, ["query"])),
    "search_products": (search_products, _fn(
        "search_products",
        "Search the product catalog: what we sell, the price, stock for each color or size, specs and customer "
        "reviews. Use for any question about buying something, e.g. '{product_example}'. Quote only the reviews it returns.",
        {"query": {"type": "string", "description": "The product or kind of thing the customer asked about; blank "
                                                   "to list what fits the filters"},
         "category": {"type": "string", "description": "Only this category"},  # the choices are filled in by available()
         "max_price": {"type": "number", "description": "Only products at this price or less, in dollars"},
         "min_price": {"type": "number", "description": "Only products at this price or more, in dollars"}}, ["query"])),
    "show_page": (show_page, _fn(
        "show_page",
        "Show the customer a button that opens a page of our site: a category (e.g. 'Knives'), one product, their "
        "cart, checkout, their orders, one order's tracking (by order number), the help center or one of its guides. "
        "Use it when they want to see, open or go to something. Set open to true only when they asked you to open "
        "or go to one page and it's clear which; then the chat opens it for them. If it isn't clear which page, ask.",
        {"page": {"type": "string", "description": "The page: a category or product name, 'cart', 'checkout', "
                                                   "'orders', 'help center', a guide's title, or an order number"},
         "open": {"type": "boolean", "description": "true: open the page now, because the customer asked to open it"}},
        ["page"])),
}

ACTION_TOOLS = {
    "list_my_orders": (list_my_orders, _fn("list_my_orders", "List the signed-in customer's orders.")),
    "lookup_order": (lookup_order, _fn(
        "lookup_order", "Get one of the signed-in customer's orders by order number (e.g. {order_example}).",
        {"order_id": {"type": "string"}}, ["order_id"])),
    "start_return": (start_return, _fn(
        "start_return", "Start a return for one of the signed-in customer's orders. The system checks eligibility; "
        "if it refuses, explain the reason and the alternative it gives.",
        {"order_id": {"type": "string"}, "reason": {"type": "string"}}, ["order_id"])),
    "request_credit": (request_credit, _fn(
        "request_credit", "Ask for store credit on one of the signed-in customer's orders, for a small problem the help "
        "center offers credit for. Pass the amount the customer asked for. The system decides: it goes through, waits "
        "for a person on Support, or is refused with a reason.",
        {"order_id": {"type": "string"}, "amount": {"type": "number", "description": "In dollars, as the customer asked"},
         "reason": {"type": "string", "description": "What went wrong, in the customer's words"}}, ["order_id", "amount"])),
    "add_to_cart": (add_to_cart, _fn(
        "add_to_cart", "Put a product in the signed-in customer's cart when they ask. No yes needed when it's clear which "
        "product, color or size and how many; if any of that is unclear, ask first. It adds to what's already in the cart: when they "
        "give how many they want in all of something that may be there already, use set_cart_quantity. The system "
        "checks stock. It never checks out.",
        {"product": {"type": "string", "description": "The product's name from search_products"},
         "option": {"type": "string", "description": "The color, size or other option, if the product has them"},
         "quantity": {"type": "integer", "description": "How many (default 1)"}}, ["product"])),
    "view_cart": (view_cart, _fn("view_cart", "What's in the signed-in customer's cart, and the subtotal.")),
    "remove_from_cart": (remove_from_cart, _fn(
        "remove_from_cart", "Take one item out of the signed-in customer's cart when they ask. If more than one item "
        "could be the one they mean (e.g. two colors), ask which first.",
        {"product": {"type": "string", "description": "The product's name, as in the cart"},
         "option": {"type": "string", "description": "Its color, size or other option, if it has one"}}, ["product"])),
    "set_cart_quantity": (set_cart_quantity, _fn(
        "set_cart_quantity", "Change how many of one item are in the signed-in customer's cart when they ask: "
        "the quantity is how many in all, not how many more. "
        "The system checks the limit and stock. To take an item out, use remove_from_cart.",
        {"product": {"type": "string", "description": "The product's name, as in the cart"},
         "option": {"type": "string", "description": "Its color, size or other option, if it has one"},
         "quantity": {"type": "integer", "description": "How many they want in the cart in all"}}, ["product", "quantity"])),
    "handoff_to_human": (handoff_to_human, _fn(
        "handoff_to_human", "Pass the conversation to a human Support specialist. Collect the order number and what "
        "happened or was already tried first, unless it's urgent.",
        {"summary": {"type": "string", "description": "One line: the problem and what was already tried"},
         "order_id": {"type": "string", "description": "The order it is about, if any"},
         "urgent": {"type": "boolean"}}, ["summary"])),
}


SKILL_TOOLS = {  # only with the Skills switch on (Unit 22)
    "use_skill": (use_skill, _fn(
        "use_skill", "Load one of the skills listed in your instructions, by its name, before you help with it. "
        "Its steps then join your instructions.",
        {"name": {"type": "string", "description": "The skill's name, as listed"}}, ["name"])),
}


def _examples() -> dict:
    """The examples in the tool descriptions, from business.yaml (examples:), so they fit your store."""
    ex = business.get("examples") or {}
    orders = _db()["orders"]
    return {"search_example": ex.get("search", "the product and what's wrong"),
            "product_example": ex.get("product", "the product name"),
            "order_example": ex.get("order") or (orders[0]["id"] if orders else "the order number")}


def available(switches, channel: str = "text", guest: bool = False) -> dict:
    """The tools this chat gets. A guest's has none that touch an account (guardrails.ACCOUNT_TOOLS)."""
    tools = {}
    if switches.knowledge:
        tools.update(KNOWLEDGE_TOOLS)
        if not catalog():  # a store without products.json can't quote prices
            tools.pop("search_products")
        if channel == "phone" or not shop_pages():  # a phone call has no screen; a store without shop: has no pages
            tools.pop("show_page")
    if switches.tools:
        tools.update(ACTION_TOOLS)
        if not catalog():  # nothing to put in a cart
            for name in ("add_to_cart", "view_cart", "remove_from_cart", "set_cart_quantity"):
                tools.pop(name)
    if guest:
        tools = {name: tool for name, tool in tools.items() if name not in guardrails.ACCOUNT_TOOLS}
    if getattr(switches, "skills", False) and switches.instructions and not switches.prompt:
        tools.update(SKILL_TOOLS)  # skills come out of agent/prompt.md, so a playground prompt has none
    ex = _examples()
    out = {}
    for name, (fn, schema) in tools.items():
        f = schema["function"]
        out[name] = (fn, {**schema, "function": {**f, "description": f["description"].format(**ex)}})
    if "search_products" in out:  # the categories, as a list the model must pick from: it can't make one up
        fn, schema = out["search_products"]
        params = json.loads(json.dumps(schema["function"]["parameters"]))
        params["properties"]["category"]["enum"] = list(dict.fromkeys(p["category"] for p in catalog()))
        out["search_products"] = (fn, {**schema, "function": {**schema["function"], "parameters": params}})
    return out


CHANGES_THINGS = ("start_return", "request_credit", "handoff_to_human", "add_to_cart", "remove_from_cart", "set_cart_quantity")  # the tools that write: each checks rules in code
