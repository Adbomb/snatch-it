"""Стены каньона зон 1–4 «Свалка I–IV» по видео владельца (docs/LEVELS_VIDEO_SPEC.md §1–§4, §8-2): меши Blender.

Зона строится одной стороной — правой (грань стены на +X, глядит к оси); левая сторона — тот же меш, повёрнутый на
180° вокруг вертикали через центр зоны (x, z) → (−x, −48 − z) (§1.7). Профиль — ступени (грань X, верх Y, толщина
верхнего слоя), кладка — тона блоков по правилу зоны (`rows` / `strata` / `stagger`), дыры — углубления, подтёки —
генератор по статистике зоны (§x.4, правило доли подтёков §1.4), кочки, накладки, плато до края острова (§6.7),
торцы зоны с подтёками по верхним кромкам (§6.3). Деталь = цвет: зона 1 — 4 меша, 2 — 6, 3 — 4, 4 — 5 (накладки
цвета слоя слиты со слоем).

Вывод: assets/models/canyon/Canyon<N>_<Роль>.fbx (один меш на файл) и assets/models/canyon/canyon_walls.json —
манифест для кода (имя, зона, роль, цвет-цель кадра, MaterialVariant, центр и размер в локальных координатах зоны,
треугольники, статистика подтёков). Локальные координаты: x поперёк, y от верха пола зоны (y_f), z от входа в зону
(0 … −48). Привязка в коде: центр детали (S_N + …), левая сторона — поворот на π.
Запуск: blender --background --factory-startup --python scripts/blender/canyon_kit.py -- <репо> [зоны 1 2 3 4]
Зависит от canyon_mesh (та же папка), bpy, numpy.
"""

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canyon_mesh as C  # noqa: E402

ZL = 48.0  # длина зоны (MapLayout.ZoneSize)
Y_BOT = -2.0  # низ стен под полом (§0.4)
X_END = 257.0  # край острова (MapLayout.Island.maxX = SafeZone.halfX + Cliff.terrace + Cliff.outer)
PLATEAU_FINE = 30.0  # мелкая сетка плато у кромки, дальше — крупная
DEEP = 4  # глубже стольких блоков от поверхности кладка одним тоном (торцы)

# ---- числа зон (LEVELS_VIDEO_SPEC) ------------------------------------------------------------------------------

ZONES = {
    1: {  # §1.2–1.4, k = 1.43
        "b": 1.43,
        "parts": {1: ("Tone1", "471C01", "LegoSquaresDeep"), 2: ("Tone2", "2A0B00", "LegoSquaresDeep"),
                  3: ("Holes", "1D0200", "LegoSquaresDeep"), 4: ("Layer", "1F8A05", "LegoSquares")},
        # D84 п.7 (замер кадра f0118/f0124/f0128 против нашего, та же камера, кромка A): сплошная полоса в кадре
        # 3.34–4.12 н (медиана 3.57), у нас 3.95–4.03 при слое 3.8 → слой 3.4
        "tiers": [(40.0, 40.0, 3.4), (55.73, 75.7, 3.4), (128.66, 179.4, 3.4)],  # (грань X, верх Y, слой)
        "lip": 0.3,
        "share1": 0.45,
        # D84 п.7: доля подтёков в кадре 0.62–0.75 (медиана 0.655), у нас 0.75–0.76 при цели 0.67 → цель 0.58;
        # выемки в кадре медиана 1.4–3.4 н (p90 4.4–6.1), у нас 1.15–1.30 (p90 2.6–2.7) → 1–4 блока;
        # свес в кадре медиана 1.7–2.1 н, у нас 2.2–2.75 → длины 1 и 2 блока 0.6 / 0.4
        "drips": {"cover": 0.58, "widths": {1: 0.12, 2: 0.4, 3: 0.33, 4: 0.15},
                  "gaps": {1: 0.3, 2: 0.35, 3: 0.2, 4: 0.15}, "deep": {1: 0.6, 2: 0.4}},
        "bumps": 0.16,
        "holes": {"per100": 2.45, "sizes": [((1, 1), 0.85), ((2, 1), 0.1), ((1, 2), 0.05)]},
        "patches": [1, 1, 1],  # на грань яруса (1–2 на сторону зоны у стены 1)
    },
    2: {  # §2.2–2.4, k = 1.384
        "b": 0.692,
        # D84 п.7: оранжевые стены. Кадр видео f0293/f0296/f0298 (нижняя стена): медиана 6B1B00–6E1D00, оттенок
        # 15.1–15.8°; у нас 821F09, 10.9° (тона в кадре 1°, кромка 13°). Поправка кадра у нас (подгонка по нижней
        # стене): кадр = 0.855·R + 9, 0.747·G + 8, B ≈ 11. Цели кадра: кромка — оттенок 21°, тона A/B/C — 19/17/14.5°,
        # яркость тонов 1.05 / 0.92 / 0.73 кромки (тёмных пятен темнее 0.75 местной медианы: видео 102–119, у нас было
        # 308, по перекраске кадра станет ≈ 117). Было ToneA 9E1000, ToneB 820500, ToneC 660100, Edge 982800.
        # Сверка в Studio Play (2026-12-05): стена в кадре на 16–19 краснее видео не дотягивала — R тонов и кромки +21
        # (стена ±11 к видео). Цвет — свойство части, меши не пересобираются.
        "parts": {1: ("ToneA", "982900", "LegoSquaresDeep"), 2: ("ToneB", "8C1F00", "LegoSquaresDeep"),
                  3: ("ToneC", "771300", "LegoSquaresDeep"), 4: ("Sand", "B05510", "LegoSquaresDeep"),
                  5: ("Holes", "3C0500", "LegoSquaresDeep"), 6: ("Edge", "8C2900", "LegoSquaresDeep")},
        "shares": (0.25, 0.45, 0.30),
        "lip": 0.35,
        "holes": {"per100": 1.35, "sizes": [((1, 1), 1.0)], "tiers": 4},
        "sand": 2,
    },
    3: {  # §3.2–3.4, k = 4/3; блок кладки 2.67, шаг подтёков и дыр 1.33
        "b": 8 / 3,
        "parts": {1: ("Light", "450C10", "LegoSquaresDeep"), 2: ("Dark", "3A090C", "LegoSquaresDeep"),
                  3: ("Holes", "1D0000", "LegoSquaresDeep"), 4: ("Layer", "A45494", "LegoSquares")},
        "tiers": [(40.0, 39.3, 2.6), (58.67, 78.7, 2.6), (77.33, 117.3, 2.6)],
        "lip": 0.4,
        # пласты грани 1 снизу вверх (§3.3): тёмные швы, остальное светлое
        "dark": [(6.7, 7.7), (12.2, 13.2), (16.7, 21.3), (24.0, 25.3), (30.0, 31.7)],
        "drips": {"widths": {1: 0.6, 2: 0.22, 3: 0.12, 4: 0.06}, "gaps": {1: 0.2, 2: 0.35, 3: 0.3, 4: 0.15},
                  "deep": {1: 0.3, 2: 0.45, 3: 0.25}},
        "bumps": 0.33,
        "holes": {"per100": 1.8, "sizes": [((1, 1), 1.0)]},
        "patch_area": 356.0,
    },
    4: {  # §4.2–4.4, k = 4/3 (допущение)
        "b": 2 / 3,
        "parts": {1: ("Dark", "0C001C", "LegoSquaresDeep"), 2: ("Mid", "160025", "LegoSquaresDeep"),
                  3: ("Light", "220225", "LegoSquaresDeep"), 4: ("Holes", "040018", "LegoSquaresDeep"),
                  5: ("Moss", "172B1B", "LegoSquares")},
        "tiers": [(40.0, 37.33, 2.67), (54.67, 70.67, 2.67), (69.33, 102.67, 2.67)],
        "lip": 0.3,
        "row": 4.0,
        "cycle": (1, 2, 3, 2),  # тёмный, средний, светлый, средний (снизу вверх)
        "drips": {"cover": 0.5, "widths": {2: 0.25, 3: 0.35, 4: 0.3, 6: 0.1}, "gaps": {2: 0.2, 3: 0.35, 4: 0.3, 5: 0.15},
                  "deep": {2: 0.3, 3: 0.35, 4: 0.25, 5: 0.1}},
        "holes": {"per100": 2.5, "sizes": [((1, 2), 0.55), ((1, 3), 0.45)]},
        "moss_per100": 0.75,
    },
}


def choice(rng, table):
    keys = list(table)
    p = np.array([table[k] for k in keys], float)
    return keys[rng.choice(len(keys), p=p / p.sum())]


def hash01(*arrs):
    h = np.full(np.shape(arrs[0]), 1469598103934665603, np.uint64)
    for a in arrs:
        h = (h ^ (np.asarray(a).astype(np.int64).astype(np.uint64) + np.uint64(0x9E3779B9))) * np.uint64(1099511628211)
        h ^= h >> np.uint64(29)
    return (h >> np.uint64(11)).astype(np.float64) / float(1 << 53)


# ---- подтёки ----------------------------------------------------------------------------------------------------


def drip_profile(rng, w, deep, alt=None):
    d = alt if alt is not None else choice(rng, deep)
    prof = [d] * w
    if w >= 3:
        for i in (0, w - 1):
            if rng.random() < 0.5:
                prof[i] = max(1, d - 1)
    elif w == 2 and d > 1 and rng.random() < 0.4:
        prof[rng.integers(2)] = d - 1
    return prof


def drip_run(rng, lens, q, spec, cover=None, alternate=None, tries=600):
    """Глубины подтёков по колонкам кромки (в шагах q). lens — длины колонок, spec — widths/gaps/deep.
    cover — цель доли длины под подтёками (правило §1.4: свисание ≥ полблока; у нас все подтёки ≥ 1 шага).
    alternate — (короткий, длинный): длины чередуются (§2.4)."""
    n = len(lens)
    lens = np.asarray(lens)
    best, best_err = None, 9.0
    for _ in range(tries):
        cols = np.zeros(n, int)
        pos = int(rng.integers(0, 3))
        k = 0
        while pos < n:
            w = choice(rng, spec["widths"])
            alt = alternate[k % 2] if alternate else None
            prof = drip_profile(rng, w, spec.get("deep", {1: 1}), alt)
            cols[pos : pos + w] = prof[: n - pos]
            pos += w + choice(rng, spec["gaps"])
            k += 1
        if cover is None:
            return cols
        cov = float(lens[cols > 0].sum() / lens.sum())
        err = abs(cov - cover)
        if err < best_err:
            best, best_err = cols, err
        if err <= 0.02:
            break
    return best


def drip_stats(cols, lens, qd):
    """Доля, медианы длины (наибольшее свисание подтёка), ширины и выемок — в стадах."""
    lens = np.asarray(lens)
    runs, gaps = [], []
    i, n = 0, len(cols)
    while i < n:
        j = i
        on = cols[i] > 0
        while j < n and (cols[j] > 0) == on:
            j += 1
        if on:
            runs.append((lens[i:j].sum(), cols[i:j].max() * qd))
        elif i > 0 and j < n:
            gaps.append(lens[i:j].sum())
        i = j
    cov = float(lens[cols > 0].sum() / lens.sum())
    return {"cover": round(cov, 3), "drips": len(runs),
            "len_med": round(float(np.median([r[1] for r in runs])), 2) if runs else 0,
            "len_max": round(float(max([r[1] for r in runs], default=0)), 2),
            "width_med": round(float(np.median([r[0] for r in runs])), 2) if runs else 0,
            "gap_med": round(float(np.median(gaps)), 2) if gaps else 0,
            "gap_min": round(float(min(gaps, default=0)), 2), "gap_max": round(float(max(gaps, default=0)), 2)}


def lattice(a0, a1, q):
    """Колонки шага q от a0 к a1 (последняя неполная): границы и длины."""
    n = int(math.ceil((a1 - a0) / q - 1e-6))
    edges = [a0 + i * q for i in range(n)] + [a1]
    return edges, np.diff(edges)


# ---- построитель -----------------------------------------------------------------------------------------------


class Wall:
    def __init__(self, zone, steps, b, lip):
        """steps — [(F, T, layer, kind)]: грань X для y ∈ (T_prev, T], верхний слой толщиной layer; kind —
        tier (ярус с подтёками и кочками), lip (пласт: кромка-полоса), flat (без слоя)."""
        self.zone, self.steps, self.b, self.lip = zone, steps, b, lip
        self.feats = []  # (box, mat, mode)
        self.ex, self.ey, self.ez = [], [], []
        self.stats = []

    def F(self, i):
        return self.steps[i][0]

    def T(self, i):
        return self.steps[i][1]

    def S(self, i):
        return self.steps[i][1] - self.steps[i][2]

    def Tprev(self, i):
        return self.steps[i - 1][1] if i > 0 else Y_BOT

    def Fnext(self, i):
        return self.steps[i + 1][0] if i + 1 < len(self.steps) else X_END

    def add(self, x0, x1, y0, y1, z0, z1, m, mode):
        self.ex += [x0, x1]
        self.ey += [y0, y1]
        self.ez += [z0, z1]
        self.feats.append(((x0, x1, y0, y1, z0, z1), m, mode))

    def base_edges(self, xq, yq_rows):
        b = self.b
        xs = [self.F(0) - self.lip - b, X_END]
        for i in range(len(self.steps)):
            f, fn = self.F(i), self.Fnext(i)
            xs += [f - self.lip, f]
            top = min(fn, f + PLATEAU_FINE) if i == len(self.steps) - 1 else fn
            e, _ = lattice(f, top, xq)
            xs += e
            if i == len(self.steps) - 1:
                xs += list(np.arange(top, X_END, 20.0))
        ys = [Y_BOT] + yq_rows
        for i in range(len(self.steps)):
            ys += [self.T(i), self.S(i)]
        zs, _ = lattice(-ZL, 0.0, b)
        self.ex += xs
        self.ey += ys
        self.ez += list(zs)

    def build(self, tone_fn, layer_m):
        g = C.Grid(self.ex, self.ey, self.ez)
        X, Y, Z = g.centers()
        Ts = np.array([s[1] for s in self.steps])
        Fs = np.array([s[0] for s in self.steps])
        idx = np.clip(np.searchsorted(Ts, Y), 0, len(Ts) - 1)
        solid = (X >= Fs[idx]) & (Y <= Ts[-1]) & (X <= X_END)
        # расстояние до поверхности профиля (в сечении x–y)
        x2, y2 = np.meshgrid(g.c[0], g.c[1], indexing="ij")
        dist = np.full(x2.shape, 1e9)
        for i in range(len(self.steps)):
            f, t, tp, fn = self.F(i), self.T(i), self.Tprev(i), self.Fnext(i)
            dy = np.maximum(np.maximum(tp - y2, y2 - t), 0)
            dist = np.minimum(dist, np.hypot(x2 - f, dy))
            dx = np.maximum(np.maximum(f - x2, x2 - fn), 0)
            dist = np.minimum(dist, np.hypot(dx, y2 - t))
        deep = np.broadcast_to((dist > DEEP * self.b)[:, :, None], X.shape)
        g.mat[:] = np.where(solid, tone_fn(X, Y, Z, idx, deep), 0)
        # верхний слой по верху каждой ступени (с выступом lip у грани)
        for i in range(len(self.steps)):
            if self.steps[i][2] <= 0:
                continue
            b = g.box(self.F(i) - self.lip, self.Fnext(i), self.S(i), self.T(i), -ZL, 0.0)
            g.paint(b, layer_m, "set")
        for box, m, mode in self.feats:
            g.paint(g.box(*box), m, mode)
        self.grid = g
        return g

    # -- признаки --

    def drips_face(self, rng, i, m, q, qd, spec, cover=None, alternate=None, protrude=True, depth=None):
        """Подтёки с грани ступени i вдоль z (колонки шага q, глубина шагами qd ниже низа слоя)."""
        edges, lens = lattice(-ZL, 0.0, q)
        cols = drip_run(rng, lens, q, spec, cover, alternate)
        f, s = self.F(i), self.S(i)
        room = s - max(self.Tprev(i), 0.0) - qd
        x0 = f - self.lip if protrude else f
        for j, d in enumerate(cols):
            d = min(d, int(room // qd)) if depth is None else min(d, depth)
            if d > 0:
                self.add(x0, f + q, s - d * qd, s, edges[j], edges[j + 1], m, "set")
        st = drip_stats(cols, lens, qd)
        st.update({"edge": "face", "step": i, "x": f, "y": s})
        self.stats.append(st)
        return cols

    def drips_caps(self, rng, i, m, q, qd, spec, cover=None, alternate=None, reach=None):
        """Подтёки по верхним кромкам торцов зоны (z = 0 и z = −48), заподлицо (торец упирается в соседнюю зону)."""
        f = self.F(i)
        fn = min(self.Fnext(i), f + (reach or PLATEAU_FINE)) if i == len(self.steps) - 1 else self.Fnext(i)
        edges, lens = lattice(f, fn, q)
        s = self.S(i)
        room = s - max(self.Tprev(i), 0.0) - qd
        for zc in (0.0, -ZL):
            cols = drip_run(rng, lens, q, spec, cover, alternate)
            for j, d in enumerate(cols):
                d = min(d, int(room // qd))
                if d > 0:
                    z0, z1 = (zc - self.b, zc) if zc == 0.0 else (zc, zc + self.b)
                    self.add(edges[j], edges[j + 1], s - d * qd, s, z0, z1, m, "paint")

    def bumps(self, rng, i, m, q, prob, heights, rows=2):
        """Кочки — кубики слоя на верху ступени у кромки."""
        f = self.F(i)
        zedges, _ = lattice(-ZL, 0.0, q)
        zedges = list(zedges)
        t = self.T(i)
        for j in range(len(zedges) - 1):
            for r in range(rows):
                if rng.random() < prob * (1.0 if r == 0 else 0.5):
                    h = choice(rng, heights)
                    x0 = f + r * q
                    self.add(x0, x0 + q, t, t + h, zedges[j], zedges[j + 1], m, "add")

    def holes(self, rng, i, m, qx, qy, ybase, per100, sizes, depth, z_q=None, avoid=0.0):
        """Выемки на грани ступени i: прямоугольники sizes ((w, h) в шагах, вес), без рядов (между дырами ≥ 1 шаг)."""
        z_q = z_q or qx
        f, s = self.F(i), self.S(i)
        y0 = max(self.Tprev(i), 0.0) + qy * 0.5
        y1 = s - avoid
        if y1 - y0 < qy * 2:
            return 0
        area = ZL * (y1 - y0)
        n = int(round(per100 * area / 100.0))
        taken = []
        placed = 0
        for _ in range(n * 30):
            if placed >= n:
                break
            (w, h) = choice(rng, dict(sizes))
            zi = int(rng.integers(0, int(ZL / z_q) - w))
            yi = int(rng.integers(0, max(1, int((y1 - y0) / qy) - h)))
            ok = all(zi + w + 1 <= a or a + aw + 1 <= zi or yi + h + 1 <= c or c + ch + 1 <= yi
                     for a, aw, c, ch in taken)
            if not ok:
                continue
            taken.append((zi, w, yi, h))
            yy = ybase(yi, y0)
            z1 = -zi * z_q
            self.add(f, f + depth, yy, yy + h * qy, z1 - w * z_q, z1, m, "carve")
            placed += 1
        return placed

    def patch(self, i, m, z1, y0, w, h, protrude, z_q, qy):
        f = self.F(i)
        self.add(f - protrude, f, y0, y0 + h * qy, z1 - w * z_q, z1, m, "add")


def finish(zone, wall, grid, parts, out_dir):
    names = {k: f"Canyon{zone}_{v[0]}" for k, v in parts.items()}
    quads = C.faces(grid, skip={(1, -1)})
    polys = C.polygons(quads)
    objs = C.build_objects(polys, names)
    data = []
    for k, ob in objs.items():
        role, color, variant = parts[k]
        path = os.path.join(out_dir, f"{ob.name}.fbx")
        C.export_fbx([ob], path)
        c, s = C.game_bounds(ob)
        data.append({"name": ob.name, "file": f"assets/models/canyon/{ob.name}.fbx", "zone": zone, "side": "R",
                     "role": role, "color": color, "material": "Plastic", "variant": variant,
                     "center": [round(float(v), 3) for v in c], "size": [round(float(v), 3) for v in s],
                     "tris": C.tris(ob)})
        print(f"MESH {ob.name} tris={C.tris(ob)} size={np.round(s, 1).tolist()}")
    return data, objs


# ---- зоны --------------------------------------------------------------------------------------------------------


def zone1(rng):
    Z = ZONES[1]
    b = Z["b"]
    steps = [(f, t, l, "tier") for f, t, l in Z["tiers"]]
    w = Wall(1, steps, b, Z["lip"])
    # ряды по 1.43 от низа плиты вниз (у каждого яруса свои; диапазоны ярусов не пересекаются)
    rows = []
    for i in range(3):
        s, lo = w.S(i), w.Tprev(i)
        rows += list(np.arange(s, lo, -b))
    w.base_edges(b, rows)
    # кирпичи: по z длиной 1–4 блока (таблица на ряд), по x — 2 блока со сдвигом через ряд (торцы)
    ncol = int(math.ceil(ZL / b))
    tab = np.zeros((97, ncol), int)
    for r in range(97):
        j, k = 0, 0
        while j < ncol:
            L = choice(rng, {1: 0.35, 2: 0.35, 3: 0.2, 4: 0.1})
            tab[r, j : j + L] = k
            j += L
            k += 1

    def tone(X, Y, Zc, idx, deep):
        Ss = np.array([w.S(i) for i in range(3)])
        Fs = np.array([w.F(i) for i in range(3)])
        row = np.floor((Ss[idx] - Y) / b).astype(int)
        zc = np.clip(np.floor(-Zc / b).astype(int), 0, ncol - 1)
        brick = tab[row % 97, zc]
        xb = np.floor((X - Fs[idx]) / (2 * b) + 0.5 * (row % 2)).astype(int)
        h = hash01(idx, row, brick, xb)
        m = np.where(h < Z["share1"], 1, 2)
        return np.where(deep, 2, m)

    d = Z["drips"]
    for i in range(3):
        w.drips_face(rng, i, 4, b, b, d, cover=d["cover"])
        w.drips_caps(rng, i, 4, b, b, d, cover=d["cover"])
        w.bumps(rng, i, 4, b, Z["bumps"], {b: 1.0})
        w.holes(rng, i, 3, b, b, lambda yi, y0, i=i: w.S(i) - 3 * b - (yi + 1) * b, Z["holes"]["per100"],
                Z["holes"]["sizes"], b, avoid=3 * b)
    # зелёные накладки — кучки блоков цвета плиты (2.9–7.1 × 1.4–4.3), по одной на ярус
    for i, n in enumerate(Z["patches"]):
        for _ in range(n):
            wd, ht = int(rng.integers(2, 6)), int(rng.integers(1, 4))
            z1 = -b * int(rng.integers(2, int(ZL / b) - wd - 2))
            top = w.S(i) - 4 * b
            lo = max(w.Tprev(i), 0.0) + 2 * b
            if top - lo < ht * b:
                continue
            y0 = top - b * int(rng.integers(0, int((top - lo) / b) - ht + 1)) - ht * b
            w.patch(i, 4, z1, y0, wd, ht, 0.4, b, b)
            w.patch(i, 4, z1 - b, y0 + ht * b, max(1, wd - 2), 1, 0.4, b, b)  # верхний ряд кучки уже
    return w, tone


def zone2(rng):
    Z = ZONES[2]
    q = Z["b"]
    lip = Z["lip"]
    # нижняя стена: пласты с отступами 0.45 на сильных кромках (11.5, 29.1, 33.2), кромка уступа 1 — 40 (§2.2)
    steps = [(40.0, 11.5, 1.4, "lip"), (40.45, 29.1, 1.4, "lip"), (40.9, 33.2, 1.4, "lip"), (41.4, 40.0, 2.1, "tier")]
    # средняя стена: 9 пластов 40 → 79, отступ 1.0 на пласт (≈ 70°), уступ 2 на 82 (X 56 → 69)
    hm = (79.0 - 40.0) / 9
    for i in range(9):
        steps.append((47.0 + i * 1.0, 40.0 + (i + 1) * hm, 1.4, "lip"))
    steps.append((56.0, 82.0, 2.1, "tier"))
    # верхняя стена 69 → 72, 82 → 108 (кромка каньона), 6 пластов
    hu = (108.0 - 82.0) / 6
    for i in range(6):
        steps.append((69.0 + i * 0.6, 82.0 + (i + 1) * hu, 2.1 if i == 5 else 1.4, "tier" if i == 5 else "lip"))
    w = Wall(2, steps, q, lip)
    # внутренние кромки нижней стены без отступа (полоса-кромка с выступом)
    inner = [9.1, 13.7, 16.5, 18.4, 21.2, 25.5]
    strata = sorted(set([s[1] for s in steps] + inner))
    ys = list(strata)
    for e in inner:
        i = int(np.searchsorted([s[1] for s in steps], e))
        f = w.F(i)
        band = q * int(rng.integers(1, 3))
        w.add(f - lip, f + q, e - band, e, -ZL, 0.0, 6, "set")
        ys.append(e - band)
    w.base_edges(q, ys)
    sh = Z["shares"]
    strata_arr = np.array(strata)
    ncol = int(math.ceil(ZL / q))
    tab = np.zeros((len(strata) + 1, ncol), int)
    for r in range(len(strata) + 1):
        j, k = int(rng.integers(0, 4)), 0
        tab[r, :j] = -1
        while j < ncol:
            L = choice(rng, {4: 0.4, 7: 0.35, 8: 0.25})
            tab[r, j : j + L] = k
            j += L
            k += 1

    def tone(X, Y, Zc, idx, deep):
        row = np.searchsorted(strata_arr, Y)
        zc = np.clip(np.floor(-Zc / q).astype(int), 0, ncol - 1)
        brick = tab[np.clip(row, 0, len(strata)), zc]
        xb = np.floor((X - 40.0) / (6 * q) + 0.5 * (row % 2)).astype(int)
        h = hash01(row, brick, xb)
        m = np.where(h < sh[0], 1, np.where(h < sh[0] + sh[1], 2, 3))
        return np.where(deep, 2, m)

    # подтёки: уступы и кромка каньона — от кромки 4.7–5.4, чередуются короткий / длинный; пласты — 3.7–4.2 (§2.4)
    ledge = {"widths": {2: 0.5, 3: 0.5}, "gaps": {4: 0.3, 5: 0.45, 6: 0.25}}
    strat = {"widths": {1: 0.4, 2: 0.6}, "gaps": {2: 0.15, 3: 0.25, 4: 0.3, 5: 0.15, 7: 0.15}}
    for i, (f, t, layer, kind) in enumerate(steps):
        if kind == "tier":
            w.drips_face(rng, i, 6, q, q, ledge, alternate=(3, 5))
            w.drips_caps(rng, i, 6, q, q, ledge, alternate=(3, 5))
        else:
            w.drips_face(rng, i, 6, q, q, strat, alternate=(3, 4))
    for e in inner:
        i = int(np.searchsorted([s[1] for s in steps], e))
        f = w.F(i)
        edges, lens = lattice(-ZL, 0.0, q)
        cols = drip_run(rng, lens, q, strat, alternate=(3, 4))
        band_lo = e - 2 * q
        room = int((e - 2 * q - max(w.Tprev(i), 0.0)) // q) - 1
        for j, d in enumerate(cols):
            d = min(d, room)
            if d > 0:
                w.add(f - lip, f + q, band_lo - d * q, band_lo + q, edges[j], edges[j + 1], 6, "set")
    # дыры 0.7 × 0.7 (1 шаг), 0.9–1.8 на 100 н² — только на нижней стене (ярусы 1–4, как detail в CanyonThemes).
    # D84 п.7: пятна темнее 0.6 местной медианы на нижней стене — видео 36–40, у нас 35 (равно); на средней видео
    # 0–2, у нас 6 → на средней и верхней стене дыр нет (всего дыр на сторону 58 → 23, в 2.5 раза меньше)
    for i in range(Z["holes"]["tiers"]):
        w.holes(rng, i, 5, q, q, lambda yi, y0: y0 + yi * q, Z["holes"]["per100"], Z["holes"]["sizes"], q,
                avoid=(3 if steps[i][3] == "tier" else 1) * q)
    # светлые песочные блоки 1.4 × 2.8–4.2, 1–2 на сторону, на нижней стене
    for k in range(Z["sand"]):
        i = int(rng.integers(0, 3))
        L = int(rng.integers(4, 7))
        z1 = -q * int(rng.integers(3, int(ZL / q) - L - 3))
        y0 = max(w.Tprev(i), 0.0) + q * int(rng.integers(1, max(2, int((w.S(i) - max(w.Tprev(i), 0)) / q) - 4)))
        w.patch(i, 4, z1, y0, L, 2, 0.3, q, q)
    return w, tone


def zone3(rng):
    Z = ZONES[3]
    q = Z["b"] / 2  # полублок 1.33: дыры, подтёки, кочки
    steps = [(f, t, l, "tier") for f, t, l in Z["tiers"]]
    w = Wall(3, steps, Z["b"], Z["lip"])
    ys = []
    for i in range(3):
        base = max(w.Tprev(i), 0.0)
        for a, c in Z["dark"]:
            if base + c < w.S(i):
                ys += [base + a, base + c]
        ys += list(np.arange(w.S(i), base, -q))
    w.base_edges(q, ys)
    dark = Z["dark"]

    def tone(X, Y, Zc, idx, deep):
        base = np.array([max(w.Tprev(i), 0.0) for i in range(3)])[idx]
        rel = Y - base
        m = np.ones(X.shape, np.int16)
        for a, c in dark:
            m[(rel >= a) & (rel <= c)] = 2
        return np.where(deep, 1, m)

    d = Z["drips"]
    for i in range(3):
        w.drips_face(rng, i, 4, q, q, d, depth=3)
        w.drips_caps(rng, i, 4, q, q, d)
        w.bumps(rng, i, 4, q, Z["bumps"], {q / 2: 0.5, q: 0.5})
        w.holes(rng, i, 3, q, q, lambda yi, y0, i=i: w.S(i) - 4 * q - (yi + 1) * q, Z["holes"]["per100"],
                Z["holes"]["sizes"], q, avoid=4 * q)
        # розовые накладки 2.7–5.3 × 1.3–2.7, «Т» 4 × 1.3 с ножкой 1.3 × 0.7; 1 на 356 н² грани
        area = ZL * (w.S(i) - max(w.Tprev(i), 0.0))
        for _ in range(max(1, int(round(area / Z["patch_area"])))):
            wd = int(rng.integers(2, 5))
            ht = int(rng.integers(1, 3))
            z1 = -q * int(rng.integers(2, int(ZL / q) - wd - 2))
            lo, top = max(w.Tprev(i), 0.0) + q, w.S(i) - 6 * q
            y0 = lo + q * int(rng.integers(0, max(1, int((top - lo) / q) - ht)))
            if rng.random() < 0.35:  # «Т»
                w.patch(i, 4, z1, y0, 3, 1, 0.4, q, q)
                w.add(w.F(i) - 0.4, w.F(i), y0 - q / 2, y0, z1 - 2 * q, z1 - q, 4, "add")
            else:
                w.patch(i, 4, z1, y0, wd, ht, 0.4, q, q)
    return w, tone


def zone4(rng):
    Z = ZONES[4]
    q = Z["b"]
    steps = [(f, t, l, "tier") for f, t, l in Z["tiers"]]
    w = Wall(4, steps, q, Z["lip"])
    ys = []
    for i in range(3):
        base = max(w.Tprev(i), 0.0)
        ys += list(np.arange(base, w.T(i), Z["row"]))
        ys += list(np.arange(w.S(i), base, -q))[:8]
    ys += [-Z["row"] / 2]
    w.base_edges(q, ys)
    cyc = np.array(Z["cycle"])

    def tone(X, Y, Zc, idx, deep):
        base = np.array([max(w.Tprev(i), 0.0) for i in range(3)])[idx]
        row = np.floor((Y - base) / Z["row"]).astype(int)
        m = cyc[row % 4]
        m = np.where(row < 0, 1, m)
        return np.where(deep, 2, m)

    d = Z["drips"]
    for i in range(3):
        w.drips_face(rng, i, 5, q, q, d, cover=d["cover"])
        w.drips_caps(rng, i, 5, q, q, d, cover=d["cover"])
        w.holes(rng, i, 4, q, q, lambda yi, y0: y0 + yi * q, Z["holes"]["per100"], Z["holes"]["sizes"], q,
                avoid=6 * q)
        # пятна мха «Т»: полоса 4 × 1.33 и выступ 1.33 × 0.67 сверху или снизу (0.7–0.8 на 100 н²)
        area = ZL * (w.S(i) - max(w.Tprev(i), 0.0))
        for _ in range(int(round(Z["moss_per100"] * area / 100))):
            z1 = -q * int(rng.integers(2, int(ZL / q) - 8))
            lo, top = max(w.Tprev(i), 0.0) + q, w.S(i) - 7 * q
            y0 = lo + q * int(rng.integers(1, max(2, int((top - lo) / q) - 3)))
            w.patch(i, 5, z1, y0, 6, 2, 0.3, q, q)
            zn = z1 - q * int(rng.integers(1, 4))
            if rng.random() < 0.5:
                w.add(w.F(i) - 0.3, w.F(i), y0 + 2 * q, y0 + 3 * q, zn - 2 * q, zn, 5, "add")
            else:
                w.add(w.F(i) - 0.3, w.F(i), y0 - q, y0, zn - 2 * q, zn, 5, "add")
    return w, tone


BUILDERS = {1: (zone1, 4), 2: (zone2, 6), 3: (zone3, 4), 4: (zone4, 5)}


def run(repo, zones):
    out_dir = os.path.join(repo, "assets", "models", "canyon")
    man_path = os.path.join(out_dir, "canyon_walls.json")
    manifest = {"about": "Стены каньона зон 1–4 (LEVELS_VIDEO_SPEC §8-2). Меш — правая сторона; левая — тот же меш, "
                         "повёрнутый на 180° вокруг Y через центр зоны: (x, z) → (−x, −48 − z). Координаты локальные: "
                         "x поперёк, y от верха пола зоны (MapLayout.Heights.Path), z от входа в зону (0 … −48). "
                         "color — цель в кадре видео (калибровка §0.3), а не итог материала.",
                "meshes": [], "drips": {}}
    if os.path.exists(man_path):
        with open(man_path, encoding="utf-8") as f:
            old = json.load(f)
        manifest["meshes"] = [m for m in old.get("meshes", []) if m["zone"] not in zones]
        manifest["drips"] = {k: v for k, v in old.get("drips", {}).items() if int(k) not in zones}
    for zone in zones:
        C.reset()
        rng = np.random.default_rng(1000 + zone)
        fn, layer_m = BUILDERS[zone]
        wall, tone = fn(rng)
        grid = wall.build(tone, layer_m)
        print(f"ZONE {zone} grid={grid.shape}")
        data, _ = finish(zone, wall, grid, ZONES[zone]["parts"], out_dir)
        manifest["meshes"] += data
        manifest["drips"][str(zone)] = wall.stats
        for st in wall.stats:
            print("DRIPS", zone, st)
    manifest["meshes"].sort(key=lambda m: (m["zone"], m["name"]))
    C.write_json(man_path, manifest)
    print("KIT_OK", man_path)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    repo = os.path.abspath(argv[0]) if argv else os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    zs = [int(a) for a in argv[1:]] or [1, 2, 3, 4]
    run(repo, zs)
