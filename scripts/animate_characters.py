import bpy
import math
from mathutils import Quaternion, Vector

# ==========================================
# WALK CYCLE FOR YOUR STICKMAN RIGS
# Works with the bones made by create_rigs.py,
# create_boy1_rig.py and create_boy2_rig.py:
#   Root, Spine, Neck, Head,
#   UpperArm.L/R, Forearm.L/R, Thigh.L/R, Shin.L/R
# ==========================================

# Which rigs to animate (missing ones are skipped)
RIG_NAMES = ["Principal_Rig", "Boy1_Rig", "Boy2_Rig"]

START_FRAME = 1
CYCLE_FRAMES = 24      # frames for one full step (left + right)
CYCLES = 4             # how many steps cycles to repeat
KEY_EVERY = 3          # a keyframe every N frames

LEG_SWING = 28         # degrees
KNEE_BEND = 40         # degrees
ARM_SWING = 20         # degrees
ELBOW_BEND = 15        # degrees
BODY_BOB = 0.05        # up/down bounce (Blender units)

MOVE_FORWARD = True    # also slide the whole character forward
STRIDE_PER_CYCLE = 1.2 # distance covered per cycle
FORWARD = Vector((0, -1, 0))  # your characters face -Y

# If a character walks BACKWARDS or limbs swing the wrong way,
# change this from 1 to -1:
FLIP = 1
# =========================================


def hinge_axis(pose_bone):
    """The world X axis (side-to-side hinge), converted into this
    bone's own space so it works whatever way the bone points."""
    m = pose_bone.bone.matrix_local.to_3x3()
    return (m.inverted() @ Vector((1, 0, 0))).normalized()


def bend(pose_bone, degrees, frame):
    """Rotate a bone around the side-to-side axis and keyframe it.
    Negative degrees = forward swing (characters face -Y)."""
    pose_bone.rotation_mode = 'QUATERNION'
    axis = hinge_axis(pose_bone)
    pose_bone.rotation_quaternion = Quaternion(
        axis, math.radians(degrees * FLIP)
    )
    pose_bone.keyframe_insert("rotation_quaternion", frame=frame)


def get_fcurves(action):
    """Works on old Blender (action.fcurves) and Blender 4.4+/5.0
    (layers -> strips -> channelbags -> fcurves)."""
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                curves.extend(bag.fcurves)
    return curves


def animate_rig(rig):
    bones = rig.pose.bones
    needed = ["Root", "Thigh.L", "Thigh.R", "Shin.L", "Shin.R",
              "UpperArm.L", "UpperArm.R", "Forearm.L", "Forearm.R"]
    missing = [n for n in needed if n not in bones]
    if missing:
        print(f"{rig.name}: missing bones {missing} - skipped")
        return

    rig.animation_data_clear()   # wipe old animation so reruns are clean
    start_loc = rig.location.copy()
    root = bones["Root"]
    root_up = root.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))

    total = CYCLE_FRAMES * CYCLES
    frame = START_FRAME
    while frame <= START_FRAME + total:
        progress = (frame - START_FRAME) / CYCLE_FRAMES   # 0, 0.125, ...
        a = 2 * math.pi * progress
        s, c = math.sin(a), math.cos(a)

        # Legs: opposite to each other. Forward = negative angle.
        bend(bones["Thigh.L"], -LEG_SWING * s, frame)
        bend(bones["Thigh.R"], LEG_SWING * s, frame)

        # Knees bend only while that leg swings forward
        bend(bones["Shin.L"], KNEE_BEND * max(0, c), frame)
        bend(bones["Shin.R"], KNEE_BEND * max(0, -c), frame)

        # Arms swing opposite to the legs on the same side
        bend(bones["UpperArm.L"], ARM_SWING * s, frame)
        bend(bones["UpperArm.R"], -ARM_SWING * s, frame)
        bend(bones["Forearm.L"], -ELBOW_BEND * max(0, -s), frame)
        bend(bones["Forearm.R"], -ELBOW_BEND * max(0, s), frame)

        # Body bounce (two bounces per cycle, one per step)
        root.location = root_up * (BODY_BOB * abs(math.cos(a)))
        root.keyframe_insert("location", frame=frame)

        # Travel forward
        if MOVE_FORWARD:
            rig.location = start_loc + FORWARD * (STRIDE_PER_CYCLE * progress)
            rig.keyframe_insert("location", frame=frame)

        frame += KEY_EVERY

    # Make the motion repeat smoothly (linear travel, no easing in/out)
    try:
        if rig.animation_data and rig.animation_data.action:
            for fc in get_fcurves(rig.animation_data.action):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
    except Exception as e:
        print(f"{rig.name}: could not set linear travel ({e}) - skipped")

    print(f"{rig.name}: walk animation added")


for name in RIG_NAMES:
    rig = bpy.data.objects.get(name)
    if rig is None or rig.type != 'ARMATURE':
        print(f"{name}: not found - skipped")
        continue
    animate_rig(rig)

bpy.context.scene.frame_start = START_FRAME
bpy.context.scene.frame_end = START_FRAME + CYCLE_FRAMES * CYCLES
bpy.context.scene.frame_set(START_FRAME)
print("Done. Press Spacebar in the 3D viewport to play.")
