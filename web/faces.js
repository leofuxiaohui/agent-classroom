// One face per person, the same on every page: the Help desk, the CRM, the chat and the Agent page.
// A person with a picture (web/art/<first name>.svg, like maya.svg or penny.svg) gets it; anyone else gets
// their initial in the same circle. Everyone on the Support team is you, the new hire, so they use you.svg.
// Kai and the customers wear the look's line drawings (web/skin.js): kai.svg becomes kai-paper.svg in both Light and
// Dark (on a light round frame in Dark, skins.css), and riley, maya, jordan, sam and you do the same; Dark took the flat
// -soft files until 2026-12-16. A page with no data-skin keeps the plain files. Penny never changes.
window.SKIN_ART = /^(kai|riley|maya|jordan|sam|you(?:-(?:long|puff|scarf|swoop|beard|bangs|braids|part))?)(?:-soft|-paper)?(\.svg)?(\?v=\d+)?$/;
window.skinArt = (file) => {
  const look = document.documentElement.dataset.skin, skin = look ? "paper" : "", m = window.SKIN_ART.exec(file || "");
  return m ? `${m[1]}${skin ? `-${skin}` : ""}${m[2] || ""}${m[3] || ""}` : file;
};
// A picture's address. A face that was redrawn gets a new one, so a browser that kept the old picture fetches the new
// one: the Support looks lost their headset on 2026-12-12 (UAT row 615). Bump FACE_V when you redraw them again.
const FACE_V = 2;
window.artSrc = (file) => {
  if (file === "photo.svg") {  // your Google photo, when you picked it: from our own address, so Google never hears
    let url = ""; try { url = localStorage.getItem("cl.photo") || ""; } catch {}  // which page (web/account.js keeps it)
    const v = [...url].reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 0) >>> 0;  // a new photo, a new address
    return url ? `/api/me/photo?v=${v.toString(36)}` : "/static/art/you.svg";
  }
  return `/static/art/${file}${/^you(?:-[a-z]+)*\.svg$/.test(file) ? `?v=${FACE_V}` : ""}`;
};
window.face = (name, { size = "sm", art } = {}) => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const file = window.skinArt(art || String(name || "").trim().split(" ")[0].toLowerCase());
  // Only a name-like word looks for a picture: a "?" or a blank name would ask for /static/art/%3F.svg and 404.
  const pic = /^[a-z][a-z0-9-]*$/.test(file) ? `<img src="${window.artSrc(`${file}.svg`)}" alt="" onerror="this.remove()">` : "";
  return `<span class="face ${size}" aria-hidden="true">${esc(String(name || "?").trim()[0] || "?")}${pic}</span>`;
};
// The picture for whoever answers on the Help desk: the look you picked there (press your face), saved in cl.face.
// The store's chat and your card on Learn read it too. The list matches LOOKS in scripts/make_art.py.
window.TEAM_LOOKS = { you: "Short hair", "you-long": "Long hair", "you-puff": "Curly hair", "you-scarf": "Headscarf",
  "you-swoop": "Side part", "you-beard": "Beard and glasses", "you-bangs": "Straight bangs",
  "you-braids": "Braids", "you-part": "Middle part" };
// Signed in with a Google photo, it's one more: "Your photo" (web/account.js adds it the moment it knows).
try { if (localStorage.getItem("cl.photo")) window.TEAM_LOOKS.photo = "Your photo"; } catch {}
Object.defineProperty(window, "TEAM_ART", {
  configurable: true,  // faces.js can run twice (a test loads it once per skin)
  get() { let k; try { k = localStorage.getItem("cl.face"); } catch {} return Object.hasOwn(window.TEAM_LOOKS, k || "") ? k : "you"; },
  set(k) { try { if (Object.hasOwn(window.TEAM_LOOKS, k)) localStorage.setItem("cl.face", k); } catch {} },
});
