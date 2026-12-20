// The editor, the folded card and the download all draw the same 360 × 480 paper scene.
const CardArt = (() => {
  const stickers = {
    ruby: "Ruby bauble", gold: "Gold bauble", mint: "Mint bauble", bow: "Red bow", rose: "Pink bow", star: "Gold star",
    bell: "Holly bells", candy: "Candy cane", heart: "Heart", ginger: "Gingerbread man", flake: "Snowflake", house: "Gingerbread house",
    gift: "Red present", parcel: "Mint present", box: "Gold present", cocoa: "Hot cocoa", robin: "Winter robin", stocking: "Stocking"
  };
  const gallery = CardGallery;
  const classic = Object.keys(stickers);
  for (const [id,piece] of Object.entries(gallery.pieces)) stickers[id] = piece.label;
  const category = id => gallery.pieces[id]?.cat;
  const isGift = id => ["gift","parcel","box"].includes(id) || category(id)==="gifts";
  const isStrand = id => category(id)==="lights";
  const isStar = id => id==="star" || category(id)==="stars";
  const hasLit = id => Boolean(gallery.pieces[id]?.lit);
  const maxSize = id => isStrand(id) ? 280 : category(id)==="words" ? 150 : 90;
  const forests = [
    ["Balsam", "#56aa82", "#22775b", "#0a483c", "#d7f0bf"],
    ["Blush", "#ffe4e1", "#ffafba", "#d87386", "#fff3db"],
    ["Frost", "#fffdf2", "#c3e8e5", "#6dafb7", "#fff"],
    ["Berry", "#fc757c", "#dd3552", "#912440", "#ffc097"],
    ["Juniper", "#8bd4d4", "#318797", "#105265", "#d6ffff"],
    ...gallery.trees.map(tree=>[tree.label]),
    ...CardStoryTrees.names.map(name=>[name]),
    ...CardAtelierTrees.names.map(name=>[name]),
    ...WinterTrees.names.map(name=>[name])
  ];
  const papers = [
    ["Ivory", "#fff6df", "#fbe1bb", "#992b3e", "#c68832"],
    ["Cranberry", "#b92b4a", "#76102d", "#ffedc6", "#efb45e"],
    ["Pine", "#166457", "#092f39", "#fff1d3", "#ebc277"],
    ["Midnight", "#363769", "#191734", "#fff3dd", "#eab776"],
    ["Rose", "#ffd4d6", "#f3a5ac", "#812541", "#b0653a"],
    ["Ice", "#e8f6ff", "#b1d2ea", "#224269", "#528199"],
    ["Cherry dots", "#c32142", "#8a1032", "#fff6d9", "#ffce87", "dots"],
    ["Rose gingham", "#fff5e8", "#ffdfd5", "#83213e", "#ba683c", "gingham"],
    ["Forest plaid", "#195c4e", "#0c352e", "#fff4d7", "#fbd480", "plaid"],
    ["Blue snow", "#416189", "#142445", "#fffdf1", "#eed594", "snow"],
    ["Candy cane", "#fff7e2", "#fadde1", "#9d1237", "#ca8038", "stripes"],
    ["Stardust", "#785087", "#341b54", "#fff2d8", "#ffd486", "stars"],
    ["Holly sprigs", "#fff9e6", "#f7dec3", "#951635", "#b27431", "holly"],
    ["Frost lace", "#16516b", "#102443", "#e7fffa", "#a1e5dd", "lace"],
    ["Gold brocade", "#39244e", "#171633", "#fff0c3", "#ffc873", "brocade"]
  ];
  const scenes = [
    ["Candy floss", "#ffddd4", "#ee91a7"], ["Mint", "#daefe1", "#80bdb1"],
    ["Twilight", "#524762", "#241934"], ["Honey", "#fff1b9", "#f8b785"],
    ["Lilac", "#f6dcfb", "#b39ad5"], ["Sky", "#d7ecff", "#84b6e3"],
    ...CardBackdrops, // Original prints, still used by saved cards.
    ...CardSeasons
  ];
  // The caption and signature sit near the bottom, over the water or snow.
  const darkScene = i => [2,7,8,10,12,13,14,16].includes(i);
  // Link order is permanent: Small, Medium, Large, Tiny, Huge and Steady, Light, Blizzard.
  const snowSizes = [.55,1,4.8,.32,7.2];
  const snowAmounts = [1,.45,2.6];
  // A transparent evening print shades the sky and adds the lights painted
  // for this particular landscape. Editor and player fade in the same print.
  const evenings = scenes.map(([, , , , lights],i)=>{
    if (!lights) return "";
    const dark = [13,14,16].includes(i); // The canal has dark water but a bright sky.
    return `<defs><linearGradient id="dusk-veil" x2="0" y2="1">
      <stop stop-color="#08132f" stop-opacity="${dark ? .57 : .81}"/>
      <stop offset=".55" stop-color="${i===14?"#2f0c26":"#25193d"}" stop-opacity="${dark ? .34 : .52}"/>
      <stop offset="1" stop-color="#08162f" stop-opacity="${dark ? .57 : .69}"/>
    </linearGradient></defs><path fill="url(#dusk-veil)" d="M0 0H800V700H0Z"/>${lights}`;
  });
  function backgroundLayer(art) {
    const drawing = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 700" preserveAspectRatio="none">${art}</svg>`;
    return `url("data:image/svg+xml,${encodeURIComponent(drawing)}") center/100% 100% no-repeat`;
  }
  const backgrounds = scenes.map(([,sky,horizon,art])=>
    (art ? backgroundLayer(art)+"," : "")+`linear-gradient(145deg,${sky},${horizon})`);
  const fonts = [
    ["Script", "'Snell Roundhand', 'Brush Script MT', 'Apple Chancery', 'URW Chancery L', Georgia, serif"],
    ["Classic", "Georgia, 'Times New Roman', serif"],
    ["Round", "ui-rounded, 'Arial Rounded MT Bold', system-ui, sans-serif"],
    // Free web fonts (card-fonts.js), the same on every device (the owner, 2026-12-20: "add more lettering options")
    ["Flourish", "'Great Vibes', 'Snell Roundhand', 'Brush Script MT', cursive"],
    ["Festive", "'Mountains of Christmas', Georgia, serif"],
    ["Retro", "'Pacifico', 'Brush Script MT', cursive"],
    ["Elegant", "'Playfair Display', Georgia, serif", "italic"],
    ["Handwritten", "'Caveat', 'Segoe Print', cursive"]
  ];
  const fontStyle = i => fonts[i][2] || (i === 1 ? "italic" : "normal");
  const garlands = [
    ["Warm white", "#fffed9"], ["Multicolor", "#ff6457", "#6ef4df", "#ffdc62", "#ffc1e0"], ["Gold stars", "#ffdd7a"],
    ["Holly red","#ff3155","#ff8091"], ["Pearls","#fff9e8","#f1dfba"], ["Pom-poms","#ff8a9f","#7bd9c0","#ffdb7c","#fff4d7"],
    ["Star drops","#ffc341","#fff1b0"], ["Icicles","#c0faff","#f4ffff","#8cd8ff"], ["No string"],
    ["Lanterns","#ffac58","#ff8052","#ffda8e"], ["Snowdrops","#fffde4","#c0f6d7"], ["Moonlight","#ffe292","#fffae3"]
  ];
  const escape = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const svg = (s, box = "0 0 360 480") => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}" width="100%" height="100%">${s}</svg>`;
  const arch = (r = 0) => `M${r} ${480-r}V180A${180-r} ${180-r} 0 0 1 ${360-r} 180V${480-r}Z`;
  const gradient = (id,a,b) => `<linearGradient id="${id}" x2="0.4" y2="1"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
  const shine = (x, y, r, color) => `<path transform="translate(${x} ${y}) scale(${r / 10})" fill="${color}" d="M0-12Q1-1 9 0Q1 1 0 12Q-1 1-9 0Q-1-1 0-12Z"/>`;
  const use = (id,x,y,w) => `<use href="#${id}" x="${x-w/2}" y="${y-w/2}" width="${w}" height="${w}"/>`;
  const repeat = (n, fn) => Array.from({length:n}, (_,i) => fn(i)).join("");

  // Repeat one cut six ways, with a fleck of gold foil in the middle.
  const snowCrystals = [
    '<path d="M0-2V-18M-5-14L0-9 5-14M-3-8L0-5 3-8M0-6L5.2-3"/>',
    '<path d="M0-3V-16M-4-11L0-7 4-11"/><path fill="#fffdf6" d="M0-18L1.7-15 0-12-1.7-15Z"/>',
    '<path d="M0-2V-9L-2.5-12 0-18 2.5-12 0-9M0-5L5-8.66 4.33-2.5"/>',
    // Tiny heart-shaped tips, like the charm hanging from the card.
    '<path d="M0-2V-13M-4-11L0-7 4-11"/><path fill="#fffdf6" stroke="none" d="M0-11C-9-17-2-20 0-17C2-20 9-17 0-11"/>'
  ].map(arm => `<g fill="none" stroke="#fffdf6" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
    ${repeat(6,i => `<g transform="rotate(${i*60})">${arm}</g>`)}
    <circle r="2.6" fill="#ffe7a5" stroke-width="1.2"/></g>`);

  // Repeat two scales of windblown powder behind the individual crystals.
  // Both drawings use the same seamless tile, including in a saved picture.
  const flurry = `<g stroke="#fffdf6" stroke-linecap="round">${repeat(148,i => {
    const rand = n => Math.abs(Math.sin(i*43+n)*15731) % 1;
    const x = 2+Math.floor(440*rand(1)), y = 2+Math.floor(440*rand(2));
    const dx = Math.round(3*rand(3)**3), dy = dx+1;
    return `<path d="M${x} ${y}l${dx} ${dy}" stroke-width="${1+i%5*.5}" opacity="${.4+i%7*.09}"/>`;
  })}</g>`;

  // Stable positions for reduced motion and saved pictures. Three soft grains
  // of powder per crystal, with nearer flakes falling faster and swaying farther.
  function snowflake(i) {
    const seed = n => Math.abs(Math.sin((i+1)*16807.316 + n*73) * 20315.917) % 1;
    const crystal = i%4===0 ? (i/4)%snowCrystals.length : -1;
    const depth = seed(1);
    return {
      crystal, x: (i*.5701+.069)%1, y: (i*.153+.196+.12*seed(2))%1,
      width: crystal>=0 ? (6+depth*8)*(i<48 ? 1 : .72) : 4+depth*5,
      opacity: crystal>=0 ? .65+depth*.35 : .54+depth*.45,
      fall: 24-depth*9+seed(3)*4, sway: 4+seed(4)*5, drift: 8+depth*20,
      spin: (seed(5)>.5 ? 1 : -1)*(24+seed(6)*26)
    };
  }
  // Fit a long greeting to the arch, preserving non-Latin lettering and emoji.
  const ctx = document.createElement("canvas").getContext("2d");
  function text(s, font, size, max, pos, path = "") {
    const style = fontStyle(font);
    const family = fonts[font][1];
    ctx.font = `${style} bold ${size}px ${family}`;
    const fitted = Math.min(size, size * max / Math.max(1, ctx.measureText(s).width));
    const words = path ? `<textPath href="#${path}" startOffset="50%">${escape(s)}</textPath>` : escape(s);
    return `<text ${pos} text-anchor="middle" font-family="${family}" font-style="${style}" font-weight="bold" font-size="${fitted}">${words}</text>`;
  }

  // Repeat the actual print in each paper swatch, at a scale that stays legible on a phone.
  function pattern(kind,id) {
    if (!kind) return "";
    const prints = {
      dots:[17,'<circle r="2.7" cx="8" cy="8" fill="#ffb6a5" opacity=".31"/>'],
      gingham:[30,'<path fill="#df526e" opacity=".16" d="M0 0h15v30H0z"/><path fill="#df526e" opacity=".16" d="M0 0h30v15H0z"/>'],
      plaid:[48,'<path stroke="#001f29" opacity=".31" stroke-width="16" d="M14 0v48M0 14h48"/><path stroke="#b7dfbc" opacity=".36" stroke-width="2" d="M9 0v48M19 0v48M0 9h48M0 19h48"/><path stroke="#f7bf68" opacity=".54" d="M36 0v48M0 36h48"/>'],
      snow:[44,`<g stroke="#f2fcff" stroke-width="1.5" opacity=".48" fill="none" transform="translate(12 12)">${repeat(6,i=>`<path transform="rotate(${60*i})" d="M0 0V10M-3 5l3 2 3-2"/>`)}<circle cx="22" cy="22" r="2"/></g>`],
      stripes:[34,'<path d="M-17 34L17 0M17 34L51 0" stroke="#d92348" opacity=".16" stroke-width="10"/><path d="M-6 34L28 0M28 34L62 0" stroke="#bd2135" opacity=".22" stroke-width="2"/>'],
      stars:[39,shine(9,10,5,"#f5bb86")+shine(27,27,2.8,"#ffead2")],
      holly:[46,`<g opacity=".8">${[0,1].map(i=>`<g transform="translate(${12+22*i} ${11+23*i}) rotate(${i?27:-28})">
        <path d="M0 0Q-2-4-3-6Q-8-4-10-6Q-8 0-5-1Q-5 2 0 0M0 0Q3-5 5-4L10-6Q8-1 6-1Q6 2 0 0" fill="#518468"/>
        <circle r="2.5" fill="#b71936"/><circle cx="3" cy="2" r="2" fill="#ee5361"/></g>`).join("")}</g>${shine(32,11,3,"#d9a050")}${shine(12,35,3,"#d9a050")}`],
      lace:[56,`<g stroke="#affff1" stroke-width="1.25" stroke-linecap="round" opacity=".51" fill="none" transform="translate(28 28)">
        ${repeat(6,i=>`<path transform="rotate(${60*i})" d="M0 0V24M-4 15l4 4 4-4M-6 10l6 5 6-5M0 7L5 3 0 0"/>`)}
        <circle r="8"/></g>${shine(5,5,4,"#abf6eb")}`],
      brocade:[36,`<g stroke="#ffcb6e" stroke-width="1.1" fill="none" opacity=".53">
        ${[-1,0,1].map(i=>`<g transform="translate(0 ${i*36})"><path d="M0 36Q2 22 18 18Q34 22 36 36M0 30Q3 22 18 18Q33 22 36 30M-18 18Q-16 4 0 0Q16 4 18 18Q20 4 36 0Q52 4 54 18"/></g>`).join("")}</g>
        ${shine(18,29,4,"#edb857")}${shine(0,11,4,"#edb857")}${shine(36,11,4,"#edb857")}`]
    };
    const [size,art] = prints[kind];
    return `<pattern id="${id}" width="${size}" height="${size}" patternUnits="userSpaceOnUse">${art}</pattern>`;
  }
  function swatch(index) {
    const [,a,b,,,kind] = papers[index], id = "swatch"+index;
    return `<span style="background:linear-gradient(140deg,${a},${b})">${kind?svg(`<defs>${pattern(kind,id)}</defs><rect width="100%" height="100%" fill="url(#${id})"/>`,"0 0 100 70").replace("<svg ", '<svg preserveAspectRatio="xMidYMid slice" '):""}</span>`;
  }
  function paper(d) {
    const [,top,base,ink,foil] = papers[d.paper];
    const print = papers[d.paper][5];
    const soften = ["holly","lace","brocade"].includes(print);
    const id = "inner";
    const greeting = d.greeting.trim() || "Merry Christmas";
    const dust = repeat(96, i => {
      const x = 20 + i*97%320, y = 102 + (i*i*7 + i*17)%325;
      if ((x-180)**2 + Math.min(y-180,0)**2 > 159**2) return "";
      return `<circle cx="${x}" cy="${y}" r="${[1,1.5,2,.8,1.3][i%5]}" fill="${foil}" opacity=".5"/>`;
    });
    const flourishes = [[62,151,9],[108,123,5],[44,248,6],[85,211,7],[31,322,8],[49,409,5]];
    const sides = [1,-1].map(dir => `<g transform="translate(180 0) scale(${dir} 1) translate(-180 0)">
      ${flourishes.map(([x,y,r]) => shine(x,y,r,foil)).join("")}
      <g opacity=".62">${use("flake",55,192,29)}${use("flake",52,290,20)}</g>
      <path stroke="${foil}" stroke-width="1.3" fill="none" d="M26 422V453H61M27 453Q29 435 48 435Q45 453 27 453"/>
      <circle cx="27" cy="453" r="3" fill="${foil}"/></g>`).join("");
    return `<defs>${gradient(id,top,base)}${pattern(print,"print")}
      ${soften ? `<linearGradient id="paper-veil" x2="0" y2="1">
        <stop stop-color="${top}" stop-opacity=".97"/><stop offset=".22" stop-color="${top}" stop-opacity=".94"/>
        <stop offset=".35" stop-color="${top}" stop-opacity=".48"/><stop offset=".78" stop-color="${base}" stop-opacity=".48"/>
        <stop offset=".94" stop-color="${base}" stop-opacity=".97"/></linearGradient>` : ""}
      <path id="${id}-curve" d="M48 194A132 132 0 0 1 312 194"/>
      </defs>
      <path d="${arch()}" fill="url(#${id})"/>
      ${print?'<path d="'+arch(16)+'" fill="url(#print)"/>':""}
      ${soften?'<path d="'+arch(16)+'" fill="url(#paper-veil)"/>':""}
      <path d="${arch(9)}" fill="none" stroke="${foil}" stroke-width="1.5"/>
      <path d="${arch(14)}" fill="none" stroke="${foil}" stroke-width="1" stroke-dasharray="1 4" stroke-linecap="round"/>
      ${print?"":dust}<g opacity="${soften ? .66 : 1}">${sides}</g>
      <g fill="${ink}">
      ${text(greeting,d.font,[0,3].includes(d.font)?43:33,330,"",id+"-curve")}
      ${d.to.trim() ? text("To "+d.to.trim(),1,18,114,'x="180" y="95"') : shine(180,84,6,foil)}
      ${d.from.trim() ? text("From "+d.from.trim(),1,21,225,'x="180" y="454"') :
        shine(180,448,8,foil)+`<path d="M125 448h42m26 0h42" stroke="${foil}"/>`}
      </g>`;
  }

  // Each style shares the same anchors so ornaments stay on the branches when you change trees.
  const tiers = [[119,190,47],[145,233,70],[181,277,92],[216,325,112],[255,383,140]];
  function fir(index, id, only = null) {
    if (index>=12 && index<18) return CardStoryTrees.draw(index-12,id,tiers,only);
    if (index>=18 && index<24) return CardAtelierTrees.draw(index-18,id,tiers,only);
    if (index>=24 && index<forests.length) return WinterTrees.draw(index-24,id,tiers,only);
    if (index>=5) {
      const url = gallery.source(gallery.treeImage(index).src);
      return `<image x="40" y="116" width="280" height="296" preserveAspectRatio="none" href="${url}"/>`;
    }
    const [,light,mid,dark,edge] = forests[index];
    const branches = tiers.map(([tip,bottom,width],k) => {
      if (only !== null && k !== only) return "";
      const x = 180-width, y = bottom-(k+3)*3;
      if (index===1) {
        // Rounded loops of pink tissue, pinched at the middle.
        const loop = `M180 ${tip} C${180+width*.24} ${y+5} ${360-x+14} ${y-22} ${360-x} ${y}
          C${360-x-9} ${bottom+10} ${186+width*.19} ${bottom+2} 180 ${bottom-4}
          C${174-width*.19} ${bottom+2} ${x+9} ${bottom+10} ${x} ${y}
          C${x-14} ${y-22} ${180-width*.24} ${y+5} 180 ${tip}Z`;
        const scoring = repeat(13,i => {
          const t = (i-6)/7;
          return `<path d="M180 ${tip+8}Q${180+t*width*.34} ${y-9} ${180+t*width} ${bottom-6-t*t*9}" stroke="${edge}" opacity=".4" fill="none"/>`;
        });
        return `<path d="${loop}" fill="${dark}" transform="translate(0 6)" opacity=".5"/>
          <path d="${loop}" fill="url(#${id})" stroke="${light}" stroke-width="2"/>${scoring}`;
      }
      if (index===3) {
        // A stitched felt triangle with rows of little scallops.
        const triangle = `M180 ${tip} L${x} ${bottom}H${360-x}Z`;
        const hem = repeat(3,j => {
          const w = width*(1-.18*j)-9;
          return `<path d="M${180-w} ${bottom-10-(bottom-tip)*.18*j} ${repeat(8+k*2,()=>`q${w/(8+k*2)} 13 ${2*w/(8+k*2)} 0`)}" stroke="${edge}" stroke-width="2" fill="none"/>`;
        });
        return `<path d="${triangle}" fill="url(#${id})" stroke="${light}" stroke-width="2"/>${hem}`;
      }
      if (index===4) {
        // Sprigs curled down over the lower branches.
        const bough = `M180 ${tip} Q${180-width*.45} ${y} ${x} ${y+9}Q180 ${bottom+6} ${360-x} ${y+9} Q${180+width*.45} ${y} 180 ${tip}Z`;
        return `<path d="${bough}" fill="url(#${id})"/>` + repeat(2,side =>
          `<g transform="translate(180 0) scale(${side?-1:1} 1)" fill="none" stroke-linecap="round">
          ${repeat(7+k*2,i => {
            const t = i/(6+k*2);
            const branch = `M${width*t*.68} ${tip+(y-tip)*(.52+.26*t)}Q${width*t} ${y-4} ${width*t} ${bottom+5-t*t*11}`;
            return `<path d="${branch}" stroke="${mid}" stroke-width="10"/><path d="${branch}" stroke="${light}" stroke-width="3"/>`;
          })}</g>`);
      }
      const pleats = 8 + k*2;
      const point = i => {
        const x = (i/pleats)*2-1;
        return [Math.round(180+width*x),Math.round(bottom - (k+3)*3*x*x)];
      };
      let strips = "";
      for (let i=0;i<pleats;i++) {
        const [x,y] = point(i), [u,v] = point(i+1);
        const arc = `Q${(x+u)/2} ${(y+v)/2+12} ${u} ${v}`;
        strips += `<path d="M180 ${tip} L${x} ${y} ${arc}Z" fill="${i%2 ? dark:light}" opacity="${i%2 ? .23 : .3}"/>
          <path d="M${x} ${y} ${arc}" fill="none" stroke="${edge}" stroke-linecap="round" stroke-width="${index===2?9:1.6}" opacity=".87"/>`;
      }
      const curve = repeat(pleats, i => {
        const [x,y] = point(i), [u,v] = point(i+1);
        return `Q${(x+u)/2} ${(y+v)/2+12} ${u} ${v}`;
      });
      const outline = `M180 ${tip}L${point(0)}${curve}Z`;
      return `<path d="${outline}" transform="translate(0 5)" fill="${dark}" opacity=".5"/>
        <path d="${outline}" fill="url(#${id})"/>${strips}`;
    }).reverse().join("");
    // The 3D scene supplies a separate trunk behind the five moving paper layers.
    const trunk = only === null ? '<path fill="#a75b3d" d="M169 380h22v33h-22z"/>' : "";
    return `<defs>${gradient(id,dark,mid)}</defs>${trunk}${branches}`;
  }

  // Wider pendants need a little extra breathing room at the crown of a tree.
  const bulbCount = (kind,row) => kind>=9 ? 3+4*row : (6+4*row)*(kind===4 ? 2 : 1);
  // The paper preview and moving canvas use the very same brass fittings,
  // silhouettes and glass highlights. Each pair is a fill and an SVG path.
  function pendant(kind,odd,on,color) {
    const foil = on ? "#ffe4a2" : "#bc8e53", light = on ? "#fffde6" : "#e6d4aa";
    const hook = [foil,"M-.65 0H.65V5H-.65Z"];
    if (kind===9) return [
      hook, ["#954027","M-3 3H3V5C9 7 8 15 3 16H-3C-8 15-9 7-3 5Z"],
      [on ? color : "#b94734","M-3 5H3C8 7 8 13 3 15H-3C-8 13-8 7-3 5Z"],
      [on ? "#ffed9e" : "#d56846","M-.6 5H.6Q5 10 .6 15H-.6Q-5 10-.6 5"],
      ["#76281c70","M-6 8Q0 9 6 8V8.8Q0 10-6 8.8ZM-6 11Q0 12 6 11V11.8Q0 13-6 11.8Z"],
      [foil,"M-3.5 3H3.5V5H-3.5ZM-3 15H3V17H-3ZM0 16L1.3 21H-1.3Z"]
    ];
    if (kind===10) return [
      hook, ["#659f88","M0 6Q-6 7-8 1Q-1 1 0 6Q1 0 8 2Q6 7 0 6Z"],
      [foil,"M0 9A1.5 3 0 1 0 .01 9"],
      [on ? color : "#a9c5b9","M0 4C-5 4-4 10-7 14Q-4 16-1 13Q3 16 7 14C4 10 5 4 0 4Z"],
      [light,"M0 4C-3 7-2 11-3 14L0 17L3 14C2 11 3 6 0 4Z"],
      [foil,"M-2 4Q0 2 2 4L0 7Z"]
    ];
    if (odd) return [hook,[foil,"M0 3L2 8L7 10L2 12L0 17L-2 12L-7 10L-2 8Z"],
      [light,"M0 5L.7 10L0 14L-1 10Z"]];
    return [hook,[on ? color : "#c49358","M3 3A7.5 7.5 0 1 0 7 14C-1 17-4 7 3 3Z"],
      [light,"M-4 7Q-7 14 1 17Q-6 17-4 7M4 5L5 8L8 9L5 10L4 13L3 10L.5 9L3 8Z"]];
  }
  function bulb(kind,i,on,small=false) {
    const colors = garlands[kind];
    const color = on ? colors[1+i%(colors.length-1)] : "#d78e43";
    if (kind>=9) {
      const halo = on ? `<circle cy="10" fill="${color}" r="${small?9:12}" opacity=".24"/>` : "";
      return halo+pendant(kind,i%2,on,color).map(([fill,d])=>`<path fill="${fill}" d="${d}"/>`).join("");
    }
    if (kind>=3) {
      const shape = [
        '<ellipse cy="8" rx="4" ry="6"/><ellipse cy="6" cx="-1" rx="1" ry="2" fill="white"/>',
        '<circle r="4.1"/><circle r="1.5" cx="-1" cy="-1" fill="white"/>',
        '<circle cy="7" r="6"/><path d="M-4 4l2-1M0 3l2 1M3 9l-1 1" stroke="white" opacity=".8"/>',
        '<path d="M0 2l2.2 4.6 5.2.7-3.8 3.6.9 5.2L0 13.7l-4.6 2.4 1-5.2-3.8-3.6 5.2-.7Z"/>',
        `<path d="M0 2L4 8L0 ${i%2?15:20}L-4 8Z"/><path fill="white" d="M0 3v11L-3 8Z"/>`
      ][kind-3];
      const halo = !on || kind===4 ? "" : `<circle cy="8" fill="${color}" r="${small?7:10}" opacity=".28"/>`;
      return `<g fill="${color}">${halo}${kind!==4?'<path stroke="#d2984b" stroke-width="2.5" d="M0 0v5"/>':""}${shape}</g>`;
    }
    return `<path stroke="#724222" stroke-width="3" d="M0 0v5"/>
      ${on ? small?`<circle cy="7" r="7" fill="${color}" opacity=".23"/>`:'<circle cy="7" r="17" fill="url(#glow)"/>' : ""}
      ${kind===2 ? shine(0,8,9,color) : `<ellipse cy="7" rx="3.3" ry="4.6" fill="${color}" stroke="${on?"#fff9b8":"#a26430"}"/>`}`;
  }
  // Each row holds the low point, half-width and drop. Sit the two ends on
  // the actual cut edge of each silhouette, including narrow folds and wings.
  const standard = [[197,51,11],[279,94,18],[349,127,24]];
  const projected = scale => standard.map(([y,w,drop])=>[y,w*scale,drop]);
  const paperWires = projected(.83), photoWires = projected(.74);
  const pleatWires = [[196,37,18],[278,74,17],[365,94,13]];
  const fitted = {
    12: [[197,42,11],[279,79,18],[359,101,24]], // Gingerbread
    13: [[210,40,9],[270,70,19],[360,102,20]], // Aurora
    14: [[197,48,11],[279,81,18],[349,112,24]], // Velvet
    15: [[201,44,10],[279,79,18],[360,104,20]], // Lantern
    16: [[197,46,11],[284,77,18],[349,108,24]], // Alpine
    17: [[207,47,11],[270,77,19],[354,102,24]], // Magnolia
    18: [[197,42,11],[279,86,18],[349,121,24]], // Storybooks
    19: [[197,49,11],[279,86,18],[349,116,24]], // Peacock
    20: [[197,41,11],[274,77,18],[349,101,24]], // Quilt
    21: [[207,43,11],[274,76,18],[359,102,24]], // Glass
    22: [[202,46,11],[284,83,18],[339,112,24]], // Cranes
    23: [[212,40,11],[274,79,18],[365,105,20]], // Porcelain
    24: [[191,28,21],[275,71,22],[365,111,13]], // Forest fir
    25: [[191,28,21],[275,63,22],[373,108,12]], // Silver spruce
    26: [[186,23,21],[275,72,28],[365,111,15]]  // Nordic pine
  };
  function strands(tree,folded=false) {
    if (fitted[tree]) return fitted[tree];
    if (!folded) return standard;
    return tree===1 ? pleatWires : gallery.treeImage(tree) ? photoWires : paperWires;
  }
  function lights(on,kind,tree) {
    return `<defs><radialGradient id="glow"><stop stop-color="#fffcc0"/><stop offset=".35" stop-color="#ffcf55" stop-opacity=".6"/><stop offset="1" stop-color="#ffae39" stop-opacity="0"/></radialGradient></defs>` +
      (kind===8?"":strands(tree).map(([y,w,dy],k) => {
        const wire = `M${180-w} ${y-dy}q${w} ${dy*2} ${2*w} 0`;
        const n = bulbCount(kind,k);
        return `<path d="${wire}" stroke="#573618" stroke-width="2.6" fill="none"/><path d="${wire}" stroke="#fed285" stroke-width="1.4" fill="none"/>` +
          repeat(n,i=>{
            const t = (i+.5)/n*2-1, x = Math.round(180+w*t), b = Math.round(y-dy*t*t);
            return `<g transform="translate(${x} ${b}) rotate(${18*t})">${bulb(kind,i,on)}</g>`;
          });
      }).join(""));
  }
  function ornaments(d, edit = false, selected = -1) {
    return d.items.map(([id,x,y,w,a,note],i) => {
      const h = w * Math.min(1,gallery.pieces[id]?.ratio || 1);
      const tag = edit && note?.trim();
      const attr = edit ? `data-piece="${i}" role="button" tabindex="0" aria-label="${stickers[id]}${tag?", with note":""}" aria-pressed="${i === selected}"` : "";
      return `<g ${attr} transform="translate(${x} ${y}) rotate(${a})">
        ${edit ? `<rect x="${-w/2-4}" y="${-h/2-4}" width="${w+8}" height="${h+8}" rx="7" fill="transparent"/>` : ""}
        ${isStar(id) && d.lights ? `<circle r="${w*.82}" fill="url(#glow)" opacity=".8"/>` : ""}
        ${use(id,0,0,w)}${tag ? use("gift-tag",w*.3,-w*.28,Math.max(22,w*.47)) : ""}</g>`;
    }).join("");
  }
  function windowCover(d) {
    const title = d.greeting.trim() || "Merry Christmas";
    const foil = "url(#sl-foil)", ink = "#a21337";
    const pair = art => art + '<g transform="translate(356 0) scale(-1 1)">' + art + '</g>';
    const aperture = '<circle cx="178" cy="256" r="125"/>';
    const bough = `<path d="M125 395Q65 387 45 318" stroke="#b58034" stroke-width="1.6" fill="none"/>
      <path fill="#467762" d="M53 339Q39 334 39 315Q52 320 53 339M65 359Q46 358 38 342Q57 342 65 359M81 375Q74 359 78 349Q87 359 81 375M94 383Q70 386 62 374Q81 373 94 383"/>
      <path fill="#87a06a" d="M58 350Q54 334 60 326Q67 337 58 350M73 368Q57 371 43 361Q61 358 73 368M108 391Q94 384 95 367Q107 375 108 391M119 394Q96 404 83 392Q98 387 119 394"/>
      <g fill="#bf213d"><circle cx="64" cy="352" r="4.4"/><circle cx="72" cy="347" r="4.6"/><circle cx="75" cy="357" r="4.2"/><circle cx="90" cy="385" r="4.8"/></g>
      <path fill="#fff1cd" d="M63 349l-2 3 3-1M71 344l-2 3 3-1M74 354l-2 3 3-1M89 382l-2 3 3-1"/>
      <path fill="#a0153b" d="M178 388Q154 379 121 396L113 383 106 409Q144 394 178 400Z"/>
      <path fill="#da2b46" d="M178 388Q161 386 131 387Q105 386 86 400L103 403 97 416Q113 399 135 398Q163 400 178 393Z"/>
      <path fill="#ff7a79" d="M169 390Q119 385 96 398Q120 389 147 391Z"/>`;
    const stars = [[91,186,7],[83,223,4],[125,173,6],[86,239,5],[73,277,6],[109,252,3],[102,293,4]];
    const side = `<path fill="#c32946" d="M53 153C42 145 48 140 53 145C58 140 64 145 53 153Z"/>
      ${shine(38,190,8,"#c1872e")}${shine(26,257,4,"#bf7a34")}${shine(32,300,7,"#be8233")}
      ${shine(37,412,6,"#cb9237")}${shine(68,431,4,"#cb9237")}
      <path fill="none" stroke="#bd853b" stroke-width="1.3" d="M22 439V457H41M22 457Q20 444 35 444Q34 457 22 457"/>
      ${bough}`;
    return `<defs>
      ${gradient("sl-stock","#fffdf1","#f9edcf")}${gradient("sl-blush","#ef7398","#ffb0b8")}
      <linearGradient id="sl-foil" x2=".85" y2=".6">
        <stop stop-color="#ac5d24"/><stop offset=".23" stop-color="#f9cc6e"/><stop offset=".46" stop-color="#bd7323"/>
        <stop offset=".7" stop-color="#ffe395"/><stop offset="1" stop-color="#ae6325"/>
      </linearGradient>
      <path id="sl-greeting" d="M34 146Q178 4 322 146"/>
      <clipPath id="sl-hole">${aperture}</clipPath>
      </defs>
      <path d="${arch()}" fill="#9d1231"/>
      <path d="M0 478V180A177.5 177.5 0 0 1 355 180V478Z" fill="url(#sl-stock)"/>
      <path d="M10 467V180A168 168 0 0 1 346 180V467Z" stroke="${foil}" stroke-width="1.5" fill="none"/>
      <path d="M16 202V180A162 162 0 0 1 340 180V202" stroke="#d4a754" stroke-dasharray=".5 5" stroke-linecap="round" stroke-width="1.5" fill="none"/>
      <g fill="${ink}">
        ${text(title,d.font,[0,3].includes(d.font)?45:34,283,"","sl-greeting")}
        ${d.to.trim() ? text("To "+d.to.trim(),1,22,158,'x="178" y="113"') : use("heart",178,103,16)}
        ${d.from.trim() ? text("From "+d.from.trim(),1,24,242,'x="178" y="449"') : shine(178,442,9,"#bd8139")+'<path stroke="#bd8139" d="M124 442h38m32 0h38"/>'}
      </g>
      ${shine(178,34,7,"#cd8d36")}
      <circle cx="178" cy="256" r="131" stroke="${foil}" stroke-width="2" fill="none"/>
      <circle cx="178" cy="256" r="127.8" stroke="#be8039" stroke-width="1.4" stroke-linecap="round" stroke-dasharray=".5 5" fill="none"/>
      <g clip-path="url(#sl-hole)">
        <g fill="#bb365f">${aperture}</g>
        <circle cx="180" cy="260" r="124" fill="url(#sl-blush)"/>
        ${pair(stars.map(([x,y,r])=>shine(x,y,r,"#fff9d7")).join(""))}
        ${repeat(43,i=>`<circle fill="#fff7dc" opacity=".76" r="${1+i%3*.55}" cx="${63+i*113%237}" cy="${142+i*79%219}"/>`)}
        <g transform="translate(56.5 80) scale(.675)">${fir(d.tree,"sl-pine")}${ornaments({...d,lights:false})}</g>
      </g>
      ${pair(side)}${use("bow",178,395,66)}`;
  }

  const covers = [{name:"Window",draw:windowCover}, ...cardCovers({arch,text,use,gradient,shine,repeat})];
  const cover = d => covers[d.cover].draw(d);
  function sparkles() {
    return repeat(35, i => shine((i*167+13)%596, (i*i*31+5*i+44)%548, [4,7,11,3,6][i%5], "#fffaf1"));
  }
  return {stickers,forests,papers,scenes,fonts,garlands,svg,paper,fir,ornaments,lights,cover,sparkles,tiers,strands,
    covers,classic,isGift,isStar,isStrand,hasLit,maxSize,swatch,bulb,ready:gallery.ready,backgrounds,darkScene,snowSizes,snowAmounts,fontStyle,
    snowflake,snowCrystals,flurry,evenings,backgroundLayer,bulbCount,pendant};
})();
