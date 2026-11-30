"""Rebuilds the rigged, animated wolf from the Sprixen model (run with Blender's Python / the bpy module).

  python build_wolf.py <work_dir>

1. downloads the Sprixen GLB (model cmx3os3ly0hghkt2tjra4vb4i, from the user's character sheet, Side view)
2. s1_cleanup: nose to -Y, feet on the floor, shoulder (with ruff) 75 cm, merge seams -> wolf_clean.blend
3. s2_rig: 33-bone quadruped skeleton (root, pelvis, spine x3, neck x2, head, jaw, ears, tail x4,
   scapula/upperarm/lowerarm/hand/finger, thigh/calf/foot/toe) + heat weights -> wolf_heat.blend
4. s3_weights: rule fixes (no left/right bleed, ruff follows spine/neck, clean jaw and ear areas) -> wolf_rigged.blend
5. s4_animate: procedural clips (legs by IK targets, then baked to plain keys, in place, 30 fps) -> wolf_anim.blend
The scripts use absolute paths under /home/claude/wolf/rig; change WORK below if running elsewhere.
"""
import os, sys, subprocess, urllib.request
WORK = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/wolf/rig"
URL = "https://api.sprixen.com/public/uploads/models-3d/cmwckfmfl10zlvl6d2wgskgpu/cmx3os3ly0hghkt2tjra4vb4i.glb"
os.makedirs(WORK, exist_ok=True)
src = os.path.join(WORK, "wolf_src.glb")
if not os.path.exists(src):
    urllib.request.urlretrieve(URL, src)
here = os.path.dirname(os.path.abspath(__file__))
for s in ("s1_cleanup.py", "s2_rig.py", "s3_weights.py", "s4_animate.py"):
    code = open(os.path.join(here, s)).read().replace("/home/claude/wolf/rig", WORK)
    subprocess.run([sys.executable, "-c", f"import os,sys;os.chdir({WORK!r});sys.path.insert(0,{here!r});import bpy;exec({code!r})"], check=True)
print("done:", os.path.join(WORK, "wolf_anim.blend"))
