// The origin is the hinge. x runs along it, y points down, z points out of the card.
// Orthographic projection keeps paper proportions true as the viewer turns the book.
function PaperStage(stage, A, onFold, onGift, onEffect, onFrame) {
  "use strict";
  const canvas = document.createElement("canvas");
  canvas.id = "theatre";
  canvas.tabIndex = 0;
  canvas.setAttribute(
    "aria-label",
    "Christmas card. Enter opens or closes it. Use arrow keys to turn and tilt the card."
  );
  const ctx = canvas.getContext("2d");
  stage.append(canvas);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const pi = Math.PI, rad = pi / 180,
    unit = n => Math.max(0, Math.min(1, n)),
    mix = (a, b, k) => a + (b - a) * k;
  const ease = t => unit(t) ** 2 * (3 - 2 * unit(t));
  const lerp = (v, target, n) => (Math.abs(target - v) < 0.018 ? target : mix(v, target, n));
  const buttons = [...stage.querySelectorAll(".hangers button")];
  const library = document.querySelector("#art-library svg");
  const download = document.getElementById("download");
  const clock = () => performance.now() / 1000;

  let width = 0, height = 0, dpr = 1;
  let topSpace = 0, bottomSpace = 0;
  let design, assets, sceneKey, pending;
  let active = false, visible = true;
  let request, previous = 0, manual = false;
  let amount = 0, direction = 0;
  let light = 0, lightGoal = 1;
  let yaw = -9, goal = -9;
  let pitch = 11, tilt = 11;
  let velocity = 0, angularSpeed = 0;
  let drag, shelf;
  let hit = [], tags = [], stars = [], ornaments = [];
  let burst = [], pulseAt = -100, waveAt = -100, waveIndex = -1;
  let glintTimer;
  const offsets = [0, 0], wobbles = [0, 0];
  const hash = i => Math.abs(Math.sin(i * 16807.316) * 20315.917) % 1;
  const dust = Array.from({ length: 65 }, (_, i) => [hash(i + 9), hash(i + 300), hash(i + 720), hash(i + 80)]);
  const flakes = [];
  // Reuse the soft edge instead of making a gradient for every grain on every frame.
  const powder = document.createElement("canvas");
  powder.width = powder.height = 32;
  haze(powder.getContext("2d"), 16, 16, 16, 16, "#fffdf6");
  const branchTips = A.tiers.map(([tip]) => tip);
  const blushTree = 1;
  // Front dimensions in the 100-unit sticker artwork, measured from its centre.
  // The other presents already have illustrated lids and sides.
  const wrapping = {
    gift:   { half: 39, lid: 44, top: -18, seam:  1, bottom: 45, side: "#a42337", cap: "#ff7474", ribbon: "#fff2ce" },
    parcel: { half: 32, lid: 38, top: -27, seam: -9, bottom: 46, side: "#498672", cap: "#c4edd4", ribbon: "#ef3657" },
    box:    { half: 40, lid: 46, top: -11, seam:  8, bottom: 41, side: "#d4822d", cap: "#ffeab4", ribbon: "#da2040" },
  };
  const stickerShadows = new WeakMap();

  // Decode the SVGs once at print resolution. Inline images keep the canvas
  // exportable without a second network request.
  async function raster(body, box, w, h) {
    const image = new Image();
    // Input may include a partial emoji at the text limit. Replace invalid XML
    // characters before URI encoding, preserving complete Unicode characters.
    const xml = body.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\uD800-\uDFFF\uFFFE\uFFFF]/gu, "\uFFFD");
    // An SVG image can't use the page's fonts: pack in the web lettering it names (card-fonts.js).
    const faces = CardFonts.faces(xml);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="${box}">${faces ? `<style>${faces}</style>` : ""}${xml}</svg>`;
    image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    await image.decode();
    const layer = document.createElement("canvas");
    layer.width = w;
    layer.height = h;
    layer.getContext("2d").drawImage(image, 0, 0, w, h);
    return layer;
  }

  // A cover may use different decorations from the inside. Include only
  // referenced symbols, never every photo in the sticker catalogue.
  function printLayer(svg, box = "0 0 360 480", w = 900, h = 1200) {
    const symbols = new Set();
    for (const [, id] of svg.matchAll(/<use\b[^>]*\bhref=["']#([^"']+)["']/g)) {
      const symbol = library.querySelector("symbol#" + CSS.escape(id));
      if (symbol) symbols.add(symbol);
    }
    const defs = Array.from(symbols, symbol => symbol.outerHTML).join("");
    return raster(`<defs>${defs}</defs>${svg}`, box, w, h);
  }

  async function cutouts(d) {
    const ids = new Set(["heart", "flake", ...d.items.map(([id]) => id)]);
    if (d.items.some(item => item[5]?.trim())) ids.add("gift-tag");
    return Object.fromEntries(await Promise.all(Array.from(ids, async id => {
      const cached = !A.hasLit(id) || d.lights === assets?.lights ? assets?.stickers[id] : null;
      if (cached) return [id, cached];
      const size = Math.max(208, 2 * A.maxSize(id));
      const sprite = await printLayer(`<use href="#${id}"/>`, "0 0 100 100", size, size);
      // Reuse a silhouette for the cast shadow on every turn, at half resolution.
      const shade = document.createElement("canvas");
      shade.width = shade.height = size / 2;
      const c = shade.getContext("2d");
      c.drawImage(sprite, 0, 0, shade.width, shade.height);
      c.globalCompositeOperation = "source-in";
      c.fillStyle = "#4d0d29";
      c.fillRect(0, 0, shade.width, shade.height);
      stickerShadows.set(sprite, shade);
      return [id, sprite];
    })));
  }

  // Curve each paper hem up towards the tips of the branches. At the back
  // of a fold, a small overlap keeps the art continuous as the card turns.
  function hem(k, x) {
    const [, bottom, width] = A.tiers[k];
    const u = (x - 180) / width;
    return bottom - (12 + 3 * k) * (1 - Math.exp(-u * u));
  }

  async function treeLayers(index) {
    if (index === blushTree) return []; // Each pleat is projected directly in render().
    const box = "30 112 300 300";
    if (!CardGallery.treeImage(index)) {
      return Promise.all(branchTips.map(async (_, k) => ({
        art: await raster(A.fir(index, "pine", k), box, 750, 750), top: 112,
      })));
    }
    // The illustrated trees include their trunks. Print once, then cut out
    // compact bands, rather than keeping five copies of the whole tree.
    const tree = await raster(A.fir(index, "pine"), box, 750, 750);
    return A.tiers.map(([, bottom], k) => {
      const top = k ? Math.floor((hem(k - 1, 30) - 5) / 2) * 2 : 112;
      const last = k === A.tiers.length - 1;
      const art = document.createElement("canvas");
      art.width = tree.width;
      art.height = Math.ceil(((last ? 412 : bottom) - top) * 2.5);
      const c = art.getContext("2d");
      c.scale(2.5, 2.5); c.translate(-30, -top);
      c.beginPath();
      for (let x = 30; x <= 330; x += 3) c.lineTo(x, k ? hem(k - 1, x) - 5 : top);
      for (let x = 330; x >= 30; x -= 3) c.lineTo(x, last ? 412 : hem(k, x));
      c.closePath(); c.clip();
      c.drawImage(tree, 30, 112, 300, 300);
      // Shade just the printed surface, leaving holes between needles clear.
      c.globalCompositeOperation = "source-atop";
      function edge(tier, width, color) {
        c.beginPath();
        for (let x = 30; x <= 330; x += 3) c.lineTo(x, hem(tier, x));
        c.lineWidth = width; c.strokeStyle = color; c.stroke();
      }
      if (k) edge(k - 1, 9, "#2f121e36");
      if (!last) edge(k, 2.5, "#fff2bdab");
      return { art, top };
    });
  }

  // Automatic lights and snow affect only the live drawing. Some moveable
  // lights have separate artwork for their on and off states.
  async function prepare(d) {
    await CardFonts.load(CardArt.fonts[d.font][1]);  // measured and packed into the pictures, so loaded first
    const lit = d.lights && d.items.some(([id]) => A.hasLit(id));
    const key = JSON.stringify([d.tree, d.paper, d.scene, d.cover, d.font, d.greeting, d.to, d.from, d.items, lit]);
    if (key === pending) return;
    pending = null;
    if (key === sceneKey) {
      canvas.dataset.ready = "true";
      download.disabled = false;
      return;
    }
    pending = key;
    canvas.dataset.ready = "false";
    download.disabled = true;
    try {
      await A.ready(d);
      if (pending !== key) return;
      const artwork = A.scenes[d.scene][3];
      const evening = A.evenings[d.scene];
      const [front, back, stickers, branches, backdrop, illumination, crystals, flurry] = await Promise.all([
        printLayer(A.cover(d)),
        printLayer(A.paper({ ...d, to: "", from: "" })),
        cutouts(d),
        assets?.tree === d.tree ? assets.branches : treeLayers(d.tree),
        assets?.scene === d.scene ? assets.backdrop : artwork && raster(artwork, "0 0 800 700", 1600, 1400),
        assets?.scene === d.scene ? assets.illumination : evening && raster(evening, "0 0 800 700", 1600, 1400),
        assets?.crystals ?? Promise.all(A.snowCrystals.map(art => raster(art, "-20 -20 40 40", 256, 256))),
        assets?.flurry ?? raster(A.flurry, "0 0 448 448", 896, 896).then(tile => ctx.createPattern(tile, "repeat")),
      ]);
      // A later style choice may have overtaken this decode.
      if (pending !== key) return;
      assets = { front, back, stickers, branches, backdrop, illumination, crystals, flurry, scene: d.scene, tree: d.tree, lights: d.lights };
      sceneKey = key;
      pending = null;
      canvas.dataset.ready = "true";
      download.disabled = false;
      wake();
    } catch {
      if (pending !== key) return;
      pending = null;
      document.getElementById("feedback").textContent = "The paper couldn’t load. Try a different style.";
    }
  }

  function wake() {
    if (active && !request && !document.hidden) request = requestAnimationFrame(frame);
  }

  function resize() {
    if (!active) return;
    const r = stage.getBoundingClientRect();
    width = r.width;
    height = r.height;
    const metrics = getComputedStyle(stage);
    topSpace = parseFloat(metrics.paddingTop);
    bottomSpace = parseFloat(metrics.paddingBottom);
    // Cap the backing buffer regardless of the phone’s pixel density.
    dpr = Math.min(2.5, Math.max(1.35, devicePixelRatio), Math.sqrt(2600000 / Math.max(1, width * height)));
    if (canvas.width !== Math.round(width * dpr)) canvas.width = Math.round(width * dpr);
    if (canvas.height !== Math.round(height * dpr)) canvas.height = Math.round(height * dpr);
    wake();
  }
  new ResizeObserver(resize).observe(stage);

  function shape(c, points, color) {
    c.beginPath();
    points.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
    c.closePath(); c.fillStyle = color; c.fill();
  }

  function dot(c, x, y, r, color) {
    if (r <= 0) return;
    c.fillStyle = color; c.beginPath(); c.arc(x, y, r, 0, 2 * pi); c.fill();
  }

  function haze(c, x, y, rx, ry, color) {
    if (rx < 0.01 || ry < 0.01) return;
    c.save(); c.translate(x, y); c.scale(rx, ry);
    const grad = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    grad.addColorStop(0, color);
    grad.addColorStop(1, color.slice(0, 7) + "00");
    c.fillStyle = grad; c.fillRect(-1, -1, 2, 2); c.restore();
  }

  function sparkle(c, x, y, r, col) {
    c.save(); c.translate(x, y); c.scale(r, r); c.fillStyle = col; c.beginPath(); c.moveTo(0, -1.4);
    c.quadraticCurveTo(0.06, -0.12, 1, 0); c.quadraticCurveTo(0.06, 0.12, 0, 1.4);
    c.quadraticCurveTo(-0.06, 0.12, -1, 0); c.quadraticCurveTo(-0.06, -0.12, 0, -1.4); c.fill();
    c.restore();
  }

  // Each light hangs from the origin in its own local coordinates.
  const pendants = new Map();
  function bulb(c, kind, color, on, odd) {
    if (kind>=9) {
      const key = [kind,color,on,odd].join();
      if (!pendants.has(key)) {
        pendants.set(key,A.pendant(kind,odd,on,color).map(([fill,d])=>[fill,new Path2D(d)]));
      }
      for (const [fill,path] of pendants.get(key)) {
        c.fillStyle = fill;
        c.fill(path);
      }
      return;
    }
    if (kind === 4) {
      const r = odd ? 3.3 : 4.7;
      dot(c, 0.6, 0.9, r + 0.7, "#906039");
      dot(c, 0, 0, r, on ? color : "#f3dbbd");
      dot(c, -r * 0.37, -r * 0.34, r * 0.39, "#ffffff");
      return;
    }
    c.fillStyle = kind >= 3 ? "#bd8435" : "#723827";
    c.fillRect(-2, 0, 4, 5);
    if (kind === 2) {
      sparkle(c, 0, 9, 8, on ? color : "#c98941");
    } else if (kind === 5) {
      for (let i = 0; i < 9; i++) {
        const a = 2 * pi * i / 9;
        dot(c, Math.cos(a) * 4, 9 + Math.sin(a) * 4, 2.8, color);
      }
      dot(c, 0, 9, 5.2, color);
      dot(c, -1.6, 7, 2.7, "#ffffff72");
    } else if (kind === 6) {
      const points = Array.from({ length: 10 }, (_, i) => {
        const a = i * pi / 5, r = i % 2 ? 3.6 : 7.6;
        return [Math.sin(a) * r, 10.5 - Math.cos(a) * r];
      });
      shape(c, points, on ? color : "#e8a63f");
      c.strokeStyle = "#fff5b5"; c.lineWidth = 0.9; c.stroke();
      shape(c, [points[0], points[1], [0, 10.5], points[8]], "#ffffdeac");
    } else if (kind === 7) {
      const tip = odd ? 17 : 23;
      shape(c, [[0, 3], [4.6, 8], [0, tip], [-4.6, 8]], on ? color : "#98cae2");
      shape(c, [[0, 3], [0, tip], [-4.6, 8]], "#f4ffffce");
      shape(c, [[0, 3], [4.6, 8], [0, 10]], "#ffffff");
    } else {
      const ruby = kind === 3;
      c.beginPath(); c.ellipse(0, 9, ruby ? 4.8 : 3.4, ruby ? 6.4 : 5.05, 0, 0, pi * 2);
      c.fillStyle = on ? color : ruby ? "#b21338" : "#a64035"; c.fill(); c.lineWidth = 0.7;
      c.strokeStyle = "#ffffb5"; c.stroke();
      dot(c, -1, 7, ruby ? 1.7 : 1.15, "#ffead2");
    }
  }

  function spray(x, y, count = 22) {
    if (reduced.matches) return;
    const t = clock();
    for (let i = 0; i < count; i++) {
      const a = i * 2.399, r = 90 + hash(i + 57) * 90;
      burst.push([x, y, Math.cos(a) * r, Math.sin(a) * r - 45, t + hash(i + 21) * 0.15]);
    }
    wake();
  }

  function scenery(c, w, h, night, t) {
    const [, a, b] = A.scenes[design.scene];
    const grad = c.createLinearGradient(w * 0.15, 0, w * 0.82, h);
    grad.addColorStop(0, a);
    grad.addColorStop(1, b);
    c.fillStyle = grad; c.fillRect(0, 0, w, h);
    if (assets.backdrop) {
      if (design.scene===6) {
        // Darken the room behind the string, leaving the hanging bulbs lit.
        c.fillStyle = `rgba(87,13,42,${night*.84})`;
        c.fillRect(0, 0, w, h);
      }
      c.drawImage(assets.backdrop, 0, 0, w, h);
      if (assets.illumination) {
        if (night > 0) {
          c.globalAlpha = night;
          c.drawImage(assets.illumination, 0, 0, w, h);
          c.globalAlpha = 1;
        }
      } else {
        // Keep the older shared scenes as they were printed.
        c.fillStyle = `rgba(12,8,40,${night*.22})`;
        c.fillRect(0, 0, w, h);
      }
    } else {
      haze(c, w * 0.8, h * 0.14, w * 0.67, h * 0.64, "#fff4c285");
      haze(c, w * 0.08, h * 0.55, w * 0.7, h * 0.96, "#f5649370");
    }
    if (!assets.backdrop && night > 0.001) {
      c.globalAlpha = night;
      const sky = c.createLinearGradient(0, 0, w * 0.5, h);
      sky.addColorStop(0, "#282140ea");
      sky.addColorStop(0.44, "#752444c9");
      sky.addColorStop(1, "#211c42e8");
      c.fillStyle = sky; c.fillRect(0, 0, w, h);
      haze(c, w * 0.5, h * 0.36, w * 0.5, h * 0.61, "#e6747c73");
      haze(c, w * 0.8, h * 0.8, w * 0.45, h * 0.62, "#a96f9752");
      c.globalAlpha = 1;
    }
    for (let i = 0; i < 53; i++) {
      const [x, y, u, v] = dust[i];
      const px = x * w + Math.sin(t * 0.46 + u * 12) * 2 - yaw * (i % 3) * 0.07;
      const py = y * h + Math.cos(t * 0.33 + u * 6) * 4;
      c.globalAlpha = 0.56 + Math.sin(u * 52 + t * 1.2) * 0.28;
      if (i % 5 === 0) sparkle(c, px, py, 3 + v * 6, "#fffae1");
      else dot(c, px, py, 0.6 + v * 1.25, "#fff1e0");
    }
    c.globalAlpha = 1;
  }

  // As the card unfolds, let snow drift into view behind the cut paper.
  function snowfall(c, w, h, t) {
    const size = A.snowSizes[design.snowSize], scale = Math.min(1, w * 0.0018);
    const density = A.snowAmounts[design.snowAmount ?? 0], storm = density > 1;
    const count = Math.round(Math.max(37, Math.min(83, w / 13)) * density);
    while (flakes.length < count) flakes.push(A.snowflake(flakes.length));
    const fade = ease((amount - 0.45) / 0.55);
    const wind = storm ? Math.min(h * 0.1, w * 0.09) : 0;
    const powderWind = storm ? Math.min(h * 0.22, w * 0.24) : 0;
    c.save();
    if (storm) {
      // Match the two wind speeds in the editor. One repeating print per layer.
      const gust = -Math.cos(pi * t / 2.4);
      c.globalAlpha = fade * (0.735 + 0.215 * gust);
      for (const [tile, period] of [[448, 4.5], [644, 3.1]]) {
        const offset = tile * (t / period % 1);
        assets.flurry.setTransform(new DOMMatrix().translate(offset + 36 * gust, offset).scale(tile / 896));
        c.fillStyle = assets.flurry;
        c.fillRect(0, 0, w, h);
      }
      t /= 0.34;
    }
    c.imageSmoothingQuality = "medium";
    const crystalSize = size * Math.max(0.68, scale), grainSize = Math.min(1.85, Math.sqrt(size));
    for (let i = 0; i < count; i++) {
      const f = flakes[i], age = t + f.y * f.fall;
      const sway = Math.cos(2 * pi * age / f.sway), progress = (age / f.fall) % 1;
      const r = f.width * (f.crystal >= 0 ? crystalSize : grainSize) / 2;
      const dx = f.crystal < 0 ? 2 * powderWind * (f.x + progress - 1) : wind * (2 * progress - 1);
      const x = f.x * w + dx - f.drift * scale * sway;
      const y = (h + 2 * r) * progress - r;
      c.globalAlpha = fade * f.opacity * (0.85 - 0.15 * sway);
      if (f.crystal < 0) c.drawImage(powder, x - r, y - r, 2 * r, 2 * r);
      else {
        c.save(); c.translate(x, y); c.rotate(2 * pi * age / f.spin);
        c.drawImage(assets.crystals[f.crystal], -r, -r, 2 * r, 2 * r);
        c.restore();
      }
    }
    c.restore();
  }

  function render(c, w, h, t, save = false) {
    if (!assets || pending || w <= 0 || h <= 0) return;
    const d = design;
    const pleated = d.tree === blushTree;
    const [, paper, base, , foil] = A.papers[d.paper];
    const flip = (amount * pi) / 2;
    const ry = yaw * rad, rx = mix(2.5, pitch, amount) * rad;
    const ca = Math.cos(ry), sa = Math.sin(ry), cp = Math.cos(rx), sp = Math.sin(rx);
    const cf = Math.cos(flip), sf = Math.sin(flip);
    const Z = 482 * sf;
    const night = ease(light) * ease((amount - 0.37) / 0.54);
    scenery(c, w, h, night, t);
    if (d.snow && amount > 0.45) snowfall(c, w, h, t);
    // Fit the projected back and folding cover at every angle. Match the dock
    // and charm margins in CSS. A printed picture needs only the signature.
    const xspan = 360 * ca + Z * Math.abs(sa), yspan = 480 * cp + sp * (Z * ca + 360 * Math.abs(sa));
    const signatures = save
      ? [d.to.trim() ? "To " + d.to.trim() : "", d.from.trim() ? "From " + d.from.trim() : ""].filter(Boolean)
      : [];
    const room = save
      ? (signatures.length ? 112 : 56) * amount
      : bottomSpace + amount * Math.max(68, Math.min(86, h * 0.125));
    const top = save ? 0 : topSpace;
    const s = Math.max(
      0.08,
      Math.min((w - Math.min(48, w * 0.09)) / xspan, (h - room - top - (save ? 100 : 18)) / yspan, save ? 2.55 : 1.68)
    );
    const ox = w / 2 - Z * sa * s * 0.5;
    const oy = (h - room + top) / 2 + (480 * cp - Z * ca * sp) * s * 0.5;
    const point = (x, y, z) => [ox + s * (x * ca + z * sa), oy + s * (y * cp + sp * (z * ca - x * sa))];
    const u = [s * ca, -s * sa * sp], v = [0, s * cp], f = [s * sa, s * ca * sp];
    const floor = [f[0] * sf, f[1] * sf - v[1] * cf];
    if (!save) {
      shelf = { left: point(-160, 0, 255), right: point(160, 0, 255), tip: point(0, 0, 476), scale: s };
      hit = [];
      tags = [];
      stars = [];
      ornaments = [];
    }
    const nightBack = night * 0.14;
    // Project a vertical cutout by default. Pass another pair of axes for
    // the folding cover, shelf and contact shadows.
    function plane(x, y, z, vertical = v, horizontal = u) {
      c.save(); c.translate(...point(x, y, z));
      c.transform(horizontal[0], horizontal[1], vertical[0], vertical[1], 0, 0);
    }

    function glow(x, y, z, size, opacity, col = "#ffb546") {
      if (opacity <= 0.001) return;
      const p = point(x, y, z);
      c.save(); c.globalAlpha = Math.min(1, opacity); c.globalCompositeOperation = "screen";
      haze(c, ...p, size * s, size * s, col);
      c.restore();
    }

    function page(edge, fill) {
      c.beginPath(); c.moveTo(-180, 0); c.lineTo(-180, -300); c.arc(0, -300, 180, pi, pi * 2);
      c.lineTo(180, 0); c.closePath();
      if (fill) {
        c.fillStyle = fill; c.fill();
      }
      if (edge) {
        c.strokeStyle = edge; c.lineWidth = 1.7; c.stroke();
      }
    }

    // Draw back to front. When the cover passes edge-on, it becomes the floor.
    const floating = point(0, 10, Z * 0.57);
    haze(c, ...floating, Math.max(75, xspan * s * 0.6), 32 * s, "#41182a65");
    // A sandwich of coloured stock, exposed at the edges when seen from the side.
    for (let i = 5; i >= 1; i -= 1) {
      plane(0, 0, -i);
      page(null, i === 3 ? "#ffdaa5" : "#63203d");
      c.restore();
    }
    plane(0, 0, 0);
    c.drawImage(assets.back, -180, -480, 360, 480);
    page("rgba(255,216,143,.72)");
    c.clip(); c.globalAlpha = nightBack; c.fillStyle = "#230c2d"; c.fillRect(-181, -480, 362, 481);
    c.globalAlpha = 1;
    // Cast the tree silhouette onto the back, with darkness at the hinge.
    const lamp = ease((amount - 0.36) / 0.58);
    const across = c.createLinearGradient(-180, -420, 180, -70);
    across.addColorStop(0, "#ffdf9e51");
    across.addColorStop(0.44 + sa * 0.18, "#ffa87508");
    across.addColorStop(1, "#2206278c");
    c.fillStyle = across; c.fillRect(-180, -480, 360, 480);
    if (pleated && lamp > 0) {
      c.save();
      c.translate(45 - 34 * sa, 54);
      c.scale(lamp, lamp);
      c.beginPath();
      for (const [tip, bottom, w] of A.tiers) {
        const y = (bottom - 408) * 1.24;
        c.moveTo(0, (tip - 408) * 1.24);
        c.quadraticCurveTo(w * 0.24, y - 40, w, y - 19);
        c.quadraticCurveTo(0, y + 21, -w, y - 19);
        c.quadraticCurveTo(-w * 0.24, y - 40, 0, (tip - 408) * 1.24);
      }
      c.shadowColor = "#26051d86"; c.shadowBlur = 15 * s;
      c.fillStyle = "#2109213d"; c.fill();
      c.restore();
    }
    haze(c, 12, -85, 173, 140, "#3c091d5e");
    const shade = c.createLinearGradient(0, -146, 0, 0);
    shade.addColorStop(0, "#22051500");
    shade.addColorStop(1, "#24031969");
    c.fillStyle = shade; c.fillRect(-181, -146, 362, 147); c.restore();
    const face = cf * cp * ca - sf * sp;
    // The outside becomes the underside. The forward edge and the two cords share the same vertices.
    function flap() {
      for (let i = 0; i < 4; i++) {
        const outer = face >= 0;
        const thick = outer ? i : 3 - i;
        plane(0, thick * sf, thick * cf + 1, [-floor[0], -floor[1]]);
        if (i !== 3) page(null, thick === 2 ? "#ffdfa1" : "#922f41");
        else if (outer) {
          c.drawImage(assets.front, -180, -480, 360, 480);
          const sheen = c.createLinearGradient(-160, -480, 175, -50);
          sheen.addColorStop(0, "#fff2b026");
          sheen.addColorStop(1, "#723c1808");
          page(null, sheen);
        } else {
          const tint = c.createLinearGradient(0, 0, 0, -480);
          tint.addColorStop(0, base);
          tint.addColorStop(0.8, paper);
          tint.addColorStop(1, base);
          page(foil, tint);
          c.save(); c.scale(0.94, 0.97);
          page(foil);
          c.restore();
          page();
          c.clip();
          haze(c, 0, -146, 208, 228, "#34081b95");
          for (let j = 0; j < 65; j++) {
            const [x, y, z] = dust[j];
            c.globalAlpha = 0.35;
            dot(c, 320 * (x - 0.5), -465 * y, 1.5 + z * 2, foil);
          }
          c.globalAlpha = 1;
          for (const sign of [-1, 1]) {
            c.save();
            c.translate(sign * 105, -315);
            c.rotate(sign * 0.24);
            c.strokeStyle = foil; c.lineWidth = 2;
            for (let i = 0; i < 6; i++) {
              c.rotate(pi / 3);
              c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 32);
              c.moveTo(-9, 24); c.lineTo(0, 15); c.lineTo(9, 24); c.stroke();
              dot(c, 0, 35, 2.4, foil);
            }
            c.restore();
          }
          haze(c, -100 - sa * 100, -334, 175, 166, "#ffd29b57");
        }
        c.restore();
      }
    }
    if (face < 0) flap();

    function shadow(x, z, w, h = 25) {
      plane(x, -1, z, f);
      haze(c, 0, 0, w, h, "#240712ab");
      c.restore();
    }

    function ornament(id, x, y, z, size, rot, axis = u) {
      const sprite = assets.stickers[id];
      for (const j of [2, 0]) {
        plane(x, y, z - j, v, axis);
        c.rotate(rad * rot);
        if (j) {
          c.globalAlpha = 0.39; c.translate(2, 3.3);
        }
        c.drawImage(j ? stickerShadows.get(sprite) : sprite, -size / 2, -size / 2, size, size); c.restore();
      }
    }
    if (amount > 0) {
      // Parallel folds extend from the spine. The shelves and the nearer gift cutouts travel farther.
      const lift = ease((amount - 0.08) / 0.88);
      const bottom = branchTips.length - 1;
      const depth = k => (108 + (bottom - k) * 8) * lift;
      const rise = -15 * Math.sin(pi * lift);
      const stretch = 1.24;
      const illustrated = Boolean(CardGallery.treeImage(d.tree));
      const branchY = y => (y - (illustrated ? 412 : 408)) * stretch + rise;

      // Radial accordion folds, each with an actual peak and valley in depth.
      // The two curved seams of neighbouring panels share every control point.
      function blush(k, spread) {
        const [tip, end, width] = A.tiers[k];
        const n = 12 + 4 * k, z = depth(k);
        const hinge = branchY(tip);
        const apex = point(0, hinge, z - 2);
        const height = (end - tip) * stretch * (0.62 + spread * 0.38);
        const edge = Array.from({ length: n + 1 }, (_, i) => {
          const r = 2 * i / n - 1;
          const rib = i % 2 ? 1 : -1;
          const x = r * width * (0.88 + 0.12 * spread);
          const y = hinge + height - (11 + k * 3) * r * r - rib * 1.6;
          const relief = z + lift * (9 - 13 * r * r + rib * 4.3);
          const bend = point(x * 0.27, hinge + height * 0.72 - r * r * 7, mix(z, relief, 0.57));
          return { bend, p: point(x, y, relief), lip: point(x, y + 3.2, relief - 2) };
        });
        c.save();
        // Recessed edge, dark core and shadow between adjacent layers.
        c.beginPath(); c.moveTo(...apex);
        c.quadraticCurveTo(...edge[0].bend, ...edge[0].lip);
        for (const e of edge) c.lineTo(...e.lip);
        c.quadraticCurveTo(...edge[n].bend, ...apex);
        c.closePath();
        c.shadowColor = "#43051c9c"; c.shadowBlur = 6 * s;
        c.shadowOffsetX = (3 - sa * 6) * s; c.shadowOffsetY = 7 * s;
        c.fillStyle = "#af415e"; c.fill();
        c.restore();

        // Alternate lit and shaded faces. A sweep travels across the fan as it turns.
        for (let j = 0; j < n; j++) {
          const i = sa > 0 ? j : n - 1 - j;
          const a = edge[i], b = edge[i + 1];
          const r = (2 * i + 1) / n - 1;
          const bright = i % 2 === 0;
          const gleam = Math.exp(-((r + 0.32 + sa * 0.74) ** 2) * 4);
          const tone = Math.round(16 * gleam - r * 6 - (bright ? 0 : 20));
          const color = (red, green, blue) => `rgb(${red + tone},${green + tone * 1.7},${blue + tone * 1.5})`;
          const wash = c.createLinearGradient(...apex, ...a.p);
          wash.addColorStop(0, k ? "#ac355c" : "#fff2d0");
          wash.addColorStop(0.4, color(214, 85, 116));
          wash.addColorStop(0.75, color(252, 152, 168));
          wash.addColorStop(1, color(255, 196, 185));
          c.beginPath(); c.moveTo(...apex);
          c.quadraticCurveTo(...a.bend, ...a.p);
          c.lineTo(...b.p); c.quadraticCurveTo(...b.bend, ...apex);
          c.fillStyle = wash; c.fill();
          c.strokeStyle = wash; c.lineWidth = 0.85; c.stroke();
          c.beginPath(); c.moveTo(...apex); c.quadraticCurveTo(...a.bend, ...a.p);
          c.strokeStyle = bright ? "#91283f32" : "#fff3da94";
          c.lineWidth = 0.8 * s; c.stroke();
          if (!bright) dot(c, a.p[0], a.p[1] - 4 * s, 1.45 * s, "#fffadf");
        }
        c.beginPath(); c.moveTo(...apex);
        c.quadraticCurveTo(...edge[0].bend, ...edge[0].p);
        for (const e of edge) c.lineTo(...e.p);
        c.quadraticCurveTo(...edge[n].bend, ...apex);
        c.strokeStyle = "#fff0c9"; c.lineWidth = 1.55 * s; c.stroke();
      }
      // These cuts follow the overlapping hems of the five tiers.
      const topLayer = (x, y) => {
        if (!illustrated) return y < 195 ? 0 : y < 239 ? 1 : y < 282 ? 2 : y < 326 ? 3 : bottom;
        for (let k = 0; k < bottom; k++) if (y < hem(k, x)) return k;
        return bottom;
      };
      if (face < 0) {
        shadow(0, depth(bottom), 144, 82);
        // Each support is a single strip, scored in the middle. Shade the
        // two halves towards the spine and catch the light on the upper edge.
        const length = depth(bottom), bend = Math.sqrt(110 ** 2 - length ** 2) / 2;
        for (const x of sa > 0 ? [14, -14] : [-14, 14]) {
          const tab = (xa, za, xb, zb, color) => {
            const a = point(xa, -64, za), b = point(xb, -64, zb);
            shape(c, [a, b, point(xb, -27, zb), point(xa, -27, za)], color);
            const cast = c.createLinearGradient(...a, ...b);
            cast.addColorStop(0, "#371026aa");
            cast.addColorStop(1, "#37102654");
            c.fillStyle = cast; c.fill();
            c.beginPath(); c.moveTo(...a); c.lineTo(...b);
            c.strokeStyle = "#ffebbb8f"; c.lineWidth = 1.4 * s; c.stroke();
          };
          tab(x, 0, x + bend, length / 2, base);
          tab(x + bend, length / 2, x, length, paper);
        }
      }
      if (!illustrated) {
        plane(0, rise, depth(bottom));
        c.fillStyle = "#864327"; c.fillRect(-10, -55, 20, 55); c.fillStyle = "#e0a666";
        c.fillRect(-9, -55, 4, 55); c.restore();
      }
      for (let k = bottom; k >= 0; k--) {
        const hinge = branchY(branchTips[k]);
        const spread = ease((amount - 0.18 - (bottom - k) * 0.053) / 0.56);
        if (pleated) {
          blush(k, spread);
          continue;
        }
        const z = depth(k);
        plane(0, hinge, z);
        c.scale(0.88 + 0.12 * spread, stretch * (0.62 + spread * 0.38));
        const { art, top } = assets.branches[k];
        c.translate(0, top - branchTips[k]);
        if (!illustrated) {
          c.shadowColor = "#400d24a8"; c.shadowOffsetY = 5 * s; c.shadowBlur = 6 * s;
        }
        c.drawImage(art, -150, 0, 300, art.height / 2.5); c.restore();
      }
      const sparkleAt = a => ease((light * 1.3 - 0.3 * a) / 0.86) * ease((amount - 0.44) / 0.56);

      // Curve the string between tiers, then project each bulb onto it.
      const colors = A.garlands[d.garland].slice(1);
      if (d.garland !== 8) A.strands(d.tree,true).forEach(([y, width, dy], k) => {
        // The strand ends attach to the paper, with a small bow out at the centre.
        const p = b => point(width * b, branchY(y - dy * b * b),
          depth(k * 2) + (pleated ? 17 : 8) * (1 - b * b) * lift);
        c.beginPath();
        for (let j = 0; j <= 28; j++) {
          const q = p(j / 14 - 1);
          j ? c.lineTo(...q) : c.moveTo(...q);
        }
        c.lineWidth = 2.7 * s; c.strokeStyle = "#6c3d2e"; c.stroke(); c.lineWidth = 1.25 * s;
        c.strokeStyle = "#fdd18b"; c.stroke();
        for (const sign of [-1, 1]) {
          dot(c, ...p(sign), 3.1 * s, "#bd6c28");
          dot(c, ...p(sign), 2.1 * s, "#fff0ac");
        }
        const n = A.bulbCount(d.garland,k);
        for (let i = 0; i < n; i++) {
          const b = ((i + 0.5) * 2) / n - 1;
          const [x1, y1] = p(b), on = sparkleAt((2 - k + i / n) / 3);
          c.save(); c.translate(x1, y1); c.scale(s * Math.min(1, ca * 1.25), s);
          c.rotate(b * (d.garland >= 6 ? 0.12 : 0.4));
          const col = colors[i % colors.length];
          const flash = Math.max(0, 1 - Math.abs((t - pulseAt) * 2.5 - (k + i / n)) / 0.55);
          const intensity = on * (0.82 + 0.17 * Math.sin(i * 1.69 + k + t * 2.25)) + flash * 0.9;
          bulb(c, d.garland, col, on > 0.4, i % 2);
          if (intensity > 0.01) {
            const pearl = d.garland === 4;
            const size = (pearl ? 10 : 21) + flash * 23;
            const tint = d.garland === 1 || d.garland >= 3 ? col : "#ff9c40";
            c.globalCompositeOperation = "screen";
            c.globalAlpha = unit(intensity) * (d.garland >= 9 ? 0.42 : d.garland >= 3 ? 0.64 : 1);
            haze(c, 0, pearl ? 0 : 9, size, size, tint);
            if (!pearl) haze(c, 0, 9, 10, 10, col);
          }
          c.restore();
        }
      });

      // Project the tap targets from the same points as the artwork.
      const gifts = [];
      function noteTag(index, x, y, z, size) {
        if (save || amount < 0.92 || !d.items[index][5]?.trim()) return;
        const width = Math.max(16, size * s * 0.46);
        const [cx, cy] = point(x, y, z);
        tags.push([cx + size * s * 0.25, cy - size * s * 0.28, width / 2, index]);
      }
      d.items.forEach(([id, x, y, size, rotation], i) => {
        if (A.isGift(id) && y > 360) {
          gifts.push([id, x - 180, size, rotation, i]);
          return;
        }
        const standing = y > 96 && Math.abs(x - 180) < Math.max(40, (y - 78) * 0.55 + 14);
        const star = A.isStar(id), strand = A.isStrand(id);
        const offset = star ? 2 : pleated ? 18 - Math.min(13, Math.abs(x - 180) * 0.16) : 10;
        const z = standing && y < 408 ? depth(topLayer(x, y)) + offset * lift : 2;
        const dy = standing && y < 408 ? branchY(y) : y - 480;
        const px = (x - 180) * (standing && pleated ? 0.94 : 1);
        const gleam = sparkleAt(1) * (0.85 + 0.15 * Math.sin(t * 2));
        const age = i === waveIndex ? t - waveAt : 8;
        const ripple = age >= 0 && age < 2 ? Math.exp(-age * 3.5) * Math.sin(age * 18) : 0;
        const swing =
          standing && !star
            ? Math.sin(i * 6 + t * 2) * Math.min(11, Math.abs(angularSpeed) * 0.032 + Math.sin(pi * lift) * 8)
            : 0;
        const angle = rotation + (swing + 32 * ripple) * (strand ? 0.25 : 1);
        const scale = size * (1.02 + ripple * (strand ? 0.06 : 0.24));
        if (!save && !star) {
          // A long string should not intercept taps well above or below it.
          // Project the pointer back onto the paper and undo the sticker spin.
          const within = strand ? (dx, dy) => {
            const a = angle * rad, x = dx / u[0], y = (dy - x * u[1]) / v[1];
            return Math.abs(x * Math.cos(a) + y * Math.sin(a)) <= scale * 0.52 &&
              Math.abs(y * Math.cos(a) - x * Math.sin(a)) <= Math.max(14 / s, scale * 0.16);
          } : null;
          ornaments.push([...point(px, dy, z), Math.max(14, size * s * 0.55), i, id, within]);
        }
        if (star) glow(px, dy, z, 69, gleam);
        ornament(id, px, dy, z, scale, angle);
        noteTag(i, px, dy, z, scale);
        if (star) {
          if (!save) stars.push(point(px, dy, z));
          glow(px, dy, z, 28, gleam * 0.82, "#ffdb81");
          if (gleam > 0.65) sparkle(c, ...point(px + 9, dy - 14, z), s * (3 + 3 * gleam), "#fffbe0");
          if (!save && glintTimer && reduced.matches) {
            glow(px, dy, z, 92, 0.85, "#ffcb59");
            const [a, b] = point(px, dy, z), r = Math.max(20, size * 0.65) * s;
            sparkle(c, a - r, b - r * 0.36, 9 * s, "#fffbe0");
            sparkle(c, a + r * 0.72, b - r * 0.8, 13 * s, "#ffffff");
            sparkle(c, a + r, b + r * 0.48, 7 * s, "#fffbe0");
          }
        }
      });
      // Extend the classic gift fronts into boxes. Rotate their lids and
      // sides around the same anchor as the matching printed face.
      function wrapGift(style, x, y, z, size, rot) {
        const { half, lid, top, seam, bottom, side, cap, ribbon } = style;
        const cs = Math.cos(rot * rad), sn = Math.sin(rot * rad), dir = sa > 0 ? -1 : 1;
        const corner = (a, b, r) => point(
          x + size * (a * cs - b * sn) / 100,
          y + size * (a * sn + b * cs) / 100,
          z - size * r * 0.48 * lift
        );
        const panel = (w, a, b, start, end, col) => shape(c, [
          corner(dir * w, a, start), corner(dir * w, a, end),
          corner(dir * w, b, end), corner(dir * w, b, start),
        ], col);
        const lidTop = (a, b, start, end, col) => shape(c, [
          corner(a, top, start), corner(b, top, start), corner(b, top, end), corner(a, top, end),
        ], col);
        panel(half, seam - 1, bottom, 0, 1, side);
        panel(half, seam, bottom, 0.34, 0.62, ribbon);
        panel(lid, top, seam, 0, 1, side);
        panel(lid, top, seam, 0, 1, "#fff1cc41");
        panel(lid, top, seam, 0.34, 0.62, ribbon);
        lidTop(-lid, lid, 0, 1, cap);
        lidTop(-9, 9, 0, 1, ribbon);
        lidTop(-lid, lid, 0.34, 0.62, ribbon);
      }

      // Give the painted presents a slight turn so their original ribbons
      // and lids stay visible when the viewer looks along the fold.
      const painted = [s * Math.cos(ry * 0.75), -s * Math.sin(ry * 0.75) * sp];
      const gap = Math.min(25, 163 / Math.max(1, gifts.length - 1));
      gifts
        .sort((a, b) => a[2] - b[2])
        .reverse()
        .forEach(([id, x, size, rot, index], j) => {
          const z = (195 + j * gap) * lift, y = rise - size * 0.5;
          if (face < 0) {
            shadow(x, z - 12, size * 0.98, 44);
            shadow(x, z - 6, size * 0.62, 23);
          }
          if (wrapping[id]) wrapGift(wrapping[id], x, y, z, size, rot);
          ornament(id, x, y, z + 1, size, rot, wrapping[id] ? u : painted);
          noteTag(index, x, y, z, size);
          if (!save) hit.push([...point(x, y, z), Math.max(size * s * 0.66, 19), index]);
        });
      // Keep the little envelopes visible and tappable even when boxes overlap.
      if (!save) for (const [x, y, r] of tags) {
        c.drawImage(assets.stickers["gift-tag"], x - r, y - r, 2 * r, 2 * r);
      }
    }

    if (face >= 0) flap();
    if (!save) buttons.forEach(el => (el.style.visibility = amount > 0.92 ? "visible" : "hidden"));
    if (amount > 0.92) {
      buttons.forEach((el, i) => {
        const [x, y] = point((i ? 1 : -1) * 115, -438 * cf, 438 * sf);
        const a = (t - wobbles[i]) * 8;
        const swing = wobbles[i] && a < 20 && !reduced.matches ? Math.sin(a) * 20 * Math.exp(-a * 0.25) : 0;
        const separation = Math.max(0, 32 - 115 * ca * s);
        const px = Math.max(27, Math.min(w - 27, x + swing + (i ? separation : -separation)));
        const py = Math.min(h - (save ? 0 : bottomSpace) - 14, y + Math.min(51, Math.max(40, h * 0.068)) + offsets[i]);
        if (!save) {
          c.strokeStyle = "#ac7739"; c.lineWidth = 1.4; c.beginPath(); c.moveTo(x, y - 2);
          c.lineTo(px, py); c.stroke();
          dot(c, x, y, 3, foil);
          el.style.left = px + "px";
          el.style.top = py + "px";
        } else {
          const bx = x + (i ? separation : -separation);
          c.strokeStyle = "#c9934b"; c.lineWidth = 1.7; c.beginPath(); c.moveTo(x, y);
          c.lineTo(bx, y + 45); c.stroke();
          dot(c, x, y, 3.5, foil);
          c.drawImage(assets.stickers[i ? "heart" : "flake"], bx - 20, y + 23, 40, 40);
        }
      });
    }

    if (save && amount > 0.68 && signatures.length) {
      c.save(); c.font = "italic bold 26px Georgia,serif"; c.textAlign = "center";
      c.textBaseline = "middle";
      const dark = night > 0.5 || A.darkScene(design.scene);
      c.fillStyle = dark ? "#fff4db" : "#78112e";
      c.shadowColor = dark ? "#20091e" : "#fff3d6"; c.shadowBlur = 8;
      const text = signatures.join("   ·   ");
      const split = c.measureText(text).width > w - 90;
      const lines = split ? signatures : [text];
      const y = Math.min(h - 49, (h - room + yspan * s) / 2 + 108);
      lines.forEach((line, i) => c.fillText(line, w / 2, y + (i - (lines.length - 1) / 2) * 30, w - 58));
      c.restore();
    }
    if (!save) {
      burst = burst.filter(([x, y, vx, vy, start]) => {
        const age = t - start;
        if (age > 0 && age < 1) {
          c.globalAlpha = 1 - age;
          sparkle(c, x + age * vx, y + age * vy + 110 * age * age, 3 + (1 - age) * 3, vx > 0 ? "#ffe99b" : "#fff2e6");
        }
        return age < 1;
      });
      c.globalAlpha = 1;
    }
  }

  function frame(now) {
    request = 0;
    if (!active || !assets || !width || !height || canvas.dataset.ready !== "true") return;
    // Animate ambient sparkle at 30 fps. Keep full speed while manipulating the card.
    const idle =
      !manual &&
      !drag &&
      !velocity &&
      !burst.length &&
      lightGoal === light &&
      direction === amount &&
      yaw === goal &&
      pitch === tilt;
    if (idle && !reduced.matches && now - previous < 32 && visible) {
      wake();
      return;
    }
    const dt = Math.min(0.05, (now - previous) / 1000);
    previous = now;
    if (!drag && velocity !== 0) {
      goal = Math.min(72, Math.max(-72, goal + velocity * dt));
      velocity *= Math.exp(-dt * 9);
      if (Math.abs(velocity) < 1) velocity = 0;
    }
    const calm = reduced.matches;
    if (calm || manual) amount = direction;
    else {
      const step = (Math.sin(amount * pi) * 0.95 + 0.51) * dt;
      amount = Math.abs(direction - amount) <= step ? direction : unit(amount + Math.sign(direction - amount) * step);
    }
    const last = yaw;
    light = calm ? lightGoal : unit(light + (lightGoal ? 1 : -1) * dt * 1.55);
    yaw = lerp(yaw, goal, calm ? 1 : 1 - Math.exp(-dt * (drag ? 38 : 9)));
    angularSpeed = calm ? 0 : mix(angularSpeed, (yaw - last) / Math.max(0.005, dt), 1 - Math.exp(-dt * 7));
    pitch = lerp(pitch, tilt, calm ? 1 : 1 - Math.exp(-dt * (drag ? 36 : 11)));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    render(ctx, width, height, calm ? 0 : now / 1000);
    if (Number(canvas.dataset.angle) !== Math.round(yaw)) canvas.dataset.angle = Math.round(yaw);
    const state = amount === 1 ? "yes" : amount === 0 ? "no" : "moving";
    if (canvas.dataset.open !== state) canvas.dataset.open = state;
    onFrame(amount, yaw);
    manual = false;
    const moving = direction !== amount || yaw !== goal || pitch !== tilt || lightGoal !== light;
    if ((!calm && visible) || moving) wake();
  }
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    if (visible) wake();
  }).observe(canvas);
  document.addEventListener("visibilitychange", wake);
  reduced.addEventListener("change", wake);

  function view(x, y = pitch) {
    goal = Math.max(-72, Math.min(72, x));
    tilt = Math.min(29, Math.max(5, y));
    velocity = 0;
    wake();
  }

  function update(d, enabled) {
    const starting = enabled && !active;
    active = enabled;
    if (!active) {
      drag = null;
      velocity = 0;
      return;
    }
    if (starting) resize();
    design = structuredClone(d);
    lightGoal = d.lights ? 1 : 0;
    prepare(design);
    wake();
  }

  function foldTo(k, now = false) {
    direction = unit(k);
    manual = now;
    if (now) amount = direction;
    wake();
  }

  function local(e) {
    const rect = canvas.getBoundingClientRect();
    return [e.clientX - rect.left, e.clientY - rect.top];
  }

  function flare([x, y] = stars[0] || [width / 2, height * 0.35]) {
    if (reduced.matches) {
      // A single, still highlight confirms the tap without a moving burst.
      clearTimeout(glintTimer);
      glintTimer = setTimeout(() => {
        glintTimer = null;
        wake();
      }, 800);
    } else pulseAt = clock();
    spray(x, y, 40);
    onEffect("star");
    wake();
  }
  const touches = (arr, x, y) => arr.find(([a, b, r, , , within]) =>
    within ? within(x - a, y - b) : Math.hypot(x - a, y - b) <= r
  );

  function onLip(x, y) {
    if (!shelf || amount < 0.88) return false;
    const { left, right, tip, scale } = shelf;
    return (
      Math.hypot(x - tip[0], y - tip[1]) < Math.max(35, 132 * scale) &&
      y > Math.min(left[1], right[1], tip[1] - 22) &&
      y <= tip[1] + 23
    );
  }
  // A touch produces a click after pointerup. Opening the letter any earlier
  // can deliver that same click to the previous/next button in the new dialog.
  let tappedGift;
  canvas.onclick = () => {
    if (active && tappedGift) onGift(...tappedGift);
    tappedGift = null;
  };
  canvas.onpointerdown = e => {
    if (!active || drag || !e.isPrimary || e.button !== 0 || !shelf) return;
    tappedGift = null;
    const [x, y] = local(e);
    canvas.classList.add("pointer-used");
    canvas.focus({ preventScroll: true });
    canvas.setPointerCapture(e.pointerId);
    drag = {
      id: e.pointerId,
      x,
      y,
      at: amount,
      angle: yaw,
      tilt: pitch,
      last: x,
      time: performance.now(),
      speed: 0,
      mode: "",
      lip: onLip(x, y) && !touches(hit, x, y),
      startTime: performance.now(),
    };
    velocity = 0;
  };
  canvas.onpointermove = e => {
    if (!e.isPrimary || (drag && drag.id !== e.pointerId)) return;
    const [x, y] = local(e);
    if (!drag) {
      const meets =
        amount > 0.92 &&
        (touches(hit, x, y) || touches(ornaments, x, y) || stars.some(([a, b]) => Math.hypot(x - a, y - b) < 26));
      canvas.style.cursor = meets ? "pointer" : amount < 0.8 || onLip(x, y) ? "ns-resize" : "grab";
      return;
    }
    const dx = x - drag.x, dy = y - drag.y;
    if (!drag.mode && Math.hypot(dx, dy) < 5) return;
    // Decide on the first purposeful movement so a tilt cannot switch into a fold.
    if (!drag.mode) {
      drag.mode = (drag.at < 0.91 || drag.lip) && Math.abs(dy) > Math.abs(dx) ? "hinge" : "view";
      if (drag.mode === "view") onEffect("turn");
    }
    if (drag.mode === "hinge") {
      const distance = Math.max(93, Math.min(height * 0.39, 248));
      foldTo(drag.at + dy / distance, true);
      return;
    }
    const now = performance.now(), step = Math.max(0.21, Math.min(0.47, 190 / width));
    drag.speed = (step * (x - drag.last) * 1000) / Math.max(12, now - drag.time);
    drag.last = x;
    drag.time = now;
    view(drag.angle + dx * step, drag.tilt - dy * 0.14);
  };
  canvas.onpointercancel = canvas.onlostpointercapture = e => {
    if (drag?.id !== e.pointerId) return;
    if (drag.mode === "hinge") foldTo(drag.at);
    drag = null;
  };
  canvas.onpointerup = e => {
    if (drag?.id !== e.pointerId) return;
    const [x, y] = local(e), prev = drag;
    drag = null;
    if (prev.mode === "hinge") {
      const flick = performance.now() - prev.startTime < 320 && Math.abs(y - prev.y) > 25;
      onFold((flick ? y > prev.y : amount > 0.5) ? 1 : 0);
      return;
    }
    if (prev.mode || Math.hypot(x - prev.x, y - prev.y) > 6) {
      if (!reduced.matches && performance.now() - prev.time < 100)
        velocity = Math.max(-118, Math.min(118, prev.speed)) * 0.85;
      wake();
      return;
    }
    if (amount < 0.92) {
      onFold(direction === 1 && amount > 0.28 ? 0 : 1);
      return;
    }
    // Adjacent gifts have generous touch targets. Prefer the closest center
    // and, for a tie, the frontmost box. Depth order can differ from edit order.
    const distance = ([a, b]) => Math.hypot(x - a, y - b);
    const present = touches(tags.slice().reverse(), x, y) ||
      touches(hit.slice().reverse().sort((a, b) => distance(a) - distance(b)), x, y);
    if (present) {
      spray(x, y, 25);
      tappedGift = [x, y, present[3]];
      return;
    }
    const star = stars.find(([a, b]) => Math.hypot(x - a, y - b) < Math.max(22, 28 * shelf.scale));
    if (star) {
      flare(star);
      return;
    }
    const bauble = touches(ornaments.slice().reverse(), x, y);
    if (bauble) {
      if (A.isGift(bauble[4])) {
        tappedGift = [x, y, bauble[3]];
        return;
      }
      if (!reduced.matches) {
        waveAt = clock();
        waveIndex = bauble[3];
      }
      onEffect("pick");
      spray(x, y, 12);
      wake();
      return;
    }
    if (prev.lip) {
      onFold(0);
      return;
    }
    spray(x, y, 7);
  };
  canvas.onblur = () => canvas.classList.remove("pointer-used");
  canvas.onkeydown = e => {
    canvas.classList.remove("pointer-used");
    if (["Enter", " "].includes(e.key)) {
      e.preventDefault();
      onFold(direction > 0.5 ? 0 : 1);
      return;
    }
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home"].includes(e.key)) return;
    e.preventDefault();
    if (e.key === "Home") return view(0, 13);
    view(
      goal + (e.key === "ArrowLeft" ? -12 : e.key === "ArrowRight" ? 12 : 0),
      tilt + (e.key === "ArrowUp" ? 4 : e.key === "ArrowDown" ? -4 : 0)
    );
  };

  // The same buttons handle keyboard and touch activation in card.js.
  // Only the string displacement and the fading swing belong to the scene.
  buttons.forEach((el, i) => {
    let start;
    el.addEventListener("pointerdown", e => {
      if (e.isPrimary && e.button === 0) start = { id: e.pointerId, y: e.clientY };
    });
    el.addEventListener("pointermove", e => {
      if (e.pointerId !== start?.id) return;
      offsets[i] = Math.min(22, Math.max(0, e.clientY - start.y));
      wake();
    });

    function release(e) {
      if (e.pointerId !== start?.id) return;
      offsets[i] = 0;
      wobbles[i] = clock();
      start = null;
      wake();
    }
    el.addEventListener("pointerup", release);
    el.addEventListener("pointercancel", release);
    el.addEventListener("lostpointercapture", release);
  });

  function savePicture() {
    const plate = document.createElement("canvas");
    plate.width = 1200;
    plate.height = 1500;
    const paint = plate.getContext("2d");
    paint.scale(2, 2);
    render(paint, 600, 750, reduced.matches ? 0 : clock(), true);
    return plate;
  }

  function restore(x, y) {
    view(x, y);
    yaw = goal;
    pitch = tilt;
    angularSpeed = 0;
  }

  return {
    update,
    view,
    restore,
    foldTo,
    savePicture,
    flare,
    angle: () => goal,
    progress: () => amount,
    tilt: () => tilt,
    stop: () => view(yaw, pitch),
    active: () => active,
  };
}
