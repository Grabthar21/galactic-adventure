"""Wooden Shield for Arthur: five rough planks, two battens and an arm strap on the back,
nail heads on the front. One material with a small painted atlas texture.
Shield faces -Y (front), long axis Z, width X, centred on the origin. Metres."""
import bpy, bmesh, math, random
from mathutils import Vector as V
from PIL import Image, ImageDraw, ImageFilter
random.seed(7)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

# ---------- texture atlas: 4x4 cells of 128 px ----------
T=512; C=128
img=Image.new('RGB',(T,T)); d=ImageDraw.Draw(img)
def cell(ix,iy,base,grain,streaks=18,knot=False):
    x0,y0=ix*C,iy*C
    d.rectangle((x0,y0,x0+C-1,y0+C-1),fill=base)
    for i in range(streaks):  # long soft grain strokes running along V
        x=x0+random.randint(4,C-5); w=random.randint(2,5)
        d.line((x,y0,x+random.randint(-6,6),y0+C),fill=grain,width=w)
    if knot:
        cx,cy=x0+random.randint(30,98),y0+random.randint(30,98)
        d.ellipse((cx-9,cy-14,cx+9,cy+14),outline=grain,width=4)
planks=[(156,106,70),(168,118,80),(146,98,64),(162,112,74),(150,104,68)]
for i,c in enumerate(planks):
    cell(i%4,i//4,c,tuple(int(v*0.82) for v in c),knot=(i in (1,3)))
cell(1,1,(110,72,48),(92,60,40))            # battens
cell(2,1,(71,48,39),(60,40,32),streaks=6)   # leather strap (Arthur's vest brown)
cell(3,1,(64,60,56),(58,54,50),streaks=0)   # nail heads
img=img.filter(ImageFilter.GaussianBlur(1.2))
img.save("/home/claude/shield/T_WoodenShield_D.png")
def uv_cell(ix,iy): return (ix*C+6)/T,1-(iy*C+C-6)/T,(ix*C+C-6)/T,1-(iy*C+6)/T

def add_box(name, cx, cz, w, h, t, y, cellxy, bevel=0.006, taper_top=0.0, rounded=False):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        v.co.x*=w; v.co.y*=t; v.co.z*=h
        if v.co.z>0 and taper_top: v.co.z+= taper_top*(v.co.x/w)  # slanted, hand-cut top
    bmesh.ops.translate(bm,verts=bm.verts,vec=V((cx,y,cz)))
    if bevel: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=2,profile=0.6,affect='EDGES')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    # box-project UVs into the part's cell: U across the part's width, V along its length
    u0,v0,u1,v1=uv_cell(*cellxy)
    uvl=me.uv_layers.new()
    xs=[v.co.x for v in me.vertices]; zs=[v.co.z for v in me.vertices]; ys=[v.co.y for v in me.vertices]
    xmn,xmx,zmn,zmx=min(xs),max(xs),min(zs),max(zs)
    long_is_z = (zmx-zmn) >= (xmx-xmn)
    for p in me.polygons:
        for li in p.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co
            a=(co.x-xmn)/max(xmx-xmn,1e-6); b=(co.z-zmn)/max(zmx-zmn,1e-6)
            if not long_is_z: a,b=b,a
            uvl.data[li].uv=(u0+(u1-u0)*a, v0+(v1-v0)*b)
    for p in me.polygons: p.use_smooth=False
    return ob

parts=[]
W=0.09; GAP=0.004; T_=0.024
for i in range(5):
    cx=(i-2)*(W+GAP)
    h=0.56-abs(i-2)*0.035+random.uniform(-0.012,0.012)
    parts.append(add_box(f"plank{i}",cx,random.uniform(-0.006,0.006),W,h,T_,0.0,(i%4,i//4),taper_top=random.uniform(-0.03,0.03)))
span=5*W+4*GAP
for z in (0.15,-0.15):   # battens on the back
    parts.append(add_box("batten",0,z,span-0.02,0.07,0.022,T_/2+0.011,(1,1)))
# arm strap and hand grip on the back
parts.append(add_box("strap",0,0.06,0.20,0.045,0.012,T_/2+0.022+0.03,(2,1),bevel=0.003))
parts.append(add_box("grip",0,-0.08,0.13,0.035,0.016,T_/2+0.022+0.035,(2,1),bevel=0.004))
for z in (0.06,-0.08):
    for x in (-0.11,0.11):  # strap posts
        parts.append(add_box("post",x,z,0.02,0.03,0.05,T_/2+0.03,(2,1),bevel=0.003))
# nail heads on the front where battens cross each plank
for z in (0.15,-0.15):
    for i in range(5):
        parts.append(add_box("nail",(i-2)*(W+GAP),z,0.014,0.014,0.006,-T_/2-0.002,(3,1),bevel=0.002))

# join, one material
bpy.ops.object.select_all(action='DESELECT')
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
sh=bpy.context.view_layer.objects.active; sh.name="SM_WoodenShield"; sh.data.name="SM_WoodenShield"
mat=bpy.data.materials.new("M_WoodenShield"); mat.use_nodes=True
bsdf=mat.node_tree.nodes["Principled BSDF"]
tex=mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image=bpy.data.images.load("/home/claude/shield/T_WoodenShield_D.png")
mat.node_tree.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value=0.85
sh.data.materials.append(mat)
print("tris",sum(len(p.vertices)-2 for p in sh.data.polygons),"dims",tuple(round(x,3) for x in sh.dimensions))
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/shield/WoodenShield.blend")
bpy.ops.export_scene.fbx(filepath="/home/claude/shield/SM_WoodenShield.fbx",use_selection=True,apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE',path_mode='STRIP',bake_space_transform=False)

# Unreal export (Arthur's cm recipe): geometry x100, scene unit scale 0.01, FBX_SCALE_NONE
import mathutils
sh.data.transform(mathutils.Matrix.Scale(100,4)); bpy.context.scene.unit_settings.scale_length=0.01
bpy.ops.export_scene.fbx(filepath="/home/claude/shield/SM_WoodenShield.fbx",use_selection=True,apply_scale_options='FBX_SCALE_NONE',mesh_smooth_type='FACE',path_mode='STRIP')
