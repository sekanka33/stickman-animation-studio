import bpy
from mathutils import Vector

# ==========================================
# STAGE 2.4 - BOY ONE ARMATURE
# ==========================================

CHARACTER_NAME = "Character_cheeky"
ARMATURE_NAME = "Boy1_Rig"

# Find character
character = bpy.data.objects.get(CHARACTER_NAME)

if character is None:
    raise ValueError("Boy One character not found!")

# Remove previous rig if it exists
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

# Body
create_bone(
    "Spine",
    (0, 0, 1.2),
    (0, 0, 2.25),
    "Root"
)

# Neck
create_bone(
    "Neck",
    (0, 0, 2.25),
    (0, 0, 2.45),
    "Spine"
)

# Head
create_bone(
    "Head",
    (0, 0, 2.45),
    (0, 0, 3.45),
    "Neck"
)

# Arms
create_bone(
    "UpperArm.L",
    (-0.58, 0, 2.12),
    (-0.88, 0, 1.95),
    "Spine"
)

create_bone(
    "Forearm.L",
    (-0.88, 0, 1.95),
    (-0.95, -0.1, 2.45),
    "UpperArm.L"
)

create_bone(
    "UpperArm.R",
    (0.58, 0, 2.12),
    (0.9, 0, 1.95),
    "Spine"
)

create_bone(
    "Forearm.R",
    (0.9, 0, 1.95),
    (1.0, -0.1, 2.35),
    "UpperArm.R"
)

# Legs
create_bone(
    "Thigh.L",
    (-0.2, 0, 1.12),
    (-0.33, 0, 0.7),
    "Root"
)

create_bone(
    "Shin.L",
    (-0.33, 0, 0.7),
    (-0.5, -0.05, 0.42),
    "Thigh.L"
)

create_bone(
    "Thigh.R",
    (0.2, 0, 1.12),
    (0.62, 0, 0.98),
    "Root"
)

create_bone(
    "Shin.R",
    (0.62, 0, 0.98),
    (0.85, -0.05, 0.55),
    "Thigh.R"
)

# Finish
bpy.ops.object.mode_set(mode="OBJECT")

armature.select_set(False)

# Save
bpy.ops.wm.save_as_mainfile(
    filepath=bpy.data.filepath
)

print("================================")
print("STAGE 2.4 COMPLETE")
print("Boy One armature created!")
print("Bones:", len(armature.data.bones))
print("================================")