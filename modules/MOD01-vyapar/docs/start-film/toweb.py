from PIL import Image
import glob,os,numpy as np
def soft(f):
  # the shadow fades out before the edge of the picture; the object itself is left alone
  a=np.asarray(Image.open(f)).astype(float).copy();h,w=a.shape[:2];y,x=np.mgrid[:h,:w]
  s=lambda d,n:np.clip(d/n,0,1)**2*(3-2*np.clip(d/n,0,1))
  k=s(np.minimum(x,w-1-x),w*.16)*s(np.minimum(y,h-1-y),h*.12);sh=np.clip((.93-a[...,3]/255)/.1,0,1)
  a[...,3]*=1-sh+sh*k*.8;return Image.fromarray(a.round().astype('uint8'))
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../vyapar-web/public/art/');t=0
for f in glob.glob('th/*.png'):
  o=W+os.path.basename(f)[:-4]+'.webp';soft(f).save(o,quality=84,alpha_quality=88,method=6);t+=os.path.getsize(o)
for b in('morning','day','evening','night'):
  o=W+'street-%s.webp'%b;Image.open('bn/%s/png/0002.png'%b).convert('RGB').save(o,quality=84,method=6);print(b,os.path.getsize(o)//1024);
print('objects',t//1024,'KB',len(glob.glob('th/*.png')))
