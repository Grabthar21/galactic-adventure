"""Builds Arthur_Block_Nodes.txt for BP_Arthur's Event Graph: hold Right Mouse to raise the shield.

Pressed:  Arthur stops (MaxWalkSpeed 0), turns toward the cursor, plays AM_ShieldGuard
          (the sword-and-shield ready pose, held).
Released: guard ends (0.15 s blend), MaxWalkSpeed back to RUN_SPEED.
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
CMC = "CharacterMovementComponent"

g = G("Block")
L = g.link
g.comment("Box", -100, -160, 2600, 760,
          "Shield block (Right Mouse): hold to raise the Wooden Shield (stand still, face the cursor). "
          "Wolves can't bite through it from the front.")
key = g.input_key("Rmb", "RightMouseButton", 0, 0)
cmc = g.get("Cmc", "CharacterMovement", 0, 300, "object", obj=ENGINE.format(CMC), owner="Character")

stop = g.set("Stop", "MaxWalkSpeed", 300, 0, "real", sub="float", owner=CMC, value="0.000000")
L(cmc["CharacterMovement"], stop["self"]); L(key["Pressed"], stop["execute"])
# face the cursor (same maths as the combo's aim)
pcon = g.fn("PC", "GameplayStatics", "GetPlayerController", 560, 260, {"PlayerIndex": ("i", 0)}, {"ReturnValue": "o:PlayerController"})
conv = g.fn("Mouse", "PlayerController", "DeprojectMousePositionToWorld", 560, 0, outs={
    "WorldLocation": "v", "WorldDirection": "v", "ReturnValue": "b"}, pure=False)
L(pcon["ReturnValue"], conv["self"]); L(stop["then"], conv["execute"])
far = g.math("Far", "Multiply_VectorFloat", 820, 260, {"A": "v", "B": ("d", 100000.0)}, "v")
L(conv["WorldDirection"], far["A"])
end = g.math("End", "Add_VectorVector", 1020, 260, {"A": "v", "B": "v"}, "v")
L(conv["WorldLocation"], end["A"]); L(far["ReturnValue"], end["B"])
me = g.fn("Me", "Actor", "K2_GetActorLocation", 1020, 400, outs={"ReturnValue": "v"})
hit = g.fn("Plane", "KismetMathLibrary", "LinePlaneIntersection_OriginNormal", 1240, 260,
           {"LineStart": "v", "LineEnd": "v", "PlaneOrigin": "v", "PlaneNormal": ("v", (0, 0, 1))},
           {"T": "f", "Intersection": "v", "ReturnValue": "b"})
L(conv["WorldLocation"], hit["LineStart"]); L(end["ReturnValue"], hit["LineEnd"]); L(me["ReturnValue"], hit["PlaneOrigin"])
d = g.math("D", "Subtract_VectorVector", 1460, 260, {"A": "v", "B": "v"}, "v")
L(hit["Intersection"], d["A"]); L(me["ReturnValue"], d["B"])
flat = g.math("Flat", "Multiply_VectorVector", 1660, 260, {"A": "v", "B": ("v", (1, 1, 0))}, "v")
L(d["ReturnValue"], flat["A"])
rot = g.math("Rot", "Conv_VectorToRotator", 1860, 260, {"InVec": "v"}, "r")
L(flat["ReturnValue"], rot["InVec"])
face = g.fn("Face", "Actor", "K2_SetActorRotation", 860, 0, {"NewRotation": "r", "bTeleportPhysics": ("b", False)},
            {"ReturnValue": "b"}, pure=False)
L(rot["ReturnValue"], face["NewRotation"]); L(conv["then"], face["execute"])
guard = g.fn("Guard", "Character", "PlayAnimMontage", 1160, 0, {"AnimMontage": "o:AnimMontage", "InPlayRate": ("f", 1.0)},
             {"ReturnValue": "f"}, pure=False, self_ctx=True)
guard["AnimMontage"].default_object = GUARD
L(face["then"], guard["execute"])

lower = g.fn("Lower", "Character", "StopAnimMontage", 300, 520, {"AnimMontage": "o:AnimMontage"}, pure=False, self_ctx=True)
lower["AnimMontage"].default_object = GUARD
L(key["Released"], lower["execute"])
go = g.set("Go", "MaxWalkSpeed", 600, 520, "real", sub="float", owner=CMC, value=f"{RUN_SPEED:.6f}")
L(cmc["CharacterMovement"], go["self"]); L(lower["then"], go["execute"])

if __name__ == "__main__":
    nodes, links = g.check()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Arthur_Block_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(f"{nodes} nodes, {links} links -> {out}")
