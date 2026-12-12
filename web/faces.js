// One face per person, the same on every page: the Help desk, the CRM, the chat and the Agent page.
// A person with a picture (web/art/<first name>.svg, like maya.svg or penny.svg) gets it; anyone else gets
// their initial in the same circle. Everyone on the Support team is you, the new hire, so they use you.svg.
// Kai and the customers are drawn to match the skin you picked (web/skin.js): kai.svg becomes kai-soft.svg or kai-paper.svg,
// and riley, maya, jordan, sam and you do the same. Classic (no data-skin) keeps the plain files. Penny never changes.
window.SKIN_ART = /^(kai|riley|maya|jordan|sam|you(?:-(?:long|puff|scarf|swoop|beard))?)(?:-soft|-paper)?(\.svg)?$/;
window.skinArt = (file) => {
  const skin = document.documentElement.dataset.skin, m = window.SKIN_ART.exec(file || "");
  return m ? `${m[1]}${skin ? `-${skin}` : ""}${m[2] || ""}` : file;
};
window.face = (name, { size = "sm", art } = {}) => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const file = window.skinArt(art || String(name || "").trim().split(" ")[0].toLowerCase());
  // Only a name-like word looks for a picture: a "?" or a blank name would ask for /static/art/%3F.svg and 404.
  const pic = /^[a-z][a-z0-9-]*$/.test(file) ? `<img src="/static/art/${encodeURIComponent(file)}.svg" alt="" onerror="this.remove()">` : "";
  return `<span class="face ${size}" aria-hidden="true">${esc(String(name || "?").trim()[0] || "?")}${pic}</span>`;
};
// The picture for whoever answers on the Help desk: the look you picked there (press your face), saved in cl.face.
// The store's chat and your card on Learn read it too. The list matches LOOKS in scripts/make_art.py.
window.TEAM_LOOKS = { you: "Short hair", "you-long": "Long hair", "you-puff": "Curly hair", "you-scarf": "Headscarf",
  "you-swoop": "Side part", "you-beard": "Beard and glasses" };
Object.defineProperty(window, "TEAM_ART", {
  configurable: true,  // faces.js can run twice (a test loads it once per skin)
  get() { let k; try { k = localStorage.getItem("cl.face"); } catch {} return Object.hasOwn(window.TEAM_LOOKS, k || "") ? k : "you"; },
  set(k) { try { if (Object.hasOwn(window.TEAM_LOOKS, k)) localStorage.setItem("cl.face", k); } catch {} },
});
