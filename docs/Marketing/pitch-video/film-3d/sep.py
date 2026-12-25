import numpy as np, soundfile as sf
from scipy.signal import stft, istft, correlate
SR=24000; x,_=sf.read('old24.wav',dtype='float32'); N=len(x)
at={'samaj':15.15,'mangalya':23.7,'vyapar':36.83,'counsel':49.7,'milavn':58.53,'leaders':70.4,'end':73.98,'open':.4,'busy':13.08}
D=80.99
def bedf(at,D):
    bed=np.zeros(N+SR*6,np.float32)
    def add(b,s,y):
        i=int(s*SR); y=y[:max(0,N-i)]; b[i:i+len(y)]+=y
    T=lambda d:np.arange(int(d*SR))/SR
    def pluck(f,d=2.0):
        t=T(d); return sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(1.4+h*1.2))/h for h in range(1,6))*np.minimum(1,t/.004)
    def pad(f,d):
        t=T(d); return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*1.004*t))*np.minimum(1,t/.9)*np.minimum(1,(d-t)/.9)
    t=T(.35); low=np.sin(2*np.pi*(58*t+2*(1-np.exp(-t/.05))))*np.exp(-t/.12)
    sc=[261.63,293.66,329.63,392.0,440.0,523.25]; beat=60/84
    b,k=0.,0
    while b<at['busy']-.2: add(bed,b,.07*pluck(sc[[0,2,3,4,3,2,1,2][k%8]])); b+=beat;k+=1
    add(bed,0,.03*pad(130.81,at['busy'])); add(bed,at['busy']-.1,.05*pad(110.,at['samaj']-at['busy']+.6))
    f0=at['samaj']+1.9
    for f in (261.63,329.63,392.,523.25): add(bed,f0,.06*pluck(f,3))
    b,k=f0,0; mel=[5,4,3,2,3,4,3,1,2,3,4,5,4,3,2,0]
    while b<D-.6:
        if k%4 in(0,3): add(bed,b,.18*low)
        add(bed,b,(.055 if k%2==0 else .03)*pluck(sc[mel[k%16]],1.4)); b+=beat/2;k+=1
    add(bed,f0,.025*pad(130.81,D-f0))
    for f in (130.81,261.63,329.63,392.,523.25): add(bed,at['end']+1.9,.05*pluck(f,4))
    return bed[:N]
# refine the start of the music from 'samaj' by correlation in a window
best=None
for d in np.arange(-.12,.121,.01):
    a=dict(at); a['samaj']+=d; b=bedf(a,D); s=slice(18*SR,60*SR)
    c=correlate(x[s],b[s],'full',method='fft'); m=len(b[s])-1; w=c[m-600:m+600]; j=np.argmax(np.abs(w)); r=w[j]/np.linalg.norm(x[s])/np.linalg.norm(b[s])
    if best is None or abs(r)>abs(best[0]): best=(r,d,j-600)
print('samaj fit corr',best)
at['samaj']+=best[1]
be=None
for d in np.arange(-.25,.2501,.0005):
    a=int((at['end']+1.9+d)*SR);t=np.arange(int(1.2*SR))/SR;r=sum(sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(1.4+h*1.2))/h for h in range(1,6)) for f in(130.81,261.63,329.63,392.,523.25));z=x[a:a+len(r)];c=float(z@r/np.linalg.norm(z)/np.linalg.norm(r));be=max(be,(c,d)) if be else (c,d)
print('end chord',be);at['end']+=be[1]
np.save('at.npy',at,allow_pickle=True)
b=bedf(at,D); c=correlate(x[:12*SR],b[:12*SR],'full',method='fft'); m=12*SR-1; w=c[m-600:m+600]; print('open lag',np.argmax(np.abs(w))-600, np.abs(w).max()/np.linalg.norm(x[:12*SR])/np.linalg.norm(b[:12*SR]))
sf.write('bed.wav',b,SR)
# quiet voice places: level of old mix
e=np.sqrt(np.convolve(x**2,np.ones(1200)/1200,'same'))[::1200]; print('frames of 50ms, quietest dB',np.round(20*np.log10(np.sort(e)[:10]+1e-9),1))
