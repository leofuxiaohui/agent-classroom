// The store's cart (/cart), checkout (/checkout) and orders (/orders) pages. Each page has one of the boxes below.
// The customer is the one the chat serves: you, or whoever you signed in as in its ··· menu (localStorage "cl.customer").
// A demo store: there's no card to enter and nothing is charged. The server works out every price and
// shipping again (tools.quote, tools.place_order); this page only shows what it says.
// Penny has no tool that places an order: she can fill the cart, and the customer clicks Place order.
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // An empty cart (or checkout): a picture, what to do next, and a chip that asks Penny
  // in the chat (widget.js handles data-ask).
  const ASK_ADD = "Add the gooseneck kettle in white to my cart.";
  const emptyCard = (bot, line) => `<div class="cart-empty"><img src="/static/art/shop/gooseneck-kettle.svg" alt="" width="96" height="96">
    <div><h2>Your cart is empty</h2><p>${line}</p>
    <p class="cart-empty-btns"><a class="shop-btn" href="/shop#shop">Browse the shop</a>
    <button type="button" class="cart-ask" data-ask="${esc(ASK_ADD)}" title="Asks ${esc(bot)} in the chat">Ask ${esc(bot)} to add one</button></p></div></div>`;
  // A guest on a page that needs an account: Sign in makes them you (widget.js handles data-sign-in).
  const signInCard = (bot, line) => `<div class="cart-empty"><div><h2>Sign in first</h2><p>${line}</p>
    <p class="cart-empty-btns"><button type="button" class="shop-btn" data-sign-in>Sign in</button>
    <span>or pick a name in ${esc(bot)}'s ··· menu</span></p></div></div>`;
  const money = (n) => `$${Number(n).toFixed(2)}`;
  const who = () => localStorage.getItem("cl.customer") || "cust_you";
  const post = async (url, body) => (await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ customer_id: who(), ...body }) })).json();
  const changed = () => window.dispatchEvent(new Event("cart-changed"));
  const reason = (r) => String(r).replace(/^\w+: /, "");  // the rule's own words, without its code
  // 1 to 10, the most check_cart_item allows. A line saved with more (before that check counted the whole line) shows
  // its real number, so the menu never says 1 when the cart holds 12; checkout won't take it until you lower it.
  const qtyMenu = (n, i) => `<select class="cart-qty" data-i="${i}" aria-label="How many">${
    [...Array.from({ length: 10 }, (_, k) => k + 1), ...(n > 10 ? [n] : [])].map((k) =>
      `<option${k === n ? " selected" : ""}>${k}</option>`).join("")}</select>`;

  // Where money would change hands, say plainly that it won't (the pill by the store's name says it everywhere else)
  // It's the one place on the page that says so, so it stands out: amber, with a label of its own.
  const demoNote = `<p class="demo-note" role="note"><span class="demo-tag">Demo</span><span><b>This is a demo store.</b> There's no card to enter, and nothing is charged.</span></p>`;

  // ---- /cart ----
  const cartBox = document.getElementById("cart");
  if (cartBox) {
    const bot = cartBox.dataset.assistant;
    // What changed since you last saw the cart (on this page, or the page you came from): lit up for a moment, with
    // a word on it, so after Penny adds, removes or changes something you can see what she did.
    const Seen = window.cpCartSeen || { get: () => null, set: () => {}, label: (i) => i.product };
    const draw = (c, q) => {
      const before = Seen.get();
      Seen.set(c);
      const mark = (i) => !before ? "" : !(Seen.label(i) in before) ? "Added" : before[Seen.label(i)] !== i.quantity ? `Now ${i.quantity}` : "";
      const now = new Set(c.items.map(Seen.label));
      const gone = before ? Object.keys(before).filter((k) => !now.has(k)) : [];
      const goneNote = gone.length ? `<p class="cart-gone" role="status">Taken out: ${gone.map(esc).join(", ")}</p>` : "";
      if (!c.items.length) {
        cartBox.innerHTML = `${goneNote}${emptyCard(bot, "Open a product and click <b>Add to cart</b>, or ask " + esc(bot) + " to add one for you.")}`;
        return;
      }
      const rows = c.items.map((i, n) => `<li${mark(i) ? ' class="cart-just"' : ""}><div><a href="${esc(i.url)}">${esc(i.product)}</a>${
        mark(i) ? ` <em class="cart-tag">${mark(i)}</em>` : ""}${i.option ? `<small>${esc(i.option)}</small>` : ""}</div>
        <span>${qtyMenu(i.quantity, n)} × ${money(i.price)}</span><b>${money(i.quantity * i.price)}</b>
        <button type="button" class="cart-rm" data-i="${n}" aria-label="Remove ${esc(i.product)}">Remove</button></li>`).join("");
      // Two columns: what's in the cart, and a summary card with the totals the server works out and Checkout.
      const n = c.items.reduce((sum, i) => sum + i.quantity, 0);
      const ship = q && q.lines.length ? (q.shipping ? money(q.shipping) : "Free") : "At checkout";
      cartBox.innerHTML = `${goneNote}<div class="cart-grid"><ul class="cart-lines">${rows}</ul>
        <aside class="cart-card" aria-label="Summary"><h2 class="pp-h">Summary</h2>
        <table class="co-sum"><tr><th>Subtotal (${n} ${n === 1 ? "item" : "items"})</th><td>${money(c.subtotal)}</td></tr>
        <tr><th>Shipping</th><td>${ship}</td></tr>
        ${q ? `<tr class="co-total"><th>Total</th><td>${money(q.total)}</td></tr>` : ""}</table>
        ${demoNote}<a class="shop-btn cart-go" href="/checkout">Checkout</a></aside></div>`;
    };
    const load = async () => {
      const id = encodeURIComponent(who());
      const [c, q] = await Promise.all([fetch(`/api/cart?customer_id=${id}`).then((r) => r.json()),
        fetch(`/api/checkout?customer_id=${id}`).then((r) => r.ok ? r.json() : null).catch(() => null)]);
      draw(c, q);
    };
    cartBox.addEventListener("click", async (e) => {
      const b = e.target.closest(".cart-rm");
      if (b) { await post("/api/cart/remove", { index: Number(b.dataset.i) }); changed(); }
    });
    cartBox.addEventListener("change", async (e) => {
      const s = e.target.closest(".cart-qty");
      if (s) { await post("/api/cart/quantity", { index: Number(s.dataset.i), quantity: Number(s.value) }); changed(); }
    });
    window.addEventListener("cart-changed", load);
    load();
  }

  // ---- /checkout ----
  const box = document.getElementById("checkout");
  if (box) {
    const bot = box.dataset.assistant;
    let done = false;
    const row = (label, value, cls = "") => `<tr class="${cls}"><th>${label}</th><td>${value}</td></tr>`;
    const draw = (q) => {
      if (done) return;
      if (!q.lines.length) {
        box.innerHTML = emptyCard(bot, "There's nothing to check out yet. Add something first, then come back here.");
        return;
      }
      if (q.guest) { box.innerHTML = signInCard(bot, "An order needs an account to ship to. Your cart comes with you."); return; }
      const lines = q.lines.map((l) => `<li><span>${l.quantity} × ${esc(l.product)}${l.option ? `<small>${esc(l.option)}</small>` : ""}</span>
        <b>${money(l.quantity * l.price)}</b></li>`).join("");
      box.innerHTML = `${demoNote}<div class="co-grid"><section><h2 class="pp-h">Ships to</h2>
        <p><b>${esc(q.customer)}</b>, the address on your account. Standard shipping.</p>
        <h2 class="pp-h">Payment</h2><p>No card needed.</p></section>
        <section><h2 class="pp-h">Your order</h2><ul class="co-lines">${lines}</ul>
        <table class="co-sum">${row("Subtotal", money(q.subtotal))}
        ${row("Shipping", q.shipping ? money(q.shipping) : "Free")}${row("Total", money(q.total), "co-total")}</table>
        ${q.problems.length ? `<p class="co-out bad">${esc(q.problems.join("; "))}. Change it in your <a href="/cart">cart</a>.</p>` : ""}
        <p><button type="button" class="shop-btn" id="co-place"${q.problems.length ? " disabled" : ""}>Place demo order</button></p>
        <p class="co-out" id="co-out" role="status"></p></section></div>`;
    };
    const load = async () => draw(await (await fetch(`/api/checkout?customer_id=${encodeURIComponent(who())}`)).json());

    box.addEventListener("click", async (e) => {
      if (!e.target.closest("#co-place")) return;
      e.target.disabled = true;
      const r = await post("/api/checkout", {});
      if (!r.placed) {
        e.target.disabled = false;
        const out = document.getElementById("co-out");
        out.className = "co-out bad";
        out.textContent = reason(r.reason);
        return;
      }
      done = true;
      const o = r.order;
      const ask = `Where is my order ${o.id}?`;
      box.innerHTML = `<div class="co-done"><h2>Thank you! Order <span style="white-space: nowrap">${esc(o.id)}</span> is placed.</h2>
        <p>${esc(o.item)}: ${money(o.total)}. Status: <b>${esc(o.status)}</b>;
        it ships in ${esc(o.ships_in || "a few days")}. Nothing was charged: it's a demo.</p>
        <p>${esc(bot)} can see it now. Ask in the chat:</p>
        <p class="shop-ctas"><button type="button" class="shop-btn" data-ask="${esc(ask)}">“${esc(ask)}”</button>
        <a class="shop-btn ghost" href="/orders">Your orders</a></p></div>`;
      changed();
    });
    window.addEventListener("cart-changed", load);
    load();
  }

  // ---- /orders ----
  const list = document.getElementById("orders");
  if (list) {
    const bot = list.dataset.assistant;
    const windowDays = Number(list.dataset.window) || 30;
    // Dates are the order system's own (its scans), so the page agrees with what the CRM and the chat say.
    const day = (iso, plus = 0) => { const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + plus);
      return d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" }); };
    const deliveredOn = (o) => (o.tracking?.scans || []).findLast((s) => s.status === "Delivered")?.date;
    const ago = (n) => n === 0 ? "today" : n === 1 ? "yesterday" : `${n} days ago`;
    function words(o) {
      if (o.status === "processing") return `Placed ${day(o.placed_on)}, ships in ${esc(o.ships_in)}`;
      if (o.status === "shipped") return `Shipped${o.tracking?.expected_delivery ? ` · arrives ${day(o.tracking.expected_delivery)}` : ""}`;
      if (o.status === "delivered") {
        const on = deliveredOn(o);
        return `Delivered ${ago(o.delivered_days_ago)}${o.returnable && !o.return_started && on ? ` · return by ${day(on, windowDays)}` : ""}`;
      }
      return esc(o.status[0].toUpperCase() + o.status.slice(1));
    }
    // The one thing you'd do next with each order, asked of the agent in the chat.
    function next(o) {
      if (o.status === "shipped") return ["Track", `Where is my order ${o.id}?`];
      if (o.status === "delivered" && o.returnable && !o.return_started) return ["Return", `I'd like to return order ${o.id}.`];
      return [`Ask ${bot}`, `Where is my order ${o.id}?`];
    }
    // /orders/CP-1007: one order and its carrier scans, newest first. Only the signed-in customer's own orders show.
    const one = list.dataset.order;
    const drawOne = (p) => {
      const o = p.orders.find((x) => x.id === one);
      if (!o) { list.innerHTML = `<p class="cart-empty">There's no order ${esc(one)} on this account (signed in as ${esc(p.name)}).</p>
        <p><a class="shop-btn ghost" href="/orders">All your orders</a></p>`; return; }
      const t = o.tracking || {};
      const scans = (t.scans || []).slice().reverse().map((x, i) => `<li${i === 0 ? ' class="now"' : ""}><b>${esc(x.status)}</b>
        <span>${esc(x.place || "")}</span><small>${day(x.date)}</small></li>`).join("");
      const [label, ask] = o.status === "shipped" ? [`Ask ${bot}`, `Where is my order ${o.id}?`] : next(o);  // you're on Track already
      list.innerHTML = `<div class="ord-one"><p class="shop-lead"><b>${esc(o.item)}</b>${o.variant ? ` <small>${esc(o.variant)}</small>` : ""}
        · ${money(o.total)} · <span class="ord-st ${esc(o.status)}" style="display:inline">${words(o)}</span></p>
        ${t.carrier ? `<p>${esc(t.carrier)} · tracking number <code>${esc(t.tracking_number)}</code>${t.expected_delivery
          ? ` · expected <b>${day(t.expected_delivery)}</b>` : ""}</p>` : ""}
        ${scans ? `<ol class="ord-scans">${scans}</ol>` : `<p class="cart-empty">No carrier scans yet: it hasn't shipped.</p>`}
        <p class="shop-ctas"><button type="button" class="shop-btn" data-ask="${esc(ask)}" title="Asks ${esc(bot)} in the chat">${esc(label)}</button>
        <a class="shop-btn ghost" href="/orders">All your orders</a></p></div>`;
    };
    const draw = (p) => {
      if (p.guest) { list.innerHTML = signInCard(bot, "You're browsing as a guest, so there are no orders to show."); return; }
      if (one) return drawOne(p);
      const rows = p.orders.slice().reverse().map((o) => { const [label, ask] = next(o);
        return `<li><div><b>${esc(o.id)}</b> ${esc(o.item)}${o.variant ? ` <small>${esc(o.variant)}</small>` : ""}
        <span class="ord-st ${esc(o.status)}">${words(o)}</span></div><b>${money(o.total)}</b>
        <button type="button" class="shop-btn ghost" data-ask="${esc(ask)}" title="Asks ${esc(bot)} in the chat">${esc(label)}</button></li>`; }).join("");
      list.innerHTML = `<p class="shop-lead">Signed in as ${p.you ? "you, " : ""}<b>${esc(p.name)}</b>. These are the orders
        ${esc(bot)}'s <code>list_my_orders</code> reads.</p>${rows ? `<ul class="ord-lines">${rows}</ul>` : `<p class="cart-empty">No orders yet.</p>`}
        ${p.you ? `<section class="ord-reset ${boxState}" id="ord-reset">${resetBox(boxState, p.name)}</section>` : ""}`;
      if (boxState === "done") boxState = "rest";  // "done" shows once: the next change to the store brings the box back
    };
    // Under your own orders: start the demo store over (agent/demo.py). It asks first, then says it's done.
    // Lessons and XP live in this browser and stay; the chat goes, here and on the server, so Penny starts fresh too.
    function resetBox(state, name) {
      const first = esc(String(name).split(" ")[0]);
      if (state === "ask") return `<p><b>Reset ${first}'s store?</b></p>
        <p class="ord-reset-sub">The cart empties, and your test orders, returns, tickets and chats go away. Your lessons and XP stay.</p>
        <p class="ord-reset-do"><button type="button" class="shop-btn danger" data-reset="yes">Yes, reset</button>
        <button type="button" class="shop-btn ghost" data-reset="no">Cancel</button></p>`;
      if (state === "done") return `<p class="ord-reset-done" role="status"><b>&#10003; ${first}'s store is back to the start.</b></p>`;
      return `<div><p><b>Want a clean slate?</b></p>
        <p class="ord-reset-sub">Put ${first}'s cart, orders and returns back to how the course starts.</p></div>
        <button type="button" class="shop-btn ghost" data-reset="ask">Reset ${first}'s store</button>`;
    }
    let me = "", boxState = "rest";  // rest, ask or done
    const load = async () => { const p = await (await fetch(`/api/orders?customer_id=${encodeURIComponent(who())}`)).json();
      me = p.name; draw(p); };
    list.addEventListener("click", async (e) => {
      const step = e.target.closest("[data-reset]")?.dataset.reset, box = document.getElementById("ord-reset");
      if (!step || !box) return;
      if (step !== "yes") {
        boxState = step === "ask" ? "ask" : "rest";
        box.className = `ord-reset ${boxState}`;
        box.innerHTML = resetBox(boxState, me);
        box.querySelector("button")?.focus();
        return;
      }
      e.target.disabled = true;
      await fetch("/api/demo/reset", { method: "POST" });
      Object.keys(localStorage).filter((k) => k.startsWith("cl.chat.")).forEach((k) => localStorage.removeItem(k));
      window.dispatchEvent(new Event("demo-reset"));  // the chat widget greets you again
      boxState = "done";
      changed();  // the cart badge empties, and this page redraws (load, below): the orders as shipped, the box done
    });
    window.addEventListener("cart-changed", load);  // also fires when you sign in as someone else
    load();
  }
})();
