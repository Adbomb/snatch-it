"""D107 · бонсай-краб: мох неровными пятнами — только в карте цвета, сетка и развёртка не меняются.

Что делает: читает готовый FBX и карту <ID>_color.png, раскладывает панцирь в сетку квадратов CELL по плитам (пояса
сверху вниз: верхний, главный, карниз, низ карниза; столбцы идут по кругу через швы) и дописывает вокруг выпуклых
накладок мха квадраты так, чтобы край сходился ступенями: у каждого столбца своя длина, соседние отличаются на 1–2
квадрата, часть пятен переходит на соседнюю плиту. Два тона: moss и mossD, тёмный — только целыми квадратами. Квадрат
рисуется чистым цветом с лёгкой тенью (SHADE), рельеф камня под ним сглаживается в карте нормалей. Чёткость даёт место на
карте: z3_crab_boss.uv_plan увеличивает острова плит (≥ 8 текселей на сторону квадрата).
Запуск — сам, из d107_boss_export.py после bake краба (повторно — с чистых карт bake из assets/concepts/…/clean, отметка moss_map в meta.json):
  blender --background --factory-startup --python scripts/blender/d107/d107_crab_moss.py -- <kind|stern>
Зависит от: z3_crab_boss.py (пояса T, U, L, N, R, sector), art_style.py, запечённые файлы краба.
"""

import json
import os
import random
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
_argv, sys.argv = sys.argv, ["blender"]
import art_style as S  # noqa: E402
import z3_crab_boss as C  # noqa: E402
from d107_boss_kit import V  # noqa: E402

sys.argv = _argv
CELL = 7.6  # сторона квадрата мха, пиксели листа
SS = 4
RAISED = (0.22, 0.55, 0.4, 0.22)  # какая доля площади квадрата под выпуклым мхом делает его мхом целиком, по поясам
SHADE = 0.2  # сколько тени запечённой карты остаётся на нарисованном мхе
BELTS = ((C.T, C.U), (C.U, C.L), (C.L, C.N), (C.N, C.R))
ORDER = [(0, 1, 1)] + [(i, 1, 1) for i in range(1, 7)] + [(7, 1, -1)] + [(i, -1, -1) for i in range(6, 0, -1)]  # по кругу: сектор, сторона, ход
STONE = ("stone", "stoneC", "stoneW", "stoneT", "rim", "rimD", "spot")
MOSS = ("moss", "mossL", "mossD")


def quad(b, i, s):
    f = C.sector(i, s)
    (p0, p1), (q0, q1) = f(BELTS[b][0]), f(BELTS[b][1])
    return [np.array(V(*p)) for p in (p0, p1, q0, q1)]


QUADS = {(b, i, s): quad(b, i, s) for b in range(4) for i, s, _ in ORDER}


def inverse(q, p):
    """Доли (u, v) точек p (n × 3) на четырёхугольнике q и расстояние до него."""
    p0, p1, q0, q1 = q
    u = np.full(len(p), 0.5)
    v = np.full(len(p), 0.5)
    for _ in range(10):
        a, b = p0 + (q0 - p0) * v[:, None], p1 + (q1 - p1) * v[:, None]
        u = ((p - a) * (b - a)).sum(1) / ((b - a) ** 2).sum(1)
        a, b = p0 + (p1 - p0) * u[:, None], q0 + (q1 - q0) * u[:, None]
        v = ((p - a) * (b - a)).sum(1) / ((b - a) ** 2).sum(1)
    a = (p0 + (p1 - p0) * u[:, None]) * (1 - v[:, None]) + (q0 + (q1 - q0) * u[:, None]) * v[:, None]
    return u, v, np.linalg.norm(p - a, axis=1)


def size(q):
    p0, p1, q0, q1 = q
    k = C.KIT.CFG["K"] * CELL
    return (max(2, round((np.linalg.norm(p1 - p0) + np.linalg.norm(q1 - q0)) / 2 / k)),
            max(1, round((np.linalg.norm(q0 - p0) + np.linalg.norm(q1 - p1)) / 2 / k)))


class Belt:
    """Сетка квадратов пояса: столбцы по кругу, строки сверху вниз."""

    def __init__(self, b):
        self.b, self.at, n = b, {}, 0
        for i, s, way in ORDER:
            cols, rows = size(QUADS[b, i, s])
            self.at[i, s] = (n, cols, rows, way)
            n += cols
        self.n = n
        self.rows = np.zeros(n, int)
        for start, cols, rows, _ in self.at.values():
            self.rows[start:start + cols] = rows
        self.hit, self.all = np.zeros((n, 16)), np.zeros((n, 16))  # площадь: выпуклый мох и всё вместе
        self.tex = np.zeros((n, 16))  # тексели камня в квадрате
        self.tone = np.zeros((n, 16), int)  # 0 — камень, 1 — мох, 2 — тёмный мох

    def cell(self, i, s, u, v):
        start, cols, rows, way = self.at[i, s]
        c = np.clip(np.floor((u if way > 0 else 1 - u) * cols).astype(int), 0, cols - 1) + start
        return c, np.clip(np.floor(v * rows).astype(int), 0, rows - 1)


def grow(depth, limit, rnd, steps, reach=0.45):
    """Длины столбцов пятна: ступени к краям (сосед короче на 1–2 квадрата), капли разной длины."""
    n = len(depth)
    d = list(depth)
    tips = [c for c in range(n) if d[c] >= 3 and d[c] >= d[c - 1] and d[c] >= d[(c + 1) % n]]
    for c in tips:  # капля: один-два столбца из широкого языка длиннее на 1–2
        if rnd.random() < 0.5:
            d[c] += rnd.choice((1, 1, 2))
        elif rnd.random() < reach and d[c] > 3:
            d[c] -= 1
    for way in (1, -1):
        for k in range(2 * n):
            c = (k if way > 0 else -k) % n
            p = (c - way) % n
            step = rnd.choice(steps)
            if d[p] - step > d[c] and d[p] >= 2:
                d[c] = d[p] - step
    for c in range(n):  # ровная полоса у кромки — не ровная: соседние столбцы чуть разной длины
        if d[c] and d[c] == d[c - 1] == d[(c + 1) % n] and rnd.random() < 0.55:
            d[c] += rnd.choice((1, 1, -1)) if d[c] > 1 else 1
    return [min(x, m) for x, m in zip(d, limit)]


def pattern(belts):
    rnd = random.Random(5)
    for bt in belts:
        raised = bt.hit / np.maximum(bt.all, 1e-9) > RAISED[bt.b]
        top, low = [0] * bt.n, [0] * bt.n
        for c in range(bt.n):
            m = bt.rows[c]
            r = 0
            while r < m and raised[c, r]:
                r += 1
            top[c] = r
            r = 0
            while r < m - top[c] and raised[c, m - 1 - r]:
                r += 1
            low[c] = r
        if bt.b < 2:
            lim = [max(1, m - (2 if bt.b == 1 else 0)) for m in bt.rows]
            steps = (1, 1, 2) if bt.b == 0 else (1, 2, 2, 3, 3)
            top = grow(top, lim, rnd, steps)
            low = grow(low, [max(0, min(4, m - t - 1)) for m, t in zip(bt.rows, top)], rnd, (1, 2, 2))
        dark = set()  # второй тон: концы капель и редкие пары квадратов у края, не крапинка по всему пятну
        for c in range(bt.n):
            m = bt.rows[c]
            if top[c] > 1 and (top[c] >= top[c - 1] or rnd.random() < 0.3):
                dark.add((c, top[c] - 1))
                if top[c] > 4 and rnd.random() < 0.5:
                    dark.add((c, top[c] - 2))
            if low[c] and rnd.random() < 0.4:
                dark.add((c, m - low[c]))
        for c in range(bt.n):
            m = bt.rows[c]
            for r in range(m):
                if r < top[c] or r >= m - low[c] or raised[c, r]:
                    bt.tone[c, r] = 1
        for c, r in dark:  # тёмный — только самый край пятна: под ним (у нижних — над ним) камень
            m = bt.rows[c]
            tip = r + 1 < m and not bt.tone[c, r + 1] or r and not bt.tone[c, r - 1] and r >= m - low[c]
            if bt.tone[c, r] and tip and not raised[c, r]:
                bt.tone[c, r] = 2
        bt.low = low
    # подушки главного пояса продолжаются на карниз той же длиной столбцов, край неровный
    main, rim = belts[1], belts[2]
    for i, s, _ in ORDER:
        a, n, m, _ = main.at[i, s]
        b, k, rows, _ = rim.at[i, s]
        src = [a + min(n - 1, int((c + 0.5) * n / k)) for c in range(k)]
        deep = [main.low[q] > 0 for q in src]
        edge = [deep[c] or any(rim.tone[b + c, r] for r in range(rows)) for c in range(k)]
        tone = np.zeros((k, rows), int)
        c = 0
        while c < k:
            e = c
            while e + 1 < k and edge[c] and edge[e + 1]:
                e += 1
            if edge[c]:
                # мох свисает с плиты сверху: верхний ряд шире, ниже — уже, одна капля до низа; второй тон — её конец
                lo, hi = max(0, c - rnd.choice((1, 2))), min(k - 1, e + rnd.choice((1, 2)))
                tone[lo:hi + 1, 0] = 1
                drip = rnd.randint(c, e)
                for r in range(1, rows):
                    tone[c:e + 1, r] = [1 if rim.tone[b + q, r] else 0 for q in range(c, e + 1)]
                    tone[drip, r] = 1
                    if drip < e and r < rows - 1:
                        tone[drip + 1, r] = 1
                tone[drip, rows - 1] = 2
            c = e + 1
        rim.tone[b:b + k, :rows] = tone


def main():
    mood = sys.argv[sys.argv.index("--") + 1]
    import d107_boss_export as X

    uid = X.uid_of(C, mood)
    meta_path, png = os.path.join(X.MODELS, f"{uid}.meta.json"), os.path.join(X.TEXDIR, f"{uid}_color.png")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    clean = os.path.join(os.path.dirname(HERE), "..", "..", "assets", "concepts", "monsters", "d107", "z3_crab_boss", "clean")
    os.makedirs(clean, exist_ok=True)
    for q in ("color", "normal"):  # чистые карты bake — рядом (не в git): мох можно перерисовать без перепекания
        now, kept = os.path.join(X.TEXDIR, f"{uid}_{q}.png"), os.path.join(clean, f"{uid}_{q}.png")
        shutil.copyfile(*((kept, now) if meta.get("moss_map") else (now, kept)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("C")
    bpy.context.scene.collection.children.link(col)
    span = []
    old = C.overgrow

    def spy(a):
        span.append(len(a.parts))
        old(a)
        span.append(len(a.parts))

    C.overgrow = spy
    art = C.build()
    keep, trees = {}, []  # детали панциря: плита или накладка → (ключ, пояс, сектор, сторона)
    for n, (bm, key, _, grp) in enumerate(art.parts):
        if grp != "Body" or n >= span[1] or key not in STONE + MOSS:
            continue
        p = np.array([v.co[:] for v in bm.verts])
        if n < span[0] and np.ptp(p[:, 0]) > 2.2 and np.ptp(p[:, 1]) > 2.0:
            continue  # диск макушки и шапка
        mid = p.mean(0)[None]
        cost = []
        for k, q in QUADS.items():
            u, v, d = inverse(q, mid)
            cost.append((d[0] + 5 * max(0, -u[0], u[0] - 1, -v[0], v[0] - 1), k))
        keep[n] = (key, *min(cost)[1])
        trees.append((n, BVHTree.FromBMesh(bm)))
    bpy.ops.import_scene.fbx(filepath=os.path.join(X.MODELS, f"{uid}.fbx"), axis_forward="-Z", axis_up="Y")
    body = bpy.data.objects[f"Art_{uid}_Body"]
    me = body.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    mw = body.matrix_world.copy()
    k = 1 / meta["scale"]
    n = S.TEX * SS
    size_px = S.TEX
    belts = [Belt(b) for b in range(4)]
    work = []
    for lt in me.loop_triangles:
        w = [mw @ me.vertices[i].co * k for i in lt.vertices]
        mid = (w[0] + w[1] + w[2]) / 3
        nr = (w[1] - w[0]).cross(w[2] - w[0]).normalized()
        best = None
        for pn, tree in trees:
            h = tree.find_nearest(mid, 0.004)
            if h[0] is not None and abs(h[1].dot(nr)) > 0.98 and (best is None or h[3] < best[1]):
                best = (pn, h[3])
        if best is None:
            continue
        t = np.array([uv[i].uv[:] for i in lt.loops]) * n
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, n)
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        px, py = gx.ravel() + 0.5, gy.ravel() + 0.5
        den = (t[1][1] - t[2][1]) * (t[0][0] - t[2][0]) + (t[2][0] - t[1][0]) * (t[0][1] - t[2][1])
        if abs(den) < 1e-9:
            continue
        a = ((t[1][1] - t[2][1]) * (px - t[2][0]) + (t[2][0] - t[1][0]) * (py - t[2][1])) / den
        b = ((t[2][1] - t[0][1]) * (px - t[2][0]) + (t[0][0] - t[2][0]) * (py - t[2][1])) / den
        ok = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
        if not ok.any():
            continue
        a, b = a[ok], b[ok]
        pos = np.outer(a, w[0]) + np.outer(b, w[1]) + np.outer(1 - a - b, w[2])
        key, belt, i, s = keep[best[0]]
        u, v, _ = inverse(QUADS[belt, i, s], pos)
        c, r = belts[belt].cell(i, s, u, v)
        area = (w[1] - w[0]).cross(w[2] - w[0]).length / 2 / len(c)  # по площади: густота текселей у плит и мха разная
        np.add.at(belts[belt].all, (c, r), area)
        np.add.at(belts[belt].hit if key in MOSS else belts[belt].tex, (c, r), area if key in MOSS else 1)
        work.append((gx.ravel()[ok], gy.ravel()[ok], key, belt, c, r))
    pattern(belts)
    lin = {q: np.array(S.lin(code)[:3], np.float64) for q, (code, _) in art.colors.items()}
    tone = np.array([lin["stone"], lin["moss"], lin["mossD"]])
    # flat — чистый цвет квадрата, part — доля текселя под нарисованным мхом; ratio — смена тона выпуклых кусков целиком
    ratio, flat, part = np.ones((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32), np.zeros((n, n, 1), np.float32)
    base = np.ones((n, n, 3), np.float32)  # цвет детали без затенения: сколько в карте своей тени
    for gx, gy, key, belt, c, r in work:
        if key in MOSS:
            ratio[gy, gx] = lin["mossD" if key == "mossD" else "moss"] / lin[key]
            continue
        if key == "spot":
            continue  # ржавое пятно — накладка с редкими текселями: мох под ней, сверху не рисуется
        t = belts[belt].tone[c, r]
        on = t > 0
        flat[gy[on], gx[on]] = tone[t[on]]
        part[gy[on], gx[on]] = 1
        base[gy, gx] = lin[key]
    # покрытие всей развёртки — поля островов берут значение ближайшего острова
    full = np.zeros((n, n), bool)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(f"Art_{uid}_"):
            o.data.calc_loop_triangles()
            d = o.data.uv_layers.active.data
            for lt in o.data.loop_triangles:
                t = np.array([d[i].uv[:] for i in lt.loops]) * n
                x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
                x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, n)
                gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
                cr = [(t[(i + 1) % 3][0] - t[i][0]) * (gy - t[i][1]) - (t[(i + 1) % 3][1] - t[i][1]) * (gx - t[i][0]) for i in range(3)]
                full[y0:y1, x0:x1] |= (np.minimum.reduce(cr) >= 0) | (np.maximum.reduce(cr) <= 0)
    layers = [ratio, flat, part, base]
    for _ in range(4 * SS):  # поле острова — копия крайнего текселя, не среднее
        for ax, q in ((0, 1), (0, -1), (1, 1), (1, -1)):
            new = ~full & np.roll(full, q, ax)
            for arr in layers:
                arr[new] = np.roll(arr, q, ax)[new]
            full |= new

    def down(arr):
        return arr.reshape(size_px, SS, size_px, SS, -1).mean((1, 3))

    def read(path):
        img = bpy.data.images.load(path)
        img.colorspace_settings.name = "Non-Color"
        arr = np.empty(size_px * size_px * 4, np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        return arr.reshape(size_px, size_px, 4)[..., :3].astype(np.float64)

    k1 = down(part)
    c = read(png)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    shade = np.clip((c / down(base)).mean(-1, keepdims=True), 0, 1)
    shade = 1 - (1 - shade) * SHADE  # под мхом контуры камня не видны, от тени накладок остаётся лёгкий след
    paint = down(flat) / np.maximum(k1, 1e-6) * shade
    c = c * down(ratio) * (1 - k1) + paint * k1
    S._save_png(png, np.asarray(S.to_srgb(np.clip(c, 0, 1)), np.float32)[::-1])
    npath = os.path.join(X.TEXDIR, f"{uid}_normal.png")
    nm = read(npath) * (1 - k1) + np.array([0.5, 0.5, 1.0]) * k1  # на мхе нет выдавленных контуров камня
    S._save_png(npath, np.asarray(nm, np.float32)[::-1])
    side = np.sqrt(np.concatenate([b.tex[(b.tone > 0) & (b.hit == 0) & (b.tex > 0)] for b in belts])) / SS
    meta["moss_map"] = "d107_crab_moss.py"
    with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("D107_MOSS_OK", uid, "квадратов мха", [int((b.tone > 0).sum()) for b in belts], "тёмных", [int((b.tone == 2).sum()) for b in belts],
          "сторона квадрата, текселей: медиана %.1f, нижняя четверть %.1f" % (np.median(side), np.quantile(side, 0.25)))


main()
