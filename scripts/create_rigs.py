import bpy
from mathutils import Vector

# ==========================================
# STAGE 2.1 - PRINCIPAL ARMATURE
# ==========================================

PRINCIPAL_NAME = "Character_principal"
ARMATURE_NAME = "Principal_Rig"

# Find the principal
principal = bpy.data.objects.get(PRINCIPAL_NAME)

if principal is None:
    raise ValueError(
        "Principal not found. Check the character object name."
    )

# Remove an existing rig if rerunning the script
old_rig = bpy.data.objects.get(ARMATURE_NAME)

if old_rig:
    bpy.data.objects.remove(old_rig, do_unlink=True)

# Create armature data
armature_data = bpy.data.armatures.new(ARMATURE_NAME)

armature = bpy.data.objects.new(
    ARMATURE_NAME,
    armature_data
)

bpy.context.collection.objects.link(armature)

# Position the skeleton at the principal
armature.location = principal.location

# Display settings
armature.show_in_front = True
armature_data.display_type = "STICK"

# ==========================================
# CREATE BONES
# Coordinates are relative to the character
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

    return bone


# Root and torso
create_bone(
    "Root",
    (0, 0, 0.15),
    (0, 0, 1.4)
)

create_bone(
    "Spine",
    (0, 0, 1.4),
    (0, 0, 2.35),
    "Root"
)

create_bone(
    "Neck",
    (0, 0, 2.35),
    (0, 0, 2.65),
    "Spine"
)

create_bone(
    "Head",
    (0, 0, 2.65),
    (0, 0, 3.65),
    "Neck"
)

# Arms
for side, sign in [("L", -1), ("R", 1)]:

    create_bone(
        f"UpperArm.{side}",
        (sign * 0.4, 0, 2.3),
        (sign * 0.85, 0, 1.9),
        "Spine"
    )

    create_bone(
        f"Forearm.{side}",
        (sign * 0.85, 0, 1.9),
        (sign * 0.48, -0.22, 1.6),
        f"UpperArm.{side}"
    )

# Legs
for side, sign in [("L", -1), ("R", 1)]:

    create_bone(
        f"Thigh.{side}",
        (sign * 0.18, 0, 1.4),
        (sign * 0.55, 0, 0.8),
        "Root"
    )

    create_bone(
        f"Shin.{side}",
        (sign * 0.55, 0, 0.8),
        (sign * 0.6, -0.1, 0.2),
        f"Thigh.{side}"
    )

# Finish editing
bpy.ops.object.mode_set(mode="OBJECT")

armature.select_set(False)

# Save the project
bpy.ops.wm.save_as_mainfile(
    filepath=bpy.data.filepath
)

print("===================================")
print("STAGE 2.1 COMPLETE")
print("Principal armature created.")
print("Bones:", len(armature.data.bones))
print("===================================")
