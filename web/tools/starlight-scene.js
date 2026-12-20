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
// Twelve spots down a golden-angle spiral, top to bottom, so neighbors sit far apart around the tree. Gifts 1 to 6
// take every other spot and gifts 7 to 12 the ones between, so six or twelve spread over the whole tree.
const PLACES = Array.from({length: 12}, (_, i) => {
  const k = i < 6 ? i * 2 : (i - 6) * 2 + 1;
  return [.27 + k * .052, k * 2.4 + .5];
});

// paint, when set, draws the boxes for each frame's gift places (starlight-boxes.js) and says where each one is.
// starButton, when set, is kept over the star: pressing it sets state.wave, and a band of light runs down the tree.
export function scene(canvas, gifts, state, paint, starButton) {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ctx = canvas.getContext("2d");
  const {points, flakes} = cloud();
  let width, height, span, center, giftSize, theme, lights, halos, balls, ratio = 1;
  let elapsed = 0, mix = 0, last = 0, pending = 0;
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

  // Fireworks (Tree settings): a rocket climbs from the snow and bursts into sparks in the tree's colors that
  // drift down and fade, behind the tree. With less motion a burst is a soft bloom that swells and fades in place.
  // Few (25, the start) goes off only where the sky is tapped; Some, More and Many also go off on their own.
  const shells = [];
  let nextShell = 0;
  function launch(x, y) {
    if (shells.length > 8) shells.shift();
    const floor = center + .502*span*state.zoom/100;
    const tint = [1, 2, 3, 4, 5][Math.floor(Math.random()*5)];
    const sparks = Array.from({length: 72}, (_, i) => {
      const a = (i + Math.random()*.6) / 72 * tau;
      return {dx: Math.cos(a), dy: Math.sin(a), v: .3 + .7*Math.sqrt(Math.random()), alt: Math.random() < .25};
    });
    shells.push({x, y: Math.min(y, floor - 40), from: Math.min(height*.94, floor + 20), t: 0, tint, sparks,
                 reach: Math.min(width, height) * (.16 + .08*Math.random())});
  }
  function fireworks(dt, moving) {
    if (moving && state.fireworks > 25 && elapsed >= nextShell) {
      const rate = (state.fireworks - 25) / 75 * 1.1 * (calm ? .5 : 1);   // bursts a second: .37 at Some, 1.1 at Many
      if (nextShell) {
        let x = width * (.08 + .84*Math.random());
        if (Math.abs(x - width/2) < span*.3) x += Math.sign(x - width/2 || 1) * span*.3;   // beside the tree, not behind its middle
        launch(x, height * (.1 + .3*Math.random()));
      }
      nextShell = elapsed + (.5 + Math.random()) / rate;
    }
    if (state.fireworks <= 25) nextShell = 0;
    for (let i = shells.length - 1; i >= 0; i--) {
      const s = shells[i];
      s.t += dt;
      if (calm) {
        const k = s.t / 2.2;
        if (k >= 1) { shells.splice(i, 1); continue; }
        glow(halos[s.tint], s.x, s.y, s.reach*.6, Math.sin(Math.PI*k)*.45);
        continue;
      }
      const rise = .85, t = s.t - rise;
      if (t < 0) {   // the rocket: fast off the ground, slowing as it nears the top
        const k = 1 - (1 - s.t/rise)**2;
        const y = s.from + (s.y - s.from)*k;
        for (let j = 0; j < 5; j++) glow(lights[4], s.x, y + j*7*(1-k*.6), 2.6 - j*.4, .8 - j*.15);
        continue;
      }
      const life = 1.8;
      if (t > life) { shells.splice(i, 1); continue; }
      if (t < .35) glow(halos[s.tint], s.x, s.y, s.reach*.7, .4*(1 - t/.35));
      const fade = (1 - t/life)**1.4;
      // Each spark draws its last 0.12 s as a fading streak: drag slows it, gravity bends it down.
      const at = u => [1 - Math.exp(-3.2*u), 26*u*u];
      for (const p of s.sparks) {
        const flicker = p.alt ? .5 + .5*Math.sin(t*38 + p.v*20) : 1;
        for (let k = 0; k < 4; k++) {
          const u = Math.max(0, t - k*.04), [out, fall] = at(u);
          const x = s.x + p.dx*p.v*s.reach*out, y = s.y + p.dy*p.v*s.reach*out + fall;
          glow(lights[p.alt ? 4 : s.tint], x, y, (5.2 - k*.8)*(1 - .35*t/life), fade*flicker*(1 - k*.2));
          if (!k) glow(lights[3], x, y, 2.4, fade);
        }
      }
    }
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
    if (state.turn) state.angle += state.turn * dt;   // two fingers up turn the tree (starlight.js)
    // The lights leave at once and slow as they land (most of the way in 0.9 s). Reversing partway through the
    // flight keeps every light on its own arc.
    const target = state.scattered ? 1 : 0;
    mix = moving ? mix + (target-mix)*(1-Math.exp(-dt*4.2)) : target;
    if (Math.abs(target-mix) < .002) mix = target;
    const tree = 1-mix;
    // The wave from the star: a band of light from top to bottom in 1.4 s; with less motion the tree glows at once.
    const w = state.wave ? (now - state.wave)/1400 : 2;
    if (w > 1.2) state.wave = 0;
    const front = w*1.3 - .15;
    const lit = h => w > 1.2 ? 0 : calm ? Math.max(0, 1-w)*.9 : Math.exp(-(((h-front)/.08)**2));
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
    fireworks(dt, moving);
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
      const boost = lit(p.y)*tree;
      const alpha = (tree*near + mix*.88) * flicker;
      const r = Math.max(1.1, p.size * size * perspective * (1-.26*mix));
      glow(lights[p.tint], px, py, r, alpha);
      if (boost > .1) glow(lights[4], px, py, r*1.25, boost*.5);   // the band of light from the star: the lights turn gold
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
        const bright = (.09 + .88*Math.max(0,z+.14))*tree*Math.min(1,t*3.8) + lit(t)*tree;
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

    // Each gift hangs inside the outer branches at its height, projected exactly as a light there would be: smaller
    // near the narrow top, as real ornaments are, and far enough in that its sides stay within the tree.
    // Gifts 7 to 12 sit across the tree from the first six; only the first state.count show.
    const few = state.count > 8 ? .88 : 1;
    const places = gifts.map((button,i) => {
      const shown = i < state.count;
      button.hidden = !shown;
      if (!shown) return {shown};
      const [h, at] = PLACES[i];
      const a = state.angle + at;
      const grow = .62 + .45*h;
      const half = giftSize*.56*grow*few*.6/size;
      const r = Math.max(.015, (.394*h + .011)*.92 - half);
      const z = Math.cos(a)*r;
      const perspective = 1/(1-z*.37);
      const limit = cx - giftSize*.62;
      const x = cx + Math.min(limit, Math.max(-limit, Math.sin(a)*r*size*perspective));
      const y = cy + (h-.507 + z*.025)*size*perspective;
      const scale = perspective * Math.max(0,1-mix*2) * few * grow;
      const lift = button.matches(":hover,:focus-visible,.aim") ? 1.22 : 1;
      button.style.transform = 'translate('+x+'px,'+y+'px) translate(-50%,-50%) scale('+scale+') rotate('+(Math.sin(a)*9)+'deg)';
      button.style.zIndex = Math.round(50 + z*100);
      return {shown, x, y, z, scale, lift, size: giftSize*.56, turn: a, swing: Math.sin(elapsed*1.6 + i*1.7)*.07,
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
    const starY = cy-size*(.542*tree), starR = Math.max(15,size*.063);
    if (w < .3) glow(gold, cx, starY, starR*(3.4 + 4*(.3-w)), (.3-w)*3);
    star(cx, starY, starR, elapsed);
    if (starButton) {
      starButton.hidden = tree < .5;
      starButton.style.transform = 'translate('+cx+'px,'+starY+'px) translate(-50%,-50%)';
      starButton.style.width = starButton.style.height = Math.max(44, starR*2.6) + 'px';
    }
    if (moving || state.wave || state.turn || shells.length) invalidate();
  }

  function invalidate() {
    if (!pending) pending = requestAnimationFrame(draw);
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  invalidate.measure = resize;
  invalidate.launch = (x, y) => { launch(x, y); invalidate(); };   // a tap on the sky (starlight.js)   // the title changed size: find the space between it and the hint again
  return invalidate;
}
