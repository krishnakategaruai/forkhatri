import numpy as np, soundfile as sf
from scipy.signal import stft, istft
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
SR=24000; x,_=sf.read('old24.wav'); b,_=sf.read('bed.wav'); N=len(x)
kw=dict(fs=SR,nperseg=2048,noverlap=2048-256)
S=lambda y:stft(y,**kw)[2]
def back(Z): return istft(Z,**kw)[1][:N]
fr=256/SR
def fit(X,B,sec):
    s=sec/fr; num=gaussian_filter1d((X*np.conj(B)).real,s,axis=1)+1j*gaussian_filter1d((X*np.conj(B)).imag,s,axis=1); den=gaussian_filter1d(np.abs(B)**2,s,axis=1)
    H=num/(den+1e-12+den.mean()*1e-4)
    # one wide-band real gain per time from the strongest bins, plus gentle per-bin
    return H
X=S(x); v=None
for it in range(4):
    if it==0: duck=np.ones(N)
    else:
        q=v/np.abs(v).max()*.9; env=np.convolve(np.abs(q[::240]),np.ones(25)/25,'same'); d=1-.45*np.clip(env/.08,0,1); duck=np.interp(np.arange(N),np.arange(len(d))*240,d)
    B=S(b*duck)
    # broadband gain g(t), robust: weights by bed power, ignoring bins where the mix is far louder than the bed
    P=np.abs(B)**2; W=P/(np.abs(X)**2+P*1+1e-10); 
    s=.5/fr; g=gaussian_filter1d((W*(X*np.conj(B)).real).sum(0),s)/(gaussian_filter1d((W*P).sum(0),s)+1e-12)
    R=X-B*g; v=back(R[:, :]); print(it,'gain median %.3f'%np.median(g), 'residual/orig %.3f'%(np.sum(v**2)/np.sum(x**2)))
# leftover: mask where the bed's own prediction still explains the residual
Bp=np.abs(B*g); Rm=np.abs(R); M=np.clip((Rm-0.35*Bp)/(Rm+1e-9),0.0,1); M=uniform_filter1d(M,3,axis=1); v2=back(R*M)
# the end chord starts on its own clock: find its exact place, then take it away too
sf.write('v3.wav',v2/np.abs(v2).max()*.9,SR)
sf.write('v1.wav',v/np.abs(v).max()*.9,SR); sf.write('v2.wav',v2/np.abs(v2).max()*.9,SR)
e=lambda y:20*np.log10(np.sqrt(np.convolve(y**2,np.ones(2400)/2400,'same'))[::1200]+1e-9)
