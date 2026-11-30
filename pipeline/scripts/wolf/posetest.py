import bpy, math, sys
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Euler
def pose(arm, d):
    for n,(x,y,z) in d.items():
        pb=arm.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=Euler((math.radians(x),math.radians(y),math.radians(z)))
TEST={"jaw":(25,0,0),"ear_l":(-30,0,0),"ear_r":(0,0,30),"neck_02":(0,0,20),"head":(-15,0,0),
"upperarm_l":(45,0,0),"lowerarm_l":(-70,0,0),"hand_l":(40,0,0),
"thigh_r":(-35,0,0),"calf_r":(50,0,0),"foot_r":(-40,0,0),
"tail_01":(0,0,25),"tail_02":(20,0,15),"tail_03":(0,0,15)}
