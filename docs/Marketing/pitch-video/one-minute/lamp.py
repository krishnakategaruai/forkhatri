# one brass oil lamp (no flame; the film draws the flame) and one marigold, on clear backgrounds
import bpy,math,random,sys
from mathutils import Vector as V
OUT=sys.argv[-1];pi=math.pi;rnd=random.Random(2)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,c,r,metal=0,emit=0,coat=0,sss=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat
    if emit:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    if sss:b.inputs['Subsurface Weight'].default_value=sss
    return m
def mesh(vs,fs,m,sub=0):
    me=bpy.data.meshes.new('m');me.from_pydata(vs,[],fs);me.validate();o=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(o);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    if sub:q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=sub
    return o
def light(p,e,s,c,t=(0,0,.3)):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=s;l.color=c;o=bpy.data.objects.new('l',l);bpy.context.scene.collection.objects.link(o);o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def go(n,w,h,p,t,lens,spp=160):
    s=bpy.context.scene;c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o;c.lens=lens;o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
    s.render.engine='CYCLES';s.cycles.samples=spp;s.cycles.use_denoising=True;s.render.film_transparent=True;s.render.resolution_x=w;s.render.resolution_y=h;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    wd=bpy.data.worlds.new('w');s.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.35,.16,.08,1);wd.node_tree.nodes['Background'].inputs[1].default_value=.35
    s.render.filepath=f'{OUT}/{n}.png';bpy.ops.render.render(write_still=True)
def lathe(prof,m,spout=0,N=128,flute=0):
    vs=[];fs=[];k=len(prof)
    for i in range(N):
        a=2*pi*i/N
        for r,z in prof:
            f=max(0,math.cos(a+pi/2))**14*spout*max(0,(z-.12)/.5)*(r/.9);rr=r+f+flute*math.cos(a*24)*.012*(1 if .3<r<.95 and z<.5 else 0)
            vs.append((rr*math.cos(a),rr*math.sin(a),z+f*.22))
    for i in range(N):
        for j in range(k-1):fs.append((i*k+j,((i+1)%N)*k+j,((i+1)%N)*k+j+1,i*k+j+1))
    return mesh(vs,fs,m,1)
reset();br=mat('brass',(.86,.52,.16),.24,1)
lathe([(.0,.0),(.42,.0),(.46,.03),(.44,.07),(.3,.1),(.24,.14),(.3,.18),(.55,.24),(.78,.36),(.92,.52),(.97,.62),(.99,.645),(.965,.66),(.92,.62),(.8,.48),(.6,.4),(0,.38)],br,.42,flute=1)
oil=mat('oil',(.55,.2,.02),.22,0,emit=.12,coat=.3);lathe([(0,.53),(.4,.53),(.84,.53)],oil,.40)
# a row of beads round the rim
for i in range(64):
    a=2*pi*i/64;f=max(0,math.cos(a+pi/2))**14*.42*1.05;r=1.0+f
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.028,location=(r*math.cos(a),r*math.sin(a),.625+f*.22),segments=16,ring_count=10);o=bpy.context.object;o.data.materials.append(br);[setattr(p,'use_smooth',True) for p in o.data.polygons]
w=mat('wick',(.95,.85,.7),.9);cu=bpy.data.curves.new('w','CURVE');cu.dimensions='3D';cu.bevel_depth=.035;s=cu.splines.new('BEZIER');s.bezier_points.add(1)
for q,p in zip(s.bezier_points,((0,-.5,.55),(0,-1.34,.80))):q.co=p;q.handle_left_type=q.handle_right_type='AUTO'
cu.materials.append(w);bpy.context.scene.collection.objects.link(bpy.data.objects.new('w',cu))
l=bpy.data.lights.new('f','POINT');l.energy=34;l.color=(1,.62,.25);l.shadow_soft_size=.12;o=bpy.data.objects.new('f',l);bpy.context.scene.collection.objects.link(o);o.location=(0,-1.3,1.12)
light((-3,-2.5,3.2),130,1.6,(1,.7,.42));light((3.4,1.5,2.2),160,1.0,(1,.45,.2));light((0,-5,.6),60,2.5,(1,.62,.3));light((0,4,.4),50,1.2,(1,.5,.2))
go('diya',1200,900,(0,-7.4,2.7),(0,-.12,.5),88,160)
