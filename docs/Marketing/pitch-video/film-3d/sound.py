# Voice (separated from the old film) + a new stereo score. python sound.py -> final.wav
import numpy as np, soundfile as sf, os
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
SR=48000; D=81.0; N=int(D*SR); rng=np.random.default_rng(4); T=lambda d:np.arange(int(d*SR))/SR
flt=lambda x,f,t,o=2:sosfiltfilt(butter(o,f,t,fs=SR,output='sos'),x,axis=0)
db=lambda d:10**(d/20)
# ---- voice
v,_=sf.read('v3.wav'); v=resample_poly(v,2,1)[:N]; v=np.pad(v,(0,N-len(v)))
gate=np.zeros(N)
SPEECH=[(.40,2.60),(3.38,6.45),(7.25,12.58),(13.05,14.98),(15.12,17.34),(18.06,23.15),(23.66,25.2),(25.84,27.96),(28.70,35.68),(36.80,38.58),(39.25,43.88),(44.58,48.88),(49.66,51.38),(52.08,56.75),(58.50,60.36),(61.05,64.38),(65.08,69.2),(70.36,73.42),(73.96,75.66),(76.36,79.2)]
for a,b in SPEECH: gate[int(a*SR):int(b*SR)]=1
k=np.hanning(int(.05*SR)); gate=np.convolve(gate,k/k.sum(),'same'); v*=gate
v=flt(v,75,'high'); 
def bell(x,f,g,q):
    A=10**(g/40);w=2*np.pi*f/SR;al=np.sin(w)/(2*q);b=[1+al*A,-2*np.cos(w),1-al*A];a=[1+al/A,-2*np.cos(w),1-al/A]
    return sosfilt(np.array([[b[0]/a[0],b[1]/a[0],b[2]/a[0],1,a[1]/a[0],a[2]/a[0]]]),x)
v=bell(v,150,1.5,.8);v=bell(v,320,-2.2,1.0);v=bell(v,3200,2.6,.8);
ex=flt(v,3500,'high'); ex=np.tanh(ex*6)/6; v=v+.05*flt(ex,6000,'high')          # a little air
s=flt(v,(5500,9500),'band'); e=np.sqrt(np.convolve(s**2,np.ones(480)/480,'same')); th=np.percentile(e[gate>.5],93); v-=s*np.clip(1-th/(e+1e-9),0,.6)   # soften sharp s
e=np.sqrt(np.convolve(v**2,np.ones(1440)/1440,'same')); ref=np.percentile(e[gate>.9],70); g=np.minimum(1.5,(np.maximum(e,ref*.12)/ref)**-.38); g=np.convolve(g,np.ones(1920)/1920,'same'); v*=g
# de-ess last, once the level is even: hold the hiss band under a ceiling set by the vowels
hs=flt(v,4800,'high'); eh=np.sqrt(np.convolve(hs**2,np.ones(240)/240,'same')); body=np.percentile(np.sqrt(np.convolve(v**2,np.ones(1440)/1440,'same'))[gate>.9],75); cap=body*.30; gg=np.minimum(1,cap/(eh+1e-9)); gg=np.convolve(gg,np.hanning(480)/np.hanning(480).sum(),'same'); v=v-hs*(1-gg)
v*=db(-3)/np.abs(v).max()
# ---- instruments
C=130.8128; hz=lambda n:C*2**(n/12)
def add(b,s,x,g=1,pan=0,send=.25):
    i=int(s*SR)
    if i>=N: return
    x=x[:N-i]*g; l=np.cos((pan+1)*np.pi/4);r=np.sin((pan+1)*np.pi/4); b[i:i+len(x),0]+=x*l; b[i:i+len(x),1]+=x*r; wet[i:i+len(x),0]+=x*l*send; wet[i:i+len(x),1]+=x*r*send
def pluck(f,d=2.6,bright=.5,seed=0):           # plucked string, veena-like
    n=int(SR/f); r=np.random.default_rng(int(f*10)+seed); ex=r.uniform(-1,1,n); ex=np.convolve(ex,np.ones(3)/3,'same'); L=int(d*SR); 
    # additive string: fast and clean
    t=T(d); y=np.zeros(L)
    for h in range(1,16):
        if f*h>12000: break
        y+=np.sin(2*np.pi*f*h*np.sqrt(1+.00012*h*h)*t+r.uniform(0,6.28))*np.exp(-t*(1.0+h*(1.35-bright)*.9))*(np.sin(np.pi*h*.19)/h**(1.05))
    y+=.05*flt(r.normal(0,1,L),2500,'low')*np.exp(-t*90)
    return y*np.minimum(1,t/.0025)
def flute(f,d,vib=1):
    t=T(d); env=np.minimum(1,t/.16)*np.minimum(1,np.maximum(0,d-t)/.3); vb=np.clip((t-.35)/.5,0,1)*.0055*vib*np.sin(2*np.pi*5.1*t); ph=2*np.pi*np.cumsum(f*(1+vb-.012*np.exp(-t*18)))/SR
    y=np.sin(ph)+.28*np.sin(2*ph)+.10*np.sin(3*ph)+.03*np.sin(4*ph); br=flt(rng.normal(0,1,len(t)),(f*1.5,min(9000,f*6)),'band')*.10
    return (y+br)*env*(1+.06*np.sin(2*np.pi*5.1*t))
def pad(ns,d,a=1.4):
    t=T(d);y=np.zeros((len(t),2))
    for n in ns:
        for j,dt in enumerate((-.004,.0,.0045)):
            f=hz(n)*(1+dt); w=sum(np.sin(2*np.pi*f*h*t+rng.uniform(0,6))/h**1.7 for h in range(1,7)); y[:,j%2]+=w*(.7 if j==1 else 1)
            if j==1:y[:,0]+=w*.7
    return y*(np.minimum(1,t/a)*np.minimum(1,np.maximum(0,d-t)/a))[:,None]
def drum(kind):
    if kind=='dha': t=T(.55); return np.sin(2*np.pi*(74*t+1.6*(1-np.exp(-t/.045))))*np.exp(-t/.17)+.25*np.sin(2*np.pi*310*t)*np.exp(-t/.05)
    if kind=='na': t=T(.3); return (np.sin(2*np.pi*392*t)+.5*np.sin(2*np.pi*784*t))*np.exp(-t/.06)*.5+.15*flt(rng.normal(0,1,len(t)),3000,'high')*np.exp(-t/.012)
    if kind=='shk': t=T(.09); return flt(rng.normal(0,1,len(t)),6000,'high')*np.exp(-((t-.02)/.018)**2)*.5
def whoosh(d=.9):
    t=T(d);n=rng.normal(0,1,len(t));lo,hi=flt(n,(250,900),'band'),flt(n,(1200,5000),'band');w=np.clip(t/d,0,1);return (lo*(1-w)+hi*w*.7)*np.sin(np.pi*w)**2.2
def pop(f=880): t=T(.35);return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.01*t))*np.exp(-t/.07)*np.minimum(1,t/.003)
def bell_(f,d=3.2): t=T(d);return sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m,a,k in((1,1,1.1),(2.01,.5,1.8),(2.99,.28,2.8),(4.2,.14,4.5)))
wet=np.zeros((N,2));mus=np.zeros((N,2));fx=np.zeros((N,2)); beat=60/84
def pd(s,ns,d,g):
    y=pad(ns,d)*g;i=int(s*SR);y=y[:max(0,N-i)];mus[i:i+len(y)]+=y;wet[i:i+len(y)]+=y*.35
# drone under everything, thinner while everyone is busy
for a,b,g in((0,13.2,.011),(15.2,81,.011)):
    s=a
    while s<b-1:
        for j,n in enumerate((7-12,0,0,-12)): add(mus,s+j*.62,pluck(hz(n),3.2,.75,j),g*1.5,[-.5,.2,.5,0][j],.5)
        s+=2.5
# part 1: the elder brother. A flute over soft chords
for s,ns in((0,(0,4,7)),(3.2,(-3,0,4)),(6.6,(5-12,0,5)),(9.8,(-5,2,7))): pd(s,[n for n in ns],3.9,.016)
for s,n,d in((.1,19,.8),(.85,21,.5),(1.3,24,1.6),(3.0,21,.7),(3.65,19,.6),(4.2,16,1.7),(6.2,17,.6),(6.75,19,.6),(7.3,21,1.7),(9.2,19,.6),(9.75,16,.5),(10.2,14,.6),(10.8,16,.5),(11.25,12,1.9)): add(mus,s,flute(hz(n+12),d),.028,-.15,.6)
b=0
for i in range(int(12.6/beat*2)):
    if i%8 in(0,3,6): add(mus,i*beat/2,pluck(hz([0,7,12,16,19,16][i%6]+12),2),.045,.3*(-1)**i,.4)
# part 2: everyone is busy. Low, thin, a clock
pd(12.7,(-3,0,3),2.9,.017)
for i in range(6): t=T(.05);add(fx,12.9+i*.36,np.sin(2*np.pi*(2300 if i%2 else 1900)*t)*np.exp(-t/.006),.05,.5,.3)
# part 3: ForKhatri opens
add(fx,14.75,whoosh(1.0),.10,0,.5)
for j,n in enumerate((0,4,7,12,16)): add(mus,15.5+j*.05,bell_(hz(n+24)),.022,(-.6+.3*j),.7)
t0=15.5; chords=[(0,4,7),(-3,0,4),(5-12,0,5),(-5,2,7)]; bar=beat*4
mel=[24,19,21,16, 21,24,21,19, 17,21,24,26, 23,26,19,None]; i=0; s=t0
while s<77.2:
    q=int((s-t0)/bar+1e-6); ch=chords[q%4]; step=i%8; lift=1 if s>23.4 else .75
    if step==0: pd(s,ch,bar+.9,.0125); add(mus,s,np.sin(2*np.pi*hz(ch[0]-12)*T(bar*.9))*np.exp(-T(bar*.9)*.9)*np.minimum(1,T(bar*.9)/.02),.07,0,.05)
    arp=[ch[0],ch[2],ch[1]+12,ch[2],ch[0]+12,ch[2],ch[1]+12,ch[2]+12][step]; add(mus,s,pluck(hz(arp+12),1.7,.45,i%5),.040*lift,.45*np.sin(i*1.3),.35)
    m=mel[(i//2)%16] if i%2==0 else None
    if m is not None and q%2==0: add(mus,s,pluck(hz(m+12),2.4,.8,i%3),.032,.1,.5)
    if s>23.4 and s<73.5:
        if step in(0,5): add(mus,s,drum('dha'),.115,-.05,.12)
        if step in(2,6,7): add(mus,s,drum('na'),.026,.25,.25)
        add(mus,s,drum('shk'),.020,-.35,.1); add(mus,s+beat/4,drum('shk'),.010,.35,.1)
    i+=1; s=t0+i*beat/2
# answers on the flute in the gaps between the apps
for s,ns in((35.7,(24,26)),(48.95,(21,24)),(56.9,(19,21,24)),(69.3,(24,21,24)),(73.3,(19,24))):
    for j,n in enumerate(ns): add(mus,s+j*.36,flute(hz(n+12),.62 if j<len(ns)-1 else 1.1),.026,-.2,.7)
# ending
for j,n in enumerate((0,7,12,16,19,24)): add(mus,79.0+j*.07,pluck(hz(n),2.4,.7),.075,-.5+.2*j,.6)
for j,n in enumerate((12,19,24)): add(mus,79.1+j*.06,bell_(hz(n+12),2.4),.026,.4-.3*j,.7)
import json; EV=json.load(open('events.json'))
for s in EV['wipe']: add(fx,s-.35,whoosh(.85),.085,0,.4)
for j,s in enumerate(EV['lift']): add(fx,s,pop([784,880,988,1047][j%4]),.022,.25*(-1)**j,.5)
for s in EV['tap']: t=T(.06);add(fx,s,np.sin(2*np.pi*620*t)*np.exp(-t/.010),.09,0,.2)
# room: a warm hall for the music
t=T(2.4); ir=np.stack([rng.normal(0,1,len(t)) for _ in range(2)],1)*np.exp(-t/.55)[:,None]*np.minimum(1,t/.012)[:,None]; ir=flt(flt(ir,5200,'low'),220,'high'); ir/=np.sqrt((ir**2).sum(0))
rv=np.stack([fftconvolve(wet[:,c],ir[:,c])[:N] for c in(0,1)],1)
music=mus+rv*.9; music=flt(music,38,'high')
# the music steps back while someone speaks
env=np.sqrt(np.convolve(v**2,np.ones(4800)/4800,'same')); d=np.clip(env/(np.percentile(env[gate>.9],40)),0,1); a=np.exp(-1/(.22*SR/64)); q=d[::64].copy()
for i in range(1,len(q)): q[i]=max(q[i],a*q[i-1])
q=np.convolve(q,np.ones(75)/75,'same'); d=np.interp(np.arange(N),np.arange(len(q))*64,q)
rm=np.sqrt((music[int(24*SR):int(72*SR)]**2).mean()); rv_=np.sqrt((v[gate>.9]**2).mean()); music*=rv_/rm*db(-10.5); fx*=rv_/rm*db(-8.5)
mid=bell(music[:,0]+music[:,1],2200,-3.5,.6)/2; side=(music[:,0]-music[:,1])/2; music=np.stack([mid+side*1.2,mid-side*1.2],1)
rs=T(.35); vir=rng.normal(0,1,(len(rs),2))*np.exp(-rs/.07)[:,None]; vir=flt(vir,(300,6000),'band'); vir/=np.sqrt((vir**2).sum(0)); vr=np.stack([fftconvolve(v,vir[:,c])[:N] for c in(0,1)],1)*.055
mix=v[:,None]*.98+vr+music*db(3.2)*(1-.62*d)[:,None]+fx*(1-.4*d)[:,None]
f=np.ones(N); f[-int(.7*SR):]=np.linspace(1,0,int(.7*SR))**1.3; f[:int(.05*SR)]=np.linspace(0,1,int(.05*SR)); mix*=f[:,None]
mix=np.tanh(mix/np.abs(mix).max()*.95)/np.tanh(.95)*.89
sf.write('mix.wav',mix,SR,subtype='PCM_24'); sf.write('voice_clean.wav',v,SR); sf.write('music_only.wav',(music+fx)/np.abs(music+fx).max()*.8,SR)
seg=lambda x,m:20*np.log10(np.sqrt((x[m]**2).mean())+1e-9); m=gate>.9; print('voice over music while speaking: %.1f dB'%(seg(v,m)-seg((music*db(3.2)*(1-.62*d)[:,None]).mean(1),m)))
