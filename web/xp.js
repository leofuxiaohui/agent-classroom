// XP and levels for the lessons, saved in this browser only (localStorage "learn.xp").
// Each point is earned once, under a key like "prompt:s:dice" (a quick check) or "prompt:task:dice" (a task done).
// The sidebar shows the total and the level; web/learn/lesson.js calls XP.earn().
window.XP = (() => {
  // Spread over the whole course: the top level comes with the last units, not a quarter of the way in, and finishing
  // Basic (Units 0 to 15) lands on Pro. tests/test_xp_levels.py keeps the top in step with the XP the units can pay.
  const LEVELS = [[0, "Newcomer"], [100, "Explorer"], [250, "Tinkerer"], [450, "Apprentice"], [750, "Builder"],
    [1100, "Tester"], [1600, "Operator"], [2200, "Pro"], [2900, "Expert"], [3800, "Architect"]];
  const read = () => { try { return JSON.parse(localStorage.getItem("learn.xp") || "{}"); } catch { return {}; } };
  const total = (prefix = "") => Object.entries(read()).filter(([k]) => k.startsWith(prefix)).reduce((a, [, p]) => a + p, 0);
  function level(xp = total()) {
    const i = LEVELS.findLastIndex(([at]) => xp >= at);
    const [at, name] = LEVELS[i], next = LEVELS[i + 1]?.[0] ?? null;
    return { n: i + 1, name, xp, at, next, pct: next ? Math.round((xp - at) / (next - at) * 100) : 100 };
  }
  // Earn points once per key. Returns { got, up }: the points just earned (0 if earned before), and the new level if it went up.
  // `later`: don't redraw the card yet. The lesson redraws it when the flying "+10 XP" lands on it.
  function earn(key, points, later = false) {
    const all = read();
    if (key in all) return { got: 0, up: null };
    const before = level().n;
    all[key] = points;
    localStorage.setItem("learn.xp", JSON.stringify(all));
    markDay();
    if (!later) draw();
    const now = level();
    return { got: points, up: now.n > before ? now : null };
  }
  // The days you earned XP (learn.days, this browser's own dates), and how many in a row up to today. A day you
  // haven't learned yet doesn't break it: yesterday's run still counts until tonight, and today is its next day, since
  // you're here. So the lesson's hello ("Day 2 in a row"), its 🔥 chip, the sidebar and Learn all say the same number.
  const dayOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const days = () => { try { return JSON.parse(localStorage.getItem("learn.days") || "[]"); } catch { return []; } };
  function markDay() {
    const all = days(), today = dayOf(new Date());
    if (!all.includes(today)) localStorage.setItem("learn.days", JSON.stringify([...all, today].slice(-60)));
  }
  function streak() {
    const all = new Set(days()), d = new Date();
    if (!all.has(dayOf(d))) d.setDate(d.getDate() - 1);
    let n = 0;
    while (all.has(dayOf(d))) { n++; d.setDate(d.getDate() - 1); }
    return n && !all.has(dayOf(new Date())) ? n + 1 : n;
  }
  const calm = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  // A number that counts up to `to` (from what it shows now), in about half a second. With reduce motion, it just changes.
  function count(el, to, ms = 600) {
    if (!el) return;
    const from = Number(String(el.textContent).replace(/[^\d]/g, "")) || 0;
    if (calm() || from === to || !window.requestAnimationFrame) { el.textContent = to; return; }
    const t0 = performance.now();
    const tick = (t) => {
      const k = Math.min(1, (t - t0) / ms), ease = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(from + (to - from) * ease);
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  const ico = (name) => window.icon ? window.icon(name) : "";
  // The card on top of the sidebar: the level's badge, its name and what's next, a bar that fills toward the next
  // level (--p), then your XP and your days in a row on one quiet line under it. One accent (the gold), so it reads
  // at a glance. `glow`: you just earned some, so the number counts up to the new total and the card glows.
  let shown = null;
  function draw(glow = false) {
    const el = document.getElementById("side-xp");
    if (!el) return;
    const l = level(), up = LEVELS[l.n]?.[1], run = streak();
    el.style.setProperty("--p", l.pct);
    el.innerHTML = `<span class="xp-lv" aria-hidden="true"><small>LV</small>${l.n}</span>
      <span class="xp-txt"><span class="xp-name">${l.name}</span><span class="xp-next">${l.next ? `${l.next - l.xp} XP to ${up}` : "Top level!"}</span></span>
      <span class="xp-bar" aria-hidden="true"><i></i></span>
      <span class="xp-meta"><b>${ico("bolt")}<span class="xpn">${glow && shown !== null ? shown : l.xp}</span> XP</b>${run > 1 ? `<span class="xp-streak">${ico("fire")}${run}-day streak</span>` : ""}</span>`;
    if (glow) count(el.querySelector(".xpn"), l.xp);
    shown = l.xp;
    el.title = (l.next ? `${l.pct}% of the way to level ${l.n + 1}` : "Top level") + (run > 1 ? ` · ${run} days in a row` : "");
    if (glow) { el.classList.remove("glow"); void el.offsetWidth; el.classList.add("glow"); }
    goal();
  }
  // Under the Certificate link in the sidebar, once a unit is done: how many of the Basic certificate's units are
  // done, the way Website says "Copper Pot" under its name. The certificate stays a goal you can see, in one line.
  function goal() {
    const req = [...document.querySelectorAll(".side [data-lesson]:not([data-optional])")];
    const got = req.filter((a) => localStorage.getItem(`learn.done.${a.dataset.lesson}`)).length;
    const link = document.querySelector('.side nav a[href="/certificate"]');
    if (!link) return;
    let el = link.querySelector(".side-cert");
    if (!got || !req.length) { el?.remove(); return; }
    if (!el) link.append(el = Object.assign(document.createElement("small"), { className: "side-cert" }));
    el.textContent = got === req.length ? "Yours: open it to print" : `${got} of ${req.length} units done`;
  }
  // Each lesson in the sidebar: a ring around its number fills with the quick checks you've answered (right or
  // wrong), plus one part for passing the final check, which makes it solid. Just opening a lesson counts for nothing.
  // A lesson saves how many quick checks it has the first time you open it (learn.checks).
  function lessons() {
    document.querySelectorAll(".side [data-lesson]").forEach((a) => {
      const id = a.dataset.lesson, done = !!localStorage.getItem(`learn.done.${id}`);
      let answered = 0, checks = 0;
      try {
        answered = Object.keys(JSON.parse(localStorage.getItem(`learn.ans.${id}`) || "{}")).filter((k) => k.startsWith("s:")).length;
        checks = Number(localStorage.getItem(`learn.checks.${id}`)) || 0;
      } catch {}
      const of = checks + 1, got = done ? of : Math.min(answered, checks);
      a.classList.toggle("done", done);
      a.style.setProperty("--p", done ? 100 : Math.round(got / of * 100));
      a.title = done ? "Done" : got ? `${got} of ${of} checks done` : "";
    });
    // Roadmap, at the top of the units: how many of the 16 the Basic certificate needs are done (the Grow units
    // count once those are), with its ring filled to match. The same count your card shows on Your progress.
    const all = document.getElementById("side-units");
    if (all) {
      const req = [...document.querySelectorAll(".side [data-lesson]:not([data-optional])")], every = [...document.querySelectorAll(".side [data-lesson]")];
      const isOn = (a) => a.classList.contains("done"), pool = req.every(isOn) ? every : req, got = pool.filter(isOn).length;
      all.textContent = `${got} of ${pool.length} done · ★ core path`;
      all.closest("a").style.setProperty("--p", Math.round(got / pool.length * 100));
    }
  }
  // What to do next: the lesson you were in and how long is left, or the next lesson to start (the next ★ one on the
  // AI Explorer path), or, once every
  // unit the Basic certificate needs is done, that certificate (the Grow units, data-optional, don't hold it up);
  // once you've opened it, the Grow units, then the Advanced certificate. The lessons and their order come from the sidebar. The Continue card below
  // and Kai's store tour (web/tour.js) both use it, so they always agree. `page` is the lesson's own address
  // (`href` can point inside it). Plain text: escape it to show it.
  function next() {
    const all = [...document.querySelectorAll(".side [data-lesson]")].map((a) => ({ id: a.dataset.lesson, href: a.getAttribute("href"),
      n: a.querySelector(".side-n")?.textContent.trim(), name: [...a.childNodes].filter((x) => !x.classList?.contains("side-n")).map((x) => x.textContent).join("").trim(),
      done: !!localStorage.getItem(`learn.done.${a.dataset.lesson}`), mins: Number(localStorage.getItem(`learn.mins.${a.dataset.lesson}`)) || 0,
      optional: a.hasAttribute("data-optional"), core: a.hasAttribute("data-core") }));
    if (!all.length) return null;
    let last = null;
    try { last = JSON.parse(localStorage.getItem("learn.last") || "null"); } catch {}
    // On the AI Explorer path (learn.path, picked on Learn) the next ★ unit comes first, then the rest of Basic.
    let path = null;
    try { path = localStorage.getItem("learn.path"); } catch {}
    const here = last && all.find((l) => l.id === last.id);
    const todo = (path === "explorer" && all.find((l) => !l.done && l.core)) || all.find((l) => !l.done && !l.optional);
    if (here && !here.done)
      return { kind: "continue", href: last.href, page: here.href, top: "Continue", ico: "play", title: `Unit ${here.n} · ${here.name}`,
        sub: `${last.where || ""}${last.left ? ` · about ${last.left} min left` : ""}` };
    if (todo)
      return { kind: all.some((l) => l.done) ? "next" : "start", href: todo.href, page: todo.href, top: all.some((l) => l.done) ? "Next up" : "Start here", ico: all.some((l) => l.done) ? "" : "play",
        title: `Unit ${todo.n} · ${todo.name}`, sub: todo.mins ? `About ${todo.mins} min` : "Your next unit" };
    const grow = all.find((l) => !l.done);  // only a Grow unit can be left here
    if (grow && localStorage.getItem("learn.cert.date"))
      return { kind: "next", href: grow.href, page: grow.href, top: "Advanced · Next up", ico: "trophy", title: `Unit ${grow.n} · ${grow.name}`,
        sub: grow.mins ? `About ${grow.mins} min` : "For the Advanced certificate" };
    if (grow)
      return { kind: "done", href: "/certificate", page: "/certificate", top: "Units 0 to 15 done", ico: "cap", title: "Get your Basic certificate", sub: "Print it or save it as a PDF" };
    return { kind: "done", href: "/certificate?tier=advanced", page: "/certificate", top: "Every unit done", ico: "trophy", title: "Get your Advanced certificate", sub: "Print it or save it as a PDF" };
  }
  // The Continue card under the XP card. Hidden when you're already on the page it points to, and on Learn, whose hero says it.
  function cont() {
    const el = document.getElementById("side-cont");
    if (!el) return;
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const go = next();
    const dot = document.querySelector('.tabs [data-tab="learn"] .tab-dot');  // the tab bar's amber dot: a unit is half done
    if (dot) dot.hidden = go?.kind !== "continue";
    el.hidden = !go || location.pathname === go.page || location.pathname === "/units";
    if (!el.hidden) el.innerHTML = `<a class="side-cont" href="${esc(go.href)}"><small>${go.ico ? ico(go.ico) : ""}${esc(go.top)}</small><b>${esc(go.title)}</b><span>${esc(go.sub)}</span></a>`;
  }
  // A page the course gets to later: until you've finished `unit`, the page opens on a card that says what it is
  // and when you'll get here, with your next unit one tap away and a bar of how far you've come. A store tool (the
  // Help desk, Guardrails') passes the unit that brings you there; a unit's own page (the Agent page is Unit 7,
  // Monitor is Unit 12's) also passes `at`, that unit. `who` is the face on the card: Kai's, or Penny's on her own page. The page itself stays behind
  // the card, blurred and out of reach (inert), so you can see what you're working toward.
  // "Look around anyway" hides the card for good in this browser (later.<key>). `go`, if given, is one more line with a
  // link: the Agent page's card says where Penny is until her test bench unlocks ({ text, link, href }).
  // A reader who comes from a blog post (?from=blog) came to see the page the post shows: it opens as if they had
  // pressed Look around anyway (BLOG_SOP T6, 2026-12-13).
  function later({ key, unit, at, title, text, who = "Kai", go: elsewhere = null }) {
    const main = document.querySelector("main"), a = document.querySelector(`.side [data-lesson="${unit}"]`);
    const seen = (id) => localStorage.getItem(`learn.done.${id}`);
    if (document.body.classList.contains("own-store")) return;  // your own store (MAKE_IT_YOURS.md): its pages aren't lessons to unlock
    if (new URLSearchParams(location.search).get("from") === "blog") localStorage.setItem(`later.${key}`, "1");
    if (!main || !a || seen(unit) || (at && seen(at)) || localStorage.getItem(`later.${key}`)) return;
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const units = [...document.querySelectorAll(".side [data-lesson]")];
    const n = (el) => el.querySelector(".side-n")?.textContent.trim();
    const name = (el) => [...el.childNodes].filter((x) => !x.classList?.contains("side-n")).map((x) => x.textContent).join("").trim();
    // The button opens the first unit not done up to `unit`, the one the card waits for, and is your next unit only
    // when that's the same one: a student who opened Unit 1 before finishing Unit 0 read "Opens after Unit 0" over
    // "Continue Unit 1" (the mobile UAT, 2026-12-18).
    const need = units.slice(0, units.indexOf(a) + 1).find((el) => !seen(el.dataset.lesson) && !el.hasAttribute("data-optional"));
    let go = next();
    if (need && (!go || go.page !== need.getAttribute("href")))
      go = { kind: "start", href: need.getAttribute("href"), page: need.getAttribute("href"), title: `Unit ${n(need)} · ${name(need)}` };
    // How far you are: required units done of the required ones (the Grow units, data-optional, don't count, as in
    // goal()), and how many of them are left before this page opens. The pill names the unit it opens after, `unit`,
    // so its number and the "more to open it" always agree (Unit 0 counts: "after Unit 4" is 5 more). `at` only hides
    // the card. Not "5 to go": under "0 of 16 units done" that read as 16 minus 0.
    const req = units.filter((el) => !el.hasAttribute("data-optional"));
    const done = req.filter((el) => seen(el.dataset.lesson)).length;
    const left = units.slice(0, units.indexOf(a) + 1).filter((el) => !seen(el.dataset.lesson) && !el.hasAttribute("data-optional")).length;
    const pct = Math.round((done / Math.max(req.length, 1)) * 100);
    const tag = `${ico("lock")}Opens after Unit ${n(a)} · ${esc(name(a))}`;
    const card = document.createElement("section");
    card.className = "later";
    card.setAttribute("aria-labelledby", "later-h");
    card.innerHTML = `${face(who, { size: "lg" })}
      <p class="later-tag">${tag}</p>
      <h1 id="later-h">${esc(title)}</h1><p>${esc(text)}</p>
      <div class="later-bar"><div class="me-bar" role="progressbar" aria-label="Units done" aria-valuemin="0" aria-valuemax="${req.length}" aria-valuenow="${done}"><span style="width:${pct}%"></span></div>
        <p><b>${done} of ${req.length}</b> units done · ${left} more to open it</p></div>
      <p class="later-ctas">${go ? `<a class="tm-btn" href="${esc(go.href)}">${ico("play")}${esc(go.kind === "continue" ? "Continue" : "Start")} ${esc(go.title)}</a>` : ""}
        <button type="button" class="tm-btn ghost" id="later-peek">Look around anyway</button></p>
      ${elsewhere ? `<p class="later-go">${esc(elsewhere.text)} <a href="${esc(elsewhere.href)}">${esc(elsewhere.link)} →</a></p>` : ""}`;
    const behind = [...main.children].filter((el) => !el.matches(".seg"));
    behind.forEach((el) => { el.inert = true; el.setAttribute("aria-hidden", "true"); });
    const seg = main.querySelector(":scope > .seg");
    seg ? seg.after(card) : main.prepend(card);
    main.classList.add("is-later");
    card.style.top = `${seg ? seg.offsetTop + seg.offsetHeight + 24 : 40}px`;
    card.querySelector("#later-peek").addEventListener("click", () => {
      localStorage.setItem(`later.${key}`, "1");
      card.remove();
      behind.forEach((el) => { el.inert = false; el.removeAttribute("aria-hidden"); });
      main.classList.remove("is-later");
      window.scrollTo(0, 0);
    });
  }
  // A new level: a card in the middle of the screen with the badge, gold rays and one short line about AI from
  // someone most people have heard of (the same line for everyone at that level: no model call). Each is checked
  // against its source; `who`, `role` and `when` are shown under it. `opts.burst(el)`: confetti from the badge,
  // from the lesson page. Keep going, Escape or a tap outside closes it, and the focus goes back where it was.
  const SAYS = {
    2: { text: "AI is the new electricity.", who: "Andrew Ng", role: "Coursera co-founder", when: "2017" },
    3: { text: "There's nothing artificial about AI. It's inspired by people, created by people, and most importantly, it has an impact on people.", who: "Fei-Fei Li", role: "Stanford professor", when: "2018" },
    4: { text: "You're not going to lose your job to an AI, but you're going to lose your job to someone who uses AI.", who: "Jensen Huang", role: "Nvidia CEO", when: "2025" },
    5: { text: "The hottest new programming language is English.", who: "Andrej Karpathy", role: "OpenAI co-founder", when: "2023" },
    6: { text: "AI is one of the most important things humanity is working on.", who: "Sundar Pichai", role: "Google CEO", when: "2018" },
    7: { text: "Mark my words, AI is far more dangerous than nukes.", who: "Elon Musk", role: "Tesla CEO", when: "2018" },
    8: { text: "You have to be really intelligent to predict the next word really accurately.", who: "Geoffrey Hinton", role: "Nobel laureate", when: "2023" },
    9: { text: "Solve intelligence, and then use that to solve everything else.", who: "Demis Hassabis", role: "DeepMind co-founder", when: "2016" },
    10: { text: "We can only see a short distance ahead, but we can see plenty there that needs to be done.", who: "Alan Turing", role: "computing pioneer", when: "1950" },
  };
  // A shower of paper over the whole page, for the big moments only: a perfect final check, a new level (behind its
  // card), a certificate. About 160 pieces in the site's colors fall for about 3 seconds, then fade. Never with reduce
  // motion, and never in the way (pointer-events: none). A plain pass keeps the small burst by the trophy (lesson.js).
  const RAIN = ["#0f766e", "#f59e0b", "#e11d48", "#3b82f6", "#22c55e", "#a855f7", "#facc15"];
  function rain(into) {
    if (calm() || document.querySelector(".du-rain")) return false;
    const c = document.createElement("canvas"), ctx = c.getContext?.("2d");
    if (!ctx) return false;
    c.className = "du-rain"; c.setAttribute("aria-hidden", "true"); c.dataset.pieces = 160;
    (into || document.body).append(c);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    let W = 0, H = 0;
    const size = () => { W = innerWidth; H = innerHeight; c.width = W * dpr; c.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); };
    size(); addEventListener("resize", size);
    const bits = Array.from({ length: 160 }, (_, i) => ({ x: Math.random() * W, y: -20 - Math.random() * H * 0.7, w: 6 + Math.random() * 5, h: 9 + Math.random() * 7,
      vx: -0.5 + Math.random(), vy: 3.5 + Math.random() * 3, r: Math.random() * 6.3, vr: -0.12 + Math.random() * 0.24, sway: Math.random() * 6.3, c: RAIN[i % RAIN.length] }));
    const LIFE = 3000, FADE = 450, t0 = performance.now();
    let was = t0;
    const end = () => { c.remove(); removeEventListener("resize", size); };
    const frame = (t) => {
      if (!c.isConnected) return end();
      const age = t - t0, k = Math.min((t - was) / 16.7, 3);  // the same speed at 60 or 120 frames a second
      was = t;
      ctx.clearRect(0, 0, W, H);
      ctx.globalAlpha = age > LIFE ? Math.max(0, 1 - (age - LIFE) / FADE) : 1;
      for (const b of bits) {
        b.sway += 0.06 * k; b.x += (b.vx + Math.sin(b.sway) * 0.7) * k; b.y += b.vy * k; b.r += b.vr * k;
        ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.r); ctx.scale(1, Math.cos(b.sway * 1.4));
        ctx.fillStyle = b.c; ctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h); ctx.restore();
      }
      if (age < LIFE + FADE) requestAnimationFrame(frame); else end();
    };
    requestAnimationFrame(frame);
    return true;
  }
  // Each big moment rains once: learn.rain.<key> remembers it (perfect.<unit>, lv.<n>, cert.basic, cert.advanced).
  function rainOnce(key, into) {
    const k = `learn.rain.${key}`;
    if (localStorage.getItem(k)) return false;
    localStorage.setItem(k, new Date().toISOString());
    return rain(into);
  }
  function levelUp(up, opts = {}) {
    if (!up || document.querySelector(".lvup")) return;
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const back = document.activeElement, box = document.createElement("div"), q = SAYS[up.n];
    box.className = "lvup";
    box.innerHTML = `<div class="lvup-card" role="dialog" aria-modal="true" aria-labelledby="lvup-h" aria-describedby="lvup-say">
      <div class="lvup-badge" aria-hidden="true"><i class="lvup-rays"></i><b><small>LV</small>${up.n}</b></div>
      <p class="lvup-kick">Level up!</p><h2 id="lvup-h">Level ${up.n} · ${esc(up.name)}</h2>
      ${q ? `<figure class="lvup-q" id="lvup-say"><blockquote>${esc(q.text)}</blockquote><figcaption><b>${esc(q.who)}</b> · <span>${esc(q.role)}, ${esc(q.when)}</span></figcaption></figure>`
          : `<p class="lvup-q" id="lvup-say">Nice work. Keep going.</p>`}
      <button type="button" class="lvup-go">Keep going</button></div>`;
    document.body.append(box);
    const go = box.querySelector(".lvup-go");
    const close = () => { box.classList.add("out"); setTimeout(() => box.remove(), calm() ? 0 : 200); document.removeEventListener("keydown", key); back?.focus?.(); };
    const key = (e) => { if (e.key === "Escape") close(); else if (e.key === "Tab") { e.preventDefault(); go.focus(); } };
    go.addEventListener("click", close);
    box.addEventListener("click", (e) => { if (e.target === box) close(); });
    document.addEventListener("keydown", key);
    go.focus({ preventScroll: true });
    rainOnce(`lv.${up.n}`, box);  // behind the card
    requestAnimationFrame(() => opts.burst?.(box.querySelector(".lvup-badge")));
  }
  // A new badge: the level-up card again, with the badge's own art over the rays, what kind of badge it is, its name,
  // a line on the work it was for (workshop/story.py DID) and where you stand: "10 of 21 badges". `list` is the new
  // badges in the order they were earned; several open one after another. One waits for a level-up card to close.
  // From a lesson (its Your work check) and from Learn, which latch a badge the moment its check passes.
  // opts: earned and total (the count after all of them), and cheer() (a sound) from the lesson page.
  const KICK = { mission: "Badge earned", challenge: "Challenge cleared", boss: "Hard case passed" };
  function badgeUp(list, opts = {}) {
    const queue = (list || []).filter((b) => b && b.name);
    if (!queue.length) return;
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const art = (name) => `/static/art/${window.skinArt ? window.skinArt(name) : name}`;
    let i = 0;
    const show = () => {
      if (document.querySelector(".lvup")) return void setTimeout(show, 400);  // a level-up, or the badge before
      const b = queue[i], more = i < queue.length - 1, n = opts.total ? opts.earned - (queue.length - 1 - i) : 0;
      const back = document.activeElement, box = document.createElement("div");
      box.className = `lvup bdup ${b.kind === "boss" ? "boss" : ""}`; box.dataset.key = b.key || "";
      box.innerHTML = `<div class="lvup-card" role="dialog" aria-modal="true" aria-labelledby="bdup-h" aria-describedby="bdup-did">
        <div class="lvup-badge" aria-hidden="true"><i class="lvup-rays"></i><img src="${esc(art(b.art))}" alt="" width="104" height="104"></div>
        <p class="lvup-kick">${KICK[b.kind] || KICK.mission}</p><h2 id="bdup-h">${esc(b.name)}</h2>
        ${b.did ? `<p class="bdup-did" id="bdup-did">${esc(b.did)}</p>` : ""}
        ${n > 0 ? `<p class="bdup-n"><b>${n} of ${opts.total}</b> badges${queue.length > 1 ? ` · ${i + 1} of ${queue.length} new` : ""}</p>` : ""}
        <button type="button" class="lvup-go">${more ? "Next badge" : "Keep going"}</button>
        <a class="bdup-all" href="/you#badges-h">See your badges</a></div>`;
      document.body.append(box);
      const go = box.querySelector(".lvup-go"), all = box.querySelector(".bdup-all");
      const close = (next = true) => {
        box.classList.add("out"); setTimeout(() => box.remove(), calm() ? 0 : 200); document.removeEventListener("keydown", key);
        if (next && ++i < queue.length) setTimeout(show, calm() ? 0 : 240); else back?.focus?.({ preventScroll: true });
      };
      const key = (e) => {
        if (e.key === "Escape") close();
        else if (e.key === "Tab") { e.preventDefault(); (document.activeElement === go ? all : go).focus(); }  // the card keeps the focus
      };
      go.addEventListener("click", () => close());
      all.addEventListener("click", () => close(false));  // on Your progress the link only scrolls, so the card goes too
      box.addEventListener("click", (e) => { if (e.target === box) close(); });
      document.addEventListener("keydown", key);
      go.focus({ preventScroll: true });
      rainOnce(`badge.${b.key}`, box);  // behind the card, once per badge
      opts.cheer?.();  // no burst: its bits would fall over the card's words; the rays and the rain behind it are enough
    };
    show();
  }
  // The sidebar is the same long list on every page, and each link loads a new page, which would draw it from the
  // top again. So it keeps its place: the scroll is saved as you leave (this tab only) and put back here, once the XP
  // card and Continue card are drawn. If you came another way (a new tab, a link in the page) and this page's own
  // link is out of sight, or under Ask Kai at the foot, it's brought to the middle. Phones use the tab bar instead.
  // The tab on its edge (#side-tab) hides it and brings it back: <html data-side="off">, saved as site.side in this
  // browser and set again in each page's head (page() in server.py), so the next page opens the way you left it.
  function side() {
    const el = document.querySelector(".side");
    if (!el) return;
    // Saved from the top of the menu, not of the sidebar: the Continue card above it isn't on every page. Left at
    // the very top, it starts at the top again.
    const nav = el.querySelector("nav"), top = () => nav ? nav.offsetTop : 0;
    const place = () => {
      try { const y = sessionStorage.getItem("side.y"); if (y && y !== "top") el.scrollTop = Math.max(0, +y + top()); } catch {}
      const here = el.querySelector('nav a[aria-current="page"]');
      if (here && el.scrollHeight > el.clientHeight) {
        // Seen means between the pinned top row (the brand, home) and Ask Kai at the foot.
        const box = el.getBoundingClientRect(), r = here.getBoundingClientRect();
        const head = Math.max(box.top, el.querySelector(".side-top")?.getBoundingClientRect().bottom ?? box.top);
        const foot = Math.min(box.bottom, el.querySelector(".kai-ask")?.getBoundingClientRect().top ?? box.bottom);
        if (r.top < head || r.bottom > foot) el.scrollTop += r.top - head - (foot - head - r.height) / 2;
      }
    };
    const keep = () => {
      if (!el.offsetWidth) return;  // hidden: it has no scroll to save, so the place it had stays saved
      try { sessionStorage.setItem("side.y", el.scrollTop < 1 ? "top" : Math.round(el.scrollTop - top())); } catch {}
    };
    place();
    addEventListener("pagehide", keep);

    const tab = document.getElementById("side-tab"), root = document.documentElement;
    if (!tab) return;
    const isOff = () => root.dataset.side === "off";
    const say = () => { tab.setAttribute("aria-expanded", String(!isOff())); tab.title = isOff() ? "Show the menu" : "Hide the menu"; };
    const set = (off) => {
      if (off === isOff()) return;
      if (off) { keep(); root.dataset.side = "off"; } else { delete root.dataset.side; place(); }
      say();
      dispatchEvent(new Event("resize"));  // the page is wider or narrower: charts and cards that measure it draw again
    };
    say();
    tab.addEventListener("click", () => {
      set(!isOff());
      try { if (isOff()) localStorage.setItem("site.side", "off"); else localStorage.removeItem("site.side"); } catch {}
    });
    addEventListener("storage", (e) => { if (e.key === "site.side") set(e.newValue === "off"); });
  }
  return { LEVELS, total, level, earn, draw, lessons, cont, next, later, count, streak, levelUp, badgeUp, rain, rainOnce, side, has: (key) => key in read() };
})();
