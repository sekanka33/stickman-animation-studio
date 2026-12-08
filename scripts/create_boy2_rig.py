import bpy
from mathutils import Vector

# ==========================================
# STAGE 2.6 - BOY TWO ARMATURE
# ==========================================

CHARACTER_NAME = "Character_mischievous"
ARMATURE_NAME = "Boy2_Rig"

character = bpy.data.objects.get(CHARACTER_NAME)

if character is None:
    raise ValueError("Boy Two character not found!")

# Remove existing rig if rerunning
old_rig = bpy.data.objects.get(ARMATURE_NAME)

if old_rig:
    bpy.data.objects.remove(old_rig, do_unlink=True)

# Create armature
armature_data = bpy.data.armatures.new(ARMATURE_NAME)

armature = bpy.data.objects.new(
    ARMATURE_NAME,
    armature_data
)

bpy.context.collection.objects.link(armature)

armature.location = character.location
armature.show_in_front = True
armature_data.display_type = "STICK"

# ==========================================
# CREATE BONES
# ==========================================

bpy.context.view_layer.objects.active = armature
armature.select_set(True)

bpy.ops.object.mode_set(mode="EDIT")

bones = {}

def create_bone(name, head, tail, parent=None):

    bone = armature.data.edit_bones.new(name)

    bone.head = Vector(head)
    bone.tail = Vector(tail)

    if parent:
        bone.parent = bones[parent]

    bones[name] = bone


# Root
create_bone(
    "Root",
    (0, 0, 0.1),
    (0, 0, 1.2)
)

# Spine
create_bone(
    "Spine",
    (0, 0, 1.2),
    (0, 0, 2.35),
    "Root"
)

# Neck
create_bone(
    "Neck",
    (0, 0, 2.35),
    (0, 0, 2.55),
    "Spine"
)

# Head
create_bone(
    "Head",
    (0, 0, 2.55),
    (0, 0, 3.55),
    "Neck"
)

# Left arm - crossed
create_bone(
    "UpperArm.L",
    (-0.58, -0.05, 2.1),
    (-0.55, -0.32, 1.8),
    "Spine"
)

create_bone(
    "Forearm.L",
    (-0.55, -0.32, 1.8),
    (0.25, -0.42, 1.95),
    "UpperArm.L"
)

# Right arm - crossed
create_bone(
    "UpperArm.R",
    (0.58, -0.05, 2.1),
    (0.55, -0.32, 1.72),
    "Spine"
)

create_bone(
    "Forearm.R",
    (0.55, -0.32, 1.72),
    (-0.3, -0.5, 1.88),
    "UpperArm.R"
)

# Legs
for side, sign in [("L", -1), ("R", 1)]:

    create_bone(
        f"Thigh.{side}",
        (sign * 0.2, 0, 1.12),
        (sign * 0.35, 0, 0.7),
        "Root"
    )

    create_bone(
        f"Shin.{side}",
        (sign * 0.35, 0, 0.7),
        (sign * 0.55, -0.05, 0.35),
        f"Thigh.{side}"
    )

# Finish
bpy.ops.object.mode_set(mode="OBJECT")

armature.select_set(False)

# Save
bpy.ops.wm.save_as_mainfile(
    filepath=bpy.data.filepath
)

print("================================")
print("STAGE 2.6 COMPLETE")
print("Boy Two armature created!")
print("Bones:", len(armature.data.bones))
print("================================")