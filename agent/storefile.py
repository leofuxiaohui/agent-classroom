"""Your own store's customers and orders, changed from the CRM instead of by hand (MAKE_IT_YOURS.md).

orders.csv is your order export: an upload replaces it whole, after the same checks scripts/check_store.py runs, and the
old file is kept in live/. customers.csv is what you typed in the CRM: a customer with no order yet, or a new name or email.
It wins over the names in orders.csv, so the next upload doesn't undo your edit. Copper Pot has neither: its records are the
course's, and the lessons count on them.
"""
import csv
import io
import math
import re
import threading
import uuid
from datetime import date, datetime, timezone

from . import hosted
from .config import STORE

CUSTOMERS = STORE.orders.with_name("customers.csv")
NEED = {"order_id", "customer_id", "customer_name", "item", "total", "status", "purchased_from"}
STATUSES = {"delivered", "shipped", "processing", "cancelled"}
MAX_BYTES = 5_000_000
_lock = threading.Lock()


def editable() -> bool:
    """Only your own store, and only when its orders are a CSV."""
    return bool(STORE.name) and STORE.orders.suffix == ".csv" and not hosted.HOSTED


def rows_of(text: str) -> list[dict]:
    return [{k.strip().lower(): (v or "").strip() for k, v in row.items() if isinstance(k, str) and not isinstance(v, list)}
            for row in csv.DictReader(text.lstrip("\ufeff").splitlines())]


def missing_columns(rows: list[dict]) -> list[str]:
    return sorted(NEED - set(rows[0] if rows else ()))


def order_problems(rows: list[dict]) -> list[str]:
    """What's wrong with an order export, one line each, naming the row. Row 1 is the header."""
    errors, seen = [], {}
    if rows and not {"delivered_on", "delivered_days_ago"} & set(rows[0]):
        errors.append("add a delivered_on column (2026-11-03) or delivered_days_ago (12)")
    for n, row in enumerate(rows, 2):
        oid, status, when, ago = (row.get(k, "") for k in ("order_id", "status", "delivered_on", "delivered_days_ago"))
        if not oid:
            errors.append(f"row {n}: no order_id")
        elif oid.upper() in seen:
            errors.append(f"row {n}: order number {oid} used twice (row {seen[oid.upper()]} has it too)")
        seen.setdefault(oid.upper(), n)
        if row.get("customer_id", "") in ("", "guest"):
            errors.append(f"row {n}: no customer_id" if not row.get("customer_id") else f"row {n}: customer_id can't be guest")
        if status.lower() not in STATUSES:
            errors.append(f"row {n}: status '{status}' (use one of: {', '.join(sorted(STATUSES))})")
        try:
            if not 0 <= float(row.get("total") or 0) < math.inf:
                errors.append(f"row {n}: total '{row['total']}' should be 0 or more")
        except ValueError:
            errors.append(f"row {n}: total '{row['total']}' isn't a number (no $ sign)")
        if when:
            try:
                date.fromisoformat(when if re.fullmatch(r"\d{4}-\d{2}-\d{2}", when) else "")
            except ValueError:
                errors.append(f"row {n}: delivered_on '{when}' should look like 2026-11-03")
        if ago and not ago.isdigit():
            errors.append(f"row {n}: delivered_days_ago '{ago}' should be a whole number, like 12")
        if status.lower() == "delivered" and not (when or ago):
            errors.append(f"row {n}: delivered, but no delivered_on date. The return window needs it")
        if row.get("final_sale", "").lower() not in ("", "yes", "no", "y", "n", "true", "false", "1", "0"):
            errors.append(f"row {n}: final_sale '{row['final_sale']}' (use yes or no)")
    return errors


# ---- customers you typed in ------------------------------------------------------------------

def _typed() -> dict[str, dict]:
    if not CUSTOMERS.exists():
        return {}
    return {r["customer_id"]: {"id": r["customer_id"], "name": r["name"], "email": r["email"]}
            for r in rows_of(CUSTOMERS.read_text(encoding="utf-8-sig")) if r.get("customer_id")}


def with_customers(db: dict) -> dict:
    """The order file's customers with yours on top: your name and email win, and the ones with no order come last."""
    typed = _typed()
    known = [typed.pop(c["id"], c) for c in db["customers"]]
    return {**db, "customers": known + list(typed.values())}


def save_customer(name: str, email: str, everyone: list[dict], customer_id: str = "") -> dict:
    """Add a customer (no id), or change one's name and email. everyone is tools.customers()."""
    name, email = " ".join(name.split())[:80], email.strip()[:120]
    if not name:
        raise ValueError("A customer needs a name.")
    if email and not re.fullmatch(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+", email):
        raise ValueError("That email doesn't look right.")
    if email and any(c["id"] != customer_id and (c.get("email") or "").lower() == email.lower() for c in everyone):
        raise ValueError("Another customer has that email.")
    person = {"id": customer_id or "cust_" + uuid.uuid4().hex[:8], "name": name, "email": email}
    with _lock:
        typed = {**_typed(), person["id"]: person}
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["customer_id", "name", "email"])
        w.writerows([c["id"], c["name"], c["email"]] for c in typed.values())
        _write(CUSTOMERS, out.getvalue())
    return person


# ---- a new order export ------------------------------------------------------------------------

def check(text: str, current: dict) -> dict:
    """What an upload would do, before it does it. current is tools._db()."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        return {"problems": ["The file is over 5 MB."]}
    rows = rows_of(text)
    if not rows:
        return {"problems": ["No orders in it. The first row names the columns, then one row per order."]}
    if gone := missing_columns(rows):
        return {"problems": [f"Missing columns: {', '.join(gone)}"]}
    if problems := order_problems(rows):
        return {"problems": problems[:12], "more": max(0, len(problems) - 12)}
    ids = {r["order_id"].upper() for r in rows}
    return {"problems": [], "orders": len(rows), "customers": len({r["customer_id"] for r in rows}),
            "now": len(current["orders"]), "dropped": sum(o["id"].upper() not in ids for o in current["orders"])}


def replace_orders(text: str, current: dict) -> dict:
    """Swap orders.csv for this one, and keep the old file in live/."""
    with _lock:
        said = check(text, current)
        if said["problems"]:
            raise ValueError(said["problems"][0])
        if STORE.orders.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
            said["backup"] = f"orders-{stamp}.csv"
            (STORE.live / said["backup"]).write_bytes(STORE.orders.read_bytes())
        _write(STORE.orders, text.lstrip("\ufeff"))
    return said


def _write(path, text: str) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8", newline="")
    tmp.replace(path)
