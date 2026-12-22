"""D114 · Веки монстров D107: две маленькие детали на голове (LidL, LidR) — моргание. Тела и карт вида не меняет.

Веко — плоская гранёная скорлупка перед глазом: в закрытом положении накрывает белок, радужку и блик целиком и уходит
верхним краем внутрь брови; сдвинутое на половину slide — прищур (закрыта половина глаза); открытое — сдвинуто на весь
slide и не рисуется (прозрачность 1 — клиент, CreatureLife). Цвет — с той же карты вида, поэтому новых карт нет и золото
Легендарного работает само. Правило цвета (дизайнер 2026-12-22, D114 п. 9): по порядку — запечённая полоска или
веко между бровью и глазом (точка strip), бровь прямо над глазом (brow), кожа у глаза (skin); берём первый цвет, с которым
закрытый глаз на примерке в свете двора не виден отдельным кружком. Луч спереди в точку — ровно цвет этого места; норма ±LUMA — на карте, к месту, откуда взят цвет. Виды RAISED приняты по прежнему правилу (чуть светлее брови,
LIFT) и лежат в игре — их файлы не пересобирать. Нижний край — тёмная обводка глаза, линия ресниц дугой «◡» до внешнего угла. Веко — на всю ширину брови: отдельное пятно,
светлое или тёмное, со светлыми полосами по бокам читается как очки (проверено в Studio на пяти формах).
Предел D114: ≤ 50 треугольников на лицо (все веки вместе).

Что пишет: assets/models/monsters/d107/<ID>_Lids.fbx — веки обоих лиц одним файлом (Art_<ID>_LidL/R, Art_<ID>Stern_LidL/R)
и <ID>_Lids.json — точка, габарит и сдвиг каждого века (оси Roblox, как rig.json). Кадры — <папка>/<лицо>_<вид>_<open|mid|shut>.png.
Проверки: предел треугольников; закрытый глаз не виден ни с одного из 6 ракурсов;
цвет века на карте отличается от места, откуда он взят, не больше чем на LUMA; LID_SKIN — яркость кожи вокруг глаза на
карте. Глазами по кадрам mid — веко на полпути не торчит выше брови. На примерке и в игре — кадр закрытого глаза в свете
двора: веко не читается отдельным кружком, светлым или тёмным; край века не светлее его середины больше чем на 15.

Запуск: blender --background --factory-startup --python scripts/blender/d107/lids.py -- <ID…> [--out папка кадров]
<ID>@kind или <ID>@stern — только одно лицо, второе в <ID>_Lids.json остаётся прежним.
[--batch имя] [--dry] [--nosheet]; --batch — один общий файл век на пачку (D114_Lids_<имя>.fbx), --dry — ничего не пишет в модели.
Зависит от <ID>.fbx, <ID>Stern.fbx, meta.json, карт цвета и золота вида.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models", "monsters", "d107")
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
LIMIT = 50
LIFT = 1.11  # прежнее правило: веко светлее брови во столько раз
RAISED = ("Z4SporeWolf", "Z4StumpChomper", "Z1GlowringAmphisbaena", "Z1Glowpuff", "Z1DaisywingDragonfly", "Z8CloudWhale", "Z4MushroomToadStern")  # лица, принятые по нему
LUMA = 10  # веко отличается от места, откуда взят цвет, не больше чем на столько яркости (0…255)
ORIGIN = {"skin": "кожа", "strip": "полоска", "brow": "бровь"}  # откуда цвет века: первая заданная у лица точка
FLAT = 0.2  # наклон карты рельефа: место ровнее — годится для грани века


def wolf(x, z, d):
    """Точка у глаза волка (пиксели листа, d — наружу) в осях модели: eye_pt и V из z4_wolf_boss, голова ниже на 6."""
    x, y = x + 0.53 * d, 689 + 0.62 * (x - 16) - 0.85 * d
    return Vector((x, (y - 850) * 1.1, 556 - 6 - z)) * 0.0145


def sheet(k, cy, ground, x, y, z):
    """V из d107_boss_kit: точка листа (отступ от середины, столбец, строка) → модель до масштаба вида."""
    return Vector((x, y - cy, ground - z)) * k


def slant(e0, e1, by):
    """Плоскость глаза «от e0 к e1» (отступ, столбец), как eye_pt у видов: by = 0 — первая координата отступ, 1 — столбец."""
    a, b = Vector(e0), Vector(e1)
    t = (b - a).normalized()

    def pt(p, z, d):
        c = a + t * ((p - a[by]) / t[by]) + Vector((t.y, -t.x)) * d
        return c.x, c.y, z
    return pt


def stump(x, z, d):
    """Глаз Пня-пожирателя: eye_pt + face.at + размер головы HEAD_OFF из z4_stump_boss."""
    x -= 0.585 * d
    v = sheet(0.0145, 855, 559, x + 0.585 * d, 731 + 0.72 * (x - 4) - 0.81 * d, z)
    c = sheet(0.0145, 855, 559, 0, 772, 378)
    return c + Vector(((v - c).x * 0.87, (v - c).y * 0.82, (v - c).z * 0.82))


AMPHIS = slant((35, 724), (72, 786), 1)


def amphis(o, f, k):
    """Голова двуглава: place из z1_amphisbaena_boss — точка головы o, куда смотрит f, масштаб k; s — сторона головы."""
    f = Vector((f[0], f[1], 0)).normalized()
    la = Vector((-f.y, f.x, 0))

    def side(s):
        def at(y0, z, d):
            x, y, z = AMPHIS(y0, z, d)
            return sheet(0.0105, 957, 1095, *(Vector(o) + (f * (858 - y) + la * (s * x)) * k + Vector((0, 0, (z - 612) * k))))
        return at
    return side


HEAD_A, HEAD_B = amphis((-131, 858, 612), (0, -1), 1.0), amphis((92, 1090, 713), (1, 1), 0.82)
GLOWPUFF, DRAGONFLY = slant((66, 760), (142, 840), 0), slant((28, 693), (58, 715), 0)
TOAD, WHALE = slant((45, 587), (73, 618), 1), slant((85.5, 606), (85.76, 607), 1)
CERATOPS, CRAB, COCKATRICE = slant((35, 527), (57, 570), 1), slant((20, 630), (58, 647), 0), slant((17, 584), (41.5, 606), 0)


def disc(x, z, r, n=12):
    return [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# rim — край у морды (d = 0.5), face — плоскость перед бликом (номера идут по кругу так же; третье число — свой d), fold —
# складка: вершины от первой до второй — отдельная полоса под бровью, наклонённая внутрь; lash — какие стороны нижние
# (тёмный край), slide — сдвиг открытого века (x, строка), brow — точка брови над глазом, откуда цвет, и верх брови
# (строка) над глазом, strip — точка запечённой полоски между бровью и глазом: есть — цвет с неё,
# skin — точка кожи у глаза: есть — цвет с неё (бровь на примерке дала отдельный кружок), eye — глаз для проверки (контур белка и наибольшее d), dark — цвет линии ресниц, center и aim —
# середина глаза; tris — свои треугольники лица, skip — стороны внутри брови (не строятся), lift — тон века к брови (вместо LIFT). slide — и третье число: на сколько уходит вглубь. Точки 0–7: низ слева, лево (0, 1), верх (2, 3), право (4, 5), низ (6, 7).
SPECS = {
    "Z4SporeWolf": {"at": wolf, "yaw": -32, "dark": "141A2C", "faces": {
        "": {"rim": [(11.6, 363), (9.6, 352), (9.6, 340), (48, 340), (47.4, 353), (43.6, 361.4), (35.6, 369), (20, 369.2)],
             "face": [(14.6, 357.6), (11.5, 350.5), (11, 340, 4.2), (46.6, 340, 4.2), (45.4, 350.5), (40.2, 357), (33, 361.6),
                      (22, 361.8)], "fold": (1, 4),
             "slide": (0, -14), "lash": (4, 5, 6, 7), "brow": (30, 336.5),
             "eye": ([(15.8, 361.6), (18.6, 350), (26, 344), (36, 344), (41.4, 352), (39.6, 359.6), (33.4, 364.6), (22, 365)], 4.1)},
        "Stern": {"rim": [(8.8, 361), (11.6, 349), (34, 338), (43.6, 341), (44.4, 355), (39, 364.4), (30.6, 368.8), (18, 369.2)],
                  "face": [(12.8, 358), (14, 351), (34.6, 340.6), (41, 343.4), (40.8, 351), (35.4, 357.6), (28.6, 361), (20.4, 361.4)],
                  "slide": (-4.8, -9), "lash": (5, 6, 7), "brow": (30, 342),
                  "eye": ([(16.4, 361.4), (19, 351), (36, 343), (40, 346), (40.6, 353.6), (37, 361), (30, 365.6), (21.6, 365.4)], 4.1)}},
        "out": (0.5, 5.4)},
    # глаз в чаше под брусом брови, у обычного лица сверху плита запечённого века (d 5) — веко перед ней
    "Z4StumpChomper": {"at": stump, "dark": "24170E", "lift": 1.07, "center": (19.6, 300), "aim": (19.6, 300), "out": (0.3, 6.4), "faces": {
        "": {"rim": [(9, 305.4), (7.6, 299), (7.6, 290), (31.8, 289), (31.8, 299), (30.2, 305.4), (25, 311.8), (14.2, 311.8)],
             "face": [(11.4, 304.2), (9.6, 298), (9.6, 290, 5.8), (30, 289, 5.8), (30, 298), (28, 304.2), (23.8, 309), (15.4, 309)],
             "fold": (1, 4), "slide": (0, -14.5), "lash": (4, 5, 6, 7), "brow": (20, 287), "eye": (disc(19.6, 300.4, 10.2), 3.9)},
        "Stern": {"rim": [(9.4, 306.6), (7.8, 303), (7.8, 299), (31.8, 288.4), (31.8, 299), (30.2, 305.4), (25, 311.8), (14.2, 311.8)],
                  "face": [(11.4, 305.4), (9.8, 302.4), (9.8, 299.4), (30, 289.6), (30, 298), (28, 304.2), (23.8, 309), (15.4, 309)],
                  "slide": (-4, -11), "lash": (5, 6, 7), "brow": (20, 292), "eye": (disc(19.6, 300.4, 10.2), 3.0)}}},
    # две головы по два века (4–5 точек, вместе ≤ 50 тр.), у каждой головы свои функции точки и своё время моргания
    "Z1GlowringAmphisbaena": {"groups": [("Head", [("LidL", HEAD_A(1)), ("LidR", HEAD_A(-1))]),
                                         ("Head2", [("Lid2L", HEAD_B(1)), ("Lid2R", HEAD_B(-1))])],
                              "turn": {"Head2": -135}, "dark": "14203A", "center": (755, 586), "aim": (755, 586),
                              "out": (0.5, 8.2), "ray": 12, "faces": {
        "": {"rim": [(740, 603.6), (729, 571.5), (781, 566), (768.6, 603)], "face": [(742.6, 600.6), (731.6, 571.5), (778, 566.4, 5.4), (766, 600)],
             "tris": ((0, 1, 3), (1, 2, 3)),
             "slide": (0, -28), "lash": (3,), "brow": (752, 563),
             "eye": ([(737, 589), (741, 575), (748, 572), (768, 572), (774, 579), (769, 593), (760, 600), (745, 600)], 6.7)},
        "Stern": {"rim": [(740, 603.6), (729, 583), (752.6, 565.4), (782, 558), (771, 603)],
                  "face": [(742.6, 600.6), (732, 582.4), (753, 566), (778.6, 559.4, 5.4), (767.4, 600)],
                  "tris": ((0, 1, 2), (0, 2, 4), (2, 3, 4)), "skip": (1, 2), "slide": (-6, -32), "lash": (4,), "brow": (752, 558),
                  "lift": 0.93,  # бровь сурового нависает и сама в тени
                  "eye": ([(737, 589), (741, 567), (748, 564), (768, 564), (774, 579), (769, 593), (760, 600), (745, 600)], 6.7)}}},
    # глаза на корпусе: головы нет
    "Z1Glowpuff": {"at": lambda x, z, d: sheet(0.0105, 1035, 1158, *GLOWPUFF(x, z, d)), "part": "Body", "dark": "2A2230",
                   "center": (99, 762), "aim": (99, 762), "out": (3.5, 10.8), "ray": 13, "faces": {
        "": {"rim": [(73, 772), (72.4, 748), (72.4, 728), (126, 726), (126, 748), (125.4, 770.6), (113.8, 788.4), (86.4, 788.4)],
             "face": [(77, 768.6), (76, 746), (76, 728, 9.4), (122.4, 726, 9.4), (122.4, 746), (121.4, 767.6), (111.6, 783.8), (88.6, 783.8)],
             "fold": (1, 4), "slide": (0, -48), "lash": (4, 5, 6, 7), "brow": (85, 722),
             "eye": ([(120, 738), (80, 738), (76, 752), (76, 770), (88, 785), (112, 785), (122, 769), (122, 750)], 9.5)},
        "Stern": {"rim": [(73, 772), (72, 754), (72, 737), (126, 722), (126, 746), (125.4, 770.6), (113.8, 788.4), (86.4, 788.4)],
                  "face": [(77, 768.6), (75.6, 752), (75.6, 738), (122.4, 724), (122.4, 746), (121.4, 767.6), (111.6, 783.8), (88.6, 783.8)],
                  "slide": (-8, -44), "lash": (5, 6, 7), "brow": (85, 724),
                  "eye": ([(120, 730), (80, 730), (76, 752), (76, 770), (88, 785), (112, 785), (122, 769), (122, 750)], 9.5)}}},
    "Z1DaisywingDragonfly": {"at": lambda x, z, d: sheet(0.0150, 900, 945, *DRAGONFLY(x, z, d)), "dark": "161C30",
                             "center": (43, 770), "aim": (43, 766), "out": (0.3, 6.4), "faces": {
        "": {"rim": [(28.2, 783), (28, 768), (28, 750), (58.8, 750), (58.8, 768), (58.8, 781.6), (54.4, 787.8), (31.4, 787.8)],
             "face": [(31, 780.6), (30, 766), (29, 751, 5.4), (57.6, 751, 5.4), (56.6, 766), (55.4, 779.4), (51.8, 784), (34.2, 784)],
             "fold": (1, 4), "slide": (0, -26), "lash": (4, 5, 6, 7), "brow": (44, 748),
             "eye": ([(29.6, 757), (29.6, 782), (32.6, 786), (53, 786), (57, 780), (57, 757)], 5.1)},
        "Stern": {"rim": [(28.2, 783), (28, 776), (28, 768), (58.8, 745), (58.8, 764), (58.8, 781.6), (54.4, 787.8), (31.4, 787.8)],
                  "face": [(31, 780.6), (30.4, 775), (30.4, 768.6), (56, 747.4), (56, 764), (55.4, 779.4), (51.8, 784), (34.2, 784)],
                  "slide": (-4, -22), "lash": (5, 6, 7), "brow": (44, 752),
                  "eye": ([(29.6, 751), (29.6, 782), (32.6, 786), (53, 786), (57, 780), (57, 751)], 5.1)}}},
    # глаза по бокам: ракурсы — вокруг левого глаза
    "Z8CloudWhale": {"at": lambda y, z, d: sheet(0.0108, 735, 852, *WHALE(y, z, d)), "dark": "152A3A", "sides": 75,
                     "center": (632, 574), "aim": (632, 574), "out": (1.0, 6.8), "faces": {
        "": {"rim": [(610.4, 580), (608.4, 572), (610, 559), (653.6, 558.5), (655, 571), (652.6, 578), (645.4, 585.8), (619, 586.8)],
             "face": [(613.6, 577.6), (611.8, 570.4), (612.6, 559, 6.0), (651, 558.5, 6.0), (651.8, 570), (649.6, 575.8), (643.6, 582.2), (620.8, 583)],
             "fold": (1, 4), "slide": (0, -18), "lash": (4, 5, 6, 7), "brow": (630, 562),
             "eye": ([(611, 573), (615, 565), (648, 564.5), (652, 571), (644, 583), (620, 584)], 5.5)},
        "Stern": {"rim": [(610.6, 580.6), (607.6, 576.6), (607.6, 570), (653.6, 554), (655, 570), (653, 577), (645, 585.8), (620, 586.8)],
                  "face": [(613.6, 578.8), (611, 575.4), (611, 570.6), (651, 556), (651.8, 569), (650, 575), (643.2, 582.2), (621.8, 583)],
                  "slide": (-5, -15), "lash": (5, 6, 7), "brow": (630, 562),
                  "eye": ([(611, 575), (618, 567), (644, 562), (652, 571), (643, 583), (621, 584)], 5.5)}}},
    # выпуклый глаз на макушке: веко поверх запечённого (d 5.2) и его тёмного края (d 6)
    "Z4MushroomToad": {"at": lambda y, z, d: sheet(0.0132, 755, 848, *TOAD(y, z, d)), "dark": "1B2631",
                       "center": (603, 605), "aim": (603, 605), "faces": {
        "": {"rim": [(584.6, 612), (581, 601.4), (581.4, 583.6), (625.6, 587.4), (626, 602), (621.8, 613), (611.4, 625), (594.6, 625)],
             "face": [(588, 610.6), (583.2, 601.4), (583.2, 584, 5.8), (623.8, 587, 4.9), (623.8, 602.4), (618.6, 611.6), (609.4, 620.6), (596.6, 620.6)],
             "out": (0.8, 7.2), "fold": (1, 4), "slide": (0, -22), "lash": (4, 5, 6, 7), "brow": (602, 577), "strip": (597, 591), "eye": (disc(603, 605.5, 18), 4.1)},
        "Stern": {"rim": [(587, 614), (584, 608), (584, 599), (622.6, 585), (623, 600), (619.6, 613), (607.4, 622), (593.4, 618.6)],
                  "face": [(589.6, 611.6), (587, 607), (587, 600), (620, 587), (620, 600), (616.8, 611), (606.6, 618.4), (595, 615.6)],
                  "out": (0.8, 5.6), "slide": (-5, -16), "lash": (5, 6, 7), "brow": (602, 592),
                  "eye": ([(588, 604), (594, 615), (606, 619), (616, 612), (619, 600), (612, 589), (598, 590)], 4.1)}}},
    # ── пачка 2 ──
    # глаза сбоку; у обычного лица веко поверх запечённого (d 4.4) и его тёмного края (d 5.2), у сурового — щель под бровью
    "Z3PagodaCeratops": {"at": lambda y, z, d: sheet(0.0120, 770, 942, *CERATOPS(y, z, d)), "dark": "2A1D18", "sides": 60,
                         "center": (549, 676), "aim": (549, 676), "faces": {
        "": {"rim": [(537.5, 689.6), (529.4, 678), (529.2, 661.4), (569, 659), (569.4, 676.6), (564.8, 683.4), (559.6, 689.4), (548, 690.2)],
             "face": [(539.6, 686.8), (530.2, 676.4), (530, 662, 4.8), (568.2, 659.6, 4.8), (568.6, 675.6), (563, 682), (557.6, 686.6), (548, 687.2)],
             "out": (0.6, 6.0), "fold": (1, 4), "slide": (0, -16, -1), "lash": (4, 5, 6, 7), "brow": (549, 657), "strip": (549, 666),
             "eye": (disc(549, 677, 10.5, 8), 3.3)},
        "Stern": {"rim": [(540, 689.6), (533.4, 680.6), (567.4, 660), (568.3, 677), (560, 689.5)],
                  "face": [(542.6, 686.8), (536.4, 680), (565, 662.4), (565.4, 675.8), (558, 686.8)],
                  "out": (0.6, 4.3), "slide": (-6, -11), "lash": (3, 4), "brow": (548, 671),
                  "eye": ([(537, 681.5), (552, 672), (554, 681), (541, 685)], 3.3)}}},
    # d — вдоль тела; у обычного лица веко поверх запечённого (d 5.6)
    "Z8FrosthornRhino": {"at": lambda x, z, d: sheet(0.0165, 850, 557, x, 683 + 0.88 * abs(x) - d, z), "dark": "13203A",
                         "center": (31.5, 370), "aim": (31.5, 370), "faces": {
        "": {"rim": [(21.6, 380.4), (17.6, 371), (17.4, 361), (46, 359.4), (45.4, 373.4), (40, 383), (31, 386.4), (25, 384.4)],
             "face": [(24, 377.6), (20.2, 370), (20, 360, 5.9), (44.2, 358.6, 5.9), (43, 372), (38, 380), (30.6, 383), (26.4, 381.8)],
             "out": (0.8, 6.4), "fold": (1, 4), "slide": (0, -19), "lash": (4, 5, 6, 7), "brow": (34, 358), "strip": (37, 363),
             "eye": ([(20, 370), (23.4, 379), (30.5, 383.4), (38, 381.4), (42.8, 373.6), (43, 364), (37, 358.6), (27, 358.8), (21.4, 363)], 4.7)},
        # бровь белая — веко её цвета видно светлым пятном: цвет с кожи у внешнего угла глаза
        "Stern": {"rim": [(22.6, 381), (19.5, 375), (19.5, 370), (46, 357.5), (45.4, 373), (40, 382.8), (31.6, 386.6), (25.4, 385)],
                  "face": [(24, 379.6), (21, 374.6), (21, 369), (43.8, 358), (43, 371.6), (38, 380.4), (31, 384), (26, 383)],
                  "out": (0.8, 5.3), "slide": (-5, -15), "lash": (4, 5, 6, 7), "brow": (34, 361), "skin": (50, 374),
                  "eye": ([(20.5, 372), (24, 379.6), (31, 383.6), (38, 381), (42.4, 373), (42, 362), (32, 360), (23, 364)], 4.7)}}},
    "Z5PeppermintBoar": {"at": lambda x, z, d: sheet(0.0169, 860, 548, x, 691 + 0.51 * abs(x) - d, z), "dark": "151B33",
                         "center": (28.5, 358), "aim": (28.5, 358), "faces": {
        "": {"rim": [(15, 364.6), (11.9, 359.4), (12, 350), (44.4, 346), (44.6, 354), (42.4, 363), (34, 370), (24, 371)],
             "face": [(17.6, 362.6), (14.6, 358.4), (14.4, 349.6, 5.8), (42, 345.6, 5.8), (42, 354), (40, 361), (33, 367), (25, 368)],
             "out": (0.8, 6.2), "fold": (1, 4), "slide": (0, -17), "lash": (4, 5, 6, 7), "brow": (26, 344), "strip": (30, 349.6),
             "eye": ([(14.5, 359), (18, 365.4), (26, 368.6), (34, 367.6), (40.5, 362), (42, 354), (37, 348), (27, 347.4), (18, 352)], 4.7)},
        "Stern": {"rim": [(17, 366.6), (12.4, 362), (12.4, 357), (44.6, 344), (44.6, 355), (42, 363), (35, 369.6), (24, 370.6)],
                  "face": [(18.8, 364), (14.6, 361), (14.6, 356.6), (42.2, 345.6), (42, 354), (39.6, 361.2), (34, 366.8), (25, 367.6)],
                  "out": (0.8, 5.3), "slide": (-6, -13), "lash": (4, 5, 6, 7), "brow": (26, 351),
                  "eye": ([(14.5, 360.5), (19, 365.6), (27, 368), (35, 366.4), (40.5, 360.5), (41.5, 351), (34, 349), (24, 353)], 4.7)}}},
    "Z3BonsaiCrab": {"at": lambda x, z, d: sheet(0.0125, 772, 824, *CRAB(x, z, d)), "dark": "30140C",
                     "center": (38, 680), "aim": (38, 680), "out": (0.5, 4.3), "faces": {
        "": {"rim": [(21, 685.5), (18.6, 676), (18.6, 667), (58.6, 667), (59.4, 676), (54.4, 688.2), (45.4, 692.6), (31, 692.8)],
             "face": [(23.4, 683.8), (21.2, 675.6), (21.2, 667), (56.2, 667), (56.4, 675.4), (52.4, 686), (45, 690.4), (32.2, 690.6)],
             "slide": (0, -19.5), "lash": (4, 5, 6, 7), "brow": (38, 667),
             "eye": ([(22, 675), (24, 685), (33, 691), (45, 690), (52, 683), (53, 674), (46, 668), (28, 668)], 3.6)},
        "Stern": {"rim": [(25, 689), (19.4, 684), (19.4, 679), (58.6, 656.5), (59.6, 675.6), (54, 687.8), (43, 691.4), (33, 691.4)],
                  "face": [(26.8, 687.4), (21.8, 682.6), (21.8, 678.4), (56, 659), (56.8, 675), (52, 685.6), (42.4, 690), (33.8, 690)],
                  "slide": (-7, -15), "lash": (4, 5, 6, 7), "brow": (38, 667),
                  "eye": ([(22, 681), (29, 688), (41, 690), (50, 684), (52, 674), (44, 668), (30, 668)], 3.6)}}},
    # самые большие глаза; зрачок высокий (d 7), бровь d 12
    "Z10OwlGargoyle": {"at": lambda x, z, d: sheet(0.0108, 752, 858, x + 0.51 * d, 564 + 0.6 * (x - 4) - 0.86 * d, z), "dark": "2A2036",
                       "center": (32, 497), "aim": (32, 497), "out": (3.6, 7.8), "ray": 10, "faces": {
        # лицо белое, бровь тёмная — веко её цвета читается тёмными очками: цвет с белого круга под глазом
        "": {"rim": [(13, 503.6), (10.8, 492), (10.8, 482), (53, 482), (52.6, 492), (51.6, 503.4), (42.6, 512.6), (22.4, 512.6)],
             "face": [(16, 501.6), (13.8, 491.6), (13.8, 482), (50, 482), (49.8, 491.6), (48.8, 501.4), (41, 509.6), (24, 509.6)],
             "slide": (0, -24), "lash": (4, 5, 6, 7), "brow": (32, 481), "skin": (32, 517),
             "eye": ([(14, 493), (18, 484), (46, 484), (50, 493), (44, 505), (34, 509.5), (20, 505)], 7.1)},
        "Stern": {"rim": [(13, 503.6), (11, 497), (11, 491.5), (53, 474.5), (53, 488), (51.8, 503.4), (42.6, 512.6), (22.4, 512.6)],
                  "face": [(16, 501.6), (14, 496), (14, 491), (50, 476.5), (50, 488), (48.8, 501.4), (41, 509.6), (24, 509.6)],
                  "slide": (-8.5, -21), "lash": (4, 5, 6, 7), "brow": (32, 481), "skin": (32, 517),
                  "eye": ([(14, 492), (24, 487), (46, 484), (50, 492), (44, 505), (34, 509.5), (22, 505)], 7.1)}}},
    "Z12GeodeBasilisk": {"at": lambda y, z, d: sheet(0.0098, 752, 852, 36 + 0.52 * (y - 500) + 0.887 * d, y - 0.46 * d, z), "dark": "33201A",
                         "sides": 60, "center": (526, 503), "aim": (526, 503), "out": (1.6, 5.7), "faces": {
        "": {"rim": [(506.5, 508), (502.2, 498.6), (502.2, 492), (549.6, 492), (549.6, 499.6), (545, 506.6), (538.4, 514.6), (511, 514.6)],
             "face": [(508.6, 505.6), (505.2, 498.4), (505.2, 492), (546.6, 492), (546.6, 499), (542.4, 505), (536.8, 511.6), (512.6, 511.6)],
             "slide": (0, -17.5), "lash": (4, 5, 6, 7), "brow": (526, 492),
             "eye": ([(506, 501), (512, 491), (540, 491), (546, 500), (536, 511.8), (514, 512)], 5.1)},
        "Stern": {"rim": [(508, 511), (502.6, 505), (502.6, 500), (549.4, 483), (549.8, 499.4), (545, 506.6), (538.4, 514.6), (511.6, 514.6)],
                  "face": [(510, 508.4), (505.6, 504), (505.6, 499.4), (546.6, 485), (546.8, 498.6), (542.4, 505), (536.8, 511.6), (513.4, 511.6)],
                  "slide": (-5.3, -14.6), "lash": (4, 5, 6, 7), "brow": (530, 491),
                  "eye": ([(506, 503), (514, 494), (540, 491), (546, 499), (536, 511.5), (514, 512)], 5.1)}}},
    "Z2CactusCockatrice": {"at": lambda x, z, d: sheet(0.0115, 775, 852, *COCKATRICE(x, z, d)), "dark": "561712",
                           "center": (28, 452), "aim": (28, 452), "out": (1.9, 5.4), "faces": {
        "": {"rim": [(19, 456.4), (17.6, 451), (17.4, 442), (38.8, 442), (38.8, 451), (38.6, 456.4), (33, 462.8), (24, 462.8)],
             "face": [(21.4, 454.8), (20, 450), (20, 442), (36.4, 442), (36.4, 450), (36.2, 455), (31.8, 460.2), (25.2, 460.2)],
             "slide": (0, -16), "lash": (4, 5, 6, 7), "brow": (28, 441),
             "eye": ([(19.5, 446), (20.5, 455), (25, 460.5), (31.5, 460.5), (36.5, 455), (36.5, 445), (28, 443)], 4.8)},
        "Stern": {"rim": [(20, 457.6), (17.6, 452.6), (17.4, 445), (38.8, 434), (38.8, 446), (38.6, 456.4), (33, 462.8), (24.4, 462.8)],
                  "face": [(22, 455.4), (20, 451.6), (20, 444.6), (36.4, 436), (36.4, 446), (36.2, 455), (31.8, 460.2), (25.6, 460.2)],
                  "slide": (-6, -14), "lash": (4, 5, 6, 7), "brow": (28, 436),
                  "eye": ([(19.5, 452), (23, 458.5), (30, 460), (36.5, 454.5), (36.5, 441), (30, 438), (21, 446)], 4.8)}}},
}


def rbx(v):
    return [round(c, 4) for c in (v.x, v.z, -v.y)]


def load(uid):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f"{uid}.fbx"), axis_forward="-Z", axis_up="Y")
    obs = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    for o in [o for o in obs if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o not in before]


def pixels(path):
    im = bpy.data.images.load(path)
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], -1)[..., :3]  # sRGB, как в файле; строка 0 — низ


def patch(head, tex, bump, code, eye, near=None, fine=0.15):
    """Треугольник развёртки головы с цветом, ближайшим к code (после запекания): у глаза, ровный по цвету и по карте
    рельефа bump (наклон 0…1: на скосе кромки веко светилось бы не как плоская грань); near — яркость брови, дальше LUMA
    от неё не берём (None — если такого места нет). fine — насколько близкий крупный участок лучше мелких."""
    want = np.array([int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    uv = head.data.uv_layers.active.data
    n = tex.shape[0]
    best = None
    tris = []
    for p in head.data.polygons:
        q = np.array([uv[i].uv[:] for i in p.loop_indices])
        tris.append((0.5 * abs(sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))) * n * n, p, q))
    for area, p, q in sorted(tris, key=lambda t: -t[0]):
        # мелкие места (от 6 пикселей) — только если среди крупных близкого цвета нет
        if area < 6 or area < 60 and best is not None and np.linalg.norm(best[3] - want) < fine:
            break
        c = q.mean(0)
        at = [(min(n - 1, int(v * n)), min(n - 1, int(u * n))) for u, v in [c + (k - c) * t for k in q for t in (0, 0.3, 0.45)]]
        r = np.array([tex[i] for i in at])
        if near is not None and abs(luma(np.median(r, 0)) - near) > LUMA:
            continue
        far = min((head.matrix_world @ p.center - e).length for e in eye)
        score = np.linalg.norm(np.median(r, 0) - want) + 2 * r.std(0).mean() + 0.02 * far + max(bump[i] for i in at)
        if best is None or score < best[0]:
            best = (score, c, q, np.median(r, 0))
    if best is None:
        return None
    _, c, q, col = best
    print("LID_COLOR", code, "→", "".join(f"{round(v * 255):02X}" for v in col), "рельеф",
          round(max(bump[min(n - 1, int(v * n)), min(n - 1, int(u * n))] for u, v in [c, *(c + (q - c) * 0.2)]), 2))
    return c, c + (q - c) * 0.35


def spread(points, normal, key):
    """Развёртка грани века: её плоскость, уменьшенная до ровного места key карты. Одно преобразование на всю грань —
    касательные у всех треугольников одинаковы, и карта рельефа не рисует на веке треугольников (примерка в Studio)."""
    c, q = key
    n = normal.normalized()
    right = Vector((0, 0, 1)).cross(n)
    right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
    up = n.cross(right)
    mid = sum(points, Vector()) / len(points)
    size = max((p - mid).length for p in points)
    edges = [(a, b) for a, b in zip(q, np.roll(q, -1, 0))]
    room = min(abs((b[0] - a[0]) * (a[1] - c[1]) - (a[0] - c[0]) * (b[1] - a[1])) / max(1e-9, np.linalg.norm(b - a)) for a, b in edges)
    return [c + np.array([(p - mid).dot(right), (p - mid).dot(up)]) * (0.4 * room / size) for p in points]


def luma(c):
    return 255 * (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])


def opt(spec, f, key, default=None):
    """Число лица f, иначе вида spec, иначе default."""
    return f.get(key, spec.get(key, default))


def groups(spec, f):
    """Веки лица по частям: [(часть, [(имя века, at)])]; at(x, z, d) — точка листа → модель (до масштаба k).
    По умолчанию — пара LidL / LidR на части spec["part"] (Head), правое — зеркало левого по X модели. У вида с
    groups — свои функции на каждое веко (две головы двуглава: голова сдвинута и повёрнута, зеркало по X не годится)."""
    if opt(spec, f, "groups"):
        return opt(spec, f, "groups")
    base = opt(spec, f, "at")
    pair = [(f"Lid{t}", (lambda s: lambda x, z, d: Vector((s, 1, 1)) * base(x, z, d))(s)) for t, s in (("L", 1), ("R", -1))]
    return [(opt(spec, f, "part", "Head"), pair)]


def origin(f):
    """Какое место даёт цвет лицу: skin и strip заданы только там, где выбраны на примерке."""
    return next(o for o in ORIGIN if o in f)


def source(head, tex, at, f, k):
    """Откуда берётся цвет века (ORIGIN). Луч спереди в точку → место на развёртке и цвет."""
    point = f[origin(f)]
    bm = tree([head])
    a, b = at(*point, 20) * k, at(*point, 0) * k
    i = bm.ray_cast(a, (b - a).normalized(), 5)[2]
    if i is None:
        raise SystemExit(f"{head.name}: в точке {point} ничего нет — проверь strip, brow и skin")
    uv, n = head.data.uv_layers.active.data, tex.shape[0]
    q = np.array([uv[j].uv[:] for j in head.data.polygons[i].loop_indices])
    c = q.mean(0)
    col = np.median([tex[int(v * n), int(u * n)] for u, v in [c + (p - c) * t for p in q for t in (0, 0.2, 0.35)]], 0)
    print("LID_FROM", ORIGIN[origin(f)], "".join(f"{round(v * 255):02X}" for v in col), "яркость", round(luma(col)))
    return (c, c + (q - c) * 0.35), col


def around(head, tex, at, spec, f, k):
    """Кожа вокруг глаза на карте: яркость под глазом и сбоку, к виску, на четверть дальше края века."""
    bm, uv, n = tree([head]), head.data.uv_layers.active.data, tex.shape[0]
    cx, cz = opt(spec, f, "center", (27, 355))
    res = {"под": [], "сбоку": []}
    for x, z in f["rim"]:
        for t in (1.25, 1.4):
            p = (cx + (x - cx) * t, cz + (z - cz) * t)
            where = "под" if (z - cz) > abs(x - cx) * 0.6 else "сбоку" if x > cx and z > cz else None
            if where:
                a, b = at(*p, 20) * k, at(*p, 0) * k
                i = bm.ray_cast(a, (b - a).normalized(), 5)[2]
                if i is not None:
                    u, v = np.mean([uv[j].uv[:] for j in head.data.polygons[i].loop_indices], 0)
                    res[where].append(luma(tex[int(v * n), int(u * n)]))
    return {w: round(float(np.median(v))) for w, v in res.items() if v}


def lid(name, spec, f, fn, k, skin, under, dark):
    """Меш века: лицо веером, скошенные стороны; грани наружу. Точка детали — середина габарита."""
    at = lambda x, z, d: fn(x, z, d) * k  # noqa: E731
    d0, d1 = opt(spec, f, "out")
    cx, cz = opt(spec, f, "center", (27, 355))
    rim, top = [at(*p, d0) for p in f["rim"]], [at(*(*p, d1)[:3]) for p in f["face"]]
    n = len(rim)
    verts, faces, keys = rim + top, [tuple(range(n, 2 * n))], [skin]
    if "tris" in f:  # веко не плоское (угол у виска утоплен в бровь) — режем сами: по другой диагонали торчит блик
        faces, keys = [tuple(n + i for i in t) for t in f["tris"]], [skin] * len(f["tris"])
    if "fold" in f:
        a, b = f["fold"]
        faces, keys = [tuple(range(n + a, n + b + 1)), (*range(n + b, 2 * n), *range(n, n + a + 1))], [under, skin]
    first = faces[-1]
    for i in range(n):
        if i in f.get("skip", ()):  # сторона внутри брови
            continue
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        keys.append(dark if i in f["lash"] else skin)
    mid = sum(verts, Vector()) / len(verts)
    out = at(cx, cz, 20) - at(cx, cz, 0)
    v = [verts[i] for i in first]
    if (v[1] - v[0]).cross(v[2] - v[1]).dot(out) < 0:
        faces = [q[::-1] for q in faces]
    lo = Vector([min(p[i] for p in verts) for i in range(3)])
    hi = Vector([max(p[i] for p in verts) for i in range(3)])
    mid = (lo + hi) / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([p - mid for p in verts], [], faces)
    uv = me.uv_layers.new(name="UVMap").data
    for p, key in zip(me.polygons, keys):
        for i, c in zip(p.loop_indices, spread([me.vertices[v].co for v in p.vertices], p.normal, key)):
            uv[i].uv = c
    o = bpy.data.objects.new(name, me)
    o.location = mid
    bpy.context.scene.collection.objects.link(o)
    x, z, *deep = f["slide"]
    return o, {"center": rbx(mid), "size": [round(c, 4) for c in ((hi - lo).x, (hi - lo).z, (hi - lo).y)],
               "slide": rbx(at(cx + x, cz + z, 2 + sum(deep)) - at(cx, cz, 2)), "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


VIEWS = {"front": (0, 4), "q34": (-38, 8), "q34r": (38, 8), "side": (-88, 4), "top": (0, 78), "low": (-20, -30)}


def tree(obs):
    vs, ps = [], []
    for o in obs:
        b = len(vs)
        vs += [o.matrix_world @ v.co for v in o.data.vertices]
        ps += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, ps)


def direction(yaw, pitch):
    a, b = math.radians(yaw), math.radians(pitch)
    return Vector((math.sin(-a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def check(uid, spec, f, k, body, lids, ats):
    """Лучи из точек на поверхности глаза к 6 камерам: закрытый глаз не виден ни одной. ats — у каждого века лица функция
    точки и поворот ракурсов; луч к глазу идёт с высоты ray (выше блика, по умолчанию 8)."""
    bpy.context.view_layer.update()
    bare, skin = tree(body), tree(lids)
    pts, top = f["eye"]
    ray = opt(spec, f, "ray", 8)
    c = [sum(p[i] for p in pts) / len(pts) for i in (0, 1)]
    seen, holes = {}, set()
    for name, (yaw, pitch) in VIEWS.items():
        was = now = 0
        for fn, turn in ats:
            far = direction(yaw + turn, pitch) * 30
            for p in pts:
                for t in (0, 0.3, 0.6, 0.85, 1):
                    q = fn(c[0] + (p[0] - c[0]) * t, c[1] + (p[1] - c[1]) * t, ray) * k
                    q0 = fn(c[0] + (p[0] - c[0]) * t, c[1] + (p[1] - c[1]) * t, 0) * k
                    hit = bare.ray_cast(q, (q0 - q).normalized(), 1)[0]  # точка на поверхности глаза
                    if hit is None or (hit - q0).length > (q - q0).length * (top + 0.1) / ray:
                        continue  # над этой точкой глаза бровь
                    d = (hit + far - hit).normalized()
                    start = hit + d * 0.002
                    if bare.ray_cast(start, d, 60)[0] is None:
                        was += 1
                        if skin.ray_cast(start, d, 60)[0] is None:
                            now += 1
                            holes.add((name, *(round(c[i] + (p[i] - c[i]) * t, 1) for i in (0, 1))))
        seen[name] = (was, now)
    print("LID_EYE", uid, "точек глаза видно без века → с закрытым:", seen)
    if holes:
        print("LID_HOLES", sorted(holes))
    return sum(n for _, n in seen.values())


def material(path):
    m = bpy.data.materials.new(os.path.basename(path))
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def shots(out, face, spec, body, lids, rows, mat, eye, turn=0):
    """Кадры open / mid / shut с 6 ракурсов VIEWS вокруг точки eye; turn — поворот ракурсов, градусы (голова смотрит не
    вперёд)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 12, False
    sc.render.resolution_x, sc.render.resolution_y = 460, 460
    sc.view_settings.view_transform = "Standard"
    if not sc.camera:
        sc.world = bpy.data.worlds.new("W")
        sc.world.use_nodes = True
        bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.75, 0.82, 0.95, 1), 0.75
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy, sun.rotation_euler = 2.4, (math.radians(48), 0, math.radians(-28))
        sc.collection.objects.link(sun)
        sc.camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        sc.camera.data.lens = 85
        sc.collection.objects.link(sc.camera)
    for o in body + lids:
        o.data.materials.clear()
        o.data.materials.append(mat)
    home = [o.location.copy() for o in lids]
    for state, u in (("open", None), ("mid", 0.5), ("shut", 0.0)):
        for o, h, r in zip(lids, home, rows):
            x, y, z = r["slide"]
            o.location = h + Vector((x, -z, y)) * (u or 0)
            o.hide_render = u is None
        for name, (yaw, pitch) in VIEWS.items():
            if state == "mid" and name not in ("front", "q34"):
                continue
            d = direction(yaw + turn, pitch)
            sc.camera.location = eye + d * 7
            sc.camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(out, f"{face}_{name}_{state}.png")
            bpy.ops.render.render(write_still=True)
    for o, h in zip(lids, home):
        o.location = h


def species(uid, out, dest):
    """Веки обоих лиц вида uid (uid@kind, uid@stern — одного, второе в JSON остаётся прежним): проверки, кадры (out),
    <uid>_Lids.json в dest. Возвращает объекты век."""
    uid, _, only = uid.partition("@")
    spec = SPECS[uid]
    made, data = [], {"id": uid, "made_by": "scripts/blender/d107/lids.py", "limit_tris_per_face": LIMIT, "faces": {}}
    if only:
        with open(os.path.join(MODELS, f"{uid}_Lids.json"), encoding="utf-8") as fh:
            data = json.load(fh)
    for mood, f in spec["faces"].items():
        full = uid + mood
        if only and only != (mood or "kind").lower():
            continue
        k = json.load(open(os.path.join(MODELS, f"{full}.meta.json"), encoding="utf-8"))["scale"]
        parts = json.load(open(os.path.join(MODELS, f"{full}.rig.json"), encoding="utf-8"))["parts"]
        body = load(full)
        tex = pixels(os.path.join(TEX, f"{full}_color.png"))
        bump = np.linalg.norm(pixels(os.path.join(TEX, f"{full}_normal.png"))[..., :2] - 0.5, axis=2) * 2
        n = tex.shape[0]
        aim = opt(spec, f, "aim", (27, 340))
        lids, rows, ats, shoot = [], [], [], []
        turn, sides = opt(spec, f, "turn", {}), opt(spec, f, "sides", 0)  # поворот ракурсов: головы и глаз по бокам
        for clock, (part, pair) in enumerate(groups(spec, f)):
            head = next(o for o in body if o.name.split(".")[0] == f"Art_{full}_{part}")
            pivot = parts[part]["pivot"]
            eyes = [fn(*aim, 0) * k for _, fn in pair]
            under, col = source(head, tex, pair[0][1], f, k)
            lift = opt(spec, f, "lift")  # свой тон вида — по замеру в свете двора, ищем и среди мелких мест карты
            raised = uid in RAISED or full in RAISED
            rough = max(bump[min(n - 1, int(v * n)), min(n - 1, int(u * n))] for u, v in (under[0], *under[1]))
            skin = under  # то же место карты, откуда взят цвет: сходится и на золоте
            if raised or lift or rough > FLAT:
                want = "".join(f"{round(min(1, v * (lift or (LIFT if raised else 1))) * 255):02X}" for v in col)
                skin = patch(head, tex, bump, want, eyes, luma(col), 0.02 if lift else 0.15) or under
            at_lid = luma(tex[int(skin[0][1] * n), int(skin[0][0] * n)])
            print("LID_LUMA", full, part, "веко", round(at_lid), ORIGIN[origin(f)], round(luma(col)),
                  "рельеф", round(float(rough), 2), "LID_SKIN", around(head, tex, pair[0][1], spec, f, k))
            if abs(at_lid - luma(col)) > LUMA:
                raise SystemExit(f"{full}/{part}: яркость века {at_lid:.0f}, а там, откуда взят цвет, {luma(col):.0f}")
            dark = patch(head, tex, bump, opt(spec, f, "dark"), eyes)
            group = []
            for name, fn in pair:
                o, r = lid(f"Art_{full}_{name}", spec, f, fn, k, skin, under, dark)
                r["part"] = part
                if clock:
                    r["clock"] = clock  # своё расписание моргания (вторая голова двуглава)
                r["pivot"] = [round(a, 4) for a in pivot]
                r["center"] = [round(a - b, 4) for a, b in zip(r["center"], pivot)]  # от точки части, как в rig.json
                lids.append(o)
                rows.append(r)
                ats.append((fn, turn.get(part, 0) + (sides if name.endswith("R") else -sides)))
                group.append((o, r))
                data["faces"].setdefault(full, {})[name] = r
            eye = eyes[0] if sides else sum(eyes, Vector()) / len(eyes) + Vector((0, 0.1, 0))
            shoot.append((part, group, eye))
        tris = sum(r["tris"] for r in rows)
        if tris > LIMIT:
            raise SystemExit(f"{full}: веки — {tris} тр., предел {LIMIT}")
        left = check(full, spec, f, k, body, lids, ats)
        print("LID_OK" if not left else "LID_GAP", full, "тр.", tris, "точек глаза видно", left)
        if out:
            for part, group, eye in shoot:
                yaw = turn.get(part, 0) - sides
                tag = (mood or "Kind") + (f"_{part}" if len(shoot) > 1 else "")
                gl, gr = [o for o, _ in group], [r for _, r in group]
                shots(out, f"{uid}_{tag}", spec, body, gl, gr, material(os.path.join(TEX, f"{full}_color.png")), eye, yaw)
                if mood:
                    gold = tag.replace(mood, "Gold", 1)
                    shots(out, f"{uid}_{gold}", spec, body, gl, gr, material(os.path.join(GOLD, f"{full}_gold.png")), eye,
                          yaw)
        for o in body:
            bpy.data.objects.remove(o)
        for o in lids:
            o.data.materials.clear()
            o.hide_render = True  # следующему лицу не мешает
        made += lids
    with open(os.path.join(dest, f"{uid}_Lids.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return made


def main():
    """-- <ID…> [--out папка кадров] [--batch имя] [--dry]: веки видов; --batch — один общий файл век на пачку
    (D114_Lids_<имя>.fbx), иначе <ID>_Lids.fbx на вид; --dry — FBX и JSON в папку кадров, а не в модели (пробный прогон)."""
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    batch = argv[argv.index("--batch") + 1] if "--batch" in argv else None
    skip = {out, batch}
    uids = [a for a in argv if not a.startswith("--") and a not in skip]
    dest = out if "--dry" in argv else MODELS
    sheets = out if "--nosheet" not in argv else None  # --nosheet — только проверки, без кадров
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if out:
        os.makedirs(out, exist_ok=True)
    files = {}
    for uid in uids:
        made = species(uid, sheets, dest)
        files.setdefault(f"D114_Lids_{batch}" if batch else f"{uid}_Lids", []).extend(made)
    for name, made in files.items():
        mat = bpy.data.materials.new(name)
        bpy.ops.object.select_all(action="DESELECT")
        for o in made:
            o.data.materials.append(mat)
            o.hide_render = False
            o.select_set(True)
        bpy.context.view_layer.objects.active = made[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(dest, f"{name}.fbx"), use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                                 mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        print("LIDS", name, [o.name for o in made])


if __name__ == "__main__":
    main()
