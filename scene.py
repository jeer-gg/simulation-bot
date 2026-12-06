"""Blender background renderer; consumes the tested race trajectory."""
import bpy, math, json, os
from mathutils import Vector
D=json.load(open(os.getenv('RACE_JSON','race.json')))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=int(os.getenv('SAMPLES','48')); s.cycles.use_denoising=False
s.cycles.max_bounces=4; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2
s.render.resolution_x=int(os.getenv('WIDTH','540')); s.render.resolution_y=int(os.getenv('HEIGHT','960')); s.render.resolution_percentage=100
s.render.fps=D['fps']; s.frame_start=1; s.frame_end=len(D['frames']); s.render.threads_mode='FIXED'; s.render.threads=int(os.getenv('THREADS','2'))
s.world=bpy.data.worlds.new('Studio'); s.world.use_nodes=True; bg=s.world.node_tree.nodes['Background']; bg.inputs[0].default_value=(.075,.11,.18,1); bg.inputs[1].default_value=.5
s.view_settings.view_transform='AgX' if bpy.app.version >= (4,0,0) else 'Filmic'
if os.path.isfile('assets/studio.hdr'):
    nodes=s.world.node_tree.nodes; env=nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(os.path.abspath('assets/studio.hdr')); s.world.node_tree.links.new(env.outputs['Color'],bg.inputs['Color']); bg.inputs[1].default_value=.35
def mat(name,c,metal=0,rough=.35):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
def rgb(h):
    a=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a)
C=D.get('creative',{}); themes={'neon':('#101b39','#24e5f2','#ffb52b'),'candy':('#713e78','#ff98dc','#fff1a0'),'ice':('#143b68','#a1eaff','#e9f8ff'),'volcano':('#35182d','#ff512d','#ffca45'),'space':('#17143e','#7e66ff','#6efaff')}; colors=themes.get(C.get('theme'),themes['neon']); board=mat('Arena',rgb(colors[0]),.12,.38); rail=mat('Rail',rgb(colors[1]),.25,.3); peg=mat('Peg',rgb(colors[2]),.15,.28); white=mat('Ivory',(.8,.83,.84),0,.5); black=mat('Dark tile',(.012,.018,.025),0,.5)
# Procedural PBR surface, no external texture needed.
n=board.node_tree.nodes; l=board.node_tree.links; noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=85; bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.14; bump.inputs['Distance'].default_value=.025; l.new(noise.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs['Normal'],n.get('Principled BSDF').inputs['Normal'])
def box(name,loc,dim,m,bevel=.05):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
    if bevel: mod=o.modifiers.new('Soft edges','BEVEL'); mod.width=bevel; mod.segments=3; o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
box('Arena',(0,.48,4.0),(7.0,.4,11.6),board,.15)
for x in [-3.45,3.45]: box('Rail',(x,-.12,4.0),(.16,1.1,11.6),rail)
for z in [-1.65,9.7]: box('Rail',(0,-.12,z),(7,1.1,.24),rail)
for x,z,r in D['pegs']:
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=.85,location=(x,-.08,z),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.data.materials.append(peg); mod=o.modifiers.new('Bevel','BEVEL'); mod.width=.035; mod.segments=3
for i in range(14):
    for j in range(2): box('Finish tile',(-3.25+i*.5,.24,.30+j*.20),(.5,.035,.2),white if (i+j)%2==0 else black,0)
for i,(name,color) in enumerate(D['teams']):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.25)
    o=bpy.context.object; o.name=name
    palette={'RD':'#ff163e','MEX':'#00ef91','COL':'#ffce00','ARG':'#00aaff','BRA':'#a5f000','ESP':'#b533ff'}
    vivid=rgb(color)
    m=mat(name,vivid,.03,.23)
    nodes=m.node_tree.nodes; links=m.node_tree.links
    p=nodes.get('Principled BSDF')
    coat=p.inputs.get('Coat Weight') or p.inputs.get('Clearcoat')
    if coat is not None: coat.default_value=.35
    emission=p.inputs.get('Emission Color') or p.inputs.get('Emission')
    if emission is not None: emission.default_value=(*vivid,1)
    if p.inputs.get('Emission Strength') is not None: p.inputs['Emission Strength'].default_value=.12
    tex=nodes.new('ShaderNodeTexCoord'); wave=nodes.new('ShaderNodeTexWave')
    wave.wave_type='BANDS'; wave.bands_direction='Z'; wave.inputs['Scale'].default_value=1.4
    wave.inputs['Distortion'].default_value=2.0
    ramp=nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation='EASE'
    ramp.color_ramp.elements[0].position=.12; ramp.color_ramp.elements[0].color=(*(v*.20 for v in vivid),1)
    ramp.color_ramp.elements[1].position=.45; ramp.color_ramp.elements[1].color=(*vivid,1)
    accent=ramp.color_ramp.elements.new(.90); accent.color=(*(v*.70+.30 for v in vivid),1)
    links.new(tex.outputs['Generated'],wave.inputs['Vector']); links.new(wave.outputs['Fac'],ramp.inputs[0]); 
    if C.get('pattern','waves')=='waves': links.new(ramp.outputs['Color'],p.inputs['Base Color'])
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    for f,positions in enumerate(D['frames'],1):
        x,z=positions[i]; o.location=(x,D['depths'][f-1][i],z); o.rotation_mode='QUATERNION'; q=D['rotations'][f-1][i]; o.rotation_quaternion=(q[3],q[0],q[1],q[2]); o.keyframe_insert(data_path='location',frame=f); o.keyframe_insert(data_path='rotation_quaternion',frame=f)
    # Every rendered frame has an explicit sample; no rigid-body bake/cache dependency.
bpy.ops.object.camera_add(location=(0,-22,4.5)); cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,4.5))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.sensor_fit='VERTICAL'; cam.data.ortho_scale=13.8; s.camera=cam
for loc,power,size,col in [((-4,-6,10),1500,5,(.74,.87,1)),((4,-4,6),1000,4,(1,.78,.52)),((0,-3,-2),500,4,(.6,.84,1))]:
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.data.energy=power; l.data.color=tuple(v*.7+w*.3 for v,w in zip(col,{'warm':(1,.68,.40),'cool':(.55,.80,1),'balanced':(1,1,1)}.get(C.get('light'),(1,1,1)))); l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(Vector((0,0,4.5))-l.location).to_track_quat('-Z','Y').to_euler()
os.makedirs('frames',exist_ok=True); s.render.image_settings.file_format='PNG'; s.render.filepath=os.path.abspath('frames')+'/frame_'; s.frame_set(1)
if os.getenv('STILL_ONLY')=='1':
    s.frame_set(min(48,s.frame_end)); s.render.filepath=os.path.abspath('still.png'); bpy.ops.render.render(write_still=True)
else:
    s.frame_start=int(os.getenv('FRAME_START','1')); s.frame_end=int(os.getenv('FRAME_END',str(s.frame_end)))
    bpy.ops.render.render(animation=True)
