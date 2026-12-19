// Gesture Tree (/tools/gesture-tree): a tree of glowing points drawn with three.js. Open hand or Scatter bursts it
// into stars, a fist or Gather brings it back, a gift opens a polaroid. The hand comes from tree_hands.js (loaded only
// when you press Use my hand), the carol from tree_music.js. The spec is docs/GESTURE_TREE.md.
const D = JSON.parse(document.getElementById("tr-data").textContent);
const $ = id => document.getElementById(id);
const stage = $("tr-stage"), canvas = $("tr-canvas"), note = $("tr-note"), dot = $("tr-dot");
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const small = matchMedia("(max-width: 640px), (pointer: coarse)").matches;

// --- season: Christmas from 1 December to 6 January, winter the rest of the year; ?season= overrides
const now = new Date(), month = now.getMonth(), day = now.getDate();
const asked = new URLSearchParams(location.search).get("season");
const season = asked === "winter" || asked === "christmas" ? asked
  : (month === 11 || (month === 0 && day <= 6)) ? "christmas" : "winter";
if (season === "winter") $("tr-title").textContent = "Let it snow";
stage.dataset.season = season;

// --- settings, kept on this device
const KEY = "tr-set";
const saved = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })();
const set = { theme: "classic", count: small ? 5000 : 8000, spin: calm ? 0 : 1, snow: !calm, vol: 0.6, ...saved };
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(set)); } catch { /* private mode */ } };

const THEMES = {
  classic: { dark: "#0d5a2a", light: "#46c463", garland: "#ffd36b", sparkle: "#fff4c8",
             baubles: ["#ff4b4b", "#ffcf4d", "#5aaeff", "#ff86d6", "#ffffff"] },
  frost:   { dark: "#155f6b", light: "#8fe3ff", garland: "#eaf8ff", sparkle: "#ffffff",
             baubles: ["#c4ecff", "#ffffff", "#93b4ff", "#d8c7ff"] },
  rose:    { dark: "#6e1f42", light: "#ff8db5", garland: "#ffd9a6", sparkle: "#fff0f5",
             baubles: ["#ffcf4d", "#ffffff", "#ff5a88", "#ffbfd6"] },
};
// winter's baubles are glass: pale and icy whatever the colors
const GLASS = ["#dff4ff", "#bfe2ff", "#ffffff", "#cfd8ff"];

let say = (text, ms = 2800) => {
  note.textContent = text; note.classList.add("on");
  clearTimeout(say.t); if (ms) say.t = setTimeout(() => note.classList.remove("on"), ms);
};

let THREE;
try { THREE = await import(D.three); } catch { say("The tree couldn't load. Try reloading the page.", 0); throw new Error("three.js did not load"); }

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
} catch {
  say("Your browser can't draw 3D here. The table below says how the tree plays.", 0);
  $("tr-bar").hidden = true; throw new Error("no WebGL");
}
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
renderer.setClearColor(0x06110e, 0);
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x06110e, 0.035);
const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
const H = 5.2, R = 2.15, BASE = -2.35, MID = BASE + (H + 0.75) / 2;   // the tree: height, base radius, base, and the middle of it with its star
const tree = new THREE.Group(); scene.add(tree);
scene.add(new THREE.AmbientLight(0xfff1d6, 0.7));
const sun = new THREE.DirectionalLight(0xffe7b0, 1.6); sun.position.set(2, 5, 6); scene.add(sun);
const warm = new THREE.PointLight(0xffc766, 6, 9, 1.6); warm.position.set(0, BASE + H + 0.4, 1.2); scene.add(warm);

// a soft round sprite, shared by the star's halo and the snow
function glowTexture(inner = "rgba(255,240,200,1)", outer = "rgba(255,190,80,0)") {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, inner); r.addColorStop(0.25, "rgba(255,220,140,.55)"); r.addColorStop(1, outer);
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// --- the lights: one Points cloud, each point with a place on the tree and a place in the burst
const VERT = `
attribute vec3 aBurst; attribute vec3 aColor; attribute float aSize; attribute float aSeed;
uniform float uMix, uTime, uPx, uTwinkle, uDrift;
varying vec3 vColor; varying float vTw;
void main() {
  float d = clamp(uMix * 1.6 - aSeed * 0.6, 0.0, 1.0);
  d = d * d * (3.0 - 2.0 * d);
  vec3 p = mix(position, aBurst, d);
  p += d * uDrift * vec3(sin(uTime * .31 + aSeed * 40.), cos(uTime * .23 + aSeed * 31.), sin(uTime * .19 + aSeed * 17.)) * .32;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  vTw = mix(1.0, .55 + .45 * sin(uTime * 2.2 + aSeed * 90.), uTwinkle);
  vColor = aColor;
  gl_PointSize = aSize * uPx / -mv.z;
}`;
const FRAG = `
varying vec3 vColor; varying float vTw;
void main() {
  float r = length(gl_PointCoord - .5);
  float a = smoothstep(.5, .0, r); a *= a;
  float core = smoothstep(.16, .0, r);
  gl_FragColor = vec4(vColor * vTw + core * .35, a);
}`;
const uniforms = { uMix: { value: 0 }, uTime: { value: 0 }, uPx: { value: 800 }, uTwinkle: { value: calm ? 0 : 1 }, uDrift: { value: calm ? 0 : 1 } };
const lightsMat = new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: FRAG,
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
let lights = null;

function rand(seed) { let s = Math.imul(seed ^ 0x9e3779b9, 2654435761) >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

function buildLights() {
  const n = set.count, rnd = rand(7 + n), th = THEMES[set.theme] || THEMES.classic;
  const pos = new Float32Array(n * 3), burst = new Float32Array(n * 3), col = new Float32Array(n * 3);
  const size = new Float32Array(n), seed = new Float32Array(n);
  const c = new THREE.Color(), dark = new THREE.Color(th.dark), light = new THREE.Color(th.light);
  const bauble = (season === "winter" ? GLASS : th.baubles).map(h => new THREE.Color(h));
  const nGarland = Math.round(n * 0.12), nBaubles = Math.max(40, Math.round(n * 0.008)), nSpark = Math.round(n * 0.05);
  for (let i = 0; i < n; i++) {
    let x, y, z, s;
    if (i < nGarland) {                                    // the light string: a spiral round the cone
      const u = i / nGarland, t = 0.02 + u * 0.93, a = u * Math.PI * 2 * 7.5, r = R * (1 - t) * 1.03 + 0.04;
      x = Math.cos(a) * r + (rnd() - .5) * .05; z = Math.sin(a) * r + (rnd() - .5) * .05; y = BASE + t * H;
      c.set(th.garland); s = 0.085 + rnd() * 0.04;
    } else if (i < nGarland + nBaubles) {                 // baubles: big soft dots on the surface
      const t = 0.06 + rnd() * 0.8, a = rnd() * Math.PI * 2, r = R * (1 - t) * 0.98;
      x = Math.cos(a) * r; z = Math.sin(a) * r; y = BASE + t * H;
      c.copy(bauble[i % bauble.length]); s = 0.2 + rnd() * 0.09;
    } else {                                               // the branches: layered skirts, fuller near the surface
      const t = 1 - Math.sqrt(rnd()), skirt = 0.8 + 0.2 * ((t * 7) % 1);
      const r = R * (1 - t) * skirt * (0.5 + 0.5 * Math.sqrt(rnd())), a = rnd() * Math.PI * 2;
      x = Math.cos(a) * r; z = Math.sin(a) * r; y = BASE + t * H + (rnd() - .5) * 0.06;
      if (i < nGarland + nBaubles + nSpark) { c.set(th.sparkle); s = 0.07 + rnd() * 0.05; }
      else { c.copy(dark).lerp(light, Math.pow(rnd(), 1.2) * (0.35 + 0.65 * (r / (R * (1 - t) + 1e-3)))); s = 0.06 + rnd() * 0.05; }
    }
    // the burst: a wide, flattened cloud round the tree's middle
    const u = rnd() * 2 - 1, phi = rnd() * Math.PI * 2, k = Math.sqrt(1 - u * u), rr = 2.4 + 4.2 * Math.cbrt(rnd());
    burst[i * 3] = Math.cos(phi) * k * rr * 1.25; burst[i * 3 + 1] = BASE + H * 0.5 + u * rr * 0.62; burst[i * 3 + 2] = Math.sin(phi) * k * rr;
    pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z;
    const glow = i < nGarland ? 0.8 : i < nGarland + nBaubles ? 1 : 0.9;   // the string a touch softer, so the greens show
    col[i * 3] = c.r * glow; col[i * 3 + 1] = c.g * glow; col[i * 3 + 2] = c.b * glow;
    size[i] = s; seed[i] = rnd();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setAttribute("aBurst", new THREE.BufferAttribute(burst, 3));
  g.setAttribute("aColor", new THREE.BufferAttribute(col, 3));
  g.setAttribute("aSize", new THREE.BufferAttribute(size, 1));
  g.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  if (lights) { tree.remove(lights); lights.geometry.dispose(); }
  lights = new THREE.Points(g, lightsMat); lights.frustumCulled = false; tree.add(lights);
}

// --- the star on top: gold, turning on its own, with a halo
const star = new THREE.Group(); star.position.y = BASE + H + 0.28; tree.add(star);
{
  const shape = new THREE.Shape();
  for (let i = 0; i < 10; i++) {
    const a = Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 0.17 : 0.42;
    i ? shape.lineTo(Math.cos(a) * r, Math.sin(a) * r) : shape.moveTo(Math.cos(a) * r, Math.sin(a) * r);
  }
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.1, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.05, bevelSegments: 2 });
  geo.center();
  star.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xf2c14e, metalness: 0.85, roughness: 0.28, emissive: 0xffa928, emissiveIntensity: 0.55 })));
}
const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
halo.scale.setScalar(2.1); star.add(halo);

// --- the gifts: six boxes on gold strings, each a real button laid over it
const BOX = ["#c8343b", "#2f7d4a", "#d9a62e", "#3a6fb0", "#a24a8f", "#efe6d2"];
const gifts = [];
function pattern(base, i) {
  const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d");
  g.fillStyle = base; g.fillRect(0, 0, 64, 64); g.fillStyle = "rgba(255,255,255,.28)";
  if (i % 2) for (let x = -64; x < 64; x += 16) { g.beginPath(); g.moveTo(x, 64); g.lineTo(x + 8, 64); g.lineTo(x + 72, 0); g.lineTo(x + 64, 0); g.fill(); }
  else for (let y = 8; y < 64; y += 16) for (let x = (y / 16 % 2) * 8 + 8; x < 64; x += 16) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const gold = new THREE.MeshStandardMaterial({ color: 0xf0c34f, metalness: 0.8, roughness: 0.3, emissive: 0x6b4300, emissiveIntensity: 0.4 });
const stringMat = new THREE.LineBasicMaterial({ color: 0xf0c34f, transparent: true, opacity: 0.85 });
D.gifts.forEach((gift, i) => {
  const t = [0.16, 0.42, 0.28, 0.55, 0.2, 0.36][i], a = i * Math.PI * 2 / 6 + 0.4, r = R * (1 - t) + 0.32;
  const hang = new THREE.Vector3(Math.cos(a) * r, BASE + t * H, Math.sin(a) * r);
  const rnd = rand(31 + i), u = rnd() * 2 - 1, phi = rnd() * Math.PI * 2, k = Math.sqrt(1 - u * u);
  const away = new THREE.Vector3(Math.cos(phi) * k * 4.6, BASE + H * 0.5 + u * 2.4, Math.sin(phi) * k * 3.4);
  const box = new THREE.Group(), s = 0.36;
  box.add(new THREE.Mesh(new THREE.BoxGeometry(s, s, s), new THREE.MeshStandardMaterial({ map: pattern(BOX[i], i), roughness: 0.6 })));
  box.add(new THREE.Mesh(new THREE.BoxGeometry(s * 1.02, s * 1.02, s * 0.16), gold));
  box.add(new THREE.Mesh(new THREE.BoxGeometry(s * 0.16, s * 1.02, s * 1.02), gold));
  for (const side of [-1, 1]) {
    const bow = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.022, 8, 18), gold);
    bow.position.set(side * 0.07, s / 2 + 0.05, 0); bow.rotation.set(0, Math.PI / 2, side * 0.6); box.add(bow);
  }
  const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, s / 2, 0), new THREE.Vector3(0, s / 2 + 0.55, 0)]), stringMat);
  box.add(line);
  box.position.copy(hang); tree.add(box);
  const button = document.createElement("button");
  button.type = "button"; button.className = "tr-gift"; button.dataset.dwell = "";
  button.setAttribute("aria-label", `Open gift ${i + 1} of ${D.gifts.length}`);
  button.addEventListener("click", () => open(i));
  $("tr-gifts").append(button);
  gifts.push({ ...gift, box, line, hang, away, button, bounce: 0, sway: rnd() * 6 });
});

// --- the snow: its own cloud, falling past the tree, not turning with it
let snow = null;
function buildSnow() {
  const n = small ? 350 : 650, rnd = rand(99), p = new Float32Array(n * 3), v = new Float32Array(n);
  for (let i = 0; i < n; i++) { p[i * 3] = (rnd() - .5) * 16; p[i * 3 + 1] = rnd() * 10 - 4; p[i * 3 + 2] = (rnd() - .5) * 9; v[i] = 0.25 + rnd() * 0.45; }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3));
  snow = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.075, map: glowTexture("rgba(255,255,255,1)", "rgba(255,255,255,0)"),
    color: 0xffffff, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending }));
  snow.userData.v = v; snow.visible = set.snow; scene.add(snow);
}

// --- size: fit the tree in the stage, leaving room for the title and the bar
let dist = 10, zoom = 1;
function fit() {
  const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h;
  const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), band = Math.max(0.5, (h - 175) / h);
  dist = Math.max((H + 0.75) / (2 * half * band), (R + 0.45) / (half * camera.aspect));
  camera.updateProjectionMatrix();
  uniforms.uPx.value = h / (2 * half) * renderer.getPixelRatio();
}
new ResizeObserver(fit).observe(stage);

// --- state
let mixTo = 0, spinVel = 0, handSpin = null, rotY = 0.3, dragging = null, frames = 0, slow = 0, last = performance.now(), visible = true, opened = -1;
const scatter = on => {
  mixTo = on ? 1 : 0;
  const b = $("tr-burst"); b.querySelector("span").textContent = on ? "Gather" : "Scatter";
  b.setAttribute("aria-label", on ? "Gather the stars back into the tree" : "Scatter the tree into stars");
};
scatter(false);
$("tr-burst").addEventListener("click", () => scatter(mixTo < 0.5));

// drag to turn it; a trackpad pinch (or ctrl + wheel) zooms; plain scrolling still scrolls the page
canvas.addEventListener("pointerdown", e => { dragging = { x: e.clientX, t: performance.now() }; canvas.setPointerCapture(e.pointerId); canvas.classList.add("drag"); });
canvas.addEventListener("pointermove", e => {
  if (!dragging) return;
  const dx = e.clientX - dragging.x, dt = Math.max(16, performance.now() - dragging.t);
  rotY += dx * 0.009; spinVel = dx * 0.009 / (dt / 1000) * 0.25; dragging = { x: e.clientX, t: performance.now() };
});
const drop = () => { dragging = null; canvas.classList.remove("drag"); };
canvas.addEventListener("pointerup", drop); canvas.addEventListener("pointercancel", drop);
canvas.addEventListener("wheel", e => { if (!e.ctrlKey) return; e.preventDefault(); zoom = THREE.MathUtils.clamp(zoom * Math.exp(e.deltaY * 0.01), 0.6, 1.6); }, { passive: false });
addEventListener("keydown", e => {
  if (e.key === "Escape" && opened >= 0) { close(); return; }   // from anywhere in the photo, Use my photo too
  if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  if (opened >= 0) return;
  const k = e.key.toLowerCase();
  if (k === "s") scatter(mixTo < 0.5);
  else if (k === "m") $("tr-music").click();
  else if (e.key === "ArrowLeft" && stage.contains(document.activeElement)) spinVel -= 0.8;
  else if (e.key === "ArrowRight" && stage.contains(document.activeElement)) spinVel += 0.8;
});

// --- the polaroid
const pop = $("tr-pop"), img = $("tr-img"), photoKey = i => "tr-photo-" + i;
let back = null;
function open(i) {
  const g = gifts[i]; if (!g) return;
  opened = i; g.bounce = 1; back = document.activeElement;
  let mine = null; try { mine = localStorage.getItem(photoKey(i)); } catch { /* private mode */ }
  img.src = mine || g.src; img.alt = mine ? "Your photo" : g.caption; $("tr-cap").textContent = mine ? "Yours" : g.caption;
  $("tr-back").hidden = !mine;
  const r = g.button.getBoundingClientRect(), s = stage.getBoundingClientRect();
  pop.style.setProperty("--x", `${r.left + r.width / 2 - (s.left + s.width / 2)}px`);
  pop.style.setProperty("--y", `${r.top + r.height / 2 - (s.top + s.height / 2)}px`);
  pop.hidden = false; $("tr-x").focus({ preventScroll: true });
}
function close() {
  if (opened < 0) return;
  pop.hidden = true; const g = gifts[opened]; opened = -1;
  (back && document.contains(back) ? back : g.button).focus({ preventScroll: true });
}
$("tr-x").addEventListener("click", close);
pop.addEventListener("click", e => { if (e.target === pop) close(); });
pop.addEventListener("keydown", e => {   // keep Tab inside the photo while it's open
  if (e.key !== "Tab") return;
  const f = [...pop.querySelectorAll("button:not([hidden]), input")].filter(x => !x.closest("[hidden]"));
  const first = f[0], end = f[f.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); end.focus(); }
  else if (!e.shiftKey && document.activeElement === end) { e.preventDefault(); first.focus(); }
});
$("tr-mine").addEventListener("change", async e => {
  const file = e.target.files[0]; e.target.value = ""; if (!file || opened < 0) return;
  try {
    const bmp = await createImageBitmap(file), side = Math.min(bmp.width, bmp.height), c = document.createElement("canvas");
    c.width = c.height = Math.min(600, side);
    c.getContext("2d").drawImage(bmp, (bmp.width - side) / 2, (bmp.height - side) / 2, side, side, 0, 0, c.width, c.height);
    const url = c.toDataURL("image/jpeg", 0.82);
    img.src = url; img.alt = "Your photo"; $("tr-cap").textContent = "Yours"; $("tr-back").hidden = false;
    try { localStorage.setItem(photoKey(opened), url); say("Saved on this device"); } catch { say("Shown, but there's no room to keep it on this device"); }
  } catch { say("That file isn't a picture this browser can open"); }
});
$("tr-back").addEventListener("click", () => {
  if (opened < 0) return; const g = gifts[opened];
  try { localStorage.removeItem(photoKey(opened)); } catch { /* private mode */ }
  img.src = g.src; img.alt = g.caption; $("tr-cap").textContent = g.caption; $("tr-back").hidden = true; $("tr-x").focus();
});

// --- music: made in the browser, only after you press it
let music = null;
async function getMusic() { if (!music) { const m = await import(D.music); music = m.create(set.vol); } return music; }
$("tr-music").addEventListener("click", async () => {
  const m = await getMusic(), on = !m.playing;
  on ? m.play() : m.stop();
  $("tr-music").setAttribute("aria-pressed", String(on));
  say(on ? (m.song ? "Playing your song" : "O Christmas Tree, on a music box") : "Music off", 1800);
});
$("tr-vol").addEventListener("input", e => { set.vol = +e.target.value; keep(); music && music.volume(set.vol); });
$("tr-song").addEventListener("change", async e => {
  const file = e.target.files[0]; if (!file) return;
  const m = await getMusic(); m.useFile(file); m.play();
  $("tr-music").setAttribute("aria-pressed", "true"); $("tr-song-off").hidden = false; say("Playing your song", 1800);
});
$("tr-song-off").addEventListener("click", async () => {
  const m = await getMusic(); m.useCarol(); $("tr-song").value = ""; $("tr-song-off").hidden = true;
  if (m.playing) m.play(); say("Back to the carol", 1600);
});

// --- settings panel
const more = $("tr-more"), panel = $("tr-set");
more.addEventListener("click", () => { panel.hidden = !panel.hidden; more.setAttribute("aria-expanded", String(!panel.hidden)); });
document.addEventListener("pointerdown", e => {
  if (!panel.hidden && !panel.contains(e.target) && !more.contains(e.target)) { panel.hidden = true; more.setAttribute("aria-expanded", "false"); }
});
for (const r of document.querySelectorAll('input[name="tr-theme"]')) {
  r.checked = r.value === set.theme;
  r.addEventListener("change", () => { set.theme = r.value; keep(); buildLights(); });
}
const count = $("tr-count"), countOut = $("tr-count-out");
count.value = set.count; countOut.textContent = (+set.count).toLocaleString("en-US");
count.addEventListener("input", () => { countOut.textContent = (+count.value).toLocaleString("en-US"); });
count.addEventListener("change", () => { set.count = +count.value; set.picked = true; keep(); buildLights(); });
$("tr-spin").value = set.spin; $("tr-spin").addEventListener("input", e => { set.spin = +e.target.value; keep(); });
$("tr-snow").checked = set.snow; $("tr-snow").addEventListener("change", e => { set.snow = e.target.checked; keep(); snow.visible = set.snow; });
$("tr-vol").value = set.vol;

// --- the hand: tree_hands.js loads MediaPipe only now, and calls back with each frame's pose
let hands = null, dwell = { el: null, t: 0 }, lastThumb = 0;
const POSE = { Open_Palm: "Open hand", Closed_Fist: "Fist", Pointing_Up: "Pointing", Victory: "Two fingers", Thumb_Up: "Thumb up", Thumb_Down: "Thumb down", ILoveYou: "Rock on", None: "Hand", "": "No hand" };
function onHand(f) {
  $("tr-pose").textContent = POSE[f.gesture] ?? f.gesture;
  const g = f.hand ? f.gesture : "";
  handSpin = g === "Victory" ? (f.cx - 0.5) * 5 : null;
  if (g === "Open_Palm" && opened < 0) scatter(true);
  else if (g === "Closed_Fist") { if (opened >= 0) close(); else scatter(false); }
  else if (g === "Thumb_Up" && performance.now() - lastThumb > 2000) { lastThumb = performance.now(); $("tr-music").click(); }
  if (g === "Pointing_Up") {
    const s = stage.getBoundingClientRect(), x = f.x * s.width, y = f.y * s.height;
    dot.hidden = false; dot.style.transform = `translate(${x}px, ${y}px)`;
    const hit = document.elementsFromPoint(s.left + x, s.top + y).find(el => el.hasAttribute("data-dwell") && !el.classList.contains("back"));
    if (hit !== dwell.el) { dwell.el && dwell.el.classList.remove("aim"); dwell = { el: hit || null, t: performance.now() }; hit && hit.classList.add("aim"); }
    const p = hit ? Math.min(1, (performance.now() - dwell.t) / 800) : 0;
    dot.style.setProperty("--p", p.toFixed(3));
    if (hit && p >= 1) { hit.classList.remove("aim"); dwell = { el: null, t: 0 }; hit.click(); }
  } else {
    dot.hidden = true; dwell.el && dwell.el.classList.remove("aim"); dwell = { el: null, t: 0 };
  }
}
$("tr-x").dataset.dwell = "";
$("tr-hand").addEventListener("click", async () => {
  const b = $("tr-hand");
  if (hands) { hands.stop(); hands = null; b.setAttribute("aria-pressed", "false"); $("tr-cam").hidden = true; dot.hidden = true; handSpin = null; say("Camera off", 1600); return; }
  b.disabled = true; say("Loading the hand model (about 8 MB)…", 0);
  try {
    const m = await import(D.hands);
    hands = await m.start({ video: $("tr-video"), onFrame: onHand });
    b.setAttribute("aria-pressed", "true"); $("tr-cam").hidden = false;
    say("Open your hand to scatter the tree, make a fist to bring it back", 4200);
  } catch (err) {
    const why = err && err.name;
    say(why === "NotAllowedError" ? "The camera was blocked. The buttons and your mouse still work."
      : why === "NotFoundError" || why === "OverconstrainedError" ? "No camera found. The buttons and your mouse still work."
      : "The hand model didn't load. Check your connection and try again.", 5000);
  } finally { b.disabled = false; }
});

// --- draw, only while the stage is on screen and the tab is in front
new IntersectionObserver(([e]) => { visible = e.isIntersecting; }, { rootMargin: "80px" }).observe(stage);
const v = new THREE.Vector3(), cam = new THREE.Vector3();
function frame(t) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (t - last) / 1000); last = t;
  if (!visible || document.hidden) return;
  // a slow machine draws fewer lights, unless you picked the number
  frames++; if (dt > 0.034) slow++;
  if (frames === 90 && slow > 45 && !set.picked && set.count > 3000) { set.count = Math.max(3000, Math.round(set.count / 2000) * 1000); count.value = set.count; countOut.textContent = set.count.toLocaleString("en-US"); buildLights(); }
  uniforms.uTime.value = t / 1000;
  const m = uniforms.uMix.value, rate = calm ? 8 : (mixTo > m ? 1.5 : 1.1);
  uniforms.uMix.value += (mixTo - m) * Math.min(1, dt * rate);
  const auto = 0.22 * set.spin, target = handSpin ?? auto;
  if (!dragging) { spinVel += (target - spinVel) * Math.min(1, dt * (handSpin == null ? 0.9 : 3)); rotY += spinVel * dt; }
  tree.rotation.y = rotY;
  star.rotation.y = t / 1000 * (calm ? 0 : 0.9); halo.material.opacity = 0.75 + (calm ? 0 : 0.2 * Math.sin(t / 700));
  const ease = Math.min(1, uniforms.uMix.value * 1.3), e2 = ease * ease * (3 - 2 * ease);
  camera.position.set(0, MID + 0.35, dist * zoom * (1 + e2 * 0.12)); camera.lookAt(0, MID + 0.1, 0);
  camera.updateMatrixWorld();
  const s = stage.getBoundingClientRect();
  for (const g of gifts) {
    g.box.position.lerpVectors(g.hang, g.away, e2);
    g.box.rotation.z = calm ? 0 : Math.sin(t / 900 + g.sway) * 0.08;
    g.bounce = Math.max(0, g.bounce - dt * 2.5); g.box.scale.setScalar(1 + Math.sin(g.bounce * Math.PI) * 0.35);
    g.line.visible = e2 < 0.3;
    g.box.getWorldPosition(v); cam.copy(v).applyMatrix4(camera.matrixWorldInverse);
    const behind = cam.z < -dist * zoom - 0.25 && e2 < 0.5;
    v.project(camera);
    const x = (v.x + 1) / 2 * s.width, y = (1 - v.y) / 2 * s.height;
    g.button.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    g.button.classList.toggle("back", behind);
  }
  if (snow && snow.visible && !calm) {
    const p = snow.geometry.attributes.position.array, vs = snow.userData.v;
    for (let i = 0; i < vs.length; i++) {
      p[i * 3 + 1] -= vs[i] * dt; p[i * 3] += Math.sin(t / 1500 + i) * dt * 0.08;
      if (p[i * 3 + 1] < -4) p[i * 3 + 1] = 6;
    }
    snow.geometry.attributes.position.needsUpdate = true;
  }
  renderer.render(scene, camera);
}
fit(); buildLights(); buildSnow();
requestAnimationFrame(t => { last = t; frame(t); });

// for the page's own checks (scripts/uat/gesture_tree.py): what the tree is doing right now
window.GestureTree = {
  state: () => ({ season, theme: set.theme, count: set.count, mix: +uniforms.uMix.value.toFixed(3), scattered: mixTo === 1,
    opened, spin: set.spin, snow: set.snow, calm, music: !!(music && music.playing), hand: !!hands }),
  scatter, open, close,
};
