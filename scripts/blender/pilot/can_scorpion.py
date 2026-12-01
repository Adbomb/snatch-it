"""Концепт пилота П0 (D78): «Скорпион-лейка» (CanScorpion, зона 4 Пустыня, Common) — блок-аут для концепт-листа.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov) и отдаёт суставы для разметки скелета и точку EyeCam. Принятый облик из scripts/blender/art_oasis.py
(can_scorpion) сохранён: пухлый оранжевый скорпион-садовник, хвост дугой над спиной кончается бирюзовой лейкой с
носиком, в левой клешне горшок с розовым цветком, правая клешня поднята и раскрыта; морда добрая — большие глаза
смотрят вверх-влево, румянец, улыбка. Новое (план D78, «Н: 6 отдельных ног + клешни»): вместо пучков LegsL/LegsR —
6 отдельных ног (бедро Femur + голень Tibia с круглой ступнёй, видимое колено), клешни на руках из плеча, предплечья и
кисти; бег — семенит «тройками» (L1-R2-L3, затем R1-L2-R3); гэг — носик лейки на бегу брызгает дугой воды на цветок.
Масштаб ×1.5 от модели art_oasis (без подставки), рост ≈ 3.8 стада. Колени считаются двухзвенной IK от бедра к
лодыжке, поэтому в позах бега колени сгибаются по-разному сами.
Части — отдельными объектами (шаблон D78): Body, Tail1, Tail2, Can, ArmUpper/ArmLower/Claw ×2, Femur и Tibia
каждой ноги, Water; суставы хвоста в joints не отдаются (разметка скелета run.py знает только ноги и руки).

Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, bmesh, mathutils) и scripts/blender/concepts510/ck.py (примитивы D39 поверх art_style.py).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: octagon, BEVEL

ID = "CanScorpion"
NAME_RU = "Скорпион-лейка"
RARITY = "Common"
ZONE = 4
NOTES = [
    "Идея: пухлый оранжевый скорпион-садовник; хвост — бирюзовая лейка, в клешне горшок с розовым цветком (облик "
    "art_oasis сохранён, ноги отделены).",
    "Силуэт: низкое широкое тело ярусами D39, высокая дуга хвоста с лейкой над спиной, 6 коротких ножек в стороны, "
    "спереди горшок с цветком и поднятая раскрытая клешня; сверху и сбоку читается как «скорпион с лейкой».",
    "Морда и эмоция: добрая и гордая — большие глаза с белком (на 20 % крупнее прежних) смотрят вверх-влево на "
    "лейку и цветок, брови-дуги отдельной деталью, румянец, улыбка; на бегу рот открыт от радости.",
    "Ноги: 6 отдельных (по 3 с боку), у каждой бедро Femur вверх-наружу + голень Tibia вниз, колено выше бедра "
    "(паучья стойка, но короткие ножки и круглые ступни — не страшно); клешни: плечо + предплечье + кисть.",
    "Бег: быстро семенит «тройками» — L1-R2-L3 на земле, R1-L2-R3 в воздухе с высоко поднятыми коленями, потом "
    "наоборот; тело подпрыгивает и клонится вперёд, хвост пружинит, горшок держит ровно.",
    "Гэг: на бегу носик лейки брызгает тремя струйками-дугами прямо на свой цветок — поливает на ходу; в покое "
    "капает по капле.",
    "Частей (суставов) в будущей модели: тело, хвост ×2, лейка, руки 2 × 3, ноги 6 × 2 = 22 (в пределе 20–25).",
]
# Цвета прежней модели (art_oasis.can_scorpion): ключ → hex
PALETTE = {
    "body": "FF8C2E",  # тело, бёдра рук, колени, ступни (кольца D39)
    "bodyD": "E06A1A",  # ноги, брюшной ярус, пластины спины, пальцы клешней, брови
    "can": "1FB3A6",  # лейка и носик
    "canD": "128578",  # обод, ручка и ситечко лейки
    "pot": "C8643A",  # горшок
    "potD": "A04E2C",  # обод горшка
    "soil": "5A3A26",  # земля
    "leaf": "3DBE4A",  # стебель и листья
    "petal": "FF6FAE",  # лепестки
    "petalD": "E0458C",  # лепестки тёмные
    "yellow": "FFD23F",  # серединка цветка
    "water": "6FD6FF",  # капли воды
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки
    "glint": "FFFFFF",  # блики
    "mouth": "5A1A20",  # рот
    "cheek": "FFB08A",  # румянец, язык
}

H0 = 0.7  # низ тела над землёй в покое (ноги ≈ 0.25 роста)
CENTER = (0.0, 0.15, H0 + 0.5)  # центр тела: вокруг него наклон и крен на бегу
FEMUR, TIBIA = 0.56, 0.86  # длины сегментов ноги
ANKLE_Z = 0.2  # лодыжка над землёй, когда ступня стоит (шар ступни r 0.13 касается z = 0)
# Ноги: имя, сторона x, бедро по y (на боку тела), разнос ступни по y (передние вперёд, задние назад)
LEGS = [("L1", -1, -0.32, -0.35), ("L2", -1, 0.15, 0.0), ("L3", -1, 0.58, 0.38),
        ("R1", 1, -0.32, -0.35), ("R2", 1, 0.15, 0.0), ("R3", 1, 0.58, 0.38)]
TRIPOD_A = ("L1", "R2", "L3")  # первая тройка; вторая — R1, L2, R3
# Позы тела: подскок dz, наклон вперёд pitch (нос вниз +), крен roll, хвост (у основания, в середине), рот, брови
POSES = {
    "idle": {"dz": 0.0, "pitch": 0.0, "roll": 0.0, "tail": (0.0, 0.0), "mouth": "smile", "brow": 0.0},
    "run_a": {"dz": -0.07, "pitch": 7.0, "roll": 0.0, "tail": (4.0, 3.0), "mouth": "open", "brow": 0.03},
    "run_b": {"dz": 0.1, "pitch": 3.0, "roll": -3.0, "tail": (-7.0, -5.0), "mouth": "open", "brow": 0.05},
}
# Руки в координатах тела. Левая (−x) держит горшок: плечо, локоть, (px, py, pz) — центр дна горшка.
# Правая (+x): плечо, локоть, запястье, наклон кисти (− кончиком вверх), раскрытие клешни в градусах.
ARM_L = {
    "idle": ((-0.5, -0.58, H0 + 0.42), (-1.0, -0.62, H0 + 0.72), (-1.0, -1.45, H0 + 0.25)),
    "run_a": ((-0.5, -0.58, H0 + 0.42), (-0.98, -0.72, H0 + 0.62), (-0.95, -1.55, H0 + 0.18)),
    "run_b": ((-0.5, -0.58, H0 + 0.42), (-1.02, -0.58, H0 + 0.8), (-0.98, -1.4, H0 + 0.3)),
}
ARM_R = {
    "idle": ((0.5, -0.58, H0 + 0.42), (1.0, -0.68, H0 + 0.8), (1.12, -1.02, H0 + 1.15), -20.0, 26.0),
    "run_a": ((0.5, -0.58, H0 + 0.42), (0.98, -0.82, H0 + 0.6), (1.05, -1.32, H0 + 0.62), 0.0, 14.0),
    "run_b": ((0.5, -0.58, H0 + 0.42), (1.05, -0.5, H0 + 0.85), (1.1, -0.78, H0 + 1.3), -40.0, 32.0),
}
# Хвост дугой над спиной (координаты тела); 0–2 — Tail1, 2–4 — Tail2; на конце лейка
TAIL = [(0.0, 0.78, H0 + 0.7), (0.0, 1.28, H0 + 1.08), (0.0, 1.44, H0 + 1.62), (-0.06, 1.22, H0 + 2.1),
        (-0.15, 0.78, H0 + 2.38)]
TAIL_W = (0.46, 0.42, 0.38, 0.34)
CAN = (-0.21, 0.54, H0 + 2.52)  # центр лейки
SPOUT_TIP = (-0.99, -0.84, H0 + 2.01)  # конец носика (ситечко)


# ── Детали ────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, pole):
    """Двухзвенная IK: колено между бедром и лодыжкой, изгиб в сторону pole. Недостижимую лодыжку подтягивает."""
    hip, ankle = Vector(hip), Vector(ankle)
    d = ankle - hip
    reach = (FEMUR + TIBIA) * 0.985
    dist = min(max(d.length, abs(FEMUR - TIBIA) + 0.05), reach)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (FEMUR * FEMUR - TIBIA * TIBIA + dist * dist) / (2 * dist)
    h = math.sqrt(max(FEMUR * FEMUR - a * a, 0.0))
    p = Vector(pole)
    p = (p - dn * p.dot(dn)).normalized()
    return hip + dn * a + p * h, ankle


def _eye(a, c, r, look, depth=0.06):
    """Круглый глаз лицом к −y (как в art_oasis): белок, зрачок, два блика."""
    x, y, z = c
    C.disc(a, "white", x, z, r, y - depth, y + 0.02, n=8, axis="y")
    pr = r * 0.6
    px, pz = x + look[0] * (r - pr) * 0.85, z + look[1] * (r - pr) * 0.85
    C.disc(a, "dark", px, pz, pr, y - depth - 0.025, y - depth + 0.01, n=8, axis="y", bevel=0)
    g = pr * 0.38
    a.box("glint", px - pr * 0.55, px - pr * 0.55 + g, y - depth - 0.04, y - depth - 0.02, pz + pr * 0.15,
          pz + pr * 0.15 + g, bevel=0)
    g2 = pr * 0.18
    a.box("glint", px + pr * 0.28, px + pr * 0.28 + g2, y - depth - 0.04, y - depth - 0.02, pz - pr * 0.5,
          pz - pr * 0.5 + g2, bevel=0)


def _stripe_chain(a, keys, pts, widths):
    """Хвост: бруски по точкам, цвета по очереди (полоски-сегменты), в изгибах — кубики-суставы."""
    for i in range(len(pts) - 1):
        w = widths[i]
        C.bar(a, keys[i % len(keys)], pts[i], pts[i + 1], w, w)
        if i > 0:
            x, y, z = pts[i]
            m = w * 0.98 / 2
            a.box(keys[i % len(keys)], x - m, x + m, y - m, y + m, z - m, z + m, bevel=0)


def _petals(a, c, n, length, width, keys, center_key, center_r, normal=(0, 0, 1), lift=18):
    """Цветок (как в art_oasis): n лепестков-брусков вокруг центра, концы приподняты на lift°, серединка."""
    m0 = Matrix.Translation(c) @ Vector(normal).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    for i in range(n):
        m = m0 @ Matrix.Rotation(math.radians(i * 360 / n), 4, "Z") @ Matrix.Rotation(math.radians(-lift), 4, "Y")
        a.box(keys[i % len(keys)], center_r * 0.5, center_r * 0.5 + length, -width / 2, width / 2, -0.05, 0.05,
              matrix=m)
    a.prism(center_key, C.ngon(0, 0, center_r, 8), -0.03, 0.1, matrix=m0)


def _arc(p0, p1, bulge, ts):
    """Точки дуги воды от p0 к p1 с подъёмом bulge в середине."""
    p0, p1 = Vector(p0), Vector(p1)
    return [p0.lerp(p1, t) + Vector((0, 0, 4 * bulge * t * (1 - t))) for t in ts]


# ── Части существа ────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, pose):
    """Тело ярусами D39 (брюшной ярус, основной, верхний), пластины спины, морда."""
    a.group = "Body"
    a.prism("bodyD", S.octagon(-0.72, 0.72, -0.54, 0.84, 0.25), H0, H0 + 0.2)
    a.prism("body", S.octagon(-0.84, 0.84, -0.66, 0.93, 0.3), H0 + 0.17, H0 + 0.8)
    a.prism("body", S.octagon(-0.63, 0.63, -0.48, 0.75, 0.22), H0 + 0.77, H0 + 1.04)
    for y in (-0.12, 0.2, 0.52):  # пластины спины (накладки, третий слой)
        a.box("bodyD", -0.5, 0.5, y, y + 0.1, H0 + 1.01, H0 + 1.08, bevel=0.01)
    for _, sx, hy, _ in LEGS:  # гнёзда ног на боках
        x0, x1 = sorted((sx * 0.78, sx * 0.9))
        C.disc(a, "bodyD", H0 + 0.28, hy, 0.15, x0, x1, n=8, axis="x")
    # морда на лицевой грани y = −0.66: глаза, брови-дуги, румянец, рот
    p = POSES[pose]
    ez = H0 + 0.58
    for s in (-1, 1):
        _eye(a, (s * 0.315, -0.66, ez), 0.22, look=(-0.3, 0.2))
        b = p["brow"]
        # брусок: w — глубина по y (−0.60…−0.46, врезан в лоб верхнего яруса), h — высота
        C.bar(a, "bodyD", (s * 0.12, -0.53, ez + 0.3 + b * 1.6), (s * 0.31, -0.53, ez + 0.36 + b), 0.14, 0.08)
        C.bar(a, "bodyD", (s * 0.31, -0.53, ez + 0.36 + b), (s * 0.47, -0.53, ez + 0.29), 0.14, 0.08)
        a.box("cheek", s * 0.4, s * 0.54, -0.69, -0.65, H0 + 0.22, H0 + 0.32, bevel=0)
    mz = H0 + 0.27
    if p["mouth"] == "open":  # на бегу: рот открыт от радости, язычок
        a.box("mouth", -0.15, 0.15, -0.705, -0.645, mz - 0.1, mz + 0.04, bevel=0.01)
        a.box("cheek", -0.08, 0.08, -0.715, -0.69, mz - 0.09, mz - 0.04, bevel=0)
    else:
        a.box("mouth", -0.13, 0.13, -0.705, -0.645, mz - 0.03, mz + 0.03, bevel=0)
    for s in (-1, 1):  # уголки рта вверх — улыбка
        C.bar(a, "mouth", (s * 0.12, -0.685, mz), (s * 0.22, -0.685, mz + 0.07), 0.06, 0.05, bevel=0)


def _arm_left(a, pose):
    """Левая клешня (−x) несёт горшок с цветком: плечо → локоть → кисть, пальцы обхватывают горшок."""
    sh, el, (px, py, pz) = ARM_L[pose]
    wr = (px, py + 0.47, pz + 0.2)
    a.group = "ArmUpperL"
    C.bar(a, "body", sh, el, 0.2, 0.2)
    C.ball(a, "bodyD", el, 0.12, n=3)  # локоть
    a.group = "ArmLowerL"
    C.bar(a, "body", el, wr, 0.22, 0.22)
    a.group = "ClawL"
    C.disc(a, "bodyD", px, pz + 0.2, 0.15, py + 0.44, py + 0.52, n=8, axis="y")  # браслет запястья
    a.box("body", px - 0.32, px + 0.32, py + 0.26, py + 0.47, pz + 0.05, pz + 0.36)  # ладонь
    for s in (-1, 1):
        a.box("bodyD", px + s * 0.28, px + s * 0.4, py - 0.16, py + 0.3, pz + 0.12, pz + 0.3)  # пальцы
        x0, x1 = sorted((px + s * 0.22, px + s * 0.4))
        a.box("bodyD", x0, x1, py - 0.3, py - 0.14, pz + 0.12, pz + 0.3)  # кончики загнуты к горшку
    # горшок, земля, стебель, листья, цветок лицом к зрителю
    a.frustum("pot", (px - 0.21, px + 0.21, py - 0.21, py + 0.21), (px - 0.285, px + 0.285, py - 0.285, py + 0.285),
              pz, pz + 0.45)
    a.frame("potD", S.octagon(px - 0.315, px + 0.315, py - 0.315, py + 0.315, 0.075), 0.075, pz + 0.4, pz + 0.52,
            axis="z", bevel=0)
    a.box("soil", px - 0.22, px + 0.22, py - 0.22, py + 0.22, pz + 0.42, pz + 0.48, bevel=0)
    a.box("leaf", px - 0.0375, px + 0.0375, py - 0.0375, py + 0.0375, pz + 0.45, pz + 0.93, bevel=0)
    for s in (-1, 1):
        x0, x1 = sorted((px + s * 0.045, px + s * 0.24))
        a.box("leaf", x0, x1, py - 0.045, py + 0.045, pz + 0.6, pz + 0.69, bevel=0)
    _petals(a, (px, py, pz + 0.99), 5, 0.21, 0.165, ("petal", "petalD"), "yellow", 0.12, normal=(0, -0.5, 1), lift=10)
    return [("ShoulderL", sh), ("ElbowL", el), ("WristL", wr), ("ClawL", (px, py, pz + 0.2))], (px, py, pz + 1.07)


def _arm_right(a, pose):
    """Правая клешня (+x) поднята и раскрыта: плечо → локоть → кисть; пальцы — верхний и нижний."""
    sh, el, wr, pitch, opn = ARM_R[pose]
    a.group = "ArmUpperR"
    C.bar(a, "body", sh, el, 0.2, 0.2)
    C.ball(a, "bodyD", el, 0.12, n=3)
    a.group = "ArmLowerR"
    C.bar(a, "body", el, wr, 0.22, 0.22)
    a.group = "ClawR"
    m = Matrix.Translation(wr) @ Matrix.Rotation(math.radians(pitch), 4, "X")  # кисть: вперёд −y
    C.disc(a, "bodyD", 0.0, 0.0, 0.15, -0.06, 0.04, n=8, axis="y", matrix=m)  # браслет запястья
    a.box("body", -0.24, 0.24, -0.44, 0.0, -0.18, 0.15, matrix=m)
    up = m @ C.tilt((0, -0.36, 0.08), "X", -opn)
    a.box("bodyD", -0.2, 0.2, -0.84, -0.3, 0.0, 0.16, matrix=up)
    lo = m @ C.tilt((0, -0.36, -0.1), "X", opn * 0.6)
    a.box("bodyD", -0.18, 0.18, -0.76, -0.3, -0.18, -0.04, matrix=lo)
    return [("ShoulderR", sh), ("ElbowR", el), ("WristR", wr), ("ClawR", tuple(m @ Vector((0, -0.6, 0))))]


def _tail(a, mb, pose):
    """Хвост из двух частей и лейка; возвращает матрицу лейки (для носика и воды)."""
    a1, a2 = POSES[pose]["tail"]
    m1 = mb @ C.tilt(TAIL[0], "X", a1)
    m2 = m1 @ C.tilt(TAIL[2], "X", a2)
    a.transform, a.group = m1, "Tail1"
    _stripe_chain(a, ("body", "bodyD"), TAIL[:3], TAIL_W[:2])
    a.transform, a.group = m2, "Tail2"
    _stripe_chain(a, ("body", "bodyD"), TAIL[2:], TAIL_W[2:])
    m = 0.47 * 0.98 / 2  # кубик сустава между Tail1 и Tail2
    x, y, z = TAIL[2]
    a.box("bodyD", x - m, x + m, y - m, y + m, z - m, z + m, bevel=0)
    a.group = "Can"
    cc, tip = Vector(CAN), Vector(SPOUT_TIP)
    a.prism("can", C.ngon(cc.z, cc.y, 0.36, 8), cc.x - 0.33, cc.x + 0.33, axis="x")
    a.frame("canD", C.ngon(cc.z, cc.y, 0.3825, 8), 0.075, cc.x - 0.09, cc.x + 0.09, axis="x", bevel=0)
    for dy in (-0.06, 0.3):  # ручка-дуга сверху
        a.box("canD", cc.x - 0.06, cc.x + 0.06, cc.y + dy - 0.05, cc.y + dy + 0.05, cc.z + 0.3, cc.z + 0.52)
    a.box("canD", cc.x - 0.075, cc.x + 0.075, cc.y - 0.12, cc.y + 0.36, cc.z + 0.48, cc.z + 0.58)
    s0 = cc + Vector((-0.12, -0.27, -0.06))
    C.bar(a, "can", tuple(s0), tuple(tip), 0.12, 0.12)
    rot = (tip - s0).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    root = s0.lerp(tip, 0.14)  # где носик выходит из бока лейки
    C.disc(a, "canD", 0, 0, 0.1, -0.03, 0.03, n=8, matrix=Matrix.Translation(root) @ rot)  # муфта носика
    C.disc(a, "canD", 0, 0, 0.15, -0.06, 0.06, n=8, matrix=Matrix.Translation(tip) @ rot)  # ситечко
    a.transform = None
    return m1, m2


def _leg(a, name, sx, hip, ankle):
    """Нога: бедро (Femur) от гнезда к колену, наколенник, голень (Tibia) к лодыжке, круглая ступня."""
    knee, ankle = _ik(hip, ankle, (sx * 0.5, 0.0, 1.0))
    a.group = "Femur" + name
    C.bar(a, "bodyD", tuple(hip), tuple(knee), 0.17, 0.17)
    a.group = "Tibia" + name
    C.ball(a, "body", tuple(knee), 0.105, n=3)  # колено
    C.bar(a, "bodyD", tuple(knee), tuple(ankle), 0.14, 0.14)
    foot = ankle + Vector((sx * 0.03, -0.02, -0.07))
    C.ball(a, "body", tuple(foot), 0.13, n=3, flat=0.35)
    return [("Hip" + name, tuple(hip)), ("Knee" + name, tuple(knee)), ("Ankle" + name, tuple(ankle)),
            ("Foot" + name, tuple(foot))]


def _ankle_target(name, sx, hy, spread, pose):
    """Лодыжка в мире: в покое — под боком; run_a — тройка A ставит ноги вперёд, B толкается сзади;
    run_b — тройка A опора под телом, B в переносе (ступня высоко, колено задрано)."""
    x, y, z = sx * 1.46, hy + spread, ANKLE_Z
    a_set = name in TRIPOD_A
    if pose == "run_a":
        if a_set:
            y -= 0.36
        else:
            y, z, x = y + 0.38, ANKLE_Z + 0.1, x - sx * 0.04  # толчок: ступня сзади, пятка оторвана
    elif pose == "run_b":
        if a_set:
            x -= sx * 0.05
        else:
            y, z, x = y - 0.05, 0.62, sx * 1.28
    return Vector((x, y, z))


def _water(a, tip, target, pose):
    """Вода из ситечка: в покое — капли на цветок, на бегу — три струйки-дуги (гэг)."""
    a.group = "Water"
    if pose == "idle":
        for i, p in enumerate(_arc(tip, target, 0.08, (0.3, 0.55, 0.8))):
            C.gem(a, "water", tuple(p), 0.09, turn=20 * i)
        return
    side = (Vector((0.16, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), Vector((-0.16, 0.0, 0.0)))
    for k, off in enumerate(side):
        ts = (0.16, 0.3, 0.44, 0.58, 0.72, 0.86) if k == 1 else (0.3, 0.5, 0.7, 0.88)
        for i, p in enumerate(_arc(tip, target + off, 0.35, ts)):
            C.gem(a, "water", tuple(p), 0.085 - 0.01 * (k != 1), turn=25 * i + 40 * k)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _split_parts(obj, a, col):
    """Общий меш → отдельный объект на каждую часть a.group (тело, хвост ×2, лейка, руки 2 × 3, ноги 6 × 2, вода):
    шаблон D78 гнёт колени и локти только у раздельных частей. Вершины остаются на месте, начало координат — 0,
    материалы и их порядок общие, поэтому кольца D39 (координаты объекта) и облик не меняются. Грани прятались
    только внутри своей группы (Art.build), так что на стыках частей дыр нет. Исходный объект удаляется."""
    me = obj.data
    order = []
    for g in a.face_groups:
        if g not in order:
            order.append(g)
    out = []
    for g in order:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if a.face_groups[f.index] != g], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        name = f"{ID}_{g or 'Misc'}"
        part = bpy.data.meshes.new(name)
        bm.to_mesh(part)
        bm.free()
        for m in me.materials:
            part.materials.append(m)
        o = bpy.data.objects.new(name, part)
        col.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov) в коллекции Concept текущей сцены."""
    pose = "run_a" if pose == "pov" else pose
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    a = C.new_art("Pilot_" + ID, ring_z0=H0 + 0.5)
    for key, code in PALETTE.items():
        a.paint(key, code, rings=key == "body")

    # матрица тела: подскок, наклон вперёд, крен
    mb = Matrix.Translation((0, 0, p["dz"])) @ C.tilt(CENTER, "X", p["pitch"]) @ C.tilt(CENTER, "Y", p["roll"])
    joints = []

    a.transform = mb
    _body(a, pose)
    arm_l, flower = _arm_left(a, pose)
    arm_r = _arm_right(a, pose)
    joints += [(n, tuple(mb @ Vector(v))) for n, v in arm_l + arm_r]
    a.transform = None

    # суставы хвоста в joints не идут: разметка скелета run.py знает только цепочки ног и рук
    _, m2 = _tail(a, mb, pose)

    # ноги — в мировых координатах: бедро едет с телом, ступни стоят на земле
    for name, sx, hy, spread in LEGS:
        hip = mb @ Vector((sx * 0.8, hy, H0 + 0.28))
        joints += _leg(a, name, sx, hip, _ankle_target(name, sx, hy, spread, pose))

    _water(a, m2 @ Vector(SPOUT_TIP), mb @ Vector(flower), pose)
    a.group = None

    col = _collection()
    objects = _split_parts(C.finish(a, col), a, col)
    eye = tuple(mb @ Vector((0.0, -0.72, H0 + 0.58)))  # EyeCam между глаз, чуть впереди морды
    stats = dict(getattr(a, "stats", {}), parts=len(objects))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": stats}
