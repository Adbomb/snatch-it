"""Серые объёмы set9 в Blender: виды спереди, сбоку, сзади точно в кадре вида листа + 3/4 (владелец 2026-12-14).

Что делает: собирает вид (модуль `scripts/blender/d107/<slug>.py`, построитель D107 — d107_kit.T107) в сером режиме
и снимает орто-камерой ровно тот прямоугольник, что вырезан из листа set9 для этого вида (масштаб 1 пиксель
листа = 0.1 стада, ×3), с прозрачным фоном — картинку можно наложить на референс пиксель в пиксель; плюс вид 3/4 на
земле (как у референса: спереди-слева-сверху). Папка: assets/concepts/monsters/set9/<slug>/vol/ (не в git).
Запуск: blender --background --factory-startup --python set9_volume_blend.py -- <slug> [<slug> …]
Печатает SET9_VOL_OK <slug> tris … h … l … w ….
От чего зависит: Blender 5.x, d107_kit (T107, mesh_object, tris_of, load), set9_skeletons (кропы видов).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import d107_kit as K  # noqa: E402 — добавляет pilot/ в sys.path
import anatomy_blockout as AB  # noqa: E402
import set9_skeletons as S  # noqa: E402

UP = 3
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def view_cam(sc, cr, view):
    cfg = cr["views"][view]
    x0, y0, x1, y1 = cfg["box"]
    uc, vc = (x0 + x1) / 2, (y0 + y1) / 2
    zc = (cfg["ground"] - vc) * S.K
    hc = (uc - cfg["cx"]) * S.K
    r90 = math.radians(90)
    if view == "side":
        cam = AB.camera(sc, (60, hc, zc), rot=(r90, 0, r90), ortho=(x1 - x0) * S.K)
    elif view == "front":
        cam = AB.camera(sc, (hc, -60, zc), rot=(r90, 0, 0), ortho=(x1 - x0) * S.K)
    else:
        cam = AB.camera(sc, (-hc, 60, zc), rot=(r90, 0, math.radians(180)), ortho=(x1 - x0) * S.K)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_end = 300
    return cam, ((x1 - x0) * UP, (y1 - y0) * UP)


def render(slug):
    cr = next(c for c in S.CREATURES if c["slug"] == slug)
    sc = AB.setup()
    mod = K.load(slug)
    b = K.T107()
    b.front_y, b.body_len = -20.0, 30.0
    mod.build(b)
    ob = K.mesh_object(slug, b, "grey", None, getattr(mod, "DARK", None))
    tris = K.tris_of(ob.data)
    out = os.path.join(ROOT, "assets", "concepts", "monsters", "set9", slug, "vol")
    os.makedirs(out, exist_ok=True)
    sc.render.film_transparent = True
    for view in ("front", "side", "back"):
        cam, (w, h) = view_cam(sc, cr, view)
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.camera = cam
        sc.render.filepath = os.path.join(out, view + ".png")
        bpy.ops.render.render(write_still=True)
    sc.render.film_transparent = False
    K.ground()
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    lo, hi = K.bounds(ob)
    c = (lo + hi) / 2
    d34 = Vector((0.75, -0.62, 0.5)).normalized()  # спереди-слева, виден весь левый бок — как 3/4 листа
    cam = AB.camera(sc, c + d34 * 120, target=c, ortho=30)
    cam.data.clip_end = 400
    K.fit(cam, [ob], k=1.08)
    sc.camera = cam
    sc.render.filepath = os.path.join(out, "q34.png")
    bpy.ops.render.render(write_still=True)
    ext = hi - lo
    print("SET9_VOL_OK", slug, "tris", tris, "h %.2f l %.2f w %.2f" % (ext.z, ext.y, ext.x))


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for s in argv or [c["slug"] for c in S.CREATURES]:
    render(s)
