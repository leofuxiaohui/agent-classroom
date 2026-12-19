/* Pop-up Tree Card (/tools/popup-card). Pick a tree, decorate it, fold it into a 3D pop-up card, then save a picture
   or share a link. All of it runs here: the page's pc-data script holds the art's catalog (web/tools/popup/items.json),
   a card travels in the link's #c= (base64url JSON, which the server never sees), and the card you're making is kept
   in localStorage as pc-draft.

   The card in 3D is three planes in one preserve-3d rig: the arch (the back panel, with the greeting and its bulbs),
   the board on it (the tree and its stickers), which comes forward when the card opens, and the floor hinged at the
   arch's foot, whose back face is the cover. A pose ({tilt, fa, pz, bs, sc, ty}) says where each one is, and the
   open and close moves run in turn, so the floor never swings through the tree. */
(() => {
  "use strict";
  const data = document.getElementById("pc-data");
  if (!data) return;
  const D = JSON.parse(data.textContent);
  const art = (f) => `${D.art}${f}?v=${D.v}`;
  const TREES = D.items.trees, CATS = D.items.categories, STICKERS = D.items.stickers;
  const ST = Object.fromEntries(STICKERS.map((s) => [s.id, s]));
  const TR = Object.fromEntries(TREES.map((t) => [t.id, t]));
  const MAX = 80;
  const $ = (id) => document.getElementById(id);
  const app = $("pc"), main = $("pc-main"), stage = $("pc-stage"), rig = $("pc-rig"), board = $("pc-board");
  const floor = $("pc-floor"), layer = $("pc-stickers"), treeImg = $("pc-tree"), bar = $("pc-bar"), snowCv = $("pc-snow");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");

  const PAPERS = [
    { id: "cherry", label: "Cherry red", bg: "#a3172d", dot: "#c23a4f", ink: "#fbe7d2" },
    { id: "cream", label: "Cream", bg: "#fbf3e6", dot: "#f1c9d1", ink: "#b3162f" },
    { id: "blush", label: "Blush", bg: "#f7cdd6", dot: "#fbe6ea", ink: "#a3172d" },
    { id: "pine", label: "Pine green", bg: "#1f4d3a", dot: "#2f6a51", ink: "#f6e2b3" },
    { id: "night", label: "Night blue", bg: "#1d2350", dot: "#2e3675", ink: "#f6e2b3" },
  ];
  const BACKDROPS = [
    { id: "blush", label: "Pink", stops: ["#f9c3cd", "#f08aa2", "#ee7593"], fg: "#3b1220" },
    { id: "sunset", label: "Sunset", stops: ["#f9cf86", "#f47fa3", "#b689e0"], fg: "#3b1220" },
    { id: "plum", label: "Plum", stops: ["#5a2d5f", "#a9466f", "#d06a7d"], fg: "#fff" },
    { id: "frost", label: "Frost", stops: ["#eaf3fb", "#c9dcef", "#b4c9e6"], fg: "#1d2a45" },
    { id: "pine", label: "Forest", stops: ["#2c5a45", "#204a39", "#173a2c"], fg: "#fff" },
  ];
  const FONTS = [
    { id: "script", label: "Script", css: '"Snell Roundhand", "Segoe Script", "Brush Script MT", "Apple Chancery", cursive' },
    { id: "hand", label: "Handwritten", css: '"Bradley Hand", "Segoe Print", "Chalkboard SE", "Comic Sans MS", cursive' },
    { id: "serif", label: "Classic", css: 'Didot, "Bodoni 72", "Bodoni MT", Georgia, serif', italic: true },
    { id: "print", label: "Print", css: 'ui-rounded, "Arial Rounded MT Bold", "Trebuchet MS", sans-serif', upper: true },
  ];
  const COVERS = [{ id: "window", label: "Window" }, { id: "stripes", label: "Candy stripe" }, { id: "gold", label: "Gold star" }];
  const GREETING = "Merry Christmas";
  const find = (list, id) => list.find((x) => x.id === id) || list[0];

  // ---- the card, its link and its draft ----
  const fresh = () => ({ t: TREES[0].id, p: "cherry", s: [], bg: "blush", cv: "window", fn: "script", to: "", fr: "" });
  let S = fresh();
  const num = (v, lo, hi, d) => { v = Number(v); return Number.isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d; };
  const text = (v) => (typeof v === "string" ? v.replace(/[\u0000-\u001f]/g, "").slice(0, 40) : "");
  function clean(o) {
    const c = fresh();
    if (!o || typeof o !== "object") return c;
    if (TR[o.t]) c.t = o.t;
    for (const [k, list] of [["p", PAPERS], ["bg", BACKDROPS], ["cv", COVERS], ["fn", FONTS]]) if (list.some((x) => x.id === o[k])) c[k] = o[k];
    c.to = text(o.to); c.fr = text(o.fr);
    c.s = (Array.isArray(o.s) ? o.s : []).filter((a) => Array.isArray(a) && ST[a[0]]).slice(0, MAX).map((a) => ({
      id: a[0], x: num(a[1], -0.2, 1.2, 0.5), y: num(a[2], -0.2, 1.2, 0.5), w: num(a[3], 0.04, 0.95, ST[a[0]].w),
      r: num(a[4], -360, 360, 0), f: a[5] === 1 ? -1 : 1 }));
    return c;
  }
  const pack = () => ({ t: S.t, p: S.p, bg: S.bg, cv: S.cv, fn: S.fn, to: S.to, fr: S.fr,
    s: S.s.map((k) => [k.id, +k.x.toFixed(3), +k.y.toFixed(3), +k.w.toFixed(3), Math.round(k.r), k.f < 0 ? 1 : 0]) });
  function encode(o) {
    let bin = "";
    new TextEncoder().encode(JSON.stringify(o)).forEach((b) => { bin += String.fromCharCode(b); });
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function decode(t) {
    const bin = atob(t.replace(/-/g, "+").replace(/_/g, "/"));
    return JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0))));
  }
  let saveTimer = 0;
  function keep() {
    if (mode === "view") return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => { try { localStorage.setItem("pc-draft", JSON.stringify(pack())); } catch (e) { /* private mode */ } }, 250);
  }
  const say = (t) => { $("pc-say").textContent = ""; setTimeout(() => { $("pc-say").textContent = t; }, 30); };

  // ---- undo ----
  const hist = [];
  const snap = () => { hist.push(JSON.stringify({ t: S.t, s: S.s })); if (hist.length > 60) hist.shift(); $("pc-undo").disabled = false; };
  function undo() {
    const h = hist.pop();
    if (!h) return;
    const o = JSON.parse(h);
    S.t = o.t; S.s = o.s; sel = null;
    drawTree(); drawStickers(); keep(); say("Undone");
    $("pc-undo").disabled = !hist.length;
  }

  // ---- the look: paper, backdrop, font, cover ----
  function look() {
    const p = find(PAPERS, S.p), b = find(BACKDROPS, S.bg), f = find(FONTS, S.fn);
    app.style.setProperty("--pp", p.bg); app.style.setProperty("--pd", p.dot); app.style.setProperty("--pi", p.ink);
    app.style.background = `linear-gradient(160deg, ${b.stops[0]}, ${b.stops[1]} 55%, ${b.stops[2]})`;
    app.style.setProperty("--fg", b.fg);
    app.style.setProperty("--gf", f.css);
    app.style.setProperty("--gs", f.italic ? "italic" : "normal");
    app.style.setProperty("--gt", f.upper ? "uppercase" : "none");
    app.dataset.bg = b.id;
    app.querySelector(".pc-pill .pc-dot").style.background = `linear-gradient(160deg, ${b.stops[0]}, ${b.stops[2]})`;
    $("pc-greet").querySelector("b").textContent = GREETING;
    $("pc-to-ink").textContent = S.to ? `To ${S.to}` : "";
    cover();
    fit();
    app.querySelectorAll("#pc-papers button").forEach((el) => el.setAttribute("aria-checked", String(el.dataset.id === S.p)));
    app.querySelectorAll(".pc-pop-body .pc-opt").forEach((el) => el.setAttribute("aria-pressed", String(S[el.dataset.k] === el.dataset.id)));
  }
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.8l2.9 6.6 7.1.6-5.4 4.7 1.6 7-6.2-3.7-6.2 3.7 1.6-7L2 9l7.1-.6z"/></svg>';
  function cover() {
    const c = $("pc-cover");
    c.className = `pc-cover pc-cv-${S.cv}`;
    c.replaceChildren();
    const sign = el("span", "", S.fr ? `with love, ${S.fr}` : "with love");
    if (S.cv === "window") {
      const w = el("div", "pc-win"), im = new Image();
      im.alt = ""; im.src = art(TR[S.t].src); w.append(im);
      c.append(el("b", "", GREETING), w, sign);
    } else if (S.cv === "stripes") {
      const t = el("div", "pc-tag"); t.append(el("b", "", GREETING), sign); c.append(t);
    } else {
      c.insertAdjacentHTML("beforeend", STAR);
      c.append(el("b", "", GREETING), sign);
    }
  }

  // A wide font (Print is all capitals) would run the greeting past the arch:
  // shrink each heading to its box. Their sizes are all in arch heights, so the
  // fit holds at any size, and it is measured again when the card opens.
  function fit() {
    for (const e of app.querySelectorAll(".pc-greet b, .pc-cover b")) {
      e.style.setProperty("--gk", "1");
      // the greeting's box is 80% of the arch, but the bulbs curve in at its height
      const w = e.clientWidth * (e.closest(".pc-cover") ? 0.84 : 0.7), sw = e.scrollWidth;
      if (w && sw > w) e.style.setProperty("--gk", ((w / sw) * 0.97).toFixed(3));
    }
  }

  // ---- the arch's string of bulbs ----
  (function bulbs() {
    const svg = $("pc-bulbs"), ns = "http://www.w3.org/2000/svg", cols = ["#ffd36b", "#ff5a6e", "#8fe3ff", "#fff1b8", "#ff9ad0"];
    const pts = [], r = 45.5, cx = 50, cy = 50, side = 136 - cy, arc = Math.PI * r, L = 2 * side + arc, n = 27;
    for (let i = 0; i < n; i++) {
      const d = (i + 0.5) * (L / n);
      if (d < side) pts.push([cx - r, 136 - d]);
      else if (d < side + arc) { const a = Math.PI - (d - side) / r; pts.push([cx + r * Math.cos(a), cy - r * Math.sin(a)]); }
      else pts.push([cx + r, cy + (d - side - arc)]);
    }
    const defs = document.createElementNS(ns, "defs");
    defs.innerHTML = '<filter id="pc-blur" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="1.4"/></filter>';
    const wire = document.createElementNS(ns, "path");
    wire.setAttribute("class", "w");
    wire.setAttribute("d", `M${cx - r} 136V${cy}A${r} ${r} 0 0 1 ${cx + r} ${cy}V136`);
    svg.append(defs, wire);
    pts.forEach(([x, y], i) => {
      const c = cols[i % cols.length];
      const g = document.createElementNS(ns, "circle");
      g.setAttribute("class", "g"); g.setAttribute("cx", x); g.setAttribute("cy", y); g.setAttribute("r", 3.6);
      g.setAttribute("fill", c); g.setAttribute("filter", "url(#pc-blur)");
      const b = document.createElementNS(ns, "circle");
      b.setAttribute("class", "b"); b.setAttribute("cx", x); b.setAttribute("cy", y); b.setAttribute("r", 1.7);
      b.style.setProperty("--c", c);
      svg.append(g, b);
    });
    bulbs.pts = pts; bulbs.cols = cols;
    window.__pcBulbs = bulbs;
  })();

  // ---- the tree and its stickers ----
  function drawTree(animate) {
    const t = TR[S.t];
    treeImg.src = art(t.src);
    treeImg.alt = "";
    if (animate && !reduce.matches) { treeImg.classList.remove("pc-in"); void treeImg.offsetWidth; treeImg.classList.add("pc-in"); }
    const i = TREES.indexOf(t);
    $("pc-count").textContent = `${i + 1} / ${TREES.length}`;
    $("pc-thumbs").querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-selected", String(j === i)));
    if (S.cv === "window") cover();
  }
  let els = [], sel = null;
  const fx = { snow: false, lights: false };
  const srcOf = (k) => art(fx.lights && ST[k.id].lit ? ST[k.id].lit : ST[k.id].src);
  function place(d, k) {
    d.style.left = `${k.x * 100}%`; d.style.top = `${k.y * 100}%`; d.style.width = `${k.w * 100}%`;
    d.style.aspectRatio = `1 / ${ST[k.id].ratio}`;
    d.style.setProperty("--r", `${k.r}deg`); d.style.setProperty("--f", k.f);
  }
  function drawStickers() {
    layer.replaceChildren(...S.s.map((k, i) => {
      const d = el("div", "pc-st"), im = new Image(), h = el("span", "pc-h");
      d.dataset.i = i;
      d.setAttribute("role", "button");
      d.setAttribute("aria-label", `${ST[k.id].label}. Arrows move it, plus and minus resize it, brackets turn it, Delete removes it.`);
      d.tabIndex = mode === "decorate" ? 0 : -1;
      im.alt = ""; im.draggable = false; im.src = srcOf(k);
      h.setAttribute("aria-hidden", "true");
      d.append(im, h); place(d, k);
      return d;
    }));
    els = [...layer.children];
    if (sel != null && !S.s[sel]) sel = null;
    marks();
  }
  function marks() {
    els.forEach((d, i) => { d.classList.toggle("on", i === sel); d.setAttribute("aria-pressed", String(i === sel)); });
    bar.hidden = mode !== "decorate" || sel == null;
    const hint = $("pc-hint");
    hint.hidden = mode !== "decorate" || sel != null;
    hint.textContent = S.s.length ? "Drag a sticker to move it. Pull its corner to turn or resize it." : "Tap a sticker below to add it.";
  }
  function select(i, focus) {
    sel = i;
    marks();
    if (focus && i != null && els[i]) els[i].focus({ preventScroll: true });
  }
  function add(id) {
    if (S.s.length >= MAX) { say(`That's ${MAX} stickers, the most a card holds.`); return; }
    snap();
    const s = ST[id], words = s.cat === "words", top = id === "topper";
    const k = { id, x: top ? 0.5 : 0.5 + (Math.random() - 0.5) * 0.36, y: top ? 0.16 : words ? 0.3 + Math.random() * 0.1 : 0.42 + (Math.random() - 0.5) * 0.36,
      w: s.w, r: words || top || s.cat === "lights" ? 0 : Math.round((Math.random() - 0.5) * 16), f: 1 };
    S.s.push(k);
    drawStickers(); select(S.s.length - 1); keep();
    say(`Added ${s.label}`);
  }
  function act(a) {
    if (sel == null) return;
    const k = S.s[sel];
    snap();
    if (a === "flip") { k.f *= -1; place(els[sel], k); }
    else if (a === "up" && sel < S.s.length - 1) { S.s.splice(sel, 1); S.s.splice(sel + 1, 0, k); sel += 1; drawStickers(); }
    else if (a === "down" && sel > 0) { S.s.splice(sel, 1); S.s.splice(sel - 1, 0, k); sel -= 1; drawStickers(); }
    else if (a === "copy") {
      if (S.s.length >= MAX) { hist.pop(); return; }
      S.s.push({ ...k, x: Math.min(1.1, k.x + 0.05), y: Math.min(1.1, k.y + 0.05) }); drawStickers(); select(S.s.length - 1);
    } else if (a === "remove") { S.s.splice(sel, 1); sel = null; drawStickers(); say(`Removed ${ST[k.id].label}`); }
    else { hist.pop(); return; }
    marks(); keep();
    if (sel != null) els[sel].focus({ preventScroll: true });
  }

  // ---- the trays ----
  (function trays() {
    const thumbs = $("pc-thumbs");
    TREES.forEach((t) => {
      const b = el("button"), im = new Image();
      b.type = "button"; b.setAttribute("role", "option"); b.setAttribute("aria-label", t.label); b.title = t.label;
      im.alt = ""; im.loading = "lazy"; im.src = art(t.src); b.append(im);
      b.addEventListener("click", () => setTree(t.id));
      thumbs.append(b);
    });
    const papers = $("pc-papers");
    PAPERS.forEach((p) => {
      const b = el("button");
      b.type = "button"; b.dataset.id = p.id; b.setAttribute("role", "radio"); b.setAttribute("aria-label", p.label); b.title = p.label;
      b.style.background = `radial-gradient(circle, ${p.dot} 0 1.3px, transparent 1.8px) 0 0 / 7px 7px, ${p.bg}`;
      b.addEventListener("click", () => { S.p = p.id; look(); keep(); });
      papers.append(b);
    });
    const tabs = $("pc-tabs");
    CATS.forEach((c, i) => {
      const first = STICKERS.find((s) => s.cat === c.id);
      if (!first) return;
      const b = el("button"), im = new Image();
      b.type = "button"; b.dataset.cat = c.id; b.setAttribute("role", "tab"); b.setAttribute("aria-selected", String(i === 0));
      im.alt = ""; im.src = art(first.src);
      b.append(im, document.createTextNode(c.label));
      b.addEventListener("click", () => tab(c.id));
      tabs.append(b);
    });
    tab(CATS[0].id);
    const pop = (k, list, make) => {
      const body = app.querySelector(`.pc-pop-body[data-for="${k}"]`);
      list.forEach((x) => {
        const b = el("button", "pc-opt");
        b.type = "button"; b.dataset.k = k === "cover" ? "cv" : k === "font" ? "fn" : "bg"; b.dataset.id = x.id;
        b.append(make(x), document.createTextNode(x.label));
        b.addEventListener("click", () => {
          S[b.dataset.k] = x.id; look(); keep();
          if (k === "cover" && open) toggle(false);
          say(`${x.label} ${k === "bg" ? "backdrop" : k}`);
        });
        body.append(b);
      });
    };
    pop("cover", COVERS, (x) => { const m = el("span", `pc-cv-mini pc-cv-${x.id}`); m.style.setProperty("--H", "70px");
      if (x.id === "window") m.append(el("span", "pc-win")); if (x.id === "stripes") m.append(el("span", "pc-tag")); if (x.id === "gold") m.insertAdjacentHTML("beforeend", STAR);
      return m; });
    pop("font", FONTS, (x) => { const s = el("span", "pc-fs", "Merry"); s.style.fontFamily = x.css; if (x.italic) s.style.fontStyle = "italic"; if (x.upper) s.style.textTransform = "uppercase"; return s; });
    pop("bg", BACKDROPS, (x) => { const s = el("span", "pc-sw"); s.style.background = `linear-gradient(160deg, ${x.stops[0]}, ${x.stops[1]} 55%, ${x.stops[2]})`; return s; });
  })();
  function tab(cat) {
    $("pc-tabs").querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.cat === cat)));
    const grid = $("pc-grid");
    grid.replaceChildren(...STICKERS.filter((s) => s.cat === cat).map((s) => {
      const b = el("button"), im = new Image();
      b.type = "button"; b.setAttribute("aria-label", `Add ${s.label}`); b.title = s.label;
      im.alt = ""; im.src = art(s.src); b.append(im);
      b.addEventListener("click", () => add(s.id));
      return b;
    }));
    grid.scrollLeft = 0;
  }
  function setTree(id) {
    if (id === S.t) return;
    snap(); S.t = id; drawTree(true); keep();
    say(TR[id].label);
    const b = $("pc-thumbs").querySelectorAll("button")[TREES.indexOf(TR[id])];
    if (b) b.scrollIntoView({ block: "nearest", inline: "center", behavior: reduce.matches ? "auto" : "smooth" });
  }
  const step = (n) => setTree(TREES[(TREES.indexOf(TR[S.t]) + n + TREES.length) % TREES.length].id);

  // ---- the pose of the card in 3D ----
  const FLAT = { tilt: 0, fa: 0, pz: 0, bs: 1, sc: 1, ty: 0 };
  const OPEN = { tilt: -17, fa: 90, pz: 0.3, bs: 0.8, sc: 0.7, ty: -0.13 };
  const SHUT = { tilt: -7, fa: 180, pz: 0.004, bs: 0.8, sc: 0.66, ty: 0.02 };
  let P = { ...FLAT }, ry = 0, open = false, anim = null, dragging = false, running = false;
  const easeIO = (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
  const back = (t) => { const c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; };
  const PLANS = {   // when each part of the pose moves, as [start, end] in the move's time
    unfold: { tilt: [0, 0.5], sc: [0, 0.5], ty: [0, 0.5], fa: [0.1, 0.62], pz: [0.5, 1, back], bs: [0.3, 0.75] },
    open: { tilt: [0, 0.55], sc: [0, 0.5], ty: [0, 0.55], fa: [0, 0.55], pz: [0.45, 1, back], bs: [0, 0.5] },
    shut: { pz: [0, 0.35], bs: [0, 0.3], fa: [0.25, 1], tilt: [0.2, 1], sc: [0.2, 1], ty: [0.2, 1] },
    flat: { pz: [0, 0.4], bs: [0, 0.6], fa: [0.2, 0.8], tilt: [0.3, 1], sc: [0.3, 1], ty: [0.3, 1] },
  };
  function go(to, plan, ms) {
    if (reduce.matches) { P = { ...to }; anim = null; apply(performance.now()); return; }
    anim = { from: { ...P }, to, plan: PLANS[plan], t0: performance.now(), ms };
    kick();
  }
  function apply(now) {
    const H = rig.offsetHeight || 1;
    const live = mode === "card" || mode === "view";
    const sway = live && !reduce.matches && !dragging ? Math.sin(now / 1700) * 4 : 0;
    rig.style.transform = `translateY(${(P.ty * H).toFixed(2)}px) scale3d(${P.sc}, ${P.sc}, ${P.sc}) rotateX(${P.tilt}deg) rotateY(${(ry + sway).toFixed(2)}deg)`;
    floor.style.transform = `translateZ(${P.fa > 120 ? 3 : 0}px) rotateX(${P.fa}deg)`;
    board.style.transform = P.pz || P.bs !== 1 ? `translateZ(${(P.pz * H).toFixed(2)}px) scale(${P.bs})` : "";
    board.style.visibility = P.fa > 176 ? "hidden" : "";
  }
  function tick(now) {
    if (anim) {
      const t = Math.min(1, (now - anim.t0) / anim.ms);
      for (const k of Object.keys(anim.to)) {
        const [a, b, ease] = anim.plan[k] || [0, 1];
        const u = Math.min(1, Math.max(0, (t - a) / (b - a)));
        P[k] = anim.from[k] + (anim.to[k] - anim.from[k]) * (ease || easeIO)(u);
      }
      if (t >= 1) anim = null;
    }
    apply(now);
    if (fx.snow && !reduce.matches) snowFrame();
    const on3d = mode === "card" || mode === "view";
    if (!document.hidden && (anim || (on3d && !reduce.matches) || (fx.snow && !reduce.matches))) requestAnimationFrame(tick);
    else running = false;
  }
  function kick() { if (!running) { running = true; requestAnimationFrame(tick); } }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) kick(); });
  function toggle(to) {
    open = to == null ? !open : to;
    go(open ? OPEN : SHUT, open ? "open" : "shut", 1100);
    say(open ? "The card is open" : "The card is closed");
  }

  // ---- modes ----
  let mode = "pick";
  function setMode(m) {
    const was = mode;
    mode = m;
    app.dataset.mode = m;
    app.querySelectorAll('[class*="pc-m-"]').forEach((e) => { e.hidden = ![...e.classList].includes(`pc-m-${m}`); });
    if (m === "card" || m === "view") fit();
    closePop(); closeMenu();
    sel = null;
    const on3d = m === "card" || m === "view";
    app.classList.toggle("pc-on3d", on3d);
    if (!on3d) { setFx("snow", false); setFx("lights", false); }
    drawStickers();
    if (on3d && (was === "pick" || was === "decorate" || was === "boot")) {
      ry = 0;
      if (m === "view") { P = { ...SHUT }; open = false; apply(performance.now()); kick(); }
      else { P = { ...FLAT }; open = true; go(OPEN, "unfold", 1500); }
    } else if (!on3d && P.sc !== 1) {
      ry = 0; open = false;
      if (was === "card") go(FLAT, "flat", 700); else { P = { ...FLAT }; apply(0); }
    }
    if (m === "card") { $("pc-to").value = S.to; $("pc-from").value = S.fr; $("pc-link").hidden = true; $("pc-said").textContent = ""; }
    if (was !== "boot") say({ pick: "Pick a tree", decorate: "Decorate your tree", card: "Your pop-up card", view: "A card for you" }[m]);
  }
  app.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.go)));
  app.querySelector(".pc-prev").addEventListener("click", () => step(-1));
  app.querySelector(".pc-next").addEventListener("click", () => step(1));
  $("pc-undo").addEventListener("click", undo);
  bar.addEventListener("click", (e) => { const b = e.target.closest("[data-st]"); if (b) act(b.dataset.st); });
  $("pc-fold").addEventListener("click", () => {
    const folded = app.classList.toggle("pc-folded");
    $("pc-fold").setAttribute("aria-expanded", String(!folded));
    $("pc-fold").setAttribute("aria-label", folded ? "Show the stickers" : "Hide the stickers");
    $("pc-fold").title = $("pc-fold").getAttribute("aria-label");
  });

  // ··· menu
  const menu = $("pc-menu"), more = $("pc-more");
  function closeMenu() { menu.hidden = true; more.setAttribute("aria-expanded", "false"); }
  more.addEventListener("click", (e) => { e.stopPropagation(); const show = menu.hidden; closeMenu(); if (show) { menu.hidden = false; more.setAttribute("aria-expanded", "true"); menu.querySelector("button").focus(); } });
  menu.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act]");
    if (!b) return;
    closeMenu();
    if (S.s.length) snap();
    S.s = []; sel = null; drawStickers(); keep();
    if (b.dataset.act === "restart") setMode("pick");
    say("Every sticker is off. Undo puts them back.");
  });

  // Cover, Font and Backdrop
  const popBox = $("pc-pop");
  function closePop() { popBox.hidden = true; app.querySelectorAll("[data-pop]").forEach((b) => b.setAttribute("aria-expanded", "false")); }
  app.querySelectorAll("[data-pop]").forEach((b) => b.addEventListener("click", (e) => {
    e.stopPropagation();
    const show = b.getAttribute("aria-expanded") !== "true";
    closePop();
    if (!show) return;
    popBox.hidden = false;
    popBox.querySelectorAll(".pc-pop-body").forEach((x) => { x.hidden = x.dataset.for !== b.dataset.pop; });
    b.setAttribute("aria-expanded", "true");
    const on = popBox.querySelector(`.pc-pop-body[data-for="${b.dataset.pop}"] [aria-pressed="true"]`);
    if (on) on.focus({ preventScroll: true });
  }));
  document.addEventListener("click", (e) => {
    if (!popBox.hidden && !popBox.contains(e.target)) closePop();
    if (!menu.hidden && !menu.contains(e.target)) closeMenu();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { if (!popBox.hidden) closePop(); else if (!menu.hidden) { closeMenu(); more.focus(); } else if (sel != null) select(null); }
  });

  // ---- pointers on the stage ----
  const pts = new Map();
  let g = null;   // the gesture going on: move, turn, pinch, spin or swipe
  const boardBox = () => board.getBoundingClientRect();
  function center(k) { const r = boardBox(); return [r.left + k.x * r.width, r.top + k.y * r.height]; }
  stage.addEventListener("pointerdown", (e) => {
    if (e.button > 0) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (mode === "decorate") {
      const st = e.target.closest(".pc-st");
      // On a small sticker the handle's touch area reaches its middle: a press
      // near the middle moves the sticker, and only one out by the corner turns it.
      let handle = e.target.closest(".pc-h");
      if (handle && st) {
        const b = st.getBoundingClientRect();
        if (Math.hypot(e.clientX - (b.left + b.width / 2), e.clientY - (b.top + b.height / 2)) < Math.min(b.width, b.height) * 0.35) handle = null;
      }
      if (pts.size === 2 && sel != null) {
        const [[ax, ay], [bx, by]] = [...pts.values()], k = S.s[sel];
        if (!g || !g.snapped) snap();
        g = { type: "pinch", a0: Math.atan2(by - ay, bx - ax), d0: Math.hypot(bx - ax, by - ay) || 1, r0: k.r, w0: k.w, snapped: true, moved: true };
        stage.setPointerCapture(e.pointerId);
        return;
      }
      if (st) {
        const i = +st.dataset.i, k = S.s[i];
        e.preventDefault();
        if (sel !== i) select(i, true); else st.focus({ preventScroll: true });
        const [cx, cy] = center(k);
        g = handle
          ? { type: "turn", a0: Math.atan2(e.clientY - cy, e.clientX - cx), d0: Math.hypot(e.clientX - cx, e.clientY - cy) || 1, r0: k.r, w0: k.w, cx, cy }
          : { type: "move", x0: e.clientX, y0: e.clientY, kx: k.x, ky: k.y };
        g.moved = false; g.snapped = false;
        stage.setPointerCapture(e.pointerId);
      } else {
        g = { type: "blank", x0: e.clientX, y0: e.clientY, moved: false };
      }
    } else if (mode === "pick") {
      g = { type: "swipe", x0: e.clientX, y0: e.clientY };
    } else {
      dragging = true;
      g = { type: "spin", x0: e.clientX, ry0: ry, moved: false, onCard: !!e.target.closest("#pc-rig") };
      stage.setPointerCapture(e.pointerId);
      kick();
    }
  });
  stage.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId) || !g) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (g.type === "spin") {
      const dx = e.clientX - g.x0;
      if (Math.abs(dx) > 5) g.moved = true;
      ry = Math.max(-55, Math.min(55, g.ry0 + dx * 0.35));
      return;
    }
    if (sel == null) return;
    const k = S.s[sel], r = boardBox();
    const first = () => { if (!g.snapped) { snap(); g.snapped = true; } g.moved = true; };
    if (g.type === "move") {
      const dx = e.clientX - g.x0, dy = e.clientY - g.y0;
      if (!g.moved && Math.hypot(dx, dy) < 3) return;
      first();
      k.x = Math.min(1.15, Math.max(-0.15, g.kx + dx / r.width));
      k.y = Math.min(1.15, Math.max(-0.15, g.ky + dy / r.height));
    } else if (g.type === "turn") {
      first();
      const a = Math.atan2(e.clientY - g.cy, e.clientX - g.cx), d = Math.hypot(e.clientX - g.cx, e.clientY - g.cy);
      k.r = Math.round(g.r0 + ((a - g.a0) * 180) / Math.PI);
      k.w = Math.min(0.95, Math.max(0.04, (g.w0 * d) / g.d0));
    } else if (g.type === "pinch" && pts.size >= 2) {
      const [[ax, ay], [bx, by]] = [...pts.values()];
      k.r = Math.round(g.r0 + ((Math.atan2(by - ay, bx - ax) - g.a0) * 180) / Math.PI);
      k.w = Math.min(0.95, Math.max(0.04, (g.w0 * Math.hypot(bx - ax, by - ay)) / g.d0));
    } else return;
    place(els[sel], k);
  });
  function up(e) {
    if (!pts.has(e.pointerId)) return;
    const start = g;
    pts.delete(e.pointerId);
    if (!start) return;
    if (start.type === "pinch" && pts.size) return;
    if (start.type === "swipe") {
      const dx = e.clientX - start.x0, dy = e.clientY - start.y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1);
    } else if (start.type === "blank") {
      if (Math.hypot(e.clientX - start.x0, e.clientY - start.y0) < 6) select(null);
    } else if (start.type === "spin") {
      dragging = false;
      if (!start.moved && start.onCard && e.type === "pointerup") toggle();
    } else if (start.moved) keep();
    g = null;
    pts.clear();
  }
  stage.addEventListener("pointerup", up);
  stage.addEventListener("pointercancel", up);
  stage.addEventListener("lostpointercapture", (e) => { if (pts.has(e.pointerId)) up(e); });

  // keys on a sticker, and on the card
  layer.addEventListener("keydown", (e) => {
    const st = e.target.closest(".pc-st");
    if (!st || mode !== "decorate") return;
    const i = +st.dataset.i, k = S.s[i], big = e.shiftKey ? 0.05 : 0.01;
    if (sel !== i) select(i);
    const nudge = { ArrowLeft: ["x", -big], ArrowRight: ["x", big], ArrowUp: ["y", -big], ArrowDown: ["y", big] }[e.key];
    let hit = true;
    if (nudge) { snap(); k[nudge[0]] = Math.min(1.15, Math.max(-0.15, k[nudge[0]] + nudge[1])); }
    else if (e.key === "+" || e.key === "=") { snap(); k.w = Math.min(0.95, k.w * 1.08); }
    else if (e.key === "-" || e.key === "_") { snap(); k.w = Math.max(0.04, k.w / 1.08); }
    else if (e.key === "]") { snap(); k.r += 5; }
    else if (e.key === "[") { snap(); k.r -= 5; }
    else if (e.key === "Delete" || e.key === "Backspace") act("remove");
    else if (e.key === "Enter" || e.key === " ") select(i);
    else hit = false;
    if (!hit) return;
    e.preventDefault();
    if (S.s[i] === k) { place(els[i], k); keep(); }
  });
  stage.tabIndex = -1;
  rig.setAttribute("aria-label", "Your card");
  stage.addEventListener("keydown", (e) => {
    if ((mode === "card" || mode === "view") && (e.key === "Enter" || e.key === " ") && e.target === stage) { e.preventDefault(); toggle(); }
  });

  // ---- snow and lights ----
  let flakes = [], sctx = null;
  function sizeSnow() {
    const r = main.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
    snowCv.width = Math.round(r.width * dpr); snowCv.height = Math.round(r.height * dpr);
    sctx = snowCv.getContext("2d"); sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return r;
  }
  function makeFlakes() {
    const r = sizeSnow(), n = Math.min(170, Math.round((r.width * r.height) / 3200));
    flakes = Array.from({ length: n }, () => ({ x: Math.random() * r.width, y: Math.random() * r.height, s: 1 + Math.random() * 2.8,
      v: 0.35 + Math.random() * 0.8, p: Math.random() * 6.3 }));
    flakes.w = r.width; flakes.h = r.height;
  }
  function snowFrame(still) {
    if (!sctx) return;
    const { w, h } = flakes;
    sctx.clearRect(0, 0, w, h);
    sctx.fillStyle = "rgba(255,255,255,.92)";
    for (const f of flakes) {
      if (!still) { f.y += f.v * (0.6 + f.s / 3); f.p += 0.02; f.x += Math.sin(f.p) * 0.35; if (f.y > h + 4) { f.y = -4; f.x = Math.random() * w; } }
      sctx.beginPath(); sctx.arc(f.x, f.y, f.s, 0, 6.283); sctx.fill();
    }
  }
  function setFx(k, on) {
    fx[k] = on;
    app.querySelector(`.pc-cord[data-fx="${k}"]`).setAttribute("aria-pressed", String(on));
    if (k === "lights") {
      app.classList.toggle("pc-lit", on);
      els.forEach((d, i) => { const im = d.querySelector("img"); if (S.s[i] && ST[S.s[i].id].lit) im.src = srcOf(S.s[i]); });
    } else if (on) { makeFlakes(); if (reduce.matches) snowFrame(true); else kick(); }
    else if (sctx) sctx.clearRect(0, 0, snowCv.width, snowCv.height);
  }
  app.querySelectorAll(".pc-cord").forEach((c) => {
    let y0 = null, most = 0;
    c.addEventListener("pointerdown", (e) => { y0 = e.clientY; most = 0; c.classList.remove("pc-spring"); c.setPointerCapture(e.pointerId); });
    c.addEventListener("pointermove", (e) => {
      if (y0 == null) return;
      const d = Math.max(0, Math.min(70, e.clientY - y0));
      most = Math.max(most, d);
      c.style.setProperty("--pull", `${d}px`);
    });
    const letGo = () => { y0 = null; c.classList.add("pc-spring"); c.style.setProperty("--pull", "0px"); };
    c.addEventListener("pointerup", letGo); c.addEventListener("pointercancel", letGo);
    c.addEventListener("click", () => {
      if (most < 8 && !reduce.matches) {   // a tap or a key: the cord gets a little tug
        c.classList.remove("pc-spring"); c.style.setProperty("--pull", "26px");
        requestAnimationFrame(() => requestAnimationFrame(() => { c.classList.add("pc-spring"); c.style.setProperty("--pull", "0px"); }));
      }
      most = 0;
      const k = c.dataset.fx;
      setFx(k, !fx[k]);
      say(`${k === "snow" ? "Snow" : "Lights"} ${fx[k] ? "on" : "off"}`);
    });
  });
  new ResizeObserver(() => { if (fx.snow) { makeFlakes(); if (reduce.matches) snowFrame(true); } }).observe(main);

  // ---- To and From ----
  $("pc-to").addEventListener("input", (e) => { S.to = text(e.target.value); look(); keep(); });
  $("pc-from").addEventListener("input", (e) => { S.fr = text(e.target.value); look(); keep(); });

  // ---- the picture: the open card from the front, with snow and lights on ----
  const load = (u) => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = no; im.src = u; });
  function archPath(x, l, t, w, h) {
    const r = w / 2;
    x.beginPath(); x.moveTo(l, t + h); x.lineTo(l, t + r); x.arc(l + r, t + r, r, Math.PI, 0); x.lineTo(l + w, t + h); x.closePath();
  }
  function dots(x, l, t, w, h, col, gap, rad) {
    x.fillStyle = col;
    for (let yy = t + gap / 2; yy < t + h; yy += gap) for (let xx = l + gap / 2; xx < l + w; xx += gap) { x.beginPath(); x.arc(xx, yy, rad, 0, 6.283); x.fill(); }
  }
  function fitText(x, s, font, size, max) {
    let px = size;
    do { x.font = font(px); px -= 2; } while (x.measureText(s).width > max && px > 10);
  }
  async function picture() {
    const W = 1080, H = 1350, c = document.createElement("canvas");
    c.width = W; c.height = H;
    const x = c.getContext("2d");
    const b = find(BACKDROPS, S.bg), p = find(PAPERS, S.p), f = find(FONTS, S.fn);
    const bgG = x.createLinearGradient(0, 0, W * 0.55, H);
    bgG.addColorStop(0, b.stops[0]); bgG.addColorStop(0.55, b.stops[1]); bgG.addColorStop(1, b.stops[2]);
    x.fillStyle = bgG; x.fillRect(0, 0, W, H);
    const AH = 900, AW = AH / 1.4, L = (W - AW) / 2, T = 150, B = T + AH;
    // the floor, seen from just above: a band in front of the card
    x.save();
    x.beginPath(); x.moveTo(L, B); x.lineTo(L + AW, B); x.lineTo(L + AW + 70, B + 120);
    x.quadraticCurveTo(W / 2, B + 190, L - 70, B + 120); x.closePath();
    x.fillStyle = p.bg; x.fill(); x.clip();
    dots(x, L - 80, B, AW + 160, 200, p.dot, AH / 20, AH / 300);
    const sh = x.createLinearGradient(0, B, 0, B + 160); sh.addColorStop(0, "rgba(40,0,10,.35)"); sh.addColorStop(1, "rgba(40,0,10,0)");
    x.fillStyle = sh; x.fillRect(0, B, W, 200);
    x.restore();
    // the arch
    x.save();
    x.shadowColor = "rgba(70,10,30,.45)"; x.shadowBlur = 40; x.shadowOffsetY = 18;
    archPath(x, L, T, AW, AH); x.fillStyle = p.bg; x.fill();
    x.restore();
    x.save(); archPath(x, L, T, AW, AH); x.clip(); dots(x, L, T, AW, AH, p.dot, AH / 20, AH / 300);
    x.lineWidth = AH / 45; x.strokeStyle = "rgba(255,255,255,.22)"; archPath(x, L, T, AW, AH); x.stroke(); x.restore();
    // the greeting
    x.fillStyle = p.ink; x.textAlign = "center"; x.textBaseline = "alphabetic";
    const style = f.italic ? "italic " : "";
    const g = f.upper ? GREETING.toUpperCase() : GREETING;
    fitText(x, g, (px) => `${style}${px}px ${f.css}`, AH * 0.068, AW * 0.56);
    x.fillText(g, W / 2, T + AH * 0.135);
    // the bulbs, lit
    const pts = window.__pcBulbs.pts, cols = window.__pcBulbs.cols, sx = AW / 100, sy = AH / 140;
    x.strokeStyle = "#234a37"; x.lineWidth = 0.5 * sx;
    x.beginPath(); x.moveTo(L + 4.5 * sx, B - 4 * sy); x.lineTo(L + 4.5 * sx, T + 50 * sy); x.arc(L + 50 * sx, T + 50 * sy, 45.5 * sx, Math.PI, 0); x.lineTo(L + 95.5 * sx, B - 4 * sy); x.stroke();
    pts.forEach(([px, py], i) => {
      const cx = L + px * sx, cy = T + py * sy, col = cols[i % cols.length];
      const glow = x.createRadialGradient(cx, cy, 0, cx, cy, 5.5 * sx); glow.addColorStop(0, col); glow.addColorStop(1, "rgba(255,255,255,0)");
      x.globalAlpha = 0.8; x.fillStyle = glow; x.beginPath(); x.arc(cx, cy, 5.5 * sx, 0, 6.283); x.fill();
      x.globalAlpha = 1; x.fillStyle = col; x.beginPath(); x.arc(cx, cy, 1.7 * sx, 0, 6.283); x.fill();
    });
    // the board: the tree and its stickers, at 0.8 from the arch's foot
    const bw = AW * 0.8, bh = AH * 0.8, bl = L + (AW - bw) / 2, bt = B - bh;
    const tree = TR[S.t], timg = await load(art(tree.src));
    x.save();
    x.shadowColor = "rgba(40,0,15,.35)"; x.shadowBlur = 22; x.shadowOffsetY = 16;
    const boxW = bw * 0.84, boxH = bh * 0.84, ratio = timg.naturalHeight / timg.naturalWidth;
    let tw = boxW, th = boxW * ratio;
    if (th > boxH) { th = boxH; tw = boxH / ratio; }
    x.drawImage(timg, bl + bw * 0.08 + (boxW - tw) / 2, bt + bh * 0.12 + (boxH - th), tw, th);
    const imgs = await Promise.all(S.s.map((k) => load(art(ST[k.id].lit || ST[k.id].src)).catch(() => null)));
    S.s.forEach((k, i) => {
      if (!imgs[i]) return;
      const w = k.w * bw, h = w * ST[k.id].ratio;
      x.save(); x.translate(bl + k.x * bw, bt + k.y * bh); x.rotate((k.r * Math.PI) / 180); x.scale(k.f, 1);
      x.shadowColor = "rgba(40,0,15,.3)"; x.shadowBlur = 6; x.shadowOffsetY = 3;
      const nr = imgs[i].naturalHeight / imgs[i].naturalWidth;
      let dw = w, dh = w * nr;
      if (dh > h) { dh = h; dw = h / nr; }
      x.drawImage(imgs[i], -dw / 2, -dh / 2, dw, dh);
      x.restore();
    });
    x.restore();
    // snow
    x.fillStyle = "rgba(255,255,255,.9)";
    let seed = 7;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (let i = 0; i < 190; i++) { x.beginPath(); x.arc(rnd() * W, rnd() * H, 1.6 + rnd() * 4.2, 0, 6.283); x.fill(); }
    // who it's for, and where it was made
    x.fillStyle = b.fg; x.textAlign = "center";
    const line = [S.to && `To ${S.to}`, S.fr && `with love, ${S.fr}`].filter(Boolean).join("   ·   ");
    if (line) { fitText(x, line, (px) => `${style}${px}px ${f.css}`, 52, W - 120); x.fillText(line, W / 2, H - 70); }
    x.font = "600 22px ui-rounded, system-ui, sans-serif"; x.globalAlpha = 0.7; x.textAlign = "right";
    x.fillText(`${location.host}/tools/popup-card`, W - 32, H - 22); x.globalAlpha = 1;
    return new Promise((ok) => c.toBlob(ok, "image/png"));
  }
  async function savePicture(btn) {
    const said = $("pc-said");
    btn.disabled = true;
    try {
      const blob = await picture();
      const file = new File([blob], "pop-up-card.png", { type: "image/png" });
      const phone = matchMedia("(pointer: coarse)").matches;
      if (phone && navigator.canShare && navigator.canShare({ files: [file] })) {
        try { await navigator.share({ files: [file], title: "A pop-up card for you" }); } catch (e) { if (e.name !== "AbortError") throw e; }
      } else {
        const a = el("a"), url = URL.createObjectURL(blob);
        a.href = url; a.download = "pop-up-card.png"; document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
      }
      said.textContent = "Picture saved"; say("Picture saved");
    } catch (e) {
      said.textContent = "Couldn't make the picture. Try again."; say(said.textContent);
    } finally { btn.disabled = false; }
  }
  $("pc-save").addEventListener("click", (e) => savePicture(e.currentTarget));
  $("pc-save2").addEventListener("click", (e) => savePicture(e.currentTarget));
  $("pc-copy").addEventListener("click", async () => {
    const url = `${location.origin}${location.pathname}#c=${encode(pack())}`, said = $("pc-said"), box = $("pc-link");
    try { await navigator.clipboard.writeText(url); said.textContent = "Link copied. It opens your card, closed."; box.hidden = true; }
    catch (e) { box.hidden = false; box.value = url; box.focus(); box.select(); said.textContent = "Copy this link:"; }
    say(said.textContent);
  });
  window.__pc = { encode, decode, clean, pack, state: () => S, picture };   // for the UAT script

  // ---- start ----
  let start = "pick", viewing = false;
  const m = location.hash.match(/^#c=([A-Za-z0-9_-]+)$/);
  if (m) { try { S = clean(decode(m[1])); viewing = true; } catch (e) { S = fresh(); } }
  if (!viewing) {
    try { const d = JSON.parse(localStorage.getItem("pc-draft") || "null"); if (d) { S = clean(d); if (S.s.length) start = "decorate"; } } catch (e) { /* none */ }
  }
  window.addEventListener("hashchange", () => location.reload());
  mode = "boot";
  look(); drawTree(); drawStickers();
  setMode(viewing ? "view" : start);
  reduce.addEventListener("change", () => { if (fx.snow) setFx("snow", true); kick(); });
})();
