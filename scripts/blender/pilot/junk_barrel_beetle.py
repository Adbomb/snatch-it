"""Концепт Э3, зона 1 «Свалка», пачка 4 (D78, D90): «Бочка-жук» (JunkBarrelBeetle, Rare) — шестиногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1): «Бочка-жук (6 ног)». Тело — старая деревянная бочка на боку
(клёпки-доски с щелями, железные обручи, днища с досками): верхняя половина бочки разрезана по шву на две створки —
это надкрылья жука (шов сверху — как у настоящего жука). Спереди из днища выглядывает синяя хитиновая голова ярусами
D39: большие глаза с белком, брови, усики-веера (пластинчатые булавы, как у майского жука), короткие тупые жвалы
на нижней губе-челюсти. Шесть синих ног (Femur + Tibia), бег «тройками».
Гэг «попытка взлёта» (такт тишины, поза gag): створки-бочки распахиваются вверх и в стороны (бочка «раскололась»),
из тёмного нутра выскакивают крошечные крылышки и жужжат (эффект Wings — в модель не входит, в игре — частицы и
жужжание), жук встаёт на цыпочки, задирает нос, усики торчком веером, глаза вверх, рот «о-о» — и не взлетает.

Части — отдельные объекты (будущие Motor6D): Body, Head, Jaw, Brow, ElytraL, ElytraR, AntennaL, AntennaR + 6 × (Femur
+ Tibia) = 20. Колени — двухзвенная IK (как у Банки-краба): колено вверх-наружу, кончик ноги на земле.
1 единица = 1 стад, стоит на z = 0, смотрит в −y; рост в покое ≈ 2.6 (с усиками), бочка ≈ 2.2 × 1.9.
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

# Фаски в концепте — только на крупных деталях (как у Утюга-носорога): в модели фасок нет совсем
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkBarrelBeetle"
NAME_RU = "Бочка-жук"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — жук, у которого тело — старая деревянная бочка на боку. Верхняя половина бочки разрезана "
    "по шву на две створки — надкрылья (шов сверху, как у жука); спереди из днища выглядывает синяя хитиновая голова, "
    "шесть синих ног. Читается с одного взгляда: бочка с обручами на шести ногах, с усиками и жвалами.",
    "Силуэт: сбоку — пузатая бочка ступенями D39 (середина шире концов, ступени закрыты обручами), высоко на шести "
    "ногах веером (передние вперёд, задние назад), спереди ниже оси — голова, над ней торчат усики-веера. Спереди — "
    "круг бочки с днищем, перед ним голова с глазами, по бокам колени ног выше живота. Сверху — шов надкрылий.",
    "Морда и эмоция: добродушный простак — крупные круглые глаза с белком и бликом в гнёздах, брови с поднятыми "
    "внутренними концами, румянец, нижняя губа-челюсть приоткрыта (розовый язык), жвалы короткие и тупые, загнуты "
    "внутрь (не клешни и не лезвия). Усики коленчатые, на концах — янтарные пластинчатые булавы веером.",
    "Ноги: 6 по шаблону D78 (Femur + Tibia, коготь в голени): бедро от гнезда на нижнем боку бочки вверх-наружу, "
    "колено над боком бочки, голень наклонно вниз-наружу к ступне-подушке с двумя тупыми янтарными коготками. Ноги ≈ 0.4 роста.",
    "Бег: «тройками» (L1-R2-L3, затем R1-L2-R3): run_a — первая тройка ставится вперёд, вторая толкается сзади; "
    "run_b — первая тройка под телом, вторая в переносе. Корпус подпрыгивает и качается, усики назад, створки чуть "
    "дребезжат (приоткрыты на 4°).",
    "Гэг (такт тишины перед раскрытием, поза gag): «попытка взлёта» — 1) створки-бочки распахиваются вверх и в "
    "стороны, 2) из тёмного нутра выскакивают крошечные крылышки и жужжат, 3) жук встаёт на цыпочки, задирает нос, "
    "усики торчком веером, глаза вверх, рот «о-о». Не взлетает (дальше в клипе — плюхается обратно). Крылышки — "
    "гэг-эффект (часть Wings), в модель не входят; в игре — частицы и жужжание.",
    "Вид глазами (pov = run_a): камера EyeCam между глаз перед мордой; тело и жвалы в кадр не попадают (D79) — "
    "впереди только пол. POV_PITCH 7°, POV_LENS 14 мм (как у Утюга-носорога).",
    "Модерация и оригинальность: бочка — без крана, надписей, клейм и знаков (не пивная и не «опасная»: ни "
    "черепа, ни огня); людей, черепов, оружия, логотипов нет; жвалы тупые; рот без зубов. Не похож на известных "
    "персонажей: бочка из клёпок с обручами-ступенями, синий жук с усиками-веерами.",
    "Частей (суставов) в будущей модели — 20: Body (бочка: нижние клёпки, днища, обручи снизу, гнёзда ног, нутро) ← "
    "Root; Head ← Body (шея NECK); Jaw ← Head (JAW_HINGE); Brow ← Head; AntennaL/R ← Head (ANT_BASE); ElytraL/R ← "
    "Body (шарнир EL_HINGE спереди сверху + поворот по шву SEAM); FemurL1…R3 ← Body, TibiaL1…R3 ← Femur. "
    "Wings — эффект, не часть.",
]
PALETTE = {
    "wood": "D9913F",  # клёпки бочки (кольца D39)
    "lid": "B9722E",  # днища (кольца D39)
    "plank": "8A4F22",  # швы досок на днище
    "inside": "3A2217",  # тёмное нутро бочки
    "iron": "4C5566",  # обручи
    "ironL": "9AA5B8",  # заклёпки обручей
    "chitin": "4C62D8",  # хитин: голова, ноги, усики (кольца D39)
    "chitinD": "2E3A94",  # колени, гнёзда, жвалы, нижняя губа, подушки ступней
    "club": "F2B33D",  # булавы усиков, коготки
    "brow": "1F2766",  # брови
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки
    "glint": "FFFFFF",  # блики
    "mouth": "5A2433",  # рот
    "tongue": "FF8FA3",  # язык
    "cheek": "FF9CB0",  # румянец
    "wing": "E4F1FF",  # крылышки (гэг-эффект)
    "wingG": "F7FBFF",  # «размытие» крылышек (гэг-эффект)
    "vein": "9DB4D8",  # жилка крылышка (гэг-эффект)
}
RINGS = {"wood", "lid", "chitin"}  # кольца D39 — на бочке, днищах и хитине

# ── Размеры (1 = 1 стад) ──────────────────────────────────────────────────────────────────────────────────────
K = 1.0
ZC = 1.15  # ось бочки (вдоль y); v2: бочка ниже — жук, а не стол на ножках
# Бочка ступенями D39: передний, средний и задний пояс клёпок (y0, y1, радиус наружной грани); пояса заходят друг
# в друга на 0.03 (толщины перекрываются — совпадающих граней нет), ступени закрыты обручами
SEGS = ((-1.1, -0.37, 0.8), (-0.43, 0.43, 0.9), (0.37, 1.1, 0.8))
STAVE_T = 0.12  # толщина клёпки
STAVE_GAP = 0.035  # щель между клёпками (видно тёмное нутро)
# Обручи: (центр y, полуширина, внутренний и наружный радиус грани)
HOOPS = ((-0.95, 0.07, 0.75, 0.86), (-0.4, 0.08, 0.74, 0.97), (0.4, 0.08, 0.74, 0.97), (0.95, 0.07, 0.75, 0.86))
RIVET_PHI = (45, 135)  # заклёпки на обручах-ступенях (и зеркально)
LID_Y = 1.05  # днища: от ±0.99 до ±LID_Y (клёпки торчат дальше — «уторы»)
LID_R = 0.7  # апофема днища (заходит в клёпки на 0.02)
SEAM_GAP = 1.5  # ° зазора у шва створок (обручи створок и тела не касаются гранями)
EL_HINGE = Vector((0.0, -1.1, ZC + 0.9))  # створки поднимаются задом вокруг передней верхней точки
SEAM = Vector((0.0, 0.0, ZC + 0.9))  # и раскрываются вбок вокруг шва сверху
CENTER = Vector((0.0, 0.0, ZC))  # наклон и крен корпуса

# Голова (хитин ярусами D39) и морда
HEAD_Y, HEAD_Z = -1.5, ZC - 0.1
HEAD_R = (0.62, 0.44, 0.5)
NECK = Vector((0.0, -1.1, HEAD_Z))
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.27, -1.955, HEAD_Z + 0.18, 0.22
JAW_HINGE = Vector((0.0, -1.66, HEAD_Z - 0.32))
ANT_BASE = (0.18, -1.4, HEAD_Z + 0.49)  # x — наружу (×сторона)
ANT_ELBOW = (0.1, -0.15, 0.62)  # от основания
ANT_TIP = (0.3, -0.35, 0.28)  # от локтя
EYE_CAM = (0.0, -2.08, HEAD_Z + 0.2)  # между глаз, чуть впереди белков
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги: имя, сторона (L = +x), y бедра, разнос кончика по y (веер: передние вперёд, задние назад)
LEGS = [("L1", 1, -0.72, -0.42), ("L2", 1, 0.0, 0.0), ("L3", 1, 0.72, 0.4),
        ("R1", -1, -0.72, -0.42), ("R2", -1, 0.0, 0.0), ("R3", -1, 0.72, 0.4)]
SET_A = ("L1", "R2", "L3")  # первая тройка; вторая — R1, L2, R3
HIP_Z = ZC - 0.42
HIP_X = {"1": 0.7, "2": 0.8, "3": 0.7}  # поверхность клёпок на высоте бедра
FEMUR, TIBIA = 0.62, 1.02  # v2: бедро короче — колено над боком, голень наклонно наружу
FOOT_X = 1.48  # кончик ноги от середины в покое
TIP_Z = 0.05
TIP_LEN = 0.26  # лапка (тёмная): манжета, ступня-подушка, коготки

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# dz — подскок, pitch (+ нос вниз), roll — крен, head (+ голова вниз), jaw (° вниз), look, brow (подъём),
# lid (прищур), elytra — (подъём зада°, раскрытие вбок°), ant — (назад°, наружу°), fan — веер булав,
# legs — idle / run_a / run_b / gag, wings — гэг-эффект
POSES = {
    "idle": {"dz": 0.0, "pitch": 0.0, "roll": 0.0, "head": 0.0, "jaw": 8.0, "look": (0.0, -0.15), "brow": 0.0,
             "lid": 0.0, "elytra": (0.0, 0.0), "ant": (0.0, 0.0), "fan": 1.0, "legs": "idle", "wings": False},
    "run_a": {"dz": -0.04, "pitch": 5.0, "roll": 2.0, "head": 4.0, "jaw": 12.0, "look": (0.0, 0.0), "brow": -0.02,
              "lid": 0.0, "elytra": (0.0, 0.0), "ant": (35.0, 10.0), "fan": 0.8, "legs": "run_a", "wings": False},
    "run_b": {"dz": 0.08, "pitch": 1.0, "roll": -2.0, "head": -2.0, "jaw": 5.0, "look": (0.0, 0.0), "brow": 0.0,
              "lid": 0.0, "elytra": (4.0, 3.0), "ant": (25.0, 4.0), "fan": 0.8, "legs": "run_b", "wings": False},
    # гэг «попытка взлёта»: створки распахнуты, крылышки (эффект), на цыпочках, нос вверх, усики торчком веером
    "gag": {"dz": 0.3, "pitch": -9.0, "roll": 0.0, "head": -10.0, "jaw": 16.0, "look": (0.0, 0.7), "brow": 0.08,
            "lid": 0.0, "elytra": (28.0, 68.0), "ant": (-12.0, 22.0), "fan": 1.9, "legs": "gag", "wings": True},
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
    a = _Part(f"{ID}_{name}", ring_z0=ZC)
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
    """Двухзвенная IK (как у Банки-краба): средний сустав между root и target, изгиб в сторону pole."""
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


# ── Бочка: клёпки, обручи, днища ──────────────────────────────────────────────────────────────────────────────


def _rot(phi):
    """Поворот вокруг оси бочки: верх (+z) уходит на угол phi° к +x."""
    return Matrix.Translation((0.0, 0.0, ZC)) @ Matrix.Rotation(math.radians(phi), 4, "Y")


def _staves(a, phis):
    """Клёпки трёх поясов (12-гранник, грани на 15° + 30°·k от верха) с щелями."""
    for y0, y1, r in SEGS:
        w = 2 * r * math.tan(math.radians(15)) - STAVE_GAP
        for phi in phis:
            a.box("wood", -w / 2, w / 2, y0, y1, r - STAVE_T, r, bevel=0, matrix=_rot(phi))


def _arc(phi0, phi1, r_in, r_out):
    """Дуга обруча (x, z) от phi0 до phi1 (вершины 12-гранника на 30°·k, концы сдвинуты на SEAM_GAP внутрь)."""
    k = 1.0 / math.cos(math.radians(15))
    angs = [phi0 + SEAM_GAP] + [float(t) for t in range(int(phi0) + 30, int(phi1), 30)] + [phi1 - SEAM_GAP]

    def pt(r, t):
        return (r * k * math.sin(math.radians(t)), ZC + r * k * math.cos(math.radians(t)))

    return [pt(r_out, t) for t in angs] + [pt(r_in, t) for t in reversed(angs)]


def _hoops(a, phi0, phi1, rivets):
    for yc, hw, r_in, r_out in HOOPS:
        a.extrude("iron", _arc(phi0, phi1, r_in, r_out), yc - hw, yc + hw, axis="y")
        if r_out > 0.9:  # заклёпки — на обручах-ступенях
            for phi in rivets:
                a.box("ironL", -0.045, 0.045, yc - 0.045, yc + 0.045, r_out - 0.02, r_out + 0.03, bevel=0,
                      matrix=_rot(phi))


def _lid(a, y0, y1):
    """Днище: 12-гранник досками (два тёмных шва), заходит в клёпки на 0.02."""
    k = 1.0 / math.cos(math.radians(15))
    a.prism("lid", C.ngon(0.0, ZC, LID_R * k, 12, phase=0.0), y0, y1, axis="y", bevel=0)
    face = y0 if y0 < 0 else y1  # наружная грань днища; швы заходят в неё (без совпадающих граней)
    for x in (-0.3, 0.0, 0.3):  # v2: три шва (четыре доски) — не «II»
        a.box("plank", x - 0.025, x + 0.025, face - 0.012, face + 0.012, ZC - 0.62, ZC + 0.62, bevel=0)


def _body(a):
    """Нижняя половина бочки (6 клёпок), обручи снизу, днища, тёмное нутро, гнёзда ног."""
    _staves(a, (105, 135, 165, 195, 225, 255))
    _hoops(a, 90.0, 270.0, (135, 225))
    k = 1.0 / math.cos(math.radians(15))
    a.prism("inside", C.ngon(0.0, ZC, 0.62 * k, 12, phase=0.0), -0.995, 0.995, axis="y", bevel=0)
    _lid(a, -LID_Y, -0.99)
    _lid(a, 0.99, LID_Y)
    for name, s, hy, _ in LEGS:
        hx = HIP_X[name[1]]
        C.disc(a, "chitinD", HIP_Z, hy, 0.14, *sorted((s * (hx - 0.16), s * (hx + 0.05))), n=8, axis="x")


def _elytron(a, s):
    """Створка-надкрылье: верхние клёпки своей стороны и дуги обручей от шва до бока."""
    phis = (15, 45, 75) if s > 0 else (-15, -45, -75)
    _staves(a, phis)
    _hoops(a, *((0.0, 90.0) if s > 0 else (-90.0, 0.0)), (s * 45,))


# ── Голова и морда ────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    rx, ry, rz = HEAD_R
    C.disc(a, "chitinD", 0.0, HEAD_Z, 0.42, -1.22, -1.0, n=8, axis="y")  # шея-воротник (заходит в днище)
    C.blob(a, "chitin", (0.0, HEAD_Y, HEAD_Z), rx, ry, rz, n=5)
    a.box("chitinD", -0.3, 0.3, -1.99, -1.78, HEAD_Z - 0.3, HEAD_Z - 0.18, bevel=0.01)  # верхняя губа ступенью
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "chitinD", x, EYE_Z, EYE_R + 0.045, -1.94, -1.62, n=8, axis="y")  # гнездо глаза
        C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.05, lid=p["lid"],
                    lid_key="chitin")
        x0, x1 = sorted((s * 0.34, s * 0.45))
        a.box("cheek", x0, x1, -1.955, -1.92, HEAD_Z - 0.04, HEAD_Z + 0.03, bevel=0)  # румянец
        bx, by, bz = s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]
        C.disc(a, "chitinD", bx, by, 0.09, bz - 0.06, bz + 0.03, n=8)  # гнездо усика


def _brow(a, lift):
    """Брови над глазами; внутренние концы выше (добродушно), в гэге — выше и круче (надежда и натуга)."""
    for s in (1, -1):
        z = EYE_Z + EYE_R + 0.1 + lift
        dz = 0.05 + lift * 0.8
        C.bar(a, "brow", (s * 0.48, -1.8, z), (s * 0.1, -1.8, z + dz), 0.32, 0.08)


def _jaw(a):
    """Нижняя губа-челюсть: пластина, рот и язык сверху, короткие тупые жвалы загнуты внутрь."""
    zt = HEAD_Z - 0.37
    a.box("chitinD", -0.3, 0.3, -2.0, -1.6, zt - 0.1, zt, bevel=0.01)
    a.box("mouth", -0.22, 0.22, -1.97, -1.7, zt - 0.005, zt + 0.018, bevel=0)
    a.box("tongue", -0.12, 0.12, -2.05, -1.86, zt - 0.01, zt + 0.04, bevel=0.01)
    for s in (1, -1):
        C.bar(a, "chitinD", (s * 0.24, -1.94, zt - 0.05), (s * 0.34, -2.14, zt - 0.05), 0.14, 0.12)
        C.bar(a, "chitinD", (s * 0.33, -2.12, zt - 0.05), (s * 0.17, -2.22, zt - 0.05), 0.12, 0.1)


def _antenna(a, s, fan):
    """Усик: шар-основание, коленчатый стебель (скап и жгутик), булава — три янтарные пластинки веером."""
    b = Vector((s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]))
    e = b + Vector((s * ANT_ELBOW[0], ANT_ELBOW[1], ANT_ELBOW[2]))
    q = e + Vector((s * ANT_TIP[0], ANT_TIP[1], ANT_TIP[2]))
    C.bar(a, "chitin", tuple(b), tuple(e), 0.1, 0.1)
    C.ball(a, "chitinD", tuple(e), 0.08, n=2)
    C.bar(a, "chitin", tuple(e), tuple(q), 0.08, 0.08)
    for k in (-1, 0, 1):
        d = Vector((s * 0.09, -0.2, 0.05 + k * 0.1 * fan))
        C.bar(a, "club", tuple(q - d * 0.15), tuple(q + d), 0.14, 0.045)


def _wings(a):
    """Гэг-эффект: крошечные крылышки из нутра бочки вверх-назад и «размытие» взмаха (в игре — частицы)."""
    for s in (1, -1):
        b = (s * 0.25, -0.2, ZC + 0.5)
        C.bar(a, "wing", b, (s * 0.65, 0.35, ZC + 1.35), 0.34, 0.03)
        C.bar(a, "vein", b, (s * 0.6, 0.3, ZC + 1.28), 0.05, 0.05)
        C.bar(a, "wingG", b, (s * 0.95, 0.3, ZC + 0.95), 0.28, 0.02)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _femur(a, hip, knee):
    C.bar(a, "chitin", tuple(hip), tuple(knee), 0.2, 0.2)


def _tibia(a, s, knee, ankle, tip):
    """Колено-шар, голень сужается вниз, тёмная лапка: манжета, ступня-подушка, два тупых коготка наружу."""
    C.ball(a, "chitinD", tuple(knee), 0.14, n=2)
    ankle, tip = Vector(ankle), Vector(tip)
    d = (tip - ankle).normalized()
    _taper(a, "chitin", knee, ankle, 0.19, 0.14)
    _taper(a, "chitinD", ankle - d * 0.03, ankle + d * 0.08, 0.19, 0.18, bevel=0.008)
    _taper(a, "chitinD", ankle + d * 0.07, tip, 0.14, 0.13, bevel=0.008)
    a.box("chitinD", tip.x - 0.11, tip.x + 0.11, tip.y - 0.1, tip.y + 0.1, tip.z - 0.045, tip.z + 0.06, bevel=0.01)
    for dy in (-0.055, 0.055):
        C.bar(a, "club", (tip.x + s * 0.08, tip.y + dy, tip.z), (tip.x + s * 0.2, tip.y + dy * 1.4, tip.z - 0.01),
              0.05, 0.05, bevel=0)


def _tip_target(name, s, hy, spread, pose):
    """Кончик ноги: в покое — сбоку; run_a — тройка A ставит ноги вперёд, B толкается сзади (оторвана);
    run_b — тройка A опора, B в переносе (кончик поднят); gag — на цыпочках, ноги ближе к телу."""
    x, y, z = s * FOOT_X, hy + spread, TIP_Z
    a_set = name in SET_A
    if pose == "run_a":
        if a_set:
            y -= 0.25
        else:
            y, z, x = y + 0.2, TIP_Z + 0.12, x - s * 0.06
    elif pose == "run_b":
        if a_set:
            x -= s * 0.05
        else:
            y, z, x = y - 0.05, 0.35, s * (FOOT_X + 0.04)
    elif pose == "gag":
        x = s * (FOOT_X - 0.18)
    return Vector((x, y, z))


def _leg_pole(s, spread):
    """Куда гнётся колено: вверх-наружу и чуть вслед за кончиком."""
    return (s * 0.5, spread * 0.9, 1.0)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали). Створки —
# роль wing: взмах вокруг шва (ось y, hinge) в передней верхней точке EL_HINGE; поворот гэга (подъём зада + раскрытие
# вбок) — тоже вокруг оси через EL_HINGE (она лежит на шве), поэтому одна точка вращения годится и клипам, и жесту.
# Усики — по имени Antenna* (clips_rig: качаются с запаздыванием). Брови — «in» (ось утоплена в голову).
# Ноги Femur/Tibia build.py находит сам по именам. Wings — гэг-эффект, в позе idle его нет, в модель не идёт.
PROD_SPEC = {
    "eye_part": "Head",
    "wing_run": 0.25,  # створки на бегу лишь дребезжат (~4°, концепт), не «сундук-мимик» (D91)
    "hinge": {"ElytraL": (0.0, 1.0, 0.0), "ElytraR": (0.0, 1.0, 0.0)},
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.CENTER)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.NECK)), "neck"),  # шея-воротник в днище
        "Jaw": ("Head", "jaw", ("local", lambda m: tuple(m.JAW_HINGE)), None),  # нижняя губа с жвалами
        "Brow": ("Head", "brow", ("in", 0.25, ("bbox", 0.5, 0.5, 0.5)), None),
        "AntennaL": ("Head", "sway", ("local", lambda m: tuple(m.ANT_BASE)), None),
        "AntennaR": ("Head", "sway", ("local", lambda m: (-m.ANT_BASE[0], *m.ANT_BASE[1:])), None),
        "ElytraL": ("Body", "wing", ("local", lambda m: tuple(m.EL_HINGE)), None),  # створка-надкрылье
        "ElytraR": ("Body", "wing", ("local", lambda m: tuple(m.EL_HINGE)), None),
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
    lift, spread = p["elytra"]
    for side, s in (("L", 1), ("R", -1)):
        add("Elytra" + side, g @ mb @ C.tilt(EL_HINGE, "X", lift) @ C.tilt(SEAM, "Y", -s * spread), _elytron, s)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Brow", g @ mh, _brow, p["brow"])
    back, out = p["ant"]
    for side, s in (("L", 1), ("R", -1)):
        b = Vector((s * ANT_BASE[0], ANT_BASE[1], ANT_BASE[2]))
        add("Antenna" + side, g @ mh @ C.tilt(b, "X", -back) @ C.tilt(b, "Y", s * out), _antenna, s, p["fan"])

    # ноги — в мировых координатах: бедро едет с телом, кончики стоят на земле
    for name, s, hy, spread_y in LEGS:
        hip = mb @ Vector((s * HIP_X[name[1]], hy, HIP_Z))
        knee, tip = _ik(hip, _tip_target(name, s, hy, spread_y, p["legs"]), FEMUR, TIBIA, _leg_pole(s, spread_y))
        ankle = tip + (knee - tip).normalized() * TIP_LEN
        add("Femur" + name, g, _femur, hip, knee)
        add("Tibia" + name, g, _tibia, s, knee, ankle, tip)
        joints += [("Hip" + name, tuple(g @ hip)), ("Knee" + name, tuple(g @ knee)),
                   ("Ankle" + name, tuple(g @ ankle)), ("Foot" + name, tuple(g @ tip))]

    model_parts = len(arts)
    if p["wings"]:
        add("Wings", g @ mb, _wings)  # гэг-эффект, не часть модели

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Wings"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}
