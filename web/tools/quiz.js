// The quiz under each simulator: eight questions, one at a time (workshop/tool_quiz.py, in #tqData). In the first four
// you guess, then Run it shows what the tool recorded; See it in the simulator sets the tool above to that run.
// Six right on the first try earns the tool's badge. With accounts (the hosted site) it's kept only once you sign in:
// "Sign in to keep it" leaves it in localStorage quiz.pending for an hour, so it survives the trip to Google or the link
// in the email, and web/account.js moves it to learn.tool.<key> as you come back signed in. With no accounts (a laptop),
// this browser keeps it. account.js and the sign-in box load at your first answer, not with the page.
(() => {
  const D = JSON.parse(document.getElementById("tqData").textContent), KEY = `learn.tool.${D.key}`, HOLD = "quiz.pending";
  const box = document.getElementById("quiz"), body = document.getElementById("tqBody"), dots = document.getElementById("tqDots");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const read = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
  const drop = (k) => { try { localStorage.removeItem(k); } catch {} };
  const track = (d, l = 0) => { if (typeof window.track === "function") window.track("quiz", { u: D.key, l, d }); };
  const N = D.qs.length;
  let at = 0, pick = -1, told = false, got = [];

  // ---- the account, only once it's needed ----------------------------------------------------------------------
  let loading = null;
  const script = (src, still) => new Promise((done) => {
    const s = document.createElement("script");
    s.src = src; s.onload = s.onerror = done;
    if (still) s.setAttribute("data-still", "");  // account.js: never reload this page over someone's quiz
    document.head.append(s);
  });
  const account = () => (loading = loading || script(D.signin).then(() => script(D.account, true)).then(() => window.Account?.ready)
    .then(() => window.Account?.me() || { offered: false }));

  // ---- a question ----------------------------------------------------------------------------------------------
  function bar() {
    dots.innerHTML = D.qs.map((_, i) => `<i class="${got[i] === true ? "ok" : got[i] === false ? "no" : i === at ? "on" : ""}"></i>`).join("");
  }
  function ask(focus) {
    const q = D.qs[at], run = !!q.head, right = pick === q.answer;
    bar();
    const opts = q.options.map((o, i) => told
      ? `<button type="button" disabled class="${i === q.answer ? "right" : i === pick ? "wrong" : "dim"}">${esc(o)}${i === q.answer ? ' <span aria-label="right answer">✓</span>' : i === pick ? ' <span aria-label="your pick, wrong">✗</span>' : ""}</button>`
      : `<button type="button" data-i="${i}" aria-pressed="${i === pick}">${esc(o)}</button>`).join("");
    const result = !told ? "" : `<div class="tq-run" role="status">${run ? `<div class="tq-tags">${q.tags.map(([a, b]) => `<span>${esc(a)} <b>${esc(b)}</b></span>`).join("")}</div><p class="tq-head">${esc(q.head)}</p>` : ""}`
      + `<p><b>${right ? (run ? "You called it." : "Right.") : "Not quite."}</b> ${esc(q.why)}</p></div>`;
    const see = !run ? "" : D.key === "roi"
      ? `<a class="tq-link" href="/tools/roi?${new URLSearchParams(q.show)}" target="_blank" rel="noopener">See it in the calculator ↗</a>`
      : `<button type="button" class="tq-link" data-see>See it in the simulator ↑</button>`;
    body.innerHTML = `<p class="tq-k">${run ? "Guess, then run it" : "Pick one"} · ${at + 1} of ${N}</p><p class="tq-q">${esc(q.q)}</p>`
      + `<div class="tq-o${q.options.every((o) => o.length <= 14) ? " row" : ""}" role="group" aria-label="Answers">${opts}</div>${result}<div class="tq-go">` + (told
        ? `<button type="button" class="tq-btn" data-next>${at + 1 < N ? "Next question" : "See your result"}</button>${see}`
        : `<button type="button" class="tq-btn" data-go ${pick < 0 ? "disabled" : ""}>${run ? "Run it" : "Check"}</button>`) + "</div>";
    if (focus) body.querySelector(focus)?.focus({ preventScroll: true });
  }

  // ---- the end: a badge, or another go -------------------------------------------------------------------------
  // just: you won it this second, so the badge lands, rays turn behind it and confetti flies (quiz.css), about 2 s in all.
  const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const end = (won, title, words, go, just) => {
    body.innerHTML = `<div class="tq-end${won ? just ? " just" : "" : " not"}"><span class="tq-badge"><img src="${esc(D.art)}" alt="" width="124" height="124"></span><div><h3 tabindex="-1">${esc(title)}</h3>`
      + `<p id="tqSay" role="status">${words}</p><div class="tq-go">${go}</div></div></div>`;
    body.querySelector("h3").focus({ preventScroll: true });
    if (just) setTimeout(confetti, 380);  // as the badge lands
  };
  // Paper from behind the badge: up and out, then down. The layer covers the window and clips, so nothing scrolls sideways.
  const PAPER = ["#0f766e", "#f59e0b", "#e11d48", "#3b82f6", "#22c55e", "#a855f7", "#facc15"];
  function confetti() {
    const r = body.querySelector(".tq-badge")?.getBoundingClientRect();
    if (!r || calm() || !document.body.animate) return;
    const layer = document.createElement("div");
    layer.className = "tq-confetti"; layer.setAttribute("aria-hidden", "true");
    layer.style.setProperty("--x", `${r.left + r.width / 2}px`); layer.style.setProperty("--y", `${r.top + r.height / 2}px`);
    document.body.append(layer);
    const flights = Array.from({ length: 56 }, (_, i) => {
      const bit = document.createElement("i"), way = (i / 56) * Math.PI * 2 + Math.random() * 0.3, far = 90 + Math.random() * 170;
      const x = Math.cos(way) * far, y = Math.sin(way) * far * 0.8 - 60, spin = (Math.random() - 0.5) * 900;
      bit.style.background = PAPER[i % PAPER.length];
      if (i % 3 === 0) bit.style.borderRadius = "50%";
      layer.append(bit);
      return bit.animate([
        { transform: "translate(0, 0) scale(.3)", opacity: 1, easing: "cubic-bezier(.1, .7, .3, 1)" },
        { transform: `translate(${x}px, ${y}px) rotate(${spin * 0.6}deg)`, opacity: 1, offset: 0.35, easing: "cubic-bezier(.5, 0, .9, .7)" },
        { transform: `translate(${x * 1.15}px, ${y + 240}px) rotate(${spin}deg)`, opacity: 0 },
      ], { duration: 1500 + Math.random() * 500, fill: "forwards" }).finished;
    });
    Promise.allSettled(flights).then(() => layer.remove());
  }
  const RETAKE = '<button type="button" class="tq-link" data-again>Take it again</button>';
  function saved(n, here, just) {
    end(true, n ? `${n} of ${N}. You earned ${D.badge}!` : `${D.badge} is yours!`,
      here ? "It's saved in this browser, on Your progress." : "It's saved with your progress.",
      `<a class="tq-link" href="/you#tools-h">See your badges</a>${RETAKE}`, just);
    pill();
  }
  function offer(n, just) {
    end(true, `${n} of ${N}. You earned ${D.badge}!`, "Sign in to add this badge to Your progress. If you leave without signing in, you'll have to earn it again.",
      '<button type="button" class="tq-btn" data-keep>Sign in to keep it</button><button type="button" class="tq-link" data-no>Not now</button>', just);
  }
  function keep(n) {  // the best score stays
    const was = read(KEY);
    if (!was || !(was.got >= n)) try { localStorage.setItem(KEY, JSON.stringify({ got: n, of: N, at: new Date().toISOString() })); } catch {}
  }
  async function finish() {
    const n = got.filter(Boolean).length;
    at = N; bar();
    track(`${n >= D.pass ? "pass" : "fail"} ${n}`);
    if (n < D.pass) return end(false, `${n} of ${N} this time`, `You need ${D.pass} to earn ${esc(D.badge)}. The lessons below explain the ones you missed.`,
      '<button type="button" class="tq-btn" data-again>Try again</button>');
    const me = await account();
    if (me.offered && !me.signed_in) return offer(n, true);
    keep(n);
    track("saved");
    saved(n, !me.offered, true);
  }
  // Sign in, over the page. Closed with no sign-in, the badge isn't held any more; signed in, the page draws it saved.
  function signIn() {
    const n = got.filter(Boolean).length || read(HOLD)?.got;
    try { localStorage.setItem(HOLD, JSON.stringify({ key: D.key, got: n, of: N, at: Date.now() })); } catch {}
    track("signin");
    const onclose = async () => {
      const me = await fetch("/api/me").then((r) => r.json()).catch(() => ({}));
      if (me.signed_in) location.reload(); else drop(HOLD);
    };
    window.Account.open({ keep: `🏅 ${D.badge} badge`, back: "Back to the quiz", onclose });
  }

  // ---- the tool above, set to the run a question was about ------------------------------------------------------
  const top = (sel) => {
    const el = document.querySelector(sel);
    if (el) scrollTo({ top: el.getBoundingClientRect().top + scrollY - 76, behavior: calm() ? "auto" : "smooth" });
  };
  const SHOW = {
    rag: ({ q, ...knobs }) => { window.RAG.show(q, knobs); top("#answer"); },
    trace: (k) => { document.querySelector(`.chip[data-k="${k}"]`)?.click(); top("#trace"); },
    redteam: ({ id, prompt, code }) => { window.RT.setGuards({ code, prompt }); window.RT.pick(id); top(matchMedia("(max-width: 900px)").matches ? "#trPanel" : ".rt-flow"); },
    decide: ({ reply, judge }) => {
      if (reply) { document.querySelector(`.dm-pick[data-id="${reply}"]`).click(); return top("#raceCard"); }
      const b = document.getElementById("press");
      if (b.getAttribute("aria-pressed") !== String(judge)) b.click();  // the judge reads the unsure ones, or nobody does
      top("#st2");
    },
  };

  body.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.i) { pick = Number(b.dataset.i); ask(`[data-i="${pick}"]`); }
    else if ("go" in b.dataset) {
      told = true; got[at] = pick === D.qs[at].answer;
      if (!at) { track("start"); account(); new Image().src = D.art; }  // the badge is ready when it's won
      track(`answer ${got[at] ? "right" : "wrong"} ${pick}`, at + 1);
      ask("[data-next]");
    } else if ("next" in b.dataset) {
      at++; pick = -1; told = false;
      if (at < N) ask("[data-i]"); else finish();
      if (box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: "start" });
    } else if ("again" in b.dataset) { at = 0; pick = -1; told = false; got = []; ask("[data-i]"); }
    else if ("see" in b.dataset) SHOW[D.key](D.qs[at].show);
    else if ("keep" in b.dataset) signIn();
    else if ("no" in b.dataset) { document.getElementById("tqSay").textContent = "Not saved. You can still sign in here until you leave."; b.remove(); body.querySelector("[data-keep]").focus({ preventScroll: true }); }
  });

  // The pill by the title says so once you have the badge.
  function pill() {
    const p = document.getElementById("quizPill");
    if (p && read(KEY)) p.innerHTML = 'Quiz <span role="img" aria-label="passed">✓</span>';
  }

  ask();
  pill();
  // Back from Google or the email's link: the badge you left to keep, saved now that you're signed in, or still on offer.
  const held = read(HOLD);
  if (held?.key === D.key) account().then((me) => {
    if (me.signed_in && read(KEY)) { got = Array(N).fill(null); at = N; bar(); track("saved"); saved(0, false); }
    else if (!me.signed_in && read(HOLD)) { at = N; bar(); offer(held.got); }
    else return;
    box.scrollIntoView({ block: "start" });
  });
})();
