"""Концепт пилота П0 (D78): «Автомат-пожиратель» (DevourerVending, зона 3 «Подземка», Rare) — с нуля.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov) и отдаёт суставы для разметки скелета и точку EyeCam. Прежняя модель (art_rats.devourer_vending — плоский ящик
с наклейкой-лицом на кубиках 0.06) не используется: владелец назвал её «ужасной».
Новая идея (docs/MONSTER_PLAN.md, «Автомат-пожиратель (№64) — новая идея»): горбатый автомат-громила, наклонён
вперёд, верх шире низа (ярусы D39), над стеклом нависает бровью светящаяся вывеска, сзади горб с решёткой и
провод-хвост с вилкой; морда — пасть-ухмылка с серыми пружинами-спиралями в глубине и лоток-челюсть с поднятыми
уголками и языком-батончиком, глаза-монетоприёмники с белком и зрачком-монетой, отдельные брови (дружелюбный азарт),
кнопочная панель — щека; стекло — живот с крутящимися спиралями. Второй цвет — бирюзовый (не белый и не хром:
красный с белым напоминал фирменный автомат газировки).
Правки владельца 2026-12-01: белые «зубы-пружинки» читались рядом зубов (зубастая пасть, как у хоррор-коробок) —
теперь 3 тонкие серые металлические спирали, утоплены в тёмную нишу пасти; уголки лотка подняты; брови не злые.
Суставы (проверка pilot_prod/build.py, 2026-12-01): лоток-челюсть на шарнире — втулки лотка на оси HINGE входят в
бирюзовые проушины корпуса со стальными заглушками оси; дно лотка толще и заходит в борт и под губу пасти.
Ноги: 2 короткие толстые Thigh + Shin + Foot (колено вперёд, ступня — поддон); руки: 2 длинные из гофрошланга
ArmUpper + ArmLower + Fist (кулак — монетница), бег гориллой с опорой на костяшки.

Части будущих Motor6D — отдельные меши: Body, BrowL/R, Jaw, Coil, Tail, ThighL/R, ShinL/R, FootL/R, ArmUpperL/R,
ArmLowerL/R, FistL/R (+ Candy — летящие батончики, только в run_a / run_b; в pov их нет, чтобы не закрывать
объектив). Колени и локти — двухзвенная IK от бедра (плеча) к лодыжке (запястью) с ограничением сгиба колена 130°
(пределы суставов D78); цель поднимается, если поддон или кулак ушёл бы под пол, — низ модели на z = 0 во всех позах.
Левая сторона существа (L) — +x (оно смотрит в −y). 1 единица = 1 стад, стоит на z = 0, рост в покое ≈ 4.2.

Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Позы считает чистый Python (rig_pose, без bpy); геометрия зависит от Blender (bpy, mathutils) и
scripts/blender/concepts510/ck.py, cr.py (детали D39 поверх scripts/blender/art_style.py).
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

ID = "DevourerVending"
NAME_RU = "Автомат-пожиратель"
RARITY = "Rare"
ZONE = 3
EXPOSURE = -0.15  # красный корпус и бирюза: без пересвета
NOTES = [
    "Идея: торговый автомат из подземки ожил и стал вечно голодным громилой — глотает монеты и сам же "
    "жуёт свой товар; с нуля вместо плоского ящика с наклейкой.",
    "Силуэт: горбатый громила, наклонён вперёд, верх шире низа (4 яруса D39 + узкий «таз»); спереди нависает "
    "светящаяся вывеска-бровь и выступает лоток-челюсть, сзади — горб с решёткой и провод-хвост с вилкой, по "
    "бокам — рёбра вентиляции, вмятины и длинные руки до земли; глубина корпуса ≥ 0.8 ширины.",
    "Морда и эмоция: весёлая жадная ухмылка, без зубов — пасть с высоко поднятыми уголками в бирюзовой губе, "
    "внутри тёмная ниша, в её глубине свисают 3 тонкие серые металлические пружины-спирали (как в настоящем "
    "автомате, не белые бруски и не ряд зубов); лоток-челюсть — бирюзовая дуга-улыбка с поднятыми уголками; "
    "язык — шоколадный батончик (без надписей) свисает через край лотка; глаза — монетоприёмники в бирюзовых "
    "ободках с белком и зрачком-монетой (смотрят на игрока); брови отдельно, приподняты дугой (дружелюбный "
    "голодный азарт, не злость); кнопочная панель — щека.",
    "Ноги: 2 короткие толстые, Thigh + Shin + Foot, колено сгибается вперёд (стальная ось колена видна "
    "сбоку), ступни — деревянные поддоны; руки: ArmUpper + ArmLower из гофрошланга, локоть назад-наружу, "
    "кулаки-монетницы с костяшками; ноги ≈ 0.3 роста.",
    "Бег: как горилла, с опорой на костяшки. run_a (контакт) — левая нога пяткой вперёд, правая толкается "
    "носком поддона, правый кулак тянется вперёд к земле, левый отведён назад; корпус выше, наклон 16°. "
    "run_b (перенос) — опорная нога согнута под телом, маховая подтянута коленом вперёд-вверх, оба кулака "
    "упёрты в землю, корпус ниже и наклонён на 26°; хвост-провод мотается из стороны в сторону.",
    "Гэг: стекло — живот, внутри крутятся спирали с батончиками (на бегу — поворот спирали); на бегу из "
    "пасти вылетают батончики, лоток-челюсть хлопает; при поимке звякает монеткой.",
    "Цвет: красный корпус с кольцами D39; второй цвет — бирюзовый вместо белого и хрома (пояса ярусов, крышка, "
    "короб вывески, рамки стекла, панели и решёток, губа пасти, лоток, ободки глаз, пояса на ногах, манжеты): "
    "так автомат не похож на фирменный автомат газировки; серая сталь — только мелочь (оси суставов, "
    "пружины, спирали, рёбра решёток, костяшки); жёлтая неоновая вывеска с картинками сладостей без текста, "
    "тёмно-синее стекло, деревянные поддоны.",
    "Частей (суставов) в будущей модели: Body, Jaw, BrowL/R, Coil, Tail + ноги 2 × 3 + руки 2 × 3 = 18.",
]

PALETTE = {
    "red": "D62D3A",  # корпус, бёдра (кольца D39)
    "redD": "A11E2B",  # голени, ботинки, вмятины
    "teal": "22C3B4",  # второй цвет (бирюза вместо белого): пояса, крышка, короб вывески, рамки, губа, ободки
    "tealD": "13887F",  # тёмная бирюза: дно лотка, решётка «таза»
    "metal": "A3ACB9",  # серая сталь (мелочь): оси суставов, спирали за стеклом, рёбра решёток, костяшки, штыри
    "metalS": "7F8998",  # пружины-спирали в пасти: тёмная сталь, на тёмной нише не белеет
    "metalD": "5A6170",  # сталь: монетницы-кулаки
    "neonSign": "FFD84A",  # вывеска-бровь (светится)
    "neonPink": "FF5FA2",  # кнопки (светятся)
    "neonCyan": "5FE3FF",  # кнопки (светятся)
    "neonG": "7CFF6B",  # табло панели (светится)
    "glass": "1E2A5A",  # стекло-живот (тёмное, чтобы спирали читались)
    "glassHi": "BFE9FF",  # блики на стекле
    "panel": "343947",  # кнопочная панель-щека
    "mouthIn": "3A0E1A",  # ниша пасти: задняя стенка и стенки
    "mouthD": "1E0610",  # глотка
    "brow": "2A2D38",  # брови
    "candy": "7B3FC4",  # батончик-язык и летящие батончики: фиолетовая обёртка
    "candyB": "FFC93C",  # концы обёрток, кнопки
    "candyG": "3FBF6A",  # зелёная обёртка
    "candyP": "FF7AB6",  # розовая обёртка
    "wood": "C68B4E",  # доски поддонов (кольца D39)
    "woodD": "8F5E2E",  # бруски поддонов
    "hose": "A3ADBA",  # гофрошланг рук
    "hoseD": "6E7886",  # впадины гофры
    "cord": "2B2F3A",  # провод-хвост
    "plug": "EDEDF2",  # вилка
    "gold": "FFC93C",  # монеты: зрачки, значок на кулаке
    "goldD": "D99A1E",  # ободок монеты
    "white": "FFFFFF",  # белки глаз, полоска на обёртке
    "dark": "161824",  # обводка зрачка, прорези, решётки
    "glint": "FFFFFF",  # блики глаз
}
RINGS = {"red", "wood"}

# ── Размеры (стады) ───────────────────────────────────────────────────────────────────────────────────────────

HIP_C = (0.0, 0.2, -0.12)  # центр таза в координатах корпуса (вокруг него наклон)
HIP_X = 0.5  # бёдра на ±x
HIP_Y = 0.2  # таз в сцене по y
SHOULDER = (1.2, 0.1, 2.0)  # плечо в координатах корпуса (x по модулю)
THIGH, SHIN = 0.6, 0.55  # длины сегментов ноги
UPPER, LOWER = 1.45, 1.4  # длины сегментов руки
FOOT_H = 0.32  # лодыжка над землёй при ровной ступне (низ поддона — z = −0.32 от лодыжки)
FIST_H = 0.58  # запястье над землёй, когда костяшки упёрты (рука вертикально)
KNEE_MAX = 130.0  # предел сгиба колена и локтя (D78: 0…+130°)
MOUTH_X = -0.15  # центр морды по x: справа (на +x) — кнопочная панель-щека, как у настоящего автомата
MOUTH_Z = 1.38
EYE_Z = 1.92
EYE_SEP = 0.84
# пасть-ухмылка (x, z) вокруг центра: верх слева направо (0…4), низ справа налево (5…9); уголки высоко подняты
SMILE = [(-0.64, 0.26), (-0.46, 0.11), (0.0, 0.07), (0.46, 0.11), (0.64, 0.26), (0.56, 0.06), (0.4, -0.13),
         (0.0, -0.22), (-0.4, -0.13), (-0.56, 0.06)]
LIP = 0.06  # толщина бирюзовой губы вокруг пасти
SPRINGS = ((-0.3, 0.14), (0.0, 0.1), (0.3, 0.14))  # пружины в пасти: (x от центра морды, длина)
# Лоток-челюсть спереди — дуга-улыбка (x от центра морды, z): низ слева направо, верх справа налево; уголки вверх
TRAY = [(-0.6, 1.4), (-0.5, 1.2), (-0.3, 1.1), (0.3, 1.1), (0.5, 1.2), (0.6, 1.4), (0.5, 1.42), (0.42, 1.27),
        (0.26, 1.185), (-0.26, 1.185), (-0.42, 1.27), (-0.5, 1.42)]
# Ось лотка-челюсти — нижний край пасти (координаты корпуса; те же числа в pilot_prod/build.py, _devourer_hinge).
# Шарнир (правка 2026-12-01, проверка суставов: дно лотка «летало» в 0.059 от корпуса): на оси — две втулки лотка
# (часть Jaw, |u| от центра морды HINGE_KNUCKLE), они входят в бирюзовые проушины корпуса (часть Body, HINGE_LUG) на
# 0.02 и крутятся внутри них вокруг своей оси — шарнир не раскрывается ни при каком угле челюсти.
HINGE = (MOUTH_X, -0.97, 1.15)
HINGE_R = 0.065  # радиус втулки (восьмигранник вершиной вверх: нет граней, параллельных дну лотка и проушине)
HINGE_KNUCKLE = (0.34, 0.53)  # втулки лотка: |x − MOUTH_X| от и до
HINGE_LUG = (0.51, 0.59)  # проушины корпуса: |x − MOUTH_X| от и до
# EyeCam (координаты корпуса): перед вывеской-бровью (её лицо y ≈ −1.32) и чуть выше её верха (z 2.62) — в кадре
# pov перед объективом нет своих деталей: вывеска и язык-батончик остаются сзади-снизу, за краем кадра
EYE_CAM = (MOUTH_X, -1.46, 2.76)
POV_ARM_L, POV_ARM_R = (0.8, -3.1, 2.95), (-1.1, -3.1, 2.95)  # запястья в позе pov (сцена): руки тянутся хватать

# Позы: наклон корпуса (°, + — вперёд), высота таза, челюсть (°, + — открыта), поворот спиралей (°),
# хвост (вбок, вверх); ноги — цель лодыжки (x, y, z) и наклон ступни (°, + — носок вверх);
# руки — цель запястья (x, y, z); летящие батончики — (смещение от пасти, поворот z, поворот x, обёртка).
POSES = {
    "idle": {
        "lean": 10.0, "hip": 1.24, "jaw": 10.0, "coil": 0.0, "tail": (0.0, 0.0),
        "legs": {"L": ((0.52, 0.16, FOOT_H), 0.0), "R": ((-0.52, 0.1, FOOT_H), 0.0)},
        "arms": {"L": (1.45, -0.7, FIST_H), "R": (-1.45, -0.62, FIST_H)},
        "candy": (),
    },
    "run_a": {  # контакт: левая нога пяткой вперёд, правая толкается носком; правый кулак вперёд, левый назад
        "lean": 16.0, "hip": 1.34, "jaw": 28.0, "coil": 45.0, "tail": (-0.3, 0.15),
        "legs": {"L": ((0.5, -0.45, 0.4), 18.0), "R": ((-0.5, 0.85, 0.62), -35.0)},
        "arms": {"L": (1.42, 0.7, 1.15), "R": (-1.4, -1.6, 0.8)},
        "candy": (((-0.25, -0.45, 0.35), 35.0, 25.0, "candy"), ((0.35, -0.95, 0.75), -55.0, 70.0, "candyG"),
                  ((-0.15, -1.5, 1.15), 80.0, -35.0, "candyP")),
    },
    "run_b": {  # перенос: левая опорная согнута под телом, правая маховая коленом вверх; оба кулака на земле
        "lean": 26.0, "hip": 1.2, "jaw": 18.0, "coil": 100.0, "tail": (0.3, 0.4),
        "legs": {"L": ((0.5, 0.22, FOOT_H), 0.0), "R": ((-0.5, 0.28, 0.72), -25.0)},
        "arms": {"L": (1.4, -1.1, FIST_H), "R": (-1.4, -1.0, FIST_H)},
        "candy": (((0.2, -0.4, 0.25), -20.0, 40.0, "candyP"), ((-0.3, -0.95, 0.6), 60.0, -15.0, "candy")),
    },
}
# pov — глазами монстра: корпус и ноги как в run_a, но без летящих батончиков (не заслоняют объектив), и обе руки
# тянутся вперёд-вниз — кулаки-монетницы входят в нижние углы кадра (24 мм, камера в EYE_CAM, 15° вниз).
POSES["pov"] = dict(POSES["run_a"], candy=(), arms={"L": POV_ARM_L, "R": POV_ARM_R})


# ── Расчёт позы (чистый Python, без bpy) ──────────────────────────────────────────────────────────────────────


def _add(p, q):
    return (p[0] + q[0], p[1] + q[1], p[2] + q[2])


def _sub(p, q):
    return (p[0] - q[0], p[1] - q[1], p[2] - q[2])


def _mul(p, k):
    return (p[0] * k, p[1] * k, p[2] * k)


def _dot(p, q):
    return p[0] * q[0] + p[1] * q[1] + p[2] * q[2]


def _norm(p):
    n = math.sqrt(_dot(p, p))
    return _mul(p, 1.0 / n) if n > 1e-9 else (0.0, 0.0, 0.0)


def _rot_x(p, deg):
    """Поворот вокруг оси x: «+» — верх уходит вперёд (−y)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def body_point(rig, p):
    """Точка корпуса (координаты корпуса) → сцена: наклон lean вокруг центра таза, таз на высоте hip."""
    return _add(_rot_x(_sub(p, HIP_C), rig["lean"]), (0.0, HIP_Y, rig["hip"]))


def ik(root, target, l1, l2, pole):
    """Двухзвенная IK: сустав (колено, локоть) в сторону pole; сгиб не больше KNEE_MAX, цель не дальше длины.
    → (сустав, конец цепочки)."""
    d = _sub(target, root)
    u = _norm(d)
    dmin = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(math.radians(180.0 - KNEE_MAX)))
    dist = min(max(math.sqrt(_dot(d, d)), dmin), l1 + l2 - 0.002)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    side = _norm(_sub(pole, _mul(u, _dot(pole, u))))
    return _add(_add(root, _mul(u, a)), _mul(side, h)), _add(root, _mul(u, dist))


def bend(root, joint, end):
    """Сгиб сустава в градусах (0 — прямая цепочка)."""
    a, b = _norm(_sub(joint, root)), _norm(_sub(end, joint))
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b)))))


def _cross(p, q):
    return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])


def frame(zaxis):
    """Оси (x, y, z) детали: z — вдоль zaxis, y — к верху сцены, насколько можно (как to_track_quat("Z", "Y"))."""
    z = _norm(zaxis)
    y = _sub((0.0, 0.0, 1.0), _mul(z, z[2]))
    if _dot(y, y) < 1e-8:  # ось вертикальна — y по сцене
        y = (0.0, 1.0, 0.0)
    y = _norm(y)
    return _cross(y, z), y, z


# Углы деталей ступни (y, z от лодыжки до наклона) и кулака (y, z в осях frame(−d) от запястья): по ним низ
# модели ставится на z = 0. x не нужен: ступня наклоняется вокруг x, ось x кулака горизонтальна.
FOOT_YZ = [(y, z) for y in (-0.66, 0.36) for z in (-0.32, 0.1)]
FIST_YZ = ([(y, z) for y in (-0.25, 0.25) for z in (-0.5, -0.03)] + [(y, z) for y in (-0.31, -0.1)
                                                                      for z in (-0.6, -0.36)]
           + [(y, z) for y in (-0.24, -0.02) for z in (-0.42, -0.2)])
CUFF_R = 0.24 * math.cos(math.pi / 8)  # манжета — восьмигранник: нижняя вершина ниже оси на r·cos 22.5°


def foot_low(ankle, pitch):
    """Низ ступни-поддона (z сцены)."""
    return min(ankle[2] + _rot_x((0.0, y, z), -pitch)[2] for y, z in FOOT_YZ)


def fist_low(elbow, wrist):
    """Низ кулака-монетницы с манжетой (z сцены)."""
    d = _norm(_sub(wrist, elbow))
    _, fy, fz = frame(_mul(d, -1.0))
    low = min(wrist[2] + y * fy[2] + z * fz[2] for y, z in FIST_YZ)
    cuff = min(wrist[2] + t * d[2] for t in (-0.07, 0.05)) - CUFF_R * math.sqrt(max(0.0, 1.0 - d[2] * d[2]))
    return min(low, cuff)


def _grounded(solve, low, target):
    """IK цепочки, поднятой так, чтобы её конец не уходил под пол: цель вверх на глубину провала, до 8 раз."""
    for _ in range(8):
        joint, end = solve(target)
        dip = low(joint, end)
        if dip >= -1e-4:
            break
        target = (target[0], target[1], target[2] - dip)
    return joint, end


def rig_pose(pose):
    """Суставы, наклоны и точка EyeCam позы — без Blender (можно проверить обычным Python)."""
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    rig = dict(p, pose=pose, leg={}, arm={})
    joints = []
    for side, s in (("L", 1.0), ("R", -1.0)):
        target, pitch = p["legs"][side]
        hip = (s * HIP_X, HIP_Y, p["hip"])
        knee, ankle = _grounded(lambda t, h=hip: ik(h, t, THIGH, SHIN, (0.0, -1.0, 0.1)),  # колено вперёд
                                lambda k, a, pt=pitch: foot_low(a, pt), target)
        toe = _add(ankle, _rot_x((0.0, -0.66, -0.32), -pitch))
        rig["leg"][side] = (hip, knee, ankle, pitch)
        joints += [(f"hip_{side}", hip), (f"knee_{side}", knee), (f"ankle_{side}", ankle), (f"toe_{side}", toe)]
    for side, s in (("L", 1.0), ("R", -1.0)):
        sh = body_point(rig, (s * SHOULDER[0], SHOULDER[1], SHOULDER[2]))
        elbow, wrist = _grounded(lambda t, h=sh, k=s: ik(h, t, UPPER, LOWER, (k * 0.6, 0.8, 0.0)),  # локоть назад
                                 fist_low, p["arms"][side])
        hand = _add(wrist, _mul(_norm(_sub(wrist, elbow)), 0.45))
        rig["arm"][side] = (sh, elbow, wrist)
        joints += [(f"shoulder_{side}", sh), (f"elbow_{side}", elbow), (f"wrist_{side}", wrist),
                   (f"hand_{side}", hand)]
    rig["joints"] = joints
    rig["eye"] = body_point(rig, EYE_CAM)
    return rig


# ── Детали (Blender) ──────────────────────────────────────────────────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform=None):
    # без «_» в имени: ck.finish берёт ключ цвета после первого «_» в имени материала (neon* светится, metal* блестит)
    a = _Part(f"{ID}-{name}", ring_z0=1.0)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _body_matrix(rig):
    """Координаты корпуса → сцена (то же, что body_point)."""
    return (Matrix.Translation((0.0, HIP_Y, rig["hip"])) @ Matrix.Rotation(math.radians(rig["lean"]), 4, "X")
            @ Matrix.Translation(Vector(HIP_C) * -1.0))


def _seg(a, key, p0, p1, r, e0=0.0, e1=0.0, n=8, bevel=S.BEVEL):
    """Восьмигранная призма радиуса r от p0 до p1 (концы продлены на e0 / e1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    m = Matrix.Translation(p0) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    a.prism(key, C.ngon(0, 0, r, n), -e0, d.length + e1, matrix=m, bevel=bevel)


def _lerp(p0, p1, t):
    return Vector(p0).lerp(Vector(p1), t)


def _limb(a, key, p0, p1, radii):
    """Сегмент ноги ярусами D39: радиусы по порядку от p0 к p1, ярусы заходят друг в друга на 0.01."""
    n = len(radii)
    for i, r in enumerate(radii):
        _seg(a, key, _lerp(p0, p1, i / n), _lerp(p0, p1, (i + 1) / n), r, e0=0.04 if i == 0 else 0.01,
             e1=0.04 if i == n - 1 else 0.01)


def _hose(a, p0, p1, r, ribs):
    """Гофрошланг: чередуются толстые светлые и тонкие тёмные кольца."""
    for i in range(ribs):
        thick = i % 2 == 0
        _seg(a, "hose" if thick else "hoseD", _lerp(p0, p1, i / ribs), _lerp(p0, p1, (i + 1) / ribs),
             r if thick else r * 0.84, e0=0.008, e1=0.008)


def _band(a, key, footprint, grow, inset, z0, z1):
    """Хромированный пояс вокруг яруса: footprint = (cx, cy, w, d, cut) яруса, выступ grow."""
    cx, cy, w, d, cut = footprint
    pts = S.octagon(cx - w / 2 - grow, cx + w / 2 + grow, cy - d / 2 - grow, cy + d / 2 + grow, cut)
    a.frame(key, pts, inset, z0, z1, axis="z")


def _rect(x0, x1, z0, z1, cut=0.05):
    return S.octagon(x0, x1, z0, z1, cut)


def _offset(pts, t):
    """Простой многоугольник (u, w), сдвинутый наружу на t (t < 0 — внутрь); острые углы срезаны до 2t."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0  # обход против часовой — наружная нормаль ребра (dw, −du)
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        normals = []
        for q0, q1 in ((p0, p1), (p1, p2)):
            du, dw = q1[0] - q0[0], q1[1] - q0[1]
            ln = math.hypot(du, dw)
            normals.append((sgn * dw / ln, -sgn * du / ln))
        nu, nw = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        ln = math.hypot(nu, nw)
        nu, nw = nu / ln, nw / ln
        k = t / max(nu * normals[0][0] + nw * normals[0][1], 0.5)
        out.append((p1[0] + nu * k, p1[1] + nw * k))
    return out


def _ring(a, key, inner, outer, y0, y1):
    """Кольцо между многоугольниками пасти inner и outer (точки как в SMILE): две вытянутые по y дуги — верхняя
    (точки 0…4) и нижняя (4…9, 0), чтобы не нужна была деталь с дыркой."""
    up = outer[0:5] + inner[4::-1]
    low = outer[4:] + outer[:1] + inner[:1] + inner[:3:-1]
    a.extrude(key, up, y0, y1, axis="y")
    a.extrude(key, low, y0 + 0.004, y1 + 0.004, axis="y")  # сдвиг 0.004: общие торцы дуг не совпадают


def _upper(rx):
    """Верхний край пасти (z от MOUTH_Z) над точкой rx от центра морды."""
    top = SMILE[0:5]
    for (x0, z0), (x1, z1) in zip(top, top[1:]):
        if x0 <= rx <= x1:
            return z0 + (z1 - z0) * (rx - x0) / (x1 - x0)
    return top[0][1]


def _spring(a, x, y, z1, length, turns=2.5, r=0.04, wire=0.018):
    """Серая пружина-спираль, свисающая из верхнего края пасти: винтовая линия из коротких брусков (6 на виток),
    витки видны — не брусок и не зуб."""
    n = int(turns * 6)
    prev = None
    for i in range(n + 1):
        t = i / n
        ang = 2 * math.pi * turns * t
        p = (x + r * math.cos(ang), y + r * math.sin(ang), z1 - length * t)
        if prev:  # бруски продлены на полпроволоки: витки без щелей на сгибах
            d = _mul(_norm(_sub(p, prev)), wire / 2)
            C.bar(a, "metalS", _sub(prev, d), _add(p, d), wire, wire, bevel=0)
        prev = p


# Ярусы корпуса (cx, cy, ширина, глубина, срез угла) и их высоты: верх шире низа
TIERS = (
    ((0.0, 0.15, 1.56, 1.06, 0.14), -0.02, 0.45),  # «таз» — узкий, перед утоплен
    ((0.0, 0.03, 1.84, 1.54, 0.16), 0.42, 1.12),  # живот со стеклом
    ((0.0, 0.03, 2.0, 1.66, 0.18), 1.1, 1.74),  # пасть, щека
    ((0.0, 0.03, 2.16, 1.78, 0.2), 1.72, 2.32),  # глаза, плечи
)


def _cabinet(a):
    """Корпус в координатах корпуса: ярусы, пояса, крышка, горб, вывеска-бровь, бока, плечи."""
    for (cx, cy, w, d, cut), z0, z1 in TIERS:
        a.prism("red", *C.octa((cx, cy), w, d, z0, z1, cut=cut))
    _band(a, "teal", TIERS[1][0], 0.03, 0.12, 0.4, 0.47)
    _band(a, "teal", TIERS[2][0], 0.03, 0.12, 1.07, 1.13)
    _band(a, "teal", TIERS[3][0], 0.03, 0.12, 1.69, 1.75)
    a.prism("teal", *C.octa((0.0, 0.03), 2.24, 1.86, 2.3, 2.4, cut=0.22))  # крышка

    # горб сзади: два яруса выше крышки, на спине — решётка
    a.prism("red", *C.octa((0.0, 0.6), 1.9, 0.9, 1.5, 2.55, cut=0.2))
    a.prism("red", *C.octa((0.0, 0.61), 1.44, 0.74, 2.53, 2.72, cut=0.16))
    a.frame("teal", _rect(-0.6, 0.6, 1.68, 2.36), 0.06, 1.0, 1.12, axis="y")
    a.box("dark", -0.55, 0.55, 1.02, 1.08, 1.73, 2.31, bevel=0)
    for k in range(5):
        z = 1.8 + k * 0.11
        a.box("metal", -0.55, 0.55, 1.04, 1.1, z - 0.025, z + 0.025, bevel=0.006)

    # вывеска-бровь: бирюзовый короб нависает над глазами, жёлтый неон с картинками сладостей (без текста)
    base = a.transform
    a.transform = base @ C.tilt((0.0, -0.86, 2.41), "X", 6.0)
    a.box("teal", -1.1, 1.1, -1.2, -0.62, 2.2, 2.62)
    a.box("neonSign", -1.0, 1.0, -1.25, -1.18, 2.26, 2.56, bevel=0.01)
    C.disc(a, "candyP", -0.62, 2.41, 0.11, -1.3, -1.23, axis="y", bevel=0.008)  # леденец
    C.bar(a, "candyP", (-0.62, -1.265, 2.3), (-0.62, -1.265, 2.18), 0.03, 0.03, bevel=0)
    a.box("candy", -0.2, 0.2, -1.3, -1.23, 2.36, 2.46, bevel=0.008)  # батончик
    a.box("candyB", -0.26, -0.2, -1.29, -1.24, 2.35, 2.47, bevel=0)
    a.box("candyB", 0.2, 0.26, -1.29, -1.24, 2.35, 2.47, bevel=0)
    C.disc(a, "candyG", 0.62, 2.41, 0.1, -1.3, -1.23, axis="y", bevel=0.008)  # монетка-конфета
    C.disc(a, "candyB", 0.62, 2.41, 0.05, -1.32, -1.29, axis="y", bevel=0)
    a.transform = base

    # бока: рёбра вентиляции на ярусе пасти, вмятины на животе (разные слева и справа)
    for s in (1, -1):
        a.box("dark", s * 0.97, s * 1.03, -0.5, 0.55, 1.18, 1.66, bevel=0)
        for k in range(4):
            z = 1.22 + k * 0.115
            a.box("metal", s * 0.99, s * 1.1, -0.46, 0.51, z, z + 0.055, bevel=0.008)
        # плечо: стальная ось, из неё растёт рука
        C.disc(a, "metal", SHOULDER[2], SHOULDER[1], 0.32, min(s * 1.0, s * 1.26), max(s * 1.0, s * 1.26),
               axis="x")
    for (x0, x1), (zc, yc, r) in (((0.89, 0.95), (0.78, 0.35, 0.17)), ((0.89, 0.94), (0.6, -0.3, 0.11)),
                                  ((-0.95, -0.89), (0.85, -0.1, 0.2))):
        C.disc(a, "redD", zc, yc, r, x0, x1, axis="x")
    for s, y0, y1, z0, z1 in ((1, 0.1, 0.45, 0.55, 0.64), (-1, -0.35, 0.05, 0.98, 0.9)):
        C.bar(a, "metal", (s * 0.935, y0, z0), (s * 0.935, y1, z1), 0.04, 0.025, bevel=0)

    # шарнир лотка-челюсти: бирюзовые проушины из корпуса под нижней губой (низ утоплен в верх рамки стекла
    # z 1.01…1.08, зад — в ярусы на 0.1) и стальные заглушки оси снаружи; втулки лотка входят в проушины
    hx, hy, hz = HINGE
    for s in (1, -1):
        u0, u1 = HINGE_LUG
        a.box("teal", hx + s * u0, hx + s * u1, -1.06, -0.7, 1.05, 1.23)
        # заглушка оси: восьмигранник вдоль x, торец выступает из проушины на 0.04
        a.prism("metal", C.ngon(hz, hy, 0.04, 8), min(hx + s * 0.57, hx + s * 0.63), max(hx + s * 0.57, hx + s * 0.63),
                axis="x")

    # «таз»: тёмно-бирюзовая решётка спереди, гнездо провода сзади, шары тазобедренных суставов снизу
    a.box("tealD", -0.6, 0.6, -0.43, -0.35, 0.05, 0.37)
    for z in (0.12, 0.2, 0.28):
        a.box("dark", -0.5, 0.5, -0.45, -0.42, z - 0.025, z + 0.025, bevel=0)
    C.disc(a, "metal", 0.3, 0.18, 0.12, 0.64, 0.76, axis="y")
    for s in (1, -1):
        C.ball(a, "metal", (s * HIP_X, HIP_C[1], HIP_C[2]), 0.24, n=4)

    # спина живота: решётка компрессора
    a.frame("teal", _rect(-0.62, 0.62, 0.52, 1.0), 0.06, 0.74, 0.88, axis="y")
    a.box("dark", -0.57, 0.57, 0.76, 0.84, 0.57, 0.95, bevel=0)
    for k in range(6):
        x = -0.45 + k * 0.18
        a.box("metal", x - 0.025, x + 0.025, 0.8, 0.86, 0.57, 0.95, bevel=0.006)


def _face(a):
    """Морда в координатах корпуса: глаза-монетоприёмники, пасть-лоток, щека-панель, стекло-живот."""
    # глаза: бирюзовый ободок монетоприёмника, белок, зрачок-монета с тёмной обводкой, смотрит на игрока
    for s in (1, -1):
        ex = MOUTH_X + s * EYE_SEP / 2
        inward = -s  # к центру морды
        C.disc(a, "teal", ex, EYE_Z, 0.27, -0.98, -0.76, axis="y", sy=0.92)
        C.disc(a, "white", ex, EYE_Z, 0.22, -1.02, -0.96, axis="y", sy=0.95, bevel=0.008)
        px, pz = ex + inward * 0.35 * 0.08, EYE_Z - 0.3 * 0.08
        C.disc(a, "dark", px, pz, 0.14, -1.04, -1.0, axis="y", bevel=0)
        C.disc(a, "gold", px, pz, 0.115, -1.055, -1.035, axis="y", bevel=0.006)
        C.disc(a, "goldD", px, pz, 0.08, -1.065, -1.05, axis="y", bevel=0)
        C.disc(a, "gold", px, pz, 0.05, -1.075, -1.06, axis="y", bevel=0)
        a.box("glint", px - 0.085, px - 0.04, -1.085, -1.07, pz + 0.035, pz + 0.08, bevel=0)

    # пасть-ухмылка без зубов: бирюзовая губа-кольцо, за ней тёмная ниша (стенки, задняя стенка, глотка);
    # в глубине ниши с верхнего края свисают серые пружины-спирали (передний край губы y = −0.97, ниша до −0.87)
    def smile(sx, sz, dz=0.0):
        return [(MOUTH_X + x * sx, MOUTH_Z + z * sz + dz) for x, z in SMILE]

    hole = smile(1.0, 1.0)
    _ring(a, "teal", hole, _offset(hole, LIP), -0.97, -0.86)
    _ring(a, "mouthIn", _offset(hole, -0.012), _offset(hole, 0.03), -0.955, -0.85)  # стенки ниши
    a.extrude("mouthIn", _offset(hole, 0.02), -0.87, -0.76, axis="y")  # задняя стенка
    a.extrude("mouthD", smile(0.7, 0.6, -0.03), -0.89, -0.86, axis="y")
    for rx, length in SPRINGS:
        _spring(a, MOUTH_X + rx, -0.912, MOUTH_Z + _upper(rx) + 0.015, length)

    # щека: кнопочная панель справа от пасти (на +x) — рамка, табло без цифр, кнопки 2 × 5
    a.frame("teal", _rect(0.6, 0.9, 0.48, 1.62), 0.05, -0.94, -0.7, axis="y")
    a.box("panel", 0.63, 0.87, -0.9, -0.72, 0.51, 1.59)
    a.box("neonG", 0.65, 0.85, -0.93, -0.89, 1.42, 1.54, bevel=0.006)
    keys = ("neonPink", "neonCyan", "candyB")
    for i, x in enumerate((0.69, 0.81)):
        for k in range(5):
            z = 0.62 + k * 0.15
            a.box(keys[(i + k) % 3], x - 0.045, x + 0.045, -0.96, -0.88, z - 0.045, z + 0.045, bevel=0.01)

    # стекло-живот: глубокая бирюзовая рама, тёмное стекло, блики (спирали с батончиками — часть Coil)
    a.frame("teal",_rect(-0.82, 0.5, 0.48, 1.08, 0.06), 0.07, -0.98, -0.66, axis="y")
    a.box("glass", -0.78, 0.46, -0.78, -0.7, 0.52, 1.04, bevel=0)
    for x, z0, z1 in ((-0.52, 0.6, 0.98), (-0.38, 0.64, 0.86)):
        a.box("glassHi", x - 0.022, x + 0.022, -0.972, -0.958, z0, z1, bevel=0,
              matrix=C.tilt((x, -0.965, (z0 + z1) / 2), "Y", 28.0))


def _brow(a, s):
    """Бровь над глазом (s = +1 — левый, на +x): приподнятая дуга из двух брусков, вершина чуть ближе к центру
    морды — дружелюбный голодный азарт, не злость (внутренний конец не опущен)."""
    ex = MOUTH_X + s * EYE_SEP / 2
    inner, peak, outer = (ex - s * 0.24, -1.03, 2.09), (ex - s * 0.02, -1.03, 2.13), (ex + s * 0.28, -1.03, 2.07)
    C.bar(a, "brow", inner, peak, 0.08, 0.08)
    C.bar(a, "brow", peak, outer, 0.08, 0.08)


def _jaw(a):
    """Лоток-челюсть (откидывается вниз вокруг нижнего края пасти) и язык-батончик на нём: дно — тёмная бирюза,
    передний борт — бирюзовая дуга-улыбка с поднятыми уголками (весёлая ухмылка, не оскал).
    Дно (толщина 0.08 — не уходит в карты как накладка) заходит в борт на 0.05 и назад за ось — во втулки шарнира
    и под губу пасти; втулки на оси HINGE входят в проушины корпуса (см. _cabinet)."""
    x = MOUTH_X
    a.box("tealD", x - 0.5, x + 0.5, -1.32, -0.92, 1.07, 1.15)
    a.extrude("teal", [(x + u, z) for u, z in TRAY], -1.34, -1.27, axis="y")
    hx, hy, hz = HINGE
    for s in (1, -1):  # втулки шарнира: восьмигранник вершиной вверх (phase 0), без граней вдоль дна и проушины
        u0, u1 = HINGE_KNUCKLE
        a.prism("tealD", C.ngon(hz, hy, HINGE_R, 8, phase=0.0), min(hx + s * u0, hx + s * u1),
                max(hx + s * u0, hx + s * u1), axis="x")
    a.transform = a.transform @ C.tilt((x + 0.08, -1.14, 1.24), "Z", -10.0)
    a.box("candy", x - 0.06, x + 0.22, -1.38, -0.9, 1.2, 1.28)
    a.box("white", x - 0.065, x + 0.225, -1.14, -1.08, 1.195, 1.285, bevel=0)
    a.box("candyB", x - 0.08, x + 0.24, -1.46, -1.38, 1.215, 1.265, bevel=0)


def _coil(a, phase):
    """Две спирали за стеклом (вдоль x) с батончиками в кармашках; phase — поворот спирали (°)."""
    x0, x1, pitch, r, yc = -0.72, 0.4, 0.22, 0.075, -0.87
    for row, zc in enumerate((0.66, 0.9)):
        turns = (x1 - x0) / pitch
        n = int(turns * 8)
        prev = None
        for i in range(n + 1):
            t = i / n
            ang = math.radians(phase) + 2 * math.pi * turns * t
            p = (x0 + (x1 - x0) * t, yc + r * math.sin(ang), zc + r * math.cos(ang))
            if prev:
                C.bar(a, "metal", prev, p, 0.03, 0.03, bevel=0)
            prev = p
        shift = (phase / 360.0) * pitch % pitch  # спираль крутится — батончики едут к краю
        wraps = ("candy", "candyG", "candyP", "candyB")
        for k in range(int(turns)):
            x = x0 + pitch * (k + 0.5) + shift
            if x < x1 - 0.06:
                a.box(wraps[(k + row) % 4], x - 0.045, x + 0.045, -0.93, -0.81, zc - 0.1, zc + 0.1, bevel=0.008)


def _tail(a, rig, bm):
    """Провод-хвост из гнезда на спине: свисает к полу, сворачивается петлёй у пяток и поднимает вилку
    (видна сзади, сбоку от ног); петля держит площадку в покое в пределах 3.7 × 3.7."""
    sway, lift = rig["tail"]
    s0, s1 = bm @ Vector((0.3, 0.72, 0.18)), bm @ Vector((0.32, 0.98, 0.0))
    y = s1.y
    pts = [s0, s1,
           Vector((0.38 + 0.4 * sway, y + 0.3, 0.1)),  # лёг на пол
           Vector((0.75 + 0.7 * sway, y + 0.62, 0.09 + 0.1 * lift)),  # петля назад-вбок
           Vector((1.08 + sway, y + 0.36, 0.09 + 0.15 * lift)),
           Vector((1.02 + sway, y + 0.06, 0.14 + 0.2 * lift)),  # петля вперёд
           Vector((0.95 + sway, y + 0.24, 0.44 + 0.5 * lift)),  # поднимается между ногой и рукой
           Vector((0.92 + 1.2 * sway, y + 0.42, 0.7 + 0.6 * lift))]
    C.tube(a, ["cord"], pts, 0.07)
    p3, p4 = pts[-2], pts[-1]
    d = (p4 - p3).normalized()
    a.transform = Matrix.Translation(p4) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    a.prism("plug", C.ngon(0, 0, 0.09, 8), -0.08, 0.04)
    a.box("plug", -0.13, 0.13, -0.09, 0.09, 0.02, 0.28)
    for x in (-0.065, 0.065):
        a.box("metal", x - 0.018, x + 0.018, -0.035, 0.035, 0.26, 0.44, bevel=0.006)
    a.transform = None


def _thigh(a, hip, knee):
    _limb(a, "red", hip, knee, (0.29, 0.27, 0.24))
    _seg(a, "teal", _lerp(hip, knee, 0.78), _lerp(hip, knee, 0.86), 0.26)


def _shin(a, knee, ankle):
    k = Vector(knee)
    C.ball(a, "red", k, 0.25, n=4)
    C.disc(a, "metal", k.z, k.y, 0.17, k.x - 0.32, k.x + 0.32, axis="x")  # ось колена видна сбоку
    _limb(a, "redD", knee, ankle, (0.21, 0.23, 0.25))  # голень расширяется к ступне, как тумба
    _seg(a, "teal", _lerp(knee, ankle, 0.14), _lerp(knee, ankle, 0.22), 0.235)


def _foot(a, ankle, pitch):
    """Ботинок на деревянном поддоне; pitch — наклон ступни (+ носок вверх)."""
    C.ball(a, "metal", Vector(ankle), 0.17, n=4)
    a.transform = Matrix.Translation(ankle) @ Matrix.Rotation(math.radians(-pitch), 4, "X")
    a.box("redD", -0.2, 0.2, -0.3, 0.22, -0.12, 0.1)
    for x in (-0.24, -0.08, 0.08, 0.24):  # доски
        a.box("wood", x - 0.065, x + 0.065, -0.66, 0.36, -0.18, -0.1)
    for y in (-0.56, -0.15, 0.26):  # бруски
        a.box("woodD", -0.33, 0.33, y - 0.08, y + 0.08, -0.32, -0.17)
    a.transform = None


def _fist(a, elbow, wrist, s):
    """Кулак-монетница: стальной ящик, бирюзовая манжета, серые костяшки спереди-снизу, большой палец внутрь,
    монета сбоку."""
    d = (Vector(wrist) - Vector(elbow)).normalized()
    _seg(a, "teal", Vector(wrist) - d * 0.07, Vector(wrist) + d * 0.05, 0.24)  # манжета
    fx, fy, fz = frame(tuple(-d))  # те же оси, что у fist_low (низ кулака на z = 0)
    w = Vector(wrist)
    a.transform = Matrix(((fx[0], fy[0], fz[0], w.x), (fx[1], fy[1], fz[1], w.y), (fx[2], fy[2], fz[2], w.z),
                          (0.0, 0.0, 0.0, 1.0)))
    a.box("metalD", -0.27, 0.27, -0.25, 0.25, -0.5, -0.03)
    for x in (-0.195, -0.065, 0.065, 0.195):
        a.box("metal", x - 0.058, x + 0.058, -0.31, -0.1, -0.6, -0.36)
    a.box("metal", -s * 0.35, -s * 0.25, -0.24, -0.02, -0.42, -0.2)
    C.disc(a, "gold", -0.27, 0.0, 0.12, min(s * 0.25, s * 0.31), max(s * 0.25, s * 0.31), axis="x", bevel=0.006)
    a.box("dark", -0.14, 0.14, -0.27, -0.24, -0.16, -0.12, bevel=0)
    a.transform = None


def _candy_fx(a, rig, bm):
    """Батончики, вылетающие из пасти на бегу (обёртки без надписей)."""
    mouth = bm @ Vector((MOUTH_X + 0.08, -1.4, 1.25))
    for off, rz, rx, key in rig["candy"]:
        a.transform = (Matrix.Translation(mouth + Vector(off)) @ Matrix.Rotation(math.radians(rz), 4, "Z")
                       @ Matrix.Rotation(math.radians(rx), 4, "X"))
        a.box(key, -0.2, 0.2, -0.06, 0.06, -0.09, 0.09)
        a.box("white", -0.06, 0.06, -0.065, 0.065, -0.095, 0.095, bevel=0)
        for x0, x1 in ((-0.27, -0.2), (0.2, 0.27)):
            a.box("candyB", x0, x1, -0.025, 0.025, -0.1, 0.1, bevel=0)
    a.transform = None


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    _cabinet(a)
    _face(a)


def _arm_upper(a, shoulder, elbow):
    C.ball(a, "metal", Vector(shoulder), 0.26, n=4)
    _hose(a, shoulder, elbow, 0.21, 9)


def _arm_lower(a, elbow, wrist):
    C.ball(a, "metal", Vector(elbow), 0.22, n=4)
    _hose(a, elbow, wrist, 0.19, 8)


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov) в коллекции Concept текущей сцены."""
    rig = rig_pose(pose)
    col = _collection()
    bm = _body_matrix(rig)
    hinge = HINGE  # ось лотка-челюсти — нижний край пасти
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", bm, _body)
    add("BrowL", bm, _brow, 1)
    add("BrowR", bm, _brow, -1)
    add("Jaw", bm @ C.tilt(hinge, "X", rig["jaw"]), _jaw)
    add("Coil", bm, _coil, rig["coil"])
    add("Tail", None, _tail, rig, bm)
    for side, s in (("L", 1), ("R", -1)):
        hip, knee, ankle, pitch = rig["leg"][side]
        add("Thigh" + side, None, _thigh, hip, knee)
        add("Shin" + side, None, _shin, knee, ankle)
        add("Foot" + side, None, _foot, ankle, pitch)
        sh, elbow, wrist = rig["arm"][side]
        add("ArmUpper" + side, None, _arm_upper, sh, elbow)
        add("ArmLower" + side, None, _arm_lower, elbow, wrist)
        add("Fist" + side, None, _fist, elbow, wrist, s)
    if rig["candy"]:
        add("Candy", None, _candy_fx, rig, bm)

    objects = [C.finish(a, col, glow=2.5) for a in arts]
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": rig["joints"], "eye": rig["eye"], "stats": {"tris": tris, "parts": len(arts)}}
