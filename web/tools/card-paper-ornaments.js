// Small paper keepsakes. Each symbol travels alone when rendered on the pop-up stage.
const PaperOrnaments = (() => {
  "use strict";
  const piece = (key,cat,label,size,body) => ({id:"o-p-"+key,cat,label,size,ratio:1,body});
  const path = (fill,d) => `<path fill="${fill}" d="${d}"/>`;
  const line = (stroke,width,d) => `<path fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  const dot = (fill,x,y,r) => `<circle fill="${fill}" cx="${x}" cy="${y}" r="${r}"/>`;
  const group = (transform,art) => `<g transform="${transform}">${art}</g>`;
  const mirror = art => art + group("translate(100 0) scale(-1 1)",art);
  const wheel = (n,art) => Array.from({length:n},(_,i)=>group(`rotate(${360*i/n} 50 50)`,art)).join("");
  const sparkle = (x,y,r,fill="#ffefa4") => group(`translate(${x} ${y}) scale(${r/10})`,
    path(fill,"M0-11Q1-1 9 0Q1 1 0 11Q-1 1-9 0Q-1-1 0-11Z"));
  function gradient(name,colors,radial=false) {
    const tag = radial ? "radialGradient" : "linearGradient";
    const stops = colors.map((c,i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${c}"/>`).join("");
    return `<defs><${tag} id="op-${name}" ${radial?'cx=".38" cy=".32" r=".72"':'x2=".8" y2="1"'}>${stops}</${tag}></defs>`;
  }
  const foil = key => gradient(key,["#ae6128","#ffdc71","#fff4b7","#efad39","#af5326"]);
  const ivory = "#fff6d9", gold = "#f7be48", red = "#db2545", wine = "#901936";

  // Paper cuts
  const horse = path("#7b3e2d","M29 44L10 76 22 80 46 52 59 50 79 80 89 75 69 43Z")
    +path("#ac4f26","M74 40C85 32 97 39 96 51Q96 65 88 68C91 55 78 59 77 49Z")
    +path("#f6b557","M75 42Q93 31 93 55Q85 44 76 47Z")
    +path("#884024","M29 13C42 9 54 20 52 33L58 36 40 42Z")
    +path("#d97934","M30 18L25 6Q36 8 39 17Q48 24 43 38L69 37Q83 36 81 52L79 59 88 76 77 81 59 58Q50 64 40 59L22 81 11 77 27 48 25 32 13 40Q4 43 4 33L15 19Z")
    +path("#f39e4e","M6 34L18 20 31 19 35 17 29 11Q44 14 39 36L33 50 15 75 31 46 25 29 12 37Z")
    +path("#fdd989","M32 11C47 10 48 18 51 23L56 27 49 28 55 35 46 34 41 41Q45 21 32 11")
    +path(wine,"M39 38L68 36Q65 56 54 56Q40 56 39 38")
    +path(red,"M39 35H67Q65 51 53 51T39 35")
    +line("#ffd777",2,"M39 38Q44 55 56 52Q65 50 67 37")+sparkle(53,43,6)
    +line(wine,3,"M32 14L20 34Q28 45 40 40M11 26L17 36M16 70L25 75M74 74L84 69")
    +dot("#4f2320",22,23,2.5)+dot(ivory,21,22,1)+dot(gold,24,30,3)
    +line("#8a2033",9,"M7 76Q49 104 93 76")+line(red,7,"M7 74Q49 101 93 74")
    +line("#ffe891",2.5,"M6 71Q49 98 94 71")+mirror(dot(gold,8,73,5));

  const lantern = gradient("lamp",["#fffbd6","#ffde75","#f38429"],true)
    +`<circle cx="50" cy="14" r="10" stroke="#a25827" stroke-width="6" fill="none"/>`
    +line(gold,2.5,"M42 17A9 9 0 1 1 59 16")
    +path("#17394a","M15 32L23 83H77L85 32 60 17H40Z")
    +path("#41a18d","M12 32L39 17H60L71 26 48 22 31 32ZM16 34L44 23 37 32Z")
    +path("#ec922f","M22 38H78L72 78H28Z")
    +path("url(#op-lamp)","M31 38H69L65 78H35Z")
    +path("#e54b36","M41 56H59V78H41Z")+path("#ff8c6a","M42 57H48V77H42Z")
    +line(wine,2,"M50 58V50")+path("#ff7028","M50 37C50 44 37 47 50 54C62 51 55 44 50 37")
    +path(ivory,"M50 43Q44 53 50 54Q57 52 50 43")
    +mirror(line("#284750",4,"M31 38L35 78")+line(gold,1.5,"M29 38L33 78"))
    +path("#1a4950","M23 78H77Q76 84 86 88V94H14V88Q24 84 23 78")
    +line("#358775",4,"M30 82H65M12 33H88")+line(gold,3,"M14 88H86M11 35H89")
    +path("#146354","M55 26Q45 25 39 14Q47 16 48 11Q56 16 61 22Q70 14 81 15Q77 20 85 23Q76 24 69 31Z")
    +line("#87c881",2,"M45 17L56 24M64 26L78 19")+dot(wine,65,29,6)+dot(red,56,27,5.5)+dot("#ff5148",62,21,5)+dot(ivory,60,20,1.5);

  const crane = path("#b53243","M36 50L41 14 61 43 96 8 75 55 81 88 44 73 24 46 16 41 2 46 15 30 24 29Z")
    +path("#ff8577","M15 30L24 29 50 67 31 55 16 39 2 46Z")
    +path("#ffddd0","M17 32L23 30 43 57 33 54Z")
    +path("#b73241","M2 46L17 32 15 41Z")
    +path("#ffb09b","M44 73L41 14 69 55 51 68Z")
    +path("#ed4344","M42 18L64 49 44 73Z")
    +path("#fff1d5","M43 73L50 44 97 8 65 59Z")
    +path("#fbbd60","M49 61L95 11 64 58 43 73Z")
    +path("#f66559","M43 73L62 46 92 52 80 88Z")
    +path("#ffa991","M43 73L62 46 92 52 67 63Z")
    +path("#d32843","M43 73L67 63 80 88Z")
    +line("#ffe2a1",1.8,"M22 30L44 70 62 46 91 52M44 73L67 63 80 88")
    +sparkle(66,71,5)+sparkle(65,18,6,"#f7ae3d")+sparkle(29,74,9,gold);

  const angel = gradient("dress",["#ffe3de","#ff9b9b","#ce3153"])
    +mirror(path("#e7a952","M42 51Q28 34 2 32Q1 41 11 46L5 46Q8 57 17 58L11 60Q15 72 36 70Z")
      +path(ivory,"M43 54Q36 36 3 31Q3 41 17 46H7Q11 55 25 58L13 59Q20 69 36 65Z")
      +path("#ffdaa2","M38 59Q23 45 13 40Q29 44 38 59"))
    +path("#ac592c","M24 41C34 36 20 11 50 13C80 11 66 36 76 41Q61 51 50 47Q39 51 24 41")
    +dot("#f3a73f",50,29,21)+dot("#ffdfbc",50,31,16)
    +path("#de732c","M33 32Q46 30 49 19Q52 26 67 29L62 15 48 11 36 18Z")
    +path("#ffe38b","M32 25Q50 5 66 24Q63 10 49 10Q32 11 32 25")
    +`<ellipse cx="50" cy="10" rx="21" ry="6" fill="none" stroke="#eca02c" stroke-width="4"/>`
    +line("#ffed8f",1.8,"M30 9Q50 0 70 9")
    +mirror(dot("#ff997d",39,35,3)+line("#552d2f",2,"M40 29Q42 33 45 29"))
    +line("#b24245",1.8,"M47 37Q50 40 53 37")
    +path("url(#op-dress)","M43 45H57L82 87Q50 105 18 87Z")
    +mirror(path("#fff0d3","M48 52L36 92 47 81 50 96Z")+path("#cb3354","M43 45L31 63 48 60Z")+dot("#ffdab4",40,59,5))
    +path("#fbaf21","M50 39L56 51 69 53 59 62 61 75 50 69 39 75 41 62 31 53 44 51Z")
    +path("#ffe881","M50 43L50 59 35 54 45 53ZM50 59L65 54 57 61 59 71ZM50 59L50 66 41 71Z");

  // Four vintage baubles with a brass hook and ribbed cap.
  const cap = `<circle cx="50" cy="10" r="6.6" stroke="#cc8330" stroke-width="3.4" fill="none"/>`
    +line("#ffde7c",1.8,"M43 10Q44 3 51 3")
    +path("#af5929","M38 15H62L65 23Q50 28 35 23Z")+path(gold,"M39 14H61L64 22H36Z")
    +line("#fff5b9",2,"M42 15L41 21M47 15V21M52 15V21M57 15L58 21");
  const round = (key,colors,art) => gradient(key,colors,true)
    +dot("#ca843e",50,57,40.5)+dot(`url(#op-${key})`,50,57,39.5)+art
    +line("#fff9d7",3,"M19 44Q22 37 28 33")+dot(ivory,17,52,2)+cap;
  const village = round("village",["#6464af","#2d3875","#111b41"],
    path("#ffe18d","M48 28A8.5 8.5 0 1 0 53 42Q41 40 48 28")
    +sparkle(66,38,5)+sparkle(28,43,3.5)+dot(ivory,57,32,1.5)
    +path("#a5d2ff","M12 65Q36 54 52 65Q66 55 88 61Q82 95 50 96Q21 93 12 65")
    +path("#17485e","M15 71L22 57 20 57 28 47 34 59H32L39 72ZM54 73L64 57H61L69 42 77 56H74L83 72Z")
    +path("#bcf6e9","M20 57L28 46 35 58 26 54ZM60 58L69 41 79 57 70 52Z")
    +path("#c92e41","M34 61L46 50 58 61V80H34Z")+path("#821a35","M46 51H55L65 61V79H57V62Z")
    +path(ivory,"M29 61L45 47H56L69 61H56L45 52 36 61Z")
    +path("#ffda64","M38 64H43V71H38ZM46 63H53V76H46ZM60 63H64V70H60Z")
    +path("#e8faff","M14 70Q40 77 63 71Q75 69 87 64Q83 84 66 91Q34 105 14 70")
    +path("#abc8fb","M52 74Q71 76 56 82Q48 88 64 92Q30 89 49 81Q61 78 52 74"));
  const finial = foil("finial")+gradient("ribs",["#ffd09a","#ed4648","#97204b"],true)
    +path("url(#op-finial)","M36 19Q36 32 23 37Q5 46 20 66Q38 78 44 80V85L50 99 56 85V80Q62 78 80 66Q95 46 77 37Q64 32 64 19Z")
    +path("url(#op-ribs)","M37 24Q39 30 23 39Q0 54 37 71L50 82 63 71Q100 54 77 39Q61 30 63 24Z")
    +mirror(path("#ad1e41","M41 28Q8 52 39 68Q20 52 41 28")+path("#ffc485","M50 31Q34 54 50 73Q28 56 50 31"))
    +path("#077768","M20 43Q50 54 80 43Q88 51 83 59Q50 70 17 59Q12 51 20 43Z")
    +line("#ffe993",2.5,"M20 43Q50 54 80 43M17 59Q50 70 83 59")
    +sparkle(50,56,8)+mirror(dot(ivory,37,55,2.6)+sparkle(25,53,5))
    +line("#147e6f",5,"M40 29H60M43 78H57")+dot("#ffdf90",49,88,3.7)+cap;
  const reflector = round("reflector",["#aefff1","#28b4a2","#125064"],
    gradient("rose",["#f68394","#c51b4f","#ffe4be"],true)
    +dot("#fff0b0",50,57,29)+dot("url(#op-rose)",50,57,26)
    +group("translate(0 7)",wheel(8,path("#ffe1ac","M50 24L55 38 50 50 45 38Z")
      +path("#ed9351","M50 24L55 38 50 50Z")+dot("#fff5de",62,22,2)))
    +dot(wine,50,57,10)+dot("#e83256",50,56,7.5)+dot("#fff5cb",48,54,3));
  const delft = round("delft",["#fffefd","#fafaff","#82aedc"],
    path("#154497","M24 27Q50 40 76 27Q50 9 24 27M23 85Q50 72 77 85Q50 107 23 85Z")
    +mirror(line("#3678c8",2.8,"M46 76C15 76 8 50 29 47Q37 48 30 55")
      +path("#163477","M23 67Q15 50 32 59Q25 61 23 67M29 71Q18 76 13 63Q24 62 29 71M34 73Q28 67 34 62Q41 69 34 73")
      +dot("#2063b4",23,42,2.8))
    +group("translate(0 6)",wheel(6,path("#164390","M50 50C40 36 43 30 50 29C57 30 60 36 50 50")
      +path("#508ad7","M50 30Q40 36 50 46Z")+dot("#df9e30",61,31,2.2)))
    +dot(ivory,50,56,8)+dot("#1a4f9c",50,56,5));

  // Stars
  const comet = path("#128072","M63 28Q42 65 3 57L13 67 2 76Q28 85 55 62Z")
    +path("#7cdbc2","M55 39Q31 66 12 62L17 67 12 71Q33 72 57 51Z")
    +path("#ea7a61","M55 43Q39 75 20 79L27 84 23 92Q50 85 63 53Z")
    +path("#ffd599","M58 45Q46 71 29 79L33 83Q52 75 58 45")
    +path("#a5582c","M58 3L72 22 97 21 83 42 92 65 67 58 48 75 47 50 24 37 49 29Z")
    +path(gold,"M58 4L72 22 97 21 81 41 90 63 66 55 48 71 47 47 24 37 49 29Z")
    +path("#ffef9e","M58 4L65 37 49 29ZM24 37H65L47 47ZM48 71L65 37 66 55ZM65 37L90 63 81 41ZM65 37L97 21 72 22Z")
    +sparkle(67,36,13,ivory)+sparkle(16,22,7,gold)+sparkle(69,82,8,gold)+sparkle(41,15,4,"#ed7054");
  const folded = dot("#b55f32",50,50,25)
    +wheel(8,path("#c06e2e","M40 26L50 2 60 26 50 50Z")
      +path("#f5b43e","M41 26L50 5 59 26 50 50Z")
      +path("#fff4d0","M41 26L50 5V50Z")
      +path("#eb8430","M59 26L50 50 50 32Z")
      +path("#b43342","M43 26L48 17 48 30Z")+dot(ivory,54,24,2))
    +dot("#a83e27",50,50,12)+dot("#ffce55",50,50,10)
    +dot(red,50,50,7)+dot(ivory,47,48,2.5);
  const glass = foil("glass")
    +group("translate(0 -6) scale(1 .97)",wheel(4,
      path("#915028","M28 28L42 26 50 11 58 26 72 28 50 50Z")
      +path("url(#op-glass)","M50 50L28 28 41 32 50 10 59 32 72 28Z")
      +path("#203768","M50 50L33 32 48 35Z")
      +path("#25c6ab","M50 50V18L41 37Z")+path("#075b60","M50 50V18L59 37Z")
      +path("#d5ffff","M50 22V42L45 36Z"))
      +dot(gold,50,50,10)+dot(red,50,50,7)+dot(ivory,48,48,2.5))
    +mirror(line("#c88830",2,"M29 63V79")+dot("#da2546",29,76,3.5)+dot("#ffda60",29,68,2))
    +line("#c48330",2.5,"M50 79V93")+dot("#ffd560",50,84,2.4)
    +path("#086668","M50 85Q38 97 50 99Q62 97 50 85")+dot("#80f8ec",48,93,2.5);
  const sleepy = gradient("sleepy",["#fff3af","#ffd359","#f0952a"],true)
    +path("#b05d27","M28 38L5 43Q-1 45 4 51L25 68 23 89Q23 98 32 94L51 82 71 94Q80 98 79 88L76 67 95 50Q100 43 92 41L67 36 51 15Z")
    +path("url(#op-sleepy)","M28 38L5 43Q-1 45 4 50L25 66 23 86Q23 95 32 91L51 79 71 91Q80 95 79 85L76 65 95 49Q100 43 92 41L67 36 51 15Z")
    +mirror(dot("#ff9f6d",29,63,6)+line("#5f3130",3,"M31 53Q36 59 41 53"))
    +line("#84412c",2.4,"M46 61Q50 65 54 61")
    +path(wine,"M22 34L17 15Q25 2 42 6Q64 7 72 46Z")
    +path(red,"M29 39Q43 18 16 16Q28-3 51 9Q65 17 69 41Z")
    +path("#ff8075","M31 29Q43 16 47 7L53 10Q51 21 40 32ZM56 32L60 16 65 25 63 35Z")
    +line("#f8d5b8",11,"M27 37Q48 29 71 45")+line("#fff8e1",10,"M27 34Q48 26 71 42")
    +dot("#ffd5ae",15,18,10)+dot(ivory,15,16,9);


  // Hearts and snow
  const woven = line(wine,6,"M27 37Q50-25 73 37")+line("#ff7c77",2,"M27 36Q50-25 73 36")
    +path(wine,"M50 96L9 56C-10 36 20 5 42 25L50 33 58 25C80 5 110 36 91 56Z")
    +path(red,"M50 93L10 54C-7 33 21 6 42 25L50 33 58 25C79 6 107 33 90 54Z")
    +path(ivory,"M20 63L10 54C-7 33 21 6 42 25L50 33Z")
    +group("translate(50 33) rotate(45) scale(1.414214)",path("#ffe9b1","M0 0H30V30H0Z")
      +path(red,"M0 0H10V10H0ZM20 0H30V10H20ZM10 10H20V20H10ZM0 20H10V30H0ZM20 20H30V30H20Z")
      +path(wine,"M0 8H10V10H0ZM20 8H30V10H20ZM10 18H20V20H10ZM0 28H10V30H0ZM20 28H30V30H20Z"))
    +line("#fed590",2.4,"M12 38Q16 21 30 24")+line("#ffa4a5",3.5,"M67 25Q78 19 86 29");
  const heart = "M50 94C40 84 4 64 4 39C4 15 34 9 50 29C66 9 96 15 96 39C96 64 60 84 50 94";
  const locket = foil("lock")+gradient("velvet",["#f56a87","#d61c4f","#76113a"],true)
    +`<circle cx="50" cy="13" r="9" fill="none" stroke="url(#op-lock)" stroke-width="5"/>`
    +dot("#cf8c37",50,23,6)+group("translate(0 3)",path("#933b28",heart))
    +path("url(#op-lock)",heart)
    +group("translate(9 9) scale(.82)",path("url(#op-velvet)",heart))
    +`<path d="${heart}" fill="none" transform="translate(13 13) scale(.74)" stroke="#ffda8b" stroke-width="3.5" stroke-linecap="round" stroke-dasharray=".1 7"/>`
    +dot("#ae402d",50,51,15)+dot("url(#op-lock)",50,50,15)
    +dot("#551430",50,49,6)+path("#551430","M50 49L44 62H56Z")
    +sparkle(25,24,8,ivory)+sparkle(79,56,6,ivory);
  const crystal = group("translate(2 2) scale(.96)",wheel(6,
    path("#5284af","M50 1L59 15 55 22 68 17 65 26 58 30 58 37 50 50 42 37 42 30 35 26 32 17 45 22 41 15Z")
    +path("#99e4f0","M50 1L58 14 53 23 67 17 64 25 54 30 54 43 46 43 46 30 36 25 33 17 47 23 42 14Z")
    +path("#fbffff","M50 1V43L46 39V30L33 17 47 23 42 14ZM53 23L67 17 54 26Z")
    +path("#8885c6","M50 6L54 14 50 19Z")
    +path("#ffb6dd","M50 6L46 14 50 19Z")))
    +dot("#d2f7ff",50,50,15)
    +wheel(6,path("#8587ca","M50 34L64 42 50 50Z")+path("#ffa1c1","M50 35V50L56 41Z"))
    +sparkle(50,50,12,"#fff9f3");
  const snowman = gradient("snow",["#fffef1","#ecf7ff","#9abbd9"],true)
    +line("#713d31",4,"M10 41L27 61M16 49L6 50M81 60L94 43M89 50L96 54")
    +dot("url(#op-snow)",50,67,31)+dot("url(#op-snow)",50,32,23)
    +path("#007467","M34 45L69 44 72 53L25 83 19 73Z")
    +line("#0c595b",10,"M29 47Q46 59 71 46")+line("#18aa90",8,"M29 45Q46 57 71 44")
    +line("#ffdb7f",3,"M37 45L35 52M48 47L47 54M59 46L61 53M27 70L32 76")
    +mirror(dot("#ffb7a3",35,37,4)+dot("#382539",40,30,2.7))
    +path("#ff8a2e","M49 30L68 35 49 38Q44 34 49 30")
    +line("#693635",2,"M45 40Q50 44 55 40")
    +path(wine,"M26 24Q26-4 65 9L72 23Z")+path(red,"M29 19Q33-3 66 10L68 19Z")
    +dot("#fff3d1",69,10,7)+line("#fb8976",3,"M40 9L38 15M49 8V15M57 9L59 15")
    +line(wine,7,"M26 23Q47 18 73 24")+line("#ef384c",7,"M26 21Q47 16 73 22")
    +group("translate(29 51) scale(.42)",path(red,heart))
    +mirror(dot("#0b766b",29,71,8)+dot("#2eaf8e",28,69,6))+sparkle(42,65,4,ivory);

  return [
    piece("horse","classic","Rocking horse",55,horse),
    piece("lantern","classic","Holly lantern",50,lantern),
    piece("crane","classic","Origami crane",52,crane),
    piece("angel","classic","Paper angel",55,angel),
    piece("village","baubles","Moonlit village bauble",50,village),
    piece("finial","baubles","Carousel bauble",48,finial),
    piece("reflector","baubles","Mint reflector bauble",48,reflector),
    piece("delft","baubles","Delft blue bauble",47,delft),
    piece("comet","stars","Shooting star",54,comet),
    piece("moravian","stars","Folded star",52,folded),
    piece("glass","stars","Stained glass star",54,glass),
    piece("sleepy","stars","Sleepy star",54,sleepy),
    piece("woven","hearts","Woven heart",45,woven),
    piece("locket","hearts","Heart locket",46,locket),
    piece("crystal","hearts","Crystal snowflake",46,crystal),
    piece("snowman","hearts","Snowman with heart",55,snowman)
  ];
})();
