import bpy
import math
from mathutils import Quaternion, Vector

# ==========================================
# THE SCENE
#   1. Both boys jump up and down, excited (smiling)
#   2. They spot the angry principal and freeze
#   3. They turn and RUN away from him
#   4. The principal chases them
#
# Run create_expressions.py first, then this script.
# Press Spacebar in the 3D viewport to watch.
# ==========================================

BOYS = ["Boy1_Rig", "Boy2_Rig"]
PRINCIPAL = "Principal_Rig"

FPS = 24

# ---------- timing (frame numbers) ----------
JUMP_START = 1
JUMPS = 3                    # how many jumps
JUMP_LEN = 24                # frames per jump
NOTICE = JUMP_START + JUMPS * JUMP_LEN       # boys spot the principal
TURN_START = NOTICE + 18     # boys start turning away
TURN_END = TURN_START + 8
RUN_START = TURN_START + 6
RUN_FRAMES = 96              # how long the boys run

BOY_SPEED = 0.14             # distance per frame while running
BOY_RUN_CYCLE = 16           # frames per full running step (left + right)
JUMP_HEIGHT = {"Boy1_Rig": 0.55, "Boy2_Rig": 0.45}

PRINCIPAL_TURN_START = RUN_START + 12
PRINCIPAL_RUN_START = PRINCIPAL_TURN_START + 8
PRINCIPAL_SPEED = 0.10
PRINCIPAL_RUN_CYCLE = 20

# ---------- faces: (frame, expression) ----------
# expressions: "smile", "angry", "cry", "sad"
EXPRESSIONS = {
    "Boy1_Rig": [(1, "smile"), (NOTICE, "sad"), (RUN_START, "cry")],
    "Boy2_Rig": [(1, "smile"), (NOTICE, "angry"), (RUN_START, "smile")],
    "Principal_Rig": [(1, "angry")],
}

# characters face -Y. Turning by -90 degrees makes them face -X (screen left).
TURN_DEGREES = -90

# ==========================================
# helpers
# ==========================================
KEYED = ["Spine", "Head",
         "UpperArm.L", "UpperArm.R", "Forearm.L", "Forearm.R",
         "Thigh.L", "Thigh.R", "Shin.L", "Shin.R"]

AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def make_quat(pb, spec):
    """spec = [("X", degrees), ("Y", degrees), ...] in world directions,
    applied in order. Converted into this bone's own space."""
    minv = pb.bone.matrix_local.to_3x3().inverted()
    q = Quaternion()
    for axis_name, deg in spec:
        axis = (minv @ AXES[axis_name]).normalized()
        q = Quaternion(axis, math.radians(deg)) @ q
    return q


def key_pose(rig, frame, pose, root_xyz=(0, 0, 0)):
    bones = rig.pose.bones
    for name in KEYED:
        pb = bones.get(name)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = make_quat(pb, pose.get(name, []))
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    root = bones.get("Root")
    if root is not None:
        minv = root.bone.matrix_local.to_3x3().inverted()
        root.location = minv @ Vector(root_xyz)
        root.keyframe_insert("location", frame=frame)


def arms(lift, out, elbow):
    """lift: raise arms forward/up (negative = swing back)
       out: raise arms to the sides   elbow: bend elbows"""
    d = {}
    for side, sign in (("L", -1), ("R", 1)):
        d[f"UpperArm.{side}"] = [("Y", -sign * out), ("X", -lift)]
        d[f"Forearm.{side}"] = [("X", -elbow)]
    return d


def legs(thigh, shin):
    """thigh: swing legs forward   shin: bend knees"""
    d = {}
    for side in ("L", "R"):
        d[f"Thigh.{side}"] = [("X", -thigh)]
        d[f"Shin.{side}"] = [("X", shin)]
    return d


def combine(*parts):
    out = {}
    for p in parts:
        out.update(p)
    return out


def get_fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                curves.extend(bag.fcurves)
    return curves


# ==========================================
# poses
# ==========================================
# (t, root_height, arm_lift, arm_out, elbow, thigh, shin, spine_lean)
JUMP_KEYS = [
    (0,   0.00,    5,  8, 10,   0,  0,  0),   # standing
    (4,  -0.08,  -30,  5, 10,  30, 55,  8),   # crouch, arms swing back
    (8,   0.10,  120, 20,  0,  -5,  0, -3),   # push off, arms fly up
    (13,  None,  165, 25,  0,  20, 40,  0),   # top of the jump, arms up, knees tucked
    (18,  0.00,   70, 20, 10,  15, 30,  3),   # landing
    (21, -0.08,   20, 12, 10,  28, 50,  6),   # absorb the landing
    (24,  0.00,    5,  8, 10,   0,  0,  0),   # standing
]


def jump_pose(row, height):
    t, rz, lift, out, elbow, thigh, shin, lean = row
    pose = combine(arms(lift, out, elbow), legs(thigh, shin))
    pose["Spine"] = [("X", lean)]
    return pose, (height if rz is None else rz)


def notice_pose():
    """Frozen with surprise, looking toward the principal."""
    pose = combine(arms(40, 20, 40), legs(0, 0))
    pose["Spine"] = [("X", -8)]
    pose["Head"] = [("Z", 40)]
    return pose


def run_pose(phase, amp=1.0, lean=14):
    a = 2 * math.pi * phase
    s, c = math.sin(a), math.cos(a)
    pose = {
        "Thigh.L": [("X", -45 * amp * s)],
        "Thigh.R": [("X", 45 * amp * s)],
        "Shin.L": [("X", 20 * amp + 80 * amp * max(0, c))],
        "Shin.R": [("X", 20 * amp + 80 * amp * max(0, -c))],
        "UpperArm.L": [("X", 50 * amp * s)],
        "UpperArm.R": [("X", -50 * amp * s)],
        "Forearm.L": [("X", -75 * amp)],
        "Forearm.R": [("X", -75 * amp)],
        "Spine": [("X", lean * amp)],
        "Head": [("X", -10 * amp)],
    }
    return pose, -0.02 + 0.12 * abs(s)


# ==========================================
# animation of one character
# ==========================================
def reset_rig(rig):
    bpy.context.scene.frame_set(1)
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def key_travel(rig, loc0, rot0, turn_start, turn_end, run_start, run_end, speed):
    """Turn the whole character, then slide it forward while it runs."""
    rz_end = rot0[2] + math.radians(TURN_DEGREES)

    def set_rot(z):
        rig.rotation_euler = (rot0[0], rot0[1], z)
        rig.keyframe_insert("rotation_euler", frame=set_rot.frame)

    for frame, z in ((1, rot0[2]), (turn_start, rot0[2]),
                     (turn_end, rz_end), (run_end, rz_end)):
        set_rot.frame = frame
        set_rot(z)

    direction = Vector((math.sin(rz_end), -math.cos(rz_end), 0))
    frames = [1, run_start] + list(range(run_start + 4, run_end, 4)) + [run_end]
    for f in frames:
        dist = max(0, f - run_start) * speed
        rig.location = loc0 + direction * dist
        rig.keyframe_insert("location", frame=f)

    # make the sliding perfectly steady (skipped quietly if Blender won't allow it)
    try:
        if rig.animation_data and rig.animation_data.action:
            for fc in get_fcurves(rig.animation_data.action):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
    except Exception as e:
        print(f"{rig.name}: could not make travel linear ({e})")


def key_run(rig, start, end, cycle, amp=1.0, lean=14, step=2):
    for f in range(start, end + 1, step):
        phase = ((f - start) / cycle) % 1.0
        pose, rz = run_pose(phase, amp, lean)
        key_pose(rig, f, pose, (0, 0, rz * amp))


def animate_boy(rig):
    reset_rig(rig)
    loc0, rot0 = rig.location.copy(), rig.rotation_euler.copy()
    height = JUMP_HEIGHT.get(rig.name, 0.5)

    # 1. excited jumping
    for c in range(JUMPS):
        for row in JUMP_KEYS:
            pose, rz = jump_pose(row, height)
            key_pose(rig, JUMP_START + c * JUMP_LEN + row[0], pose, (0, 0, rz))

    # 2. spot the principal (frozen, head turned toward him)
    key_pose(rig, NOTICE + 6, notice_pose(), (0, 0, 0))
    key_pose(rig, TURN_START, notice_pose(), (0, 0, 0))

    # 3. run away
    run_end = RUN_START + RUN_FRAMES
    key_run(rig, RUN_START, run_end, BOY_RUN_CYCLE)
    key_travel(rig, loc0, rot0, TURN_START, TURN_END, RUN_START, run_end, BOY_SPEED)
    return run_end


def animate_principal(rig):
    reset_rig(rig)
    loc0, rot0 = rig.location.copy(), rig.rotation_euler.copy()

    # stands there, furious, until he decides to chase
    key_pose(rig, 1, {}, (0, 0, 0))
    key_pose(rig, PRINCIPAL_TURN_START, {}, (0, 0, 0))

    run_end = PRINCIPAL_RUN_START + RUN_FRAMES + 24
    key_run(rig, PRINCIPAL_RUN_START, run_end, PRINCIPAL_RUN_CYCLE, amp=0.8, lean=10)
    key_travel(rig, loc0, rot0, PRINCIPAL_TURN_START, PRINCIPAL_RUN_START + 4,
               PRINCIPAL_RUN_START, run_end, PRINCIPAL_SPEED)
    return run_end


# ==========================================
# faces
# ==========================================
def key_expressions(rig, timeline):
    objs = [o for o in bpy.data.objects if o.parent == rig and o.get("expr") is not None]
    if not objs:
        print(f"{rig.name}: no expression parts found - run create_expressions.py first")
        return
    for o in objs:
        o.animation_data_clear()

    previous = None
    for frame, expr in sorted(timeline):
        for o in objs:
            if previous is not None:
                hidden = (o["expr"] != previous)
                o.hide_viewport = hidden
                o.hide_render = hidden
                o.keyframe_insert("hide_viewport", frame=frame - 1)
                o.keyframe_insert("hide_render", frame=frame - 1)
            hidden = (o["expr"] != expr)
            o.hide_viewport = hidden
            o.hide_render = hidden
            o.keyframe_insert("hide_viewport", frame=frame)
            o.keyframe_insert("hide_render", frame=frame)
        previous = expr


# ==========================================
# go
# ==========================================
end_frame = RUN_START + RUN_FRAMES

for name in BOYS:
    rig = bpy.data.objects.get(name)
    if rig is None or rig.type != 'ARMATURE':
        print(f"{name}: not found - skipped")
        continue
    end_frame = max(end_frame, animate_boy(rig))
    print(f"{name}: jump + run animation added")

p = bpy.data.objects.get(PRINCIPAL)
if p is not None and p.type == 'ARMATURE':
    end_frame = max(end_frame, animate_principal(p))
    print(f"{PRINCIPAL}: chase animation added")

for name, timeline in EXPRESSIONS.items():
    rig = bpy.data.objects.get(name)
    if rig is not None:
        key_expressions(rig, timeline)

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = end_frame
scene.frame_set(1)
print(f"Done. {end_frame} frames. Press Spacebar in the 3D viewport to play.")