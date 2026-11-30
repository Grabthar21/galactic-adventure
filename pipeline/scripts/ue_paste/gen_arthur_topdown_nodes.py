"""Builds Arthur_TopDown_Nodes.txt: Diablo-style camera for BP_Arthur.

On possession (game start):
  - mouse cursor shown, game-and-UI input (cursor never captured/hidden), mouse-look ignored
  - CameraBoom: stops following the control rotation, absolute rotation, pitch PITCH, yaw YAW,
    arm DIST, no collision pull-in, smooth position and rotation lag; FollowCamera FOV
  - control rotation yaw = camera yaw, so WASD moves along the screen directions
Q / E: turn the camera 90 degrees left / right (rotation lag makes it a smooth swing) and turn
the control rotation with it.
Remove these nodes to get the old behind-the-shoulder camera back (the components are untouched).
Run: python gen_arthur_topdown_nodes.py
"""
import os
from t3d import G

# Framed like Diablo 4 / Path of Exile 2: steep fixed angle, long-ish lens (little edge stretch),
# about 18 m of ground across the screen at Arthur, Arthur about a tenth of the screen height.
# Mouse wheel switches between two zoom stops like Diablo 4 (close / default).
PITCH, YAW, DIST, FOV = -55.0, 45.0, 2200.0, 45.0
CLOSE = 1650.0
LAG, ROT_LAG = 8.0, 8.0
ARM = "SpringArmComponent"

g = G("Top")
L = g.link
g.comment("Box", -100, -160, 4700, 1300,
          "Top-down camera (Diablo-style): cursor shown, fixed angled camera 22 m away (mouse wheel: 16.5 m close-up); Q / E turn it 90 degrees; "
          "WASD follows the camera. Delete these nodes to return to the behind-the-shoulder camera.")

pcon = g.fn("PC", "GameplayStatics", "GetPlayerController", 0, 300, {"PlayerIndex": ("i", 0)}, {"ReturnValue": "o:PlayerController"})
boom = g.var("Boom", "CameraBoom", "o:SpringArmComponent", 0, 420)
cam = g.var("Cam", "FollowCamera", "o:CameraComponent", 0, 520)

ev = g.event("Poss", "Pawn", "ReceivePossessed", 0, 0, outs=[("NewController", "object", "")])
cursor = g.set("Cursor", "bShowMouseCursor", 300, 0, "bool", owner="PlayerController", value="true")
L(pcon["ReturnValue"], cursor["self"])
mode = g.fn("Mode", "/Script/UMG.WidgetBlueprintLibrary", "SetInputMode_GameAndUIEx", 580, 0,
            {"PlayerController": "o:PlayerController", "bHideCursorDuringCapture": ("b", False)}, pure=False)
mode.pin("InMouseLockMode", cat="byte", obj="/Script/CoreUObject.Enum'/Script/Engine.EMouseLockMode'", default="DoNotLock")
L(pcon["ReturnValue"], mode["PlayerController"])
no_look = g.fn("NoLook", "Controller", "SetIgnoreLookInput", 880, 0, {"bNewLookInput": ("b", True)}, pure=False)
L(pcon["ReturnValue"], no_look["self"])
ctrl_rot0 = g.math("CtrlRot0", "MakeRotator", 1100, 200, {"Roll": ("f", 0.0), "Pitch": ("f", 0.0), "Yaw": ("f", YAW)}, "r")
set_ctrl0 = g.fn("SetCtrl0", "Controller", "SetControlRotation", 1140, 0, {"NewRotation": "r"}, pure=False)
L(pcon["ReturnValue"], set_ctrl0["self"]); L(ctrl_rot0["ReturnValue"], set_ctrl0["NewRotation"])
follow = g.set("Follow", "bUsePawnControlRotation", 1420, 0, "bool", owner=ARM, value="false")
absr = g.fn("Abs", "SceneComponent", "SetAbsolute", 1700, 0, {"bNewAbsoluteLocation": ("b", False),
            "bNewAbsoluteRotation": ("b", True), "bNewAbsoluteScale": ("b", False)}, pure=False)
cam_rot0 = g.math("CamRot0", "MakeRotator", 1960, 200, {"Roll": ("f", 0.0), "Pitch": ("f", PITCH), "Yaw": ("f", YAW)}, "r")
set_rot0 = g.fn("BoomRot0", "SceneComponent", "K2_SetWorldRotation", 1980, 0, {"NewRotation": "r", "bSweep": ("b", False),
                "bTeleport": ("b", True)}, pure=False)
L(cam_rot0["ReturnValue"], set_rot0["NewRotation"])
arm_len = g.set("ArmLen", "TargetArmLength", 2260, 0, "real", sub="float", owner=ARM, value=f"{DIST:.6f}")
no_col = g.set("NoCol", "bDoCollisionTest", 2520, 0, "bool", owner=ARM, value="false")
lag = g.set("Lag", "bEnableCameraLag", 2780, 0, "bool", owner=ARM, value="true")
lag_s = g.set("LagS", "CameraLagSpeed", 3040, 0, "real", sub="float", owner=ARM, value=f"{LAG:.6f}")
rlag = g.set("RLag", "bEnableCameraRotationLag", 3300, 0, "bool", owner=ARM, value="true")
rlag_s = g.set("RLagS", "CameraRotationLagSpeed", 3560, 0, "real", sub="float", owner=ARM, value=f"{ROT_LAG:.6f}")
fov = g.fn("Fov", "CameraComponent", "SetFieldOfView", 3820, 0, {"InFieldOfView": ("f", FOV)}, pure=False)
for n in (follow, absr, set_rot0, arm_len, no_col, lag, lag_s, rlag, rlag_s):
    L(boom["CameraBoom"], n["self"])
L(cam["FollowCamera"], fov["self"])
L(ev["then"], cursor["execute"])
# the game mode resets control rotation to the PlayerStart's after possession, so set it again a moment later
again = g.fn("Again", "KismetSystemLibrary", "Delay", 4080, 0, {"Duration": ("f", 0.2)}, pure=False)
set_ctrl1 = g.fn("SetCtrl1", "Controller", "SetControlRotation", 4340, 0, {"NewRotation": "r"}, pure=False)
L(pcon["ReturnValue"], set_ctrl1["self"]); L(ctrl_rot0["ReturnValue"], set_ctrl1["NewRotation"])
g.chain(cursor, mode, no_look, set_ctrl0, follow, absr, set_rot0, arm_len, no_col, lag, lag_s, rlag, rlag_s, fov, again, set_ctrl1)

# ---------- Q / E: turn the camera 90 degrees ----------
cur = g.fn("CurRot", "SceneComponent", "K2_GetComponentRotation", 0, 760, outs={"ReturnValue": "r"})
L(boom["CameraBoom"], cur["self"])
brk = g.fn("Brk", "KismetMathLibrary", "BreakRotator", 220, 760, {"InRot": "r"}, {"Yaw": "f"})
L(cur["ReturnValue"], brk["InRot"])
for key, delta, x in (("Q", -90.0, 500), ("E", 90.0, 2200)):
    k = g.input_key(f"Key{key}", key, x, 640)
    ny = g.math(f"Yaw{key}", "Add_DoubleDouble", x + 200, 900, {"A": "d", "B": ("d", delta)}, "d")
    L(brk["Yaw"], ny["A"])
    crot = g.math(f"CamRot{key}", "MakeRotator", x + 420, 900, {"Roll": ("f", 0.0), "Pitch": ("f", PITCH), "Yaw": "f"}, "r")
    L(ny["ReturnValue"], crot["Yaw"])
    srot = g.fn(f"BoomRot{key}", "SceneComponent", "K2_SetWorldRotation", x + 260, 640,
                {"NewRotation": "r", "bSweep": ("b", False), "bTeleport": ("b", False)}, pure=False)
    L(boom["CameraBoom"], srot["self"]); L(crot["ReturnValue"], srot["NewRotation"])
    krot = g.math(f"CtrlRot{key}", "MakeRotator", x + 640, 900, {"Roll": ("f", 0.0), "Pitch": ("f", 0.0), "Yaw": "f"}, "r")
    L(ny["ReturnValue"], krot["Yaw"])
    sctrl = g.fn(f"SetCtrl{key}", "Controller", "SetControlRotation", x + 560, 640, {"NewRotation": "r"}, pure=False)
    L(pcon["ReturnValue"], sctrl["self"]); L(krot["ReturnValue"], sctrl["NewRotation"])
    # control rotation first: both read the boom before it turns (pure nodes re-run per use)
    L(k["Pressed"], sctrl["execute"]); L(sctrl["then"], srot["execute"])

# ---------- mouse wheel: two zoom stops ----------
for key, length, x in (("MouseScrollUp", CLOSE, 3900), ("MouseScrollDown", DIST, 3900)):
    k = g.input_key(f"Key{key}", key, x, 640 if key.endswith("Up") else 860)
    z = g.set(f"Zoom{key}", "TargetArmLength", x + 260, 640 if key.endswith("Up") else 860, "real", sub="float",
              owner=ARM, value=f"{length:.6f}")
    L(boom["CameraBoom"], z["self"]); L(k["Pressed"], z["execute"])

if __name__ == "__main__":
    nodes, links = g.check()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Arthur_TopDown_Nodes.txt")
    with open(out, "w", newline="") as f:
        f.write(g.dump())
    print(f"{nodes} nodes, {links} links -> {out}")
