import bpy, mathutils, math
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath="/home/claude/wolf/rig/wolf_clean.blend")
mesh=bpy.data.objects["SK_Wolf"]
arm_d=bpy.data.armatures.new("SKEL_Wolf"); arm=bpy.data.objects.new("Armature",arm_d)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
E=arm_d.edit_bones
def b(name,h,t,parent=None,conn=False,roll_up=(0,0,1)):
    e=E.new(name); e.head=V(h); e.tail=V(t)
    if parent: e.parent=E[parent]; e.use_connect=conn
    e.align_roll(V(roll_up))
    return e
b("root",(0,0,0),(0,-0.12,0))
b("pelvis",(0,0.30,0.48),(0,0.14,0.485),"root")
b("spine_01",(0,0.14,0.485),(0,-0.02,0.49),"pelvis",True)
b("spine_02",(0,-0.02,0.49),(0,-0.15,0.50),"spine_01",True)
b("spine_03",(0,-0.15,0.50),(0,-0.22,0.52),"spine_02",True)
b("neck_01",(0,-0.22,0.52),(0,-0.31,0.56),"spine_03",True)
b("neck_02",(0,-0.31,0.56),(0,-0.385,0.58),"neck_01",True)
b("head",(0,-0.385,0.58),(0,-0.62,0.58),"neck_02",True)
b("jaw",(0,-0.40,0.535),(0,-0.56,0.50),"head")
for s,x in (("l",1),("r",-1)):
    b(f"ear_{s}",(0.085*x,-0.40,0.69),(0.088*x,-0.40,0.80),"head",roll_up=(0,-1,0))
    b(f"scapula_{s}",(0.07*x,-0.17,0.58),(0.10*x,-0.20,0.46),"spine_03",roll_up=(0,-1,0))
    b(f"upperarm_{s}",(0.10*x,-0.20,0.46),(0.095*x,-0.14,0.33),f"scapula_{s}",True,(0,-1,0))
    b(f"lowerarm_{s}",(0.095*x,-0.14,0.33),(0.095*x,-0.155,0.09),f"upperarm_{s}",True,(0,-1,0))
    b(f"hand_{s}",(0.095*x,-0.155,0.09),(0.10*x,-0.21,0.03),f"lowerarm_{s}",True,(0,-1,0))
    b(f"finger_{s}",(0.10*x,-0.21,0.03),(0.10*x,-0.275,0.015),f"hand_{s}",True,(0,0,1))
    b(f"thigh_{s}",(0.09*x,0.29,0.46),(0.10*x,0.22,0.32),"pelvis",roll_up=(0,-1,0))
    b(f"calf_{s}",(0.10*x,0.22,0.32),(0.115*x,0.32,0.15),f"thigh_{s}",True,(0,-1,0))
    b(f"foot_{s}",(0.115*x,0.32,0.15),(0.14*x,0.25,0.03),f"calf_{s}",True,(0,-1,0))
    b(f"toe_{s}",(0.14*x,0.25,0.03),(0.145*x,0.18,0.015),f"foot_{s}",True,(0,0,1))
pts=[(0,0.30,0.50),(0,0.39,0.44),(0,0.48,0.35),(0,0.55,0.27),(0,0.615,0.19)]
for i in range(4):
    b(f"tail_0{i+1}",pts[i],pts[i+1],"pelvis" if i==0 else f"tail_0{i}",i>0,(0,0,1))
bpy.ops.object.mode_set(mode='OBJECT')
# skin with heat weights
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
r=bpy.ops.object.parent_set(type='ARMATURE_AUTO')
print("parent", r)
empty=[g.name for g in mesh.vertex_groups if not any(g.index in [x.group for x in v.groups] for v in mesh.data.vertices[:])]
# check unweighted verts
unw=sum(1 for v in mesh.data.vertices if not v.groups or sum(g.weight for g in v.groups)<1e-4)
print("groups",len(mesh.vertex_groups),"unweighted verts",unw)
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/wolf/rig/wolf_heat.blend")
