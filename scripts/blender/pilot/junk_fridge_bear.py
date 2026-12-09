"""Концепт Э3, зона 1 «Свалка», пачка 3 (D78): «Холодильник-медведь» (JunkFridgeBear, Rare) — медведь на четырёх лапах.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (v5, D98 — владелец: «не человек в костюме»): бурый медведь стоит на четырёх лапах, туловище — старый
мятный ретро-холодильник, положенный на спину: дверца в магнитиках (яблоко, рыбка, кружок, записка без текста) — спина
медведя, верх холодильника — к голове, решётка конденсатора — на брюхе. Спереди из мехового воротника — медвежья
голова (круглые уши, светлая морда, нос, открытая улыбка), над плечами — меховой загривок, сзади — мех «штанами»
на ляжках и хвостик.
Гэг «ночной перекус» (такт тишины, поза gag): дверца-спина откидывается вбок на петлях (108°), внутри горит лампочка,
на полках рыба на тарелке, варенье, молоко, сыр; медведь оглядывается через плечо на свой холодильник ртом «о».

Ноги (D98) — четыре медвежьи ноги-колонны, не общий шаблон: плечо и ляжка толстые у тела и ступенями сужаются,
передний локоть назад, заднее колено вперёд, лапы косолапо внутрь носком наружу; передние — круглые лапы, задние —
длинные стопы (медведь ступает всей подошвой); у всех по пять светлых когтей. Шарниров-дисков нет.
Части — отдельные объекты (будущие Motor6D): Body, Door, Head, Brow, EarL, EarR + ноги 4 × 3 = 18.
Door ← Body (петли вдоль правого бока), Head ← Body (NECK_B), Brow/EarL/EarR ← Head.
Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, mathutils), scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py) и
scripts/blender/pilot/d39_limbs.py (лапы D98).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bpy  # noqa: E402
import ck as C  # noqa: E402
import d39_limbs as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: Art, octagon

# Фаски в концепте — только на крупных деталях (как у Тостера-бульдога): в модели фасок нет совсем (рельеф — в
# запечённых нормалях), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkFridgeBear"
NAME_RU = "Холодильник-медведь"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея (v5, D98): «зверь + хлам» — бурый медведь на четырёх лапах, у которого туловище — мятный ретро-холодильник, "
    "положенный на спину: дверца в магнитиках — спина, верх холодильника — к голове. Читается с одного взгляда: "
    "медведь, а на нём вместо спины — холодильник. Не «человек в костюме»: стойка зверя, вес на четырёх лапах.",
    "Силуэт: сбоку — длинный низкий корпус на четырёх толстых лапах, голова ниже линии спины, впереди загривок; "
    "спереди — широкая голова в меховом воротнике между передними лапами-колоннами; сзади — мех «штанами», хвостик.",
    "Морда и эмоция: довольный увалень — голова набок, крупные глаза с бликом, брови домиком, светлая морда-выступ с "
    "носом, открытая улыбка с языком, румянец. Зубов нет.",
    "Ноги (D98): толстые колонны, плечо и ляжка шире у тела и сужаются ступенями, плечо выпирает вперёд, ляжка — "
    "назад; передний локоть назад, заднее колено вперёд, косолапость — носки наружу на 14°. Передние лапы круглые, "
    "задние — длинная стопа (медведь стопоход); у всех пять светлых когтей. Образец (видео владельца) — только "
    "анатомия ног: мамонт и лев.",
    "Бег: медвежья рысь по диагоналям. run_a — контакт: FR + BL вперёд, FL + BR толкаются, корпус ниже, голова "
    "вниз, дверца-спина подпрыгивает; run_b — перенос: опорные под телом, маховые поджаты, корпус выше.",
    "Гэг (такт тишины, поза gag): дверца-спина распахнута вбок (108°), внутри горит лампочка, полки с рыбой, "
    "вареньем, молоком и сыром; медведь оглядывается через плечо (поворот головы 55°) ртом «о». Гул и иней — "
    "эффекты игры.",
    "Частей (суставов) в будущей модели: Body, Door, Head, Brow, EarL, EarR + ноги 4 × 3 = 18 (предел 10–25).",
    "Модерация и оригинальность: людей, черепов, оружия, текста и логотипов нет; записка без текста; на известных "
    "мультяшных медведей не похож (холодильник вместо спины, мятная эмаль).",
]
PALETTE = {
    "enamel": "8FD3C1",  # мятная эмаль холодильника — корпус и дверца (кольца D39)
    "metal": "C9D1DC",  # хром: цоколь, ручка дверцы, крышка банки (ключ metal* — металлический отлив в концепте)
    "grille": "3A4048",  # прорези цоколя, решётка конденсатора сзади
    "liner": "F4F7F6",  # белые стенки внутри, внутренняя сторона дверцы
    "shelf": "D6ECF2",  # полки, полочка на дверце
    "drawer": "A9D8E6",  # ящик для овощей
    "neonLamp": "FFF1B0",  # лампочка внутри (светится)
    "fish": "8FB3D9",  # рыба на полке
    "plate": "FFFDF4",  # тарелка под рыбой
    "jam": "C8324A",  # банка варенья
    "milk": "FFFFFF",  # пакет молока
    "cheese": "F7C948",  # клин сыра
    "fur": "8B5A33",  # бурый мех — голова, воротник, руки, ноги (кольца D39)
    "furD": "6B4226",  # колени, локти, лодыжки
    "brow": "4A2C1A",  # брови
    "muzzle": "F1D3A8",  # морда-выступ
    "earIn": "E9B48C",  # внутренняя сторона уха
    "nose": "231816",  # нос
    "mouth": "5A2430",  # улыбка, рот «о»
    "claw": "FFF1DC",  # когти
    "tongue": "FF8FA8",  # язык в открытой улыбке
    "pad": "3B2A22",  # подушечки лап
    "magRed": "E8453C",  # магнит-яблоко
    "leaf": "5CB85C",  # листик яблока
    "note": "FFF07A",  # записка без текста
    "magBlue": "3D7BD9",  # кружок на записке, магнит-рыбка
    "magOrange": "FF8A3D",  # оранжевый кружок
    "white": "FFFDF4",
    "dark": "231816",
    "glint": "FFFFFF",
    "cheek": "FF9C9C",
}
RINGS = {"enamel", "fur"}

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.08  # v5: лёжа ниже — масштаб +8 %, рост ≥ 2.5
# круг 2 (содержимое): спереди «человек в костюме холодильника» — корпус шире (0.78 → 0.84), руки короче и вперёд,
# ноги шире и носками наружу, голова крупнее и вперёд, морда длиннее, цоколь тёмный (светлая полоса читалась шортами)
# D89 (дизайнер): корпус ещё на 5 % шире (0.84 → 0.88), ноги на 10 % короче, голова и морда на 0.1 вперёд,
# решётка сзади — 2 толстые трубки
FW = 0.7  # полуширина корпуса-холодильника (v5: лежит на спине — уже, чтобы медведь не был квадратным)
FY0, FY1 = -0.5, 0.5  # перёд и зад корпуса (без дверцы)
ZS0, ZS1 = 1.08, 2.9  # низ и верх корпуса (в лежачем медведе — от крупа к голове)
# профиль корпуса (x, z): скруглённый ретро-верх, низ с малой фаской; выпуклый — для prism/frame
SHELL = [(-FW, ZS0 + 0.04), (-FW + 0.04, ZS0), (FW - 0.04, ZS0), (FW, ZS0 + 0.04), (FW, ZS1 - 0.3),
         (FW - 0.1, ZS1 - 0.12), (FW - 0.3, ZS1), (-FW + 0.3, ZS1), (-FW + 0.1, ZS1 - 0.12), (-FW, ZS1 - 0.3)]
CAVITY_Y = -0.1  # задняя стенка ниши (внутри холодильника)
RIM = 0.07  # толщина стенок корпуса у проёма
DOOR = S._inset(SHELL, 0.04)  # профиль дверцы
DOOR_Y0, DOOR_Y1 = -0.6, -0.505  # перёд и зад дверцы
DOOR_HINGE = Vector((FW - 0.04, -0.555, 0.0))  # петли слева (+x), ось z
BODY_C = Vector((0.0, 0.0, 1.5))  # точка наклона корпуса
NECK = Vector((0.0, -0.12, 2.62))  # голова кивает и поворачивается вокруг этой точки
HC = Vector((0.0, -0.26, 3.14))  # центр головы
HEAD_R = (0.68, 0.5, 0.46)  # полуоси головы (ярусы D39)
HEAD_N = 6
MUZ_C = Vector((0.0, -0.72, 2.95))  # центр морды-выступа
MUZ_R = (0.3, 0.26, 0.19)
EAR_P = (0.48, -0.2, 3.5)  # центр уха (x — по модулю)
EYE_X, EYE_Z, EYE_R = 0.29, 3.25, 0.13
EYE_CAM = (0.0, -1.22, 3.04)  # перед носом
POV_PITCH = 7.0
POV_LENS = 14.0
FACE_AT = None  # задаётся ниже, после _rig

# ── Лежачий холодильник: оси холодильника (x, y — перёд дверцы −y, z — высота) → оси медведя ─────────────────
# дверца (−y холодильника) смотрит вверх (+z), верх холодильника (+z) — к голове (−y), x зеркалится (поворот на 180°
# вокруг оси (0, 1, −1)); центр холодильника встаёт в BODY_B.
BH = 1.38  # высота середины корпуса над землёй (в рамке модели до приземления)
FC = Vector((0.0, -0.03, (ZS0 + ZS1) / 2))  # середина холодильника в его осях
LEN = ZS1 - ZS0  # длина корпуса медведя
BODY_B = Vector((0.0, 0.0, BH))
FR = (Matrix.Translation(BODY_B) @ Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
      @ Matrix.Translation(-FC))
TO_FRIDGE = FR.inverted()  # детали в осях медведя внутри части Body (мех) строятся через эту матрицу
NECK_B = Vector((0.0, -LEN / 2 - 0.05, BH + 0.25))  # шея медведя: голова кивает, поворачивается и клонится тут
HEAD_AT = Vector((0.0, -LEN / 2 - 0.38, BH + 0.42))  # куда встаёт центр головы HC (голова ниже линии спины)
HEAD_M = Matrix.Translation(HEAD_AT - HC)  # голова строится в своих прежних осях (HC) и переносится сюда
TAIL_P = Vector((0.0, LEN / 2 + 0.1, BH + 0.25))

# Ноги: имя → (x бедра, y бедра, z бедра, длина верхнего, длина нижнего, передняя?). L = +x.
LEGS = {
    "FL": (0.48, -LEN / 2 + 0.34, BH - 0.3, 0.56, 0.5, True),
    "FR": (-0.48, -LEN / 2 + 0.34, BH - 0.3, 0.56, 0.5, True),
    "BL": (0.48, LEN / 2 - 0.34, BH - 0.24, 0.6, 0.52, False),
    "BR": (-0.48, LEN / 2 - 0.34, BH - 0.24, 0.6, 0.52, False),
}
FOOT_YAW = 14.0  # косолапость — носки наружу
ANK = 0.16  # лодыжка стоящей ноги над землёй
SOLE_PTS = {True: [(-0.41, -0.16), (0.09, -0.16)], False: [(-0.53, -0.16), (0.2, -0.16)]}
TOE = {True: (-0.41, -0.1), False: (-0.53, -0.1)}

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд вниз), head (поворот°, кивок° + вниз), door (раскрытие°), brow (подъём), look, mouth
# (smile / o), ears (наклон° + вперёд); arms — (мах вперёд°, отведение наружу°, сгиб локтя°);
# legs — (y лодыжки от бедра, z лодыжки, угол ступни φ° + носок вверх).
_STAND = {"FL": (-0.12, ANK, 0.0), "FR": (-0.16, ANK, 0.0), "BL": (0.16, ANK, 0.0), "BR": (0.12, ANK, 0.0)}
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "head": (-12.0, 8.0, 9.0), "door": 0.0, "brow": 0.0, "look": (0.15, -0.2),
        "mouth": "open", "ears": 0.0, "legs": _STAND,
    },
    # контакт: диагональ FR + BL тянется вперёд, FL + BR толкаются; корпус ниже, голова вниз
    "run_a": {
        "lift": -0.06, "pitch": 4.0, "head": (0.0, 10.0, 0.0), "door": 6.0, "brow": 0.02, "look": (0.0, -0.1),
        "mouth": "open", "ears": -14.0,
        "legs": {"FR": (-0.34, ANK, 12.0), "BL": (-0.26, ANK, 8.0), "FL": (0.28, ANK + 0.05, -30.0),
                 "BR": (0.34, ANK + 0.06, -34.0)},
    },
    # перенос: FR + BL опорные под телом, FL + BR маховые поджаты; корпус выше
    "run_b": {
        "lift": 0.08, "pitch": -2.0, "head": (0.0, 0.0, 0.0), "door": 18.0, "brow": 0.03, "look": (0.0, -0.1),
        "mouth": "open", "ears": -6.0,
        "legs": {"FR": (0.02, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.18, 0.5, 25.0),
                 "BR": (0.16, 0.46, -25.0)},
    },
    # гэг «ночной перекус»: дверца-спина настежь, медведь оглядывается через плечо ртом «о»
    "gag": {
        "lift": 0.0, "pitch": 0.0, "head": (55.0, -6.0, 10.0), "door": 108.0, "brow": 0.06, "look": (0.6, 0.2),
        "mouth": "o", "ears": 8.0, "legs": _STAND,
    },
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
    a = _Part(f"{ID}_{name}", ring_z0=1.0)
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


def _ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


# ── Кинематика ────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    """Двухзвенная IK: колено между бедром и лодыжкой, изгиб к pole_y (−1 — вперёд, +1 — назад)."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = Vector((0.0, pole_y, 0.0))
    p = (p - dn * p.dot(dn)).normalized()
    return hip + dn * a + p * h, ankle


def _seg(p0, p1):
    """Рамка звена: локальная −z смотрит от p0 к p1 (в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _leg_chain(name, spec, mb):
    x, y, z, l1, l2, front = LEGS[name]
    dy, az, phi = spec
    hip = mb @ Vector((x, y, z))
    # передний локоть назад (+1), заднее колено вперёд (−1)
    knee, ankle = _ik(hip, Vector((x, y + dy, az)), l1, l2, 1.0 if front else -1.0)
    return hip, knee, ankle, phi


# ── Ноги (D98): колонны тяжёлого зверя, сужаются ступенями, без шарниров-дисков ─────────────────────────────────


def _front_upper(a, length):
    """Плечо: толстое у тела, выпирает вперёд, мех пучком снаружи."""
    L.limb(a, "fur", length, 0.31, 0.23, tiers=3, front=0.07, sx=0.92)
    a.box("furD", 0.25, 0.32, -0.16, 0.06, -0.3, -0.12, bevel=0.015)


def _front_lower(a, length):
    """Предплечье-колонна: почти не сужается, к лапе чуть шире."""
    L.limb(a, "fur", length, 0.23, 0.22, tiers=2, cap=0.7, sx=0.95)


def _front_paw(a):
    """Передняя лапа: круглая, пять пальцев-брусков, светлые когти."""
    L.paw(a, "fur", 0.44, 0.36, 0.16, toes=5, spread=5.0, claw_key="claw", claw=0.08)


def _hind_thigh(a, length):
    """Ляжка: мощная, выпирает назад, мех «штанами» пучками снаружи."""
    L.limb(a, "fur", length, 0.35, 0.24, tiers=3, back=0.09, sx=0.92)
    a.box("furD", 0.29, 0.36, -0.08, 0.14, -0.36, -0.14, bevel=0.015)
    a.box("furD", -0.36, -0.29, -0.02, 0.18, -0.3, -0.1, bevel=0.015)


def _hind_shin(a, length):
    """Голень-колонна: икра назад."""
    L.limb(a, "fur", length, 0.24, 0.21, tiers=2, back=0.04, cap=0.7, sx=0.95)


def _hind_foot(a):
    """Задняя стопа: длинная, медведь ступает всей подошвой; пять пальцев, светлые когти."""
    L.paw(a, "fur", 0.42, 0.5, 0.16, toes=5, spread=4.0, claw_key="claw", claw=0.07, heel=0.08)


# ── Корпус-холодильник и начинка ──────────────────────────────────────────────────────────────────────────────


def _fish(a, key, cx, cz, sc, y0, y1):
    """Рыбка профилем (x, z), вытянута по y: тело-веретено и хвост."""
    pts = [(-0.2, 0.0), (-0.13, 0.055), (0.03, 0.065), (0.15, 0.03), (0.22, 0.07), (0.25, 0.07), (0.25, -0.07),
           (0.22, -0.07), (0.15, -0.03), (0.03, -0.065), (-0.13, -0.055)]
    a.extrude(key, [(cx + x * sc, cz + z * sc) for x, z in pts], y0, y1, axis="y")


def _body(a):
    # цоколь: хромированная планка с двумя тёмными прорезями спереди
    # цоколь тёмный и утоплен (круг 2: светлая хромовая полоса над ногами читалась шортами)
    a.prism("grille", S.octagon(-FW + 0.12, FW - 0.12, FY0 + 0.1, FY1 - 0.1, 0.06), 0.95, ZS0 + 0.03)
    # корпус: задняя часть сплошная, спереди — стенки вокруг ниши
    a.prism("enamel", SHELL, CAVITY_Y, FY1, axis="y")
    _ring(a, "enamel", SHELL, RIM, FY0, CAVITY_Y + 0.005)
    # меховой воротник из-под крышки — голова сидит в нём без шеи
    a.prism("fur", S.octagon(-0.58, 0.58, -0.52, 0.34, 0.16), ZS1 - 0.14, ZS1 + 0.07)
    # решётка конденсатора сзади — 2 толстые горизонтальные трубки (D89: 4 тонкие читались «≡»; стоек нет — не «#»)
    for z in (1.6, 2.1):
        a.box("grille", -0.5, 0.5, FY1 - 0.01, FY1 + 0.05, z, z + 0.14, bevel=0)
    _inside(a)
    _fur(a)


def _fur(a):
    """Медвежий мех на корпусе (детали в осях медведя): загривок над плечами, мех на боках у плеч, «штаны» на
    ляжках, хвостик; пучки двух тонов ступенями D39."""
    m = TO_FRIDGE
    yf, yb = -LEN / 2, LEN / 2
    C.blob(a, "fur", (0.0, yf + 0.3, BH + 0.6), 0.46, 0.26, 0.16, n=3, matrix=m)  # загривок
    for s in (1, -1):
        C.blob(a, "fur", (s * 0.62, yf + 0.3, BH - 0.26), 0.12, 0.26, 0.3, n=3, matrix=m)  # мех у плеча
        C.blob(a, "fur", (s * 0.62, yb - 0.3, BH - 0.26), 0.13, 0.28, 0.3, n=3, matrix=m)  # «штаны»
        a.box("furD", *sorted((s * 0.66, s * 0.78)), yb - 0.5, yb - 0.32, BH - 0.52, BH - 0.38, matrix=m)  # пучок
    C.blob(a, "fur", tuple(TAIL_P + Vector((0.0, 0.08, 0.06))), 0.16, 0.14, 0.15, n=3, matrix=m)  # хвостик


def _ring(a, key, outer, inset, y0, y1, sill=0.02):
    """Рамка проёма (вместо Art.frame): по выпуклой трапеции на каждую сторону профиля outer, вытянутой по y от y0
    до y1. D90: у Art.frame передняя грань — кольцо; в низкой модели build.py (clean_low: dissolve_limit +
    triangulate) кольцо сливалось в многоугольник с дырой и затягивалось плёнкой через весь проём — ниша запекалась
    чёрной. Здесь нижние стороны (порог) начинаются на sill глубже: передняя грань — «П» без замкнутого кольца."""
    inner = S._inset(outer, inset)
    n = len(outer)
    zmin = min(z for _, z in outer)
    for i in range(n):
        j = (i + 1) % n
        quad = [outer[i], outer[j], inner[j], inner[i]]
        low = max(outer[i][1], outer[j][1]) <= zmin + inset + 1e-6  # сторона у низа профиля — порог
        a.prism(key, quad, y0 + (sill if low else 0.0), y1, axis="y")


def _inside(a):
    """Ниша холодильника: белые стенки, полки, лампочка, еда (видно, когда дверца открыта)."""
    inner = S._inset(SHELL, RIM + 0.002)
    _ring(a, "liner", inner, 0.03, FY0 + 0.02, CAVITY_Y - 0.01)
    a.prism("liner", S._inset(SHELL, RIM + 0.03), CAVITY_Y - 0.04, CAVITY_Y + 0.005, axis="y")
    sx = FW - RIM - 0.035
    y0, y1 = FY0 + 0.03, CAVITY_Y - 0.035
    for z in (1.6, 2.1):  # полки
        a.box("shelf", -sx, sx, y0, y1, z - 0.03, z, bevel=0)
    # D90: лампочка — светлая накладка на задней стенке под потолком (видна спереди, когда дверца открыта; в модели
    # уходит в карту цвета); плафон вокруг — белый ярус
    a.prism("liner", S.octagon(-0.2, 0.2, 2.34, 2.54, 0.05), CAVITY_Y - 0.065, CAVITY_Y - 0.035, axis="y", bevel=0)
    a.prism("neonLamp", S.octagon(-0.15, 0.15, 2.37, 2.51, 0.04), CAVITY_Y - 0.08, CAVITY_Y - 0.06, axis="y", bevel=0)
    # верхняя полка: рыба на тарелке (к ней тянется правая лапа в гэге) и банка варенья
    a.prism("plate", S.octagon(-0.48, -0.06, -0.36, -0.2, 0.05), 2.1, 2.125, bevel=0)
    _fish(a, "fish", -0.28, 2.2, 0.85, -0.32, -0.24)
    a.box("dark", -0.43, -0.4, -0.33, -0.325, 2.215, 2.245, bevel=0)  # глаз рыбы
    a.prism("jam", S.octagon(0.22, 0.4, -0.32, -0.16, 0.05), 2.1, 2.3, bevel=0)
    a.prism("metal", S.octagon(0.21, 0.41, -0.33, -0.15, 0.05), 2.3, 2.35, bevel=0)
    # нижняя полка: пакет молока (без надписей) и клин сыра
    a.box("milk", 0.24, 0.44, -0.34, -0.16, 1.6, 1.88, bevel=0)
    a.frustum("milk", (0.24, 0.44, -0.34, -0.16), (0.24, 0.44, -0.26, -0.24), 1.88, 1.96, bevel=0)
    a.prism("cheese", [(-0.42, -0.34), (-0.1, -0.34), (-0.42, -0.16)], 1.6, 1.72, bevel=0)
    # ящик для овощей внизу
    a.box("drawer", -sx + 0.02, sx - 0.02, y0 + 0.01, y1, 1.2, 1.46, bevel=0)
    a.box("grille", -0.18, 0.18, y0, y0 + 0.012, 1.38, 1.42, bevel=0)  # щель-ручка ящика


def _door(a):
    """Дверца-живот: мятная эмаль, ручка-защёлка справа, магнитики слева и внизу; изнутри — белая панель с полочкой."""
    a.prism("enamel", DOOR, DOOR_Y0, DOOR_Y1, axis="y")
    a.prism("liner", S._inset(DOOR, 0.06), DOOR_Y1 - 0.005, DOOR_Y1 + 0.012, axis="y", bevel=0)
    a.box("shelf", -0.46, 0.46, DOOR_Y1 + 0.01, DOOR_Y1 + 0.075, 1.44, 1.52, bevel=0)  # полочка изнутри
    # ручка-защёлка: две стойки и горизонтальная ручка (вертикальная палка у края читалась бы «I»)
    yf = DOOR_Y0
    for x in (-0.5, -0.28):
        a.box("metal", x - 0.03, x + 0.03, yf - 0.06, yf + 0.005, 1.89, 1.95, bevel=0)
    a.box("metal", -0.54, -0.24, yf - 0.1, yf - 0.05, 1.87, 1.97, bevel=0)
    # магнитики (несимметрично, кучкой слева-сверху и внизу — не «глаза и рот»)
    m0, m1 = yf - 0.035, yf + 0.005
    C.disc(a, "magRed", 0.3, 2.32, 0.085, m0, m1, n=8, axis="y", bevel=0)  # яблоко
    a.box("leaf", 0.31, 0.38, m0 - 0.005, m1, 2.39, 2.43, bevel=0)
    mn = Matrix.Translation((0.08, 0.0, 1.98)) @ _ry(8.0)
    a.box("note", -0.11, 0.11, yf - 0.012, yf + 0.004, -0.13, 0.13, bevel=0, matrix=mn)  # записка без текста
    C.disc(a, "magBlue", 0.08, 2.08, 0.035, yf - 0.04, yf - 0.008, n=8, axis="y", bevel=0)
    C.disc(a, "magOrange", 0.4, 1.66, 0.07, m0, m1, n=8, axis="y", bevel=0)
    _fish(a, "magBlue", -0.2, 1.4, 0.6, m0, m1)


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _head_front(z, x=0.0):
    """y передней грани яруса головы (как в C.blob), на высоте z."""
    rx, ry, rz = HEAD_R
    k = min(max(int((z - (HC.z - rz)) / (2 * rz / HEAD_N)), 0), HEAD_N - 1)
    zm = -rz + 2 * rz * (k + 0.5) / HEAD_N
    f = max(math.sqrt(max(1 - (zm / rz) ** 2, 0.0)), 0.42)
    return HC.y - ry * f


def _head(a, look, mouth):
    """Медвежья голова: ярусы D39, морда-выступ, нос, рот, глаза с белком, румянец."""
    C.blob(a, "fur", tuple(HC), *HEAD_R, n=HEAD_N)
    C.blob(a, "muzzle", tuple(MUZ_C), *MUZ_R, n=4)
    a.prism("nose", S.octagon(-0.12, 0.12, 3.0, 3.11, 0.04), -1.0, -0.86, axis="y")
    a.box("glint", -0.08, -0.03, -1.01, -0.995, 3.07, 3.095, bevel=0)
    yf = MUZ_C.y - MUZ_R[1] * 0.93
    if mouth == "o":
        a.prism("mouth", S.octagon(-0.055, 0.055, 2.8, 2.9, 0.025), yf - 0.025, yf + 0.03, axis="y", bevel=0)
    elif mouth == "open":  # D98: открытая улыбка — тёмный рот полумесяцем и язык
        a.prism("mouth", S.octagon(-0.16, 0.16, 2.78, 2.9, 0.06), yf - 0.03, yf + 0.03, axis="y", bevel=0)
        a.prism("tongue", S.octagon(-0.09, 0.09, 2.785, 2.84, 0.03), yf - 0.04, yf + 0.02, axis="y", bevel=0)
    else:  # улыбка полумесяцем
        pts = [(-0.13, 2.885), (-0.07, 2.845), (0.0, 2.83), (0.07, 2.845), (0.13, 2.885), (0.12, 2.9),
               (0.06, 2.87), (0.0, 2.86), (-0.06, 2.87), (-0.12, 2.9)]
        a.extrude("mouth", pts, yf - 0.025, yf + 0.03, axis="y")
    ye = _head_front(EYE_Z)
    for s in (1, -1):
        C.round_eye(a, (s * EYE_X, ye - 0.01, EYE_Z), EYE_R, look=look, pupil=0.58, depth=0.05)
        yc = _head_front(3.0)
        x0, x1 = sorted((s * 0.3, s * 0.4))
        a.box("cheek", x0, x1, yc - 0.012, yc + 0.02, 2.97, 3.02, bevel=0)


def _brow(a, b):
    """Брови: внутренние концы чуть выше — добрый увалень; b — подъём (удивление в гэге)."""
    z = EYE_Z + EYE_R + 0.07 + b
    y = _head_front(z) - 0.02
    for s in (1, -1):
        C.bar(a, "brow", (s * 0.4, y, z - 0.02 - b * 0.4), (s * 0.15, y, z + 0.03 + b * 0.3), 0.07, 0.07, bevel=0)


def _ear(a, s):
    x, y, z = s * EAR_P[0], EAR_P[1], EAR_P[2]
    C.disc(a, "fur", x, z, 0.17, y - 0.07, y + 0.07, n=8, axis="y")
    C.disc(a, "earIn", x, z - 0.01, 0.1, y - 0.09, y - 0.06, n=8, axis="y", bevel=0)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    """Матрицы позы: тело mb (оси медведя), ноги, приземление g (масштаб K), голова mh (в прежних осях головы)."""
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_B, "X", p["pitch"])
    chains = {name: _leg_chain(name, p["legs"][name], mb) for name in LEGS}
    ground = min((ankle + _rx(-phi) @ Vector((0.0, y, z))).z for name, (_, _, ankle, phi) in chains.items()
                 for y, z in SOLE_PTS[LEGS[name][5]])
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    yaw, nod, roll = p["head"]
    mh = mb @ C.tilt(NECK_B, "Z", yaw) @ C.tilt(NECK_B, "X", nod) @ C.tilt(NECK_B, "Y", roll) @ HEAD_M
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -0.8, 3.1)))


FACE_AT = _face_at()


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
    mb, chains, g, mh = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb @ FR, _body)
    add("Door", g @ mb @ FR @ C.tilt(DOOR_HINGE, "Z", p["door"]), _door)
    add("Head", g @ mh, _head, p["look"], p["mouth"])
    add("Brow", g @ mh, _brow, p["brow"])
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_P[0], EAR_P[1], EAR_P[2] - 0.12))
        add("Ear" + side, g @ mh @ C.tilt(piv, "X", p["ears"]), _ear, s)

    joints = []
    for name, (hip, knee, ankle, phi) in chains.items():
        _, _, _, l1, l2, front = LEGS[name]
        top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ _seg(hip, knee), _front_upper if front else _hind_thigh, l1)
        add(low + name, g @ _seg(knee, ankle), _front_lower if front else _hind_shin, l2)
        sz = 1 if LEGS[name][0] > 0 else -1
        fm = Matrix.Translation(ankle) @ Matrix.Rotation(math.radians(sz * FOOT_YAW), 4, "Z") @ _rx(-phi)
        add(foot + name, g @ fm, _front_paw if front else _hind_foot)
        toe = fm @ Vector((0.0, *TOE[front]))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда; формат — SPECS в build.py) ─────────────
# Дверца-живот — роль jaw с осью hinge по вертикали: в клипах (clips_rig) канал jaw приоткрывает её на петлях
# (на бегу хлопает); у роли lid ось hinge не учитывается — крышка откидывалась бы вниз.
PROD_SPEC = {
    "eye_part": "Head",
    "hinge": {"Door": tuple(FR.to_3x3() @ Vector((0.0, 0.0, 1.0)))},  # петли вдоль бока (ось z холодильника)
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_B), "spine"),
        "Door": ("Body", "jaw", ("local", lambda m: tuple(m.FR @ Vector((m.DOOR_HINGE.x, m.DOOR_HINGE.y,
                                                                         (m.ZS0 + m.ZS1) / 2)))), None),
        "Head": ("Body", "head", ("local", lambda m: m.NECK_B), "neck"),
        "Brow": ("Head", "brow", ("in", 0.12, ("bbox", 0.5, 0.5, 0.5)), None),
        "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: tuple(m.HEAD_M @ Vector((m.EAR_P[0], m.EAR_P[1],
                                                                                         m.EAR_P[2] - 0.12))))), None),
        "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: tuple(m.HEAD_M @ Vector((-m.EAR_P[0], m.EAR_P[1],
                                                                                          m.EAR_P[2] - 0.12))))),
                 None),
    },
}
