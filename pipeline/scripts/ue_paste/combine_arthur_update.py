"""Joins the combo, block and moves pastes into one Arthur_Actions_Update.txt, stacked vertically.
Run after the three generators: python combine_arthur_update.py"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = [("Arthur_Combo2_Nodes.txt", 0), ("Arthur_Block_Nodes.txt", 2000), ("Arthur_Moves_Nodes.txt", 2900)]


def shift(text, dy):
    return re.sub(r"NodePosY=(-?\d+)", lambda m: f"NodePosY={int(m.group(1)) + dy}", text)


out = []
for name, dy in PARTS:
    with open(os.path.join(HERE, name), newline="") as f:
        out.append(shift(f.read(), dy).rstrip("\r\n"))
with open(os.path.join(HERE, "Arthur_Actions_Update.txt"), "w", newline="") as f:
    f.write("\r\n".join(out) + "\r\n")
print("ok")
