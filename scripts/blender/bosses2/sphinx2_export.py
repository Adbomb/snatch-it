"""Сфинкс (босс 4, D142 п. 14) → карты и части: локальное запекание красок, меши с точками вращения, данные скелета.

Копия brute2_export.py (чужой файл правит другой чат) под Сфинкса; функции only, colour, hull и join — из boss2_export.py. Рисунок красок лежит
в узлах sphinx2_paint.after, модель берётся готовой из кэша tools/sphinx2_cache.py. Карт четыре (MAPS), яркость свечения — GLOW_LEVEL. Рисунок закреплён за местом покоя
(sphinx2_poses.freeze), части на время запекания разнесены: чужих теней в карте нет. В игру ничего не загружает.

Всё одной командой (≈ 10 минут, Blender по очереди через tools/blend.sh, обычным Python):
    python sphinx2_export.py <папка кадров> [model draft Head Body Wings Limbs join check pair sheet]   — без списка — всё подряд
Один шаг в Blender: bash tools/blend.sh sphinx2_export.py <папка кадров> <шаг>
  model — собрать модель в кэш <папка кадров>/sphinx2_full.blend (обновляется, когда новее модули sphinx2) напечатать площади частей и найти грани, видные только с изнанки (turn.json);
  draft — 36 частей без карт, в цветах красок: Boss4Sphinx2_draft.blend и .rig.json в BOSS2_TMP — считать движения, пока идёт запекание;
  <карта> — запечь одну карту (и сразу lift — краски светлее для игры, без Blender: SPHINX_LIFT или LIFT); join — собрать 36 частей, FBX и rig.json; check — грани, острова, плотность; pair — кадры «до» и «после»;
  sheet — лист «до и после запекания» (Pillow, без Blender).
Окружение: BOSS2_TMP — папка промежуточных .blend; BAKE_SS — сглаживание (4); SAMPLES — проходы кадров pair (64).
Пишет assets/textures/art/Boss4Sphinx2/Boss4Sphinx2_<Карта>_{color,normal,glow}.png, assets/models/Boss4Sphinx2.{fbx,rig.json},
<BOSS2_TMP>/Boss4Sphinx2.blend — 36 объектов Boss4Sphinx2<Карта>_<Часть> в игровом размере, материалы — из карт.
Зависит от: art_style.py, boss2_export.py, d107_boss_export.mask, sphinx2_flex.py, sphinx2_poses.py, tools/sphinx2_cache.py.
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
NAME = "Boss4Sphinx2"
MAPS = {"Head": ("Head", "Jaw", "BrowL", "BrowR", "EyelidL", "EyelidR", "EarL", "EarR", "NemesL", "NemesR", "Neck"),
        "Body": ("Torso", "Pelvis", "Pendant", "Tail1", "Tail2", "Tail3", "Tassel"),
        "Wings": ("WingL", "WingTipL", "WingR", "WingTipR"),
        "Limbs": ("FUpperL", "FLowerL", "FPawL", "FUpperR", "FLowerR", "FPawR", "BUpperL", "BLowerL", "BHockL", "BPawL", "BUpperR", "BLowerR", "BHockR", "BPawR")}
FLAT_UV = 0.5  # краски без рисунка (глубина) — половина масштаба развёртки
HIDDEN_UV = 0.45  # граням, которых в покое почти не видно (в стыках, под рюкзаком, за решёткой), — такая доля масштаба
# краска (или приставка) → во сколько раз крупнее в карте: глазам больше, спрятанному камню меньше
KEY_UV = {"eye": 1.3, "neck": 0.7, "stoneD": 0.6, "seam": 0.6, "hollow": 0.6, "mouth": 0.7, "tongue": 0.8, "groove": 0.8, "goldD": 0.8}
PART_UV = {"Jaw": 1.15, "BrowL": 1.3, "BrowR": 1.3, "EyelidL": 0.9, "EyelidR": 0.9}  # часть → то же
LIFT = 1.35  # примерка в зоне 4 и у музеев (D142 п. 17): тело в игре темнее Blender (музеи 0,76 → 0,87, гроза 0,58 → 0,65); больше — выгорают места на солнце
CRISP = 0.7  # сила резкости готовой карты цвета
GLOW_TOP = 2.0  # белое в карте свечения — такая сила света в кадре (EMIT самой горячей краски)
LOOK = {"Roughness": 0.74, "Specular IOR Level": 0.09}  # среднее между камнем (0,92 / 0,04) и золотом (0,55 / 0,18) из sphinx2_paint
STEPS = ("model", "draft", *MAPS, "join", "check", "pair", "sheet")
VIEWS = (("34", "весь босс", 1650), ("Head@-26@250@0.04", "лицо", 1270), ("WingL@-60@420@0.06", "крыло", 1270), ("Pelvis@152@330@0.7", "спина", 1270))  # виды sphinx2_poses.shoot, подпись, точек


def art(kind, what):
    return os.path.join(ROOT, "assets", "textures", "art", NAME, f"{NAME}_{kind}_{what}.png")


def lift(kind, power=None, to=None):
    """Краски светлее для игры: тёмные — почти в LIFT раз, белое на месте, оттенок и сочность те же; светящееся не трогает.
    Из <BOSS2_TMP>/<NAME>_<Карта>_raw.png (как запеклось) — в карту игры (или в файл to), сколько ни повторяй."""
    import numpy as np
    from PIL import Image

    power = power or float(os.environ.get("SPHINX_LIFT", LIFT))
    raw = np.asarray(Image.open(os.path.join(TMP, f"{NAME}_{kind}_raw.png")).convert("RGB"), float) / 255
    fire = np.asarray(Image.open(art(kind, "glow")).convert("L"), float)[..., None] / 255
    top = np.maximum(raw.max(2, keepdims=True), 1e-4)
    more = (1 - (1 - top) ** power) / top
    img = raw * (1 + (more - 1) * (1 - np.clip(fire * 8, 0, 1)))
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(to or art(kind, "color"))
    print("SPHINX_LIFT", kind, power, f"медиана {np.median(raw.max(2)) * 255:.0f} → {np.median(img.max(2)) * 255:.0f}")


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
            print("\n".join(q for q in lines if q.startswith("SPHINX_")), flush=True)
            if code or not any(q.startswith("SPHINX_STEP_OK") for q in lines):
                sys.exit("\n".join([f"шаг {step} не прошёл, код {code}", *lines[-25:]]))
            if step in MAPS:
                lift(step)
        print(f"== {step}: {time.time() - t:.0f} с", flush=True)


# ── Blender ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def load(out):
    """Модель с красками в покое — из кэша; возвращает модуль поз, саму модель и коллекцию."""
    import bpy

    sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
    os.environ.setdefault("SPHINX_ONLY", "main,chest,wing,back,fore,hind")
    import boss_parts2  # noqa: F401 — чужой модуль ставит свой масштаб: до общих
    import z4_stump_boss  # noqa: F401
    import sphinx2_cache
    import sphinx2_poses as Q

    cache = os.path.join(out, "sphinx2_full.blend")
    made_by = [os.path.join(HERE, f"sphinx2{n}.py") for n in ("", "_chest", "_wing", "_back", "_fore", "_hind", "_forms", "_paint")]
    if os.path.exists(cache) and os.path.getmtime(cache) > max(map(os.path.getmtime, made_by)):
        os.utime(cache)  # модель не менялась: правка этого файла и видео движений — не повод собирать её заново
    sphinx2_cache.use(Q, cache)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Export")
    bpy.context.scene.collection.children.link(col)
    return Q, Q.Sphinx(col), col


def around(Q, faces, place):
    """Обзор со всех сторон в шести позах: сколько лучей встретили каждую грань с лица и с изнанки. place(поза) — вершины."""
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    seen = {}
    for name in ("stand", "step", "strike", "tail", "roar", "sleep"):
        tree, count = BVHTree.FromPolygons(place(Q.lay(*Q.POSES[name]())), faces), np.zeros((len(faces), 2), int)
        for a in range(7, 360, 30):
            for up in (-0.25, 0.15, 0.7):  # снизу, как смотрит игрок, прямо и сверху
                d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), up)).normalized()
                x = d.cross((0, 0, 1)).normalized()
                y, eye = x.cross(d), Vector((0, 0, 5)) + d * 14
                for u in np.linspace(-7.5, 7.5, 140):
                    for w in np.linspace(-7, 7, 130):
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
        print("SPHINX_AREA", kind, round(sum(area[p] for p in parts), 1), {p: (round(area[p], 2), tris[p]) for p in parts})
    print("SPHINX_TRIS", sum(tris.values()), "частей", len(tris))

    def place(j):
        boss.put(j)
        return [v.co.copy() for v in me.vertices]

    count = sum(around(Q, [tuple(f.vertices) for f in me.polygons], place).values())
    turn = [i for i, (face, back) in enumerate(count.tolist()) if back > 4 and not face]
    keys = list(boss.art.colors)
    print("SPHINX_TURN", len(turn), [(boss.art.face_groups[i], keys[me.polygons[i].material_index], int(count[i, 1])) for i in turn])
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

    S, F, obj, rows, tris, mats = Q.S, Q.F, boss.obj, {}, 0, []
    obj.name = NAME + "Draft"
    glow = Q.GLOW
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
        o.data.materials.clear()
        for m in mats:
            o.data.materials.append(m)
        o.data.transform(Matrix.Scale(F.SIZE, 4))
        o.location = o.location * F.SIZE
        co = np.array([X.AX @ v.co for v in o.data.vertices])
        lo, hi = co.min(0), co.max(0)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        rows[g] = {"parent": F.RIG[g][0], "pivot": [round(c, 4) for c in X.AX @ o.location], "center": [round(float(c), 4) for c in (lo + hi) / 2], "size": [round(float(c), 4) for c in hi - lo], "hull": X.hull(co)}
    with open(os.path.join(TMP, NAME + "_draft.rig.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"name": NAME, "size": F.SIZE, "order": list(F.RIG), "tris": tris, "parts": {n: rows[n] for n in F.RIG}}, f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, NAME + "_draft.blend"))
    print("SPHINX_DRAFT частей", len(rows), "треугольников", tris)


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


def burn(S, obj, mats, kind, ss):
    """Запечь цвет (эмиссия) или нормали с запасом ss и сжать до размера карты — как в art_style.bake."""
    import bpy
    import numpy as np

    sc, size = bpy.context.scene, S.TEX * ss
    sc.render.bake.margin = 8 * ss
    img = bpy.data.images.new(f"bake_{kind}", size, size, alpha=False, float_buffer=True)
    for m in mats:
        nodes = m.node_tree.nodes
        nodes["BakeTarget"].image = img
        nodes.active = nodes["BakeTarget"]
        next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 1.0 if kind == "color" else 0.0
    sc.cycles.samples = {"color": 16, "normal": 8}[kind]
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
            n.inputs[0].default_value = 1.0
        return n.outputs[0]

    own = nt.nodes.new("ShaderNodeVectorMath")
    own.operation = "SCALE"
    nt.links.new(pic["color"].outputs[0], own.inputs[0])
    nt.links.new(math_("SUBTRACT", math_("MULTIPLY", pic["glow"].outputs[0], 3.0), 1.0), own.inputs["Scale"])
    nt.links.new(own.outputs[0], b.inputs["Base Color"])
    nt.links.new(pic["color"].outputs[0], b.inputs["Emission Color"])
    nt.links.new(math_("MULTIPLY", pic["glow"].outputs[0], GLOW_TOP), b.inputs["Emission Strength"])
    bump = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(pic["normal"].outputs[0], bump.inputs["Color"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def bake(out, kind, ss):
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree

    t0 = time.time()
    Q, boss, _ = load(out)
    import boss2_export as X
    from sphinx2_paint import DEEP as VOID, EMIT, GLOW
    from d107_boss_export import mask

    S, obj = Q.S, boss.obj
    with open(os.path.join(out, "turn.json"), encoding="utf-8") as f:
        turn = json.load(f)
    assert turn["faces"] == len(obj.data.polygons), "модель изменилась: сначала шаг model"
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
        weight[i] *= (FLAT_UV if keys[m] in VOID else KEY_UV.get(keys[m], KEY_UV.get(keys[m][:2], 1.0))) * PART_UV.get(g, 1.0)
    order, spread = list(dict.fromkeys(groups)), {}
    for f, g in zip(me.polygons, groups):
        spread.update(dict.fromkeys(f.vertices, order.index(g) * X.STEP))
    for i, dx in spread.items():
        me.vertices[i].co.x += dx
    t1 = time.time()
    uv = unwrap(S, obj, weight, S.TEX)
    print("SPHINX_UNWRAP", kind, uv, f"{time.time() - t1:.0f} с", flush=True)
    t2 = time.time()
    Q.cycles(bpy.context.scene)
    os.makedirs(os.path.dirname(art(kind, "color")), exist_ok=True)
    color, normal = (burn(S, obj, list(me.materials), what, ss) for what in ("color", "normal"))
    S._save_png(os.path.join(TMP, f"{NAME}_{kind}_raw.png"), crisp(S.to_srgb(color), CRISP))  # в карту игры — lift
    S._save_png(art(kind, "normal"), normal)
    t3 = time.time()
    me.calc_loop_triangles()
    glow = {i: min(1.0, EMIT[keys[m]] / GLOW_TOP) for i, m in enumerate(index) if keys[m] in GLOW}
    S._save_png(art(kind, "glow"), np.repeat(mask(obj, glow, S.TEX)[..., None], 3, 2).astype(np.float32))
    for i, dx in spread.items():
        me.vertices[i].co.x -= dx
    for name in [q.name for q in me.attributes if q.data_type == "FLOAT_VECTOR" and q.name != "position"]:  # метки красок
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
    print("SPHINX_BAKE", kind, "граней", len(me.polygons), "светится", len(glow), f"запекание {t3 - t2:.0f} с, всего {time.time() - t0:.0f} с")


def join():
    """Части из всех карт — boss2_export.join: этот модуль даёт ему NAME, MAPS, RIG, V и SIZE."""
    sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
    import boss_parts2  # noqa: F401
    import z4_stump_boss  # noqa: F401
    import boss2_export as X
    import sphinx2_flex as F

    me = sys.modules["sphinx2_export"] = sys.modules[__name__]
    me.RIG, me.V, me.SIZE = F.RIG, F.V, F.SIZE
    X.TMP = TMP
    X.join("sphinx2_export")


def baked():
    """Запечённые части из итоговой сцены: {часть: объект}."""
    import bpy

    with open(os.path.join(ROOT, "assets", "models", f"{NAME}.rig.json"), encoding="utf-8") as f:
        rig = json.load(f)
    with bpy.data.libraries.load(os.path.join(TMP, f"{NAME}.blend")) as (_, there):
        there.objects = [f"{NAME}{p['map']}_{n}" for n, p in rig["parts"].items()]
    return rig, dict(zip(rig["parts"], there.objects))


def check(out):
    """Треугольники как в модели; снаружи нигде не видна изнанка; острова не наезжают; плотность частей."""
    import numpy as np

    Q, boss, _ = load(out)
    rig, parts = baked()
    was = sum(len(p.vertices) - 2 for p in boss.obj.data.polygons)
    now = sum(len(p.vertices) - 2 for o in parts.values() for p in o.data.polygons)
    print("SPHINX_CHECK треугольников", was, "→", now, "частей", len(parts))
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
        print("SPHINX_UV", kind, "занято", round(float((cover > 0).mean()), 3), "внахлёст", round(float((cover > 1).sum() / (cover > 0).sum()), 5), "точек на игровой стад", dens)
    faces, owner, base = [], [], 0
    for n, o in parts.items():
        faces += [tuple(base + i for i in f.vertices) for f in o.data.polygons]
        owner += [n] * len(o.data.polygons)
        base += len(o.data.vertices)

    def place(j):
        return [j[n] @ (v.co / rig["size"]) for n, o in parts.items() for v in o.data.vertices]

    for name, count in around(Q, faces, place).items():
        back = {}
        for i in np.nonzero(count[:, 1])[0]:
            back[owner[i]] = back.get(owner[i], 0) + int(count[i, 1])
        print("SPHINX_BACK", name, "лучей", int(count.sum()), "на изнанку", int(count[:, 1].sum()), sorted(back.items(), key=lambda q: -q[1])[:7])


def pair(out):
    """Одни и те же кадры: процедурные краски и запечённые части в стойке; свет, камера и проходы одинаковые."""
    from mathutils import Matrix

    Q, boss, col = load(out)
    prev = Q.S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    Q.cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 64))
    turn = Q.KIT.turntable(prev)
    j = Q.lay(*Q.POSES["stand"]())
    boss.put(j)
    rig, parts = baked()
    for n, o in parts.items():
        col.objects.link(o)
        o.matrix_world = j[n] @ Matrix.Scale(1 / rig["size"], 4)
    for late in (False, True):
        boss.obj.hide_render = late
        for o in parts.values():
            o.hide_render = not late
        for i, (view, _, size) in enumerate(VIEWS):
            os.environ["PIX"] = str(size)
            Q.shoot(prev, turn, boss, j, view, os.path.join(out, f"pair{i}_{'after' if late else 'before'}.png"))


def sheet(out):
    """Лист «до и после»: три пары кадров, 2560 px."""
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
    print("SPHINX_SHEET", os.path.join(out, "do_i_posle.jpg"), page.size)


if __name__ == "__main__":
    if "--" in sys.argv:
        folder, what = sys.argv[sys.argv.index("--") + 1:][:2]
        folder = os.path.abspath(folder)
        os.makedirs(folder, exist_ok=True)
        {"model": lambda: model(folder), "draft": lambda: draft(folder), "join": join, "check": lambda: check(folder), "pair": lambda: pair(folder)}.get(
            what, lambda: bake(folder, what, int(os.environ.get("BAKE_SS", 4))))()
        print("SPHINX_STEP_OK", what)
    else:
        outside(os.path.abspath(sys.argv[1]), sys.argv[2:] or STEPS)
