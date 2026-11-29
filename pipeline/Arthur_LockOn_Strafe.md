# Arthur — Lock-on and strafe (v1, 28 Nov 2026; installed 29 Nov)

Zelda-style targeting. Press **Tab** (keyboard) or **Left Trigger** (gamepad) to lock onto the
nearest target within 15 m. The camera swings onto it and Arthur keeps facing it: W/S move toward
and away, A/D circle it, and sword swings aim at it. Press again to let go. The lock also drops by
itself past 22 m or when the target is gone (killed, despawned).

Anything can be a target by giving the actor the tag **`Lockable`**. The wolf will get it.

## Status (29 Nov: installed on Henry)
| Part | State |
|---|---|
| Lock-on nodes in BP_Arthur (`Arthur_Combat_Nodes.txt`, with sword hits and taking hits) | **installed, compiles clean; play-tested**: Tab locks onto the nearest wolf/post, camera and Arthur turn to it, A/D circle it |
| Two practice posts (`Gameplay/LockOnTest` in L_Farm_Blockout) | placed |
| Strafe clips `A_Arthur_LockOn_Right` (Mixamo "Sword And Shield Strafe", 0.97 m/s) and `_Left` (mirrored) | **imported** to `/Game/Characters/ArthurPipeline/LockOn/` (in-place, root locked) |
| `BS_Arthur_LockOn` (Direction x Speed; idle row, Manny walk 150 / run 500 forward, strafes at 97 and 500 cm/s) | 11 samples set from Python, **but samples it as a reference pose in game**: needs rebuilding in the editor |
| ABP_Arthur > Locomotion > Walk / Run | **reverted 29 Nov to BS_MM_WalkRun**: with BS_Arthur_LockOn connected, Arthur slid in the reference (T/A) pose while moving, and swings looked broken on top of it. The BS_Arthur_LockOn player + Calculate Direction nodes are still in the state, disconnected. Suspect: blend-space samples set from Python don't build the blend space's runtime data; rebuild it in the blend space editor before reconnecting. Multi-threaded anim update is off for ABP_Arthur |
| Walking backwards | **missing clip**: backing away while locked plays the sideways blend. Needs a Mixamo backwards walk |

## Tuning numbers (top of `gen_lockon_nodes.py`; re-run `gen_arthur_combat_nodes.py` to rebuild the paste file)
- `LOCK_RANGE` 1500: how far away a target can be picked (cm).
- `BREAK_RANGE` 2200: when the lock lets go (cm).
- `CAM_PITCH` -12: how much the camera looks down while locked (degrees).
- `TURN_SPEED` 8: how quickly the camera swings onto the target.

## How it works
- **Lock:** all actors tagged `Lockable` are checked → nearest one → if within range: store it
  in `LockTarget`, set `IsLockedOn`, and switch Character Movement from "turn toward movement"
  to "turn toward the camera" (Orient Rotation to Movement off, Use Controller Desired Rotation on).
- **Every frame while locked:** the camera's yaw eases toward the target (RInterpTo), and its
  pitch is fixed at -12°. Arthur turns with the camera at his normal turn rate.
- **Release:** clears both variables and puts the two movement settings back.
- No Disable Movement anywhere, so the root-motion dodge and combo still work while locked.

## Why strafe animations are needed
While locked, Arthur faces the target but walks sideways or backwards. With only the forward
walk he would glide sideways while walking forward. `BS_Arthur_LockOn` blends idle, forward
walk/run (Manny), strafe left/right and walk back by **Direction** and **Speed**.

### Clips
- On hand: `MIX_Strafe` (Mixamo "Strafe", already in the MixamoRT scene). The builder works
  out which way it goes and mirrors it for the other side.
- Still wanted from Mixamo (free): a **walking backwards** clip. "Sword And Shield Walk" has
  a backwards version; otherwise use "Walking Backwards". Download it **without** "In Place"
  ticked if possible (then its speed can be measured). FBX, with skin, 30 fps.
- Optional for nicer strafes: "Sword And Shield Strafe" (left and right).

## Henry steps (I do these by remote; nothing for you to paste)
1. Unreal: run `ue_arthur_combat_setup.py` (variables, graph check, two red practice posts east of the
   player start in `L_Farm_Blockout`).
2. Paste `Arthur_Combat_Nodes.txt` into `/Game/Characters/ArthurPipeline/BP_Arthur` Event Graph →
   Compile → Save. Test: Play, walk to the posts, press Tab.
3. Blender (`Arthur_rigged.blend`): import any new Mixamo clips as `MIX_*`, then
   `blender_lockon_set.build(out_dir=...\ArthurAdv\pipeline\anims)`.
4. Unreal: run `ue_lockon_strafe_import.py` → clips in `/Game/Characters/ArthurPipeline/LockOn/`
   plus `BS_Arthur_LockOn`. If samples can't be set from Python, place them in the blend-space
   editor (idle row at Speed 0; each clip at its speed from `lockon_set.json`).
5. `/Game/Characters/ArthurPipeline/ABP_Arthur`: in the Event Graph add `IsLockedOn` (from the
   owning BP_Arthur) and `Direction` (Calculate Direction from velocity and actor rotation); in the
   walk/run state, Blend Poses by Bool on `IsLockedOn` → `BS_Arthur_LockOn` (Direction, Speed).
6. Play test; tune the four numbers above.

## Later
- Target marker above the locked enemy (Zelda arrow).
- Switch target with the mouse wheel / right stick.
- Sidestep and backflip dodges while locked (Dodge currently always rolls toward the target).
