"""
Cartoon Schoolboys + Angry Principal  -  Blender generator script
==================================================================
HOW TO USE
  1. Open Blender (2.9x / 3.x / 4.x all work).
  2. Go to the "Scripting" workspace -> New -> paste this script -> Run Script (Alt+P).
  3. Three characters appear side by side:
        left   = Cheeky schoolboy (finger guns, tongue out)
        middle = Mischievous schoolboy (arms crossed, side-eye grin)
        right  = Angry principal (clipboard, hand on hip)
  4. Switch the viewport to Material Preview / Rendered to see the colours + ink outlines.

SETTINGS (edit these)
"""

import bpy
import math
import random
from mathutils import Vector, Euler

# ----------------------------------------------------------------------------
# SETTINGS
# ----------------------------------------------------------------------------
CHARACTERS = ["cheeky", "mischievous", "principal"]   # remove any you don't want
SPACING = 3.6               # distance between characters on the X axis
CLEAR_SCENE = True          # delete everything in the scene first
SETUP_SCENE = True          # add camera, lights, white background
OUTLINE_THICKNESS = 0.018   # thickness of the black cartoon outline

# ----------------------------------------------------------------------------
# COLOURS
# ----------------------------------------------------------------------------
def hex2lin(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in v)

PALETTE = {
    "skin":      "#F7BE8C",
    "hair":      "#3B2417",
    "white":     "#FFFFFF",
    "black":     "#0A0A0A",
    "blue":      "#1D3F9E",
    "navy":      "#1A2756",
    "tie_dark":  "#2A56B8",
    "tie_light": "#6FA6F2",
    "red":       "#D3202A",
    "suit":      "#1B2650",
    "suit_lite": "#26346E",
    "tongue":    "#E8626A",
    "mouth":     "#5A0F18",
    "board":     "#8A4B22",
    "clip":      "#A8A8A8",
}
COL = {}
OUTLINE_MAT = None

def build_materials():
    global OUTLINE_MAT
    for name, hx in PALETTE.items():
        m = bpy.data.materials.new("Toon_" + name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        rgb = hex2lin(hx)
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
        bsdf.inputs["Roughness"].default_value = 0.9
        m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1)
        COL[name] = m
    om = bpy.data.materials.new("Toon_outline")
    om.use_nodes = True
    b = om.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Roughness"].default_value = 1.0
    om.use_backface_culling = True      # needed for the inverted-hull outline trick
    OUTLINE_MAT = om

# ----------------------------------------------------------------------------
# LOW LEVEL HELPERS
# ----------------------------------------------------------------------------
CTX = {"root": None}

class Frame:
    """A local coordinate frame (used for the clipboard and the shoes)."""
    def __init__(self, center, rot=(0, 0, 0)):
        self.c = Vector(center)
        self.e = Euler(rot, "XYZ")
        self.m = self.e.to_matrix()

    def p(self, v):
        return self.c + self.m @ Vector(v)

    @property
    def rot(self):
        return (self.e.x, self.e.y, self.e.z)


def _prep(obj, scale, rot, name):
    obj.scale = scale
    obj.rotation_euler = rot
    obj.name = name
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)


def _finish(obj, mat, outline=True, smooth=True, bevel=0.0):
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 4
        b.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    if outline:
        obj.data.materials.append(OUTLINE_MAT)
        s = obj.modifiers.new("Outline", "SOLIDIFY")
        s.thickness = OUTLINE_THICKNESS
        s.offset = 1
        s.use_flip_normals = True
        s.material_offset = 1
    if CTX["root"] is not None:
        obj.parent = CTX["root"]
    return obj


def sphere(name, loc, r, mat, scale=(1, 1, 1), rot=(0, 0, 0), outline=True, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(seg // 2, 6),
                                         radius=r, location=tuple(loc))
    o = bpy.context.active_object
    _prep(o, scale, rot, name)
    return _finish(o, mat, outline)


def box(name, loc, size, mat, rot=(0, 0, 0), outline=True, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(loc))
    o = bpy.context.active_object
    _prep(o, size, rot, name)
    return _finish(o, mat, outline, smooth=False, bevel=bevel)


def cylinder_between(name, p1, p2, r, mat, outline=False):
    a, b = Vector(p1), Vector(p2)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d.length,
                                        location=tuple((a + b) / 2))
    o = bpy.context.active_object
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    _prep(o, (1, 1, 1), rot, name)
    return _finish(o, mat, outline)


def cone_dir(name, base, direction, r, h, mat):
    d = Vector(direction).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r, radius2=0, depth=h,
                                    location=tuple(Vector(base) + d * h / 2))
    o = bpy.context.active_object
    rot = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    _prep(o, (1, 1, 1), rot, name)
    return _finish(o, mat, True)


def curve_line(name, pts, r, mat):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = r
    cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    o = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(o)
    cd.materials.append(mat)
    if CTX["root"] is not None:
        o.parent = CTX["root"]
    return o


def stick(name, pts, r=0.03):
    """Thin black stick-figure limb through a list of points."""
    for i in range(len(pts) - 1):
        cylinder_between(f"{name}_seg{i}", pts[i], pts[i + 1], r, COL["black"])
    for i, p in enumerate(pts):
        sphere(f"{name}_joint{i}", p, r, COL["black"], outline=False, seg=12)


# ----------------------------------------------------------------------------
# FACE PARTS
# ----------------------------------------------------------------------------
def surf_y(r, x, dz):
    """Y coordinate of the front of a sphere of radius r at offset (x, dz)."""
    return -math.sqrt(max(r * r - x * x - dz * dz, 0.001))


def eyes(Hc, r, look, brow_angle, k=1.0):
    ex, ez = 0.2 * k, 0.08 * k
    for side, sx in (("L", -1), ("R", 1)):
        y = Hc.y + surf_y(r, ex, ez) + 0.03 * k
        c = Vector((Hc.x + sx * ex, y, Hc.z + ez))
        sphere(f"Eye{side}", c, 0.17 * k, COL["white"], scale=(1, 0.55, 1.1))
        pc = c + Vector((look[0] * 0.075 * k, -0.085 * k, look[1] * 0.075 * k))
        sphere(f"Pupil{side}", pc, 0.065 * k, COL["black"], scale=(1, 0.5, 1),
               outline=False, seg=16)
        # angry eyebrow: inner end lower than outer end
        bz = Hc.z + 0.25 * k
        by = Hc.y + surf_y(r, ex, 0.25 * k) - 0.01 * k
        box(f"Brow{side}", (Hc.x + sx * ex, by, bz), (0.26 * k, 0.05 * k, 0.06 * k),
            COL["black"], rot=(0, -sx * brow_angle, 0), outline=False, bevel=0.015)


def hair(Hc, r, kind, seed, n):
    rng = random.Random(seed)
    sphere("HairCap", (Hc.x, Hc.y + 0.12 * r, Hc.z + 0.12 * r), r * 1.06, COL["hair"],
           scale=(1.0, 1.0, 0.95))
    placed, tries = 0, 0
    while placed < n and tries < 5000:
        tries += 1
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        if d.length < 1e-4:
            continue
        d.normalize()
        if not (d.z > 0.45 or (d.z > -0.25 and d.y > 0.15)):
            continue
        placed += 1
        if kind == "spiky":
            h = rng.uniform(0.28, 0.45)
            rad = rng.uniform(0.09, 0.13)
            dd = (d + Vector((0, 0, 0.35))).normalized()
            cone_dir(f"Spike{placed}", Hc + d * r, dd, rad, h, COL["hair"])
        else:
            sphere(f"Curl{placed}", Hc + d * r, rng.uniform(0.13, 0.19), COL["hair"], seg=16)


def hand_glove(name, pos, r=0.12, mat=None):
    return sphere(name, pos, r, mat or COL["white"], seg=20)


def finger_gun(prefix, pos, direction):
    d = Vector(direction).normalized()
    pos = Vector(pos)
    hand_glove(prefix + "_palm", pos, 0.12)
    cylinder_between(prefix + "_index", pos + d * 0.05, pos + d * 0.38, 0.05, COL["white"], outline=True)
    sphere(prefix + "_tip", pos + d * 0.38, 0.05, COL["white"], seg=12)
    cylinder_between(prefix + "_thumb", pos + Vector((0, 0, 0.06)) + d * 0.02,
                     pos + Vector((0, 0, 0.27)) + d * 0.08, 0.04, COL["white"], outline=True)
    sphere(prefix + "_thumbtip", pos + Vector((0, 0, 0.27)) + d * 0.08, 0.04, COL["white"], seg=12)
    sphere(prefix + "_fingers", pos + Vector((0, -0.07, -0.05)), 0.09, COL["white"], seg=14)


# ----------------------------------------------------------------------------
# SCHOOL SHOE + SOCK
# ----------------------------------------------------------------------------
def school_shoe(name, center, rot, shoe_mat):
    F = Frame(center, rot)
    cylinder_between(name + "_sock", F.p((0, 0.03, 0)), F.p((0, 0.03, 0.28)), 0.075, COL["white"], outline=True)
    cylinder_between(name + "_sockstripe", F.p((0, 0.03, 0.19)), F.p((0, 0.03, 0.23)), 0.08,
                     COL["tie_dark"], outline=False)
    sphere(name + "_shoe", F.p((0, -0.08, 0)), 0.2, shoe_mat, scale=(0.9, 1.5, 0.65), rot=F.rot)
    sphere(name + "_toecap", F.p((0, -0.24, -0.01)), 0.15, COL["white"], scale=(1.0, 0.9, 0.8), rot=F.rot)
    sphere(name + "_sole", F.p((0, -0.1, -0.115)), 0.2, COL["white"], scale=(0.95, 1.6, 0.12), rot=F.rot)
    for i in range(3):   # laces
        box(f"{name}_lace{i}", F.p((0, -0.0 - i * 0.05, 0.115)), (0.16, 0.02, 0.012),
            COL["white"], rot=F.rot, outline=False, bevel=0.004)
    return F.p((0, 0.03, 0.28))   # top of the sock (where the leg connects)


# ----------------------------------------------------------------------------
# SCHOOLBOY
# ----------------------------------------------------------------------------
def build_boy(kind):
    cheeky = (kind == "cheeky")
    cloth = COL["blue"] if cheeky else COL["navy"]
    Hz = 2.85
    r = 0.55
    Hc = Vector((0, 0, Hz))

    # ---- head, hair, face
    sphere("Head", Hc, r, COL["skin"])
    hair(Hc, r, "curly" if cheeky else "spiky", seed=7 if cheeky else 21, n=16 if cheeky else 22)
    if cheeky:
        eyes(Hc, r, look=(1.0, -0.5), brow_angle=0.45)
        # open laughing mouth + tongue sticking out
        my = Hc.y + surf_y(r, 0, -0.2) + 0.03
        sphere("Mouth", (0, my, Hz - 0.2), 0.2, COL["mouth"], scale=(1.15, 0.35, 0.65))
        box("Teeth", (0, my - 0.06, Hz - 0.115), (0.3, 0.03, 0.045), COL["white"], outline=False, bevel=0.012)
        sphere("Tongue", (0.12, my - 0.04, Hz - 0.37), 0.1, COL["tongue"], scale=(0.9, 0.45, 1.8),
               rot=(0, 0.25, 0))
    else:
        eyes(Hc, r, look=(1.0, -0.15), brow_angle=0.6)
        # sly grin: dark mouth, white teeth and a smile line
        my = Hc.y + surf_y(r, 0, -0.2) + 0.03
        sphere("Mouth", (0, my, Hz - 0.2), 0.2, COL["mouth"], scale=(1.1, 0.3, 0.55))
        box("Teeth", (0, my - 0.05, Hz - 0.15), (0.38, 0.03, 0.07), COL["white"], outline=False, bevel=0.02)
        pts = []
        for i in range(17):
            x = -0.27 + i * (0.54 / 16)
            z = -0.14 - 0.12 * (1 - (x / 0.27) ** 2)
            pts.append((x, Hc.y + surf_y(r, x, z) - 0.005, Hz + z))
        curve_line("Smile", pts, 0.016, COL["black"])

    # ---- neck + torso
    cylinder_between("Neck", (0, 0, 2.2), (0, 0, 2.38), 0.035, COL["black"])
    box("Shirt", (0, 0, 1.95), (0.7, 0.38, 0.85), COL["white"], bevel=0.05)
    box("CollarL", (-0.1, -0.17, 2.36), (0.16, 0.05, 0.1), COL["white"], rot=(0, 0.6, 0.3), bevel=0.01)
    box("CollarR", (0.1, -0.17, 2.36), (0.16, 0.05, 0.1), COL["white"], rot=(0, -0.6, -0.3), bevel=0.01)
    box("Shorts", (0, 0, 1.35), (0.66, 0.42, 0.5), cloth, bevel=0.05)
    box("SleeveL", (-0.5, 0, 2.2), (0.28, 0.34, 0.26), COL["white"], rot=(0, -0.45, 0), bevel=0.04)
    box("SleeveR", (0.5, 0, 2.2), (0.28, 0.34, 0.26), COL["white"], rot=(0, 0.45, 0), bevel=0.04)

    # ---- striped tie
    box("TieKnot", (0, -0.205, 2.3), (0.11, 0.04, 0.1), COL["tie_dark"], bevel=0.01)
    box("Tie", (0, -0.205, 2.0), (0.15, 0.03, 0.6), COL["tie_dark"], bevel=0.01)
    for i, z in enumerate((2.12, 2.0, 1.88, 1.76)):
        box(f"TieStripe{i}", (0, -0.222, z), (0.13, 0.012, 0.035), COL["tie_light"],
            rot=(0, 0.6, 0), outline=False, bevel=0.003)

    # ---- backpack
    box("Backpack", (0, 0.3, 2.0), (0.6, 0.28, 0.75), cloth, bevel=0.08)
    box("BackpackPocket", (0, 0.46, 1.85), (0.44, 0.1, 0.34), COL["navy"], bevel=0.04)
    for sx in (-1, 1):
        box(f"Strap{sx}", (sx * 0.29, -0.2, 2.0), (0.08, 0.05, 0.7), COL["navy"], bevel=0.015)
        box(f"StrapTop{sx}", (sx * 0.29, -0.0, 2.38), (0.08, 0.4, 0.05), COL["navy"], bevel=0.015)

    # ---- pose
    if cheeky:
        # arms: finger guns pointing out to both sides
        stick("ArmL", [(-0.58, 0, 2.12), (-0.88, 0, 1.95), (-0.95, -0.1, 2.45)])
        finger_gun("GunL", (-0.95, -0.1, 2.5), (-1, 0, 0.12))
        stick("ArmR", [(0.58, 0, 2.12), (0.9, 0, 1.95), (1.0, -0.1, 2.35)])
        finger_gun("GunR", (1.0, -0.1, 2.4), (1, 0, 0.08))
        # standing leg
        top = school_shoe("FootL", (-0.5, -0.05, 0.14), (0, 0, 0.3), cloth)
        stick("LegL", [(-0.2, 0, 1.12), (-0.33, 0, 0.7), top])
        # kicked-up leg
        top = school_shoe("FootR", (0.85, -0.05, 0.55), (-0.5, 0, math.radians(75)), cloth)
        stick("LegR", [(0.2, 0, 1.12), (0.62, 0, 0.98), top])
        # "ping!" action lines next to the head
        for i, (x, z, a) in enumerate(((1.05, 3.3, -0.7), (1.15, 3.05, -0.15), (1.05, 2.82, 0.4))):
            box(f"Action{i}", (x, 0, z), (0.35, 0.03, 0.045), COL["black"], rot=(0, a, 0),
                outline=False, bevel=0.01)
    else:
        # arms crossed over the chest
        stick("ArmL", [(-0.58, -0.05, 2.1), (-0.55, -0.32, 1.8), (0.25, -0.42, 1.95)])
        hand_glove("HandL", (0.25, -0.42, 1.95), 0.1, COL["skin"])
        stick("ArmR", [(0.58, -0.05, 2.1), (0.55, -0.32, 1.72), (-0.3, -0.5, 1.88)])
        hand_glove("HandR", (-0.3, -0.5, 1.88), 0.1, COL["skin"])
        # wide, cocky stance
        top = school_shoe("FootL", (-0.55, -0.05, 0.14), (0, 0, 0.15), cloth)
        stick("LegL", [(-0.2, 0, 1.12), top])
        top = school_shoe("FootR", (0.55, -0.05, 0.14), (0, 0, -0.15), cloth)
        stick("LegR", [(0.2, 0, 1.12), top])


# ----------------------------------------------------------------------------
# ANGRY PRINCIPAL
# ----------------------------------------------------------------------------
def build_principal():
    k = 1.09
    r = 0.6
    Hz = 3.15
    Hc = Vector((0, 0, Hz))

    # ---- bald head with side hair, angry eyes, moustache, frown
    sphere("Head", Hc, r, COL["skin"])
    for sx in (-1, 1):
        sphere(f"SideHair{sx}", (sx * 0.56, 0.03, Hz + 0.12), 0.25, COL["hair"], scale=(0.6, 0.9, 1.2))
    eyes(Hc, r, look=(-0.7, 0.1), brow_angle=0.6, k=k)
    for sx in (-1, 1):
        sphere(f"Moustache{sx}", (sx * 0.15, Hc.y + surf_y(r, 0.15, -0.11 * k) + 0.02, Hz - 0.11 * k),
               0.12, COL["hair"], scale=(1.7, 0.55, 0.8), rot=(0, sx * 0.35, 0))
    pts = []
    for i in range(17):
        x = -0.2 + i * (0.4 / 16)
        z = -0.33 + 0.07 * (1 - (x / 0.2) ** 2)
        pts.append((x, Hc.y + surf_y(r, x, z) - 0.005, Hz + z))
    curve_line("Frown", pts, 0.02, COL["black"])

    # ---- body
    cylinder_between("Neck", (0, 0, 2.38), (0, 0, 2.58), 0.04, COL["black"])
    box("Jacket", (0, 0, 1.88), (0.82, 0.42, 1.0), COL["suit"], bevel=0.06)
    box("ShirtFront", (0, -0.213, 2.05), (0.2, 0.02, 0.62), COL["white"], outline=False, bevel=0.005)
    for sx in (-1, 1):
        box(f"Lapel{sx}", (sx * 0.17, -0.228, 2.02), (0.13, 0.03, 0.62), COL["suit_lite"],
            rot=(0, sx * 0.2, 0), bevel=0.01)
        box(f"Pocket{sx}", (sx * 0.24, -0.226, 1.62), (0.18, 0.03, 0.07), COL["suit_lite"], bevel=0.01)
    box("TieKnot", (0, -0.24, 2.3), (0.09, 0.03, 0.08), COL["red"], bevel=0.008)
    box("Tie", (0, -0.24, 2.0), (0.1, 0.025, 0.5), COL["red"], rot=(0, 0.0, 0), bevel=0.008)

    # ---- long stick legs + black shoes
    for sx in (-1, 1):
        fx = sx * 0.55
        sphere(f"Shoe{sx}", (fx + sx * 0.05, -0.1, 0.11), 0.2, COL["black"], scale=(1.2, 2.0, 0.55),
               rot=(0, 0, sx * -0.2))
        stick(f"Leg{sx}", [(sx * 0.18, 0, 1.4), (fx, 0, 0.2)])

    # ---- left arm (viewer's left): hand on hip
    stick("ArmHip", [(-0.4, 0, 2.3), (-0.85, 0, 1.9), (-0.5, -0.22, 1.62)])
    hand_glove("HandHip", (-0.48, -0.26, 1.6), 0.14)

    # ---- right arm: holds the clipboard
    F = Frame((0.78, -0.55, 2.3), (0, 0.25, 0))
    box("Clipboard", F.c, (0.55, 0.05, 0.75), COL["board"], rot=F.rot, bevel=0.015)
    box("ClipMetal", F.p((0, -0.04, 0.38)), (0.2, 0.05, 0.1), COL["clip"], rot=F.rot, bevel=0.01)
    for i, z in enumerate((0.2, 0.08, -0.04)):
        box(f"PaperLine{i}", F.p((0, -0.03, z)), (0.34, 0.012, 0.018), COL["black"],
            rot=F.rot, outline=False, bevel=0.003)
    hand_pos = F.p((0.29, -0.05, -0.12))
    stick("ArmClip", [(0.4, 0, 2.3), (0.62, -0.2, 1.85), hand_pos])
    hand_glove("HandClip", hand_pos, 0.14)

    # ---- "grr!" action lines
    for i, (x, z, a) in enumerate(((1.0, 3.55, -0.7), (1.1, 3.35, -0.15), (1.0, 3.17, 0.4))):
        box(f"Action{i}", (x + 0.1, 0, z + 0.15), (0.35, 0.03, 0.045), COL["black"], rot=(0, a, 0),
            outline=False, bevel=0.01)


# ----------------------------------------------------------------------------
# SCENE
# ----------------------------------------------------------------------------
def clear_scene():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for cu in list(bpy.data.curves):
        if cu.users == 0:
            bpy.data.curves.remove(cu)


def setup_scene(count):
    sc = bpy.context.scene
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass

    # white world
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = 1.0

    # camera (orthographic, front view)
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(7.0, SPACING * count + 1.5)
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0, -16, 1.9)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam

    # lights
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 2.5
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))

    fill_data = bpy.data.lights.new("Fill", "SUN")
    fill_data.energy = 0.8
    fill = bpy.data.objects.new("Fill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(70), 0, math.radians(40))


def main():
    if CLEAR_SCENE:
        clear_scene()
    build_materials()

    count = len(CHARACTERS)
    for i, kind in enumerate(CHARACTERS):
        root = bpy.data.objects.new(f"Character_{kind}", None)
        bpy.context.collection.objects.link(root)
        CTX["root"] = root

        if kind in ("cheeky", "mischievous"):
            build_boy(kind)
        elif kind == "principal":
            build_principal()

        root.location = ((i - (count - 1) / 2) * SPACING, 0, 0)
        CTX["root"] = None

    if SETUP_SCENE:
        setup_scene(count)

    # switch the 3D viewport to Material Preview if possible
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"
    print("Characters created:", ", ".join(CHARACTERS))


main()