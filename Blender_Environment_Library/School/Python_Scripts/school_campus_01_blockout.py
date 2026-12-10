import bpy

# ==========================================================
# SCHOOL CAMPUS EXTERIOR - STAGE 2: BLOCKOUT
# ----------------------------------------------------------
# Builds the campus layout out of simple boxes so we can check
# scale and layout before adding detail.
#
# - Only creates/deletes things INSIDE the collection "ENV_School_Campus".
# - Never touches your characters, rigs or animations.
# - Safe to run again: it rebuilds its own collection each time.
#
# Layout (1 unit = about 0.45 m). Gate is at the origin.
#   X: left/right      Y: front (0) to back (86)      Z: up
#   Characters face -Y, so the front of every building faces -Y.
# ==========================================================

# Move the whole campus if you want (x, y, z)
ENV_OFFSET = (0.0, 0.0, 0.0)

ROOT_NAME = "ENV_School_Campus"

# ----------------------------------------------------------
# colours (simple blockout colours; real materials come later)
# ----------------------------------------------------------
COLORS = {
    "grass":     (0.36, 0.72, 0.30),
    "path":      (0.90, 0.82, 0.62),
    "asphalt":   (0.30, 0.31, 0.34),
    "sidewalk":  (0.78, 0.78, 0.76),
    "wall":      (0.99, 0.90, 0.60),
    "roof":      (0.80, 0.22, 0.20),
    "trim":      (0.96, 0.96, 0.96),
    "door":      (0.20, 0.40, 0.75),
    "window":    (0.55, 0.78, 0.95),
    "fence":     (0.93, 0.93, 0.90),
    "play":      (0.95, 0.75, 0.40),
    "court":     (0.95, 0.55, 0.25),
    "track":     (0.80, 0.35, 0.25),
    "pitch":     (0.25, 0.62, 0.25),
    "pool":      (0.30, 0.80, 0.92),
    "deck":      (0.88, 0.88, 0.84),
    "reference": (1.00, 0.20, 0.80),
}


# ----------------------------------------------------------
# helpers
# ----------------------------------------------------------
def get_material(key):
    """One shared material per colour (reused, never duplicated)."""
    name = "ENV_" + key
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    r, g, b = COLORS[key]
    mat.diffuse_color = (r, g, b, 1.0)          # colour shown in Solid view
    try:
        mat.use_nodes = True                     # colour shown in Material / Render
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
    except Exception as err:
        print(f"Material {name}: could not set node colour ({err})")
    return mat


def clear_collection(coll):
    """Delete everything inside OUR collection (and nothing else)."""
    for obj in list(coll.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for child in list(coll.children):
        clear_collection(child)
        bpy.data.collections.remove(child)


def get_root_collection():
    root = bpy.data.collections.get(ROOT_NAME)
    if root is None:
        root = bpy.data.collections.new(ROOT_NAME)
        bpy.context.scene.collection.children.link(root)
    elif ROOT_NAME not in bpy.context.scene.collection.children:
        try:
            bpy.context.scene.collection.children.link(root)
        except RuntimeError:
            pass
    clear_collection(root)
    return root


def make_sub_collection(root, name):
    sub = bpy.data.collections.new(name)
    root.children.link(sub)
    return sub


def box(coll, name, x0, x1, y0, y1, z0, z1, color):
    """A box from bounds. Origin sits at the box centre."""
    ox, oy, oz = ENV_OFFSET
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    verts = [
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(get_material(color))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx + ox, cy + oy, cz + oz)
    coll.objects.link(obj)
    return obj


# ----------------------------------------------------------
# reusable building pieces
# ----------------------------------------------------------
def door(coll, name, cx, y, width=3.0, height=5.0):
    """A door on a front wall (wall face at y, facing -Y)."""
    box(coll, name, cx - width / 2, cx + width / 2, y - 0.15, y, 0, height, "door")


def window(coll, name, cx, y, z0, width=4.0, height=3.0):
    box(coll, name, cx - width / 2, cx + width / 2, y - 0.15, y, z0, z0 + height, "window")


def building(coll_b, coll_o, name, x0, x1, y0, y1, height, roof_h=1.4, overhang=1.0):
    """Walls + flat roof slab."""
    box(coll_b, f"{name}_Walls", x0, x1, y0, y1, 0, height, "wall")
    box(coll_b, f"{name}_Roof", x0 - overhang, x1 + overhang,
        y0 - overhang, y1 + overhang, height, height + roof_h, "roof")


# ----------------------------------------------------------
# the campus
# ----------------------------------------------------------
def build_ground(coll):
    box(coll, "SCH_Ground_Grass", -62, 62, 0, 86, -0.5, 0.0, "grass")
    box(coll, "SCH_Sidewalk", -90, 90, -8, 0, -0.5, 0.02, "sidewalk")
    box(coll, "SCH_Road", -90, 90, -24, -8, -0.5, 0.0, "asphalt")
    box(coll, "SCH_Path_Entrance", -4, 4, 0, 26, -0.1, 0.02, "path")
    box(coll, "SCH_Path_Gate_Apron", -8, 8, 0, 4, -0.1, 0.02, "path")


def build_main_building(coll_b, coll_o):
    # Main block: 60 x 18, two floors of 8 units
    building(coll_b, coll_o, "SCH_Main", -30, 30, 30, 48, 16)
    # Entrance porch with its own roof
    box(coll_b, "SCH_Main_Porch", -6, 6, 26, 30, 0, 6.5, "trim")
    box(coll_b, "SCH_Main_PorchRoof", -7, 7, 25, 31, 6.5, 7.5, "roof")
    # Clock tower above the entrance
    box(coll_b, "SCH_Main_ClockTower", -4, 4, 36, 44, 17.4, 27, "wall")
    box(coll_b, "SCH_Main_ClockTowerRoof", -5, 5, 35, 45, 27, 29, "roof")
    # Front door and windows (front wall is at y=30, porch front at y=26)
    door(coll_o, "SCH_Main_Door", 0, 26, width=4.0, height=5.0)
    for i, x in enumerate((-26, -18, -10, 10, 18, 26)):
        window(coll_o, f"SCH_Main_Window_F1_{i}", x, 30, 2.0)
    for i, x in enumerate((-24, -16, -8, 8, 16, 24)):
        window(coll_o, f"SCH_Main_Window_F2_{i}", x, 30, 10.0)
    # Principal's office window: wider, above the entrance
    window(coll_o, "SCH_Main_Window_PrincipalOffice", 0, 30, 10.0, width=6.0, height=3.5)


def build_side_blocks(coll_b, coll_o):
    # Cafeteria (left)
    building(coll_b, coll_o, "SCH_Cafeteria", -58, -36, 26, 42, 9)
    door(coll_o, "SCH_Cafeteria_Door", -44, 26, width=3.0)
    for i, x in enumerate((-55, -50, -39)):
        window(coll_o, f"SCH_Cafeteria_Window_{i}", x, 26, 3.0, width=3.0, height=3.0)
    # Gym block (right) - plain placeholder, taller
    building(coll_b, coll_o, "SCH_Gym", 36, 58, 26, 42, 14)
    door(coll_o, "SCH_Gym_Door_L", 44, 26, width=3.0)
    door(coll_o, "SCH_Gym_Door_R", 48, 26, width=3.0)


def build_boundary(coll):
    h, t = 5.0, 0.6
    box(coll, "SCH_Fence_Front_L", -62, -8, -t, 0, 0, h, "fence")
    box(coll, "SCH_Fence_Front_R", 8, 62, -t, 0, 0, h, "fence")
    box(coll, "SCH_Fence_Back", -62, 62, 86, 86 + t, 0, h, "fence")
    box(coll, "SCH_Fence_Side_L", -62 - t, -62, 0, 86, 0, h, "fence")
    box(coll, "SCH_Fence_Side_R", 62, 62 + t, 0, 86, 0, h, "fence")
    # Gate posts (gap is 16 units wide, x from -8 to 8)
    box(coll, "SCH_Gate_Post_L", -9, -8, -1, 0.5, 0, 7, "trim")
    box(coll, "SCH_Gate_Post_R", 8, 9, -1, 0.5, 0, 7, "trim")
    # Security booth, just inside the gate on the right
    box(coll, "SCH_SecurityBooth", 11, 17, 3, 8, 0, 6, "wall")
    box(coll, "SCH_SecurityBooth_Roof", 10, 18, 2, 9, 6, 7, "roof")


def build_zones(coll):
    # Playground (front left)
    box(coll, "SCH_Zone_Playground", -56, -18, 4, 24, -0.1, 0.03, "play")
    # Parking (front right)
    box(coll, "SCH_Zone_Parking", 16, 56, 3, 21, -0.1, 0.03, "asphalt")
    # Basketball court (back left)
    box(coll, "SCH_Zone_Basketball", -56, -30, 54, 72, -0.1, 0.03, "court")
    # Sports field: running track with a pitch inside
    box(coll, "SCH_Zone_Track", -24, 28, 54, 82, -0.1, 0.03, "track")
    box(coll, "SCH_Zone_Pitch", -20, 24, 58, 78, -0.1, 0.05, "pitch")
    # Pool area: deck with a flat water pad (real basin comes in the detail stage)
    box(coll, "SCH_Zone_PoolDeck", 34, 58, 54, 74, -0.1, 0.03, "deck")
    box(coll, "SCH_Zone_PoolWater", 38, 54, 58, 70, -0.1, 0.05, "pool")


def build_reference(coll):
    """A thin pink post as tall as the boys (3.4). Delete it when you like."""
    box(coll, "SCH_REF_Scale_3.4", 5, 5.5, 8, 8.5, 0, 3.4, "reference")


# ----------------------------------------------------------
# run
# ----------------------------------------------------------
def main():
    root = get_root_collection()
    c_ground = make_sub_collection(root, "SCH_Ground")
    c_build = make_sub_collection(root, "SCH_Buildings")
    c_open = make_sub_collection(root, "SCH_Doors_Windows")
    c_bound = make_sub_collection(root, "SCH_Boundary")
    c_zones = make_sub_collection(root, "SCH_Zones")
    c_ref = make_sub_collection(root, "SCH_Reference")

    build_ground(c_ground)
    build_main_building(c_build, c_open)
    build_side_blocks(c_build, c_open)
    build_boundary(c_bound)
    build_zones(c_zones)
    build_reference(c_ref)

    # Show material colours in Solid view (changes the viewport only, not the scene)
    try:
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces[0].shading.color_type = 'MATERIAL'
    except Exception as err:
        print(f"Could not switch viewport colours ({err})")

    count = len(root.all_objects)
    print(f"Done: {count} objects in collection '{ROOT_NAME}'.")
    print("Tip: View > Frame All (Home key) to see the whole campus.")


main()
