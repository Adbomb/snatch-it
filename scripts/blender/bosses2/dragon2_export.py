"""Дракон (босс 10, D142 п. 14) → карты и части: локальное запекание красок, меши с точками вращения, данные скелета.

Копия dragon2_export.py (чужой файл правит другой чат) под Дракона: перепонка крыльев и огненные кристаллы светятся по рисунку, поэтому карта
свечения запекается, а не красится по граням. Общие функции only, colour, hull и join — из boss2_export.py. Рисунок красок лежит в узлах
dragon2_paint.after, модель берётся готовой из кэша tools/dragon2_cache.py. Рисунок закреплён за местом покоя (dragon2_poses.freeze), части на
время запекания разнесены: чужих теней в карте нет. В игру ничего не загружает.

Всё одной командой (Blender по очереди через tools/blend.sh, обычным Python):
    python dragon2_export.py <папка кадров> [model draft Head Body Wings Limbs join skin check pair sheet]   — без списка — всё подряд
Один шаг в Blender: bash tools/blend.sh dragon2_export.py <папка кадров> <шаг>
  model — собрать модель в кэш <папка кадров>/dragon_full.blend, напечатать площади частей и найти грани, видные только с изнанки (turn.json);
  draft — 36 частей без карт: Boss10Dragon2_draft.blend и .rig.json в BOSS2_TMP — считать движения, пока идёт запекание; выпуклые куски частей и доли
    вершин (за какие части держится кожа) — assets/models/Boss10Dragon2.solid.json: по ним считаются движения, показ и мягкие меши для игры;
  <карта> — запечь одну карту (и сразу lift); lift — краски светлее для игры, без Blender: DRAGON_LIFT или LIFT, из <BOSS2_TMP>/<имя>_<Карта>_raw.png; join — собрать 36 частей, FBX и rig.json; skin — тот же FBX с костями мягкой кожи (в игру идёт он); check — грани, острова, плотность; pair — кадры «до» и «после»;
  sheet — лист «до и после запекания» (Pillow, без Blender).
Окружение: BOSS2_TMP — папка промежуточных .blend; BAKE_SS — сглаживание (4); SAMPLES — проходы кадров pair (64).
Пишет assets/textures/art/Boss10Dragon2/Boss10Dragon2_<Карта>_{color,normal,glow}.png, assets/models/Boss10Dragon2.{fbx,rig.json},
<BOSS2_TMP>/Boss10Dragon2.blend — 36 объектов Boss10Dragon2<Карта>_<Часть> в игровом размере, материалы — из карт.
Зависит от: art_style.py, boss2_export.py, dragon2_flex.py, dragon2_poses.py, tools/dragon2_cache.py.
"""

import json
import math
import os
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TMP = os.environ.setdefault("BOSS2_TMP", "C:/Users/uzhgb/snatch-it-tools/bosses2")
NAME = "Boss10Dragon2"
MAPS = {"Head": ("Head", "Jaw", "BrowL", "BrowR", "LidL", "LidR", "Neck", "PadL", "PadR"),
        "Body": ("Torso", "Pelvis"),
        "Wings": ("WingArmL", "WingForeL", "Finger1L", "Finger2L", "WingArmR", "WingForeR", "Finger1R", "Finger2R", "Tail1", "Tail2", "Tail3", "Tail4", "Club"),
        "Limbs": ("ArmUpperL", "ArmLowerL", "HandL", "ArmUpperR", "ArmLowerR", "HandR", "LegUpperL", "LegLowerL", "FootL", "LegUpperR", "LegLowerR", "FootR")}
FLAT = ("dark",)  # краски без рисунка
FLAT_UV = 0.5  # им — половина масштаба развёртки
HIDDEN_UV = 0.45  # граням, которых в покое почти не видно, — такая доля масштаба
KEY_UV = {"eye": 1.6, "tooth": 1.15}  # краска → во сколько раз крупнее в карте
PART_UV = {"Head": 1.15, "Jaw": 1.15}  # часть → то же
CRISP = 0.7  # сила резкости готовой карты цвета
GLOW_TOP = 1.5  # белое в карте свечения — такая сила света в кадре (EMIT)
BURNS = ("eye", "fire", "ember", "seam")  # горят сами: своего цвета под чужим светом нет
LOOK = {"Roughness": 0.76, "Specular IOR Level": 0.08}  # среднее между чешуёй (0,8 / 0,06) и золотом (0,6 / 0,14) из dragon2_paint
LIFT = 1.2  # примерка в Studio (D142 п. 18): днём красный 0,91 → 0,93 и золото 0,83 → 0,87 от Blender, гроза 0,88 → 0,94; при 1,35 бледнеют щели между чешуёй
STEPS = ("model", "draft", *MAPS, "join", "skin", "check", "pair", "sheet")
VIEWS = (("34", "весь босс", 1650), ("Head@-30@330@0.03", "голова", 1270), ("Torso@-24@420@0.04", "грудь и наплечники", 1270), ("back34", "сзади", 1650))  # виды dragon2_poses.shoot, подпись, точек


def art(kind, what):
    return os.path.join(ROOT, "assets", "textures", "art", NAME, f"{NAME}_{kind}_{what}.png")


def raw(kind):
    """Цвет, как запёкся: в игру идёт карта после lift."""
    return os.path.join(TMP, f"{NAME}_{kind}_raw.png")


def lift(kind, power=None, to=None):
    """Краски светлее для игры: тёмные — почти в LIFT раз, белое на месте, оттенок и сочность те же; огонь и кристаллы не трогает.
    Из raw(карта) — в карту игры (или в файл to), сколько ни повторяй."""
    import numpy as np
    from PIL import Image

    power = power or float(os.environ.get("DRAGON_LIFT", LIFT))
    was = np.asarray(Image.open(raw(kind)).convert("RGB"), float) / 255
    fire = np.asarray(Image.open(art(kind, "glow")).convert("L"), float)[..., None] / 255
    top = np.maximum(was.max(2, keepdims=True), 1e-4)
    more = (1 - (1 - top) ** power) / top
    img = was * (1 + (more - 1) * (1 - np.clip(fire * 8, 0, 1)))
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(to or art(kind, "color"))
    print("DRAGON_LIFT", kind, power, f"медиана {np.median(was.max(2)) * 255:.0f} → {np.median(img.max(2)) * 255:.0f}")


def outside(out, steps):
    """Обычный Python: шаги по одному через общую очередь Blender."""
    os.makedirs(out, exist_ok=True)
    for step in steps:
        t = time.time()
        if step == "sheet":
            sheet(out)
        elif step == "lift":
            for kind in MAPS:
                lift(kind)
        else:
            env = {**os.environ, "BLEND_TIMEOUT": os.environ.get("BLEND_TIMEOUT", "840")}
            with open(os.path.join(out, f"{step}.log"), "w", encoding="utf-8") as log:
                code = subprocess.run(["C:/Program Files/Git/bin/bash.exe", os.path.join(HERE, "tools", "blend.sh").replace("\\", "/"), __file__.replace("\\", "/"), out, step],
                                      stdout=log, stderr=subprocess.STDOUT, env=env).returncode
            with open(log.name, encoding="utf-8", errors="replace") as log:
                lines = log.read().splitlines()
            print("\n".join(q for q in lines if q.startswith("DRAGON_")), flush=True)
            if code or not any(q.startswith("DRAGON_STEP_OK") for q in lines):
                sys.exit("\n".join([f"шаг {step} не прошёл, код {code}", *lines[-25:]]))
            if step in MAPS:
                lift(step)
        print(f"== {step}: {time.time() - t:.0f} с", flush=True)


# ── Blender ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def load(out):
    """Модель с красками в покое — из кэша; возвращает модуль поз, саму модель и коллекцию."""
    import bpy

    sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
    import dragon2_cache
    import dragon2_poses as Q

    dragon2_cache.use(Q, os.path.join(out, "dragon_full.blend"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Export")
    bpy.context.scene.collection.children.link(col)
    return Q, Q.Dragon(col), col


def around(Q, faces, place):
    """Обзор со всех сторон в шести позах: сколько лучей встретили каждую грань с лица и с изнанки. place(поза) — вершины."""
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    seen = {}
    for name in ("stand", "step", "swing", "slam", "roar", "sleep"):
        tree, count = BVHTree.FromPolygons(place(Q.lay(*Q.POSES[name]())), faces), np.zeros((len(faces), 2), int)
        for a in range(7, 360, 30):
            for up in (-0.25, 0.15, 0.7):  # снизу, как смотрит игрок, прямо и сверху
                d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), up)).normalized()
                x = d.cross((0, 0, 1)).normalized()
                y, eye = x.cross(d), Vector((0, 0, 5)) + d * 18
                for u in np.linspace(-9.5, 9.5, 180):
                    for w in np.linspace(-6.6, 9.4, 152):
                        hit = tree.ray_cast(eye + x * float(u) + y * float(w), -d)
                        if hit[0] is not None:
                            count[hit[2], int(hit[1].dot(d) < -1e-4)] += 1
        seen[name] = count
    return seen


def model(out):
    """Собрать кэш, показать площади частей (по ним делятся карты) и найти грани, видные только с изнанки: их развернёт bake."""
    Q, boss, _ = load(out)
    area, tris, me = {}, {}, boss.obj.data
    for f, g in zip(me.polygons, boss.art.face_groups):
        area[g] = area.get(g, 0) + f.area
        tris[g] = tris.get(g, 0) + len(f.vertices) - 2
    for kind, parts in MAPS.items():
        print("DRAGON_AREA", kind, round(sum(area[p] for p in parts), 1), {p: (round(area[p], 2), tris[p]) for p in parts})
    print("DRAGON_TRIS", sum(tris.values()), "частей", len(tris))

    def place(j):
        boss.put(j)
        return [v.co.copy() for v in me.vertices]

    count = sum(around(Q, [tuple(f.vertices) for f in me.polygons], place).values())
    turn = [i for i, (face, back) in enumerate(count.tolist()) if back > 4 and not face]
    keys = list(boss.art.colors)
    print("DRAGON_TURN", len(turn), [(boss.art.face_groups[i], keys[me.polygons[i].material_index], int(count[i, 1])) for i in turn])
    with open(os.path.join(out, "turn.json"), "w", encoding="utf-8") as f:
        json.dump({"faces": len(me.polygons), "turn": turn}, f)


def draft(out):
    """Части без карт: точки вращения, оболочки и плоские цвета — для движений и черновых кадров."""
    import bpy
    import numpy as np
    from mathutils import Matrix

    Q, boss, col = load(out)
    import boss2_export as X
    from types import SimpleNamespace

    S, F, obj, rows, tris, mats, solid = Q.S, Q.F, boss.obj, {}, 0, [], {}
    keys = list(boss.art.colors)
    obj.name = NAME + "Draft"
    glow, held = Q.GLOW, boss.skin()  # доли — пока модель цела: деление на части её уберёт
    faces = {}
    for f, g in zip(obj.data.polygons, boss.art.face_groups):
        faces.setdefault(g, []).append(tuple(f.vertices))
    for i, (key, code) in enumerate(boss.art.colors.items()):
        m = bpy.data.materials.new("d_" + key)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        color = (*S.lin(code[0]), 1)
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = color, 0.8
        if key in glow:
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = color, 0.8
        mats.append(m)
    for g, o in S.split_groups(obj, SimpleNamespace(face_groups=list(boss.art.face_groups)), {g: F.V(*F.RIG[g][1]) for g in F.RIG}, col).items():
        index = [p.material_index for p in o.data.polygons]
        o.data.materials.clear()
        for m in mats:
            o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", index)
        o.data.transform(Matrix.Scale(F.SIZE, 4))
        o.location = o.location * F.SIZE
        co = np.array([X.AX @ v.co for v in o.data.vertices])
        lo, hi = co.min(0), co.max(0)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        pivot = np.array(X.AX @ o.location)
        mine = [None] * len(co)  # вершина куска → её номер в целой модели: по граням, порядок граней тот же
        for p, q in zip(o.data.polygons, faces[g], strict=True):
            for n in p.vertices:
                mine[n] = min(q, key=lambda i: float(np.linalg.norm(np.array(Q.AX.transposed() @ boss.rest[i]) * F.SIZE - co[n] - pivot)))
                assert np.linalg.norm(np.array(Q.AX.transposed() @ boss.rest[mine[n]]) * F.SIZE - co[n] - pivot) < 0.01, (g, n)
        lumps = {i: n for n, (_, q) in enumerate(boss.lumps[g]) for i in q}
        solid[g] = {"v": [[round(float(c), 3) for c in p] for p in co], "tris": [[p.vertices[0], p.vertices[i], p.vertices[i + 1]] for p in o.data.polygons for i in range(1, len(p.vertices) - 1)],
                    "pieces": [[key, [n for n, i in enumerate(mine) if lumps[i] == k]] for k, (key, _) in enumerate(boss.lumps[g])], "hold": [held[i] for i in mine]}
        rows[g] = {"parent": F.RIG[g][0], "pivot": [round(c, 4) for c in X.AX @ o.location], "center": [round(float(c), 4) for c in (lo + hi) / 2], "size": [round(float(c), 4) for c in hi - lo], "hull": X.hull(co)}
    with open(os.path.join(TMP, NAME + "_draft.rig.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"name": NAME, "size": F.SIZE, "order": list(F.RIG), "tris": tris, "parts": {n: rows[n] for n in F.RIG}}, f)
    with open(os.path.join(ROOT, "assets", "models", NAME + ".solid.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"name": NAME, "size": F.SIZE, "parts": solid}, f, separators=(",", ":"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, NAME + "_draft.blend"))
    print("DRAGON_DRAFT частей", len(rows), "треугольников", tris)


def openness(tree, me, rays=24):
    """Насколько грань открыта взгляду в покое: доля лучей от неё, которые никуда не упёрлись (0 — спрятана)."""
    import numpy as np
    from mathutils import Vector

    k = np.arange(rays) + 0.5  # направления ровно по полусфере, гуще вдоль нормали
    z, turn = np.sqrt(1 - k / rays), k * 2.39996
    fan = [(float(c), float(q), float(h)) for c, q, h in zip(np.sqrt(k / rays) * np.cos(turn), np.sqrt(k / rays) * np.sin(turn), z)]
    out = np.zeros(len(me.polygons))
    for f in me.polygons:
        n = f.normal
        u = n.orthogonal().normalized()
        v = n.cross(u)
        spots = [f.center, *(f.center.lerp(me.vertices[i].co, 0.6) for i in f.vertices)]
        free = 0
        for p in spots:
            for x, y, h in fan:
                free += tree.ray_cast(p + n * 0.004, Vector(u * x + v * y + n * h))[0] is None
        out[f.index] = free / (rays * len(spots))
    return out


def raster(tri, w, h, pad):
    """Точки, которые занимает остров (треугольники в точках карты), с полем pad вокруг."""
    import numpy as np

    full = np.zeros((h, w), bool)
    for p in tri:
        x0, y0 = np.maximum(np.floor(p.min(0) - pad).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0) + pad).astype(int) + 1, (w, h))
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        turn = 1 if np.cross(p[1] - p[0], p[2] - p[0]) >= 0 else -1
        near = np.full(gx.shape, True)
        for i in range(3):
            q, d = p[i], p[(i + 1) % 3] - p[i]
            near &= turn * (d[0] * (gy - q[1]) - d[1] * (gx - q[0])) >= -pad * (np.hypot(*d) + 1e-9)
        full[y0:y1, x0:x1] |= near
    return full


def pack(tris, scale, size, pad=1.1):
    """Упаковка островов по маскам: крупные — в любую дыру, где поместится их контур (свёртка на половинной сетке), мелкие —
    прямоугольниками в оставшиеся щели. Стандартная упаковка Blender для тысяч островов оставляет пустой половину карты.
    tris — треугольники островов в стадах; возвращает сдвиги и повороты на 90° или None, если не влезло."""
    import numpy as np

    half, occ, place = size // 2, np.zeros((size, size), bool), {}
    todo = []
    for i, t in enumerate(tris):
        t = (t - t.reshape(-1, 2).min(0)) * scale + pad
        w, h = np.ceil(t.reshape(-1, 2).max(0) + pad).astype(int)
        todo.append((max(w, h), i, t, int(w), int(h)))
    big = sorted((q for q in todo if q[0] > 22), key=lambda q: -q[3] * q[4])
    small = sorted((q for q in todo if q[0] <= 22), key=lambda q: (-min(q[3:]), -max(q[3:])))

    def turned(t, h):  # на 90°: (x, y) → (h − y, x)
        return np.stack((h - t[..., 1], t[..., 0]), -1)

    for _, i, t, w, h in big:
        best = None
        sky = np.fft.rfft2(occ.reshape(half, 2, half, 2).any((1, 3)).astype(np.float32))
        for spin in (False, True):
            q, a, b = (turned(t, h), h, w) if spin else (t, w, h)
            a, b = a + a % 2, b + b % 2
            if a > size or b > size:
                continue
            m = raster(q, a, b, pad)
            cell = np.zeros((half, half), np.float32)
            cell[: b // 2, : a // 2] = m.reshape(b // 2, 2, a // 2, 2).any((1, 3))
            free = np.fft.irfft2(sky * np.conj(np.fft.rfft2(cell)), s=(half, half))[: half - b // 2 + 1, : half - a // 2 + 1] < 0.5
            k = int(np.argmax(free))
            if not free.flat[k]:
                continue
            y, x = divmod(k, free.shape[1])
            if best is None or (y + b // 2, x) < best[0]:
                best = ((y + b // 2, x), x * 2, y * 2, spin, m)
        if best is None:
            return None
        _, x, y, spin, m = best
        occ[y : y + m.shape[0], x : x + m.shape[1]] |= m
        place[i] = (x, y, spin, h)
    k = 0
    while k < len(small):
        a, b = max(small[k][3:]), min(small[k][3:])
        total = np.zeros((size + 1, size + 1), np.int32)
        total[1:, 1:] = occ.cumsum(0, dtype=np.int32).cumsum(1)
        free = (total[b:, a:] - total[:-b, a:] - total[b:, :-a] + total[:-b, :-a]) == 0
        at = 0
        while k < len(small) and (max(small[k][3:]), min(small[k][3:])) == (a, b):
            at += int(np.argmax(free.ravel()[at:]))
            if not free.flat[at]:
                return None
            y, x = divmod(at, free.shape[1])
            occ[y : y + b, x : x + a] = True
            free[max(y - b + 1, 0) : y + b, max(x - a + 1, 0) : x + a] = False
            _, i, _, w, h = small[k]
            place[i] = (x, y, h > w, h)
            k += 1
    return place, float(occ.mean())


def unwrap(S, obj, weight, size):
    """Развёртка: острова по 66°, прямые края вдоль точек карты, масштаб острова — по weight его граней, плотная упаковка."""
    import bpy
    import numpy as np

    S._select_only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    S._align_islands(obj)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = obj.data
    me.calc_loop_triangles()
    layer = me.uv_layers.active.data
    uv = np.empty(len(layer) * 2)
    layer.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    up = list(range(len(me.polygons)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    seen = {}
    for f in me.polygons:
        for i in f.loop_indices:
            key = (me.loops[i].vertex_index, round(uv[i, 0], 5), round(uv[i, 1], 5))
            up[root(f.index)] = root(seen.setdefault(key, f.index))
    names = {r: k for k, r in enumerate(dict.fromkeys(root(i) for i in range(len(up))))}
    isle = np.array([names[root(i)] for i in range(len(up))])
    area = np.array([f.area for f in me.polygons])
    rows, of = [[] for _ in names], [[] for _ in names]
    flat = 0.0
    for t in me.loop_triangles:
        k = isle[t.polygon_index]
        rows[k].append(uv[list(t.loops)])
        flat += abs(np.cross(rows[k][-1][1] - rows[k][-1][0], rows[k][-1][2] - rows[k][-1][0])) / 2
    for f in me.polygons:
        of[isle[f.index]] += list(f.loop_indices)
    unit = math.sqrt(area.sum() / flat)  # стадов в единице развёртки
    k = np.array([np.average(weight[isle == i], weights=np.maximum(area[isle == i], 1e-9)) for i in range(len(names))]) * unit
    tris = [np.array(r) * q for r, q in zip(rows, k)]
    flat = sum(np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum() / 2 for t in tris)
    around = sum(2 * np.ptp(t.reshape(-1, 2), axis=0).sum() for t in tris)
    fill = 0.93  # с какой доли карты начать: площадь островов с полями
    scale = (-around * 1.1 + math.sqrt((around * 1.1) ** 2 + 4 * flat * fill * size * size)) / (2 * flat)
    tries = 1
    while (got := pack(tris, scale, size)) is None:
        scale *= 0.97
        tries += 1
    for i, (x, y, spin, h) in got[0].items():
        low = tris[i].reshape(-1, 2).min(0)
        p = (uv[of[i]] * k[i] - low) * scale + 1.1
        if spin:
            p = np.stack((h - p[:, 1], p[:, 0]), 1)
        uv[of[i]] = (p + (x, y)) / size
    layer.foreach_set("uv", uv.ravel())
    me.update()
    return {"islands": len(names), "tries": tries, "packed": round(got[1], 3), "texels_per_stud": round(float(scale), 1)}


def crisp(img, power):
    """Чуть резче: сжатие карты и растяжка в кадре смягчают тонкие сколы и царапины. Соседи — в одной точке, поле вокруг острова не шире."""
    import numpy as np

    near = np.stack([np.roll(img, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    lo, hi = near.min(0) - 0.02, near.max(0) + 0.02  # без светлых и тёмных ореолов
    return np.clip(np.clip(img + (img - near.mean(0)) * power, lo, hi), 0, 1)


def burn(S, obj, mats, keys, kind, ss):
    """Запечь цвет (эмиссия), свет (она же с силой краски) или нормали с запасом ss и сжать до размера карты — как в art_style.bake."""
    import bpy
    import numpy as np
    from dragon2_paint import EMIT, GLOW

    sc, size = bpy.context.scene, S.TEX * ss
    sc.render.bake.margin = 8 * ss
    img = bpy.data.images.new(f"bake_{kind}", size, size, alpha=False, float_buffer=True)
    for m, key in zip(mats, keys):
        nodes, links = m.node_tree.nodes, m.node_tree.links
        nodes["BakeTarget"].image = img
        nodes.active = nodes["BakeTarget"]
        b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        own, light = b.inputs["Base Color"], b.inputs["Emission Color"]
        b.inputs["Emission Strength"].default_value = {"color": 1.0, "normal": 0.0, "glow": min(1.0, EMIT[key] / GLOW_TOP) if key in GLOW else 0.0}[kind]
        if kind == "color" and key not in BURNS and own.links and light.links and own.links[0].from_socket != light.links[0].from_socket:
            links.new(own.links[0].from_socket, light)  # цвет — без рисунка света: карта света запечена раньше
    sc.cycles.samples = {"color": 16, "glow": 16, "normal": 8}[kind]
    if kind == "normal":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
    else:
        bpy.ops.object.bake(type="EMIT")
    px = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return S._downsample(px.reshape(size, size, 4)[::-1, :, :3], ss, unit=kind == "normal")


def look(kind):
    """Готовый материал карты: цвет и нормали; светится по карте glow, своего цвета под чужим светом у горящего нет — как в красках."""
    import bpy

    m = bpy.data.materials.new(f"{NAME}_{kind}")
    m.use_nodes = True
    m.use_backface_culling = True  # как в Roblox: вывернутая грань видна дырой
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for name, q in LOOK.items():
        b.inputs[name].default_value = q
    pic = {}
    for what in ("color", "normal", "glow"):
        pic[what] = nt.nodes.new("ShaderNodeTexImage")
        pic[what].name = what
        pic[what].image = bpy.data.images.load(art(kind, what))
        pic[what].image.colorspace_settings.name = "sRGB" if what == "color" else "Non-Color"

    def math_(op, x, y):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp, n.inputs[1].default_value = op, op == "SUBTRACT", y
        nt.links.new(x, n.inputs[1 if op == "SUBTRACT" else 0])
        if op == "SUBTRACT":
            n.inputs[0].default_value = y
        return n.outputs[0]

    own = nt.nodes.new("ShaderNodeVectorMath")
    own.operation = "SCALE"
    nt.links.new(pic["color"].outputs[0], own.inputs[0])
    nt.links.new(math_("SUBTRACT", math_("MULTIPLY", pic["glow"].outputs[0], 5.0), 4.5), own.inputs["Scale"])  # перепонка (до 0,67) цвет сохраняет, огонь — нет
    nt.links.new(own.outputs[0], b.inputs["Base Color"])
    nt.links.new(pic["color"].outputs[0], b.inputs["Emission Color"])
    nt.links.new(math_("MULTIPLY", pic["glow"].outputs[0], GLOW_TOP), b.inputs["Emission Strength"])
    bump = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(pic["normal"].outputs[0], bump.inputs["Color"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def slack(boss):
    """Где кожа в движении открывается, 0…1 на грань, по самой открытой вершине: держится за чужую часть (у рук и ног — за любую, у туловища и таза — только за руку или
    ногу) либо это бок и таз, которые в покое закрывает рука или нога (ближе 1,2 стада); ещё низ челюсти и плиты таза."""
    from mathutils.bvhtree import BVHTree

    limb, of, me = ("Arm", "Hand", "Leg", "Foot", "Pad"), {}, boss.obj.data
    for g, ids in boss.of.items():
        of.update(dict.fromkeys(ids, g))
    cover = BVHTree.FromPolygons(boss.rest, [tuple(f.vertices) for f, g in zip(me.polygons, boss.art.face_groups) if g.startswith(limb)])
    out = []
    for i, row in enumerate(boss.skin()):
        far = 9.0 if of[i].startswith(limb) else cover.find_nearest(boss.rest[i])[3] * 4  # стады
        share = sum(a for b, a in row if b != of[i] and (of[i].startswith(limb) or b.startswith(limb)))
        out.append(min(max((share - 0.03) / 0.1, (2.4 - far) / 1.2, 1.0 * (of[i] == "Pelvis"), 0), 1))
    low = [g == "Jaw" and f.normal.z < -0.3 for f, g in zip(me.polygons, boss.art.face_groups)]  # низ челюсти в покое закрывает шея
    return [max(1.0 * k, *(out[i] for i in f.vertices)) for f, k in zip(me.polygons, low)]


def bake(out, kind, ss):
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree

    t0 = time.time()
    Q, boss, _ = load(out)
    import boss2_export as X

    S, obj = Q.S, boss.obj
    with open(os.path.join(out, "turn.json"), encoding="utf-8") as f:
        turn = json.load(f)
    assert turn["faces"] == len(obj.data.polygons), "модель изменилась: сначала шаг model"
    loose = obj.data.attributes.new("loose", "FLOAT", "FACE")  # места у плеч, локтей, кистей, бёдер, колен и стоп: на сгибе открываются
    loose.data.foreach_set("value", slack(boss))
    for i in turn["turn"]:  # подкладка, видная в щель только с изнанки: в игре там была бы дырка
        obj.data.polygons[i].flip()
        q = obj.data.attributes["rest_n"].data[i]
        q.vector = -q.vector
    verts = [v.co.copy() for v in obj.data.vertices]
    ground = [(-30, -30, -0.01), (30, -30, -0.01), (30, 30, -0.01), (-30, 30, -0.01)]
    n = len(verts)
    tree = BVHTree.FromPolygons([*verts, *ground], [*(tuple(f.vertices) for f in obj.data.polygons), (n, n + 1, n + 2, n + 3)])
    groups = X.only(obj, boss.art.face_groups, MAPS[kind])
    me = obj.data
    keys, index = list(boss.art.colors), [p.material_index for p in me.polygons]
    seen = np.clip((openness(tree, me) - 0.02) / 0.2, 0, 1)
    weight = HIDDEN_UV + (1 - HIDDEN_UV) * seen
    for i, (m, g) in enumerate(zip(index, groups)):
        weight[i] *= (FLAT_UV if keys[m] in FLAT else KEY_UV.get(keys[m], 1.0)) * PART_UV.get(g, 1.0)
    order, spread = list(dict.fromkeys(groups)), {}
    for f, g in zip(me.polygons, groups):
        spread.update(dict.fromkeys(f.vertices, order.index(g) * X.STEP))
    for i, dx in spread.items():
        me.vertices[i].co.x += dx
    t1 = time.time()
    uv = unwrap(S, obj, weight, S.TEX)
    print("DRAGON_UNWRAP", kind, uv, f"{time.time() - t1:.0f} с", flush=True)
    t2 = time.time()
    Q.cycles(bpy.context.scene)
    os.makedirs(os.path.dirname(art(kind, "color")), exist_ok=True)
    light, color, normal = (burn(S, obj, list(me.materials), keys, what, ss) for what in ("glow", "color", "normal"))
    S._save_png(raw(kind), crisp(S.to_srgb(color), CRISP))  # в карту игры — lift
    S._save_png(art(kind, "normal"), normal)
    t3 = time.time()
    lum = np.array([0.2126, 0.7152, 0.0722])
    glow = np.clip((light @ lum) / np.maximum(color @ lum, 0.02), 0, 1)
    S._save_png(art(kind, "glow"), np.repeat(glow[..., None], 3, 2).astype(np.float32))
    for i, dx in spread.items():
        me.vertices[i].co.x -= dx
    for name in [q.name for q in me.attributes if q.data_type in ("FLOAT_VECTOR", "FLOAT") and q.name != "position"]:  # метки красок
        me.attributes.remove(me.attributes[name])
    me.attributes.new("part", "INT", "FACE").data.foreach_set("value", [order.index(g) for g in groups])
    me.materials.clear()
    me.materials.append(look(kind))
    for p in me.polygons:
        p.material_index = 0
    prefix = obj.name = me.name = f"{NAME}_{kind}"
    for key in list(obj.keys()):
        del obj[key]
    me["parts"], me["uv"] = json.dumps(order), json.dumps(uv)
    bpy.data.libraries.write(os.path.join(TMP, f"{prefix}.blend"), {obj}, fake_user=True)
    print("DRAGON_BAKE", kind, "граней", len(me.polygons), "светится точек", round(float((glow > 0.05).mean()), 3), f"запекание {t3 - t2:.0f} с, всего {time.time() - t0:.0f} с")


def join():
    """Части из всех карт — boss2_export.join: этот модуль даёт ему NAME, MAPS, RIG, V и SIZE."""
    sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
    import boss_parts2  # noqa: F401
    import z4_stump_boss  # noqa: F401
    import boss2_export as X
    import dragon2_flex as F

    me = sys.modules["dragon2_export"] = sys.modules[__name__]
    me.RIG, me.V, me.SIZE = F.RIG, F.V, F.SIZE
    X.TMP = TMP
    X.join("dragon2_export")


def skin():
    """FBX для игры: части, у которых вершины держатся и за соседей, — с костями (по одной на сустав, имя — сустав + Bone, все смотрят вдоль +Y),
    остальные — жёсткие меши. Проверка: FBX читается обратно, кости ставятся в случайную позу, кожа сходится с solid.json."""
    import bpy
    import numpy as np
    from mathutils import Euler, Matrix, Vector

    sys.path.insert(0, HERE)
    from dragon2_hold import shares

    with open(os.path.join(ROOT, "assets", "models", f"{NAME}.rig.json"), encoding="utf-8") as f:
        rig = json.load(f)
    with open(os.path.join(ROOT, "assets", "models", f"{NAME}.solid.json"), encoding="utf-8") as f:
        solid = json.load(f)["parts"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, f"{NAME}.blend"))
    objs = {n: bpy.data.objects[f"{NAME}{p['map']}_{n}"] for n, p in rig["parts"].items()}
    flip = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Roblox → Blender
    rows = {n: shares(o.data, np.array([flip.transposed() @ v.co for v in o.data.vertices]), solid[n]) for n, o in objs.items()}
    arm = bpy.data.objects.new(NAME + "Bones", bpy.data.armatures.new(NAME + "Bones"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n in rig["order"]:
        b = arm.data.edit_bones.new(n + "Bone")
        b.head = objs[n].location
        b.tail = b.head + Vector((0, 2, 0))
        up = rig["parts"][n]["parent"]
        b.parent = arm.data.edit_bones[up + "Bone"] if up else None
    bpy.ops.object.mode_set(mode="OBJECT")
    soft = [n for n in rig["order"] if any(q != [[n, 1.0]] and [b for b, _ in q] != [n] for q in rows[n])]
    for n in soft:
        o = objs[n]
        o.vertex_groups.clear()
        made = {b: o.vertex_groups.new(name=b + "Bone") for b in dict.fromkeys(b for q in rows[n] for b, _ in q)}
        for i, q in enumerate(rows[n]):
            whole = sum(a for _, a in q)
            for b, a in q:
                made[b].add([i], a / whole, "REPLACE")
        o.parent = arm
        o.modifiers.new("Bones", "ARMATURE").object = arm
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, *objs.values()):
        o.select_set(True)
    path = os.path.join(ROOT, "assets", "models", f"{NAME}.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", path_mode="STRIP", object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
                             use_armature_deform_only=False)
    co = {n: np.array([o.matrix_world @ v.co for v in o.data.vertices]) for n, o in objs.items()}
    home = {n: o.location.copy() for n, o in objs.items()}
    # обратно: случайная поза, все суставы врозь — кожа должна сойтись с долями
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    assert len(arm.data.bones) == len(rig["order"]), len(arm.data.bones)
    dice, move = np.random.default_rng(10), {}
    for n in rig["order"]:  # родители раньше детей
        turn = Euler(dice.uniform(-0.6, 0.6, 3)).to_matrix().to_4x4()
        move[n] = Matrix.Translation(home[n] + Vector(dice.uniform(-2, 2, 3))) @ turn @ Matrix.Translation(-home[n])
        b = arm.pose.bones[n + "Bone"]
        b.matrix = arm.matrix_world.inverted() @ move[n] @ arm.matrix_world @ b.bone.matrix_local
        bpy.context.view_layer.update()
    graph, worst = bpy.context.evaluated_depsgraph_get(), {}
    for n in soft:
        o = bpy.context.scene.objects[f"{NAME}{rig['parts'][n]['map']}_{n}"].evaluated_get(graph)
        got = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        want = np.zeros_like(got)
        for i, q in enumerate(rows[n]):
            for b, a in q:
                want[i] += np.array(move[b] @ Vector(co[n][i])) * a
        worst[n] = float(np.linalg.norm(got - want, axis=1).max())
        most = max(len(v.groups) for v in o.data.vertices)
        assert most <= 4 and worst[n] < 0.02, (n, most, worst[n])
    print("DRAGON_SKIN мягких частей", len(soft), "жёстких", len(objs) - len(soft), "костей", len(rig["order"]), "расхождение после FBX", round(max(worst.values()), 4), "размер", os.path.getsize(path))


def baked():
    """Запечённые части из итоговой сцены: {часть: объект}."""
    import bpy

    with open(os.path.join(ROOT, "assets", "models", f"{NAME}.rig.json"), encoding="utf-8") as f:
        rig = json.load(f)
    with bpy.data.libraries.load(os.path.join(TMP, f"{NAME}.blend")) as (_, there):
        there.objects = [f"{NAME}{p['map']}_{n}" for n, p in rig["parts"].items()]
    return rig, dict(zip(rig["parts"], there.objects))


def bend(Q, boss, rig, parts):
    """Мягкая кожа у запечённых частей: функция поза → {часть: вершины}. Доли — от той же грани и вершины собранной модели."""
    import numpy as np
    from mathutils import Matrix
    from mathutils.kdtree import KDTree

    held, me, made = boss.skin(), boss.obj.data, {}
    for n, o in parts.items():
        faces = [f for f, g in zip(me.polygons, boss.art.face_groups) if g == n]
        tree = KDTree(len(faces))
        mid = {f.index: sum((boss.rest[i] for i in f.vertices), Q.Vector()) / len(f.vertices) for f in faces}
        for k, f in enumerate(faces):
            tree.insert(mid[f.index], k)
        tree.balance()
        looks = [Q.Vector(np.cross(*(np.array(boss.rest[f.vertices[i]] - boss.rest[f.vertices[0]]) for i in (1, 2)))).normalized() for f in faces]
        co, rows = [Q.PIVOT[n] + v.co / rig["size"] for v in o.data.vertices], [None] * len(o.data.vertices)
        for f in o.data.polygons:
            near = [k for _, k, _ in tree.find_range(sum((co[i] for i in f.vertices), Q.Vector()) / len(f.vertices), 0.002)]
            assert near, (n, f.index, "запечённые части от другой модели")
            pick = lambda k, i: min(faces[k].vertices, key=lambda q: (boss.rest[q] - co[i]).length)  # noqa: E731
            k = min(near, key=lambda k: (round(sum((boss.rest[pick(k, i)] - co[i]).length for i in f.vertices), 3), -looks[k].dot(f.normal)))  # соседние куски касаются гранями: нужна та, что смотрит туда же
            for i in f.vertices:
                rows[i] = held[pick(k, i)]
        names = sorted({b for r in rows if r for b, _ in r})
        made[n] = np.c_[np.array(co), np.ones(len(co))], names, np.array([[dict(r or ()).get(b, 0.0) for b in names] for r in rows])

    def place(j):
        m = {n: np.array(j[n] @ Matrix.Translation(-Q.PIVOT[n]))[:3] for n in parts}
        return {n: sum((co @ m[b].T) * w[:, k : k + 1] for k, b in enumerate(names)) for n, (co, names, w) in made.items()}

    return place


def check(out):
    """Треугольники как в модели; снаружи нигде не видна изнанка; острова не наезжают; плотность частей."""
    import numpy as np

    Q, boss, _ = load(out)
    rig, parts = baked()
    was = sum(len(p.vertices) - 2 for p in boss.obj.data.polygons)
    now = sum(len(p.vertices) - 2 for o in parts.values() for p in o.data.polygons)
    print("DRAGON_CHECK треугольников", was, "→", now, "частей", len(parts))
    size = 2048
    for kind, names in MAPS.items():
        cover, dens = np.zeros((size, size), np.uint8), {}
        for n in names:
            me = parts[n].data
            me.calc_loop_triangles()
            uv, sheet_, real = me.uv_layers.active.data, 0.0, 0.0
            for t in me.loop_triangles:
                p = np.array([uv[i].uv[:] for i in t.loops]) * size
                sheet_ += abs(np.cross(p[1] - p[0], p[2] - p[0])) / 2
                real += t.area
                lo, hi = np.floor(p.min(0)).astype(int), np.ceil(p.max(0)).astype(int) + 1
                gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
                e = [(p[(i + 1) % 3] - p[i], p[i]) for i in range(3)]
                side = [(d[0] * (gy - q[1]) - d[1] * (gx - q[0])) / (math.hypot(*d) + 1e-9) for d, q in e]
                hit = (np.minimum.reduce(side) > 0.02) | (np.maximum.reduce(side) < -0.02)
                cover[lo[1]:hi[1], lo[0]:hi[0]] += hit
            dens[n] = round(1024 / size * math.sqrt(sheet_ / real), 1)
        print("DRAGON_UV", kind, "занято", round(float((cover > 0).mean()), 3), "внахлёст", round(float((cover > 1).sum() / (cover > 0).sum()), 5), "точек на игровой стад", dens)
    faces, owner, base = [], [], 0
    for n, o in parts.items():
        faces += [tuple(base + i for i in f.vertices) for f in o.data.polygons]
        owner += [n] * len(o.data.polygons)
        base += len(o.data.vertices)

    soft = bend(Q, boss, rig, parts)

    def place(j):
        return [tuple(p) for rows in soft(j).values() for p in rows]

    for name, count in around(Q, faces, place).items():
        back = {}
        for i in np.nonzero(count[:, 1])[0]:
            back[owner[i]] = back.get(owner[i], 0) + int(count[i, 1])
        print("DRAGON_BACK", name, "лучей", int(count.sum()), "на изнанку", int(count[:, 1].sum()), sorted(back.items(), key=lambda q: -q[1])[:7])


def pair(out):
    """Одни и те же кадры: процедурные краски и запечённые части в стойке; свет, камера и проходы одинаковые."""
    from mathutils import Matrix

    Q, boss, col = load(out)
    rig, parts = baked()
    soft = bend(Q, boss, rig, parts)
    prev = Q.S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    Q.cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 64))
    turn = Q.KIT.turntable(prev)
    j = Q.lay(*Q.POSES["stand"]())
    boss.put(j)
    at = soft(j)
    for n, o in parts.items():
        col.objects.link(o)
        o.matrix_world = Matrix.Identity(4)
        o.data.vertices.foreach_set("co", at[n].ravel())
        o.data.update()
    for late in (False, True):
        boss.obj.hide_render = late
        for o in parts.values():
            o.hide_render = not late
        for i, (view, _, size) in enumerate(VIEWS):
            os.environ["PIX"] = str(size)
            Q.shoot(prev, turn, boss, j, view, os.path.join(out, f"pair{i}_{'after' if late else 'before'}.png"))


def sheet(out):
    """Лист «до и после»: пары кадров, 2560 px."""
    from PIL import Image, ImageDraw, ImageFont

    font, small = (ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", n) for n in (40, 30))
    wide, gap, top = 1270, 20, 70
    rows = []
    for i, (_, title, _) in enumerate(VIEWS):
        two = [Image.open(os.path.join(out, f"pair{i}_{w}.png")).convert("RGB") for w in ("before", "after")]
        if two[0].height > two[0].width:  # стоячий кадр: поля сверху и снизу лишние
            two = [q.crop((0, round(q.height * 0.05), q.width, round(q.height * 0.97))) for q in two]
        rows.append((title, [q.resize((wide, round(q.height * wide / q.width)), Image.LANCZOS) for q in two]))
    page = Image.new("RGB", (wide * 2 + gap, sum(r[1][0].height + top for r in rows)), "#14161c")
    draw, y = ImageDraw.Draw(page), 0
    for title, two in rows:
        for k, (q, name) in enumerate(zip(two, ("до запекания", "после запекания"))):
            x = k * (wide + gap)
            draw.text((x + 16, y + 10), name, "#ffffff" if k else "#c8ccd6", font)
            draw.text((x + wide - 16, y + 18), title, "#8f95a3", small, anchor="ra")
            page.paste(q, (x, y + top))
        y += two[0].height + top
    page.save(os.path.join(out, "do_i_posle.jpg"), quality=92)
    print("DRAGON_SHEET", os.path.join(out, "do_i_posle.jpg"), page.size)


if __name__ == "__main__":
    if "--" in sys.argv:
        folder, what = sys.argv[sys.argv.index("--") + 1:][:2]
        folder = os.path.abspath(folder)
        os.makedirs(folder, exist_ok=True)
        {"model": lambda: model(folder), "draft": lambda: draft(folder), "join": join, "skin": skin, "check": lambda: check(folder), "pair": lambda: pair(folder)}.get(
            what, lambda: bake(folder, what, int(os.environ.get("BAKE_SS", 4))))()
        print("DRAGON_STEP_OK", what)
    else:
        outside(os.path.abspath(sys.argv[1]), sys.argv[2:] or STEPS)
