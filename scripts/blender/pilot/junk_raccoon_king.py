"""Концепт Э3, зона 1 «Свалка», пачка 5 (D78, D91, D92): «Король-енот» (JunkRaccoonKing, Legendary) — двуногое с руками.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног и рук для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Legendary зоны 1: «Король-енот в короне из консервной банки и мантии из
ковра»): толстый важный енот на задних лапах — король свалки. Корона — позолоченная консервная банка без этикетки:
рёбра жести, рваные зубцы вскрытого края (без крышки), три «самоцвета» — цветные пробки от бутылок.
Мантия — старый ковёр с узором (кайма, ромб-медальон, бахрома, заплатка), по шее — белый пушистый «коврик для ванной»
вместо горностая. На груди — цепь из хромированных «ушек» от банок с золотой пробкой-медалью. Скипетр — вантуз
с золотой ручкой и набалдашником: король держит его, как жезл, красной резиновой чашей вниз. Признак Legendary
Свалки (D93) — «два металла»: главное золото (корона, скипетр), отделка хромом (рёбра банки, цепь, кайма медали). Енота читают маска-полоса через глаза, белая морда
с чёрным носом, белые брови над маской, пушистые щёки, тёмные кисти рук и полосатый хвост кольцами.
Гэг «королевская щедрость» (такт тишины, поза gag): король задирает подбородок и прикрывает глаза от удовольствия,
правой лапой вскидывает вантуз над короной, левой широким жестом швыряет в толпу пригоршню пробок, как монеты
(Caps — эффект, в модель не входит), мантия взлетает, корона съезжает набекрень, хвост задран.

Ноги — двуногое по шаблону D78: Thigh + Shin + Foot (L = +x: существо смотрит в −y), колено вперёд (стопоходящий
енот на задних лапах); двухзвенная IK от бедра к лодыжке в плоскости y–z. Руки — ArmUpper + ArmLower (кисть в нижнем
звене), прямой кинематикой: мах вперёд, отведение, сгиб локтя. Скипетр — своя часть у правой кисти.
Части — отдельные объекты (будущие Motor6D): Body, Mantle, Head, Brow, Crown, EarL, EarR, Tail1, Tail2, ArmUpperL/R,
ArmLowerL/R, Scepter + ноги 2 × 3 = 20.
Не финальная модель: без запекания и экспорта; модель для игры строит scripts/blender/pilot_prod/build.py по
PROD_SPEC (внизу).
Договор модуля — scripts/blender/pilot/run.py.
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

# Фаски в концепте — только на крупных деталях (как у пачек 2–4): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkRaccoonKing"
NAME_RU = "Король-енот"
RARITY = "Legendary"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — толстый важный енот на задних лапах, король свалки: корона — позолоченная консервная "
    "банка, мантия — старый ковёр, скипетр — вантуз. Величественно и нелепо: всё королевское собрано из мусора, "
    "а держится он так, будто это настоящие регалии.",
    "Корона (часть Crown): банка без этикетки — золотая жесть с двумя рёбрами, рваные зубцы вскрытого края разной "
    "высоты (откинутая крышка убрана в круге 1 — сбоку читалась диском-нимбом), спереди три «самоцвета» — красная, синяя и "
    "зелёная пробки. Сидит набекрень между ушами.",
    "Мантия (часть Mantle, отдельно от корпуса — на бегу отлетает назад и не задевает ноги): ковёр бордовый с "
    "синей каймой, кремовый ромб-медальон и малые ромбы, бахрома по низу, заплатка — ковёр старый. Края загнуты "
    "вперёд — мантию видно и спереди за руками. По шее — белый пушистый «коврик для ванной» (горностай свалки).",
    "Признак Legendary Свалки (D93) — «два металла», цветом в карте: главное — золото крупно (банка-корона, ручка "
    "и набалдашник вантуза; чаша красная — вантуз читается), отделка — хром (рёбра и край банки, цепь из «ушек» "
    "банок, кайма пробки-медали, кольцо вантуза). У Epic — одна золотая или хромовая деталь (D91). Свечения, неона "
    "и ауры нет.",
    "Енот читается: чёрная маска-полоса через глаза (глаза с белком и бликом — на маске), белые брови над маской и "
    "тёмная полоска на лбу, белая острая морда с чёрным носом, пушистые белые щёки в стороны, круглые уши с белой "
    "каймой, тёмные кисти и ступни, хвост с тёмными кольцами.",
    "Эмоция: в покое — самодовольный король: веки полуопущены, улыбка, подбородок чуть вверх. В гэге — блаженно "
    "закрытые глаза-дуги, рот открыт («ха!»).",
    "Силуэт: спереди — груша-туловище, крупная голова с короной-цилиндром и ушами, справа вертикальный вантуз, за "
    "плечами — края мантии. Сбоку — острая морда вперёд, мантия наклонной плитой назад, хвост кольцами «S» за ней. "
    "Сзади — ковёр с медальоном и бахромой, над ним корона, сбоку торчит хвост.",
    "Ноги: двуногое по шаблону D78 — ThighL/R + ShinL/R + FootL/R; колено вперёд (енот стоит, как медведь), "
    "стопоходящая тёмная ступня с пальцами. Ноги ≈ 0.26 роста. Руки — ArmUpperL/R + ArmLowerL/R (кисть с "
    "пальцами в нижнем звене); Scepter — у правой кисти.",
    "Бег: вперевалку, корпус вперёд, мантия отлетает назад (25–30°), корона подпрыгивает, вантуз в правой руке "
    "наклонён вперёд; run_a — контакт, run_b — перенос (колено высоко).",
    "Гэг (такт тишины, поза gag; движутся Head, Brow, Crown, ArmUpper/Lower L и R, Scepter, Mantle, Tail1/2): "
    "«королевская щедрость» — подбородок вверх, глаза закрыты от удовольствия, вантуз вскинут над короной, левая "
    "лапа широким жестом швыряет пригоршню пробок, как монеты; мантия взлетает, корона съезжает набекрень. Пробки "
    "(Caps) — эффект, в модель не входят; в игре — звон жести.",
    "Круг 1: белый квадрат живота читался фартуком — живот светло-серый и округлый; красно-синий воротник читался наплечниками доспеха — воротник кремовый (скатанный край ковра); откинутая крышка банки сбоку была диском за головой — убрана; мантия шире, края загнуты сильнее (видна спереди); морда длиннее; король крупнее (K 1.06); в гэге левая лапа отведена в сторону широким жестом (раньше шла поперёк груди).",
    "Круг 2 (D93, дизайнер): золото — корона и весь вантуз кроме чаши, хром — отделка; ярусы туловища мягче (срез углов 0.5) и клочья шерсти по бокам живота — не «латы»; воротник — пушистое кольцо с клочьями по краю — не «погоны».",
    "Вид глазами (pov = run_a): EyeCam перед носом; морда за камерой, в кадре тела нет (D79). POV_PITCH 7°, "
    "POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Mantle ← Body, Head ← Body (шея), Brow ← Head, Crown ← Head, "
    "EarL/R ← Head, Tail1 ← Body, Tail2 ← Tail1, ArmUpperL/R ← Body, ArmLowerL/R ← ArmUpper, Scepter ← ArmLowerR "
    "+ ноги ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin = 20 (в пределе 10–25). Caps — эффект, не часть.",
    "Модерация и оригинальность: людей, черепов и костей, оружия нет (вантуз — бытовой предмет, не бьёт); "
    "надписей, этикеток, марок и логотипов нет (банка и пробки гладкие); на короне нет крестов и религиозных знаков, "
    "дисков за головой нет (не нимб); узор ковра — только ромбы и полосы. Не похож на известных енотов из кино и игр: "
    "толстый король в регалиях из мусора, без куртки, оружия и космоса.",
]
PALETTE = {
    "fur": "8D8F99",  # серый мех — голова, туловище, руки, ноги, хвост (кольца D39)
    "furD": "4A4B55",  # тёмные кольца хвоста, задняя сторона ушей, полоска на лбу, колени
    "belly": "BCBEC6",  # светлый живот (круг 1: не белый — белый квадрат читался фартуком)
    "cream": "F2EEE4",  # белая морда, брови, щёки, кайма ушей
    "mask": "2A2830",  # маска-полоса через глаза
    "paw": "33313A",  # тёмные кисти и ступни
    "nose": "1C1A20",
    "metalGold": "F2C230",  # золото — главное (D93): банка-корона, ручка и набалдашник вантуза, пробка-медаль
    "metalChrome": "DDE3EA",  # хром — отделка (D93): рёбра банки, цепь из «ушек», кайма медали, кольцо вантуза
    "capRed": "E8453C",  # пробки-самоцветы
    "capBlue": "3D7BD9",
    "capGreen": "4CB860",
    "rug": "A8323A",  # бордовый ковёр (кольца D39)
    "rugB": "2E3F73",  # синяя кайма ковра
    "rugC": "E8D2A0",  # кремовые ромбы и бахрома
    "rugT": "3AA39A",  # бирюзовый малый ромб, заплатка
    "plunger": "D9352E",  # красная резиновая чаша вантуза
    "white": "FFFDF4",
    "dark": "231816",
    "glint": "FFFFFF",
    "mouth": "5A2430",
    "tongue": "FF8FA3",
    "cheek": "FF9C9C",
}
RINGS = {"fur", "rug"}

# ── Размеры (стады; K = 1) ────────────────────────────────────────────────────────────────────────────────────
K = 1.06  # круг 1: король крупнее (рост ≈ 4.3)
BODY_C = Vector((0.0, 0.0, 1.3))  # точка наклона корпуса
BELLY_C, BELLY_R = Vector((0.0, 0.02, 1.5)), (0.72, 0.58, 0.64)  # туловище-груша: низ
CHEST_C, CHEST_R = Vector((0.0, -0.02, 2.1)), (0.54, 0.46, 0.34)  # верх
NECK = Vector((0.0, -0.05, 2.36))  # голова кивает вокруг этой точки
HC, HEAD_R, HEAD_N = Vector((0.0, -0.12, 2.86)), (0.62, 0.5, 0.5), 5
EYE_X, EYE_Z, EYE_R = 0.27, 2.93, 0.15
EYE_Y = -0.665  # перед маски
LID_MAX = 1 / 3
EAR_P = (0.48, -0.05, 3.32)  # центр уха (x — по модулю)
CROWN_P = Vector((0.0, -0.08, 3.3))  # низ банки-короны (точка наклона)
CAN_R, CAN_H = 0.3, 0.42
MANTLE_P = Vector((0.0, 0.5, 2.3))  # верхний край мантии (ось отлёта)
MANTLE_W, MANTLE_L = 0.56, 1.2  # полуширина спинки и длина
WING_L, WING_A = 0.4, 42.0  # загнутые вперёд края мантии
TAIL_C = Vector((0.0, 0.45, 0.95))
TAIL2_C = Vector((0.0, 1.15, 0.8))
EYE_CAM = (0.0, -1.22, 2.76)  # перед носом
POV_PITCH = 7.0
POV_LENS = 14.0

# Руки: плечо (x по модулю, y, z), длины плеча и предплечья
SHOULDER = (0.6, -0.08, 2.16)
ARM_L1, ARM_L2 = 0.36, 0.32
HAND = 0.1  # центр кисти дальше запястья
# Ноги: L = +x; колено вперёд (−y)
HIP_X, HIP_Y, HIP_Z = 0.36, 0.05, 1.05
THIGH, SHIN = 0.5, 0.46
ANK = 0.2
SOLE_PTS = [(-0.44, -0.2), (0.14, -0.2)]  # (y, z) низа ступни от лодыжки
TOE = (-0.44, -0.14)
FOOT_YAW = 10.0  # носки чуть наружу

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), head (поворот°, кивок° + вниз), lid, look, eyes (open / closed), mouth (smile / open),
# brow (подъём, наклон: + внутренние концы выше), crown (набекрень° вбок, подскок), cape (отлёт мантии°),
# tail (хвост°, конец° + вверх), ears (наклон° + вперёд), arms — (мах вперёд°, отведение°, сгиб локтя°),
# scepter — (наклон вперёд°, вбок°) вантуза в правой кисти, legs — (y лодыжки от бедра, z лодыжки, угол стопы°),
# caps — гэг-эффект «пробки в толпу»
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 2.0, "head": (0.0, -4.0), "lid": 0.3, "look": (0.0, -0.1), "eyes": "open",
        "mouth": "smile", "brow": (0.0, -0.03), "crown": (10.0, 0.0), "cape": 14.0, "tail": (0.0, 0.0),
        "ears": 0.0, "arms": {"L": (12.0, 28.0, 70.0), "R": (22.0, 12.0, 78.0)}, "scepter": (0.0, 0.0),
        "legs": {"L": (-0.06, ANK, 0.0), "R": (0.04, ANK, 0.0)}, "caps": False,
    },
    "run_a": {
        "lift": -0.05, "pitch": 12.0, "head": (0.0, -10.0), "lid": 0.1, "look": (0.0, -0.1), "eyes": "open",
        "mouth": "smile", "brow": (0.02, 0.0), "crown": (14.0, 0.06), "cape": 28.0, "tail": (-8.0, 10.0),
        "ears": -14.0, "arms": {"L": (40.0, 18.0, 50.0), "R": (-20.0, 14.0, 70.0)}, "scepter": (-10.0, 0.0),
        "legs": {"R": (-0.48, ANK, 14.0), "L": (0.4, ANK + 0.04, -30.0)}, "caps": False,
    },
    "run_b": {
        "lift": 0.07, "pitch": 9.0, "head": (0.0, -6.0), "lid": 0.1, "look": (0.0, -0.1), "eyes": "open",
        "mouth": "smile", "brow": (0.02, 0.0), "crown": (8.0, 0.1), "cape": 24.0, "tail": (4.0, 14.0),
        "ears": -6.0, "arms": {"L": (10.0, 18.0, 45.0), "R": (12.0, 14.0, 75.0)}, "scepter": (-6.0, 0.0),
        "legs": {"R": (0.02, ANK, 0.0), "L": (-0.14, ANK + 0.34, -15.0)}, "caps": False,
    },
    # гэг «королевская щедрость»: подбородок вверх, глаза закрыты, вантуз над короной, пробки в толпу
    "gag": {
        "lift": 0.02, "pitch": -4.0, "head": (8.0, -16.0), "lid": 0.0, "look": (0.0, 0.0), "eyes": "closed",
        "mouth": "open", "brow": (0.05, -0.04), "crown": (20.0, 0.04), "cape": 34.0, "tail": (10.0, 22.0),
        "ears": -10.0, "arms": {"L": (40.0, 105.0, 15.0), "R": (165.0, 14.0, 18.0)}, "scepter": (-172.0, -14.0),
        "legs": {"L": (-0.2, ANK, 8.0), "R": (0.16, ANK, 0.0)}, "caps": True,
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


def _rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


# ── Кинематика ────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2):
    """Двухзвенная IK: колено между бедром и лодыжкой, изгиб вперёд (−y)."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = Vector((0.0, -1.0, 0.0))
    p = (p - dn * p.dot(dn)).normalized()
    return hip + dn * a + p * h, ankle


def _seg(p0, p1):
    """Рамка звена: локальная −z смотрит от p0 к p1 (в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _arm_chain(s, spec, mb):
    """Рука прямой кинематикой: (мах вперёд°, отведение наружу°, сгиб локтя°) → рамки плеча и предплечья."""
    swing, splay, bend = spec
    sh = Vector((s * SHOULDER[0], SHOULDER[1], SHOULDER[2]))
    mu = mb @ Matrix.Translation(sh) @ _ry(-s * splay) @ _rx(-swing)
    ml = mu @ Matrix.Translation((0.0, 0.0, -ARM_L1)) @ _rx(-bend)
    return mu, ml


# ── Ноги и руки ───────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length):
    """Бедро: пухлая меховая ляжка, бедро ярусом, колено-муфта."""
    a.prism("fur", S.octagon(-0.23, 0.23, -0.24, 0.22, 0.08), -0.2, 0.1)
    a.prism("fur", S.octagon(-0.18, 0.18, -0.18, 0.18, 0.06), -length + 0.04, -0.18)
    a.prism("furD", S.octagon(-0.15, 0.15, -0.15, 0.15, 0.05), -length - 0.06, -length + 0.06)


def _shin(a, length):
    a.prism("fur", S.octagon(-0.14, 0.14, -0.14, 0.14, 0.05), -length * 0.55, -0.05)
    a.prism("paw", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -length + 0.04, -length * 0.55 + 0.01)


def _foot(a):
    """Стопоходящая тёмная ступня: лодыжка, длинная плоская стопа, ярус пальцев, четыре пальца спереди."""
    a.prism("paw", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -0.1, 0.06)
    a.prism("paw", S.octagon(-0.17, 0.17, -0.36, 0.14, 0.07), -0.2, -0.07)
    for dx in (-0.12, -0.04, 0.04, 0.12):
        a.box("paw", dx - 0.035, dx + 0.035, -0.46, -0.3, -0.2, -0.11, bevel=0)


def _arm_upper(a, s):
    """Плечо: меховой бугор на боку, плечо ярусом, локоть."""
    C.blob(a, "fur", (s * 0.02, 0.0, -0.02), 0.17, 0.17, 0.17, n=3)
    a.prism("fur", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -ARM_L1 + 0.04, -0.1)
    a.prism("furD", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.04), -ARM_L1 - 0.05, -ARM_L1 + 0.05)


def _arm_lower(a):
    """Предплечье и тёмная ловкая кисть енота: ладонь и четыре пальца."""
    a.prism("fur", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.04), -ARM_L2 * 0.6, -0.04)
    a.prism("paw", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.035), -ARM_L2 + 0.02, -ARM_L2 * 0.6 + 0.01)
    a.prism("paw", S.octagon(-0.13, 0.13, -0.1, 0.1, 0.04), -ARM_L2 - HAND - 0.06, -ARM_L2 + 0.03)  # ладонь
    for dx in (-0.09, -0.03, 0.03, 0.09):
        a.box("paw", dx - 0.025, dx + 0.025, -0.07, 0.03, -ARM_L2 - HAND - 0.16, -ARM_L2 - HAND - 0.04, bevel=0)


def _scepter(a):
    """Вантуз-скипетр (начало координат — в кулаке): золотые набалдашник и ручка, хромовое кольцо, красная чаша."""
    C.ball(a, "metalGold", (0.0, 0.0, 0.42), 0.09, n=3)
    C.disc(a, "metalGold", 0.0, 0.0, 0.05, -0.72, 0.36, n=6)  # D93: ручка золотая
    C.disc(a, "metalChrome", 0.0, 0.0, 0.075, -0.78, -0.7, n=8, bevel=0)
    C.disc(a, "plunger", 0.0, 0.0, 0.13, -0.84, -0.76, n=8)
    C.disc(a, "plunger", 0.0, 0.0, 0.21, -0.92, -0.83, n=8)
    C.disc(a, "plunger", 0.0, 0.0, 0.25, -1.0, -0.91, n=8)


# ── Туловище: мех, воротник-ковёр, цепь ───────────────────────────────────────────────────────────────────────


def _body(a):
    # D93: ярусы мягче (срез углов больше — не «латы»), по бокам живота и у бёдер — клочья шерсти
    C.blob(a, "fur", tuple(BELLY_C), *BELLY_R, n=5, cut=0.5)
    C.blob(a, "fur", tuple(CHEST_C), *CHEST_R, n=3, cut=0.5)
    C.blob(a, "belly", (0.0, -0.2, 1.45), 0.48, 0.4, 0.5, n=5, cut=0.5)  # светлый живот
    for s in (1, -1):
        for zc, out, dz in ((1.78, 0.18, -0.1), (1.48, 0.2, -0.14), (1.18, 0.16, -0.14)):
            x0 = s * (BELLY_R[0] - 0.08)
            C.bar(a, "fur", (x0, 0.04, zc), (x0 + s * out, 0.06, zc + dz), 0.16, 0.12, bevel=0)
    # D93: воротник — белый пушистый «коврик для ванной» (горностай свалки) вокруг шеи: плоское кольцо ярусами
    # и клочья по нижнему краю; спереди — сплошная пушистая полоса, не два блока на плечах
    C.blob(a, "cream", (0.0, -0.02, 2.3), 0.62, 0.52, 0.13, n=2, cut=0.5)
    for k in range(10):
        ang = math.radians(-90.0 + 36.0 * k)
        px, py = 0.5 * math.cos(ang), -0.02 + 0.42 * math.sin(ang)
        m = Matrix.Translation((px, py, 2.2)) @ _rz(math.degrees(ang) + 90.0) @ _rx(-18.0)
        a.frustum("cream", (-0.08, 0.08, -0.05, 0.05), (0.0, 0.0, 0.0, 0.0), 0.0, -0.15, bevel=0, matrix=m)
    # D93: цепь из хромированных «ушек» от банок (отделка — хром) и золотая пробка-медаль с хромовой каймой
    for s in (1, -1):
        for k in range(3):
            t0, t1 = k / 3, (k + 0.8) / 3
            p0 = Vector((s * (0.34 - 0.32 * t0), -0.44 - 0.08 * t0, 2.18 - 0.24 * t0))
            p1 = Vector((s * (0.34 - 0.32 * t1), -0.44 - 0.08 * t1, 2.18 - 0.24 * t1))
            C.bar(a, "metalChrome", tuple(p0), tuple(p1), 0.09, 0.04, bevel=0)
    C.disc(a, "metalChrome", 0.0, 1.84, 0.16, -0.53, -0.46, n=10, axis="y", bevel=0)
    C.disc(a, "metalGold", 0.0, 1.84, 0.12, -0.56, -0.5, n=10, axis="y", bevel=0)


# ── Мантия-ковёр ──────────────────────────────────────────────────────────────────────────────────────────────


def _diamond(a, key, x, z, half, y0, y1):
    """Ромб узора на ковре: квадрат, повёрнутый на 45° в плоскости x–z, толщиной y0…y1 (локально мантии)."""
    m = Matrix.Translation((x, 0.0, z)) @ _ry(45.0)
    a.box(key, -half, half, y0, y1, -half, half, bevel=0, matrix=m)


def _mantle(a):
    """Ковёр-мантия в своей рамке (начало — верхний край MANTLE_P, вниз −z, наружу +y): спинка, загнутые края,
    кайма, ромб-медальон, малые ромбы, заплатка, бахрома."""
    w, ln = MANTLE_W, MANTLE_L
    a.box("rug", -w, w, 0.0, 0.08, -ln, 0.04)
    for s in (1, -1):  # края загнуты вперёд — видны спереди за руками
        m = Matrix.Translation((s * w, 0.04, 0.0)) @ _rz(-s * WING_A)
        x0, x1 = sorted((0.0, s * WING_L))
        a.box("rug", x0, x1, -0.04, 0.04, -ln + 0.12, 0.02, bevel=0, matrix=m)
        x2, x3 = sorted((s * (WING_L - 0.08), s * WING_L))
        a.box("rugB", x2, x3, 0.035, 0.06, -ln + 0.12, 0.0, bevel=0, matrix=m)  # кайма края
    # кайма спинки (накладки поверх ковра)
    yb0, yb1 = 0.075, 0.1
    a.box("rugB", -w + 0.02, w - 0.02, yb0, yb1, -ln + 0.02, -ln + 0.12, bevel=0)
    for s in (1, -1):
        x0, x1 = sorted((s * (w - 0.12), s * (w - 0.02)))
        a.box("rugB", x0, x1, yb0, yb1, -ln + 0.12, -0.08, bevel=0)
    # ромб-медальон и малые ромбы
    zc = -ln * 0.5
    _diamond(a, "rugC", 0.0, zc, 0.2, yb0, yb1)
    _diamond(a, "rugT", 0.0, zc, 0.1, yb1 - 0.005, yb1 + 0.02)
    for dz in (-0.38, 0.36):
        _diamond(a, "rugC", 0.0, zc + dz, 0.07, yb0, yb1)
    # заплатка — ковёр старый
    a.box("rugT", 0.12, 0.3, yb0, yb1, -ln + 0.2, -ln + 0.36, bevel=0)
    # бахрома по низу
    for k in range(9):
        x = -w + 0.06 + k * (2 * w - 0.12) / 8
        a.box("rugC", x - 0.025, x + 0.025, 0.015, 0.065, -ln - 0.12, -ln + 0.01, bevel=0)


# ── Голова, брови, уши, корона ────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    """Голова енота: ярусы D39, маска через глаза, белая острая морда, нос, щёки, рот, глаза."""
    C.blob(a, "fur", tuple(HC), *HEAD_R, n=HEAD_N)
    # маска-полоса: охватывает перед и бока головы (план — передняя половина восьмигранника с запасом 0.04)
    mask = [(-0.66, -0.22), (-0.66, -0.44), (-0.46, -0.665), (0.46, -0.665), (0.66, -0.44), (0.66, -0.22)]
    a.prism("mask", mask, 2.8, 3.05, bevel=0)
    for s in (1, -1):  # опущенные к щекам концы маски
        x0, x1 = sorted((s * 0.4, s * 0.62))
        a.box("mask", x0, x1, -0.6, -0.3, 2.72, 2.81, bevel=0)
    # тёмная полоска на лбу между бровей (по ярусам головы)
    a.box("furD", -0.05, 0.05, -0.6, -0.5, 3.04, 3.16, bevel=0)
    a.box("furD", -0.05, 0.05, -0.44, -0.34, 3.15, 3.3, bevel=0)
    # пушистые белые щёки в стороны
    for s in (1, -1):
        C.bar(a, "cream", (s * 0.46, -0.32, 2.7), (s * 0.8, -0.26, 2.56), 0.24, 0.16, bevel=0)
        C.bar(a, "cream", (s * 0.6, -0.3, 2.6), (s * 0.82, -0.24, 2.44), 0.18, 0.12, bevel=0)
    # белая острая морда, чёрный нос с бликом
    a.frustum("cream", (-0.28, 0.28, 2.52, 2.9), (-0.12, 0.12, 2.6, 2.78), -0.5, -1.08, axis="y", bevel=0)
    a.box("nose", -0.11, 0.11, -1.14, -1.05, 2.67, 2.81, bevel=0)
    a.box("glint", -0.08, -0.03, -1.15, -1.135, 2.76, 2.79, bevel=0)
    if p["mouth"] == "open":
        a.prism("mouth", S.octagon(-0.11, 0.11, 2.5, 2.64, 0.035), -1.07, -0.94, axis="y", bevel=0)
        a.box("tongue", -0.06, 0.06, -1.075, -1.0, 2.505, 2.545, bevel=0)
    else:  # самодовольная улыбка полумесяцем под носом
        pts = [(-0.13, 2.64), (-0.07, 2.6), (0.0, 2.585), (0.07, 2.6), (0.13, 2.64), (0.12, 2.655), (0.06, 2.625),
               (0.0, 2.615), (-0.06, 2.625), (-0.12, 2.655)]
        a.extrude("mouth", pts, -1.05, -0.96, axis="y")
    for s in (1, -1):
        x = s * EYE_X
        if p["eyes"] == "closed":
            C.closed_eye(a, (x, EYE_Y, EYE_Z), EYE_R * 1.8, key="cream", happy=True)
        else:
            C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.04, lid=p["lid"],
                        lid_key="mask")
        x0, x1 = sorted((s * 0.3, s * 0.42))
        a.box("cheek", x0, x1, -0.62, -0.58, 2.66, 2.71, bevel=0)  # румянец под маской


def _brow(a, b):
    """Белые брови над маской (часть Brow): b = (подъём, наклон); наклон < 0 — внешние концы выше (важный вид)."""
    raise_, dz = b
    z = 3.1 + raise_
    for s in (1, -1):
        C.bar(a, "cream", (s * 0.44, -0.6, z - dz), (s * 0.13, -0.62, z + dz), 0.07, 0.07, bevel=0)


def _ear(a, s):
    """Круглое ухо: серое, белая кайма (диск позади), тёмная середина."""
    x, y, z = s * EAR_P[0], EAR_P[1], EAR_P[2]
    C.disc(a, "cream", x, z, 0.19, y + 0.0, y + 0.06, n=6, axis="y", bevel=0)
    C.disc(a, "fur", x, z - 0.01, 0.16, y - 0.06, y + 0.07, n=6, axis="y")
    C.disc(a, "furD", x, z - 0.02, 0.09, y - 0.08, y - 0.05, n=6, axis="y", bevel=0)


def _crown(a):
    """Банка-корона (начало — низ банки CROWN_P): позолоченная жесть, хромовые рёбра, рваные зубцы вскрытого края, пробки."""
    cx, cy, z0 = CROWN_P.x, CROWN_P.y, CROWN_P.z
    z1 = z0 + CAN_H
    C.disc(a, "metalGold", cx, cy, CAN_R, z0, z1, n=8)
    for zr in (z0 + 0.13, z0 + 0.27):  # рёбра жести
        C.disc(a, "metalChrome", cx, cy, CAN_R + 0.02, zr, zr + 0.04, n=8, bevel=0)
    C.disc(a, "metalChrome", cx, cy, CAN_R + 0.015, z1 - 0.03, z1 + 0.01, n=8, bevel=0)  # закатанный край
    # рваные зубцы вскрытого края: разной высоты, чуть наружу
    for k, h in enumerate((0.2, 0.14, 0.18, 0.12, 0.2, 0.15, 0.17, 0.13)):
        ang = 22.5 + 45.0 * k
        r = CAN_R - 0.03
        px, py = cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))
        m = Matrix.Translation((px, py, z1)) @ _rz(ang - 90.0) @ _rx(-10.0)
        a.frustum("metalGold", (-0.06, 0.06, -0.018, 0.018), (0.0, 0.0, 0.0, 0.0), 0.0, h, bevel=0, matrix=m)
    # круг 1: откинутая крышка убрана — сбоку читалась диском-нимбом за короной; вскрытую банку читают зубцы
    # самоцветы — пробки от бутылок спереди (на гранях восьмигранника)
    yf = cy - CAN_R * math.cos(math.radians(22.5))
    for ang, key, zc in ((0.0, "capRed", z0 + 0.2), (40.0, "capBlue", z0 + 0.2), (-40.0, "capGreen", z0 + 0.2)):
        m = Matrix.Translation((cx, cy, 0.0)) @ _rz(ang) @ Matrix.Translation((-cx, -cy, 0.0))
        C.disc(a, key, cx, zc, 0.07, yf - 0.04, yf + 0.01, n=8, axis="y", bevel=0, matrix=m)


# ── Хвост кольцами ────────────────────────────────────────────────────────────────────────────────────────────


def _tail1(a):
    pts = [tuple(TAIL_C), (0.0, 0.8, 0.8), tuple(TAIL2_C)]
    C.tube(a, ["fur", "furD"], pts, [0.17, 0.21], n=8)


def _tail2(a):
    pts = [tuple(TAIL2_C), (0.0, 1.42, 1.04), (0.0, 1.52, 1.36), (0.0, 1.48, 1.66), (0.0, 1.4, 1.86)]
    C.tube(a, ["fur", "furD", "fur", "furD"], pts, [0.23, 0.22, 0.19, 0.14], n=8)


# ── Гэг-эффект ────────────────────────────────────────────────────────────────────────────────────────────────


def _caps(a, hand):
    """Пригоршня пробок летит из левой лапы в толпу, как монеты (в игре — звон жести)."""
    hand = Vector(hand)
    keys = ("metalGold", "capRed", "metalGold", "capBlue", "capGreen", "metalGold", "capRed")
    offs = ((0.12, -0.22, 0.22), (0.3, -0.38, 0.36), (0.5, -0.5, 0.3), (0.26, -0.62, 0.08), (0.62, -0.7, 0.02),
            (0.42, -0.86, -0.2), (0.75, -0.42, 0.18))
    for k, (off, key) in enumerate(zip(offs, keys)):
        m = Matrix.Translation(hand + Vector(off)) @ _rx(25.0 + 37.0 * k) @ _ry(15.0 * k)
        C.disc(a, key, 0.0, 0.0, 0.085, -0.022, 0.022, n=8, bevel=0, matrix=m)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    """Матрицы позы: тело mb, ноги, приземление g (масштаб K), голова mh."""
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN)
        chains[side] = (s, hip, knee, ankle, phi)
    ground = min((ankle + _rx(-phi) @ Vector((0.0, y, z))).z for _, _, _, ankle, phi in chains.values()
                 for y, z in SOLE_PTS)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    yaw, nod = p["head"]
    mh = mb @ C.tilt(NECK, "Z", yaw) @ C.tilt(NECK, "X", nod)
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -0.75, 2.9)))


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
    if p["lid"] > LID_MAX + 1e-6:
        raise ValueError(f"{ID}: веко {p['lid']} в позе {pose!r} больше {LID_MAX:.2f}")
    col = _collection()
    mb, chains, g, mh = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Mantle", g @ mb @ Matrix.Translation(MANTLE_P) @ _rx(p["cape"]), _mantle)
    add("Head", g @ mh, _head, p)
    add("Brow", g @ mh, _brow, p["brow"])
    tilt_c, hop = p["crown"]
    add("Crown", g @ mh @ Matrix.Translation((0.0, 0.0, hop)) @ C.tilt(CROWN_P, "Y", tilt_c), _crown)
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_P[0], EAR_P[1], EAR_P[2] - 0.14))
        add("Ear" + side, g @ mh @ C.tilt(piv, "X", p["ears"]), _ear, s)
    t1, t2 = p["tail"]
    mt1 = mb @ C.tilt(TAIL_C, "X", t1)
    add("Tail1", g @ mt1, _tail1)
    add("Tail2", g @ mt1 @ C.tilt(TAIL2_C, "X", t2), _tail2)

    joints = []
    hands = {}
    for side, s in (("L", 1), ("R", -1)):
        mu, ml = _arm_chain(s, p["arms"][side], mb)
        add("ArmUpper" + side, g @ mu, _arm_upper, s)
        add("ArmLower" + side, g @ ml, _arm_lower)
        hands[side] = g @ ml @ Vector((0.0, 0.0, -ARM_L2 - HAND))
        joints += [(f"shoulder_{side}", tuple(g @ mu @ Vector((0, 0, 0)))),
                   (f"elbow_{side}", tuple(g @ ml @ Vector((0, 0, 0)))),
                   (f"wrist_{side}", tuple(g @ ml @ Vector((0, 0, -ARM_L2)))),
                   (f"hand_{side}", tuple(hands[side]))]
    tilt_s, roll_s = p["scepter"]
    rot = (g @ mb).to_3x3().normalized().to_4x4()
    add("Scepter", Matrix.Translation(hands["R"]) @ rot @ _ry(roll_s) @ _rx(tilt_s), _scepter)

    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = _rz(s * FOOT_YAW) @ _rx(-phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]
    model_parts = len(arts)
    if p["caps"]:
        add("Caps", Matrix.Identity(4), _caps, tuple(hands["L"]))  # гэг-эффект, не часть модели

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Caps"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры «local» — в осях Art.transform детали (как модуль её ставит): корпус — BODY_C, голова — NECK, корона — низ
# банки CROWN_P (качается набекрень), мантия — верхний край (начало её рамки; роль tail: на бегу отлетает назад),
# хвост — TAIL_C и TAIL2_C, вантуз — кулак (начало его рамки, роль sway — покачивается в лапе). Брови и уши —
# «in» (ось утоплена в голову). Руки и ноги — по именам и суставам (build.py сам). Caps — эффект, только в позе gag.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Mantle": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # ковёр-мантия от воротника
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
        "Brow": ("Head", "brow", ("in", 0.12, ("bbox", 0.5, 0.5, 0.5)), None),
        "Crown": ("Head", "sway", ("local", lambda m: m.CROWN_P), None),  # банка-корона качается набекрень
        "EarL": ("Head", "ear", ("in", 0.14, ("local", lambda m: (m.EAR_P[0], m.EAR_P[1], m.EAR_P[2] - 0.14))), None),
        "EarR": ("Head", "ear", ("in", 0.14, ("local", lambda m: (-m.EAR_P[0], m.EAR_P[1], m.EAR_P[2] - 0.14))),
                 None),
        "Tail1": ("Body", "tail", ("local", lambda m: m.TAIL_C), "tail"),
        "Tail2": ("Tail1", "tail", ("local", lambda m: m.TAIL2_C), "tail"),
        "Scepter": ("ArmLowerR", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # вантуз в правом кулаке
    },
}
