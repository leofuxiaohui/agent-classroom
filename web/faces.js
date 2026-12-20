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
// One idle period spans the greeting, the little gestures and opening or closing the chat.
// Only leaving idle cancels the deadline. The sleep portrait has no automatic return.
window.pennyIdle = (play) => {
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const delay = 20000;
  let deadline = 0, timers = [];
  const asleep = () => deadline > 0 && Date.now() >= deadline;
  function wait(ready) {
    if (!ready) {
      timers.forEach(clearTimeout);
      timers = [];
      deadline = 0;
      return;
    }
    if (deadline) return;
    deadline = Date.now() + delay;
    const gesture = (after, pose, hold) => setTimeout(() => {
      if (!document.hidden && !still.matches && !asleep()) play(pose, hold);
    }, after + Math.random() * 700);
    timers = [
      gesture(3600, "peek", 4600 + Math.random() * 700),
      gesture(10600, "glance", 3000),
      // Time the last gesture to lead straight into sleep, without a flash of the greeting.
      Math.random() < .75 ? gesture(16000, "peek", 4200) : gesture(delay - 3000, "extra", 3000),
      setTimeout(() => play("doze", 0), delay),
    ];
  }
  // Background tabs can defer timers. Catch up without replaying the greeting.
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && asleep()) play("doze", 0);
  });
  still.addEventListener("change", () => {
    if (deadline && still.matches && !asleep()) play("wave", 0);
  });
  return { wait, asleep };
};

// The greeting and the smaller smile have the same eyes and can share one pair of eyelids.
window.pennyFront = (face) => ["wave", "peek"].includes(face.dataset.pose);

// Keep the last portrait visible until its replacement is ready, even on a slow connection.
window.pennyPortrait = (image, src, fade) => {
  image.parentElement.querySelector(".penny-previous")?.remove();
  if (image.getAttribute("src") === src) return;
  const old = fade && image.complete && image.naturalWidth ? image.cloneNode() : null;
  image.src = src;
  if (!old) return;
  old.removeAttribute("id");
  old.classList.add("penny-previous");
  image.after(old);
  image.decode().then(() => {
    if (!old.isConnected) return;
    const fadeOut = old.animate({ opacity: [1, 0] }, { duration: 210, easing: "ease-in-out", fill: "forwards" });
    fadeOut.onfinish = () => old.remove();
  }).catch(() => old.remove());
};

// One glance at a time, with a pause for eye contact. The CSS lets her head catch up to her eyes.
// Ask for the visible, resting portrait each time, since the chat button and the open chat trade places.
window.pennyGaze = (restingFace, delay = 900) => {
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const looks = ["right", "down", "left"];
  let last;
  function glance() {
    const face = !still.matches && !document.hidden && restingFace();
    const head = face && face.querySelector(".penny-head");
    if (head && head.getClientRects().length) {
      const next = looks.filter((look) => look !== last);
      last = next[Math.floor(Math.random() * next.length)];
      head.dataset.look = last;
      setTimeout(() => { delete head.dataset.look; }, 950 + Math.random() * 750);
    }
    setTimeout(glance, 3100 + Math.random() * 2100);
  }
  setTimeout(glance, delay + Math.random() * 650);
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
