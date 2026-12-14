"""set9 · 03 Flowering Thorny Basilisk — цветущий василиск: серые объёмы на принятый скелет (владелец 2026-12-14).

Что делает: строит массы василиска по суставам `set9_skeletons.BASILISK` (суставы и поза не меняются): низкое длинное
тело ящера, шея, голова дракона с челюстью, рога назад, шипы на щеках, венец из пяти лепестков за головой, лапы,
расставленные в стороны (плечо → локоть наружу → запястье, бедро → колено наружу → лодыжка), ступни с когтями, длинный
хвост дугой с бутоном-лотосом, шипы вдоль хребта и хвоста, цветы на спине. Размеры сняты с листа set9 (спереди, сбоку,
сзади; 1 пиксель листа = 0.1 стада) — числа в таблицах ниже. Зона — Джунгли (D107_REFS §15).
От чего зависит: set9_parts, set9_skeletons; рендер и сверка — set9_volume_blend.py, set9_volume_sheet.py.
"""

import math

from set9_parts import J, V, blob, petal, radii_on, smooth, tube

META = {"num": "set9-03", "id": "Set9ThornyBasilisk", "en": "Flowering Thorny Basilisk", "ru": "Цветущий василиск",
        "biome": "Джунгли", "stage": "set9", "body": "ящер-дракон на четырёх лапах", "ref": "set9.png, строка 03",
        "changes": []}
DARK = {"socket", "pupil", "claw"}
HEAD = ((0.0, -16.0, 7.6), 8.0)

j = J("thorny_basilisk")

# тело по оси y: (y, центр z, полуширина, полувысота) — спина 8.8–9.2 без шипов, живот 2.6–3.0 (сбоку),
# ширина ±3.8–3.9 (спереди и сзади вместе с плечами и бёдрами)
TORSO = ((-10.8, 6.5, 1.9, 1.85), (-9.2, 5.9, 3.0, 3.0), (-6.5, 6.0, 3.6, 3.2), (-3.5, 6.0, 3.8, 3.1),
         (-0.5, 5.8, 3.8, 3.0), (2.2, 5.5, 3.9, 2.9), (4.2, 5.4, 3.0, 2.2), (5.6, 5.2, 2.0, 1.75))
# голова по оси y: (y, центр z, полуширина, полувысота) — морда к −19.3, низ 5.9, лоб 9.0; ширина ±1.75
HEADR = ((-12.8, 7.4, 1.6, 1.6), (-14.6, 7.5, 1.75, 1.55), (-16.2, 7.3, 1.5, 1.35), (-17.6, 6.95, 1.15, 1.1),
         (-18.7, 6.6, 0.85, 0.75), (-19.35, 6.45, 0.5, 0.42))
JAW = ((-14.4, 5.8, 1.3, 0.55), (-16.5, 5.55, 1.05, 0.45), (-18.3, 5.45, 0.7, 0.35))
TAIL_R = (2.0, 1.75, 1.3, 0.95, 0.8, 0.6)


def claws(b, toe, fwd, n=3, L=0.9, spread=0.55):
    """Когти: n шипов вперёд-вниз из носка лапы."""
    fwd = V(fwd[0], fwd[1], 0).normalized()
    side = V(-fwd.y, fwd.x, 0)
    for i in range(n):
        o = (i - (n - 1) / 2) * spread
        p = toe + side * o + V(0, 0, 0.35)
        b.spike(p, p + fwd * L + V(0, 0, -0.35), 0.38, 0.3, mat="claw")


def foot(b, ankle, toe, w=1.7, h=0.75):
    """Ступня ящера: плоская подушка от пятки под лодыжкой к носку, когти вперёд."""
    heel = V(ankle.x, ankle.y, 0.0)
    toe0 = V(toe.x, toe.y, 0.0)
    d = toe0 - heel
    if d.length < 1.2:  # носок почти под лодыжкой — ступня вперёд-наружу на 1.6
        d = V(0.35 if ankle.x > 0 else -0.35, -1, 0).normalized() * 1.6
        toe0 = heel + d
    blob(b, [(heel + V(0, 0, h * 0.5), w * 0.38, h * 0.5), (heel.lerp(toe0, 0.55) + V(0, 0, h * 0.45), w * 0.5, h * 0.45),
             (toe0 + V(0, 0, h * 0.35), w * 0.42, h * 0.35)], "body", n=8, p=2.2, axis=(d.x, d.y, 0.0))
    claws(b, toe0, d)


def build(b):
    b.body_at(j["mid"])
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in TORSO], "body", n=14, p=2.2, axis=(0, 1, 0))
    # лапы
    for t, sd in (("L", 1), ("R", -1)):
        S_, E, W, F = j["sh_" + t], j["el_" + t], j["wr_" + t], j["ft_" + t]
        b.seg("UpperF" + t, "Body", S_, "leg", "hip")
        tube(b, [S_ + V(-sd * 0.6, 0, 0.5), S_, E], [1.7, 1.6, 1.25], n=10, ext=0.2)
        b.seg("LowerF" + t, "UpperF" + t, E, "leg", "knee")
        tube(b, [E, W], [1.2, 0.95], n=10, ext=0.25)
        b.seg("PawF" + t, "LowerF" + t, W, "paw", "ankle")
        foot(b, W, F)
        H, K, A, Fh = j["hip_" + t], j["kn_" + t], j["an_" + t], j["hf_" + t]
        b.seg("ThighB" + t, "Body", H, "leg", "hip")
        blob(b, [(H + V(-sd * 0.4, 0.2, 0.6), 1.9, 2.0), (H.lerp(K, 0.5), 1.75, 1.85), (K, 1.2, 1.2)], "body", n=10,
             p=2.2, axis=tuple(K - H))
        b.seg("ShinB" + t, "ThighB" + t, K, "leg", "knee")
        tube(b, [K, A], [1.15, 0.9], n=10, ext=0.25)
        b.seg("FootB" + t, "ShinB" + t, A, "paw", "ankle")
        foot(b, A, Fh, w=1.9)
    # хвост дугой и бутон-лотос
    b.seg("Tail", "Body", j["tail0"], "tail", "tail")
    tl = [j["pel"] + V(0, 0.8, 0), j["tail0"], j["tail1"], j["tail2"], j["tail3"], j["tail4"]]
    tube(b, smooth(tl), radii_on(len(tl), TAIL_R), n=10)
    b.seg("Tail2", "Tail", j["tail4"], "tail", "tail")
    A_ = (j["bud"] - j["tail4"]).normalized()
    core0 = j["tail4"] + A_ * 0.4
    tube(b, [j["tail4"] - A_ * 0.3, core0, j["bud"] + A_ * 0.6], [0.55, 1.25, 0.2], n=10, mat="petal")
    side0 = A_.cross(V(0, 0, 1)).normalized() if abs(A_.z) < 0.95 else V(1, 0, 0)
    side1 = A_.cross(side0)
    for k in range(6):
        a = math.radians(60 * k + 15)
        rad = side0 * math.cos(a) + side1 * math.sin(a)
        base = core0 + rad * 0.5
        tip = j["bud"] + A_ * (1.8 if k % 2 else 1.3) + rad * (1.25 if k % 2 else 1.75)
        petal(b, base, tip, 2.0, nrm=-rad, cup=0.35, t=0.22)
    # шипы вдоль хребта и хвоста (колючки дерева), назад и вверх
    b.seg("Body")
    for y in (-9.6, -8.0, -6.4, -4.8, -3.2, -1.6, 0.0, 1.6, 3.2):
        zt = max(zc + c for yy, zc, a, c in TORSO if abs(yy - y) < 3.1)
        L = 2.0 + 0.8 * math.cos(y / 4.0)
        base = V(0, y, zt - 0.6)
        b.spike(base, base + V(0, 0.6 * L, L), 0.9, 0.7, mat="thorn")
        for sd in (1, -1):
            sb = V(sd * 2.4, y + 0.5, zt - 1.3)
            b.spike(sb, sb + V(sd * 0.5, 0.6, 0.9), 0.5, 0.4, mat="thorn")
    pts = smooth(tl)
    for i in range(4, len(pts) - 1, 2):
        p, q = pts[i], pts[i + 1]
        b.spike(p + V(0, 0, 0.6), p + (q - p).normalized() * 0.8 + V(0, 0, 1.3), 0.5, 0.4, mat="thorn")
        for sd in (1, -1):
            b.spike(p + V(sd * 0.6, 0, 0), p + V(sd * 1.5, 0.5, 0.2), 0.4, 0.32, mat="thorn")
    # цветы на спине (малые) — серым они только бугры: как на листе, по всей спине
    for y, x in ((-7.5, 1.4), (-5.2, -1.6), (-3.0, 0.9), (-1.0, -1.2), (1.0, 1.3), (2.8, -0.6), (-6.0, 2.6), (0.2, -2.6)):
        zt = max(zc + c * math.sqrt(max(0.0, 1 - (x / a) ** 2)) for yy, zc, a, c in TORSO if abs(yy - y) < 3.1)
        b.flower(V(x, y, zt - 0.05), V(x * 0.15, 0, 1), k=1.7)
    # шея и голова
    b.seg("Neck", "Body", j["neck"], "head", "neck")
    tube(b, [j["t1"] + V(0, -1.0, 0.0), j["neck"], j["head"] + V(0, 1.6, -0.3)], [2.2, 1.85, 1.6], n=12)
    b.seg("Head", "Neck", j["head"], "head", "neck")
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in HEADR], "body", n=12, p=2.3, axis=(0, 1, 0))
    b.seg("Jaw", "Head", V(0, -14.4, 6.0), "jaw")
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in JAW], "body", n=10, p=2.2, axis=(0, 1, 0))
    b.seg("Head")
    for sd in (1, -1):
        t = "L" if sd > 0 else "R"
        hn = [V(sd * 1.0, -15.0, 8.6), j["hn0_" + t], j["hn1_" + t], j["hn2_" + t]]
        tube(b, smooth(hn), radii_on(len(hn), (0.6, 0.5, 0.32, 0.06)), n=8, mat="horn")
        for cz, cy, L in ((7.0, -15.2, 1.6), (6.0, -14.4, 1.3)):  # шипы на щеках назад-наружу
            p = V(sd * 1.5, cy, cz)
            b.spike(p, p + V(sd * 1.1, 1.1 * L, 0.3), 0.5, 0.35, mat="thorn")
    # венец из лепестков за головой: вверх, два вбок-вверх, два вниз
    fr = j["frill"]
    # лепесток повёрнут вполоборота (как у раскрытого цветка): ширина — между «по кругу» и «назад», поэтому он
    # широкий и спереди, и сбоку, как на листе (плоско к морде — сбоку был бы ребром)
    tips = [(j["pt_up"], 3.4), (j["pt1_L"], 3.6), (j["pt1_R"], 3.6), (j["pt2_L"], 3.2), (j["pt2_R"], 3.2)]
    for sd in (1, -1):  # второй ряд: между верхним и боковыми — венец полный, как на листе (7 лепестков)
        tips.append((fr + (V(sd * 0.75, 0, 0.85).normalized() * 4.6) + V(0, 0.9, 0), 3.0))
    for tip, w in tips:
        d = (tip - fr).normalized()
        tang = V(0, 1, 0).cross(d).normalized()
        wv = (tang + V(0, 1.0, 0)).normalized()
        petal(b, fr + d * 0.9, tip + V(0, 0.8, 0), w, nrm=wv.cross(d), cup=0.45, t=0.26)
