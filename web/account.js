// Sign in with Google on the hosted site, so your course progress follows you to any browser (agent/accounts.py).
// On a laptop /api/me says offered: false, and this draws nothing: progress stays in this browser, as it always did.
//
// What follows you: the course's own keys in localStorage (learn.*, kai.*, later.*: lessons done, XP, days, answers),
// and cl.face, the face you picked.
// Signed in, this page merges them with your account's saved copy when it opens, then saves again after each change.
// The merge keeps the most progress from either side: the higher score, the bigger number, every day and every key.
window.Account = (() => {
  const SYNC = /^((learn|kai|later)\.|cl\.face$)/;  // and your face (Your progress), so the home bar shows it on any device
  const set = Storage.prototype.setItem, remove = Storage.prototype.removeItem;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  let me = { offered: false }, timer = null;

  const mine = () => {
    const out = {};
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (SYNC.test(k)) out[k] = localStorage.getItem(k);
    }
    return out;
  };
  const parse = (s) => { try { return JSON.parse(s); } catch { return s; } };
  // One key, this browser's value against the saved one: whichever holds more progress, or both put together.
  function pick(here, saved) {
    if (here === undefined || here === null) return saved;
    if (saved === undefined || saved === null || here === saved) return here;
    const a = parse(here), b = parse(saved);
    if (typeof a === "number" && typeof b === "number") return String(Math.max(a, b));
    if (Array.isArray(a) && Array.isArray(b)) {
      const all = [...new Set([...b, ...a].map((x) => JSON.stringify(x)))].map((x) => JSON.parse(x));
      if (all.every((x) => typeof x === "string")) all.sort();
      return JSON.stringify(all);
    }
    if (a && b && typeof a === "object" && typeof b === "object") {
      if ("got" in a || "got" in b) return (a.got ?? -1) >= (b.got ?? -1) ? here : saved;  // a quick check: the better score
      return JSON.stringify({ ...b, ...a });  // XP and the like: every key from both
    }
    return here;
  }
  function merge(here, saved) {
    const out = {};
    for (const k of new Set([...Object.keys(here), ...Object.keys(saved)])) out[k] = pick(here[k], saved[k]);
    return out;
  }

  async function save(keepalive = false) {
    clearTimeout(timer);
    timer = null;
    const body = JSON.stringify({ keys: mine() });
    await fetch("/api/me/progress", { method: "PUT", headers: { "Content-Type": "application/json" }, body,
      keepalive: keepalive && body.length < 60000 }).catch(() => {});
  }
  const later = () => { if (me.signed_in && !timer) timer = setTimeout(save, 3000); };

  // Every change to a course key saves it soon after (and when you leave the page), once you're signed in.
  Storage.prototype.setItem = function (k, v) { set.call(this, k, v); if (this === localStorage && SYNC.test(k)) later(); };
  Storage.prototype.removeItem = function (k) { remove.call(this, k); if (this === localStorage && SYNC.test(k)) later(); };
  addEventListener("visibilitychange", () => { if (document.hidden && timer) save(true); });

  async function sync() {
    const saved = await fetch("/api/me/progress").then((r) => (r.ok ? r.json() : { keys: {} })).then((b) => b.keys || {}, () => ({}));
    const here = mine(), both = merge(here, saved);
    let changed = false;
    for (const [k, v] of Object.entries(both)) if (here[k] !== v) { set.call(localStorage, k, v); changed = true; }
    if (JSON.stringify(both) !== JSON.stringify(saved)) await save();
    // Progress came from your account: draw the page again with it (once: the next load finds them equal).
    if (changed && !sessionStorage.getItem("account.reloaded")) {
      sessionStorage.setItem("account.reloaded", "1");
      location.reload();
    } else sessionStorage.removeItem("account.reloaded");
  }

  const G = '<svg viewBox="0 0 18 18" aria-hidden="true" width="16" height="16"><path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/><path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.33-1.58-5.04-3.7H.96v2.33A9 9 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.96 10.72a5.4 5.4 0 0 1 0-3.44V4.95H.96a9 9 0 0 0 0 8.1l3-2.33z"/><path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58A9 9 0 0 0 .96 4.95l3 2.33C4.67 5.16 6.66 3.58 9 3.58z"/></svg>';
  const start = () => `/auth/google/start?next=${encodeURIComponent(location.pathname + location.search)}`;

  function draw() {
    const side = document.getElementById("side-acct");
    if (side) {
      side.hidden = !me.offered;
      side.innerHTML = !me.offered ? "" : me.signed_in
        ? `<span class="acct-in" title="${esc(me.email)}">Saved to ${esc(me.name || me.email)}</span><button type="button" class="acct-out" data-signout>Sign out</button>`
        : `<a class="acct-btn" href="${start()}">${G}<span>Sign in to save progress</span></a>`;
    }
    for (const box of document.querySelectorAll("[data-account]")) {
      box.hidden = !me.offered;
      box.innerHTML = !me.offered ? "" : me.signed_in
        ? `<p class="acct-card"><b>Your progress is saved to your Google account</b> (${esc(me.email)}). Sign in on another browser and it's there too. <button type="button" class="acct-out" data-signout>Sign out</button></p>`
        : `<p class="acct-card"><b>Your progress lives in this browser.</b> Sign in to keep it, and to pick it up on another device. <a class="acct-btn" href="${start()}">${G}<span>Sign in with Google</span></a> <a class="acct-priv" href="/privacy">What we keep</a></p>`;
    }
    for (const b of document.querySelectorAll("[data-signout]")) b.addEventListener("click", signOut);
  }

  async function signOut() {
    if (timer) await save();
    await fetch("/api/auth/signout", { method: "POST" }).catch(() => {});
    // This browser keeps what it has; the account keeps its copy for the next sign-in.
    location.reload();
  }

  (async () => {
    const parsed = document.readyState === "loading" ? new Promise((r) => addEventListener("DOMContentLoaded", r, { once: true })) : null;
    me = await fetch("/api/me").then((r) => (r.ok ? r.json() : { offered: false })).catch(() => ({ offered: false }));
    await parsed;  // the answer can come before the page's own [data-account] boxes are there (a quick reload)
    draw();
    if (me.signed_in) await sync();
  })();

  return { merge, pick, me: () => me };
})();
