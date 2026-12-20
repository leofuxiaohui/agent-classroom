// The store's header and product pages: the cart's count, the search button, and the product page's Add to cart
// with its bar at the bottom on a phone.
// Who is signed in is you, the customer the chat serves (localStorage "cl.customer"),
// so a kettle you add here and one Penny adds land in the same cart.
// The server checks stock again (tools.shop_add): a sold-out color can't get in by editing this page.
(() => {
  const who = () => localStorage.getItem("cl.customer") || "cust_you";
  // The count shows twice: on the Cart link, and on the cart icon a phone shows instead.
  const counts = document.querySelectorAll("[data-cart-n]");

  // What the cart held when you opened this page, so the cart page can mark what changed since: an item Penny just
  // added from here lights up when the chat takes you there. The cart page keeps it from then on (web/cart.js).
  // sessionStorage: this tab only, and gone when it closes. It can be blocked, so every use is in a try.
  const label = (i) => (i.option ? `${i.product} (${i.option})` : i.product);
  window.cpCartSeen = {
    get: () => { try { return JSON.parse(sessionStorage.getItem(`cp.cart.seen.${who()}`)); } catch { return null; } },
    set: (c) => { try { sessionStorage.setItem(`cp.cart.seen.${who()}`, JSON.stringify(Object.fromEntries(c.items.map((i) => [label(i), i.quantity])))); } catch {} },
    label,
  };

  async function drawCount(first) {
    if (!counts.length) return;
    const c = await (await fetch(`/api/cart?customer_id=${encodeURIComponent(who())}`)).json();
    if (first === true && !document.getElementById("cart")) window.cpCartSeen.set(c);
    const n = (c.items || []).reduce((sum, i) => sum + i.quantity, 0);
    counts.forEach((el) => {
      el.textContent = n;
      el.hidden = !n;
      el.setAttribute("aria-label", `${n} in the cart`);
    });
  }

  // The store nav underlines where you are: Cart covers checkout, Help center covers the articles and /shop#help.
  function here() {
    const p = location.pathname;
    const on = /^\/(cart|checkout)/.test(p) ? "/cart" : p.startsWith("/orders") ? "/orders"
      : p.startsWith("/articles") || (p === "/shop" && location.hash === "#help") ? "/shop#help" : p.startsWith("/shop") ? "/shop#shop" : "";
    document.querySelectorAll('.shop-head nav a').forEach((a) => {
      if (a.getAttribute("href") === on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
  }
  here();
  addEventListener("hashchange", here);

  // On a phone the search box hides behind the search button, which opens it and puts the cursor in it. On the
  // store's home page the button is a link to the help center's own box (the page has one search box, not two).
  const head = document.querySelector(".shop-head"), find = document.getElementById("shop-find");
  if (find?.tagName === "A") find.addEventListener("click", () => setTimeout(() => document.querySelector(".help-search input")?.focus({ preventScroll: true })));
  else find?.addEventListener("click", () => {
    const open = head.classList.toggle("find");
    find.setAttribute("aria-expanded", open);
    if (open) head.querySelector(".shop-search input").focus();
  });

  // On a phone the store's links and its search open from a menu button by the bag. Search help in it does what the
  // search button did (that button is hidden there): opens the header's box, or takes you to the help center's.
  const menu = document.getElementById("shop-menu");
  const shut = (open) => { head.classList.toggle("menu-open", open); menu.setAttribute("aria-expanded", open); };
  if (menu) {
    menu.addEventListener("click", (e) => { e.stopPropagation(); shut(!head.classList.contains("menu-open")); });
    head.querySelector("[data-find]")?.addEventListener("click", () => { shut(false); find?.click(); });
    head.querySelectorAll("nav a").forEach((a) => a.addEventListener("click", () => shut(false)));
    document.addEventListener("click", (e) => { if (!e.target.closest("#shop-nav")) shut(false); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && head.classList.contains("menu-open")) { shut(false); menu.focus(); } });
  }

  // The "Demo store" pill: hovering shows what it means (CSS); a tap or a click keeps it open until you tap elsewhere.
  const pill = document.getElementById("shop-pill");
  const tip = (open) => { head.classList.toggle("demo-open", open); pill.setAttribute("aria-expanded", open); };
  pill?.addEventListener("click", (e) => { e.stopPropagation(); tip(!head.classList.contains("demo-open")); });
  if (pill) {
    document.addEventListener("click", () => tip(false));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") tip(false); });
  }

  const form = document.getElementById("pp-buy");
  let said = () => {};  // the bar's own answer, set below when there's a bar
  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const out = document.getElementById("pp-added");
    const option = form.querySelector("input[name=option]:checked")?.value || "";
    if (form.dataset.kind && !option) {
      out.className = "pp-added bad";
      out.textContent = `Pick a ${form.dataset.kind} first.`;
      // From the bar, the choices are up the page: take you there.
      if (e.submitter?.closest("#pp-bar")) form.querySelector(".pp-opts")?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    const r = await (await fetch("/api/cart/add", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ customer_id: who(), product: form.dataset.product, option,
        quantity: Number(form.quantity.value) }) })).json();
    out.className = `pp-added ${r.added ? "ok" : "bad"}`;
    if (r.added) {
      out.innerHTML = `Added to your cart. <a href="/cart">View cart</a> · <a href="/checkout">Checkout</a>`;
      window.dispatchEvent(new Event("cart-changed"));
    } else {
      // The rule's own words, e.g. "out_of_stock: ... back in about 3 weeks".
      const why = r.reason.replace(/^\w+: /, "");
      out.textContent = why[0].toUpperCase() + why.slice(1);
    }
    // The bar says it too: the box's own message is up the page, out of sight.
    if (e.submitter?.closest("#pp-bar")) said(r);
  });

  // The bar at the bottom (phones only, by CSS): it shows while the page's own Add button is out of view,
  // with your color or size, and its button submits the same form.
  const bar = document.getElementById("pp-bar"), add = form?.querySelector(".pp-add");
  if (bar && add) {
    const opt = document.getElementById("pp-bar-opt");
    const pick = () => {
      const o = form.querySelector("input[name=option]:checked")?.value;
      opt.textContent = o ? ` · ${o}` : form.dataset.kind ? ` · pick a ${form.dataset.kind}` : "";
    };
    form.addEventListener("change", pick);
    pick();
    said = (r) => {
      const btn = bar.querySelector("button");
      if (r.added) {
        opt.innerHTML = ` · Added · <a href="/cart">View cart</a>`;
        btn.textContent = "✓ Added";
        setTimeout(() => { btn.textContent = "Add to cart"; }, 1800);
      } else opt.textContent = ` · ${r.reason.replace(/^\w+: /, "")}`;
    };
    // Penny's button, in the bar: on a phone her bubble floated over the words above it. It wears the bubble's own
    // face (web/widget.js draws it) and opens the same chat; the bubble steps aside while the bar shows (CSS).
    const pen = document.getElementById("pp-penny");
    const dress = () => {
      const launch = document.getElementById("cl-launch"), face = launch?.querySelector(".face");
      if (!pen || !face) return;
      const current = pen.querySelector(".face img"), next = face.querySelector("img");
      if (current && next) {
        pennyPortrait(current, next.getAttribute("src"), !matchMedia("(prefers-reduced-motion: reduce)").matches);
        return;
      }
      pen.innerHTML = face.outerHTML + (launch.querySelector(".cl-on")?.outerHTML || "");
      pen.hidden = false;
    };
    pen?.addEventListener("click", () => document.getElementById("cl-launch")?.click());
    // Follow the chat button when it opens, closes or falls asleep.
    addEventListener("load", () => {
      dress();
      const launch = document.getElementById("cl-launch");
      if (launch) new MutationObserver(dress).observe(launch, { childList: true, attributeFilter: ["data-pose"] });
    });
    // Once the page's own Add button has gone by, up off the screen: the first screen is the picture, the name and
    // the price, with no bar saying the price again over your color (the iOS Simulator pass, 2026-12-18). Below it
    // you meet the button itself. Read on scroll, not by an IntersectionObserver: a flick from above the button to
    // past it never crosses the screen's edge with it in view, so the observer never fired and the bar never came.
    let was = null;
    const check = () => {
      const gone = add.getBoundingClientRect().bottom <= 0;
      if (gone === was) return;
      was = gone;
      bar.hidden = !gone;
      if (gone) dress();
      document.body.classList.toggle("pp-bar-on", gone);
    };
    let ask = 0;
    const soon = () => { if (!ask) ask = requestAnimationFrame(() => { ask = 0; check(); }); };
    addEventListener("scroll", soon, { passive: true });
    addEventListener("resize", soon);
    check();
  }

  // The chat says when Penny added something, or when you sign in as someone else.
  window.addEventListener("cart-changed", () => drawCount());
  drawCount(true);
})();
