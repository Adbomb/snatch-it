"""Концепт Э3, зона 2 «Барахолка», пачка 1 (D94): «Живая кассета» (LivingCassette, Common) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку EyeCam.
Идея (docs/MONSTER_PLAN.md §4, таблица Барахолки; D94 — находка оживает): сама кассета — тело и характер, лицо прямо
на вещи. Пузатая тёмная кассета стоит на длинном ребре: сверху кремовая наклейка с тремя полосками 80-х (без букв),
в окошке — две катушки-глаза (белок, зрачок) на намотанной плёнке: слева плёнки много, справа мало, как у настоящей
кассеты; глаза выступают из окошка. Нижняя утолщённая трапеция корпуса — рот до ушей: в проёме два маленьких тупых
клыка, откидная крышка — нижняя губа (Jaw), через неё свисает язык-плёнка. Из верхнего ребра торчит чуб из плёнки
(завиток-чёлка вперёд и петля назад), из щели на спине — хвост: петля плёнки завитком вверх. Ноги — в полосатых
носках и синих кедах.
Гэг «Бе-е!» (дразнилка): кассета кренится и поджимает ногу, катушки-глаза раскручиваются — зрачки вразнобой,
крышка-губа откидывается, язык-плёнка выстреливает длинной лентой набок, чуб встаёт дыбом. Шорох
перемотки — эффект игры, в модели его нет.

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body, Jaw (крышка-губа), Lids, ReelL, ReelR
(катушки-глаза), Tongue, Quiff (чуб), Tail + ноги 2 × (Thigh + Shin + Foot) = 14 (ориентир двуногого ≈ 14).
Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб вперёд. 1 единица = 1 стад × K.
Точки вращения для будущих SPECS (pilot_prod/build.py): BODY_C, JAW_HINGE, TONGUE_C, QUIFF_C, TAIL_C, оси катушек.
Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, mathutils) и scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: Art, octagon

# Фаски в концепте — только на крупных деталях (размер ≥ BEVEL_MIN), как у существ Свалки: в модели фасок нет
# (pilot_prod/build.py выключает их), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "LivingCassette"
NAME_RU = "Живая кассета"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея (D94, находка оживает): не зверь в костюме вещи, а сама кассета — тело и характер, лицо прямо на ней. "
    "Пузатая тёмная кассета на длинном ребре: кремовая наклейка с тремя полосками (красная, оранжевая, жёлтая — как у "
    "прежней находки, без букв и цифр), окошко с двумя катушками, нижняя утолщённая трапеция. Читается с одного "
    "взгляда: кассета на ногах в кедах, с глазами-катушками и языком из плёнки.",
    "Силуэт: спереди — широкий прямоугольник со срезанными углами на трапеции-подбородке, сверху два завитка плёнки "
    "разной высоты, снизу ноги в кедах; сбоку — толстая плита (глубина 1.1–1.4 при ширине 2.5): вперёд выступают "
    "глаза-катушки, губа и язык, вверх-вперёд — чуб-чёлка, назад — петля плёнки и хвост завитком вверх (v2: вытянут "
    "из щели спины; v1 висел по центру между ног); сзади — наклейка «сторона Б» с полосками, щель с плёнкой, ряд из "
    "трёх окошек и хвост сбоку. Сзади лица нет: круглых парных деталей там нет.",
    "Морда и эмоция: добродушный балбес. Глаза — выступающие катушки (белок, зрачок, блик) на тёмных кругах намотанной "
    "плёнки: слева круг больше, справа меньше — как у настоящей кассеты, от этого взгляд чуть косой и смешной; "
    "тёмные веки (часть Lids) — моргание. Рот — проём-трапеция во всю ширину подбородка (сам расширяется кверху — "
    "улыбка), два маленьких тупых клыка по краям, крышка-губа (Jaw) откидывается вперёд, как крышка кассетного "
    "отсека; язык — лента плёнки через губу.",
    "Ноги: двуногое по шаблону D78 — Thigh (тёмное бедро) + Shin (колено-кругляш и белый носок с двумя полосками) + "
    "Foot (синий кед с белой подошвой и носком); колено сгибается вперёд; бедро у нижней грани корпуса — колено на "
    "бегу не уходит в корпус; видимые ноги ≈ 0.29 "
    "роста.",
    "Бег: вразвалку с фазой полёта (2 шага/с). run_a — контакт: правая нога вперёд на пятку, левая толкается носком "
    "сзади; корпус наклонён вперёд, губа откинута, чуб сдувает назад, хвост отлетает от спины; run_b — перенос: "
    "опорная "
    "нога под телом, маховая поджата вперёд-вверх, корпус выше.",
    "Гэг (такт тишины, поза gag; движутся ReelL/ReelR, Jaw, Tongue, Quiff и левая нога): «Бе-е!» — кассета "
    "поворачивается к камере, кренится и поджимает ногу — дразнится: катушки-глаза раскручиваются (зрачки вразнобой — "
    "один вверх, другой вбок), крышка-губа падает, язык-плёнка выстреливает длинной лентой набок, чуб встаёт дыбом. "
    "Шорох перемотки — эффект игры. "
    "Без свечения и вспышек (Common).",
    "Вид глазами (pov = run_a): EyeCam между катушками, впереди них — в кадре только дорога (чистый экран D79). "
    "POV_PITCH 9°, POV_LENS 14 мм (камера игры).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей и логотипов нет (на наклейках только цветные "
    "полоски); клыки — два коротких тупых зубика; свечения нет. Не робот-трансформер из кассеты (нет рук, оружия и "
    "превращения), не персонаж «шоу предметов» (ноги с коленями и объёмом, глаза — катушки, а не нарисованные точки).",
    "Части и родители: Body (корень; наклейки, окошко, круги плёнки, клыки — в нём); Jaw → Body (петля JAW_HINGE по "
    "низу проёма рта, 0…+65° вперёд); Lids → Body; ReelL, ReelR → Body (вращение вокруг своей оси y); Tongue → Body "
    "(выдвижение по y до 0.5, наклон ±10° и поворот вбок ±25° у TONGUE_C); Quiff → Body (QUIFF_C, ±35°); Tail → "
    "Body (TAIL_C, ±35°); "
    "ThighL/R → Body, ShinL/R → Thigh, FootL/R → Shin. Всего 14 (в пределе 10–25).",
]
PALETTE = {
    "shell": "33353F",  # корпус кассеты (кольца D39)
    "shellD": "26272E",  # нижняя трапеция, веки — цвет прежней находки
    "lip": "4B4E5C",  # крышка-губа, рёбра захвата на боках
    "label": "FFF6E0",  # наклейка
    "red": "E53935",  # полоски 80-х
    "orange": "FF8A1F",
    "yellow": "FFD12E",
    "window": "3A4A5A",  # окошко катушек
    "tape": "6B4426",  # плёнка: круги намотки, язык, чуб, хвост
    "tapeL": "8A5A30",  # светлая сторона плёнки (завитки)
    "rim": "D9DCE4",  # фланец катушки
    "white": "FFFFFF",  # белки
    "dark": "15161C",  # зрачки
    "glint": "FFFFFF",  # блики глаз
    "tooth": "FFFFFF",  # клыки
    "mouth": "8E2433",  # рот
    "leg": "4B4E5C",  # бёдра и колени
    "sock": "F4F1E8",  # носки
    "shoe": "2F6BD8",  # кеды
    "sole": "F2F2F2",  # подошва, носок кеда, шнуровка
}
RINGS = {"shell", "shellD"}  # кольца D39 — на корпусе

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
WX = 1.25  # полуширина верхнего яруса
Z0, Z1, Z2 = 0.95, 1.6, 2.8  # низ корпуса, стык ярусов, верх
YU = 0.55  # полуглубина верхнего яруса
YLF, YLB = -0.72, 0.64  # перёд и зад нижней трапеции
YCAV = -0.25  # задняя стенка рта
CUT = 0.16  # срез углов верхнего яруса (вид спереди)
TRAP = [(-1.0, Z0), (1.0, Z0), (1.16, Z1 + 0.02), (-1.16, Z1 + 0.02)]  # нижняя трапеция (x, z)
LIP_IN = 0.13  # толщина «губ» вокруг проёма рта
BODY_C = Vector((0.0, 0.0, 1.3))  # точка наклона корпуса
# Глаза-катушки
EYE_X, EYE_Z = 0.5, 2.06
RIM_R, EYE_R = 0.31, 0.27
PACK_R = {1: 0.39, -1: 0.335}  # круг намотанной плёнки: слева (+x) больше
EYE_F = -0.84  # лицевая плоскость белка (y)
PUPIL, LOOK = 0.42, 0.8  # зрачок заметно сдвинут от оси: вращение катушки читается взглядом
LID_MAX = 1 / 3
# Рот
JAW_HINGE = Vector((0.0, -0.72, 1.08))
TONGUE_C = Vector((0.0, -0.72, 1.36))
TONGUE_PTS = [(0.2, 1.36), (-0.86, 1.36), (-0.98, 1.2), (-1.0, 1.0), (-0.9, 0.9)]  # (y, z)
FANG_X = 0.5
# Плёнка: чуб, петля, хвост — ленты (y, z)
QUIFF_C = Vector((0.0, 0.1, Z2))
QUIFF_X, LOOP_X = 0.38, -0.34
# завиток-чёлка: вверх, вперёд и вниз перед наклейкой (в 0.1 от полосок)
QUIFF_PTS = [(0.1, 2.7), (0.14, 3.0), (-0.1, 3.26), (-0.45, 3.3), (-0.74, 3.12), (-0.8, 2.85), (-0.76, 2.62)]
LOOP_PTS = [(0.0, 2.7), (0.0, 3.0), (0.2, 3.14), (0.42, 3.0), (0.42, 2.7)]
# v2: хвост — петля плёнки, вытянутая из щели спины, завитком вверх (v1: лента из низа спины висела по центру
# между ног — сзади читалась плохо)
TAIL_X = -0.5
TAIL_C = Vector((TAIL_X, YU, 1.87))
TAIL_PTS = [(0.4, 1.87), (0.86, 1.87), (1.1, 2.04), (1.2, 2.3), (1.08, 2.54), (0.86, 2.5), (0.8, 2.34)]
RIBBON_T = 0.1  # толщина лент чуба и хвоста (v1: 0.07 — сбоку ленты были «проволокой»)
POV_PITCH = 9.0
POV_LENS = 14.0
EYE_CAM = (0.0, -1.06, EYE_Z)

# Ноги: бедро у нижней грани корпуса (v2: было на 0.1 выше — колено маховой ноги уходило в корпус); колено вперёд
HIP_X, HIP_Y, HIP_Z = 0.52, 0.1, 0.93
THIGH, SHIN = 0.36, 0.36
ANK = 0.3  # лодыжка над землёй, когда кед стоит
SOLE_PTS = [(-0.64, -ANK), (0.26, -ANK)]  # (y, z) низа подошвы от лодыжки
TOE = (-0.6, -0.24)
TOE_YAW = 8.0  # носки врозь

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём корпуса, pitch — наклон (+ лицом вниз), yaw — поворот к камере°, roll — крен° (− к правой ноге),
# jaw — откид губы°, lid — веко, eyes — поворот катушек (левая, правая)°: 0 — зрачок внизу, + у левой и − у правой —
# к носу; tongue — (выдвижение, наклон°: − кончик вверх, поворот вбок°), quiff — чуб° (− назад-вверх), tail — хвост°
# (+ вверх к спине, − назад-вниз), legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, угол стопы φ°:
# + носок вверх)}
_STAND = {"L": (-0.04, ANK, 0.0), "R": (-0.04, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "yaw": 0.0, "roll": 0.0, "jaw": 20.0, "lid": 0.14, "eyes": (45.0, -45.0),
             "tongue": (0.0, 0.0, 0.0), "quiff": 0.0, "tail": 0.0, "legs": _STAND},
    # контакт: правая нога вперёд на пятку, левая толкается сзади носком; корпус вперёд, чуб сдувает, хвост летит
    "run_a": {"lift": -0.05, "pitch": 10.0, "yaw": 0.0, "roll": 0.0, "jaw": 38.0, "lid": 0.0, "eyes": (20.0, -20.0),
              "tongue": (0.06, 0.0, 0.0), "quiff": -22.0, "tail": -18.0,
              "legs": {"R": (-0.45, ANK + 0.06, 20.0), "L": (0.42, 0.44, -40.0)}},
    # перенос: правая под телом, левая поджата вперёд-вверх (колено не выше низа корпуса); корпус выше
    "run_b": {"lift": 0.08, "pitch": 6.0, "yaw": 0.0, "roll": 0.0, "jaw": 26.0, "lid": 0.0, "eyes": (20.0, -20.0),
              "tongue": (0.03, 0.0, 0.0), "quiff": -12.0, "tail": -8.0,
              "legs": {"R": (0.0, ANK, 0.0), "L": (-0.25, 0.48, 14.0)}},
    # гэг «Бе-е!»: поворот к камере и крен, левая нога поджата, глаза вразнобой, губа откинута, язык лентой набок,
    # чуб дыбом
    "gag": {"lift": 0.03, "pitch": 4.0, "yaw": 20.0, "roll": -8.0, "jaw": 62.0, "lid": 0.0, "eyes": (150.0, 70.0),
            "tongue": (0.5, -8.0, -24.0), "quiff": -30.0, "tail": 10.0,
            "legs": {"R": (-0.04, ANK, 0.0), "L": (-0.22, 0.45, 18.0)}},
}
POSES["pov"] = POSES["run_a"]


# ── Деталь-объект: краски берутся из PALETTE по мере надобности ───────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform):
    a = _Part(f"{ID}_{name}", ring_z0=2.2)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _ribbon(a, pts, x, w, t=RIBBON_T, keys=("tape", "tapeL")):
    """Лента плёнки: цепочка плоских брусков по точкам (y, z) в плоскости x; ширина w по x, толщина t. Куски
    заходят друг в друга на t/2 — на сгибе нет щели; цвета чередуются — ступени D39."""
    for i in range(len(pts) - 1):
        (y0, z0), (y1, z1) = pts[i], pts[i + 1]
        length = math.hypot(y1 - y0, z1 - z0)
        m = Matrix.Translation((x, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Rotation(
            math.atan2(z1 - z0, y1 - y0), 4, "X")
        a.box(keys[i % len(keys)], -w / 2, w / 2, -length / 2 - t / 2, length / 2 + t / 2, -t / 2, t / 2, bevel=0,
              matrix=m)


# ── Корпус ────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # верхний ярус: плита со срезанными углами (вид спереди)
    a.prism("shell", S.octagon(-WX, WX, Z1, Z2, CUT), -YU, YU, axis="y")
    # нижняя утолщённая трапеция: задний блок и рамка рта спереди
    a.prism("shellD", TRAP, YCAV, YLB, axis="y")
    a.frame("shellD", TRAP, LIP_IN, YLF, YCAV, axis="y")
    a.prism("mouth", [(-0.93, 1.05), (0.93, 1.05), (1.02, 1.5), (-1.02, 1.5)], YCAV - 0.05, YCAV + 0.05, axis="y",
            bevel=0)
    for s in (1, -1):  # клыки: два коротких тупых зубика под верхней губой
        x = s * FANG_X
        a.frustum("tooth", (x - 0.09, x + 0.09, YLF - 0.015, YLF + 0.12), (x - 0.04, x + 0.04, YLF + 0.02, YLF + 0.08),
                  1.5, 1.35, bevel=0)
    # лицо: наклейка, полоски, окошко, круги намотанной плёнки
    a.box("label", -1.1, 1.1, -YU - 0.06, -YU + 0.05, Z1 + 0.03, Z2 - 0.04)
    for key, z in (("red", 2.69), ("orange", 2.62), ("yellow", 2.55)):
        a.box(key, -1.02, 1.02, -YU - 0.08, -YU - 0.05, z - 0.028, z + 0.028, bevel=0)
    a.box("window", -0.98, 0.98, -YU - 0.1, -YU + 0.05, EYE_Z - 0.4, EYE_Z + 0.4)
    for s in (1, -1):
        C.disc(a, "tape", s * EYE_X, EYE_Z, PACK_R[s], -YU - 0.14, -YU - 0.05, axis="y")
        # рёбра захвата на боках
        for z in (2.02, 2.3):
            x0, x1 = sorted((s * (WX - 0.03), s * (WX + 0.06)))
            a.box("lip", x0, x1, -0.32, 0.32, z, z + 0.12, bevel=0)
    # спина: наклейка «сторона Б» с полосками, щель с плёнкой; круглых парных деталей нет — сзади не лицо
    a.box("label", -0.86, 0.86, YU - 0.05, YU + 0.06, 2.14, Z2 - 0.08)
    for key, z in (("red", 2.38), ("orange", 2.31), ("yellow", 2.24)):
        a.box(key, -0.78, 0.78, YU + 0.05, YU + 0.08, z - 0.028, z + 0.028, bevel=0)
    a.box("window", -0.7, 0.7, YU - 0.05, YU + 0.05, 1.74, 2.0)
    a.box("tape", -0.62, 0.62, YU + 0.04, YU + 0.075, 1.8, 1.94, bevel=0)
    for x in (-0.4, 0.0, 0.4):  # три окошка в ряд внизу спины, как у настоящей кассеты (ряд — не лицо)
        a.box("window", x - 0.1, x + 0.1, YLB - 0.05, YLB + 0.03, 1.16, 1.36, bevel=0)


def _jaw(a):
    """Крышка-губа (часть Jaw): откидывается вперёд на петле по нижнему краю проёма; изнутри — цвет рта."""
    a.box("lip", -0.86, 0.86, JAW_HINGE.y - 0.04, JAW_HINGE.y + 0.04, 1.08, 1.3, bevel=0)
    a.box("mouth", -0.8, 0.8, JAW_HINGE.y + 0.03, JAW_HINGE.y + 0.055, 1.1, 1.28, bevel=0)


def _reel(a, s):
    """Катушка-глаз (ReelL/ReelR): светлый фланец, белок, зрачок со сдвигом — при вращении катушки зрачок ходит по
    кругу."""
    x = s * EYE_X
    C.disc(a, "rim", x, EYE_Z, RIM_R, EYE_F + 0.04, -YU - 0.08, axis="y")
    C.round_eye(a, (x, EYE_F, EYE_Z), EYE_R, look=(0.0, -LOOK), pupil=PUPIL, depth=0.07)


def _clip_above(pts, z0):
    """Выпуклый многоугольник (x, z), обрезанный снизу прямой z = z0 (остаётся часть выше)."""
    out = []
    for i, pt in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        if pt[1] >= z0:
            out.append(pt)
        if (pt[1] >= z0) != (q[1] >= z0):
            t = (z0 - pt[1]) / (q[1] - pt[1])
            out.append((pt[0] + t * (q[0] - pt[0]), z0))
    return out


def _lids(a, lid):
    """Веки (часть Lids): верхний сегмент восьмигранника по контуру катушки — тонкая дуга в покое."""
    rl = RIM_R + 0.02
    top = rl * math.cos(math.pi / 8)
    z_low = EYE_Z + min(EYE_R - 2 * EYE_R * lid, top - 0.05)
    for s in (1, -1):
        pts = _clip_above(C.ngon(s * EYE_X, EYE_Z, rl), z_low)
        a.prism("shellD", pts, EYE_F - 0.14, -YU - 0.09, axis="y", bevel=0)


def _tongue(a):
    """Язык-плёнка (часть Tongue): корень ленты спрятан во рту и в корпусе — в гэге лента выдвигается."""
    _ribbon(a, TONGUE_PTS, 0.0, 0.34, t=0.07)


def _quiff(a):
    """Чуб (часть Quiff): завиток плёнки вперёд и петля назад; корни утоплены в верхнее ребро."""
    _ribbon(a, QUIFF_PTS, QUIFF_X, 0.36)
    _ribbon(a, LOOP_PTS, LOOP_X, 0.3, keys=("tapeL", "tape"))


def _tail(a):
    """Хвост (часть Tail): петля плёнки, вытянутая из щели спины, завитком вверх."""
    _ribbon(a, TAIL_PTS, TAIL_X, 0.3)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    """Двухзвенная IK в плоскости y–z: колено к pole_y (−1 — вперёд). Недостижимую лодыжку подтягивает."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pole = Vector((0.0, pole_y, 0.0))
    pole = (pole - dn * pole.dot(dn)).normalized()
    return hip + dn * a + pole * h, ankle


def _seg(p0, p1):
    """Оси сегмента: начало в p0, сегмент по −z локальных осей к p1 (ноги — в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _thigh(a, length):
    a.prism("leg", S.octagon(-0.17, 0.17, -0.17, 0.17, 0.06), -length + 0.02, 0.06)


def _shin(a, length):
    """Голень: колено-кругляш и белый носок с двумя полосками 80-х."""
    C.ball(a, "leg", (0.0, 0.0, 0.0), 0.15, n=3)
    a.prism("sock", S.octagon(-0.15, 0.15, -0.15, 0.15, 0.05), -length + 0.02, -0.1)
    for key, z in (("red", -0.2), ("orange", -0.27)):
        a.prism(key, S.octagon(-0.17, 0.17, -0.17, 0.17, 0.06), z - 0.025, z + 0.025, bevel=0)


def _foot(a):
    """Кед: белая подошва и носок, синий верх ступенькой (высокий задник), шнуровка; низ подошвы — z = −ANK."""
    a.box("sole", -0.21, 0.21, -0.64, 0.26, -ANK, -ANK + 0.09, bevel=0)
    a.box("shoe", -0.19, 0.19, -0.6, 0.0, -ANK + 0.08, -0.05, bevel=0)
    a.box("shoe", -0.19, 0.19, -0.16, 0.24, -ANK + 0.08, 0.02, bevel=0)
    a.box("sole", -0.2, 0.2, -0.65, -0.44, -ANK + 0.08, -0.09, bevel=0)
    a.box("sole", -0.1, 0.1, -0.42, -0.18, -0.06, -0.02, bevel=0)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept текущей сцены."""
    if _PROD:
        return _build(pose)
    orig = S._bevel
    S._bevel = _lean_bevel(orig)
    try:
        return _build(pose)
    finally:
        S._bevel = orig


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    if p["lid"] > LID_MAX + 1e-6:
        raise ValueError(f"{ID}: веко {p['lid']} в позе {pose!r} больше {LID_MAX:.2f}")
    col = _collection()
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Z", p["yaw"])
          @ C.tilt(BODY_C, "Y", p["roll"]) @ C.tilt(BODY_C, "X", p["pitch"]))
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((hip.x, hip.y + dy, az)), THIGH, SHIN, -1.0)
        chains[side] = (s, hip, knee, ankle, phi)

    def foot_m(s, phi):
        return Matrix.Rotation(math.radians(s * TOE_YAW), 4, "Z") @ _rx(-phi)

    ground = min((ankle + foot_m(s, phi) @ Vector((0.0, y, z))).z
                 for s, _, _, ankle, phi in chains.values() for y, z in SOLE_PTS)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    slide, tpitch, tyaw = p["tongue"]
    add("Body", g @ mb, _body)
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Lids", g @ mb, _lids, p["lid"])
    for side, s, spin in (("L", 1, p["eyes"][0]), ("R", -1, p["eyes"][1])):
        add("Reel" + side, g @ mb @ C.tilt((s * EYE_X, 0.0, EYE_Z), "Y", spin), _reel, s)
    add("Tongue", g @ mb @ C.tilt(TONGUE_C, "Z", tyaw) @ C.tilt(TONGUE_C, "X", tpitch)
        @ Matrix.Translation((0.0, -slide, 0.0)), _tongue)
    add("Quiff", g @ mb @ C.tilt(QUIFF_C, "X", p["quiff"]), _quiff)
    add("Tail", g @ mb @ C.tilt(TAIL_C, "X", p["tail"]), _tail)

    joints = []
    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mb @ Vector(EYE_CAM))  # EyeCam между катушками, впереди них
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: tuple(m.JAW_HINGE)), None),
        "Lids": ("Body", "lid", ("in", 0.1, ("bbox", 0.5, 0.5, 0.5)), None),
        # катушки-глаза крутятся вокруг оси y (clips_rig SPIN)
        "ReelL": ("Body", "reel", ("local", lambda m: (m.EYE_X, 0.0, m.EYE_Z)), None),
        "ReelR": ("Body", "reel", ("local", lambda m: (-m.EYE_X, 0.0, m.EYE_Z)), None),
        # язык-плёнка: в покое сдвинут на slide — точка корня в осях детали
        "Tongue": ("Body", "tongue", ("local", lambda m: (m.TONGUE_C.x, m.TONGUE_C.y + m.POSES["idle"]["tongue"][0],
                                                          m.TONGUE_C.z)), None),
        "Quiff": ("Body", "sway", ("local", lambda m: tuple(m.QUIFF_C)), None),
        "Tail": ("Body", "tail", ("local", lambda m: tuple(m.TAIL_C)), "tail"),
    },
}
