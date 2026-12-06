"""Концепт Э3, зона 1 «Свалка», пачка 4 (D78, D90, D91): «Ковш-тираннозавр» (JunkScoopRex, Epic) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног и плеч для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Epic зоны 1): тираннозавр — старый жёлтый экскаватор. v4 (дизайнер, D91:
«спереди динозавр, а не робот»): корпус наклонён, как у рекса, голова горизонтально и вытянута вперёд длинной мордой,
глаза-бугры и надбровья сверху у затылка, ноздри на кончике морды. Нижняя челюсть — хромированный ковш экскаватора
(признак Epic Свалки D91: одна крупная хромовая деталь, цветом в карте, без свечения): боковые щёки ковша выше дна,
режущая кромка, четыре тупых зуба внутри пасти — за кромкой, под верхней челюстью (перед глазами ничего не торчит).
Шея — короткая стрела с гидроцилиндрами; на спине — пустая кабина экскаватора, за ней выхлопная труба; толстый хвост
сужается ступенями D39, по верху — гребень из звеньев гусеницы, на конце — небольшой противовес с полосами «осторожно».
Ноги — мощные бёдра с гидроцилиндрами, ступни — гусеничные тележки с тремя когтями; маленькие передние лапки —
гидрозахваты с двумя пальцами.
Гэг «выгрузка» (такт тишины, поза gag): шея и голова кланяются, ковш-челюсть откидывается вниз и высыпает из пасти
горсть хлама (комья земли, банка, гайка — эффект Dump, в модель не входит), хвост задирается, лапки вытянуты вперёд
«вуаля», прищур довольный. Угол ковша в гэге ограничен (45°): задний край ковша не заходит в шею.

Части — отдельные объекты (будущие Motor6D): Body, Neck, Head, Jaw, Brow, Tail1, Tail2, ArmUpperL, ArmUpperR + ноги
2 × (Thigh + Shin + Foot) = 15. Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб вперёд (как у
динозавров: бедро вперёд-вниз, голень назад-вниз), ступня-гусеница в покое плоская.
Не финальная модель: без запекания и экспорта; модель для игры строит scripts/blender/pilot_prod/build.py по
PROD_SPEC (внизу). Договор модуля — scripts/blender/pilot/run.py.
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

# Фаски в концепте — только на крупных деталях (как у пачек 2–3): в модели фасок нет, счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkScoopRex"
NAME_RU = "Ковш-тираннозавр"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — тираннозавр, собранный из старого жёлтого экскаватора. Нижняя челюсть — ковш: "
    "хромированный, с боковыми щёками выше дна, режущей кромкой и четырьмя тупыми зубьями внутри пасти (за кромкой, "
    "под верхней челюстью). Верх головы — жёлтый капот ярусами D39, длинная морда вперёд. Шея — короткая стрела с "
    "гидроцилиндрами, на спине — кабина экскаватора (пустая), за ней выхлопная труба.",
    "v4 (дизайнер, D91: «спереди динозавр, а не робот»): корпус наклонён, как у рекса; голова горизонтально и "
    "вытянута вперёд, глаза-бугры и надбровья сверху у затылка, ноздри на кончике морды; зубья ковша — внутри пасти "
    "(в v3 торчали перед мордой); маленькие передние лапки под шеей; толстый хвост сужается ступенями от корпуса, "
    "противовес на конце — небольшой, по ширине хвоста. Гидроцилиндры с боков головы убраны (читались роботом).",
    "Признак Epic Свалки (D91): одна крупная хромовая деталь — ковш-челюсть (светлый хром цветом в карте, без "
    "свечения и неона); видна спереди (под мордой во всю ширину) и сбоку (весь низ головы). Прочий металл — мелкий и "
    "темнее: штоки, пальцы, когти.",
    "Силуэт: сбоку — длинная горизонтальная линия «голова — шея — наклонный корпус — толстый хвост», над спиной кабина "
    "и труба, ноги «Z» (бедро вперёд, голень назад) на гусеничных тележках. Спереди — широкая морда торцом, глаза "
    "сверху, под мордой — хромированный ковш, по бокам — маленькие лапки. Сзади — хвост, сужающийся к противовесу с "
    "косыми полосами (без надписей и знаков).",
    "Морда и эмоция: в покое — добродушный и гордый: глаза с белком и бликом в жёлтых буграх, надбровья-гребни, "
    "румянец на капоте, ковш чуть приоткрыт — видно розовый язык. Зубья тупые, при закрытой пасти почти не видны.",
    "Ноги: двуногое по шаблону D78 — Thigh (мощное бедро, гидроцилиндр снаружи, болт-колено) + Shin (голень со "
    "шлангом) + Foot (гусеничная тележка: лента, рама, катки, три когтя). Колено вперёд, как у динозавров. "
    "Лапки — ArmUpperL/R (по одной части: плечо, шток, захват из двух пальцев).",
    "Бег: тяжёлый бег вприпрыжку (2 шага/с), корпус наклонён вперёд, голова держится ровно, ковш приоткрыт, лапки "
    "машут вразнобой, хвост качается; run_a — контакт, run_b — перенос (колено высоко).",
    "Гэг (такт тишины перед раскрытием, поза gag; движутся Neck, Head, Jaw, Tail1/2, ArmUpperL/R): «выгрузка» — шея "
    "и голова кланяются, ковш откидывается на 45° (дальше задний край ковша заходит в шею) и высыпает горсть хлама, "
    "хвост задирается, лапки вытянуты вперёд «вуаля», прищур довольный. Хлам (комья земли, банка, гайка, кучка) — "
    "гэг-эффект Dump, в модель не входит; в игре — пыль (Puffs) и грохот.",
    "Вид глазами (pov = run_a): EyeCam перед кончиком морды на высоте ноздрей — своего тела в кадре нет (D79). "
    "POV_PITCH 9°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Neck ← Body, Head ← Neck, Jaw ← Head (палец ковша), Brow ← Head, "
    "Tail1 ← Body, Tail2 ← Tail1, ArmUpperL/R ← Body + ноги ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin = 15 "
    "(в пределе 10–25). Dump — эффект, не часть.",
    "Модерация и оригинальность: людей (кабина пустая, окна тёмные), черепов и костей (это не скелет — живой жёлтый "
    "«экскаватор»), оружия, надписей, цифр, марок техники и логотипов нет; полосы противовеса — без знаков. "
    "Не похож на известных роботов-динозавров и игрушки-трансформеры: нет брони, пушек и робо-лица; это ковш с глазами.",
]
PALETTE = {
    "paint": "F2B227",  # жёлтая краска экскаватора (кольца D39)
    "paintD": "D18A1A",  # нижние ярусы, рамы, противовес
    "metalC": "DDE3EA",  # хромированный ковш — признак Epic (D91)
    "metalCD": "AEB7C3",  # щёки ковша (хром в тени)
    "steel": "B9C1CC",  # штоки, пальцы, когти, катки (мельче и темнее хрома ковша)
    "steelD": "5A6270",  # режущая кромка, износные полосы
    "tooth": "8E98A6",  # зубья ковша (тёмная сталь)
    "iron": "3A3F48",  # корпуса цилиндров, решётки, крыша кабины, гребень
    "rubber": "2A282E",  # гусеница, шланги
    "glass": "4F7FA3",  # окна кабины (тёмные: внутри никого)
    "rust": "A4532A",  # заплатка из ржавого листа
    "stripe": "26262C",  # полосы «осторожно» на противовесе
    "brow": "B8701A",  # надбровья (краска темнее)
    "white": "FFFDF4",
    "dark": "231816",
    "glint": "FFFFFF",
    "mouth": "4A1C26",
    "tongue": "FF8FA3",
    "cheek": "FF9C8A",
    "vent": "2B2530",  # ноздри
    "dirt": "6B4A2E",  # хлам из ковша (гэг-эффект)
    "can": "C9B8A0",  # банка (гэг-эффект)
}
RINGS = {"paint"}

# ── Размеры (стады; K = 1) ────────────────────────────────────────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.1, 1.78))  # центр корпуса (эллипсоид ярусами)
BODY_R = (0.68, 0.74, 0.5)
BODY_TILT = 12.0  # корпус передом вверх, как у рекса
PIVOT = Vector((0.0, 0.15, 1.6))  # точка наклона корпуса в позах
NECK_BASE = Vector((0.0, -0.3, 2.0))
NECK_TOP = Vector((0.0, -0.42, 2.36))
HEAD_P = Vector((0.0, -0.45, 2.3))  # шея → голова
JAW_HINGE = Vector((0.0, -0.62, 2.12))  # палец ковша
# Верхняя челюсть-капот в плане (x, y): морда уже у кончика, затылок шире
SNOUT = [(-0.3, -1.75), (0.3, -1.75), (0.42, -1.55), (0.46, -0.6), (0.38, -0.42), (-0.38, -0.42), (-0.46, -0.6),
         (-0.42, -1.55)]
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.27, -1.0, 2.7, 0.16
LID_MAX = 1 / 3
# Ковш сбоку, точки (z, y) выпуклых профилей: дно ковша (пасть) ниже щёк — щёки закрывают рот сбоку
BUCKET = [(2.05, -0.6), (2.05, -1.74), (1.98, -1.8), (1.78, -1.62), (1.72, -1.15), (1.78, -0.72), (1.98, -0.6)]
CHEEK = [(2.17, -0.6), (2.17, -1.7), (1.98, -1.82), (1.76, -1.63), (1.7, -1.15), (1.76, -0.7), (1.98, -0.58)]
SHOULDER = (0.42, -0.42, 1.72)  # x — наружу × сторона
TAIL_C = Vector((0.0, 0.62, 1.78))
TAIL2_C = Vector((0.0, 1.2, 1.77))
EYE_CAM = (0.0, -1.95, 2.45)
POV_PITCH = 9.0
POV_LENS = 14.0

# Ноги: бедро в низу корпуса, колено вперёд
HIP_X, HIP_Y, HIP_Z = 0.4, 0.25, 1.35
THIGH, SHIN = 0.72, 0.72
ANK = 0.27
SOLE_PTS = [(-0.6, -0.27), (0.2, -0.27)]  # (y, z) низа гусеницы от лодыжки
TOE = (-0.7, -0.15)
TOE_YAW = 8.0

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём корпуса, pitch — наклон (+ вперёд), neck / head — наклон шеи и головы (+ вниз)°, jaw — раскрытие
# ковша°, lid — веко, look — взгляд, pupil — зрачок, brow — (подъём, наклон к середине: + довольный, − хитрый),
# tail — (хвост, конец)° (+ вверх), arms — (L, R) подъём лапки вперёд°, legs — {сторона: (сдвиг лодыжки по y от
# бедра, высота лодыжки, угол стопы°)}, dump — гэг-эффект «хлам из ковша»
_STAND = {"L": (0.12, ANK, 0.0), "R": (0.12, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "neck": 0.0, "head": 0.0, "jaw": 8.0, "lid": 0.1, "look": (0.0, -0.1),
             "pupil": 0.56, "brow": (0.0, 0.03), "tail": (4.0, 2.0), "arms": (15.0, 15.0), "legs": _STAND,
             "dump": False},
    "run_a": {"lift": -0.05, "pitch": 8.0, "neck": -5.0, "head": -5.0, "jaw": 16.0, "lid": 0.0, "look": (0.0, 0.1),
              "pupil": 0.52, "brow": (0.02, 0.03), "tail": (10.0, 6.0), "arms": (-25.0, 40.0),
              "legs": {"R": (-0.35, ANK + 0.02, 15.0), "L": (0.5, 0.42, -35.0)}, "dump": False},
    "run_b": {"lift": 0.08, "pitch": 5.0, "neck": -3.0, "head": -4.0, "jaw": 8.0, "lid": 0.0, "look": (0.0, 0.1),
              "pupil": 0.52, "brow": (0.02, 0.03), "tail": (-4.0, -6.0), "arms": (30.0, -15.0),
              "legs": {"R": (0.1, ANK, 0.0), "L": (-0.2, 0.68, 20.0)}, "dump": False},
    # гэг «выгрузка»: поклон, ковш откинут на 45° (больше — задний край ковша в шее), хлам сыплется, хвост вверх
    "gag": {"lift": -0.03, "pitch": 6.0, "neck": 8.0, "head": 10.0, "jaw": 45.0, "lid": 0.15, "look": (0.0, -0.5),
            "pupil": 0.5, "brow": (0.02, 0.04), "tail": (20.0, 10.0), "arms": (55.0, 55.0),
            "legs": {"L": (0.05, ANK, 0.0), "R": (0.2, ANK, 0.0)}, "dump": True},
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
    a = _Part(f"{ID}_{name}", ring_z0=BODY_C.z)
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


def _clip(poly, y0, y1):
    """Выпуклый многоугольник (x, y), обрезанный полосой y0 ≤ y ≤ y1."""
    def cut(pts, keep, yv):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            if keep(p):
                out.append(p)
            if keep(p) != keep(q):
                t = (yv - p[1]) / (q[1] - p[1])
                out.append((p[0] + t * (q[0] - p[0]), yv))
        return out
    return cut(cut(poly, lambda p: p[1] >= y0, y0), lambda p: p[1] <= y1, y1)


def _within(a, m, fn):
    """Детали fn() в дополнительном преобразовании m (поверх Art.transform)."""
    base = a.transform
    a.transform = base @ m
    try:
        fn()
    finally:
        a.transform = base


BODY_M = C.tilt(BODY_C, "X", -BODY_TILT)


# ── Корпус: капот, кабина, выхлоп ─────────────────────────────────────────────────────────────────────────────


def _body(a):
    def tilted():
        C.blob(a, "paint", tuple(BODY_C), *BODY_R, n=6)
        for s in (1, -1):
            # решётка радиатора на боку: тёмная плита и три жёлтые планки
            x0, x1 = sorted((s * 0.62, s * 0.695))
            a.box("iron", x0, x1, 0.15, 0.5, 1.66, 1.92, bevel=0)
            for k in range(3):
                z = 1.7 + k * 0.08
                x2, x3 = sorted((s * 0.69, s * 0.715))
                a.box("paintD", x2, x3, 0.17, 0.48, z, z + 0.035, bevel=0)
        # заплатка из ржавого листа на левом (ближнем) боку, два болта по верхнему краю
        a.box("rust", 0.64, 0.69, -0.32, -0.04, 1.64, 1.88, bevel=0)
        for y in (-0.27, -0.09):
            a.box("steel", 0.685, 0.705, y - 0.022, y + 0.022, 1.82, 1.865, bevel=0)
        a.prism("paintD", S.octagon(-0.48, 0.48, -0.32, 0.6, 0.15), BODY_C.z - 0.54, BODY_C.z - 0.4)  # брюхо

    _within(a, BODY_M, tilted)
    # кабина экскаватора на спине (стоит ровно): жёлтая рама, тёмные окна, крыша-козырёк; внутри никого
    a.box("paint", -0.36, 0.36, 0.05, 0.55, 2.0, 2.62)
    a.box("glass", -0.28, 0.28, 0.02, 0.06, 2.3, 2.56, bevel=0)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.35, s * 0.38))
        a.box("glass", x0, x1, 0.12, 0.48, 2.3, 2.56, bevel=0)
    a.box("iron", -0.42, 0.42, 0.0, 0.6, 2.61, 2.68, bevel=0)  # крыша
    # выхлопная труба за кабиной справа, колпачок наискось
    C.disc(a, "iron", -0.22, 0.68, 0.06, 1.9, 2.78, n=8)
    a.box("steel", -0.3, -0.14, 0.62, 0.76, 2.77, 2.81, bevel=0, matrix=C.tilt((-0.22, 0.68, 2.79), "X", 18.0))


# ── Шея-стрела ────────────────────────────────────────────────────────────────────────────────────────────────


def _neck(a):
    C.tube(a, "paint", [tuple(NECK_BASE + Vector((0.0, 0.03, -0.1))), tuple(NECK_TOP)], 0.27, n=8)
    a.prism("paintD", S.octagon(-0.33, 0.33, -0.66, -0.06, 0.1), 2.12, 2.26)  # воротник-ступень
    for s in (1, -1):
        C.bar(a, "iron", (s * 0.27, -0.27, 2.08), (s * 0.27, -0.36, 2.3), 0.12, 0.12, bevel=0)  # гидроцилиндр
        C.bar(a, "steel", (s * 0.27, -0.35, 2.28), (s * 0.27, -0.4, 2.42), 0.05, 0.05, bevel=0)  # шток


# ── Голова: длинная морда, глаза сверху, ковш ─────────────────────────────────────────────────────────────────


def _head(a, p):
    # капот ярусами D39: челюсть-морда, ступень, затылок с глазами (задние грани не совпадают)
    a.prism("paint", SNOUT, 2.2, 2.42)
    a.prism("paint", _clip(S._inset(SNOUT, 0.04), -1.62, 2.0), 2.4, 2.58)
    a.prism("paint", S.octagon(-0.4, 0.4, -1.0, -0.5, 0.1), 2.56, 2.72)
    a.box("mouth", -0.36, 0.36, -1.66, -0.55, 2.18, 2.21, bevel=0)  # нёбо — видно, когда ковш открыт
    for s in (1, -1):
        x0, x1 = sorted((s * 0.08, s * 0.18))
        a.box("vent", x0, x1, -1.56, -1.48, 2.575, 2.595, bevel=0)  # ноздри на кончике морды
        x0, x1 = sorted((s * 0.2, s * 0.36))
        a.box("cheek", x0, x1, -1.26, -1.12, 2.575, 2.592, bevel=0)  # румянец на капоте
    # глаза-бугры сверху у затылка: жёлтое гнездо, белок, зрачок, блик, веко
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "paint", x, EYE_Z, EYE_R + 0.04, EYE_Y, EYE_Y + 0.28, axis="y")
        C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=p["pupil"], depth=0.05, lid=p["lid"],
                    lid_key="paint")


def _brow(a, b):
    """Надбровья (часть Brow) — гребни над глазами-буграми, как у тираннозавра; dz > 0 — внутренние концы выше."""
    raise_, dz = b
    for s in (1, -1):
        z = EYE_Z + EYE_R + 0.07 + raise_
        C.bar(a, "brow", (s * 0.47, EYE_Y + 0.1, z), (s * 0.08, EYE_Y + 0.1, z + dz), 0.26, 0.09)


def _jaw(a):
    """Ковш-челюсть (хром — признак Epic): дно-пасть, щёки выше дна, кромка, тупые зубья внутри пасти, язык."""
    a.prism("metalC", BUCKET, -0.44, 0.44, axis="x")
    for s in (1, -1):
        x0, x1 = sorted((s * 0.42, s * 0.49))
        a.prism("metalCD", CHEEK, x0, x1, axis="x")
    a.box("steelD", -0.47, 0.47, -1.84, -1.74, 1.86, 2.06, bevel=0)  # режущая кромка
    for x in (-0.33, -0.12, 0.12, 0.33):  # зубья за кромкой, под верхней челюстью
        a.box("tooth", x - 0.06, x + 0.06, -1.76, -1.62, 2.0, 2.1, bevel=0)
        a.box("tooth", x - 0.04, x + 0.04, -1.74, -1.65, 2.09, 2.14, bevel=0)
    a.box("mouth", -0.4, 0.4, -1.6, -0.68, 2.04, 2.065, bevel=0)
    a.box("tongue", -0.18, 0.18, -1.35, -0.8, 2.055, 2.09, bevel=0)
    for s in (1, -1):  # износные полосы по дну ковша
        for (z0, y0), (z1, y1) in zip(BUCKET[3:6], BUCKET[4:7]):
            C.bar(a, "steelD", (s * 0.25, y0, z0 - 0.01), (s * 0.25, y1, z1 - 0.01), 0.1, 0.05, bevel=0)
    C.disc(a, "steel", JAW_HINGE.z, JAW_HINGE.y, 0.07, -0.52, 0.52, n=8, axis="x")  # палец ковша


# ── Толстый хвост и противовес ────────────────────────────────────────────────────────────────────────────────


def _tail1(a):
    a.prism("paint", S.octagon(-0.44, 0.44, 1.48, 2.06, 0.14), 0.5, 0.95, axis="y")
    a.prism("paint", S.octagon(-0.36, 0.36, 1.54, 2.0, 0.12), 0.92, 1.25, axis="y")
    for y, z in ((0.6, 2.03), (0.78, 2.03), (0.98, 1.97), (1.12, 1.97)):  # гребень из звеньев гусеницы
        a.box("iron", -0.11, 0.11, y, y + 0.11, z, z + 0.1, bevel=0)


def _tail2(a):
    """Конец хвоста и небольшой противовес по его ширине; сзади косые полосы «осторожно»."""
    a.prism("paint", S.octagon(-0.28, 0.28, 1.6, 1.94, 0.1), 1.18, 1.5, axis="y")
    a.prism("paintD", S.octagon(-0.31, 0.31, 1.56, 1.98, 0.12), 1.48, 1.76, axis="y")
    a.box("iron", -0.09, 0.09, 1.26, 1.36, 1.92, 2.0, bevel=0)
    for x in (-0.13, 0.13):
        C.bar(a, "stripe", (x - 0.08, 1.765, 1.66), (x + 0.08, 1.765, 1.9), 0.03, 0.06, bevel=0)


# ── Лапки-захваты ─────────────────────────────────────────────────────────────────────────────────────────────


def _arm(a, s):
    x, y, z = s * SHOULDER[0], SHOULDER[1], SHOULDER[2]
    C.bar(a, "paint", (x, y + 0.05, z + 0.03), (x, y - 0.26, z - 0.22), 0.18, 0.18)
    C.bar(a, "steel", (x, y - 0.22, z - 0.19), (x, y - 0.38, z - 0.36), 0.08, 0.08, bevel=0)
    a.box("paintD", x - 0.08, x + 0.08, y - 0.46, y - 0.33, z - 0.46, z - 0.33, bevel=0)  # кисть
    for f in (-1, 1):
        C.bar(a, "steel", (x + f * 0.05, y - 0.42, z - 0.42), (x + f * 0.06, y - 0.6, z - 0.46), 0.05, 0.06,
              bevel=0)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    aa = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - aa * aa, 0.0))
    pole = Vector((0.0, pole_y, 0.0))
    pole = (pole - dn * pole.dot(dn)).normalized()
    return hip + dn * aa + pole * h, ankle


def _seg(p0, p1):
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _thigh(a, length, s):
    a.prism("paint", S.octagon(-0.25, 0.25, -0.27, 0.27, 0.09), -length * 0.55, 0.15)
    a.prism("paintD", S.octagon(-0.17, 0.17, -0.17, 0.17, 0.06), -length + 0.04, -length * 0.5)
    C.disc(a, "iron", s * 0.3, 0.02, 0.075, -0.46, -0.05, n=8)  # гидроцилиндр бедра
    C.disc(a, "steel", s * 0.3, 0.02, 0.035, -length + 0.06, -0.44, n=6)
    C.disc(a, "steel", -length, 0.0, 0.1, -0.34, 0.34, n=8, axis="x")  # болт-колено


def _shin(a, length):
    a.prism("paint", S.octagon(-0.15, 0.15, -0.14, 0.14, 0.05), -length + 0.04, -0.04)
    C.bar(a, "rubber", (0.0, 0.15, -0.1), (0.0, 0.15, -length + 0.12), 0.06, 0.06, bevel=0)  # шланг


def _foot(a):
    """Гусеничная тележка: резиновая лента, жёлтая рама, катки, грунтозацепы сверху, три стальных когтя спереди."""
    C.ball(a, "steel", (0.0, 0.0, 0.0), 0.1, n=3)  # лодыжка
    a.box("paintD", -0.12, 0.12, -0.12, 0.1, -0.16, -0.02, bevel=0)
    a.prism("rubber", S.octagon(-0.27, -0.03, -0.62, 0.22, 0.1), -0.2, 0.2, axis="x")
    for s in (1, -1):
        x0, x1 = sorted((s * 0.19, s * 0.23))
        a.prism("paintD", S.octagon(-0.22, -0.08, -0.52, 0.12, 0.04), x0, x1, axis="x")
        for y in (-0.42, 0.02):
            x2, x3 = sorted((s * 0.225, s * 0.255))
            C.disc(a, "steel", -0.15, y, 0.055, x2, x3, n=8, axis="x", bevel=0)
    for y in (-0.5, -0.36):
        a.box("iron", -0.21, 0.21, y, y + 0.06, -0.05, -0.01, bevel=0)
    for k in (-1, 0, 1):
        a.box("steel", k * 0.12 - 0.04, k * 0.12 + 0.04, -0.74, -0.58, -0.2, -0.1, bevel=0)


# ── Гэг-эффект ────────────────────────────────────────────────────────────────────────────────────────────────


def _dump(a, lip, ground):
    """Хлам сыплется из ковша (в игре — пыль Puffs): комья земли, банка, гайка, кучка на земле."""
    lip = Vector(lip)
    for (dx, dy, dz), r in (((0.05, -0.12, -0.15), 0.12), ((-0.16, -0.2, -0.45), 0.11), ((0.12, -0.26, -0.85), 0.1)):
        C.blob(a, "dirt", tuple(lip + Vector((dx, dy, dz))), r, r * 0.9, r * 0.8, n=3)
    c = lip + Vector((0.2, -0.22, -0.32))
    C.bar(a, "can", tuple(c), tuple(c + Vector((0.08, -0.06, -0.16))), 0.13, 0.13, bevel=0)  # банка
    n = lip + Vector((-0.1, -0.28, -0.66))
    C.disc(a, "steel", n.x, n.z, 0.07, n.y - 0.025, n.y + 0.025, n=6, axis="y", bevel=0)  # гайка
    C.blob(a, "dirt", (lip.x, lip.y - 0.3, ground), 0.36, 0.3, 0.16, n=3, z0=ground)  # кучка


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
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(PIVOT, "X", p["pitch"])
    mn = mb @ C.tilt(NECK_BASE, "X", p["neck"])
    mh = mn @ C.tilt(HEAD_P, "X", p["head"])
    mj = mh @ C.tilt(JAW_HINGE, "X", p["jaw"])
    t1, t2 = p["tail"]
    mt1 = mb @ C.tilt(TAIL_C, "X", t1)
    mt2 = mt1 @ C.tilt(TAIL2_C, "X", t2)
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN, -1.0)  # колено вперёд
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

    add("Body", g @ mb, _body)
    add("Neck", g @ mn, _neck)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mj, _jaw)
    add("Brow", g @ mh, _brow, p["brow"])
    add("Tail1", g @ mt1, _tail1)
    add("Tail2", g @ mt2, _tail2)
    joints = []
    for (side, s), raise_ in zip((("L", 1), ("R", -1)), p["arms"]):
        sh = Vector((s * SHOULDER[0], SHOULDER[1], SHOULDER[2]))
        add("ArmUpper" + side, g @ mb @ C.tilt(sh, "X", -raise_), _arm, s)
        joints.append((f"shoulder_{side}", tuple(g @ mb @ sh)))

    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH, s)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]
    model_parts = len(arts)
    if p["dump"]:
        lip = mj @ Vector((0.0, -1.8, 2.0))  # режущая кромка ковша
        add("Dump", g, _dump, tuple(lip), ground)  # гэг-эффект, не часть модели

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Dump"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали): корпус —
# PIVOT, шея — NECK_BASE, голова — HEAD_P, ковш — JAW_HINGE (палец), хвост — TAIL_C и TAIL2_C. Брови — «in» (ось
# утоплена в голову). Лапки ArmUpperL/R и ноги — по именам и суставам shoulder_* / hip_* (build.py сам). Dump — эффект.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.PIVOT), "spine"),
        "Neck": ("Body", "sway", ("local", lambda m: m.NECK_BASE), "neck"),
        "Head": ("Neck", "head", ("local", lambda m: m.HEAD_P), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # хромированный ковш на пальце
        "Brow": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
        "Tail1": ("Body", "tail", ("local", lambda m: m.TAIL_C), "tail"),
        "Tail2": ("Tail1", "tail", ("local", lambda m: m.TAIL2_C), "tail"),  # конец хвоста с противовесом
    },
}
