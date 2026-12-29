// Usage telemetry on the hosted site (agent/telemetry.py). The server adds this file only to pages it counts: not on a
// laptop, not for the owner, not for a crawler. Here it also stays quiet for a test browser (navigator.webdriver).
// track(name, { u: unit, l: lesson, d: detail, r: referrer }) sends one event to POST /api/e with sendBeacon: it never
// waits, never retries, and keeps no cookie or id of its own. The events are named in telemetry.CLIENT on the server.
// On Vercel (data-vercel) it also loads Vercel Web Analytics' page-view script, which keeps no cookies either.
(() => {
  // A page with an element id="track" (the tree's song name, the help desk) has a window.track of its own: that's not us.
  if (navigator.webdriver || typeof window.track === "function") return;
  const me = document.currentScript;
  const send = (n, p = {}) => {
    try {
      const body = JSON.stringify({ n, u: p.u || "", l: p.l || 0, d: String(p.d ?? "").slice(0, 160), r: p.r || "" });
      if (!navigator.sendBeacon?.("/api/e", new Blob([body], { type: "text/plain" })))
        fetch("/api/e", { method: "POST", body, keepalive: true }).catch(() => {});
    } catch {}
  };
  window.track = send;

  if (me && me.hasAttribute("data-vercel")) {
    window.va = window.va || function () { (window.vaq = window.vaq || []).push(arguments); };
    const s = document.createElement("script"); s.src = "/_vercel/insights/script.js"; s.defer = true; document.head.appendChild(s);
  }

  // The page, and where this visit came from: a campaign's utm_source, else another site's host (never the full address).
  const q = new URLSearchParams(location.search);
  let ref = "";
  if (q.get("utm_source")) ref = "utm:" + q.get("utm_source").toLowerCase().replace(/[^a-z0-9.-]/g, "").slice(0, 60);
  else { try { const h = new URL(document.referrer).hostname; if (h && h !== location.hostname) ref = h.toLowerCase(); } catch {} }
  send("page", { d: location.pathname.slice(0, 160), r: ref });

  // Errors in the page's scripts: the message and the file:line, at most 5 a page. A page-to-page view transition
  // (style.css) that the browser skips, on a second click or a resize, rejects a promise of its own: nothing broke, so
  // it isn't counted (27 of the first week's 34 page errors). Nor is the browser's notice that a ResizeObserver changed a
  // size it watches (Penny's chat does): it finishes in the next frame.
  let errs = 0;
  const NOISE = /^Skipping view transition|^Transition was (skipped|aborted)|^ResizeObserver loop/;
  const err = (msg, where) => {
    if (NOISE.test(String(msg))) return;
    if (errs++ < 5) send("js_error", { d: `${String(msg).slice(0, 110)} @ ${where} ${location.pathname}` });
  };
  addEventListener("error", (e) => { if (e.message) err(e.message, `${(e.filename || "").split("/").pop()}:${e.lineno || 0}`); });
  addEventListener("unhandledrejection", (e) => err(e.reason?.message || e.reason || "rejected", "promise"));

  // A person, not a bot that only loads the page: the first tap, key or scroll, or 10 seconds with the page in view.
  // Once a page, and only which of the four it was. A script's own events (isTrusted false) don't count.
  // click, not pointerdown: a finger's scroll starts with a pointerdown too.
  let seen = 0, since = 0, wait = 0, met = false;
  const inView = () => (seen + (since ? performance.now() - since : 0)) / 1000;
  const SIGNS = { click: "tap", keydown: "key", wheel: "scroll", touchmove: "scroll" };
  const person = (sign) => {
    if (met) return;
    met = true;
    clearTimeout(wait);
    for (const t in SIGNS) removeEventListener(t, signed, true);
    send("person", { d: `${sign} ${location.pathname}` });
  };
  const signed = (e) => { if (e.isTrusted) person(SIGNS[e.type]); };
  for (const t in SIGNS) addEventListener(t, signed, { capture: true, passive: true });
  const watch = () => {
    clearTimeout(wait);
    if (document.visibilityState === "visible") {
      since = since || performance.now();
      if (!met) wait = setTimeout(() => person("10s"), Math.max(0, 10 - inView()) * 1000);
    } else if (since) { seen += performance.now() - since; since = 0; }
  };
  watch();
  addEventListener("visibilitychange", watch);

  // The home page: what a visitor pressed (once each), and as they leave, how long it was in view and the furthest
  // section they reached. Never what they typed.
  if (location.pathname === "/") {
    const PRESS = [["#ld-go", "start"], ["#ld-end-go", "start-end"], ["[data-go]", "start-top"], ["#curriculum a.ld-btn", "first-lesson"],
      ["#ld-chips button", "penny-question"], ["#ld-k-chips button", "kai-question"], ["#how-it-works a, #how-it-works button", "tour"],
      ["#ld-stages a", "unit"], ["#ld-stages summary, #ld-all", "units-list"], ["#paths a", "path"], ["#faq summary", "faq"],
      ['a[href="/signin"]', "sign-in"], ['a[href^="/art"]', "art"], ['a[href^="/tools"]', "playground"], ['a[href^="/blog"]', "blog"],
      ["form button", ""], ["a, button, summary", "other"]];  // a form's own button: its submit says it
    const pressed = new Set();
    const press = (what) => { if (!pressed.has(what)) { pressed.add(what); send("home", { d: `press ${what}` }); } };
    addEventListener("click", (e) => {
      const hit = e.isTrusted && e.target instanceof Element && PRESS.find(([sel]) => e.target.closest(sel));
      if (hit && hit[1]) press(hit[1]);
    }, true);
    addEventListener("submit", (e) => {
      const what = { "ld-form": "penny-typed", "ld-k-form": "kai-typed" }[e.target.id];
      if (what) press(what);
    }, true);
    let far = 0, names = ["hero"], told = "", times = 0;
    addEventListener("DOMContentLoaded", () => {
      const parts = [...document.querySelectorAll("main > section")];
      names = parts.map((el, i) => el.id || (i ? "end" : "hero"));
      if (!("IntersectionObserver" in window)) return;
      // Reached: its top is past the lower part of the screen, so a sliver at the bottom doesn't count.
      const io = new IntersectionObserver((all) => { for (const x of all) if (x.isIntersecting) far = Math.max(far, parts.indexOf(x.target)); },
                                          { rootMargin: "0px 0px -40% 0px" });
      parts.forEach((el) => io.observe(el));
    });
    addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") return;
      const s = inView(), d = `left ${s < 10 ? "0-10s" : s < 30 ? "10-30s" : s < 120 ? "30s-2m" : s < 300 ? "2-5m" : "5m+"} ${names[far] || "hero"}`;
      if (d !== told && times++ < 5) send("home", { d: told = d });  // back again, and further: the report keeps the furthest
    });
  }

  // Speed for 1 load in 4: the largest paint and the layout shift, sent once when the page is hidden.
  if (Math.random() < 0.25 && "PerformanceObserver" in window) {
    let lcp = 0, cls = 0, sent = false;
    try { new PerformanceObserver((l) => { for (const e of l.getEntries()) lcp = e.startTime; }).observe({ type: "largest-contentful-paint", buffered: true }); } catch {}
    try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; }).observe({ type: "layout-shift", buffered: true }); } catch {}
    addEventListener("visibilitychange", () => {
      if (document.visibilityState !== "hidden" || sent || !lcp) return;
      sent = true;
      send("vitals", { d: `lcp=${Math.round(lcp)} cls=${cls.toFixed(3)} ${location.pathname}` });
    });
  }
})();
