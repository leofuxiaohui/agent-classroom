// The look of the workshop: three skins a student picks from the sidebar's Look button, saved in this browser
// ("site.skin"). Cream paper is the default. The skins themselves are CSS (web/skins.css, keyed on <html data-skin>);
// a small script in each page's head (page() in server.py) sets data-skin before the page paints, so it never
// flashes the wrong look. A skin restyles colors, lines and Kai's drawing, never Penny's picture.
(() => {
  // pv draws a tiny page in each look: the page, the sidebar and its edge, a card's line and shadow, a teal button.
  const SKINS = [
    { id: "paper", name: "Cream paper", line: "Cream, ink outlines, a faint dot grid.",
      pv: { pg: "#faf6ee", dots: "#d9cfb8", side: "#fffdf8", edge: "#1f1f27", ln: "1.5px solid #1f1f27", cs: "2px 2px 0 #1f1f27", bt: "#14a38f", ac: "#ffd95e" } },
    { id: "soft", name: "Soft flat", line: "White, light gray borders, buttons you press down.",
      pv: { pg: "#ffffff", dots: "transparent", side: "#ffffff", edge: "#e3e6ea", ln: "1.5px solid #e3e6ea", cs: "0 2px 0 #cdd2d8", bt: "#14a38f", ac: "#ffc93c" } },
    { id: "today", name: "Classic", line: "The original: a dark navy sidebar.",
      pv: { pg: "#f7f8fb", dots: "transparent", side: "#14213d", edge: "#14213d", ln: "1px solid #e3e7ee", cs: "0 1px 3px rgba(20,33,61,.18)", bt: "#0f766e", ac: "#f59e0b" } },
  ];
  const DEFAULT = "paper";
  const known = (id) => SKINS.some((s) => s.id === id);
  const current = () => { try { const s = localStorage.getItem("site.skin"); return known(s) ? s : DEFAULT; } catch { return DEFAULT; } };

  // Kai's and the customers' pictures follow the skin (web/art/kai.svg, kai-soft.svg, kai-paper.svg; riley, maya, jordan,
  // sam and you the same): skinArt() in faces.js picks the file from data-skin. Penny never changes.
  function apply(id) {
    const root = document.documentElement;
    if (id === "today") delete root.dataset.skin; else root.dataset.skin = id;
    if (!window.skinArt) return;
    document.querySelectorAll('img[src*="/static/art/"]').forEach((img) => {
      const file = img.getAttribute("src").split("/static/art/")[1];
      const next = window.skinArt(file);
      if (next !== file) img.src = `/static/art/${next}`;
    });
  }
  function choose(id) {
    if (!known(id)) return;
    try { localStorage.setItem("site.skin", id); } catch {}
    apply(id);
    draw();
  }

  const open = document.getElementById("look-open");
  if (!open) return;
  const panel = document.createElement("div");
  panel.className = "skin-look"; panel.id = "look"; panel.hidden = true;
  panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", "Look");
  open.after(panel);

  function draw() {
    const on = current();
    panel.innerHTML = `<p class="skin-look-h">Look</p><div role="radiogroup" aria-label="Look">` + SKINS.map((s) =>
      `<button type="button" role="radio" aria-checked="${s.id === on}" data-skin-pick="${s.id}" tabindex="${s.id === on ? 0 : -1}">
        <span class="skin-look-pv" aria-hidden="true" style="${Object.entries(s.pv).map(([k, v]) => `--${k}:${v}`).join(";")}"><i class="skin-look-pv-side"></i><i class="skin-look-pv-card"><i class="skin-look-pv-btn"></i></i></span>
        <span class="skin-look-txt"><b>${s.name}${s.id === DEFAULT ? " <small>default</small>" : ""}</b><span>${s.line}</span></span>
        <span class="skin-look-dot" aria-hidden="true"></span></button>`).join("") +
      `</div><p class="skin-look-note">Saved in this browser.</p>`;
  }
  function show(yes) {
    panel.hidden = !yes;
    open.setAttribute("aria-expanded", String(yes));
    if (yes) { draw(); panel.querySelector('[aria-checked="true"]').focus(); }
  }

  open.addEventListener("click", (e) => { e.stopPropagation(); show(panel.hidden); });
  panel.addEventListener("click", (e) => {
    e.stopPropagation();
    const b = e.target.closest("[data-skin-pick]");
    if (b) { choose(b.dataset.skinPick); panel.querySelector(`[data-skin-pick="${b.dataset.skinPick}"]`).focus(); }
  });
  // Arrow keys move through the three, like any radio group; Escape closes and gives focus back to the button.
  panel.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { show(false); open.focus(); return; }
    const i = SKINS.findIndex((s) => s.id === current());
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (step) { e.preventDefault(); const next = SKINS[(i + step + SKINS.length) % SKINS.length].id; choose(next); panel.querySelector(`[data-skin-pick="${next}"]`).focus(); }
  });
  document.addEventListener("click", () => { if (!panel.hidden) show(false); });
  window.addEventListener("storage", (e) => { if (e.key === "site.skin") { apply(current()); if (!panel.hidden) draw(); } });

  apply(current());
  window.Skin = { SKINS, current, choose };
})();
