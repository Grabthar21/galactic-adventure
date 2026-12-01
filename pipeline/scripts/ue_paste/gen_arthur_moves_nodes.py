"""Builds Arthur_Moves_Nodes.txt for BP_Arthur's Event Graph: dodge roll + jump cancels the combo.

Left Shift (roll), replaces the old "Dodge roll" nodes:
  - ignored while already rolling or in the air
  - otherwise turns toward the held WASD direction (if any) and plays AM_SprintRoll. Every
    montage shares DefaultGroup, so starting the roll cuts off a sword swing or the shield
    guard at once: the combo's queued next hit and pending damage check "still swinging"
    and do nothing.
  - the shield goes back to its carry spot (in case the roll cut off a block)
Jump (Event On Jumped): stops the three combo swings so a combo doesn't carry on in the air.
The combo itself won't start in the air (gen_arthur_combo2_nodes.py).
Run: python gen_arthur_moves_nodes.py -> Arthur_Moves_Nodes.txt
"""
import os
from t3d import G, Node, ENGINE
from face_input import face_input
from gen_arthur_block_nodes import CARRY_LOC, CARRY_ROT

ROLL = "/Game/Characters/ArthurPipeline/Moves/AM_SprintRoll.AM_SprintRoll"
C = "/Game/Characters/ArthurPipeline/Combat"
SWINGS = ["AM_Hit1", "AM_Hit2b", "AM_Hit3"]

g = G("Mv")
L = g.link
g.comment("Box", -100, -160, 2900, 1150,
          "Roll (Left Shift): rolls toward the held direction; cuts a sword combo or block short. Not while rolling or in the air. "
          "Jumping cuts a sword combo short.")

# ---------- roll ----------
key = g.input_key("Shift", "LeftShift", 0, 0)
mesh = g.get("Mesh", "Mesh", 0, 300, "object", obj=ENGINE.format("SkeletalMeshComponent"), owner="Character")
anim = g.fn("Anim", "SkeletalMeshComponent", "GetAnimInstance", 200, 300, outs={"ReturnValue": "o:AnimInstance"})
L(mesh["Mesh"], anim["self"])
rolling = g.fn("Rolling", "AnimInstance", "Montage_IsPlaying", 420, 300, {"Montage": "o:AnimMontage"}, {"ReturnValue": "b"})
rolling["Montage"].default_object = ROLL
L(anim["ReturnValue"], rolling["self"])
cmc = g.get("Cmc", "CharacterMovement", 200, 440, "object", obj=ENGINE.format("CharacterMovementComponent"), owner="Character")
air = g.fn("Air", "PawnMovementComponent", "IsFalling", 420, 440, outs={"ReturnValue": "b"})
L(cmc["CharacterMovement"], air["self"])
busy = g.math("Busy", "BooleanOR", 660, 360, {"A": "b", "B": "b"}, "b")
L(rolling["ReturnValue"], busy["A"]); L(air["ReturnValue"], busy["B"])
br = g.branch("Can", 260, 0)
L(key["Pressed"], br["execute"]); L(busy["ReturnValue"], br["Condition"])
steer, exits = face_input(g, "Aim", 900, 0)
L(br["else"], steer["execute"])
roll = g.fn("Roll", "Character", "PlayAnimMontage", 1700, 0, {"AnimMontage": "o:AnimMontage", "InPlayRate": ("f", 1.0)},
            {"ReturnValue": "f"}, pure=False, self_ctx=True)
roll["AnimMontage"].default_object = ROLL
for e in exits:
    L(e, roll["execute"])
shield = g.var("Shield", "Shield", "o:StaticMeshComponent", 1700, 300)
carry = g.fn("Carry", "SceneComponent", "K2_SetRelativeLocationAndRotation", 2000, 0,
             {"NewLocation": ("v", CARRY_LOC), "NewRotation": "r", "bSweep": ("b", False), "bTeleport": ("b", True)}, pure=False)
carry["NewRotation"].default = ",".join(f"{c:.6f}" for c in CARRY_ROT)
L(shield["Shield"], carry["self"]); L(roll["then"], carry["execute"])

# ---------- jump cancels the combo ----------
JY = 700
jumped = g.event("Jumped", "Character", "OnJumped", 0, JY)
prev = jumped
for i, m in enumerate(SWINGS):
    n = g.fn(f"StopSwing{i + 1}", "Character", "StopAnimMontage", 300 + i * 300, JY, {"AnimMontage": "o:AnimMontage"},
             pure=False, self_ctx=True)
    n["AnimMontage"].default_object = f"{C}/{m}.{m}"
    L(prev["then"], n["execute"])
    prev = n

if __name__ == "__main__":
    nodes, links = g.check()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Arthur_Moves_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(f"{nodes} nodes, {links} links -> {out}")
