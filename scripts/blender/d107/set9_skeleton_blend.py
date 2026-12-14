"""3D-скелет вида set9 в Blender: кости — цилиндры цвета рода, суставы — шарики; рендер 3/4, спереди, сбоку, сзади.

Что делает: берёт суставы и кости из `set9_skeletons.py`, строит их в пустой сцене (Workbench, как серые болванки
D107) и снимает `skel_q34.png` (камера с той же стороны, что вид 3/4 референса: спереди-слева-сверху) и `skel_front`,
`skel_side`, `skel_back` (орто, одна шкала). Папка: assets/concepts/monsters/set9/<slug>/ (не в git).
Запуск: blender --background --factory-startup --python set9_skeleton_blend.py -- <slug> [<slug> …]
От чего зависит: Blender 5.x, set9_skeletons.py, pilot/anatomy_blockout.py (setup, material, camera).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (HERE, os.path.join(os.path.dirname(HERE), "pilot")):
    if p not in sys.path:
        sys.path.insert(0, p)
import anatomy_blockout as AB  # noqa: E402
import set9_skeletons as S  # noqa: E402

RAD = {"spine": 0.45, "limb": 0.38, "tail": 0.3, "wing": 0.3, "feather": 0.16, "guide": 0.14, "trunk": 0.34,
       "tusk": 0.34, "ear": 0.22, "petal": 0.2}
COL = {
    "spine": (1.0, 0.27, 0.27), "limb": (1.0, 0.82, 0.16), "tail": (1.0, 0.47, 0.86), "wing": (0.24, 0.86, 1.0),
    "feather": (0.24, 0.86, 1.0), "guide": (0.7, 0.7, 0.7), "trunk": (1.0, 0.59, 0.16), "tusk": (0.47, 1.0, 0.78),
    "ear": (0.7, 0.55, 1.0), "petal": (1.0, 0.43, 0.75),
}


def build(cr):
    me = bpy.data.meshes.new(cr["slug"])
    bm = bmesh.new()
    mats = {}

    def mat(key, rgb):
        if key not in mats:
            mats[key] = len(mats)
            me.materials.append(AB.material(key, rgb))
        return mats[key]

    j = {k: Vector(v) for k, v in S.resolved(cr).items()}
    for a, b, kind in S.bones(cr):
        p0, p1 = j[a], j[b]
        d = p1 - p0
        if d.length < 1e-4:
            continue
        r = RAD[kind]
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r * 0.8, depth=d.length)
        q = d.to_track_quat("Z", "Y")
        bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=q.to_matrix())
        bmesh.ops.translate(bm, verts=res["verts"], vec=(p0 + p1) / 2)
        mi = mat(kind, COL[kind])
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mi
    for name, p in j.items():
        r = 0.6 if any(name.startswith(s) for s in ("head", "neck", "t1", "mid", "lum", "pel")) else 0.42
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.translate(bm, verts=res["verts"], vec=p)
        mi = mat("joint", (0.95, 0.95, 0.95))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mi
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cr["slug"], me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, j


def ground():
    pm = bpy.data.meshes.new("ground")
    pm.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    pm.materials.append(AB.material("ground", (0.12, 0.125, 0.14)))
    g = bpy.data.objects.new("ground", pm)
    bpy.context.scene.collection.objects.link(g)


def fit(cam, ob, k=1.08):
    """Кадр по проекции, как fit() в d107_kit: центр и масштаб орто-камеры — по вершинам на экране, направление то же."""
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    pts = [inv @ (ob.matrix_world @ v.co) for v in ob.data.vertices]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = cam.location + cam.matrix_world.to_3x3() @ Vector((cx, cy, 0))
    rx, ry = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
    cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * rx / ry) * k
    cam.data.clip_end = 1000
    return cam


def render(cr):
    sc = AB.setup()
    sc.render.resolution_x, sc.render.resolution_y = 1000, 800
    ob, j = build(cr)
    ground()
    pts = list(j.values())
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c, ext = (lo + hi) / 2, hi - lo
    out = os.path.join(ROOT, "assets", "concepts", "monsters", "set9", cr["slug"])
    os.makedirs(out, exist_ok=True)
    r90 = math.radians(90)
    scale = max(ext.x, ext.y, ext.z * 1.25) * 1.12
    d34 = Vector((0.62, -0.7, 0.42)).normalized()
    cams = {
        "skel_q34": AB.camera(sc, c + d34 * 100, target=c, ortho=scale * 1.02),
        "skel_front": AB.camera(sc, (c.x, c.y - 80, c.z), rot=(r90, 0, 0), ortho=scale),
        "skel_side": AB.camera(sc, (c.x + 80, c.y, c.z), rot=(r90, 0, r90), ortho=scale),
        "skel_back": AB.camera(sc, (c.x, c.y + 80, c.z), rot=(r90, 0, math.radians(180)), ortho=scale),
    }
    for name, cam in cams.items():
        cam.data.clip_end = 1000
        if name == "skel_q34":
            fit(cam, ob)
        sc.camera = cam
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
    print("SET9_OK", cr["slug"], "joints", len(j), "bones", len(S.bones(cr)),
          "h %.1f l %.1f w %.1f" % (ext.z, ext.y, ext.x))


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for cr in S.CREATURES:
    if not argv or cr["slug"] in argv:
        render(cr)
