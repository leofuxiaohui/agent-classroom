// The cost and ROI calculator (/tools/roi): the whole sum runs here, in the browser, so nothing typed leaves the page.
// D is Copper Pot's starting numbers: round guesses, except cpc, gpt-6-luna's measured cost per chat (WORKSHOP.md).
// tests/test_roi_calc.py reads D from this line and checks the FAQ's numbers against the same sum.
const D = { chats: 2000, ticket: "4.00", mins: 8, rate: 30, res: 40, reopen: 6, cpc: 0.00021, build: 5000, upkeep: 800 };
const K = Object.keys(D), $ = (id) => document.getElementById(id);
const q = new URLSearchParams(location.search);
for (const k of K) $(k).value = q.has(k) ? q.get(k) : D[k];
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
  0.00021: "About 2 cents per 100 chats: gpt-6-luna, the cheapest model in our tests.",
  0.00036: "About 4 cents per 100 chats: claude-haiku-5-5 in our tests.",
  0.0055: "About half a cent a chat: claude-sonnet-5-5, the priciest model in our tests.",
  2: "A flat fee per conversation, as some platforms bill.",
};
const tens = (x) => String(Math.round(x * 10) / 10);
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
  const cpc = v("cpc"), b = v("build"), u = v("upkeep"), m = v("mins");
  const resolved = c * res, back = resolved * ro, real = resolved - back;
  const saved = real * t, run = c * cpc, costs = run + u, net = saved - costs;
  const pay = net > 0 ? b / net : null;
  const need = t > 0 ? costs / t : Infinity, needResolved = ro < 1 ? need / (1 - ro) : Infinity;
  const be = c > 0 ? needResolved / c : Infinity;
  const fromMins = m > 0 && Math.abs(tick() - t) < 0.005;
  const hrs = fromMins ? ` <em>(about ${n0((real * m) / 60)} hours at ${n0(m)} minutes each)</em>` : "";

  $("net").textContent = usd(Math.abs(net));
  $("netLabel").textContent = net >= 0 ? "Saves each month, after costs" : "Loses each month, after costs";
  $("net").className = "num " + (net >= 0 ? "pos" : "neg");
  $("netBox").className = "stat" + (net >= 0 ? "" : " bad");
  $("netWords").textContent = net >= 0 ? `${usd(saved)} of a person's time, less ${usd(costs)} to run and keep up.`
    : `It costs ${usd(costs)} to run and keep up, more than the ${usd(saved)} it saves.`;
  $("payLabel").textContent = pay === null ? "Pays back the build" : "Pays back the build in";
  $("payback").textContent = pay === null ? "Never" : months(pay);
  $("payWords").textContent = pay === null ? "it costs more than it saves each month" : `the ${usd(b)} to build it`;
  $("netWhy").hidden = net >= 0;
  if (net < 0) {
    // Say which side is too big: the per-chat cost on every chat, or the upkeep.
    const share = cpc / t, feeBe = ro < 1 ? cpc / (t * (1 - ro)) : Infinity;
    $("netWhy").textContent = t === 0 ? "Why: a person's cost per chat is $0 here, so there's nothing to save."
      : real === 0 ? "Why: no chats stay resolved, so it saves nothing."
      : run > saved && share >= 1 ? `Why: the agent's ${dol(cpc)} a chat is more than a person's ${dol(t)}, and it's charged on every chat, resolved or not.`
      : run > saved ? `Why: the ${dol(cpc)} is charged on every chat, resolved or not, and that's ${share === 0.5 ? "half" : pct(share * 100)} of a person's ${dol(t)}. To pay the fee alone it must resolve ${pct(feeBe * 100)} of chats; yours is ${pct(res * 100)}.`
      : `Why: the ${usd(u)} of upkeep is more than the ${usd(saved - run)} left after running it. More chats, or more of them resolved, would cover it.`;
  }
  const on = Math.min(res * 10, 10);
  $("resSay").innerHTML = `<b>${tens(on)} in 10</b> resolved by the agent, ${tens(10 - on)} go to a person.`;
  $("reSum").textContent = `Some of the resolved ones come back: ${pct(ro * 100)}`;
  $("be").textContent = be > 1 ? "out of reach" : pct(be * 100);
  $("beWords").textContent = be > 1 ? "it would need more chats than you get" : `of chats resolved, to cover costs. Yours: ${pct(res * 100)}.`;
  $("perReal").innerHTML = real > 0 ? `Each chat it resolves for good costs <b>${usd(costs / real)}</b> to run and keep up, against <b>${usd(t)}</b> of a person's time.`
    : "No chats stay resolved, so nothing is saved.";
  $("cpcNote").textContent = MODELS[cpc] || "";
  $("pbNet").textContent = net >= 0 ? `Saves ${usd(net)} a month` : `Loses ${usd(-net)} a month`;
  $("pbPay").textContent = pay === null ? "never pays back" : `pays back in ${months(pay)}`;
  clearTimeout(liveT);
  liveT = setTimeout(() => { $("live").textContent = `${$("pbNet").textContent} after costs, ${$("pbPay").textContent}.`; }, 700);

  const payLine = pay === null
    ? [`<b>Pays back the build.</b> Nothing is left each month, so the ${usd(b)} never comes back.`, "Never"]
    : [`<b>Pays back the build.</b> ${usd(b)} ÷ ${usd(net)} a month.`, months(pay)];
  const beLine = t === 0
    ? [`<b>Break-even.</b> A person's time costs nothing here, so there is nothing to save.`, "out of reach"]
    : be > 1
    ? [`<b>Break-even.</b> ${usd(costs)} of costs ÷ ${usd(t)} a chat = ${n0(need)} chats that must stay resolved: more than the ${n0(c)} you get.`, "out of reach"]
    : [`<b>Break-even.</b> ${usd(costs)} of costs ÷ ${usd(t)} a chat = ${n0(need)} chats that must stay resolved. With ${pct(ro * 100)} coming back, that's ${n0(needResolved)} resolved: ${pct(be * 100)} of ${n0(c)}.`, pct(be * 100)];
  const S = [
    ["What it saves", [
      [`<b>Chats the agent resolves.</b> ${n0(c)} chats × ${pct(res * 100)} = ${n0(resolved)}. <em>The other ${n0(c - resolved)} still go to a person, as today.</em>`, n0(resolved)],
      [`<b>Take out the ones that come back.</b> ${pct(ro * 100)} of ${n0(resolved)} is ${n0(back)} chats that reopen within 48 hours, which leaves ${n0(real)} that stay resolved.`, n0(real)],
      [`<b>A person's time saved.</b> ${n0(real)} chats × ${usd(t)} each.${hrs}`, usd(saved)],
    ]],
    ["What it costs", [
      [`<b>Running the agent.</b> ${n0(c)} chats × ${usd(cpc)}. <em>Every chat counts, resolved or not.</em>`, "−" + usd(run)],
      [`<b>Upkeep.</b> Reading chats each week, fixes, hosting.`, "−" + usd(u)],
    ]],
    ["What's left", [
      [`<b>${net >= 0 ? "Saves" : "Loses"} each month, after costs.</b> ${usd(saved)} − ${usd(run)} − ${usd(u)}.`, usd(net), "total"],
      payLine,
      beLine,
    ]],
  ];
  $("sum").innerHTML = S.map(([h, L]) => `<h3>${h}</h3><ol class="sum">` + L.map(([w, r, cls]) =>
    `<li class="${cls || ""}"><span class="w">${w}</span><span class="r">${r}</span></li>`).join("") + "</ol>").join("");

  for (const ch of document.querySelectorAll("[data-res]")) ch.setAttribute("aria-pressed", String(+ch.dataset.res === v("res")));
  for (const ch of document.querySelectorAll("[data-cpc]")) ch.setAttribute("aria-pressed", String(+ch.dataset.cpc === cpc));
  $("whatIf").textContent = before === null ? "What if a chat cost $2?" : `Back to ${usd(before)} a chat`;
  $("whatWhy").textContent = before === null ? "Some platforms bill a flat fee per conversation in place of the model's cost." : "";
}

function tok() {
  const t = v("t_turns"), i = v("t_in"), o = v("t_out"), ca = Math.min(v("t_cache"), 100) / 100, pi = v("t_pin"), po = v("t_pout");
  const per = (t * (i * ((1 - ca) * pi + ca * pi * 0.1) + o * po)) / 1e6;
  $("tokOut").innerHTML = `${t} turns × (${n0(i)} input, ${pct(ca * 100)} from cache, + ${n0(o)} output) = <b>${usd(per)}</b> a chat.`;
  $("useTok").textContent = `Use ${usd(+per.toPrecision(2))} a chat`;
  return per;
}

document.addEventListener("input", (e) => {
  if (!e.target.closest(".roi")) return;
  if (e.target.id.startsWith("t_")) tok();
  else { if (e.target.id === "cpc") before = null; draw(); }
});
document.querySelectorAll("[data-res]").forEach((b) => b.addEventListener("click", () => { $("res").value = b.dataset.res; draw(); }));
document.querySelectorAll("[data-cpc]").forEach((b) => b.addEventListener("click", () => { $("cpc").value = b.dataset.cpc; before = null; draw(); }));
$("useTok").addEventListener("click", () => { $("cpc").value = +tok().toPrecision(2); before = null; draw(); });
$("useTick").addEventListener("click", () => { $("ticket").value = tick().toFixed(2); draw(); });
$("whatIf").addEventListener("click", () => {
  if (before === null) { before = v("cpc"); $("cpc").value = 2; } else { $("cpc").value = before; before = null; }
  draw();
});
$("share").addEventListener("click", () => {
  const p = new URLSearchParams(); for (const k of K) p.set(k, $(k).value);
  const url = location.href.split(/[?#]/)[0] + "?" + p;
  history.replaceState(null, "", "?" + p);
  (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(
    () => { $("copied").textContent = "Link copied. It holds only the numbers you typed."; },
    () => { $("copied").textContent = "The address bar now holds a link to these numbers."; });
});

// The phone's bar: hidden while the result, the sum or the footer is on screen; a tap goes to the result.
const bar = $("pb"), seen = new Set();
// "On screen" starts once the bar would cover it, not at the first sliver of its edge.
const watch = new IntersectionObserver((es) => {
  for (const e of es) e.isIntersecting ? seen.add(e.target) : seen.delete(e.target);
  bar.classList.toggle("off", seen.size > 0);
}, { rootMargin: "0px 0px -80px 0px" });
for (const el of [$("result"), $("sum"), document.querySelector(".bl-foot")]) if (el) watch.observe(el);
bar.addEventListener("click", () => {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  $("result").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
});
// Never let the bar sit over the box being typed in.
document.addEventListener("focusin", (e) => {
  if (!e.target.matches(".roi input") || getComputedStyle(bar).display === "none" || bar.classList.contains("off")) return;
  const h = window.visualViewport ? visualViewport.height : innerHeight;
  const r = e.target.getBoundingClientRect(), lim = h - bar.offsetHeight - 12;
  if (r.bottom > lim) scrollBy(0, r.bottom - lim);
});
tok(); draw();
