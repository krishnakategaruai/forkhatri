# The elder brother and his family as a lit 3D set. python family.py scene=house out=dir [w= h= spp=] [mode=full|layers]
import sys,os,math
src=open(os.environ['SP']+'/film/things.py').read().split('def spanner(')[0]
_a=sys.argv; sys.argv=[_a[0]]+[x for x in _a[1:]]+([] if any(x.startswith('out=') for x in _a) else ['out=/tmp'])
exec(src)
rnd=random.Random(5); sin,cos=math.sin,math.cos
W,H,SPP=int(A.get('w',540)),int(A.get('h',960)),int(A.get('spp',24))
SK=['#a8693d','#bb7c4e','#87502d','#c78c5e']
def group(f,loc=(0,0,0),rz=0,s=1):
  before=set(C.objects); f(); e=bpy.data.objects.new('g',None); C.objects.link(e); new=[o for o in C.objects if o not in before and o is not e]
  for o in new:
    if o.parent is None:o.parent=e
  e.location=loc;e.rotation_euler=(0,0,rz);e.scale=(s,)*3;return new
def surf(fn,nu,nv,mt,thick=0):
  vs=[fn(i/nu,j/nv) for i in range(nu+1) for j in range(nv+1)];k=nv+1
  fs=[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(nu) for j in range(nv)]
  me=bpy.data.meshes.new('s');me.from_pydata(vs,[],fs);me.validate();o=add(me,mt,sm=True)
  if thick:q=o.modifiers.new('t','SOLIDIFY');q.thickness=thick;q.offset=0
  return o
cloth=lambda c:m(c,.72,coat=0)
skin=lambda c:m(c,.5,coat=.12)
def limb(a,b,c,r0,r1,mt):  # a smooth tapered arm or leg
  n=20;pts=[]
  for i in range(n+1):
    t=i/n;pts.append(V(a)*(1-t)**2+V(b)*2*t*(1-t)+V(c)*t*t)
  cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=8;cu.use_fill_caps=True;s=cu.splines.new('POLY');s.points.add(n)
  for i,(q,p) in enumerate(zip(s.points,pts)):q.co=(*p,1);q.radius=r0+(r1-r0)*i/n
  cu.materials.append(mt);o=bpy.data.objects.new('t',cu);C.objects.link(o);return o
EYES=[]
def head(sk,hair,z,look=0,g='m',old=0,mus=0,glasses=0,sad=0,beard=0,tilt=0,flowers=0,bob=0):
  hc=m(hair,.55,coat=.25);S=skin(sk);dk=m('#1a100c',.12,coat=1)
  def f():
    ball((0,0,0),.235,S,(1,.93,1.07));0
    for x in(-1,1):ball((x*.232,.01,-.02),.05,S,(.5,.8,1.1))
    lx=look*.02
    for x in(-1,1):
      e=ball((x*.083+lx,-.212,.018),.031,dk,(.92,.5,1.18));EYES.append(('o',e));h=ball((x*.083+lx+.009,-.2285,.031),.008,m('#ffffff',.3,emit=1.2));EYES.append(('o',h))
      c=tube([(x*.083+lx-.034,-.215,.012),(x*.083+lx,-.229,.0),(x*.083+lx+.034,-.215,.012)],.0065,dk);EYES.append(('c',c))
      s=.012 if not sad else -.02
      tube([(x*.045+lx,-.212,.088-(-s if sad else 0)*1),(x*.085+lx,-.216,.1),(x*.125+lx,-.196,.09-(.02 if sad else 0))],.0115,hc)
      ball((x*.135,-.172,-.052),.045,m('#d9694a',.6,coat=0),(1,.3,.7)).active_material=blush(sk)
    ball((lx,-.232,-.028),.028,S,(1,1,.95))
    if sad:tube([(-.04+lx,-.213,-.128),(lx,-.222,-.112),(.04+lx,-.213,-.128)],.009,m('#7a2d20'))
    else:
      # an open smile: a dark crescent with teeth in it
      def sm(u,v):
        x=(u-.5)*.15;top=-.088+.012*(2*u-1)**2*2;bot=-.088-.062*(1-(2*u-1)**2)**.6;z=top+(bot-top)*v;return (x+lx*.8,-(max(.0,.232**2-x*x-(z*.92)**2))**.5*.965-.006,z)
      surf(sm,16,6,m('#6b1f1a',.5))
      def te(u,v):
        x=(u-.5)*.122;top=-.086+.012*(2*u-1)**2*2;bot=top-.021*(1-(2*u-1)**2*.6);z=top+(bot-top)*v;return (x+lx*.8,-(max(.0,.232**2-x*x-(z*.92)**2))**.5*.965-.0095,z)
      surf(te,12,3,m('#fffaf2',.35))
    if mus:
      for x in(-1,1):tube([(lx,-.234,-.063),(x*.045+lx,-.236,-.066),(x*.088+lx,-.212,-.076),(x*.112+lx,-.192,-.062)],.0165,hc)
    if beard:ball((0,-.03,-.12),.2,hc,(1.03,.93,.72))
    # hair
    if g=='m':
      def cap(u,v):
        a=u*2*pi;front=.5+.5*cos(a-(-pi/2));lim=1.62-.72*front**1.6;p=v*lim;r=.252;w=.012*sin(a*5+1)*v;return (r*sin(p)*cos(a)*1.0,r*sin(p)*sin(a)*.96+.012,r*1.1*cos(p)+.012+w)
      surf(cap,64,18,hc,.02);ball((.05,-.12,.2),.09,hc,(1.5,.9,.62),(0,.25,0));ball((-.075,-.1,.205),.09,hc,(1.3,.9,.6),(0,-.2,0))
      for x in(-1,1):tube([(x*.226,-.06,.07),(x*.232,-.055,.0),(x*.222,-.06,-.05)],.014,hc)
    else:
      def cap(u,v):
        a=u*2*pi;front=.5+.5*cos(a-(-pi/2));part=math.exp(-((a-1.5*pi)/.22)**2);lim=1.95-1.12*front**1.3-.22*part;p=v*lim;r=.25;return (r*sin(p)*cos(a)*1.02,r*sin(p)*sin(a)*.97+.012,r*1.09*cos(p)+.01)
      surf(cap,72,18,hc,.022)
      ball((0,.235,-.02),.115,hc,(1.1,.8,1))
      if flowers:
        for i in range(11):
          a=pi*(-.12+1.24*i/10);ball((.135*cos(a),.2+.02*sin(a),-.02+.13*sin(a)),.03,m('#fffdf2' if flowers==1 else ('#f39a1c' if i%2 else '#fff8e2'),.8))
      ball((lx,-.233,.075),.0145,m('#b3121c',.4),(1,.4,1))
      for x in(-1,1):ball((x*.24,-.015,-.075),.02,brass());ball((x*.242,-.015,-.108),.026,brass(),(1,1,.8))
    if glasses:
      gm=m('#2c1d14',.3,coat=.6)
      for x in(-1,1):ring((x*.083+lx,-.238,.018),.058,.0075,gm,(pi/2,0,0));tube([(x*.14+lx,-.232,.025),(x*.2,-.13,.03),(x*.236,.0,.02)],.006,gm,bez=False)
      tube([(-.027+lx,-.242,.024),(lx,-.247,.032),(.027+lx,-.242,.024)],.007,gm)
  group(f,(0,0,z),0,1); e=[o for o in C.objects if o.name.startswith('g')][-1]; e.rotation_euler=(0,tilt,look*.16)
BL={}
def blush(sk):
  if sk in BL and BL[sk].name in bpy.data.materials:return BL[sk]
  c=hexc(sk);r=hexc('#e0694a');a=bpy.data.materials.new('bl');a.use_nodes=True;b=a.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*[c[i]*.72+r[i]*.28 for i in range(3)],1);b.inputs['Roughness'].default_value=.55;BL[sk]=a;return a
def man(sk=SK[0],top='#b8342a',bottom='#f6efe0',hair='#1c1210',L=((-.36,-.02,1.0),(-.33,-.12,.78)),R=((.36,-.02,1.0),(.33,-.12,.78)),shirt=0,sit=0,hold=None,trim='#e9b23c',step=0,**h):
  c=cloth(top);b=cloth(bottom);S=skin(sk);zz=-.42 if sit else 0
  sh=m('#4a2a18',.35,coat=.5)
  if sit:
    for x in(-1,1):limb((x*.1,0,.62),(x*.13,-.5,.68),(x*.13,-.44,.1),.105,.075,b);ball((x*.13,-.5,.05),.08,sh,(.85,1.6,.62))
  else:
    for i,x in enumerate((-1,1)):
      d=(step*.2 if i else -step*.2);limb((x*.095,0,.75),(x*.105,d*.3,.45),(x*.115,d,.1),.1,.078,b);ball((x*.115,d-.05,.055),.082,sh,(.85,1.6,.66))
  lo=.62 if shirt else .46
  if sit:lo=.93
  pr=[(0,lo),(.225,lo),(.24,lo+.02),(.222,.9),(.215,1.05),(.225,1.2),(.2,1.3),(.12,1.36),(.075,1.4),(0,1.4)]
  if sit:pr=[(0,.93),(.24,.93),(.235,1.0)]+pr[4:]
  o=lathe(pr,c);o.scale=(1,.76,1);o.location=(0,0,zz)
  zs=1.27+zz
  if not shirt:
    tube([(0,-.158,1.35+zz),(0,-.176,1.2+zz),(0,-.168,1.02+zz)],.016,m(trim,.4))
    for i in range(3):ball((0,-.187+.004*i,1.27-i*.09+zz),.013,m('#fff7e0',.3))
    ring((0,-.01,1.375+zz),.088,.022,m(trim,.5),(.12,0,0))
    if not sit:
      e=ring((0,0,lo+.03),.236,.012,m(trim,.5));e.scale=(1,.77,1);e.location=(0,0,0)
  else:
    tube([(0,-.158,1.33+zz),(0,-.176,1.15+zz),(0,-.172,.7+zz if not sit else .98+zz)],.006,m('#22406e',.6))
    for x in(-1,1):box((x*.052,-.135,1.355+zz),(.09,.05,.035),c,(.6,x*.5,x*.35),.012)
  cyl((0,0,1.4+zz),.075,.16,S)
  for a,(e,hd) in ((-1,L),(1,R)):
    e=V(e)+V((0,0,zz));hd=V(hd)+V((0,0,zz));sho=V((a*.2,0,zs));mid=sho*.02+e*1.5-(sho+hd)*.26
    sho=V((a*.165,0,zs-.045));limb(sho,mid,hd,.078,.055,c);ball(sho,.0785,c);d=(hd-mid).normalized();ball(hd+d*.035,.058,S,(1,1,1.12));ring(hd+d*.0,.05,.011,m(trim if not shirt else top,.5),d.to_track_quat('Z','Y').to_euler())
  if hold:hold(zz)
  head(sk,hair,1.63+zz,**h)
def woman(sk=SK[1],top='#157a63',border='#f0b43a',blouse='#8c2147',hair='#1c1210',L=((-.36,-.05,1.0),(-.26,-.2,.86)),R=((.36,-.05,1.0),(.26,-.2,.86)),hold=None,**h):
  c=cloth(top);S=skin(sk);g=m(border,.35,.35);B=cloth(blouse)
  def skirt(u,v):
    a=u*2*pi;z=.03+.92*v;fr=max(0,-sin(a));r=.30-.10*v**.8+.0*v;pl=(.016*sin(a*26)*fr+.006*sin(a*13))*(1-v*.55);r+=pl;return(r*cos(a),r*sin(a)*.8,z)
  surf(skirt,220,12,c)
  surf(lambda u,v:tuple(x*(1.012 if i<2 else 1) for i,x in enumerate(skirt(u,v*.085))),220,2,g)
  o=lathe([(0,.86),(.185,.86),(.178,.95),(.185,1.06),(.2,1.18),(.18,1.29),(.11,1.35),(.07,1.39),(0,1.39)],B);o.scale=(1,.78,1)
  # pallu: across the chest, over the left shoulder, down the back
  def body(z):
    return .205 if z<1.15 else .205-(z-1.15)*.12
  def pal(u,v):
    w=(v-.5)
    if u<.5:
      t=u/.5;a=-.12*pi-.62*pi*t;z=.93+.33*t**1.25+w*(.24-.06*t);rr=.222+.012*sin(v*22)*.35
      rr=rr if z<1.2 else rr-(z-1.2)*.42;return(rr*cos(a)*1.0,rr*sin(a)*.86-.005,z)
    t=(u-.5)/.5;x=-.135+w*.10-.03*t
    if t<.18:q=t/.18;return(x-w*.02,-.13+.24*q,1.31+.055*sin(q*pi)-abs(x+.13)*.3)
    q=(t-.18)/.82;return(x-.10*q+w*.2*q,.12+.10*min(1,q*2.4),1.31-.72*q)
  surf(pal,60,16,c,.012)
  for v0 in(.03,.97):surf(lambda u,v:tuple(V(pal(u,v0+(v-.5)*.10))+V((0,-.008 if u<.55 else .004,.004))),60,2,g,.012)
  cyl((0,0,1.4),.066,.16,S);ring((0,-.02,1.36),.082,.0095,brass(),(.35,0,0));ball((0,-.105,1.325),.02,brass())
  for a,(e,hd) in ((-1,L),(1,R)):
    e=V(e);hd=V(hd);sho=V((a*.175,0,1.25));mid=e*1.5-(sho+hd)*.25
    sho=V((a*.15,0,1.215));limb(sho,mid,hd,.06,.044,S);ball(sho,.0735,B);limb(sho,sho+(mid-sho)*.2,sho+(mid-sho)*.42,.072,.066,B);d=(hd-mid).normalized();ball(hd+d*.03,.05,S,(1,1,1.12))
    for k,cc in enumerate((border,'#b3222e',border)):ring(hd-d*(.03+.022*k),.05,.009,m(cc,.25,.6),d.to_track_quat('Z','Y').to_euler())
  if hold:hold(0)
  head(sk,hair,1.61,g='f',flowers=h.pop('flowers',1),**h)
GREY='#c9c4be'
bro=lambda **k:man(SK[0],'#a92a22','#f7f0e2',mus=1,**k)
dad=lambda **k:man(SK[2],'#f8f1e2','#fdf8ec',hair=GREY,mus=1,glasses=1,**k)
boy=lambda **k:man(SK[3],k.pop('top','#2f6fc4'),'#2c3446',shirt=1,**k)
mom=lambda **k:woman(SK[0],'#e09a22','#a3231f','#9b2320',hair=GREY,**k)
sis=lambda **k:woman(SK[1],k.pop('top','#127a66'),'#f0b43a','#8c2147',flowers=2,**k)
# ---------- places
def leaf(p,rot,s,mt):
  surf(lambda u,v:((v-.5)*.09*sin(pi*min(1,u*1.02))**.8*s,-.012*cos((v-.5)*pi)*s,-u*.24*s),10,4,mt,.004).matrix_world=Matrix.Translation(p)@Matrix.Rotation(rot,4,'Y')
def marigold(p,r,c):
  mt=m(c,.85,coat=0)
  ball(p,r*.86,mt)
  for i in range(34):
    z=1-2*(i+.5)/34;a=i*2.39996;q=(1-z*z)**.5;ball((p[0]+r*.72*q*cos(a),p[1]+r*.72*q*sin(a),p[2]+r*.72*z),r*.3,mt)
def toranam(x0,x1,y,z,n=17):
  P=lambda t:(x0+(x1-x0)*t,y,z-.10*4*t*(1-t));tube([P(i/12) for i in range(13)],.012,m('#7a5a1e',.8))
  for i in range(n):
    p=P(i/(n-1))
    if i%4==0:
      for k in range(3):marigold((p[0],p[1]-.03,p[2]-.03-.095*k),.052,'#f08a12' if k%2 else '#f7b61e')
    else:
      for d in(-.18,.18):leaf(V((p[0],p[1]-.02,p[2])),d,1.05,m(['#2f7d32','#3d9142','#276b2b'][i%3],.4,coat=.4))
def rangoli(cx,cy,s=1):
  w=m('#fffaf0',.8)
  def f():
    for k in range(8):
      a=k*pi/4;tube([(.12*cos(a),.12*sin(a),0),(.42*cos(a-.28),.42*sin(a-.28),0),(.66*cos(a),.66*sin(a),0),(.42*cos(a+.28),.42*sin(a+.28),0)],.011,w,True);ball((.82*cos(a),.82*sin(a),0),.035,w,(1,1,.3))
      ball((.42*cos(a),.42*sin(a),0),.05,m(['#e8452c','#f3a51d'][k%2],.8,coat=0),(1,1,.22))
      b=a+pi/8;tube([(.76*cos(b-.17),.76*sin(b-.17),0),(.98*cos(b),.98*sin(b),0),(.76*cos(b+.17),.76*sin(b+.17),0)],.010,w)
    ring((0,0,0),.72,.010,w);ball((0,0,0),.09,m('#f3a51d',.8),(1,1,.25))
  group(f,(cx,cy,.012),pi/8,s)
def diya(x,y,z=0,s=1):
  lathe([(0,0),(.05,0),(.09,.035),(.1,.06),(.085,.055),(0,.03)],m('#b5552c',.8),(x,y,z),s=s);o=ball((x,y-.02,z+.105*s),.022*s,m('#ffb347',emit=14),(1,1,2.1))
  l=bpy.data.lights.new('d','POINT');l.energy=5*s;l.color=(1,.6,.25);l.shadow_soft_size=.05;q=bpy.data.objects.new('d',l);C.objects.link(q);q.location=(x,y-.02,z+.16*s)
def pot(x,y,s=1,flowers=1):
  lathe([(0,0),(.15,0),(.21,.26),(.235,.27),(.235,.31),(.2,.31),(0,.27)],m('#b8613a',.8),(x,y,0),s=s);r2=random.Random(int(x*100))
  for i in range(46):
    a=r2.random()*2*pi;q=r2.random()**.5*.2;zz=.36+r2.random()*.34;leaf(V((x+q*cos(a)*s,y+q*sin(a)*s,(zz+.12)*s)),r2.uniform(-1.6,1.6),.9*s,m(['#2f7d32','#4a9a3c','#276b2b'][i%3],.5,coat=.3))
  if flowers:
    for i in range(7):a=i*.9;marigold((x+.16*cos(a)*s,y-.1+.12*sin(a)*s,(.62+.07*(i%3))*s),.05*s,'#f08a12' if i%2 else '#f7c02a')
def pillar(x,y,h):
  w=m('#8a4c26',.42,noise=.3,coat=.35);box((x,y,.1),(.34,.34,.2),m('#a9998a',.8),b=.03)
  lathe([(0,.2),(.13,.2),(.15,.26),(.12,.32),(.1,.42),(.125,.6),(.105,.9),(.1,h*.6),(.115,h*.78),(.1,h*.82),(.14,h*.86),(.14,h*.89),(.1,h*.92),(.16,h),(0,h)],w,(x,y,0));box((x,y,h+.06),(.7,.24,.13),w,b=.03);
def window(x,z,y):
  w=m('#7a4322',.45,noise=.3,coat=.3);box((x,y,z),(.86,.1,1.2),w,b=.03);box((x,y-.03,z),(.68,.08,1.02),m('#ffcf7d',emit=.55),b=.01)
  for i in range(5):cyl((x-.28+i*.14,y-.085,z),.014,1.02,m('#3a2718',.4))
  for q in(-.17,.17):box((x,y-.085,z+q),(.68,.02,.03),w,b=.005)
  box((x,y-.06,z-.65),(1.0,.2,.07),w,b=.02)
def houseset(wide=0):
  wall=m('#f2d49a',.9,coat=0);box((0,1.35,1.9),(8,.2,3.8),wall,b=.01);box((0,1.22,.42),(8,.08,.5),m('#b8452e',.7,coat=.1),b=.01);box((0,1.2,.69),(8,.05,.05),m('#fff3da',.8),b=.01)
  dw=m('#7d4322',.42,noise=.35,coat=.35);box((0,1.2,1.33),(1.5,.16,2.66),dw,b=.03);box((0,1.16,1.27),(1.18,.16,2.4),m('#3a1f12',.7),b=.01)
  for x in(-1,1):
    e=box((x*.72,.86,1.25),(.07,.56,2.36),dw,(0,0,x*.32),.02)
    for k in range(3):box((x*.67,.84,.5+k*.75),(.05,.36,.55),m('#935530',.4,noise=.3,coat=.3),(0,0,x*.32),.03)
  box((0,1.1,2.72),(1.75,.22,.16),dw,b=.03);marigold((0,.95,2.74),.075,'#f7b61e');toranam(-.72,.72,.99,2.62)
  for x in(-1,1):window(x*1.62,1.7,1.24)
  box((0,.72,.1),(8,1.35,.24),m('#a53b28',.35,coat=.5),b=.03);box((0,.05,.21),(8,.04,.03),m('#fff3da',.7),b=.005)
  for x in(-1,1):pillar(x*1.5,.2,2.95)
  for x in(-2.9,2.9):pillar(x,.2,2.95)
  box((0,.2,3.1),(8,.2,.2),dw,b=.03)
  # tiled roof
  til=[m(c,.75,coat=.08) for c in('#b5482c','#a83f26','#c1553a','#9c3a24')]
  for i in range(46):
    for j in range(7):
      x=-3.6+i*.16;y=-.35+j*.27;z=3.12+j*.155;o=cyl((x,y,z),.079,.34,til[(i*7+j*3+(i*j)%5)%4],(pi/2-.52,0,0),r2=.066,b=.008,n=20);o.scale=(1,.62,1)
    if j==0:cyl((x,y-.142,z-.083),.056,.03,m('#5e2113',.9),(pi/2-.52,0,0),n=20).scale=(1,.6,1)
  box((0,.55,3.52),(8,1.95,.05),m('#7a3520',.9),(.52,0,0),.01)
  floor('#d8875a')
  rangoli(0,-1.35);pot(-1.55,-.32,.95);pot(1.55,-.32,.95)
def floor(c):
  me=bpy.data.meshes.new('g');me.from_pydata([(-14,-9,0),(14,-9,0),(14,9,0),(-14,9,0)],[],[(0,1,2,3)]);add(me,m(c,.62,coat=.1))
def biodata(zz):
  def f():
    box((0,0,0),(.34,.012,.46),m('#fffdf6',.8),b=.004);box((-.075,-.01,.11),(.13,.008,.16),m('#bcd6ec',.7),b=.003);ball((-.075,-.016,.135),.033,skin(SK[1]),(1,.3,1.1));ball((-.075,-.014,.07),.055,cloth('#127a66'),(1,.2,.6))
    for i in range(4):box((.085,-.01,.17-i*.045),(.12,.006,.014),m('#c39a4e',.7),b=.002)
    for i in range(4):box((0,-.01,-.03-i*.05),(.26-.07*(i==3),.006,.014),m('#c9b48c',.7),b=.002)
  g=group(f,(.36,-.47,1.17),0,1);[o for o in C.objects if o.name.startswith('g')][-1].rotation_euler=(-.12,.1,.12)
def phoneobj(p,rot,logo=1,s=1):
  def f():
    box((0,0,0),(.17,.022,.33),m('#121214',.2,coat=1),b=.018);box((0,-.0125,0),(.15,.004,.305),m('#fff1d0',emit=.9),b=.004);ball((0,-.016,.05),.034,m('#f39a1c',emit=1.0),(1,.12,1))
    for i in range(3):box((0,-.0165,-.03-i*.032),(.09-.02*(i==2),.003,.012),m('#a5301f',emit=.4),b=.001)
  group(f,p,0,s);[o for o in C.objects if o.name.startswith('g')][-1].rotation_euler=rot
def tumbler(p):lathe([(0,0),(.034,0),(.044,.1),(.05,.104),(.04,.1),(0,.085)],brass(),p);cyl((p[0],p[1],p[2]+.09),.038,.004,m('#7a4424',.3))
PEOPLE=[]
def P(f,loc,rz=0,s=1,**k):
  PEOPLE.append((loc[1],group(lambda:f(**k),loc,rz,s)))
def case(zz):box((-.38,-.02,.55),(.12,.46,.34),m('#3a2418',.35,coat=.6),b=.04);tube([(-.38,-.12,.72),(-.38,-.1,.79),(-.38,.06,.79),(-.38,.08,.72)],.014,m('#24150e',.4));[box((-.445,y,.64),(.012,.05,.05),brass(),b=.006) for y in(-.12,.1)]
CAM=dict(p=(0,-8.6,1.75),t=(0,0,1.62),l=50)
def house():
  houseset();P(dad,(-1.04,-.12,0),.22,1.04,look=.6);P(mom,(-.55,-.74,0),.15,.95,look=.6);P(sis,(1.0,-.5,0),-.22,.98,look=-.6);P(boy,(.52,-1.2,0),-.12,.74,look=-.3)
  P(bro,(0,-.95,0),0,1.12,L=((-.46,-.06,1.12),(-.62,-.2,1.12)),R=((.46,-.06,1.12),(.62,-.22,1.1)))
def match():
  houseset();CAM.update(p=(.1,-8,1.6),t=(0,0,1.55),l=50);P(mom,(-.76,-.62,0),.42,1.04,look=1,L=((-.33,-.1,1.05),(-.1,-.26,1.02)),R=((.33,-.1,1.05),(.1,-.27,1.06)));P(sis,(.88,-.62,0),-.42,1.06,look=-1,L=((-.36,-.1,1.02),(-.12,-.3,1.12)));P(bro,(-.02,-.9,0),.1,1.16,look=.6,R=((.42,-.2,1.05),(.42,-.42,1.02)),hold=biodata)
def earn():
  CAM.update(p=(.1,-7.4,1.6),t=(0,0,1.5),l=52);floor('#c99a6a');box((0,1.5,2.2),(8,.2,4.4),m('#eec88a',.9),b=.01)
  dw=m('#7d4322',.42,noise=.35,coat=.35);box((0,1.3,1.6),(3.3,.3,3.2),dw,b=.03);box((0,1.16,1.5),(2.9,.2,2.7),m('#4a2613',.8),b=.01)
  box((0,.98,3.3),(3.5,.22,.62),m('#1c5f80',.4,coat=.5),b=.04);box((0,.85,3.3),(3.3,.03,.46),m('#16506d',.5),b=.02)
  lathe([(0,0),(.05,.0),(.055,.06),(.12,.15),(.135,.23),(.1,.32),(0,.36)],m('#ffd873',emit=3),(0,.80,3.14),s=.9);cyl((0,.80,3.1),.05,.1,steel())
  for k in range(8):a=k*pi/4;tube([(.17*cos(a),.79,3.33+.17*sin(a)),(.23*cos(a),.79,3.33+.23*sin(a))],.012,m('#ffd873',emit=2),bez=False)
  for x in(-1,1):
    for k in range(5):ball((x*(.62+k*.22),.82,3.3),.045,m(['#ffb03a','#ff6f3c','#ffe08a'][k%3],emit=2.4))
  for i in range(11):
    x=-1.6+i*.32;c=m('#fff2d8' if i%2 else '#dd8a1e',.75,coat=0);box((x,.62,2.78),(.32,.95,.05),c,(.5,0,0),.012);cyl((x,.2,2.53),.16,.05,c,Y)
  r2=random.Random(3)
  for r,z in enumerate((1.05,1.62,2.15)):
    box((0,.98,z),(2.8,.34,.05),dw,b=.01)
    for i in range(9):
      x=-1.24+i*.31;c=[RED,YEL,GRN,BLUE,'#e8e2d2',TEAL,ORG][r2.randrange(7)];k=(i+r)%4
      if k==0:ring((x,.88,z+.16),.1,.045,m(c,.4),(pi/2,0,0))
      elif k==1:box((x,.92,z+.15),(.2,.18,.25),m(c,.5),b=.02);box((x,.825,z+.16),(.13,.01,.1),m(CREAM),b=.004)
      elif k==2:lathe([(0,0),(.03,0),(.035,.04),(.075,.1),(.085,.15),(.06,.21),(0,.24)],m('#ffe6a8',emit=1.6),(x,.9,z+.04))
      else:cyl((x,.92,z+.13),.075,.2,m(c,.35,coat=.6))
  box((0,.55,.42),(3.0,.5,.84),dw,b=.03);box((0,.5,.87),(3.2,.66,.06),m('#a8693a',.35,noise=.3,coat=.5),b=.02)
  for x in(-1.65,1.65):pot(x,-.1,1)
  def cs(zz):pass
  P(bro,(-.52,-.7,0),.5,1.14,look=.7,R=((.38,-.28,1.08),(.34,-.55,1.05)));P(boy,(.6,-.7,0),-.55,1.08,look=-.7,L=((-.36,-.28,1.06),(-.33,-.56,1.1)))
  box((.98,-1.1,.2),(.5,.22,.34),m('#c4412b',.4,coat=.5),b=.04);tube([(.88,-1.1,.37),(.89,-1.1,.45),(1.07,-1.1,.45),(1.08,-1.1,.37)],.018,m('#2a1a12'));box((.98,-1.22,.24),(.08,.02,.07),brass(),b=.01)
def advice():
  houseset();CAM.update(p=(0,-7.0,1.45),t=(0,0,1.32),l=52);w=m('#8a4c26',.42,noise=.35,coat=.35)
  box((0,-.55,.5),(2.3,.55,.09),w,b=.025);[box((x,y,.23),(.1,.1,.46),w,b=.02) for x in(-1,1) for y in(-.75,-.35)]
  P(bro,(-.52,-.5,0),.38,1.12,look=.8,sit=1,L=((-.36,-.1,1.05),(-.2,-.42,.95)),R=((.4,-.24,1.08),(.4,-.42,1.33)))
  P(boy,(.56,-.5,0),-.42,1.05,look=-.8,sit=1,R=((.34,-.16,1.02),(.14,-.42,1.02)),L=((-.34,-.16,1.0),(-.17,-.44,.92)),hold=lambda z:tumbler((.12,-.5,.98+z)));tumbler((.03,-.62,.55))
def friends():
  CAM.update(p=(0,-8.6,1.7),t=(0,0,1.62),l=50);floor('#cf8a58');rangoli(0,-1.45)
  gr=[m(c,.8,coat=0) for c in('#4f8f3c','#639f45','#3f7d38')];r2=random.Random(8)
  box((0,3.2,.5),(12,.3,1.1),m('#f0d09a',.9),b=.02);box((0,3.18,1.08),(12,.4,.1),m('#b5482c',.7),b=.02)
  for tx,ty,ts in((-2.0,2.2,1.25),(2.1,2.5,1.15)):
    limb((tx,ty,0),(tx+.1,ty,1),(tx,ty,2.0*ts),.17,.1,m('#6e4526',.8,noise=.3))
    for k in range(170):
      a=r2.random()*2*pi;q=r2.random()**.5*1.05*ts;zz=2.0*ts+r2.random()*1.35*ts*(1-.4*q/ts);ball((tx+q*cos(a),ty+q*sin(a)*.8,zz),.1+.11*r2.random(),gr[k%3],(1,1,.8))
  for a,b in(((-1.9,.8,3.35),(1.9,.8,3.35)),((-1.9,.6,3.0),(2.0,.9,3.7))):
    n=15;pt=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,a[2]+(b[2]-a[2])*i/n-.42*4*(i/n)*(1-i/n)) for i in range(n+1)];tube(pt,.008,m('#3a2718'))
    for i,p in enumerate(pt[1:-1]):ball((p[0],p[1],p[2]-.06),.045,m(['#ffc65a','#ff8f5a','#ffe39a'][i%3],emit=3.2))
  up=lambda a,x=.42:((a*.4,-.04,1.42),(a*x,-.06,1.78))
  P(boy,(-1.12,-.3,0),.2,1.0,top='#ef9a1e',look=.5,L=up(-1));P(sis,(-.6,-.45,0),.12,.98,top='#7c3a94',look=.4,L=((-.36,-.05,1.0),(-.26,-.2,.9)));P(sis,(.62,-.45,0),-.12,.98,top='#c23b36',look=-.4,R=((.36,-.05,1.0),(.26,-.2,.9)));P(boy,(1.14,-.3,0),-.2,1.02,top='#1f8a76',beard=1,look=-.5,R=up(1))
  P(bro,(0,-.85,0),0,1.12,L=((-.44,-.02,1.08),(-.6,-.1,1.05)),R=((.44,-.02,1.08),(.6,-.1,1.05)));pot(-1.75,-.1,1);pot(1.75,-.1,1)
def busy():
  houseset();CAM.update(p=(0,-7.8,1.6),t=(0,0,1.52),l=52)
  P(mom,(-1.02,-.42,0),.35,.96,look=.9,sad=1);P(boy,(-.52,-.55,0),.25,.82,look=.9,sad=1)
  def h(zz):case(zz);phoneobj((.265,-.10,1.62),(0,.15,1.3),0,.85)
  P(bro,(.62,-1.05,0),.75,1.14,look=.3,step=1,L=((-.36,.04,.98),(-.37,-.02,.8)),R=((.46,-.1,1.2),(.31,-.12,1.55)),hold=h)
def home():
  houseset();P(dad,(-1.05,-.12,0),.28,1.04,look=.9);P(mom,(-.56,-.74,0),.25,.97,look=.9);P(boy,(.98,-.5,0),-.35,.9,look=-.9)
  P(sis,(.2,-.92,0),-.05,1.12,look=.3,R=((.36,-.16,1.05),(.3,-.34,1.16)),hold=lambda z:phoneobj((.3,-.42,1.33),(-.1,-.06,.05),1,1.15))
def oflower():
  cs=[m(c,.75,coat=0) for c in('#ff9d12','#f7850c','#ffb52a','#ef6f08')];o0=V((0,0,.5));n=520
  ball(o0,.27,cs[3])
  for i in range(n):
    z=1-2*(i+.5)/n;a=i*2.39996;q=(1-z*z)**.5;d=V((q*cos(a),q*sin(a),z));r=.30+.10*((i*7)%5)/4;w=.055+.02*(i%3)
    o=ball((0,0,0),1,cs[(i*5+i//7)%4],(w,.018,w*1.15));R=d.to_track_quat('Z','Y').to_matrix().to_4x4();o.matrix_world=Matrix.Translation(o0+d*r)@R@Matrix.Rotation(rnd.uniform(0,6.28),4,'Z')@Matrix.Rotation(rnd.uniform(-.35,.35),4,'X')@Matrix.Diagonal((w,.016,w*1.3,1))
  CAM.update(p=(0,-4,1.0),t=(0,0,.5),l=95)
def odiya():
  lathe([(0,0),(.2,0),(.36,.14),(.42,.26),(.36,.24),(0,.14)],m('#b0502a',.6),(0,0,.05));[ball((.40*cos(a*pi/7),.40*sin(a*pi/7),.29),.028,m('#f3c14a',.4)) for a in range(14)]
  cyl((0,-.02,.27),.33,.01,m('#e8a23a',.15,coat=1));
  ball((0,-.05,.52),.095,m('#ff8a1a',emit=1.6),(1,1,2.2));ball((0,-.13,.47),.055,m('#ffe08a',emit=2.2),(1,.6,2));CAM.update(p=(0,-4,1.3),t=(0,0,.45),l=95)
def setup():
  for p,e,s,c,t in(((-4.6,-5.4,5.6),1150,1.5,(1,.80,.56),(0,-.3,1)),((5,-5.5,2.8),260,4,(.72,.82,1),(0,0,1.2)),((3.2,2.6,5.2),420,1.2,(1,.72,.42),(0,-.6,1.4)),((0,-7,1.2),110,4,(1,.88,.76),(0,0,1.4))):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=s;l.color=c;o=bpy.data.objects.new('l',l);C.objects.link(o);o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
  w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.86,.68,1);w.node_tree.nodes['Background'].inputs[1].default_value=.6
  cam=bpy.data.cameras.new('c');o=bpy.data.objects.new('cam',cam);C.objects.link(o);sc.camera=o;cam.lens=CAM['l'];cam.sensor_fit='VERTICAL';cam.sensor_height=32;p=V(CAM['p']);o.location=p;o.rotation_euler=(V(CAM['t'])-p).to_track_quat('-Z','Y').to_euler()
  sc.render.engine='CYCLES';y=sc.cycles;y.samples=SPP;y.use_denoising=True;y.max_bounces=5;y.sample_clamp_indirect=5;y.use_adaptive_sampling=True;y.adaptive_threshold=.02;sc.render.film_transparent=True;sc.render.resolution_x=W;sc.render.resolution_y=H;sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.exposure=float(A.get('ev',-.32))
  sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.use_persistent_data=True
def rend(n):sc.render.filepath=OUT+'/'+n+'.png';bpy.ops.render.render(write_still=True);print('DONE',n,flush=True)
def eyes(closed):
  for k,o in EYES:o.hide_render=(k=='o')==closed if closed else k=='c'
for n in A['scene'].split(','):
  reset();EYES.clear();PEOPLE.clear();BL.clear();CAM.update(p=(0,-8.6,1.75),t=(0,0,1.62),l=50);globals()[n]();setup();eyes(False);bpy.context.view_layer.update()
  if A.get('mode')!='layers':rend(n);continue
  if n=='earn':PEOPLE[:]=[(PEOPLE[0][0],PEOPLE[0][1]+PEOPLE[1][1])]
  allp=[o for _,g in PEOPLE for o in g];meshes=[o for o in C.objects if o.type in('MESH','CURVE')]
  vis=lambda s:[setattr(o,'visible_camera',o in s) for o in meshes]
  bg=set(meshes)-set(allp);vis(bg);rend(n+'-bg')
  from bpy_extras.object_utils import world_to_camera_view as wc
  import json;info=[]
  for i,(d,g) in enumerate(sorted(PEOPLE,key=lambda q:-q[0])):
    g=[o for o in g if o.type in('MESH','CURVE')];vis(set(g));cs=[wc(sc,sc.camera,o.matrix_world@V(c)) for o in g if not o.hide_render for c in o.bound_box]
    x0,x1,y0,y1=min(c.x for c in cs)-.012,max(c.x for c in cs)+.012,min(c.y for c in cs)-.008,max(c.y for c in cs)+.008
    r=sc.render;r.use_border=True;r.use_crop_to_border=False;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=max(0,x0),min(1,x1),max(0,y0),min(1,y1)
    rend(f'{n}-p{i}');ey=[o.matrix_world@V(c) for k,o in EYES if o in g for c in o.bound_box];es=[wc(sc,sc.camera,q) for q in ey]
    r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=min(c.x for c in es)-.02,max(c.x for c in es)+.02,min(c.y for c in es)-.012,max(c.y for c in es)+.012;eyes(True);rend(f'{n}-p{i}c');eyes(False);info.append(dict(eye=[min(c.x for c in es),1-max(c.y for c in es),max(c.x for c in es),1-min(c.y for c in es)],foot=1-y0,cx=(x0+x1)/2));r.use_border=False
  json.dump(info,open(OUT+'/'+n+'.json','w'))
