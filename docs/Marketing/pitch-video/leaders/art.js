// The brother and his house. One character, one home, drawn flat: thinnai (raised front step), wooden pillars, mango-leaf toranam, muggu.
const SK=['#a9693f','#b97a4c','#8f5634','#c68a5c'];
const P=(x1,y1,x2,y2,x3,y3,c,w)=>`<path d="M${x1} ${y1}Q${x2} ${y2} ${x3} ${y3}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round"/>`;
// person standing with feet at y=0, about 560 tall; arms are [elbowX,elbowY,handX,handY]
function person(o){const{x=0,y=0,s=1,skin=SK[0],top='#b5382c',bottom='#f3ead7',hair='#1d1512',g='m',flip=1,L=[-92,-250,-74,-170],R=[92,-250,74,-170],mus=0,beard=0,glasses=0,old=0,sit=0,blouse='#7d1f3c',border='#e6a92f',hold='',look=0,sad=0,behind=''}=o;
 const hc=old?'#b9b2aa':hair;let t='';
 const hip=-235;
 if(g=='m'){
  if(sit)t+=`<path d="M-58 -240L-64 -150Q-60 -118 -20 -118L70 -118L74 0L112 0L118 -150Q112 -196 60 -198L58 -240Z" fill="${bottom}"/><path d="M70 -2h62q4 20 -14 20h-48z" fill="#4a2c1c"/>`;
  else t+=`<path d="M-56 -260L-50 -8H-8L0 -190L8 -8H50L56 -260Z" fill="${bottom}"/><path d="M-60 -8h54v18h-64q0-14 10-18zM60 -8h-54v18h64q0-14-10-18z" fill="#4a2c1c"/>`;
  const len=o.shirt?-228:-168;
  t+=behind+P(-58,-392,...L.slice(0,2),...L.slice(2),o.sleeve||top,36);
  t+=`<circle cx="${L[2]}" cy="${L[3]}" r="20" fill="${skin}"/>`;
  t+=`<path d="M-30 -428Q-78 -420 -80 -372L-70 ${sit?-200:len}Q0 ${(sit?-200:len)+16} 70 ${sit?-200:len}L80 -372Q78 -420 30 -428Z" fill="${top}"/>`;
  t+=`<path d="M-20 -430L0 -396L20 -430Z" fill="${skin}"/>`;
  if(!o.shirt)t+=`<path d="M0 -396V-318" stroke="#e6a92f" stroke-width="7"/><circle cy="-372" r="5" fill="#fff3d6"/><circle cy="-346" r="5" fill="#fff3d6"/>`;
  else t+=`<path d="M0 -396V${sit?-206:len+8}" stroke="rgba(0,0,0,.18)" stroke-width="4"/>`;
 }else{
  t+=`<path d="M-58 -262Q-84 -100 -78 4Q0 22 78 4Q84 -100 58 -262Z" fill="${top}"/><path d="M-79 -22Q0 -2 79 -22L78 6Q0 24 -78 6Z" fill="${border}"/>`;
  t+=behind+P(-50,-388,...L.slice(0,2),...L.slice(2),skin,30)+P(-50,-388,-66,-362,-74,-334,blouse,38);
  t+=`<path d="M-26 -424Q-66 -416 -68 -376L-56 -250H56L68 -376Q66 -416 26 -424Z" fill="${blouse}"/><path d="M-18 -426Q0 -396 18 -426Z" fill="${skin}"/>`;
  t+=`<path d="M-60 -262L-58 -300L24 -424Q62 -418 68 -380L58 -250Q0 -232 -60 -262Z" fill="${top}"/><path d="M-60 -272L-58 -306L22 -425L36 -423L-40 -300Z" fill="${border}"/>`;
 }
 // neck and head
 t+=`<rect x="-19" y="-462" width="38" height="44" rx="16" fill="${skin}"/><path d="M-19 -440q19 16 38 0v10q-19 14 -38 0z" fill="rgba(0,0,0,.14)"/>`;
 let h='';
 if(g=='f')h+=`<circle cx="${-40}" cy="-486" r="34" fill="${hc}"/><g fill="#fffdf4">${[0,1,2,3,4,5].map(i=>`<circle cx="${-62+i*9}" cy="${-514+Math.abs(i-1.5)*-3+i*2}" r="8"/>`).join('')}</g>`;
 h+=`<ellipse cx="-54" cy="-500" rx="10" ry="14" fill="${skin}"/><ellipse cx="54" cy="-500" rx="10" ry="14" fill="${skin}"/>`;
 h+=`<path d="M-52 -520Q-54 -570 0 -572Q54 -570 52 -520V-496Q48 -444 0 -440Q-48 -444 -52 -496Z" fill="${skin}"/>`;
 if(g=='m')h+=`<path d="M-57 -506Q-70 -592 -8 -600Q60 -604 58 -506Q52 -520 46 -544Q10 -534 -34 -552Q-48 -536 -57 -506Z" fill="${hc}"/>`;
 else h+=`<path d="M-56 -496Q-66 -594 0 -596Q66 -594 56 -496Q50 -540 0 -570Q-50 -540 -56 -496Z" fill="${hc}"/><circle cx="${look}" cy="-526" r="6.5" fill="#b5161b"/><circle cx="-55" cy="-480" r="6" fill="#e6a92f"/><circle cx="55" cy="-480" r="6" fill="#e6a92f"/>`;
 const e=look;h+=`<g fill="#20140f"><ellipse cx="${-20+e}" cy="-506" rx="5.5" ry="7"/><ellipse cx="${20+e}" cy="-506" rx="5.5" ry="7"/></g><g stroke="${hc}" stroke-width="6" stroke-linecap="round" fill="none"><path d="M${-31+e} -${sad?524:526}q11 -7 22 0"/><path d="M${9+e} -526q11 -7 22 0"/></g><path d="M${e} -504q7 14 -2 17" stroke="rgba(60,25,10,.45)" stroke-width="5" fill="none" stroke-linecap="round"/>`;
 if(beard)h+=`<path d="M-52 -500Q-48 -440 0 -436Q48 -440 52 -500Q42 -474 22 -474H-22Q-42 -474 -52 -500Z" fill="${hc}"/>`;
 h+=sad?`<path d="M${-14+e} -460q14 -9 28 0" stroke="#5a2216" stroke-width="6" fill="none" stroke-linecap="round"/>`:`<path d="M${-19+e} -470q19 22 38 0z" fill="#fff" stroke="#5a2216" stroke-width="5" stroke-linejoin="round"/>`;
 if(mus)h+=`<path d="M${e} -483Q${-12+e} -492 ${-32+e} -474Q${-12+e} -470 ${e} -476Q${12+e} -470 ${32+e} -474Q${12+e} -492 ${e} -483Z" fill="${hc}"/>`;
 if(glasses)h+=`<g fill="none" stroke="#3a2a20" stroke-width="5"><circle cx="${-20+e}" cy="-505" r="16"/><circle cx="${20+e}" cy="-505" r="16"/><path d="M${-4+e} -505h8"/></g>`;
 t+=`<g class="hd">${h}</g>`;
 // front arm
 if(g=='m')t+=P(58,-392,...R.slice(0,2),...R.slice(2),o.sleeve||top,36);else t+=P(50,-388,...R.slice(0,2),...R.slice(2),skin,30)+P(50,-388,62,-366,68,-340,top,38);
 t+=hold+`<circle cx="${R[2]}" cy="${R[3]}" r="20" fill="${skin}"/>`;
 return `<g transform="translate(${x} ${y}) scale(${s*flip} ${s})"><ellipse cx="0" cy="8" rx="100" ry="14" fill="rgba(60,25,10,.16)"/><g class="pp">${t}</g></g>`}
const bro=o=>person({skin:SK[0],top:'#b5382c',bottom:'#f3ead7',mus:1,...o});
const sis=o=>person({g:'f',skin:SK[1],top:'#1f7a68',blouse:'#8c2a4d',...o});
const mom=o=>person({g:'f',skin:SK[0],top:'#d9922a',border:'#9b2a22',blouse:'#9b2a22',old:1,...o});
const dad=o=>person({skin:SK[2],top:'#f7f0df',bottom:'#fff9ea',old:1,glasses:1,mus:1,...o});
const boy=o=>person({skin:SK[3],top:'#3d6fb0',bottom:'#3a3f4b',shirt:1,...o});
const toranam=(x0,x1,y)=>{let s=`<path d="M${x0} ${y}Q${(x0+x1)/2} ${y+26} ${x1} ${y}" stroke="#8a5a22" stroke-width="6" fill="none"/>`;const n=Math.round((x1-x0)/34);for(let i=0;i<=n;i++){const f=i/n,x=x0+(x1-x0)*f,yy=y+4*13*f*(1-f);s+=i%3==1?`<circle cx="${x}" cy="${yy+10}" r="13" fill="#f2a21c"/>`:`<path d="M${x} ${yy}q15 24 0 54q-15 -30 0 -54" fill="${i%2?'#3f8a3c':'#4f9c46'}"/>`}return s};
// the house front: scene box is 1080 x 1320, ground line at y=1120
function house(n){const wall=n?'#3a4257':'#f6dfae',wall2=n?'#333a4e':'#efd197',wood=n?'#2b2430':'#7b4526',wood2=n?'#352c38':'#935732',red=n?'#4a3340':'#b4553a',floor=n?'#2a2d3c':'#d98e62',roof=n?'#3b2c38':'#a9472f';let s='';
 s+=`<rect x="0" y="150" width="1080" height="900" fill="${wall}"/>`;
 s+=`<path d="M-20 170L90 20H990L1100 170Z" fill="${roof}"/>`;for(let i=0;i<27;i++)s+=`<path d="M${-20+i*42} 170a21 17 0 0 0 42 0z" fill="${n?'#33252f':'#8f3a26'}"/>`;
 // windows
 for(const x of [120,780])s+=`<rect x="${x-14}" y="386" width="208" height="288" rx="8" fill="${wood}"/><rect x="${x}" y="400" width="180" height="260" fill="${n?'#20263a':'#6d4a2c'}"/>${[1,2,3,4].map(i=>`<rect x="${x+i*36-4}" y="400" width="8" height="260" fill="${wood2}"/>`).join('')}<rect x="${x}" y="524" width="180" height="10" fill="${wood2}"/>`;
 // door
 s+=`<rect x="390" y="320" width="300" height="730" fill="${wood}"/><rect x="418" y="350" width="244" height="700" fill="${n?'#1a1d2b':'#4c2a18'}"/>`;
 if(!n)s+=`<rect x="418" y="350" width="60" height="700" fill="${wood2}"/><rect x="602" y="350" width="60" height="700" fill="${wood2}"/>`;
 else s+=`<rect x="418" y="350" width="120" height="700" fill="${wood2}"/><rect x="542" y="350" width="120" height="700" fill="${wood2}"/><circle cx="526" cy="720" r="9" fill="#6b6472"/><circle cx="554" cy="720" r="9" fill="#6b6472"/>`;
 s+=n?`<path d="M392 322Q540 352 688 322" stroke="#5b5248" stroke-width="6" fill="none"/>`:toranam(392,688,322);
 // pillars
 for(const x of [40,976])s+=`<rect x="${x}" y="170" width="64" height="880" fill="${wood2}"/><rect x="${x-14}" y="170" width="92" height="44" fill="${wood}"/><rect x="${x-14}" y="990" width="92" height="60" fill="${wood}"/>`;
 // raised front step, red oxide with white lines
 s+=`<rect x="0" y="1040" width="1080" height="80" fill="${red}"/><rect x="0" y="1040" width="1080" height="12" fill="${n?'#5b4250':'#cf7350'}"/>`;
 s+=`<rect x="0" y="1120" width="1080" height="360" fill="${floor}"/>`;
 const c=n?'#4b4f61':'#fff6e4';s+=`<g transform="translate(540 1262) scale(1 .42)" fill="none" stroke="${c}" stroke-width="7">${[0,45,90,135].map(a=>`<ellipse rx="150" ry="54" transform="rotate(${a})"/>`).join('')}<circle r="176"/>${[...Array(8)].map((_,i)=>`<circle cx="${Math.cos(i*.785)*214}" cy="${Math.sin(i*.785)*214}" r="13" fill="${c}"/>`).join('')}</g>`;
 return s}
const tumbler=(x,y)=>`<g transform="translate(${x} ${y})"><path d="M-30 22h60l-6 18h-48z" fill="#c9912f"/><path d="M-17 -26h34l-5 50h-24z" fill="#e2b04a"/><ellipse cy="-26" rx="17" ry="5" fill="#6b3a1d"/></g>`;
const biodata=`<g transform="translate(96 -330) rotate(6)"><rect x="-58" y="-78" width="116" height="156" rx="6" fill="#fffdf6" stroke="#d9c79c" stroke-width="3"/><rect x="-42" y="-62" width="40" height="50" fill="#cfe0ef"/><circle cx="-22" cy="-44" r="10" fill="${SK[1]}"/><path d="M-40 -12q18 -34 36 0z" fill="#3d6fb0"/><g stroke="#b9a67c" stroke-width="6" stroke-linecap="round"><path d="M8 -54h34M8 -36h34M8 -18h24M-42 8h84M-42 26h84M-42 44h58"/></g></g>`;
function shop(){let s=`<rect width="1080" height="1050" y="0" fill="#f3d9a4"/><rect x="60" y="150" width="960" height="900" fill="#7b4526"/><rect x="90" y="330" width="900" height="720" fill="#54301c"/>`;
 s+=`<rect x="60" y="130" width="960" height="130" fill="#23607a"/><text x="540" y="217" text-anchor="middle" font-family="Sora" font-weight="700" font-size="66" fill="#fff3d6">Sri Durga Electricals</text>`;
 for(let i=0;i<12;i++)s+=`<path d="M${60+i*80} 260h80v46a40 34 0 0 1 -80 0z" fill="${i%2?'#fff3d6':'#d9922a'}"/>`;
 for(const y of [500,650]){s+=`<rect x="110" y="${y}" width="860" height="14" fill="#935732"/>`;for(let i=0;i<11;i++){const c=['#d9922a','#3f8a3c','#b5382c','#23607a','#f3d9a4'][(i*3+y)%5],h=50+((i*37+y)%4)*14;s+=i%4==3?`<circle cx="${160+i*76}" cy="${y-34}" r="30" fill="none" stroke="${c}" stroke-width="15"/>`:`<rect x="${130+i*76}" y="${y-h}" width="54" height="${h}" rx="5" fill="${c}"/>`}}
 return s+`<rect y="1040" width="1080" height="80" fill="#b89a78"/><rect y="1120" width="1080" height="360" fill="#d8b98f"/>`}
function field(){let s=`<rect width="1080" height="1120" fill="#bfe0e6"/><circle cx="880" cy="200" r="84" fill="#f8c655"/>`;
 // gopuram on the horizon
 s+=`<g transform="translate(230 880)" fill="#d3a56a">${[0,1,2,3,4,5].map(i=>`<rect x="${-120+i*17}" y="${-90-i*70}" width="${240-i*34}" height="66"/><rect x="${-130+i*17}" y="${-96-i*70}" width="${260-i*34}" height="12" fill="#b98548"/>`).join('')}<path d="M-34 -512q34 -44 68 0z"/><rect x="-24" y="-60" width="48" height="60" fill="#7b4526"/></g>`;
 s+=`<path d="M0 880Q300 800 620 862T1080 830V1480H0Z" fill="#79ab58"/><path d="M0 1040Q540 980 1080 1040V1480H0Z" fill="#8fbd66"/>`;
 return s}
const bat=`<g transform="translate(86 -200) rotate(8)"><rect x="-9" y="-70" width="18" height="90" rx="6" fill="#3a2a20"/><path d="M-24 16h48v150q-24 20 -48 0z" fill="#e8c27f"/></g>`;
const ART={
 house:()=>house(0)+dad({x:200,y:1170,s:1.12,look:6})+mom({x:372,y:1190,s:1.04,look:6})+sis({x:884,y:1180,s:1.08,flip:-1,look:6})+boy({x:730,y:1200,s:.9,flip:-1,look:6})+bro({x:548,y:1230,s:1.34,L:[-104,-262,-60,-196],R:[150,-330,214,-300]}),
 match:()=>house(0)+mom({x:200,y:1180,s:1.14,look:9})+sis({x:850,y:1200,s:1.24,flip:-1,look:9,L:[-84,-260,-20,-262],R:[84,-260,20,-250]})+bro({x:500,y:1225,s:1.38,look:8,R:[100,-260,98,-300],hold:biodata}),
 earn:()=>shop()+boy({x:760,y:1215,s:1.3,flip:-1,look:8,R:[110,-300,196,-322],L:[-84,-250,-66,-176]})+bro({x:360,y:1225,s:1.38,look:8,L:[-88,-250,-70,-176],R:[110,-290,146,-312]})+`<g transform="translate(962 1150)"><path d="M-40 -84q0 -40 40 -40t40 40" fill="none" stroke="#3a2a20" stroke-width="12"/><rect x="-84" y="-86" width="168" height="112" rx="14" fill="#c4512f"/><rect x="-84" y="-48" width="168" height="14" fill="#8c3520"/><rect x="-16" y="-58" width="32" height="34" rx="5" fill="#f2c14b"/></g>`,
 advice:()=>house(0)+`<g><rect x="150" y="1010" width="780" height="44" rx="8" fill="#935732"/><rect x="190" y="1054" width="44" height="140" fill="#7b4526"/><rect x="846" y="1054" width="44" height="140" fill="#7b4526"/></g>`+boy({x:800,y:1190,s:1.3,flip:-1,sit:1,look:8,R:[104,-290,92,-232],hold:tumbler(92,-262)})+bro({x:300,y:1190,s:1.36,sit:1,look:8,L:[-96,-260,-44,-206],R:[130,-300,166,-392]}),
 friends:()=>field()+boy({x:132,y:1180,s:1.08,top:'#e0952b',look:6,R:[110,-380,96,-470]})+sis({x:330,y:1200,s:1.1,top:'#7a3f8f',look:5})+sis({x:762,y:1195,s:1.1,flip:-1,top:'#c2413a',blouse:'#23607a',look:5})+boy({x:952,y:1190,s:1.1,flip:-1,top:'#2d8a78',beard:1,skin:SK[2],look:6,hold:bat,R:[100,-270,86,-230]})+bro({x:545,y:1235,s:1.38,L:[-150,-330,-190,-300],R:[150,-330,190,-300]}),
 busy:()=>house(0)+`<g transform="translate(900 300)"><circle r="74" fill="#fffaf0" stroke="#7b4526" stroke-width="12"/><path d="M0 0V-48M0 0L34 18" stroke="#2a1710" stroke-width="9" stroke-linecap="round"/></g>`+mom({x:190,y:1170,s:1.02,look:12,sad:1})+boy({x:350,y:1185,s:.92,look:12,sad:1})+bro({x:690,y:1230,s:1.36,look:16,R:[104,-396,62,-494],L:[-96,-250,-120,-170],hold:`<rect x="46" y="-548" width="30" height="64" rx="7" fill="#18181a" transform="rotate(14 60 -516)"/>`,behind:`<g transform="translate(-150 -170)"><path d="M-34 -66q0 -34 34 -34t34 34" fill="none" stroke="#3a2a20" stroke-width="9"/><rect x="-70" y="-70" width="140" height="96" rx="12" fill="#2b3446"/></g>`}),
 gone:()=>house(1)+`<g transform="translate(540 1200)"><path d="M-92 -300h184v170h-184z" fill="none" stroke="#8a7f86" stroke-width="16"/><path d="M-60 -296v160M-20 -296v160M20 -296v160M60 -296v160" stroke="#6d636b" stroke-width="8"/><rect x="-108" y="-142" width="216" height="26" rx="8" fill="#8a7f86"/><path d="M-92 -116v130M92 -116v130" stroke="#8a7f86" stroke-width="16"/></g>`,
 home:()=>house(0)+dad({x:176,y:1180,s:1.14,look:9})+mom({x:356,y:1200,s:1.1,look:9})+boy({x:916,y:1190,s:1.12,flip:-1,look:9})+sis({x:610,y:1235,s:1.34,flip:-1,look:6,R:[96,-270,66,-318],L:[-84,-260,-60,-190],hold:`<g transform="translate(66 -356) rotate(-6)"><rect x="-34" y="-62" width="68" height="124" rx="12" fill="#18181a"/><rect x="-27" y="-54" width="54" height="108" rx="7" fill="#fff6dd"/><circle cy="-24" r="13" fill="#f5a524"/><path d="M-16 6h32M-16 20h32M-16 34h20" stroke="#b5382c" stroke-width="5" stroke-linecap="round"/></g>`}),
};
const art=k=>`<svg viewBox="0 0 1080 1480" width="100%" style="display:block">${ART[k]()}</svg>`;
