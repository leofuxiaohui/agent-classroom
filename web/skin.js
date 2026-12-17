// The look of the workshop: light (Cream paper, the default) or dark, switched by the moon/sun button at the top of
// the sidebar and saved in this browser ("site.skin"). The looks themselves are CSS (web/skins.css, keyed on
// <html data-skin>, and /skin/dark.css, made by workshop/dark.py); a small script in each page's head (page() in
// server.py) sets data-skin before the page paints, so it never flashes the wrong look. A look restyles colors,
// lines and Kai's drawing, never Penny's picture. A browser that saved Soft flat or Classic, the looks before
// 2026-12-16, gets the light one.
(() => {
  const SKINS = [{ id: "paper", name: "Light" }, { id: "dark", name: "Dark" }];
  const DEFAULT = "paper";
  const known = (id) => SKINS.some((s) => s.id === id);
  const current = () => { try { const s = localStorage.getItem("site.skin"); return known(s) ? s : DEFAULT; } catch { return DEFAULT; } };

  // Kai's and the customers' pictures are the line drawings in both looks (web/art/kai-paper.svg; riley, maya, jordan,
  // sam and you the same): skinArt() in faces.js picks the file from data-skin. Penny never changes.
  function apply(id) {
    document.documentElement.dataset.skin = id;
    draw();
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
  }

  const button = document.getElementById("look-open");
  function draw() {
    if (!button) return;
    const dark = document.documentElement.dataset.skin === "dark";
    button.setAttribute("aria-pressed", String(dark));
    button.title = dark ? "Switch to light" : "Switch to dark";
  }
  if (button) button.addEventListener("click", () => choose(current() === "dark" ? "paper" : "dark"));
  window.addEventListener("storage", (e) => { if (e.key === "site.skin") apply(current()); });
  // Paper prints light: a page printed from Dark would come out as grey words on white, so it prints in the light
  // look and goes back to Dark after. Nothing is saved.
  let printedFrom = null;
  window.addEventListener("beforeprint", () => {
    printedFrom = document.documentElement.dataset.skin;
    if (printedFrom === "dark") apply("paper");
  });
  window.addEventListener("afterprint", () => { if (printedFrom === "dark") apply("dark"); printedFrom = null; });

  apply(current());
  window.Skin = { SKINS, current, choose };
})();
