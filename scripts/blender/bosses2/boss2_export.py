"""Новые боссы (D142) → игра: запекание, части с точками вращения, FBX и данные скелета. Общий для всех листов владельца.

Модуль босса (первый — dog2.py) даёт build(), KIT.cull, RIG {часть: (родитель, точка на листе)}, V, GLOW, MAPS {карта: части},
NAME (имя файлов), SIZE (во сколько раз игра крупнее листа). Рисунок красок считается по месту в покое (freeze из *_poses.py),
части на время запекания разнесены: в карте нет чужих теней. Одна карта — один меш для развёртки и одно запекание:
bake <карта> можно запускать по одной параллельно, потом join собирает части из всех карт.
Пишет assets/textures/art/<NAME>/<NAME>_<Карта>_{color,normal,glow}.png, assets/models/<NAME>.fbx (части
<NAME><Карта>_<Часть>, начало координат — точка вращения), assets/models/<NAME>.rig.json (части в осях Roblox: точка,
габарит, карта, средний цвет). В игру ничего не загружает.
Запуск: blender --background --factory-startup --python boss2_export.py -- dog2 bake <карта> [ss] | dog2 join
Зависит от: art_style.py, d107_boss_export.mask, <модуль>.py и <модуль>_poses.py.
"""

import importlib
import json
import os
import sys
import time
from types import SimpleNamespace

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "d107")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import art_style as S  # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:]
STEP = 40.0  # на сколько стадов разнесены части при запекании
AX = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # Blender → Roblox


def model(name):
    """Модель целиком: лишние грани убраны, рисунок закреплён за местом в покое."""
    argv, sys.argv = sys.argv, ["blender"]
    mod = importlib.import_module(name)
    poses = importlib.import_module(getattr(mod, "POSES", name + "_poses"))
    sys.argv = argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Export")
    bpy.context.scene.collection.children.link(col)
    mod.LIFT["on"] = True  # краски для света игры
    a = mod.build()
    obj = a.build(col)
    mod.KIT.cull(obj, a)
    if hasattr(mod, "after"):  # рисунок по готовому мешу (шерсть dog2_fur.py)
        mod.after(obj, a)
    poses.freeze(obj.data, a.materials)
    return mod, a, obj, col


def only(obj, groups, parts):
    """Оставить в копии меша только грани частей parts; вернуть новый список частей по граням."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    keep = [g for g in groups if g in parts]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if groups[f.index] not in parts], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    return keep


def bake(name, kind, ss):
    from d107_boss_export import mask

    t0 = time.time()
    mod, a, obj, col = model(name)
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    groups = only(obj, a.face_groups, mod.MAPS[kind])
    me = obj.data
    order, spread = list(dict.fromkeys(groups)), {}
    for f, g in zip(me.polygons, groups):
        spread.update(dict.fromkeys(f.vertices, order.index(g) * STEP))
    for i, dx in spread.items():
        me.vertices[i].co.x += dx
    keys, index = list(a.colors), [p.material_index for p in me.polygons]
    out = os.path.join(ROOT, "assets", "textures", "art", mod.NAME)
    os.makedirs(out, exist_ok=True)
    prefix = f"{mod.NAME}_{kind}"
    boost = {k: mod.FLAT_UV for k, (_, rings) in a.colors.items() if not rings}
    art = SimpleNamespace(colors=a.colors, materials=a.materials, uv_boost={**boost, **mod.UV_BOOST}, finish=a.finish, face_groups=groups, name=prefix)
    mod.cycles(bpy.context.scene)  # видеокарта: на процессоре тени в стыках считались бы минутами
    uv = S.bake(obj, art, out, prefix, ss=ss, pack_margin=0.002, align=True, project_angle=66, device="GPU")
    flat = os.path.join(out, "art_roughness.png")
    if os.path.exists(flat):
        os.remove(flat)
    me.calc_loop_triangles()
    glow = {i: mod.GLOW_LEVEL.get(keys[m], 1.0) for i, m in enumerate(index) if keys[m] in mod.GLOW}
    if glow:
        S._save_png(os.path.join(out, f"{prefix}_glow.png"), np.repeat(mask(obj, glow, S.TEX)[..., None], 3, 2).astype(np.float32))
    for i, dx in spread.items():
        me.vertices[i].co.x -= dx
    layer = me.attributes.new("part", "INT", "FACE")
    layer.data.foreach_set("value", [order.index(g) for g in groups])
    for k in ("rest", "rest_n", "fur_uv"):
        if k in me.attributes:
            me.attributes.remove(me.attributes[k])
    obj.name = me.name = prefix
    me["parts"] = json.dumps(order)
    me["uv"] = json.dumps({k: round(v, 3) for k, v in uv.items()})
    me["tris_all"] = tris
    bpy.data.libraries.write(os.path.join(TMP, f"{prefix}.blend"), {obj}, fake_user=True)
    print("BOSS2_BAKE_OK", prefix, uv, "граней", len(me.polygons), f"{time.time() - t0:.0f} с")


def colour(o, img, size):
    """Средний цвет части по карте — заготовка до импорта мешей."""
    me = o.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    total, weight = np.zeros(3), 0.0
    for t in me.loop_triangles:
        u = np.mean([uv[i].uv[:] for i in t.loops], axis=0)
        total += img[min(int(u[1] * size), size - 1), min(int(u[0] * size), size - 1), :3] * t.area
        weight += t.area
    return "".join(f"{int(round(c * 255)):02X}" for c in total / weight)


def hull(points):
    """Выпуклая оболочка части: по ней генератор поз ищет нижнюю точку."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    got = bmesh.ops.convex_hull(bm, input=bm.verts)
    inner = {v for v in got["geom_interior"] if isinstance(v, bmesh.types.BMVert)}
    out = [[round(c, 3) for c in v.co] for v in bm.verts if v not in inner and v.link_faces]
    bm.free()
    return out


def join(name):
    argv, sys.argv = sys.argv, ["blender"]
    mod = importlib.import_module(name)
    sys.argv = argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Export")
    bpy.context.scene.collection.children.link(col)
    rows, objs, uvs, tris = {}, {}, {}, 0
    for kind in mod.MAPS:
        prefix = f"{mod.NAME}_{kind}"
        with bpy.data.libraries.load(os.path.join(TMP, f"{prefix}.blend")) as (_, dst):
            dst.objects = [prefix]
        obj = dst.objects[0]
        col.objects.link(obj)
        me = obj.data
        order, uvs[kind] = json.loads(me["parts"]), json.loads(me["uv"])
        groups = [order[v.value] for v in me.attributes["part"].data]
        me.attributes.remove(me.attributes["part"])
        picture = bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "art", mod.NAME, f"{prefix}_color.png"))
        picture.colorspace_settings.name = "Non-Color"
        size = picture.size[0]
        px = np.empty(size * size * 4, np.float32)
        picture.pixels.foreach_get(px)
        px = px.reshape(size, size, 4)
        obj.name = mod.NAME + kind
        for g, o in S.split_groups(obj, SimpleNamespace(face_groups=groups), {g: mod.V(*mod.RIG[g][1]) for g in order}, col).items():
            o.data.transform(Matrix.Scale(mod.SIZE, 4))
            o.location = o.location * mod.SIZE
            co = np.array([AX @ v.co for v in o.data.vertices])
            lo, hi = co.min(0), co.max(0)
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
            objs[g] = o
            rows[g] = {"parent": mod.RIG[g][0], "pivot": [round(c, 4) for c in AX @ o.location], "center": [round(float(c), 4) for c in (lo + hi) / 2],
                       "size": [round(float(c), 4) for c in hi - lo], "map": kind, "color": colour(o, px, size),
                       "tris": sum(len(p.vertices) - 2 for p in o.data.polygons), "hull": hull(co)}
    order = list(mod.RIG)
    S.export_fbx([objs[n] for n in order], os.path.join(ROOT, "assets", "models", f"{mod.NAME}.fbx"))
    with open(os.path.join(ROOT, "assets", "models", f"{mod.NAME}.rig.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"name": mod.NAME, "size": mod.SIZE, "order": order, "tris": tris, "uv": uvs, "parts": {n: rows[n] for n in order}}, f, ensure_ascii=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, f"{mod.NAME}.blend"))
    print("BOSS2_JOIN_OK", mod.NAME, "треугольников", tris, "частей", len(order), uvs)


TMP = os.environ.get("BOSS2_TMP") or os.path.join(ROOT, "assets", "concepts", "bosses2")  # промежуточные .blend, не в git

if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True)
    if ARGV[1] == "bake":
        bake(ARGV[0], ARGV[2], int(ARGV[3]) if len(ARGV) > 3 else 3)
    else:
        join(ARGV[0])
