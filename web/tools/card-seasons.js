// Six double exposures on an 800 × 700 sheet. The second print contains
// only pools of light, registered to windows, branches and reflections in the first.
const CardSeasons = (() => {
  "use strict";
  const many = (n,fn) => Array.from({length:n},(_,i)=>fn(i)).join("");
  const cut = (fill,d) => `<path fill="${fill}" d="${d}"/>`;
  const line = (stroke,width,d) => `<path stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" fill="none" d="${d}"/>`;
  const at = (x,y,k,angle,art) => `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${k})">${art}</g>`;
  const wash = (alpha,art) => `<g opacity="${alpha}">${art}</g>`;
  const mark = (fill,x,y,rx,ry=rx) => `<ellipse fill="${fill}" cx="${x}" cy="${y}" rx="${rx}" ry="${ry}"/>`;
  const use = id => `<use href="#${id}"/>`;
  const blend = (id,colors) => `<linearGradient id="${id}" x2="0" y2="1">${colors.map((c,i)=>
    `<stop offset="${i/(colors.length-1)}" stop-color="${c}"/>`).join("")}</linearGradient>`;
  const aura = (id,c) => `<radialGradient id="${id}"><stop stop-color="${c}" stop-opacity=".85"/>
    <stop offset=".46" stop-color="${c}" stop-opacity=".28"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`;
  const flame = "url(#amber)";
  const spark = (x,y,r) => mark(flame,x,y,r*7)+mark("#fffadf",x,y,r);
  // Reproducible scatter, so the pinpricks match in the editor and export.
  const stars = (n,h) => many(n,i=>at((i*137+i*i*13+h)%797,(i*29+i*i*11+59)%h,.78+i%4*.23,0,
    i%8 ? mark("#ffedbd",0,0,1) : mark(flame,0,0,17)+cut("#fffacd","M0-7Q0 0 5 0Q0 0 0 7Q0 0-5 0Q0 0 0-7")));
  function scene(name,colors,art,lights) {
    return [name,colors[0],colors[colors.length-1],
      `<defs>${blend("sky",colors)}${aura("mist","#fff2cb")}</defs>${cut("url(#sky)","M0 0H800V700H0Z")}${art}`,
      `<defs>${aura("amber","#ffb445")}${aura("pearl","#fff0ca")}</defs>${lights}`];
  }

  // Broken horizontal strokes rather than a mirrored copy of the skyline.
  function reflection(x,y,height,width,ink) {
    return `<g fill="${ink}">${many(18,i=>{
      const dx = x + ((i*29)%19-9)*width/29, dy=y+Math.round(height*i/18);
      const w = Math.round(width*(18-i)*(1+i%3)/72);
      return `<path d="M${Math.round(dx)-w} ${dy}l${w*2}-2-3 3-${w} 1Z" opacity=".${8-i%6}"/>`;
    })}</g>`;
  }

  function canal() {
    const palaces = [[-8,479,1.04,"#bc644b"],[124,457,.77,"#cd8e61"],[223,442,.45,"#b96451"],
      [804,476,-1,"#c48a67"],[677,458,-.69,"#aa5950"],[588,445,-.45,"#dd9f65"]];
    const facade = (x,y,s,color,lit) => {
      const windows = (row,i) => {
        const on = (Math.abs(x)+i+row*3)%5!==0 && (i+row)%3!==0;
        if (lit && !on) return "";
        return at(19+29*i,-37-row*80,1,0,lit
          ? mark(flame,0,-21,35,41)+use("lamp")
          : use("window"));
      };
      const balcony = line("#373141",2,"M12-196H113M12-174H113M12-183H113")+
        many(12,i=>line("#373141",2,`M${13+i*9}-196v22`))+
        line("#ffeece",4,"M6-173H121")+line("#ffe9cd",2,"M13-197H113")+
        line("#204e42",7,"M12-194q26 26 51 1q24 26 50-1")+mark("#972c31",63,-192,6);
      return `<g transform="translate(${x} ${y}) scale(${s} ${Math.abs(s)}) skewY(-7)">${lit ? "" :
        cut(color,"M0-342H131V0H0Z")+cut("#694148","M128-343L0-382V-343Z M24-355v-48h17v43Z")+
        cut("#fff2d6","M0-392L133-344H108L0-378M20-410h26v8H20ZM0-346h133v8H0Z")+
        cut("#693445","M0-338H131v9H0ZM0-17h131V0H0Z")+
        many(4,i=>line("#ffddae",3,`M0 ${-22-i*80}h131`))}${many(4,r=>many(4,i=>windows(r,i)))}
        ${lit ? "" : balcony+wash(.33,cut("#4e2041","M0-338H131V-324H15V-23H0ZM7-170H120L110-163H15Z"))}</g>`;
    };
    const pane = "M-7 0v-36Q-7-43 0-46Q7-43 7-36V0Z";
    const piles = `<path fill="#53394a" d="M0 0v-136l9-10 8 10V0Z"/>
      ${many(5,i=>cut("#e9ad86",`M0 ${-12-i*26}l17-10v12L0 ${-i*26}Z`))}
      ${cut("#fff5df","M-2-130l2-10 9-6 11 5 1 6-15-1Z")}`;
    const distant = `<path fill="#9d6d72" d="M215 469V413l48-6 13-33 42-5v-59l4-4 8-70 7 70 5 6v66h25v-26q0-22 22-32l3-27 3 27q22 10 22 32v23h20l12-36 12 35h95v100Z"/>
      ${line("#ffe6bd",5,"M319 309h22m24 49h55m-90-37v18m-10 10h20")}`;
    return scene("Winter canal",["#747a99","#ffc29a","#ffe4c1","#bd8b7e"],
      `<defs>${blend("water",["#ffdaa9","#a28083","#504961","#39394a"])}
        <g id="window">${cut("#452f40",pane)}${line("#ffd8ab",3,pane)}${line("#b7775a",2,"M0-44V0M-7-32H7M-7-15H7")}</g>
      </defs>
      ${mark("url(#mist)",323,270,259,193)}
      ${wash(.58,cut("#fff2ce","M0 117q81-16 141 6l145 22-101 2 53 12L0 137ZM800 94L599 130l39-2-173 25 335-29Z"))}
      ${distant}${cut("url(#water)","M0 436H800V700H0Z")}
      ${cut("#764653","M155 452Q394 318 615 448V452H528C516 385 282 392 265 449H155Z")}
      ${line("#fff0d8",8,"M176 441Q402 319 618 447")}
      ${cut("#502d3f","M0 488L279 428 290 449 0 501ZM800 489L531 425 513 452 800 499Z")}
      ${palaces.map(a=>facade(...a,false)).join("")}
      ${reflection(149,466,230,245,"#df9e70")}${reflection(425,444,205,142,"#ffdbb6")}${reflection(698,463,188,182,"#ce8674")}
      ${at(73,591,1.35,-3,piles)}${at(720,557,1,2,piles)}
      ${reflection(726,556,150,37,"#543145")}${reflection(125,593,95,182,"#241e39")}
      ${cut("#272236","M20 534C34 574 103 577 213 567Q264 560 271 525Q269 593 150 597Q54 597 20 534M41 565L10 521 9 486 26 493 20 498 27 504 20 510Z")}
      ${line("#e8ab7c",4,"M46 565Q128 612 255 565")}
      ${line("#37344b",5,"M116 557l102 64M690 591h65M136 668l-87 3")}
      ${line("#603e52",2.4,"M57 98q9-8 15 1q2-11 11-12M102 77q6-6 11 0q4-9 11-9M136 121q7-8 14-1q5-9 13-6")}`,
      `<defs><g id="lamp">${cut("#ffe594",pane)}${line("#bf6333",1.6,"M0-44V0M-7-32H7M-7-15H7")}</g></defs>
      ${palaces.map(a=>facade(...a,true)).join("")}${stars(49,192)}
      ${[47,119,223,554,653,757].map((x,i)=>reflection(x,490,45+[0,17,5,124,152,172][i],63,"#ffcd78")).join("")}`);
  }

  function bamboo() {
    const leaf = cut("currentColor","M0 0Q35-30 110-19Q63-12 41-3Q27 3 0 0")+
      line("#e1cc90",.8,"M2 0Q41-16 102-18");
    const twig = line("currentColor",3,"M0 0Q86-34 191-21")+
      [[12,-4,39,1],[26,-8,-25,.83],[44,-12,15,.88],[58,-15,-37,.89],[74,-16,53,.69],
        [88,-18,-20,.74],[104,-20,29,.93],[127,-23,-7,.94],[144,-23,22,.82],[169,-22,12,.93]]
        .map(([x,y,a,s])=>at(x,y,s,a,use("leaf"))).join("");
    const stalk = `<g fill="currentColor">${many(7,i=>at(0,-i*151,1,0,
      cut("currentColor","M-16 0Q-12-67-16-154H16Q12-65 16 0Z")+
      cut("#91b595","M-19-1q19-7 38 0v3q-16-4-38 0Z")+
      wash(.25,cut("#a9d0ac","M-12-4Q-9-87-13-148L-6-150L-8-9Z"))))}</g>`;
    const grove = [[125,1.3,-9],[310,.66,-19],[165,.8,11],[610,.8,-16],[696,1.12,5],[808,1,-8]]
      .map(([x,k,a])=>at(x,713,k,a,use("stalk"))).join("");
    const lamp = (x,y,k,lit) => at(x,y,k,0,(lit
      ? mark(flame,0,0,144,174)+mark("#ffdb81",0,0,38,52)+mark("url(#pearl)",0,-5,37,46)
      : line("#c19464",1.6,"M0-50V-295")+mark("#bb4e38",0,0,38,52)+
        line("#dbc082",1.3,"M-28-35Q0-29 28-35M-30 32Q0 38 30 32")+
        line("#d78e42",1.5,"M0 50V76")+
        cut("#c18049","M-2 72h4l8 49-4 2-5-25 2 27-4 1-2-24-1 21-6-3Z")+mark("#e6c27d",0,68,5,7)+mark("#cf5536",0,78,5))+
      cut("#3c322d","M-18-55H18V-47H-18ZM-18 47H18V56H-18Z")+
      wash(.53,many(5,i=>line("#7e492c",1.8,`M${i*7-14} -47Q${i*27-54} 0 ${i*7-14} 47`)))+
      line("#d7ad64",3,"M-18-52H18M-18 51H18"));
    const lanterns = lit=>lamp(91,246,.88,lit)+lamp(698,344,1.22,lit);
    return scene("Bamboo moon",["#092634","#18525a","#669688","#253e48"],
      `<defs><g id="stalk">${stalk}</g><g id="leaf">${leaf}</g><g id="spray">${twig}</g></defs>
      ${mark("url(#mist)",570,148,236,207)}${mark("#f3e2b7",570,148,68,79)}
      ${cut("#deccb0","M366 171L554 148 503 162 698 153 474 180Z")}
      <g color="#0d484b" opacity=".46">${grove}${at(226,371,1.23,-53,use("spray"))}${at(641,564,1.5,208,use("spray"))}</g>
      ${cut("#82afac","M0 527Q115 437 237 495T547 462T800 456V700H0Z")}
      ${cut("#cce2d6","M0 643Q187 496 412 581Q532 614 800 521V700H0Z")}
      ${cut("#80a5a4","M0 621Q123 620 362 677L0 700ZM800 681Q631 629 541 675L800 643Z")}
      <g color="#0a3337">${at(36,716,1.32,2,use("stalk"))}${at(782,744,1.64,-6,use("stalk"))}</g>
      ${lanterns(false)}
      <g color="#2b6354">${at(-10,428,.99,-14,use("spray"))}${at(800,205,1.2,196,use("spray"))}</g>
      <g color="#0a3535">${at(-24,21,1.37,17,use("spray"))}${at(-19,69,1,35,use("spray"))}
      ${at(807,31,1.04,165,use("spray"))}${at(807,623,1.32,218,use("spray"))}
      ${at(-8,703,1.52,-37,use("spray"))}${at(66,699,1.19,-7,use("spray"))}${at(790,711,1.57,195,use("spray"))}</g>
      ${cut("#e5f5eb","M0 45Q44 14 113 42L209 58Q109 53 57 47L0 69ZM0 659Q84 590 174 556L99 600L57 617L0 677ZM800 602Q736 514 677 483L750 555L759 584Z")}`,
      lanterns(true)+stars(63,397)+wash(.6,mark("url(#pearl)",570,148,129,146)));
  }

  function camellias() {
    // A single engraved petal is overprinted in three uneven whorls.
    const petal = cut("currentColor","M-3 4C-25-8-49-34-40-70Q-36-91-20-89Q-14-102 3-96C14-99 17-86 25-88C58-71 34-22 11-4Z")+
      wash(.56,cut("#ffdcc1","M-40-66Q-37-91-20-89Q-12-105 3-96Q15-98 23-88Q41-84 40-61Q26-86-3-81Q-32-91-40-66Z"))+
      wash(.25,cut("#7a162a","M0 3Q-27-10-31-53L-10-23L-15-68L-2-31L13-71L5-17L28-57Q20-11 0 3"))+
      line("#ffb099",1.2,"M-7-21Q-24-54-24-71M4-36Q14-68 11-77M16-33Q29-55 28-68");
    const ring = (color,r,n,a) => `<g color="${color}">${many(n,i=>at(0,0,r-i%3*.034,a+i*360/n,use("petal")))}</g>`;
    const blossom = ring("#9e233e",1.11,8,10)+ring("#ca3e48",.89,7,3)+ring("#e77063",.62,6,8)+
      mark("#9f2a3c",0,0,23)+many(16,i=>at(0,0,.64+(i%5)*.135,i*22.5,
        line("#e8b45a",1.7,"M0 0Q-4-16 2-28")+mark("#ffe4a1",2,-28,3,5)))+mark("#d68036",0,0,8);
    const leaf = cut("currentColor","M0 0Q30-50 102-35Q140-26 164-27Q118 15 73 15Q27 17 0 0Z")+
      wash(.46,cut("#123232","M0 0Q86-12 164-27Q92 41 0 0"))+
      line("#c0ac76",1.3,"M0 0Q74-7 157-26M29-4L68-30M71-10L107-30M47-5L93 4M96-14L136-10");
    const berries = many(5,i=>at((i*39)%56,i*13,1,0,
      mark("#ab3b38",0,0,10)+mark("#e86748",0,-2,9,8)+mark("#ffda94",-3,-5,2)+mark("#76262d",1,-9,2)));
    const cluster = (x,y,k,a) => at(x,y,k,a,
      `<g color="#427264">${at(0,-10,1.28,5,use("leaf"))}${at(35,24,1.07,81,use("leaf"))}${at(71,41,1.05,37,use("leaf"))}</g>
      <g color="#184743">${at(-10,0,1.43,65,use("leaf"))}${at(57,13,1.39,42,use("leaf"))}</g>
      ${at(104,5,.94,0,use("berries"))}${at(-14,136,1,6,use("berries"))}${use("bloom")}`);
    const vine = line("#c89158",2,"M8-12Q102 63 50 215C5 354 117 418 50 548Q28 634 259 701");
    const glints = [[39,286],[56,380],[66,507],[102,633],[182,678],[70,177],[138,88],[198,58],[246,35],[9,335],[33,471]];
    const lights = glints.map(([x,y],i)=>spark(x,y,[4,7,4,5][i%4])).join("");
    const both = art=>art+`<g transform="translate(800 700) rotate(180)">${art}</g>`;
    return scene("Camellias",["#46172d","#902c3d","#60182c","#341b2a"],
      `<defs><g id="leaf">${leaf}</g><g id="berries">${berries}</g><g id="petal">${petal}</g><g id="bloom">${blossom}</g></defs>
      ${wash(.14,mark("url(#mist)",374,319,406,438))}
      ${both(vine+wash(.34,`<g color="#d59f71">${at(38,291,.62,-49,use("leaf"))}${at(68,416,.56,-31,use("leaf"))}
        ${at(66,471,.54,-122,use("leaf"))}${at(141,67,1.3,3,use("leaf"))}${at(149,63,1.1,-21,use("leaf"))}</g>`))}
      ${cluster(36,55,1.07,13)}${cluster(766,18,.86,80)}${cluster(41,626,.94,-72)}${cluster(706,652,1.11,204)}
      ${at(147,9,.55,-13,use("bloom"))}${at(788,523,.52,-33,use("bloom"))}
      ${both(glints.map(([x,y])=>mark("#e8b56f",x,y,2.6)).join(""))}`,
      both(lights)+stars(49,691));
  }

  function birches() {
    const trunk = `<path fill="url(#bark)" d="M-24 15Q-3-194-23-344Q-35-456-15-607L-22-790H6L13-604Q-2-388 12-292Q34-37 22 16Z"/>
      ${cut("#4c4553","M-26 0Q-15-154-17-250Q-6-183-9-77L3-91L-16-16ZM-25-508Q-22-597-43-711L-28-662L-9-710Q-27-560-25-508")}
      ${many(24,i=>{
        const s = i%2 ? -1 : 1;
        const edge = i<8 ? 17 : i<18 ? 12 : 9;
        return at(s*edge+(i>9?-6:2),-i*29-7+(i*13)%16,.52+(i*11%8)*.06,i%3*6-7,
          cut("#504854",`M0 0l${-s*(6+i%4*3)} 1 4 2 ${-s*6} 4 ${s*12} -1 -3 3 ${s*5} 3Z`)+
          line("#514553",1.5,`M0 -9l${-s*(11+i%4*4)} 3`));
      })}`;
    const fork = cut("#655159","M0 0Q33-58 57-72Q119-110 201-272Q151-142 74-72Q27-31 0 19")+
      line("#675260",3,"M50-63Q80-89 70-195M72-129L39-173M72-158L92-198M130-140Q228-160 258-198M171-151L206-186M169-203L261-264M195-222L225-224M113-114L126-197")+
      line("#f8ede3",4,"M12-25Q37-59 58-75L105-114M142-148Q184-155 219-179");
    const distant = many(23,i=>at(i*37,539-(i*17%43),.21+i%5*.045,i%2*13-6,
      use("birch")+at(0,-265,.58,6,use("fork"))+at(0,-540,.81,-64,use("fork"))+at(0,-715,.64,-25,use("fork"))));
    const lights = [[-3,224],[24,244],[52,250],[85,242],[118,216],[155,176],[188,150],[221,145],[255,157],[276,183]];
    const string = line("#6d5441",2,"M-3 224C60 275 98 237 155 176Q218 108 276 183")+
      lights.map(([x,y])=>line("#78513b",1.5,`M${x} ${y-3}v13`)+mark("#c58c4b",x,y+9,3.5,5)).join("");
    const lamps = lights.map(([x,y])=>spark(x,y+9,6.5)).join("");
    const span = art=>art+`<g transform="translate(807 39) scale(-.78 1)">${art}</g>`;
    return scene("Birch grove",["#7c939e","#eed2b5","#ffeecc","#e4cfc7"],
      `<defs>${blend("bark",["#dcccc8","#fff4d5","#fffef3"])}<g id="birch">${trunk}</g><g id="fork">${fork}</g></defs>
      ${mark("url(#mist)",488,276,274,287)}${mark("#fff8dc",488,276,44,51)}
      ${wash(.22,distant)}
      ${cut("#af9fa6","M0 460Q167 373 283 441Q421 511 532 448T800 412V593H0Z")}
      ${wash(.54,at(-26,62,1.07,0,distant))}
      ${cut("#faf2e7","M0 445Q110 430 338 491Q470 464 800 478V700H0Z")}
      ${cut("#c6c6d1","M800 449Q510 450 372 501Q229 547 0 523V700H800Z")}
      ${cut("#fffcf2","M0 515Q203 566 506 524Q304 581 539 615Q695 638 800 588V700H0Z")}
      ${cut("#e6c6af","M415 486Q469 503 414 522C319 557 294 631 600 700H524Q210 584 404 519Q449 503 415 486")}
      ${cut("#a3afc0","M0 589L286 666 68 631 241 700H0ZM800 594L547 662 707 631 587 700H800Z")}
      ${at(179,523,.59,1,use("birch")+at(0,-365,.8,7,use("fork")))}
      ${at(612,542,.76,-4,use("birch")+at(1,-450,.8,-62,use("fork")))}
      ${cut("#eeeaf0","M146 537Q191 513 256 538Q222 544 146 537ZM548 557Q595 530 685 554Q629 564 548 557Z")}
      ${cut("#a6a8bc","M151 535L243 539L318 560L212 545ZM576 558L663 557L450 584Z")}
      ${at(106,620,1.02,-5,use("birch")+at(0,-403,1.2,18,use("fork")))}
      ${at(756,661,1.24,3,use("birch")+at(0,-313,1.6,-84,use("fork")))}
      ${at(-22,706,1.45,5,use("birch")+at(0,-277,1.18,13,use("fork")))}
      ${span(string)}
      ${cut("#fff7e6","M0 619Q22 598 68 623Q120 611 153 628Q118 634 0 630M635 661Q758 633 800 660V676Z")}
      ${line("#ae7261",2,"M12 698Q19 650 42 635M21 667L11 636M81 700Q84 661 123 647M94 670L95 637")}
      ${many(13,i=>mark("#b34736",9+i*9,632+i*39%23,4))}`,
      span(lamps)+wash(.65,mark("url(#pearl)",488,276,166,158))+stars(48,364));
  }

  function harbor() {
    const houses = [[159,442,.78,"#a94e49"],[214,450,.67,"#a9704e"],[258,449,.51,"#40606f"],[300,450,.61,"#8b4149"],
      [527,455,.48,"#b1744e"],[575,451,.79,"#623b44"],[648,452,1.1,"#bb5543"],[726,456,.92,"#41707a"],[788,450,1.07,"#c38b5e"]];
    const village = lit => houses.map(([x,y,s,c],i)=>at(x,y,s,0,
      (lit ? "" : cut(c,"M-40 2V-100L0-155L40-100V2Z")+cut("#362d42","M-44-94L0-162L45-94L0-139ZM17-127v-33h12v48Z")+
        line("#dfebed",9,"M-43-104L0-161L43-104M16-158H31")+line("#512f3d",2,"M-34-91H34M-34-49H34")+
        cut("#2c3147","M-8 0V-30H8V0Z"))+
      [[0,-108],[-21,-69],[0,-69],[21,-69],[-21,-24],[21,-24]].map(([a,b],j)=>{
        if (lit && (i+j)%3===0) return "";
        return at(a,b,1,0,(lit ? mark(flame,0,0,26) : "")+cut(lit?"#ffda7a":"#34394e","M-6-10H6V10H-6Z")+
          line(lit?"#bf7033":"#baaa97",1,"M0-10V10M-6-3H6"));
      }).join(""))).join("");
    const lamp = (x,y,lit) => at(x,y,1,0,lit ? mark(flame,0,0,97,114)+mark("#fff9db",0,0,10,15) :
      cut("#ded9c5","M-11 18H11L28 205H-27Z")+cut("#be4e41","M-16 73H16L21 124H-21ZM-14-13H14L0-36Z")+
      cut("#6d7888","M0 18H11L28 204H0Z")+cut("#18293e","M-18 14H18V23H-18ZM-14-15H14V14H-14ZM-6 204V174H6V204Z")+
      cut("#ffd48d","M-8-9H8V11H-8Z")+line("#122036",3,"M0-33V-56M-17-12H17M-26 14H26M0-10V12"));
    const water = many(45,i=>line(i%3?"#6c809f":"#a2a7bc",1+i%2,`M${i*229%800} ${475+i*43%220}l${28+i*53%77}-1`));
    const boat = cut("#0f2132","M-95 0Q-21 9 96-4L69 25Q18 35-80 24ZM-27-5V-31H40L53-6Z")+
      line("#142639",4,"M0-135V10M-34-32L43-35M-12-34V-65M31-34V-52")+
      line("#17243d",1.6,"M-80 3L0-134L89-3M-44 0L0-111L54 1")+
      line("#c8ced1",4,"M-95-1Q-4 9 96-6M-33-33H45M-16-24H4M15-24H30")+
      line("#ae493c",5,"M-71 25Q-4 34 65 26")+cut("#c9524a","M2-134L-33-124L2-117");
    return scene("Harbor lights",["#121f42","#365577","#b37973","#273c58"],
      `<defs>${blend("sea",["#476080","#243d58","#16233f"])}${aura("sundown","#fcc193")}</defs>
      ${mark("url(#sundown)",396,425,410,272)}
      ${wash(.35,cut("#f6ac98","M0 253L91 241 234 271 392 289 202 281ZM800 200L648 219 510 274 737 230 723 242 800 225Z"))}
      ${cut("#53617b","M0 340L111 344 199 303 231 331 254 327 364 385 489 349 513 357 607 301 649 310 717 286 800 321V464H0Z")}
      ${cut("#323c5b","M0 315Q141 351 228 392L321 364 424 409 569 367 800 411V475H0Z")}
      ${cut("url(#sea)","M0 453H800V700H0Z")}
      ${wash(.52,water)}${reflection(583,466,170,152,"#ce8e84")}${reflection(710,466,198,142,"#b47571")}
      ${village(false)}
      ${lamp(85,213,false)}
      ${cut("#172c41","M0 413L81 389 122 417 164 422 201 441 259 452 399 457 164 472 26 495 0 518ZM800 449L589 446 461 459 800 482Z")}
      ${cut("#d0dbe3","M0 413L68 388 101 392 126 417 86 406 62 430 12 417 0 435M105 424L137 413 171 421 186 440 128 426ZM800 448L604 442 532 453 765 452Z")}
      ${at(701,569,1.27,3,boat)}
      ${reflection(716,611,90,154,"#0c1827")}${at(223,502,.57,-2,boat)}`,
      `<defs><linearGradient id="beam"><stop stop-color="#ffe3a6" stop-opacity=".62"/><stop offset="1" stop-color="#fff3cf" stop-opacity="0"/></linearGradient></defs>
      ${stars(99,244)}
      ${cut("url(#beam)","M85 213L477 51V198Z")}
      ${village(true)}${lamp(85,213,true)}
      ${reflection(86,485,227,131,"#ffd587")}${reflection(305,464,134,88,"#ffbc75")}
      ${reflection(575,460,168,68,"#ff9b58")}${reflection(656,458,95,86,"#ffd27e")}
      ${spark(695,539,4.5)}${spark(731,540,4.5)}${spark(219,489,3)}`);
  }

  function peaks() {
    const heads = [[-37,-267,-20,1],[29,-212,6,.76],[68,-218,31,.72],[-58,-166,-43,.68],[-7,-226,19,.6]];
    const grass = cut("#704157","M0 0Q25-108-35-259Q23-133 5 0Z")+
      line("#754357",2.3,"M6-54Q31-127 28-205M7-46Q-7-118-56-158M23-134L66-209M-13-191L-5-219")+
      heads.map(([x,y,a,s])=>
        at(x,y,s,a,mark("#875360",0,0,8,20)+line("#bf8d80",1.7,"M-3-11V10M1-15V11M4-10V7")+
          cut("#fff1d8","M-10-1Q-10-30 3-22Q10-19 9-6Q-3-12-10-1"))).join("");
    const sheaf = lit => [[80,728,1,2],[52,735,.67,-12],[747,727,.89,-4],[658,722,.71,-18]]
      .map(([x,y,s,a])=>at(x,y,s,a,lit ? heads.map(([dx,dy],i)=>spark(dx,dy-14,i%2?4:5.5)).join("") : use("grass"))).join("");
    const ridges = `<path d="M0 222L76 161L94 174L129 124L142 133L153 114L210 232L234 218L295 294L366 351
      L412 332L453 278L482 311L524 253L548 265L583 200L616 219L653 148L690 175L728 85L745 103L777 66L800 90V570H0Z" fill="#866684"/>
      ${cut("#f3b69c","M0 222L76 161 49 221 26 209 0 294ZM76 161L94 174 129 124 142 133 153 114 113 227 100 197 69 261 76 222 32 318 65 194Z M153 114L210 232 234 218 295 294 236 244 264 295 209 257 198 306 186 237 163 190Z M412 332L453 278 482 311 524 253 548 265 583 200 616 219 653 148 690 175 728 85 745 103 777 66 800 90V198L771 110 747 150 742 130 696 277 715 166 674 215 669 184 644 229 625 292 592 237 586 324 563 279 521 313 520 286 484 329 453 301Z")}
      ${cut("#ffead2","M0 222L76 161 57 192 45 198 30 221ZM85 198L129 124 142 133 153 114 130 170 125 156 98 211ZM153 114L186 183 177 177 185 205 157 166ZM524 253L548 265 583 200 616 219 653 148 690 175 728 85 745 103 777 66 800 90V119L780 94 751 141 733 120 691 210 653 170 621 238 577 216 550 274Z")}
      ${cut("#674f77","M0 294L37 249 32 318 100 197 111 243 120 233 136 277 159 199 187 317 296 329 388 403 563 282 588 313 665 212 689 242 699 324 751 180 752 223 800 181V568H0Z")}`;
    const mist = cut("url(#haze)","M0 222H800V545H0Z");
    const clouds = cut("#ffddc7","M0 329Q21 349 66 343Q78 343 88 350Q122 349 128 364L253 389L126 384L190 402L0 373ZM800 281Q756 302 716 297Q686 297 671 319Q646 312 633 331L532 370L722 340L671 358L800 334Z");
    const scree = cut("#ffc3a5","M0 222L26 188 31 191 74 154 96 167 126 121 141 129 153 111 169 148 194 180 197 201 216 220 179 186 145 138 71 195 70 163 27 206Z M524 253L560 237 575 201 588 196 608 206 623 193 653 145 665 152 672 148 690 169 699 142 713 126 719 101 729 81 743 91 771 66 784 60 799 89 778 83 727 112 690 182 658 163 621 234 570 217Z");
    const gorges = cut("#bf858c","M18 259L109 177 25 287 69 226 51 269 1 323M108 232L151 144 133 201 161 173 135 229 126 216 86 273M153 113L193 223 174 201 180 227 164 193 159 207ZM214 242L251 278 254 305 296 343 241 312ZM800 155L774 95 786 147 778 131 773 173 753 222 756 178 728 234 744 173 731 195 743 145 731 163 765 99L753 139 774 77ZM633 198L646 181 631 238 611 273 609 262 566 326 586 286 584 313 563 348 564 307 580 284 587 245 594 256 602 224 616 246Z");
    const crags = `${cut("#fff0d0","M0 223L32 211 28 229 47 191 78 157 60 193 46 206 44 217 20 243M87 202L112 156 115 166 127 147 132 154 154 115 143 168 137 158 117 207 111 197 99 214ZM184 203L195 222 211 240 204 221 212 225 242 271M610 226L653 148 639 190 657 161 671 170 684 193 653 183 643 199 638 194M684 204L711 129 705 155 726 85 724 125 736 108 742 120 738 106 744 128 739 119 717 161 715 151 699 177 704 159ZM743 142L759 104 751 116 777 65 786 79 767 98 753 134 753 126Z")}
      ${line("#ffddb9",1.5,"M2 266l32-37M15 261l8-11M96 188l-9 31M123 160l-69 128M124 188l-10 32M159 138l41 120M196 219l51 55M582 220l-31 56M574 235l-4 19M667 179l-26 53M663 206l-14 24M691 207l-32 56M706 182l-9 39M777 98l-24 63M779 115l16 56")}`;
    const edge = d=>cut("#7e5779",d)+line("#ffd0bb",2.5,d);
    return scene("Rose peaks",["#7b709d","#ffc194","#f9b899","#b77986"],
      `<defs>${blend("haze",["#ec9d9100","#f3999a88","#ffdab3"])}${blend("snow",["#fae1d4","#d69db0","#987d9e"])}
      <g id="grass">${grass}</g></defs>
      ${mark("url(#mist)",332,235,231,230)}
      ${scree}${ridges}${gorges}${crags}${mist}${wash(.42,clouds)}
      ${edge("M-4 361Q44 366 95 388L131 389Q238 440 250 473L315 491L343 518Q488 498 521 445Q559 430 621 426L651 391L682 393L742 353L804 347V705H-4Z")}
      ${cut("#a16e89","M0 404Q94 384 176 456L257 474Q314 481 371 539Q431 571 492 513Q613 488 662 433L775 408L800 399V600H0Z")}
      ${cut("url(#snow)","M0 439Q99 447 245 525T800 463V700H0Z")}
      ${cut("#ffead1","M800 571Q655 494 353 630Q663 548 800 644ZM0 567Q109 547 239 596Q142 588 0 632Z")}
      ${sheaf(false)}
      ${cut("#6e4d70","M0 639L96 700H0ZM800 670L716 700H800Z")}`,
      stars(73,208)+wash(.25,clouds)+sheaf(true)+wash(.68,crags)+
      wash(.41,mark("url(#pearl)",125,155,192,132)+mark("url(#pearl)",715,101,183,120)));
  }

  return [canal(), bamboo(), camellias(), birches(), harbor(), peaks()];
})();
