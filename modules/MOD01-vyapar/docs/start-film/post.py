import OpenEXR,numpy as np,sys,glob,os
from scipy.ndimage import gaussian_filter as G
from PIL import Image
def load(p):
  with OpenEXR.File(p) as f:
    ch={}
    for part in f.parts:
      for k,c in part.channels.items():ch[k]=c.pixels
  c=[k for k in ch if 'Combined' in k];z=[k for k in ch if 'Depth' in k or k.endswith('.Z') or k=='Z' or k.endswith('Depth.V')]
  a=ch[c[0]] if ch[c[0]].ndim==3 else np.stack([ch[[k for k in c if k.endswith(x)][0]] for x in'RGB'],-1)
  d=ch[z[0]];d=d[...,0] if d.ndim==3 else d
  return a[...,:3].astype(np.float32),d.astype(np.float32)
def aces(x):return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)
def grade(a,d,F):
  h,w=d.shape;s=h/780
  fog=(1-np.exp(-np.clip(d-5,0,40)*.010))*np.clip((34-d)/16,0,1);a=a*(1-fog[...,None])+np.array([.42,.24,.22])*fog[...,None]*.85
  hi=np.minimum(np.maximum(a-.85,0),12)
  bl=sum(k*np.stack([G(hi[...,i],r*s) for i in range(3)],-1) for k,r in((.12,3),(.07,11),(.05,34)))
  a=a+bl*np.array([1.05,.92,.8]);a=aces(a*1.30)**(1/2.2)
  l=a.mean(-1,keepdims=True);a=l+(a-l)*1.10;a=a+(1-l)**3*np.array([-.012,.0,.022])
  y,x=np.mgrid[0:h,0:w];v=((x/w-.5)**2*1.1+(y/h-.5)**2)*1.0;a=a*(1-.42*np.clip(v-.08,0,1)[...,None]*1.6)
  a=a+np.random.default_rng(F).normal(0,.003,(h,w,1));return (np.clip(a,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
  D=sys.argv[1];os.makedirs(D+'/png',exist_ok=True)
  for p in sorted(glob.glob(D+'/*.exr')):
    q=D+'/png/'+os.path.basename(p)[:-3]+'png'
    if not os.path.exists(q) or '-f' in sys.argv:Image.fromarray(grade(*load(p),int(os.path.basename(p)[:4]))).save(q)
