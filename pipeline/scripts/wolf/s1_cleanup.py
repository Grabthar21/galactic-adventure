import bpy, bmesh, numpy as np, math, mathutils
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath="wolf_src.glb")
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
o.name="SK_Wolf"; o.data.name="SK_Wolf"
for x in list(bpy.context.scene.objects):
    if x!=o: bpy.data.objects.remove(x)
# bake transform: object scale, turn 180 so nose faces -Y
M=mathutils.Matrix.Rotation(math.pi,4,'Z')@o.matrix_world
o.data.transform(M); o.matrix_world=mathutils.Matrix.Identity(4)
P=np.array([v.co for v in o.data.vertices])
# shoulder top: max z within 4cm of front-leg column top region
ymin,ymax=P[:,1].min(),P[:,1].max()
floor=P[:,2].min()
# front legs now at negative y; find withers = top of body above front legs (y where legs reach floor)
low=P[P[:,2]<floor+0.03]
front=low[low[:,1]<0]; hind=low[low[:,1]>0]
fy=front[:,1].mean(); hy=hind[:,1].mean()
band=P[np.abs(P[:,1]-fy)<0.03]
withers=band[:,2].max()-floor
s=0.75/withers
print("floor",floor,"frontY",fy,"hindY",hy,"withers",withers,"scale",s)
cx=(P[:,0].max()+P[:,0].min())/2; cy=(fy+hy)/2
T=mathutils.Matrix.Scale(s,4)@mathutils.Matrix.Translation((-cx,-cy,-floor))
o.data.transform(T)
# merge doubles, drop tiny islands
bm=bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
bm.verts.ensure_lookup_table()
seen=set(); kill=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; seen.add(v.index); g=[]
    while st:
        x=st.pop(); g.append(x)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    if len(g)<12: kill+=g
bmesh.ops.delete(bm, geom=kill, context='VERTS')
bm.to_mesh(o.data); bm.free()
P=np.array([v.co for v in o.data.vertices])
print("removed",len(kill),"verts; now",len(o.data.vertices),"tris",sum(len(p.vertices)-2 for p in o.data.polygons))
print("bounds",P.min(0),P.max(0))
for p in o.data.polygons: p.use_smooth=True
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/wolf/rig/wolf_clean.blend")
