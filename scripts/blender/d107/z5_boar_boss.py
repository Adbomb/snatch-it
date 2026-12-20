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
from d107_boss_kit import S, STERN, V, box2, sec, tube  # noqa: E402

from d107_boss_kit import H, M  # noqa: E402  (гранёные блоки без фаски, как hull у кирина: блик на ребре — a.finish)

KIT.setup(0.0169, 860, 548)  # масштаб предметов, как у кирина и боссов: рост ≈ 5 — квадраты D39 той же величины
SIDES = (("L", 1), ("R", -1))

WIDE = {"Head": 1.22, "Jaw": 1.22, "Body": 1.04, "Tail": 1.0, "TailCap": 1.0}  # замер ширины по высоте, лист спереди / модель спереди (2026-12-20): ×1.2
WIDE_LEG = 1.0  # ноги уже корпуса: спереди между ними просвет, как на листе
HEAD_K, HEAD_P = 1.06, (0, 772, 372)  # голова и челюсть крупнее набранного вокруг шеи: на листе спереди голова закрывает грудь (чиби)


def wide(grp):
    return WIDE.get(grp, WIDE_LEG)


def widen(a):
    """Деталь растягивается от середины по ширине (как у волка); самоцветы — сдвиг без растяжки."""
    add = a._add

    def wider(bm, key, planes, matrix):
        k = wide(a.group)
        big = a.group in ("Head", "Jaw")
        if k == 1.0 and not big:
            return add(bm, key, planes, matrix)
        full = matrix if matrix is not None else Matrix.Identity(4)
        old = a.transform
        if old is not None:
            full = old @ full
        if key in ("gem", "gemL", "medal", "medalD"):  # самоцвет и медальон — сдвиг без растяжки, остаются ровными
            mid = sum((full @ v.co).x for v in bm.verts) / len(bm.verts)
            full = Matrix.Translation((mid * (k - 1), 0, 0)) @ full
        else:
            full = Matrix.Scale(k, 4, (1, 0, 0)) @ full
        if big:
            c = V(*HEAD_P)
            full = Matrix.Translation(c) @ Matrix.Scale(HEAD_K, 4) @ Matrix.Translation(-c) @ full
        a.transform = None
        try:
            return add(bm, key, planes, full)
        finally:
            a.transform = old

    a._add = wider


# ── краска ────────────────────────────────────────────────────────────────────────────────────────────────────
# Цвета: оттенок — с листа, насыщенность выше листа (правило «сочно», CREATURE_QUALITY п. 10); белое и серое — чистые.
# Краска без волокна и плит: «доски» на шерсти читались деревом (владелец 2026-12-20, круг 1). Форму держат ступени
# деталей, тень в стыках и светлая кромка (a.finish).
FUR = {"fur": "29466F", "furL": "44699F", "furD": "1E355A", "furDD": "122039", "belly": "30496F"}
FADE = {"fur": (455, 390, 0.72), "furD": (458, 395, 0.74)}
SMOOTH = {"face": "3B5888", "faceL": "5F82B8", "faceD": "283F6A", "brow": "1B2A4E", "snout": "5A6684", "snoutD": "3E4862", "earIn": "8E8AA4"}
PLAIN = {"red": "D8333F", "wht": "E8ECF0", "rim": "B8BEC8", "stud": "9AA3AE", "col": "4A5260", "colD": "343A46", "hoof": "262B36", "hoofL": "4E5666",
         "medal": "7A848E", "medalD": "4E5660", "nostril": "12131C", "mouth": "3A1B22", "tongue": "8E3B48", "fang": "EFE4CC", "lip": "1E2440",
         "eyeW": "EEF4F6", "iris": "2FD0DA", "irisD": "1A8496", "pupil": "10202C", "glint": "FFFFFF", "socket": "121830",
         "cry": "4FE0E0", "cryL": "ABF7F5", "cryD": "25B0BC", "glow": "6FF0EE", "gem": "3FE0E8", "gemL": "B4FBF6", "zig": "66F2F0"}


def colors(a):
    """Как у кирина: основные цвета — с квадратами D39 (rings=True), мелочь — ровным цветом."""
    for key, code in {**FUR, **SMOOTH, **PLAIN}.items():
        a.paint(key, code, rings=key in RINGS)
    a.finish = {"edge": 0.04, "shadow": (0.13, 0.13, 0.22), "skip": GLOW + ("pupil", "glint", "mouth", "eyeW", "socket", "nostril", "snoutD")}


RINGS = set(FUR) | {"face", "faceL", "faceD", "snout", "red", "wht", "col", "colD", "hoof", "rim", "medal"}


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


def cuff(a, y0, y1, z0, z1, x0, x1, s, studs=("front", "side")):  # noqa — прямой браслет (не на ногах)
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
            if inside(iu, iv) and (iu + iv) % 4 == 0 and iv % 2 == 0:  # кубики по середине красной полосы, через один — узор, а не шум
                key = "red"
                P(a, key, box2(u0 + iu * cell + 1, u0 + (iu + 1) * cell - 1, v0 + iv * cell + 1, v0 + (iv + 1) * cell - 1), face - 1, face + 4.6, s, 0.9)


def bars(a, key, pts, xs, s, w=1.7):
    """Ломаная светящаяся линия по боку: ступени из брусков; xs(строка) — где бок."""
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(pts, pts[1:])):
        e = w if i % 2 == 0 else w * 0.8  # через одну тоньше и ниже: на стыках нет совпадающих граней
        ya, yb, za, zb = min(y0, y1) - e, max(y0, y1) + e, min(z0, z1) - e, max(z0, z1) + e
        x = xs((za + zb) / 2)
        P(a, key, box2(ya, yb, za, zb), x - 4 - 0.7 * (i % 2), x + 1.8 - 0.9 * (i % 2), s)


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
    M(a, "fur", shift(CHEST, -3.5) + BARREL)
    M(a, "fur", shift(BARREL, -2) + HIP)
    M(a, "furD", shift(HIP, -2) + RUMP)
    M(a, "belly", [(26, 822, 446), (32, 900, 448), (22, 822, 461), (28, 900, 461)])
    for _, s in SIDES:
        tiers(a, s)
        bars(a, "zig", [(794, 377), (808, 377), (808, 364), (828, 364), (853, 366)], lambda z: 71.5 - max(0.0, z - 362) * 0.1, s)
    rump(a)
    collar(a)
    saddle(a)
    crest(a)


def rump(a):
    """Круп сзади ступенями (лист, вид сзади): три гранёные плиты от хвоста вниз, каждая ниже — шире и дальше назад."""
    for i, (z0, z1, w, y) in enumerate(((372, 398, 24, 1007), (396, 424, 30, 1009.5), (422, 450, 26, 1006))):
        M(a, ("furL", "fur", "furD")[i], [(x, yy, z) for x, z in ((w, z0), (w - 3, z1), (w * 0.3, z1 + 1), (w * 0.3, z0 - 1)) for yy in (y - 16, y)])
    for _, s in SIDES:
        P(a, "fur", [(966, 360), (996, 372), (1002, 396), (972, 386)], 30, 44, s, 0.94)


def tiers(a, s):
    """Бок ярусами, как на листе: гранёные плиты ступенями от холки вниз-назад, верх каждой светлее (свет сверху),
    нижний край лесенкой; светящиеся ломаные — по краю ступеней. Плиты — между наплечником и набедренником."""
    def xs(y, z):  # бок корпуса в этом месте (между сечениями BARREL и HIP)
        t = min(1.0, max(0.0, (y - 880) / 70))
        hw = [(334, 62 - 14 * t), (382, 68 - 15 * t), (430, 62 - 14 * t), (456, 38 - 8 * t)]
        for (z0, x0), (z1, x1) in zip(hw, hw[1:]):
            if z <= z1:
                return x0 + (x1 - x0) * max(0.0, (z - z0) / (z1 - z0))
        return hw[-1][1]
    # (столбец от, до; строка верх, низ; вылет; ключ) — ряды сверху вниз, каждый ниже выходит меньше
    rows = (((858, 884, 352, 384, 6.5, "furL"), (886, 914, 356, 386, 6.0, "fur"), (916, 944, 360, 390, 5.5, "furL")),
            ((862, 879, 386, 416, 5.0, "fur"), (882, 904, 388, 420, 4.6, "furD"), (906, 932, 392, 424, 4.2, "fur")),
            ((866, 890, 418, 446, 3.6, "furD"), (892, 918, 422, 448, 3.2, "fur"), (920, 938, 426, 450, 2.8, "furD")))
    for r, row in enumerate(rows):
        for i, (y0, y1, z0, z1, d, key) in enumerate(row):
            x = xs((y0 + y1) / 2, (z0 + z1) / 2) - 0.6 * i - 0.25 * r
            P(a, key, [(y0, z0), (y1, z0), (y1, z1 - 4), (y1 - 6, z1), (y0, z1)], x - 8, x + d, s, 0.95)
    bars(a, "zig", [(860, 386), (870, 386), (870, 380), (884, 380), (884, 386), (900, 386), (900, 380)], lambda z: xs(880, z) + 7.2, s)
    bars(a, "zig", [(911, 354), (911, 368), (904, 368), (904, 400), (896, 400), (896, 418), (886, 418), (886, 436), (864, 436)],
         lambda z: xs(900, z) + (6.2 if z < 388 else 4.8 if z < 420 else 3.4), s)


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
    """Седло — сахарная корка, как на листе: пиксельные полосы наискось лесенкой (низ полосы впереди верха), красная
    через белую, по 2 клетки (клетка ~11 px листа). Дуга поперёк спины режется на ряды по клетке; в каждом ряду
    полосы сдвинуты на клетку — отсюда ступени. Красные клетки выше белых — лесенка видна объёмом, не только цветом."""
    Y0, Y1, C, NSEG = 794, 910, 11.0, 12

    def prof(y):
        """Сечение как на листе: плоский верх, скруглённый угол, отвесный бок; точки через равную длину дуги."""
        t = min(1.0, max(0.0, (y - 820) / 80))
        top, bot = 298 + 16 * t, 362 + 8 * t
        path = [Vector(p) for p in ((0, top), (42, top + 1), (57, top + 6), (66, top + 17), (69, bot))]
        lens = [(q - p).length for p, q in zip(path, path[1:])]
        out, total = [], sum(lens)
        for i in range(NSEG + 1):
            d, k = total * i / NSEG, 0
            while k < len(lens) - 1 and d > lens[k]:
                d -= lens[k]
                k += 1
            q = path[k].lerp(path[k + 1], min(1.0, d / lens[k]))
            out.append((q.x, q.y))
        return out
    nk = int((Y1 - Y0) // C) + 1
    for side in (1, -1):
        for j in range(NSEG):
            if j == 0 and side < 0:
                continue  # верхний ряд — один через хребет
            f0, f1 = Y0 + 0.37 * j + 0.15 * (side < 0), Y1 - 0.37 * j - 0.15 * (side < 0)  # торцы рядов не в одной плоскости
            runs, k = [], 0
            while k < nk:
                red = ((k + j) // 2) % 2 == 0
                k1 = k + 1
                while k1 < nk and (((k1 + j) // 2) % 2 == 0) == red:
                    k1 += 1
                runs.append((k, k1, red))
                k = k1
            for k0, k1, red in runs:
                ya, yb = max(f0, Y0 + k0 * C + 0.2), min(f1, Y0 + k1 * C - 0.2)
                if yb - ya < 2.5:
                    continue
                th = (11.5 if red else 9.0) - 2.0 * (j == 0)
                pts = []
                for y in (ya, yb):
                    pr = prof(y)
                    (xa, za), (xb, zb) = pr[j], pr[j + 1]
                    n = Vector((zb - za, -(xb - xa)))
                    n = n.normalized() if n.length else Vector((0, -1))
                    if n.dot(Vector(((xa + xb) / 2, (za + zb) / 2 - 400))) < 0:
                        n = -n
                    for x, z in ((xa, za), (xb, zb)):
                        for d in (-2.5, th):
                            pts.append((side * (x + n.x * d), y, z + n.y * d))
                            if j == 0:
                                pts.append((-side * (x + n.x * d), y, z + n.y * d))
                H(a, "red" if red else "wht", pts)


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
    M(a, "snout", [(x, y, z) for y in (644, 662) for x, z in ((0, 368), (23, 368), (32, 377), (32, 403), (23, 412.6), (0, 412.6))])
    for _, s in SIDES:
        H(a, "nostril", [(x, y, z) for x, z in ((7, 383), (17, 383), (20, 389), (18, 399), (8, 399), (5.6, 391)) for y in (642.8, 647)], s)
        cheek(a, s)
        ear(a, s)
        face(a, s)
        tusk(a, s)
    shard(a, "cry", (0, 724, 330), (0, 716, 259), 15)  # большой кристалл на лбу: верх после HEAD_K — строка 252, как на листе
    shard(a, "cryD", (0, 746, 322), (0, 752, 268), 11, light=None)
    mouth(a)


def cheek(a, s):
    H(a, "face", [(36, 706, 374), (56, 712, 371), (62, 738, 366), (60, 744, 398), (50, 716, 406), (34, 708, 402)], s)
    H(a, "faceL", [(x, y, z) for x, z in ((32, 377), (48, 374.6), (50, 382), (36, 386)) for y in (704, 709)], s)
    ruff(a, s)


def ruff(a, s):
    """Грива-воротник, как на листе: два слоя гранёных клоков веером вокруг затылка — от основания уха до горла,
    острия назад и наружу; задний слой длиннее и темнее (как языки гривы кирина, рядами внахлёст)."""
    for layer, (y, r, ln, back, step, off, keys, th) in enumerate(((762, 50, 40, 26, 22, 0, ("furD", "furDD"), 9.0),
                                                                    (742, 54, 30, 20, 22, 11, ("fur", "furL"), 7.4))):
        for i, ang in enumerate(range(78 - off, -100, -step)):
            c, d = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            o = (r * c, y + 0.7 * i, 372 - r * d)
            k = 1.0 - 0.18 * abs(ang - 10) / 90  # средние (на скуле) — самые длинные
            t = (o[0] + ln * k * c, o[1] + back * k, o[2] - ln * k * d)
            leaf(a, keys[i % 2], o, t, 17 - 2 * layer, th + 0.3 * (i % 3), s, (c, 0.2, -d), tip=0.16)


def ear(a, s):
    """Ухо треугольником вверх-наружу: тёмная задняя плита, серая раковина спереди."""
    t, n = Vector((0.85, 0.53)), Vector((0.53, -0.85))  # плоскость уха: вдоль — наружу-назад, лицом — вперёд-наружу

    def at(u, z, d):
        p = Vector((44, 754)) + t * u + n * d
        return (p.x, p.y, z)
    H(a, "faceD", [at(u, z, d) for u, z in ((50, 292), (-6, 302), (0, 328), (28, 346)) for d in (-10, 0)], s)  # остриём в сторону, как на листе спереди
    H(a, "earIn", [at(u, z, d) for u, z in ((44, 298), (0, 306), (4, 324), (24, 337)) for d in (-0.6, 3.4)], s)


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
        look(28.6, 359.6, 6.4, 6.4, 0.4, 1.22)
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
    pts = [(30, 708, 404), (42, 701, 418), (55, 695, 422), (64, 690, 411), (66, 686, 394), (62, 682, 378), (57, 679, 366), (53, 677, 358)]
    ws = [15, 15, 14.5, 13.5, 12.5, 11.5, 10.5, 9]  # тоньше: на листе бивень ≈ 0,13 ширины морды
    tube(a, ["red" if i % 2 else "wht" for i in range(len(pts) - 1)], pts, ws, ws, s=s, up=(0, 1, 0), six=True)
    from d107_boss_kit import ring
    p = V(s * 53, 677, 358)
    q = V(s * 51, 676, 349)
    KIT.hull(a, "wht", ring(p, p - V(s * 57, 679, 366), KIT.px(9), KIT.px(9), (0, 1, 0), True) + [q])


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
def seg(p0, p1, w0, w1, t0=0.0, t1=1.0):
    """Четырёхугольник вида сбоку вдоль отрезка p0 → p1 (столбец, строка): ширина w0 у p0, w1 у p1; t0…t1 — часть отрезка."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    n = Vector((-d.y, d.x))
    q0, q1 = p0.lerp(p1, t0), p0.lerp(p1, t1)
    wa, wb = w0 + (w1 - w0) * t0, w0 + (w1 - w0) * t1
    return [tuple(q0 - n * wa / 2), tuple(q1 - n * wb / 2), tuple(q1 + n * wb / 2), tuple(q0 + n * wa / 2)]


def band(a, p0, p1, w0, w1, t0, t1, x0, x1, s):
    """Браслет поперёк ноги: красная полоса, серые канты, пирамидки спереди и снаружи."""
    P(a, "red", seg(p0, p1, w0 + 5, w1 + 5, t0 + 0.035, t1 - 0.035), x0 - 2.6, x1 + 2.6, s)
    for e, (ta, tb) in enumerate(((t0, t0 + 0.05), (t1 - 0.05, t1))):
        P(a, "rim", seg(p0, p1, w0 + 7.6, w1 + 7.6, ta, tb), x0 - 3.9 + 0.5 * e, x1 + 3.9 - 0.5 * e, s)
    c = Vector(p0).lerp(Vector(p1), (t0 + t1) / 2)
    d = (Vector(p1) - Vector(p0)).normalized()
    n = Vector((-d.y, d.x))
    if n.x > 0:
        n = -n  # вперёд (к морде: столбец меньше)
    w = (w0 + w1) / 2 / 2 + 2.5
    f = c + n * w
    xc = (x0 + x1) / 2
    H(a, "stud", [(xc + i * 5, f.x + d.x * j * 5 - n.x, f.y + d.y * j * 5 - n.y) for i in (-1, 1) for j in (-1, 1)] + [(xc, f.x + n.x * 6, f.y + n.y * 6)], s)
    H(a, "stud", [(x1 + 2, c.x + d.x * j * 5 + n.x * i * 5, c.y + d.y * j * 5 + n.y * i * 5) for i in (-1, 1) for j in (-1, 1)] + [(x1 + 9, c.x, c.y)], s)


def hoof(a, y_back, y_tip, xs, s):
    """Копыто: два пальца с щелью, носок вперёд и вниз; светлый серый край подошвы спереди."""
    for x0, x1 in xs:
        P(a, "hoof", [(y_back, 518), (y_back - 18, 518), (y_tip + 8, 530), (y_tip, 548), (y_back + 2, 548)], x0, x1, s, 0.97)
        P(a, "hoofL", [(y_tip + 3, 538), (y_tip + 14, 535), (y_tip + 13, 547.6), (y_tip - 1, 547.6)], x0 + 1, x1 - 1, s)


# Ноги по листу сбоку: передняя — плечо под наплечником, локоть назад (845, 462), предплечье вперёд-вниз, копыто
# впереди (носок 760); задняя — бедро под набедренником, голень вперёд-вниз, копыто под брюхом (носок 912).
FL = ((846, 456), (812, 512))  # локоть → запястье
HL = ((984, 462), (952, 512))  # колено → скакательный


def legs(a):
    for t, s in SIDES:
        a.group = "UpperF" + t
        P(a, "fur", [(794, 382), (836, 370), (870, 386), (872, 440), (862, 470), (826, 470), (798, 440)], 44, 92, s, 0.9)
        plate(a, 830, 408, 33, 36, 88, s)
        a.group = "LowerF" + t
        P(a, "furD", seg(*FL, 46, 40, -0.12, 1.06), 48, 91, s, 0.96)
        H(a, "glow", [(x, y, z) for x in (58, 82) for y, z in seg(*FL, 46.6, 40.6, 0.02, 0.2)], s)
        band(a, *FL, 46, 40, 0.5, 0.86, 46, 94, s)
        a.group = "FootF" + t
        P(a, "furD", seg(FL[1], (800, 528), 40, 38, -0.2, 1.0), 49, 90, s, 0.96)
        hoof(a, 818, 762, ((44, 68.5), (71.5, 96)), s)

        a.group = "ThighB" + t
        P(a, "fur", [(930, 376), (972, 366), (1000, 388), (1002, 436), (990, 470), (952, 470), (932, 440)], 8, 54, s, 0.92)
        plate(a, 966, 422, 28, 40, 52, s)
        a.group = "ShinB" + t
        P(a, "furD", seg(*HL, 42, 38, -0.12, 1.06), 12, 50, s, 0.96)
        band(a, *HL, 42, 38, 0.46, 0.84, 10, 52, s)
        a.group = "FootB" + t
        P(a, "furD", seg(HL[1], (944, 528), 38, 36, -0.2, 1.0), 13, 49, s, 0.96)
        hoof(a, 966, 912, ((9, 29.5), (32.5, 53)), s)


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


def hk(v):
    """Точка головы после увеличения (HEAD_K вокруг шеи)."""
    c = V(*HEAD_P)
    return c + (v - c) * HEAD_K


META = {"id": "Z5PeppermintBoar", "en": "Peppermint Boar", "ru": "Леденцовый вепрь"}
RIG = {"Body": (V(0, 900, 400), "Root", "body", "spine"), "Head": (V(0, 772, 370), "Body", "head", "neck"), "Jaw": (hk(V(0, 722, 414)), "Head", "head", "jaw"),
       "Tail": (V(0, 996, 396), "Body", "tail", "tail"), "TailCap": (V(0, 1056, 392), "Tail", "sway", None)}
BEND = {}
for _t, _s in SIDES:
    RIG["UpperF" + _t] = (V(_s * 70, 830, 400), "Body", "leg", "hip")
    RIG["LowerF" + _t] = (V(_s * 70, 846, 456), "UpperF" + _t, "leg", "knee")
    RIG["FootF" + _t] = (V(_s * 70, 812, 512), "LowerF" + _t, "leg", "ankle")
    RIG["ThighB" + _t] = (V(_s * 32, 966, 410), "Body", "leg", "hip")
    RIG["ShinB" + _t] = (V(_s * 31, 984, 462), "ThighB" + _t, "leg", "knee")
    RIG["FootB" + _t] = (V(_s * 31, 952, 512), "ShinB" + _t, "leg", "ankle")
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
RIG = {k: (Vector((c[0].x * wide(k), c[0].y, c[0].z)), *c[1:]) for k, c in RIG.items()}
EYES = [hk(V(_s * 29 * WIDE["Head"], 704, 359)) for _, _s in SIDES]
GLOW = ("iris", "cry", "cryL", "cryD", "glow", "gem", "gemL", "zig")
EMIT = {"iris": 0.5, "cry": 0.3, "cryL": 0.45, "cryD": 0.25, "glow": 0.5, "gem": 0.4, "gemL": 0.5, "zig": 0.55}
FACE = ("eyeW", "iris", "pupil", "glint", "socket", "fang", "mouth", "tongue", "lip", "nostril")
SHARP = ()
ROUGH = 0.55  # леденец и гладкая шерсть: лёгкий блеск, как на листе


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
    ks = KIT.CFG["K"] / 0.0145
    ob = tuple(float(v) for v in os.environ.get("D107_OBRAZ", "-58,0.42").split(","))  # ракурс 3/4 листа
    KIT.views(prev, out, V(0, 872, 400), 6.4 * ks, hk(V(0, 706, 362)), 4.6 * HEAD_K * ks, obraz=ob)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "boar_boss")
