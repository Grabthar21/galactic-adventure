"""Shared Blueprint snippet: turn Arthur toward the WASD / stick direction if one is held.

Over-the-shoulder camera, no cursor: an attack, block or roll goes the way the player is
steering; with no direction held Arthur keeps facing where he is (or the lock-on target,
which the lock-on keeps him facing).
face_input(g, tag, x, y) -> (entry_node, exits): link into entry_node["execute"], and from
every pin in exits onward.
"""


def face_input(g, tag, x, y):
    L = g.link
    lmi = g.fn(f"{tag}Input", "Pawn", "GetLastMovementInputVector", x, y + 200, outs={"ReturnValue": "v"})
    flat = g.math(f"{tag}Flat", "Multiply_VectorVector", x + 220, y + 200, {"A": "v", "B": ("v", (1, 1, 0))}, "v")
    L(lmi["ReturnValue"], flat["A"])
    size = g.math(f"{tag}Size", "VSize", x + 440, y + 300, {"A": "v"}, "d")
    L(flat["ReturnValue"], size["A"])
    held = g.math(f"{tag}Held", "Greater_DoubleDouble", x + 660, y + 300, {"A": "d", "B": ("d", 0.1)}, "b")
    L(size["ReturnValue"], held["A"])
    rot = g.math(f"{tag}Rot", "Conv_VectorToRotator", x + 660, y + 200, {"InVec": "v"}, "r")
    L(flat["ReturnValue"], rot["InVec"])
    br = g.branch(f"{tag}Steer", x, y)
    L(held["ReturnValue"], br["Condition"])
    face = g.fn(f"{tag}Face", "Actor", "K2_SetActorRotation", x + 260, y, {"NewRotation": "r", "bTeleportPhysics": ("b", False)},
                {"ReturnValue": "b"}, pure=False)
    L(rot["ReturnValue"], face["NewRotation"]); L(br["then"], face["execute"])
    return br, [face["then"], br["else"]]
