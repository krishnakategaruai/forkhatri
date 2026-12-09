// Mangalya marketing video: screen tour, then the two-family scenario. Animated, voiced.
// Usage: node render.js <workDir> <edge-tts executable>   (playwright + ffmpeg-static on NODE_PATH)
const {chromium}=require('playwright'),ffmpeg=require('ffmpeg-static'),fs=require('fs'),path=require('path'),{execFileSync,spawn,spawnSync}=require('child_process');
const [work,tts]=process.argv.slice(2);fs.mkdirSync(work,{recursive:true});
const VOICE='en-IN-NeerjaNeural',FPS=24;
// tour: p = phone screenshots shown one after another. scenario: ph = [father, mother, groom], on = lit phones, send = gold light direction
const S=[
 {k:'title',h:'Mangalya',s:'Where two families begin',v:'Mangalya. Matchmaking for our community, with the whole family together.'},
 {h:'Create a profile',l:['For yourself, your son or your daughter','Or start from a biodata'],p:['create'],v:'Create a profile for yourself, your son or your daughter, or start from a biodata.'},
 {k:'multi',h:'Two kinds of pages. Know the difference',cols:[['me_bride','Bride or groom','This is the match profile: photos and biodata. Other families see it.'],['me_parent','Parent','This only says who you are in the family. It is never shown in search.']],v:'This is important. The bride or groom has the match profile, with photos and biodata. A parent’s page only says who they are in the family. It never appears in search. Parents, you do not need to put yourself up as a match.'},
 {k:'multi',h:'Build your Home Circle in 3 steps',cols:[['hc3','1. Add a person','Type the name or phone number and choose the relation'],['hc5','2. They get an invitation','On their own phone'],['hc6','3. They accept','Now they help in the same search']],step:1,v:'Home Circle is simply your family, helping in one search. Step one: type a name or phone number, and choose the relation. Step two: that person gets an invitation on their own phone. Step three: they accept. Done.'},
 {k:'table',h:'Who can do what',head:['','Search','Suggest','Send and answer requests'],rows:[['Bride or groom','✓','✓','✓'],['Mother, father, guardian','✓','✓','✓'],['Brother, sister, relative','✓','✓','—']],foot:'One search. Each person on their own phone.',v:'Who can do what? The bride or groom, and parents or guardians, can send and answer requests. Brothers, sisters and relatives can suggest, but not send.'},
 {k:'multi',h:'A sister can make her brother’s profile',cols:[['create','1. Choose','“My sister or brother”'],['sis_about','2. His details','Name, date of birth. He will see bride profiles'],['sis_where','3. His city and more','Place, photo, work and studies']],step:1,v:'Can a sister make a profile for her brother? Yes. Choose, my sister or brother. Fill in his details, his city, photo, work and studies.'},
 {k:'cards',h:'Then who does what?',cards:[['You, the sister','Check yourself with a quick photo check, and add his mobile number'],['Your brother','Signs in with that number, and the profile is his'],['You keep helping','Search and suggest matches for him'],['He decides','He, or a parent or guardian, sends and accepts requests']],v:'You do a quick photo check, and add his mobile number. When he signs in with it, the profile is his. You keep searching and suggesting. But sending and accepting is his choice, or a parent’s or guardian’s.'},
 {k:'cards',h:'Only a guardian managing?',cards:[['Create','A guardian can make the profile and run the search'],['Decide','Sends, accepts and declines requests, like a parent'],['Plan','Joins the family chat and wedding planning'],['The candidate','Must be 18 or older, and can sign in and take over']],v:'What if only a guardian is managing? A guardian can do what a parent does: search, send and accept requests, talk with the other family, and plan. The bride or groom must be eighteen or older, and can sign in and take over.'},
 {h:'Home',l:['The best match, first','With the reasons in plain words'],p:['mangaly-family__home','home2'],v:'Home shows the best match first, and tells you why.'},
 {h:'Discover',l:['Scroll through matches','Picked for your child'],scroll:90,p:['scroll000'],d:9,v:'In Discover, just scroll. Every match here is picked with your child in mind.'},
 {k:'multi',h:'Find matches by place',cols:[['filters','Filter','Same city, same state, or type any city'],['nearyou','Near you','Matches in your child’s own city'],['citysearch','Where family lives','Search a city where your relatives are']],step:1,v:'Place matters. See matches in your child’s city or state. Or type a city where your relatives live, so family is close by, and can help you know the other family.'},
 {k:'multi',h:'Smart help, in plain words',cols:[['words','Say it your way','Write what you hope for, as you would tell an elder'],['understood','It is understood','Turned into points you can change'],['fit','Reasons, not mystery','See why two people may suit each other']],step:1,v:'Smart help saves you time. Say what you are looking for in your own words. Mangalya turns it into points you can check and change, and shows why each match may suit you.'},
 {k:'multi',h:'Horoscope matching',cols:[['ku_filled','Enter birth details','Date, time and place for both'],['ku_result','Guna Milan','Points out of 36, item by item'],['ku_result2','Mangal Dosha','Checked separately for each'],['horo','On every profile','10 Poruthams too, when birth details are added']],step:1,v:'Horoscope matching is built in. Enter the date, time and place of birth. See Guna Milan out of thirty six, check Mangal dosha for both, and see the ten poruthams on profiles. It is a traditional calculation, not a prediction. Your family decides.'},
 {k:'multi',h:'Bride and groom: get to know each other',cols:[['kv_words','Their own words','Work, weekends, hopes. A voice note too'],['kv_fit','What you share','See what you have in common'],['chat_incog','Talk privately','Only you two. Nothing is kept']],step:1,v:'And for the bride and groom, there is room to really know each other. Read how they think about work, weekends and life. Record a voice note. See what you share. Then talk privately, just the two of you, before deciding.'},
 {h:'Know the person',l:['Education, work and family','All in one place'],p:['profile3'],v:'Each profile covers education, work and family, all in one place.'},
 {k:'multi',h:'Your safety and privacy',cols:[['profile1','Hidden until you connect','Name and contact stay private'],['safety','You control your number','See what agents did, close access, report calls'],['hc5','No one joins silently','Family helps only after accepting']],step:1,v:'Your privacy is protected. Name and contact stay hidden until both sides connect. You see which agents opened your number, and can stop them. You can block and report anyone.'},
 {h:'Agents and guides',l:['A matchmaker, if your family likes','Simple advice on photos and safety'],p:['mangaly-family__agents','mangaly-family__guides'],v:'A marriage agent can help if you like, and short guides answer common questions.'},
 {k:'title',h:'Now, see it happen',s:'Kavya’s family and Aravind',v:'Now, see it happen with two families.'},
 {k:'sc',h:'1. A father sends the request',ph:['sc_sent',null,'sc_in_home'],on:[0],v:'Kavya’s father, Vikram, likes Aravind’s profile, and sends a request for his daughter.'},
 {k:'sc',h:'2. Aravind receives it',ph:['sc_sent',null,'sc_in_home'],on:[2],send:1,v:'Aravind receives it. He can see that it was sent by her father.'},
 {k:'sc',h:'3. He looks, and accepts',ph:['sc_sent',null,'sc_in_profile'],on:[2],v:'He reads about Kavya, sees why they might suit each other, and accepts.'},
 {k:'sc',h:'4. The two are connected',ph:['v_profile_after',null,'sc_in_profile'],on:[0],send:-1,v:'Vikram can now see his name. The two sides are connected.'},
 {k:'sc',h:'5. Now the families talk',ph:['m_thread','meena_chat','g_msgs'],on:[0,1,2],send:1,v:'One chat for both families. Her mother invites them home for coffee on Sunday.'},
 {k:'multi',h:'6. From first meeting to wedding, step by step',cols:[['wd_first_meeting','First meeting','Pick a calm café or restaurant near both'],['wd_families_agreed','Families agreed','Halls, jewellers, sarees, photographers, caterers'],['wd_wedding_fixed','Wedding date fixed','Decoration, make-up, mehendi and cars']],step:1,v:'Planning moves with you, step by step. First meeting: choose a calm place near both families. Once families agree: halls, jewellers, sarees, photographers and caterers. When the date is fixed: decoration, make up, mehendi and cars. Both families see the same step.'},
 {k:'multi',h:'Three chats, three purposes',cols:[['chat_incog','Bride and groom','Get to know each other privately. Nothing is kept.'],['m_thread','Both families','Plan visits and talk openly, together'],['chat_agent','Your matchmaker','Tell your agent what you are looking for']],step:1,v:'Remember, there are different chats for different needs. The bride and groom talk privately, and that chat is not kept. Both families talk in one group. And you can message your marriage agent.'},
 {k:'title',h:'Mangalya',s:'Begin your family’s search today',v:'Mangalya. Begin your family’s search today.'},
];
const dur=f=>{const o=spawnSync(ffmpeg,['-i',f],{encoding:'utf8'}).stderr;const m=o.match(/Duration: (\d+):(\d+):([\d.]+)/);return +m[1]*3600+ +m[2]*60+ +m[3];};
let T=0;S.forEach((s,i)=>{const f=path.join(work,`v${i}.mp3`);fs.writeFileSync(f+'.txt',s.v);
 execFileSync(tts,['--voice',VOICE,'--rate=+14%','--file',f+'.txt','--write-media',f]);s.audio=f;s.start=T;s.d=Math.max(dur(f)+.8,s.d||(s.p&&s.p.length>1?5.5:3.5));T+=s.d;});
const uri=n=>n==='scroll000'?'':'data:image/png;base64,'+fs.readFileSync(path.join(__dirname,'screens',n+'.png')).toString('base64');
const imgs={};S.forEach(s=>(s.p||s.ph||(s.cols||[]).map(c=>c[0])).forEach(n=>{if(n)imgs[n]=uri(n)}));
const frames_=Array.from({length:90},(_,i)=>'data:image/jpeg;base64,'+fs.readFileSync(path.join(__dirname,'screens','scroll'+String(i).padStart(3,'0')+'.jpg')).toString('base64'));
S.forEach(s=>{if(s.scroll)imgs.scroll000=frames_[0]});
const data=S.map(({audio,...s})=>s);
const html=`<meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Instrument+Sans:wght@400;600&display=block" rel="stylesheet">
<style>body{margin:0;width:1920px;height:1080px;overflow:hidden;background:radial-gradient(circle at 20% 10%,#fde9ad,#fdf6e6 62%);font-family:'Instrument Sans',sans-serif;color:#3d1c14}
div,h1,h2,p{position:absolute;margin:0;box-sizing:border-box}h1,h2{font-family:'Instrument Serif',serif;font-weight:400;color:#a8241c}
.ph{background:#3d1c14;border-radius:13%/6%;box-shadow:0 30px 70px #7a2b1a45;overflow:hidden}.ph img{position:absolute;left:2.6%;top:1.2%;width:94.8%;height:97.6%;object-fit:cover;object-position:top;border-radius:11%/5%}
.pet{width:16px;height:24px;border-radius:50% 0 50% 50%}</style><body><div id="pets"></div><div id="root"></div>
<script>const S=${JSON.stringify(data)},I=${JSON.stringify(imgs)},F=${JSON.stringify(frames_)},root=document.getElementById('root'),pets=document.getElementById('pets');
for(let i=0;i<26;i++){const d=document.createElement('div');d.className='pet';d.style.background=i%2?'#e9a11b':'#c0392b';pets.appendChild(d)}
const cl=x=>Math.max(0,Math.min(1,x)),ease=x=>1-Math.pow(1-cl(x),3);let cur=-1,els;
const phone=(n,x,y,w)=>'<div class="ph" style="left:'+x+'px;top:'+y+'px;width:'+w+'px;height:'+(w*2.166)+'px"><img src="'+I[n]+'"></div>';
const text=(x,y,w,c,size,extra)=>'<p class="a" style="left:'+x+'px;top:'+y+'px;width:'+w+'px;font-size:'+size+'px;'+(extra||'')+'">'+c+'</p>';
function build(i){const s=S[i];let h='';
 if(s.k==='title'){h='<h1 class="a" style="left:0;top:340px;width:1920px;text-align:center;font-size:170px">'+s.h+'</h1><div class="rule" style="left:810px;top:570px;height:6px;width:300px;background:#d9a21b"></div>'+text(0,620,1920,s.s,54,'text-align:center')}
 else if(s.k==='multi'){const n=s.cols.length,W=n===2?900:n===4?470:620,x0=(1920-n*W)/2;h='<h2 class="a" style="left:0;top:20px;width:1920px;text-align:center;font-size:76px">'+s.h+'</h2>'+s.cols.map((c,j)=>'<div class="col" style="left:0;top:0">'+phone(c[0],x0+j*W+(W-330)/2,130,330)+'<p style="left:'+(x0+j*W+30)+'px;top:868px;width:'+(W-60)+'px;text-align:center;font-size:40px;font-weight:600;color:#a8241c">'+c[1]+'</p><p style="left:'+(x0+j*W+50)+'px;top:926px;width:'+(W-100)+'px;text-align:center;font-size:29px;line-height:1.35">'+c[2]+'</p></div>').join('')}
 else if(s.k==='table'){const X=[200,800,1050,1300],cell=(r,j,y,st)=>'<p style="left:'+X[j]+'px;top:'+y+'px;width:'+(j?(j===3?420:250):600)+'px;text-align:'+(j?'center':'left')+';'+st+'">'+r[j]+'</p>';
  h='<h2 class="a" style="left:0;top:110px;width:1920px;text-align:center;font-size:96px">'+s.h+'</h2><div class="col" style="left:0;top:0">'+s.head.map((_,j)=>cell(s.head,j,320,'font-size:32px;font-weight:600')).join('')+'</div>'+s.rows.map((r,i)=>'<div class="col" style="left:0;top:0"><div style="left:160px;top:'+(410+i*150)+'px;width:1600px;height:124px;background:#fffaf0;border-radius:24px;box-shadow:0 10px 30px #7a2b1a1c"></div>'+r.map((_,j)=>cell(r,j,444+i*150,j?'font-size:52px;color:'+(r[j]==='✓'?'#2e7d4f':'#a8241c'):'font-size:40px;font-weight:600')).join('')+'</div>').join('')+text(0,930,1920,s.foot,38,'text-align:center')}
 else if(s.k==='cards'){h='<h2 class="a" style="left:0;top:150px;width:1920px;text-align:center;font-size:96px">'+s.h+'</h2>'+s.cards.map((c,j)=>'<div class="col" style="left:0;top:0"><div style="left:'+(90+j*445)+'px;top:400px;width:405px;height:430px;background:#fffaf0;border-top:10px solid #d9a21b;border-radius:28px;box-shadow:0 16px 40px #7a2b1a22"></div><p style="left:'+(122+j*445)+'px;top:450px;width:345px;font-size:42px;font-weight:600;color:#a8241c">'+c[0]+'</p><p style="left:'+(122+j*445)+'px;top:590px;width:345px;font-size:34px;line-height:1.45">'+c[1]+'</p></div>').join('')}
 else if(s.k==='sc'){const X=[110,520,1390],on=s.on;h='<h2 class="a" style="left:0;top:26px;width:1920px;text-align:center;font-size:78px">'+s.h+'</h2><div style="left:1150px;top:200px;width:4px;height:820px;background:#d9a21b66"></div>';
  const lab=['Vikram · Kavya’s father','Meena · Kavya’s mother','Aravind · the groom'];
  s.ph.forEach((n,j)=>{const x=X[j]+(j===0&&!s.ph[1]?200:0);if(!n)return;h+='<div class="slot" data-on="'+(on.includes(j)?1:0)+'" style="left:0;top:0">'+text(x-30,140,420,lab[j],32,'text-align:center;font-weight:600')+phone(n,x,205,380)+'</div>'});
  if(s.send)h+='<div class="orb" style="width:34px;height:34px;border-radius:50%;background:#f2b51d;box-shadow:0 0 40px 18px #f2b51d99"></div>'}
 else{h=s.p.map((n,j)=>'<div class="shot" style="left:0;top:0">'+phone(n,330,44,458)+'</div>').join('')+'<h1 class="a" style="left:920px;top:340px;width:940px;font-size:104px">'+s.h+'</h1><div class="rule" style="left:924px;top:490px;height:6px;width:160px;background:#d9a21b"></div>'+s.l.map((l,j)=>text(924,540+j*74,940,l,44)).join('')+text(1520,1030,380,'Demo profiles, for illustration',22,'opacity:.65')}
 root.innerHTML=h}
window.seek=T=>{let i=S.findIndex(s=>T<s.start+s.d);if(i<0)i=S.length-1;if(i!==cur){cur=i;build(i)}const s=S[i],t=T-s.start;
 root.style.opacity=Math.min(cl(t/.35),cl((s.d-t)/.35));
 root.querySelectorAll('.a').forEach((e,j)=>{const k=ease((t-.15-j*.18)/.7);e.style.opacity=k;e.style.transform='translateY('+(1-k)*36+'px)'});
 const r=root.querySelector('.rule');if(r){r.style.transform='scaleX('+ease((t-.4)/.8)+')'}
 const sh=root.querySelectorAll('.shot');sh.forEach((e,j)=>{const k=ease(t/.8),sw=j?ease((t-s.d*.52)/.7):1;e.style.opacity=sw;e.style.transform='translate('+(j?(1-sw)*60:0)+'px,'+((1-k)*90+Math.sin(T*1.3)*7)+'px)'});
 root.querySelectorAll('.slot').forEach((e,j)=>{const on=+e.dataset.on,f=ease(t/.6);e.style.opacity=on?1:1-.62*f;e.style.transformOrigin='';e.style.transform='translateY('+(on?-10*f+Math.sin(T*1.6)*4:0)+'px)'});
 root.querySelectorAll('.col').forEach((e,j)=>{const at=s.step?.2+j*s.d*(s.cols&&s.cols.length>3?.19:.25):.2+j*.5,k=ease((t-at)/.7);e.style.opacity=k;e.style.transform='translateY('+(1-k)*70+'px)'});
 if(s.scroll){const im=root.querySelector('.ph img'),n=Math.round(cl((t-1)/(s.d-1.8))*(F.length-1));if(im.dataset.n!=n){im.dataset.n=n;im.src=F[n]}}
 const o=root.querySelector('.orb');if(o){const k=cl((t-.2)/1.4),a=s.send>0?560:1560,b=s.send>0?1560:560;o.style.left=a+(b-a)*k+'px';o.style.top=600-Math.sin(k*Math.PI)*300+'px';o.style.opacity=k<1?1:0}
 [...pets.children].forEach((p,j)=>{const title=s.k==='title';p.style.left=(j*277%1920)+Math.sin(T*.8+j)*40+'px';p.style.top=((j*131+T*(40+j%5*14))%1140)-40+'px';p.style.transform='rotate('+(T*40+j*47)+'deg)';p.style.opacity=title?.75:.18})};
</script>`;
(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+'/ms-playwright/chromium-1194/chrome-win/chrome.exe'});
 const p=await b.newPage({viewport:{width:1920,height:1080}});
 await p.setContent(html,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
 const silent=path.join(work,'silent.mp4');
 const enc=spawn(ffmpeg,['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p',silent],{stdio:['pipe','inherit','inherit']});
 const frames=Math.ceil(T*FPS);
 for(let f=0;f<frames;f++){await p.evaluate(async t=>{seek(t);const i=document.querySelector('.ph img');if(i)await i.decode().catch(()=>{})},f/FPS);const img=await p.screenshot({type:'jpeg',quality:92});if(!enc.stdin.write(img))await new Promise(r=>enc.stdin.once('drain',r));
  if(f%(FPS*10)===0)console.log('frame',f,'/',frames);}
 enc.stdin.end();await new Promise(r=>enc.on('close',r));
 // contact frames for checking
 for(let i=0;i<S.length;i++){await p.evaluate(t=>seek(t),S[i].start+S[i].d*.75);await p.screenshot({path:path.join(work,`k${String(i).padStart(2,'0')}.png`)});}
 await b.close();
 const args=['-y','-loglevel','error','-i',silent];S.forEach(s=>args.push('-i',s.audio));
 const flt=S.map((s,i)=>`[${i+1}:a]adelay=${Math.round((s.start+.5)*1000)}:all=1[a${i}]`).join(';')+';'+S.map((_,i)=>`[a${i}]`).join('')+`amix=inputs=${S.length}:normalize=0[a]`;
 const out=path.join(__dirname,'mangalya-video.mp4');
 execFileSync(ffmpeg,[...args,'-filter_complex',flt,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',out]);
 console.log(out,T.toFixed(1)+'s',(fs.statSync(out).size/1e6).toFixed(1)+'MB');
})();
