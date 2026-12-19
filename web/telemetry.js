// Usage telemetry on the hosted site (agent/telemetry.py). The server adds this file only to pages it counts: not on a
// laptop, not for the owner, not for a crawler. Here it also stays quiet for a test browser (navigator.webdriver).
// track(name, { u: unit, l: lesson, d: detail, r: referrer }) sends one event to POST /api/e with sendBeacon: it never
// waits, never retries, and keeps no cookie or id of its own. The events are named in telemetry.CLIENT on the server.
// On Vercel (data-vercel) it also loads Vercel's page-view and speed scripts, which keep no cookies either.
(() => {
  if (navigator.webdriver || window.track) return;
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
    window.si = window.si || function () { (window.siq = window.siq || []).push(arguments); };
    for (const src of ["/_vercel/insights/script.js", "/_vercel/speed-insights/script.js"]) {
      const s = document.createElement("script"); s.src = src; s.defer = true; document.head.appendChild(s);
    }
  }

  // The page, and where this visit came from: a campaign's utm_source, else another site's host (never the full address).
  const q = new URLSearchParams(location.search);
  let ref = "";
  if (q.get("utm_source")) ref = "utm:" + q.get("utm_source").toLowerCase().replace(/[^a-z0-9.-]/g, "").slice(0, 60);
  else { try { const h = new URL(document.referrer).hostname; if (h && h !== location.hostname) ref = h.toLowerCase(); } catch {} }
  send("page", { d: location.pathname.slice(0, 160), r: ref });

  // Errors in the page's scripts: the message and the file:line, at most 5 a page.
  let errs = 0;
  const err = (msg, where) => { if (errs++ < 5) send("js_error", { d: `${String(msg).slice(0, 110)} @ ${where} ${location.pathname}` }); };
  addEventListener("error", (e) => { if (e.message) err(e.message, `${(e.filename || "").split("/").pop()}:${e.lineno || 0}`); });
  addEventListener("unhandledrejection", (e) => err(e.reason?.message || e.reason || "rejected", "promise"));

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
