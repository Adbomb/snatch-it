"""z5 · Леденцовый вепрь методом боссов: общие инструменты d107_boss_kit.py, лист владельца — образ.

Кто это: кабан зоны 5 «Конфетный каньон» — тёмно-синее гранёное тело, бивни-трости в красно-белую полоску, гребень
из бирюзовых леденцовых кристаллов ото лба до крупа, полосатое седло (сахарная корка, часть тела), наплечники и
набедренники — мятные леденцы ступенчатым узором, ошейник с серыми заклёпками и самоцветом, полосатые браслеты на
ногах, светящиеся ломаные линии по бокам, кристалл на конце хвоста.
Образ — assets/concepts/refs_d107/z5_boar_ref.webp (не в git). Координаты — пиксели листа: (отступ от середины на виде
спереди, столбец вида сбоку, строка листа); +x — справа на виде спереди. Ноги на листе в шаге — в покое пары ровно.
Хвост: сбоку и в 3/4 — назад и вверх, сзади — вниз; взят вид сбоку (два вида из трёх).

Запуск (из корня): blender --background --factory-startup --python scripts/blender/d107/z5_boar_boss.py -- <папка>
Окружение — d107_boss_kit.py (D107_MOOD=stern — суровое лицо, как на листе: брови к носу, пасть открыта; обычное —
пасть закрыта, ровная бровь и плоское веко на верхней трети глаза).
"""

import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import d107_boss_kit as KIT  # noqa: E402
from d107_boss_kit import H, M, S, STERN, V, box2, sec, tube  # noqa: E402

KIT.setup(0.0145, 860, 548)
SIDES = (("L", 1), ("R", -1))

WIDE = {}  # поправка ширины по группам после сверки с листом спереди (1.0 — как набрано)


def wide(grp):
    return WIDE.get(grp, 1.0)


def widen(a):
    """Деталь растягивается от середины по ширине (как у волка); самоцветы — сдвиг без растяжки."""
    add = a._add

    def wider(bm, key, planes, matrix):
        k = wide(a.group)
        if k == 1.0:
            return add(bm, key, planes, matrix)
        full = matrix if matrix is not None else Matrix.Identity(4)
        old = a.transform
        if old is not None:
            full = old @ full
        full = Matrix.Scale(k, 4, (1, 0, 0)) @ full
        a.transform = None
        try:
            return add(bm, key, planes, full)
        finally:
            a.transform = old

    a._add = wider


# ── краска ────────────────────────────────────────────────────────────────────────────────────────────────────
# Цвета — с листа (медиана освещённых мест), красный и синий сочнее листа; белое — чистое, как на листе.
FUR = {"fur": ("33496C", 0.09), "furL": ("50698F", 0.05), "furD": ("273652", 0.1), "furDD": ("172036", 0.12), "belly": ("39496A", 0.1)}
FADE = {"fur": (455, 390, 0.7), "furD": (458, 395, 0.72)}
SMOOTH = {"face": "52688C", "faceL": "7A90B2", "faceD": "3C4C6C", "brow": "2B3550", "snout": "4F5468", "snoutD": "3E4252", "earIn": "86828F"}
PLAIN = {"red": "C8434A", "wht": "EEE8E6", "rim": "C2C6CE", "stud": "8A939B", "col": "3D4553", "colD": "2B313D", "hoof": "2C323E", "hoofL": "6B635B",
         "medal": "6A747D", "medalD": "474F58", "nostril": "14151E", "mouth": "3A1B22", "tongue": "7E3B45", "fang": "EBDCBC", "lip": "262A3C",
         "eyeW": "EEF4F6", "iris": "35C4CC", "irisD": "1E7C8C", "pupil": "10202C", "glint": "FFFFFF", "socket": "141A2C",
         "cry": "6FD3D2", "cryL": "B2F0EE", "cryD": "3FA9B0", "glow": "7AE4E4", "gem": "4FD4DA", "gemL": "B4FBF6", "zig": "6FE0E2"}


def colors(a):
    gz, k = KIT.CFG["GROUND"], KIT.CFG["K"]
    for i, (key, (code, amp)) in enumerate(FUR.items()):
        w = {"step": 0, "grain": 0.05, "brick": (0.4, 0.3, amp), "axis": (0, 0, 1), "seed": 0.31 * i, "seam": 0.22}
        if key in FADE:
            lo, hi, low = FADE[key]
            w["fade"] = ((gz - lo) * k, (gz - hi) * k, low)
        a.paint(key, code, rings={"wood": w})
    for key, code in SMOOTH.items():  # морда — гладкие грани: форму держат плоскости, тень и кромка
        a.paint(key, code, rings={"wood": {"step": 0, "grain": 0.05}})
    for key, code in PLAIN.items():
        a.paint(key, code)
    a.finish = {"edge": 0.034, "shadow": (0.13, 0.13, 0.22), "skip": GLOW + ("pupil", "glint", "mouth", "eyeW", "socket", "nostril")}


# ── помощники ─────────────────────────────────────────────────────────────────────────────────────────────────
def P(a, key, pts, x0, x1, s=1, k=1.0):
    """Блок по контуру вида сбоку (столбец, строка) от отступа x0 до x1; k < 1 — наружная грань меньше."""
    cy, cz = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    H(a, key, [(x0, y, z) for y, z in pts] + [(x1, cy + (y - cy) * k, cz + (z - cz) * k) for y, z in pts], s)


def leaf(a, key, o, t, h, th, s=1, out=(1, -0.5, 0), tip=0.2):
    """Клок-плита: плоский, широкий по высоте h, с ребром посередине наружной стороны (out); конец тупой."""
    o, t, n = Vector(o), Vector(t), Vector(out)
    d = (t - o).normalized()
    n = (n - d * n.dot(d)).normalized()
    u = d.cross(n)
    m = o.lerp(t, 0.45)
    H(a, key, [tuple(o + u * j * h * 0.36 + n * i * th * 0.5) for i in (-1, 1) for j in (-1, 1)] + [tuple(m + u * j * h * 0.5) for j in (-1, 1)] +
      [tuple(m + n * i * th * 0.6) for i in (-1, 1)] + [tuple(t + u * j * h * tip * 0.5) for j in (-1, 1)], s)


def shard(a, key, base, tip, r, s=1, n=6, light="cryL", turn=0.0):
    """Кристалл-леденец: шестигранник, утопленный основанием в тело, острый конец; светлая грань — второй осколок."""
    b, t = Vector(base), Vector(tip)
    d = (t - b).normalized()
    u = d.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-6 else Vector((1, 0, 0))
    v = d.cross(u)

    def ring(c, rr, k=1.0):
        return [c + (u * math.cos(math.radians(360 / n * i + turn)) * k + v * math.sin(math.radians(360 / n * i + turn))) * rr for i in range(n)]
    m = b.lerp(t, 0.55)
    H(a, key, [tuple(p) for p in ring(b - d * 6, r * 0.86) + ring(m, r) + [t]], s)
    if light:
        o = u * r * 0.42 - v * r * 0.3
        H(a, light, [tuple(p) for p in ring(b - d * 4 + o, r * 0.46) + ring(m + o * 1.25, r * 0.5) + [t + o * 0.18 - d * 3]], s)


def tooth(a, x, y, z, w, h, s, key="fang"):
    H(a, key, [(x - w, y - w, z), (x + w, y - w * 0.6, z), (x - w, y + w, z), (x + w, y + w, z), (x - 0.5, y - 0.5, z + h), (x + 0.5, y + 0.5, z + h)], s)


def cuff(a, y0, y1, z0, z1, x0, x1, s, studs=("front", "side")):
    """Браслет: красная полоса, серые ободки сверху и снизу, пирамидки-заклёпки спереди и снаружи."""
    P(a, "red", box2(y0, y1, z0 + 3, z1 - 3), x0, x1, s)
    for za, zb in ((z0, z0 + 3.6), (z1 - 3.6, z1)):
        P(a, "rim", box2(y0 - 1.4, y1 + 1.4, za, zb), x0 - 1.4, x1 + 1.4, s)
    zc = (z0 + z1) / 2
    if "front" in studs:
        xc = (x0 + x1) / 2
        H(a, "stud", [(xc + i * 5, y0 + 1, zc + j * 5) for i in (-1, 1) for j in (-1, 1)] + [(xc, y0 - 6, zc)], s)
    if "side" in studs:
        yc = (y0 + y1) / 2
        H(a, "stud", [(x1 - 1, yc + i * 5, zc + j * 5) for i in (-1, 1) for j in (-1, 1)] + [(x1 + 6, yc, zc)], s)


def plate(a, cy, cz, hy, hz, x0, s, ch=10, cell=11.0):
    """Наплечник-леденец: тёмное гнездо, белая плита, красные ступенчатые полосы наискось и выпуклые кубики."""
    oc = [(cy - hy + ch, cz - hz), (cy + hy - ch, cz - hz), (cy + hy, cz - hz + ch), (cy + hy, cz + hz - ch), (cy + hy - ch, cz + hz),
          (cy - hy + ch, cz + hz), (cy - hy, cz + hz - ch), (cy - hy, cz - hz + ch)]
    P(a, "furDD", [(cy + (y - cy) * 1.12, cz + (z - cz) * 1.1) for y, z in oc], x0 - 6, x0 + 2.5, s, 0.96)
    P(a, "wht", oc, x0, x0 + 8, s, 0.97)
    face = x0 + 8
    nu, nv = int(2 * hy // cell), int(2 * hz // cell)
    u0, v0 = cy - nu * cell / 2, cz - nv * cell / 2

    def inside(iu, iv):
        uc, vc = u0 + (iu + 0.5) * cell - cy, v0 + (iv + 0.5) * cell - cz
        return abs(uc) <= hy - 2 and abs(vc) <= hz - 2 and abs(uc) + abs(vc) <= hy + hz - ch - 3
    for iv in range(nv):
        run = None
        for iu in range(nu + 1):
            red = iu < nu and inside(iu, iv) and ((iu + iv) // 2) % 2 == 0
            if red and run is None:
                run = iu
            if not red and run is not None:
                P(a, "red", box2(u0 + run * cell + 0.3, u0 + iu * cell - 0.3, v0 + iv * cell + 0.3, v0 + (iv + 1) * cell - 0.3), face - 1, face + 2.2, s)
                run = None
        for iu in range(nu):
            if inside(iu, iv) and (iu * 3 + iv * 5) % 7 == 1:
                key = "red" if ((iu + iv) // 2) % 2 == 0 else "wht"
                P(a, key, box2(u0 + iu * cell + 1, u0 + (iu + 1) * cell - 1, v0 + iv * cell + 1, v0 + (iv + 1) * cell - 1), face - 1, face + 4.6, s, 0.9)


def bars(a, key, pts, xs, s, w=1.7):
    """Ломаная светящаяся линия по боку: ступени из брусков; xs(строка) — где бок."""
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(pts, pts[1:])):
        e = w if i % 2 == 0 else w * 0.8  # через одну тоньше и ниже: на стыках нет совпадающих граней
        ya, yb, za, zb = min(y0, y1) - e, max(y0, y1) + e, min(z0, z1) - e, max(z0, z1) + e
        x = xs((za + zb) / 2)
        P(a, key, box2(ya, yb, za, zb), x - 4 - 0.3 * (i % 2), x + 1.8 - 0.35 * (i % 2), s)


# ── корпус ────────────────────────────────────────────────────────────────────────────────────────────────────
NECK = sec(748, (24, 318), (44, 332), (48, 400), (32, 440))
CHEST = sec(800, (30, 298), (62, 312), (70, 362), (64, 418), (40, 458))
BARREL = sec(880, (30, 318), (62, 334), (68, 382), (62, 430), (38, 456))
HIP = sec(950, (24, 342), (48, 354), (53, 398), (48, 442), (30, 460))
RUMP = sec(1004, (14, 366), (31, 374), (36, 404), (33, 440), (20, 456))


def shift(sc, dy):
    return [(x, y + dy, z) for x, y, z in sc]


def body(a):
    a.group = "Body"
    M(a, "furD", NECK + CHEST)
    M(a, "fur", shift(CHEST, -3) + BARREL)
    M(a, "fur", shift(BARREL, -2) + HIP)
    M(a, "furD", shift(HIP, -2) + RUMP)
    M(a, "belly", [(26, 822, 446), (32, 900, 448), (22, 822, 461), (28, 900, 461)])
    for _, s in SIDES:  # светлая полка спины над боком и гранёные плиты бока
        P(a, "furL", [(904, 330), (946, 346), (948, 360), (906, 346)], 48, 58, s, 0.94)
        P(a, "furL", [(880, 384), (930, 392), (928, 404), (880, 398)], 62, 67.5, s, 0.96)
        xs = lambda z: 68 - max(0.0, z - 382) * 0.13 - 0.5  # noqa: E731
        bars(a, "zig", [(794, 377), (808, 377), (808, 364), (828, 364), (853, 366)], lambda z: 71.5 - max(0.0, z - 362) * 0.1, s)
        bars(a, "zig", [(865, 403), (876, 403), (876, 393), (886, 393), (886, 381), (896, 381)], xs, s)
        bars(a, "zig", [(910, 362), (912, 366), (912, 387), (900, 387), (900, 412), (893, 412), (893, 426), (884, 426), (884, 437), (862, 438)],
             lambda z: 66 - max(0.0, z - 382) * 0.16 - 0.5, s)
    collar(a)
    saddle(a)
    crest(a)


def collar(a):
    """Ошейник: тёмные звенья наклонным кольцом, серые пирамидки-заклёпки, медальон с бирюзовым самоцветом."""
    def at(q, r, dy):
        u = math.cos(math.radians(q))
        return (math.sin(math.radians(q)) * (58 + r), 783 + 8.5 * u + dy, 384 - (79 + r) * u if u > 0 else 384 - (74 + r) * u)
    n = 16
    for i in range(n):
        q0, q1 = -180 + i * 360 / n + 0.6, -180 + (i + 1) * 360 / n - 0.6
        e = 1.2 * (i % 2)
        H(a, "col" if i % 2 else "colD", [at(q, r, dy) for q in (q0, q1) for r, dy in ((-6, -11), (-6, 11), (6 + e, -10), (6 + e, 10))])
        if i % 2:
            q = math.radians((q0 + q1) / 2)
            c = Vector(at((q0 + q1) / 2, 6 + e, 0))
            nv = Vector((math.sin(q), 0, -math.cos(q)))
            tv = Vector((math.cos(q), 0, math.sin(q)))
            yv = Vector((0, 1, 0))
            H(a, "stud", [tuple(c - nv + tv * i2 * 5 + yv * j * 5) for i2 in (-1, 1) for j in (-1, 1)] + [tuple(c + nv * 7)])

    def octo(r, y, z0=476):
        return [(r * math.sin(math.radians(45 * k + 22.5)), y, z0 - r * math.cos(math.radians(45 * k + 22.5))) for k in range(8)]
    H(a, "colD", [(x, y, z) for x in (-6, 6) for y in (762, 777) for z in (450, 462)])  # петля к ошейнику
    H(a, "medalD", octo(22, 767) + octo(22, 759))
    for k in range(8):
        q = [math.radians(45 * k + e) for e in (-21.9, 21.9)]
        H(a, "medal", [(r * math.sin(i), y, 476 - r * math.cos(i)) for i in q for r, y in ((12, 757), (13, 754), (21, 755), (23.4, 760), (23.4, 765), (12, 764))])
    H(a, "gem", octo(13.4, 758) + octo(12.6, 752.4) + octo(6, 748.4))
    H(a, "gemL", [(0, 746.6, 466), (6.6, 747.8, 475), (0, 746.6, 487), (-6.6, 747.8, 475), (0, 752, 465), (8, 752, 475), (0, 752, 488), (-8, 752, 475)])


def saddle(a):
    """Седло — сахарная корка, как на листе: ступенчатые полосы наискось (низ полосы впереди верха), красная через
    белую. Дуга поперёк спины режется на отрезки; на каждом отрезке полосы сдвинуты по его средней строке — отсюда
    ступени. Перед седла — ровная стенка (столбец 796), зад — 906; с боков свисает до плеча."""
    Y0, Y1, W, SL, TH, NSEG = 796, 906, 14.0, 0.75, 9.0, 10
    for side in (1, -1):
        for j in range(NSEG):
            def prof(y):
                t = min(1.0, max(0.0, (y - 820) / 80))
                top, bot = 292 + 24 * t, 345 + 14 * t
                return [(71 * math.sin(math.radians(90 * i / NSEG)), top + (bot - top) * (1 - math.cos(math.radians(90 * i / NSEG)))) for i in range(NSEG + 1)]
            mid = (prof(850)[j][1] + prof(850)[j + 1][1]) / 2
            top = prof(850)[0][1]
            sh = -SL * (mid - top)
            th = TH + 0.6 * (j % 2) - 2.0 * (j == 0)
            if j == 0 and side < 0:
                continue  # верхний отрезок — один через хребет
            for k in range(-6, 12):
                f0, f1 = Y0 + 0.37 * j + 0.15 * (side < 0), Y1 - 0.37 * j - 0.15 * (side < 0)  # стенки отрезков не в одной плоскости
                ya, yb = max(f0, Y0 + k * W + sh + 0.18), min(f1, Y0 + (k + 1) * W + sh - 0.18)
                if yb - ya < 2.5:
                    continue
                pts = []
                for y in (ya, yb):
                    pr = prof(y)
                    (xa, za), (xb, zb) = pr[j], pr[j + 1]
                    n = Vector((zb - za, -(xb - xa)))  # наружу от спины: строка растёт вниз
                    n = n.normalized() if n.length else Vector((0, -1))
                    if n.dot(Vector(((xa + xb) / 2, (za + zb) / 2 - 400))) < 0:
                        n = -n
                    for x, z in ((xa, za), (xb, zb)):
                        for d in (-2.5, th):
                            pts.append((side * (x + n.x * d), y, z + n.y * d))
                            if j == 0:
                                pts.append((-side * (x + n.x * d), y, z + n.y * d))
                H(a, "red" if k % 2 == 0 else "wht", pts)


CREST = (  # основание (столбец, строка), конец (столбец, строка), радиус — гребень по середине спины
    ((770, 308), (778, 258), 13), ((796, 300), (806, 255), 14), ((826, 296), (836, 254), 14), ((852, 302), (860, 270), 12),
    ((876, 314), (886, 284), 11), ((898, 326), (908, 298), 10), ((920, 338), (930, 312), 9), ((940, 348), (950, 326), 8), ((958, 356), (966, 340), 7))


def crest(a):
    for i, ((y0, z0), (y1, z1), r) in enumerate(CREST):
        shard(a, "cry" if i % 3 else "cryD", (0, y0, z0), (0, y1, z1), r * 1.2, turn=30 * (i % 2))
        if r >= 11:  # у крупных — второй осколок рядом, гроздью, как на листе
            k = 1 if i % 2 else -1
            shard(a, "cryD" if i % 3 else "cry", (k * 6, y0 + 8, z0 + 4), (k * 12, y1 + 14, z1 + 18), r * 0.75, light=None, turn=15)
    for _, s in SIDES:  # боковые осколки у шеи и холки
        shard(a, "cry", (10, 790, 306), (24, 798, 274), 8, s, light=None)
        shard(a, "cryD", (12, 846, 304), (26, 852, 280), 7, s, light=None)


# ── голова ────────────────────────────────────────────────────────────────────────────────────────────────────
EK = 1.14


def eye_pt(x, z, d):
    """Плоскость глаза: от переносицы назад к виску; d — вылет вперёд-наружу."""
    x, z = 29 + (x - 29) * EK, 358 + (z - 358) * EK  # глаз, веко и бровь — крупнее набранного, как на листе
    return (x + 0.3 * d, 698 + 0.43 * (x - 16) - 0.95 * d, z)


def head(a):
    a.group = "Head"
    M(a, "face", sec(716, (28, 318), (48, 330), (56, 372), (50, 400), (30, 412)) + sec(748, (32, 312), (54, 324), (58, 362), (54, 398), (34, 418)))
    M(a, "faceD", sec(746, (32, 312), (54, 324), (58, 362), (54, 398), (34, 418)) + sec(776, (28, 318), (46, 330), (50, 372), (44, 404), (28, 420)))
    M(a, "faceL", sec(702, (14, 326), (40, 330), (44, 338), (14, 340)) + sec(720, (14, 318), (46, 322), (52, 340), (14, 342)))  # лоб над глазами
    M(a, "face", sec(656, (7, 364), (12, 368), (12, 373)) + sec(714, (8, 326), (13, 334), (13, 376)))  # переносица
    M(a, "face", sec(650, (22, 370), (29, 378), (30, 404), (24, 412)) + sec(712, (32, 368), (48, 374), (56, 396), (42, 414)))  # пятачок-рыло
    M(a, "snout", [(x, y, z) for y in (644, 652) for x, z in ((0, 369), (23, 369), (31, 377.4), (31, 402.6), (23, 410.6), (0, 410.6))])
    for _, s in SIDES:
        H(a, "nostril", [(x, y, z) for x, z in ((10, 388), (16, 388), (18, 392), (17, 399), (10, 399), (8.4, 394)) for y in (642.8, 647)], s)
        cheek(a, s)
        ear(a, s)
        face(a, s)
        tusk(a, s)
    shard(a, "cry", (0, 724, 330), (0, 716, 252), 15)  # большой кристалл на лбу
    shard(a, "cryD", (0, 746, 322), (0, 752, 268), 11, light=None)
    mouth(a)


def cheek(a, s):
    H(a, "face", [(36, 706, 374), (56, 712, 371), (62, 738, 366), (60, 744, 398), (50, 716, 406), (34, 708, 402)], s)
    H(a, "faceL", [(x, y, z) for x, z in ((32, 377), (48, 374.6), (50, 382), (36, 386)) for y in (704, 709)], s)
    for key, o, t, h in (("face", (52, 728, 362), (70, 784, 356), 18), ("faceL", (55, 726, 378), (76, 790, 380), 18), ("face", (53, 726, 393), (70, 782, 402), 17),
                         ("faceD", (47, 720, 405), (62, 768, 418), 14)):
        leaf(a, key, o, t, h, 10, s, (0.8, -0.6, 0))


def ear(a, s):
    """Ухо треугольником вверх-наружу: тёмная задняя плита, серая раковина спереди."""
    t, n = Vector((0.85, 0.53)), Vector((0.53, -0.85))  # плоскость уха: вдоль — наружу-назад, лицом — вперёд-наружу

    def at(u, z, d):
        p = Vector((44, 754)) + t * u + n * d
        return (p.x, p.y, z)
    H(a, "faceD", [at(u, z, d) for u, z in ((38, 272), (-6, 302), (0, 328), (28, 346)) for d in (-10, 0)], s)
    H(a, "earIn", [at(u, z, d) for u, z in ((33, 284), (0, 306), (4, 324), (24, 337)) for d in (-0.6, 3.4)], s)


def face(a, s):
    """Глаз — как у волка: миндаль в глазнице, внутренний угол ниже, радужка ближе к носу и срезана веком, блик с одной
    стороны у обоих глаз; слои тонкие."""
    def plate(key, pts, d0, d1):
        H(a, key, [eye_pt(x, z, d) for x, z in pts for d in (d0, d1)], s)

    def disc(key, cx, cz, rx, rz, d1, n=12):
        plate(key, [(cx + rx * math.cos(math.radians(360 / n * (i + 0.5))), cz + rz * math.sin(math.radians(360 / n * (i + 0.5)))) for i in range(n)], 0, d1)

    def look(cx, cz, rx, rz, pupil, g):
        disc("irisD", cx, cz, rx, rz, 2.4)
        disc("iris", cx - 0.3, cz + rz * 0.1, rx * 0.8, rz * 0.8, 2.9, n=10)
        disc("pupil", cx - 0.5, cz, rx * pupil, rz * pupil * 1.12, 3.5, n=8)
        gx, gz = cx - 0.5 - s * rx * 0.36, cz - rz * 0.24
        plate("glint", box2(gx - g, gx + g, gz - g, gz + g), 0, 4.1)
    plate("faceD", [(14, 362), (16, 347), (30, 343), (44, 345), (48, 356), (44, 371), (30, 373), (16, 371)], -11, 0.2)
    if STERN:
        plate("socket", [(15, 364), (19, 353), (32, 347), (41, 347), (44, 356), (40, 366), (30, 370), (20, 370)], -4, 0.9)
        plate("eyeW", [(18, 363), (22, 355), (32, 350.4), (40, 350.6), (42, 356), (38, 364), (30, 367.6), (22, 367.6)], 0, 1.7)
        look(28.6, 359.6, 6.4, 6.4, 0.4, 1.15)
        # бровь: толстая плита клином к переносице
        H(a, "brow", [eye_pt(x, z, d) for x, z in ((6, 350), (9, 360), (18, 361), (44, 348), (52, 341), (49, 331), (28, 337)) for d in (-9, 5.6)] +
          [eye_pt(x, z, 8.4) for x, z in ((9, 352), (14, 358), (44, 345), (48, 334), (28, 340))], s)
    else:
        plate("socket", [(16, 365), (19, 353), (28, 348), (39, 348.6), (44, 356), (41, 366), (31, 370.4), (21, 370)], -4, 0.9)
        plate("eyeW", [(18.6, 363.6), (21.6, 354.4), (29, 350.6), (38, 351.4), (41.6, 357), (38.4, 364.6), (31, 367.8), (23, 367.6)], 0, 1.7)
        look(28.8, 359.4, 7.2, 7.0, 0.5, 1.3)
        # плоское веко на верхней трети глаза и низкая ровная бровь (спокойный взгляд, не удивлённый)
        H(a, "face", [eye_pt(x, z, d) for x, z in ((14, 346), (15, 357.6), (22, 355.4), (30, 355), (38, 355.6), (45, 358), (47, 346)) for d in (-9, 3)], s)
        H(a, "brow", [eye_pt(x, z, d) for x, z in ((12, 343.6), (13.4, 350.4), (30, 349.4), (47, 351), (49, 345), (30, 342.4)) for d in (-9, 4.6)] +
          [eye_pt(x, z, 6.4) for x, z in ((14, 345), (15, 348.6), (30, 347.6), (46, 349), (30, 344.4))], s)


def tusk(a, s):
    """Бивень-трость: изогнутая труба из колец красный — белый, от угла пасти вниз-наружу и вверх; кончик белый."""
    pts = [(34, 708, 404), (46, 700, 418), (60, 693, 423), (72, 687, 412), (76, 682, 394), (72, 677, 375), (65, 673, 362), (60, 671, 355)]
    ws = [22, 22, 21, 19.5, 18, 16, 14, 12]
    tube(a, ["red" if i % 2 else "wht" for i in range(len(pts) - 1)], pts, ws, ws, s=s, up=(0, 1, 0), six=True)
    from d107_boss_kit import ring
    p = V(s * 60, 671, 355)
    q = V(s * 57, 670, 345)
    KIT.hull(a, "wht", ring(p, p - V(s * 65, 673, 362), KIT.px(12), KIT.px(12), (0, 1, 0), True) + [q])


def mouth(a):
    if STERN:
        M(a, "mouth", [(20, 664, 408), (26, 700, 404), (28, 716, 414), (18, 664, 428), (24, 712, 428)])
        M(a, "tongue", [(10, 672, 423), (12, 702, 419), (8, 674, 428)])
        for _, s in SIDES:
            for x in (5, 13):
                tooth(a, x, 655, 410, 2.6, 7, s)
    a.group = "Jaw"
    if STERN:
        M(a, "faceD", sec(662, (18, 422), (23, 426), (22, 438), (16, 442)) + sec(728, (30, 412), (38, 418), (36, 434), (26, 442)))
        M(a, "snoutD", [(x, y, z) for y in (659.4, 664) for x, z in ((0, 436), (20, 436), (19, 444), (0, 445))])
        for _, s in SIDES:
            tooth(a, 21, 664, 425, 3.2, -14, s)
            tooth(a, 9, 663, 425, 2.4, -6, s)
    else:
        M(a, "faceD", sec(658, (20, 410), (25, 414), (24, 428), (18, 432)) + sec(728, (30, 404), (38, 410), (36, 428), (26, 436)))
        M(a, "snoutD", [(x, y, z) for y in (655.4, 660) for x, z in ((0, 424), (21, 424), (20, 432), (0, 433))])
        M(a, "lip", [(22, 652.4, 409), (26, 652.4, 412), (30, 710, 403), (34, 710, 407)])
        for _, s in SIDES:
            tooth(a, 21, 657, 413.5, 2.8, -9.5, s)


# ── ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────
def hoof(a, prof, tip, xs, s):
    """Копыто: два пальца с щелью, светлые концы спереди."""
    for x0, x1 in xs:
        P(a, "hoof", prof, x0, x1, s, 0.97)
        P(a, "hoofL", tip, x0 + 1, x1 - 1, s)


def legs(a):
    for t, s in SIDES:
        a.group = "UpperF" + t
        P(a, "fur", [(794, 382), (836, 370), (870, 386), (870, 440), (858, 464), (808, 464), (796, 440)], 44, 92, s, 0.9)
        plate(a, 830, 408, 33, 36, 88, s)
        a.group = "LowerF" + t
        P(a, "furD", [(806, 456), (858, 456), (854, 516), (808, 516)], 48, 94, s, 0.96)
        H(a, "glow", [(x, y, z) for x in (58, 84) for y in (802, 808) for z in (457, 471)], s)
        cuff(a, 803, 859, 480, 512, 46, 96, s)
        a.group = "FootF" + t
        P(a, "furD", [(806, 511), (856, 511), (858, 530), (806, 530)], 49, 93, s, 0.96)
        hoof(a, [(800, 522), (858, 522), (862, 548), (790, 548), (788, 538)], [(785, 537), (800, 532), (800, 547.6), (784, 547.6)], ((42, 68.5), (71.5, 98)), s)

        a.group = "ThighB" + t
        P(a, "fur", [(930, 376), (972, 366), (1000, 388), (1002, 436), (988, 468), (952, 470), (932, 440)], 8, 54, s, 0.92)
        plate(a, 966, 422, 28, 40, 52, s)
        a.group = "ShinB" + t
        P(a, "furD", [(954, 462), (998, 462), (1014, 488), (1018, 516), (976, 516), (964, 490)], 12, 50, s, 0.96)
        cuff(a, 973, 1023, 490, 517, 10, 52, s)
        a.group = "FootB" + t
        P(a, "furD", [(974, 514), (1020, 514), (1022, 530), (972, 530)], 13, 49, s, 0.96)
        hoof(a, [(970, 522), (1022, 522), (1024, 548), (956, 548), (954, 538)], [(951, 537), (966, 532), (966, 547.6), (950, 547.6)], ((8, 29.5), (32.5, 54)), s)


# ── хвост ─────────────────────────────────────────────────────────────────────────────────────────────────────
def tail(a):
    a.group = "Tail"
    tube(a, ["furD", "fur"], [(0, 994, 396), (0, 1030, 402), (0, 1058, 391)], [13, 10, 8], [13, 10, 8], up=(1, 0, 0), step=0.94)
    a.group = "TailCap"
    shard(a, "cry", (0, 1056, 394), (0, 1080, 342), 9)
    shard(a, "cryD", (0, 1058, 394), (0, 1098, 362), 7, light=None, turn=30)
    for _, s in SIDES:
        shard(a, "cry", (3, 1055, 395), (11, 1068, 352), 6, s, light=None)


# ── для запекания (d107_boss_export.py) ───────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z5PeppermintBoar", "en": "Peppermint Boar", "ru": "Леденцовый вепрь"}
RIG = {"Body": (V(0, 900, 400), "Root", "body", "spine"), "Head": (V(0, 772, 370), "Body", "head", "neck"), "Jaw": (V(0, 722, 414), "Head", "head", "jaw"),
       "Tail": (V(0, 996, 396), "Body", "tail", "tail"), "TailCap": (V(0, 1056, 392), "Tail", "sway", None)}
BEND = {}
for _t, _s in SIDES:
    RIG["UpperF" + _t] = (V(_s * 70, 830, 400), "Body", "leg", "hip")
    RIG["LowerF" + _t] = (V(_s * 72, 832, 458), "UpperF" + _t, "leg", "knee")
    RIG["FootF" + _t] = (V(_s * 72, 830, 513), "LowerF" + _t, "leg", "ankle")
    RIG["ThighB" + _t] = (V(_s * 32, 966, 410), "Body", "leg", "hip")
    RIG["ShinB" + _t] = (V(_s * 32, 984, 466), "ThighB" + _t, "leg", "knee")
    RIG["FootB" + _t] = (V(_s * 32, 1000, 515), "ShinB" + _t, "leg", "ankle")
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
RIG = {k: (Vector((c[0].x * wide(k), c[0].y, c[0].z)), *c[1:]) for k, c in RIG.items()}
EYES = [V(_s * 29, 704, 359) for _, _s in SIDES]
GLOW = ("iris", "cry", "cryL", "cryD", "glow", "gem", "gemL", "zig")
EMIT = {"iris": 0.5, "cry": 0.3, "cryL": 0.45, "cryD": 0.25, "glow": 0.5, "gem": 0.4, "gemL": 0.5, "zig": 0.55}
FACE = ("eyeW", "iris", "pupil", "glint", "socket", "fang", "mouth", "tongue", "lip", "nostril")
SHARP = ()
ROUGH = 0.8  # тело матовое


def build():
    a = S.Art("Z5PeppermintBoar", ring_z0=1.2)
    colors(a)
    widen(a)
    for part in (body, head, legs, tail):
        part(a)
    return a


def views(prev, obj, out):
    from z4_stump_boss import cycles
    cycles(prev.scene)
    only, shot = os.environ.get("D107_VIEWS"), prev.shot  # D107_VIEWS=front,face_q34 — только эти кадры
    if only:
        prev.shot = lambda path, *r: shot(path, *r) if os.path.basename(path)[:-4] in only.split(",") else path
    KIT.views(prev, out, V(0, 872, 400), 6.4, V(0, 706, 362), 4.6)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "boar_boss")
