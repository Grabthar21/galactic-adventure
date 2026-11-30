import bpy, sys
import importlib, anim, clips, ikrig
bpy.ops.wm.open_mainfile(filepath="/home/claude/wolf/rig/wolf_rigged.blend")
bpy.context.scene.render.fps=30
arm,E,rest=ikrig.setup()
def depth(b): return 0 if b.parent is None else 1+depth(b.parent)
order=[b.name for b in sorted(arm.pose.bones,key=depth)]
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for c in clips.CLIPS:
    if only and c.name not in only: continue
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
    act=anim.bake(arm,E,rest,c,order)
    print("baked",c.name,c.frames)
arm.animation_data.action=None
for pb in arm.pose.bones:
    pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
    for con in list(pb.constraints): pb.constraints.remove(con)
for o in list(bpy.data.objects):
    if o.name.startswith("IK_"): bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/wolf/rig/wolf_anim.blend")
