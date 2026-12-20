// Each tree is five independent cuts of paper. The card uses all five together,
// and the pop-up player asks for one at a time to mount on its moving folds.
const CardAtelierTrees = (() => {
  "use strict";
  const names = ["Storybooks", "Peacock", "Starlit quilt", "Cathedral glass", "Paper cranes", "Delft porcelain"];
  const repeat = (n,fn) => Array.from({length:n},(_,i)=>fn(i)).join("");
  const mirror = art => art+`<g transform="scale(-1 1)">${art}</g>`;
  const stamp = (id,transform) => `<use href="#${id}" transform="${transform}"/>`;
  function silk(id,colors,vertical=false) {
    return `<linearGradient id="${id}" ${vertical?'x2="0" y2="1"':""}>
      ${colors.map((c,i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${c}"/>`).join("")}
    </linearGradient>`;
  }

  // Leather bindings with gilded raised bands, deckled pages and silk bookmarks.
  function books(id) {
    const leather = ["#a92a3c","#1a5761","#cb5433","#473559","#9f2341","#32877a","#183755","#bb3534","#195853"];
    const defs = silk(id,["#b97029","#fff7bd","#ebb963","#fff1b2","#b56f1b"])+
      silk(id+"-leaves",["#b87838","#ffefbf","#ffdb8a","#b66229"],true)+
      `<g id="${id}-rose" fill="#ffdf87"><path d="M0-7 2-2 9 0 2 2 0 7-2 2-9 0-2-2Z"/>
        ${mirror('<path d="M11 0Q16-6 23-3Q16 2 11 0M11 1Q17 0 20 5Q12 4 11 1"/>')}
      </g>`;
    function book(i,w,y,h) {
      const pages = i===1 || i===4 || i===8;
      const color = leather[i], a = w*.87;
      return `<g transform="translate(0 ${y}) scale(${i%3===1?-1:1} ${h/24})">
        <rect x="-${w}" width="${w*2}" height="24" rx="5" fill="#4f1c2a"/>
        <rect x="-${w}" width="${w*2}" height="21" rx="5" fill="${color}"/>
        <path d="M${4-w} 3H${w-4}" stroke="#ffcf8e" stroke-width="2" opacity=".55"/>
        <path d="M${4-w} 19H${w-4}" stroke="#240b26" stroke-width="3" opacity=".3"/>
        ${pages ? `<path d="M${10-w} 4H${w-3}q-4 7 0 13H${10-w}q-7-7 0-13" fill="url(#${id}-leaves)"/>
          <path d="M${18-w} 9H${w-7}M-8 13H${w-11}" stroke="#c78b49" opacity=".7"/>
          <path d="M${w*.43} 6h13l-2 30-6-5-7 5Z" fill="#ad1738" stroke="#f6b767"/>` :
          mirror(`<rect x="${a-3}" y="1" width="5" height="20" rx="1" fill="url(#${id})"/>
          <path d="M${a-7} 2v18M${a+5} 2v18M24 11H${a-12}" fill="none" stroke="#f4c060" stroke-width="1.4"/>`)
          +stamp(id+"-rose","translate(0 11)")}
        </g>`;
    }
    return {defs,cut(k,w,h,step) {
      if (!k) return `${book(0,w,h-29,29)}
        <g transform="translate(0 ${h-28})">
          ${mirror(`<path d="M0-9Q12-17 36-14L43-9 38-3Q20-6 0 1" fill="#78372b"/>
          <path d="M0-2Q8-18 38-13L32-34Q12-32 0-16Z" fill="url(#${id}-leaves)"/>
          <path d="M0-3Q16-25 37-19L26-43Q9-37 0-17Z" fill="#fff5cc" stroke="#d29843"/>
          <path d="M5-15Q11-25 25-28M5-20Q13-30 23-33" fill="none" stroke="#cb9a59" stroke-width="1.5"/>`)}
        </g>`;
      const middle = h-step*.52;
      return book(2*k,w,middle,step*.52+1)+book(2*k-1,w-10,h-step-2,step*.48+3);
    }};
  }

  function peacock(id) {
    const veins = repeat(12,i=>`M0 ${39+i*5} Q11 ${43+i*5} ${18-.25*(i-6)**2} ${30+i*5}`);
    const defs = silk(id,["#082956","#137680","#4acb9e","#0e8493","#11385c"])+
      `<g id="${id}-eye">
        <path d="M0 0C0 26 22 45 20 66Q19 90 0 100Q-19 90-20 66C-22 45 0 26 0 0" fill="url(#${id})" stroke="#105460" stroke-width="1.5"/>
        ${mirror(`<path d="${veins}" stroke="#9ef6bf" fill="none" opacity=".64"/>`)}
        <path d="M0 14V73" stroke="#ffe389" stroke-width="1.4"/>
        <path d="M0 48C20 68 16 84 0 92C-16 84-20 68 0 48" fill="#ffcf57" stroke="#0e5449"/>
        <path d="M0 57C14 73 10 82 0 87C-10 82-14 73 0 57Z" fill="#143879"/>
        <path d="M0 65L2 72L6 75L2 77L0 83L-2 77L-6 75L-2 72Z" fill="#68ddd8"/>
        <path d="M-12 82Q0 107 12 82" fill="none" stroke="#b3ffe8" stroke-width="1.6"/>
      </g>`;
    return {defs,cut(k,w,h) {
      const n = k+1, thick = .78+k*.09;
      const feather = i => {
        const t = i/n, x = t*(w-3), y = h-(13+6*k)*t*t;
        const angle = -Math.atan2(x,y)*180/Math.PI;
        return stamp(id+"-eye",`rotate(${angle.toFixed(2)}) scale(${thick} ${(Math.hypot(x,y)/100).toFixed(3)})`);
      };
      return `<path d="M0 0L${.92*w} ${h*.68}Q0 ${h*1.15} ${-.92*w} ${h*.68}Z" fill="#096569"/>
        ${repeat(n,i=>feather(n-i)+feather(i-n))}${feather(0)}`;
    }};
  }

  // Sawtooth-star patchwork. The two fabrics alternate between rows.
  function quilt(id) {
    const defs = ["#a82440","#18746c"].map((color,n)=>`<pattern id="${id}${n}" width="64" height="64" patternUnits="userSpaceOnUse" x="32" y="1">
      <rect width="64" height="64" fill="${color}"/>
      <path d="M0 0H16L0 16ZM48 0H64V16ZM0 48V64H16ZM48 64H64V48Z" fill="${n?"#49b7a3":"#eb5d6a"}"/>
      <path d="M16 4L32 16L48 4V16H60L48 32L60 48H48V60L32 48L16 60V48H4L16 32L4 16H16Z" fill="#fff2d9"/>
      <path d="M32 10L54 32L32 54L10 32Z" fill="${n?"#df435c":"#288881"}"/>
      <path d="M32 19L36 28L45 32L36 36L32 45L28 36L19 32L28 28Z" fill="#ffcd64"/>
      <path d="M1 1H63V63H1Z M32 12L52 32L32 52L12 32Z" fill="none" stroke="#fff0cf" stroke-width="1.5" stroke-dasharray="4 3"/>
    </pattern>`).join("");
    return {defs,cut(k,w,h) {
      const d = "M0 0C-31 4-64 55-130 80Q-153 96-115 105Q-99 120-77 113Q-52 132-32 121Q0 135 32 121Q52 132 77 113Q99 120 115 105Q153 96 130 80C64 55 31 4 0 0Z";
      return `<g transform="scale(${w/142} ${h/128})">
        <path d="${d}" transform="translate(0 4)" fill="#632135"/>
        <path d="${d}" fill="url(#${id}${k%2})" stroke="#ffd4ac" stroke-width="3"/>
        <path d="${d}" transform="translate(0 6) scale(.94 .89)" stroke="#fff2c7" fill="none" stroke-width="2" stroke-dasharray="5 4"/>
      </g>`;
    }};
  }

  function glass(id) {
    const defs = silk(id,["#171849","#3849ad","#4d8dc9","#37197a","#181842"])+
      silk(id+"-a",["#3364ae","#87fbf1","#0db0c6","#5b428b"],true)+
      silk(id+"-b",["#be1865","#ec4587","#ff963c","#ffc865"],true);
    return {defs,cut(k,w,h) {
      return `<g transform="scale(${w/142} ${h/128})" stroke="#222044" stroke-width="2.6" stroke-linejoin="round">
        <path d="M0 0Q55 69 139 88L117 111L91 102L70 124L41 112L0 128L-41 112L-70 124L-91 102L-117 111L-139 88Q-55 69 0 0Z" fill="url(#${id})"/>
        ${mirror(`<path d="M0 22Q37 53 44 112Q0 105 0 22M22 42Q76 66 92 103Q52 103 22 42M64 65L136 89Q91 97 64 65" fill="url(#${id}-a)"/>
          <path d="M70 123Q48 88 49 71Q87 92 70 123M117 110Q94 104 89 82L126 93Z" fill="url(#${id}-b)"/>
          <path d="M0 126L42 110L70 123L92 102L116 110L138 89M5 45L47 83L89 83L113 91" fill="none" stroke="#ffc871" stroke-width="1.6"/>
          <path d="M28 94L39 80L47 96L37 107Z" fill="#ffce52"/>
          <circle cx="65" cy="101" r="4" fill="#fff6a6" stroke="none"/>`)}
        <path d="M0 55L24 101L0 126L-24 101Z" fill="url(#${id}-b)"/>
        <path d="M0 73L5 96L16 101L5 104L0 118L-5 104L-16 101L-5 96Z" stroke="none" fill="#fff6ac"/>
      </g>`;
    }};
  }

  function cranes(id) {
    const defs = silk(id,["#fff7db","#ffad8a","#e74849"])+
      silk(id+"-red",["#ffb531","#f85b43","#ad1844"])+
      `<pattern id="${id}-paper" width="42" height="28" patternUnits="userSpaceOnUse">
        ${repeat(5,i=>`<ellipse cx="5" cy="10" rx="2.2" ry="4.5" fill="#fff1ac" transform="rotate(${i*72} 5 15)"/>`)}
        <circle cx="26" cy="4" r="2" fill="#fff9d1"/>
       </pattern>`;
    return {defs,cut(k,w,h) {
      return `<g transform="scale(${w/(k%2?-142:142)} ${h/128})" stroke-linejoin="round" stroke="#ffcc78">
        <path d="M-36 98L-5 0L39 98Z" fill="#d74c50"/>
        <path d="M-5 0L-10 108L39 98Z" fill="url(#${id})"/>
        <path d="M-25 87L-140 49L-92 98L4 121Z" fill="url(#${id})"/>
        <path d="M-140 49L-78 90L-8 111L-98 94Z" fill="#b52842"/>
        <path d="M15 108L109 44L139 70L109 59L58 112Z" fill="url(#${id})"/>
        <path d="M139 70L109 44L110 59Z" fill="#b72542"/>
        <path d="M109 44L110 59L91 77Z" fill="#ffd294"/>
        <circle cx="105" cy="55" r="2" fill="#792443" stroke="none"/>
        <path d="M109 44L50 107L8 112Z" fill="#e7473a"/>
        <path d="M-102 96L-21 69L82 95L17 127Z" fill="url(#${id}-red)"/>
        <path d="M-21 69L17 127L-95 104Z" fill="#fff0d1"/>
        <path d="M-21 69L-75 105L-95 104Z" fill="#ffa178"/>
        <path d="M-21 69L82 95L17 127Z" fill="url(#${id}-paper)" stroke="none"/>
        <path d="M-21 69L17 127L1 87Z" fill="#9b193d"/>
        <path d="M-98 96L-46 70L-21 69Z" fill="#fee1ac"/>
      </g>`;
    }};
  }

  // Glossy hand-painted blue and white china with a fine gilt edge.
  function delft(id) {
    const defs = silk(id,["#7b9bc7","#e2f2ff","#fffffb","#eff9ff","#a2c0e1","#fdf9ee"])+
      silk(id+"-ink",["#122d76","#245eb2","#327ddd","#0d2c72"],true);
    return {defs,cut(k,w,h) {
      return `<g transform="scale(${w/141} ${h/128})">
        <path d="M0 1C-58 20-30 78-137 94Q-146 108-105 115Q0 144 105 115Q146 108 137 94C30 78 58 20 0 1Z"
          fill="url(#${id})" stroke="#d6a54e" stroke-width="2"/>
        <path d="M-138 96Q0 136 138 96Q0 154-138 96" fill="#18418b"/>
        <g fill="url(#${id}-ink)">
          ${mirror(`<path d="M0 109C40 103 71 110 68 84Q58 69 45 85Q40 96 54 92" fill="none" stroke="#17418f" stroke-width="3.3"/>
            <path d="M27 106Q35 95 17 88Q13 100 27 106M38 105Q30 87 38 79Q42 96 38 105M70 98Q96 107 111 93Q80 94 70 98M70 95Q84 76 99 84Q86 96 70 95"/>
            <circle cx="54" cy="90" r="5"/><circle cx="57" cy="110" r="2.2"/><circle cx="85" cy="106" r="3"/>
            <path d="M0 98Q-2 72 25 65Q21 87 0 98"/>`)}
          <path d="M0 49Q-17 68 0 81Q17 68 0 49M-4 93H4V113H-4Z"/>
        </g>
        <path d="M-113 95Q0 129 113 95" fill="none" stroke="#e2af45" stroke-width="2.3" stroke-dasharray="3 4"/>
        ${mirror('<path d="M29 57L31 68L39 71L31 74L29 82L27 74L19 71L27 68Z" fill="#d7a344"/>')}
        <path d="M0 57Q-6 68 0 74Q6 68 0 57" fill="#fff4ba"/>
        <path d="M-110 93Q-37 70-37 46Q-30 81-110 93" fill="white" opacity=".8"/>
      </g>`;
    }};
  }

  function draw(index,prefix,tiers,only=null) {
    const id = `${prefix}-atelier-${index}-${only ?? "all"}`;
    const {defs,cut} = [books,peacock,quilt,glass,cranes,delft][index](id);
    const trunk = only===null ? '<path d="M170 358h20v50h-20Z" fill="#864327"/><path d="M171 358h4v50h-4Z" fill="#dfa368"/>' : "";
    const branch = k => {
      const [tip,end,width] = tiers[k];
      const step = end-(k ? tiers[k-1][1] : tip);
      return `<g transform="translate(180 ${tip})">${cut(k,width,end-tip,step)}</g>`;
    };
    return `<defs>${defs}</defs>${trunk}${only===null ? repeat(tiers.length,i=>branch(tiers.length-1-i)) : branch(only)}`;
  }
  return {names,draw};
})();
