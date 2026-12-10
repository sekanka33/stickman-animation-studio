import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler

# ==========================================
# FACIAL EXPRESSIONS: smile, angry, cry, sad
# ------------------------------------------
# Run this ONCE after the attach_*.py scripts.
# (Running it again is safe: it rebuilds the faces.)
#
# For every character it builds one set of face parts per
# expression (mouth, eyebrows, tears...), glues them to the
# Head bone, and hides them. animate_scene.py then switches
# between the sets at the frames you choose.
# ==========================================

# Rig name -> head radius (from create_characters.py)
RIGS = {
    "Boy1_Rig": 0.55,
    "Boy2_Rig": 0.55,
    "Principal_Rig": 0.60,
}

# The original face parts that the new expressions replace
HIDE_PREFIXES = {
    "Boy1_Rig": ("Brow", "Mouth", "Teeth", "Tongue", "Smile"),
    "Boy2_Rig": ("Brow", "Mouth", "Teeth", "Tongue", "Smile"),
    "Principal_Rig": ("Brow", "Frown"),
}

OUTLINE_THICKNESS = 0.018
EXPRESSIONS = ("smile", "angry", "cry", "sad")


# ------------------------------------------------------------------
# materials
# ------------------------------------------------------------------
def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise Exception(
            f"Material '{name}' not found. Run create_characters.py first."
        )
    return m


def get_tear_mat():
    m = bpy.data.materials.get("Toon_tear")
    if m is None:
        m = bpy.data.materials.new("Toon_tear")
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.35, 0.7, 1.0, 1)
            bsdf.inputs["Roughness"].default_value = 0.3
        m.diffuse_color = (0.35, 0.7, 1.0, 1)
    return m


# ------------------------------------------------------------------
# mesh helpers
# ------------------------------------------------------------------
def sphere_bm(r, scale=(1, 1, 1)):
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    except TypeError:
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, diameter=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return bm


def box_bm(size):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return bm


class Builder:
    def __init__(self, rig, head_center, radius):
        self.rig = rig
        self.Hc = head_center
        self.r = radius
        self.k = radius / 0.55          # face scale (principal is a bit bigger)
        self.count = 0
        self.outline_mat = get_mat("Toon_outline")
        self.col = {n: get_mat("Toon_" + n)
                    for n in ("black", "white", "mouth", "tongue", "red")}
        self.col["tear"] = get_tear_mat()

    # y of the front of the head at a point (x, dz) measured from the head centre
    def fy(self, x, dz):
        return self.Hc.y - math.sqrt(max(self.r ** 2 - x ** 2 - dz ** 2, 0.001))

    def _finish(self, name, expr, obj, mat, outline, bevel, world):
        me = obj.data
        for p in me.polygons:
            p.use_smooth = True
        if bevel > 0:
            b = obj.modifiers.new("Bevel", "BEVEL")
            b.width = bevel
            b.segments = 3
            b.limit_method = "ANGLE"
        me.materials.append(mat)
        if outline:
            me.materials.append(self.outline_mat)
            s = obj.modifiers.new("Outline", "SOLIDIFY")
            s.thickness = OUTLINE_THICKNESS
            s.offset = 1
            s.use_flip_normals = True
            s.material_offset = 1
        obj["expr"] = expr
        obj.hide_viewport = True
        obj.hide_render = True
        obj.parent = self.rig
        obj.parent_type = "BONE"
        obj.parent_bone = "Head"
        obj.matrix_world = world
        self.count += 1
        return obj

    def _new_obj(self, name, bm):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj

    @staticmethod
    def _world(loc, rot):
        return (Matrix.Translation(Vector(loc))
                @ Euler(rot, "XYZ").to_matrix().to_4x4())

    def ball(self, expr, name, loc, r, mat, scale=(1, 1, 1), rot=(0, 0, 0), outline=True):
        obj = self._new_obj(f"Expr_{expr}_{name}", sphere_bm(r, scale))
        return self._finish(name, expr, obj, self.col[mat], outline, 0.0,
                            self._world(loc, rot))

    def block(self, expr, name, loc, size, mat, rot=(0, 0, 0), outline=False, bevel=0.01):
        obj = self._new_obj(f"Expr_{expr}_{name}", box_bm(size))
        return self._finish(name, expr, obj, self.col[mat], outline, bevel,
                            self._world(loc, rot))

    def line(self, expr, name, pts, radius, mat):
        cd = bpy.data.curves.new(f"Expr_{expr}_{name}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = radius
        cd.bevel_resolution = 4
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1)
        obj = bpy.data.objects.new(f"Expr_{expr}_{name}", cd)
        bpy.context.collection.objects.link(obj)
        cd.materials.append(self.col[mat])
        obj["expr"] = expr
        obj.hide_viewport = True
        obj.hide_render = True
        obj.parent = self.rig
        obj.parent_type = "BONE"
        obj.parent_bone = "Head"
        obj.matrix_world = Matrix.Identity(4)
        self.count += 1
        return obj

    # ---- shared pieces -------------------------------------------------
    def brows(self, expr, angle, up=0.0, thick=0.06):
        k = self.k
        ex = 0.2 * k
        for side, sx in (("L", -1), ("R", 1)):
            bz = self.Hc.z + 0.25 * k + up * k
            by = self.fy(ex, 0.25 * k) - 0.01 * k
            self.block(expr, f"Brow{side}", (self.Hc.x + sx * ex, by, bz),
                       (0.26 * k, 0.05 * k, thick * k), "black",
                       rot=(0, -sx * angle, 0), outline=False, bevel=0.015)

    def tears(self, expr, both=True, drops=True):
        k = self.k
        sides = (-1, 1) if both else (1,)
        for sx in sides:
            x = sx * 0.24 * k
            for i, dz in enumerate((-0.16 * k, -0.28 * k, -0.40 * k)):
                if not both and i > 0:
                    break
                self.block(expr, f"TearStreak{sx}_{i}",
                           (self.Hc.x + x, self.fy(x, dz) - 0.005, self.Hc.z + dz),
                           (0.05 * k, 0.02, 0.14 * k), "tear", outline=False, bevel=0.004)
            if drops:
                dz = -0.47 * k if both else -0.3 * k
                self.ball(expr, f"TearDrop{sx}",
                          (self.Hc.x + x, self.fy(x, dz) - 0.01, self.Hc.z + dz),
                          0.06 * k, "tear", scale=(1, 0.5, 1.5), outline=False)

    # ---- the four expressions -------------------------------------------
    def smile(self):
        e, k, H = "smile", self.k, self.Hc
        dz = -0.2 * k
        my = self.fy(0, dz) + 0.03 * k
        self.brows(e, -0.12, up=0.04)
        self.ball(e, "Mouth", (H.x, my, H.z + dz), 0.2 * k, "mouth", scale=(1.2, 0.35, 0.72))
        self.block(e, "Teeth", (H.x, my - 0.06, H.z + dz + 0.085 * k),
                   (0.34 * k, 0.03, 0.05 * k), "white", bevel=0.012)
        self.ball(e, "Tongue", (H.x, my - 0.035, H.z + dz - 0.06 * k), 0.1 * k, "tongue",
                  scale=(1.0, 0.4, 0.6))

    def angry(self):
        e, k, H = "angry", self.k, self.Hc
        dz = -0.24 * k
        my = self.fy(0, dz) + 0.03 * k
        self.brows(e, 0.6, up=-0.02, thick=0.08)
        self.ball(e, "Mouth", (H.x, my, H.z + dz), 0.2 * k, "mouth", scale=(1.1, 0.3, 0.55))
        self.block(e, "Teeth", (H.x, my - 0.05, H.z + dz),
                   (0.42 * k, 0.04, 0.14 * k), "white", outline=True, bevel=0.02)
        for i, x in enumerate((-0.1 * k, 0.0, 0.1 * k)):
            self.block(e, f"TeethLine{i}", (H.x + x, my - 0.075, H.z + dz),
                       (0.012, 0.012, 0.14 * k), "black", bevel=0.0)
        self.block(e, "TeethLineH", (H.x, my - 0.075, H.z + dz),
                   (0.42 * k, 0.012, 0.012), "black", bevel=0.0)
        # red "anger mark" on the forehead
        x, dzv = 0.3 * k, 0.4 * k
        y = self.fy(x, dzv) - 0.015
        for i, a in enumerate((0.8, -0.8)):
            self.block(e, f"AngerMark{i}", (H.x + x, y, H.z + dzv),
                       (0.15 * k, 0.02, 0.035 * k), "red", rot=(0, a, 0), bevel=0.004)

    def cry(self):
        e, k, H = "cry", self.k, self.Hc
        dz = -0.27 * k
        my = self.fy(0, dz) + 0.03 * k
        self.brows(e, -0.5, up=0.03)
        self.ball(e, "Mouth", (H.x, my, H.z + dz), 0.2 * k, "mouth", scale=(0.95, 0.35, 1.05))
        self.ball(e, "Tongue", (H.x, my - 0.04, H.z + dz - 0.08 * k), 0.12 * k, "tongue",
                  scale=(1.0, 0.4, 0.6))
        self.tears(e, both=True, drops=True)

    def sad(self):
        e, k, H = "sad", self.k, self.Hc
        self.brows(e, -0.4, up=0.02)
        pts = []
        for i in range(17):
            x = (-0.2 + i * (0.4 / 16)) * k
            dz = (-0.29 + 0.07 * (1 - (x / (0.2 * k)) ** 2)) * k
            pts.append((H.x + x, self.fy(x, dz) - 0.005, H.z + dz))
        self.line(e, "Frown", pts, 0.02 * k, "black")
        self.tears(e, both=False, drops=True)


# ------------------------------------------------------------------
# main
# ------------------------------------------------------------------
def find_head_center(rig):
    for obj in bpy.data.objects:
        if (obj.parent == rig and obj.parent_bone == "Head"
                and obj.name.startswith("Head") and obj.get("expr") is None):
            return obj.matrix_world.translation.copy()
    return None


# remove expression parts from an earlier run
for obj in list(bpy.data.objects):
    if obj.get("expr") is not None:
        bpy.data.objects.remove(obj, do_unlink=True)

for rig_name, radius in RIGS.items():
    rig = bpy.data.objects.get(rig_name)
    if rig is None:
        print(f"{rig_name}: not found - skipped")
        continue

    Hc = find_head_center(rig)
    if Hc is None:
        print(f"{rig_name}: head not found (did you run the attach script?) - skipped")
        continue

    # hide the original mouth / eyebrows
    hidden = 0
    for obj in bpy.data.objects:
        if (obj.parent == rig and obj.parent_bone == "Head"
                and obj.get("expr") is None
                and obj.name.startswith(HIDE_PREFIXES[rig_name])):
            obj.hide_viewport = True
            obj.hide_render = True
            hidden += 1

    b = Builder(rig, Hc, radius)
    b.smile()
    b.angry()
    b.cry()
    b.sad()
    print(f"{rig_name}: built {b.count} expression parts, hid {hidden} original parts")

print("Expressions ready: smile, angry, cry, sad.")
print("Next: run animate_scene.py (it switches the faces for you).")
