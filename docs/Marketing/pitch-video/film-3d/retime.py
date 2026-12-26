import json,re
TL=json.load(open('tl.json'));N={l['id']:l for l in TL['lines']}
OLD=dict(o1=(.44,2.45),o2=(3.42,6.36),o3=(7.3,9.69),o4=(10,11.1),o5=(11.36,12.5),b1=(13.08,14.8),s1=(15.2,17.24),s2=(18.13,18.94),s3=(19.17,20.22),s4=(20.49,21.04),s5=(21.29,21.97),s6=(22.22,23.05),m1=(23.72,25.07),m2=(25.91,27.84),m3=(28.77,30.23),m4=(30.51,31.49),m5=(31.79,33.35),m6=(33.64,35.57),v1=(36.86,38.45),v2=(39.32,41.09),v3=(41.38,43.76),v4=(44.65,45.78),v5=(46.05,47.37),v6=(47.57,48.76),c1=(49.72,51.26),c2=(52.15,54.01),c3=(54.28,56.63),i1=(58.57,60.25),i2=(61.12,62.69),i3=(62.97,64.25),i4=(65.15,66.39),i5=(66.63,67.12),i6=(67.39,69.09),l1=(70.42,73.25),e1=(74.02,75.55),e2=(76.46,77.6),e3=(77.7,79.0))
A=[(0,0)]+[p for k,(a,b) in OLD.items() for p in((a,N[k]['a']),(b,N[k]['b']))]+[(81,TL['D'])]
i=A.index((23.05,N['s6']['b']));A.insert(i+1,(23.23,N['d5']['b']+.5))
def W(t):
    for (a,x),(b,y) in zip(A,A[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return A[-1][1]+t-81
if __name__=='__main__':
    json.dump(dict(A=A,N=N,D=TL['D'],n={}),open('film/t.json','w'))
    open('film/t.js','w').write('const TA='+json.dumps(A)+',LN='+json.dumps(N,ensure_ascii=False)+',END='+str(TL['D'])+';\n')
    s=open('film/film.html').read()
    def r(a,b,c=1):
        global s
        assert s.count(a)>=1,a[:80];s=s.replace(a,b)
    r('<script src=data.js></script>','<script src=data.js></script><script src=t.js></script>')
    # captions: exact word times
    i=s.index('// words that light');j=s.index('// marigold petals')
    s=s[:i]+'''const W=t=>{for(let i=1;i<TA.length;i++){const[a,x]=TA[i-1],[b,y]=TA[i];if(t<=b)return x+(y-x)*(t-a)/(b-a)}return t};
// words that light up exactly when they are said. L: ['o1',['s2','s3'],...] lines shown one after another
function say(p,L,css,o={}){const c=L.map(ids=>{ids=[].concat(ids);const e=el(p,'say',null,css);const ws=[];ids.forEach((id,n)=>{const l=LN[id];l.text.split(' ').forEach((w,i,all)=>{const s=document.createElement('span');s.textContent=w+(i<all.length-1||n<ids.length-1?' ':'');e.append(s);ws.push([s,l.words[i]])})});return{e,ws,a:LN[ids[0]].a,b:LN[ids.at(-1)].b}});
 return t=>c.forEach((x,i)=>{const nx=c[i+1];const E=nx?Math.min(nx.a-.10,x.b+1.1):(o.hold??1e9);const on=t>=x.a-.16&&t<E+.02;x.e.style.display=on?'block':'none';if(!on)return;const g=1-cl((t-E+.14)/.14);
  x.ws.forEach(([s,at],j)=>{const k=out((t-x.a+.16-j*.035)/.32),l=cl((t-at+.05)/.14),h=cl((t-at+.05)/.12)*(1-cl((t-at-.10)/.28));s.style.opacity=k*g*lerp(o.dim??.42,1,l);s.style.transform=`translateY(${(1-k)*34-(1-g)*18-h*7}px) scale(${1+h*.055})`})})}
'''+s[j:]
    # app parts: every cue moves with the voice
    r("function mod(a,b,z,o){EV.wipe.push(a);","function mod(a,b,z,o){a=W(a);b=W(b);o.steps=o.steps.map(([t,...q])=>[W(t),...q]);o.lifts=(o.lifts||[]).map(([t,u,...q])=>[W(t),W(u),...q]);o.taps=(o.taps||[]).map(([t,...q])=>[W(t),...q]);EV.wipe.push(a);")
    i=s.index(" home(0,3.3");j=s.index(" const MARK=")
    s=s[:i]+''' home(0,3.75,1,'house',[1.10,1.02,0,0,-10,0],{out:3.2,setup:s=>say(s,['o1'],SUB+';font-size:78px;line-height:1.25')});
 home(3.2,7.75,2,'match',[1.02,1.13,-26,22,0,-6],{out:7.2,setup:sub(['o2'])});
 home(7.2,11.05,3,'earn',[1.14,1.03,24,-18,-4,0],{out:10.5,setup:sub(['o3'])});
 home(10.5,12.75,4,'advice',[1.03,1.11,-14,14,0,-6],{out:12.2,setup:sub(['o4'])});
 home(12.2,14.75,5,'friends',[1.12,1.03,0,0,-14,0],{out:14.2,n:30,setup:sub(['o5'])});
 home(14.2,18.3,6,'busy',[1.02,1.10,-34,34,0,0],{cool:1,n:6,setup:sub(['b1'])});
'''+s[j:]
    caps=[("chips",None)]
    blocks=re.findall(r"say:\[\[.*?\]\](?=,)",s,re.S);want=[["s1",["s2","s3"],["s4","s5"],"s6"],["m1","m2","m3","m4","m5","m6"],["v1","v2","v3","v4","v5","v6"],["c1","c2","c3"],["i1","i2","i3","i4","i5","i6"],["l1"]];assert len(blocks)==6,len(blocks)
    for b,w in zip(blocks,want):s=s.replace(b,'say:'+json.dumps(w))
    r("EV.wipe.push(73.45);\n home(73.4,81,13,'home',[1.09,1.0,0,0,250,232],{sx:90,n:26,fade:.01,","const E0=W(73.4);EV.wipe.push(E0);\n home(E0,E0+9.6,13,'home',[1.09,1.0,0,0,250,232],{sx:90,n:26,")
    i=s.index("  const f=say(s,[[\"ఇది");j=s.index("return(t,T)=>",i);s=s[:i]+"  const f=say(s,['e1',['e2','e3']],SUB+';bottom:120px');\n  "+s[j:]
    r("(t-74.2)","(t-E0-.7)");r("(t-75)","(t-E0-1.6)")
    j=s.index(' const bad=[];');s=s[:j]+open('divide.js').read()+s[j:]
    open('film/film3.html','w').write(s)
    for f in('shot','render'):
        q=open(f'film/{f}.js').read().replace('film.html','film3.html').replace("tmp/${O}","tmp/${O}");open(f'film/{f}3.js','w').write(q)
    open('film/sheet3.sh','w').write(open('film/sheet.sh').read().replace('shot.js','shot3.js'))
    print({k:round(W(k),2) for k in(15,23.25,36.35,49.15,57.95,69.75,73.4,81)})
