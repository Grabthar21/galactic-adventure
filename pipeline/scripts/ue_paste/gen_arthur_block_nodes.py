"""Builds Arthur_Block_Nodes.txt for BP_Arthur's Event Graph: hold Right Mouse to raise the shield.

Pressed:  Arthur stops (MaxWalkSpeed 0), turns to where the camera looks, plays AM_ShieldGuard
          (the sword-and-shield ready pose, held) and moves the shield to its upright guard spot.
Released: guard ends (0.15 s blend), MaxWalkSpeed back to RUN_SPEED, shield back to its carry spot.
The wolves check "AM_ShieldGuard playing and Arthur facing me" when they bite: the Wooden
Shield blocks 2 and a bite is 1, so a raised shield stops it and bounces the wolf off
(see gen_wolf_nodes.py). Rolling or swinging replaces the guard montage, which ends the block.
No new variables needed.
Run: python gen_arthur_block_nodes.py -> Arthur_Block_Nodes.txt
"""
import os
from t3d import G, ENGINE

GUARD = "/Game/Characters/ArthurPipeline/Combat/AM_ShieldGuard.AM_ShieldGuard"
RUN_SPEED = 500.0
# Shield relative to lowerarm_l (pitch, yaw, roll), measured from the AM_ShieldGuard pose.
CARRY_LOC, CARRY_ROT = (10.952815, -2.288486, 5.546418), (-22.421421, -89.999951, -89.999982)
GUARD_LOC, GUARD_ROT = (10.480127, 6.661260, 2.572990), (18.360105, 178.713742, -124.227032)
CMC = "CharacterMovementComponent"

g = G("Block")
L = g.link
g.comment("Box", -100, -160, 2600, 760,
          "Shield block (Right Mouse): hold to raise the Wooden Shield (stand still, face where the camera looks, shield upright). "
          "Wolves can't bite through it from the front.")
key = g.input_key("Rmb", "RightMouseButton", 0, 0)
cmc = g.get("Cmc", "CharacterMovement", 0, 300, "object", obj=ENGINE.format(CMC), owner="Character")

stop = g.set("Stop", "MaxWalkSpeed", 300, 0, "real", sub="float", owner=CMC, value="0.000000")
L(cmc["CharacterMovement"], stop["self"]); L(key["Pressed"], stop["execute"])
# face where the camera looks (yaw only)
crot = g.fn("CRot", "Pawn", "GetControlRotation", 560, 260, outs={"ReturnValue": "r"})
brk = g.fn("Brk", "KismetMathLibrary", "BreakRotator", 780, 260, {"InRot": "r"}, {"Roll": "f", "Pitch": "f", "Yaw": "f"})
L(crot["ReturnValue"], brk["InRot"])
mk = g.fn("Mk", "KismetMathLibrary", "MakeRotator", 1000, 260, {"Roll": ("f", 0.0), "Pitch": ("f", 0.0), "Yaw": "f"}, {"ReturnValue": "r"})
L(brk["Yaw"], mk["Yaw"])
face = g.fn("Face", "Actor", "K2_SetActorRotation", 560, 0, {"NewRotation": "r", "bTeleportPhysics": ("b", False)},
            {"ReturnValue": "b"}, pure=False)
L(mk["ReturnValue"], face["NewRotation"]); L(stop["then"], face["execute"])
guard = g.fn("Guard", "Character", "PlayAnimMontage", 860, 0, {"AnimMontage": "o:AnimMontage", "InPlayRate": ("f", 1.0)},
             {"ReturnValue": "f"}, pure=False, self_ctx=True)
guard["AnimMontage"].default_object = GUARD
L(face["then"], guard["execute"])

# the strap holds the shield along the forearm, which suits the arm hanging down; in the guard the
# forearm crosses the chest, so move the shield to an upright, forward-facing guard spot while blocking
shield = g.var("Shield", "Shield", "o:StaticMeshComponent", 1160, 300)
def place(tag, x, y, loc, rot):
    n = g.fn(tag, "SceneComponent", "K2_SetRelativeLocationAndRotation", x, y,
             {"NewLocation": ("v", loc), "NewRotation": "r", "bSweep": ("b", False), "bTeleport": ("b", True)}, pure=False)
    n["NewRotation"].default = ",".join(f"{c:.6f}" for c in rot)
    L(shield["Shield"], n["self"])
    return n
up = place("ShieldUp", 1160, 0, GUARD_LOC, GUARD_ROT)
L(guard["then"], up["execute"])

lower = g.fn("Lower", "Character", "StopAnimMontage", 300, 520, {"AnimMontage": "o:AnimMontage"}, pure=False, self_ctx=True)
lower["AnimMontage"].default_object = GUARD
L(key["Released"], lower["execute"])
go = g.set("Go", "MaxWalkSpeed", 600, 520, "real", sub="float", owner=CMC, value=f"{RUN_SPEED:.6f}")
L(cmc["CharacterMovement"], go["self"]); L(lower["then"], go["execute"])
down = place("ShieldDown", 900, 520, CARRY_LOC, CARRY_ROT)
L(go["then"], down["execute"])

if __name__ == "__main__":
    nodes, links = g.check()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Arthur_Block_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(f"{nodes} nodes, {links} links -> {out}")
