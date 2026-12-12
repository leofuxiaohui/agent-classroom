// What the Support team's two pages share: the CRM (/crm) and the Help desk (/desk).
// One order card, one set of words for a ticket's three states, toasts, and the desk's XP,
// so the two pages never say the same thing two ways. window.ASSISTANT (Penny) is set by server.py.
window.TEAM = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const bot = window.ASSISTANT || "the assistant";

  // ---- time and money ----------------------------------------------------------
  const stamp = (iso) => new Date(iso).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  const clock = (iso) => new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  const since = (iso) => {
    const m = Math.floor((Date.now() - new Date(iso)) / 60000);
    return m < 1 ? "<1 min" : m < 60 ? `${m} min` : m < 1440 ? `${Math.floor(m / 60)} h` : `${Math.floor(m / 1440)} d`;
  };
  // Tracking dates are calendar days ("2026-11-19"): read them as local days, not UTC midnight.
  const day = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d); };
  const fmtDay = (iso) => day(iso).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" });
  const money = (n) => "$" + Number(n).toFixed(2);

  // ---- a ticket's three states, in the same words everywhere -------------------------
  // agent/helpdesk.py calls them open, claimed and closed. People see Waiting, With <name>, Back with Penny.
  function state(t, me = "") {
    if (t.status === "open") return `<span class="pill open">${icon("hourglass")} Waiting</span>`;
    if (t.status === "claimed") return `<span class="pill claimed">${icon("user")} With ${t.agent === me && me ? "you" : esc(t.agent || "Support")}</span>`;
    return `<span class="pill closed">${icon("agent")} Back with ${esc(bot)}</span>`;
  }

  // ---- an order ------------------------------------------------------------------
  // The return verdict comes from guardrails.check_return(), the same check Penny's start_return runs.
  const WHY = { not_delivered: "Not delivered yet", third_party: "Bought from another seller", outside_window: "Past the return window",
                already_started: "Return already started", not_found: "Not on this account" };
  function verdict(o) {
    if (o.returnable) return `<span class="ok">${icon("ok")} Can be returned</span>`;
    const [code, ...rest] = o.return_note.split(": ");
    return `<span class="no">${icon("ban")} ${esc(WHY[code] || code.replace(/_/g, " "))}</span>${rest.length ? `<div class="hd-o-meta">${esc(rest.join(": "))}</div>` : ""}`;
  }
  const status = (o) => o.status === "delivered" && o.delivered_days_ago != null ? `delivered ${o.delivered_days_ago} days ago` : o.status.replace(/_/g, " ");

  // Ordered, shipped, out for delivery, delivered: how far the carrier's scans got.
  const STEPS = [["cart", "Ordered"], ["box", "Shipped"], ["truck", "Out for delivery"], ["home", "Delivered"]];
  function trackBar(o) {
    const seen = (o.tracking?.scans || []).map((s) => s.status.toLowerCase());
    const at = o.status === "delivered" || seen.includes("delivered") ? 3 : seen.includes("out for delivery") ? 2
      : seen.some((s) => s === "picked up" || s === "in transit") ? 1 : 0;
    // One column per step: a dot, its label under it, and a line back to the step before (CSS draws the line).
    return `<ol class="tm-track" aria-label="Tracking: ${STEPS[at][1]}">${STEPS.map(([name, label], i) =>
      `<li class="${i < at ? "done" : i === at ? "now" : ""}"><b>${icon(i < at ? "check" : name)}</b><small>${label}</small></li>`).join("")}</ol>`;
  }
  function scans(t) {
    const list = [...t.scans].reverse();  // newest first, the way carriers show it
    return `<details class="tm-scans"><summary>All ${list.length} scans</summary><ol class="crm-scans">${list.map((s, i) =>
      `<li class="${i === 0 ? "now" : ""}"><b>${esc(s.status)}</b> · ${esc(s.place)}<time>${fmtDay(s.date)}</time></li>`).join("")}</ol></details>`;
  }

  // One order. full: the CRM's card, with tracking. Otherwise the Help desk's short one.
  function orderCard(o, { full = false, current = false } = {}) {
    const from = o.own_channel ? "bought from us" : `bought from <b>${esc(o.purchased_from)}</b>`;
    const meta = `${esc(o.id)} · ${money(o.total)} · ${from}${o.final_sale ? ' · <span class="no">final sale</span>' : ""}`;
    const head = `<div class="crm-order-head"><div><b>${esc(o.item)}</b>${o.variant ? ` · ${esc(o.variant)}` : ""}${current ? '<span class="pill claimed">this ticket</span>' : ""}
      <div class="hd-o-meta">${meta}</div></div><span class="crm-status ${o.status === "delivered" ? "done" : "moving"}">${esc(status(o))}</span></div>`;
    let track = "";
    if (full && o.tracking) {
      const t = o.tracking;
      const eta = t.expected_delivery && o.status !== "delivered" ? `<span class="crm-eta">Expected <b>${fmtDay(t.expected_delivery)}</b></span>` : "";
      const quiet = o.status !== "delivered" && t.days_since_last_scan >= 3 ? `<span class="crm-warn">${icon("alert")} No scan for ${t.days_since_last_scan} days</span>` : "";
      track = `<div class="crm-track"><span><b>${esc(t.carrier)}</b> <code>${esc(t.tracking_number)}</code></span>${eta}${quiet}</div>${trackBar(o)}${scans(t)}`;
    } else if (full) {
      track = `<p class="hd-o-meta">No tracking here: ${o.own_channel ? "not shipped by us" : `shipped by ${esc(o.purchased_from)}`}.</p>`;
    }
    return `<div class="crm-order ${full ? "" : "small"} ${current ? "this" : ""}">${head}${track}<div class="hd-o-ret">${icon("undo")} Return: ${verdict(o)}</div></div>`;
  }

  // ---- lesson links ----------------------------------------------------------------
  // <a class="tm-lesson" href="/learn/tools">Tools</a> becomes "Unit 4 · Tools", with the number from the sidebar.
  function lessons(root = document) {
    root.querySelectorAll("a.tm-lesson:not([data-n])").forEach((a) => {
      const n = document.querySelector(`.side a[href="${a.getAttribute("href").split("#")[0]}"] .side-n`)?.textContent;
      if (!n) return;
      a.dataset.n = n;
      a.insertAdjacentHTML("afterbegin", `<span class="tm-lesson-n">Unit ${n}</span> `);
    });
  }
  const lesson = (slug, label) => `<a class="tm-lesson" href="/learn/${slug}">${esc(label)}</a>`;

  // ---- toasts and XP -----------------------------------------------------------------
  // A toast says what just happened and what comes next. It never blocks the page (no alert()).
  function toast(html, kind = "") {
    let box = document.getElementById("tm-toasts");
    if (!box) { box = Object.assign(document.createElement("div"), { id: "tm-toasts" }); box.setAttribute("aria-live", "polite"); document.body.append(box); }
    const el = Object.assign(document.createElement("div"), { className: `tm-toast ${kind}`, innerHTML: html });
    box.append(el);
    while (box.children.length > 2) box.firstElementChild.remove();  // two at most, so a burst doesn't cover the page
    setTimeout(() => el.classList.add("out"), 4200);
    setTimeout(() => el.remove(), 4700);
  }
  // XP for the desk, once each, like the lessons' quick checks (web/xp.js).
  function earn(key, points, what) {
    const r = window.XP ? XP.earn("desk:" + key, points) : { got: 0 };
    if (r.got) toast(`${window.icon ? window.icon("bolt") : ""} <b>+${r.got} XP</b> ${esc(what)}`, "xp");
    if (r.up) XP.levelUp(r.up);
  }
  // fetch() that shows a toast instead of throwing. Returns the JSON, or null if it failed.
  async function call(url, body) {
    try {
      const r = await fetch(url, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await r.json().catch(() => ({}));
      if (r.ok) return data;
      toast(`${icon("alert")} ${esc(data.detail || `Error ${r.status}`)}`, "bad");
    } catch { toast(`${icon("alert")} Can't reach the server. Is uvicorn still running?`, "bad"); }
    return null;
  }

  return { esc, bot, stamp, clock, since, fmtDay, money, state, verdict, orderCard, trackBar, lessons, lesson, toast, earn, call };
})();
