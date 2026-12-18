"""D107 · цвета палитры прямо с листа владельца (правило «палитра карты — по листу», docs/CREATURE_QUALITY.md).

Что делает: модель «методом боссов» построена в пикселях листа, поэтому на видах сбоку, спереди и сзади луч в деталь
попадает в то же место листа. Для каждого ключа палитры собирает пиксели листа под его деталями (без края детали),
отбрасывает обводку и тень и печатает средний цвет освещённых мест рядом с цветом из скрипта.

Запуск (из корня): blender --background --factory-startup --python scripts/blender/d107/d107_palette.py -- <slug> <лист>
  <столбец середины спереди> <столбец середины сзади>. Печатает D107_KEY <ключ> <в скрипте> <лист> <пикселей> <вид>.
Зависит от: d107_boss_kit.py, модуль вида (build), Blender (numpy).
"""

import importlib
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
STEP, EDGE, LEAST = 2, 2, 40  # шаг проб (пиксели листа), отступ от края детали (в пробах), сколько проб достаточно


def lit(px):
    """Средний цвет освещённых мест: без обводки и теней (нижние 40 % яркости) и без бликов (верхние 3 %)."""
    v = px.max(1)
    lo, hi = np.percentile(v, (40, 97))
    return px[(v >= lo) & (v <= hi)].mean(0)


def main():
    slug, sheet, front, back = sys.argv[sys.argv.index("--") + 1 :][:4]
    os.environ["D107_MOOD"] = "stern"  # на листах лица суровые
    sys.argv = ["blender"]
    mod = importlib.import_module(slug)
    import d107_boss_kit as KIT

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("P")
    bpy.context.scene.collection.children.link(col)
    a = mod.build()
    obj = a.build(col)
    keys, me = list(a.colors), obj.data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    im = bpy.data.images.load(os.path.abspath(sheet))
    w, h = im.size
    img = (np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, :3]) * 255
    k, cy, g = (mod.K, mod.CY, mod.GROUND) if hasattr(mod, "GROUND") else (KIT.CFG["K"], KIT.CFG["CY"], KIT.CFG["GROUND"])
    lo = np.min([v.co[:] for v in me.vertices], 0) / k
    hi = np.max([v.co[:] for v in me.vertices], 0) / k
    rows = np.arange(g - hi[2], g - lo[2], STEP)
    print("D107_BOUNDS", slug, "сбоку на листе:", [round(float(v), 1) for v in (cy + lo[1], g - hi[2], cy + hi[1], g - lo[2])])
    found = {}
    for view in ("side", "front", "back"):
        a0, a1 = (lo[1], hi[1]) if view == "side" else (lo[0], hi[0])
        cols = np.arange(a0, a1, STEP)
        ids = np.full((len(rows), len(cols)), -1)
        for i, r in enumerate(rows):
            for j, c in enumerate(cols):
                z = (g - r) * k
                o, d = {"side": (Vector((99, c * k, z)), Vector((-1, 0, 0))), "front": (Vector((c * k, -99, z)), Vector((0, 1, 0))),
                        "back": (Vector((-c * k, 99, z)), Vector((0, -1, 0)))}[view]
                hit = tree.ray_cast(o, d)
                if hit[2] is not None:
                    ids[i, j] = me.polygons[hit[2]].material_index
        inner = np.ones_like(ids, bool)
        for di in range(-EDGE, EDGE + 1):
            for dj in range(-EDGE, EDGE + 1):
                inner &= np.roll(ids, (di, dj), (0, 1)) == ids
        mid = {"side": cy, "front": float(front), "back": float(back)}[view]
        for m in set(ids[inner]) - {-1}:
            ii, jj = np.nonzero(inner & (ids == m))
            y, x = np.round(rows[ii]).astype(int), np.round(cols[jj] + mid).astype(int)
            ok = (y >= 0) & (y < h) & (x >= 0) & (x < w)
            found.setdefault(keys[m], {})[view] = img[y[ok], x[ok]]
    hx = lambda c: "".join(f"{int(round(v)):02X}" for v in c)  # noqa: E731
    for key in keys:
        views = found.get(key, {})
        every = np.concatenate(list(views.values())) if views else np.zeros((0, 3))
        code = hx(lit(every)) if len(every) >= LEAST else "------"
        print("D107_KEY", key, a.colors[key][0], code, len(every), {v: hx(lit(p)) for v, p in views.items() if len(p) >= LEAST})


main()
