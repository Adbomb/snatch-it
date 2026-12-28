"""Новый пёс (D142 п. 13): шерсть прядями и клоками. Форма, поза, броня, части и точки вращения — из dog2_flex.py, меняется мех.

Краска: каждая прядь — свой мазок: корень на поверхности, путь вдоль роста шерсти по граням (через рёбра, без швов), острый
конец. Пряди пишутся снизу вверх: верхние ложатся на корни нижних, под каждой — тень. Тон берётся на прядь целиком (тигровый
узор в точке корня), поэтому край полосы рвётся по концам прядей, а не «пилой». Всё пишется в одну картинку: у каждой меховой
грани своё место в ней (атрибут углов fur_uv), материал читает оттуда цвет и высоту. Это делает after() — после удаления
невидимых граней и до закрепления рисунка (freeze); boss2_export.py зовёт её сам.
Клоки (tufts): гранёные клинья внахлёст там, где мех выходит из-под брони и ремней, и по низу бедра; корень утоплен, середина и
кончик ложатся на тело лучом; клок, задевший броню, короче или его нет.

Запуск — как у dog2_flex.py; запекание — boss2_export.py -- dog2_fur bake <карта> [ss] | dog2_fur join.
Окружение: FUR_PX — точек картинки на стад листа (по умолчанию 80; для проб 50).
Зависит от: dog2_flex.py, dog2.py, boss_parts2.py, art_style.py, numpy.
"""

import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as D  # noqa: E402
import dog2_flex as X  # noqa: E402
from dog2 import BODY, FUR, KIT, RING, S, SIDES, lift  # noqa: E402
from dog2_flex import EMIT, FLAT_UV, GLOW, GLOW_LEVEL, LIFT, MAPS, POSES, RIG, SIZE, V, cycles  # noqa: E402,F401

NAME = "Boss1Dog2Fur"
UV_BOOST = dict.fromkeys((*FUR, "lipG"), 1.25)  # меху — больше места в карте: пряди тоньше прочего рисунка
D_COLORS = D.colors

KP = 0.0168  # студов в точке листа
PX = float(os.environ.get("FUR_PX", 80))
#        тёмный       средний   основа    светлый (верхние грани, концы)
PAL = {"trunk": ("1A130F", "30221A", "4B3527", "654836"), "arm": ("1B1411", "33251B", "503929", "6B4C39"),
       "elbow": ("2A1D16", "402D21", "553D2E", "6E503B"), "thigh": ("1A130F", "30221A", "4B3527", "624635"),
       "shin": ("1E1612", "36261C", "4E3828", "664A36"), "foot": ("2E2018", "422E21", "583E2D", "6C4D38"),
       "head": ("1B1410", "33241B", "5A4030", "72523C"), "brow": ("1B1410", "33241B", "5A4030", "72523C"), "muzzle": ("2A1E17", "3D2B20", "543C2D", "684A39"),
       "ear": ("1C1511", "2E2219", "443127", "5C4132"), "fore": ("261913", "3C291D", "533A2A", "674734"),
       "tail": ("20160F", "38271C", "4E3828", "624634")}
#        длина (от, до), ширина (от, до), сила прядей, рельеф
STRAND = {"trunk": ((0.75, 2.2), (0.26, 0.6)), "arm": ((0.7, 1.85), (0.24, 0.52)), "elbow": ((0.6, 1.0), (0.2, 0.34)),
        "thigh": ((0.8, 1.55), (0.26, 0.48)), "shin": ((0.7, 1.3), (0.24, 0.42)), "foot": ((0.55, 0.95), (0.19, 0.32)),
        "head": ((0.42, 0.8), (0.15, 0.28)), "brow": ((0.65, 1.15), (0.2, 0.36)), "muzzle": ((0.45, 0.8), (0.14, 0.26)), "ear": ((0.5, 0.95), (0.15, 0.28)),
        "fore": ((0.45, 0.8), (0.13, 0.24)), "tail": ((0.45, 0.8), (0.13, 0.24)), "lock": ((0.45, 0.85), (0.15, 0.27))}
KEYS = (*FUR, "lipG")
ACCENT = {"brow": 0.2, "muzzle": 0.08, "foot": 0.06, "head": 0.26, "ear": 0.18, "elbow": 0.22, "shin": 0.25}  # доля ярких прядей


def colors(a):
    D_COLORS(a)
    for k in KEYS:  # ровная основа без контуров; рисунок подставит after()
        a.paint(k, a.colors[k][0], rings={**RING, "no_ring": True})
    fur = {"shadow": (0.2, 0.125, 0.095), "reach": 0.5, "power": 1.6, "edge": 0.042, "rim": 0.8, "light": 1.85}
    a.finish["own"].update({k: fur for k in FUR})
    a.finish["own"]["lipG"] = {**fur, "reach": 0.3}


# ── клоки: гранёные клинья внахлёст там, где мех выходит из-под брони, и по краям масс ─────────────────────────
def world(p):
    return Vector((p[0] * KP, (p[1] - 1570) * KP, (1060 - p[2]) * KP))


def way(d):
    return Vector((d[0], d[1], -d[2])).normalized()


LOCKS, HARD = [], []
MARK, RND = [], random.Random(7)  # MARK — (точка, fur_t, fur_r) вершин клоков


class Skin:
    """Меховая поверхность части: луч снаружи находит, куда ложится клок."""

    def __init__(self, a, group):
        self.trees = [BVHTree.FromBMesh(bm) for bm, key, _, g in a.parts if g == group and key.startswith("fur") and not key.startswith("furD")]

    def drop(self, p, n, up=1.4, deep=3.0):
        best = None
        for t in self.trees:
            hit = t.ray_cast(p + n * up, -n, deep)
            if hit[0] is not None and (best is None or hit[3] < best[3]):
                best = hit
        return best


def lock(a, skin, key, p, n, d, ln, w, th, s=1, rise=5.0, skew=0.0, hidden=True, sag=0.45):
    """Клок: p — корень (точка листа, левая сторона), n — наружу, d — куда лежит, ln × w × th — длина, ширина, толщина в точках,
    rise — насколько отстаёт кончик, sag — насколько клок может опуститься вслед за телом (доля длины)."""
    side, (p_, n_, d_) = Vector((s, 1, 1)), (p, n, d)
    p = world(p) * side
    n, d = Vector(way(n)) * side, Vector(way(d)) * side
    hit = skin.drop(p, n)
    if hit is None:
        print("LOCK_MISS", a.group, [round(v, 2) for v in p])
        return
    p, n = hit[0], (hit[1] + n).normalized()
    d = (d - n * d.dot(n)).normalized()
    u = d.cross(n)
    ln, w, th, rise = ln * KP, w * KP, th * KP, rise * KP

    def lay(k, h, x=0.0):
        q = p + d * ln * k + u * w * x
        t = skin.drop(q, n, 1.0, 1.0 + sag * ln * k + 0.02)
        z = (t[0] - q).dot(n) if t else -sag * ln * k
        return q + n * (z + h)
    m = 0.42 + RND.uniform(-0.06, 0.06)
    if hidden:  # корень под бронёй: клин широкий от самого корня
        pts = [(lay(0, -4 * KP, -0.5), 0), (lay(0, -4 * KP, 0.5), 0), (lay(0.02, -1.5 * KP, skew * 0.3), 0.02), (lay(m, -2 * KP, -0.44), m), (lay(m + 0.1, -2 * KP, 0.4), m + 0.1)]
    else:  # открытый корень уходит в тело острым концом
        pts = [(lay(0, -4.5 * KP, -0.2), 0), (lay(0, -4.5 * KP, 0.2), 0), (lay(0.03, -1.5 * KP, skew * 0.3), 0.02), (lay(m, -2 * KP, -0.5), m), (lay(m + 0.1, -2 * KP, 0.46), m + 0.1)]
    pts += [(lay(m - 0.02, th, skew * 0.4), m), (lay(1.0, rise, skew * 0.6), 1.0)]
    tone = RND.random() * 0.98
    m_, t_ = pts[5][0], pts[6][0]
    if any(solid.contains(m_.lerp(t_, q)) for solid in HARD for q in (0.0, 0.3, 0.65, 1.0, 1.12)):
        if ln > 24 * KP:
            lock(a, skin, key, p_, n_, d_, ln / KP * 0.8, w / KP, th / KP, s, rise / KP * 0.8, skew, hidden, sag)
        return
    MARK.extend((q, 1 + t, tone + (0 if hidden else 2)) for q, t in pts)
    KIT.hull(a, key, [q for q, _ in pts])
    LOCKS.append((len(a.parts) - 1, pts[5][0], pts[6][0], (pts[0][0] + pts[1][0]) / 2))


LONG = (0.72, 1.0, 0.55, 0.9, 1.18, 0.62, 0.84, 1.08, 0.5, 0.95, 0.68, 1.12, 0.78)  # длины вразбивку


def row(a, skin, key, items, ln, w, th=7.0, rise=5.0, shift=0, both=True, only=None, **kw):
    """Ряд клоков: items — (корень, наружу, рост); у сторон разные длины."""
    for s in ((1, -1) if both else (only or 1,)):
        for i, (p, n, d) in enumerate(items):
            k = LONG[(i * 5 + shift + (3 if s < 0 else 0)) % len(LONG)]
            j = RND.uniform(-0.16, 0.16)
            d = Vector(d).normalized()
            e = Vector(n).cross(d).normalized()
            lock(a, skin, key, p, n, d + e * j, ln * k, w * (0.72 + 0.34 * k + RND.uniform(-0.08, 0.08)), th * (0.8 + 0.3 * k), s, rise * k, RND.uniform(-0.5, 0.5), **kw)


def on_body(path, a_=1.0, b_=0.0):
    """Точки туловища (u, v) → корень, наружу, рост: a_ — вдоль тела назад, b_ — вниз по боку."""
    out = []
    for u, v in path:
        p = BODY.at(u, v)
        du = (BODY.at(min(u + 0.2, 7), v) - BODY.at(max(u - 0.2, 0), v)).normalized()
        dv = (BODY.at(u, min(v + 0.2, 8)) - BODY.at(u, max(v - 0.2, 0))).normalized()
        out.append((tuple(p), tuple(BODY.normal(u, v)), tuple(du * a_ + dv * b_)))
    return out


def tufts(a):
    n0 = len(a.parts)
    HARD[:] = [solid for _, key, solid, _ in a.parts if solid is not None and not key.startswith("fur")]
    a.group = "Torso"
    skin = Skin(a, "Torso")
    row(a, skin, "fur", on_body([(1.86, 2.6), (2.15, 2.62), (2.45, 2.55), (2.75, 2.5)], 0.75, 0.8), 62, 34, 8)
    row(a, skin, "fur", on_body([(2.98, 1.25), (3.24, 1.3), (3.48, 1.2)], 0.55, 1.0), 46, 29, 7, shift=2)
    row(a, skin, "fur", on_body([(4.0, 0.3), (4.02, 0.7), (3.96, 1.05)], 1.0, 0.12), 58, 30, 8, shift=1)
    lock(a, skin, "fur", tuple(BODY.at(4.02, 0)), (0, 0.7, -0.7), (0, 0.4, 1), 74, 30, 8, 1, 6)
    row(a, skin, "fur", on_body([(4.27, 1.75), (4.29, 2.15), (4.27, 2.6), (4.13, 3.05), (3.97, 3.5), (3.74, 3.92), (3.47, 4.35)], 1.0, 0.1), 44, 31, 6, shift=4)
    a.group = "Pelvis"
    skin = Skin(a, "Pelvis")
    row(a, skin, "fur", on_body([(5.55, 0.55), (5.51, 1.05), (5.47, 1.65), (5.39, 2.3), (5.26, 2.95)], 1.0, 0.05), 40, 29, 6, shift=2)
    for t, s in SIDES:
        one = {"both": False, "only": s}
        k = 0 if s > 0 else 4
        a.group = "FUpper" + t  # рваный ярус из-под нижней пластины плеча, локоть
        skin = Skin(a, a.group)
        ring_ = [((168, 1500, 688), (0, -1, 0)), ((192, 1500, 690), (0.2, -1, 0)), ((214, 1524, 688), (1, -0.6, 0)), ((218, 1548, 684), (1, 0, 0)), ((218, 1572, 684), (1, 0, 0)), ((218, 1596, 684), (1, 0, 0)),
                 ((212, 1616, 686), (1, 0.7, 0)), ((192, 1636, 686), (0.2, 1, 0)), ((166, 1636, 684), (0, 1, 0)), ((142, 1632, 684), (-0.2, 1, 0))]
        row(a, skin, "fur", [(p, n, (0.05, 0.12, 1)) for p, n in ring_], 58, 32, 8, shift=k, **one)
        a.group = "BUpper" + t  # бедро: задний край и низ
        skin = Skin(a, a.group)
        row(a, skin, "furB", [((x, 1758, r), (0.1, 1, 0.25), (0.05, 0.1, 1)) for x, r in ((50, 872), (80, 880), (110, 868))], 66, 40, 9, rise=8, shift=k + 5, hidden=False, **one)
    inside(a, n0)


def inside(a, n0):
    """Проверка: видимая часть клока не лезет в броню."""
    hard = [(key, solid, g) for bm, key, solid, g in a.parts[:n0] if solid is not None and not key.startswith("fur")]
    bad = 0
    for i, m, t, _ in LOCKS:
        for k in (0.3, 0.65, 1.0):
            q = m.lerp(t, k)
            hit = [(key, g) for key, solid, g in hard if solid.contains(q)]
            if hit:
                bad += 1
                print("D107_LOCK_IN", a.parts[i][3], a.parts[i][1], k, hit[0], [round(q.x / KP), round(q.y / KP + 1570), round(1060 - q.z / KP)])
                break
    print("D107_LOCKS", len(LOCKS), "в броне", bad)


# ── плавный шум −1…1 ──────────────────────────────────────────────────────────────────────────────────────────
_T = np.random.default_rng(11).random((32, 32, 32)).astype(np.float32) * 2 - 1


def noise(p, f, seed=0.0):
    p = np.atleast_2d(p) * f + np.array((seed * 3.17 + 50, seed * 1.71 + 50, seed * 5.3 + 50))
    i = np.floor(p).astype(int)
    t = p - i
    t = t * t * (3 - 2 * t)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                out = out + w * _T[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]
    return out


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sheet(p):
    """Студы → точки листа: отступ, столбец, строка."""
    p = np.atleast_2d(p)
    return p[:, 0] / KP, p[:, 1] / KP + 1570, 1060 - p[:, 2] / KP


# ── области, рост шерсти, тигровый узор ───────────────────────────────────────────────────────────────────────
def region(part, key, c):
    x, col, r = (float(q[0]) for q in sheet(c))
    p = part.rstrip("LR") if part[-1:] in "LR" else part
    if p == "Head":
        return "muzzle" if key in ("furT", "furL", "lipG") else "brow" if r < 566 else "head"
    if p == "Jaw":
        return "muzzle"
    if p == "Ear":
        return "ear"
    if p == "FUpper":
        return "elbow" if key in ("furL", "furG") else "arm"
    if p in ("FLower", "FHand"):
        return "fore"
    if p == "BUpper":
        return "thigh"
    if p in ("BLower", "BFoot"):
        return "foot" if key in ("furT", "furL") else "shin"
    if p.startswith("Tail"):
        return "tail"
    return "trunk"


def grow(reg, part, key, p, n):
    """Направление роста шерсти в точке (ещё не прижато к грани)."""
    x, c, r = p[0] / KP, p[1] / KP + 1570, 1060 - p[2] / KP
    s = 1 if x > 0 else -1
    if reg == "trunk":
        if part == "Neck":
            return (0, 1, -0.35)
        k = min(1, max(0, (c - 1490 + (r - 600) * 0.45) / 270))
        d = Vector((0, 1, -0.3)).lerp(Vector((0, 0.3, -1)), k)
        d.z -= 0.6 * abs(n.x)
        return d if n.y > -0.35 else (-0.25 * s, 0.1, -1)
    if reg == "arm":
        return (0.1 * s, 0.14, -1)
    if reg == "elbow":
        return (0.05 * s, 0.3 * n.y + 0.1, -1)
    if reg in ("fore",):
        return (0, -0.524, -0.852)
    if reg == "thigh":
        return (0, (c - 1680) / 260, -1)
    if reg == "shin":
        return (0, 0.75, -0.7) if r < 972 else (0, 0.12, -1)
    if reg == "foot":
        return (0.34 * s, -0.94, -0.5) if c < 1692 else (0.12 * s, -0.3, -1)  # пальцы — вперёд, пятка — вниз
    if reg == "tail":
        return (0, 0.75, -0.65)
    if reg == "ear":
        return (s, 0.2, -0.3) if key == "furG" else (0.1 * s, 0.25, -1)
    if reg == "muzzle":
        if part == "Jaw":
            return (0.1 * s, 1, -0.4)
        return (0.15 * s, 0.6, -0.8) if key == "lipG" else (0.12 * s, 1, 0.3 if n.z > 0.3 else -0.35)
    if n.y < -0.35:  # лоб
        return (0.45 * s, 0.4, 0.8 if r < 590 else -0.6)
    k = min(1, max(0, (r - 548) / 110))
    return (0.3 * s * (1 - k), 1, -0.15 - 0.75 * k)


def wave(g, p, period, phase, warp, f, seed):
    """Рваные полосы поперёк роста шерсти: −1…1, больше нуля — тёмное."""
    q = g + warp * noise(p, f, seed) + 0.35 * warp * noise(p, f * 2.3, seed + 5)
    return np.cos(2 * np.pi * (q / period + phase)) + 0.55 * noise(p, f * 1.3, seed + 9)


def tiger(reg, part, key, p):
    p = np.atleast_2d(p)
    x, c, r = sheet(p)
    ax = np.abs(x) * KP
    if reg == "trunk":
        if part == "Neck":
            return np.full(len(p), 0.5)
        g = ((c - 1500) * 0.66 + (r - 600) * 0.75) * KP + 0.25 * ax
        return 1.6 * wave(g, p, 2.25, 0.12, 0.6, 0.45, 1) + 0.12 - 0.35 * step(c, 1690, 1740)
    if reg == "arm":
        return 1.6 * wave((r - 640) * KP + 0.2 * (c - 1570) * KP, p, 1.75, 0.4, 0.45, 0.55, 2) + 0.1
    if reg == "elbow":
        return np.full(len(p), -0.35) + 0.5 * noise(p, 0.9, 3) + 0.4 * step(r, 790, 740)
    if reg == "thigh":
        return 1.6 * wave((r - 810) * KP + 0.35 * (c - 1690) * KP, p, 1.7, 0.05, 0.5, 0.5, 4) + 0.12
    if reg == "shin":
        return 1.6 * wave((r - 915) * KP + 0.3 * (c - 1700) * KP, p, 1.6, 0.0, 0.45, 0.55, 5) - 0.05
    if reg == "foot":
        return -0.4 + 0.1 * noise(p, 0.7, 6) + 1.5 * step(r + 5 * noise(p, 1.6, 61), 1050, 1032) * step(c, 1672, 1700)  # у щиколотки тёмные концы голени
    if reg == "fore":
        return 0.05 + 0.6 * noise(p, 0.8, 7)
    if reg == "tail":
        return wave((c + r) * 0.7 * KP, p, 1.3, 0.0, 0.3, 0.7, 8)
    if reg == "ear":
        return (-0.45 + 0.4 * noise(p, 1.0, 9)) if key == "furG" else -0.35 + 1.25 * step(r + 12 * noise(p, 1.4, 62), 528, 548) + 0.2 * noise(p, 1.0, 9)
    if reg == "muzzle":
        if key == "lipG":
            return -0.15 + 0.65 * step(r, 618, 638) + 0.15 * noise(p, 0.9, 10)
        if part == "Jaw":
            return -0.15 + 0.7 * noise(p, 0.8, 12)
        return -0.2 + 0.6 * noise(p, 0.85, 10) + 0.4 * step(c, 1312, 1298)
    # голова: полосы поставлены вручную по листу (столбец, строка, полуширина в точках листа)
    warp = 7 * noise(p, 1.5, 13)
    best = np.full(len(p), -1.0)
    for line in BROW:
        for (c0, r0, h0), (c1, r1, h1) in zip(line, line[1:]):
            t = np.clip(((c - c0) * (c1 - c0) + (r - r0) * (r1 - r0)) / ((c1 - c0) ** 2 + (r1 - r0) ** 2), 0, 1)
            d = np.hypot(c - c0 - t * (c1 - c0), r - r0 - t * (r1 - r0)) + warp
            best = np.maximum(best, 1 - d / (h0 + (h1 - h0) * t))
    return -0.75 + 1.5 * step(best, -0.55, 0.35) + 0.25 * noise(p, 1.1, 17)


BROW = (((1330, 540, 4), (1342, 552, 7), (1352, 568, 4)), ((1360, 508, 8), (1378, 532, 12), (1386, 556, 8)), ((1408, 500, 10), (1424, 540, 15), (1428, 580, 15)),
        ((1396, 578, 9), (1408, 608, 14), (1398, 640, 12), (1400, 668, 6)), ((1366, 628, 4), (1378, 650, 9), (1376, 690, 5)), ((1440, 580, 17), (1440, 640, 20), (1426, 700, 15)))


# ── картинка шерсти ───────────────────────────────────────────────────────────────────────────────────────────
def hexes(reg):
    return np.array([S.rgb(lift(c, "fur")) for c in PAL[reg]], np.float32)


STOPS = np.array((0.5, 0.15, -0.25, -1.3), np.float32)  # тёмный … светлый


def tone(pal, v, sharp=True):
    """Четыре тона ступенями с коротким переходом: чистые пятна, а не размытая дымка."""
    q = np.interp(-np.atleast_1d(v) * 0.8, -STOPS, np.arange(4.0))
    if sharp:
        q = np.floor(q) + step(q - np.floor(q), 0.36, 0.64)
    return np.stack([np.interp(q, np.arange(4.0), pal[:, i]) for i in range(3)], -1).astype(np.float32)


OWNER = {}  # грань → номер клока в LOCKS


def find_locks(me):
    """Какие грани — клоки: по месту вершин (после удаления невидимых граней номера уже другие)."""
    tree = kdtree.KDTree(len(MARK))
    for i, (q, _, _) in enumerate(MARK):
        tree.insert(q, i)
    tree.balance()
    OWNER.clear()
    for f in me.polygons:
        got = [tree.find(me.vertices[i].co) for i in f.vertices]
        if got[0][1] is not None and all(d < 1e-4 for _, _, d in got):
            OWNER[f.index] = got[0][1] // 7


def along(i, p):
    """Место на клоке: 0 — корень, 1 — кончик."""
    _, _, tip, root = LOCKS[i]
    d = np.array(tip - root)
    return np.clip((np.atleast_2d(p) - np.array(root)) @ d / (d @ d), 0, 1)


def masses(obj, a):
    """Меховые грани по массам: одна деталь — одна масса; сечения туловища и хвоста — общие, пряди идут через стыки."""
    me, keys = obj.data, list(a.colors)
    up = list(range(len(me.vertices)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    faces = [f for f in me.polygons if keys[f.material_index] in KEYS]
    for f in faces:
        for v in f.vertices[1:]:
            up[root(v)] = root(f.vertices[0])
    out = {}
    for f in faces:
        part, key = a.face_groups[f.index], keys[f.material_index]
        name = ("trunk",) if part in ("Torso", "Pelvis") and key == "fur" else ("tail",) if part.startswith("Tail") else (root(f.vertices[0]),)
        if part.startswith("FUpper") and key == "fur" or part.startswith("Neck"):  # плечо и шея — из нескольких сечений
            name = (part, key)
        if f.index in OWNER:  # клок — сам по себе
            name = ("lock", OWNER[f.index])
        out.setdefault(name, []).append((f, part, key))
    return out, faces


def pack(rects, side):
    """Полки: места прямоугольников (ширина, высота) в квадрате side."""
    spot, x, y, h = {}, 0, 0, 0
    for i in sorted(rects, key=lambda i: -rects[i][1]):
        w, q = rects[i]
        if x + w > side:
            x, y, h = 0, y + h, 0
        if y + q > side:
            return None
        spot[i], x, h = (x, y), x + w, max(h, q)
    return spot


def after(obj, a):
    t0 = time.time()
    me = obj.data
    find_locks(me)
    group, faces = masses(obj, a)
    # места граней: плоский кусок со своими осями и запасом 3 точки
    axes, rects, pad = {}, {}, 3
    for f in faces:
        n = f.normal.copy()
        pts = [me.vertices[i].co for i in f.vertices]
        e = max((pts[i] - pts[i - 1] for i in range(len(pts))), key=lambda q: q.length).normalized()
        b = n.cross(e)
        u, v = [p.dot(e) for p in pts], [p.dot(b) for p in pts]
        axes[f.index] = (n, e, b, min(u), min(v), pts[0].dot(n))
        rects[f.index] = (int((max(u) - min(u)) * PX) + 2 * pad + 2, int((max(v) - min(v)) * PX) + 2 * pad + 2)
    side = next(s for s in (1024, 2048, 3072, 4096, 6144, 8192) if pack(rects, s))
    spot = pack(rects, side)
    attr = me.attributes.new("fur_uv", "FLOAT_VECTOR", "CORNER")
    for f in faces:
        n, e, b, u0, v0, _ = axes[f.index]
        for li in f.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            attr.data[li].vector = ((spot[f.index][0] + pad + (p.dot(e) - u0) * PX) / side, (spot[f.index][1] + pad + (p.dot(b) - v0) * PX) / side, 0)
    colour, height = np.zeros((side * side, 4), np.float32), np.zeros((side * side, 4), np.float32)
    colour[:, 3] = height[:, 3] = 1
    # всё, что не мех, — для тени под бронёй и ремнями
    keys = list(a.colors)
    hard = [k for k in keys if k in STEEL_ or k.startswith("leather") or k in ("iron", "ironL", "collar", "neck")]
    cover = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons if keys[f.material_index] in hard])
    total = 0
    for m, rows in enumerate(group.values()):
        total += paint_mass(me, rows, axes, spot, rects, pad, side, colour, height, cover, np.random.default_rng(100 + m))
    img = bpy.data.images.new("fur_color", side, side, alpha=False)
    img.pixels.foreach_set(np.clip(colour, 0, 1).ravel())
    hgt = bpy.data.images.new("fur_height", side, side, alpha=False, float_buffer=True)
    hgt.colorspace_settings.name = "Non-Color"
    hgt.pixels.foreach_set(height.ravel())
    for k in KEYS:
        nt = a.materials[keys.index(k)].node_tree
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "fur_uv"
        tex = []
        for im in (img, hgt):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image, t.extension = im, "EXTEND"
            nt.links.new(at.outputs["Vector"], t.inputs["Vector"])
            tex.append(t)
        nt.links.new(tex[0].outputs["Color"], nt.nodes["RingShade"].inputs["Color1"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.6, 0.035
        nt.links.new(tex[1].outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED").inputs["Normal"])
    print("D107_FUR прядей", total, "граней", len(faces), "картинка", side, f"{time.time() - t0:.0f} с")


STEEL_ = tuple(D.STEEL)


def texels(rows, axes, spot, rects, pad, side, me):
    """Точки картинки под гранями массы: место, нормаль, номер в картинке, номер строки."""
    pos, nrm, idx, own = [], [], [], []
    for j, (f, _, _) in enumerate(rows):
        n, e, b, u0, v0, d = axes[f.index]
        w, h = rects[f.index]
        X, Y = np.meshgrid(np.arange(w), np.arange(h))
        u, v = (X.ravel() + 0.5 - pad) / PX + u0, (Y.ravel() + 0.5 - pad) / PX + v0
        q = [(p.dot(e), p.dot(b)) for p in (me.vertices[i].co for i in f.vertices)]
        keep = np.ones(len(u), bool)
        for i in range(len(q)):
            (ax, ay), (bx, by) = q[i - 1], q[i]
            ln = math.hypot(bx - ax, by - ay) or 1
            keep &= ((bx - ax) * (v - ay) - (by - ay) * (u - ax)) / ln > -(pad - 0.4) / PX
        u, v = u[keep], v[keep]
        pos.append(u[:, None] * np.array(e) + v[:, None] * np.array(b) + d * np.array(n))
        nrm.append(np.tile(np.array(n), (len(u), 1)))
        idx.append((spot[f.index][1] + Y.ravel()[keep]) * side + spot[f.index][0] + X.ravel()[keep])
        own.append(np.full(len(u), j))
    return np.concatenate(pos).astype(np.float32), np.concatenate(nrm).astype(np.float32), np.concatenate(idx), np.concatenate(own)


def roots(rows, me, rng, sizes, own_way=None):
    """Корни прядей: случайно по площади, не ближе доли длины вдоль роста и доли ширины поперёк."""
    tri = []
    for j, (f, _, _) in enumerate(rows):
        p = [me.vertices[i].co for i in f.vertices]
        for i in range(1, len(p) - 1):
            tri.append((j, p[0], p[i], p[i + 1], (p[i] - p[0]).cross(p[i + 1] - p[0]).length / 2))
    area = np.array([t[4] for t in tri])
    if area.sum() < 1e-6:
        return []
    L, W = sum(sizes[0]) / 2, sum(sizes[1]) / 2
    la, lb = 0.33 * L, 0.66 * W
    count = int(area.sum() / (la * lb) * 5) + 6
    pick = rng.choice(len(tri), count, p=area / area.sum())
    got, P, A, B = [], np.empty((count, 3)), np.empty((count, 3)), np.empty((count, 3))
    k = 0
    for i in pick:
        j, p0, p1, p2, _ = tri[i]
        r1, r2 = math.sqrt(rng.random()), rng.random()
        p = p0 * (1 - r1) + p1 * (r1 * (1 - r2)) + p2 * (r1 * r2)
        f, part, key = rows[j]
        d = Vector(own_way or grow(REG[f.index], part, key, p, f.normal))
        d = d - f.normal * d.dot(f.normal)
        if d.length < 0.05:
            d = Vector((0, 0.4, -1)) - f.normal * Vector((0, 0.4, -1)).dot(f.normal)
        d.normalize()
        b = f.normal.cross(d)
        if k:
            q = P[:k] - np.array(p)
            if (((q @ np.array(d)) / la) ** 2 + ((q @ np.array(b)) / lb) ** 2 + ((q @ np.array(f.normal)) / lb) ** 2).min() < 1:
                continue
        P[k] = p
        got.append((j, p, d))
        k += 1
    return got


REG = {}


def trace(tree, p, n, d, length, turn, curl, part, key, reg, own_way=None, segs=6):
    """Путь пряди по поверхности: шаг вдоль роста, прижать к ближайшей грани; за острое ребро не идёт."""
    P, N = [p.copy()], [n.copy()]
    for i in range(segs):
        g = Vector(own_way or grow(reg, part, key, p, n))
        g = g - n * g.dot(n)
        if g.length < 0.12:
            g = d - n * d.dot(n)
        g.normalize()
        g = Matrix.Rotation(turn + curl * i / segs, 3, n) @ g
        q, m, _, _ = tree.find_nearest(p + g * length / segs)
        if q is None or m.dot(n) < 0.25 or (q - p).length < length / segs * 0.25:
            break
        p, d, n = q, g, m
        P.append(p.copy())
        N.append(n.copy())
    return P, N


def lock_tone(i, rg, part, key, p):
    """Тон клока: полоса — по корню (узор тела продолжается), от тёмного корня к светлому кончику."""
    base = float(tiger(rg, part, key, np.array(LOCKS[i][3]))[0])
    t = along(i, p)
    hid = MARK[i * 7][2] < 1.5
    return 0.55 * base + 0.22 * noise(np.atleast_2d(p), 1.1, 50) + ((0.6 - 1.15 * t) if hid else (0.2 - 0.7 * t))


def paint_mass(me, rows, axes, spot, rects, pad, side, colour, height, cover, rng):
    pos, nrm, idx, own = texels(rows, axes, spot, rects, pad, side, me)
    if not len(pos):
        return 0
    for f, part, key in rows:
        REG[f.index] = region(part, key, np.array(f.center))
    reg = REG[rows[0][0].index]
    own_lock = OWNER.get(rows[0][0].index)
    way_ = (LOCKS[own_lock][2] - LOCKS[own_lock][3]).normalized() if own_lock is not None else None
    # спокойная основа: тот же узор, но без прядей
    col = np.empty((len(pos), 3), np.float32)
    kinds = {}
    for j, (f, part, key) in enumerate(rows):
        kinds.setdefault((REG[f.index], part, key), []).append(j)
    fz = np.array([f.normal.z for f, _, _ in rows], np.float32)
    for (rg, part, key), js in kinds.items():
        k = np.isin(own, js)
        if k.any():
            v = tiger(rg, part, key, pos[k]) - 0.3 * fz[own[k]]
            if own_lock is not None:
                v = lock_tone(own_lock, rg, part, key, pos[k])
            col[k] = tone(hexes(rg), v * (0.35 if rg == "foot" else 0.7 if rg == "muzzle" else 0.9), False) * 0.95
    hgt = np.full(len(pos), 0.12, np.float32)
    # сетка поиска
    cell, lo = 0.3, pos.min(0) - 0.01
    ij = ((pos - lo) / cell).astype(int)
    dim = ij.max(0) + 1
    code = ij[:, 0] + dim[0] * (ij[:, 1] + dim[1] * ij[:, 2])
    order = np.argsort(code, kind="stable")
    start = np.searchsorted(code[order], np.arange(dim.prod() + 1))
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f, _, _ in rows])
    work = []
    for j, p, d in roots(rows, me, rng, STRAND["lock"] if way_ else STRAND[reg], way_):
        f, part, key = rows[j]
        rg = REG[f.index]
        (l0, l1), (w0, w1) = STRAND["lock"] if way_ else STRAND[rg]
        q = rng.random()
        ln, wd = l0 + (l1 - l0) * q ** 1.3, w0 + (w1 - w0) * (0.6 * q + 0.4 * rng.random())
        here = np.array(p)[None]
        turn = 0.28 * float(noise(here, 0.7, 21)[0]) + rng.normal(0, 0.09)
        curl = 0.4 * float(noise(here, 0.9, 25)[0]) + rng.normal(0, 0.16)
        val = float(tiger(rg, part, key, np.array(p + d * ln * 0.2))[0]) - 0.3 * f.normal.z + rng.normal(0, 0.13)
        if way_:
            val = float(lock_tone(own_lock, rg, part, key, np.array(p + d * ln * 0.2))[0]) + rng.normal(0, 0.16)
        calm = float(np.clip(0.66 + 1.0 * noise(here, 0.6, 31)[0], 0.22, 1.0))
        near = cover.find_nearest(p)[3]
        near = 1.0 if near is None else near
        lead = p.dot(way_ or Vector(grow(rg, part, key, p, f.normal)).normalized())
        rank = -lead + rng.normal(0, 0.12) * ln
        light = 1 + rng.normal(0, 0.035)
        calm *= 1 if rng.random() < ACCENT.get(rg, 0.24) else {"foot": 0.12, "muzzle": 0.14}.get(rg, 0.3)  # большинство прядей едва видны, рисунок держат редкие яркие
        work.append((rank, p, f.normal, d, ln, wd, turn, curl, val, calm, near, light, part, key, rg))
        for _ in range(int(rng.random() < 0.6) + int(rng.random() < 0.2)):  # клок: рядом прядь короче, того же тона
            e = f.normal.cross(d) * wd * rng.choice((-1, 1)) * (0.3 + 0.3 * rng.random())
            work.append((rank + 0.01, p + e, f.normal, d, ln * (0.55 + 0.35 * rng.random()), wd * (0.5 + 0.25 * rng.random()), turn + rng.normal(0, 0.14), curl + rng.normal(0, 0.2),
                         val + rng.normal(0, 0.05), calm, near, light * (1 + rng.normal(0, 0.05)), part, key, rg))
    work.sort(key=lambda w: w[0])
    aa = 1.1 / PX
    for _, p, n, d, ln, wd, turn, curl, val, calm, near, light, part, key, rg in work:
        P, N = trace(tree, p, n, d, ln, turn, curl, part, key, rg, way_)
        if len(P) < 3:
            continue
        A = np.array(P, np.float32)
        NN = np.array(N, np.float32)
        half, grow_ = wd / 2, 0.055
        a0 = np.maximum(((A.min(0) - half - grow_ - lo) / cell).astype(int), 0)
        a1 = np.minimum(((A.max(0) + half + grow_ - lo) / cell).astype(int), dim - 1)
        near_ = []
        for z in range(a0[2], a1[2] + 1):
            for y in range(a0[1], a1[1] + 1):
                b = dim[0] * (y + dim[1] * z)
                near_.append(order[start[b + a0[0]]:start[b + a1[0] + 1]])
        k = np.concatenate(near_) if near_ else np.empty(0, int)
        if not len(k):
            continue
        X = pos[k]
        best, bt, bs = np.full(len(k), 9.0, np.float32), np.zeros(len(k), np.float32), np.zeros(len(k), np.int32)
        side_ = np.zeros(len(k), np.float32)
        ns = len(A) - 1
        for i in range(ns):
            v = A[i + 1] - A[i]
            L2 = float(v @ v) or 1e-9
            t = np.clip((X - A[i]) @ v / L2, 0, 1)
            off = X - A[i] - t[:, None] * v
            dist = np.sqrt((off * off).sum(1))
            m = dist < best
            best[m], bt[m], bs[m] = dist[m], ((i + t) / ns)[m], i
            side_[m] = (off @ np.cross(NN[i], v / math.sqrt(L2)))[m]
        ok = ((nrm[k] * NN[bs]).sum(1) > 0.1) & (best < half + grow_)
        if not ok.any():
            continue
        k, best, bt, side_ = k[ok], best[ok], bt[ok], side_[ok]
        w = half * np.minimum(1, 0.5 + 1.8 * bt) * np.clip((1 - bt) / 0.62, 0, 1) ** 0.85
        cov = np.clip((w - best) / aa + 0.5, 0, 1) * step(bt, 0.0, 0.2)  # корень растворён, виден острый конец
        # тень под прядью: гуще у конца
        fall = np.clip(1 - (best - w) / grow_, 0, 1) * step(bt, 0.15, 0.5)
        col[k] *= (1 - 0.34 * calm * fall)[:, None]
        q = np.clip(best / np.maximum(w, 1e-4), 0, 1)
        dark = 1 - 0.24 * calm
        if near < 0.32:  # из-под брони и ремня прядь выходит из тени
            dark *= 0.45 + 0.55 * near / 0.32
        shade = dark + (1 + 0.15 * calm - dark) * np.clip(bt / 0.72, 0, 1) ** 0.9
        shade = shade * light * (1 + calm * (0.1 * (0.5 - q * q) + 0.06 * np.sign(side_) * np.minimum(1, q * 2)))
        c = tone(hexes_of(rg), val)[0] * shade[:, None]
        col[k] += (c - col[k]) * cov[:, None]
        h = 0.2 + calm * (0.55 * bt + 0.25 * (1 - q * q))
        hgt[k] += (h - hgt[k]) * cov
    colour[idx, :3] = col * (1 + 0.12 * fz + 0.09 * noise(np.array([f.normal for f, _, _ in rows]), 1.7, 40))[own][:, None]  # грани: верхние светлее, соседние чуть разные
    height[idx, 0] = height[idx, 1] = height[idx, 2] = hgt
    return len(work)


_H = {}


def hexes_of(reg):
    if reg not in _H:
        _H[reg] = hexes(reg)
    return _H[reg]


def build():
    D.colors = colors
    a = X.build()
    tufts(a)
    return a


def views(prev, obj, out):
    after(obj, D.MODEL[0])
    D.views(prev, obj, out)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "dog2_fur")
