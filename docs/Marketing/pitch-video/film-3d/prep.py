# screen pictures and the colour of the strip above each one -> data.js
import json,os
from PIL import Image
V='../sh/';M='/home/user/forkhatri/marketing/mangalya-video/screens/'
S={k:V+k+'.png' for k in 'H V1 V1b V4 V5 V6 C1 C2 C4 C5b M1 M2 M3 M4 M7 L3'.split()}
S|=dict(g_home=M+'mangaly-family__home.png',g_fit=M+'kv_fit.png',g_prof=M+'profile1.png',g_msgs=M+'g_msgs.png',g_w1=M+'wd_first_meeting.png',g_w2=M+'wd_families_agreed.png',g_w3=M+'wd_wedding_fixed.png')
os.makedirs('i',exist_ok=True);B={}
for k,p in S.items():
    m=Image.open(p).convert('RGB');w=m.width;c=m.resize((13,28)).getpixel((6,0)) if k in('M1','M3') else m.getpixel((w//2,3));
    if k in('M1','M3'):c=tuple(int(x*.0) for x in c)
    m=m.resize((1170,2532),Image.LANCZOS) if w!=1170 else m; m.save(f'i/{k}.jpg',quality=94,subsampling=0);l=sum(c)/3;B[k]=['rgb(%d,%d,%d)'%c,'#fff' if l<120 else '#16161a',f'i/{k}.jpg']
I={}
for k in 'house match earn advice friends busy home'.split():
    d='lay2' if os.path.exists(f'../lay2/{k}.json') else 'lay'
    if os.path.exists(f'../{d}/{k}.json'):I[k]=dict(dir=d,p=json.load(open(f'../{d}/{k}.json')))
    else:print('missing',k)
for k in ('friends','busy','home'):I.setdefault(k,dict(I['house'],p=[dict(q) for q in I['house']['p']],src='house'))
open('data.js','w').write('const BAR='+json.dumps(B)+',INFO='+json.dumps(I))
import glob,numpy as np
os.makedirs('ob',exist_ok=True)
for f in glob.glob('../ob/*.png'):
    a=np.asarray(Image.open(f).convert('RGBA')).astype(float);dark=a[...,:3].max(2)<40;al=a[...,3]/255;al=np.where(dark&(al<.97),0,np.clip((al-.55)/.4,0,1));a[...,3]=al*255
    m=Image.fromarray(a.astype('uint8'));b=m.getbbox();m.crop(b).save('ob/'+os.path.basename(f)) if b else None
a=np.asarray(Image.open('ob/odiya.png')).astype(float).copy();h=int(a.shape[0]*.60);t=a[:h];g=t[...,1];b=t[...,2];fl=(t[...,0]>235)&(b>95)&(g>120);k=np.clip((g-178)/45,0,1)[...,None]
yy=np.linspace(0,1,h)[:,None,None];col=(1-k)*(np.array([255,120,20])*(1-yy*.9)+np.array([255,190,60])*yy*.9)+k*np.array([255,244,190]);t[...,:3]=np.where(fl[...,None],col,t[...,:3]);a[:h]=t;Image.fromarray(a.astype('uint8')).save('ob/odiya.png')
