// Sign in (Google, or email with a link and a code) on the hosted site, so your course progress follows you to any
// browser (agent/accounts.py). The box itself is web/signin-box.js; this file decides when it's offered: the
// sidebar's "Save your N XP" once you have some, a card under your first right answer (ask(), from lesson.js), a row
// when you come back on a later day (back(), in a unit and on the unit list), and Your progress.
// On a laptop /api/me says offered: false, and this draws nothing: progress stays in this browser, as it always did.
//
// What follows you: the course's own keys in localStorage (learn.*, kai.*: lessons done, XP, days, answers),
// and cl.face, the face you picked.
// Signed in, this page merges them with your account's saved copy when it opens, then saves again after each change.
// The merge keeps the most progress from either side: the higher score, the bigger number, every day and every key.
window.Account = (() => {
  const STILL = !!document.currentScript?.hasAttribute("data-still");  // a free tool's quiz: merge, but never reload the page
  const SYNC = /^((learn|kai)\.|cl\.face$)/;  // and your face (Your progress), so the home bar shows it on any device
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
  Storage.prototype.setItem = function (k, v) {
    set.call(this, k, v);
    if (this !== localStorage) return;
    if (SYNC.test(k)) later();
    if (k === "learn.xp" && me.offered && !me.signed_in) drawSide();  // the sidebar's "Save your N XP" counts up
    if (k === "cl.agent" && me.signed_in && String(v).trim() && String(v).trim() !== me.name) rename(String(v));  // named on the Help desk
  };
  Storage.prototype.removeItem = function (k) { remove.call(this, k); if (this === localStorage && SYNC.test(k)) later(); };
  addEventListener("visibilitychange", () => { if (document.hidden && timer) save(true); });

  async function sync() {
    const saved = await fetch("/api/me/progress").then((r) => (r.ok ? r.json() : { keys: {} })).then((b) => b.keys || {}, () => ({}));
    const here = mine(), both = merge(here, saved);
    let changed = false;
    for (const [k, v] of Object.entries(both)) if (here[k] !== v) { set.call(localStorage, k, v); changed = true; }
    if (JSON.stringify(both) !== JSON.stringify(saved)) await save();
    // Progress came from your account: draw the page again with it (once: the next load finds them equal).
    if (changed && !STILL && !sessionStorage.getItem("account.reloaded")) {
      sessionStorage.setItem("account.reloaded", "1");
      location.reload();
    } else sessionStorage.removeItem("account.reloaded");
  }


  const xp = () => { try { return Object.values(JSON.parse(localStorage.getItem("learn.xp") || "{}")).reduce((a, n) => a + (Number(n) || 0), 0); } catch { return 0; } };
  const open = (o = {}) => (window.SignInBox ? window.SignInBox.open({ email: !!me.email, ...o }) : location.assign(`/signin?next=${encodeURIComponent(location.pathname + location.search)}`));

  // The sidebar: signed out, a "Save your N XP" row in the level card once you have some (none before: nothing to
  // lose yet); signed in, where it's saved, and Sign out.
  function drawSide() {
    const side = document.getElementById("side-acct"), card = document.getElementById("side-xp");
    if (!side) return;
    const n = me.offered && !me.signed_in ? xp() : 0;
    side.hidden = !me.offered || (!me.signed_in && !n);
    side.classList.toggle("save", !!n);
    card?.classList.toggle("save", !!n);
    side.innerHTML = !me.offered ? "" : me.signed_in
      ? `<span class="acct-in" title="${esc(me.email)}">Saved to ${esc(me.name || me.email)}</span><button type="button" class="acct-out" data-signout>Sign out</button>`
      : n ? `<button type="button" class="acct-keep" data-signin><span>Save your ${n} XP</span></button>` : "";  // no G: email works too
  }

  function draw() {
    drawSide();
    for (const box of document.querySelectorAll("[data-account]")) {
      box.hidden = !me.offered;
      box.classList.toggle("in", !!me.signed_in);
      box.innerHTML = !me.offered ? "" : me.signed_in ? chip()
        : `<button type="button" class="acct-go" data-signin>Sign in to save your progress</button>`;  // Google or email: the box asks
    }
    for (const d of document.querySelectorAll(".acct-chip")) wire(d);
  }
  // One listener for the buttons drawn above, however often they're drawn again.
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-signin]")) { e.preventDefault(); open(); }
    else if (e.target.closest("[data-signout]")) signOut();
  });

  // Under your first right answer in a lesson (lesson.js), once: what you'd keep, and the box one press away.
  // Not now, or any later answer, and it doesn't come back (signin.asked, this browser only).
  function ask(into) {
    if (!me.offered || me.signed_in || !into || localStorage.getItem("signin.asked")) return;
    set.call(localStorage, "signin.asked", "1");
    window.track?.("ask", { d: "first shown" });
    const n = xp(), card = document.createElement("div");
    card.className = "acct-ask";
    card.innerHTML = `<img src="/static/art/kai-paper.svg" alt="" width="52" height="52"><b>Save your ${n} XP</b>
      <p>Sign in and it's on your phone tomorrow too. Google or email, no password.</p>
      <span class="acct-ask-go"><button type="button" class="acct-ask-yes" data-signin>Save my progress</button><button type="button" class="acct-ask-no">Not now</button></span>`;
    card.querySelector(".acct-ask-no").addEventListener("click", () => { card.remove(); window.track?.("ask", { d: "first later" }); });
    card.querySelector(".acct-ask-yes").addEventListener("click", () => window.track?.("ask", { d: "first save" }));
    into.append(card);
    // Above the lesson's answer bar (sticky at the foot), so a phone sees it before Continue.
    const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    setTimeout(() => card.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" }), 250);
  }

  // Back on a later day, after 6 hours away (here(), below), with a unit done or 50 XP, and signed out: one row above
  // what you came for (the owner, 2026-12-30). Once a day; it goes with either button or your next lesson, and two Not nows end it for good
  // (signin.back, this browser only). signin.out remembers that the last page found you signed out, so the row is
  // there from the first draw; without it, it comes with /api/me, unless you've already pressed or scrolled.
  const dayOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const load = (k, or) => { try { return JSON.parse(localStorage.getItem(k)) ?? or; } catch { return or; } };
  let row = "", touched = false, counted = false;  // row: "" not asked yet, "on" on the page, "off" done for this page
  for (const t of ["pointerdown", "keydown"]) addEventListener(t, () => { touched = true; }, { once: true, capture: true });
  // When you were last here, and when you came back after 6 hours away (signin.here, this browser only). A new date
  // alone isn't a return: the row came up in the middle of a learner's evening as their clock passed midnight
  // (2027-01-01). The usage report counts a return the same way (BACK_HOURS). Without it yet, an earlier day is enough.
  const AWAY = 6 * 3600e3, JUST_BACK = 15 * 60e3;
  const earlierDay = () => load("learn.days", []).some((d) => d < dayOf(new Date()));
  function here() {
    const now = Date.now(), was = load("signin.here", {});
    const away = was.seen ? now - was.seen >= AWAY : earlierDay();
    if (!away && now - was.seen < 60e3) return;
    set.call(localStorage, "signin.here", JSON.stringify({ seen: now, back: away ? now : was.back || 0 }));
  }
  here();
  for (const t of ["pointerdown", "keydown", "scroll"]) addEventListener(t, here, { passive: true, capture: true });
  const justBack = () => Date.now() - (load("signin.here", {}).back || 0) < JUST_BACK;
  function backHtml() {
    const today = dayOf(new Date()), was = load("signin.back", {}), n = xp();
    const units = Object.keys(localStorage).filter((k) => k.startsWith("learn.done.")).length;
    if (was.day === today || was.no >= 2 || !earlierDay() || !justBack() || !(units || n >= 50)) return "";
    const one = !units || units === 1, got = units ? `${units} unit${one ? "" : "s"} done` : `${n} XP earned`;
    return `<aside class="acct-back" aria-label="Save your progress"><img src="/static/art/kai-paper.svg" alt="" width="44" height="44">
      <div><b>Welcome back! ${got}.</b><p>${one ? "It's" : "They're"} saved only in this browser. Sign in to keep ${one ? "it" : "them"} on any device.</p></div>
      <span class="acct-ask-go"><button type="button" class="acct-ask-yes" data-signin data-askback="save">Save my progress</button><button type="button" class="acct-ask-no" data-askback="later">Not now</button></span></aside>`;
  }
  // Counted once, when the row is up and /api/me has said you're signed out, whichever comes last.
  function countBack() {
    if (row !== "on" || counted || !me.offered || me.signed_in) return;
    counted = true;
    window.track?.("ask", { d: "back shown" });
  }
  // The row's HTML for a page about to draw (lesson.js), once a page load; "" when it isn't due.
  function back() {
    if (row || me.signed_in || !(me.offered || localStorage.getItem("signin.out"))) return "";
    const html = backHtml();
    if (!html) return "";
    row = "on";
    set.call(localStorage, "signin.back", JSON.stringify({ ...load("signin.back", {}), day: dayOf(new Date()) }));
    set.call(localStorage, "signin.asked", "1");  // the card under a right answer would ask the same thing again
    countBack();
    return html;
  }
  function placeBack() {
    const at = document.querySelector("#lesson .du-card, .un > .un-path");  // a unit, or the unit list
    const html = at && !document.querySelector(".acct-back") && back();
    if (!html) return;
    at.insertAdjacentHTML("beforebegin", html);
    document.querySelector(".du-top.hello")?.classList.remove("hello", "settle");  // the row says Welcome back
    document.querySelector(".du-hello")?.remove();
  }
  function dropBack() { row = "off"; document.querySelector(".acct-back")?.remove(); }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-askback]");
    if (!b) return;
    if (b.dataset.askback === "later") { const was = load("signin.back", {}); set.call(localStorage, "signin.back", JSON.stringify({ ...was, no: (was.no || 0) + 1 })); }
    window.track?.("ask", { d: `back ${b.dataset.askback}` });
    dropBack();
  });

  // Signed in on Your progress: your Google photo, your name and "Progress saved", in one chip. Its menu has your email
  // (kept off the page, which may be on a shared screen), Edit name and Sign out.
  const pic = (cls) => me.picture
    ? `<img class="${cls}" src="${esc(me.picture)}" alt="" width="34" height="34" referrerpolicy="no-referrer" data-ini="${esc(initial())}">`
    : `<span class="${cls} acct-ini" aria-hidden="true">${esc(initial())}</span>`;
  const initial = () => ((me.name || me.email || "?").trim()[0] || "?").toUpperCase();
  const chip = () => `<details class="acct-chip"><summary aria-label="${esc(me.name || me.email)}: your account">${pic("acct-pic")}`
    + `<span class="acct-chip-t"><b>${esc(me.name || me.email)}</b><small>✓ Progress saved</small></span><span class="acct-car" aria-hidden="true">▾</span></summary>`
    + `<div class="acct-menu"><p class="acct-mail">${esc(me.email)}</p>`
    + `<button type="button" class="acct-item" data-edit>Edit name</button>`
    + `<form class="acct-name" hidden><label for="acct-name-in">Your name</label><input id="acct-name-in" name="name" maxlength="40" autocomplete="name" value="${esc(me.name || "")}">`
    + `<small>Shown on your progress and on the Help desk. Leave it blank for your Google name.</small>`
    + `<span class="acct-name-go"><button type="submit" class="acct-save">Save</button><button type="button" class="acct-cancel" data-cancel>Cancel</button></span></form>`
    + `<button type="button" class="acct-item" data-signout>Sign out</button></div></details>`;
  function wire(d) {
    const form = d.querySelector(".acct-name"), edit = d.querySelector("[data-edit]"), input = form.querySelector("input");
    const close = () => { form.hidden = true; edit.hidden = false; };
    edit.addEventListener("click", () => { form.hidden = false; edit.hidden = true; input.focus(); input.select(); });
    form.querySelector("[data-cancel]").addEventListener("click", () => { input.value = me.name || ""; close(); edit.focus(); });
    form.addEventListener("submit", async (e) => { e.preventDefault(); await rename(input.value); d.open = false; });
    document.addEventListener("click", (e) => { if (d.open && !d.contains(e.target)) { d.open = false; close(); } });
    d.addEventListener("keydown", (e) => { if (e.key === "Escape" && d.open) { d.open = false; close(); d.querySelector("summary").focus(); } });
    for (const img of d.querySelectorAll("img.acct-pic")) img.addEventListener("error", () => img.replaceWith(Object.assign(document.createElement("span"), { className: "acct-pic acct-ini", textContent: img.dataset.ini })));
  }

  // One name: the one you set here or on the Help desk, saved to your account, the desk's (cl.agent) kept in step.
  async function rename(text) {
    const r = await fetch("/api/me/name", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: text }) }).catch(() => null);
    if (!r || !r.ok) return;
    me.name = (await r.json()).name;
    set.call(localStorage, "cl.agent", me.name);
    draw();
    dispatchEvent(new Event("account:name"));  // Your progress draws its card again with the name
  }

  // Signed in with a Google photo, it's one more face to pick (web/faces.js reads cl.photo); signed out, it goes.
  function photo() {
    const was = localStorage.getItem("cl.photo") || "", now = (me.signed_in && me.picture) || "";
    if (now === was) return;
    if (now) { set.call(localStorage, "cl.photo", now); window.TEAM_LOOKS && (window.TEAM_LOOKS.photo = "Your photo"); }
    else { remove.call(localStorage, "cl.photo"); if (window.TEAM_LOOKS) delete window.TEAM_LOOKS.photo; }
    dispatchEvent(new Event("account:name"));  // Your progress draws its card again, with the face to pick
  }

  async function signOut() {
    if (timer) await save();
    await fetch("/api/auth/signout", { method: "POST" }).catch(() => {});
    // This browser keeps what it has; the account keeps its copy for the next sign-in.
    location.reload();
  }

  // A free tool's badge you signed in to keep (web/tools/quiz.js left it here, good for an hour): it's yours now. The
  // better score stays, and sync() saves it with the rest.
  function claim() {
    try {
      const p = JSON.parse(localStorage.getItem("quiz.pending") || "null");
      if (!p) return;
      remove.call(localStorage, "quiz.pending");
      if (!/^[a-z]{1,20}$/.test(p.key) || !(Date.now() - p.at < 3600e3)) return;
      const k = `learn.tool.${p.key}`, now = JSON.stringify({ got: p.got, of: p.of, at: new Date(p.at).toISOString() });
      set.call(localStorage, k, pick(localStorage.getItem(k), now));
    } catch {}
  }

  const ready = (async () => {
    const parsed = document.readyState === "loading" ? new Promise((r) => addEventListener("DOMContentLoaded", r, { once: true })) : null;
    if (localStorage.getItem("signin.out")) (parsed || Promise.resolve()).then(() => { if (document.querySelector(".un")) placeBack(); });  // a unit draws its own
    me = await fetch("/api/me").then((r) => (r.ok ? r.json() : { offered: false })).catch(() => ({ offered: false }));
    await parsed;  // the answer can come before the page's own [data-account] boxes are there (a quick reload)
    if (me.signed_in) {
      const desk = (localStorage.getItem("cl.agent") || "").trim();
      // A name you gave on the Help desk before signing in becomes your account's, if it has none of its own yet;
      // otherwise the account's name is the desk's too.
      if (desk && desk !== me.name && me.name === me.google_name) await rename(desk);
      else if (me.name && desk !== me.name) set.call(localStorage, "cl.agent", me.name);
    }
    photo();
    draw();
    if (me.offered && !me.signed_in) {
      set.call(localStorage, "signin.out", "1");
      if (!row && !touched && scrollY < 40) placeBack();
      countBack();
    } else { remove.call(localStorage, "signin.out"); dropBack(); }
    if (me.signed_in) { claim(); await sync(); }
  })();

  return { merge, pick, me: () => me, open, ask, back, ready };
})();
