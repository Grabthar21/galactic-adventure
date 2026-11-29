"""Builds ABP_LockOn_WalkRun_Nodes.txt: paste into ABP_Arthur > Locomotion > Walk / Run state.

Adds a Blend Space Player for BS_Arthur_LockOn (X = Direction, Y = Speed) with
Direction = Calculate Direction(Velocity, Character rotation) and Speed = GroundSpeed.
After pasting: connect its Pose to the state's Output Animation Pose (replaces the old
BS_MM_WalkRun player, which can then be deleted). Not locked on, Arthur faces where he runs,
so Direction stays ~0 and the forward walk/run look the same as before.
Run: python gen_abp_lockon_nodes.py
"""
import os
from t3d import G, Node

BS = "/Script/Engine.BlendSpace'/Game/Characters/ArthurPipeline/LockOn/BS_Arthur_LockOn.BS_Arthur_LockOn'"
g = G("ALock")
L = g.link
speed = g.var("Speed", "GroundSpeed", "d", -700, 120)
vel = g.var("Vel", "Velocity", "v", -1000, -60)
char = g.var("Char", "Character", "o:Character", -1200, 40)
rot = g.fn("Rot", "Actor", "K2_GetActorRotation", -1000, 40, outs={"ReturnValue": "r"})
L(char["Character"], rot["self"])
cdir = g.fn("Dir", "KismetAnimationLibrary", "CalculateDirection", -700, -40,
            {"Velocity": "v", "BaseRotation": "r"}, {"ReturnValue": "f"})
L(vel["Velocity"], cdir["Velocity"]); L(rot["ReturnValue"], cdir["BaseRotation"])
bsp = Node(g, "/Script/AnimGraph.AnimGraphNode_BlendSpacePlayer", "AnimGraphNode_BlendSpacePlayer_ALockOn", -350, -20,
           [f'Node=(BlendSpace="{BS}")'])
bsp.pin("X", cat="real", sub="float", default="0.000000", friendly="Direction")
bsp.pin("Y", cat="real", sub="float", default="0.000000", friendly="Speed")
bsp.pin("Pose", out=True, cat="struct", obj="/Script/CoreUObject.ScriptStruct'/Script/Engine.PoseLink'")
L(cdir["ReturnValue"], bsp["X"]); L(speed["GroundSpeed"], bsp["Y"])

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ABP_LockOn_WalkRun_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(g.check(), out)
