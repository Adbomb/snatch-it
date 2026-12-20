"""Леденцовый вепрь (зона 5, D107 п. 6) — заново по устройству кирина (z3_kirin_boss.py), владелец 2026-12-20:
«делай так как кирина». Первые два круга (z5_boar_boss.py, сечения набора D107) отклонены: «деревянный», «ужасно».

Как у кирина: тело — профиль сбоку и отдельные выпуклые массы плеча и бедра со ступенью-шапкой; щитки-леденцы на
массах; ноги — сужения (frustum) по суставам с браслетами; голова — гранёные блоки, лицевая плоскость клином, глаза
миндалём под веком (те же формы, что у кирина, ×0,7), тяжёлые брови; грива — клоки рядами внахлёст; квадраты D39 на
крупных цветах; палитра с оттенками. Размеры сняты по сетке листа (assets/concepts/refs_d107/z5_boar_ref.webp, не в
git): точки — (отступ от середины вида спереди, столбец вида сбоку, строка), V() переводит в студы, рост ≈ 5.
Части: Body, Head, Jaw, Tail, UpperF/LowerF, ThighB/ShinB (L, R). Морда в −y, левый бок +x, земля z = 0.

Запуск: blender --background --factory-startup --python z5_boar_kirin.py -- <папка кадров>
Окружение — как у d107_boss_kit: D107_MOOD = kind | stern, D107_CHECK = 1, D107_VIEWS = obraz,front…, D107_OBRAZ = угол,высота.
Зависит от: d107_boss_kit.py, z3_kirin_boss.py (hull, side, taper, clip, EYE), art_style.py.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d107_boss_kit as KIT  # noqa: E402
from d107_boss_kit import H, M, S, STERN, V, cull, px, tube  # noqa: E402,F401
from z3_kirin_boss import EYE as K_EYE  # noqa: E402
from z3_kirin_boss import SIDES, clip, hexa, hull, loose_parts, side, sx, taper  # noqa: E402,F401

KIT.setup(0.0169, 860, 548)  # пиксель листа → студы; столбец 860 — середина длины; строка 548 — земля


# ── цвета: сочнее листа (владелец 2026-12-19), белое и серое — чистые ──────────────────────────────────────────
MAIN = {"fur": "31507E", "furL": "4A6DA3", "furD": "243D63", "furDD": "172744", "belly": "3C5D8E", "lid": "3A5C90",
        "snout": "6E7C9A", "wht": "EEF1F4", "red": "D8333F", "col": "3E4656", "hoof": "2A2F3A"}
PLAIN = {"snoutD": "4D5874", "nostril": "1A2133", "rim": "B8BEC8", "stud": "9AA3AE", "colD": "2C323E", "hoofL": "59627A",
         "earIn": "8E8AA4", "cry": "4FE0E0", "cryL": "ABF7F5", "cryD": "25B0BC", "glow": "6FF0EE", "gem": "3FE0E8",
         "gemL": "B8FBF8", "eye": "F4F6F8", "line": "13203A", "irisD": "1592A0", "iris": "3FE3EC", "pupil": "0F1C2A",
         "glint": "FFFFFF", "brow": "1B2A4E", "mouth": "3A1A26", "tongue": "C9505F", "tooth": "F2EEE2"}
GLOW = ("iris", "cry", "cryL", "cryD", "glow", "gem", "gemL")
EMIT = {"iris": 0.5, "cry": 0.3, "cryL": 0.45, "cryD": 0.25, "glow": 0.55, "gem": 0.4, "gemL": 0.5}
FACE = ("eye", "iris", "irisD", "pupil", "glint", "tooth", "mouth", "tongue", "nostril", "line")
SHARP = ()
ROUGH = 0.55


def colors(a):
    for key, code in MAIN.items():
        a.paint(key, code, rings=True)
    for key, code in PLAIN.items():
        a.paint(key, code)
    a.finish = {"edge": 0.04, "shadow": (0.13, 0.13, 0.22), "skip": GLOW + ("pupil", "glint", "mouth", "eye", "line", "nostril")}


# ── инструменты в пикселях листа ──────────────────────────────────────────────────────────────────────────────
def yz(c, r):
    p = V(0, c, r)
    return (p.y, p.z)


def prof(a, key, pts, x0, x1, s=1, bevel=S.BEVEL):
    """Профиль сбоку (столбец, строка) — выпуклый, вытянут поперёк от отступа x0 до x1 (как side у кирина)."""
    side(a, key, [yz(c, r) for c, r in pts], *sx(s, px(x0), px(x1)), bevel=bevel)


def shrink(pts, k):
    cy, cz = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    return [(cy + (y - cy) * k, cz + (z - cz) * k) for y, z in pts]


def mass(a, key, pts, x0, x1, cap, s):
    """Масса плеча/бедра, как у кирина: профиль до x1 и ступенью выпуклая шапка (профиль сжат к середине)."""
    prof(a, key, pts, x0, x1, s)
    prof(a, key, shrink(pts, 0.84), x1 - 1.5, x1 + cap, s)


def seg(c0, r0, c1, r1, x):
    return V(x, c0, r0), V(x, c1, r1)


def cells(a, key, o, u, v, n, nu, nv, pat, h0, h1, gap=0.05):
    """Пиксельный узор по грани: o — угол, u и v — шаг ячейки, n — нормаль наружу; pat(i, j) — ячейка цветная.
    Подряд идущие ячейки ряда — одна плита (меньше треугольников)."""
    for j in range(nv):
        i = 0
        while i < nu:
            if not pat(i, j):
                i += 1
                continue
            k = i
            while k < nu and pat(k, j):
                k += 1
            p0 = o + u * (i + gap) + v * (j + gap)
            du, dv = u * (k - i - 2 * gap), v * (1 - 2 * gap)
            hull(a, key, [p0 + du * e + dv * f + n * h for e in (0, 1) for f in (0, 1) for h in (h0, h1)])
            i = k


def stripe(i, j, w=2, period=2):
    """Ступенчатые полосы наискось, как леденцовый узор листа: красная полоса w ячеек из period · w."""
    return ((i + j) // w) % period == 0


def shard(a, key, base, tip, r, s=1, n=6, light="cryL", turn=0.0):
    """Кристалл-леденец: шестигранник, утопленный основанием, острый конец; светлая грань — второй осколок."""
    b, t = Vector(base), Vector(tip)
    d = (t - b).normalized()
    u = d.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-6 else Vector((1, 0, 0))
    v = d.cross(u)

    def ring(c, rr):
        return [c + (u * math.cos(math.radians(360 / n * i + turn)) + v * math.sin(math.radians(360 / n * i + turn))) * rr for i in range(n)]
    m = b.lerp(t, 0.55)
    H(a, key, [tuple(p) for p in ring(b - d * 6, r * 0.86) + ring(m, r) + [t]], s)
    if light:
        o = u * r * 0.42 - v * r * 0.3
        H(a, light, [tuple(p) for p in ring(b - d * 4 + o, r * 0.46) + ring(m + o * 1.25, r * 0.5) + [t + o * 0.18 - d * 3]], s)


def leaf(a, key, o, t, h, th, s=1, out=(1, 0, 0), tip=0.16):
    """Клок шерсти: плоский гранёный язык шириной h и толщиной th, ребро посередине, конец острый."""
    o, t, n = Vector(o), Vector(t), Vector(out)
    d = (t - o).normalized()
    n = (n - d * n.dot(d)).normalized()
    u = d.cross(n)
    m = o.lerp(t, 0.45)
    H(a, key, [tuple(o + u * j * h * 0.36 + n * i * th * 0.5) for i in (-1, 1) for j in (-1, 1)] + [tuple(m + u * j * h * 0.5) for j in (-1, 1)] +
      [tuple(m + n * i * th * 0.6) for i in (-1, 1)] + [tuple(t + u * j * h * tip * 0.5) for j in (-1, 1)], s)


def pyramid(a, key, c, r, x, s, size=6, out=8):
    """Пирамидка-заклёпка на боковой грани x (квадратная, D36)."""
    H(a, key, [(x - 1, c + i * size, r + j * size) for i in (-1, 1) for j in (-1, 1)] + [(x + out, c, r)], s)


def tooth(a, x, c, r, w, h, s):
    H(a, "tooth", [(x - w, c - w, r), (x + w, c - w * 0.6, r), (x - w, c + w, r), (x + w, c + w, r), (x - 0.5, c - 0.5, r + h), (x + 0.5, c + 0.5, r + h)], s)


# ── корпус: бочка профилем, массы плеч и бёдер, ярусы бока, седло-леденец, ошейник ───────────────────────────
CORE = [(768, 330), (800, 304), (900, 342), (962, 368), (1004, 390), (1010, 426), (1000, 458), (960, 472), (860, 471), (790, 466), (768, 440)]
SHOULDER = [(796, 360), (816, 358), (856, 360), (882, 376), (886, 420), (868, 462), (822, 476), (796, 444)]  # верх под седлом
HAUNCH = [(922, 390), (944, 368), (986, 372), (1010, 402), (1008, 450), (982, 480), (942, 478), (920, 442)]
X_SH, CAP_SH, X_HA, CAP_HA = 88, 7, 74, 7


def body(a):
    a.group = "Body"
    prof(a, "fur", CORE, -64, 64, bevel=0.0)
    prof(a, "furD", [(756, 420), (800, 418), (800, 478), (764, 480), (752, 452)], -58, 58)  # грудь под мордой
    prof(a, "belly", [(800, 458), (930, 462), (930, 477), (800, 476)], -50, 50)
    # хребет за седлом: тёмные плиты по склону спины
    for i, (c0, c1) in enumerate(((896, 934), (934, 968), (968, 1002))):
        t0, t1 = (lambda c: 342 + (c - 900) * 0.43)(c0), (lambda c: 342 + (c - 900) * 0.43)(c1)
        w = 42 + 3 * i
        prof(a, "furD", [(c0, t0 - 6), (c1 - 2, t1 - 6), (c1, t1 + 12), (c0, t0 + 12)], -w, w)
    for i, (z0, z1, w, c) in enumerate(((392, 418, 40, 1013), (416, 444, 48, 1015.5), (442, 462, 40, 1011))):  # круп ступенями
        M(a, ("furL", "fur", "furD")[i], [(x, cc, z) for x, z in ((w, z0), (w - 3, z1), (w * 0.3, z1 + 1), (w * 0.3, z0 - 1)) for cc in (c - 16, c)])
    for _, s in SIDES:
        flank(a, s)
    saddle(a)
    collar(a)
    crest(a, 790)
    # медальон на груди: серая шестигранная оправа, светящийся камень
    zc = V(0, 0, 468).z
    a.prism("col", hexa(0.0, zc, px(18)), V(0, 753, 0).y, V(0, 763, 0).y, axis="y")
    a.prism("gem", hexa(0.0, zc, px(12)), V(0, 750, 0).y, V(0, 754, 0).y, axis="y", bevel=0.0)
    a.prism("gemL", hexa(-px(3), zc + px(3), px(4)), V(0, 749.2, 0).y, V(0, 751, 0).y, axis="y", bevel=0.0)


def flank(a, s):
    """Бок между плечом и бедром — ярусы гранёных плит, каждый ниже выходит меньше; под нависанием — светящаяся
    полоса (на листе — бирюзовая ломаная по ступеням)."""
    rows = ((360, 394, 80, ("furL", "fur")), (392, 430, 75, ("fur", "furD")), (428, 466, 70, ("furD", "fur")))
    for r, (z0, z1, x, keys) in enumerate(rows):
        for i, (c0, c1) in enumerate(((872 - 2 * r, 904), (902 + 1.5 * r, 934 - 2 * r))):
            t = z0 + 1.5 * i  # соседние плиты ряда — верх на разной высоте: нет совпадающих граней
            prof(a, keys[i], [(c0, t), (c1, t), (c1, z1 - 5), (c1 - 5, z1), (c0, z1)], 56, x - 0.6 * i, s)
        if r:
            prof(a, "glow", [(875.3 - 2 * r, z0 + 0.5), (929 - 2 * r, z0 + 0.5), (929 - 2 * r, z0 + 4.5), (875.3 - 2 * r, z0 + 4.5)], 56, x + 2.2, s, bevel=0.0)
    prof(a, "glow", [(906, 394), (909, 394), (909, 426), (906, 426)], 56, 77.7, s, bevel=0.0)  # ступень вниз между плитами


def saddle(a):
    """Седло-леденец на холке: трапеция (верх ±60, низ ±92 — накрывает плечи), белое с красными ступенчатыми
    полосами наискось, бирюзовая кромка снизу."""
    top, bot = (62, 306), (92, 366)  # бок седла — плоскость от верхнего ребра (после скоса) до низа
    M(a, "wht", [(52, 800, 298), (52, 884, 298), (top[0], 798, top[1]), (top[0], 888, top[1]), (bot[0], 804, bot[1]), (bot[0], 900, bot[1])])
    cell = 10
    up = Vector((0, 0, 1))

    def cubes(o, u, v, n, nu, nv, sh):
        for i in range(nu):
            for j in range(nv):
                if stripe(i, j + sh) and (i + 2 * j + sh) % 4 == 1:  # выпуклые кубики по красным полосам — через один
                    q = o + u * (i + 0.18) + v * (j + 0.18)
                    hull(a, "red", [q + u * e * 0.64 + v * f * 0.64 + n * h for e in (0, 1) for f in (0, 1) for h in (0, px(4.5))])
    o = V(-50, 802, 298)
    u, v = V(-50 + cell, 802, 0) - V(-50, 802, 0), V(0, 802 + cell, 0) - V(0, 802, 0)
    cells(a, "red", o, u, v, up, 10, 8, lambda i, j: stripe(i, j), -px(0.6), px(1.4))
    cubes(o, u, v, up, 10, 8, 0)
    for _, s in SIDES:
        p0, p1 = V(s * top[0], 806, top[1]), V(s * bot[0], 806, bot[1])
        v = (p1 - p0) / 6
        u = V(0, 806 + cell, 0) - V(0, 806, 0)
        n = u.cross(v).normalized()
        n = n if n.x * s > 0 else -n
        cells(a, "red", p0, u, v, n, 8, 6, lambda i, j: stripe(i, j + 3), -px(0.6), px(1.4))
        cubes(p0, u, v, n, 8, 6, 3)
        # бирюзовая кромка по низу седла
        H(a, "glow", [(x, c, r) for c in (806, 898) for x, r in ((88, 364), (96.4, 365), (96.4, 371), (88, 371))], s)


def collar(a):
    """Тёмный ошейник между головой и грудью: рамка восьмигранником, пирамидки-заклёпки по бокам."""
    a.frame("col", S.octagon(-px(74), px(74), V(0, 0, 470).z, V(0, 0, 300).z, px(30)), px(12), V(0, 776, 0).y, V(0, 794, 0).y, axis="y")
    for _, s in SIDES:
        for r in (330, 364, 398, 432):
            pyramid(a, "stud", 785, r, 74, s, 5, 7)


def crest(a, c_from):
    """Гребень из кристаллов по хребту: (основание, конец, радиус) — сняты с листа сбоку."""
    for base, tip, r in CREST:
        if (base[0] >= c_from) == (a.group == "Body"):
            shard(a, "cry", (0, *base), (0, *tip), r, light="cryL", turn=30)


CREST = (((712, 320), (708, 290), 9), ((738, 314), (745, 272), 12), ((764, 310), (774, 262), 13),
         ((800, 302), (812, 257), 14), ((830, 302), (842, 256), 14), ((858, 306), (872, 280), 12),
         ((884, 340), (914, 302), 10), ((912, 352), (940, 322), 9), ((940, 364), (962, 344), 7))


# ── голова: лицевая плоскость клином, морда-пятачок, брови, глаза миндалём, бивни-трости, уши, грива ─────────
TURN = 18.0  # лицо скошено клином: глаза видны и спереди, и в 3/4
TAN = math.tan(math.radians(TURN))
FACE_C = 694.6  # столбец лицевой плоскости на середине (глаза — на 694, на 0,6 пикселя впереди)
E = 0.85  # глаз кирина × 0,85: ширина 31 пиксель листа — крупный, как на листе
EYE_C = (30, 694 + 30 * TAN, 360)


def fc(x):
    return FACE_C + x * TAN


def head(a):
    a.group = "Head"
    # череп: лицо — две грани клином, затылок шире, верх скошен назад
    M(a, "fur", [(8, fc(8), 322), (50, fc(50), 318), (58, fc(58), 346), (56, fc(56), 414), (8, fc(8), 432),
                 (40, 768, 314), (12, 760, 312), (68, 774, 350), (70, 778, 410), (50, 780, 442), (12, 780, 448)])
    M(a, "furL", [(8, fc(8) - 0.8, 314), (44, fc(44) - 0.8, 312), (40, 742, 302), (8, 742, 302), (8, fc(8) + 3, 326), (46, fc(46) + 3, 324)])  # лоб
    # скулы: гранёные клинья под глазами, вперёд и в стороны
    for _, s in SIDES:
        H(a, "furL", [(44, fc(44) - 2, 370), (62, fc(62) + 2, 366), (66, 742, 372), (63, 746, 404), (50, fc(50) + 4, 410), (40, fc(40) + 2, 396)], s)
        H(a, "fur", [(56, 720, 360), (66, 744, 356), (68, 768, 372), (66, 770, 410), (60, 746, 412)], s)
        for key, (c0, c1, r0, r1, x) in (("furL", (716, 748, 334, 366, 75)), ("fur", (724, 760, 362, 398, 77)), ("furD", (712, 746, 394, 430, 74))):
            prof(a, key, [(c0, r0), (c1, r0 + 4), (c1 + 12, (r0 + r1) / 2), (c1, r1 - 4), (c0, r1)], 58, x, s)  # клок назад
        ear(a, s)
        tusk(a, s)
    # морда: основание от лица вперёд, спинка носа светлее, серый пятак с ноздрями
    M(a, "fur", [(20, fc(20) + 2, 371), (34, fc(34) + 2, 380), (36, fc(36) + 2, 424), (22, 654, 374), (29, 654, 382), (29, 654, 418)])
    M(a, "furL", [(7, fc(7) + 1, 340), (12, fc(12) + 1, 342), (14, fc(14) + 2, 366), (10, 653, 370.5), (17, 653, 372)])  # узкая спинка носа между глазами
    M(a, "snout", [(x, c, r) for c in (644, 656) for x, r in ((18, 373), (27, 380), (29, 411), (23, 421))])
    for _, s in SIDES:
        H(a, "nostril", [(x, c, r) for c in (643.2, 646) for x, r in ((7, 386), (16, 386), (18, 393), (16, 404), (7, 404), (5.4, 395))], s)
    brows_eyes(a)
    crest(a, 790)
    ruff(a)
    mouth(a)  # последним: нижняя челюсть — своя часть (Jaw)


def ear(a, s):
    """Ухо остриём в сторону-вверх, как на листе спереди: тёмная плита, серая чаша смотрит вперёд-наружу."""
    A, B, T = Vector((40, 744, 320)), Vector((58, 772, 328)), Vector((82, 756, 276))
    n = (B - A).cross(T - A).normalized()
    n = n if n.y < 0 else -n  # вперёд (к морде)
    H(a, "furD", [tuple(p + n * d) for p in (A, B, T) for d in (0, -9)], s)
    c = (A + B + T) / 3
    H(a, "earIn", [tuple(c + (p - c) * 0.68 + n * d) for p in (A, B, T) for d in (-0.5, 1.6)], s)


def tusk(a, s):
    """Бивень-трость из угла пасти: вниз-наружу, дугой вверх, кончик на уровне глаза впереди него (лист спереди и сбоку)."""
    pts = [(30, 694, 420), (50, 686, 431), (70, 678, 420), (80, 671, 400), (77, 665, 378), (68, 661, 361)]
    ws = [17, 16.5, 16, 15, 13.5, 12]
    tube(a, ["wht" if i % 2 else "red" for i in range(len(pts) - 1)], pts, ws, ws, s=s, up=(0, 1, 0), six=True)
    from d107_boss_kit import ring
    p, q = V(s * 68, 661, 361), V(s * 65, 659, 350)
    KIT.hull(a, "wht", ring(p, p - V(s * 77, 665, 378), px(12), px(12), (0, 1, 0), True) + [q])


def brows_eyes(a):
    """Глаза кирина (×0,7): миндаль под тяжёлым веком, радужка срезана веком, взгляд сходится. Обычный — спокойное
    веко на верхней трети и низкая ровная бровь; суровый — веко ниже, бровь толстым клином к переносице."""
    eye = [(u * E, v * E) for u, v in K_EYE]
    lo, hi = eye[0], eye[-1]
    for _, s in SIDES:
        m = Matrix.Translation(V(s * EYE_C[0], EYE_C[1], EYE_C[2])) @ Matrix.Rotation(math.radians(s * TURN), 4, "Z")

        def plate(key, pts, y0, y1):
            pts = [(s * u * 1.0, v) for u, v in pts]
            a.prism(key, pts if s > 0 else pts[::-1], y0 * E, y1 * E, axis="y", bevel=0.0, matrix=m)

        plate("line", [(u * E, v * E) for u, v in ((-0.335, 0.06), (-0.305, -0.09), (-0.17, -0.19), (0.03, -0.215), (0.225, -0.16),
                                                     (0.36, 0.02), (0.44, 0.2))], -0.02, 0.06)
        plate("eye", eye, -0.035, 0.0)
        g = (-0.05 if s > 0 else -0.05) * E  # взгляд к переносице: оба глаза сходятся
        circle = lambda r, rz, dv=0.0: [(g + r * E * math.cos(math.pi * (k + 0.5) / 4),  # noqa: E731
                                         dv * E + rz * E * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
        inner = [(u * 0.97, v * 0.95) for u, v in eye]
        plate("irisD", clip(circle(0.19, 0.2), inner), -0.045, -0.02)
        plate("iris", clip(circle(0.15, 0.13, -0.04), inner), -0.053, -0.035)
        plate("pupil", clip(circle(0.085, 0.11, 0.0), inner), -0.062, -0.045)
        gx = s * g - 0.04 * E
        a.box("glint", *sorted((gx, gx + 0.07 * E)), -0.072 * E, -0.055 * E, 0.0, 0.065 * E, bevel=0.0, matrix=m)
        k = 0.02 if STERN else 0.0
        tilt_in = 0.05 if STERN else 0.0  # суровое веко ниже у переносицы
        plate("lid", [(u * E, v * E) for u, v in ((lo[0] / E - 0.04, lo[1] / E + 0.005 - k - tilt_in), (hi[0] / E + 0.04, hi[1] / E - 0.005 - k),
                                                   (hi[0] / E + 0.06, 0.33), (-0.02, 0.35), (lo[0] / E - 0.05, 0.22))], -0.085, 0.04)
        plate("line", [(u * E, v * E) for u, v in ((lo[0] / E - 0.05, lo[1] / E - 0.02 - k - tilt_in), (hi[0] / E + 0.09, hi[1] / E - 0.01 - k),
                                                    (hi[0] / E + 0.1, hi[1] / E + 0.045 - k), (lo[0] / E - 0.05, lo[1] / E + 0.025 - k - tilt_in))], -0.1, 0.05)
        if STERN:
            plate("brow", [(u * E, v * E) for u, v in ((-0.44, 0.06), (-0.3, 0.0), (0.46, 0.27), (0.52, 0.42), (0.04, 0.4), (-0.44, 0.22))], -0.2, 0.06)
        else:
            plate("brow", [(u * E, v * E) for u, v in ((-0.38, 0.17), (-0.26, 0.155), (0.4, 0.22), (0.47, 0.33), (0.0, 0.37), (-0.4, 0.29))], -0.17, 0.06)


def mouth(a):
    """Суровый — пасть открыта: тёмная глотка, верхний ряд зубов, нижние клыки; обычный — пасть закрыта, губа ровная."""
    if STERN:
        M(a, "mouth", [(24, 656, 418), (30, 700, 414), (26, 658, 438), (30, 704, 438)])
        M(a, "tongue", [(14, 664, 432), (16, 698, 430), (10, 668, 437)])
        for _, s in SIDES:
            for x, h in ((5, 7), (12, 8), (19, 7)):
                tooth(a, x, 657, 419, 2.6, h, s)
    a.group = "Jaw"
    if STERN:
        M(a, "furD", [(24, 655, 434), (34, 700, 432), (44, 738, 426), (22, 660, 448), (34, 706, 452), (42, 738, 446)])
        for _, s in SIDES:
            tooth(a, 22, 659, 434, 3.4, -16, s)
            tooth(a, 10, 658, 434, 2.4, -6, s)
    else:
        M(a, "furD", [(26, 655, 419), (36, 700, 418), (44, 738, 416), (24, 660, 438), (34, 706, 442), (42, 738, 436)])
        M(a, "mouth", [(24, 654.2, 419), (27, 654.2, 422), (34, 704, 418), (36, 704, 421.5)])
        for _, s in SIDES:
            tooth(a, 21, 656, 421.6, 2.8, -9, s)


def ruff(a):
    """Грива-воротник: два ряда клоков веером вокруг затылка — от уха до горла, острия назад и наружу; задний ряд
    длиннее и темнее (как языки гривы кирина внахлёст)."""
    for _, s in SIDES:
        for layer, (c, r, ln, back, step, off, keys, th) in enumerate(((762, 54, 22, 42, 22, 0, ("furD", "furDD"), 9.0),
                                                                       (744, 58, 16, 32, 22, 11, ("fur", "furL"), 7.4))):
            for i, ang in enumerate(range(70 - off, -100, -step)):
                co, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                o = (r * co, c + 0.7 * i, 378 - r * si)
                k = 1.0 - 0.2 * abs(ang - 10) / 90
                t = (o[0] + ln * k * co, o[1] + back * k, o[2] - ln * k * si)
                leaf(a, keys[i % 2], o, t, 17 - 2 * layer, th + 0.3 * (i % 3), s, (co, 0.2, -si))


# ── ноги: плечо и бедро — массы с щитками-леденцами; предплечье и голень — сужения; браслеты; раздвоенные копыта ──
XF, XH = 84, 52  # середина передней и задней ноги (лист спереди)


def candy(a, s, x, c0, c1, r0, r1, cell=10, shift=0):
    """Щиток-леденец: тёмная подкладка, белая плита со срезанными углами, красные ступенчатые полосы и кубики."""
    ch = 9
    oc = [(c0 + ch, r0), (c1 - ch, r0), (c1, r0 + ch), (c1, r1 - ch), (c1 - ch, r1), (c0 + ch, r1), (c0, r1 - ch), (c0, r0 + ch)]
    prof(a, "furDD", [(c, r) for c, r in shrink(oc, 1.1)], x - 4, x + 1.2, s)
    prof(a, "wht", oc, x, x + 4, s)
    nu, nv = int((c1 - c0) // cell), int((r1 - r0) // cell)
    u0, v0 = c0 + ((c1 - c0) - nu * cell) / 2, r0 + ((r1 - r0) - nv * cell) / 2

    def ok(i, j):
        cc, rr = u0 + (i + 0.5) * cell, v0 + (j + 0.5) * cell
        d = min(cc - c0, c1 - cc) + min(rr - r0, r1 - rr)
        return d > ch + 2
    o = V(s * (x + 4), u0, v0)
    u, v = V(0, u0 + cell, 0) - V(0, u0, 0), V(0, 0, v0 + cell) - V(0, 0, v0)
    n = Vector((s, 0, 0))
    cells(a, "red", o, u, v, n, nu, nv, lambda i, j: ok(i, j) and stripe(i, j + shift), -px(0.6), px(1.4))
    for i in range(nu):
        for j in range(nv):
            if ok(i, j) and stripe(i, j + shift) and (i + j + shift) % 6 == 0 and j % 2 == 0:
                q = o + u * (i + 0.15) + v * (j + 0.15)
                hull(a, "red", [q + u * e * 0.7 + v * f * 0.7 + n * h for e in (0, 1) for f in (0, 1) for h in (0, px(4.5))])


def cuff(a, p0, p1, w, h, s):
    """Браслет поперёк ноги: красная полоса, серые ободки, ромб-заклёпка спереди и снаружи."""
    d = (p1 - p0).normalized()
    taper(a, "red", p0, p1, w, w, h, h)
    for q, e in ((p0 - d * px(1.2), 2.4), (p1 - d * px(2.4), 1.8)):  # ободки разной толщины: боковые грани не совпадают
        taper(a, "rim", q, q + d * px(3.6), w + px(e), w + px(e), h + px(e), h + px(e), bevel=0.0)
    c = (p0 + p1) / 2
    for nrm in (Vector((0, -1, 0)), Vector((s, 0, 0))):
        f = c + nrm * ((h if nrm.y else w) / 2 - px(0.5))
        side_u = Vector((0, 0, 1))
        across = nrm.cross(side_u)
        hull(a, "stud", [f + side_u * px(5), f - side_u * px(5), f + across * px(5), f - across * px(5), f + nrm * px(6)])


def hoof(a, x, c, s):
    """Раздвоенное копыто: два тёмных пальца, книзу шире, светлые носки спереди."""
    for k in (-1, 1):
        xa, xb = x + k * 1.5, x + k * 19
        H(a, "hoof", [(xx, cc, r) for xx in (xa, xb) for cc, r in ((c - 6, 528), (c + 14, 528), (c - 22, 548), (c + 16, 548))], s)
        H(a, "hoofL", [(xx, cc, r) for xx in (xa + k * 2, xb - k * 2) for cc, r in ((c - 22.6, 547.6), (c - 17, 534), (c - 14, 547.6))], s)


def legs(a):
    for t, s in SIDES:
        a.group = "UpperF" + t
        mass(a, "fur", SHOULDER, 40, X_SH, CAP_SH, s)
        candy(a, s, X_SH + CAP_SH, 804, 866, 370, 442, shift=0)
        a.group = "LowerF" + t
        elbow, wrist, ank = V(s * XF, 842, 452), V(s * XF, 812, 500), V(s * XF, 794, 530)
        taper(a, "fur", elbow, wrist, px(40), px(34), px(40), px(32))
        taper(a, "furL", elbow + (wrist - elbow) * 0.02, elbow + (wrist - elbow) * 0.35, px(43), px(40), px(36), px(32))
        cuff(a, elbow.lerp(wrist, 0.62), wrist.lerp(ank, 0.15), px(46), px(40), s)
        taper(a, "furD", wrist, ank, px(30), px(34), px(30), px(34))
        hoof(a, XF, 788, s)
        H(a, "glow", [(x, c, r) for x in (XF - 8, XF + 8) for c, r in ((820, 456), (826, 456), (819, 470), (825, 471))], s)  # бирюзовая вставка
        a.group = "ThighB" + t
        mass(a, "fur", HAUNCH, 30, X_HA, CAP_HA, s)
        candy(a, s, X_HA + CAP_HA, 938, 990, 380, 462, shift=1)
        a.group = "ShinB" + t
        knee, hock, ank = V(s * XH, 962, 468), V(s * XH, 952, 504), V(s * XH, 944, 530)
        taper(a, "fur", knee, hock, px(38), px(32), px(38), px(32))
        cuff(a, knee.lerp(hock, 0.4), hock.lerp(ank, 0.2), px(42), px(38), s)
        taper(a, "furD", hock, ank, px(30), px(32), px(30), px(32))
        hoof(a, XH, 938, s)


def tail(a):
    a.group = "Tail"
    taper(a, "fur", V(0, 1000, 396), V(0, 1046, 392), px(16), px(11), px(16), px(11))
    for base, tip, r in (((0, 1042, 392), (0, 1074, 346), 9), ((0, 1044, 394), (0, 1080, 380), 7), ((0, 1040, 390), (0, 1052, 352), 6)):
        shard(a, "cry", base, tip, r, light="cryL" if r > 7 else None)


# ── сборка, точки скелета, кадры ──────────────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z5PeppermintBoar", "en": "Peppermint Boar", "ru": "Леденцовый вепрь"}
RIG = {"Body": (V(0, 900, 400), "Root", "body", "spine"), "Head": (V(0, 776, 372), "Body", "head", "neck"),
       "Jaw": (V(0, 728, 426), "Head", "head", "jaw"), "Tail": (V(0, 1002, 396), "Body", "tail", "tail")}
BEND = {}
for _t, _s in SIDES:
    RIG["UpperF" + _t] = (V(_s * XF, 836, 400), "Body", "leg", "hip")
    RIG["LowerF" + _t] = (V(_s * XF, 842, 452), "UpperF" + _t, "leg", "knee")
    RIG["ThighB" + _t] = (V(_s * XH, 962, 410), "Body", "leg", "hip")
    RIG["ShinB" + _t] = (V(_s * XH, 962, 468), "ThighB" + _t, "leg", "knee")
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
RIG = {k: (Vector(c[0]), *c[1:]) for k, c in RIG.items()}
EYES = [V(_s * EYE_C[0], EYE_C[1], EYE_C[2]) for _, _s in SIDES]


def build():
    a = S.Art("Z5PeppermintBoar", ring_z0=1.2)
    colors(a)
    for part in (body, head, legs, tail):
        part(a)
    return a


def views(prev, obj, out):
    from z4_stump_boss import cycles
    cycles(prev.scene)
    only, shot = os.environ.get("D107_VIEWS"), prev.shot
    if only:
        prev.shot = lambda path, *r: shot(path, *r) if os.path.basename(path)[:-4] in only.split(",") else path
    ob = tuple(float(v) for v in os.environ.get("D107_OBRAZ", "-40,0.12").split(","))  # ракурс 3/4 листа
    KIT.views(prev, out, V(0, 870, 400), 7.4, V(0, 700, 372), 5.4, obraz=ob)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "boar_kirin")
