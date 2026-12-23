# Little Wonder World - procedural 3D renderer for Blender 3.6+
# Run by kids_daily.py; do not run directly unless supplying JSON arguments.
import bpy, sys, json, math, os, subprocess
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args) != 2:
    raise SystemExit('Usage: blender -b -P lww_blender_renderer.py -- scene.json output.mp4')
with open(args[0], 'r', encoding='utf-8') as f: DATA=json.load(f)
OUT=args[1]
DUR=float(DATA['duration']); FPS=15; WHO=DATA.get('who','milo')  # optimized render rate
CHARS=DATA.get('chars',[]); PROPS=DATA.get('props',[]); BG=DATA.get('bg','meadow')

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
    pass
scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE_NEXT' if hasattr(bpy.types,'EEVEE_NEXT') else 'BLENDER_EEVEE'
scene.render.resolution_x=540; scene.render.resolution_y=960; scene.render.resolution_percentage=100
# Lower Eevee temporal samples to reduce CPU render time while retaining real 3D geometry.
if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples=16
if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_samples'):
    scene.eevee.taa_samples=16
scene.render.fps=FPS; scene.frame_start=1; scene.frame_end=max(2,int(DUR*FPS))
# Render PNG frames, then encode with the system FFmpeg. This works with Blender 5.x,
# where the old FFMPEG image output format is no longer available.
FRAME_DIR=os.path.join(os.path.dirname(os.path.abspath(OUT)), 'blender_frames_'+str(os.getpid()))
os.makedirs(FRAME_DIR, exist_ok=True)
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.filepath=os.path.join(FRAME_DIR, 'frame_')
scene.render.film_transparent=False
scene.world.color=(0.55,0.65,0.8)
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'

# materials
def mat(name, color, rough=.38, metallic=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metallic
    return m
BLUE=mat('Milo turquoise shirt',(0.02,.55,.72)); NAVY=mat('Shorts blue',(.025,.12,.55)); ORANGE=mat('Milo orange hair',(.95,.22,.015)); SKIN=mat('Warm peach skin',(1,.57,.34)); WHITE=mat('Eye white',(1,1,1),.2); BLACK=mat('Pupils',(.012,.018,.035),.12); SHOE=mat('Green shoes',(.04,.55,.12)); YELLOW=mat('Star and belly',(1,.72,.025)); AQUA=mat('Bibi blue',(.02,.62,.88)); PINK=mat('Bow and ear pink',(1,.12,.48)); GREEN=mat('Toto green',(.3,.72,.025)); SHELL=mat('Toto shell',(.08,.35,.12)); RED=mat('Red',(.9,.025,.025)); PURPLE=mat('Purple',(.38,.08,.72)); BROWN=mat('Wood',(.32,.12,.035)); GRASS=mat('Grass',(.12,.52,.12)); SKY=mat('Sky',(.28,.68,.95)); GOLD=mat('Gold',(1,.57,.015),.25,.2)

def uv(name, loc, scale, material, parent=None, seg=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc); o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material
    ); bpy.ops.object.shade_smooth()
    if parent: o.parent=parent
    return o

def cube(name,loc,scale,material, bevel=.12,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new('Soft rounded edges','BEVEL'); mod.width=bevel; mod.segments=3
        o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    if parent:o.parent=parent
    return o

def cyl(name,loc,radius,depth,material,parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=loc); o=bpy.context.object; o.name=name; o.data.materials.append(material
    ); bpy.ops.object.shade_smooth()
    if parent:o.parent=parent
    return o

def text_obj(body,loc,size,material):
    cu=bpy.data.curves.new('3D title','FONT'); cu.body=str(body); cu.size=size; cu.extrude=.018; cu.bevel_depth=.006
    ob=bpy.data.objects.new('Floating 3D title',cu); scene.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(math.radians(75),0,0); ob.data.materials.append(material); return ob

def star(parent, loc, radius, material):
    verts=[]
    for i in range(10):
        a=math.pi/2+i*math.pi/5; r=radius if i%2==0 else radius*.43; verts.append((math.cos(a)*r,math.sin(a)*r,0))
    mesh=bpy.data.meshes.new('star mesh'); mesh.from_pydata(verts,[],[tuple(range(10))]); mesh.materials.append(material); ob=bpy.data.objects.new('Milo shirt star',mesh); scene.collection.objects.link(ob); ob.location=loc; ob.parent=parent; ob.modifiers.new('Thickness','SOLIDIFY').thickness=.035; return ob

def make_milo(x):
    root=bpy.data.objects.new('Milo animated rig root',None); scene.collection.objects.link(root); root.location=(x,0,0)
    uv('Milo shorts',(0,0,1.05),(.48,.32,.42),NAVY,root)
    uv('Milo shirt',(0,0,1.68),(.53,.34,.62),BLUE,root)
    star(root,(0,-.345,1.77),.19,YELLOW)
    uv('Milo neck',(0,0,2.16),(.18,.2,.18),SKIN,root)
    uv('Milo head',(0,-.015,2.62),(.67,.49,.66),SKIN,root,32,24)
    # hair cap and locks
    uv('Milo hair cap',(0,.015,3.05),(.7,.51,.42),ORANGE,root,32,20)
    for i in range(7):
        a=-1.15+i*.38; uv('Milo hair tuft',(math.sin(a)*.48,-.18,3.16+(.08 if i%2 else 0)),(.22,.24,.27),ORANGE,root)
    for ex in (-.25,.25):
        uv('Milo eye',(ex,-.465,2.68),(.16,.075,.21),WHITE,root)
        uv('Milo pupil',(ex+.025,-.53,2.68),(.082,.045,.12),BLACK,root)
        uv('Milo eye shine',(ex+.045,-.57,2.74),(.03,.018,.04),WHITE,root,16,12)
    uv('Milo nose',(0,-.52,2.48),(.07,.045,.045),SKIN,root)
    mouth=uv('Milo talking smile',(0,-.50,2.36),(.16,.035,.085),mat('Milo mouth',(.22,.025,.04)),root)
    arms=[]
    for side in (-1,1):
        arm=uv('Milo arm',(side*.62,0,1.78),(.18,.2,.48),SKIN,root); arm.rotation_euler[1]=side*.28; arms.append(arm)
        uv('Milo hand',(side*.69,-.01,1.39),(.2,.19,.19),SKIN,root)
        uv('Milo leg',(side*.25,0,.67),(.19,.22,.48),SKIN,root)
        uv('Milo sneaker',(side*.27,-.1,.24),(.29,.4,.18),SHOE,root)
    return root,mouth,arms

def make_bibi(x):
    root=bpy.data.objects.new('Bibi animated rig root',None); scene.collection.objects.link(root); root.location=(x,0,0)
    uv('Bibi body',(0,0,1.12),(.43,.36,.58),AQUA,root)
    uv('Bibi tummy',(0,-.33,1.12),(.31,.07,.4),WHITE,root)
    uv('Bibi head',(0,-.015,2.03),(.62,.48,.58),AQUA,root,32,24)
    for side in (-1,1):
        ear=uv('Bibi long ear',(side*.31,.015,2.78),(.19,.16,.65),AQUA,root); ear.rotation_euler[1]=side*-.18
        inner=uv('Pink inner ear',(side*.31,-.145,2.79),(.105,.035,.48),PINK,root); inner.rotation_euler[1]=side*-.18
    for ex in (-.23,.23):
        uv('Bibi eye',(ex,-.44,2.08),(.15,.065,.2),WHITE,root)
        uv('Bibi pupil',(ex+.018,-.495,2.08),(.08,.04,.13),BLACK,root)
    uv('Bibi muzzle',(0,-.47,1.87),(.25,.11,.16),WHITE,root)
    uv('Bibi nose',(0,-.58,1.94),(.065,.04,.05),PINK,root)
    mouth=uv('Bibi smile',(0,-.56,1.79),(.13,.035,.07),mat('Bibi mouth',(.24,.025,.05)),root)
    # bow
    for s in (-1,1):
        b=uv('Bibi bow loop',(s*.13,-.48,1.48),(.16,.06,.12),PINK,root); b.rotation_euler[1]=s*.3
    uv('Bibi bow knot',(0,-.53,1.48),(.07,.05,.07),GOLD,root)
    arms=[]
    for s in (-1,1):
        a=uv('Bibi arm',(s*.49,0,1.35),(.15,.17,.35),AQUA,root); arms.append(a)
        uv('Bibi foot',(s*.23,-.03,.38),(.22,.3,.17),AQUA,root)
    return root,mouth,arms

def make_toto(x):
    root=bpy.data.objects.new('Toto animated rig root',None); scene.collection.objects.link(root); root.location=(x,0,0)
    uv('Toto body',(0,0,.95),(.58,.48,.68),GREEN,root)
    uv('Toto yellow belly',(0,-.43,.96),(.4,.09,.48),YELLOW,root)
    shell=uv('Toto shell',(0,.24,1.18),(.64,.42,.58),SHELL,root); shell.rotation_euler[0]=math.radians(-10)
    uv('Toto head',(0,-.05,1.92),(.53,.47,.48),GREEN,root,32,24)
    for ex in (-.2,.2):
        uv('Toto eye',(ex,-.46,2.02),(.14,.06,.18),WHITE,root)
        uv('Toto pupil',(ex+.02,-.51,2.02),(.075,.035,.12),BLACK,root)
    uv('Toto cheek',(0,-.48,1.82),(.2,.07,.1),YELLOW,root)
    mouth=uv('Toto smile',(0,-.55,1.78),(.12,.035,.065),mat('Toto mouth',(.2,.025,.025)),root)
    arms=[]
    for s in (-1,1):
        arms.append(uv('Toto arm',(s*.55,-.02,1.2),(.16,.2,.32),GREEN,root))
        uv('Toto foot',(s*.35,0,.28),(.24,.3,.18),GREEN,root)
    return root,mouth,arms

# stage/environment
uv('Sky dome',(0,5,3),(22,2,16),SKY)
cube('Soft grass ground',(0,1,-.35),(22,22,.5),GRASS,0)
# distant hills
for x,z,s in [(-7,.1,3),(-3,.2,2.5),(3,.15,3),(7,.1,2.6)]: uv('Rounded green hill',(x,4,z),(s,1.1,s*.7),mat('Hill green '+str(x),(.12,.42+((x+7)/40),.16)))
# trees for forest/meadow/river
if BG in ('forest','meadow','river'):
    for x in (-7,-5,5,7):
        cyl('Tree trunk',(x,2,1.5),.28,3,BROWN); uv('Tree crown',(x,2,3.3),(1.25,1,1.25),GRASS)
if BG=='castle':
    cube('Castle keep',(0,3,2),(4,1.5,4),mat('Castle cream',(.95,.75,.55)))
    for x in (-1.3,0,1.3):
        cube('Castle tower',(x,2.8,4),(0.75,.8,2),mat('Castle tower',(.96,.8,.63)))
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.62,radius2=0,depth=1.3,location=(x,2.8,5.6)); bpy.context.object.data.materials.append(PURPLE)
if BG=='night':
    scene.world.color=(.015,.02,.1); SKY.diffuse_color=(.015,.02,.1)
    uv('Moon',(4,1,8),(1.1,.25,1.1),YELLOW)
    for i in range(24):
        x=((i*37)%150)/10-7.5; z=5+(i*19%80)/10; uv('Star',(x,0,z),(.055,.055,.055),WHITE,seg=12,rings=8)

# character positions, use original logical character names
n=max(1,len(CHARS)); xs={1:[0],2:[-2.1,2.1],3:[-3.1,0,3.1]}[min(n,3)]
rigs=[]
for i,item in enumerate(CHARS[:3]):
    key=item[0] if isinstance(item,list) else item
    who=key.split('_')[0].lower()
    maker={'milo':make_milo,'bibi':make_bibi,'toto':make_toto}.get(who,make_milo)
    rigs.append((who,*maker(xs[i])))

# props in a neat row; use real 3D geometry
prop_material={'apple':RED,'strawberry':RED,'grapes':PURPLE,'banana':YELLOW,'star':GOLD,'heart':PINK,'crown':GOLD,'gift':PINK,'ball':BLUE,'diamond':AQUA,'trophy':GOLD,'chest':BROWN,'key':GOLD,'book':mat('Book cover',(.08,.22,.65)),'sun':YELLOW,'flower_pink':PINK,'flower_orange':GOLD,'flower_green':GRASS,'flower_purple':PURPLE,'rainbow':PINK}
for i,p in enumerate(PROPS[:10]):
    key=p[0] if isinstance(p,list) else str(p); x=(i-(min(len(PROPS),10)-1)/2)*1.05
    m=prop_material.get(key,GOLD)
    if key in ('apple','strawberry','grapes','ball','diamond','sun'):
        uv('3D '+key,(x,-1.1,3.5),(.38,.32,.38),m)
    elif key=='banana':
        uv('3D banana',(x,-1.1,3.5),(.52,.22,.2),YELLOW).rotation_euler[1]=.35
    elif key=='book':
        cube('3D book',(x,-1.1,3.5),(.72,.16,.55),m)
    else:
        bpy.ops.mesh.primitive_torus_add(major_radius=.24,minor_radius=.09,location=(x,-1.1,3.5)); bpy.context.object.data.materials.append(m)

# headings/captions
if DATA.get('big'): text_obj(DATA['big'],(-3.1,-2.0,6.2),.85,GOLD)
if DATA.get('caption'): text_obj(DATA['caption'],(-3.2,-2.0,5.3),.42,WHITE)

# Lighting and camera
ld=bpy.data.lights.new('Large softbox','AREA'); lo=bpy.data.objects.new('Large softbox',ld); scene.collection.objects.link(lo); lo.location=(-5,-8,11); ld.energy=1500; ld.size=8
ld2=bpy.data.lights.new('Warm fill','AREA'); lo2=bpy.data.objects.new('Warm fill',ld2); scene.collection.objects.link(lo2); lo2.location=(6,1,8); ld2.energy=900; ld2.size=7
camd=bpy.data.cameras.new('Portrait camera'); cam=bpy.data.objects.new('Portrait camera',camd); scene.collection.objects.link(cam); cam.location=(0,-18,5.0); target=Vector((0,0,2.6)); cam.rotation_euler=(target-Vector(cam.location)).to_track_quat('-Z','Y').to_euler(); camd.lens=48; scene.camera=cam

# Animate bobbing, arm gestures, talking mouth, and a gentle camera push-in.
for who,root,mouth,arms in rigs:
    for f in range(1,scene.frame_end+1, max(1,FPS//2)):
        t=(f-1)/FPS; speaker=(who==WHO)
        root.location.z=.08+abs(math.sin(t*4.0))*.16
        root.location.x += math.sin(t*1.1)*.002
        root.keyframe_insert(data_path='location',frame=f)
        mouth.scale=(.16,.035,.055+(.09*abs(math.sin(t*11)) if speaker else .01)); mouth.keyframe_insert(data_path='scale',frame=f)
        for j,a in enumerate(arms):
            a.rotation_euler[1]=math.sin(t*5+j*math.pi)*(.35 if speaker else .12); a.keyframe_insert(data_path='rotation_euler',frame=f)
for f in range(1,scene.frame_end+1):
    scene.frame_set(f)
    cam.location.x=.16*math.sin((f/FPS)*.5); cam.keyframe_insert(data_path='location',frame=f) if f in (1,scene.frame_end) else None
scene.frame_set(1)
bpy.ops.render.render(animation=True)
# Encode the rendered image sequence into the silent MP4 expected by kids_daily.py.
pattern=os.path.join(FRAME_DIR, 'frame_%04d.png')
cmd=['ffmpeg','-y','-framerate',str(FPS),'-i',pattern,'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',OUT]
subprocess.run(cmd, check=True)
