// The ROI calculator (/tools/roi): the whole sum runs here, in the browser, so nothing typed leaves the page.
// D is Copper Pot's starting numbers: round guesses, except cpc, gpt-6-luna's measured cost per chat (WORKSHOP.md).
// tests/test_roi_calc.py reads D from this line and checks the FAQ's numbers against the same sum.
const D = { chats: 2000, ticket: "4.00", mins: 8, rate: 30, res: 40, reopen: 6, cpc: 0.00021, build: 5000, upkeep: 800, handoff: 0, ramp: 0 };
const K = Object.keys(D), $ = (id) => document.getElementById(id);
const q = new URLSearchParams(location.search);
for (const k of K) $(k).value = q.has(k) ? q.get(k) : D[k];
// A box past its limit (a rate over 100%, anything below 0) is set back to it at once, and says so under its label.
const CAP = { res: 100, reopen: 100, handoff: 200, ramp: 24, t_cache: 100 };
function clamp(el) {
  const x = parseFloat(el.value), cap = CAP[el.id], lab = el.closest("label");
  let say = "", note = lab && lab.querySelector(".clamp");
  if (x < 0) { el.value = 0; say = "It can't be below 0, so it's set to 0."; }
  else if (cap && x > cap) { el.value = cap; say = el.id === "ramp" ? `${cap} months is the most, so it's set to ${cap}.` : `${cap}% is the most, so it's set to ${cap}%.`; }
  if (!say || !lab) { note?.remove(); return; }
  if (!note) { note = document.createElement("span"); note.className = "clamp"; note.setAttribute("role", "status"); lab.append(note); }
  note.textContent = say;
  el.closest("details")?.setAttribute("open", "");  // a link's number in a closed fold: open it, so the note shows
}
const unclamp = (id) => $(id).closest("label").querySelector(".clamp")?.remove();
for (const el of document.querySelectorAll(".roi input[type=number]")) clamp(el);
// The address follows your numbers (only the ones that differ from the start), so Share, a bookmark or the CSV's link
// opens on them. The Share pill by the title asks for shareUrl when it's pressed (seo.TOOL_SHARE_JS).
function keep() {
  const p = new URLSearchParams();
  for (const k of K) { const x = $(k).value; if (x !== "" && parseFloat(x) !== parseFloat(D[k])) p.set(k, x); }
  const s = p.toString(), url = location.pathname + (s ? "?" + s : "");
  if (url === location.pathname + location.search) return;
  history.replaceState(history.state, "", url);
  // Shared, the numbers go as a short link (web/share.js, workshop/links.py): start it once the typing stops, so a
  // phone's share sheet, which can't wait, has it at the press.
  clearTimeout(keep.timer);
  if (s) keep.timer = setTimeout(() => window.Share?.short(window.shareUrl()), 800);
}
// The frame's links open the page; a link the site has made short already goes as that (web/share.js).
window.shareUrl = () => {
  const long = location.href.split("#")[0].replace("/tools/roi/embed", "/tools/roi");
  return window.Share?.now ? Share.now(long) : long;
};
const v = (id) => { const x = parseFloat($(id).value); return Number.isFinite(x) && x > 0 ? x : 0; };
const n0 = (x) => Math.round(x).toLocaleString("en-US");
const usd = (x) => {
  const a = Math.abs(x), s = x < 0 ? "−$" : "$";
  if (a === 0) return "$0";
  if (a < 0.01) return s + a.toPrecision(2).replace(/0+$/, "");
  if (a < 10) return s + a.toFixed(2);
  if (a < 100) return s + (Math.abs(a - Math.round(a)) < 0.005 ? Math.round(a) : a.toFixed(2));
  return s + n0(a);
};
const pct = (x) => (x < 10 ? Math.round(x * 10) / 10 : Math.round(x)) + "%";
const months = (p) => (p < 1 ? "under a month" : p.toFixed(1) + " months");
const MODELS = {
  0.00021: "About 2 cents per 100 chats on gpt-6-luna, the cheapest model we tested.",
  0.00036: "About 4 cents per 100 chats on claude-haiku-5-5, in our tests.",
  0.0055: "About half a cent a chat on claude-sonnet-5-5, the priciest model we tested.",
  2: "A flat fee per conversation, as some platforms bill.",
};
const tens = (x) => String(Math.round(x * 10) / 10);
const mo = (r) => `${r} month${r === 1 ? "" : "s"}`;
const WORDS = { 8: "Eight", 9: "Nine" };
const dol = (x) => (Number.isInteger(x) ? "$" + x : usd(x));
let before = null, liveT = 0;

function tick() {
  const m = v("mins"), r = v("rate"), t = (m / 60) * r;
  $("tickOut").innerHTML = `${n0(m)} minutes × ${usd(r)} an hour = <b>${usd(t)}</b> a chat.`;
  $("useTick").textContent = `Use ${usd(t)} a chat`;
  return t;
}

function draw() {
  const c = v("chats"), t = v("ticket"), res = Math.min(v("res"), 100) / 100, ro = Math.min(v("reopen"), 100) / 100;
  const cpc = v("cpc"), b = v("build"), u = v("upkeep"), m = v("mins"), rate = v("rate");
  const h = Math.min(v("handoff"), 200) / 100, ramp = Math.min(Math.round(v("ramp")), 24);
  const resolved = c * res, back = resolved * ro, real = resolved - back, person = c - real;
  // every chat a person still takes (the hand-offs and the ones that come back) takes h longer than a fresh one
  const saved = real * t, extra = person * t * h, run = c * cpc, costs = run + u, net = saved - extra - costs;
  // k: what the resolved chats are worth a month at the full rate, their time and the slower hand-offs they spare.
  // While it climbs (ramp months, evenly from 0%) it saves less: k × ramp ÷ 2 in all.
  const k = saved * (1 + h), R = k > 0 ? ramp : 0, n = { b, net, k, R };
  const pay = payOf(n), climb = (k * R) / 2;
  // break-even: each chat that stays resolved spares t, plus the t × h its hand-off would have cost
  const need = t > 0 ? (costs + c * t * h) / (t * (1 + h)) : Infinity, needResolved = ro < 1 ? need / (1 - ro) : Infinity;
  const be = c > 0 ? needResolved / c : Infinity;
  const fromMins = m > 0 && Math.abs(tick() - t) < 0.005;
  const hrs = fromMins ? ` <em>(about ${n0((real * m) / 60)} hours at ${n0(m)} minutes each)</em>` : "";
  const hp = pct(h * 100);

  $("net").textContent = usd(Math.abs(net));
  $("netLabel").textContent = net >= 0 ? "Saves each month, after costs" : "Loses each month, after costs";
  $("net").className = "num " + (net >= 0 ? "pos" : "neg");
  $("netBox").className = "stat" + (net >= 0 ? "" : " bad");
  $("netWords").textContent = net >= 0
    ? `${usd(saved)} of a person's time, less ${usd(costs)} to run and keep up` + (extra > 0 ? ` and ${usd(extra)} of slower hand-offs.` : ".")
    : extra > 0 ? `It costs ${usd(costs)} to run and keep up and ${usd(extra)} in slower hand-offs, more than the ${usd(saved)} it saves.`
    : `It costs ${usd(costs)} to run and keep up, more than the ${usd(saved)} it saves.`;
  $("payLabel").textContent = b === 0 ? "Build to pay back" : pay === null ? "Pays back the build" : "Pays back the build in";
  $("payback").textContent = b === 0 ? "None" : pay === null ? "Never" : months(pay);
  $("payWords").textContent = b === 0 ? "you put $0 to build it" : pay === null ? "it costs more than it saves each month"
    : `the ${usd(b)} to build it` + (R ? `, with a ${R}-month climb` : "");
  $("netWhy").hidden = net >= 0;
  if (net < 0) {
    // Say which side is too big: the per-chat cost on every chat, or the upkeep.
    const share = cpc / t, feeBe = ro < 1 ? cpc / (t * (1 - ro)) : Infinity;
    $("netWhy").textContent = t === 0 ? "Why: a person's cost per chat is $0 here, so there's nothing to save."
      : real === 0 ? "Why: no chats stay resolved, so it saves nothing."
      : run > saved && share >= 1 ? `Why: the agent's ${dol(cpc)} a chat is more than a person's ${dol(t)}, and it's charged on every chat, resolved or not.`
      : run > saved ? `Why: the ${dol(cpc)} is charged on every chat, resolved or not, and that's ${share === 0.5 ? "half" : pct(share * 100)} of a person's ${dol(t)}. To pay the fee alone it must resolve ${pct(feeBe * 100)} of chats; yours is ${pct(res * 100)}.`
      : extra > 0 && saved - costs > 0 ? `Why: ${n0(person)} chats still reach a person, each ${hp} longer, and that ${usd(extra)} is more than the ${usd(saved - costs)} it would save.`
      : `Why: the ${usd(u)} of upkeep is more than the ${usd(saved - run)} left after running it. More chats, or more of them resolved, would cover it.`;
  }
  const on = Math.min(res * 10, 10);
  $("resSay").innerHTML = `<b>${tens(on)} in 10</b> resolved by the agent, ${tens(10 - on)} go to a person.`;
  $("reSum").textContent = `Some of the resolved ones come back: ${pct(ro * 100)}`;
  $("handSum").textContent = `Hand-offs take a person longer: ${hp}`;
  $("handOut").innerHTML = h > 0 ? `${n0(person)} chats still reach a person, each ${hp} longer: <b>−${usd(extra)}</b> a month.`
    : "At 0%, a hand-off takes a person as long as a fresh chat.";
  $("rampSum").textContent = `It reaches its full rate: ${ramp ? "in " + mo(ramp) : "at once"}`;
  $("rampLabel").textContent = `Months to reach ${pct(res * 100)}`;
  $("rampOut").innerHTML = R ? `It starts at 0% and climbs evenly to ${pct(res * 100)} by month ${R}: <b>${usd(climb)}</b> less saved on the way.`
    : `At 0, it resolves ${pct(res * 100)} from its first day.`;
  $("be").textContent = be > 1 ? "out of reach" : pct(be * 100);
  $("beWords").textContent = be > 1 ? "it would need more chats than you get" : `of chats resolved, to cover costs. Yours: ${pct(res * 100)}.`;
  // the hours a person gets back: the chats it keeps from them, less the slower hand-offs, at the minutes a chat takes
  const freed = m > 0 ? ((real - person * h) * m) / 60 : 0, fte = freed / 160;
  $("hours").innerHTML = freed >= 1 ? `Frees about <b>${n0(freed)} hours</b> of a person's time a month${fromMins ? "" : ` (at ${n0(m)} minutes a chat)`}`
    + (fte >= 0.1 ? `: about <b>${fte.toFixed(1)}</b> of a full-time person.` : ".") : "";
  $("perReal").innerHTML = real > 0 ? `Each chat it resolves for good costs <b>${usd(costs / real)}</b> to run and keep up, against <b>${usd(t)}</b> of a person's time.`
    : "No chats stay resolved, so nothing is saved.";
  $("cpcNote").textContent = MODELS[cpc] || "";
  const each = net > 0 ? `${usd(net)} a month` : net < 0 ? `${usd(-net)} a month` : "";
  $("paySub").innerHTML = (b > 0 ? `It starts at ${usd(-b)}, the build, and ` : "With nothing to build, it ")
    + (R ? `dips at first while the agent climbs to ${pct(res * 100)} in ${mo(R)}, then ${net > 0 ? "rises " + each : net < 0 ? "falls " + each : "stays flat"}.`
      : net > 0 ? `climbs ${each}.` : net < 0 ? `falls ${each}.` : "stays there.")
    + `<span class="sr"> After ${span(pay)} months: ${signed(cum(n, span(pay)))}.</span>`;
  $("lineCount").textContent = WORDS[h > 0 ? 9 : 8];
  now = { res, be, b, net, pay, saved, run, u, extra, k, R };
  meter(now); moveLine(now); stick();
  $("pbNet").textContent = net >= 0 ? `Saves ${usd(net)} a month` : `Loses ${usd(-net)} a month`;
  $("pbPay").textContent = b === 0 ? "nothing to build" : pay === null ? "never pays back" : `pays back in ${months(pay)}`;
  clearTimeout(liveT);
  liveT = setTimeout(() => { $("live").textContent = `${$("pbNet").textContent} after costs, ${$("pbPay").textContent}.`; }, 700);

  const payLine = b === 0 ? [`<b>Pays back the build.</b> Nothing to build, so nothing to pay back.`, "None"]
    : pay === null ? [`<b>Pays back the build.</b> Nothing is left each month, so the ${usd(b)} never comes back.`, "Never"]
    : R && pay < R ? [`<b>Pays back the build.</b> It covers the ${usd(b)} while it is still climbing to ${pct(res * 100)}, before month ${R}.`, months(pay)]
    : R ? [`<b>Pays back the build.</b> The climb to ${pct(res * 100)} in ${mo(R)} saves ${usd(climb)} less than the full rate, so (${usd(b)} + ${usd(climb)}) ÷ ${usd(net)} a month.`, months(pay)]
    : [`<b>Pays back the build.</b> ${usd(b)} ÷ ${usd(net)} a month.`, months(pay)];
  const costLine = h > 0 ? `${usd(costs)} of costs, plus ${usd(c * t * h)} if every chat were handed off, ÷ ${usd(t * (1 + h))}, what each chat that stays resolved spares,`
    : `${usd(costs)} of costs ÷ ${usd(t)} a chat`;
  const beLine = t === 0
    ? [`<b>Break-even.</b> A person's time costs nothing here, so there is nothing to save.`, "out of reach"]
    : be > 1
    ? [`<b>Break-even.</b> ${costLine} = ${n0(need)} chats that must stay resolved: more than the ${n0(c)} you get.`, "out of reach"]
    : [`<b>Break-even.</b> ${costLine} = ${n0(need)} chats that must stay resolved. With ${pct(ro * 100)} coming back, that's ${n0(needResolved)} resolved: ${pct(be * 100)} of ${n0(c)}.`, pct(be * 100)];
  const S = [
    ["What it saves", [
      [`<b>Chats the agent resolves.</b> ${n0(c)} chats × ${pct(res * 100)} = ${n0(resolved)}. <em>The other ${n0(c - resolved)} still go to a person, as today.</em>`, n0(resolved)],
      [`<b>Take out the ones that come back.</b> ${pct(ro * 100)} of ${n0(resolved)} is ${n0(back)} chats that reopen within 48 hours, which leaves ${n0(real)} that stay resolved.`, n0(real)],
      [`<b>A person's time saved.</b> ${n0(real)} chats × ${usd(t)} each.${hrs}`, usd(saved)],
    ]],
    ["What it costs", [
      [`<b>Running the agent.</b> ${n0(c)} chats × ${usd(cpc)}. <em>Every chat counts, resolved or not.</em>`, "−" + usd(run)],
      [`<b>Upkeep.</b> Reading chats each week, fixes, hosting.`, "−" + usd(u)],
      ...(h > 0 ? [[`<b>Slower hand-offs.</b> ${n0(person)} chats still reach a person, each ${hp} longer: ${n0(person)} × ${usd(t)} × ${hp}.`, "−" + usd(extra)]] : []),
    ]],
    ["What's left", [
      [`<b>${net >= 0 ? "Saves" : "Loses"} each month, after costs.</b> ${usd(saved)} − ${usd(run)} − ${usd(u)}${h > 0 ? " − " + usd(extra) : ""}.`, usd(net), "total"],
      payLine,
      beLine,
    ]],
  ];
  $("sum").innerHTML = S.map(([h, L]) => `<h3>${h}</h3><ol class="sum">` + L.map(([w, r, cls]) =>
    `<li class="${cls || ""}"><span class="w">${w}</span><span class="r">${r}</span></li>`).join("") + "</ol>").join("");
  fall(now);
  keep();

  for (const ch of document.querySelectorAll("[data-res]")) ch.setAttribute("aria-pressed", String(+ch.dataset.res === v("res")));
  for (const ch of document.querySelectorAll("[data-cpc]")) ch.setAttribute("aria-pressed", String(+ch.dataset.cpc === cpc));
  $("whatIf").textContent = before === null ? "What if a chat cost $2?" : `Back to ${usd(before)} a chat`;
  $("whatWhy").textContent = before === null ? "Some platforms bill a flat fee per conversation in place of the model's cost." : "";
}

// The break-even bar under step 2: red up to the rate that covers the costs, green after it, and your rate as a pill
// you can drag (a real range input over the bar, so keys work too). Net grows with the rate, so left of the line loses.
function meter({ res, be }) {
  const m = $("meter"), r = Math.min(res * 100, 100), out = !(be <= 1), w = out ? 100 : be * 100;
  const loss = m.querySelector(".loss"), gain = m.querySelector(".gain"), mark = m.querySelector(".be-mark"), th = $("thumb");
  m.classList.toggle("out", out);
  loss.style.width = w + "%"; gain.style.width = 100 - w + "%";
  loss.firstChild.textContent = out ? "loses money at every rate" : "loses money";
  mark.style.left = w + "%"; mark.classList.toggle("lo", w < 18); mark.classList.toggle("hi", w > 82);
  $("beMark").textContent = `breaks even ${pct(w)}`;
  const at = Math.max(4, Math.min(r, 96));
  th.style.left = at + "%"; th.textContent = pct(r);
  // each zone's words go where the pill leaves room in it, or not at all
  const tw = m.querySelector(".track").clientWidth, lw = (w / 100) * tw, pc = (at / 100) * tw, ph = th.offsetWidth / 2 + 6;
  for (const [zone, a, z] of [[loss, 0, lw], [gain, lw, tw]]) {
    const sp = zone.firstChild, need = sp.scrollWidth, gaps = pc > a && pc < z ? [[a, pc - ph], [pc + ph, z]] : [[a, z]];
    const [g0, g1] = gaps.sort((x, y) => y[1] - y[0] - (x[1] - x[0]))[0];
    sp.style.visibility = g1 - g0 >= need + 16 ? "visible" : "hidden";
    sp.style.left = g0 + (g1 - g0 - need) / 2 - a + "px";
  }
  const range = $("resRange");
  range.value = r;
  range.setAttribute("aria-valuetext", `${pct(r)}: ${out ? "it can't break even" : `${r >= w ? "saves" : "loses"} money, breaks even at ${pct(w)}`}`);
}

// The payback line in the result: the build goes out on day one, then each month's net comes back. Plain SVG, drawn from
// the same sum; on a change it moves to the new numbers over a third of a second (at once with less motion).
const NS = "http://www.w3.org/2000/svg", calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const svg = (tag, at, text) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (text != null) e.textContent = text; return e; };
const signed = (x) => (x > 0 ? "+" : "") + usd(x);
// A year, or longer when it pays back late: up to three years, in steps of six months.
const span = (pay) => (pay && pay > 9 ? Math.min(36, Math.ceil((pay * 1.3) / 6) * 6) : 12);
let now = null, shown = null, frame = 0, geo = null;
// The running total after m months: the build out on day one, then each month's net, less what the climb saves less
// (from 0% at month 0 up to the full rate at month R, evenly).
function cum({ b, net, k, R }, m) {
  if (!R || m >= R) return -b + net * m - (R ? (k * R) / 2 : 0);
  return -b + (net - k) * m + (k * m * m) / (2 * R);
}
// The month the running total is back to $0, or null if it never is.
function payOf({ b, net, k, R }) {
  if (!(net > 0)) return null;
  if (!R) return b / net;
  const after = (b + (k * R) / 2) / net;
  if (after >= R) return after;
  const a = k / (2 * R), B = net - k;  // it pays back while it climbs: a·m² + B·m − b = 0
  return (-B + Math.sqrt(B * B + 4 * a * b)) / (2 * a);
}

function line(n, pop) {
  const box = $("paybox"), el = $("payLine"), W = el.clientWidth || 300, H = 160, L = 4, R = 6, T = 22, B = 22;
  const M = span(n.pay), N = n.R ? M * 4 : 1, P = [];
  for (let i = 0; i <= N; i++) P.push([(M * i) / N, cum(n, (M * i) / N)]);
  const end = P[N][1];
  let lo = Math.min(0, ...P.map((p) => p[1])), hi = Math.max(0, ...P.map((p) => p[1]));
  // a falling line gets twice the room below it, so its end label clears the month labels
  const pad = (hi - lo) * 0.1 || 1; lo -= end < 0 ? pad * 2 : pad; hi += pad * 0.6;
  const x = (m) => L + (m / M) * (W - L - R), y = (val) => T + ((hi - val) / (hi - lo)) * (H - T - B), z = y(0);
  el.setAttribute("viewBox", `0 0 ${W} ${H}`); el.setAttribute("height", H); el.replaceChildren();
  // green above $0, red below: the same shape twice, each clipped to its side of the zero line
  const defs = svg("defs"), up = svg("clipPath", { id: "payUp" }), down = svg("clipPath", { id: "payDown" });
  up.append(svg("rect", { x: 0, y: 0, width: W, height: z })); down.append(svg("rect", { x: 0, y: z, width: W, height: H - z }));
  defs.append(up, down); el.append(defs);
  const pts = P.map(([m, val]) => `${x(m)},${y(val)}`).join(" "), area = `${x(0)},${z} ${pts} ${x(M)},${z}`;
  el.append(svg("polygon", { points: area, fill: "var(--ok-soft)", "clip-path": "url(#payUp)" }));
  el.append(svg("polygon", { points: area, fill: "var(--bad-soft)", "clip-path": "url(#payDown)" }));
  el.append(svg("line", { x1: L, x2: W - R, y1: z, y2: z, stroke: "var(--ink)", "stroke-width": 1.5 }));
  el.append(svg("text", { x: W - R, y: z - 4, "text-anchor": "end" }, "$0"));
  const most = W < 360 ? 3 : 5, step = [3, 6, 9, 12, 15, 18].find((s) => M % s === 0 && M / s <= most) || M;
  for (let m = 0; m <= M; m += step) {
    el.append(svg("text", { x: x(m), y: H - 4, "text-anchor": m === 0 ? "start" : m === M ? "end" : "middle" }, m === M ? `${m} months` : String(m)));
  }
  el.append(svg("polyline", { points: `${x(0)},${z} ${pts}`, fill: "none", stroke: "var(--ink)", "stroke-width": 3, "stroke-linejoin": "round" }));
  el.append(svg("text", { x: x(M), y: y(end) + (end >= 0 ? -7 : 16), "text-anchor": "end", class: "end " + (end >= 0 ? "pos" : "neg") }, signed(end)));
  el.append(svg("line", { class: "guide", x1: 0, x2: 0, y1: T - 6, y2: H - B, stroke: "var(--ink)", "stroke-dasharray": "2 3", opacity: 0 }));
  el.append(svg("circle", { class: "at", r: 5, cx: 0, cy: 0, fill: "var(--sun)", stroke: "var(--ink)", "stroke-width": 2, opacity: 0 }));
  // the sticker sits below the zero line, right of where the line crosses it: the one corner the line never passes through
  const st = $("paid"), sr = el.getBoundingClientRect(), br = box.getBoundingClientRect();
  const ox = sr.left - br.left - box.clientLeft, oy = sr.top - br.top - box.clientTop;
  st.hidden = n.b === 0;  // nothing was built, so nothing pays back
  if (n.pay !== null && n.pay <= M) {
    if (n.b > 0) el.append(svg("circle", { cx: x(n.pay), cy: z, r: 6, fill: "var(--sun)", stroke: "var(--ink)", "stroke-width": 2 }));
    st.className = "paid" + (pop && !calm() ? " pop" : "");
    st.textContent = `Paid back · month ${n.pay.toFixed(1)}`;
    st.style.left = Math.min(ox + x(n.pay) + 8, box.clientWidth - st.offsetWidth - 6) + "px";
  } else {
    st.className = "paid never" + (pop && !calm() ? " pop" : "");
    st.textContent = n.pay === null ? "Never pays back" : `Pays back in month ${n.pay.toFixed(0)}`;
    st.style.left = ox + W - R - st.offsetWidth + "px";
  }
  st.style.top = oy + z + 6 + "px";
  geo = { n, M, L, R, x, y, ox, oy };
}

function moveLine(n) {
  const was = shown, pop = !was || (was.pay === null) !== (n.pay === null);
  cancelAnimationFrame(frame);
  if (!was || calm()) { line((shown = n), pop); return; }
  const t0 = performance.now();
  const step = (t) => {
    const f = Math.min(1, (t - t0) / 320), e = 1 - (1 - f) ** 3, mix = (key) => was[key] + (n[key] - was[key]) * e;
    if (f < 1) { shown = { b: mix("b"), net: mix("net"), k: mix("k"), R: mix("R") }; shown.pay = payOf(shown); } else shown = n;
    line(shown, pop && f === 1);
    if (f < 1) frame = requestAnimationFrame(step);
  };
  frame = requestAnimationFrame(step);
}

// Point at the line (or touch it) to read any month's running total. A touch keeps its tip after the finger lifts.
function readMonth(e) {
  if (!geo) return;
  const el = $("payLine"), tip = $("payTip"), r = el.getBoundingClientRect();
  const m = Math.max(0, Math.min(geo.M, Math.round(((e.clientX - r.left - geo.L) / (r.width - geo.L - geo.R)) * geo.M))), val = cum(geo.n, m);
  tip.hidden = false; tip.textContent = `Month ${m}: ${signed(val)}`; tip.style.top = geo.oy - 4 + "px";
  tip.style.left = Math.max(tip.offsetWidth / 2 + 2, Math.min(geo.ox + geo.x(m), $("paybox").clientWidth - tip.offsetWidth / 2 - 2)) + "px";
  const g = el.querySelector(".guide"), at = el.querySelector(".at");
  g.setAttribute("x1", geo.x(m)); g.setAttribute("x2", geo.x(m)); g.setAttribute("opacity", 1);
  at.setAttribute("cx", geo.x(m)); at.setAttribute("cy", geo.y(val)); at.setAttribute("opacity", 1);
}
$("payLine").addEventListener("pointermove", readMonth);
$("payLine").addEventListener("pointerdown", readMonth);
$("payLine").addEventListener("pointerleave", (e) => {
  if (e.pointerType !== "mouse") return;
  $("payTip").hidden = true;
  for (const s of [".guide", ".at"]) $("payLine").querySelector(s)?.setAttribute("opacity", 0);
});

// Where each month's money goes, above the sum: what a person's time saved, less running it and the upkeep, leaves what's
// left. Each bar carries the number of its line in the sum; pointing at one (or focusing it) lights that line, and a
// click, a tap or Enter goes to it. It redraws at once on every change: nothing moves.
const FALL = { H: 210, T: 26, B: 46 };
if (matchMedia("(hover: none)").matches) $("fallHint").textContent = "tap a bar to find its line";
// found is the line lit now; kept is the line a click (or Enter) went to, which stays lit until a press elsewhere
let found = null, kept = 0;
function find(line) {
  found?.classList.remove("find");
  found = (line && document.querySelectorAll("#sum ol.sum li")[line - 1]) || null;
  found?.classList.add("find");
  for (const g of document.querySelectorAll("#fallChart g.col")) g.classList.toggle("on", +g.dataset.line === line);
}
function fall(n) {
  const el = $("fallChart"), W = el.clientWidth || 300, { H, T, B } = FALL, left = n.saved - n.run;
  const bars = [
    { name: "Time saved", lo: 0, hi: n.saved, v: n.saved, line: 3, cls: "good" },
    { name: "Running it", lo: left, hi: n.saved, v: -n.run, line: 4, cls: "cost" },
    { name: "Upkeep", lo: left - n.u, hi: left, v: -n.u, line: 5, cls: "cost" },
  ];
  // slower hand-offs are a bar of their own, and line 6 of the sum, only when they're set
  if (n.extra > 0) bars.push({ name: "Hand-offs", lo: n.net, hi: left - n.u, v: -n.extra, line: 6, cls: "cost" });
  bars.push({ name: n.net >= 0 ? "Left over" : "Lost", lo: Math.min(0, n.net), hi: Math.max(0, n.net), v: n.net, line: bars.length + 3, cls: "total" + (n.net < 0 ? " lost" : "") });
  const lo = Math.min(0, ...bars.map((b) => b.lo)), hi = Math.max(...bars.map((b) => b.hi), 1), cw = W / bars.length;
  el.setAttribute("viewBox", `0 0 ${W} ${H}`); el.setAttribute("height", H); el.replaceChildren();
  // a name wider than its column (five bars on a phone) breaks onto two lines, and the bars rise a line to make room
  const probe = el.appendChild(svg("text", {}, ""));
  const wide = (name) => { probe.textContent = name; return name.includes(" ") && probe.getComputedTextLength() > cw - 6; };
  for (const b of bars) b.wrap = wide(b.name);
  probe.remove();
  const BB = B + (bars.some((b) => b.wrap) ? 13 : 0);
  const y = (val) => T + ((hi - val) / (hi - lo || 1)) * (H - T - BB), bw = Math.min(72, cw * 0.58);
  el.append(svg("line", { class: "zero", x1: 0, x2: W, y1: y(0), y2: y(0) }));
  bars.forEach((b, i) => {
    const cx = cw * i + cw / 2, top = y(b.hi), h = Math.max(2, y(b.lo) - top), neg = b.v < 0, money = (neg ? "−" : "") + usd(Math.abs(b.v));
    const col = svg("g", { class: "col", tabindex: 0, role: "button", "aria-label": `${b.name}: ${money}. Line ${b.line} of the sum.` });
    col.dataset.line = b.line;
    col.append(svg("rect", { class: "sh", x: cx - bw / 2 + 3, y: top + 3, width: bw, height: h, rx: 4 }));
    col.append(svg("rect", { class: "bar " + b.cls, x: cx - bw / 2, y: top, width: bw, height: h, rx: 4 }));
    // every value sits above its bar: a lost month's bar hangs from $0, so its value sits on the $0 line, clear of the names
    col.append(svg("text", { class: "v" + (neg ? " neg" : ""), x: cx, y: top - 7, "text-anchor": "middle" }, money));
    if (b.wrap) {
      const [a, ...rest] = b.name.split(" "), t = svg("text", { x: cx, y: H - 38, "text-anchor": "middle" });
      t.append(svg("tspan", { x: cx }, a), svg("tspan", { x: cx, dy: 13 }, rest.join(" ")));
      col.append(t);
    } else col.append(svg("text", { x: cx, y: H - 25, "text-anchor": "middle" }, b.name));
    col.append(svg("circle", { cx, cy: H - 10, r: 9 }));
    col.append(svg("text", { class: "n", x: cx, y: H - 6, "text-anchor": "middle" }, String(b.line)));
    if (i < bars.length - 1) {
      const lvl = i === 0 ? b.hi : b.lo;
      el.append(svg("line", { class: "link", x1: cx + bw / 2, x2: cx + cw - bw / 2, y1: y(lvl), y2: y(lvl) }));
    }
    const on = (v) => find(v ? b.line : kept);
    const go = () => {
      kept = b.line; find(b.line);
      document.querySelectorAll("#sum ol.sum li")[b.line - 1]?.scrollIntoView({ block: "center", behavior: calm() ? "auto" : "smooth" });
    };
    col.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") on(true); });
    col.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") on(false); });
    col.addEventListener("focus", () => on(true));
    col.addEventListener("blur", () => on(false));
    col.addEventListener("click", go);
    col.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
    el.append(col);
  });
  find(kept);  // the sum was just redrawn: light the kept line again in it
}
document.addEventListener("pointerdown", (e) => { if (kept && !e.target.closest("#fallChart")) { kept = 0; find(0); } });

// On a laptop the result sticks under the top bar; a card taller than the window sticks by its foot instead, so its last
// line, the CSV button, stays in view (the $2 what-if makes it taller).
const card = $("result");
function stick() {
  card.style.top = "";
  if (getComputedStyle(card).position !== "sticky") return;
  card.style.top = Math.min(parseFloat(getComputedStyle(card).top), innerHeight - card.offsetHeight - 16) + "px";
}
addEventListener("resize", () => { if (!now) return; cancelAnimationFrame(frame); meter(now); line((shown = now)); fall(now); stick(); });

function tok() {
  const t = v("t_turns"), i = v("t_in"), o = v("t_out"), ca = Math.min(v("t_cache"), 100) / 100, pi = v("t_pin"), po = v("t_pout");
  const per = (t * (i * ((1 - ca) * pi + ca * pi * 0.1) + o * po)) / 1e6;
  $("tokOut").innerHTML = `${t} turns × (${n0(i)} input, ${pct(ca * 100)} from cache, + ${n0(o)} output) = <b>${usd(per)}</b> a chat.`;
  $("useTok").textContent = `Use ${usd(+per.toPrecision(2))} a chat`;
  return per;
}

document.addEventListener("input", (e) => {
  if (!e.target.closest(".roi")) return;
  if (e.target.matches("input[type=number]")) clamp(e.target);
  if (e.target.id.startsWith("t_")) tok();
  else {
    if (e.target.id === "cpc") before = null;
    if (e.target.id === "resRange") { $("res").value = e.target.value; unclamp("res"); $("meter").classList.add("drag"); }
    draw();
  }
});
$("resRange").addEventListener("change", () => $("meter").classList.remove("drag"));
document.querySelectorAll("[data-res]").forEach((b) => b.addEventListener("click", () => { $("res").value = b.dataset.res; unclamp("res"); draw(); }));
document.querySelectorAll("[data-cpc]").forEach((b) => b.addEventListener("click", () => { $("cpc").value = b.dataset.cpc; before = null; draw(); }));
$("useTok").addEventListener("click", () => { $("cpc").value = +tok().toPrecision(2); before = null; draw(); });
$("useTick").addEventListener("click", () => { $("ticket").value = tick().toFixed(2); draw(); });
$("whatIf").addEventListener("click", () => {
  if (before === null) { before = v("cpc"); $("cpc").value = 2; } else { $("cpc").value = before; before = null; }
  draw();
});
// Download as CSV: your numbers and the sum as formulas (web/tools/roi_csv.js), to change in a spreadsheet. Its link
// carries your numbers (?chats=...), as the address does.
$("csv").addEventListener("click", () => {
  const n = { chats: v("chats"), ticket: v("ticket"), res: Math.min(v("res"), 100), reopen: Math.min(v("reopen"), 100),
    cpc: v("cpc"), build: v("build"), upkeep: v("upkeep"), handoff: Math.min(v("handoff"), 200), ramp: Math.min(Math.round(v("ramp")), 24) };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([roiCSV(n, shareUrl())], { type: "text/csv;charset=utf-8" }));
  a.download = "roi-calculator.csv"; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

// The phone's bar: hidden while the result, the sum or the footer is on screen; a tap goes to the result.
const bar = $("pb"), seen = new Set();
// "On screen" starts once the bar would cover it, not at the first sliver of its edge.
const watch = new IntersectionObserver((es) => {
  for (const e of es) e.isIntersecting ? seen.add(e.target) : seen.delete(e.target);
  bar.classList.toggle("off", seen.size > 0);
}, { rootMargin: "0px 0px -80px 0px" });
for (const el of [$("result"), $("fall"), $("sum"), document.querySelector(".bl-foot")]) if (el) watch.observe(el);
bar.addEventListener("click", () => {
  $("result").scrollIntoView({ behavior: calm() ? "auto" : "smooth", block: "start" });
});
// Never let the bar sit over the box being typed in.
document.addEventListener("focusin", (e) => {
  if (!e.target.matches(".roi input") || getComputedStyle(bar).display === "none" || bar.classList.contains("off")) return;
  const h = window.visualViewport ? visualViewport.height : innerHeight;
  const r = e.target.getBoundingClientRect(), lim = h - bar.offsetHeight - 12;
  if (r.bottom > lim) scrollBy(0, r.bottom - lim);
});
// The embed card's Copy button (the full page only).
$("embedCopy")?.addEventListener("click", async () => {
  const box = $("embedCode"), btn = $("embedCopy");
  try { await navigator.clipboard.writeText(box.value); } catch { box.select(); document.execCommand("copy"); }
  btn.textContent = "Copied"; $("embedSaid").textContent = "The embed code is copied.";
  setTimeout(() => { btn.textContent = "Copy the code"; $("embedSaid").textContent = ""; }, 2000);
});
tok(); draw();
