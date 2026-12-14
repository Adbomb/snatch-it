"""set9 в живом Blender владельца: модуль вида D107 (договор d107_kit) — в сцену, в нашем цвете D39.

Что делает: собирает вид построителем T107 (как d107_kit: предварительная сборка даёт перед морды и длину тела для
взгляда reye), делает меш с материалами D39 (кольца, блоки, свечение — turnaround_blockout.color_material) и кладёт
в коллекцию `set9_<slug>_d39`; прежнюю копию и её материалы убирает; другие коллекции set9 прячет. Сцену не
сбрасывает (в отличие от d107_kit.render — тот для фонового Blender).
Запуск в живом Blender (MCP): exec файла, затем show("set9_mammoth"). Возвращает (объект, треугольники).
От чего зависит: d107_kit (T107, mesh_object, tris_of), модуль вида в этой папке.
"""

import os
import sys

import bpy

HERE = r"C:\Users\uzhgb\snatch-it\scripts\blender\d107"
for _p in (HERE, os.path.join(os.path.dirname(HERE), "pilot"), os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import importlib  # noqa: E402

import d107_kit as K  # noqa: E402

importlib.reload(K)


def show(slug, mode="color"):
    for name in ("candlepaw", "set9_skeletons"):  # помощники вида — свежие
        if name in sys.modules:
            importlib.reload(sys.modules[name])
    mod = K.load(slug)
    cname = f"set9_{slug}_d39"
    col = bpy.data.collections.get(cname)
    if col is None:
        col = bpy.data.collections.new(cname)
        bpy.context.scene.collection.children.link(col)
    for ob in list(col.objects):
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    for m in [m for m in bpy.data.materials if m.name.startswith(slug + "_") and m.users == 0]:
        bpy.data.materials.remove(m)
    pre = K.T107()
    mod.build(pre)
    ys = [v.co.y for v in pre.bm.verts]
    pre.bm.free()
    b = K.T107()
    b.front_y, b.body_len = min(ys), max(ys) - min(ys)
    mod.build(b)
    ob = K.mesh_object(slug, b, mode, getattr(mod, "PALETTE", None), getattr(mod, "DARK", None))
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col.objects.link(ob)
    for c in bpy.context.scene.collection.children:
        if c.name.startswith("set9_") and c is not col:
            c.hide_viewport = True
            c.hide_render = True
    col.hide_viewport = False
    col.hide_render = False
    return ob, K.tris_of(ob.data)
