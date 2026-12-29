# show.py -- <папка модуля|base> <папка кадров> <кадры через ;>: Барахольщик рядом с новым псом и героем; издалека днём и в грозу (кадры pair, far_day, far_storm); запуск — blend.sh
import sys, os, json, math, types
i=sys.argv.index('--'); src,out,names=sys.argv[i+1:i+4]
R='C:/Users/uzhgb/snatch-it/scripts/blender/bosses2'; sys.path[:0]=[src,R,R+'/tools']; os.makedirs(out,exist_ok=True)
import bpy
from mathutils import Matrix, Vector
DOG='C:/Users/uzhgb/snatch-it-tools/bosses2/Boss1Dog2Fur.blend'
bpy.ops.wm.open_mainfile(filepath=DOG)
sc=bpy.context.scene
for o in list(sc.objects):
    if o.type!='MESH': bpy.data.objects.remove(o)
text=open(R+'/boss_motion_show.py',encoding='utf-8').read().rsplit('main()',1)[0]
show=types.ModuleType('show'); show.__file__=R+'/boss_motion_show.py'; exec(compile(text,'show','exec'),show.__dict__)
boss=show.Boss(sc,'Boss1Dog2Fur')
import boss_parts2, z4_stump_boss
import brute2_cache, brute2_poses as Q
os.environ.setdefault('BRUTE_ONLY','main,pack,junk,arml,armr,legs')
brute2_cache.use(Q,os.path.join(os.path.dirname(os.path.abspath(out)),'brute2_full.blend'))  # готовая сборка, та же, что у brute2_fast
SIZE=Q.F.SIZE; K=1/SIZE
for n,o in boss.parts.items(): o.hide_render=n.startswith('Eyelid')
frame={n:[*boss.pivot[n],0,0,0,1] for n in boss.parts}
def dog(x,y,turn):
    boss.put(frame,1.0)
    m=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(turn),4,'Z')@Matrix.Scale(K,4)
    for o in boss.parts.values(): o.matrix_world=m@o.matrix_world
boss.put(frame,1.0); bpy.context.view_layer.update()
zs=[(o.matrix_world@v.co).z for o in boss.parts.values() for v in o.data.vertices]; print('BRUTE_DOG низ, верх',round(min(zs),2),round(max(zs),2))
col=bpy.data.collections.new('b'); sc.collection.children.link(col)
b=Q.Brute(col); b.put(Q.lay(*Q.POSES['stand']()))
z=[v.co.z*SIZE for v in b.obj.data.vertices]
head=max(b.obj.data.vertices[i].co.z for i in b.of['Head'])*SIZE
rest=[c.z*SIZE for c in b.rest]
print('BRUTE_SIZE в стойке: верх %.1f, макушка %.1f; по листу: верх %.1f, макушка %.1f'%(max(z),head,max(rest),max(b.rest[i].z for i in b.of['Head'])*SIZE))
hero=[]
def cube(size,mid,m):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=Vector(size)*K; o.location=Vector(mid)*K; o.data.materials.append(m); hero.append(o)
Y,B,G=show.flat('skin',(.93,.72,.05)),show.flat('shirt',(.03,.25,.72)),show.flat('pants',(.16,.42,.10))
cube((2,1,2),(0,0,3),B); cube((1.15,1.15,1.15),(0,0,4.6),Y)
for s in (-1,1): cube((.95,1,2),(s*1.5,0,3),Y); cube((.95,1,2),(s*.5,0,1),G)
def man(x,y,turn):
    m=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(turn),4,'Z')
    for o in hero: o.matrix_world=m@home[o.name]
bpy.context.view_layer.update(); home={o.name:o.matrix_world.copy() for o in hero}
Q.cycles(sc); sc.cycles.samples=int(os.environ.get('SAMPLES',32)); sc.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_end=900
def aim(eye,look): co.location=eye; co.rotation_euler=(Vector(eye)-Vector(look)).to_track_quat('Z','Y').to_euler()
def shot(name,w,h): sc.render.resolution_x,sc.render.resolution_y=w,h; sc.render.filepath=os.path.join(out,name+'.png'); bpy.ops.render.render(write_still=True)
made=[]
def scene(kind):
    for o in made: bpy.data.objects.remove(o)
    made.clear(); old=set(bpy.data.objects)
    if kind=='studio':
        p=Q.S.Preview(sc.collection); sc.view_settings.exposure=-.58; Q.cycles(sc); sc.cycles.samples=int(os.environ.get('SAMPLES',32))
        for l,_ in p.lights: l.location=Vector(l.location)*2.4; l.data.energy*=6; l.data.size*=2.4
    else:
        show.world(sc,kind=='storm'); sc.view_settings.exposure=0
        for o in set(bpy.data.objects)-old:
            if o.type=='MESH': o.scale=Vector(o.scale)*K; o.location=Vector(o.location)*K
    made.extend(set(bpy.data.objects)-old); sc.camera=co
for name in names.split(';'):
    if name=='pair':
        scene('studio'); turn=float(os.environ.get('TURN',24))
        for o in b.obj,: o.matrix_world=Matrix.Translation((5.6,0,0))@Matrix.Rotation(math.radians(-turn),4,'Z')
        dog(-5.2,0,turn); man(0.2,-2.5,0)
        cam.type='ORTHO'; w,h=2200,1240; cam.ortho_scale=34*K; cam.shift_y=0; aim((0,-60*math.cos(.07),8*K+60*math.sin(.07)),(0,0,7.6*K)); shot('pair',w,h)
        print('BRUTE_PX',w/34)
    else:  # far_day, far_storm
        scene(name.split('_')[1]); b.obj.matrix_world=Matrix.Rotation(math.radians(-30),4,'Z'); dog(500,0,0); man(-4.5,-6,150)
        cam.type='PERSP'; cam.sensor_fit='VERTICAL'; cam.angle=math.radians(40); far=float(os.environ.get('FAR',110))*K
        aim((0,-far,9*K),(0,0,8*K)); shot(name,1280,720)
