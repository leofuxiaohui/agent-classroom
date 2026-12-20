// Die-cut layers in the same coordinates as the ornaments. Each tier can also
// be printed on its own so the paper stage can fold and light it independently.
const CardStoryTrees = (() => {
  "use strict";
  const repeat = (n, f) => Array.from({length:n}, (_,i)=>f(i)).join("");
  const pair = art => art + `<g transform="scale(-1 1)">${art}</g>`;
  const round = n => Math.round(n*100)/100;
  const sparkle = (x,y,r,color="#fff8cd") => `<path transform="translate(${x} ${y}) scale(${r})"
    d="M0-1Q.07-.05.7 0Q.07.05 0 1Q-.07.05-.7 0Q-.07-.05 0-1" fill="${color}"/>`;
  const dot = (x,y,r,color) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;

  function gingerbread({paint, k, width:w, height:h}) {
    const crumb = paint("biscuit","#8a351d #cd5c25 #d5823e #efad56 #b95222");
    const icing = paint("icing","#fcdfa0 #ffffef #fff8ce #efbd7a");
    const n = k+5;
    const hem = (inset, y, depth) => {
      const r = (w-inset)/n;
      return `M${inset-w} ${y}`+repeat(n,i=>{
        const x = round((2*i+1-n)*r);
        return `Q${x} ${depth} ${round(x+r)} ${y}`;
      });
    };
    const biscuit = hem(2,-11,3) + `C${w+6} -26 21 ${18-h} 6 ${5-h}Q0 ${-h-3} -6 ${5-h}C-21 ${18-h} ${-w-6} -26 ${2-w} -11Z`;
    const trim = hem(8,-14,-7)+`Q${w-14} -24 0 ${12-h}Q${14-w} -24 ${8-w} -14`;
    const swirl = hem(16+k,-25,-14);
    const pearls = repeat(n,i=>{
      const x = round((w-14)*((i+.5)*2/n-1));
      return `<g transform="translate(${x} -13)">
        <circle r="3.7" fill="#974022"/><circle cy="-1" r="3.5" fill="${i%2 ? "#239580" : "#d62648"}"/>
        <circle cx="-.7" cy="-2.3" r="1.15" fill="#fff5d9"/></g>`;
    });
    return `<path d="${biscuit}" fill="#69201c" transform="translate(0 4)"/>
      <path d="${biscuit}" fill="${crumb}" stroke="#a3431a" stroke-width="1.5"/>
      <path d="${trim}${swirl}" stroke="#a75022" stroke-width="5" fill="none" transform="translate(0 2)"/>
      <path d="${trim}${swirl}" stroke="${icing}" stroke-width="3.8" fill="none"/>
      <path d="${trim}${swirl}" stroke="#fffdf0" stroke-width="1.1" fill="none" transform="translate(0 -1)"/>
      ${pearls}
      ${repeat(n-1,i=>dot(round((w-16-k)*(2*(i+1)/n-1)),-30,1.7,"#fff9e1"))}
      ${repeat(2*k+2,i=>{
        const x = round((w-36)*(2*i/(2*k+1)-1));
        return dot(x,-36+(i%2)*3,1,"#d27735")+dot(x+1,-35+(i%2)*3,.8,"#ffe197");
      })}
      <path d="M0-28C-18-39-4-47 0-40C4-47 18-39 0-28Z" fill="#e22440" stroke="#fff2c4" stroke-width="2"/>`;
  }

  function aurora({paint,k,fan}) {
    const sky = paint("sky","#254487 #20528d #1d879b #235994 #49338e");
    const silk = paint("silk","#8f62de #87daff #4fe3c8 #8bffb3 #5ceddf #6d85f0 #db9be8",true);
    const edge = paint("edge","#ebbcff #a5faff #faffde #8aecea #cea8fe",true);
    const trail = "M0-100C-8-46-51-39-97-31C-63-4-29-22 18-15Q77-6 98-44C46-19 32-64 0-100Z";
    const moon = `<path d="M7-7A10 10 0 1 0 7 7A8 8 0 0 1 7-7" fill="#fffada"/>`;
    return fan(`<path d="${trail}" fill="#232365" transform="translate(0 3) scale(.94 1)"/>
      <path d="${trail}" fill="${sky}"/>
      <path d="M-97-31C-17-36-42-78 44-38Q75-24 98-44Q77-6 18-15C-29-22-63-4-97-31Z" fill="${silk}"/>
      <path d="M-97-31C-12-20-22-81 98-44C27-55-41-5-97-31Z" fill="${edge}" opacity=".7"/>
      <path d="M-97-31C-50 2 54-71 98-44C49-51-31 10-97-31Z" fill="${edge}"/>
      <path d="M-92-27C-23-2 40-56 97-42C48-34-19 17-92-27Z" fill="${sky}"/>
      <path d="M-92-28C-47 14 35-53 97-43" fill="none" stroke="${edge}" stroke-width="2.5"/>
      ${pair(sparkle(25,-43,6)+sparkle(52,-31,3)+dot(39,-34,1.7,"#ffffff"))}
      ${k ? "" : `<g transform="translate(0 -60) scale(1.7 1.15)">${moon}</g>`}`, k%2 ? -1 : 1);
  }

  function velvet({paint,fan}) {
    const ribbon = paint("ribbon","#770d2a #ed3551 #ff6060 #c30037 #650c31",true);
    const edge = paint("rim","#c97935 #ffdc76 #fff7b7 #e7a645 #ffec9a",true);
    const fold = paint("crease","#630824 #c30433 #ff5a59 #a1002d");
    const loop = "M0-37C44-58 80-76 92-40C105-3 77-2 47-13Q21-22 0-37Z";
    return fan(`<path d="M0-100Q53-38 81-33L71-2L47-14L35-3L0-21L-35-3L-47-14L-71-2L-81-33Q-53-38 0-100" fill="${fold}"/>
      ${pair(`<path d="M0-89Q9-65 35-48L27-46Z" fill="${edge}" opacity=".75"/>
        <path d="M0-48Q30-25 71-2L46-10L33-2Z" fill="${ribbon}" stroke="#f9af5e"/>
        <path d="${loop}" fill="#690c29" transform="translate(0 3)"/>
        <path d="${loop}" fill="${ribbon}" stroke="${edge}" stroke-width="2"/>
        <path d="M5-37Q72-62 84-40Q59-54 5-37" fill="#ffb08b"/>
        <path d="M7-35Q72-16 83-43C102-1 53-7 7-35" fill="${fold}" stroke="${edge}" stroke-width="1.6"/>
        <path d="M12-30Q86-1 82-32Q60-18 12-30" fill="#680021"/>
        <path d="M7-34Q41-28 64-38Q50-24 7-34" fill="#f98b7b"/>`)}
      <path d="M-10-49Q0-55 10-49L11-21Q0-16-11-21Z" fill="${fold}" stroke="${edge}" stroke-width="1.6"/>
      <path d="M0-47L7-34L0-21L-7-34Z" fill="${edge}"/>
      ${sparkle(0,-34,6,"#fff")}`);
  }

  function lantern({paint,k,width:w,height:h}) {
    const foil = paint("foil","#955132 #ffc458 #fff5ae #ef9b32 #fff2ad #c1701c",true);
    const glow = paint("gold","#ffc049 #fffbd4 #ffe677 #efa439");
    const shade = paint("shade","#512148 #811a48 #c5532b");
    const n = 2*k+5, step = 2*(w-10)/n;
    const roof = `M0 ${-h}Q${w*.47} -39 ${w-2} -39Q0 -24 ${2-w} -39Q${-w*.47} -39 0 ${-h}Z`;
    return `<path d="M${8-w}-40H${w-8}L${w-10}-11Q0 5 ${10-w}-11Z" fill="${glow}" stroke="${shade}" stroke-width="3"/>
      ${repeat(n,i=>{
        const u = (i+.5)*2/n-1;
        return `<g transform="translate(${round(u*(w-10))} ${round(-7*u*u)})">
          <path d="M-4-7V-16Q-4-21 0-23Q4-21 4-16V-7Z" fill="#fffbdf" stroke="#d08125" stroke-width="1.1"/>
          <path d="M0-21V-7M-4-15H4" stroke="#efb440"/>
          <path d="M${round(step/2)} -30v24" stroke="#a75427" stroke-width="2"/></g>`;
      })}
      <path d="M${5-w} -13Q0 2 ${w-5}-13L${w-8}-7Q0 9 ${8-w}-7Z" fill="${foil}" stroke="#ae4c2c"/>
      <path d="${roof}" fill="${shade}" stroke="${foil}" stroke-width="3"/>
      <path d="M${2-w} -39Q0 -20 ${w-2} -39" fill="none" stroke="${foil}" stroke-width="3"/>
      ${repeat(n,i=>{
        const t = (i+.5)*2/n-1;
        return sparkle(round(t*(w-16)*.74),round(-40-5*(1-t*t)),i%2?4:6);
      })}
      ${pair(`<path d="M0 ${-h}Q${w*.18} -46 ${w*.59} -34" fill="none" stroke="${foil}" stroke-width="2"/>`)}`;
  }

  function alpine({paint,k,width:w,height:h}) {
    const pine = paint("pine","#092742 #0a6059 #076564 #299e7b #033f4a");
    const snow = paint("snow","#ffffff #cce4f1 #f7ffff #b0daeb");
    const n = 5 + k*2, half = (w-2)/n;
    const edge = i => round(-w+2+i*2*half);
    const drift = i => round(-30-11*Math.pow(i*2/n-1,2) + [1,-2,0,3][(i+k)%4]);
    const needles = repeat(n,i=>{
      const x = round(edge(i)+half), y = drift(i)+27;
      const skew = round(x/w*35);
      return `<g transform="translate(${x} ${y}) skewX(${skew})">
        <path d="M0-48L-15-14L-10-15L-13-8L-6-12L-8-3L-3-8L0 0L3-7L8-3L6-11L11-8L9-15L14-13Z" fill="${pine}"/>
        <path d="M-7-8L0-16L6-9M0-16V-6M-9-15L0-22L7-16" stroke="#a6edc0" stroke-width="1.5" opacity=".55" fill="none"/>
        <circle r="1.5" cx="4" cy="-11" fill="white"/></g>`;
    });
    const cap = `M${edge(0)} ${drift(0)}`+repeat(n,i=>{
      const a = edge(i), y = drift(i), x = round(a+half);
      return `C${a} ${y+9} ${x} ${y+14} ${edge(i+1)} ${drift(i+1)}`;
    })+`C${w-9} -52 17 ${19-h} 4 ${5-h}Q0 ${-h-3} -4 ${5-h}C-17 ${19-h} ${9-w} -53 ${edge(0)} ${drift(0)}Z`;
    return `<path d="M0 ${-h}L${2-w} -31Q0 8 ${w-2} -31Z" fill="${pine}"/>
      ${needles}<path d="${cap}" fill="#265273" opacity=".62" transform="translate(0 6)"/>
      <path d="${cap}" fill="${snow}" stroke="#f6fffc" stroke-width="2"/>
      ${repeat(n-1,i=>dot(round(edge(i+1)-3),drift(i+1)+4,1.5,"#fff"))}`;
  }

  function magnolia({paint,k,fan}) {
    const light = ["#fffcde","#ffdfce","#ffaca7","#ff8f9c","#ea6990"][k];
    const shade = ["#f6a075","#ed777d","#d04172","#ba2d64","#7e1c5a"][k];
    const petal = paint("petal"+k,shade+" "+shade+" "+light);
    const rim = paint("rim","#ffeab2 #fffaec #eca453",true);
    const bloom = `<path d="M0-96C10-55 58-51 98-34C87-21 78-15 53-16C35-14 9-54 0-96" fill="${petal}" stroke="${rim}" stroke-width="1.5"/>
      <path d="M0-80C9-42 49-36 70-13Q17 2 0-80Z" fill="${petal}" stroke="${rim}" stroke-width="1.5"/>
      <path d="M0-75Q6-38 38-10Q1-4 0-65Z" fill="${petal}" stroke="${rim}" stroke-width="1.5"/>`;
    return fan(`<path d="M0-100Q30-47 92-31Q14 9-92-31Q-30-47 0-100Z" fill="${shade}" transform="translate(0 4)"/>
      ${pair(bloom)}
      <path d="M0-100C21-65 22-21 0-4C-22-21-21-65 0-100Z" fill="${petal}" stroke="${rim}" stroke-width="1.5"/>
      <path d="M0-99Q17-35 0-5Z" fill="#fff7cc" opacity=".35"/>
      ${pair(sparkle(71,-29,5)+dot(41,-21,2,"#fff4be"))}`);
  }

  const artists = [gingerbread,aurora,velvet,lantern,alpine,magnolia];
  function draw(index,id,tiers,only=null) {
    const defs = new Map();
    function paint(name, palette, across=false) {
      const key = id+"-"+name;
      if (!defs.has(key)) {
        const colors = palette.split(" ");
        const stops = colors.map((color,i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${color}"/>`);
        defs.set(key,`<linearGradient id="${key}" x2="${across?1:0}" y2="${across?0:1}">${stops.join("")}</linearGradient>`);
      }
      return `url(#${key})`;
    }
    const trunk = only===null ? `<path d="M169 352h22v56h-22Z" fill="${paint("trunk","#793923 #c97641 #814023",true)}"/>` : "";
    const layers = tiers.map(([top,bottom,width],k)=>{
      if (only!==null && k!==only) return "";
      const height = bottom-top;
      // Ribbon and petal patterns use the full width of each tier.
      const fan = (body,dir=1)=>`<g transform="scale(${dir*width/100} ${height/100})">${body}</g>`;
      const art = artists[index]({paint,fan,k,width,height});
      return `<g transform="translate(180 ${bottom})" stroke-linejoin="round" stroke-linecap="round">${art}</g>`;
    }).reverse().join("");
    return `<defs>${[...defs.values()].join("")}</defs>${trunk}${layers}`;
  }
  return {names:["Gingerbread","Aurora","Velvet","Lantern","Alpine","Magnolia"],draw};
})();
