// The sign-in box (the hosted site only): Continue with Google, or with email (one email with a link and a 6-digit
// code, no password), then "You're in". It opens over the page where you are, as a box on a laptop and a sheet from the
// bottom on a phone, so you stay in your lesson: the first-XP card in a lesson and the sidebar's "Save your XP" open it
// (web/account.js). /signin shows the same steps on a page of their own (seo.py). Its words echo the home page's
// hero: Build it. Break it. Keep it. A page may give its own title and last button (o.title, o.back: the Gesture Tree's
// Sign in to send your photos). The server side is agent/accounts.py; UAT.md row 749.
window.SignInBox = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const G = '<svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true"><path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/><path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.33-1.58-5.04-3.7H.96v2.33A9 9 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.96 10.72a5.4 5.4 0 0 1 0-3.44V4.95H.96a9 9 0 0 0 0 8.1l3-2.33z"/><path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58A9 9 0 0 0 .96 4.95l3 2.33C4.67 5.16 6.66 3.58 9 3.58z"/></svg>';
  const MAIL = (n) => `<svg viewBox="0 0 24 24" width="${n}" height="${n}" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>`;
  const WAIT = 30;  // seconds before "send it again"

  // One look on every page, light in the Dark look too (a light box over a dimmed page), so its colors are its own.
  const CSS = `
.sbx-dim { position: fixed; inset: 0; z-index: 900; background: rgba(20, 33, 61, .5); animation: sbx-fade .18s ease-out; }
.sbx { --ink: #1f1f27; position: fixed; z-index: 901; left: 50%; top: 50%; transform: translate(-50%, -50%); width: min(440px, calc(100vw - 32px));
  max-height: calc(100dvh - 32px); overflow: auto; box-sizing: border-box; background: #fffdf8; color: var(--ink); border: 2.5px solid var(--ink);
  border-radius: 22px; box-shadow: 6px 7px 0 var(--ink); text-align: center; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  animation: sbx-pop .22s cubic-bezier(.2, .9, .3, 1.2); }
.sbx.inline { position: static; transform: none; width: 100%; max-width: 460px; max-height: none; margin: 0 auto; animation: none; }
.sbx * { box-sizing: border-box; }
.sbx-grab { display: none; }
.sbx-x { position: absolute; right: 10px; top: 10px; z-index: 2; width: 40px; height: 40px; border-radius: 50%; border: 0; background: rgba(255,255,255,.9);
  font-size: 24px; line-height: 1; color: var(--ink); cursor: pointer; }
.sbx-x:hover { background: #fff; }
.sbx-hero { position: relative; padding: 26px 24px 18px; background-color: #f7f2e8; border-bottom: 2.5px solid var(--ink);
  background-image: radial-gradient(#d9cfbd 1.2px, transparent 1.2px); background-size: 16px 16px; text-align: left; overflow: hidden; }
.sbx .sbx-hero :is(h1, h2) { margin: 0; font-size: 38px; line-height: 1.02; font-weight: 850; letter-spacing: -.055em; color: var(--ink); text-transform: none; }
.sbx .sbx-hero :is(h1, h2) span { display: block; width: fit-content; margin: 0 0 7px; white-space: nowrap; }
.sbx .sbx-hero :is(h1, h2) .bk, .sbx .sbx-hero :is(h1, h2) .kp { padding: 1px 10px 5px; border: 2.2px solid var(--ink); border-radius: 9px; box-shadow: 2px 3px 0 var(--ink); }
.sbx .sbx-hero :is(h1, h2) .bk { background: #f9c5c9; } .sbx .sbx-hero :is(h1, h2) .kp { background: #a7e8c5; margin-bottom: 0; }
.sbx-hero img { position: absolute; right: 14px; bottom: -6px; width: 120px; height: 120px; object-fit: contain; pointer-events: none; }
/* a page's own title (o.title) is longer: it wraps beside the picture */
.sbx .sbx-hero :is(h1, h2) span.own { white-space: normal; width: auto; max-width: calc(100% - 118px); font-size: 30px; line-height: 1.08; }
.sbx-body { padding: 22px 26px 18px; }
.sbx h3 { margin: 0 0 6px; font-size: 26px; line-height: 1.15; font-weight: 800; letter-spacing: -.02em; color: var(--ink); text-transform: none; }
.sbx-sub { margin: 0 0 14px; font-size: 16px; line-height: 1.45; color: #4e514e; }
.sbx-xp { display: inline-flex; align-items: center; gap: 6px; margin: 0 0 16px; padding: 5px 14px; border-radius: 999px; background: #fff6e0; border: 1.5px solid #f1d58a;
  font-size: 15px; font-weight: 700; color: #7a4b00; }
.sbx-go { display: flex; align-items: center; justify-content: center; gap: 12px; width: 100%; min-height: 52px; margin: 0 0 10px; padding: 0 16px; border-radius: 14px;
  font: inherit; font-size: 17px; font-weight: 700; line-height: 1.2; text-decoration: none; cursor: pointer; }
.sbx-go.g { background: #0f766e; color: #fff; border: 2.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); }
.sbx-go.g:hover { background: #0b625b; } .sbx-go.g:active { transform: translate(2px, 2px); box-shadow: 1px 1px 0 var(--ink); }
.sbx-go.g[disabled] { opacity: .6; cursor: default; }
.sbx-go .chip { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 7px; background: #fff; flex: none; }
.sbx-go.e { background: #fff; color: var(--ink); border: 1.5px solid var(--ink); }
.sbx-go.e:hover { background: #f7f2e8; }
.sbx-link { display: inline-block; min-height: 40px; margin: 2px 0 0; padding: 8px; border: 0; background: none; font: inherit; font-size: 15px; font-weight: 650;
  color: #4e514e; text-decoration: underline; cursor: pointer; }
.sbx-link.back { color: #0f766e; text-decoration: none; }
.sbx-legal { margin: 8px 0 0; font-size: 13px; line-height: 1.45; color: #6b6e6b; } .sbx-legal a { color: #4e514e; }
.sbx label { display: block; margin: 0 0 6px; text-align: left; font-size: 14px; font-weight: 700; color: var(--ink); }
.sbx input { display: block; width: 100%; min-height: 52px; margin: 0 0 12px; padding: 0 16px; border: 2px solid var(--ink); border-radius: 14px; background: #fff;
  font: inherit; font-size: 17px; color: var(--ink); }
.sbx input:focus { outline: none; box-shadow: 0 0 0 4px #b9e3da; }
.sbx input.code { font-size: 30px; font-weight: 800; letter-spacing: .5em; text-align: center; padding-left: calc(16px + .5em); font-variant-numeric: tabular-nums; }
.sbx-err { margin: -4px 0 12px; padding: 8px 12px; border-radius: 10px; background: #fdecea; color: #8a1c12; font-size: 14px; line-height: 1.4; text-align: left; }
.sbx-env { display: grid; place-items: center; width: 84px; height: 84px; margin: 6px auto 12px; border-radius: 50%; background: #fff6e0; border: 2.5px solid var(--ink);
  box-shadow: 3px 3px 0 var(--ink); color: var(--ink); }
.sbx-resend { margin: 0; font-size: 14px; color: #6b6e6b; } .sbx-resend button { border: 0; background: none; padding: 4px; font: inherit; font-weight: 700; color: #0f766e; text-decoration: underline; cursor: pointer; }
.sbx-resend button[disabled] { color: #8b8e8b; text-decoration: none; cursor: default; }
.sbx-done { position: relative; width: 96px; height: 96px; margin: 6px auto 10px; }
.sbx-done img, .sbx-done .ini { width: 96px; height: 96px; border-radius: 50%; border: 3px solid var(--ink); background: #fde9c8; display: grid; place-items: center; font-size: 40px; font-weight: 800; }
.sbx-done i { position: absolute; right: -2px; bottom: 2px; width: 34px; height: 34px; border-radius: 50%; background: #0f766e; color: #fff; border: 3px solid #fffdf8;
  font: 900 18px/28px system-ui, sans-serif; font-style: normal; }
.sbx-bits { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
.sbx-bits i { position: absolute; top: -16px; width: 8px; height: 14px; border-radius: 2px; animation: sbx-fall 1.6s ease-in forwards; }
.sbx [hidden] { display: none !important; }
.sbx-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
@keyframes sbx-fade { from { opacity: 0; } }
@keyframes sbx-pop { from { opacity: 0; transform: translate(-50%, -46%) scale(.97); } }
@keyframes sbx-up { from { transform: translateY(100%); } }
@keyframes sbx-fall { to { transform: translateY(260px) rotate(320deg); opacity: 0; } }
@media (max-width: 600px) {
  .sbx:not(.inline) { left: 0; right: 0; top: auto; bottom: 0; transform: none; width: 100%; max-height: calc(100dvh - 24px); border-radius: 22px 22px 0 0;
    border-bottom: 0; box-shadow: 0 -4px 0 rgba(31,31,39,.18); padding-bottom: env(safe-area-inset-bottom, 0px); animation: sbx-up .26s cubic-bezier(.2, .9, .3, 1); }
  .sbx:not(.inline) .sbx-grab { display: block; position: absolute; left: 50%; top: 8px; z-index: 3; width: 44px; height: 5px; margin-left: -22px; border-radius: 9px; background: #cbbfa8; }
  .sbx-hero { padding: 26px 18px 16px; } .sbx .sbx-hero :is(h1, h2) { font-size: 34px; } .sbx-hero img { width: 104px; height: 104px; right: 6px; }
  .sbx-body { padding: 16px 20px 20px; }
}
@media (prefers-reduced-motion: reduce) { .sbx, .sbx-dim, .sbx-bits i { animation: none !important; } .sbx-bits { display: none; } }
`;
  let styled = false;
  const style = () => {
    if (styled) return;
    styled = true;
    document.head.insertAdjacentHTML("beforeend", `<style id="sbx-css">${CSS}</style>`);
  };

  // What this browser would keep: its XP and the units done (web/xp.js keeps them in learn.*).
  function holds() {
    let xp = 0, units = 0;
    try {
      xp = Object.values(JSON.parse(localStorage.getItem("learn.xp") || "{}")).reduce((a, n) => a + (Number(n) || 0), 0);
      for (let i = 0; i < localStorage.length; i++) if (localStorage.key(i).startsWith("learn.done.")) units++;
    } catch {}
    return { xp, units };
  }

  function face() {
    let look = ""; try { look = localStorage.getItem("cl.face") || ""; } catch {}
    return `/static/art/${/^you(-[a-z]+)?$/.test(look) ? look : "you"}-paper.svg`;
  }

  // The four steps in one box; show() turns one on.
  function html(o) {
    const { xp, units } = holds();
    const keep = [xp && `⚡ ${xp} XP`, units && `${units} unit${units > 1 ? "s" : ""} done`].filter(Boolean).join(" · ");
    const H = o.inline ? "h1" : "h2";
    return `${o.inline ? "" : '<span class="sbx-grab" aria-hidden="true"></span><button type="button" class="sbx-x" data-close aria-label="Close">×</button>'}
<section data-step="pick">
  <div class="sbx-hero"><${H} id="sbx-h">${o.title ? `<span class="kp own">${esc(o.title)}</span>` : '<span>Build it.</span><span class="bk">Break it.</span><span class="kp">Keep it.</span>'}</${H}>
    <img src="/static/art/penny/wave.webp" alt="" width="120" height="120"></div>
  <div class="sbx-body">
    ${o.error ? `<p class="sbx-err" role="alert">${esc(o.error)}</p>` : ""}
    ${keep ? `<p class="sbx-xp">${keep}</p>` : ""}
    <a class="sbx-go g" data-google href="/auth/google/start?next=${encodeURIComponent(o.next)}"><span class="chip">${G}</span>Continue with Google</a>
    ${o.email ? `<button type="button" class="sbx-go e" data-to="email">${MAIL(20)}Continue with email</button>` : ""}
    ${o.inline ? "" : '<button type="button" class="sbx-link" data-close>Maybe later</button>'}
    <p class="sbx-legal">By signing in, you agree to our <a href="/terms">Terms</a> and <a href="/privacy">Privacy</a>.</p>
  </div>
</section>
<section data-step="email" hidden><div class="sbx-body" style="padding-top:34px">
  <h3 id="sbx-email-h">Continue with email</h3><p class="sbx-sub">We'll send a sign-in link and a code. No password.</p>
  <form data-form="email" novalidate><label for="sbx-email">Your email</label>
    <input id="sbx-email" type="email" name="email" autocomplete="email" inputmode="email" spellcheck="false" required>
    <p class="sbx-err" role="alert" hidden></p>
    <button type="submit" class="sbx-go g">Email me a sign-in link</button></form>
  <button type="button" class="sbx-link back" data-to="pick">← Other ways to sign in</button>
</div></section>
<section data-step="code" hidden><div class="sbx-body" style="padding-top:34px">
  <div class="sbx-env">${MAIL(40)}</div>
  <h3 id="sbx-code-t">Check your email</h3><p class="sbx-sub">We sent a link and a code to <b data-email></b>. Press the link, or type the code here.</p>
  <form data-form="code" novalidate><label for="sbx-code" class="sbx-sr">The 6-digit code</label>
    <input id="sbx-code" class="code" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="7" placeholder="······" aria-describedby="sbx-code-h">
    <p class="sbx-err" role="alert" hidden></p>
    <button type="submit" class="sbx-go g">Sign in</button></form>
  <p class="sbx-resend" id="sbx-code-h">Nothing yet? Look in spam, or <button type="button" data-resend disabled>send it again</button><span data-wait></span>.</p>
  <button type="button" class="sbx-link back" data-to="email">← Use another email</button>
</div></section>
<section data-step="done" hidden><div class="sbx-bits" aria-hidden="true"></div><div class="sbx-body" style="padding-top:34px">
  <div class="sbx-done"><img src="${face()}" alt="" width="96" height="96"><i aria-hidden="true">✓</i></div>
  <h3 id="sbx-done-t" data-hi>You're in!</h3>
  <form data-form="done" novalidate><span data-ask hidden><label for="sbx-name">What should Kai call you?</label>
    <input id="sbx-name" name="name" maxlength="40" autocomplete="given-name" placeholder="Your first name"></span>
    <button type="submit" class="sbx-go g">${esc(o.back || (o.inline ? "Continue the course" : "Back to the lesson"))}</button></form>
</div></section>`;
  }

  // Build a box: `inline` puts it in `into` (the /signin page); else it opens over the page.
  function build(o) {
    style();
    const box = document.createElement("div");
    box.className = "sbx" + (o.inline ? " inline" : "");
    if (!o.inline) { box.setAttribute("role", "dialog"); box.setAttribute("aria-modal", "true"); box.setAttribute("aria-labelledby", "sbx-h"); }
    box.innerHTML = html(o);
    const $ = (s) => box.querySelector(s);
    let email = "", timer = null, dim = null, before = document.activeElement;

    const show = (step) => {
      box.querySelectorAll("[data-step]").forEach((s) => { s.hidden = s.dataset.step !== step; });
      if (!o.inline) box.setAttribute("aria-labelledby", { pick: "sbx-h", email: "sbx-email-h", code: "sbx-code-t", done: "sbx-done-t" }[step]);
      box.scrollTop = 0;
      const first = { email: "#sbx-email", code: "#sbx-code", done: "#sbx-name" }[step];
      setTimeout(() => (first && $(first) && !$(first).closest("[hidden]") ? $(first) : box.querySelector(`[data-step="${step}"] a, [data-step="${step}"] button`))?.focus(), 30);
    };
    const err = (form, text) => { const p = form.querySelector(".sbx-err"); p.textContent = text || ""; p.hidden = !text; };
    const busy = (form, on) => { const b = form.querySelector('[type="submit"]'); b.disabled = on; };
    const post = async (url, body) => {
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => null);
      const data = r ? await r.json().catch(() => ({})) : {};
      return { ok: !!r && r.ok, data, said: !r ? "The site didn't answer. Check your connection and try again." : typeof data.detail === "string" ? data.detail : `Something went wrong (${r.status}).` };
    };
    const countdown = () => {
      let left = WAIT;
      const btn = $("[data-resend]"), wait = $("[data-wait]");
      btn.disabled = true;
      clearInterval(timer);
      const tick = () => {
        wait.textContent = left > 0 ? ` in 0:${String(left).padStart(2, "0")}` : "";
        if (left-- <= 0) { clearInterval(timer); btn.disabled = false; }
      };
      tick(); timer = setInterval(tick, 1000);
    };
    const send = async (form) => {
      busy(form, true); err(form, "");
      const r = await post("/api/auth/email", { email, next: o.next });
      busy(form, false);
      if (!r.ok) { err(form, r.said); return false; }
      box.querySelectorAll("[data-email]").forEach((b) => { b.textContent = email; });
      return true;
    };

    box.addEventListener("click", (e) => {
      const to = e.target.closest("[data-to]");
      if (to) { show(to.dataset.to); return; }
      if (e.target.closest("[data-close]")) close();
      if (e.target.closest("[data-resend]")) {
        const form = $('[data-form="code"]');
        send(form).then((sent) => { if (sent) { countdown(); err(form, ""); $("#sbx-code").value = ""; $("#sbx-code").focus(); } });
      }
    });
    $('[data-form="email"]').addEventListener("submit", async (e) => {
      e.preventDefault();
      const form = e.currentTarget, typed = $("#sbx-email").value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(typed)) { err(form, "Type the email you'd like to sign in with, like you@example.com."); $("#sbx-email").focus(); return; }
      email = typed.toLowerCase();
      if (await send(form)) { show("code"); countdown(); }
    });
    const code = $("#sbx-code");
    code.addEventListener("input", () => {
      const d = code.value.replace(/\D/g, "").slice(0, 6);
      if (code.value !== d) code.value = d;
      if (d.length === 6) $('[data-form="code"]').requestSubmit();
    });
    $('[data-form="code"]').addEventListener("submit", async (e) => {
      e.preventDefault();
      const form = e.currentTarget, d = code.value.replace(/\D/g, "");
      if (d.length !== 6) { err(form, "The code has 6 digits."); code.focus(); return; }
      busy(form, true); err(form, "");
      const r = await post("/api/auth/email/verify", { email, code: d });
      busy(form, false);
      if (!r.ok) { err(form, r.said); code.select(); return; }
      o.next = o.inline ? (r.data.next && r.data.next !== "/" ? r.data.next : o.next) : o.next;
      done();
    });
    $('[data-form="done"]').addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = $("#sbx-name").value.trim();
      if (name) await fetch("/api/me/name", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) }).catch(() => {});
      sessionStorage.removeItem("account.reloaded");
      // A fresh load: your account's progress merges into this browser (web/account.js), and the page draws with it.
      if (o.inline || location.pathname + location.search !== o.next) location.assign(o.next); else location.reload();
    });

    async function done() {
      clearInterval(timer);
      const me = await fetch("/api/me").then((r) => r.json()).catch(() => ({}));
      if (me.name) $("[data-hi]").textContent = `You're in, ${me.name.split(" ")[0]}!`;
      else $("[data-ask]").hidden = false;
      if (me.picture) { const img = $(".sbx-done img"); img.referrerPolicy = "no-referrer"; img.src = me.picture; img.addEventListener("error", () => { img.src = face(); }, { once: true }); }
      const bits = $(".sbx-bits");
      bits.innerHTML = Array.from({ length: 18 }, (_, i) => `<i style="left:${(i * 53) % 100}%;background:${["#f59e0b", "#0f766e", "#ec4899", "#38bdf8", "#a78bfa"][i % 5]};animation-delay:${(i % 6) * 60}ms"></i>`).join("");
      show("done");
    }

    const trap = (e) => {
      if (e.key === "Escape" && !o.inline) { e.preventDefault(); close(); return; }
      if (e.key !== "Tab" || o.inline) return;
      const all = [...box.querySelectorAll("a, button, input")].filter((x) => !x.disabled && !x.closest("[hidden]") && x.offsetParent !== null);
      if (!all.length) return;
      const [first, last] = [all[0], all[all.length - 1]];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    function close() {
      clearInterval(timer);
      document.removeEventListener("keydown", trap);
      box.remove(); dim?.remove();
      document.documentElement.style.overflow = "";
      o.onclose?.();
      before?.focus?.();
    }

    if (o.inline) {
      o.into.replaceChildren(box);
    } else {
      dim = document.createElement("div");
      dim.className = "sbx-dim";
      dim.addEventListener("click", close);
      document.body.append(dim, box);
      document.documentElement.style.overflow = "hidden";
    }
    document.addEventListener("keydown", trap);
    if (!o.inline) show("pick");
    return { box, close, show };
  }

  const here = () => location.pathname + location.search;
  return {
    // Over the page where you are; you come back to it signed in.
    open: (o = {}) => build({ next: here(), ...o, inline: false }),
    // On a page of its own (/signin), in `into`.
    mount: (into, o = {}) => build({ next: "/units", ...o, into, inline: true }),
  };
})();
