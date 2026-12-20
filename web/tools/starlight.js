import {scene} from "./starlight-scene.js";
import {music, SONGS} from "./starlight-music.js";
import {handControls} from "./starlight-hands.js";
import {boxes} from "./starlight-boxes.js";
import {THEMES, FIREWORKS, season, greetingFor, clean, saved, keep, fromLink, link, picture} from "./starlight-mine.js";

const $ = id => document.getElementById(id);
const state = {angle:0, theme:"pine", paused:matchMedia("(prefers-reduced-motion: reduce)").matches,
               hold:false, scattered:false, zoom:100, spin:18, snow:120, density:8000, count:6, fireworks:25, turn:0};
// Gifts 1 to 6 hold the pictures made for the Gesture Tree (off the site since 2026-12-20) in its box colors
// (captions as in workshop/starlight.GIFTS). Gifts 7 to 12, added with the Gifts slider, hold the Starlight Tree's own.
const fromGestureTree = [
  ["#c8343b", "Cocoa by a frosty window"],
  ["#2f7d4a", "A gingerbread house"],
  ["#d9a62e", "Sled day"],
  ["#3a6fb0", "A wreath on the door"],
  ["#a24a8f", "Stockings by the fire"],
  ["#efe6d2", "A cabin in the snow"],
].map(([color, caption], i) => [color, caption, caption, "/static/tools/tree/gift-" + (i+1) + ".webp"]);
const starlight = [
  ["#e72f42", "A long winter nap", "A kitten asleep on presents"],
  ["#159b8c", "A little world of snow", "A village in a snow globe"],
  ["#ec9627", "Make a wish", "A fox looking up at a star"],
  ["#e22237", "A song for you", "A robin perched on holly"],
  ["#188aac", "Something warm", "Hot chocolate and gingerbread"],
  ["#d9224c", "Northern lights", "A polar bear beneath the aurora"],
];
const surprises = [...fromGestureTree, ...starlight];
const gifts = surprises.map(([color], i) => {
  const el = document.createElement("button");
  el.className = "gift";
  el.setAttribute("aria-haspopup","dialog");
  el.style.color = color;
  el.innerHTML = '<svg viewBox="0 0 80 86" aria-hidden="true"><use href="#parcel"/></svg>';
  el.onclick = () => openGift(i);
  $("gifts").append(el);
  return el;
});
let drawBoxes;
const redraw = scene($("lights"), gifts, state, (places, ratio) => drawBoxes?.(places, ratio), $("star"));
const giftCount = () => state.count;
function countGifts() {
  gifts.forEach((el,i) => el.setAttribute("aria-label","Open gift " + (i+1) + " of " + giftCount()));
  $("gifts").setAttribute("aria-label", giftCount() + " gifts");
  $("countShown").value = giftCount();
}
countGifts();
for (const el of gifts) el.onpointerenter = el.onpointerleave = el.onfocus = el.onblur = () => redraw();
// The boxes take a moment to load; the flat parcels show only if they can't.
boxes(surprises.map(([color]) => color)).then(draw => {
  drawBoxes = draw;
  $("gifts").classList.add("boxed");
  $("gifts").classList.remove("flat");
  redraw();
}).catch(() => $("gifts").classList.add("flat"));
setTimeout(() => drawBoxes || $("gifts").classList.add("flat"), 4000);
const stage = $("scene");
const present = $("present");
const pointers = new Map();
let messageTimer;
function say(text) {
  clearTimeout(messageTimer);
  $("notice").textContent = text;
  messageTimer = setTimeout(() => $("notice").textContent = "", 5000);
}
function label(button, text) {
  button.title = text;
  button.setAttribute("aria-label", text);
}
function scatter(out) {
  if (state.scattered === out) return;
  state.scattered = out;
  if (out) {
    pointer.hidden = true;
    aim(null);
    if (!pointers.size) state.hold = false;
  }
  $("gifts").inert = out;
  $("scatter").querySelector("span").textContent = out ? "Gather stars" : "Scatter stars";
  $("hint").innerHTML = out ? "Drag to turn <span>✦</span> Gather to open gifts" : "Drag to turn <span>✦</span> Tap a gift to open it";
  redraw();
}
$("scatter").onclick = () => scatter(!state.scattered);

function pause(value) {
  state.paused = value;
  $("pause").setAttribute("aria-pressed", value);
  label($("pause"), value ? "Resume motion" : "Pause motion");
  redraw();
}
pause(state.paused);
$("pause").onclick = () => pause(!state.paused);

for (const dialog of document.querySelectorAll("#night dialog")) {
  dialog.querySelector(".close").onclick = () => dialog.close();
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  });
}
$("settings").onclick = () => $("controls").showModal();
if (document.fullscreenEnabled) {
  $("expand").hidden = false;
  $("expand").onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else { await $("night").requestFullscreen(); rest(true); }   // just the tree, until the mouse moves or a key is pressed
    } catch { say("Full screen isn’t available here."); }
  };
  document.onfullscreenchange = () => label($("expand"), document.fullscreenElement ? "Exit full screen" : "Full screen");
}

// On a TV: after 5 s with no mouse, touch or key, the buttons, the hint and the cursor fade (starlight.css).
// A move of a few pixels counts, not the still pointer a browser reports when the page changes under it.
let idleTimer, quietUntil = 0, lastX, lastY;
function wake() {
  $("night").classList.remove("idle");
  clearTimeout(idleTimer);
  idleTimer = setTimeout(rest, 5000);
}
function rest(now) {
  const busy = document.querySelector("#night dialog[open], .sh-pop") || document.activeElement?.matches("input, select, textarea");
  if (busy && !now) return wake();
  if (now) quietUntil = performance.now() + 700;
  $("night").classList.add("idle");
}
addEventListener("pointermove", event => {
  const moved = lastX === undefined || Math.hypot(event.clientX - lastX, event.clientY - lastY) > 6;
  lastX = event.clientX; lastY = event.clientY;
  if (moved && performance.now() > quietUntil) wake();
}, {capture: true, passive: true});
for (const type of ["pointerdown", "keydown", "wheel"]) addEventListener(type, wake, {capture: true, passive: true});
wake();

function zoom(value) {
  $("zoom").value = value;
  state.zoom = $("zoom").valueAsNumber;
  redraw();
}

// Pointer capture keeps a drag going beyond the canvas. A short stationary tap
// still follows the button's normal click path, including keyboard activation.
let dragged = false;
const distance = () => {
  const [a,b] = pointers.values();
  return Math.max(1, Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY));
};
stage.onpointerdown = event => {
  if (event.button !== 0) return;
  event.target.setPointerCapture(event.pointerId);
  if (!pointers.size) dragged = false;
  pointers.set(event.pointerId, event);
  state.hold = true;
};
stage.onpointermove = event => {
  const old = pointers.get(event.pointerId);
  if (!old) return;
  if (pointers.size === 2) {
    const before = distance();
    pointers.set(event.pointerId,event);
    zoom(state.zoom * distance() / before);
  } else {
    const dx = event.clientX-old.clientX;
    if (!dragged && Math.abs(dx) < 4) return;
    state.angle += dx * 5 / Math.min(stage.clientWidth,650);
    pointers.set(event.pointerId,event);
    redraw();
  }
  dragged = true;
};
stage.onpointerup = stage.onpointercancel = event => {
  pointers.delete(event.pointerId);
  state.hold = pointers.size > 0;
};
stage.addEventListener("click", event => {
  if (event.detail && dragged) event.stopPropagation();
}, true);
// With fireworks on, a tap on the sky (not a gift or the star) sends one up to where it landed.
stage.addEventListener("click", event => {
  if (!state.fireworks || (event.target !== $("lights") && event.target !== $("gifts"))) return;
  const r = $("lights").getBoundingClientRect();
  redraw.launch(event.clientX - r.left, event.clientY - r.top);
});
stage.addEventListener("wheel", event => {
  if (event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  zoom(state.zoom - Math.sign(event.deltaY)*4);
}, {passive:false});
document.addEventListener("keydown", event => {
  if (event.ctrlKey || event.metaKey || event.altKey || document.querySelector("dialog[open]")) return;
  if (["ArrowLeft","ArrowRight"].includes(event.key)) {
    state.angle += event.key === "ArrowRight" ? .23 : -.23;
    redraw();
  } else if (["+", "=", "-"].includes(event.key)) {
    zoom(state.zoom + (event.key === "-" ? -5 : 5));
  } else return;
  event.preventDefault();
});

const sound = music((playing,error) => {
  label($("music"), playing ? "Pause music" : "Play music");
  $("music").setAttribute("aria-pressed", playing);
  $("play").textContent = playing ? "Pause" : "Play";
  if (error) {
    $("track").textContent = error;
    if (!$("controls").open) say(error);
  }
}, name => { if (!$("revert").hidden) return; $("track").textContent = "Music box: " + name; });
// The music box's carols: all of them in turn, or one again and again (kept with the other settings).
$("tune").innerHTML = '<option value="-1">All carols, in turn</option>' +
  SONGS.map((song, i) => `<option value="${i}">${song.name}</option>`).join("");
$("tune").onchange = () => {
  sound.choose(Number($("tune").value));
  if ($("revert").hidden) $("track").textContent = "Music box: " + SONGS[Math.max(0, Number($("tune").value))].name;
  persist();
};
$("music").onclick = $("play").onclick = sound.toggle;
$("song").onclick = () => $("audioFile").click();
function setSong(file) {
  $("track").textContent = file?.name || "Music box: " + SONGS[Math.max(0, Number($("tune").value))].name;
  $("tune").disabled = !!file;
  $("revert").hidden = !file;
  $("audioFile").value = "";
  sound.setFile(file);
}
$("audioFile").onchange = event => setSong(event.target.files[0]);
$("revert").onclick = () => setSong(null);
for (const input of document.querySelectorAll("#controls input[type=range]")) {
  input.oninput = () => {
    if (input.id === "volume") sound.setVolume(input.valueAsNumber/100);
    else state[input.id] = input.valueAsNumber;
    if (input.id === "count") countGifts();
    if (input.id === "fireworks") $("fireworksShown").value = ["Off", "Few", "Some", "More", "Many"][input.valueAsNumber/25];
    redraw();
    persist();
  };
}
function theme(value) {
  state.theme = $("night").dataset.theme = value;
  for (const button of $("themes").children) button.setAttribute("aria-pressed", button.dataset.color === value);
  redraw();
  persist();
}
for (const button of $("themes").children) button.onclick = () => theme(button.dataset.color);
$("reset").onclick = () => {
  theme("pine");
  state.angle = 0;
  for (const input of document.querySelectorAll("#controls input[type=range]")) {
    input.value = input.defaultValue;
    input.oninput();
  }
  $("tune").value = -1;
  sound.choose(-1);
  setSong(null);
  setWords("");
  persist();
};

// Your tree: its greeting, its settings kept on this device, a link that opens it, a picture of it, and the star.
const RANGES = ["count", "density", "snow", "fireworks", "spin", "zoom", "volume"];
const usual = greetingFor(season());
state.words = "";
let restoring = true;
function myTree() {
  const tree = {theme: state.theme, words: state.words};
  for (const id of RANGES) tree[id] = $(id).valueAsNumber;
  tree.tune = Number($("tune").value);
  return tree;
}
// Any change is kept; a tree opened from someone's link becomes the visitor's own from then on.
function persist() {
  if (restoring) return;
  keep(myTree());
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
}
// A long greeting shrinks to fit the width, and the tree fits itself to the room left under it.
function fitTitle() {
  const h = document.querySelector("#night h1");
  h.style.fontSize = "";
  const room = h.clientWidth * .94;
  if (h.scrollWidth > room) h.style.fontSize = parseFloat(getComputedStyle(h).fontSize) * room / h.scrollWidth + "px";
  redraw.measure();
}
function setWords(words, typing) {
  state.words = clean(words);
  $("words").textContent = state.words || usual;
  if (!typing) $("ownWords").value = state.words;
  fitTitle();
}
// The greeting can be written in Tree settings too, and the tree's title follows each letter.
$("ownWords").placeholder = usual;
$("ownWords").oninput = () => { setWords($("ownWords").value, true); persist(); };
$("ownWords").onkeydown = event => { if (event.key === "Enter") $("ownWords").blur(); };
addEventListener("resize", fitTitle);
document.fonts?.ready.then(fitTitle);
$("words").onkeydown = event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); $("words").click(); } };
$("words").onclick = () => {
  $("greetText").value = state.words;
  $("greetText").placeholder = usual;
  $("greeting-box").showModal();
};
$("greetForm").addEventListener("submit", () => {
  setWords($("greetText").value);
  persist();
});
// Open a tree: this device's own, with a shared link's colors, gifts and greeting over it. A link pasted into this
// tab changes only the address's #, so it is opened the same way.
function openTree(tree) {
  restoring = true;
  if (THEMES.includes(tree.theme)) theme(tree.theme);
  for (const id of RANGES) if (Number.isFinite(tree[id])) { $(id).value = tree[id]; $(id).oninput(); }
  if (Number.isInteger(tree.tune) && tree.tune >= -1 && tree.tune < SONGS.length) { $("tune").value = tree.tune; sound.choose(tree.tune); }
  if ($("revert").hidden) $("track").textContent = "Music box: " + SONGS[Math.max(0, Number($("tune").value))].name;
  setWords(tree.words || "");
  restoring = false;
}
openTree({...saved(), ...fromLink()});
addEventListener("hashchange", () => location.hash && openTree({theme: "pine", count: 6, fireworks: FIREWORKS, ...fromLink()}));

// The tree as a picture: the phone's share sheet takes the file, a laptop downloads it.
async function savePicture() {
  try {
    const blob = await picture($("night"), $("lights"), $("words"));
    const file = new File([blob], "starlight-tree.png", {type: "image/png"});
    if (window.Share?.sys() && navigator.canShare?.({files: [file]})) {
      await navigator.share({files: [file], title: $("words").textContent});
      return;
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = file.name;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    say("Saved starlight-tree.png");
  } catch (e) {
    if (e?.name !== "AbortError") say("The picture couldn’t be made in this browser.");
  }
}
// One Share button: Save picture first, then the link (Copy link and the posts on a laptop, the sheet on a phone).
if (window.Share) {
  const save = {label: "Save picture", run: savePicture,
                icon: '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11m-4-4 4 4 4-4M5 19h14"/></svg>'};
  Share.button($("share"), () => ({url: link(myTree()), title: "Starlight Tree", more: [save],
                                    text: $("words").textContent + ": a Starlight Tree for you"}));
  // In full screen only the tree shows, so the menu goes into it
  $("share").addEventListener("click", () => {
    const pop = document.querySelector(".sh-pop");
    if (document.fullscreenElement && pop) document.fullscreenElement.append(pop);
  });
} else {
  label($("share"), "Save a picture of your tree");
  $("share").onclick = savePicture;
}

$("star").onclick = () => {
  state.wave = performance.now();
  sound.chime();
  redraw();
};

// Keep only a small, re-encoded copy of each photo, without its file metadata.
// If storage is disabled the current tab can still show the visitor's photo.
const photoKey = i => "starlight.photo." + i;
const photos = gifts.map((_,i) => {
  try {
    const src = localStorage.getItem(photoKey(i));
    if (src?.startsWith("data:image/jpeg;base64,")) return src;
  } catch { /* Private storage can be disabled. */ }
  return null;
});
let current = 0;
function showPhoto(message) {
  const pic = $("picture"), photo = photos[current];
  pic.replaceChildren();
  const [, , description, src] = surprises[current], sheet = current - fromGestureTree.length;
  pic.style.backgroundPosition = (sheet%3)*50 + "% " + Math.floor(sheet/3)*100 + "%";
  pic.classList.toggle("sheet", !photo && !src);
  pic.setAttribute("aria-label", photo ? "Your photo" : description);
  if (photo || src) {
    const img = new Image();
    img.alt = "";
    img.src = photo || src;
    pic.append(img);
  }
  $("greeting").textContent = photo ? "Merry Christmas" : surprises[current][1];
  $("photo").textContent = photo ? "Change photo" : "Add my photo";
  $("remove").hidden = !photo;
  $("photoStatus").textContent = message || "Gift " + (current+1) + " of " + giftCount() + " · Photos stay in this browser.";
}
function openGift(i) {
  if (state.scattered) return;
  current = (i+giftCount())%giftCount();
  showPhoto();
  sound.chime();
  if (present.open) return;
  present.showModal();
  // The polaroid rises out of the box it came from (as on the Gesture Tree): start the unwrap there.
  const box = gifts[current].getBoundingClientRect(), print = present.querySelector(".print"), at = print.getBoundingClientRect();
  if (!box.width) return;
  print.style.setProperty("--fx", (box.x + box.width/2 - at.x - at.width/2) + "px");
  print.style.setProperty("--fy", (box.y + box.height/2 - at.y - at.height/2) + "px");
  print.style.animation = "none"; void print.offsetWidth; print.style.animation = "";
}
$("prev").onclick = () => openGift(current-1);
$("next").onclick = () => openGift(current+1);
$("photo").onclick = () => $("photoFile").click();
function savePhoto(i, photo) {
  photos[i] = photo;
  let note;
  try {
    if (photo) localStorage.setItem(photoKey(i),photo);
    else localStorage.removeItem(photoKey(i));
  } catch { note = "This change lasts only until you reload the page."; }
  if (i === current) showPhoto(note);
}
$("remove").onclick = () => savePhoto(current, null);
$("photoFile").onchange = async event => {
  const file = event.target.files[0], i = current;
  if (!file) return;
  event.target.value = "";
  const url = URL.createObjectURL(file);
  try {
    if (!file.type.startsWith("image/") || file.type === "image/svg+xml") throw Error();
    const image = new Image();
    image.src = url;
    await image.decode();
    const c = document.createElement("canvas");
    const scale = Math.min(1, 720/Math.max(image.naturalWidth,image.naturalHeight));
    c.width = Math.max(1, image.naturalWidth*scale);
    c.height = Math.max(1, image.naturalHeight*scale);
    c.getContext("2d").drawImage(image,0,0,c.width,c.height);
    savePhoto(i,c.toDataURL("image/jpeg",.85));
  } catch {
    if (current === i) $("photoStatus").textContent = "That image didn’t open. Try a JPEG or PNG.";
  } finally { URL.revokeObjectURL(url); }
};

// Apply stable poses only. A pinch acts once until the fingers separate.
const pointer = $("pointer");
let pose, since, latched, hovering, hoverStart, usingCamera = false, lastAim, lastAimTime;
function aim(button) {
  if (hovering === button) return;
  hovering?.classList.remove("aim");
  hovering = button;
  button?.classList.add("aim");
  hoverStart = performance.now();
  redraw();
}
// How long a pose must last before it acts, in ms: scatter, gather and pinch wait out a one-frame misread; turning
// and pointing follow the hand at once. The camera answers about 20 times a second (starlight-hands.js).
const HOLD = {palm: 60, fist: 60, pinch: 90};
function gesture(kind, x, y) {
  const now = performance.now();
  if (pose !== kind) {
    pose = kind;
    since = now;
    pointer.hidden = true;
    aim(null);
    state.turn = 0;
    if (!pointers.size) state.hold = false;
  }
  if (now-since < (HOLD[kind] || 0) || $("controls").open || $("intro").open) return;
  const labels = {palm:"Scatter", fist:"Gather", none:"Show a hand", point:"Point", victory:"Turn", pinch:"Pinch"};
  $("pose").textContent = labels[kind];
  if (kind !== "pinch") latched = false;
  if (kind === "pinch" && !latched) {
    latched = true;
    if (present.open) present.close();
    else openGift(now-lastAimTime < 650 ? lastAim : current);
  }
  if (present.open || pointers.size) return;
  if (kind === "palm" || kind === "fist") scatter(kind === "palm");
  if (kind === "victory") {   // the farther from the middle, the faster it turns, drawn smoothly every frame
    state.hold = true;
    const off = x-.5;
    state.turn = Math.abs(off) < .05 ? 0 : (off - Math.sign(off)*.05)*2.9;
    redraw();
  }
  if (kind !== "point" || state.scattered) return;
  state.hold = true;
  const clamp = n => Math.min(.98,Math.max(.02,n));
  const px = clamp((x-.5)*1.45+.5)*stage.clientWidth;
  const py = clamp((y-.38)*1.4+.5)*stage.clientHeight;
  pointer.hidden = false;
  pointer.style.left = px+"px";
  pointer.style.top = py+"px";
  let best, nearest = Infinity;
  for (const gift of gifts) {
    if (gift.hidden) continue;
    const box = gift.getBoundingClientRect();
    const d = Math.hypot(px-box.x-box.width/2, py-box.y-box.height/2);
    if (d < nearest && d < box.width*.88) { nearest = d; best = gift; }
  }
  aim(best);
  if (best) {
    lastAim = gifts.indexOf(best);
    lastAimTime = now;
  }
  const dwell = best ? (now-hoverStart)/600 : 0;
  pointer.style.setProperty("--progress", 100*dwell+"%");
  if (dwell >= 1) {
    openGift(gifts.indexOf(best));
    aim(null);
    pointer.hidden = true;
  }
}

const hands = handControls(document.querySelector("#monitor video"),gesture,(status,message) => {
  usingCamera = status === "loading" || status === "active";
  $("monitor").hidden = !usingCamera;
  $("camera").setAttribute("aria-pressed", usingCamera);
  $("camera").querySelector("span").textContent = usingCamera ? "Stop camera" : "Hand gestures";
  $("pose").textContent = message;
  if (status === "error") say(message);
});
$("camera").onclick = () => usingCamera ? hands.stop() : $("intro").showModal();
$("start").onclick = () => {
  $("intro").close();
  hands.start();
};
function leave() {
  hands.stop();
  sound.pause();
}
window.addEventListener("pagehide",leave);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) leave();
  else redraw();
});
