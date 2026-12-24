import bpy,sys,math,random,os,json
from mathutils import Vector as V,Matrix,Quaternion as Q,Euler
A=dict(a.split('=') for a in sys.argv[1:] if '=' in a)
W,H=int(A.get('w',360)),int(A.get('h',780));SPP=int(A.get('spp',24));OUT=A.get('out','out');FR=A.get("frames","2");WIDE=W>H
FPS=24;T=5.0;NF=int(T*FPS)
D=os.environ['FILM_DIR']+'/';R=os.environ['ROCKETBOX']+'/Assets/'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;C=sc.collection;rnd=random.Random(7)
sc.render.fps=FPS
# ------------------------------------------------ materials
def mat(n,col=(.5,.5,.5),rough=.6,metal=0,emit=None,es=0,noise=0,ns=6,bump=0,img=None,wear=0,sheen=0,coat=0):
  m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;b=N['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
  c=(*col,1);src=None;b.inputs['Base Color'].default_value=c
  if sheen:b.inputs['Sheen Weight'].default_value=sheen
  if coat:b.inputs['Coat Weight'].default_value=coat
  if img:
    i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(img,check_existing=True);src=i.outputs[0];L.new(src,b.inputs['Base Color'])
  if noise or bump:
    co=N.new('ShaderNodeTexCoord');z=N.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=ns;z.inputs['Detail'].default_value=8;z.inputs['Roughness'].default_value=.68;L.new(co.outputs['Object'],z.inputs['Vector'])
    if noise:
      r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.33;r.color_ramp.elements[1].position=.68
      r.color_ramp.elements[0].color=(*[v*(1-noise) for v in col],1);r.color_ramp.elements[1].color=(*[min(1,v*(1+noise*.5)) for v in col],1)
      L.new(z.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
      u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.02;L.new(z.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal'])
  if emit:
    b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    if img:L.new(src,b.inputs['Emission Color'])
  return m
def hexc(h):
  h=h.lstrip('#');return tuple((int(h[i:i+2],16)/255)**2.2 for i in(0,2,4))
PL=[mat('pl%d'%i,hexc(c),.85,noise=.5,ns=1.6,bump=.35) for i,c in enumerate(['#c98f5c','#5f8f8c','#c9a45a','#b0584a','#7f9a74','#b7a48c','#8a6f9a','#cf8a6a'])]
wood=mat('wood',hexc('#5a341c'),.55,noise=.5,ns=9,bump=.3);dark=mat('dark',hexc('#1c1713'),.7,noise=.4);conc=mat('conc',hexc('#81776a'),.9,noise=.4,ns=3,bump=.5)
steel=mat('steel',(.6,.6,.62),.28,1);brass=mat('brass',hexc('#d79a3a'),.2,1);copper=mat('copper',hexc('#c46a3c'),.22,1);wire=mat('wire',(.01,.01,.01),.6);tin=mat('tin',hexc('#6e6a66'),.45,.8,noise=.5,ns=4,bump=.2)
teal=mat('teal',hexc('#1f6b66'),.5,noise=.4,ns=5);white=mat('white',hexc('#e9dfcc'),.8)
CL=[mat('cl%d'%i,hexc(c),.8,sheen=.4) for i,c in enumerate(['#b3202a','#e0a21a','#1f7a4a','#2b4aa8','#d8602a','#8a2a7a','#efe3c8','#17807c'])]
BX=[mat('bx%d'%i,hexc(c),.45) for i,c in enumerate(['#d23a2a','#f2b632','#2c8a4c','#2f59c4','#f0e6d2','#e2762a','#7a2f8a','#5cb0b8'])]
FRU=[mat('fr%d'%i,hexc(c),.38,noise=.25,ns=5,coat=.2) for i,c in enumerate(['#e8871e','#c8281e','#6fa53a','#e8c02a','#7a1f3a'])]
mari=mat('mari',hexc('#f29a12'),.85,noise=.35,ns=30);marir=mat('marir',hexc('#c93a14'),.85,noise=.35,ns=30);leaf=mat('leaf',hexc('#2f6a2c'),.6,noise=.4)
bulbm=mat('bulb',(1,.7,.35),.4,emit=(1,.62,.25),es=26)
# ------------------------------------------------ mesh kit
def obj(n,me,m=None,loc=(0,0,0),rot=(0,0,0),sc_=(1,1,1),par=None):
  o=bpy.data.objects.new(n,me);C.objects.link(o);o.location=loc;o.rotation_euler=rot;o.scale=sc_
  if m:
    if not me.materials:me.materials.append(m)
    elif me.materials[0]!=m:o.material_slots[0].link='OBJECT';o.material_slots[0].material=m
  if par:o.parent=par
  return o
import bmesh
def prim(f):
  bm=bmesh.new();f(bm);me=bpy.data.meshes.new('p');bm.to_mesh(me);bm.free();me.materials.append(dark);return me
def smooth(me):
  for p in me.polygons:p.use_smooth=True
  return me
CUBE=prim(lambda b:(bmesh.ops.create_cube(b,size=1),bmesh.ops.bevel(b,geom=b.edges[:],offset=.012,segments=2,affect='EDGES')))
BALL=smooth(prim(lambda b:bmesh.ops.create_uvsphere(b,u_segments=16,v_segments=10,radius=.5)))
ICO=smooth(prim(lambda b:bmesh.ops.create_icosphere(b,subdivisions=2,radius=.5)))
CYL=smooth(prim(lambda b:bmesh.ops.create_cone(b,cap_ends=True,segments=20,radius1=.5,radius2=.5,depth=1)))
def box(p,s,m,rot=(0,0,0),par=None):return obj('b',CUBE,m,p,rot,s,par)
def cyl(p,r,h,m,rot=(0,0,0)):return obj('c',CYL,m,p,rot,(r*2,r*2,h))
def ball(p,r,m):return obj('s',BALL,m,p,(rnd.random()*6,rnd.random()*6,0),(r*2,)*3)
def mesh(vs,fs,m,sm=False,uv=None,thick=0):
  me=bpy.data.meshes.new('m');me.from_pydata(vs,[],fs);me.materials.append(m)
  if uv:
    l=me.uv_layers.new()
    for p in me.polygons:
      for li in p.loop_indices:l.data[li].uv=uv[me.loops[li].vertex_index]
  if sm:smooth(me)
  o=obj('m',me)
  if thick:k=o.modifiers.new('t','SOLIDIFY');k.thickness=thick
  return o
def lathe(prof,m,p,s=1,n=28):
  vs=[(r*math.cos(a*2*math.pi/n)*s,r*math.sin(a*2*math.pi/n)*s,z*s) for r,z in prof for a in range(n)]
  fs=[(i*n+a,i*n+(a+1)%n,(i+1)*n+(a+1)%n,(i+1)*n+a) for i in range(len(prof)-1) for a in range(n)]
  o=mesh(vs,fs,m,True);o.location=p;return o
def tube(pts,r,m):
  cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=1;s=cu.splines.new('POLY');s.points.add(len(pts)-1)
  for q,p in zip(s.points,pts):q.co=(*p,1)
  cu.materials.append(m);o=bpy.data.objects.new('t',cu);C.objects.link(o);return o
def cat(a,b,sag,n=24):
  a,b=V(a),V(b);return [a.lerp(b,i/n)-V((0,0,sag*4*(i/n)*(1-i/n))) for i in range(n+1)]
def quad(c,u,v,m):  # centre, half-u, half-v vectors
  c,u,v=V(c),V(u),V(v);return mesh([c-u-v,c+u-v,c+u+v,c-u+v],[(0,1,2,3)],m,uv=[(0,0),(1,0),(1,1),(0,1)])
def light(p,e,col=(1,.62,.3),size=.06,on=None,typ='POINT',rot=(0,0,0),sy=None):
  l=bpy.data.lights.new('l',typ);l.color=col;l.energy=e
  if typ=='AREA':l.shape='RECTANGLE';l.size=size;l.size_y=sy or size
  else:l.shadow_soft_size=size
  o=bpy.data.objects.new('l',l);C.objects.link(o);o.location=p;o.rotation_euler=rot
  if on is not None:ramp(l,'energy',e,on)
  return o
def ramp(t,prop,val,on,lo=.05):
  # a tube light catching: flick, off, on
  for dt,k in((-.05,lo),(0,.55),(.05,.15),(.12,.8),(.17,.45),(.26,1)):
    setattr(t,prop,val*k);t.keyframe_insert(prop,frame=(on+dt)*FPS)
# ------------------------------------------------ ground: worn stone, still wet
LW=1.85
def ground():
  m=bpy.data.materials.new('g');m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;b=N['Principled BSDF']
  co=N.new('ShaderNodeTexCoord');br=N.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=1.0;br.inputs['Brick Width'].default_value=.62;br.inputs['Row Height'].default_value=.36;br.inputs['Mortar Size'].default_value=.012;br.inputs['Mortar Smooth'].default_value=.4
  br.inputs['Color1'].default_value=(*hexc('#6d6258'),1);br.inputs['Color2'].default_value=(*hexc('#4b443f'),1);br.inputs['Mortar'].default_value=(*hexc('#1e1a18'),1);L.new(co.outputs['Object'],br.inputs['Vector'])
  n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.75;n.inputs['Detail'].default_value=5;L.new(co.outputs['Object'],n.inputs['Vector'])
  r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.44;r.inputs[2].default_value=.58;L.new(n.outputs[0],r.inputs[0])
  rr=N.new('ShaderNodeMapRange');rr.inputs[3].default_value=.42;rr.inputs[4].default_value=.05;L.new(r.outputs[0],rr.inputs[0]);L.new(rr.outputs[0],b.inputs['Roughness'])
  mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[7].default_value=(.42,.42,.45,1);L.new(r.outputs[0],mx.inputs[0]);L.new(br.outputs[0],mx.inputs[6]);L.new(mx.outputs[2],b.inputs['Base Color'])
  f=N.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=26;f.inputs['Detail'].default_value=6;L.new(co.outputs['Object'],f.inputs['Vector'])
  ad=N.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.25;L.new(f.outputs[0],ad.inputs[0])
  iv=N.new('ShaderNodeMath');iv.operation='MULTIPLY';iv.inputs[1].default_value=-1;L.new(br.outputs['Fac'],iv.inputs[0]);L.new(iv.outputs[0],ad.inputs[2])
  bu=N.new('ShaderNodeBump');bu.inputs['Distance'].default_value=.012;sb=N.new('ShaderNodeMapRange');sb.inputs[3].default_value=.7;sb.inputs[4].default_value=.05;L.new(r.outputs[0],sb.inputs[0]);L.new(sb.outputs[0],bu.inputs['Strength']);L.new(ad.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal'])
  quad((0,8,0),(6,0,0),(0,18,0),m)
ground()
# ------------------------------------------------ one shop. s = -1 left, +1 right; local x runs along the lane
SW=3.0;SHOPH=2.75
def shop(s,y,kind,pl,on,awn):
  X=lambda d:s*(LW+d)          # d = depth into the shop
  y0,y1=y,y+SW;yc=y+SW/2;w=PL[pl]
  box((X(1.7),y0,SHOPH/2),(3.2,.14,SHOPH),w);box((X(3.1),yc,SHOPH/2),(.1,SW,SHOPH),PL[(pl+3)%8]);box((X(1.6),yc,SHOPH+.12),(3.3,SW,.24),conc)
  box((X(1.55),yc,.09),(3.1,SW-.02,.18),conc)                              # plinth
  # storeys above
  h2=3.0;box((X(1.65),yc,SHOPH+.24+h2/2),(3.1,SW-.03,h2),w)
  box((X(.02),yc,SHOPH+.24+h2),(.35,SW,.14),conc)
  for k in(-.72,.72):
    lit=rnd.random()<.45
    wm=mat('win',(.02,.03,.04),.15,emit=(1,.55,.22) if lit else None,es=2.2 if lit else 0)
    zc=SHOPH+1.75;box((X(.09),yc+k,zc),(.05,.72,1.15),wm)
    for q in(-1,1):box((X(-.02),yc+k+q*.56,zc),(.05,.36,1.2),teal if (pl+y)%2<1 else wood,(0,0,s*q*.35))
    box((X(-.06),yc+k,zc+.66),(.34,1.0,.06),conc)
    for g in range(6):cyl((X(.03),yc+k-.3+g*.12,zc),.008,1.12,wire)
  if (pl)%3==0:  # balcony
    box((X(-.35),yc,SHOPH+.5),(.75,SW*.86,.08),conc)
    for g in range(15):cyl((X(-.7),yc-SW*.42+g*SW*.06,SHOPH+.9),.012,.75,wire)
    box((X(-.7),yc,SHOPH+1.28),(.05,SW*.86,.05),wood)
    for g in range(3):
      o=quad((X(-.74),yc-.8+g*.75,SHOPH+.98),(0,.27,0),(0,0,.33),CLOTH[(g+pl)%6])
  elif pl%3==1: # AC box and pipe
    box((X(-.22),yc+.0,SHOPH+1.15),(.36,.7,.5),white);cyl((X(-.41),yc,SHOPH+1.15),.19,.02,dark,(0,math.pi/2,0));cyl((X(-.05),y1-.12,SHOPH+1.7),.045,3,tin)
  # sign on the front, and one that hangs over the lane to face people
  sm=mat('sg'+kind,(1,1,1),.5,img=D+'tex/sign_%s.png'%kind,emit=(1,1,1),es=.55)
  c=V((X(-.12),yc,SHOPH+.30));u=V((0,-s*SW*.47,0));v=V((-s*.10,0,.36));q=quad(c,u,v,sm)
  box((X(-.05),yc,SHOPH+.30),(.08,SW*.95,.74),wood,(0,s*-.0,0))
  hz=SHOPH+.62+.25*(pl%2);pr=.60
  quad((X(-.2-pr),y0+.22,hz),(pr,0,0),(0,0,pr*.257*1.25),sm);box((X(-.2-pr),y0+.255,hz),(pr*2.06,.05,pr*.7),dark)
  tube([(X(0),y0+.25,hz+.24),(X(-1.2),y0+.25,hz+.24)],.014,wire)
  # awning
  n=14;vs=[];fs=[];rm=[];zt=SHOPH+.0
  if awn=='tin':
    nn=60
    for i in range(nn+1):
      yy=y0+.05+(SW-.1)*i/nn;w_=.018*math.sin(i*1.35)
      vs+= [(X(0),yy,zt+w_),(X(-.95),yy,zt-.34+w_)]
    mesh(vs,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(nn)],tin,True,thick=.01)
  else:
    cs=[CL[awn[0]],CL[awn[1]]];ns=12
    for st in range(ns):
      a0=y0+.06+(SW-.12)*st/ns;a1=y0+.06+(SW-.12)*(st+1)/ns;vs=[];uv=[]
      for i in range(9):
        f=i/8;d=-f*.98;z=zt-.40*f-.10*math.sin(f*math.pi)
        vs+=[(X(d),a0,z),(X(d),a1,z)]
      e=len(vs)
      for k in range(7):
        g=k/6;vs.append((X(-.98),a0+(a1-a0)*g,zt-.40-.10-.09*math.sin(g*math.pi)))
      f_=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(8)]+[tuple([16,17]+list(range(e+6,e-1,-1)))]
      mesh(vs,f_,cs[st%2],False,thick=.008)
    for yy in(y0+.1,y1-.1):tube([(X(0),yy,zt-.75),(X(-.98),yy,zt-.41)],.013,wire)
  # light inside, coming on as the walker reaches it
  col=(1,.60,.27) if kind not in('mobile','hardware','studio') else (.80,.92,1)
  light((X(1.2),yc,SHOPH-.12),(70 if kind=='studio' else 150),col,1.1,on,'AREA',(0,0,0),2.0)
  bm=mat('b_'+kind+str(y),(1,.8,.5),.4,emit=col,es=22);ramp(bm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',22,on)
  for k in(-.75,.75):
    tube([(X(.25),yc+k,SHOPH),(X(.25),yc+k,SHOPH-.42)],.006,wire);ball((X(.25),yc+k,SHOPH-.47),.05,bm)
    light((X(.25),yc+k,SHOPH-.55),16,col,.05,on)
  stock(kind,s,X,y0,yc,y1)
CLOTH=[mat('sari%d'%i,(1,1,1),.6,img=D+'tex/sari_%d.png'%i,sheen=.3) for i in range(6)]
POT=[(0,0),(.16,.0),(.30,.08),(.36,.22),(.31,.36),(.17,.45),(.15,.52),(.22,.57),(.20,.575),(.13,.52)]
def drape(p,wd,ht,s,m):
  n=16;vs=[];uv=[]
  for j in range(9):
    for i in range(n+1):
      f=i/n;g=j/8;vs.append((p[0]+s*.035*math.sin(f*17+g*1.2)*(.4+g),p[1]+(f-.5)*wd*(1-.08*g),p[2]-g*ht));uv.append((f,1-g))
  mesh(vs,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(8) for i in range(n)],m,True,uv)
def shelves(X,yc,zs,fill,d=2.85):
  for z in zs:
    box((X(d),yc,z),(.42,SW-.3,.04),wood);yy=yc-SW/2+.3
    while yy<yc+SW/2-.25:yy+=fill(X(d-.05),yy,z+.02)
def stock(k,s,X,y0,yc,y1):
  def jar(x,yy,z):
    h=.2+rnd.random()*.1;cyl((x,yy+.08,z+h/2),.07,h,rnd.choice(BX));cyl((x,yy+.08,z+h+.015),.072,.03,rnd.choice([dark,CL[0],white]));return .17
  def bx(x,yy,z):
    w=.12+rnd.random()*.16;h=.14+rnd.random()*.2;box((x,yy+w/2,z+h/2),(.2,w*.95,h),rnd.choice(BX));return w+.01
  def roll(x,yy,z):
    for q in range(2):cyl((x,yy+.08,z+.07+q*.13),.065,.36,rnd.choice(CL),(0,math.pi/2,0))
    return .15
  if k in('kirana','chai'):shelves(X,yc,(.75,1.2,1.65,2.1),jar)
  if k in('hardware','mobile'):shelves(X,yc,(.6,1.05,1.5,1.95),bx)
  if k in('tailor','cloth'):shelves(X,yc,(.4,.8,1.2,1.6,2.0),roll)
  if k=='brass':
    for z in(.35,.95,1.55):
      box((X(2.5),yc,z),(.7,SW-.3,.04),wood)
      for i in range(6):lathe(POT,rnd.choice([brass,copper,brass,steel]),(X(2.5),y0+.45+i*.42,z+.02),.55+rnd.random()*.2)
    for i in range(5):lathe(POT,rnd.choice([brass,copper]),(X(.28+rnd.random()*.15),y0+.4+i*.55,.18),.75+rnd.random()*.45)
    for i in range(6):lathe(POT,rnd.choice([brass,copper,steel]),(X(.5),y0+.4+i*.45,2.0-.1*(i%2)),.42)
  if k in('tailor','cloth'):
    for i in range(6):drape((X(-.04 if i%5 else -.12),y0+.32+i*.47,2.38),.40,1.35+.25*(i%2),s,CLOTH[(i*5+(0 if k=='cloth' else 2))%6])
    box((X(1.2),yc,.6),(.7,1.8,.85),wood)
    for i in range(7):box((X(1.2),yc-.6+i*.2,1.06+.04*(i%2)),(.5,.18,.08+.03*(i%3)),CL[i%8])
  if k=='fruit':
    for t in range(3):
      for j in range(3):
        cy=y0+.52+j*.98;d=.05+t*.42;z=.42+t*.27;box((X(d),cy,z-.08),(.46,.92,.16),wood,(0,s*.25,0));fm=FRU[(t*2+j)%5]
        for a in range(4):
          for b in range(8):ball((X(d-.16+a*.105)+rnd.random()*.02,cy-.39+b*.11,z+.065+(a-1.5)*.027+rnd.random()*.02),.058,fm)
        for b in range(6):ball((X(d-.06+rnd.random()*.2),cy-.3+b*.12,z+.15),.056,fm)
    for i in range(4):  # bananas hang
      for q in range(7):obj('bn',ICO,FRU[3],(X(.0),y0+.5+i*.65+.05*math.cos(q),2.15-.05*q),(.6*math.cos(q),.5,q),(.05,.05,.2))
  if k=='kirana':
    for i in range(5):
      cy=y0+.38+i*.56;lathe([(0,0),(.23,0),(.26,.15),(.25,.4),(.27,.46),(.24,.47),(.22,.41),(0,.45)],mat('sack',hexc('#b79a6c'),.95,noise=.2,ns=40,bump=.3),(X(.1),cy,.18))
      ICOm=[hexc('#d8a32a'),hexc('#8a2f1c'),hexc('#efe2bd'),hexc('#c9622a'),hexc('#5a6b2a')][i];obj('hp',BALL,mat('gr',ICOm,.9,noise=.4,ns=60,bump=1),(X(.1),cy,.6),(0,0,0),(.44,.44,.24))
    for i in range(7):  # sachet strips
      for q in range(9):box((X(-.05),y0+.35+i*.38,2.4-q*.11),(.012,.1,.1),BX[(i*3)%8],(0,0,(rnd.random()-.5)*.4))
  if k=='chai':
    box((X(.45),yc,.62),(.7,2.2,.88),teal);box((X(.45),yc,1.08),(.8,2.3,.05),steel)
    lathe([(0,0),(.2,0),(.22,.1),(.2,.5),(.1,.6),(.05,.66),(.07,.7),(0,.74)],brass,(X(.45),yc-.65,1.1),1.0);lathe([(0,0),(.17,0),(.2,.1),(.2,.26),(.17,.3),(0,.32)],steel,(X(.4),yc,1.1))
    for i in range(10):lathe([(0,0),(.028,0),(.036,.1)],mat('chai',hexc('#b5682c'),.1,coat=1),(X(.15+(i%2)*.1),yc+.3+i*.07,1.11))
    for i in range(3):cyl((X(.3),y1-.35+.0,1.2+i*.0),.12,.24,BX[1])
    box((X(-.5),yc+.55,.42),(.3,1.2,.05),wood)
    for q in(0,1.1):box((X(-.5),yc+q,.2),(.26,.05,.4),wood)
  if k=='studio':
    box((X(.75),yc,.93),(.75,2.5,.05),wood)
    for q in(-1.15,1.15):box((X(.75),yc+q,.55),(.7,.05,.75),dark)
    sc_=[('#2f7dff','#ffd45c'),('#ff5a7a','#5be0c0'),('#7a5cff','#ffffff')]
    for i in range(3):
      cy=yc-.8+i*.8;box((X(.72),cy,1.32),(.04,.62,.40),dark);box((X(.76),cy,1.05),(.03,.05,.2),steel)
      for q,(c_,h_,w_) in enumerate([(sc_[i][0],0,.58),(sc_[i][1],.07,.2),(sc_[i][1],-.06,.36)]):box((X(.695-.004*q),cy+(0 if q==0 else -.1),1.32+h_),(.006,w_,.36 if q==0 else .05),mat('scr%d%d'%(i,q),(0,0,0),.2,emit=hexc(c_),es=1.7+q))
    for i in range(5):box((X(2.9),yc-1.1+i*.55,1.9),(.03,.42,.58),BX[(i*3+1)%8]);
    for i in range(3):box((X(.05),y0+.35+i*.32,1.35-.02*i),(.02,.27,.38),BX[(i*2+3)%8])
    box((X(.02),y0+.65,.62),(.05,1.05,.85),mat('chalk',hexc('#20242c'),.7))
  if k=='contract':
    for i in range(4):cyl((X(.02),y0+.35+i*.13,1.25),.03,2.2,[steel,white,BX[0],BX[3]][i%4],(0,s*.09,0))
    for i in range(6):
      for q in range(3):cyl((X(.25),yc-.35+i*.3,.33+q*.29),.13,.27,[BX[1],white,BX[0],BX[3],steel,BX[2]][(i+q)%6]);cyl((X(.25),yc-.35+i*.3,.47+q*.29),.135,.02,steel)
    for i in range(4):obj('hat',BALL,[BX[1],white,BX[5],BX[3]][i],(X(.25),yc-.3+i*.42,1.24),(0,0,0),(.30,.36,.26))
    shelves(X,yc,(.75,1.2,1.65,2.1),bx)
  if k=='hardware':
    for i in range(5):
      for q in range(3-i%2):cyl((X(.15+.02*q),y0+.4+i*.5,.33+q*.29),.13,.27,[steel,white,BX[0],BX[3]][(i+q)%4]);
    for i in range(6):cyl((X(-.02),y0+.3+i*.12,1.2),.025,2.1,[steel,white,BX[3]][i%3],(0,s*.08,0))
    for i in range(5):lathe(POT,BX[i],(X(.1),yc+.1+i*.27,2.0),.32)
  if k=='mobile':
    box((X(.5),yc,.62),(.5,2.4,.88),dark)
    for i in range(6):box((X(.23),yc-1+i*.4,.75),(.02,.3,.5),mat('ph%d'%i,(0,0,0),.1,emit=[(.2,.5,1),(1,.3,.5),(.2,1,.7)][i%3],es=2.2))
# ------------------------------------------------ the lane
Ls=[('hardware',-3.4,1,-1,'tin'),('kirana',-.4,7,-.4,(5,1)),('fruit',2.6,4,-.3,(2,6)),('brass',5.6,3,.45,(0,6)),('chai',8.6,2,1.2,(7,6))]
Rs=[('mobile',-3.9,6,-1,'tin'),('chai',-.9,2,-.4,(1,0)),('tailor',2.1,1,-.2,(3,6)),('studio',5.1,1,.8,(3,6)),('contract',8.1,5,1.5,(1,6))]
for k,y,p,on,a in Ls:shop(-1,y,k,p,on,a)
for k,y,p,on,a in Rs:shop(1,y,k,p,on,a)
# ------------------------------------------------ the last shop: the one that is open for you
EY=11.9
fw=mat('front',hexc('#d8c3a0'),.85,noise=.35,ns=1.3,bump=.3);DW,DH=.86,2.35
for x0,x1 in((-6,-DW),(DW,6)):box(((x0+x1)/2,EY+.2,1.6),(x1-x0,.4,3.2),fw)
box((0,EY+.18,DH+.85),(12,.4,1.7),fw);box((0,EY+.12,DH+1.74),(12,.62,.12),conc)
frame=mat('frame',hexc('#1c3fa8'),.35,noise=.15,coat=.4)
for x in(-DW,DW):box((x,EY-.03,DH/2),(.14,.2,DH),frame)
box((0,EY-.03,DH+.05),(2*DW+.3,.22,.16),frame)
for q in(-1,1): # open door leaves
  o=box((q*(DW+.42),EY-.12,DH/2),(.8,.06,DH-.04),frame);o.rotation_euler=(0,0,q*.12)
  for z in(.55,1.2,1.85):box((q*(DW+.42),EY-.165,z),(.55,.03,.48),mat('pan',hexc('#2a55cf'),.35),(0,0,q*.12))
box((0,EY-.16,.07),(2.6,.32,.14),conc)
glow=mat('glow',(1,.8,.5),.8,emit=(1,.70,.36),es=7)
rw=mat('room',hexc('#e8b870'),.8,noise=.15);fl=mat('rfl',hexc('#a8743c'),.25)
box((0,EY+3.6,1.5),(5,.1,3.4),rw);box((-1.75,EY+2,1.5),(.1,3.4,3.2),rw);box((1.75,EY+2,1.5),(.1,3.4,3.2),rw);box((0,EY+2,3.0),(3.6,3.4,.1),rw);box((0,EY+2,.06),(3.6,3.6,.14),fl)
BXR=[mat('br%d'%i,hexc(c),.6,noise=.2) for i,c in enumerate(['#9c3024','#b98624','#2f6844','#2c4684','#c9b690','#8a4a22','#5a2c4e','#a86a3a'])]
for z in(.7,1.2,1.7,2.2):
  box((0,EY+3.4,z),(3.2,.34,.05),wood);xx=-1.5
  while xx<1.45:
    w_=.12+rnd.random()*.14;h_=.18+rnd.random()*.2;box((xx+w_/2,EY+3.36,z+.025+h_/2),(w_*.93,.22,h_),rnd.choice(BXR)) if rnd.random()<.6 else (lathe(POT,rnd.choice([brass,copper,steel]),(xx+w_/2,EY+3.36,z+.025),.5) if rnd.random()<.35 else cyl((xx+w_/2,EY+3.36,z+.025+h_/2),w_*.45,h_,rnd.choice(BXR+[white])));xx+=w_+.03
box((0,EY+2.6,.55),(1.7,.5,.95),wood);box((0,EY+2.6,1.05),(1.8,.6,.05),brass)
for x in(-.55,.55):
  tube([(x,EY+1.5,3),(x,EY+1.5,2.35)],.008,wire);lathe([(.03,.16),(.06,.14),(.2,0),(.19,0)],brass,(x,EY+1.5,2.22));ball((x,EY+1.5,2.22),.07,glow)
light((0,EY+1.7,2.85),330,(1,.68,.36),1.4,2.35,'AREA',(0,0,0),1.8)
light((0,EY+.55,1.4),150,(1,.66,.33),1.3,2.35,'AREA',(-math.pi/2,0,0),2.0)
for k in range(2):  # lamps by the door
  light(((-1,1)[k]*1.35,EY-.45,2.5),34,(1,.62,.3),.07,2.2);ball(((-1,1)[k]*1.35,EY-.42,2.5),.085,glow);tube([((-1,1)[k]*1.35,EY,2.68),((-1,1)[k]*1.35,EY-.42,2.68),((-1,1)[k]*1.35,EY-.42,2.56)],.018,brass)
# its name, in lit letters
box((0,EY-.05,3.12),(3.9,.14,1.0),mat('signb',hexc('#10245e'),.35,noise=.2,coat=.5));
fnt=bpy.data.fonts.load(D+'anek.ttf')
cu=bpy.data.curves.new('v','FONT');cu.body='Vyapar';cu.font=fnt;cu.size=.86;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.035;cu.bevel_depth=.006
lm=mat('letters',(1,.9,.7),.4,emit=(1,.76,.42),es=1.9);ramp(lm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',1.9,2.0,.03);cu.materials.append(lm)
o=bpy.data.objects.new('v',cu);C.objects.link(o);o.location=(0,EY-.17,3.13);o.rotation_euler=(math.pi/2,0,0)
light((0,EY-.7,3.2),26,(1,.72,.4),.5,2.0)
bd=mat('board',(1,1,1),.7,img=D+'tex/board.png',emit=(1,1,1),es=.25);quad((1.72,EY-.62,.98),(.39,.1,0),(0,.1,.52),bd);box((1.72,EY-.57,.98),(.8,.03,1.06),wood,(-.18,0,.25))
# marigold over the door
def gar(a,b,sag,r=.045,m=mari):
  p=cat(a,b,sag,max(6,int((V(a)-V(b)).length/(r*1.35))))
  for q in p:obj('mg',ICO,m,q,(rnd.random()*6,)*3,(r*2.1,)*3)
for i in range(4):gar((-1.2+i*.6,EY-.2,2.56),(-.6+i*.6,EY-.2,2.56),.2)
for i in range(5):
  gar((-1.2+i*.6,EY-.21,2.55),(-1.2+i*.6,EY-.21,2.12 if i in(0,4) else 2.36),0,.042,marir)
# ------------------------------------------------ overhead: wires, bulbs, paper flags
for i,(y,z) in enumerate([(-.5,4.3),(1.2,4.9),(4.2,5.3),(7.4,5.5)]):
  for q in range(3):tube(cat((-LW-.1,y+q*.2,z+q*.12),(LW+.1,y+.7-q*.4,z+.3-q*.15),.25+.12*q),.011,wire)
for i,(y,on) in enumerate([(3.6,.1),(6.6,.8),(9.4,1.6)]):
  bm=mat('sb%d'%i,(1,.8,.5),.4,emit=(1,.6,.24),es=11);ramp(bm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',11,on)
  p=cat((-LW,y,4.0),(LW,y+.8,4.05),.55,14);tube(p,.008,wire)
  for q in p[1:-1]:ball(q-V((0,0,.06)),.036,bm)
  light((0,y+.4,3.3),30,(1,.6,.27),.5,on)
FL=[CL[i] for i in(0,1,2,4,6,7)]
for y,z in((5.0,4.75),(8.0,4.6)):
  p=cat((-LW,y+.5,z),(LW,y,z+.05),.42,20);tube(p,.005,wire)
  for i,q in enumerate(p[:-1]):
    a=q;b=p[i+1];o=mesh([V((0,0,0)),b-a,(b-a)/2+V((0,0,-.2))],[(0,1,2)],FL[i%6]);o.location=a
    for F in range(-2,NF+6,3):o.rotation_euler.x=.35*math.sin(F*.21-i*.55+y)+.22*math.sin(F*.47+i*1.3);o.keyframe_insert('rotation_euler',index=0,frame=F)
# ------------------------------------------------ people
def act_arm(fn):
  b4=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=R+'Animations/'+fn);new=set(bpy.data.objects)-b4
  a=[o for o in new if o.type=='ARMATURE'][0];return a,new
CACHE={}
def clip(fn):
  if fn in CACHE:return CACHE[fn]
  a,new=act_arm(fn);n=int(a.animation_data.action.frame_range[1]);fr=[]
  for f in range(1,n+1):
    sc.frame_set(f);w=a.matrix_world;d={}
    for pb in a.pose.bones:d[pb.name]=((pb.parent.matrix.inverted()@pb.matrix) if pb.parent else w@pb.matrix)
    fr.append({k:(m.to_translation(),m.to_quaternion()) for k,m in d.items()})
  for o in new:bpy.data.objects.remove(o)
  CACHE[fn]=fr;return fr
def person(av,fn,loc,face,speed=None,phase=0,bag=False,sc_=1.0,rate=1.0,gaze=None,wave=None):
  d=R+'Avatars/%s/%s/'%('Adults' if 'Adult' in av else 'Professions',av);b4=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=d+'Export/%s.fbx'%av);new=set(bpy.data.objects)-b4
  a=[o for o in new if o.type=='ARMATURE'][0];tx=d+'Textures/'
  for o in new:
    if o.type!='MESH':continue
    for sl in o.material_slots:
      base=sl.material.name.split('.')[0];pre=base.rsplit('_',1)[0];part=base.rsplit('_',1)[1];f=[x for x in os.listdir(tx) if '_%s_color'%part in x and x.endswith('.tga')]
      if not f:continue
      m=mat('P'+av+part,(1,1,1),.62,img=tx+f[0]);t=m.node_tree;b=t.nodes['Principled BSDF'];img=[x for x in t.nodes if x.type=='TEX_IMAGE'][0]
      nf=f[0].replace('color','normal')
      if os.path.exists(tx+nf):
        i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(tx+nf);i.image.colorspace_settings.name='Non-Color';nm=t.nodes.new('ShaderNodeNormalMap');t.links.new(i.outputs[0],nm.inputs['Color']);t.links.new(nm.outputs[0],b.inputs['Normal'])
      if part!='opacity':
        N=t.nodes;L_=t.links;sx=N.new('ShaderNodeSeparateColor');L_.new(img.outputs[0],sx.inputs[0]);su=N.new('ShaderNodeMath');su.operation='SUBTRACT';L_.new(sx.outputs[0],su.inputs[0]);L_.new(sx.outputs[2],su.inputs[1])
        mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=.02;mr.inputs[2].default_value=.16;L_.new(su.outputs[0],mr.inputs[0])
        mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';L_.new(mr.outputs[0],mx.inputs[0]);L_.new(img.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(.52,.40,.34,1) if part=='head' else (.62,.50,.44,1)
        if part=='head':
          m2=N.new('ShaderNodeMix');m2.data_type='RGBA';m2.blend_type='MULTIPLY';m2.inputs[7].default_value=(.35,.33,.34,1);k2=N.new('ShaderNodeMapRange');k2.inputs[1].default_value=.16;k2.inputs[2].default_value=.05;L_.new(sx.outputs[0],k2.inputs[0]);L_.new(k2.outputs[0],m2.inputs[0]);L_.new(mx.outputs[2],m2.inputs[6]);L_.new(m2.outputs[2],b.inputs['Base Color'])
        else:L_.new(mx.outputs[2],b.inputs['Base Color'])
      if part=='opacity':t.links.new(img.outputs['Alpha'],b.inputs['Alpha'])
      sl.material=m
    for p in o.data.polygons:p.use_smooth=True
  fr=clip(fn);root=bpy.data.objects.new('root',None);C.objects.link(root)
  L=len(fr)-1;p0=fr[0]['Bip01 Pelvis'][0] if 'Bip01 Pelvis' in fr[0] else None
  w0=a.matrix_world.copy();a.parent=root;a.matrix_parent_inverse=Matrix()
  if a.animation_data:a.animation_data_clear()
  tr=(fr[-1]['Bip01 Pelvis'][0]-fr[0]['Bip01 Pelvis'][0]);tr.z=0;st=tr.length;v=st/(L/30)*rate
  walkdir=math.atan2(tr.y,tr.x) if st>.3 else None
  rest={b.name:((b.parent.matrix_local.inverted()@b.matrix_local) if b.parent else b.matrix_local) for b in a.data.bones}
  for pb in a.pose.bones:pb.rotation_mode='QUATERNION'
  zr=(w0@a.data.bones['Bip01 Pelvis'].matrix_local).to_translation().z
  for F in range(-6,NF+13):
    t=((F/FPS*30*(rate if walkdir is not None else .8)+phase)%L) if wave is None else min(L-.01,max(0,(F/FPS-wave)*30*1.15));i=int(t);f=t-i
    WR={};g=gaze(F/FPS) if gaze else None
    for pb in a.pose.bones:
      if pb.name not in fr[i]:continue
      l0,q0=fr[i][pb.name];l1,q1=fr[i+1][pb.name];q=q0.slerp(q1,f);pq=WR.get(pb.parent.name) if pb.parent else None
      if g and pq is not None and pb.name in('Bip01 Spine2','Bip01 Neck','Bip01 Head'):
        k={'Bip01 Spine2':.12,'Bip01 Neck':.38,'Bip01 Head':.5}[pb.name];ax=Q((0,0,1),g[0]*k)
        if g[1] and walkdir is not None:ax=ax@Q((math.sin(walkdir),-math.cos(walkdir),0),g[1]*k)
        q=pq.inverted()@ax@pq@q
      WR[pb.name]=(pq@q) if pq is not None else q
      if pb.parent:
        pb.rotation_quaternion=(rest[pb.name].to_quaternion().inverted()@q)
      else:
        l=l0.lerp(l1,f)-tr*(t/L)-V((fr[0][pb.name][0].x,fr[0][pb.name][0].y,0))
        M=w0.inverted()@Matrix.LocRotScale(l,q,V((1,1,1)));bs=rest[pb.name].inverted()@M;pb.rotation_quaternion=bs.to_quaternion();pb.location=bs.to_translation();pb.keyframe_insert('location',frame=F)
      pb.keyframe_insert('rotation_quaternion',frame=F)
  z=0
  if walkdir is not None:z=face-walkdir
  else:
    # which way the chest looks: across the shoulders, turned a quarter
    sc.frame_set(0);bpy.context.view_layer.update();l=a.matrix_world@a.pose.bones['Bip01 L UpperArm'].head;r=a.matrix_world@a.pose.bones['Bip01 R UpperArm'].head;dd=l-r;z=face-(math.atan2(dd.y,dd.x)-math.pi/2)
  root.rotation_euler=(0,0,z);root.scale=(sc_,)*3
  for F in(0,NF):
    k=F/FPS*v*sc_ if walkdir is not None else 0;root.location=(loc[0]+math.cos(face)*k,loc[1]+math.sin(face)*k,loc[2]);root.keyframe_insert('location',frame=F)
  if bag:
    for F,zz in((0,0),((EY-.75-loc[1])/v*FPS,0),((EY-.35-loc[1])/v*FPS,.13),(NF+20,.13)):root.location.z=zz;root.keyframe_insert('location',index=2,frame=F)
  for fc in curves(root.animation_data.action):
    fc.extrapolation='LINEAR'
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  if bag:
    sc.frame_set(0);bpy.context.view_layer.update();sp=a.matrix_world@a.pose.bones['Bip01 Spine2'].head;fd=V((math.cos(face),math.sin(face),0));sd=V((fd.y,-fd.x,0))
    canvas=mat('bag',hexc('#5b5a3c'),.8,noise=.3,ns=14,bump=.4);strap=mat('strap',hexc('#6b3a1c'),.5)
    def rb(c,s,m,e=.45,tl=0):
      pw=lambda v:math.copysign(abs(v)**e,v);vs=[];fs=[];nu,nv=36,20
      for a_ in range(nv+1):
        ph=-math.pi/2+math.pi*a_/nv
        for b_ in range(nu):
          th=2*math.pi*b_/nu;vs.append((s[0]/2*pw(math.cos(ph))*pw(math.cos(th)),s[1]/2*pw(math.cos(ph))*pw(math.sin(th)),s[2]/2*pw(math.sin(ph))))
      fs=[(a_*nu+b_,a_*nu+(b_+1)%nu,(a_+1)*nu+(b_+1)%nu,(a_+1)*nu+b_) for a_ in range(nv) for b_ in range(nu)]
      o=mesh(vs,fs,m,True);o.location=c;o.rotation_euler=(0,0,face-math.pi/2);bpy.context.view_layer.update();mw=o.matrix_world.copy();o.parent=a;o.parent_type='BONE';o.parent_bone='Bip01 Spine2';bpy.context.view_layer.update();o.matrix_world=mw;return o
    c=sp-fd*.20+V((0,0,.0));rb(c,(.32,.20,.46),canvas,.5);rb(c-fd*.09+V((0,0,-.09)),(.24,.10,.20),canvas,.45);rb(c-fd*.03+V((0,0,.14)),(.33,.20,.20),canvas,.55)
    for q in(-.075,.075):rb(c-fd*.128+sd*q+V((0,0,.065)),(.022,.014,.20),strap,.3);rb(c-fd*.137+sd*q+V((0,0,.0)),(.034,.012,.03),brass,.4)
    for q in(-1,1):rb(sp+sd*q*.125-fd*.035+V((0,0,.17)),(.05,.20,.05),strap,.6)
  return root,v
def curves(ac):
  try:return ac.fcurves
  except AttributeError:
    r=[]
    for l in ac.layers:
      for st in l.strips:
        for cb in st.channelbags:r+=list(cb.fcurves)
    return r
UP=math.pi/2;X_='all_animations_max_motextr_xy/';S_='all_animations_max_motextr_static/'
HY=4.3
def keys(*ks):
  def g(t):
    for (t0,a,b),(t1,c,d) in zip(ks,ks[1:]):
      if t<=t1:
        x=ease(max(0,min(1,(t-t0)/(t1-t0))));return (a+(c-a)*x,b+(d-b)*x)
    return ks[-1][1:]
  return g
def ease(x):return x*x*(3-2*x)
hero,hv=person('Male_Adult_08',X_+'m_walk_neutral_01.max.fbx',(.02,HY,0),UP,bag=True,rate=1.38,gaze=keys((0,.25,0),(.45,.95,0),(.8,.95,0),(1.3,-.9,0),(1.7,-.9,0),(2.15,0,.34),(3.2,0,.25),(4,0,0)));print('HERO speed',hv)
if A.get('people','1')=='1':
  person('Female_Adult_06',X_+'f_walk_neutral_01.max.fbx',(-.88,11.2,0),-UP,phase=9,gaze=keys((.8,0,0),(1.4,.5,0),(2.2,.5,0),(2.6,0,0)))
  person('Construction_Male_08',S_+'m_idle_neutral_03.max.fbx',(-1.36,6.0,0),-.5,phase=5,gaze=keys((0,-.35,0),(1.2,.75,0),(2,.9,0)))
  person('Business_Female_01',S_+'f_gestic_talk_neutral_01.max.fbx',(1.10,8.75,0),-math.pi*.72,phase=12,gaze=keys((1.4,.1,0),(2.1,-.5,0),(3,-.8,0)))
  person('Male_Adult_15',S_+'m_gestic_talk_neutral_01.max.fbx',(1.34,7.85,0),math.pi*.72,phase=20)
  person('Chef_Female_01',S_+'f_idle_neutral_01.max.fbx',(-2.95,10.0,.18),-.15,phase=30,gaze=keys((1.2,-.7,0),(2.6,.2,0)))
  person('Male_Adult_02',S_+'m_idle_neutral_03.max.fbx',(3.05,7.35,.18),math.pi*1.12,phase=60,gaze=keys((.6,.3,0),(1.6,0,0)))
  person('Delivery_Male_01',S_+'m_idle_waiting_01.max.fbx',(1.42,10.55,0),math.pi*.95,phase=40)
  person('Male_Adult_20',S_+'m_wave_01.max.fbx',(-.70,EY+2.0,.13),-UP+.12,phase=0,wave=2.55)
# ------------------------------------------------ sky after sunset
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;t=w.node_tree;co=t.nodes.new('ShaderNodeTexCoord');se=t.nodes.new('ShaderNodeSeparateXYZ');r=t.nodes.new('ShaderNodeValToRGB');t.links.new(co.outputs['Generated'],se.inputs[0]);t.links.new(se.outputs[2],r.inputs[0]);t.links.new(r.outputs[0],t.nodes['Background'].inputs[0]);e=r.color_ramp.elements
e[0].position=0;e[0].color=(*hexc('#ff9a4e'),1);e[1].position=1;e[1].color=(*hexc('#0f1c46'),1)
for p,c in((.10,'#f0876a'),(.22,'#a96f9c'),(.42,'#4a63ad')):x=e.new(p);x.color=(*hexc(c),1)
t.nodes['Background'].inputs[1].default_value=.62
# ------------------------------------------------ the old city beyond the roofs
def charminar(x,y,S):
  st=mat('cm',hexc('#a87c50'),.9,noise=.45,ns=.35,bump=.6,emit=hexc('#6a4660'),es=.05);dk=mat('cmd',hexc('#7a4a2c'),.9,emit=hexc('#ffb45a'),es=.55)
  P=lambda a,b,c:(x+a*S,y+b*S,c*S)
  B=lambda p,q,m:box(P(*p),[v*S for v in q],m)
  B((0,0,5),(9,9,10),st);B((0,0,10.2),(10.2,10.2,.5),st);B((0,0,11.6),(8.6,8.6,2.4),st);B((0,0,13),(9.8,9.8,.4),st);B((0,0,14),(8,8,1.4),st)
  n=16;vs=[P(-2.6,-4.62,0),P(2.6,-4.62,0)]+[P(2.6*math.cos(a*math.pi/n),-4.62,5.2+(2.9*math.sin(a*math.pi/n)**.8)) for a in range(n+1)]
  mesh(vs,[tuple(range(len(vs)))],dk)
  for i in range(7):B((-3.3+i*1.1,-4.36,11.6),(.6,.1,1.5),dk)
  for a in(-1,1):
    for b in(-1,1):
      pr=[(1.0,0),(.95,10),(1.35,10.2),(1.35,10.6),(.85,10.7),(.8,14),(1.2,14.2),(1.2,14.6),(.72,14.7),(.68,18),(1.05,18.2),(1.05,18.6),(.6,18.7),(.58,20.4),(.95,20.6),(.85,21.6),(.45,22.4),(.1,22.9),(.06,24),(0,24)]
      lathe([(r_,z) for r_,z in pr],st,P(a*4.7,b*4.7,0),S,16)
charminar(1.5,60,1.9)
for x_,z_,e_ in((-7.4,6,1500),(10.4,6,1500),(1.5,20,800),(-7.4,29,300),(10.4,29,300)):light((x_,60-19 if z_<25 else 60-13,z_),e_,(1,.56,.26),1.5)
for i in range(16):
  h_=5+rnd.random()*4.5;box((-26+i*3.4+rnd.random(),40+rnd.random()*6,h_/2),(3.2,3,h_),mat('sil%d'%i,hexc('#3a3350'),.9,emit=hexc('#5a4a70'),es=.12))
  if rnd.random()<.6:box((-26+i*3.4+rnd.random(),38.4,h_-1.2-rnd.random()),(.5,.1,.7),dkw if 0 else mat('sw%d'%i,(1,.7,.4),.5,emit=(1,.6,.25),es=1.6))
bk=mat('bird',hexc('#14131f'),.8)
for i in range(11):
  sz=.26+rnd.random()*.1;x0=-9+rnd.random()*4.5;y0=24+rnd.random()*5;z0=12.2+rnd.random()*3.2
  W_=[mesh([(0,-.16*sz,0),(0,.22*sz,0),(q*.55*sz,.12*sz,.0),(q*1.15*sz,-.16*sz,0)],[(0,1,2,3) if q>0 else (3,2,1,0)],bk) for q in(-1,1)]
  ph=rnd.random()*6
  for F in range(-2,NF+4,2):
    t=F/FPS
    for q,o in zip((-1,1),W_):
      o.location=(x0+3.1*t,y0+.5*t,z0+.35*t+.1*math.sin(t*2+ph));o.rotation_euler=(0,-q*(.15+.6*math.sin(t*15+ph)),-1.2);o.keyframe_insert('location',frame=F);o.keyframe_insert('rotation_euler',frame=F)
pet=[mat('pet%d'%i,hexc(c),.7) for i,c in enumerate(['#f7a81b','#e8641a','#ffc84a'])]
for i in range(70):
  x0=(rnd.random()-.5)*2.6;y0=HY-1+rnd.random()*8.5;z0=1.2+rnd.random()*4.2;ph=rnd.random()*6;sz=.017+rnd.random()*.014
  o=mesh([(0,-sz,0),(sz*.8,0,sz*.35),(0,sz*1.4,0),(-sz*.8,0,sz*.35)],[(0,1,2),(0,2,3)],pet[i%3],True)
  for F in range(-2,NF+4,3):
    t=F/FPS;o.location=(x0+.14*math.sin(t*2.2+ph),y0+.1*math.cos(t*1.7+ph),max(.012,z0-.62*t));o.rotation_euler=(t*2.4+ph,t*1.9,ph+t) if o.location.z>.02 else (0,0,ph);o.scale=(0,)*3 if o.location.y<HY+1.4*t-1.6 else (1,)*3;o.keyframe_insert('location',frame=F);o.keyframe_insert('rotation_euler',frame=F);o.keyframe_insert('scale',frame=F)
# ------------------------------------------------ camera
cam=bpy.data.cameras.new('c');co_=bpy.data.objects.new('c',cam);C.objects.link(co_);sc.camera=co_
cam.sensor_fit='VERTICAL';cam.sensor_height=24;cam.dof.use_dof=True;cam.dof.aperture_fstop=2.2
def ease(x):return x*x*(3-2*x)
def lerp(a,b,x):return a+(b-a)*x
for F in range(-1,NF+2):
  t=F/FPS;hy=HY+hv*t;u=max(0,min(1,t/T));a=ease(min(1,t/3.4));e_=max(0,(t-3.0)/(T-3.0))**2
  p=V((lerp(.8,.08,a)+.012*math.sin(t*2.1),hy-lerp(3.9,3.1,u)+.9*e_,lerp(1.25,1.52,a)+.010*math.sin(t*3.9)))
  look=V((lerp(-.75,0,a),p.y+8,lerp(2.55,2.35,a)-.55*e_))
  co_.location=p;co_.rotation_euler=(look-p).to_track_quat('-Z','Y').to_euler();cam.lens=(17.5 if not WIDE else 19)+1.5*u
  cam.dof.focus_distance=lerp(hy-p.y,EY-p.y,ease(max(0,min(1,(t-1.2)/1.5)))*.5)
  co_.keyframe_insert('location',frame=F);co_.keyframe_insert('rotation_euler',frame=F);cam.dof.keyframe_insert('focus_distance',frame=F);cam.keyframe_insert('lens',frame=F)
# the walker steps inside before the camera gets there
# ------------------------------------------------ render
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=SPP;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4;cy.sample_clamp_direct=30;cy.caustics_reflective=False;cy.caustics_refractive=False;cy.use_light_tree=True
sc.render.use_motion_blur=A.get('mb','1')=='1';sc.render.motion_blur_shutter=.45;sc.render.use_persistent_data=True
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.image_settings.file_format='OPEN_EXR';sc.render.image_settings.color_depth='16'
bpy.context.view_layer.use_pass_z=True
os.makedirs(D+OUT,exist_ok=True)
import time
fl=range(*map(int,FR.split(':'))) if ':' in FR else [int(x) for x in FR.split(',')]
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE' if hasattr(sc.render.image_settings,'media_type') else None;sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.exr_codec='DWAA'
for F in fl:
  p=D+OUT+'/%04d.exr'%F
  if os.path.exists(p):continue
  t0=time.time();cy.seed=F;sc.frame_set(F);sc.render.filepath=p;bpy.ops.render.render(write_still=True);print('FRAME',F,round(time.time()-t0,1),flush=True)
