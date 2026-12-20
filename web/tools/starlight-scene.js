// The tree and the galaxy share one point cloud. Rotate in 3D and project onto
// the canvas, using the same projection for the focusable gift buttons (6 to 12).
import {TOP} from "./starlight-boxes.js";

const tau = Math.PI * 2;
const palettes = {
  pine:  ["#138c76", "#21df9a", "#6effd4", "#e0fff3", "#ffdc85", "#ef2344"],
  berry: ["#a92762", "#ed4173", "#ff99b0", "#ffe1db", "#ffd881", "#df133f"],
  ice:   ["#355bcc", "#6b98ff", "#96ebff", "#e9fbff", "#e6d7ff", "#9042dc"],
};

// Cache the soft falloff of each point. Bright cores stay sharp at phone resolution.
function sprite(color, type) {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  const ball = type === "ball";
  const gradient = g.createRadialGradient(ball ? 23 : 32, ball ? 20 : 32, 0, 32, 32, 32);
  const stops = ball
    ? [[0,"#fff"],[.17,"#ffffffa3"],[.33,color],[.64,color],[.94,"#280718b0"],[1,"#ffe6b1"]]
    : type === "halo" ? [[0,color],[.2,color+"88"],[.5,color+"28"],[1,color+"00"]]
    : [[0,color],[.19,color+"ee"],[.32,color+"77"],[.55,color+"23"],[1,color+"00"]];
  for (const [n, col] of stops) gradient.addColorStop(n, col);
  if (ball) {
    g.fillStyle = color;
    g.beginPath(); g.arc(32,32,32,0,tau); g.fill();
    g.clip();
  }
  g.fillStyle = gradient;
  g.fillRect(0,0,64,64);
  return c;
}

function cloud() {
  let seed = 1219;
  function rand() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const points = [];
  // Rings of drooping branches. Their tips have smaller sprays of lights.
  for (let i = 0; i < 12000; i++) {
    const branch = i % 184;
    const t = Math.sqrt((branch + .6) / 184);
    const reach = Math.sqrt(rand());
    const angle = branch * 2.39996 + (rand() - .5) * .43;
    const r = (.39 * t + .011) * reach;
    const y = t * (.895 + .095 * reach ** 2) + (rand() - .5) * (.02 + .046*t);
    const light = rand();
    const tint = light < .38 ? 0 : light < .7 ? 1 : light < .88 ? 2 : light < .955 ? 3 : 4;
    // Spiral arms with a dusting of outlying stars.
    const d = Math.pow(rand(), .8);
    const az = d * 4.4 + (i % 3) * tau/3 + (rand()-.5) * (rand() < .78 ? .5 : 5);
    points.push({
      x: Math.sin(angle)*r, z: Math.cos(angle)*r, y,
      u: d*Math.cos(az), v: d*Math.sin(az), w: (rand()-.5)*(rand()**2+.08),
      tint, phase: rand()*tau, size: (.003 + rand()**3 * .012) * (tint >= 3 ? 1.3 : 1),
    });
  }
  const flakes = Array.from({length:300}, () => ({x:rand(), y:rand(), speed:rand(), phase:rand()*tau}));
  return {points, flakes};
}

// Where each gift hangs: its height down the tree (0 top, 1 bottom) and its angle around it.
const PLACES = [[.23,-1.05],[.37,1.35],[.495,-1.66],[.635,.61],[.77,-.82],[.89,1.85],
                [.30,2.2],[.43,-2.05],[.565,1.75],[.70,-2.6],[.83,2.6],[.6,-.1]];

// paint, when set, draws the boxes for each frame's gift places (starlight-boxes.js) and says where each one is.
export function scene(canvas, gifts, state, paint) {
  const ctx = canvas.getContext("2d");
  const {points, flakes} = cloud();
  let width, height, span, center, giftSize, theme, lights, halos, balls, ratio = 1;
  let elapsed = 0, spread = 0, last = 0, pending = 0;
  const white = sprite("#fffefa"), gold = sprite("#ffbc45","halo");

  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    ratio = Math.min(devicePixelRatio, 2, Math.sqrt(3200000 / (width * height)));
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    ctx.setTransform(ratio,0,0,ratio,0,0);
    const top = document.querySelector("#night h1").getBoundingClientRect().bottom - canvas.getBoundingClientRect().top;
    const bottom = document.querySelector("#hint").getBoundingClientRect().top - canvas.getBoundingClientRect().top;
    center = (top + bottom) / 2;
    span = Math.min((bottom - top) * .79, width * 1.03);
    giftSize = Math.max(44, Math.min(80, span * .144));
    canvas.parentElement.style.setProperty("--size", giftSize + "px");
    invalidate();
  }

  function glow(image, x, y, r, strength = 1, h = r) {
    ctx.globalAlpha = Math.min(1, Math.max(0, strength));
    ctx.drawImage(image, x-r, y-h, r*2, h*2);
  }

  function sparkle(x,y,r,alpha) {
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.moveTo(x-r,y); ctx.lineTo(x-r*.12,y-r*.12); ctx.lineTo(x,y-r*1.4);
    ctx.lineTo(x+r*.12,y-r*.12); ctx.lineTo(x+r,y); ctx.lineTo(x+r*.12,y+r*.12);
    ctx.lineTo(x,y+r*1.4); ctx.lineTo(x-r*.12,y+r*.12);
    ctx.fillStyle = "#fff9cf";
    ctx.fill();
  }

  // A ridged gold star. Project the two pyramids sharing its outline,
  // painting the farther facets first as it turns edge-on.
  function star(x,y,r,phase) {
    const turn = phase * .32;
    const c = Math.cos(turn), s = Math.sin(turn);
    glow(gold,x,y,r*3.4,.75);
    glow(gold,x,y,r*1.6,.9);
    const corners = [];
    for (let i=0; i<10; i++) {
      const a = i * tau / 10, len = i % 2 ? .45 : 1;
      corners.push([Math.sin(a)*len, -Math.cos(a)*len]);
    }
    ctx.globalAlpha = 1;
    const faces = [];
    for (const depth of [-.34,.34]) {
      for (let i=0; i<10; i++) {
        const [ax,ay] = corners[i], [bx,by] = corners[(i+1)%10];
        const nx = depth*(by-ay), ny = depth*(ax-bx), nz = ax*by-ay*bx;
        const toward = nz*c-nx*s;
        if (toward * depth <= 0) continue;
        const light = (.62*toward - .68*(nx*c+nz*s) - .4*ny)*Math.sign(depth)/Math.hypot(nx,ny,nz);
        faces.push({z:depth*c-(ax+bx)*s, light, depth, ax, ay, bx, by});
      }
    }
    ctx.strokeStyle = "#ffe29d";
    ctx.lineWidth = .55;
    for (const f of faces.sort((a,b) => a.z-b.z)) {
      ctx.fillStyle = 'hsl(42 100% ' + (67+29*f.light) + '%)';
      ctx.beginPath(); ctx.moveTo(x+r*f.depth*s,y);
      ctx.lineTo(x+r*f.ax*c,y+r*f.ay); ctx.lineTo(x+r*f.bx*c,y+r*f.by); ctx.closePath();
      ctx.fill(); ctx.stroke();
    }
    glow(white,x,y,r*.63,.86);
  }

  function draw(now) {
    pending = 0;
    const dt = last ? Math.min((now - last)/1000, .06) : 0;
    last = now;
    const moving = !state.paused && !document.hidden;
    if (moving) {
      elapsed += dt;
      if (!state.hold) state.angle += dt * state.spin / 100;
    }
    // Reversing partway through the flight keeps every light on its own arc.
    const target = state.scattered ? 1 : 0;
    spread += moving ? Math.sign(target-spread)*Math.min(Math.abs(target-spread),dt/1.32) : target-spread;
    const mix = spread * spread * (3 - 2 * spread);
    const tree = 1-mix;
    const size = span * state.zoom/100;
    const cx = width/2, cy = center;
    const sin = Math.sin(state.angle), cos = Math.cos(state.angle);
    if (state.theme !== theme) {
      theme = state.theme;
      lights = palettes[theme].map(c => sprite(c));
      halos = palettes[theme].map(c => sprite(c,"halo"));
      balls = palettes[theme].map(c => sprite(c,"ball"));
    }
    ctx.clearRect(0,0,width,height);
    ctx.globalCompositeOperation = "lighter";
    for (let i=0; i<state.snow; i++) {
      const f = flakes[i];
      const x = (f.x * width + Math.sin(elapsed*.37+f.phase)*22 + width) % width;
      const y = ((f.y + elapsed*(.012 + f.speed*.048)) % 1) * height;
      glow(white,x,y,1.7 + 5 * f.speed**3,.42 + .45*f.speed);
    }
    const floor = cy + .502*size;
    glow(halos[1],cx,floor,size*.62,.53*tree,size*.11);
    glow(halos[2],cx,floor,size*.38,.38*tree,size*.05);
    glow(halos[0],cx,cy+size*.2,size*.45,.38*tree,size*.6);
    glow(halos[1],cx,cy,size*.94,.56*mix,size*.52);
    const radius = Math.min(width*.46, size*1.02);
    const swirl = Math.sin(mix*Math.PI);
    // Everything on the tree is drawn in layers between the gifts' depths: a gift covers what's behind it and the
    // lights in front of it glow over it. Lights, garland and baubles share the tree's units for depth (z).
    const layer = (lo, hi) => {
    for (let i = 0; i < state.density; i++) {
      const p = points[i];
      const z = p.z*cos - p.x*sin;
      if (z <= lo || z > hi) continue;
      const perspective = 1 / (1 - z*.37);
      const near = Math.max(.1, Math.min(1,.58 + z*2.25));
      const x = (p.x*cos+p.z*sin)*perspective;
      const y = (p.y-.507 + z*.025)*perspective;
      const gx = p.u*cos + p.v*sin;
      const gy = (p.v*cos - p.u*sin)*.4 + p.w*.32 - gx*.15;
      const px = cx + size*(tree*x + swirl*p.w*.46) + radius*mix*gx;
      const py = cy + size*(tree*y + mix*gy + .35*swirl*(p.u-.5*p.v));
      const flicker = .78 + .22 * Math.sin(elapsed*2.5+p.phase);
      const alpha = (tree*near + mix*.88) * flicker;
      const r = Math.max(1.1, p.size * size * perspective * (1-.26*mix));
      glow(lights[p.tint], px, py, r, alpha);
      if (i%83===0) sparkle(px,py,r*1.54,alpha * flicker**4);
    }

    if (tree > 0) {
      // A thin strand with bulbs winding around the outer branches.
      for (let i=0; i<=700; i++) {
        const t = .055+.91*i/700;
        const a = state.angle + t*4.3*tau;
        const z = Math.cos(a);
        const r = t*.373+.012;
        if (z*r <= lo || z*r > hi) continue;
        const depth = 1/(1-z*r*.37);
        const x = cx + Math.sin(a)*r*size*depth;
        const y = cy + (t-.512 + z*r*.025)*size*depth;
        const bright = (.09 + .88*Math.max(0,z+.14))*tree*Math.min(1,t*3.8);
        glow(lights[4],x,y,size*.008,bright*.78);
        if (i%7===0) {
          glow(gold,x,y,size*.043,bright*.84);
          glow(white,x,y,size*.014,bright);
          if (i%35===0) sparkle(x,y,size*.02,Math.min(1,bright));
        }
      }
      for (let i=1; i<=68; i++) {
        const t = .12 + .84*Math.sqrt(i/68);
        const a = state.angle + i*2.4;
        if (Math.cos(a)<-.12) continue;
        const z = Math.cos(a)*t*.35, d = 1/(1-z*.37);
        if (z <= lo || z > hi) continue;
        const x = cx + Math.sin(a)*size*t*.36*d;
        const y = cy + (t-.52+z*.025)*size*d;
        const tint = [5,4,5,3,1][i%5];
        const r = size*(.008 + .008*(i%3)/2)*d;
        glow(halos[tint],x,y,r*3,.55*tree);
        ctx.globalCompositeOperation = "source-over";
        glow(balls[tint],x,y,r,tree);
        ctx.globalCompositeOperation = "lighter";
      }
    }
    };

    // Each gift hangs just inside the outer branches at its height, projected exactly as a light there would be.
    // Gifts 7 to 12 sit across the tree from the first six; only the first state.count show.
    const few = state.count > 8 ? .88 : 1;
    const places = gifts.map((button,i) => {
      const shown = i < state.count;
      button.hidden = !shown;
      if (!shown) return {shown};
      const [h, at] = PLACES[i];
      const a = state.angle + at;
      const r = (.394*h + .011) * .8;
      const z = Math.cos(a)*r;
      const perspective = 1/(1-z*.37);
      const limit = cx - giftSize*.62;
      const x = cx + Math.min(limit, Math.max(-limit, Math.sin(a)*r*size*perspective));
      const y = cy + (h-.507 + z*.025)*size*perspective;
      const scale = perspective * Math.max(0,1-mix*2) * few;
      const lift = button.matches(":hover,:focus-visible,.aim") ? 1.22 : 1;
      button.style.transform = 'translate('+x+'px,'+y+'px) translate(-50%,-50%) scale('+scale+') rotate('+(Math.sin(a)*9)+'deg)';
      button.style.zIndex = Math.round(50 + z*100);
      return {shown, x, y, z, scale, lift, size: giftSize*.56, turn: a, tilt: -Math.sin(a)*.12,
              shade: .5 + .5*Math.max(0, Math.min(1, .5 + z/r*.6))};
    });
    const tiles = tree > 0 ? paint?.(places, ratio) : null;
    const order = tiles ? places.map((_,i) => i).filter(i => tiles[i]).sort((a,b) => places[a].z - places[b].z) : [];
    let lo = -Infinity;
    for (const i of [...order, -1]) {
      const hi = i < 0 ? Infinity : places[i].z;
      layer(lo, hi);
      lo = hi;
      if (i < 0) continue;
      const t = tiles[i], p = places[i];
      ctx.globalCompositeOperation = "source-over";
      ctx.globalAlpha = 1;
      ctx.drawImage(t.canvas, t.sx, t.sy, t.s, t.s, p.x - t.d/2, p.y - t.d*TOP, t.d, t.d);
      ctx.globalCompositeOperation = "lighter";
    }
    ctx.globalCompositeOperation = "source-over";
    star(cx, cy-size*(.542*tree), Math.max(15,size*.063), elapsed);
    if (moving) invalidate();
  }

  function invalidate() {
    if (!pending) pending = requestAnimationFrame(draw);
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  return invalidate;
}
