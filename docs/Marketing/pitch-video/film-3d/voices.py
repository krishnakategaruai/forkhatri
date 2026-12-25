# The film's lines, acted phrase by phrase: (id, part, voice, rate %, pitch Hz, range, pause after, words)
import asyncio,edge_tts,json,os,sys,subprocess,re,numpy as np,soundfile as sf,pyworld as pw
M,S='te-IN-MohanNeural','te-IN-ShrutiNeural'
L=[('o1','open',M,-6,-2,1.25,.55,'ప్రతి కుటుంబంలో ఒక అన్నయ్య ఉండేవాడు.'),
('o2','open',M,0,0,1.25,.45,'పెళ్లి సంబంధాల విషయంలో కుటుంబానికి అండగా నిలిచాడు.'),
('o3','open',M,3,2,1.3,.3,'చిన్నవాళ్లకు ఉద్యోగం దొరకడంలో సహాయం చేశాడు,'),
('o4','open',M,0,0,1.25,.28,'మంచి సలహాలు ఇచ్చాడు,'),
('o5','open',M,2,6,1.4,.55,'అందరినీ కలిపి ఉంచాడు!'),
('b1','busy',S,-10,-6,1.1,.75,'ఈ రోజుల్లో, అందరూ బిజీ.'),
('s1','samaj',M,4,8,1.4,.4,'అక్కడే, ఫర్ ఖత్రి మీకు సహాయం చేస్తుంది!'),
('s2','samaj',S,6,4,1.3,.10,'పెళ్లి అవసరాలు,'),('s3','samaj',M,6,3,1.3,.10,'వ్యాపార అవసరాలు,'),('s4','samaj',S,6,5,1.3,.10,'సలహాలు,'),('s5','samaj',M,6,4,1.3,.16,'మన సమాజం,'),
('s6','samaj',S,0,8,1.4,.7,'అన్నీ ఒకేచోట!'),
('m1','mangalya',S,0,4,1.35,.35,'మాంగల్య, పెళ్లి కోసం.'),('m2','mangalya',S,4,2,1.3,.3,'కుటుంబాలు కలిసి సంబంధం వెతుకుతాయి.'),('m3','mangalya',S,6,2,1.3,.16,'ఎందుకు సరిపోతుందో చూస్తాయి,'),('m4','mangalya',S,6,4,1.3,.16,'అభ్యర్థన పంపుతాయి,'),('m5','mangalya',S,6,3,1.3,.16,'రెండు కుటుంబాలు మాట్లాడుకుంటాయి,'),('m6','mangalya',S,0,7,1.4,.75,'అడుగు అడుగునా పెళ్లి వరకు చేరుకుంటాయి!'),
('v1','vyapar',M,2,6,1.4,.35,'వ్యాపార్, వ్యాపారం కోసం!'),('v2','vyapar',M,6,3,1.3,.16,'మీకు ఏం కావాలో పోస్ట్ చేయండి,'),('v3','vyapar',M,6,4,1.35,.35,'దగ్గర్లోని సరైన వ్యక్తులకు వెంటనే తెలుస్తుంది.'),('v4','vyapar',M,8,3,1.3,.12,'పనివాళ్లకు ఉద్యోగాలు,'),('v5','vyapar',M,8,5,1.3,.12,'వ్యాపారాలకు కస్టమర్లు,'),('v6','vyapar',M,4,8,1.4,.75,'భాగస్వాములు దొరుకుతారు!'),
('c1','counsel',S,0,4,1.35,.35,'కౌన్సెల్, సలహాల కోసం.'),('c2','counsel',S,4,1,1.25,.16,'నేపథ్యం తనిఖీ చేసిన నిపుణులతో,'),('c3','counsel',S,4,3,1.3,.75,'ప్రైవేట్ సమయాన్ని ఫీజు చెల్లించి బుక్ చేసుకోండి.'),
('i1','milavn',M,4,9,1.45,.35,'మిలావన్, మన సమాజం కోసం!'),('i2','milavn',S,6,7,1.4,.16,'మీ ఊరిలో మనవాళ్లను కలవండి,'),('i3','milavn',M,6,5,1.35,.3,'మీ పరిచయాలను పెంచుకోండి.'),('i4','milavn',S,8,6,1.35,.12,'మీ దగ్గర్లోని గ్రూపులు,'),('i5','milavn',M,8,7,1.35,.12,'యాత్రలు,'),('i6','milavn',S,4,9,1.45,.75,'సమాజ కార్యక్రమాల్లో పాల్గొనండి!'),
('l1','leaders',M,-2,0,1.25,.75,'ఇవన్నీ మన సమాజ పెద్దలు ఒకేచోట నుంచి చూసుకోవచ్చు.'),
('e1','end',M,-6,2,1.3,.5,'ఇది ఒక చిన్న పరిచయం మాత్రమే.'),('e2','end',S,0,5,1.35,.16,'మాకు కొంత సమయం ఇవ్వండి,'),('e3','end',M,-4,7,1.4,2.6,'మీకు అన్నీ చూపిస్తాము!')]
PX=os.environ.get('HTTPS_PROXY')
async def one(l,sem):
    i,_,v,r,p,*_x,t=l
    async with sem:
        for k in range(5):
            try:
                c=edge_tts.Communicate(t,v,rate=f'{r:+d}%',pitch=f'{p:+d}Hz',boundary='WordBoundary',proxy=PX);w=[];b=b''
                async for q in c.stream():
                    if q['type']=='audio':b+=q['data']
                    else:w.append([q['text'],q['offset']/1e7,q['duration']/1e7])
                open(i+'.mp3','wb').write(b);json.dump(w,open(i+'.json','w'));return
            except Exception as e:
                if k==4:raise
                await asyncio.sleep(2+k)
async def rec():
    s=asyncio.Semaphore(4);await asyncio.gather(*[one(l,s) for l in L])
if 'cached' not in sys.argv:asyncio.run(rec())
SR=24000;T=.45;track=[];at={};out=np.zeros(int(130*SR));rep=[]
for l in L:
    i,part,v,r,p,rng_,gap,t=l
    subprocess.run(['../ffmpeg','-v','error','-y','-i',i+'.mp3','-ac','1','-ar',str(SR),i+'.wav'],check=True);a,_=sf.read(i+'.wav')
    # widen the melody of the sentence around its own middle: this is what makes it sound told rather than read
    y=a.copy()
    nz=np.where(np.abs(y)>.012)[0];s0=max(0,nz[0]-int(.03*SR));e0=min(len(y),nz[-1]+int(.09*SR));y=y[s0:e0].copy();n=int(.012*SR);y[:n]*=np.linspace(0,1,n);y[-n*3:]*=np.linspace(1,0,n*3);y*=.11/np.sqrt((y[np.abs(y)>.02]**2).mean())
    W=json.load(open(i+'.json'));dur=len(y)/SR
    at.setdefault(part,T);k=int(T*SR);out[k:k+len(y)]+=y
    ws=t.split(' ');tm=[x[1]-s0/SR for x in W];
    if len(tm)!=len(ws):  # fall back to letters
        ln=[len(re.sub(r'[.,!]','',w))+1 for w in ws];tm=[dur*sum(ln[:q])/sum(ln) for q in range(len(ws))]
    track.append(dict(id=i,part=part,a=round(T,3),b=round(T+dur,3),text=t,words=[round(T+max(0,x),3) for x in tm],exact=len(W)==len(ws)));T+=dur+gap
D=round(T,2);sf.write('../voice2.wav',out[:int(D*SR)],SR);json.dump(dict(D=D,at=at,lines=track),open('../tl.json','w'),ensure_ascii=False,indent=0)
print('length',D);print({k:round(v,2) for k,v in at.items()});print('word times exact for',sum(x['exact'] for x in track),'of',len(track))
for x in track:print(x['id'],x['a'],x['b'],end=' | ')
