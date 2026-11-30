import bpy, math
from mathutils import Vector as V
LEGS={"FL":("upperarm_l","lowerarm_l","hand_l","finger_l",+1),"FR":("upperarm_r","lowerarm_r","hand_r","finger_r",+1),
      "HL":("thigh_l","calf_l","foot_l","toe_l",-1),"HR":("thigh_r","calf_r","foot_r","toe_r",-1)}
def setup():
    arm=bpy.data.objects["Armature"]; sc=bpy.context.scene
    rest={}
    E={}
    for k,(up,lo,hd,tp,polesign) in LEGS.items():
        b_lo=arm.data.bones[lo]; b_hd=arm.data.bones[hd]; b_up=arm.data.bones[up]
        wrist=arm.matrix_world@b_lo.tail_local; paw=arm.matrix_world@b_hd.tail_local
        knee=arm.matrix_world@b_up.tail_local
        rest[k]=(wrist.copy(),paw.copy(),knee.copy())
        ew=bpy.data.objects.new(f"IK_{k}_wrist",None); sc.collection.objects.link(ew); ew.location=wrist
        ep=bpy.data.objects.new(f"IK_{k}_paw",None); sc.collection.objects.link(ep); ep.location=paw
        pole=bpy.data.objects.new(f"IK_{k}_pole",None); sc.collection.objects.link(pole)
        # front elbows point back (+Y), hind knees point forward (-Y)
        pole.location=knee+V((0,0.35*polesign,0))
        c=arm.pose.bones[lo].constraints.new('IK'); c.target=ew; c.pole_target=pole; c.pole_angle=math.radians(-90 if polesign>0 else 90); c.chain_count=2
        d=arm.pose.bones[hd].constraints.new('DAMPED_TRACK'); d.target=ep; d.track_axis='TRACK_Y'
        E[k]=(ew,ep,pole)
    return arm,E,rest
