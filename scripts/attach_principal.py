import bpy

# ==========================================
# STAGE 2.2
# ATTACH PRINCIPAL BODY PARTS TO ARMATURE
# ==========================================

PRINCIPAL_NAME = "Character_principal"
ARMATURE_NAME = "Principal_Rig"

principal = bpy.data.objects.get(PRINCIPAL_NAME)
armature = bpy.data.objects.get(ARMATURE_NAME)

if principal is None:
    raise ValueError("Principal character not found!")

if armature is None:
    raise ValueError("Principal armature not found!")

# Get all principal objects
character_objects = [
    obj for obj in bpy.data.objects
    if obj.parent == principal
]

attached = []

def attach_to_bone(obj, bone_name):

    if bone_name not in armature.data.bones:
        print(f"Missing bone: {bone_name}")
        return

    # Preserve the original world position
    world_matrix = obj.matrix_world.copy()

    # Attach object to armature bone
    obj.parent = armature
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name

    # Restore original world position
    obj.matrix_world = world_matrix

    attached.append(obj.name)


# ==========================================
# HEAD
# ==========================================

head_parts = (
    "Head",
    "SideHair",
    "Eye",
    "Pupil",
    "Brow",
    "Moustache",
    "Frown",
    "Action"
)

for obj in character_objects:

    if obj.name.startswith(head_parts):
        attach_to_bone(obj, "Head")


# ==========================================
# NECK
# ==========================================

for obj in character_objects:

    if obj.name.startswith("Neck"):
        attach_to_bone(obj, "Neck")


# ==========================================
# TORSO
# ==========================================

body_parts = (
    "Jacket",
    "ShirtFront",
    "Lapel",
    "Pocket",
    "Tie"
)

for obj in character_objects:

    if obj.name.startswith(body_parts):
        attach_to_bone(obj, "Spine")


# ==========================================
# LEFT ARM
# ==========================================

for obj in character_objects:

    name = obj.name

    if name.startswith("ArmHip_seg0"):
        attach_to_bone(obj, "UpperArm.L")

    elif name.startswith("ArmHip_seg1"):
        attach_to_bone(obj, "Forearm.L")

    elif name.startswith("ArmHip_joint0"):
        attach_to_bone(obj, "UpperArm.L")

    elif name.startswith("ArmHip_joint1"):
        attach_to_bone(obj, "Forearm.L")

    elif name.startswith("ArmHip_joint2"):
        attach_to_bone(obj, "Forearm.L")

    elif name.startswith("HandHip"):
        attach_to_bone(obj, "Forearm.L")


# ==========================================
# RIGHT ARM
# ==========================================

for obj in character_objects:

    name = obj.name

    if name.startswith("ArmClip_seg0"):
        attach_to_bone(obj, "UpperArm.R")

    elif name.startswith("ArmClip_seg1"):
        attach_to_bone(obj, "Forearm.R")

    elif name.startswith("ArmClip_joint0"):
        attach_to_bone(obj, "UpperArm.R")

    elif name.startswith("ArmClip_joint1"):
        attach_to_bone(obj, "Forearm.R")

    elif name.startswith("ArmClip_joint2"):
        attach_to_bone(obj, "Forearm.R")

    elif name.startswith(("HandClip", "Clipboard",
                          "ClipMetal", "PaperLine")):
        attach_to_bone(obj, "Forearm.R")


# ==========================================
# LEFT LEG
# ==========================================

for obj in character_objects:

    name = obj.name

    if name.startswith("Leg-1_seg0"):
        attach_to_bone(obj, "Thigh.L")

    elif name.startswith("Leg-1_joint0"):
        attach_to_bone(obj, "Thigh.L")

    elif name.startswith("Leg-1_joint1"):
        attach_to_bone(obj, "Shin.L")

    elif name.startswith("Shoe-1"):
        attach_to_bone(obj, "Shin.L")


# ==========================================
# RIGHT LEG
# ==========================================

for obj in character_objects:

    name = obj.name

    if name.startswith("Leg1_seg0"):
        attach_to_bone(obj, "Thigh.R")

    elif name.startswith("Leg1_joint0"):
        attach_to_bone(obj, "Thigh.R")

    elif name.startswith("Leg1_joint1"):
        attach_to_bone(obj, "Shin.R")

    elif name.startswith("Shoe1"):
        attach_to_bone(obj, "Shin.R")


# ==========================================
# RESULTS
# ==========================================

print("\n===================================")
print("STAGE 2.2 ATTACHMENT REPORT")
print("===================================")

print("Principal:", principal.name)
print("Armature:", armature.name)
print("Objects attached:", len(attached))

for name in attached:
    print("Attached:", name)

print("===================================")

bpy.ops.wm.save_as_mainfile(
    filepath=bpy.data.filepath
)