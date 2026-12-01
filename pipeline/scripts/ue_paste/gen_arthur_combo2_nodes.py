"""Builds Arthur_Combo2_Nodes.txt: full-swing 3-hit combo with buffered clicks (replaces the old combo).

Left Mouse:
  - nothing playing        -> hit 1 (full "Sword And Shield Slash")
  - during hit 1           -> hit 2 starts as soon as hit 1 reaches its chain point (just after
                              the blade connects); earlier clicks wait for that point instead of
                              being lost
  - during hit 2           -> hit 3 (leap finisher) the same way
  - no further click       -> the swing plays out fully and Arthur returns to guard
Each hit first turns Arthur toward the held WASD / stick direction (if any).
No new combo starts in the air; jumping or rolling cuts a combo short (see gen_arthur_actions_nodes.py).
Each hit deals its damage at its strike moment (Delay after the montage starts) to the nearest
"Enemy" within REACH in front of Arthur. Sword shows in the hand while attacking and goes back
to the hip 2.5 s after the last click.
Uses existing BP_Arthur variable PendingDamage (no new variables).
Run: python gen_arthur_combo2_nodes.py
"""
import os
from t3d import G, Node, ENGINE
from face_input import face_input

C = "/Game/Characters/ArthurPipeline/Combat"
HITS = [  # montage, rate, strike (montage s), chain point (montage s), damage
    ("AM_Hit1", 1.35, 0.63, 0.767, 1.0),   # chain at frame 24 = where AM_Hit2b's first frame was matched
    ("AM_Hit2b", 1.35, 0.233, 0.367, 1.0),  # starts on hit 1's frame-24 pose, 6-frame bridge into the backhand
    ("AM_Hit3", 1.25, 1.00, None, 2.0),
]
REACH, FRONT = 230.0, 0.3

g = G("Cb2")
L = g.link
path = lambda n: f"{C}/{n}.{n}"  # noqa: E731

g.comment("Box", -100, -160, 4600, 1900,
          "Sword combo v2 (Left Mouse): full swings; click during a swing to queue the next hit (starts just after "
          "the blade connects). Hits 1/1/2 damage at the strike moment to the nearest Enemy in front within 2.3 m.")

lmb = g.input_key("LMB", "LeftMouseButton", 0, 0)
seq = g.seq("Main", 220, 0)
L(lmb["Pressed"], seq["execute"])

mesh = g.get("Mesh", "Mesh", 0, 400, "object", obj=ENGINE.format("SkeletalMeshComponent"), owner="Character")
anim = g.fn("Anim", "SkeletalMeshComponent", "GetAnimInstance", 200, 400, outs={"ReturnValue": "o:AnimInstance"})
L(mesh["Mesh"], anim["self"])


def playing(tag, montage, x, y):
    n = g.fn(tag, "AnimInstance", "Montage_IsPlaying", x, y, {"Montage": "o:AnimMontage"}, {"ReturnValue": "b"})
    n["Montage"].default_object = path(montage)
    L(anim["ReturnValue"], n["self"])
    return n


def position(tag, montage, x, y):
    n = g.fn(tag, "AnimInstance", "Montage_GetPosition", x, y, {"Montage": "o:AnimMontage"}, {"ReturnValue": "f"})
    n["Montage"].default_object = path(montage)
    L(anim["ReturnValue"], n["self"])
    return n


def play(tag, montage, x, y):
    n = g.fn(tag, "Character", "PlayAnimMontage", x, y, {"AnimMontage": "o:AnimMontage", "InPlayRate": ("f", 1.0)},
             {"ReturnValue": "f"}, pure=False, self_ctx=True)
    n["AnimMontage"].default_object = path(montage)
    return n


def delay(tag, seconds, x, y):
    return g.fn(tag, "KismetSystemLibrary", "Delay", x, y, {"Duration": ("f", seconds)}, pure=False)


def aim(tag, x, y):
    """Turn toward the held direction (if any). Returns (entry node, exit pins)."""
    return face_input(g, tag, x, y)


# ---------- shared strike: nearest Enemy in reach and in front takes PendingDamage ----------
SX, SY = 2600, 1100
tagged = g.fn("Tagged", "GameplayStatics", "GetAllActorsWithTag", SX, SY, {"Tag": ("n", "Enemy")},
              {"OutActors": "a:Actor"}, pure=False)
self_loc = g.fn("SelfLoc", "Actor", "K2_GetActorLocation", SX, SY + 200, outs={"ReturnValue": "v"})
nearest = g.fn("Nearest", "GameplayStatics", "FindNearestActor", SX + 300, SY, {"Origin": "v", "ActorsToCheck": "a:Actor"},
               {"Distance": "f", "ReturnValue": "o:Actor"}, pure=False)
L(tagged["then"], nearest["execute"]); L(tagged["OutActors"], nearest["ActorsToCheck"]); L(self_loc["ReturnValue"], nearest["Origin"])
valid = g.fn("Valid", "KismetSystemLibrary", "IsValid", SX + 600, SY + 200, {"Object": "o"}, {"ReturnValue": "b"})
L(nearest["ReturnValue"], valid["Object"])
reach = g.math("Reach", "LessEqual_DoubleDouble", SX + 600, SY + 300, {"A": "d", "B": ("d", REACH)}, "b")
L(nearest["Distance"], reach["A"])
e_loc = g.fn("ELoc", "Actor", "K2_GetActorLocation", SX + 300, SY + 400, outs={"ReturnValue": "v"})
L(nearest["ReturnValue"], e_loc["self"])
to_e = g.math("ToE", "Subtract_VectorVector", SX + 520, SY + 420, {"A": "v", "B": "v"}, "v")
L(e_loc["ReturnValue"], to_e["A"]); L(self_loc["ReturnValue"], to_e["B"])
to_ef = g.math("ToEF", "Multiply_VectorVector", SX + 720, SY + 420, {"A": "v", "B": ("v", (1, 1, 0))}, "v")
L(to_e["ReturnValue"], to_ef["A"])
to_en = g.math("ToEN", "Normal", SX + 920, SY + 420, {"A": "v", "Tolerance": ("f", 0.0001)}, "v")
L(to_ef["ReturnValue"], to_en["A"])
fwd = g.fn("Fwd", "Actor", "GetActorForwardVector", SX + 920, SY + 540, outs={"ReturnValue": "v"})
dot = g.math("Dot", "Dot_VectorVector", SX + 1120, SY + 460, {"A": "v", "B": "v"}, "d")
L(fwd["ReturnValue"], dot["A"]); L(to_en["ReturnValue"], dot["B"])
front = g.math("Front", "GreaterEqual_DoubleDouble", SX + 1320, SY + 460, {"A": "d", "B": ("d", FRONT)}, "b")
L(dot["ReturnValue"], front["A"])
and1 = g.math("And1", "BooleanAND", SX + 900, SY + 240, {"A": "b", "B": "b"}, "b")
L(valid["ReturnValue"], and1["A"]); L(reach["ReturnValue"], and1["B"])
and2 = g.math("And2", "BooleanAND", SX + 1500, SY + 300, {"A": "b", "B": "b"}, "b")
L(and1["ReturnValue"], and2["A"]); L(front["ReturnValue"], and2["B"])
br_hit = g.branch("Hit", SX + 1500, SY)
L(nearest["then"], br_hit["execute"]); L(and2["ReturnValue"], br_hit["Condition"])
me = Node(g, "/Script/BlueprintGraph.K2Node_Self", "K2Node_Self_Cb2Me", SX + 1500, SY + 640)
me.pin("self", out=True, cat="object")
pend = g.var("Pend", "PendingDamage", "d", SX + 1500, SY + 520)
dmg = g.fn("Damage", "GameplayStatics", "ApplyDamage", SX + 1760, SY,
           {"DamagedActor": "o:Actor", "BaseDamage": "f", "DamageCauser": "o:Actor"}, {"ReturnValue": "f"}, pure=False)
L(br_hit["then"], dmg["execute"]); L(nearest["ReturnValue"], dmg["DamagedActor"])
L(pend["PendingDamage"], dmg["BaseDamage"]); L(me["self"], dmg["DamageCauser"])


def strike_after(i, play_node, x, y):
    """After a hit starts: wait until its strike moment, then (if still swinging) deal its damage."""
    m, rate, strike, _, dmg_amount = HITS[i]
    d = delay(f"Strike{i + 1}", round(strike / rate, 3), x, y)
    L(play_node["then"], d["execute"])
    br = g.branch(f"StillSwing{i + 1}", x + 260, y)
    L(d["then"], br["execute"])
    L(playing(f"StillPlaying{i + 1}", m, x + 260, y + 160)["ReturnValue"], br["Condition"])
    put = g.setv(f"Put{i + 1}", "PendingDamage", "d", x + 520, y, value=dmg_amount)
    L(br["then"], put["execute"]); L(put["then"], tagged["execute"])


# ---------- click logic ----------
# A: during hit 1 -> wait for its chain point, then hit 2
br_a = g.branch("A", 520, 0)
L(seq["then_0"], br_a["execute"])
L(playing("Is1", "AM_Hit1", 520, 160)["ReturnValue"], br_a["Condition"])


def chain(i, from_branch_pin, x, y):
    """During hit i: Delay until its chain point (now if already past), then play hit i+1."""
    m, rate, _, chain_at, _ = HITS[i]
    pos = position(f"Pos{i + 1}", m, x, y + 300)
    left = g.math(f"Left{i + 1}", "Subtract_DoubleDouble", x + 220, y + 300, {"A": ("d", chain_at), "B": "d"}, "d")
    L(pos["ReturnValue"], left["B"])
    secs = g.math(f"Secs{i + 1}", "Divide_DoubleDouble", x + 440, y + 300, {"A": "d", "B": ("d", rate)}, "d")
    L(left["ReturnValue"], secs["A"])
    clamp = g.math(f"Clamp{i + 1}", "FMax", x + 660, y + 300, {"A": "d", "B": ("d", 0.0)}, "d")
    L(secs["ReturnValue"], clamp["A"])
    d = delay(f"Chain{i + 1}", 0.0, x + 300, y)
    L(clamp["ReturnValue"], d["Duration"])
    L(from_branch_pin, d["execute"])
    br = g.branch(f"Still{i + 1}", x + 560, y)
    L(d["then"], br["execute"])
    L(playing(f"StillIs{i + 1}", m, x + 560, y + 160)["ReturnValue"], br["Condition"])
    a0, exits = aim(f"Aim{i + 2}", x + 820, y - 420)
    nxt = play(f"Play{i + 2}", HITS[i + 1][0], x + 820, y)
    L(br["then"], a0["execute"])
    for e in exits:
        L(e, nxt["execute"])
    strike_after(i + 1, nxt, x + 1120, y)


chain(0, br_a["then"], 780, 0)
# B: during hit 2 -> wait for its chain point, then hit 3
br_b = g.branch("B", 520, 520)
L(br_a["else"], br_b["execute"])
L(playing("Is2", "AM_Hit2b", 520, 680)["ReturnValue"], br_b["Condition"])
chain(1, br_b["then"], 780, 520)
# C: on the ground and nothing playing -> hit 1 (no new combo in the air)
cmc = g.get("Cmc", "CharacterMovement", 260, 1380, "object", obj=ENGINE.format("CharacterMovementComponent"), owner="Character")
air = g.fn("Air", "PawnMovementComponent", "IsFalling", 520, 1380, outs={"ReturnValue": "b"})
L(cmc["CharacterMovement"], air["self"])
any_p = g.fn("Any", "AnimInstance", "IsAnyMontagePlaying", 520, 1260, outs={"ReturnValue": "b"})
L(anim["ReturnValue"], any_p["self"])
busy = g.math("Busy", "BooleanOR", 760, 1300, {"A": "b", "B": "b"}, "b")
L(any_p["ReturnValue"], busy["A"]); L(air["ReturnValue"], busy["B"])
br_c = g.branch("C", 520, 1040)
L(br_b["else"], br_c["execute"]); L(busy["ReturnValue"], br_c["Condition"])
a0, exits = aim("Aim1", 1000, 1500)
p1 = play("Play1", "AM_Hit1", 1000, 1100)
L(br_c["else"], a0["execute"])
for e in exits:
    L(e, p1["execute"])
strike_after(0, p1, 1300, 1100)

# ---------- sword: hand while attacking, back to the hip 2.5 s after the last click ----------
VX, VY = 0, 1500
hand = g.var("Hand", "SwordHand", "o:StaticMeshComponent", VX + 200, VY + 160)
hip = g.var("Hip", "SwordHip", "o:StaticMeshComponent", VX + 200, VY + 260)


def vis(tag, comp, on, x):
    n = g.fn(tag, "SceneComponent", "SetVisibility", x, VY, {"bNewVisibility": ("b", on), "bPropagateToChildren": ("b", False)},
             pure=False)
    L(comp, n["self"])
    return n


show_hand = vis("ShowHand", hand["SwordHand"], True, VX + 420)
hide_hip = vis("HideHip", hip["SwordHip"], False, VX + 700)
wait = g.fn("Wait", "KismetSystemLibrary", "RetriggerableDelay", VX + 980, VY, {"Duration": ("f", 2.5)}, pure=False)
hide_hand = vis("HideHand", hand["SwordHand"], False, VX + 1260)
show_hip = vis("ShowHip", hip["SwordHip"], True, VX + 1540)
L(seq["then_1"], show_hand["execute"])
g.chain(show_hand, hide_hip, wait, hide_hand, show_hip)

if __name__ == "__main__":
    nodes, links = g.check()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Arthur_Combo2_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(f"{nodes} nodes, {links} links -> {out}")
