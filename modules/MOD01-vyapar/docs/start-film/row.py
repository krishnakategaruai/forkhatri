# The street over the greeting: a row of the film's shops seen from across the road, under an open sky.
#   python row.py out=<dir> sky=morning|day|evening|night [w= h= spp=]
import sys,os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lane.py')).read()
MK='# ------------------------------------------------ '
cut=lambda a,b:src[src.index(MK+a):src.index(MK+b)]
head=src[:src.index(MK+'the lane')]
# one storey only, so the sky is open
a=head.index('  # storeys above');b=head.index('  # sign on the front');head=head[:a]+"  box((X(.02),yc,SHOPH+.70),(.3,SW,.12),conc)\n"+head[b:]
a=head.index('  hz=SHOPH+.62');b=head.index('  # awning\n');head=head[:a]+head[b:]
exec(head)
sky=A['sky'];night=sky in('evening','night')
for i,(k,p,aw) in enumerate([('hardware',4,(3,6)),('tailor',1,(0,1)),('fruit',5,(2,6)),('brass',3,(5,1)),('chai',2,(7,6)),('studio',0,(4,6)),('contract',7,(1,3)),('kirana',4,(2,1)),('cloth',6,(0,6)),('fruit',2,(4,1))]):shop(-1,-15+i*3,k,p,-1,aw)
ppl=cut('people','the lane') if False else src[src.index(MK+'people'):src.index('HY=4.3')]
exec(ppl)
UP=math.pi/2;X_='all_animations_max_motextr_xy/';S_='all_animations_max_motextr_static/'
EY=100
exec("NF=8")
P=[('Male_Adult_08',X_+'m_walk_neutral_01.max.fbx',(-.5,-3.4),UP,4,1),('Female_Adult_06',X_+'f_walk_neutral_01.max.fbx',(-.1,5.4),-UP,9,0),('Construction_Male_08',S_+'m_idle_neutral_03.max.fbx',(-1.35,3.9),.5,5,0),('Business_Female_01',S_+'f_gestic_talk_neutral_01.max.fbx',(-1.0,.35),-1.0,12,0),('Male_Adult_15',S_+'m_gestic_talk_neutral_01.max.fbx',(-1.2,-.7),.9,20,0),('Delivery_Male_01',X_+'m_walk_neutral_01.max.fbx',(-.3,8.3),UP,20,0),('Chef_Female_01',S_+'f_idle_neutral_01.max.fbx',(-1.4,-6.6),.1,30,0)]
for av,an,(x,y),f,ph,bg_ in P:person(av,an,(x,y,0),f,phase=ph,bag=bool(bg_))
exec(cut('sky after sunset','the old city beyond the roofs'))
oc=cut('the old city beyond the roofs','camera');oc=oc[:oc.index('charminar(1.5,60,1.9)')];exec(oc)
b4=set(bpy.data.objects);charminar(0,0,.64);new=set(bpy.data.objects)-b4;em=bpy.data.objects.new('e',None);C.objects.link(em)
for o in new:o.parent=em
em.rotation_euler=(0,0,UP);em.location=(-46,13.5,-1.3)
for i in range(26):
  h_=2.5+rnd.random()*3.6;box((-30-rnd.random()*6,-36+i*3.0,h_/2),(3,2.9,h_),mat('sl%d'%i,hexc('#6a5f86'),.9))
quad((-30,0,-.05),(40,0,0),(0,60,0),mat('gr0',hexc('#7a7068'),.9))
for y0 in(2.87,):
  bm=mat('rb%d'%y0,(1,.8,.5),.4,emit=(1,.62,.26),es=11 if night else 3);p=cat((-LW+1.0,y0,4.5),(-LW+1.0,y0+8.6,4.5),.42,22);tube(p,.012,wire)
  for q in p[1:-1]:ball(q-V((0,0,.07)),.055,bm)
  for i,q in enumerate(p[:-1]):
    pass
for y in(2.87,11.47):cyl((-LW+1.0,y,2.3),.04,4.6,wire)
SK={'morning':(('#ffb468','#ff9f78','#e898ac','#9f9cdc','#5b7fd2'),1.0,(1,.74,.5),3.0,(0,72,28)),'day':(('#cfe9ff','#a9d6fb','#74b6f0','#4a96e0','#2f78cc'),1.15,(1,.95,.86),3.6,(0,46,-28)),'evening':(('#f58a4a','#d8655a','#8a4a86','#4a4288','#262c66'),.8,(1,.52,.28),1.5,(0,78,-38)),'night':(('#4a4a86','#3a4080','#2a3270','#1c2558','#121a40'),.5,(.6,.7,1),.25,(0,50,20))}[sky]
for el,c in zip(sorted(e,key=lambda q:q.position),SK[0]):el.color=(*hexc(c),1)
for el,q in zip(sorted(e,key=lambda q:q.position),(0,.06,.13,.24,.5)):el.position=q
w.node_tree.nodes['Background'].inputs[1].default_value=SK[1]
l=bpy.data.lights.new('sun','SUN');l.color=SK[2];l.energy=SK[3];l.angle=.05;o=bpy.data.objects.new('sun',l);C.objects.link(o);o.rotation_euler=[math.radians(v) for v in SK[4]]
if night:
  for y,z in((13.5-5,4),(13.5+5,4)):light((-46+7,y,z),700,(1,.56,.26),1.5)
if sky=='night':ball((-60,31,14.6),1.0,mat('moon',(1,.95,.8),.9,emit=(1,.93,.74),es=2.2))
cam=bpy.data.cameras.new('c');co_=bpy.data.objects.new('c',cam);C.objects.link(co_);sc.camera=co_;p=V((17,0,2.4));co_.location=p;co_.rotation_euler=(V((0,0,3.25))-p).to_track_quat('-Z','Y').to_euler();cam.sensor_fit='HORIZONTAL';cam.sensor_width=36;cam.lens=float(A.get('lens',27))
A['frames']=FR='2'
exec(src[src.index(MK+'render\n'):])
