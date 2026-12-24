# One lit 3D object for each kind of work (the pictures on cards, page tops and empty screens).
#   python things.py out=<dir> [only=tap,bulb] [w=560 h=384 spp=48]
import bpy,bmesh,sys,math,os,random
from mathutils import Vector as V,Matrix
A=dict(a.split('=') for a in sys.argv[1:] if '=' in a);W,H,SPP=int(A.get('w',560)),int(A.get('h',384)),int(A.get('spp',48));OUT=A['out'];os.makedirs(OUT,exist_ok=True);pi=math.pi;rnd=random.Random(3)
def hexc(h):h=h.lstrip('#');return tuple((int(h[i:i+2],16)/255)**2.2 for i in(0,2,4))
def reset():
  global sc,C,M;bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;C=sc.collection;M={}
def m(c,rough=.42,metal=0,emit=0,coat=.15,trans=0,noise=0):
  k=(c,rough,metal,emit,trans,noise)
  if k in M:return M[k]
  a=bpy.data.materials.new('m');a.use_nodes=True;b=a.node_tree.nodes['Principled BSDF'];col=(*hexc(c),1);b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=0 if metal else coat;b.inputs['Transmission Weight'].default_value=trans
  if emit:b.inputs['Emission Color'].default_value=col;b.inputs['Emission Strength'].default_value=emit
  if noise:
    N=a.node_tree.nodes;L=a.node_tree.links;co=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.5,9,9);z=N.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=2.2;z.inputs['Detail'].default_value=5;r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.65;r.color_ramp.elements[0].color=(*[v*(1-noise) for v in col[:3]],1);r.color_ramp.elements[1].color=col;L.new(co.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],z.inputs[0]);L.new(z.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color'])
  M[k]=a;return a
BLUE,RED,YEL,GRN,CREAM,INK,ORG,PLUM,TEAL='#2346c8','#c93a22','#f0a818','#2b8a4c','#f6ead2','#1b2230','#e2682a','#8a2a6a','#1c7f78'
wood=lambda:m('#a8693a',.5,noise=.35);dwood=lambda:m('#6e3f20',.5,noise=.35);steel=lambda:m('#c9ccd2',.22,1);brass=lambda:m('#dda13c',.2,1);copper=lambda:m('#c8693a',.2,1);rub=lambda:m('#23262d',.6);glass=lambda:m('#bfe3f2',.05,coat=1);paper=lambda:m('#fbf5e6',.7);skin=lambda:m('#b77a4e',.5)
def add(me,mt,p=(0,0,0),r=(0,0,0),sm=False,s=(1,1,1)):
  if sm:
    for q in me.polygons:q.use_smooth=True
  me.materials.append(mt);o=bpy.data.objects.new('o',me);C.objects.link(o);o.location=p;o.rotation_euler=r;o.scale=s;return o
def bmx(f):
  b=bmesh.new();f(b);me=bpy.data.meshes.new('m');b.to_mesh(me);b.free();return me
def box(p,s,mt,r=(0,0,0),b=.04):
  def f(k):
    bmesh.ops.create_cube(k,size=1);bmesh.ops.scale(k,vec=s,verts=k.verts[:]);bmesh.ops.bevel(k,geom=k.edges[:],offset=min(b,min(s)*.46),segments=4,affect='EDGES',profile=.5)
  o=add(bmx(f),mt,p,r,True);return o
def cyl(p,r,h,mt,rot=(0,0,0),r2=None,b=.02,n=48):
  r2=r if r2 is None else r2;b=min(b,h*.4,max(r,r2)*.4);return lathe([(0,-h/2),(max(r-b,.001),-h/2),(r,-h/2+b),(r2,h/2-b),(max(r2-b,.001),h/2),(0,h/2)],mt,p,rot,n,True)
def lathe(pr,mt,p=(0,0,0),r=(0,0,0),n=48,flat=False,s=1):
  vs=[(q*math.cos(a*2*pi/n)*s,q*math.sin(a*2*pi/n)*s,z*s) for q,z in pr for a in range(n)];fs=[(i*n+a,i*n+(a+1)%n,(i+1)*n+(a+1)%n,(i+1)*n+a) for i in range(len(pr)-1) for a in range(n)]
  me=bpy.data.meshes.new('l');me.from_pydata(vs,[],fs);o=add(me,mt,p,r,True)
  if flat:me.set_sharp_from_angle(angle=.7)
  return o
def ball(p,r,mt,s=(1,1,1),rot=(0,0,0)):return add(bmx(lambda b:bmesh.ops.create_uvsphere(b,u_segments=40,v_segments=24,radius=r)),mt,p,rot,True,s)
def tube(pts,r,mt,cyc=False,bez=True):
  cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=6;cu.use_fill_caps=True
  if bez:
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for q,p in zip(s.bezier_points,pts):q.co=p;q.handle_left_type=q.handle_right_type='AUTO'
  else:
    s=cu.splines.new('POLY');s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts):q.co=(*p,1)
  s.use_cyclic_u=cyc;s.resolution_u=16;cu.materials.append(mt);o=bpy.data.objects.new('t',cu);C.objects.link(o);return o
def ring(p,R,r,mt,rot=(0,0,0),a0=0,a1=2*pi):
  full=a1-a0>6.28;n=40;e=Matrix.LocRotScale(V(p),__import__('mathutils').Euler(rot),V((1,1,1)));return tube([e@V((R*math.cos(a0+(a1-a0)*i/n),R*math.sin(a0+(a1-a0)*i/n),0)) for i in range(n+(0 if full else 1))],r,mt,full,False)
def plate(pts,y,t,mt,b=.02):  # an outline in x,z given some depth
  cu=bpy.data.curves.new('p','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=t/2;cu.bevel_depth=b;cu.bevel_resolution=3;s=cu.splines.new('POLY');s.points.add(len(pts)-1)
  for q,p in zip(s.points,pts):q.co=(p[0],p[1],0,1)
  s.use_cyclic_u=True;cu.materials.append(mt);o=bpy.data.objects.new('p',cu);C.objects.link(o);o.location=(0,y,0);o.rotation_euler=(pi/2,0,0);return o
arc=lambda cx,cz,r,a,b,n=14:[(cx+r*math.cos(math.radians(a+(b-a)*i/n)),cz+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
POT=[(0,0),(.16,0),(.30,.08),(.36,.22),(.31,.36),(.17,.45),(.15,.52),(.22,.57),(.20,.575),(.13,.52)]
X=(0,pi/2,0);Y=(pi/2,0,0)
def spanner(p,rot,L=1.2,mt=None):
  mt=mt or steel();o=plate(arc(0,L,.2,-50,30,6)+[(.07,L+.04),(-.07,L+.04)]+arc(0,L,.2,150,230,6)+arc(0,0,.17,130,410,14),0,.07,mt,.02);o.location=p;o.rotation_euler=(pi/2+rot[0],rot[1],rot[2]);return o
def bag(p,s,c):box(p,s,c,b=.09)
def shopfront(c1=BLUE,c2=CREAM,shut=False):
  box((0,.45,.75),(2.3,.9,1.5),m('#f2d6a6',.7));box((0,-.02,.17),(2.3,.16,.34),wood());box((0,0,1.62),(2.36,.24,.34),m(c1));box((0,-.14,1.62),(1.5,.03,.09),m(CREAM,emit=.5))
  for i in range(8):
    x=-1.05+i*.3;o=box((x,-.26,1.30),(.30,.62,.05),m(c1 if i%2 else c2,.7),(.52,0,0),.015);cyl((x,-.53,1.13),.15,.05,m(c1 if i%2 else c2,.7),Y)
  if shut:
    for i in range(9):box((0,-.03,.42+i*.085),(1.9,.05,.075),steel(),b=.03)
    box((0,-.08,.47),(.3,.06,.1),brass())
  else:
    box((0,-.0,.72),(2.05,.02,.72),m('#5a2f16',.8));
    for i in range(7):cyl((-.85+i*.28,-.05,.47),.1,.24,m([RED,YEL,GRN,BLUE][i%4]));cyl((-.85+i*.28,-.05,.61),.105,.04,m(CREAM))
    for i in range(8):ball((-.9+i*.255,-.07,.40-.0),.0001,m(RED))
    box((0,-.02,.80),(2.0,.12,.03),wood())
    for i in range(6):lathe(POT,brass() if i%2 else copper(),(-.8+i*.32,-.05,.82),s=.42)
S={}
def scene(f):S[f.__name__]=f;return f
@scene
def tap():
  cyl((-.95,0,1.25),.24,.1,steel(),X);tube([(-.95,0,1.25),(-.2,0,1.25),(.22,0,1.2),(.36,0,.98),(.36,0,.86)],.13,steel());cyl((.36,0,.84),.16,.12,steel());cyl((-.25,0,1.45),.09,.3,steel());box((-.25,0,1.64),(.62,.16,.1),m(RED),b=.05)
  lathe([(0,0),(.36,0),(.48,.55),(.52,.58),(.49,.58),(.44,.52),(0,.52)],m(BLUE),(.36,0,0));cyl((.36,0,.525),.43,.02,glass());
  for z,r in((.74,.045),(.62,.03)):ball((.36,0,z),r,m('#7cc6ee',.05),(1,1,1.4))
  spanner((-.98,-.42,.05),(-pi/2,0,-.9),.9);ring((.36,0,.56),.5,.012,steel(),(1.0,0,0),pi,2*pi)
@scene
def bulb():
  ball((0,0,1.18),.46,m('#ffb52e',.12,emit=.75));lathe([(.34,.86),(.2,.68),(.2,.6)],m('#ffb52e',.12,emit=.5))
  for i in range(4):ring((0,0,.42+i*.07),.19,.035,steel())
  cyl((0,0,.34),.12,.08,rub());box((1.0,.1,.42),(.62,.16,.84),m(CREAM));box((1.0,.0,.42),(.3,.06,.44),m('#fffaf0'),(.18,0,0));cyl((1.0,-.02,.72),.03,.03,m(RED,emit=2),Y)
  tube([(-.72,-.1,.2),(-1.05,-.2,.06),(-1.3,-.05,.05),(-1.1,.3,.05),(-.4,.35,.05),(0,.2,.05),(0,0,.3)],.035,rub());cyl((-.62,-.1,.24),.15,.3,m(RED),X)
  for q in(-.07,.07):cyl((-.38,-.1+q,.24),.025,.22,brass(),X)
@scene
def paint():
  cyl((.55,0,.42),.46,.84,steel());cyl((.55,0,.42),.465,.5,m(BLUE));cyl((.55,0,.83),.42,.04,m(ORG,.15));ring((.55,0,.84),.46,.03,steel())
  for a,z in((-1.75,.36),(-1.4,.2),(-2.15,.28)):tube([(.55+.46*math.cos(a),.46*math.sin(a),.85),(.55+.485*math.cos(a),.485*math.sin(a),.7),(.55+.485*math.cos(a),.485*math.sin(a),.84-z)],.05,m(ORG,.15))
  cyl((-.62,-.05,1.28),.2,.95,m(ORG,.6),X);tube([(-.12,-.05,1.28),(.02,-.05,1.28),(.02,-.05,.98),(-.62,-.05,.9),(-.62,-.05,.62)],.032,steel(),bez=False);cyl((-.62,-.05,.32),.075,.62,m(RED));box((-.62,.32,1.02),(1.25,.05,1.35),m('#fbe3b8',.8),(-.12,0,0));box((-.62,.25,1.32),(.92,.03,.7),m(ORG,.5),(-.12,0,0))
@scene
def wood_():
  for i in range(3):box((0,.1+.0*i,.1+i*.17),(2.2-.35*i,.62,.15),wood() if i%2 else dwood(),(0,0,.05*(i-1)),.02)
  box((-.25,-.1,.72),(1.0,.05,.34),steel(),(pi/2,0,.12),.01);box((.42,-.02,.74),(.42,.09,.36),dwood(),(pi/2,0,.12),.06)
  cyl((.35,-.42,.62),.05,1.15,wood(),(0,.55,0));box((.68,-.42,1.13),(.52,.17,.2),steel(),(0,.55,0),.04)
  for i in range(3):ring((-.7+i*.25,-.5,.08),.08,.018,m('#e3b27a',.7),(1.1,i,0))
@scene
def tools():
  box((0,0,.42),(1.7,.72,.62),m(RED),b=.07);box((0,0,.80),(1.76,.78,.14),m('#a52c18'),b=.05);tube([(-.45,0,.86),(-.4,0,1.1),(.4,0,1.1),(.45,0,.86)],.05,rub());
  for x in(-.5,.5):box((x,-.38,.7),(.2,.06,.24),steel())
  spanner((-.75,.18,.75),(0,-.22,0),.72);cyl((.72,.2,1.05),.045,.6,steel(),(0,.25,0));cyl((.83,.2,1.42),.09,.36,m(YEL),(0,.25,0))
  cyl((.98,-.45,.11),.11,.36,m(BLUE),(0,pi/2,.5));cyl((.7,-.6,.11),.03,.34,steel(),(0,pi/2,.5))
@scene
def cool():
  box((0,.2,1.15),(1.9,.46,.66),m('#f7f4ec',.3),b=.12);box((0,-.05,.92),(1.6,.05,.08),rub(),(.4,0,0));box((.65,-.04,1.25),(.24,.02,.07),m('#38c0a0',emit=2))
  for i in range(3):tube([(-.5+i*.5,-.1,.8),(-.6+i*.5,-.25,.6),(-.42+i*.5,-.35,.42),(-.55+i*.5,-.45,.22)],.035,m('#3fa6e6',.2))
  for a in range(3):
    q=a*pi/3;box((1.05,-.45,.32),(.5,.05,.05),m('#6fc3f2',.2),(0,q,0),.02)
@scene
def scooter():
  for x in(-.72,.72):cyl((x,0,.27),.27,.16,rub(),Y);cyl((x,0,.27),.14,.18,steel(),Y)
  box((-.05,0,.36),(.9,.34,.12),m(TEAL),b=.05);ball((-.6,0,.58),.42,m(TEAL),(1.05,.52,.72));box((-.48,0,.9),(.72,.34,.13),rub(),b=.06)
  box((.52,0,.72),(.12,.46,.78),m(TEAL),(0,-.22,0),.05);tube([(.72,0,.3),(.5,0,1.2)],.05,steel());tube([(.46,-.36,1.28),(.5,0,1.22),(.46,.36,1.28)],.035,rub());ball((.66,0,1.12),.13,m('#fff0b8',emit=2),(.6,1,1));ball((.72,0,.52),.33,m(TEAL),(1,.36,.55))
  box((-.86,0,1.28),(.62,.56,.58),m(YEL),b=.06);box((-.86,-.285,1.3),(.3,.02,.12),m(CREAM))
@scene
def auto():
  for x,y in((.9,0),(-.6,-.42),(-.6,.42)):cyl((x,y,.24),.24,.14,rub(),Y);cyl((x,y,.24),.11,.16,steel(),Y)
  plate([(-1.0,.3),(1.0,.3),(1.08,.62),(.92,.82),(.45,.84),(.4,.52),(-.1,.52),(-.12,.86),(-1.0,.86)],0,.86,m(GRN),.05);plate([(-1.04,1.42),(-.98,1.6),(.55,1.62),(.82,1.42)],0,.9,m(YEL),.05);box((-1.0,0,1.15),(.06,.92,.6),m(YEL));
  for y in(-.44,.44):tube([(.98,y,.82),(.74,y,1.44)],.03,rub(),bez=False);tube([(-.1,y,.86),(-.1,y,1.44)],.03,rub(),bez=False)
  box((.88,0,1.12),(.03,.82,.54),glass(),(0,-.38,0),.01);box((-.55,0,.94),(.6,.76,.12),m('#5a2f16'),b=.05);ball((1.1,-.0,.66),.1,m('#fff0b8',emit=2))
@scene
def parcels():
  k=lambda:m('#c8935a',.75);t=lambda:m('#e6c48f',.5)
  for p,s,r in(((-.45,.1,.36),(.95,.72,.72),.1),((.55,.0,.28),(.72,.66,.56),-.15),((-.35,.08,.98),(.62,.52,.5),-.12),((.98,-.52,.16),(.42,.36,.32),.3)):
    box(p,s,k(),(0,0,r),.025);box((p[0],p[1],p[2]),(s[0]*.2,s[1]+.012,s[2]+.012),t(),(0,0,r),.02)
  box((-.55,-.27,.42),(.26,.02,.2),paper(),(0,0,.1))
@scene
def pot():
  lathe([(0,.0),(.45,.02),(.62,.2),(.66,.5),(.7,.52),(.67,.54),(.6,.5),(.58,.42),(0,.40)],copper(),(0,0,.28));cyl((0,0,.68),.59,.04,m('#d9731c',.25))
  for i in range(16):
    a=rnd.random()*6.3;r=rnd.random()*.45;ball((r*math.cos(a),r*math.sin(a),.71),.05+.03*rnd.random(),m([GRN,RED,YEL,CREAM][i%4],.3))
  for s in(-1,1):ring((s*.74,0,.74),.13,.035,brass(),(pi/2,0,0))
  cyl((0,0,.13),.42,.16,rub());
  for i in range(10):a=i*.628;ball((.3*math.cos(a),.3*math.sin(a),.24),.05,m('#4aa0ff',emit=3),(.7,.7,1.4))
  tube([(.2,-.1,.72),(.6,-.2,1.25),(.92,-.25,1.55)],.035,steel());cyl((1.05,.35,.2),.2,.4,m(RED));cyl((1.05,.35,.42),.21,.06,m(CREAM));cyl((-1.05,.25,.16),.17,.32,m(YEL));cyl((-1.05,.25,.34),.18,.05,m(CREAM))
@scene
def cake():
  cyl((0,0,.08),.95,.05,m(CREAM,.2));cyl((0,0,.03),.4,.1,m(CREAM,.2));cyl((0,0,.34),.72,.46,m('#f4b8c4',.6),b=.06);cyl((0,0,.74),.48,.38,m(CREAM,.6),b=.06)
  for i in range(18):a=i*pi/9;ball((.72*math.cos(a),.72*math.sin(a),.14),.075,m('#fff4e4',.6))
  for i in range(12):a=i*pi/6;ball((.48*math.cos(a),.48*math.sin(a),.92),.065,m('#f4b8c4',.6));
  for i in range(5):a=i*1.256+.3;ball((.24*math.cos(a),.24*math.sin(a),.99),.085,m('#c81e2e',.2))
  cyl((0,0,1.1),.035,.32,m(BLUE));ball((0,0,1.33),.055,m('#ffb43a',emit=6),(.8,.8,1.6))
@scene
def clean():
  lathe([(0,0),(.4,0),(.5,.6),(.54,.63),(.5,.63),(.46,.55),(0,.55)],m(BLUE),(-.35,0,0));ring((-.35,0,.62),.52,.022,steel(),(.9,0,0),pi,2*pi)
  for i in range(16):a=rnd.random()*6.3;r=rnd.random()*.36;ball((-.35+r*math.cos(a),r*math.sin(a),.6+rnd.random()*.1),.07+.06*rnd.random(),m('#f3fbff',.08))
  cyl((.55,.15,1.0),.045,1.7,wood(),(0,.18,0));lathe([(.05,.0),(.12,-.1),(.3,-.55),(.0,-.55)],m(YEL,.8),(.4,.15,.62),(0,.18,0));lathe([(.13,-.09),(.15,-.13),(.15,-.17)],m(RED),(.4,.15,.62),(0,.18,0))
  cyl((1.05,-.25,.28),.17,.56,m(GRN));cyl((1.05,-.25,.62),.07,.14,m(CREAM));box((.98,-.25,.74),(.3,.12,.1),m(RED));box((.4,-.55,.1),(.46,.3,.18),m(YEL,.9),(0,0,.3),.05)
@scene
def plant():
  lathe([(0,0),(.36,0),(.48,.5),(.54,.5),(.54,.62),(.48,.62),(.46,.56),(0,.56)],m('#c4592c',.7));cyl((0,0,.56),.45,.03,m('#3d2415',.95))
  for i,(a,l,b) in enumerate([(0,.9,.35),(1.1,.8,.55),(2.2,.85,.45),(3.2,.8,.5),(4.2,.9,.4),(5.3,.75,.6),(.6,1.05,.15),(3.7,1.05,.12)]):
    d=V((math.cos(a),math.sin(a),0));tip=V((0,0,.6))+d*l*b*1.1+V((0,0,l*(1-b*.4)));tube([(0,0,.55),V((0,0,.6))+d*l*b*.35+V((0,0,l*.55)),tip],.022,m('#2d6e35'));ball(tip,.2,m([GRN,'#3aa35c'][i%2],.35),(1.35,.62,.16),(0,-.5+b,a))
  lathe([(0,0),(.24,0),(.24,.4),(.2,.44),(0,.44)],m(TEAL),(1.05,-.1,0));tube([(1.25,-.1,.12),(1.5,-.1,.4),(1.62,-.1,.56)],.045,m(TEAL));ring((.86,-.1,.26),.17,.03,m(TEAL),(pi/2,0,0),pi/2,3*pi/2)
@scene
def gate():
  for x in(-.95,.95):box((x,0,.62),(.3,.3,1.24),m('#d9a566',.8),b=.03);box((x,0,1.28),(.4,.4,.1),m(CREAM));ball((x,0,1.45),.13,m('#ffe29a',emit=2))
  for z in(.2,1.0):box((0,0,z),(1.6,.06,.07),m(INK,.4))
  for i in range(9):cyl((-.7+i*.175,0,.62),.024,1.05,m(INK,.4));ball((-.7+i*.175,0,1.18),.04,brass())
  plate([(-.36,.98),(0,1.1),(.36,.98),(.36,.62),(0,.26),(-.36,.62)],-.22,.1,m(BLUE),.03);tube([(-.15,-.31,.66),(-.03,-.31,.54),(.18,-.31,.82)],.045,m(CREAM),bez=False)
@scene
def shop():shopfront()
@scene
def shut():
  shopfront('#5b6a8c',CREAM,True);o=ball((-1.35,.3,1.62),.17,m('#ffd76a',emit=.9));box((-.55,-.12,.92),(.4,.03,.24),m(YEL),(0,.1,0),.02)
@scene
def ledger():
  box((-.35,0,.08),(1.25,.95,.13),m(BLUE),(0,0,.12),.03);box((-.35,0,.17),(1.15,.88,.08),paper(),(0,0,.12),.02);box((-.35,0,.24),(1.25,.95,.05),m(BLUE),(0,0,.12),.02);box((-.32,.03,.36),(1.05,.8,.16),m(RED),(0,0,-.1),.03)
  box((.18,.12,.90),(.74,.1,1.0),m(INK,.4),(-.3,0,-.12),.06);box((.17,.05,1.24),(.58,.03,.2),m('#bfe8c8',.2,emit=.35),(-.3,0,-.12),.02)
  for i in range(3):
    for j in range(4):box((-.0+i*.19-.02*j*0,-.02-.045*j,1.03-j*.155),(.13,.05,.1),m([CREAM,CREAM,ORG][i],.5),(-.3,0,-.12),.025)
  for k,(x,y,n) in enumerate([(.95,-.2,6),(1.25,.05,3),(.85,.28,9)]):
    for i in range(n):cyl((x+.01*(i%2),y,.03+i*.055),.17,.05,brass())
@scene
def phone():
  box((-.1,0,.86),(.86,.12,1.62),m(INK,.25),(-.12,0,.2),.09);box((-.12,-.075,.86),(.76,.02,1.46),m('#2a56e0',.2,emit=.7),(-.12,0,.2),.05);cyl((-.13,-.11,1.08),.19,.03,m('#ffd9a0',emit=.6),(pi/2-.12,0,.2));cyl((-.25,-.02,.42),.1,.05,m(GRN,emit=1),(pi/2-.12,0,.2));cyl((.07,.05,.42),.1,.05,m(RED,emit=1),(pi/2-.12,0,.2))
  ring((-.1,.1,.95),.98,.05,m(RED),(pi/2,0,.2),.15,pi-.15)
  for s in(-1,1):cyl((-.1+s*.94,.1+s*.18,1.02),.2,.2,rub(),(0,pi/2,.2))
  tube([(-1.02,-.1,.9),(-.98,-.4,.6),(-.72,-.45,.52)],.03,rub());ball((-.68,-.45,.52),.07,m(RED));box((1.05,-.3,1.62),(.7,.1,.42),m(GRN),(0,0,.1),.12)
  for i in range(3):ball((.87+i*.18,-.37,1.62),.045,paper())
@scene
def laptop():
  box((0,-.1,.07),(1.9,1.2,.1),steel(),b=.05);box((0,-.02,.125),(1.65,.62,.02),rub(),b=.01)
  for r in range(4):
    for c in range(11):box((-.73+c*.146,-.26+r*.14,.14),(.12,.11,.03),m('#3a3f4c'),b=.015)
  box((0,-.52,.125),(.5,.26,.012),m('#aeb3bd',.3,1),b=.005);box((0,.62,.78),(1.9,.08,1.3),steel(),(-.2,0,0),.05);box((0,.565,.78),(1.76,.02,1.16),m('#142044',.2,emit=.6),(-.2,0,0),.02)
  for i,(x,w,c) in enumerate([(-.5,.5,ORG),(-.25,.8,'#5fa0ff'),(-.3,.7,'#6fe09a'),(.05,.55,YEL),(-.55,.4,'#5fa0ff'),(-.2,.9,CREAM)]):box((x,.54+.036*(2.5-i)*1.0,1.2-i*.155),(w,.02,.06),m(c,emit=2.2),(-.2,0,0),.01)
  cyl((1.25,-.3,.2),.17,.4,m(ORG));cyl((1.25,-.3,.40),.14,.02,m('#4a2412',.2));ring((1.42,-.3,.2),.1,.03,m(ORG),(pi/2,0,0))
@scene
def plan():
  box((0,.05,.05),(2.1,1.35,.04),m('#1f4fb0',.7),(0,0,.08),.01);w=lambda:m('#eaf2ff',emit=.4)
  for x,y,a,b in((0,.45,1.5,.03),(0,-.35,1.5,.03),(-.75,.05,.03,.8),(.75,.05,.03,.8),(.1,.18,.03,.52),(-.35,-.05,.8,.03),(.45,.1,.6,.03)):box((x,y,.078),(a,b,.01),w(),(0,0,.08),.003)
  for x,y,sx,sy,h,c in((-.35,.28,.62,.4,.55,CREAM),(.42,.1,.5,.6,.85,ORG)):box((x,y,.08+h/2),(sx,sy,h),m(c,.7),(0,0,.08),.02);box((x,y,.1+h),(sx+.08,sy+.08,.05),m(INK),(0,0,.08),.015);[box((x-.12+q*.24,y-sy/2-.005,.3+z*.28),(.12,.02,.14),m('#ffd878',emit=1.5),(0,0,.08),.01) for q in(0,1) for z in range(int(h/.4))]
  cyl((-.2,-.62,.15),.05,1.1,m(YEL),(0,pi/2,.15),n=6);cyl((.39,-.535,.15),.05,.16,m('#e9c79a'),(0,pi/2,.15),r2=.008,n=24);cyl((1.05,.45,.13),.11,1.0,m('#dfe9ff',.7),(pi/2,0,.35))
@scene
def camera():
  box((0,0,.62),(1.5,.6,.95),m(INK,.45),b=.1);box((0,0,.66),(1.52,.62,.4),m('#7a4326',.7),b=.05);box((-.05,0,1.17),(.52,.46,.24),m(INK,.4),b=.07);cyl((.52,0,1.14),.13,.12,m(RED));cyl((-.55,0,1.13),.14,.1,steel())
  cyl((-.05,-.44,.62),.43,.36,rub(),Y);cyl((-.05,-.66,.62),.39,.16,m(INK,.3),Y);cyl((-.05,-.72,.62),.31,.08,m('#16306e',.03,coat=1),Y);cyl((-.05,-.765,.62),.14,.02,m('#5a86ff',.03,emit=.4),Y);ring((-.05,-.74,.62),.39,.025,steel(),Y);ball((-.16,-.79,.75),.04,m('#ffffff',emit=2));box((.5,-.31,1.0),(.26,.04,.14),m('#fff7da',emit=1.5))
  tube([(-.76,0,.9),(-1.15,-.1,.6),(-1.2,-.4,.1),(-.7,-.75,.05),(-.2,-.95,.05)],.045,m(YEL,.7))
@scene
def sewing():
  box((0,0,.09),(2.0,.66,.18),wood(),b=.04);k=m('#151a26',.18,coat=1);box((0,0,.24),(1.7,.5,.12),k,b=.05);box((.6,0,.72),(.36,.36,.9),k,b=.12);box((-.02,0,1.12),(1.45,.32,.32),k,b=.14);box((-.62,0,.92),(.26,.3,.5),k,b=.1);cyl((-.62,0,.58),.02,.34,steel());box((-.62,-.02,.42),(.16,.12,.03),steel(),b=.01)
  cyl((.92,0,1.0),.34,.09,brass(),X);cyl((.98,0,1.0),.09,.1,k,X);cyl((.1,0,1.42),.09,.26,m(RED));cyl((.1,0,1.3),.12,.03,steel());box((-.05,-.17,1.12),(.8,.01,.05),brass(),b=.004)
  tube([(.1,0,1.5),(-.35,-.05,1.36),(-.62,-.1,1.2),(-.62,-.03,.6)],.008,m(RED));box((-.75,-.35,.33),(1.0,.75,.03),m(PLUM,.8),(-.12,0,.1),.01);box((-.78,-.7,.16),(1.0,.05,.36),m(PLUM,.8),(0,0,.1),.02);box((-.77,-.735,.06),(1.0,.05,.07),m(YEL,.6),(0,0,.1),.02)
@scene
def mirror():
  cyl((-.35,.1,.06),.42,.1,brass());cyl((-.35,.1,.3),.05,.45,brass());cyl((-.35,.05,1.05),.6,.09,brass(),Y);cyl((-.35,-.0,1.05),.53,.05,m('#cfe8f4',.03,coat=1),Y);tube([(-.62,-.035,1.15),(-.45,-.035,1.35)],.018,m('#ffffff',emit=1.5))
  cyl((.55,-.15,.22),.12,.42,m(PLUM));cyl((.55,-.15,.52),.085,.2,brass());lathe([(0,0),(.085,0),(.085,.2),(.04,.3),(0,.3)],m(RED,.25),(.9,-.35,.42));cyl((.9,-.35,.22),.1,.42,m(INK));cyl((.95,.25,.3),.2,.6,m('#f4b8c4'));cyl((.95,.25,.66),.21,.1,m(CREAM))
  for i,c in enumerate((CREAM,YEL,'#f4b8c4')):tube([(.95+(i-1)*.1,.25,.7),(.95+(i-1)*.2,.25,1.2)],.03,wood());ball((.95+(i-1)*.22,.25,1.28),.1,m('#3a2016',.9),(.8,.8,1.3))
  ring((.05,-.62,.05),.1,.028,m(RED));ring((-.2,-.62,.05),.1,.028,m(RED));tube([(-.13,-.57,.06),(.32,-.3,.06)],.028,steel());tube([(.0,-.54,.07),(-.02,-.2,.07)],.028,steel())
@scene
def board():
  box((-.1,.2,.98),(2.1,.1,1.25),wood(),(-.08,0,0),.04);box((-.1,.13,.98),(1.92,.04,1.07),m('#1f4d3c',.85),(-.08,0,0),.01);w=m('#f6f4e8',emit=.7)
  cu=bpy.data.curves.new('v','FONT');cu.body='A B C';cu.size=.42;cu.align_x='CENTER';cu.extrude=.006;cu.materials.append(w);cu.font=bpy.data.fonts.load(os.environ['FONT']);o=bpy.data.objects.new('v',cu);C.objects.link(o);o.location=(-.1,.07,1.08);o.rotation_euler=(pi/2-.08,0,0);tube([(-.8,.12,.72),(-.45,.12,.8),(-.1,.12,.7),(.3,.12,.79),(.6,.12,.72)],.016,w)
  for i,(c,r) in enumerate(((RED,.1),(YEL,-.08),(BLUE,.05))):box((.75,-.45,.08+i*.15),(.75,.52,.14),m(c),(0,0,r),.025);box((.75,-.465,.08+i*.15),(.72,.51,.1),paper(),(0,0,r),.01)
  ball((.75,-.45,.62),.15,m('#c8281e',.25),(1,1,.92));tube([(.75,-.45,.74),(.78,-.45,.84)],.014,dwood());cyl((-.85,-.4,.17),.15,.34,m(TEAL));[cyl((-.88+i*.07,-.4,.44),.022,.4,m(c),(0,.1*(i-1),0)) for i,c in enumerate((YEL,RED,BLUE))]
@scene
def clinic():
  box((-.25,.1,.5),(1.45,.62,.9),m('#f7f4ec',.4),b=.1);box((-.25,.1,.98),(.6,.1,.06),rub());tube([(-.5,.1,.94),(-.48,.1,1.16),(-.02,.1,1.16),(0,.1,.94)],.045,rub());box((-.25,-.23,.52),(.5,.05,.16),m(GRN,emit=.1),b=.02);box((-.25,-.23,.52),(.16,.056,.5),m(GRN,emit=.1),b=.02)
  tube([(.62,-.2,1.3),(.7,-.4,.8),(.95,-.5,.35),(1.2,-.4,.7),(1.18,-.2,1.3)],.035,m(TEAL));tube([(.95,-.5,.35),(.9,-.62,.12),(.6,-.72,.08)],.035,m(TEAL));cyl((.5,-.74,.08),.15,.08,steel());[ball((x,-.2,1.33),.05,steel()) for x in(.62,1.18)]
  cyl((1.05,.3,.22),.17,.44,m(ORG,.3));cyl((1.05,.3,.49),.18,.12,m(CREAM));ball((-1.1,-.5,.08),.1,m(RED,.3),(1.7,1,.9))
@scene
def party():
  for x,z,c,s in((-.58,1.16,RED,.31),(.0,1.36,YEL,.33),(.52,1.12,BLUE,.30)):ball((x,.15,z),s,m(c,.15,coat=.6),(1,1,1.18));cyl((x,.15,z-s*1.2),.04,.06,m(c),r2=.015);tube([(x,.15,z-s*1.2),(x*.6,.1,z-.62),(0,0,.45)],.009,m(INK))
  box((0,0,.27),(.62,.52,.5),m(TEAL),b=.03);box((0,0,.27),(.13,.535,.515),m(YEL),b=.02);box((0,0,.54),(.68,.58,.09),m(TEAL),b=.03);[ring((s*.13,0,.66),.12,.03,m(YEL),(pi/2,0,0)) for s in(-1,1)]
  for i in range(11):x=-1.25+i*.1;ball((-1.15+.035*math.sin(i),-.1,.14+i*.1),.075,m([YEL,ORG][i%2],.8));ball((1.15-.035*math.sin(i),-.1,.14+i*.1),.075,m([ORG,YEL][i%2],.8))
  for i in range(16):box((-1+rnd.random()*2,-.3-rnd.random()*.45,.02),(.07,.05,.012),m([RED,YEL,BLUE,GRN][i%4]),(0,0,rnd.random()*3),.004)
@scene
def build():
  bk=lambda:m('#b8482a',.85)
  for r in range(4):
    for c in range(4-(r==3)*2):box((-1.0+c*.42+(.21 if r%2 else 0),.2,.12+r*.21),(.39,.34,.18),bk(),b=.02);
  for r in range(3):box((-.28,.2,.225+r*.21),(1.85-.1*r,.3,.03),m('#cfc6b4',.9),b=.005)
  lathe([(.40,0),(.41,.04),(.38,.14),(.3,.3),(.16,.4),(0,.43)],m(YEL,.25),(.75,-.28,.12));cyl((.75,-.28,.12),.5,.04,m(YEL,.25));box((.75,-.28,.42),(.1,.74,.1),m(YEL,.25),b=.05);
  plate([(-.24,0),(.24,0),(0,-.6)],0,.02,steel(),.005).matrix_world=Matrix.LocRotScale(V((-.45,-.5,.06)),__import__('mathutils').Euler((0,0,-.9)),V((1,1,1)));tube([(-.45,-.5,.07),(-.6,-.38,.16),(-.68,-.32,.16)],.025,steel());cyl((-.84,-.2,.16),.055,.34,wood(),(0,pi/2,2.47))
@scene
def loud():
  lathe([(.12,-.1),(.16,0),(.2,.3),(.34,.75),(.62,1.12),(.66,1.12),(.62,1.08),(.3,.72),(.12,.3),(0,.25)],m(RED,.3),(-.45,0,.72),(0,1.3,0));ring((.63,0,1.02),.64,.045,m(CREAM),(0,1.3,0));cyl((-.62,0,.675),.22,.42,m(CREAM),(0,1.3,0));cyl((-.84,0,.62),.23,.08,m(RED),(0,1.3,0));box((-.42,0,.36),(.17,.17,.56),rub(),(0,-.18,0),.05);ring((-.3,0,.48),.15,.028,rub(),(pi/2,0,0))
  for i,r in enumerate((.32,.52,.72)):ring((.85,0,1.08),r,.035,m(YEL,emit=.5),(pi/2,-.27,0),-.55,.55)
  ball((.72,0,1.05),.12,brass())
@scene
def scales():
  cyl((0,0,.06),.5,.1,brass());cyl((0,0,.13),.3,.06,brass());cyl((0,0,.8),.055,1.3,brass());ball((0,0,1.5),.1,brass());tube([(-.95,0,1.32),(-.4,0,1.44),(0,0,1.4),(.4,0,1.44),(.95,0,1.32)],.04,brass())
  for s in(-1,1):
    for a in range(3):tube([(s*.95,0,1.3),(s*.95+.34*math.cos(a*2.09+.5),.34*math.sin(a*2.09+.5),.66)],.009,steel(),bez=False)
    lathe([(0,0),(.2,.03),(.38,.13),(.36,.14),(.2,.05),(0,.03)],brass(),(s*.95,0,.54))
  for i in range(2):box((.0+.0*i,-.62,.07+i*.13),(.8,.46,.12),m([PLUM,TEAL][i]),(0,0,.1-.2*i),.025)
@scene
def chai():
  lathe([(0,0),(.3,.0),(.3,.03),(.2,.05),(.27,.1),(.36,.62),(.38,.64),(.35,.64),(.25,.12),(0,.10)],m('#c9702a',.06,coat=1),(-.35,-.05,.06));lathe([(.335,.5),(.36,.62),(.385,.64),(.36,.655),(.33,.62),(.31,.5)],m('#f3fafb',.05,coat=1),(-.35,-.05,.068));lathe([(0,.12),(.245,.12),(.32,.52),(0,.52)],m('#b5682c',.15),(-.35,-.05,.06));cyl((-.35,-.05,.045),.56,.05,m(CREAM,.2),r2=.62)
  k=m(TEAL,.25);lathe([(0,0),(.42,0),(.5,.2),(.46,.5),(.3,.68),(.22,.72),(0,.72)],k,(.72,.3,.0));lathe([(.24,.0),(.22,.06),(.05,.12),(0,.12)],k,(.72,.3,.72));ball((.72,.3,.9),.06,brass());tube([(.35,.25,.3),(.08,.2,.45),(.0,.18,.72)],.07,k);tube([(.4,.3,.7),(.45,.3,1.18),(.98,.3,1.18),(1.05,.3,.7)],.035,brass())
  for x,y,z,r in((.35,-.55,.05,0),(.6,-.6,.05,1),(.47,-.52,.13,2)):cyl((x,y,z),.17,.07,m('#c98a4a',.8),b=.03);[ball((x+.08*math.cos(q*2+r),y+.08*math.sin(q*2+r),z+.035),.014,m('#7a4a22')) for q in range(3)]
  for s in(-1,1):tube([(-.35+s*.09,-.05,.72),(-.35+s*.16,-.05,.9),(-.35+s*.04,-.05,1.06),(-.35+s*.12,-.05,1.24)],.018,m('#ffffff',.9,emit=.5))
def shoot(n):
  k={'phone':.84,'party':.95,'shop':.95,'shut':.95}.get(n,1)  # tall ones a little smaller, to keep clear of the edges
  if k!=1:
    e=bpy.data.objects.new('all',None);C.objects.link(e)
    for o in list(C.objects):
      if o is not e:o.parent=e
    e.scale=(k,k,k)
  bpy.context.view_layer.update()
  me=bpy.data.meshes.new('g');me.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]);g=add(me,m('#ffffff',.9));g.is_shadow_catcher=True
  for p,e,s,c in(((-3.2,-3.6,5.2),430,2.2,(1,.86,.68)),((4.2,-3.2,2.6),130,3,(.72,.83,1)),((1.5,4,3.6),330,1.6,(1,.74,.45))):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=s;l.color=c;o=bpy.data.objects.new('l',l);C.objects.link(o);o.location=p;o.rotation_euler=(V((0,0,.7))-V(p)).to_track_quat('-Z','Y').to_euler()
  w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.93,.84,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
  cam=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',cam);C.objects.link(o);sc.camera=o;cam.lens=62;p=V((1.5,-7.2,2.7));lk=V((.08,0,.80));o.location=p;o.rotation_euler=(lk-p).to_track_quat('-Z','Y').to_euler();cam.sensor_width=30
  sc.render.engine='CYCLES';y=sc.cycles;y.samples=SPP;y.use_denoising=True;y.max_bounces=6;y.sample_clamp_indirect=5;sc.render.film_transparent=True;sc.render.resolution_x=W;sc.render.resolution_y=H;sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.exposure=-.12
  sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=OUT+'/'+n+'.png';bpy.ops.render.render(write_still=True)
for n,f in S.items():
  n=n.rstrip('_')
  if A.get('only') and n not in A['only'].split(','):continue
  try:reset();f();shoot(n);print('DONE',n,flush=True)
  except Exception as e:print('FAIL',n,repr(e),flush=True)
