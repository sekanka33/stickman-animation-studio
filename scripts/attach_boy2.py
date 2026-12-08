import bpy

# ==========================================
# STAGE 2.7 - ATTACH BOY TWO BODY PARTS
# ==========================================

CHARACTER_NAME = "Character_mischievous"
ARMATURE_NAME = "Boy2_Rig"

character = bpy.data.objects.get(CHARACTER_NAME)
armature = bpy.data.objects.get(ARMATURE_NAME)

if character is None:
    raise ValueError("Boy Two not found!")

if armature is None:
    raise ValueError("Boy Two rig not found!")

parts = [
    obj for obj in bpy.data.objects
    if obj.parent == character
]

attached = []

def attach(obj, bone_name):

    if bone_name not in armature.data.bones:
        print("Missing bone:", bone_name)
        return

    world_matrix = obj.matrix_world.copy()

    obj.parent = armature
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name

    obj.matrix_world = world_matrix

    attached.append(obj.name)


# HEAD AND FACE
head_parts = (
    "Head", "HairCap", "Spike",
    "Eye", "Pupil", "Brow",
    "Mouth", "Teeth", "Smile"
)

for obj in parts:
    if obj.name.startswith(head_parts):
        attach(obj, "Head")


# NECK
for obj in parts:
    if obj.name.startswith("Neck"):
        attach(obj, "Neck")


# BODY
body_parts = (
    "Shirt", "Shorts", "Collar",
    "Tie", "Backpack", "Strap"
)

for obj in parts:
    if obj.name.startswith(body_parts):
        attach(obj, "Spine")


# ARMS
for obj in parts:

    name = obj.name

    if name.startswith("ArmL_seg0"):
        attach(obj, "UpperArm.L")

    elif name.startswith("ArmL_seg1"):
        attach(obj, "Forearm.L")

    elif name.startswith("ArmL_joint0"):
        attach(obj, "UpperArm.L")

    elif name.startswith(("ArmL_joint1", "ArmL_joint2")):
        attach(obj, "Forearm.L")

    elif name.startswith("ArmR_seg0"):
        attach(obj, "UpperArm.R")

    elif name.startswith("ArmR_seg1"):
        attach(obj, "Forearm.R")

    elif name.startswith("ArmR_joint0"):
        attach(obj, "UpperArm.R")

    elif name.startswith(("ArmR_joint1", "ArmR_joint2")):
        attach(obj, "Forearm.R")

    elif name.startswith("HandL"):
        attach(obj, "Forearm.L")

    elif name.startswith("HandR"):
        attach(obj, "Forearm.R")


# LEGS
for obj in parts:

    name = obj.name

    if name.startswith("LegL_seg0"):
        attach(obj, "Thigh.L")

    elif name.startswith("LegL_seg1"):
        attach(obj, "Shin.L")

    elif name.startswith("LegL_joint0"):
        attach(obj, "Thigh.L")

    elif name.startswith(("LegL_joint1", "LegL_joint2")):
        attach(obj, "Shin.L")

    elif name.startswith("LegR_seg0"):
        attach(obj, "Thigh.R")

    elif name.startswith("LegR_seg1"):
        attach(obj, "Shin.R")

    elif name.startswith("LegR_joint0"):
        attach(obj, "Thigh.R")

    elif name.startswith(("LegR_joint1", "LegR_joint2")):
        attach(obj, "Shin.R")

    elif name.startswith("FootL"):
        attach(obj, "Shin.L")

    elif name.startswith("FootR"):
        attach(obj, "Shin.R")


# REPORT
print("\n================================")
print("BOY TWO ATTACHMENT REPORT")
print("================================")
print("Character:", CHARACTER_NAME)
print("Armature:", ARMATURE_NAME)
print("Attached objects:", len(attached))

for name in attached:
    print("Attached:", name)

print("================================")

bpy.ops.wm.save_as_mainfile(
    filepath=bpy.data.filepath
)