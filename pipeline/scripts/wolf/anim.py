import bpy, math, sys
from mathutils import Vector as V, Euler, Quaternion
import ikrig
FPS=30
def ss(t): t=min(max(t,0.0),1.0); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t

class Clip:
    """Procedural clip: legs by paw/wrist targets (IK), the rest by FK rotations (degrees, bone-local XYZ)."""
    def __init__(s,name,frames,loop=True): s.name=name; s.frames=frames; s.loop=loop
    def body(s,f): return {}            # {bone:(x,y,z) deg}
    def root(s,f): return (0,0,0),(0,0,0)  # world offset (m), rotation deg (x,y,z) about world axes
    def leg(s,k,f,rest): return None     # (paw_world, wrist_world) or None = follow body (rest relative)
def apply_frame(arm,E,rest,clip,f):
    off,rot=clip.root(f)
    R=Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    # root bone: local axes X=-wx, Y=-wy, Z=wz
    pr=arm.pose.bones["root"]; pr.rotation_mode='XYZ'
    pr.location=V((-off[0],-off[1],off[2]))
    pr.rotation_euler=Euler((math.radians(-rot[0]),math.radians(-rot[1]),math.radians(rot[2])))
    for b,(x,y,z) in clip.body(f).items():
        pb=arm.pose.bones[b]; pb.rotation_mode='XYZ'; pb.rotation_euler=Euler((math.radians(x),math.radians(y),math.radians(z)))
    for k,(ew,ep,pole) in E.items():
        r=clip.leg(k,f,rest)
        wrist0,paw0,knee0=rest[k]
        if r is None:  # legs ride with the body
            M=R; T=V(off)
            paw=(M@paw0.to_4d()).to_3d()+T; wrist=(M@wrist0.to_4d()).to_3d()+T
        else: paw,wrist=r
        ep.location=paw; ew.location=wrist
        s=1 if k[0]=="F" else -1
        pole.location=(R@(knee0+V((0,0.35*s,0))).to_4d()).to_3d()+V(off)
def bake(arm,E,rest,clip,order):
    sc=bpy.context.scene
    act=bpy.data.actions.new(clip.name); arm.animation_data_create(); arm.animation_data.action=act
    frames=[]
    fk=getattr(clip,'fk',False)
    for pb in arm.pose.bones:
        for c in pb.constraints: c.mute=fk
    for f in range(clip.frames+ (1 if not clip.loop else 1)):
        apply_frame(arm,E,rest,clip,f); bpy.context.view_layer.update()
        frames.append({b:arm.pose.bones[b].matrix.copy() for b in order})
    # strip constraints, then key the captured pose
    saved=[]
    for pb in arm.pose.bones:
        for c in list(pb.constraints): saved.append((pb.name,c.type)); c.mute=True
    for fi,mats in enumerate(frames):
        for b in order:
            pb=arm.pose.bones[b]; pb.rotation_mode='QUATERNION'
            pb.matrix=mats[b]; bpy.context.view_layer.update()
        for b in order:
            pb=arm.pose.bones[b]
            pb.keyframe_insert("rotation_quaternion",frame=fi+1)
            if b in ("root",): pb.keyframe_insert("location",frame=fi+1)
    for pb in arm.pose.bones:
        for c in pb.constraints: c.mute=False
    act.use_fake_user=True
    return act
