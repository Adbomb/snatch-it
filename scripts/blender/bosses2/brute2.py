"""Босс 2 «Барахольщик» (Bargain Brute), новый вид (лист владельца 2026-12-27: assets/concepts/refs_bosses/boss2_brute_ref.jpg, не в git).

ЭТАП 1 — только лицо (DESIGN D142 п. 7 и 9): голова, капюшон, шарф; под шарфом — заглушка груди. В игре нет.
Решения владельца: лица-черепа нет — под капюшоном железная маска из склёпанных пластин, без дыры носа, зубов и дёсен; на месте
рта решётка из вертикальных прорезей с тёплым светом; круглые горящие очки, медная челюсть с двумя выступами, бордовый
капюшон и шарф остаются; выражение хитрое и ворчливое. Он мощный — сразу видно босса (2026-12-28): сила в массе — плечи, шея, челюсть,
брови; голова не больше, чем на листе.
Конструкция:
- маска: полоса от лба до носа с заклёпками, лобные пластины, тяжёлые брови козырьком над очками, щёки, губа, решётка рта;
- хитрость: левый глаз прищурен — бровь ниже и снизу заслонка; ворчливость: брови сходятся вниз, углы решётки опущены;
- очки — тела вращения: чашка, обод, стекло; переход жёлтый → оранжевый рисует материал (after), треугольников не тратит;
- челюсть: железная пластина подбородка между медными стойками, два выступа, боковины со светлой кромкой и заклёпками;
- капюшон и шарф — цельные оболочки по кривым листа (Shell), кайма из ломаных пластин, шнур, стежки, заплатка на левом боку.
Точки — (отступ от середины вида спереди 370, столбец вида сбоку, строка). Лицо в −y, левый бок +x, земля z = 0.

Запуск: blender --background --factory-startup --python brute2.py -- <папка кадров>
Окружение — как у d107_boss_kit: D107_CHECK = 1, D107_TRIS = 1, D107_VIEWS = face_front,face_q34,face_side.
Зависит от: boss_parts2.py, d107_boss_kit.py, art_style.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boss_parts2 as P  # noqa: E402
from boss_parts2 import H, KIT, M, S, SIDES, V, basis, lerp, recolour, rivet  # noqa: E402

from z4_stump_boss import cycles  # noqa: E402  (до setup: чужой модуль ставит свой масштаб)

KP = 0.0115  # студов в точке листа: рост с рюкзаком 902 точки — 10,4 стада
KIT.setup(KP, 1560, 1200)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 10000  # предел нового босса (DESIGN D142)

RING = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.036, "dark": 0.2, "bump": 0.5}
# ткань и кожа: ключ: (основной, тёмный, светлый, нити (на стад, сила) или None, потёки, грязь 0–1)
CLOTH = {"hood": ("7E2B2E", "561C22", "9C4140", (13, 0.16), 0.4, 0.25), "hoodD": ("2A1012", "1A0A0C", "3A1719", None, 0.2, 0),
         "trim": ("6E4236", "482822", "8E5D4A", None, 0.45, 0.3), "cord": ("B58A4E", "84602F", "D2AC6C", None, 0.3, 0),
         "scarf": ("80603F", "553B26", "A5835A", (10, 0.2), 0.5, 0.4), "scarfD": ("4A3423", "2F2015", "684C33", (10, 0.16), 0.4, 0.3),
         "patch": ("6D5138", "4C3625", "8A6A4B", (15, 0.2), 0.3, 0.2), "leather": ("5B3423", "3A2017", "7C4B32", None, 0.4, 0.3),
         "vest": ("4F1F20", "331416", "6A2E2C", (13, 0.12), 0.4, 0.3)}
# металл: ключ: (основной, тёмные мазки, светлые, ржавчина 0–1, краски ржавчины)
METAL = {"mask": ("77706A", "4B4643", "A29A8E", 0.55, ("7A4526", "3E2618", "6A4C38")), "maskD": ("4C4744", "34302F", "6A645E", 0.6, ("6A3C22", "35221A", "553D2F")),
         "brow": ("5E5955", "3B3837", "8A837A", 0.5, ("7A4526", "3E2618", "5E4434")),
         "copper": ("A5602F", "6E3719", "CF8A4C", 0.35, ("5F3520", "36201A", "7A4426")), "copperL": ("E0A055", "B4712F", "F4C47C", 0.1, ("8A4E28", "4A2C1C", "A86A36")),
         "brass": ("A87F42", "6B4B22", "D2AC66", 0.3, ("5E4022", "33241A", "6E5028")), "brassL": ("D0A35A", "94692F", "EFCB88", 0.1, ("7A5428", "4A331C", "94692F")),
         "chin": ("6F675C", "4B453E", "968C7D", 0.5, ("6A4630", "3A281E", "5C4838"))}
PLAIN = {"iron": "2B2624", "ironD": "151110", "rivet": "9A9084", "rivetB": "B98A4C", "bar": "3A3431", "thread": "C39A5C", "stitch": "2C1414",
         "lensL": "FFD060", "lensR": "F08A20", "fire": "FF9A2A", "fireD": "C84A0C", "socket": "1A0F0A", "cup": "4A3420"}
GLOW = ("lensL", "lensR", "fire", "fireD")
EMIT = {"lensL": 1.0, "lensR": 0.95, "fire": 0.9, "fireD": 0.5}


def colors(a):
    for i, (key, (code, dark, light, weave, streak, spots)) in enumerate(CLOTH.items()):
        cloth = {"dark": dark, "light": light, "weave": weave, "streak": streak, "spots": spots, "dirt": "3A261C", "scale": 1.5}
        a.paint(key, code, rings={**RING, "patch": {"cloth": cloth, "seed": 3 + 0.7 * i}, "no_ring": True, "bump": 0.35})
    for i, (key, (code, dark, light, rust, (r0, r1, stain))) in enumerate(METAL.items()):
        worn = {"dark": dark, "light": light, "scratch": light, "rust": r0, "rust_dark": r1, "stain": stain, "amount": rust, "under": 0.5, "near": 0.14}
        a.paint(key, code, rings={**RING, "patch": {"steel": worn, "seed": 2 + 0.41 * i, "scale": (1.7, 1.7, 1.5)}, "no_ring": True})
    for key, code in PLAIN.items():
        a.paint(key, code)
    cloth = {"shadow": (0.2, 0.12, 0.11), "light": 1.55, "rim": 0.6, "edge": 0.05, "reach": 0.5, "power": 1.5}
    metal = {"shadow": (0.17, 0.12, 0.1), "light": 1.95, "rim": 0.9, "edge": 0.03, "reach": 0.3, "power": 1.5}
    own = {k: cloth for k in CLOTH}
    own.update({k: metal for k in (*METAL, "rivet", "rivetB")})
    own.update({k: {"rim": 0.0} for k in ("ironD", "socket", "hoodD")})
    a.finish = {"edge": 0.03, "reach": 0.3, "shadow": (0.2, 0.13, 0.1), "skip": GLOW, "own": own}


# ── формы: кривые, оболочки, тела вращения ────────────────────────────────────────────────────────────────
def spline(pts, t):
    """Гладкая кривая через точки (Catmull–Rom); t — от 0 до len − 1."""
    n = len(pts)
    i = min(max(int(math.floor(t)), 0), n - 2)
    f = t - i
    p0, p1, p2, p3 = (Vector(pts[min(max(j, 0), n - 1)]) for j in (i - 1, i, i + 1, i + 2))
    if i == 0:
        p0 = p1 * 2 - p2
    if i == n - 2:
        p3 = p2 * 2 - p1
    return (p1 * 2 + (p2 - p0) * f + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * f * f + (p1 * 3 - p0 - p2 * 3 + p3) * f * f * f) * 0.5


def solid(a, key, verts, faces):
    """Цельная (в том числе вогнутая) замкнутая деталь по точкам листа."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(*p)) for p in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, key, None, None)
    return len(a.parts) - 1


class Shell:
    """Оболочка по сетке кривых: rows[u] — кривая поперёк (точки листа), вдоль u — тоже гладко. at(u, v), normal — наружу."""

    def __init__(self, rows, mid):
        self.rows, self.mid = rows, mid
        self.nu, self.nv = len(rows) - 1, len(rows[0]) - 1

    def at(self, u, v):
        return spline([spline(r, v) for r in self.rows], u)

    def normal(self, u, v):
        e = 0.06
        d1 = self.at(min(u + e, self.nu), v) - self.at(max(u - e, 0), v)
        d2 = self.at(u, min(v + e, self.nv)) - self.at(u, max(v - e, 0))
        n = d1.cross(d2).normalized()
        return n if n.dot(self.at(u, v) - self.mid(u, v)) > 0 else -n

    def up(self, u, v, h):
        return self.at(u, v) + self.normal(u, v) * h

    def build(self, a, key, us, vs, thick, inner=None, wave=None):
        """us, vs — деления; thick — толщина внутрь; inner — краска изнанки; wave(u, v) — складки, добавка наружу."""
        w = wave or (lambda u, v: 0.0)
        nu, nv = len(us), len(vs)
        top = [self.up(u, v, w(u, v)) for u in us for v in vs]
        low = [self.up(u, v, w(u, v) - thick) for u in us for v in vs]
        k = nu * nv
        faces = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = [i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j]
                faces += [q, [k + m for m in reversed(q)]]
        for i in range(nu - 1):
            for j in (0, nv - 1):
                faces.append([i * nv + j, (i + 1) * nv + j, k + (i + 1) * nv + j, k + i * nv + j])
        for j in range(nv - 1):
            for i in (0, nu - 1):
                faces.append([i * nv + j, i * nv + j + 1, k + i * nv + j + 1, k + i * nv + j])
        n = solid(a, key, [tuple(p) for p in top + low], faces)
        if inner:
            bm = a.parts[n][0]
            bm.verts.ensure_lookup_table()
            bm.verts.index_update()
            cut = [f for f in bm.faces if all(q.index >= k for q in f.verts)]
            recolour(a, n, inner, None, cut)
        return n


def lathe(a, key, c, axis, prof, n=14, turn=0.5):
    """Тело вращения: prof — замкнутый профиль [(радиус, вдоль оси)], ось — наружу из лица."""
    axis, u, v = basis(axis)
    c = Vector(c)
    verts, ids = [], []
    for r, d in prof:
        if r < 1e-6:
            ids.append([len(verts)] * n)
            verts.append(tuple(c + axis * d))
            continue
        ids.append([len(verts) + i for i in range(n)])
        verts += [tuple(c + axis * d + (u * math.cos(t) + v * math.sin(t)) * r) for t in (math.tau * (i + turn) / n for i in range(n))]
    faces = []
    m = len(prof)
    for q in range(m if prof[0][0] > 1e-6 and prof[-1][0] > 1e-6 else m - 1):
        p, o = ids[q], ids[(q + 1) % m]
        for i in range(n):
            j = (i + 1) % n
            f = list(dict.fromkeys((p[i], p[j], o[j], o[i])))
            if len(f) > 2:
                faces.append(f)
    return solid(a, key, verts, faces)


def slab(a, key, pts, t, s=1, both=False):
    """Пластина: pts — лицевые точки (x, столбец, строка), t — толщина назад."""
    q = [p for x, c, r in pts for p in ((x, c, r), (x * 0.985, c + t, r))]
    M(a, key, q) if both else H(a, key, q, s)
    return len(a.parts) - 1


# ── капюшон ─────────────────────────────────────────────────────────────────────────────────────────────────
# половины кривых от макушки вниз (x ≥ 0); F — шнур, дальше назад
EDGE = ((0, 1353, 581), (30, 1362, 589), (48, 1380, 602), (57, 1398, 619), (61, 1411, 639), (71, 1423, 661), (72, 1429, 677), (56, 1428, 697))  # внутренний край каймы
F = ((0, 1369, 565), (34, 1377, 575), (52, 1392, 593), (62, 1409, 612), (68, 1422, 634), (79, 1436, 659), (80, 1444, 678), (62, 1444, 702))
HOOD = (F,
        ((0, 1408, 541), (34, 1411, 546), (56, 1419, 564), (69, 1430, 590), (79, 1442, 620), (86, 1451, 649), (83, 1457, 678), (64, 1456, 708)),
        ((0, 1452, 531), (33, 1452, 535), (55, 1458, 553), (67, 1464, 581), (77, 1470, 612), (81, 1472, 643), (77, 1470, 676), (60, 1464, 708)),
        ((0, 1490, 536), (27, 1490, 540), (46, 1492, 557), (57, 1493, 582), (63, 1494, 611), (66, 1490, 642), (62, 1484, 676), (50, 1476, 706)),
        ((0, 1507, 549), (15, 1507, 552), (29, 1507, 566), (42, 1509, 588), (52, 1508, 614), (55, 1502, 644), (52, 1494, 676), (42, 1486, 704)))


def both(half):
    """Кривая целиком: правая половина зеркалом, 0 — макушка в середине."""
    return tuple((-x, c, r) for x, c, r in reversed(half[1:])) + tuple(half)


TOP = 7  # номер макушки в целой кривой
hood = Shell([both(r) for r in HOOD], lambda u, v: Vector((0, lerp(1400, 1470, u / 4), 640)))
rim = Shell([both(EDGE), both(F)], lambda u, v: Vector((0, 1440, 640)))


def folds(u, v):
    """Складки: у загривка глубже, у каймы ткань натянута."""
    k = max(0.0, u - 1.4) / 2.6
    q = abs(v - TOP)
    return k * (2.6 * math.sin(q * 2.9 + u * 1.7) + 1.4 * math.sin(q * 5.3 + 1.0))


def cowl(a):
    a.group = "Head"
    hood.build(a, "hood", [0, 0.55, 1.1, 1.7, 2.3, 2.9, 3.45, 4], [i * 0.5 for i in range(29)], 5, inner="hoodD", wave=folds)
    # кайма: ломаные пластины, край неровный; между ними щели, на листе — трещины и сколы
    cuts = (0.0, 1.35, 1.95, 3.0, 3.75, 4.9, 5.6, 6.35, 7.0)
    for side in (1, -1):
        for i in range(len(cuts) - 1):
            v0, v1 = cuts[i], cuts[i + 1]
            g = 0.035 if i else 0.0
            n = max(2, round((v1 - v0) / 0.62))
            for j in range(n):
                p, q = lerp(v0 + g, v1 - 0.035, j / n), lerp(v0 + g, v1 - 0.035, (j + 1) / n)
                low = [0.02 + 0.13 * ((i * 5 + j * 3 + (side < 0) * 2) % 4) / 3 * (0 < i < 7) for _ in (0, 1)]
                pts = []
                for v, u in ((p, low[0]), (q, low[1]), (q, 0.93), (p, 0.93)):
                    for h in (2.2, -5.0):
                        pts.append(tuple(rim.up(u, TOP + v * side, h)))
                H(a, "trim", pts)
    # шнур по краю капюшона
    line = [rim.up(1.0, i * 0.5, 2.6) for i in range(29)]
    for i in range(28):
        d = (line[i + 1] - line[i]).normalized()
        o = rim.normal(0.98, (i + 0.5) * 0.5)
        w = d.cross(o)
        H(a, "cord", [tuple(p + o * y * 2.3 + w * x * 2.3) for p in line[i:i + 2] for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))])
    # подкладка: тёмная глубина под капюшоном
    M(a, "hoodD", [(40, 1404, 584), (56, 1424, 612), (64, 1440, 650), (60, 1446, 690), (30, 1396, 574), (0, 1390, 570), (40, 1470, 590), (56, 1470, 650), (50, 1468, 700), (0, 1470, 570)])


def tag(a, key, shell, u, v, w, h, turn=0.0, t=2.0):
    """Накладка на ткань: прямоугольник w × h, повёрнутый на turn (градусы), толщиной t."""
    p, n = shell.at(u, v), shell.normal(u, v)
    p = p + n * folds(u, v) if shell is hood else p
    _, y, x = basis(n)
    c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ex, ey = x * c + y * s_, y * c - x * s_
    H(a, key, [tuple(p + ex * i * w / 2 * k + ey * j * h / 2 * k + n * d) for i in (-1, 1) for j in (-1, 1) for k, d in ((1, -2.5), (0.86, t))])


def stitches(a):
    a.group = "Head"
    for i in range(7):  # шов по макушке
        tag(a, "stitch", hood, 0.16 + i * 0.2, TOP, 9.5 - (i % 2) * 2.5, 2.2, 6 * (-1) ** i, 1.5)
    for s in (1, -1):  # скобы парами
        for u, v, k in ((0.42, 1.55, 1.0), (0.78, 1.42, 0.9), (1.2, 1.2, 0.7)):
            tag(a, "thread", hood, u, TOP + v * s, 9 * k, 7.5 * k, 14 * s, 2.2)
    # заплатка на левом боку: ромб, стежки поперёк края
    u0, v0, ru, rv = 1.72, TOP + 3.25, 0.5, 0.95
    corner = [(u0 - ru, v0), (u0, v0 + rv), (u0 + ru, v0), (u0, v0 - rv)]
    p0 = [hood.up(*c, folds(*c)) for c in corner]
    n = hood.normal(u0, v0)
    mid = hood.up(u0, v0, folds(u0, v0))
    for i in range(4):  # четыре клина: заплатка ложится по округлому боку
        q = [mid, p0[i], p0[(i + 1) % 4]]
        H(a, "patch", [tuple(p + n * d) for p in q for d in (-3, 2.6)])
    for i in range(4):
        for k in (0.12, 0.31, 0.5, 0.69, 0.88):
            c = [lerp(corner[i][m], corner[(i + 1) % 4][m], k) for m in (0, 1)]
            p, nn = hood.up(*c, folds(*c)), hood.normal(*c)
            out = (p - mid).normalized()
            w = nn.cross(out).normalized()
            H(a, "thread", [tuple(p + out * x + w * y + nn * d) for x in (-3.4, 4.2) for y in (-1.0, 1.0) for d in (-1.5, 3.6)])


# ── маска ───────────────────────────────────────────────────────────────────────────────────────────────────
EYE = ((30, 1370, 630), 20.5, 15.2)  # середина стекла, радиус обода, радиус стекла
AIM = 0.13  # очки чуть разведены наружу


def mask(a):
    a.group = "Head"
    # основа: тёмное железо за пластинами
    M(a, "iron", [(30, 1386, 580), (50, 1402, 594), (56, 1412, 624), (52, 1412, 668), (34, 1388, 678), (12, 1376, 676), (12, 1380, 584), (44, 1440, 590), (56, 1440, 640), (48, 1440, 682)])
    for _, s in SIDES:
        # лоб: две пластины внахлёст на сторону
        i = slab(a, "mask", [(6, 1371, 606), (6, 1384, 581), (27, 1387, 581), (30, 1377, 606)], 8, s)
        recolour(a, i, "maskD", lambda n: n.z < -0.6)
        slab(a, "maskD", [(25, 1377, 607), (26, 1390, 583), (47, 1402, 594), (54, 1406, 609), (50, 1400, 616)], 8, s)
        for x, c, r in ((22, 1382.6, 588), (22, 1376, 601)):
            rivet(a, (x, c, r), (0.1, -1, -0.45), 2.7, s, "rivet", sides=5)
        cheek(a, s)
        brow(a, s)
        goggle(a, s)
    nose(a)
    lip(a)
    grille(a)


def nose(a):
    """Склёпанная полоса от лба до носа: ребром вперёд, внизу тупая; дыр нет."""
    line = ((1387, 579, 8.5), (1369, 606, 8), (1362, 619, 7.4), (1357, 633, 8.4), (1354, 645, 11), (1358, 652, 9.5))
    rings = [[(w, c + 9, r), (w, c + 1.5, r), (w * 0.42, c - 2.4, r)] for c, r, w in line]
    for i in range(len(rings) - 1):
        M(a, "mask", rings[i] + rings[i + 1])
    recolour(a, len(a.parts) - 1, "maskD", lambda n: n.z < -0.5)
    for c, r in ((1379.4, 587), (1370.4, 600)):
        rivet(a, (0, c - 0.6, r), (0, -1, -0.62), 3.3, 1, "rivet")
    # перемычка очков поверх полосы
    M(a, "brass", [(11.5, 1364, 624), (11.5, 1364, 632), (5, 1354, 623.4), (5, 1353, 632.6), (11.5, 1374, 624), (11.5, 1374, 632)])


def brow(a, s):
    """Козырёк над очками: сходится вниз к носу. Левый (s > 0) ниже — прищур."""
    d = 2.6 if s > 0 else 0.0
    low = [(8.4, 1356, 628 + d * 0.6), (19, 1355, 622.4 + d), (33, 1356, 616.4 + d), (47, 1362, 611.6 + d * 0.7), (57, 1375, 611 + d * 0.3)]
    top = [(8.4, 1360, 615.6 + d * 0.6), (19, 1359, 609.4 + d), (33, 1361, 603.6 + d), (47, 1368, 600.6 + d * 0.7), (57, 1380, 603 + d * 0.3)]
    for i in range(4):
        q = low[i:i + 2] + top[i:i + 2]
        H(a, "brow", [p for x, c, r in q for p in ((x, c, r), (x, c + 17, r - 1))], s)
        recolour(a, len(a.parts) - 1, "maskD", lambda n: n.z < -0.6)
    for x, c, r in ((15, 1357.2, 618.6 + d), (47, 1365, 606.2 + d * 0.7)):
        rivet(a, (x, c, r), (0.25 if x > 40 else 0, -1, -0.3), 3.0, s, "rivet")


def goggle(a, s):
    (x, c, r), ro, ri = EYE
    ax = Vector((AIM * s, -1, 0)).normalized()
    p = Vector((x * s, c, r))
    lathe(a, "cup", p, ax, [(18.0, -30), (19.0, 0.5), (0, 0.5), (0, -30)], n=12)
    lathe(a, "brass", p, ax, [(19.4, -9), (20.6, -6.5), (20.6, -0.4), (17.8, -0.4), (17.8, -9)], n=16)
    lathe(a, "brassL", p, ax, [(ro, -0.4), (ro - 1.2, 3.4), (ri + 1.6, 3.4), (ri + 0.2, 0.6), (ri + 0.2, -0.4)], n=16)
    lathe(a, "lensL" if s < 0 else "lensR", p, ax, [(ri + 0.5, 0.2), (ri * 0.72, 1.7), (ri * 0.36, 2.5), (0, 2.8), (0, -2)], n=16)
    # ремешок очков уходит под капюшон
    H(a, "leather", [(48, 1383, 623), (48, 1383, 637), (50, 1392, 622), (50, 1392, 638), (68, 1424, 626), (68, 1424, 642), (60, 1424, 626), (60, 1424, 642)], s)
    H(a, "brass", [(47.6, 1378, 621), (47.6, 1378, 639), (51.6, 1386, 620), (51.6, 1386, 640), (46, 1388, 621), (46, 1388, 639)], s)
    if s > 0:  # прищур: заслонка снизу
        q = [(x + ax.x * 4 + dx, c - 4.2 + abs(dx) * 0.05, rr) for dx, rr in ((-14.6, 638.6), (14.6, 638.6), (17, 643), (10.4, 649.8), (-10.4, 649.8), (-17, 643))]
        i = slab(a, "brow", q, 4.2, s)
        recolour(a, i, "maskD", lambda n: n.z > 0.6)


def cheek(a, s):
    i = slab(a, "mask", [(12, 1366, 649), (17, 1370, 645), (40, 1380, 648), (39, 1377, 664), (30, 1372, 666), (13, 1364, 659)], 9, s)
    recolour(a, i, "maskD", lambda n: n.z < -0.6)
    i = slab(a, "mask", [(37, 1376.4, 649), (52, 1390, 636), (61, 1408, 640), (60, 1406, 664), (48, 1388, 675), (37, 1375, 667)], 9, s)
    recolour(a, i, "maskD", lambda n: n.z < -0.55 or n.x * s > 0.93)
    for x, c, r in ((42.6, 1379.4, 653), (43, 1380, 667), (56, 1397.6, 647)):
        rivet(a, (x, c, r), (0.55, -1, 0), 2.9, s, "rivet", sides=5)


def lip(a):
    """Верхняя губа: согнутая полоса под носом, концы опущены — ворчит."""
    line = [(0, 1359, 654), (14, 1361, 654.6), (27, 1367, 658.6), (35, 1375, 664)]
    for _, s in SIDES:
        for p, q in zip(line, line[1:]):
            H(a, "brow", [(x, c + d, r + h) for x, c, r in (p, q) for d, h in ((0, -1.4), (0, 5.4), (1.8, -4), (10, -4), (10, 6.6))], s)
            recolour(a, len(a.parts) - 1, "maskD", lambda n: n.z < -0.6)
        for x, c, r in ((8, 1359.6, 655.6), (21, 1363.6, 657.6)):
            rivet(a, (x, c, r + 0.6), (0.15, -1, 0), 2.2, s, "rivet", sides=5)


def mouth(x):
    """Середина решётки по дуге: столбец и опускание углов."""
    k = abs(x) / 31
    return 1364 + 11 * k * k, 6.5 * k * k


def grille(a):
    """Рот: тёмная железная решётка с вертикальными прорезями, внутри тёплый свет."""
    xs = [-31 + 62 * i / 8 for i in range(9)]
    for i in range(8):
        q = [(x, *mouth(x)) for x in (xs[i], xs[i + 1])]
        H(a, "fire" if 1 < i < 6 else "fireD", [(x, c + d, r + dz) for x, c, dz in q for d in (7, 9) for r in (659, 688)])
    for x in xs:
        c, dz = mouth(x)
        w = 2.1
        H(a, "bar", [(x + k * w, c + d, r + dz) for r in (659, 688) for k, d in ((-1, 1.6), (1, 1.6), (-0.45, 0), (0.45, 0), (-1, 8), (1, 8))])
    for i in range(8):  # поперечина: прорези короткие, на зубы не похожи
        q = [(x, *mouth(x)) for x in (xs[i], xs[i + 1])]
        for r0, r1 in ((657, 662.6), (680, 688)):
            H(a, "bar", [(x, c + d, r + dz) for x, c, dz in q for d, r in ((-0.8, r0 + 0.6), (-0.8, r1 - 0.6), (0.6, r0), (0.6, r1), (9, r0), (9, r1))])


# ── челюсть ─────────────────────────────────────────────────────────────────────────────────────────────────
def jaw(a):
    a.group = "Jaw"
    i = len(a.parts)
    M(a, "chin", [(13.6, 1365.4, 687), (13.6, 1371, 706), (13.6, 1372, 721.6), (13.6, 1378, 687), (13.6, 1384, 721.6)])
    M(a, "copper", [(24, 1369, 720), (24, 1371, 727), (12, 1367.4, 720), (12, 1369.4, 727), (24, 1390, 722), (24, 1388, 729)])
    M(a, "copper", [(22, 1366, 683), (22, 1364, 688.6), (10, 1362.6, 683.6), (10, 1361, 688.6), (0, 1361.6, 685), (0, 1360.4, 689.6), (22, 1378, 682), (0, 1378, 683.4), (22, 1378, 689)])
    recolour(a, len(a.parts) - 1, "copperL", lambda n: n.z > 0.5)
    for _, s in SIDES:
        # стойка подбородка переходит в выступ
        P.chain_hull(a, "copper", [[(x0, c, r), (x1, c + 1.6, r), (lerp(x0, x1, 0.42), c - 3.6, r), (x0 + 0.6, c + 11, r), (x1 - 0.6, c + 12, r)]
                                   for x0, x1, c, r in ((12.6, 27.4, 1372.4, 723), (13.4, 28.6, 1371.4, 706), (16.6, 32, 1367.6, 691), (19.6, 31.4, 1365.6, 679), (24.6, 28.4, 1367.4, 663.6))], s)
        recolour(a, len(a.parts) - 1, "copperL", lambda n: n.z > 0.25)
        for r in (694, 709):  # скобы держат пластину подбородка
            H(a, "copperL", [(x, c + d, q) for x, c in ((10.6, 1368), (17, 1366.4)) for d in (0, 5) for q in (r, r + 4.4)], s)
        # боковина: низ и рычаг вверх к уху, между ними вырез
        low = [(29, 1372, 691), (41, 1394, 689), (50, 1412, 687), (56, 1433, 692), (50, 1413, 710), (37, 1389, 726), (27, 1373, 724)]
        i = slab_x(a, "copper", low, 6, s)
        recolour(a, i, "copperL", lambda n: n.z > 0.6)
        arm = [(41, 1394, 690), (48, 1406, 662), (51.6, 1413, 651), (55.4, 1423, 652), (57.6, 1430, 674), (56.4, 1433, 694), (50, 1412, 692)]
        i = slab_x(a, "copper", arm, 6, s)
        recolour(a, i, "copperL", lambda n: n.z > 0.45)
        for (x, c, r), q in (((46.6, 1402, 698), 4.8), ((55, 1420, 663), 3.8)):
            rivet(a, (x, c, r), (0.86, -0.5, 0), q, s, "rivet")
    M(a, "ironD", [(20, 1376, 690), (40, 1404, 696), (38, 1404, 712), (22, 1382, 720), (30, 1440, 690), (30, 1440, 708)])


def slab_x(a, key, pts, t, s):
    """Боковая пластина: толщина внутрь, к середине лица."""
    H(a, key, [q for x, c, r in pts for q in ((x, c, r), (x - t, c + t * 0.3, r))], s)
    return len(a.parts) - 1


# ── шарф и заглушка груди ───────────────────────────────────────────────────────────────────────────────────
# станции от середины спереди к спине; в каждой — от горла через два валика к краю
WRAP = (((0, 1452, 726), (0, 1433, 735), (0, 1437, 748), (0, 1434, 759), (0, 1448, 783)),
        ((36, 1454, 718), (41, 1435, 726), (44, 1440, 738), (46, 1437, 749), (47, 1451, 768)),
        ((60, 1460, 698), (68, 1443, 703), (74, 1448, 713), (80, 1446, 723), (84, 1462, 741)),
        ((74, 1474, 666), (83, 1458, 668), (90, 1464, 677), (97, 1462, 686), (103, 1482, 704)),
        ((76, 1494, 624), (86, 1480, 624), (94, 1486, 632), (102, 1487, 640), (111, 1510, 654)),
        ((56, 1514, 586), (68, 1503, 580), (79, 1509, 586), (89, 1514, 594), (101, 1540, 606)),
        ((0, 1522, 566), (0, 1522, 556), (0, 1532, 558), (0, 1542, 562), (0, 1566, 574)))


def scarf(a):
    a.group = "Neck"
    half = [[WRAP[i][j] for i in range(7)] for j in range(5)]
    rows = [tuple((-x, c, r) for x, c, r in reversed(row[1:])) + tuple(row) for row in half]
    wrap = Shell(rows, lambda u, v: Vector((0, 1500, 660)))

    def wave(u, v):
        q = v - 6
        ragged = 0.0 if u < 3.9 else 0.0
        return ragged + (1.8 * math.sin(q * 3.4 + u * 1.9) + 1.1 * math.sin(q * 6.1 - u * 2.3)) * min(1.0, u * 0.8)
    wrap.build(a, "scarf", [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4], [i * 0.4 for i in range(31)], 7, inner="scarfD", wave=wave)
    # рваный край: треугольные лохмотья разной длины
    long = (9, 4, 13, 6, 3, 11, 5, 8, 15, 4, 7, 12, 5, 10, 3, 8, 14, 6, 4, 11, 7, 5, 12, 3, 9, 6)
    for i in range(26):
        v0, v1 = 0.6 + i * 0.415, 0.6 + (i + 1) * 0.415
        p, q = wrap.up(4, v0, wave(4, v0) - 1.5), wrap.up(4, v1, wave(4, v1) - 1.5)
        n = wrap.normal(4, (v0 + v1) / 2)
        d = (wrap.at(4, (v0 + v1) / 2) - wrap.at(3.7, (v0 + v1) / 2)).normalized()
        back = [x - d * 3 for x in (p, q)]
        tip = p.lerp(q, 0.35 + 0.3 * (i % 3 == 0)) + d * long[i]
        H(a, "scarf" if i % 3 else "scarfD", [tuple(x + n * k) for x in (p, q, *back, tip) for k in (1.4, -3.4)])
    # свисающий конец справа (на листе — слева)
    rag = (([(-88, 1450, 728), (-62, 1444, 742), (-50, 1444, 752), (-47, 1448, 772), (-51, 1451, 822), (-59, 1450, 808), (-70, 1452, 827), (-79, 1450, 786)], "scarf"),
           ([(-94, 1456, 716), (-78, 1449, 734), (-77, 1452, 782), (-90, 1457, 797), (-92, 1457, 786), (-88, 1456, 764)], "scarfD"))
    for pts, key in rag:
        mid = Vector([sum(p[k] for p in pts) / len(pts) for k in range(3)])
        n = len(pts)
        verts = [(x, c, r) for x, c, r in pts] + [(x, c + 4, r) for x, c, r in pts]
        faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        solid(a, key, verts, faces)
        rivet(a, (mid.x + 3, mid.y - 2.6, mid.z + 8), (0, -1, 0), 2.6, 1, "leather")


def chest(a):
    """Заглушка: жилет под шарфом, чтобы лицо не висело в воздухе. Вся грудь — на этапе 2."""
    a.group = "Torso"
    M(a, "vest", [(60, 1478, 700), (104, 1502, 690), (112, 1500, 760), (104, 1484, 860), (40, 1462, 760), (40, 1456, 860), (112, 1600, 690), (112, 1600, 860), (60, 1520, 640), (60, 1600, 640)])
    for _, s in SIDES:
        H(a, "leather", [(86, 1482, 700), (102, 1492, 700), (86, 1478, 860), (102, 1484, 860), (86, 1500, 700), (102, 1504, 860)], s)
    M(a, "iron", [(30, 1450, 640), (44, 1470, 650), (44, 1470, 730), (30, 1452, 726), (40, 1520, 650), (40, 1520, 730)])  # шея


# ── сборка и кадры ──────────────────────────────────────────────────────────────────────────────────────────
MODEL = []


def build():
    a = S.Art("Boss2_Brute2", ring_z0=1.2)
    colors(a)
    for part in (chest, cowl, stitches, mask, jaw, scarf):
        part(a)
    MODEL[:] = [a]
    return a


def lens(obj):
    """Стекло очков: от горячей середины к оранжевому краю — по расстоянию до середины, без лишних треугольников."""
    ramp = {"lensL": ((0.0, "FFFDE6"), (0.34, "FFF3A8"), (0.62, "FFC84E"), (0.86, "E08A22"), (1.0, "8A4210")),
            "lensR": ((0.0, "FFFBD0"), (0.24, "FFE470"), (0.5, "FFA02A"), (0.8, "E2600E"), (1.0, "8E2E08"))}
    (x, c, r), _, ri = EYE
    for slot in obj.material_slots:
        key = slot.material.name.split("_")[-1]
        if key not in ramp:
            continue
        nt = slot.material.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        s = -1 if key == "lensL" else 1
        at = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        d = nt.nodes.new("ShaderNodeVectorMath")
        d.operation = "DISTANCE"
        nt.links.new(at, d.inputs[0])
        d.inputs[1].default_value = V(s * x + 1.6 * s, c - 2, r + 0.4)
        g = nt.nodes.new("ShaderNodeMath")
        g.operation = "DIVIDE"
        nt.links.new(d.outputs["Value"], g.inputs[0])
        g.inputs[1].default_value = (ri + 1.4) * KP
        cr = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(g.outputs[0], cr.inputs["Fac"])
        el = cr.color_ramp.elements
        el[0].position, el[0].color = 0.0, (*S.lin(ramp[key][0][1]), 1)
        el[1].position, el[1].color = 1.0, (*S.lin(ramp[key][-1][1]), 1)
        for q, code in ramp[key][1:-1]:
            el.new(q).color = (*S.lin(code), 1)
        for slot_ in ("Base Color", "Emission Color"):
            nt.links.new(cr.outputs["Color"], bsdf.inputs[slot_])


def after(obj, a):
    lens(obj)


def views(prev, obj, out):
    """Кадры лица с тех же сторон, что на листе; камера далеко — перспектива слабая, как у листа."""
    after(obj, MODEL[0])
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    only = os.environ.get("D107_VIEWS")
    t = KIT.turntable(prev)
    # окно листа 300 × 320 точек; объектив: ширина кадра = 300 точек на расстоянии d
    d = 30.0
    for name, ang, elev, mid, wide, tall in (("face_front", 0, 0.03, (0, 1400, 670), 300, 320), ("face_q34", -33, 0.05, (0, 1424, 670), 300, 320),
                                              ("face_side", -84, 0.0, (0, 1450, 670), 310, 320), ("face_zoom", -14, 0.02, (0, 1400, 652), 170, 160),
                                              ("face_low", -20, -0.16, (0, 1410, 660), 230, 230), ("face_right", 40, 0.05, (0, 1424, 670), 300, 320),
                                              ("face_top", -30, 0.5, (0, 1424, 640), 300, 300),
                                              # бюст: видно, какой он мощный; bust_hero — снизу, как смотрит игрок рядом с боссом
                                              ("bust_front", 0, 0.03, (0, 1480, 680), 630, 440), ("bust_q34", -33, 0.05, (0, 1510, 680), 630, 440),
                                              ("bust_side", -84, 0.0, (0, 1575, 680), 630, 440), ("bust_hero", -22, -0.24, (0, 1480, 670), 560, 440)):
        if only and name not in only.split(","):
            continue
        t.rotation_euler = (0, 0, -math.radians(ang))
        c = Matrix.Rotation(math.radians(ang), 4, "Z") @ V(*mid)
        res = (1200, round(1200 * tall / wide))
        big = max(wide, tall) * KP
        far = 14.0 if name == "bust_hero" else d  # снизу — ближе, иначе камера уходит под пол
        prev.shot(os.path.join(out, f"{name}.png"), c + Vector((0, -far, far * elev)), c, 36 * far / big, res)
    t.rotation_euler = (0, 0, 0)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "brute2")
