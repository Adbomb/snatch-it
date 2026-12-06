"""Концепт Э3, зона 1 «Свалка», пачка 5 (D78, D91, D92): «Батарея-сороконожка» (JunkRadiatorCentipede, Epic).

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md, Epic Свалки): «Батарея-сороконожка, секции — сегменты». Тело — старая чугунная
батарея отопления (бирюзовая облупленная краска): пять рёбер-секций стоят в ряд вдоль тела, сверху и снизу их
стягивают коллекторы с пробками; под каждой секцией — пара оранжевых членистых ног сороконожки (Femur + Tibia).
Спереди — оранжевая голова сороконожки ярусами D39: щиток, глаза-«очки», длинные членистые усики, тупые жвалы-крючки.
Сзади на верхнем коллекторе — большой хромированный вентиль с маховиком (признак Epic Свалки, D91; без свечения).
На второй секции сушится полосатый носок — батарея «домашняя».
Гэг «стравить воздух» (такт тишины, поза gag): зад приподнят на цыпочках, маховик вентиля проворачивается, из
крана-ниппеля с шипением вырывается клуб пара (эффект Steam — в модель не входит), голова запрокинута, глаза
блаженно зажмурены, усики обмякли в стороны.

Части — отдельные объекты (будущие Motor6D): Body, Head, AntennaL, AntennaR, Valve + 5 × 2 × (Femur + Tibia) = 25.
Колени — двухзвенная IK (как у Бочки-жука): колено вверх-наружу, кончик ноги на земле.
1 единица = 1 стад, стоит на z = 0, смотрит в −y; рост в покое ≈ 2.6 (усики и маховик), тело ≈ 2.1 × 0.95.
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

# Фаски в концепте — только на крупных деталях (как у Бочки-жука): в модели фасок нет совсем
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkRadiatorCentipede"
NAME_RU = "Батарея-сороконожка"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — сороконожка, у которой тело — старая чугунная батарея отопления. Пять рёбер-секций "
    "батареи — сегменты тела, под каждой — пара оранжевых членистых ног; верхний и нижний коллекторы с пробками "
    "стягивают секции. Спереди — оранжевая голова сороконожки, сзади — хромированный вентиль, на секции сушится "
    "носок. Читается с одного взгляда: батарея-«гармошка», которая бежит на десяти ногах.",
    "Силуэт: сбоку — ряд высоких рёбер с просветами (гребёнка батареи) низко над землёй, под ним веер ног (передние "
    "вперёд, задние «хвостовые» — длиннее назад), спереди ниже середины — голова, над ней торчат длинные усики, "
    "сзади над батареей — маховик вентиля. Спереди — торец секции, голова с глазами, по бокам колени ног.",
    "Морда и эмоция: уютный домосед-мерзляка — крупные круглые глаза в тёмных «очках»-гнёздах, веки чуть опущены "
    "(сонное довольство), брови домиком, румянец, довольная улыбка; под улыбкой — короткие тупые жвалы-крючки "
    "загнуты внутрь (не клешни и не лезвия). Усики членистые, полосками оранжевый / тёмный, с янтарными кончиками.",
    "Ноги: 10 (5 пар) по шаблону D78 для многоногих — FemurL1…R5 + TibiaL1…R5, коготь в голени: бедро от гнезда в "
    "основании секции вверх-наружу, колено над землёй сбоку, голень вниз-наружу к тёмному кончику с янтарным "
    "коготком. Задняя пара — веером назад (как «хвостовые» ноги настоящей сороконожки). Ноги ≈ 0.4 роста.",
    "Бег: волной по парам через одну (L1-R2-L3-R4-L5, затем R1-L2-R3-L4-R5 — как clips_rig для Femur → Tibia): "
    "run_a — первая группа ставится вперёд, вторая толкается сзади; run_b — первая под телом, вторая в переносе. "
    "Корпус чуть подпрыгивает и качается, голова низко, усики назад.",
    "Гэг (такт тишины перед раскрытием, поза gag): «стравить воздух» — 1) зад приподнимается на цыпочках задних "
    "ног, 2) маховик вентиля проворачивается, 3) из крана-ниппеля с шипением вырывается клуб пара, голова "
    "запрокинута, глаза блаженно зажмурены, усики обмякли в стороны. Пар и дуги вращения — гэг-эффект (часть "
    "Steam), в модель не входят; в игре — частицы пара и шипение «пшшш».",
    "Редкость Epic — эффектнее Rare формой и деталями: секции ступенями D39 (ствол, рёбра на торцах, гребни сверху "
    "и снизу), коллекторы с пробками, членистые усики, носок на батарее. Признак Epic Свалки (D91) — одна крупная "
    "хромовая деталь: вентиль с маховиком сзади на батарее (трубка, корпус, гайка штока, кран-ниппель и маховик "
    "со спицами и ручками), цветом в карте, без свечения.",
    "Вид глазами (pov = run_a): камера EyeCam перед глазами; голова, жвалы и ноги — за камерой (D79). "
    "POV_PITCH 7°, POV_LENS 14 мм (как у Бочки-жука).",
    "Круг 2: жвалы с янтарными кончиками под улыбкой читались «зубами» — кончики тёмные, крючки шире, у щёк; "
    "голова крупнее (0.52 × 0.4 × 0.36), ноги короче (0.5 + 0.74) — ниже и ближе к сороконожке; вентиль ближе к "
    "торцу (площадка 2.81 × 3.50); треугольники 4800 → 3500: секции без фасок, усики без шарниров, колени проще.",
    "Модерация и оригинальность: людей, черепов, костей, оружия, надписей, цифр, логотипов и марок нет; батарея "
    "без клейм и шкал (маховик без делений); жвалы тупые, рот без зубов; носок — полоски без знаков. Пар — "
    "из вентиля сверху (кран Маевского), не туалетная шутка. Не похож на известных персонажей: батарея-гармошка "
    "из секций D39 с оранжевой головой и десятью ногами.",
    "Частей (суставов) в будущей модели — 25 (предел D78): Body (секции, коллекторы, пробки, корпус вентиля с "
    "трубкой и ниппелем, гнёзда ног, носок) ← Root; Head ← Body (шея NECK, брови и рот — в голове); AntennaL/R ← "
    "Head (ANT_BASE); Valve ← Body (шток и маховик, вращение вокруг VALVE_AX через VALVE_C — роль wheel); "
    "FemurL1…R5 ← Body, TibiaL1…R5 ← Femur. Челюсти и бровей отдельными частями нет — на них не хватает бюджета "
    "(ног 20 частей). Steam — эффект, не часть.",
]
PALETTE = {
    "paint": "2E9C96",  # бирюзовая краска батареи: секции (кольца D39)
    "paintD": "1E6F6B",  # перемычки секций, коллекторы в просветах
    "iron": "3E4450",  # чугун: пробки коллекторов, сколы краски
    "rust": "B5582B",  # ржавые пятна
    "chitin": "EE6A2E",  # хитин сороконожки: голова, ноги, усики (кольца D39)
    "chitinD": "A93D1C",  # щиток, колени, гнёзда ног, членики усиков, жвалы
    "tipD": "4A2116",  # кончики ног
    "amber": "F6B83E",  # коготки, кончики усиков и жвал
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, рот
    "glint": "FFFFFF",  # блики
    "socket": "2A2F3A",  # тёмные «очки» — гнёзда глаз
    "brow": "5A1E10",  # брови
    "cheek": "FF9CB0",  # румянец
    "sock": "F4ECDC",  # носок
    "sockS": "E0483A",  # полоски, пятка и мысок носка
    "metalChrome": "AEB9C9",  # хром вентиля — признак Epic (D91)
    "metalChromeD": "667286",  # гайки и тени хрома
    "metalChromeL": "F2F6FB",  # блики хрома: ручки маховика, полосы обода
    "steam": "EEF3F8",  # клуб пара (гэг-эффект)
    "fx": "BFD3E6",  # дуги вращения маховика (гэг-эффект)
}
RINGS = {"paint", "chitin"}  # кольца D39 — на краске батареи и хитине

# ── Размеры (1 = 1 стад) ──────────────────────────────────────────────────────────────────────────────────────
K = 1.0
FIN_Y = (-0.88, -0.44, 0.0, 0.44, 0.88)  # центры секций (сегментов) вдоль тела
FIN_H = 0.14  # полутолщина секции по y (просвет между секциями 0.16)
BASE_Z = (0.42, 0.68)  # нижний гребень секции
CROWN_Z = (1.86, 2.12)  # верхний гребень
COL_X = (0.22, 0.42)  # стволы секции (внутренняя и наружная грань)
BOT_Z, TOP_Z, HUB_R = 0.55, 1.99, 0.15  # коллекторы
BODY_Y = 1.02  # торец крайней секции
CENTER = Vector((0.0, 0.0, 1.2))  # наклон и крен корпуса

# Голова (хитин ярусами D39) и морда
HEAD_Y, HEAD_Z = -1.42, 1.0
HEAD_R = (0.52, 0.4, 0.36)
NECK = Vector((0.0, -1.02, HEAD_Z))
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.21, -1.86, HEAD_Z + 0.12, 0.16
ANT_BASE = (0.19, -1.64, HEAD_Z + 0.27)  # x — наружу (×сторона)
ANT_PATH = ((0.05, -0.1, 0.4), (0.1, -0.1, 0.4), (0.14, -0.06, 0.38), (0.12, 0.02, 0.22))  # шаги членика от основания
EYE_CAM = (0.0, -2.0, HEAD_Z + 0.12)  # между глаз, чуть впереди
POV_PITCH = 7.0
POV_LENS = 14.0

# Вентиль: корпус на трубке из верхнего коллектора сзади, шток наклонён к −x (маховик виден сбоку как овал)
VALVE_C = Vector((0.0, 1.22, TOP_Z))
VALVE_AX = Vector((-0.42, -0.1, 1.0)).normalized()
WHEEL_D, WHEEL_R = 0.46, 0.3  # маховик: от корпуса по оси штока, радиус обода
NIPPLE = Vector((0.33, 1.22, TOP_Z + 0.02))
# оси детали Valve: начало в корпусе вентиля, x — вдоль штока (rig.json axes.x — ось вращения маховика в clips_rig)
VALVE_FRAME = Matrix.Translation(VALVE_C) @ VALVE_AX.to_track_quat("X", "Z").to_matrix().to_4x4()  # кран-ниппель (+x): отсюда пар в гэге

# Ноги: имя, сторона (L = +x), y бедра, разнос кончика по y (веер: передние вперёд, задние назад)
LEGS = []
for _i, (_y, _sp) in enumerate(zip(FIN_Y, (-0.32, -0.14, 0.0, 0.14, 0.42)), 1):
    LEGS += [(f"L{_i}", 1, _y, _sp), (f"R{_i}", -1, _y, _sp)]
SET_A = ("L1", "R2", "L3", "R4", "L5")  # первая группа; вторая — R1, L2, R3, L4, R5 (через одну, как clips_rig)
HIP_X, HIP_Z = 0.5, 0.56
FEMUR, TIBIA = 0.5, 0.74
FOOT_X = 1.24  # кончик ноги от середины в покое
TIP_Z = 0.05
TIP_LEN = 0.22  # тёмный кончик с коготком

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# dz — подскок, pitch (+ нос вниз), roll — крен, head (+ голова вниз), look, brow (подъём), lid (прищур), shut —
# глаза зажмурены, ant — (назад°, наружу°), legs — idle / run_a / run_b / gag, spin — поворот маховика°, steam — эффект
POSES = {
    "idle": {"dz": 0.0, "pitch": 0.0, "roll": 0.0, "head": 0.0, "look": (0.0, -0.1), "brow": 0.0, "lid": 0.28,
             "shut": False, "ant": (0.0, 0.0), "legs": "idle", "spin": 0.0, "steam": False},
    "run_a": {"dz": -0.03, "pitch": 4.0, "roll": 2.0, "head": 6.0, "look": (0.0, 0.0), "brow": -0.02, "lid": 0.0,
              "shut": False, "ant": (32.0, 8.0), "legs": "run_a", "spin": 0.0, "steam": False},
    "run_b": {"dz": 0.07, "pitch": 1.0, "roll": -2.0, "head": 2.0, "look": (0.0, 0.0), "brow": 0.0, "lid": 0.0,
              "shut": False, "ant": (22.0, 4.0), "legs": "run_b", "spin": 0.0, "steam": False},
    # гэг «стравить воздух»: зад на цыпочках, маховик провёрнут, пар (эффект), голова запрокинута, глаза зажмурены
    "gag": {"dz": 0.1, "pitch": 7.0, "roll": 0.0, "head": -16.0, "look": (0.0, 0.0), "brow": 0.07, "lid": 0.0,
            "shut": True, "ant": (14.0, 34.0), "legs": "gag", "spin": 55.0, "steam": True},
}
POSES["pov"] = POSES["run_a"]


# ── Деталь-объект ─────────────────────────────────────────────────────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform):
    a = _Part(f"{ID}_{name}", ring_z0=CENTER.z)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _ik(root, target, l1, l2, pole):
    """Двухзвенная IK (как у Бочки-жука): средний сустав между root и target, изгиб в сторону pole."""
    root, target = Vector(root), Vector(target)
    d = target - root
    dist = min(max(d.length, abs(l1 - l2) + 0.05), (l1 + l2) * 0.985)
    dn = d.normalized()
    end = root + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = Vector(pole)
    p = (p - dn * p.dot(dn)).normalized()
    return root + dn * a + p * h, end


def _taper(a, key, p0, p1, w0, w1, bevel=S.BEVEL):
    """Сужающийся брусок от p0 (сечение w0 × w0) к p1 (w1 × w1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    m = Matrix.Translation(p0) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    a.frustum(key, (-w0 / 2, w0 / 2, -w0 / 2, w0 / 2), (-w1 / 2, w1 / 2, -w1 / 2, w1 / 2), 0.0, d.length,
              bevel=bevel, matrix=m)


def _frame(c, axis):
    """Матрица: начало в c, локальная z — вдоль axis."""
    return Matrix.Translation(Vector(c)) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4()


# ── Батарея: секции, коллекторы, пробки, корпус вентиля, носок ────────────────────────────────────────────────


def _fin(a, yc):
    """Секция ступенями D39: два ствола с рёбрами на торцах, тёмная перемычка, гребни сверху и снизу."""
    for s in (1, -1):
        x0, x1 = sorted((s * COL_X[0], s * COL_X[1]))
        a.prism("paint", S.octagon(x0, x1, yc - FIN_H, yc + FIN_H, 0.06), BASE_Z[1] - 0.04, CROWN_Z[0] + 0.04, bevel=0)
        r0, r1 = sorted((s * (COL_X[1] - 0.01), s * (COL_X[1] + 0.05)))
        a.box("paint", r0, r1, yc - 0.055, yc + 0.055, 0.8, 1.74, bevel=0.01)  # ребро на торце ствола
    a.box("paintD", -COL_X[0] - 0.01, COL_X[0] + 0.01, yc - 0.075, yc + 0.075, BASE_Z[1] - 0.02, CROWN_Z[0] + 0.02,
          bevel=0)  # перемычка (утоплена — видна тенью)
    a.prism("paint", S.octagon(-0.49, 0.49, CROWN_Z[0], CROWN_Z[1], 0.12), yc - FIN_H - 0.01, yc + FIN_H + 0.01,
            axis="y", bevel=0)
    a.prism("paint", S.octagon(-0.49, 0.49, BASE_Z[0], BASE_Z[1], 0.09), yc - FIN_H - 0.01, yc + FIN_H + 0.01,
            axis="y", bevel=0)


def _body(a):
    for yc in FIN_Y:
        _fin(a, yc)
    for z in (BOT_Z, TOP_Z):  # коллекторы сквозь все секции (видны в просветах)
        a.prism("paintD", C.ngon(0.0, z, HUB_R, 8), -BODY_Y - 0.04, BODY_Y + 0.04, axis="y", bevel=0)
    # чугунные пробки: спереди обе, сзади нижняя (сзади сверху — трубка вентиля)
    for z, y0, y1 in ((BOT_Z, -BODY_Y - 0.1, -BODY_Y + 0.02), (TOP_Z, -BODY_Y - 0.1, -BODY_Y + 0.02),
                      (BOT_Z, BODY_Y - 0.02, BODY_Y + 0.1)):
        a.prism("iron", C.ngon(0.0, z, 0.19, 6, phase=0.0), y0, y1, axis="y", bevel=0.01)
    # корпус вентиля (хром): трубка, накидная гайка, корпус, кран-ниппель (+x), гайка штока
    a.prism("metalChrome", C.ngon(0.0, TOP_Z, 0.11, 8), BODY_Y - 0.03, VALVE_C.y, axis="y", bevel=0)
    C.ball(a, "metalChrome", tuple(VALVE_C), 0.2, n=4)
    C.disc(a, "metalChrome", VALVE_C.z + 0.02, VALVE_C.y, 0.055, 0.12, NIPPLE.x, n=6, axis="x", bevel=0)
    C.disc(a, "metalChromeD", VALVE_C.z + 0.02, VALVE_C.y, 0.075, NIPPLE.x - 0.06, NIPPLE.x + 0.01, n=6,
           axis="x", bevel=0)
    C.disc(a, "metalChromeD", 0.0, 0.0, 0.12, 0.13, 0.26, n=6, axis="z", bevel=0.01, matrix=_frame(VALVE_C, VALVE_AX))
    # гнёзда ног в нижнем гребне
    for name, s, hy, _ in LEGS:
        x0, x1 = sorted((s * 0.4, s * (HIP_X + 0.02)))
        C.disc(a, "chitinD", HIP_Z, hy, 0.12, x0, x1, n=6, axis="x")
    # шея-воротник в торце первой секции
    C.disc(a, "chitinD", 0.0, HEAD_Z, 0.3, -BODY_Y - 0.2, -BODY_Y + 0.04, n=8, axis="y")
    # ржавчина и сколы краски
    for x0, x1, yc, z0, z1 in ((0.42, 0.455, 0.44, 1.05, 1.28), (-0.455, -0.42, -0.88, 1.3, 1.46)):
        a.box("rust", x0, x1, yc - 0.06, yc + 0.06, z0, z1, bevel=0)
    _sock(a, FIN_Y[1])


def _sock(a, yc):
    """Носок сушится на секции: лежит на гребне, свисает по +x, мысок смотрит назад; полоски без знаков."""
    y0, y1 = yc - 0.12, yc + 0.12
    top = CROWN_Z[1]
    a.box("sock", -0.12, 0.36, y0, y1, top - 0.01, top + 0.06, bevel=0.01)  # лежит на гребне
    a.box("sock", 0.33, 0.53, y0, y1, top - 0.16, top + 0.04, bevel=0.01)  # перегиб через край гребня
    a.box("sock", 0.5, 0.57, y0, y1, 1.38, top - 0.1, bevel=0.01)  # свисает
    for z in (1.6, 1.78):
        a.box("sockS", 0.495, 0.575, y0 - 0.005, y1 + 0.005, z, z + 0.07, bevel=0)  # полоски
    a.box("sockS", 0.5, 0.59, y0 - 0.02, y1 + 0.03, 1.2, 1.42, bevel=0.01)  # пятка
    a.box("sock", 0.5, 0.59, y1, y1 + 0.24, 1.2, 1.4, bevel=0.01)  # стопа назад
    a.box("sockS", 0.5, 0.59, y1 + 0.22, y1 + 0.34, 1.21, 1.39, bevel=0.01)  # мысок
    a.box("sockS", -0.16, -0.08, y0 - 0.005, y1 + 0.005, top - 0.02, top + 0.075, bevel=0)  # резинка


# ── Вентиль: шток и маховик (часть Valve) ─────────────────────────────────────────────────────────────────────


def _valve(a):
    """Шток и маховик в осях детали Valve: начало — VALVE_C, ось x — ось штока VALVE_AX (клипы крутят по оси x)."""
    m = Matrix.Rotation(math.pi / 2, 4, "Y")  # z построения → x детали
    C.disc(a, "metalChrome", 0.0, 0.0, 0.05, 0.2, WHEEL_D + 0.04, n=6, axis="z", bevel=0, matrix=m)  # шток
    mw = m @ Matrix.Translation((0.0, 0.0, WHEEL_D))
    C.disc(a, "metalChromeD", 0.0, 0.0, 0.1, -0.05, 0.07, n=8, axis="z", bevel=0.01, matrix=mw)  # ступица
    n = 8
    ap = WHEEL_R * math.cos(math.pi / n)
    seg = 2 * WHEEL_R * math.sin(math.pi / n) + 0.04
    for k in range(n):
        mk = mw @ Matrix.Rotation(2 * math.pi * k / n, 4, "Z")
        a.box("metalChrome", ap - 0.05, ap + 0.05, -seg / 2, seg / 2, -0.04, 0.04, bevel=0.01, matrix=mk)  # обод
        if k % 2 == 0:
            a.box("metalChromeL", ap - 0.02, ap + 0.02, -seg / 2 + 0.03, seg / 2 - 0.03, 0.035, 0.05, bevel=0,
                  matrix=mk)  # блик обода
            a.box("metalChrome", 0.08, ap - 0.03, -0.035, 0.035, -0.03, 0.03, bevel=0, matrix=mk)  # спица
        else:
            a.box("metalChromeL", ap + 0.03, ap + 0.11, -0.05, 0.05, -0.045, 0.045, bevel=0.01, matrix=mk)  # ручка


# ── Голова и морда ────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    rx, ry, rz = HEAD_R
    C.blob(a, "chitin", (0.0, HEAD_Y, HEAD_Z), rx, ry, rz, n=5)
    # щиток сороконожки ступенями сверху
    a.box("chitinD", -0.42, 0.42, -1.72, -1.12, HEAD_Z + 0.25, HEAD_Z + 0.34, bevel=0.01)
    a.box("chitin", -0.3, 0.3, -1.66, -1.18, HEAD_Z + 0.32, HEAD_Z + 0.4, bevel=0.01)
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "socket", x, EYE_Z, EYE_R + 0.045, EYE_Y - 0.01, -1.62, n=8, axis="y")  # «очки»-гнездо
        if p["shut"]:
            C.closed_eye(a, (x, EYE_Y - 0.02, EYE_Z - 0.01), EYE_R * 1.6, key="white", happy=True)
        else:
            C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.05, lid=p["lid"],
                        lid_key="chitin")
        x0, x1 = sorted((s * 0.3, s * 0.4))
        a.box("cheek", x0, x1, -1.79, -1.74, HEAD_Z - 0.08, HEAD_Z - 0.02, bevel=0)  # румянец
        bx, by, bz = s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]
        C.disc(a, "chitinD", bx, by, 0.08, bz - 0.06, bz + 0.03, n=8)  # гнездо усика
    # брови домиком (внутренние концы выше)
    lift = p["brow"]
    for s in (1, -1):
        z = EYE_Z + EYE_R + 0.09 + lift
        C.bar(a, "brow", (s * 0.36, -1.84, z), (s * 0.08, -1.84, z + 0.05 + lift * 0.6), 0.22, 0.06)
    # довольная улыбка: три бруска дугой; в гэге — рот «о»
    zm = HEAD_Z - 0.15
    if p["shut"]:
        a.box("dark", -0.08, 0.08, -1.82, -1.76, zm - 0.06, zm + 0.04, bevel=0)
    else:
        a.box("dark", -0.09, 0.09, -1.82, -1.76, zm - 0.025, zm + 0.02, bevel=0)
        for s in (1, -1):
            C.bar(a, "dark", (s * 0.08, -1.79, zm - 0.002), (s * 0.18, -1.77, zm + 0.05), 0.05, 0.045, bevel=0)
    # жвалы-крючки: из-под щёк вперёд и внутрь, тупые, тёмные (не «зубы» под улыбкой)
    for s in (1, -1):
        b0 = (s * 0.36, -1.5, HEAD_Z - 0.24)
        b1 = (s * 0.38, -1.8, HEAD_Z - 0.3)
        b2 = (s * 0.22, -1.88, HEAD_Z - 0.36)
        C.bar(a, "chitinD", b0, b1, 0.11, 0.1)
        C.bar(a, "chitinD", b1, b2, 0.09, 0.09)
        C.ball(a, "tipD", b2, 0.055, n=2)


def _antenna(a, s):
    """Усик: членики полосками (оранжевый / тёмный), на конце — янтарный шарик."""
    pts = [Vector((s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]))]
    for dx, dy, dz in ANT_PATH:
        pts.append(pts[-1] + Vector((s * dx, dy, dz)))
    fine = []  # каждый шаг — на два членика
    for i in range(len(pts) - 1):
        fine += [pts[i], pts[i].lerp(pts[i + 1], 0.5)]
    fine.append(pts[-1])
    r = [0.065 - 0.003 * i for i in range(len(fine) - 1)]
    C.tube(a, ["chitin", "chitinD"], [tuple(q) for q in fine], r, n=6, joints=False)
    C.ball(a, "amber", tuple(pts[-1]), 0.07, n=2)


# ── Эффекты гэга (в модель не входят) ─────────────────────────────────────────────────────────────────────────


def _steam(a):
    """Клуб пара из крана-ниппеля вверх-наружу и дуги вращения маховика."""
    puffs = ((0.46, 1.24, 2.12, 0.1), (0.58, 1.28, 2.36, 0.15), (0.66, 1.32, 2.66, 0.2), (0.6, 1.36, 3.0, 0.17),
             (0.82, 1.3, 2.88, 0.12))
    for x, y, z, r in puffs:
        C.ball(a, "steam", (x, y, z), r, n=3)
    wc = VALVE_C + VALVE_AX * WHEEL_D
    mw = _frame(wc, VALVE_AX)
    for k in (0.5, 2.5, 4.5):  # три дуги «вжух» снаружи обода
        mk = mw @ Matrix.Rotation(2 * math.pi * k / 8, 4, "Z")
        a.box("fx", WHEEL_R + 0.12, WHEEL_R + 0.16, -0.14, 0.14, -0.02, 0.02, bevel=0, matrix=mk)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _femur(a, hip, knee):
    C.bar(a, "chitin", tuple(hip), tuple(knee), 0.16, 0.16)


def _tibia(a, s, knee, ankle, tip):
    """Колено-шар, голень сужается вниз, тёмный кончик и тупой янтарный коготок наружу."""
    C.ball(a, "chitinD", tuple(knee), 0.12, n=1)
    ankle, tip = Vector(ankle), Vector(tip)
    d = (tip - ankle).normalized()
    _taper(a, "chitin", knee, ankle, 0.15, 0.11)
    _taper(a, "tipD", ankle - d * 0.03, tip, 0.13, 0.08, bevel=0.008)
    a.box("tipD", tip.x - 0.08, tip.x + 0.08, tip.y - 0.07, tip.y + 0.07, tip.z - 0.045, tip.z + 0.04, bevel=0.01)
    C.bar(a, "amber", (tip.x + s * 0.05, tip.y, tip.z - 0.005), (tip.x + s * 0.16, tip.y, tip.z - 0.02), 0.06, 0.05,
          bevel=0)


def _tip_target(name, s, hy, spread, pose):
    """Кончик ноги: в покое — сбоку; run_a — группа A ставит ноги вперёд, B толкается сзади (оторвана);
    run_b — группа A опора, B в переносе (кончик поднят); gag — задние на цыпочках, передние шире."""
    x, y, z = s * FOOT_X, hy + spread, TIP_Z
    a_set = name in SET_A
    num = int(name[1:])
    if pose == "run_a":
        if a_set:
            y -= 0.22
        else:
            y, z, x = y + 0.18, TIP_Z + 0.1, x - s * 0.05
    elif pose == "run_b":
        if a_set:
            x -= s * 0.04
        else:
            y, z, x = y - 0.05, 0.3, s * (FOOT_X + 0.03)
    elif pose == "gag":
        if num >= 4:
            x = s * (FOOT_X - 0.2)
        elif num <= 2:
            x, y = s * (FOOT_X + 0.06), y - 0.06
    return Vector((x, y, z))


def _leg_pole(s, spread):
    """Куда гнётся колено: вверх-наружу и чуть вслед за кончиком."""
    return (s * 0.5, spread * 0.9, 1.0)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали). Valve —
# роль wheel: ось x детали = ось штока VALVE_AX (rig.json axes.x — по ней clips_rig крутит маховик), «hinge» "x" —
# та же ось отдельным полем (оси Roblox) для жеста. Усики — по имени Antenna* (clips_rig: качаются с запаздыванием).
# Ноги Femur/Tibia build.py находит сам по именам. Steam — гэг-эффект, в позе idle его нет, в модель не идёт.
PROD_SPEC = {
    "eye_part": "Head",
    "hinge": {"Valve": "x"},
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.CENTER)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.NECK)), "neck"),  # шея-воротник в торце секции
        "AntennaL": ("Head", "sway", ("local", lambda m: tuple(m.ANT_BASE)), None),
        "AntennaR": ("Head", "sway", ("local", lambda m: (-m.ANT_BASE[0], *m.ANT_BASE[1:])), None),
        "Valve": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # маховик на штоке (гэг)
    },
}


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
    col = _collection()
    g = Matrix.Scale(K, 4)
    mb = Matrix.Translation((0.0, 0.0, p["dz"])) @ C.tilt(CENTER, "X", p["pitch"]) @ C.tilt(CENTER, "Y", p["roll"])
    mh = mb @ C.tilt(NECK, "X", p["head"])
    arts, joints = [], []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    spin = Matrix.Rotation(math.radians(p["spin"]), 4, "X")
    add("Valve", g @ mb @ VALVE_FRAME @ spin, _valve)
    add("Head", g @ mh, _head, p)
    back, out = p["ant"]
    for side, s in (("L", 1), ("R", -1)):
        b = Vector((s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]))
        add("Antenna" + side, g @ mh @ C.tilt(b, "X", -back) @ C.tilt(b, "Y", s * out), _antenna, s)

    # ноги — в мировых координатах: бедро едет с телом, кончики стоят на земле
    for name, s, hy, spread_y in LEGS:
        hip = mb @ Vector((s * HIP_X, hy, HIP_Z))
        knee, tip = _ik(hip, _tip_target(name, s, hy, spread_y, p["legs"]), FEMUR, TIBIA, _leg_pole(s, spread_y))
        ankle = tip + (knee - tip).normalized() * TIP_LEN
        add("Femur" + name, g, _femur, hip, knee)
        add("Tibia" + name, g, _tibia, s, knee, ankle, tip)
        joints += [("Hip" + name, tuple(g @ hip)), ("Knee" + name, tuple(g @ knee)),
                   ("Ankle" + name, tuple(g @ ankle)), ("Foot" + name, tuple(g @ tip))]

    model_parts = len(arts)
    if p["steam"]:
        add("Steam", g @ mb, _steam)  # гэг-эффект, не часть модели

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Steam"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}
