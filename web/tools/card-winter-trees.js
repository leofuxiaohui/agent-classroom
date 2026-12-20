// Five tiers of cut paper. Each layer owns its inks and cutouts, so the
// same drawing can be printed as one tree or folded into the 3D card.
const WinterTrees = (() => {
  "use strict";
  const names = ["Forest fir","Silver spruce","Nordic pine"];
  const palettes = [
    ["#0a3630","#15513e","#296949","#448158","#79a264","#b2c57a"],
    ["#1d3f51","#2e586a","#467484","#6494a1","#92b8bd","#d3e4df"],
    ["#143c3c","#1c5550","#316e5e","#468976","#80a995","#aed2ac"]
  ];
  const round = n => Math.round(n*100)/100;
  const path = (fill,d) => `<path fill="${fill}" d="${d}"/>`;
  const stamp = (id,x,y,a,w,h=w) =>
    `<use href="#${id}" transform="translate(${round(x)} ${round(y)}) rotate(${round(a)}) scale(${round(w)} ${round(h)})"/>`;
  const group = (id,body) => `<g id="${id}">${body}</g>`;

  // A spray of fir needles. The two sides of the crease catch different light.
  function spray(ink,shade,airy) {
    const upper = airy ?
      "M0 0Q3-7 9-7L6-3L16-9L12-4L22-7L17-3L28-4L23-1L33 0" :
      "M0 0Q5-7 12-8L9-5L19-9L16-5L25-7L21-3L30-4L27-2L35 0";
    const lower = airy ?
      "L24 2L26 5L18 3L22 7L12 4L16 8L6 4L8 7Q3 6 0 0" :
      "L26 2L29 4L22 4L24 7L14 5L17 8L7 5L10 7Q3 6 0 0";
    return path(ink[shade],upper+lower) + path(ink[shade+1],upper+"Q16-2 0 0") +
      path(ink[shade+2],"M2 0Q12-2 29 0Q15-.8 2 0M14-1L20-4L17-1M9-1L13-4L11-1");
  }

  // The side branches bow under their own weight, then turn up at the tips.
  function bough(id,shade,airy,icy) {
    const sprig = (x,y,a,w,h,light=0)=>stamp(id+"-s"+(shade+light),x,y,a,w,h);
    let body = path(airy?"#74513b":"#143f35","M0-3Q46 16 89 5Q50 19 0 3Z");
    if (airy) {
      body += sprig(10,3,43,.91,.58)+sprig(27,7,38,.95,.7)+sprig(47,9,26,.8,.65)+
        sprig(64,9,10,.78,.62)+sprig(16,6,-29,.91,.7,1)+sprig(45,10,-36,.86,.68,1)+
        sprig(68,8,-18,1,.8,1)+sprig(56,11,-5,.65,.51,1);
    } else {
      body += sprig(3,1,50,1.01,1.25)+sprig(18,5,41,1.11,1.25)+sprig(35,9,42,1,1.22)+
        sprig(51,10,29,.99,1.11)+sprig(66,10,15,.85,.93)+sprig(7,2,-12,.92,1.22,1)+
        sprig(25,8,-23,.97,1.21,1)+sprig(44,10,-26,.93,1.05,1)+sprig(61,9,-14,1,.98,1)+
        sprig(75,8,-14,.82,.76,1)+sprig(12,5,22,.96,.94,1)+sprig(32,8,17,1,.85,1)+
        sprig(54,11,8,.9,.9,1);
    }
    if (icy && shade) {
      body += path("#a0c0d1","M4 1Q9-9 17-7Q24-11 35-5Q53-8 59 1Q64-1 73 1T91 2Q88 9 81 9Q75 15 66 11Q59 16 54 13Q42 18 37 12Q22 12 19 7Q6 10 4 1")+
        path("#dceaf2","M4 0Q7-9 17-8Q24-12 35-6Q54-10 59-1Q66-3 73-1T94-1Q91 8 79 6Q73 12 66 8Q59 14 54 9Q42 15 37 9Q22 10 19 5Q7 8 4 0")+
        path("#fffdf7","M4 0Q9-10 17-8Q24-13 35-6Q51-11 59-1Q66-4 73-1T94-1Q83 3 74 2Q65 0 58 4Q46-1 39 3Q27-2 19 1Q12-2 4 0");
      body += path("#d8e6ee","M32 18Q39 13 43 18Q47 23 40 22ZM59 21Q63 17 69 20Q70 23 59 21");
    }
    return body;
  }

  function cone() {
    return path("#603c30","M0-3Q-1-1-2 1C-10 5-4 17 0 19C5 16 9 4 2 1L1-3Z")+
      path("#b8784c","M-5 5Q-6 1 0 1L-2 6M0 1Q5 1 5 5L2 6M-6 6L-2 7L-4 10M-2 7L0 4L3 7L0 11M2 8L5 6Q6 10 4 11M-4 10L0 12L-2 15M0 12L3 10L2 15M-1 15L2 15L0 17")+
      path("#edd19d","M-5 5L-3 2L-3 4M-2 7L0 5L2 7M1 13L3 11L2 13M-4 11L-1 12L-3 13");
  }

  function draw(index,prefix,tiers,only=null) {
    const id = `${prefix}-winter-${index}-${only??"all"}`;
    const icy = index===1, airy = index===2, ink = palettes[index];
    const defs = [0,1,2,3].map(n=>group(id+"-s"+n,spray(ink,n,airy))).join("")+
      [0,1,2].map(n=>group(id+"-b"+n,bough(id,n,airy,icy))).join("")+
      (airy ? group(id+"-cone",cone()) : "");
    const trunk = only===null ?
      path("#75442d","M170 408L179 142H181L190 408Z")+
      path("#b16e47","M172 408L179 142L176 408Z")+
      path("#593322","M181 406L183 376L183 402M185 399L186 385L188 407Z") : "";
    function layer(k) {
      const [tip,end,width] = tiers[k];
      const w = width * (icy ? .88 : airy ? .98 : 1);
      const h = end-tip;
      const root = k===0 ? 24 : h*.33;
      const taper = (.51+.11*k)*(icy?1.24:1);
      // The folded tree needs a short piece of the stem on each hinge.
      const t = k ? 6 : root;
      let out = only===null ? "" :
        path("#75442d",`M-${2+k} ${h-11}L-${1+k} ${t}H${1+k}L${2+k} ${h-11}Z`);
      if (!k) {
        out += stamp(id+"-s2",0,29,-89,.92,.78)+stamp(id+"-s1",0,26,-59,.63,.51)+
          stamp(id+"-s2",1,31,-126,.73,.69);
      }
      // Work from the shaded branches at the back to the tips nearest the viewer.
      function branch(side,shade,start,x,y,weight=1) {
        const a = Math.atan2(y-start,x)*180/Math.PI;
        const len = Math.hypot(x,y-start)/100;
        return `<g transform="scale(${side} 1)">${stamp(id+"-b"+shade,0,start,a,len,taper*weight)}</g>`;
      }
      for (const side of [-1,1]) {
        const drift = side*[3,-5,2,4,-3][k];
        if (airy) {
          out += branch(side,0,root+5,w*.81,h-10+drift);
          out += branch(side,1,root+12,w*(1-drift*.012),h-29+drift,.93);
          out += branch(side,2,root+6,w*.66,h-40-drift,.73);
        } else {
          out += branch(side,0,root-5,w*.86,h-26+drift,1.1);
          out += branch(side,0,root+6,w*.88,h-6+drift,1.02);
          out += branch(side,1,root,w*(1+drift*.007),h-(icy?17:22)+drift);
          out += branch(side,icy?1:0,root-2,w*.63,h-34-drift,.91);
        }
      }
      for (const side of [1,-1]) {
        const drift = side*(k%2?-5:4);
        out += branch(side,side<0?2:1,root+7,w*(.63+drift*.008),h-(airy?28:13)+drift,1.13);
        out += branch(side,1,root+6,w*(.34-drift*.009),h-(airy?13:6)-drift);
      }
      const near = k%2 ? -1 : 1;
      if (icy) {
        out += branch(near,0,root+6,w*.19,h-5);
        out += branch(-near,1,root+9,w*.17,h-11,1.04);
        out += stamp(id+"-s2",-near*3,h-19,92+k*4,.55,.76);
      } else {
        out += branch(near,k%2?1:2,root+1,w*(airy ? .28 : .17),h-(airy?8:3),1.16);
      }
      out += stamp(id+"-s2",0,root+5,-65,.74,.77)+stamp(id+"-s2",0,root+5,-136,.55,.82);
      if (icy) {
        out += path("#ccdee9",`M-10 ${root}q6-6 12-3q6-2 9 4q-4 6-12 5q-11 1-9-6`);
        out += path("#f8fcfc",`M-11 ${root}q3-6 9-5q7-2 13 6q-7-3-15 1q-6 0-7-2`);
        out += stamp(id+"-s1",7,root-4,-57,.37,.38);
      }
      if (airy && k>0) {
        const side = k%2?1:-1;
        out += stamp(id+"-cone",side*w*.74,h-24,8*side,.68+k*.08);
        if (k>2) out += stamp(id+"-cone",-side*w*.49,h-26,-17*side,.84);
      }
      return `<g transform="translate(180 ${tip})">${out}</g>`;
    }
    return `<defs>${defs}</defs>${trunk}${only===null?tiers.map((_,i)=>layer(tiers.length-1-i)).join(""):layer(only)}`;
  }
  return {names,draw};
})();
