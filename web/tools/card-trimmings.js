// Tiny paper trimmings. Each drawing carries its own inks so that a single
// sticker can be printed in isolation for the pop-up scene or saved picture.
const CardTrimmings = (() => {
  "use strict";
  const pieces = [];
  const repeat = (n, draw) => Array.from({length:n}, (_,i)=>draw(i)).join("");
  const pair = art => art + `<g transform="translate(100 0) scale(-1 1)">${art}</g>`;
  const dot = (x,y,r,fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  const spark = (x,y,r,fill="#fff7c8") => `<path transform="translate(${x} ${y}) scale(${r})"
    d="M0-1Q.1-.1.8 0Q.1.1 0 1Q-.1.1-.8 0Q-.1-.1 0-1" fill="${fill}"/>`;
  const star = (x,y,r,fill) => `<path transform="translate(${x} ${y}) scale(${r})"
    d="M0-1 .25-.31 .97-.31 .4.14 .59.83 0 .41-.59.83-.4.14-.97-.31-.25-.31Z" fill="${fill}"/>`;
  const gold = "#bc6524 #ffcf56 #fff6b7 #f9b639 #bd6022 #ffdc68";
  const berry = "#9d0e3e #eb2041 #ff5d65 #e82749 #960737";
  function add(cat, name, label, size, draw, ratio=1) {
    const defs = [];
    function ink(colors, vertical=false) {
      const id = `ot-${name}-${defs.length}`, stops = colors.split(" ");
      defs.push(`<linearGradient id="${id}" x2="${vertical?0:1}" y2="${vertical?1:0}">
        ${stops.map((c,i)=>`<stop offset="${i/(stops.length-1)}" stop-color="${c}"/>`).join("")}
      </linearGradient>`);
      return `url(#${id})`;
    }
    const art = draw(ink);
    const body = defs.length ? `<defs>${defs.join("")}</defs>${art}` : art;
    pieces.push({id:"o-t-"+name,cat,label,size,body,ratio});
  }

  add("bows", "candy-bow", "Candy stripe bow", 54, ink=>{
    const satin = ink(berry), fold = ink("#7b0d30 #cb1445 #80092b",true);
    return pair(`<path fill="${satin}" stroke="#a61136" d="M49 37Q46 65 21 95L20 77L2 77Q33 60 39 31Z"/>
      <path fill="#fff5d4" d="M6 75L21 77L22 93L27 86Q29 70 14 70ZM22 64Q36 61 34 76L39 67Q41 57 30 56Z"/>
      <path fill="${fold}" d="M28 58Q38 51 41 36L49 38L43 58L42 51Z"/>
      <path fill="${satin}" stroke="#9b1538" d="M48 29C19 1 6 2 5 26L3 45Q3 67 46 42Z"/>
      <path fill="#fff7db" d="M14 10Q8 13 6 26L5 37L13 36Q12 18 22 11ZM29 15Q21 20 21 35L28 36Q28 26 35 19Z"/>
      <path fill="#ffce96" d="M8 21Q11 5 34 21Q14 12 8 21Z"/>
      <path fill="${fold}" stroke="#ffc8a0" d="M45 40C4 10-18 79 45 40Z"/>
      <path fill="#ffbeae" d="M16 35Q10 42 12 49L18 50Q16 41 23 34ZM29 34L34 36Q31 39 31 46L26 48Q24 43 29 34Z"/>`)+
      `<rect x="41" y="25" width="18" height="23" rx="6" fill="${satin}" stroke="#9a1238"/>
       <path fill="#fffadf" d="M42 33L57 27L59 34L41 40Z"/>`;
  });

  add("bows", "night-bow", "Midnight bow", 55, ink=>{
    const silk = ink("#162058 #425597 #243370 #181941 #434f85",true), trim = ink(gold);
    return pair(`<path fill="${silk}" stroke="${trim}" stroke-width="2" d="M45 37C43 63 7 58 14 86L26 81L37 95Q31 76 52 53Z"/>
      <path fill="#0c1640" d="M29 85Q26 59 48 57L48 48Q19 68 29 85"/>
      <path fill="${silk}" stroke="#f7ce84" stroke-width="2" d="M50 39Q4-13 6 25C6 44-5 58 18 53L48 46Z"/>
      <path fill="#111333" stroke="#d0944f" d="M47 44C18 26 3 39 7 49S38 47 47 44Z"/>
      <path fill="${silk}" stroke="${trim}" stroke-width="1.6" d="M49 41C-18 12 4 85 47 50Z"/>
      <path fill="#111537" d="M44 46C6 40 9 68 44 46Z"/>
      <path fill="#7986c0" d="M38 34Q9 6 12 24Q15 17 38 34Z"/>
      ${spark(22,29,6)}${spark(13,40,3)}${spark(33,35,3)}${spark(23,71,5)}${dot(19,22,1.4,"#ffc14f")}`)+
      `<path fill="${trim}" stroke="#aa5f2b" d="M50 26L54 37L63 32L59 41L68 45L59 49L63 58L54 54L50 65L46 54L37 58L41 49L32 45L41 41L37 32L46 37Z"/>
       ${dot(50,45,7,"#bd6b2b")}${dot(50,44.5,5.8,"#ffe6bc")}${dot(48,43,3,"#fffefa")}`;
  });

  add("bows", "sleigh", "Sleigh bell", 49, ink=>{
    const brass = ink(gold), rim = ink("#9c4818 #ffd35e #b86c23",true);
    return `<circle cx="50" cy="18" r="12" fill="none" stroke="${brass}" stroke-width="6"/>
      ${dot(50,57,39,"#93461e")}${dot(50,56,38,brass)}
      <path fill="#8d421b" d="M11 61Q48 79 89 61Q50 92 11 61"/>
      <path fill="#75311b" d="M47 92Q52 77 36 78L33 73Q55 77 66 73L63 78Q48 79 53 92Z"/>
      ${dot(32,74,5,"#75311b")}${dot(68,74,5,"#75311b")}
      <path fill="${rim}" stroke="#b96323" d="M9 53Q50 68 91 53Q98 54 92 62Q51 78 8 62Q3 54 9 53"/>
      <path stroke="#fff3b4" stroke-width="2.5" fill="none" d="M18 57Q50 67 82 57"/>
      ${star(50,47,9,"#a85222")}${star(50,46,6.7,"#fff1a0")}${spark(26,46,6)}${spark(73,48,3)}
      ${pair(`<path fill="#166059" stroke="#fff2b0" d="M50 25Q34 6 6 7Q14 16 5 21Q16 21 14 32Q26 28 33 35Q39 28 50 25Z"/>
        <path fill="#49a981" d="M9 10Q24 21 49 25Q34 8 9 10Z"/>
        <path fill="none" stroke="#97c668" stroke-width="1.3" d="M17 16L48 26"/>`)}
      ${dot(44,27,7,"#a60739")}${dot(57,26,7,"#d81639")}${dot(50,18,7,"#ff4541")}
      ${dot(48,16,2,"#fff9d7")}${dot(42,25,2,"#ffc589")}${dot(55,24,2,"#ffc589")}`;
  });

  add("bows", "porcelain", "Porcelain bell", 49, ink=>{
    const glaze = ink("#568da2 #addae6 #ffffff #ebfaf7 #a2d4e7 #6492b6"), trim = ink(gold);
    return `<g transform="rotate(12 50 48)">
      <circle cx="50" cy="14" r="8" fill="none" stroke="${trim}" stroke-width="5"/>
      <path fill="${glaze}" stroke="#336991" stroke-width="1.4" d="M9 75C32 63 9 19 50 19S68 63 91 75Q50 90 9 75Z"/>
      <path fill="#245580" stroke="${trim}" stroke-width="4" d="M10 75Q50 63 90 75Q92 90 50 90Q8 90 10 75Z"/>
      ${dot(50,84,11,trim)}${dot(47,80,3,"#fffdf2")}
      <path fill="#256291" d="M29 28Q51 20 71 28L75 35Q51 29 25 35Z"/>
      <path d="M18 64Q50 54 82 64M28 32Q50 25 72 32" stroke="${trim}" stroke-width="2.3" fill="none"/>
      ${pair(`<path d="M49 55Q30 57 30 41Q39 47 35 51Q40 38 44 54Q39 55 38 59Q30 59 24 52Q34 52 36 56" fill="#145482"/>
        ${dot(40,40,3,"#1b66a1")}${dot(24,46,1.5,"#237eb2")}`)}
      <path fill="#225789" d="M50 54Q39 42 50 34Q61 42 50 54"/>
      ${dot(50,55,4,trim)}${spark(36,27,5,"#ffffff")}
    </g>`;
  });

  // Keep the wire above the middle of the sticker, leaving room for the drops.
  // The angle of each pin follows the curve while hanging ornaments stay upright.
  function string(n, draw, wire="#bf7630") {
    return `<path fill="none" stroke="${wire}" stroke-width=".95" d="M1 36Q50 67 99 36"/>
      ${repeat(n,i=>{
        const t = (i+.5)/n, x = 1+98*t, y = 36+62*t*(1-t);
        const angle = Math.atan(62*(1-2*t)/98)*180/Math.PI;
        return `<g transform="translate(${x.toFixed(2)} ${y.toFixed(2)})">${draw(i,angle.toFixed(1))}</g>`;
      })}`;
  }
  add("lights", "flags", "Paper bunting", 204, ()=>{
    const colors = ["#c5183d","#11917c","#f18c93","#296a8e","#d92e40"];
    return string(9,(i,angle)=>`<g transform="rotate(${angle})">
      <path fill="${colors[i%colors.length]}" stroke="#ffe4ad" stroke-width=".5" d="M-5 0H5${i%2 ? "V13L0 9L-5 13" : "L0 13"}Z"/>
      <path fill="#682132" opacity=".22" d="M0 0H5${i%2 ? "V13L0 9" : "L0 13"}Z"/>
      <path stroke="#fff6c3" stroke-width=".6" d="M-5 1H5"/>
      ${star(0,4.8,2.5,"#ffe7a2")}</g>`,"#7e4c2d");
  },.34);

  add("lights", "moon", "Moon and star garland", 204, ink=>{
    const metal = ink(gold);
    return string(11,(i,angle)=>{
      const moon = i===5, drop = i%2 ? 7 : 3;
      return `<path stroke="#dda03f" stroke-width=".6" d="M0 0V${drop}"/>
        <g transform="rotate(${angle})">${dot(0,0,1.4,metal)}${dot(3.5,0,.85,"#fff7b4")}</g>
        ${moon ? `<path d="M2 2A6 6 0 1 0 6 11A6 6 0 0 1 2 2" fill="${metal}" stroke="#fff6b1" stroke-width=".4"/>
          ${spark(3.4,6,2.5)}` : i%2 ?
          star(0,drop+2,4.5,metal)+star(0,drop+2,2.6,"#fff7c1") :
          spark(0,drop+3,3.8,"#ffcd4a")+spark(0,drop+3,2.7,"#fffcea")}`;
    },"#dfa049");
  },.34);

  const orange = `<circle r="9" fill="#ee6d18" stroke="#b8440c" stroke-width=".8"/>
    ${dot(0,0,7.6,"#ffebb4")}
    ${repeat(8,i=>`<path transform="rotate(${i*45})" fill="${i%2?"#ffad29":"#eb6b12"}" d="M-2.2-6.3Q0-7.2 2.2-6.3L0-1Z"/>`)}`;
  const pine = `<path stroke="#163f39" stroke-width=".9" d="M0 0L0-17"/>
    ${repeat(4,i=>`<path transform="translate(0 ${-i*3})" fill="${i%2?"#137060":"#1e5144"}"
      d="M0 0Q-4-2-5-8Q-1-6 0-2Q1-6 5-8Q4-2 0 0"/>
      <path transform="translate(0 ${-i*3})" stroke="#84b35f" stroke-width=".5" d="M0-1L3-5M0-1L-3-5"/>`)}`;
  add("lights", "spice", "Orange and pine garland", 204, ()=>{
    return string(11,(i,angle)=>`<g transform="rotate(${angle})">
      ${i%2 ? `<g transform="translate(0 5) scale(.6)">${orange}</g>` :
        `<g transform="translate(0 1) scale(.56)">
          <g transform="rotate(-153)">${pine}</g><g transform="rotate(153)">${pine}</g>
          ${dot(-2,0,3.4,"#ad1238")}${dot(3,1,3.2,"#ea3140")}${dot(0,5,2.8,"#f65243")}
        </g>`}
    </g>`,"#966235");
  },.34);

  add("lights", "chain", "Paper chain", 204, ()=>{
    const colors = ["#e6384a","#feaf30","#37a98e","#fa98a2"];
    // Face-on loops first, then the linking strips through their centres.
    const links = (i,angle)=>`<g transform="rotate(${angle})" fill="none" stroke-linecap="round">
      ${i%2 ? `<path stroke="${colors[i%4]}" stroke-width="3.1" d="M-4.6 0H4.6"/>
        <path stroke="#ffe6af" stroke-width=".6" d="M-4.6-1H4.6"/>` :
        `<ellipse rx="5" ry="4" stroke="${colors[i%4]}" stroke-width="2.3"/>
        <path stroke="#ffdca5" stroke-width=".6" d="M-5-2Q0-7 5-2"/>`}
      </g>`;
    return `<g transform="translate(0 6)">${string(15,(i,a)=>i%2?"":links(i,a),"none")}
      ${string(15,(i,a)=>i%2?links(i,a):"","none")}</g>`;
  },.34);

  const knot = (silk,shade,edge)=>pair(`<path fill="${silk}" stroke="${edge}" stroke-width="1" d="M48 21C23-16 5 23 46 26Z"/>
    <path fill="${shade}" d="M45 22C23 0 19 26 45 22"/>
    <path fill="${silk}" stroke="${edge}" d="M49 20Q33 19 19 25L28 26L29 30L49 25Z"/>`)+
    `<rect x="44" y="16" width="12" height="11" rx="4" fill="${silk}" stroke="${edge}"/>`;

  add("gifts", "night", "Starlight gift", 55, ink=>{
    const ribbon = ink(gold), box = ink("#263161 #434f92 #1b254f");
    return `<path d="M12 40L68 45V97L12 91Z" fill="${box}"/>
      <path d="M68 45L89 37V88L68 97Z" fill="#1d1a45"/>
      <path d="M12 40L68 45L89 37V45L68 55L12 49Z" fill="#180f38" opacity=".6"/>
      <path d="M33 44L46 45V94L33 93ZM75 45L82 42V91L75 94Z" fill="${ribbon}"/>
      <path d="M8 29L32 20L93 24L69 34Z" fill="#8081ce"/>
      <path d="M8 29L69 34V50L8 44Z" fill="${box}"/>
      <path d="M69 34L93 24V40L69 50Z" fill="#30245a"/>
      <path d="M31 46V31L56 22L70 22L45 32V48ZM76 47V31L20 24L30 21L84 28V44Z" fill="${ribbon}"/>
      <path stroke="#ffe1a3" stroke-width="1.5" fill="none" d="M9 31L69 36L92 26M9 41L69 47L92 37"/>
      ${spark(20,38,4)}${spark(57,42,3)}${star(24,57,6,"#ffd76a")}${spark(17,70,4)}${spark(26,82,6)}
      ${spark(54,78,5)}${star(62,89,4,"#ffcf52")}${dot(61,74,2,"#ffdb81")}${dot(18,84,1.6,"#ffdb81")}
      <path stroke="#fff0b6" fill="none" stroke-width="1.8" d="M50 23Q70 31 61 52"/>
      <path d="M63 49A12 12 0 1 0 72 65Q54 66 63 49Z" fill="#c77834"/>
      <path d="M63 47A12 12 0 1 0 72 63Q54 64 63 47Z" fill="${ribbon}"/>
      ${spark(67,55,4)}
      ${knot(ribbon,"#b56927","#bd752c")}`;
  });

  add("gifts", "chalet", "Chalet gift box", 55, ink=>{
    const roof = ink("#f54551 #b30a32",true), ribbon = ink(berry), walls = ink("#529788 #afe5bd #62b69f");
    return `<path fill="${walls}" stroke="#27655e" d="M14 51H86V94H14Z"/>
      <path fill="#207566" d="M14 50H86V62H14Z"/>
      <path fill="#ffedbc" d="M11 90H89V96H11Z"/>
      ${pair(`<path fill="#fff8cf" stroke="#286655" stroke-width="2" d="M19 87V74A8 8 0 0 1 35 74V87Z"/>
        <path fill="#f9ad45" d="M21 85V74A6 6 0 0 1 33 74V85Z"/>
        <path stroke="#fff8cf" stroke-width="2" d="M21 77H33M27 67V86"/>
        <path stroke="#fff8cf" stroke-width="3" d="M16 87H38"/>`)}
      <path fill="${roof}" stroke="#a81435" d="M4 52L24 25H76L96 52V57H4Z"/>
      ${pair(`<path fill="#fff7df" d="M10 50L27 26H34L23 50ZM30 50L37 26H41L39 50Z"/>`)}
      ${repeat(8,i=>`<path fill="#fff9e5" transform="translate(${2+i*12} 49)" d="M0 0H12V5A6 6 0 0 1 0 5Z"/>`)}
      <path fill="${ribbon}" d="M42 24H58V96H42Z"/>
      <path stroke="#ffe3a0" stroke-width="1.8" d="M44 26V95M56 26V95"/>
      ${dot(50,55,12,"#125849")}${dot(50,55,9,"#fcf0d0")}${star(50,55,8,"#dd263d")}
      ${knot(ribbon,"#90102c","#af1030")}`;
  });

  add("gifts", "tartan", "Tartan present", 54, ink=>{
    const string = ink("#9b5824 #ffdb96 #f7b446 #ac5528");
    return `<rect x="10" y="30" width="80" height="65" rx="2" fill="#c81538"/>
      <path stroke="#451a2d" stroke-width="11" opacity=".55" d="M22 30V95M47 30V95M72 30V95M10 38H90M10 63H90M10 88H90"/>
      <path stroke="#023e36" stroke-width="6" d="M22 30V95M47 30V95M72 30V95M10 38H90M10 63H90M10 88H90"/>
      <path stroke="#f9c762" stroke-width="1.2" d="M34 30V95M59 30V95M84 30V95M10 50H90M10 75H90"/>
      <path stroke="#f9c762" stroke-width=".6" d="M31 30V95M56 30V95M81 30V95M10 47H90M10 72H90"/>
      <path fill="#391123" opacity=".6" d="M10 45H90V54H10Z"/>
      <rect x="5" y="26" width="90" height="22" rx="1.7" fill="#c82334"/>
      <path stroke="#50182c" stroke-width="11" d="M5 37H95M22 26V48M47 26V48M72 26V48"/>
      <path stroke="#164437" stroke-width="5" d="M5 37H95M22 26V48M47 26V48M72 26V48"/>
      <path stroke="#ffcf73" d="M5 28H95M5 46H95M34 26V48M59 26V48M84 26V48"/>
      <path fill="${string}" d="M37 26H48V95H37Z"/>
      <g transform="translate(43 26) scale(2)">
        <g transform="rotate(68)">${pine}</g>
        <g transform="rotate(103)">${pine}</g>
        <g transform="rotate(-52)">${pine}</g>
      </g>
      <path stroke="#fac66a" stroke-width="2" fill="none" d="M43 21Q72 31 65 56M43 21Q20 34 30 61"/>
      <g transform="translate(62 66) rotate(20) scale(1.65)">${orange}</g>
      <g transform="translate(-7 0)">${knot(string,"#924813","#ae5b28")}</g>`;
  });

  add("gifts", "heart", "Heart gift box", 53, ink=>{
    const top = ink("#ffc1bd #f87694 #e73a68",true), side = ink("#c00945 #f96380 #a3053d #e74469 #af0e41");
    const ribbon = ink("#bc783b #ffdd98 #fffce8 #ffdf9f #b36435");
    const heart = "M50 83C35 74 4 58 4 36C4 12 35 8 50 26C65 8 96 12 96 36C96 58 65 74 50 83Z";
    return `<path fill="${side}" stroke="#ad2043" d="M50 96C31 85 4 69 4 51V36H96V51C96 69 69 85 50 96Z"/>
      <path d="${heart}" fill="#951139" transform="translate(0 4)"/>
      <path d="${heart}" fill="${top}" stroke="#ffd492" stroke-width="2"/>
      <path d="${heart}" fill="none" stroke="#fff9ce" stroke-width="3" stroke-linecap="round" stroke-dasharray=".1 5" transform="translate(6 5) scale(.88)"/>
      <path fill="${ribbon}" d="M41 19L50 25L59 19V90L50 96L41 90Z"/>
      <path fill="${ribbon}" d="M5 43Q50 57 95 43L91 52Q50 67 9 52Z"/>
      <g transform="translate(-20 16) scale(1.4)">${knot(ribbon,"#c77445","#b86036")}</g>
      ${dot(50,47,6,"#e02c55")}${dot(48,45,2,"#fff8e5")}`;
  });

  // Lettering is drawn in paths so the small type retains its weight and exact
  // spacing in shared cards, including pictures saved without any installed fonts.
  add("words", "peace", "Peace", 111, ink=>{
    const teal = ink("#2b9399 #075369 #1d8188",true);
    const loop = "M32 54C47 48 36 41 32 50S33 66 45 52";
    const script = `M11 50C0 42 23 29 35 36C45 42 31 50 19 50M26 36L14 64Q18 56 32 54
      ${loop}M56 48C48 39 38 63 49 58Q53 56 57 47C51 60 56 63 64 52
      M72 51C76 42 62 46 62 56Q63 65 77 53M76 54C92 49 81 40 76 52Q72 68 95 50`;
    const swash = "M6 63C17 53 43 77 82 60Q63 73 36 68T6 63";
    return `<g transform="rotate(-6 50 50)" stroke-linejoin="round" stroke-linecap="round">
      <path d="${swash}" stroke="#fff9da" stroke-width="2" fill="${teal}"/>
      <path d="${script}" fill="none" stroke="#fff9e3" stroke-width="6.5"/>
      <path d="${script}" fill="none" stroke="${teal}" stroke-width="3.5"/>
      <path fill="#075369" d="M25 36Q29 34 27 38L16 64H13Z"/>
      ${spark(54,37,5.5,"#f7b52b")}${spark(71,40,3,"#ffcf64")}${spark(88,39,5,"#ef9828")}
    </g>`;
  },.46);

  add("words", "fala", "Fa la la", 125, ink=>{
    const red = ink("#9d0733 #ec304b #d61635 #aa0c35");
    const a = `<path d="M0 0L4.3-15L9 0M2-5H7"/>`;
    return pair(`<path fill="#a40b38" d="M17 44L1 42L6 54L1 63L20 65L25 54Z"/>
      <path fill="#6a122c" d="M10 58L20 65L25 54Z"/>
      <path fill="none" stroke="#ffc568" d="M3 44L13 45M3 61L18 62"/>`)+
      `<path d="M10 32Q50 39 90 32V58Q50 66 10 58Z" fill="${red}" stroke="#89182a" stroke-width=".8"/>
      <path fill="none" stroke="#fbd288" d="M10 34Q50 41 90 34M10 56Q50 64 90 56"/>
      <g fill="none" stroke="#fff7d1" stroke-width="3.3" stroke-linecap="round" stroke-linejoin="round">
        <path d="M16 54L16 39L23 40M16 46L21 47"/>
        <g transform="translate(25 55) rotate(5)">${a}</g>
        <path d="M41 42V56H47"/>
        <g transform="translate(50 56)">${a}</g>
        <path d="M65 41L66 55L72 54"/>
        <g transform="translate(75 54) rotate(-6)">${a}</g>
      </g>${spark(37,47,2.6,"#ffce56")}${spark(61.5,47,2.6,"#ffce56")}`;
  },.4);

  add("words", "wish", "Wish", 109, ink=>{
    const sky = ink("#2d3166 #0a1643",true), foil = ink("#ffcb5e #fff8bd #ffc450",true);
    return `<path fill="${sky}" stroke="#ffbb55" d="M2 51L15 35L37 35L44 27L51 35L85 35L98 51L85 67H15Z"/>
      <path fill="${foil}" d="M12 41H20L18 43L22 55L26 42H28L32 55L36 43L34 41H40L32 62H30L26 49L22 62H20Z
        M40 46H48L46 48V60L48 62H40L42 60V48Z
        M62 47C53 37 48 46 58 49C72 54 59 69 49 60L50 55C56 64 66 58 55 54Q47 51 50 45Q53 38 62 42Z
        M65 41H73L71 43V50H80V43L78 41H86L84 43V60L86 62H78L80 60V53H71V60L73 62H65L67 60V43Z"/>
      ${star(44,37.5,6,foil)}${spark(8,51,3.5)}${spark(91,51,3.5)}
      <path stroke="#dd9e40" d="M18 64H82M18 38H35M53 38H82"/>`;
  },.45);

  add("words", "hugs", "Hugs", 110, ink=>{
    const backing = ink("#eb6378 #d3224a #ac1946",true);
    const patch = "M8 50Q-1 35 18 35Q25 25 39 34Q50 26 61 34Q75 25 82 35Q101 35 92 50Q101 65 82 65Q75 75 61 66Q50 74 39 66Q25 75 18 65Q-1 65 8 50Z";
    return `<path fill="#85112c" d="${patch}" transform="translate(0 1.5)"/>
      <path fill="${backing}" stroke="#ffadb2" d="${patch}"/>
      <path fill="none" stroke="#ffd39f" stroke-width="1.2" stroke-dasharray="2.6 1.8" d="${patch}" transform="translate(4 3.5) scale(.92 .93)"/>
      <path fill="none" stroke="#fff8df" stroke-width="4" stroke-linecap="round" d="M20 42V58M30 42V58M20 50H30
        M36 42V53C36 61 47 61 47 53V42M63 44C59 39 52 42 52 50Q53 62 64 57V51H60
        M79 43C73 39 65 46 75 50C86 55 74 62 69 57"/>
      ${pair(`<path fill="#ffcd76" d="M14 55C4 47 11 44 14 48C17 44 22 48 14 55Z"/>`)}`;
  },.45);

  // Winter parcels and things to come home to. All the new parcels are
  // note-bearing gifts, even when the lid is open or the box is round.
  const cut = (fill,d)=>`<path fill="${fill}" d="${d}"/>`;
  const seam = (stroke,width,d)=>`<path fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  const at = (transform,art)=>`<g transform="${transform}">${art}</g>`;
  const round = (fill,x,y,w,h,r=2)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
  const wool="#fff1d2", coal="#412a2d", fir="#174d46", ruby="#b32b40";
  const sprig = at("rotate(-25)", seam("#56432a",2,"M0 0V-31")+
    repeat(6,i=>cut(i%2?"#3d805f":fir,`M0 ${-i*4}q-9-3 -10-12q9 3 10 9q4-10 10-10q-1 8-10 13`))+
    cut("#599362","M0-21Q-6-29 0-38Q5-30 0-21Z"));
  const berryCluster = dot(0,0,4,ruby)+dot(5,3,4,"#e34d3e")+dot(-2,5,3.6,"#cf3134")+dot(4,1,1,"#ffda99");
  add("gifts","spruce","Citrus & spruce parcel",59,ink=>{
    const kraft=ink("#e9bc82 #be7f4f",true), velvet=ink("#123c38 #31695a #0d3c3c");
    const orange=dot(0,0,13,"#b35225")+dot(0,-1,12,"#ffe095")+repeat(8,i=>
      at(`rotate(${i*45} 0 -1)`,cut(i%2?"#ef8927":"#dc5b1f","M0-3L-3.5-10Q0-12 3.5-10Z")));
    return cut("#945b39","M9 38H93V83L73 94H9Z")+round(kraft,9,39,64,55)+
      cut("#ebbf85","M6 32L24 22H94L74 33Z")+cut("#ae7243","M74 33L94 22V38L74 49Z")+
      round("#eac591",6,32,69,16)+seam("#89562e",1.8,"M8 49H74L93 39")+
      cut(velvet,"M28 94V32L47 22H59L42 33V94ZM82 89V29L14 27L21 23L88 26V86Z")+
      seam("#fff0c1",1.5,"M8 58H73L92 49M8 61H73L92 52")+
      at("translate(38 36) rotate(-22)",sprig)+at("translate(38 34) rotate(72) scale(.9)",sprig)+
      at("translate(38 36) rotate(122) scale(.93)",sprig)+at("translate(33 34)",berryCluster)+
      seam("#fff0b5",2,"M38 37Q59 31 57 59")+at("translate(56 64)",orange);
  });
  add("gifts","swan","Blue swan hatbox",58,ink=>{
    const china=ink("#24496a #769bc1 #3d6f9a #163753"), silk=ink("#b67e46 #ffdda0 #fff4db #d5945f");
    return cut(china,"M12 42H88V83C88 99 12 99 12 83Z")+
      seam("#f7ce85",2,"M13 81C18 94 82 94 87 81M13 46C18 60 82 60 87 46")+
      cut(china,"M8 30H92V43C92 59 8 59 8 43Z")+
      `<ellipse cx="50" cy="30" rx="42" ry="11" fill="#92b9d5"/>`+
      pair(cut(silk,"M15 86V37L46 22L50 27L23 40V90Z")+spark(30,64,4)+spark(36,77,2.5))+
      cut(wool,"M31 70C42 74 42 59 56 70C62 77 66 54 57 60C52 64 51 56 58 56C70 55 65 82 51 82Q38 82 31 70Z")+
      cut("#cadbec","M34 68Q43 69 51 74Q43 78 34 68")+cut("#ee9744","M55 59L49 60L54 57Z")+
      dot(56,58,.9,coal)+at("translate(0 4)",knot(silk,"#ab6236","#c88850"));
  });
  add("gifts","post","Air mail gift box",57,ink=>{
    const box=ink("#fff7d7 #e8c095",true);
    return at("rotate(-8 50 50)",round("#90533d",10,21,80,69,4)+round(box,8,16,81,68,4)+
      repeat(9,i=>at(`translate(${12+8*i} 0)`,cut(i%2?"#34597a":ruby,"M0 17H5L1 22H-4ZM0 78H5L1 83H-4Z")))+
      round("#c84740",65,25,18,20)+round(wool,67,27,14,16)+star(74,35,7,"#ce4836")+
      seam("#725449",1.5,"M49 32Q53 30 58 33T69 32M49 36Q53 34 58 37T69 36M48 62H72M48 67H66")+
      seam("#a9723f",3,"M34 16V86M8 51H89")+seam("#fff3be",1,"M33 16V86M8 50H89")+
      at("translate(33 51) rotate(95) scale(.63)",sprig)+
      dot(34,52,12,"#771e23")+dot(34,51,11,"#cc3c35")+dot(34,51,8.5,"#9d2331")+
      cut("#f7be91","M34 57C18 47 34 42 34 49C38 42 47 49 34 57Z"));
  });
  add("gifts","macaron","Macaron gift stack",58,ink=>{
    const satin=ink("#c78c48 #fff4c2 #efbe65");
    const box=(x,y,w,c,shade)=>round(shade,x,y,w,22)+round(c,x,y,w,19)+
      round(shade,x-2,y-3,w+4,9)+round(c,x-2,y-4,w+4,7)+round(satin,x+w*.55,y-4,8,26)+
      repeat(3,i=>spark(x+6+i*w*.15,y+10+(i%2)*4,2.7));
    return box(9,74,82,"#588780","#1b504d")+box(22,49,65,"#d27c82","#934453")+
      box(25,24,48,"#9c88ac","#635175")+at("translate(10 -3) scale(.8)",knot(satin,"#925435","#c99c57"));
  });
  add("gifts","bear","Teddy surprise box",58,ink=>{
    const fur=ink("#f2c183 #b36536",true), wrap=ink("#9b1735 #d74046 #9b1735");
    return round("#6f2632",12,44,76,28)+pair(dot(27,21,12,"#b7673b")+dot(27,21,7,"#f3ac7f"))+
      dot(50,35,27,fur)+pair(dot(38,32,3,coal)+dot(37,31,1,"white")+dot(33,42,4,"#e69367"))+
      `<ellipse cx="50" cy="44" rx="12" ry="10" fill="#ffdfab"/>`+round(coal,45,37,10,7,4)+
      seam(coal,1.6,"M50 43V46Q47 50 45 47M50 46Q53 50 55 47")+
      round(wrap,12,54,76,41)+round("#f8d795",44,55,12,40)+
      pair(dot(22,55,10,fur)+seam("#845035",1.5,"M18 58V61M22 59V62")+star(28,78,7,"#ffdb84"))+
      at("translate(11 50) scale(.78)",knot(ink(gold),"#b66827","#b56b2c"));
  });
  add("gifts","gingham","Gingham gift tin",57,ink=>{
    const wine=ink("#6b1634 #ca3e4e #8a193a");
    return round(wine,12,31,76,61,11)+round("#fff1cd",13,44,74,38)+
      `<g opacity=".49" stroke="#cb292f" stroke-width="7"><path d="M13 53H87M13 67H87"/>
        <path d="M18 44V82M32 44V82M46 44V82M60 44V82M74 44V82"/></g>`+
      round(wine,8,26,84,20,6)+seam("#f6ba57",2,"M12 41H88M19 86H81")+
      round(fir,44,34,12,57)+dot(50,62,17,fir)+dot(50,62,14,wool)+
      cut(fir,"M50 50L44 60H47L40 69H60L53 60H56Z")+star(50,53,4,"#e9aa40")+
      at("translate(0 6)",knot(ink("#124440 #689680 #185348"),"#153f3d",fir));
  });

  const flake = (x,y,size,color)=>at(`translate(${x} ${y}) scale(${size})`,
    repeat(6,i=>at(`rotate(${i*60})`,seam(color,1.7,"M0 0V10M-3 5L0 7L3 5"))));
  add("cozy","fire","Fireside stockings",56,ink=>{
    const clay=ink("#d08157 #a74b40",true), oak=ink("#995537 #713436",true);
    return round(clay,13,22,74,66)+repeat(5,i=>seam("#efba9080",2,
      `M13 ${36+i*10}h74M${i%2?18:25} ${26+i*10}v10m49 0v-10`))+
      cut("#602838","M26 88V59A24 24 0 0 1 74 59V88Z")+
      cut(ink("#351f31 #a03b2c",true),"M31 88V60A19 19 0 0 1 69 60V88Z")+
      cut("#ed6a30","M50 84Q28 83 38 60Q41 73 45 61L51 43Q52 56 59 66L62 57Q73 83 50 84")+
      cut("#ffdc64","M50 84Q37 81 45 67L48 73L53 60Q54 71 58 74Q62 82 50 84")+
      seam("#602e2b",6,"M36 86L63 81M37 80L62 86")+round(oak,6,86,88,8)+round(oak,6,17,88,11)+
      repeat(7,i=>at(`translate(${14+i*12} 21) rotate(${i%2?65:0}) scale(.41)`,sprig))+
      pair(at("translate(23 17)",berryCluster)+at("rotate(12 24 31)",
        cut(ruby,"M17 29H30V40Q41 43 36 50Q29 56 17 48Z")+round(wool,15,27,17,7)+
        cut(wool,"M17 42Q24 42 24 51L17 48ZM34 42Q28 47 33 52Q43 48 34 42")))+at("translate(50 17)",berryCluster);
  });
  add("cozy","mittens","Snowflake mittens",51,ink=>{
    const yarn=ink("#2f546d #5986a1 #294963");
    const mitten=cut(yarn,"M5 69V39C5 14 35 14 35 39V46Q43 32 48 41Q52 49 35 64V69Z")+
      seam("#9fc2ce",2,"M8 56L13 60L18 56L23 60L28 56L33 60")+
      flake(20,41,1,wool)+round("#e2b998",3,65,34,13,5)+round(wool,3,64,34,11,4)+
      repeat(6,i=>seam("#cfab88",1,`M${8+i*5} 66v7`));
    return seam("#9c4350",2,"M22 70C42 108 83 101 77 64")+
      at("rotate(-17 22 46)",mitten)+at("translate(101 -9) scale(-1 1) rotate(-12 22 46)",mitten);
  });
  add("cozy","knit","Fair Isle sweater",54,ink=>{
    const knit=ink("#8b2236 #cf4043 #9b2038");
    return pair(cut(knit,"M38 16L19 24Q14 26 11 39L1 69L16 75L27 51V90H51V16Z")+
      seam(wool,3,"M6 55L19 60M4 61L17 66")+seam("#71192c",1.5,"M27 39V76")+
      at("rotate(20 10 70)",round("#6f2531",2,68,16,8)))+
      round(knit,27,30,46,55)+cut(wool,"M19 26Q50 48 81 26L86 38Q50 63 14 38Z")+
      repeat(7,i=>at(`translate(${20+i*10} ${45-(3-i)**2*1.22})`,cut(fir,"M0-4L4 0L0 4L-4 0Z")))+
      cut("#6e1b32","M35 12H65V19Q50 38 35 19Z")+cut(wool,"M35 12H65Q50 24 35 12")+
      round("#7b2032",26,83,48,9)+seam(wool,2,"M27 79H73")+
      flake(50,65,1,wool)+pair(dot(33,59,2,wool)+dot(33,71,2,wool));
  });
  add("cozy","window","Cat at a snowy window",54,ink=>{
    const frame=ink("#88402c #523034",true);
    return cut(frame,"M12 88V44A38 38 0 0 1 88 44V88Z")+
      cut(ink("#294163 #81a8c4 #ffdfa1",true),"M18 85V44A32 32 0 0 1 82 44V85Z")+
      repeat(13,i=>dot(21+i*17%58,32+i*13%47,1+i%2,"#fff"))+
      seam("#e7b16f",3,"M50 14V86M18 45H82")+round(frame,5,83,90,10)+
      seam("#fff6de",5,"M12 34Q27-5 69 10M78 17L84 26")+
      seam("#7f3a24",8,"M42 82Q16 82 24 69Q30 64 31 73")+
      cut(ink("#db903f #a34b23"),"M32 84Q30 69 40 58Q34 53 34 48L33 35L44 43Q50 41 56 43L67 35L66 48Q66 54 60 58Q70 69 68 84Z")+
      cut("#73361f","M44 43L47 50L48 42H53L54 50L57 43M34 69L43 71L32 73M68 75L55 77L68 80")+
      seam(ruby,6,"M39 59Q50 63 61 59M57 62L63 73")+at("translate(20 88) rotate(86) scale(.59)",sprig)+
      at("translate(19 87)",berryCluster);
  });
  add("cozy","tea","Holly teapot",53,ink=>{
    const glaze=ink("#dbb995 #fff4da #f9e6ca #ce9870");
    return seam(fir,8,"M75 46C104 25 103 71 73 69")+
      cut(glaze,"M26 56Q14 53 14 40L1 37Q6 43 7 55Q9 71 26 70Z")+
      seam("#b38241",3,"M3 37L14 39")+cut(glaze,"M28 36H71C96 65 77 88 50 88S6 65 28 36")+
      round(fir,32,83,36,5)+dot(50,18,6,"#b57435")+
      cut(ink("#256258 #4d937d #164940"),"M22 36Q50 4 78 36Z")+
      seam("#daa54e",3,"M23 35H77M24 75Q50 85 76 75")+
      at("translate(48 62) rotate(-25) scale(.68)",sprig)+at("translate(48 61) rotate(91) scale(.65)",sprig)+
      at("translate(49 61) scale(1.25)",berryCluster)+pair(spark(30,62,4,"#c99741"));
  });
  add("cozy","lantern","Candle lantern",52,ink=>{
    const brass=ink("#865221 #ffdf90 #b17531"), iron=ink("#143936 #397067 #0e3a3d");
    return seam(fir,4,"M43 21C31-2 68-2 57 21")+
      cut(iron,"M25 34H75V84H25Z")+round(ink("#ec8950 #ffec9e #edb85f",true),31,37,38,43)+
      cut("#fff8c8","M50 61Q39 57 50 41Q62 56 50 61")+seam(coal,1.6,"M50 55V62")+
      round(wool,40,60,20,20)+seam(fir,2,"M30 39L46 80M70 39L54 80")+
      cut(iron,"M17 36L39 19H61L83 36Z")+round(brass,18,33,64,4)+round(brass,38,17,24,5)+
      round(iron,19,79,62,12,4)+round(brass,20,87,60,4)+
      at("translate(67 80) rotate(83) scale(.9)",sprig)+at("translate(69 82) rotate(-65) scale(.68)",sprig)+
      at("translate(66 81) scale(1.45)",berryCluster);
  });
  add("cozy","gramophone","Christmas gramophone",53,ink=>{
    const brass=ink(gold), walnut=ink("#592633 #a84637 #622a26");
    return seam("#8a5026",9,"M70 45Q95 53 80 81")+seam("#f2b861",4,"M70 45Q95 53 80 81")+
      cut(brass,"M42 7Q48 31 78 40L72 53Q46 43 13 55Z")+
      at("rotate(34 28 31)",`<ellipse cx="28" cy="31" rx="18" ry="30" fill="#fbcd77"/>
        <ellipse cx="28" cy="31" rx="15" ry="26" fill="${ink("#a54c20 #f5b953 #81381f",true)}"/>`+
        dot(32,35,8,"#733824")+dot(33,35,5,"#492322"))+
      round(walnut,15,70,67,23,4)+round(brass,11,67,75,5)+
      `<ellipse cx="46" cy="65" rx="30" ry="5" fill="#262136"/>`+round("#c53734",37,63,18,4)+
      seam("#b58145",3,"M76 64L61 58L54 62M19 93H77")+round(brass,36,77,25,10,3)+
      at("translate(80 18) rotate(12)",seam(ruby,3,"M-6 10V-6L7-11V4")+dot(-9,10,4,ruby)+dot(4,4,4,ruby));
  });
  return pieces;
})();
