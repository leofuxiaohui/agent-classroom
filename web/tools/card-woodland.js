// Small paper illustrations. Keep each ornament self-contained so it can be
// lifted out of the library for the 3D player and the saved picture.
const WoodlandOrnaments = (() => {
  "use strict";
  const cut = (key,cat,label,size,body) => ({id:"o-w-"+key,cat,label,size,ratio:1,body});
  const repeat = (n,fn) => Array.from({length:n},(_,i)=>fn(i)).join("");
  const group = (transform,art) => `<g transform="${transform}">${art}</g>`;
  const pair = art => art + group("translate(100 0) scale(-1 1)",art);
  const ring = (n,art) => repeat(n,i=>group(`rotate(${i*360/n} 50 50)`,art));
  const dot = (x,y,r,color) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
  const line = (color,width,d) => `<path fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  function glaze(key,...colors) {
    return `<defs><linearGradient id="ow-${key}" x2=".65" y2="1">
      ${colors.map((c,i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${c}"/>`).join("")}
    </linearGradient></defs>`;
  }
  const cream = "#fff5d9", ink = "#3c222c";
  const berry = (x,y) => dot(x,y+1,5,"#962038")+dot(x,y,4.5,"#ee3641")+dot(x-1,y-2,1.6,"#ffc795");
  const eye = (x,y,r) => dot(x,y,r,ink)+dot(x-.3*r,y-.43*r,r*.34,"white");
  const holly = `${pair(`<path fill="#14614a" d="M51 25Q38 27 32 21Q31 15 22 16Q24 9 18 4Q29 10 34 4Q35 11 42 9Q45 19 51 25"/>
    <path fill="#489661" d="M18 4Q29 10 34 4Q35 11 42 9Q45 19 51 25Z"/>
    ${line("#ffd995",1.1,"M48 23 28 11")}`)}
    ${berry(45,21)}${berry(51,15)}${berry(55,23)}`;
  const bow = pair(`<path fill="#9b1936" d="M51 21 38 40 35 33 27 33 44 18Z"/>
      <path fill="#ee4247" d="M48 19C28-1 22 10 24 19Q25 30 48 21Z"/>
      <path fill="#af1a39" d="M46 20Q25 9 28 19Q29 24 46 20"/>
      ${line("#ff9983",2,"M27 13Q32 8 43 16")}`)+dot(50,20,7,"#ba1833")+dot(49,18,5.5,"#f34749");

  const pudding = cut("pudding","treats","Christmas pudding",49,`
    ${glaze("pudding","#cb7853","#854030","#492132")}
    <path fill="url(#ow-pudding)" d="M9 62C9 5 91 5 91 62C91 96 9 96 9 62"/>
    ${repeat(7,i=>dot(19+10*i,[58,68,61,74,56,66,59][i],3.3,i%2?"#5c2531":"#f8b86a"))}
    <path fill="#2d1227" opacity=".42" d="M10 57Q10 26 50 25Q89 26 90 57Q84 48 78 57Q69 61 65 51Q55 60 51 62Q42 62 38 53Q33 52 30 58Q22 65 19 54Z"/>
    <path fill="${cream}" stroke="#e4ac76" stroke-width="1.4" d="M8 51Q12 20 50 18Q84 19 92 49C91 59 86 46 79 53C67 63 67 38 56 53Q46 65 40 51Q35 45 29 54C20 65 21 42 14 51Q8 58 8 51"/>
    ${line("white",4,"M19 41Q26 30 36 30")}
    <path fill="#357886" d="M3 73Q50 84 97 73Q91 91 50 92Q9 91 3 73"/>
    <path fill="#b5e1d9" d="M3 73Q50 84 97 73Q88 83 50 85Q12 83 3 73"/>
    ${line("#ffcb72",2,"M11 81Q50 95 89 81")}${holly}`);

  const biscuit = cut("biscuit","treats","Raspberry jam biscuit",44,`
    ${glaze("jam","#ffc393","#ec3348","#9f0b34")}
    ${glaze("biscuit","#fff3bb","#ffcf7e","#d68538")}
    ${group("translate(0 6)",ring(14,dot(50,15,10,"#ae4c29")))}
    ${ring(14,dot(50,15,10,"#e99d51"))}
    ${dot(50,50,40,"url(#ow-biscuit)")}
    ${ring(14,`<path fill="${cream}" d="M42 15Q50-2 58 15Q49 7 42 15"/>${dot(50,17,2.2,"#fffeeb")}${dot(56,22,1.4,"#99532a")}`)}
    <path fill="#943320" d="M50 80C38 68 21 58 21 44C21 28 40 22 50 36C60 22 79 28 79 44C79 58 62 68 50 80"/>
    <path fill="url(#ow-jam)" d="M50 77C37 65 23 57 23 46C23 32 38 27 50 40C62 27 77 32 77 46C77 57 63 65 50 77"/>
    ${line("#fff3d0",4,"M30 45Q31 38 38 38")}
    ${line("#fff4bd",2.5,"M49 81Q63 69 71 62")}`);

  const log = cut("log","treats","Snowy Yule log",52,`
    ${glaze("log","#d9986a","#803b2c","#46202a")}
    <path fill="url(#ow-log)" d="M25 38 57 19C90 4 112 59 82 72L50 89Z"/>
    ${line("#d4885c",2,"M63 53 87 40M61 69 76 61M79 59 90 53M60 78 79 68")}
    ${dot(35,63,31,"#672635")}${dot(35,62,28,"#ad5532")}
    ${line("#ffdaa1",6,"M34 61C37 55 44 59 41 65C37 73 22 69 23 59C24 44 47 42 52 58C59 78 33 91 18 77C0 61 15 29 41 38")}
    <path fill="${cream}" stroke="#e4ac76" stroke-width="1.4" d="M10 44Q8 41 21 32L56 14Q77 6 90 29Q93 34 88 35Q80 29 77 38Q72 47 66 41Q59 38 57 49Q55 53 51 46C45 35 31 34 21 40Q8 49 10 44"/>
    ${group("translate(18 -1) scale(.81)",holly)}
    ${dot(71,24,2,"white")}${dot(83,30,2,"white")}`);

  const apple = cut("apple","treats","Candy apple",47,`
    ${glaze("apple","#ffab66","#e92838","#8f1434")}
    ${line("#97552f",7,"M45 47 60 6")}${line("#f4b965",4,"M44 47 59 6")}
    <path fill="url(#ow-apple)" d="M50 34C26 19-2 43 20 82Q31 97 50 91Q69 97 80 82C102 43 74 19 50 34"/>
    ${line("#ffdab0",5,"M23 54Q24 41 35 40")}
    <path fill="#602739" d="M14 67Q31 80 49 65Q71 52 87 65Q78 105 50 94Q23 103 14 67"/>
    ${line("#ffe6ba",3.6,"M15 66Q32 79 50 64Q71 51 86 64")}
    ${line("#ff8171",3,"M25 79l1 3M42 76l-3 3M72 79l4-3M63 66l4 2M54 81l2 3")}
    ${dot(32,85,2,"#fff6d0")}${dot(61,74,2,"#ffcb4e")}${dot(77,69,2,"#bbf3d8")}${dot(47,83,2,"#9be7cb")}
    ${group("translate(13 7) rotate(14 40 16) scale(.81)",bow)}`);

  const sled = cut("sled","cozy","Little red sled",54,`
    ${glaze("sled","#ffe295","#d48c3f","#894522")}
    <g transform="rotate(-12 50 56)">
      ${line("#8f1734",5,"M27 54V76M59 54V76M8 76H74Q94 76 92 60Q90 52 82 56")}
      <path fill="url(#ow-sled)" d="M5 54 17 48H76L69 60H5Z"/>
      ${line(cream,2,"M9 54H70")}
      <path fill="#834230" d="M13 33 63 53 65 48 15 28Z"/>
      <path fill="#145546" d="M13 18 25 25 23 14 40 28 40 22 52 31 62 35 55 37 71 49 54 47 55 55 34 47 34 53 17 42 14 44 10 37 16 31Z"/>
      <path fill="#30805b" d="M13 18 25 25 23 14 40 28 40 22 52 31 62 35 55 37 71 49 15 30Z"/>
      ${line("#fff6e1",4,"M14 17 25 25 23 15 41 28 40 23 52 32")}
      ${line("#d32139",5,"M40 22 27 51")}${line("#ffd271",2,"M43 24 31 51")}
      ${line("#b71d3e",6,"M17 61V86M51 61V86M4 87H65Q84 86 80 71Q77 63 70 69")}
      ${line("#ff6759",2,"M5 85H65Q82 85 79 71M15 63V82M49 63V82")}
    </g>`);

  const skate = `${line("#6f8191",5,"M19 67V82M51 67V82M8 82H60Q71 82 71 74")}
    ${line("#ffeec8",2,"M8 81H60Q70 81 70 74")}
    <path fill="#683038" d="M9 56H35L66 63Q61 76 33 68L28 72H9Z"/>
    <path fill="#dfb883" stroke="#cb985d" stroke-width="2" d="M6 11H44V35Q43 43 58 48Q69 51 66 64Q55 71 31 65H9Z"/>
    <path fill="${cream}" d="M6 11H43V35Q42 44 58 49Q68 52 65 61Q52 66 32 60H10Z"/>
    <path fill="#c92a42" d="M5 5H45V19H5Z"/>
    ${line("#fc9670",2,"M8 9H42M8 15H42")}
    ${line("#b42a3e",3.6,"M33 25H46M33 33H46M35 43 47 40M42 52 51 46")}
    <path fill="#eaad42" d="M21 31 24 37 31 40 24 43 21 50 18 43 11 40 18 37Z"/>`;
  const skates = cut("skates","cozy","Ice skates",49,`
    ${group("translate(28 -2) rotate(10 34 42) scale(.91)",skate)}
    ${group("translate(2 20) rotate(-7 32 41) scale(.91)",skate)}`);

  const train = cut("train","cozy","Toy steam train",54,`
    ${glaze("engine","#52ae82","#147663","#144857")}
    ${dot(69,20,8,"#c8d6db")}${dot(58,16,10,"#bad4d8")}${dot(48,13,9,"#a5c4d4")}${dot(48,12,7,"#fef8e3")}${dot(58,14,9,"#fff8e8")}
    <path fill="#b12639" d="M8 26H47V69H8Z"/>
    <path fill="#e94042" d="M10 34H46V63H10Z"/>
    <rect x="16" y="36" width="22" height="24" rx="8" fill="#ffd279"/>
    <rect x="19" y="39" width="16" height="18" rx="5" fill="#244057"/>
    ${line("#82b7be",2.4,"M22 46 26 42M23 53 31 45")}
    <rect x="3" y="22" width="49" height="10" rx="5" fill="url(#ow-engine)"/>
    ${line("#ffda86",2,"M7 31H48")}
    <path fill="#304552" d="M60 28H81L77 46H64Z"/>
    ${line("#d79b39",5,"M60 28H81")}${dot(53,43,7,"#ffb736")}
    <path fill="url(#ow-engine)" d="M44 42H78Q93 43 86 70H44Z"/>
    ${line("#ffd97f",4,"M48 43V67M75 43V67")}${line("#e5ecc2",2,"M53 47H70")}
    ${dot(87,54,5,"#ef962b")}${dot(88,53,3,cream)}
    <path fill="#bc2039" d="M4 65H89L98 82H83L80 73H4Z"/>
    ${[23,52,75].map((x,i)=>group(`translate(${x} 76) scale(${i ? .78 : 1.13})`,dot(0,0,15,"#263446")+dot(0,0,11,"#fbc354")+dot(0,0,8,"#b1243a")+dot(0,0,4,cream))).join("")}
    ${line("#e5902f",3.5,"M23 76H52")}${dot(23,76,2,cream)}${dot(52,76,2,cream)}`);

  const postbox = cut("postbox","cozy","Santa’s postbox",50,`
    ${glaze("post","#ff6556","#d02136","#8d1330")}
    <path fill="url(#ow-post)" d="M19 22Q21 7 50 6T81 22V90H19Z"/>
    <rect x="13" y="85" width="74" height="10" rx="4" fill="#1e4147"/>
    ${line("#ffcc76",3,"M20 83H80M18 26H82")}
    <path fill="#c8e0de" d="M11 24Q10 6 49 4Q89 6 89 24Z"/>
    <path fill="#fffaf0" stroke="#b3cdd2" stroke-width="1.4" d="M11 23Q10 6 49 3Q89 6 89 23Q77 17 71 21Q67 30 60 21Q40 19 36 23Q28 38 24 21Z"/>
    <rect x="25" y="32" width="50" height="12" rx="5" fill="#73303a"/>
    ${line("#40192c",4,"M30 37H70")}
    <g transform="rotate(-9 50 43)">
      <path fill="#f5cb82" d="M30 37H70V63H30Z"/>
      <path fill="#fff3d4" d="M30 61 49 46 70 61ZM30 37H70L50 52Z"/>
      ${dot(50,51,4,"#ba163a")}
    </g>
    <path fill="#ffdd88" d="M50 79C29 67 45 62 50 68C55 62 71 67 50 79"/>
    ${line("#ffdb7b",2,"M28 73H36M64 73H72")}`);

  const mouse = cut("mouse","animals","Christmas mouse",50,`
    ${glaze("mouse","#f8d2a3","#c8916b","#a76953")}
    ${line("#dd8b78",4,"M61 85C95 97 99 61 86 62Q79 62 81 69")}
    ${dot(50,71,23,"url(#ow-mouse)")}${dot(50,76,16,cream)}
    ${pair(`${dot(26,29,22,"url(#ow-mouse)")}${dot(26,29,16,"#d26a66")}${dot(25,30,13,"#ffa8a0")}
      <ellipse cx="35" cy="92" rx="10" ry="5" fill="#c17b61"/>`)}
    <path fill="#aa1737" d="M36 58H49L39 90 21 84Z"/>
    ${line("#ffd27a",3,"M29 74 41 79M26 80 39 85")}
    <rect x="25" y="54" width="50" height="16" rx="8" fill="#e1273f"/>
    ${line("#ff9273",2,"M31 65Q49 70 67 65")}
    <path fill="url(#ow-mouse)" d="M22 46Q24 20 50 20Q76 20 78 46C80 70 20 70 22 46"/>
    ${pair(`${eye(38,42,4)}${dot(31,50,4,"#f49283")}
      ${line("#72413a",1.5,"M35 51 16 48M34 54 17 58")}
      ${dot(40,74,5,"#d69271")}${dot(40,73,4.5,"#f6c399")}`)}
    <ellipse cx="50" cy="53" rx="13" ry="9" fill="${cream}"/>
    ${line("#853b41",1.6,"M44 55Q47 59 50 54Q53 59 56 55")}${eye(50,49,4.5)}
    ${group("translate(26 6) rotate(16 30 14) scale(.58)",holly)}`);

  const hedgehog = cut("hedgehog","animals","Hedgehog in a scarf",51,`
    ${glaze("spines","#be7545","#83402e","#4d2231")}
    <path fill="url(#ow-spines)" d="M9 76 2 70 9 63 2 56 10 52 4 42 15 39 11 28 24 27 23 16 33 18 38 7 46 15 56 6 59 16 69 11 70 23 80 20 77 33 85 34 80 50 67 88 26 90 15 87 18 81 5 82Z"/>
    ${line("#edb068",2.5,"M22 36l-2 7 6-2M35 27l-1 6 5-3M51 20l-2 5 6-2M20 53l-4 6 6-2M18 69l2 6 5-4M37 43l-5 6 6-2M28 62l1 6 4-5")}
    <path fill="#f8c995" d="M36 84C37 43 65 21 80 49L93 59Q79 73 72 73Q79 94 52 92Z"/>
    <path fill="${cream}" d="M45 87Q50 66 69 61L92 59Q79 73 72 73Q79 94 52 92Z" stroke="#dc944a" stroke-width="1.8"/>
    ${dot(56,42,9,"#e8ac71")}${dot(56,42,5,"#b85b45")}
    ${eye(74,51,3.8)}${eye(92,57,5.5)}${dot(64,58,4,"#f3937e")}
    ${line("#653334",1.7,"M78 62Q80 67 85 63")}
    <path fill="#a21536" d="M49 62 26 78 33 91 55 72Z"/>
    ${line("#ffd072",3,"M32 75 39 86M38 71 45 82")}
    <path fill="#eb3436" d="M41 47Q48 64 73 67Q84 74 72 80Q49 76 36 57Q32 51 41 47"/>
    ${line("#fc9b76",2,"M41 55Q50 68 68 71")}
    ${dot(56,81,6,"#ce824b")}${dot(53,92,5,"#873c30")}${dot(68,90,5,"#873c30")}`);

  const corgi = cut("corgi","animals","Corgi with a jingle bell",51,`
    ${glaze("corgi","#ffda86","#e48931","#aa4127")}
    <path fill="#0f6058" d="M14 57H86L77 83Q50 99 23 83Z"/>
    ${pair(`<path fill="url(#ow-corgi)" d="M13 47C4 26 5 4 12 4Q27 6 40 30Z"/>
      <path fill="#af482f" d="M18 43Q9 28 14 14Q25 17 34 31Z"/>
      <path fill="#ffaca0" d="M20 39Q13 24 15 18Q25 22 28 31Z"/>`)}
    <path fill="url(#ow-corgi)" d="M8 61Q12 23 50 23Q88 23 92 61Q78 83 50 83Q22 83 8 61"/>
    <path fill="${cream}" stroke="#dfa668" stroke-width="1.4" d="M4 54Q22 63 38 56Q48 47 46 23H54Q52 47 62 56Q78 63 96 54Q89 75 69 81Q50 90 31 81Q11 75 4 54"/>
    ${pair(`${eye(30,48,5.5)}${line("#fff1ba",4,"M26 38 31 36")}${dot(22,61,4,"#ffac8b")}`)}
    <path fill="#782039" d="M38 65H62Q60 78 50 78T38 65"/>
    <ellipse cx="50" cy="73" rx="7" ry="6.5" fill="#f06c7b"/>
    ${line(ink,2.3,"M37 63Q43 70 50 62Q57 70 63 63")}
    <path fill="${ink}" d="M42 55C42 50 58 50 58 55Q56 62 50 63T42 55"/>${dot(46,55,1.7,"#fff")}
    ${dot(50,89,10,"#bd5d1e")}${dot(50,88,9,"#ffbd3f")}${dot(47,85,3,cream)}${dot(50,91,2,"#8b4431")}
    ${line("#8b4431",2,"M50 91V97")}`);

  const alpaca = cut("alpaca","animals","Woolly alpaca",51,`
    ${glaze("wool","#fffef0","#ffebc6","#e0aa70")}
    ${pair(`<path fill="#d6996b" d="M27 37C0 9 16-9 34 13L43 30Z"/>
      <path fill="#ef8983" d="M29 30Q17 20 20 10Q29 12 35 26Z"/>`)}
    <rect x="24" y="39" width="52" height="53" rx="13" fill="url(#ow-wool)"/>
    ${repeat(4,i=>dot(29+14*i,87,10,"#ecc091"))}
    <path fill="#af2145" d="M23 58Q50 74 77 58L79 80Q50 94 21 80Z"/>
    ${line("#ffce5e",3,"M24 70 31 78 40 73 49 82 58 73 68 78 76 70")}
    ${line("#0c6a62",5,"M21 81Q50 93 79 81")}
    ${repeat(5,i=>dot(22+14*i,[85,89,91,89,85][i],5,["#db2548","#e59829","#197863","#e59829","#db2548"][i]))}
    ${dot(50,44,29,"url(#ow-wool)")}
    ${pair(`${dot(24,46,11,"#fde4ba")}${dot(29,33,13,"#fbe0b5")}
      ${eye(36,44,4)}${dot(29,52,4,"#fa9e88")}`)}
    <ellipse cx="50" cy="55" rx="14" ry="12" fill="#ce8c63"/>
    ${line(ink,2.2,"M44 58Q48 62 50 56Q52 62 56 58M50 56V52")}
    <path fill="${ink}" d="M44 50Q50 47 56 50L50 55Z"/>
    ${repeat(3,i=>dot(36+14*i,[24,20,24][i],12,"url(#ow-wool)"))}
    ${line(cream,3,"M29 23Q30 17 36 17M43 18Q44 12 50 13")}`);

  const rose = cut("rose","nature","Christmas rose",48,`
    ${glaze("rose","#fffdf5","#fff4de","#f4a292")}
    ${ring(5,`<path fill="#126053" d="M50 50Q3 46 21 9Q54 12 50 50"/>
      <path fill="#369169" d="M21 9Q54 12 50 50Z"/>${line("#b9c984",1.4,"M46 45 26 16")}`)}
    ${ring(5,`<path fill="url(#ow-rose)" stroke="#e8a587" d="M50 53Q18 24 36 11Q50 1 64 11Q82 24 50 53"/>
      <path fill="#fffdf1" d="M48 45Q25 22 42 14Q35 25 48 45"/>`)}
    ${dot(50,50,13,"#ce7127")}
    ${ring(9,line("#ffcb46",2.5,"M50 50V32")+dot(50,32,3,"#ffc349"))}
    ${dot(50,50,9,"#f7ae2e")}${ring(5,dot(50,44,2,cream))}`);

  const orange = cut("orange","nature","Spiced orange slice",46,`
    ${glaze("orange","#ffcc54","#ed6f1b","#b43511")}
    ${dot(50,51,45,"#aa3b14")}${dot(50,49,45,"#ff9a26")}${dot(50,49,42,"#fff0ba")}
    ${ring(9,`<path fill="url(#ow-orange)" d="M50 45Q47 45 38 17Q39 10 50 11Q62 10 62 17Q52 45 50 45"/>
      ${line("#ffd66c",2,"M44 16 47 25M51 20 51 31")}
      ${dot(50,17,2.5,"#84301d")}${dot(50,16,1,"#bf6439")}`)}
    ${dot(50,50,6,cream)}
    ${group("translate(23 1) scale(.55)",bow)}`);

  const nut = `<path fill="url(#ow-acorn)" d="M4 19H44Q48 47 24 58Q0 47 4 19"/>
    ${line("#ffe2a4",3,"M10 29Q8 36 14 43")}
    ${line("#6c3629",4,"M24 9Q22 3 28 1")}
    <path fill="#6b3329" d="M1 22Q1 6 24 6Q47 6 47 22Q45 27 24 26Q3 27 1 22"/>
    ${line("#ce7547",2,"M7 17l4 4 4-4m3 0 4 4 4-4m3 0 4 4 4-4M13 11l4 3 4-3m3 0 4 3 4-3")}`;
  const acorns = cut("acorns","nature","Golden acorns",49,`
    ${glaze("acorn","#ffcd64","#d37c2d","#8e3425")}
    <path fill="#176755" d="M54 43Q30 48 29 33Q10 37 15 24Q-2 18 8 9Q17 2 24 14Q34 2 39 19Q58 14 54 43"/>
    <path fill="#429258" d="M54 43 8 9Q17 2 24 14Q34 2 39 19Q58 14 54 43"/>
    ${line("#f2d68d",1.5,"M16 15 59 46")}
    ${group("translate(44 29) rotate(-19 24 30)",nut)}
    ${group("translate(11 38) rotate(28 24 30)",nut)}
    ${berry(58,23)}${berry(49,29)}${berry(59,33)}`);

  const cap = `<path fill="#e2a572" d="M28 30H46Q46 50 51 63C46 72 29 72 23 63Q28 50 28 30"/>
    <path fill="${cream}" d="M30 41H41Q37 50 44 64Q35 68 26 62Z"/>
    <path fill="#8a3431" d="M1 33Q36 6 73 33Q73 44 37 44T1 33"/>
    <path fill="url(#ow-cap)" d="M1 33Q20-2 37 1Q54-2 73 33Q66 41 37 40Q8 41 1 33"/>
    ${dot(18,29,4,cream)}${dot(32,22,4,cream)}${dot(43,31,4,cream)}${dot(56,23,3,cream)}
    <path fill="#d8e4e0" d="M11 17Q37-17 61 17Q53 13 47 17Q41 22 35 16Q21 14 11 17"/>
    <path fill="#fffdf1" stroke="#bbd9db" stroke-width="1.5" d="M9 17Q37-23 64 17Q49 11 42 16Q25 10 11 17"/>`;
  const mushrooms = cut("mushrooms","nature","Snowy mushrooms",50,`
    ${glaze("cap","#ff7956","#dd2d31","#a31132")}
    ${group("translate(3 10) rotate(-9 36 40)",cap)}
    ${group("translate(49 43) rotate(10 23 24) scale(.63)",cap)}
    <path fill="#167058" d="M8 87 3 69 18 79 21 67 34 81 52 79 63 89 83 79 96 69 93 87Z"/>
    <path fill="#bfdbd8" d="M1 88Q20 73 49 80Q87 76 99 88Q85 95 50 95Q16 95 1 88"/>
    <path fill="#fffbed" d="M1 88Q20 73 49 80Q87 76 99 88Q43 84 1 88"/>
    ${berry(28,84)}${berry(20,79)}${berry(18,88)}`);

  return [pudding,biscuit,log,apple,sled,skates,train,postbox,mouse,hedgehog,corgi,alpaca,rose,orange,acorns,mushrooms];
})();
