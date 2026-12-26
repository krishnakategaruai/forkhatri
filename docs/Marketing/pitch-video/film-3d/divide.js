 // ForKhatri divides into its four modules (owner, 26 Dec 2026): a card for each grows out of the mark as its name is said.
 { const a=LN.d1.a-.3,b=LN.d5.b+.55; EV.wipe.push(a);
   const P=[['d2','Mangalya','Man','పెళ్లి సంబంధాలు','#b3202c','#520812','<img src="i/mangalya.png" style="width:190px;height:190px;margin:-18px 0 -14px">',270,1010],
            ['d3','Vyapar','Vy','ఉద్యోగాలు, వ్యాపారం','#3560f0','#101f70','<path d="M32 8l21 12v24L32 56 11 44V20z"/><path d="M22 40l7-7 5 5 9-10"/>',810,1010],
            ['d4','Counsel','Co','నిపుణుల సలహాలు','#178a72','#053229','<path d="M32 7l21 8v16c0 13-9 22-21 26C20 53 11 44 11 31V15z"/><path d="M23 31l7 7 12-13"/>',270,1550],
            ['d5','Milavn','Mi','సమాజ కార్యక్రమాలు','#ff6a3d','#8a1f55','<circle cx="21" cy="18" r="5"/><circle cx="43" cy="18" r="5"/><path d="M12 52V37c0-6 3-9 9-9 4 0 8 3 11 7 3-4 7-7 11-7 6 0 9 3 9 9v15"/>',810,1550]];
   P.forEach(p=>EV.lift.push(LN[p[0]].a));
   seg(a,b,40,s=>{
     s.style.cssText+=';background:radial-gradient(120% 70% at 50% 24%,#ffd27a,#f79a1e 52%,#c8590a)';
     const svg=el(s,'abs','<svg width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke="#fff6df" stroke-width="7" stroke-linecap="round">'+P.map(p=>`<path pathLength="1" stroke-dasharray="1" d="M540 560 C540 ${p[8]-330},${p[7]} ${p[8]-420},${p[7]} ${p[8]-240}"/>`).join('')+'</svg>','left:0;top:0');
     const ring=[0,1].map(()=>el(s,'abs',null,'left:290px;top:310px;width:500px;height:500px;border-radius:50%;border:5px solid #fff6df;box-sizing:border-box'));
     const hub=el(s,'abs',MARK,'left:250px;width:580px;top:470px;height:180px;line-height:180px;border-radius:90px;background:#fff8ea;color:#3a1405;text-align:center;font:800 92px Sora;box-shadow:0 30px 60px -20px rgba(80,25,0,.6)');
     const cards=P.map(p=>el(s,'abs',`${p[6][1]=='i'&&p[6][2]=='m'?p[6]:`<svg width="150" height="150" viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">${p[6]}</svg>`}<div style="font:${p[2]=='Man'?'400 92px':p[2]=='Vy'?'700 84px':p[2]=='Co'?'500 86px':'800 90px'} ${p[2]};margin-top:18px">${p[1]}</div><div style="font:600 40px Te;margin-top:14px;color:#ffe9b8">${p[3]}</div>`,
       `left:${p[7]-240}px;top:${p[8]-240}px;width:480px;height:490px;border-radius:52px;box-sizing:border-box;padding-top:46px;text-align:center;color:#fff;background:linear-gradient(165deg,${p[4]},${p[5]});box-shadow:0 40px 70px -28px rgba(70,20,0,.75);border:5px solid rgba(255,240,205,.55)`));
     const f=say(s,['d1'],'top:120px;color:#3a1405;font-size:66px;line-height:1.3');
     const paths=[...svg.querySelectorAll('path')];
     return(t,T)=>{const r=io(T/.7);s.style.clipPath=r<1?`circle(${r*2300}px at 50% 560px)`:'none';f(t);
       const h=back((t-a-.15)/.7);hub.style.transform=`scale(${h*(1+.025*Math.sin(t*5))})`;
       ring.forEach((g,i)=>{const k=((t-a)*.6+i*.5)%1;g.style.transform=`scale(${.5+k*1.1})`;g.style.opacity=.55*(1-k)});
       const done=io((t-LN.d5.a-.7)/.5);
       P.forEach((p,i)=>{const at=LN[p[0]].a,next=i<3?LN[P[i+1][0]].a:at+.7;
         paths[i].style.strokeDashoffset=1-io((t-at+.45)/.45);paths[i].style.opacity=t>at-.45?.9:0;
         const k=back((t-at)/.65),live=out((t-at)/.25)*(1-out((t-next)/.25)),c=cards[i];
         c.style.opacity=cl((t-at)/.18);
         c.style.transform=`translate(${(540-p[7])*(1-k)}px,${(560-p[8])*(1-k)}px) scale(${(.15+.85*k)*(1+.06*live*(1-done))}) rotate(${(1-k)*(i%2?14:-14)}deg)`;
         c.style.filter=`brightness(${1-.22*(1-live)*(1-done)*cl((t-next)/.25)})`})}});
 }
