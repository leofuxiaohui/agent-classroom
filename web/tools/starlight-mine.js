// The tree a visitor makes their own (the owner, 2026-12-20): the greeting and its season, the settings kept on this
// device, the link that shares the tree, and a picture of it. starlight.js wires these to the page.
export const THEMES = ["pine", "berry", "ice"];
const KEY = "starlight.settings";
const MAX = 40;   // a greeting's length, so it fits on one line on a phone

// Christmas from 1 December to 6 January, winter the rest of the year (as on the Gesture Tree, off the site since 2026-12-20); ?season= overrides.
export function season(now = new Date(), asked = new URLSearchParams(location.search).get("season")) {
  if (asked === "winter" || asked === "christmas") return asked;
  return now.getMonth() === 11 || (now.getMonth() === 0 && now.getDate() <= 6) ? "christmas" : "winter";
}
export const greetingFor = s => s === "winter" ? "Let it snow" : "Merry Christmas";

// A greeting is plain words on one line: no control characters, spaces squeezed, at most 40 characters.
export function clean(words) {
  return Array.from(String(words ?? "").replace(/[\u0000-\u001f\u007f-\u009f]/g, " ").replace(/\s+/g, " ").trim())
    .slice(0, MAX).join("").trim();
}

// Version 2 starts fireworks at Few (on a tap); a tree kept before it had Off only because Off was the start then.
export function saved() {
  try {
    const s = JSON.parse(localStorage.getItem(KEY));
    if (!s || typeof s !== "object") return {};
    if (s.v !== 2) delete s.fireworks;
    return s;
  } catch { return {}; }
}
export function keep(tree) {
  try { localStorage.setItem(KEY, JSON.stringify({...tree, v: 2})); return true; } catch { return false; }
}
export function forget() {
  try { localStorage.removeItem(KEY); } catch { /* private mode */ }
}

// A shared tree travels in the address's #: colors, gifts, fireworks (when not the usual Few) and greeting.
// Photos never do.
export const FIREWORKS = 25;
export function fromLink(hash = location.hash) {
  const q = new URLSearchParams(hash.replace(/^#/, "")), out = {};
  if (THEMES.includes(q.get("c"))) out.theme = q.get("c");
  const g = Number(q.get("g"));
  if (Number.isInteger(g) && g >= 6 && g <= 12) out.count = g;
  const f = Number(q.get("f"));
  if (q.has("f") && [0, 25, 50, 75, 100].includes(f)) out.fireworks = f;
  const m = clean(q.get("m"));
  if (m) out.words = m;
  return out;
}
export function link(tree) {
  const q = new URLSearchParams({c: tree.theme, g: String(tree.count)});
  if (tree.fireworks !== undefined && tree.fireworks !== FIREWORKS) q.set("f", String(tree.fireworks));
  if (tree.words) q.set("m", tree.words);
  return location.origin + location.pathname + "#" + q;
}

// The tree as a picture, as it looks now: the sky (in the tree's colors), the lights and boxes, and the greeting.
export async function picture(night, lights, title) {
  const r = night.getBoundingClientRect(), k = Math.max(1, Math.min(2, lights.width / lights.clientWidth));
  const c = document.createElement("canvas");
  c.width = Math.round(r.width * k); c.height = Math.round(r.height * k);
  const g = c.getContext("2d");
  g.scale(k, k);
  g.fillStyle = getComputedStyle(document.body).backgroundColor;
  g.fillRect(0, 0, r.width, r.height);
  const sky = getComputedStyle(night, "::before"), src = sky.backgroundImage.match(/url\("?([^")]+)"?\)/)?.[1];
  if (src) {
    const img = new Image(); img.src = src; await img.decode();
    const [w, h] = sky.backgroundSize.split(" ").map((v, i) => v.endsWith("%") ? parseFloat(v) / 100 * (i ? r.height : r.width) : r.width);
    g.save();
    if (sky.filter && sky.filter !== "none") g.filter = sky.filter;
    g.drawImage(img, 0, 0, w, h || r.height);
    g.restore();
    if (h && h < r.height) {   // a phone's sky fades into the night from 83% to 91% down (its mask)
      const night = g.fillStyle, fade = g.createLinearGradient(0, r.height * .83, 0, r.height * .91);
      fade.addColorStop(0, "#020c1d00"); fade.addColorStop(1, night);
      g.fillStyle = fade; g.fillRect(0, r.height * .83, r.width, r.height * .08);
      g.fillStyle = night; g.fillRect(0, r.height * .91, r.width, r.height * .09);
    }
  }
  const shade = g.createLinearGradient(0, 0, 0, r.height);
  shade.addColorStop(0, "#010c202e"); shade.addColorStop(.23, "#010c2000"); shade.addColorStop(.75, "#010b1e00"); shade.addColorStop(1, "#010b1edb");
  g.fillStyle = shade; g.fillRect(0, 0, r.width, r.height);
  g.drawImage(lights, 0, 0, r.width, r.height);
  const t = title.getBoundingClientRect(), cs = getComputedStyle(title), font = `${cs.fontSize} ${cs.fontFamily}`;
  await document.fonts.load(font, title.textContent).catch(() => {});
  g.font = font; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = cs.color;
  for (const [blur, color] of [[43, "#f3b34873"], [12, "#ffc86485"], [0, "transparent"]]) {
    g.shadowBlur = blur; g.shadowColor = color;
    g.fillText(title.textContent, t.left - r.left + t.width / 2, t.top - r.top + t.height / 2);
  }
  g.shadowBlur = 0;   // no credit line: the picture is the visitor's own (the owner, 2026-12-20)
  return new Promise((done, fail) => c.toBlob(b => b ? done(b) : fail(new Error("no picture")), "image/png"));
}
