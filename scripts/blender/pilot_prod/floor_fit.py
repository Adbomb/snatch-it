"""Помещается ли монстр D78 на свой этаж-витрину башни (просьба владельца 2026-12-01: «без пересечений»).

Этаж: assets/models/floors/<ID>Floor.fbx — интерьер (объекты *_I_*, оси этажа = оси Roblox: x, y вверх, z) и
подставка темы (box(...) в shell у src/shared/Floors/<ID>.luau). Экспонат: assets/models/monsters/pilot/<ID>.fbx в
покое, поставленный как в игре: точка at темы, поворот yaw, масштаб показа scale (exhibit = {...} темы), низ живого
существа (Lift) — на верх подставки, середина (Center по x, z) — в at (ItemFactory.buildCreature: лицо −Z предмета,
TowerBuilder.placeExhibit, TowerController.attachExhibit). Проверки: пересечение треугольников экспоната и интерьера
(BVH), вершины экспоната внутри подставки ниже её верха, наименьший зазор до интерьера (на анимацию покоя нужен
запас — замер выхода деталей в покое × scale). Пишет assets/concepts/monsters/pilot/floor_fit.json и печатает итог. Ничего не меняет в игре.
Запуск: blender --background --factory-startup --python scripts/blender/pilot_prod/floor_fit.py -- <repo> [ID=scale ...]
(ID=scale — другой масштаб показа, ID@x,y,z — другая точка at, вместо записанных в теме).
"""

import json
import math
import os
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = ARGS[0] if ARGS else os.getcwd()
OVERRIDE = dict(a.split("=") for a in ARGS[1:] if "=" in a)
AT = {a.split("@")[0]: [float(c) for c in a.split("@")[1].split(",")] for a in ARGS[1:] if "@" in a}
IDS = ["DevourerVending", "CanteenCamel", "CanScorpion"]
PILOT = os.path.join(REPO, "assets", "models", "monsters", "pilot")
# запас на анимацию покоя, стада на 1 масштаба: наибольший выход деталей за коробку существа за цикл покоя (замер в
# Studio 2026-12-01 на постаменте: Автомат 0.18, Верблюжонок 0.09, Скорпион 0.11)
MARGIN = {"DevourerVending": 0.18, "CanteenCamel": 0.09, "CanScorpion": 0.11}
# вниз (к опоре) — отдельно: наибольший уход деталей ниже низа коробки в покое (тот же замер: 0.053, 0.001, 0.005)
DOWN = {"DevourerVending": 0.053, "CanteenCamel": 0.001, "CanScorpion": 0.005}
CONTACT = 0.05  # стоять на опоре: низ детали может уйти в неё не глубже
ABOVE = 0.3  # зазор до интерьера считается у вершин выше верха опоры на столько (ниже — стопы на опоре)


def to_roblox(v):
    """Blender (после импорта FBX: вверх +Z, вперёд −Y) → оси Roblox (x, y вверх, z)."""
    return Vector((v.x, v.z, -v.y))


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def world_tris(objs, transform=None, axes=None):
    verts, polys, owner = [], [], []
    for o in objs:
        o.data.calc_loop_triangles()
        base = len(verts)
        for v in o.data.vertices:
            p = (axes or to_roblox)(o.matrix_world @ v.co)
            verts.append(transform(p) if transform else p)
        for t in o.data.loop_triangles:
            polys.append([base + i for i in t.vertices])
            owner.append(o.name)
    return verts, polys, owner


def theme(item_id):
    text = open(os.path.join(REPO, "src", "shared", "Floors", f"{item_id}.luau"), encoding="utf-8").read()
    m = re.search(r"exhibit = \{ at = Vector3\.new\(([^)]*)\), yaw = ([-\d.]+), scale = ([-\d.]+) \}", text)
    at = Vector([float(c) for c in m.group(1).split(",")])
    boxes = [[float(c) for c in b.split(",")[:6]] for b in re.findall(r"box\(([^\"]*),\s*\"\w+\"\)", text)]
    return at, float(m.group(2)), float(m.group(3)), boxes


def rig_frame(item_id):
    """Center (x, z) и Lift живого существа — как creature_rigs_to_luau.pilot_entry (по деталям модели в покое)."""
    rig = json.load(open(os.path.join(PILOT, f"{item_id}.rig.json"), encoding="utf-8"))
    lo, hi = [1e9] * 3, [-1e9] * 3
    for name, r in rig["parts"].items():
        if name == "Root":
            continue
        for i in range(3):
            c = r["pivot"][i] + r["center"][i]
            lo[i] = min(lo[i], c - r["size"][i] / 2)
            hi[i] = max(hi[i], c + r["size"][i] / 2)
    return Vector(((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)), Vector([hi[i] - lo[i] for i in range(3)])


def check(item_id):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    at, yaw, scale, boxes = theme(item_id)
    if item_id in OVERRIDE:
        scale = float(OVERRIDE[item_id])
    if item_id in AT:
        at = Vector(AT[item_id])
    every = import_fbx(os.path.join(REPO, "assets", "models", "floors", f"{item_id}Floor.fbx"))
    floor = [o for o in every if "_I_" in o.name]
    # оси FBX этажа (свой экспорт): знаки x и z подбираются по серединам всех деталей из <ID>Floor.json
    meta = json.load(open(os.path.join(REPO, "assets", "models", "floors", f"{item_id}Floor.json"), encoding="utf-8"))
    best = None
    for sx in (1, -1):
        for sz in (1, -1):
            def conv(v, sx=sx, sz=sz):
                return Vector((sx * v.x, v.z, -sz * v.y))
            err = 0.0
            for o in every:
                if o.name in meta:
                    c = sum((conv(o.matrix_world @ Vector(k)) for k in o.bound_box), Vector()) / 8
                    err = max(err, (c - Vector(meta[o.name]["center"])).length)
            print(f"[fit] {item_id}: оси этажа x×{sx}, z×{sz} — расхождение {err:.3f}")
            if best is None or err < best[0]:
                best = (err, conv, sx, sz)
    if best[0] > 0.05:
        raise SystemExit(f"{item_id}: оси этажа не подобрались ({best[0]:.3f})")
    floor_axes = best[1]
    fverts, fpolys, fowner = world_tris(floor, axes=floor_axes)
    base, size = rig_frame(item_id)
    # предмет: лицо −Z, в осях скелета лицо +Z → поворот на 180°, затем yaw темы; масштаб показа — от низа-середины
    a = math.radians(yaw + 180)
    ca, sa = math.cos(a), math.sin(a)

    def place(p):
        d = (p - base) * scale
        return at + Vector((ca * d.x + sa * d.z, d.y, -sa * d.x + ca * d.z))

    creature = import_fbx(os.path.join(PILOT, f"{item_id}.fbx"))
    # сверка осей существа: середина Body после импорта = rig.json
    rig = json.load(open(os.path.join(PILOT, f"{item_id}.rig.json"), encoding="utf-8"))
    body = next(o for o in creature if o.name.endswith("_Body"))
    bb = [to_roblox(body.matrix_world @ Vector(c)) for c in body.bound_box]
    got = sum(bb, Vector()) / 8
    want = Vector([rig["parts"]["Body"]["pivot"][i] + rig["parts"]["Body"]["center"][i] for i in range(3)])
    if (got - want).length > 0.02:
        raise SystemExit(f"{item_id}: оси существа не сходятся — Body {tuple(got)} ≠ {tuple(want)}")
    cverts, cpolys, cowner = world_tris(creature, place)
    ftree = BVHTree.FromPolygons(fverts, fpolys)
    ctree = BVHTree.FromPolygons(cverts, cpolys)
    pairs = ctree.overlap(ftree)
    lows = {}
    for k, poly in enumerate(cpolys):
        lows[cowner[k]] = min(lows.get(cowner[k], 1e9), min(cverts[v].y for v in poly))
    hits, contact = {}, {}
    for ci, fi in pairs:
        key = f"{cowner[ci].split('_', 2)[2]} ↔ {fowner[fi]}"
        # треугольник интерьера не выше низа детали + 0.1 — это опора под ней (копыто на срубе): касание
        bottom = max(fverts[v].y for v in fpolys[fi]) <= lows[cowner[ci]] + 0.1
        target = contact if bottom else hits
        target[key] = target.get(key, 0) + 1
    # заход в подставку: вершины ниже её верха больше чем на CONTACT внутри коробки
    sunk = 0
    for x0, x1, y0, y1, z0, z1 in boxes:
        for p in cverts:
            if x0 < p.x < x1 and z0 < p.z < z1 and y0 < p.y < y1 - CONTACT:
                sunk += 1
    # опора: у деталей, что касаются интерьера низом, — насколько их низ ушёл в него (луч сверху вниз)
    support = {}
    for key in list(contact) + list(hits):
        part = key.split(" ↔ ")[0]
        if part in support:
            continue
        idx = {v for k, poly in enumerate(cpolys) if cowner[k].endswith("_" + part) for v in poly}
        pts = [cverts[v] for v in idx]
        low = min(p.y for p in pts)
        deepest = 0.0
        for p in pts:
            if p.y > low + ABOVE:
                continue
            hit = ftree.ray_cast(Vector((p.x, p.y + 3.0, p.z)), Vector((0, -1, 0)), 3.0)
            if hit[0] is not None:
                deepest = max(deepest, hit[0].y - p.y)
        support[part] = {"low": round(low, 3), "sunk": round(deepest, 3)}
    # зазор до интерьера — у вершин выше опоры (стопы на опоре его не определяют)
    # ближайшая точка интерьера на уровне опоры (не выше её верха + 0.1) — сама опора: запас только вниз (DOWN);
    # всё остальное (стены, балки, лампы, полки) — полный запас MARGIN
    near, where, near_at, near_obj = 1e9, "", Vector(), ""
    floor_gap, floor_part = 1e9, ""
    for i, p in enumerate(cverts):
        if p.y < at.y + ABOVE:
            continue
        loc, _n, idx, dist = ftree.find_nearest(p)
        if loc is None:
            continue
        part = next(cowner[k] for k, poly in enumerate(cpolys) if i in poly)
        if loc.y <= at.y + 0.1:
            if dist < floor_gap:
                floor_gap, floor_part = dist, part
        elif dist < near:
            near, where, near_at, near_obj = dist, part, loc, fowner[idx]
    lo = Vector([min(p[i] for p in cverts) for i in range(3)])
    hi = Vector([max(p[i] for p in cverts) for i in range(3)])
    need = MARGIN[item_id] * scale
    need_down = DOWN[item_id] * scale + CONTACT
    deep = {k: v for k, v in support.items() if v["sunk"] > CONTACT}
    ok = not hits and not deep and sunk == 0 and near >= need and floor_gap >= need_down
    result = {"at": [round(c, 3) for c in at], "scale": scale, "size_in_floor": [round(c, 2) for c in (hi - lo)], "top_y": round(hi.y, 2),
              "overlaps": hits, "contacts": contact, "sunk_vertices": sunk, "clearance": round(near, 3),
              "clearance_part": where.split("_", 2)[-1],
              "clearance_to": [near_obj, [round(c, 2) for c in near_at]],
              "floor_gap": round(floor_gap, 3), "floor_gap_part": floor_part.split("_", 2)[-1],
              "need_down": round(need_down, 2), "need": round(need, 2), "support": support, "ok": ok}
    print(f"[fit] {item_id}: масштаб {scale}, габарит {result['size_in_floor']}, верх y {result['top_y']}, "
          f"пересечений {sum(hits.values())} {hits if hits else ''}, касаний опоры {sum(contact.values())}, "
          f"в подставке вершин {sunk}, зазор "
          f"{near:.3f} ({result['clearance_part']} → {near_obj} у {tuple(round(c, 2) for c in near_at)}), нужно ≥ {need:.2f}; над опорой {floor_gap:.3f} "
          f"({floor_part.split('_', 2)[-1]}), нужно ≥ {need_down:.2f} → {'ок' if ok else 'НЕ ВЛЕЗАЕТ'}")
    for part, sup in support.items():
        print(f"[fit]   {part}: низ y {sup['low']}, ушёл в опору на {sup['sunk']}")
    return result


out = {i: check(i) for i in IDS}
path = os.path.join(REPO, "assets", "concepts", "monsters", "pilot", "floor_fit.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("FIT_DONE")
