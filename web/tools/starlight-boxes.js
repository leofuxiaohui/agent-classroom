// The gifts as 3D boxes in the Gesture Tree's colors (the tree that came off the site on 2026-12-20), polished: rounded paper boxes in mixed shapes and
// prints, a raised ribbon, a two-loop bow with tails and a string, gold that reflects a warm room, lit from the
// star. three.js draws each box alone into its own tile of an off-screen atlas; starlight-scene.js then paints
// each tile into the tree's canvas in depth order, so lights in front of a box glow over it and a box at the back
// sits behind the branches. The gift buttons stay the click targets; if three.js or WebGL can't load, the page
// keeps its flat parcels (#gifts.flat).
const COLS = 4, ROWS = 3;          // the atlas: one tile per gift, 12 at most
const E = 1.3, MID = .2;           // a tile shows x in [-E, E] and y in [MID-E, MID+E] around the box's center
export const TOP = (MID + E) / (2 * E);   // where the box's center sits, down from the top of its tile

// Each box's shape, print and ribbon: [width, height, depth], a print, a ribbon color (gold, silver, red, cream).
const LOOKS = [
  [[1, 1, 1], "dots", "gold"], [[1.18, .8, 1], "stripes", "gold"], [[.84, 1.2, .84], "stars", "red"],
  [[1, .95, 1], "plaid", "gold"], [[1.2, .74, .96], "flakes", "silver"], [[.92, 1.08, .92], "zigzag", "red"],
  [[1.1, .86, 1], "stars", "gold"], [[.88, 1.14, .88], "dots", "silver"], [[1, 1, 1], "stripes", "cream"],
  [[1.16, .78, 1], "flakes", "gold"], [[.9, 1.12, .9], "plaid", "gold"], [[1.04, .92, 1], "zigzag", "cream"],
];
const RIBBONS = {
  gold: {color: 0xf2c75c, metalness: .9, roughness: .26},
  silver: {color: 0xe6edf5, metalness: .9, roughness: .22},
  red: {color: 0xc81f33, metalness: .1, roughness: .34, sheen: 1, sheenColor: 0xff9aa6},
  cream: {color: 0xfbf1dc, metalness: 0, roughness: .36, sheen: 1, sheenColor: 0xffffff},
};

export async function boxes(colors) {
  const THREE = await import("/static/tools/vendor/three.module.js");
  const canvas = document.createElement("canvas");
  const renderer = new THREE.WebGLRenderer({canvas, alpha: true, antialias: true, preserveDrawingBuffer: true});
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-E, E, MID + E, MID - E, -10, 10);
  camera.position.z = 5;

  // A warm room for the gold to reflect: a dark night with a bright warm ceiling and a teal glow from the tree.
  const room = new THREE.Scene();
  room.add(new THREE.Mesh(new THREE.SphereGeometry(10, 24, 12), new THREE.MeshBasicMaterial({color: 0x0a1626, side: THREE.BackSide})));
  const panel = (color, at, look) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.MeshBasicMaterial({color, side: THREE.DoubleSide}));
    m.position.set(...at); m.lookAt(...look); room.add(m);
  };
  panel(new THREE.Color(4, 3.4, 2.2), [0, 8, 2], [0, 0, 0]);
  panel(new THREE.Color(.4, 2, 1.6), [-8, 0, 0], [0, 0, 0]);
  panel(new THREE.Color(2.2, 2, 1.8), [3, 2, 8], [0, 0, 0]);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .04).texture;
  scene.environmentIntensity = .9;
  pmrem.dispose();
  scene.add(new THREE.HemisphereLight(0xffe9c4, 0x0b3a4a, .7));
  const star = new THREE.DirectionalLight(0xffe2a8, 2.4); star.position.set(-1.2, 3, 4); scene.add(star);
  const rim = new THREE.DirectionalLight(0x5fe0c8, 1.1); rim.position.set(2, 1, -3); scene.add(rim);

  // A box with rounded edges (after three.js's RoundedBoxGeometry): an odd number of segments, each vertex
  // pushed onto a corner sphere of radius r.
  function rounded(w, h, d, r, steps = 3) {
    const n = steps * 2 + 1, g = new THREE.BoxGeometry(1, 1, 1, n, n, n);
    const half = .5 / n, inner = new THREE.Vector3(w / 2 - r, h / 2 - r, d / 2 - r), v = new THREE.Vector3(), o = new THREE.Vector3();
    const pos = g.attributes.position, nor = g.attributes.normal;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      o.set(v.x - Math.sign(v.x) * half, v.y - Math.sign(v.y) * half, v.z - Math.sign(v.z) * half).normalize();
      pos.setXYZ(i, inner.x * Math.sign(v.x) + o.x * r, inner.y * Math.sign(v.y) + o.y * r, inner.z * Math.sign(v.z) + o.z * r);
      nor.setXYZ(i, o.x, o.y, o.z);
    }
    return g;
  }

  // Wrapping paper: the box's color, a soft sheen and a print, drawn once.
  function paper(base, print) {
    const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d");
    g.fillStyle = base; g.fillRect(0, 0, 256, 256);
    const light = /^#(e|f)/i.test(base);
    const ink = light ? "rgba(150,40,50,.55)" : "rgba(255,246,220,.42)", gold = "rgba(255,214,120,.75)";
    g.fillStyle = ink; g.strokeStyle = ink;
    if (print === "dots") for (let y = 16; y < 256; y += 32) for (let x = (y / 32 % 2) * 16 + 16; x < 256; x += 32) { g.beginPath(); g.arc(x, y, 6, 0, 7); g.fill(); }
    if (print === "stripes") { g.lineWidth = 12; for (let x = -256; x < 256; x += 42) { g.beginPath(); g.moveTo(x, 256); g.lineTo(x + 256, 0); g.stroke(); } }
    if (print === "plaid") {
      g.globalAlpha = .5; for (let x = 24; x < 256; x += 64) { g.fillRect(x, 0, 18, 256); g.fillRect(0, x, 256, 18); }
      g.globalAlpha = 1; g.fillStyle = gold; for (let x = 52; x < 256; x += 64) { g.fillRect(x, 0, 3, 256); g.fillRect(0, x, 256, 3); }
    }
    if (print === "zigzag") { g.lineWidth = 7; for (let y = 22; y < 256; y += 44) { g.beginPath(); for (let x = 0; x <= 256; x += 22) g.lineTo(x, y + (x / 22 % 2 ? 11 : -11)); g.stroke(); } }
    const starAt = (x, y, r) => { g.beginPath(); for (let k = 0; k < 10; k++) { const a = k * Math.PI / 5 - Math.PI / 2, l = k % 2 ? r * .45 : r; g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); } g.fill(); };
    if (print === "stars") { g.fillStyle = gold; for (let y = 24; y < 256; y += 48) for (let x = (y / 48 % 2) * 24 + 24; x < 256; x += 48) starAt(x, y, 11); }
    if (print === "flakes") {
      g.lineWidth = 2.6; g.lineCap = "round";
      for (let y = 30; y < 256; y += 64) for (let x = (y / 64 % 2) * 32 + 30; x < 256; x += 64)
        for (let k = 0; k < 3; k++) { const a = k * Math.PI / 3; g.beginPath(); g.moveTo(x - Math.cos(a) * 13, y - Math.sin(a) * 13); g.lineTo(x + Math.cos(a) * 13, y + Math.sin(a) * 13); g.stroke(); }
    }
    const shade = g.createLinearGradient(0, 0, 256, 256);
    shade.addColorStop(0, "rgba(255,255,255,.14)"); shade.addColorStop(1, "rgba(0,0,0,.16)");
    g.fillStyle = shade; g.fillRect(0, 0, 256, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
  }

  const loop = new THREE.TorusGeometry(.17, .05, 12, 32), knot = new THREE.SphereGeometry(.075, 16, 12);
  const list = colors.map((color, i) => {
    const [[w, h, d], print, ribbonName] = LOOKS[i % LOOKS.length];
    const box = new THREE.Group();
    const wrap = new THREE.MeshPhysicalMaterial({map: paper(color, print), roughness: .55, clearcoat: .35, clearcoatRoughness: .4});
    const ribbon = new THREE.MeshPhysicalMaterial({...RIBBONS[ribbonName], color: new THREE.Color(RIBBONS[ribbonName].color)});
    box.add(new THREE.Mesh(rounded(w, h, d, .07), wrap));
    const band = .16;
    box.add(new THREE.Mesh(rounded(w + .025, h + .025, band, .02, 2), ribbon));
    box.add(new THREE.Mesh(rounded(band, h + .025, d + .025, .02, 2), ribbon));
    const top = h / 2 + .012;
    for (const side of [-1, 1]) {            // two loops leaning out, and two tails lying on the lid
      const l = new THREE.Mesh(loop, ribbon);
      l.scale.set(1, .8, .55); l.position.set(side * .15, top + .11, 0); l.rotation.set(0, side * .35, side * .55);
      box.add(l);
      const tail = new THREE.Mesh(rounded(.11, .02, .34, .008, 1), ribbon);
      tail.position.set(side * .1, top + .012, .12); tail.rotation.set(0, side * -.55, 0);
      box.add(tail);
    }
    const k = new THREE.Mesh(knot, ribbon); k.scale.set(1, .8, .9); k.position.y = top + .05; box.add(k);
    // a short string, so its end stays in the branches; the box swings from its top
    const string = new THREE.Mesh(new THREE.CylinderGeometry(.014, .014, .55, 6), ribbon.metalness > .5 ? ribbon : new THREE.MeshStandardMaterial({color: 0xf2c75c, metalness: .9, roughness: .3}));
    string.position.y = top + .2 + .27; box.add(string);
    const hook = top + .74, hang = new THREE.Group();
    hang.position.y = hook; box.position.y = -hook; hang.add(box);
    hang.visible = false;
    scene.add(hang);
    return {box, hang, wrap, ribbon};
  });

  let tile = 0;
  // places: one per gift, {shown, scale, size, lift, turn, swing, shade} (size in CSS pixels per unit at scale 1).
  // Returns where each box's picture is in the atlas, in device pixels, and how big to paint it, in CSS pixels.
  return function draw(places, ratio) {
    const largest = Math.max(1, ...places.map(p => p.shown ? 2 * E * p.size * p.scale * p.lift : 0));
    const want = Math.min(512, Math.ceil(largest * ratio / 32) * 32);
    if (want > tile || want < tile / 2) {
      tile = want;
      renderer.setPixelRatio(1);
      renderer.setSize(COLS * tile, ROWS * tile, false);
    }
    renderer.setScissorTest(false);
    renderer.clear();
    renderer.setScissorTest(true);
    for (const b of list) b.hang.visible = false;
    const out = places.map((p, i) => {
      const b = list[i];
      if (!b || !p.shown || p.scale <= .01) return null;
      const col = i % COLS, row = Math.floor(i / COLS);
      b.hang.visible = true;
      b.box.rotation.set(.3, p.turn, 0, "ZXY");   // turn with the tree and lean to show the lid
      b.hang.rotation.z = p.swing;                 // and swing a little on the string
      b.wrap.color.setScalar(p.shade);
      b.ribbon.envMapIntensity = p.shade;
      renderer.setViewport(col * tile, (ROWS - 1 - row) * tile, tile, tile);
      renderer.setScissor(col * tile, (ROWS - 1 - row) * tile, tile, tile);
      renderer.render(scene, camera);
      b.hang.visible = false;
      return {canvas, sx: col * tile, sy: row * tile, s: tile, d: 2 * E * p.size * p.scale * p.lift};
    });
    return out;
  };
}
