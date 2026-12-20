// Little cut-paper figures. Each is a self-contained 100-unit print so it
// can travel from the tiny tray to the folded scene and the saved picture.
const NorthPoleOrnaments = (() => {
  "use strict";
  const cut = (key,label,size,body,cat="pole") => ({id:"o-n-"+key,cat,label,size,ratio:1,body});
  const paper = (fill,d) => `<path fill="${fill}" d="${d}"/>`;
  const line = (stroke,width,d) => `<path fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  const oval = (fill,cx,cy,rx,ry=rx) => `<ellipse fill="${fill}" cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}"/>`;
  const group = (transform,art) => `<g transform="${transform}">${art}</g>`;
  const pair = art => art + group("translate(100 0) scale(-1 1)",art);
  const repeat = (n,f) => Array.from({length:n},(_,i)=>f(i)).join("");
  const ink="#40262a", trim="#ffe7a4", gold="#d39740", cream="#fff9e9", shade="#e0c5a7";
  const claret="#8a2437", red="#ba2d3a", rose="#eb594a", fir="#164e44", green="#39755b";
  const eye = (x,y,r) => oval(ink,x,y,r,r*1.2)+oval(cream,x-.3*r,y-.48*r,.36*r);
  const berry = (x,y,r) => oval(claret,x,y+1,r)+oval(red,x,y,r)+oval("#ff9a6d",x-r*.32,y-r*.42,r*.32);
  const sprig = group("scale(.9)",paper(fir,"M0 0Q-6-1-9-6Q-9-10-16-10Q-13-15-19-21Q-10-18-6-21Q-6-15 1-14Q-4-10 0 0")+
    paper(green,"M0 0Q-6-1-9-6Q-9-10-16-10Q-13-15-19-21Z")+
    paper("#628050","M0 0Q-1-8 8-11Q12-12 15-19Q15-13 21-10Q15-7 16-3Q5-6 0 0")+
    line("#c4bd79",1,"M0 0L-12-14M1-1L13-11")+berry(-1,-5,4.5)+berry(5,0,4)+berry(-5,0,3.7));
  const goldBell = oval("#9c5827",0,1,6)+oval("#e9ab40",0,-.4,6)+oval(trim,-1.6,-2.7,2.2)
    +line("#6e3f25",1.5,"M-3 1Q0 3 3 1M0 2V5");

  // A soft drooping cap and turned-up fleece cuff.
  const hat = paper(claret,"M17 53C19 33 28 13 52 10Q76 7 90 39L82 42L71 33L80 54Z")
    +paper(red,"M17 50Q24 6 58 10Q74 10 87 35Q77 28 66 30L74 51Z")
    +paper("#dc443d","M20 44Q26 14 55 12Q36 17 32 41ZM53 33Q61 21 72 25Q62 25 53 33")
    +line("#fc8b69",2.2,"M32 26Q38 18 50 16")
    +oval(shade,87,42,10)+oval(cream,86,40,10)
    +paper(shade,"M15 42Q42 29 76 40Q86 43 82 55Q81 61 75 59Q48 48 20 59Q9 61 15 42")
    +paper(cream,"M15 40Q21 34 32 35Q49 29 62 34Q75 33 82 42Q87 56 77 55Q49 46 18 56Q8 55 15 40")
    +paper("#f5e4ca","M19 54Q39 45 56 47Q75 49 77 54Q51 47 19 54");
  const santa = cut("santa","Santa Claus",57,
    paper(shade,"M20 42Q3 48 14 61Q1 74 21 80Q21 91 36 91Q50 104 63 92Q80 93 80 81Q97 76 88 63Q98 48 78 42Z")
    +paper(cream,"M20 39Q6 45 14 59Q5 73 22 77Q21 87 36 87Q49 101 63 88Q76 90 78 79Q95 72 86 60Q91 46 77 42Z")
    +oval("#f1ad7e",50,47,28,23)
    +oval("#ffd2a0",49,48,24,17)
    +pair(oval("#ed8d72",30,56,7,5)+eye(38,48,2.9)+line(cream,4,"M31 43Q35 39 41 42")
      +line("#915531",1.6,"M29 52a9 7 0 1 0 18 0a9 7 0 1 0-18 0M29 51L23 47")
      +line("#fff3b4",1.4,"M31 52q0 5 5 5"))
    +oval(ink,50,66,9,9)+oval("#f07c74",50,71,5,3)
    +pair(paper("#e8ceb2","M50 57Q58 54 66 62Q71 66 80 62Q76 78 57 71L50 65Z")
      +paper(cream,"M49 56Q58 52 66 59Q71 63 78 61Q69 75 56 66L49 62Z"))
    +oval("#bc574b",50,56,7,5.5)+oval("#f38267",49,55,6.6,5)+oval("#ffd3ae",47,53,2,1.3)
    +line("#efdbc2",2,"M30 77Q33 82 39 82M59 86Q67 86 69 80M41 86Q47 92 53 88")
    +group("translate(0 -4) scale(1 .79)",hat)
    +group("translate(25 34) rotate(-25) scale(.66)",sprig));
  const cap = cut("hat","Santa hat",48,group("translate(-5 6) scale(1.08 1.35)",hat)
    +group("translate(27 65) rotate(-22) scale(.83)",sprig));

  // A prancing reindeer, with a winter-white bib and a tiny brass bell.
  const deer = cut("reindeer","Leaping reindeer",61,
    line("#673f2e",3.6,"M68 32Q50 19 55 5M53 17Q45 17 43 9M59 23Q66 18 65 9M69 30Q82 19 78 5M78 17Q86 14 86 7")
    +line("#be8747",1.3,"M67 30Q53 18 55 6M71 27Q80 18 78 7")
    +paper("#754130","M38 61L30 81L14 94L11 90L24 76L24 60ZM55 57L76 63L67 82L63 80L67 67L49 67Z")
    +paper("#a9693f","M25 52Q15 51 11 41Q23 39 30 49Q40 44 51 46Q59 47 61 36L72 40Q72 61 58 64Q49 68 37 66Q29 74 8 74L5 69L22 65Q18 58 25 52")
    +paper("#cc8854","M23 60Q22 49 35 48Q59 51 63 37L71 42Q70 56 57 59Q41 56 23 60")
    +paper("#f9dfb3","M12 42Q20 43 23 49Q16 48 12 42M38 63Q59 67 67 42L73 41Q76 52 70 57L72 54Q67 65 57 66Q46 69 38 63")
    +paper("#b06a40","M58 61L76 52L90 65L87 68L75 60L64 67L56 66Z")
    +paper(ink,"M86 68L90 64L94 69L91 72ZM6 67L9 74L2 74L2 70ZM9 89L15 92L10 98L6 94ZM63 78L69 81L66 87L61 84Z")
    +paper("#9e5738","M63 34Q50 36 44 25Q56 21 64 29Q72 19 80 26L93 35Q98 45 83 45Q67 46 60 40Z")
    +paper("#e4a36a","M48 27L61 30Q52 32 48 27M64 31Q73 20 81 29L94 36L76 39L68 36Z")
    +paper(cream,"M72 37Q84 38 90 34L94 40Q89 49 72 42Z")
    +eye(75,32,2.9)+berry(92,36,5)
    +line(claret,6,"M59 41Q64 46 74 45")+line(rose,2,"M59 40Q65 44 74 44")
    +group("translate(71 51) rotate(-13) scale(.88)",goldBell)
    +oval(trim,30,55,2)+oval(trim,37,52,1.8)+oval(trim,42,56,1.4));

  const elf = cut("elf","Christmas elf",53,
    pair(paper(fir,"M51 77L21 99L25 73Z")+paper(green,"M52 75L24 98L36 92L43 99Z")
      +paper("#cf8153","M28 58L3 48Q9 75 27 75")+paper("#f2a187","M18 68Q13 64 9 55L24 63"))
    +oval("#9f5534",50,61,33,29)+oval("#fdc18d",50,61,30,27)
    +pair(eye(37,61,3.3)+oval("#f0826a",31,70,6.5,4)
      +paper("#633225","M37 49Q21 51 23 64Q9 52 20 39L51 39Q55 58 28 55Z"))
    +line(ink,2.5,"M42 73Q50 82 58 73")+oval("#d87a51",50,67,4,2.5)
    +paper(fir,"M16 41Q25 7 68 8Q83 8 91 20Q65 14 78 41L51 47Z")
    +paper(green,"M19 38Q36 1 84 15Q54 12 61 39Z")
    +paper("#9daa6b","M36 21Q45 13 62 12Q44 16 38 30L27 33Z")
    +paper(claret,"M14 40Q51 22 84 39L82 49Q48 37 18 51Z")
    +paper(red,"M12 38Q53 18 85 38L83 47Q51 33 16 49Z")
    +line(trim,2,"M16 45Q49 29 82 43")
    +group("translate(31 36) scale(.67)",sprig)+group("translate(90 20) scale(1.18)",goldBell));

  const parcel = (transform,wrap,band) => group(transform,
    paper(wrap,"M-14 0H14V29H-14Z")+paper("#27132b33","M-14 6H14V9H-14Z")
    +paper(band,"M-3 0H3V29H-3ZM-14 12H14V16H-14Z")
    +line(band,3.5,"M0 0C-20-2-11-17 0 0C8-18 19-5 0 0"));
  const sleigh = cut("sleigh","Santa’s sleigh",62,
    line("#975e27",5,"M25 65L18 87M62 66L68 87M10 87H80Q99 87 95 74Q92 68 87 74")
    +line("#edc46f",3.5,"M26 63L20 85M63 66L70 85M10 85H80Q97 85 94 74Q92 70 88 74")
    +parcel("translate(21 25) rotate(-14)",green,trim)
    +parcel("translate(51 23) rotate(10)","#f4c37a",red)
    +parcel("translate(68 36) rotate(9)",fir,"#dca553")
    +paper(claret,"M4 39Q14 47 34 48Q72 56 87 42Q88 78 58 78H21Q19 55 4 39")
    +paper(red,"M4 36Q30 47 38 44Q69 54 87 42Q82 72 55 72H21Q18 54 4 36")
    +line("#f6c478",4.6,"M11 41Q2 43 4 36Q6 31 19 41Q60 57 86 41Q95 35 95 44Q95 48 90 47")
    +line(gold,2,"M23 71Q74 78 82 55")
    +paper(trim,"M48 51L51 57L58 58L53 62L54 68L48 65L42 68L43 62L38 58L45 57Z")
    +oval(trim,30,57,2.6)+oval(trim,67,58,2.6));
  const sign = cut("sign","North Pole sign",51,
    paper(shade,"M41 19H59V95H41Z")+paper(cream,"M42 19H54V95H42Z")
    +repeat(4,i=>group(`translate(0 ${21+i*18})`,paper(red,"M41 9L59 0V9L41 18Z")))
    +oval("#a95d24",50,13,11)+oval("#ecc065",49,12,10)+oval(trim,46,9,3.5)
    +paper("#7b4c24","M6 28H77L98 48L77 69H6Z")
    +paper("#c09352","M5 25H77L98 45L77 65H5Z")
    +paper(fir,"M8 28H76L94 45L76 62H8Z")
    +line(cream,3.1,"M16 42V32L24 42V32M32 32C26 32 26 42 32 42C38 42 38 32 32 32M41 42V32H46Q52 35 41 37L49 42M53 32H61M57 32V42M66 32V42M74 32V42M66 37H74M24 57V47H29Q36 50 24 53M40 47C34 47 34 57 40 57C46 57 46 47 40 47M50 47V57H57M68 47H61V57H68M61 52H66")
    +paper(cream,"M4 31Q3 18 16 21Q22 12 36 20Q45 18 49 25Q27 24 4 31M21 97Q24 86 38 89Q48 76 61 87Q76 86 79 97Z")
    +group("translate(64 90) rotate(25) scale(.7)",sprig));

  // Winter greens, with a few gold leaves between the deeper blue ones.
  const foliage = repeat(14,i=>group(`rotate(${i*360/14} 50 45)`,
    paper(fir,"M41 12Q53 1 69 10Q59 9 50 17L50 20Q40 23 35 15Z")+
    paper(i%2?"#2c6757":"#497859","M42 15Q49 4 59 2Q59 10 42 15M39 19Q51 16 58 25Q44 25 39 19")+
    line(i%3?"#a7af71":"#deb467",1.4,"M38 20L54 14L64 15M43 18L55 7M46 17L53 21")+
    (i%2 ? berry(49,15,3)+berry(55,12,2.5) : oval(trim,55,17,2.2))));
  const ribbon = pair(paper(claret,"M51 78L41 99L38 93L30 96L43 77Z")
    +paper(red,"M51 77Q27 58 29 77Q29 90 51 79")
    +paper("#762034","M46 78Q32 71 32 77Q34 82 46 78")
    +line(rose,2,"M31 71Q36 66 48 76"))+berry(50,78,6);
  const wreath = cut("wreath","Evergreen wreath",54,
    line("#143e32",14,"M50 12a33 33 0 1 1-.1 0Z")+foliage+ribbon,"nature");
  const candle = cut("candle","Christmas candle",49,
    paper("#f0ae44","M50 2C46 13 30 22 45 32C58 39 70 24 50 2")
    +paper("#fff1b3","M51 14Q38 30 50 34Q60 32 51 14")
    +paper("#c88f58","M30 36Q50 31 70 36V82H30Z")
    +paper("#ffdda0","M31 37H63V81H31Z")+paper("#fff2cc","M33 38H47V80H33Z")
    +paper(cream,"M30 37Q34 30 68 35L67 46Q62 50 61 44Q57 39 56 52Q54 65 48 59L46 48Q44 41 39 46Q31 48 30 37")
    +line(ink,2.2,"M50 38L49 30")+oval("#966130",50,85,46,10)+oval("#eec26a",50,82,45,9)
    +pair(group("translate(27 79) rotate(-32) scale(1.13)",sprig))
    +group("translate(50 79) rotate(9) scale(.97)",sprig),"cozy");
  // Father Christmas on his rounds. Keep the little envelope-sized faces
  // readable by reserving the darkest paper for eyes and smiles.
  const blush = "#f69984", snow = "#fffef5", ice = "#c5d6d8";
  const cheeks = (x,y,r) => pair(oval(blush,x,y,r,r*.61));
  const happy = (x,y) => group(`translate(${x} ${y})`,line(ink,2.4,"M-3 1Q0-4 3 1"));
  const santaFace = eyes =>
    pair(oval(shade,35,44,15,14)+oval(cream,35,42,15,14))
    +oval("#f3b281",50,40,22,17)+oval("#ffd19f",50,41,19,14)
    +paper(shade,"M23 43Q22 55 29 58Q27 66 39 67Q49 79 61 67Q72 66 72 58Q79 56 77 44L52 51Z")
    +paper(snow,"M23 43Q22 54 31 56Q29 63 40 65Q51 74 60 64Q71 63 70 56Q78 52 77 43Q50 52 23 43")
    +eyes+cheeks(34,46,5)+pair(line(snow,3.5,"M35 35Q39 32 44 34"))
    +oval(ink,50,53,6,6.8)+oval("#d66358",50,57,3.5,2)
    +pair(paper(shade,"M51 48Q46 44 36 51L31 51Q34 62 51 52")
      +paper(cream,"M51 46Q46 43 39 48Q33 51 29 48Q34 60 51 51"))
    +oval("#e7755b",50,46,6,4.6)+oval("#ffbd95",48,44,2.5,1.3)
    +group("translate(10 -3) scale(.8 .65)",hat);
  const giftSanta = cut("santa-gift","Santa with a present",58,
    pair(paper(ink,"M33 84H48V97H21Q19 88 32 89Z")+oval("#754239",30,92,5,1.7))
    +paper(claret,"M18 84Q16 47 50 45Q84 47 82 84Q53 97 18 84")
    +paper(red,"M18 80Q16 47 50 45Q77 52 76 83Q46 90 18 80")
    +line(shade,7,"M20 85Q50 94 80 85")+line(cream,6,"M20 83Q50 92 80 83")
    +group("rotate(-6 50 42)",santaFace(pair(happy(40,40))))
    +parcel("translate(50 64) scale(1.3 .82)",fir,"#f1be62")
    +line("#ffeea0",1.8,"M38 61Q30 53 49 64M55 60Q70 50 62 61M32 65H68")
    +pair(paper(red,"M23 53Q5 62 15 78L31 68Z")+line(cream,7,"M19 63L16 75")
      +oval(fir,28,71,9,8)+oval(green,28,69,8,6)+oval(green,26,63,4,5)
      +line("#93ac74",1.7,"M28 66L34 70M34 66L28 70")));
  const chimney = cut("santa-chimney","Santa in the chimney",59,
    paper("#963c30","M22 60H86V96H22Z")+paper("#bd5b42","M22 61H68V96H22Z")
    +line("#e59c74",1.9,"M23 77H85M23 87H85M42 77V87M64 77V87M31 87V95M53 87V95M76 87V95")
    +paper(red,"M29 65L8 39L22 30L41 50Q70 38 83 65Z")
    +group("translate(13 36) rotate(-34)",oval(fir,0,-4,9,12)+oval(green,-1,-6,8,10)
      +oval(fir,8,-3,4,6)+line(cream,7,"M-8 6H8")+line("#d8c777",1.6,"M-4-4H4M0-8V0"))
    +group("translate(5 -2) rotate(10 50 40)",santaFace(eye(40,40,2.8)+happy(61,40)))
    +paper(ice,"M15 71Q11 58 30 59L85 59Q97 59 92 71Q86 76 78 72H52Q51 87 45 76Q45 72 40 72Z")
    +paper(snow,"M16 68Q11 54 34 57Q41 51 54 58Q59 60 77 56Q94 53 93 67Q90 72 76 69H52Q51 82 47 72Q46 70 40 69Z")
    +line(cream,8,"M65 55H78")+oval(fir,72,63,10,8)+oval(green,72,61,9,7)
    +line("#cdce8a",1.8,"M69 61H75M72 58V64")+group("translate(24 90) scale(.65)",sprig));

  const antlers = pair(line("#6d3c2b",6,"M41 42Q21 32 26 7M27 22Q17 23 12 14M31 31Q41 26 40 16")
    +line("#af6942",2.3,"M41 41Q21 31 26 6M26 21Q17 21 12 13M30 30Q39 26 39 15"));
  const bigEars = pair(paper("#9d5534","M32 43Q14 29 2 34Q6 56 29 58Z")
    +paper("#f4b48c","M27 47Q19 39 8 38Q15 51 26 52Z"));
  const lightDeer = cut("reindeer-lights","Reindeer in fairy lights",58,
    antlers+line(fir,1.7,"M11 14Q27 35 40 17Q49 32 60 17Q76 35 89 14")
    +[[16,20,red],[31,25,"#f3b342"],[49,24,green],[67,24,red],[83,21,"#f3b342"]].map(([x,y,c])=>
      oval(c,x,y+2,3.6,4.8)+oval(cream,x-1,y,1.3)).join("")
    +bigEars+oval(fir,50,86,24,9)+line(green,5,"M29 85Q50 94 71 85")
    +group("translate(50 91)",goldBell)
    +paper("#9b4e2f","M22 59Q17 34 50 34Q82 34 78 59Q87 85 50 87Q14 85 22 59")
    +oval("#c47a44",49,59,28,24)
    +pair(paper("#f2c184","M48 52Q33 33 23 56Q16 69 32 76L44 71Z")
      +eye(34,59,3.9)+oval(blush,29,67,5,3)+oval(trim,40,41,2.2))
    +oval(trim,50,45,2.6)+oval(cream,50,73,18,12)
    +line(ink,2.1,"M44 75Q50 82 56 75")+berry(50,67,8.3));
  const fawn = cut("reindeer-fawn","Sleeping baby reindeer",58,
    paper("#b2673d","M79 64Q84 54 96 54Q97 70 84 76Q95 93 72 93H29Q14 69 36 59Q68 45 79 64")
    +paper("#d89155","M42 61Q76 41 86 77Q83 85 76 87Q75 67 56 79L43 85Z")
    +paper(cream,"M81 67Q86 57 95 55Q93 65 83 71M57 89Q70 74 72 86Q61 85 57 89")
    +oval(cream,64,62,2.5)+oval(cream,74,67,2.4)+oval(cream,67,72,1.8)
    +line("#864229",2,"M72 85Q69 77 58 82L48 91")+oval("#6d3c2b",49,89,6,4)
    +line(claret,12,"M19 72Q43 89 58 73")+line(red,7,"M19 71Q44 86 58 72")
    +group("translate(-5 4) rotate(13 39 62) scale(.84 .93)",
      pair(line("#865133",5,"M39 49Q27 28 31 17M32 32Q19 26 20 19"))
      +bigEars+oval("#bd7645",50,58,29,24)
      +pair(paper("#f1b77c","M50 61Q32 41 22 58Q21 75 42 77Z")
        +line(ink,2.7,"M29 62Q34 68 40 62M31 64L29 66")
        +oval(blush,30,70,4,3)+oval(trim,40,45,2))
      +oval(trim,50,49,2.4)+oval(cream,50,73,15,9)+oval(ink,50,68,6,4.5)+oval("#aa6f50",48,67,2.3,1.2)
      +group("translate(75 47) rotate(14) scale(.65)",sprig))
    +oval("#c4794a",24,88,13,5)+oval(ink,17,89,6,4));

  const snowball = (x,y,w,h) => oval("#98acb9",x,y+1,w,h)+oval(ice,x,y,w,h)
    +oval(snow,x-w*.065,y-h*.095,w*.91,h*.88);
  const carrots = paper("#c2582c","M47 41Q50 37 65 44Q52 48 47 46Z")
    +paper("#f39732","M47 41Q50 37 65 44L47 44Z");
  const scarfTail = group("rotate(-22 65 59)",paper(claret,"M61 48Q76 64 91 60L92 72Q76 76 58 60Z")
    +paper(red,"M61 47Q76 64 91 58L92 69Q76 72 58 59Z")
    +line(trim,2,"M81 59L82 70M86 59L87 69")+line(claret,2.3,"M90 60H96M91 65H97M91 70H96"));
  const snowman = cut("snowman","Snowman in a top hat",57,
    line("#6e432f",4,"M29 70L6 52M18 61L17 49M70 70L92 47M83 57L95 54")
    +scarfTail+snowball(50,74,29,22)+oval(ink,51,72,3)+oval(ink,51,83,2.8)
    +line(claret,10,"M33 56Q49 62 68 56")+line(red,7,"M33 55Q49 60 68 55")
    +paper(claret,"M32 56Q28 64 30 80L42 79L44 57Z")+paper(red,"M33 54Q30 62 32 77L40 77L43 55Z")
    +line(trim,2,"M31 69H41M31 74H41")+line(claret,2,"M31 79V83M36 79V83M40 79V83")
    +snowball(50,39,22,18)+pair(eye(41,39,2.6))+cheeks(35,45,3.9)
    +line(ink,2,"M43 47Q48 53 55 49")+carrots
    +group("rotate(-12 50 26)",paper("#213349","M33 27L31 7Q49 3 68 7L66 27Z")
      +paper("#384e61","M35 8H44L45 25H37Z")+paper(red,"M32 19Q50 16 67 19V26H33Z")
      +line("#253041",6,"M25 28Q49 23 75 28")+group("translate(64 23) rotate(28) scale(.54)",sprig)));
  const knit = "#39818a", deep = "#265064", wool = "#86c5bc";
  const littleSnow = cut("snowman-baby","Baby snowman in a knit cap",53,
    snowball(50,74,30,21)+pair(oval("#aac0c7",35,89,12,8)+oval(cream,35,87,11,7))
    +oval(deep,50,75,3)+line(deep,12,"M26 60Q50 68 74 60")
    +line(knit,7,"M25 58Q50 65 75 58")
    +pair(group("rotate(-22 21 70)",oval(deep,22,69,10,12)+oval(knit,21,67,9,10)
      +oval(knit,28,65,5,6)+line(wool,3,"M15 75H29")+line(cream,1.6,"M17 65H25M21 61V69")))
    +group("rotate(7 50 43)",snowball(50,42,28,19)+pair(happy(37,44))+cheeks(33,50,6)
      +line(ink,2,"M43 52Q49 57 55 52")+group("translate(0 4)",carrots)
      +paper(deep,"M19 35Q22 7 50 10Q77 9 81 35Z")+paper(knit,"M20 33Q25 10 48 10Q68 9 74 33Z")
      +line(wool,2,"M25 29L31 21L37 27L43 19L50 26L57 19L64 27L70 21L76 29")
      +line(deep,10,"M21 36Q50 30 79 36")+line(wool,9,"M21 34Q50 28 79 34")
      +repeat(12,i=>line("#c0e2ce",1.6,`M${22+i*5} ${29+(i-5.5)**2*.09}v5`))
      +oval(ice,50,11,10,8)+oval(cream,49,9,9,7)));

  const velvetCap = cut("hat-velvet","Velvet Santa hat",50,
    paper("#631d37","M17 68C11 39 42 28 69 17Q81 12 81 29L86 48L78 50L71 41L79 64Z")
    +paper("#9a2540","M16 64Q12 39 65 19Q53 28 61 44L73 65Z")
    +paper(red,"M18 60Q16 36 61 22Q42 32 41 58ZM67 20Q76 14 79 24L80 31L75 25Z")
    +line("#d9645c",2.7,"M24 49Q28 40 39 34")
    +line(gold,1.7,"M18 58Q53 42 65 53M54 44Q59 24 69 20")
    +group("translate(82 47) scale(1.62)",goldBell)
    +paper(shade,"M17 61Q42 48 77 56Q89 61 83 79L35 81L15 85Q5 73 17 61")
    +paper(cream,"M14 60Q43 44 77 53Q88 55 84 74Q51 68 15 81Q3 74 14 60")
    +line("#f2d6a1",2,"M14 65Q39 52 80 57M15 76Q42 63 81 69")
    +repeat(5,i=>group(`translate(${19+i*14} ${63+(i-3)**2*.65})`,
      paper(gold,"M0-4L2-1L5 0L1 1L0 4L-1 1L-5 0L-1-1Z")))
    +group("translate(64 63) rotate(13) scale(.96)",sprig));
  const stripedCap = cut("hat-stripe","Candy stripe Santa hat",52,
    paper(claret,"M26 69Q45 44 38 31L20 46Q13 5 41 8Q72 8 89 72Z")
    +paper("#d8463e","M29 68Q49 42 37 21Q32 17 19 38Q16 9 42 8Q67 12 80 69Z")
    +paper(cream,"M20 22Q22 16 29 12L32 23L24 31ZM40 8Q48 7 53 12L38 28L34 20ZM40 38L62 22L68 30L39 49ZM37 57L73 38L77 48L47 64Z")
    +paper(shade,"M17 40Q26 33 31 42Q38 48 29 57Q19 63 9 55Q1 45 17 40")
    +oval(cream,18,47,13,11)
    +paper(shade,"M24 66Q46 53 86 61Q96 62 93 84Q53 79 24 93Q14 82 24 66")
    +paper(cream,"M23 62Q48 47 86 57Q96 58 94 80Q56 73 23 88Q11 77 23 62")
    +line("#f1d9bb",2,"M24 82Q53 70 90 75")+group("translate(41 73) rotate(-23) scale(.84)",sprig));
  const letter = cut("letter","Letter to Santa",52,group("rotate(-10 50 49)",
    paper("#b48450","M8 26H92V83H8Z")+paper("#f0d4a4","M8 24H92V81H8Z")
    +paper("#fff0d2","M8 24H92L50 61Z")+paper(cream,"M8 81L41 50L50 58L59 50L92 81Z")
    +line("#bf8c56",1.6,"M9 25L50 59L91 25M8 81L42 52M92 81L58 52")
    +repeat(8,i=>line(i%2?fir:red,2.7,`M${13+i*10} 28l3-3M${13+i*10} 80l3-3`))
    +oval(claret,50,55,13)+oval(red,50,53,12)+line(rose,1.5,"M41 53Q42 43 53 44")
    +paper(trim,"M50 60C33 48 45 44 50 50C55 44 67 48 50 60")
    +group("translate(22 33) rotate(-13) scale(.96)",sprig)));

  // Winter visitors. Keep these with the other creatures in the Animals tray.
  const seal = cut("seal","Seal pup in a scarf",54,
    paper("#9baeb9","M68 65Q90 66 81 41Q93 38 91 55Q102 52 94 65Q82 91 26 86Z")
    +paper(ice,"M66 63Q88 66 81 41Q90 42 89 57Q93 52 96 55Q95 74 68 80Z")
    +oval("#9baeb9",49,72,34,16)+oval(ice,46,70,34,16)+oval(snow,42,70,28,15)
    +paper(ice,"M43 72Q55 67 62 88Q47 92 43 72")
    +line(fir,10,"M17 60Q43 81 64 49")+line(green,7,"M17 60Q42 74 61 49")
    +line(green,11,"M58 57Q66 63 74 61")+line(trim,2,"M67 56L65 66M72 56L70 66")
    +group("rotate(-14 35 40)",snowball(36,40,30,26)+line("#b8ced2",1.1,"M6 40Q8 15 36 14Q60 14 66 37")
      +group("translate(-14 0)",pair(eye(36,39,4.2)+oval("#f7bcae",30,47,5,3.4)
        +oval(cream,44,49,8,7)+oval("#98765f",39,48,1.1)+oval("#98765f",42,46,1)
        +line("#795241",1.6,"M50 47Q49 54 44 52")+line("#9ea7a0",1.2,"M40 51L25 53M39 54L28 58"))
        +oval(ink,50,45,5,3.7)+oval("#a4785a",49,44,2,1))
      +group("translate(51 23) rotate(29) scale(.57)",sprig))
    +oval(ice,16,81,12,9)+oval(snow,16,80,10,7),"animals");
  const otter = cut("otter","Otter hugging a star",56,
    paper("#693c2a","M49 64Q69 89 88 75Q96 70 97 75Q95 95 48 94Z")
    +oval("#75432e",50,68,28,26)+oval("#e5b074",50,69,20,23)
    +pair(oval("#673621",33,86,10,9)+oval("#9f623f",33,84,8,6)+oval("#dd9169",33,84,4,3)
      +oval("#75432e",23,24,8)+oval("#e7946f",23,24,5))
    +oval("#824628",50,35,32,26)+oval("#a96237",49,32,30,23)
    +pair(oval("#df9756",37,34,14,13)+eye(36,33,3.5)+oval("#ec8b68",29,40,5,3.5)
      +oval("#ffdea1",44,43,11,8)+line("#6d3623",2,"M50 42Q50 49 44 47")
      +line("#80432b",1.3,"M39 42L21 45M39 45L25 51"))
    +oval(ink,50,39,6,4.2)+oval("#cf9a69",49,37.5,2,1)+group("translate(72 23) rotate(30) scale(.64)",sprig)
    +paper("#c17828","M50 48L58 58L74 59L64 70L65 86L50 79L35 86L36 70L26 59L42 58Z")
    +paper("#ffce55","M50 48L58 59L72 60L62 69L65 83L50 76L35 83L38 69L28 60L42 59Z")
    +paper("#fff0a7","M50 48V66L28 60L42 59ZM65 83L50 66L62 69Z")
    +pair(group("rotate(-20 31 67)",oval("#6c3528",30,67,12,8)+oval("#9e5936",30,65,11,7)
      +line("#5b301f",1.8,"M37 63H41M37 67H41"))),"animals");
  const cardinal = cut("cardinal","Cardinal on holly",52,
    paper("#982734","M34 50L6 90L21 89L49 63Z")
    +line(ink,3.6,"M60 62L66 77M46 64V79")
    +paper(claret,"M25 66Q31 19 56 20L48 5Q70 9 76 21Q91 50 65 67Q45 78 25 66")
    +paper("#cd2e35","M38 64Q39 25 61 20L48 5Q70 9 76 21Q89 47 65 63Q53 74 38 64")
    +paper("#ee5c3f","M53 9L63 20Q44 24 47 37Q53 22 70 21Z")
    +paper("#47252a","M57 28Q66 16 80 27Q79 44 67 50Q66 36 57 28")
    +paper("#e88d2f","M75 30L94 37L75 41Z")+paper(trim,"M75 30L94 37L77 35Z")
    +oval("#bd6640",66,28,5.3)+eye(66,28,4)
    +paper(claret,"M58 44Q52 25 34 42Q28 55 15 66Q53 70 58 44")
    +paper(red,"M55 42Q46 30 35 44Q26 58 22 61Q46 63 55 42")
    +line("#ee6844",2,"M50 44Q46 52 33 57M45 42L35 51")
    +line("#73462a",4,"M22 81Q72 74 93 81")
    +group("translate(78 81) rotate(18) scale(.85)",sprig),"animals");
  const badger = cut("badger","Badger in a wool scarf",54,
    pair(oval("#41363a",23,22,14)+oval("#d5c8b0",23,22,10)+oval("#8e7364",23,22,7))
    +paper("#614345","M29 63H71L77 90Q49 99 23 90Z")
    +paper(claret,"M68 54L87 83L82 91L69 88L58 63Z")
    +line(trim,2.3,"M70 82L81 76M73 86L84 80")
    +line(claret,16,"M25 66Q50 80 75 66")+line(red,11,"M25 65Q50 78 75 65")
    +pair(line("#f5c178",2.2,"M29 62L26 71M34 64L31 73M41 66L39 76"))
    +paper("#605359","M12 46Q13 14 50 10Q87 14 88 46L95 55L86 55Q73 70 50 70Q27 70 14 55L5 55Z")
    +paper(cream,"M8 48Q21 43 33 18L43 16L50 10L57 16L67 18Q79 43 92 48L81 51Q72 65 50 70Q28 65 19 51Z")
    +pair(paper("#382f35","M27 20Q44 15 44 51L38 61Q14 50 27 20")
      +oval("#715357",34,42,6)+eye(34,42,4.8)+oval("#dd8d75",25,51,4,2.6))
    +line(ink,2.2,"M44 58Q50 64 56 58")+oval(ink,50,52,8,6)+oval("#9e7662",48,50,3,1.5)
    +group("translate(73 28) rotate(25) scale(.68)",sprig),"animals");
  const goose = cut("goose","Christmas goose",55,
    line("#c86f33",4,"M37 72L40 91L31 91M56 70L58 91L50 91")
    +paper("#d5782f","M34 88L25 93H42L39 88ZM54 88L45 93H60L57 88Z")
    +paper(ice,"M31 51Q37 42 27 33Q20 16 39 10Q54 8 57 24Q58 31 52 37Q49 46 60 50Q76 55 95 37Q97 58 84 70Q58 91 30 74Q15 62 31 51")
    +paper(snow,"M31 51Q37 42 27 33Q20 16 39 10Q54 8 55 24Q54 31 47 37Q46 47 60 51Q74 56 95 37Q93 58 77 68Q52 85 30 72Q15 62 31 51")
    +line("#c2d0d1",1.3,"M26 26Q24 14 39 10Q54 9 56 25M47 39Q50 45 60 51Q74 56 95 37M31 51Q20 60 27 69")
    +paper("#cd733b","M27 26Q17 28 4 25Q8 37 29 34Z")+paper("#f5b143","M27 26Q17 28 4 25Q11 31 27 31Z")
    +eye(36,24,3)+oval(blush,43,30,5,3)
    +paper("#d9dfd9","M44 61Q51 47 72 54L86 49Q74 70 55 70Q43 71 44 61")
    +line(cream,3,"M51 57Q55 54 63 56M56 62Q68 61 77 56")
    +line(fir,7,"M32 40Q40 45 51 39")
    +group("translate(-4 -13) rotate(-10 50 57) scale(.73)",ribbon)
    +group("translate(51 20) rotate(20) scale(.57)",sprig),"animals");
  return [santa,deer,sleigh,elf,cap,sign,wreath,candle,giftSanta,chimney,lightDeer,fawn,
    snowman,littleSnow,velvetCap,stripedCap,letter,seal,otter,cardinal,badger,goose];
})();
