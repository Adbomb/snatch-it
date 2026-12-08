"""Концепт Э3, зона 2 «Барахолка», пачка 1 (D94): «Проклятый телевизор» (CursedTV, Common) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку EyeCam.
Идея (docs/MONSTER_PLAN.md §4, таблица Барахолки, D94 «находка оживает»): сам ламповый телевизор — тело и характер,
не зверь в костюме. Пузатый оранжевый корпус со скруглёнными углами и горбом кинескопа сзади, выпуклый экран —
лицо: два зелёных «люминофорных» глаза с косым взглядом, веки-шторки (хитрый прищур), кривая ухмылка и розовый
язык, который высовывается из плоской картинки наружу. Справа — панель с ручками-крутилками и прорезями динамика.
Сверху — антенны-уши с красными шариками на концах, сзади — провод-хвост с вилкой, снизу — две тонкие мебельные
ножки с коленями (латунные наконечники, красные резиновые «калоши»).
От пилота «Автомат-пожиратель» (тоже коробка на двух ногах) отличается силуэтом и характером: широкий и низкий, без
рук, тонкие ножки, антенны буквой V, хвост с вилкой; не громила, а хитрец.
Гэг «работаю без розетки»: хвост-провод взлетает из-за спины и показывает камере вилку — телевизор никуда не
включён; он подмигивает одним глазом и показывает язык, ручка каналов щёлкает, антенна встаёт торчком.
Свечения нет (Common): экран и лицо — цвет в карте, не Neon.

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body, BrowL, BrowR (веки-шторки), Tongue, Knob,
EarL, EarR (антенны), Tail1, Tail2 (провод и вилка) + ноги 2 × (Thigh + Shin + Foot) = 15 (ориентир двуногого ≈ 14).
Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб вперёд. 1 единица = 1 стад × K.
Точки вращения для будущих SPECS: BODY_C, EAR_PIV, KNOB_C, TONGUE_C, TAIL_BASE.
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

# Фаски в концепте — только на крупных деталях (как у существ Свалки): в модели фасок нет, счёт треугольников на
# листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "CursedTV"
NAME_RU = "Проклятый телевизор"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея (D94, «находка оживает»): сам ламповый телевизор с барахолки — тело и характер, не зверь в костюме. "
    "«Проклятый» = хитрый и озорной: работает, хотя никуда не включён, и дразнится. Узнаётся с первого взгляда: "
    "оранжевый корпус, выпуклый экран, две крутилки, антенны, провод с вилкой.",
    "Силуэт: широкий и низкий пузатый корпус со срезанными углами (пояс шире верха и низа), сзади горб кинескопа "
    "двумя ярусами — сбоку профиль старого телевизора; сверху антенны буквой V с красными шариками на концах "
    "(уши: одна торчит, другая отвисла), сзади вниз свисает провод-хвост, кончик с вилкой загнут вбок и виден "
    "спереди у нижнего угла корпуса; снизу — две тонкие ножки. "
    "Не похож на «Автомат-пожиратель»: тот высокий горбатый громила с руками до земли, этот — толстяк на тонких "
    "ножках без рук.",
    "Морда и эмоция: лицо прямо на выпуклом экране (три ступени стекла) — два зелёных глаза со светлым белком и "
    "тёмным зрачком косятся в сторону, веки-шторки цвета экрана с зелёной кромкой (части BrowL/BrowR: прищур, "
    "моргание, подмигивание) опущены ровно, но неодинаково — хитрый прищур, не хмурость; кривая ухмылка (правый уголок выше), в ней тёмно-зелёная "
    "щель рта, из которой наружу торчит розовый язык (часть Tongue: настоящий, объёмный, из плоской картинки). "
    "Зубов нет, оскала нет; лицо мультяшное, не человеческое.",
    "Ноги: двуногое по шаблону D78 — Thigh (оранжевое гнездо и деревянная ножка) + Shin (кремовое колено-шарик, "
    "мебельная ножка клином, латунный наконечник) + Foot (красная резиновая «калоша»); колено сгибается вперёд; "
    "ноги видны ≈ 0.27 роста.",
    "Бег: семенит на тонких ножках (2 шага/с). run_a — контакт: правая нога вытянута вперёд на пятку, левая "
    "толкается носком сзади, корпус наклонён вперёд, антенны прижаты назад, провод с вилкой летит следом, язык "
    "набок; run_b — перенос: опорная нога под телом, маховая коленом вперёд-вверх, корпус выше, антенны и хвост "
    "качнулись.",
    "Гэг (такт тишины, поза gag; движутся Tail1/Tail2, BrowR, Tongue, Knob, EarL): «работаю без розетки» — "
    "хвост-провод взлетает из-за спины и показывает вилку над плечом (вот она, никуда не включена), телевизор "
    "косится на неё, подмигивает другим глазом и высовывает язык; ручка каналов щёлкает, антенна встаёт торчком. "
    "Без свечения, вспышек и помех (Common).",
    "Вид глазами (pov = run_a): EyeCam между глаз перед стеклом экрана — в кадре только дорога (чистый экран D79). "
    "POV_PITCH 9°, POV_LENS 14 мм (камера игры).",
    "Цвет: оранжевый корпус с кольцами D39, тёмно-оранжевые кромка, цоколь и горб; тёмная рамка экрана и панель, "
    "тёмно-фиолетовое стекло, салатовое лицо, кремовые ручки и вилка, красные шарики антенн и калоши, орех и латунь ножек. "
    "Экран не светится — цвет в карте.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, логотипов и цифр нет (на панели ни шкалы, ни "
    "марки); не человек с телевизором вместо головы (нет туловища и рук — телевизор целиком и есть существо) и не "
    "известные мультяшные телевизоры (нет рук-манипуляторов, глаз на стебельках, лица-смайлика из пикселей); "
    "наконечники антенн — шарики (не стрелы и не рога), вилка — с двумя латунными штырями (не ладонь); без жути и "
    "крови.",
    "Части и родители: Body ← Root; BrowL, BrowR, Tongue, Knob, EarL, EarR ← Body; Tail1 ← Body, Tail2 ← Tail1; "
    "ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin. Всего 15 (в пределе 10–25). Глаза, рот, маленькая ручка, "
    "решётки и горб — часть Body.",
]
PALETTE = {
    "body": "E0782C",  # оранжевый корпус (кольца D39)
    "side": "B85A1E",  # кромка корпуса, цоколь, горб кинескопа, гнёзда ножек (кольца D39)
    "bezel": "2B2B33",  # рамка экрана, панель ручек, задняя крышка, основание антенн
    "screen": "1B1530",  # стекло экрана — тёмно-фиолетовое, не светится
    "screenL": "2C2350",  # верхняя ступень стекла чуть светлее: выпуклость читается
    "face": "9CFF4A",  # салатовое лицо: ободки глаз, ухмылка, кромка век
    "faceD": "3E8F2A",  # щель рта
    "white": "EFFFD6",  # белки глаз (с зеленцой — картинка на экране)
    "dark": "15161C",  # зрачки, указатели ручек
    "glint": "FFFFFF",  # блики глаз и стекла
    "tongue": "F07A8C",  # язык
    "tongueD": "D85A70",  # ложбинка языка
    "knob": "F2E2C4",  # ручки-крутилки, колени, втулка провода
    "knobD": "CDB98F",  # основание ручки, прорези динамика
    "horn": "E53935",  # шарики на концах антенн и калоши
    "metal": "8E98A6",  # нижнее колено антенны, шарниры
    "metalL": "D3DAE2",  # верхнее колено антенны
    "metalB": "D9A441",  # латунные наконечники ножек, штыри вилки
    "wood": "8A5A34",  # мебельные ножки
    "cord": "4B4658",  # провод-хвост
    "plug": "F2E2C4",  # корпус вилки
}
RINGS = {"body", "side"}

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
BZ0, BZ1 = 1.15, 2.9  # низ и верх корпуса
BW = 1.2  # полуширина корпуса
FRONT, BACK = -0.72, 0.5  # лицевая панель и задняя стенка корпуса
BODY_C = Vector((0.0, 0.0, 1.3))  # точка наклона корпуса
# Экран (рамка) и лицо на нём; справа от экрана — панель ручек
SX0, SX1, SZ0, SZ1 = -1.04, 0.46, 1.4, 2.66
CX = (SX0 + SX1) / 2  # середина лица по x
SCREEN_STEPS = ((0.08, -0.82, "screen"), (0.2, -0.9, "screen"), (0.36, -0.96, "screenL"))  # (отступ, перёд, цвет)
EYE_DX, EYE_Z = 0.33, 2.2
EYE_RIM, EYE_R, EYE_LID = 0.26, 0.2, 0.29  # ободок, белок, веко-шторка
EYE_Y = -1.0  # лицевая плоскость белка
LID_Y0, LID_Y1 = -1.14, -1.04  # веко перед глазом
LID_SLANT = 2.0  # наклон кромки века°: почти ровно (круг 1: 8° читались хмурыми бровями — злой, а не хитрый)
TONGUE_X = CX - 0.05
TONGUE_C = Vector((TONGUE_X, -0.9, 1.6))  # корень языка в щели рта
KNOB_C = Vector((0.81, -0.8, 2.33))  # ось ручки каналов
EAR_PIV = (0.15, 0.05, 3.0)  # шарнир антенны (x — наружу ×сторона)
EAR_LEN = 1.4
TAIL_BASE = Vector((0.0, 1.12, 1.88))  # втулка провода на задней крышке
TAIL_L1 = 1.05  # длина первого звена провода
TAIL_L2 = 0.78  # провод второго звена до вилки (вилка — ещё 0.56)
POV_PITCH = 9.0
POV_LENS = 14.0
EYE_CAM = Vector((CX, -1.26, EYE_Z))  # EyeCam: между глаз, перед стеклом и языком

# Ноги: бедро в цоколе корпуса; колено вперёд
HIP_X, HIP_Y, HIP_Z = 0.5, 0.0, 1.22
THIGH, SHIN = 0.52, 0.62
ANK = 0.14  # лодыжка над землёй, когда нога стоит
SOLE_PTS = [(-0.44, -0.14), (0.16, -0.14)]  # (y, z) низа калоши от лодыжки
TOE = (-0.42, -0.1)
TOE_YAW = 8.0  # носки врозь

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём корпуса, pitch — наклон (+ экран вниз), roll — крен (+ к левому боку, +x), yaw — поворот°,
# lids — {сторона: доля закрытия века} (≥ 0.85 — глаз зажмурен «^»), look — взгляд, tongue — (втянут, свис°, вбок°),
# knob — поворот ручки каналов°, ears — {сторона: (наружу°, назад°)}, tail — (направление Tail1, направление Tail2)
# в осях корпуса, legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, угол стопы φ° + носок вверх)}
_STAND = {"L": (0.0, ANK, 0.0), "R": (0.0, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "yaw": 0.0, "lids": {"L": 0.34, "R": 0.5},
             "look": (0.6, -0.1), "tongue": (0.2, 0.0, 0.0), "knob": 0.0,
             "ears": {"L": (26.0, 4.0), "R": (40.0, 10.0)},
             "tail": ((0.5, 0.6, -0.6), (0.72, 0.1, 0.18)), "legs": _STAND},
    # контакт: правая нога вперёд на пятку, левая толкается сзади носком; корпус вперёд, антенны назад, хвост следом
    "run_a": {"lift": -0.04, "pitch": 10.0, "roll": 0.0, "yaw": 0.0, "lids": {"L": 0.26, "R": 0.26},
              "look": (0.0, -0.2), "tongue": (0.02, 10.0, 24.0), "knob": 0.0,
              "ears": {"L": (20.0, 40.0), "R": (24.0, 46.0)},
              "tail": ((0.0, 0.85, 0.5), (0.1, 0.6, 0.8)),
              "legs": {"R": (-0.5, ANK + 0.03, 16.0), "L": (0.5, 0.3, -40.0)}},
    # перенос: правая под телом, левая коленом вперёд-вверх; корпус выше, антенны и хвост качнулись
    "run_b": {"lift": 0.1, "pitch": 6.0, "roll": 0.0, "yaw": 0.0, "lids": {"L": 0.26, "R": 0.26},
              "look": (0.0, -0.2), "tongue": (0.06, 4.0, -18.0), "knob": 0.0,
              "ears": {"L": (26.0, 26.0), "R": (18.0, 32.0)},
              "tail": ((0.12, 0.8, 0.6), (-0.12, 0.8, 0.6)),
              "legs": {"R": (0.05, ANK, 0.0), "L": (-0.3, 0.55, 12.0)}},
    # гэг: хвост показывает вилку над левым плечом, взгляд на неё, правый глаз подмигивает, язык наружу, ручка щёлк
    "gag": {"lift": 0.03, "pitch": -5.0, "roll": 5.0, "yaw": 0.0, "lids": {"L": 0.1, "R": 1.0},
            "look": (0.75, 0.6), "tongue": (0.0, 14.0, 0.0), "knob": 130.0,
            "ears": {"L": (-4.0, 0.0), "R": (48.0, 6.0)},
            "tail": ((0.55, 0.15, 0.82), (0.25, -0.5, 0.83)), "legs": _STAND},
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
    a = _Part(f"{ID}_{name}", ring_z0=2.0)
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


def _frame(origin, d, hint):
    """Оси звена: начало в origin, локальная +z по d, локальная +x — hint, выровненный поперёк d."""
    z = Vector(d).normalized()
    x = Vector(hint)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


# ── Корпус ────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    # пузатый корпус: коробка со срезанными углами, пояс шире, спереди кромка, снизу цоколь
    a.prism("body", S.octagon(-BW, BW, BZ0, BZ1, 0.28), FRONT, BACK, axis="y")
    a.prism("body", S.octagon(-BW - 0.1, BW + 0.1, 1.42, 2.62, 0.24), -0.56, 0.36, axis="y")
    a.frame("side", S.octagon(-BW - 0.05, BW + 0.05, BZ0 - 0.05, BZ1 + 0.05, 0.3), 0.13, -0.86, -0.68, axis="y",
            bevel=0)
    a.box("side", -0.95, 0.95, -0.5, 0.36, BZ0 - 0.1, BZ0 + 0.04)
    # горб кинескопа сзади двумя ярусами, задняя крышка с решёткой и втулкой провода
    a.prism("side", S.octagon(-0.96, 0.96, 1.42, 2.74, 0.3), BACK - 0.02, 0.8, axis="y")
    a.prism("side", S.octagon(-0.68, 0.68, 1.62, 2.56, 0.26), 0.78, 1.02, axis="y")
    a.prism("bezel", S.octagon(-0.5, 0.5, 1.74, 2.44, 0.14), 1.0, 1.1, axis="y")
    for z in (2.1, 2.2, 2.3):
        a.box("side", -0.34, 0.34, 1.08, 1.13, z - 0.025, z + 0.025, bevel=0)
    C.disc(a, "knob", TAIL_BASE.x, TAIL_BASE.z, 0.13, 1.08, 1.16, n=8, axis="y", bevel=0)
    # решётки вентиляции на боках пояса
    for s in (1, -1):
        for z in (2.22, 2.38):
            x0, x1 = sorted((s * (BW + 0.08), s * (BW + 0.13)))
            a.box("bezel", x0, x1, -0.3, 0.2, z - 0.035, z + 0.035, bevel=0)
    # основание антенн
    C.disc(a, "bezel", 0.0, EAR_PIV[1], 0.3, BZ1 - 0.02, BZ1 + 0.12, n=8)
    _screen(a, p)
    _panel(a)


def _screen(a, p):
    """Рамка, выпуклое стекло ступенями и лицо: глаза, ухмылка, щель рта, блик."""
    a.frame("bezel", S.octagon(SX0, SX1, SZ0, SZ1, 0.22), 0.1, -0.84, -0.7, axis="y", bevel=0)
    for inset, front, key in SCREEN_STEPS:
        a.prism(key, S.octagon(SX0 + inset, SX1 - inset, SZ0 + inset, SZ1 - inset, 0.16), front, -0.7, axis="y")
    a.box("glint", SX0 + 0.14, SX0 + 0.36, -0.845, -0.81, 2.5, 2.55, bevel=0)  # блик стекла в углу
    a.box("glint", SX0 + 0.14, SX0 + 0.19, -0.845, -0.81, 2.36, 2.46, bevel=0)
    for s in (1, -1):
        x = CX + s * EYE_DX
        C.disc(a, "face", x, EYE_Z, EYE_RIM, EYE_Y - 0.03, -0.88, n=8, axis="y", bevel=0)
        C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.05)
    # кривая ухмылка: три отрезка, правый уголок выше; под серединой — щель рта
    pts = [(-0.4, 1.84), (-0.22, 1.68), (0.1, 1.66), (0.38, 1.88)]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        C.bar(a, "face", (CX + x0, -0.96, z0), (CX + x1, -0.96, z1), 0.16, 0.07, bevel=0)
    slot = [(CX - 0.2, 1.67), (CX + 0.1, 1.65), (CX + 0.06, 1.53), (CX - 0.14, 1.53)]
    a.prism("faceD", slot, -0.99, -0.88, axis="y", bevel=0)


def _panel(a):
    """Панель справа от экрана: маленькая ручка громкости и прорези динамика (ручка каналов — часть Knob)."""
    a.prism("bezel", S.octagon(0.56, 1.06, SZ0, SZ1, 0.1), -0.8, -0.7, axis="y")
    C.disc(a, "knob", KNOB_C.x, 1.93, 0.13, -0.9, -0.78, n=8, axis="y", bevel=0)
    a.box("dark", KNOB_C.x - 0.02, KNOB_C.x + 0.02, -0.92, -0.89, 1.94, 2.04, bevel=0)
    for z in (1.52, 1.6, 1.68):
        a.box("knobD", 0.66, 0.96, -0.83, -0.78, z - 0.02, z + 0.02, bevel=0)


def _knob(a):
    """Ручка каналов (часть Knob): основание, крутилка и указатель; крутится вокруг своей оси."""
    C.disc(a, "knobD", KNOB_C.x, KNOB_C.z, 0.26, -0.84, -0.78, n=8, axis="y", bevel=0)
    C.disc(a, "knob", KNOB_C.x, KNOB_C.z, 0.2, -0.96, -0.8, n=8, axis="y", bevel=0)
    a.box("dark", KNOB_C.x - 0.03, KNOB_C.x + 0.03, -0.985, -0.95, KNOB_C.z + 0.02, KNOB_C.z + 0.19, bevel=0)


def _clip(pts, zline):
    """Выпуклый многоугольник (x, z), от которого остаётся часть выше прямой z = zline(x)."""
    out = []
    for i, pt in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        dp, dq = pt[1] - zline(pt[0]), q[1] - zline(q[0])
        if dp >= 0:
            out.append(pt)
        if (dp >= 0) != (dq >= 0):
            t = dp / (dp - dq)
            out.append((pt[0] + t * (q[0] - pt[0]), pt[1] + t * (q[1] - pt[1])))
    return out


def _brow(a, s, lid):
    """Веко-шторка (часть BrowL / BrowR): кусок цвета экрана съезжает на глаз сверху, по кромке — зелёная черта.
    lid ≥ 0.85 — глаз закрыт целиком, на веке весёлая дужка «^» (подмигивание)."""
    x = CX + s * EYE_DX
    full = C.ngon(x, EYE_Z, EYE_LID)
    if lid >= 0.85:
        a.prism("screen", full, LID_Y0, LID_Y1, axis="y", bevel=0)
        C.closed_eye(a, (x, LID_Y0, EYE_Z - 0.02), 0.36, key="face")
        return
    top = EYE_LID * math.cos(math.pi / 8)
    zc = EYE_Z + top - 2 * top * lid
    k = math.tan(math.radians(LID_SLANT))

    def zline(u):
        return zc + k * s * (u - x)

    a.prism("screen", _clip(full, zline), LID_Y0, LID_Y1, axis="y", bevel=0)
    hw = min(math.sqrt(max(EYE_LID ** 2 - (zc - EYE_Z) ** 2, 0.01)), EYE_LID) * 0.9
    C.bar(a, "face", (x - hw, LID_Y0 + 0.02, zline(x - hw)), (x + hw, LID_Y0 + 0.02, zline(x + hw)), 0.07, 0.04,
          bevel=0)


def _tongue(a):
    """Язык (часть Tongue): плоская доска из щели рта и свисающий кончик; в покое втянут — торчит один кончик."""
    a.box("tongue", TONGUE_X - 0.1, TONGUE_X + 0.1, -1.24, -0.6, 1.57, 1.63, bevel=0)
    a.box("tongue", TONGUE_X - 0.1, TONGUE_X + 0.1, -1.32, -1.22, 1.44, 1.63, bevel=0)
    a.box("tongueD", TONGUE_X - 0.015, TONGUE_X + 0.015, -1.335, -1.31, 1.48, 1.6, bevel=0)


def _ear(a):
    """Антенна-ухо в своих осях (вверх по +z от шарнира): два колена и красный наконечник-шарик."""
    a.prism("metal", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.03), -0.06, 0.08, bevel=0)  # шарнир
    C.disc(a, "metal", 0.0, 0.0, 0.05, 0.06, 0.6, n=6, bevel=0)
    C.disc(a, "metal", 0.0, 0.0, 0.065, 0.56, 0.63, n=6, bevel=0)
    C.disc(a, "metalL", 0.0, 0.0, 0.033, 0.62, 1.1, n=6, bevel=0)
    # круг 1: красный конус на стержне читался стрелой или дротиком — наконечник круглый, как у комнатной антенны
    C.ball(a, "horn", (0.0, 0.0, EAR_LEN - 0.13), 0.13, n=3)


def _tail1(a):
    """Первое звено провода (оси звена: вдоль +z), чуть провисает."""
    C.tube(a, "cord", [(0.0, 0.0, 0.0), (0.0, 0.07, TAIL_L1 * 0.5), (0.0, 0.0, TAIL_L1)], 0.07, n=6)


def _tail2(a):
    """Второе звено: провод, муфта и вилка — кремовый корпус и два штыря (разнесены по локальной x)."""
    a.prism("cord", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.035), -0.08, 0.08, bevel=0)  # сустав провода
    C.tube(a, "cord", [(0.0, 0.0, 0.0), (0.0, -0.06, TAIL_L2 * 0.5), (0.0, 0.0, TAIL_L2)], 0.065, n=6)
    C.disc(a, "cord", 0.0, 0.0, 0.1, TAIL_L2 - 0.04, TAIL_L2 + 0.08, n=6, bevel=0)
    # круг 1: кремовая вилка со светлыми штырями сзади читалась ладошкой с пальцами — корпус крупнее и ступенькой,
    # штыри тонкие латунные
    a.prism("plug", S.octagon(-0.21, 0.21, -0.13, 0.13, 0.06), TAIL_L2 + 0.06, TAIL_L2 + 0.26, bevel=0)
    a.prism("plug", S.octagon(-0.16, 0.16, -0.1, 0.1, 0.05), TAIL_L2 + 0.24, TAIL_L2 + 0.34, bevel=0)
    for x in (-0.09, 0.09):
        a.box("metalB", x - 0.024, x + 0.024, -0.035, 0.035, TAIL_L2 + 0.32, TAIL_L2 + 0.56, bevel=0)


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
    """Бедро: оранжевое гнездо ножки у цоколя и деревянный стержень до колена."""
    a.prism("side", S.octagon(-0.17, 0.17, -0.17, 0.17, 0.06), -0.32, 0.08, bevel=0)
    a.prism("wood", S.octagon(-0.115, 0.115, -0.115, 0.115, 0.04), -length + 0.02, -0.3, bevel=0)


def _shin(a, length):
    """Голень: кремовое колено-шарик, мебельная ножка клином и латунный наконечник."""
    C.ball(a, "knob", (0.0, 0.0, 0.0), 0.13, n=3)
    a.frustum("wood", (-0.06, 0.06, -0.06, 0.06), (-0.105, 0.105, -0.105, 0.105), -length + 0.16, -0.04, bevel=0)
    a.prism("metalB", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.028), -length + 0.02, -length + 0.2, bevel=0)


def _foot(a):
    """Красная резиновая «калоша»: подошва и носок-ступенька; низ — на z = −0.14."""
    a.prism("metalB", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), -0.06, 0.07, bevel=0)  # сустав лодыжки
    a.prism("horn", S.octagon(-0.18, 0.18, -0.44, 0.16, 0.08), -0.14, -0.04, bevel=0)
    a.prism("horn", S.octagon(-0.14, 0.14, -0.4, -0.08, 0.06), -0.06, 0.03, bevel=0)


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
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Z", p["yaw"]) @ C.tilt(BODY_C, "Y", p["roll"])
          @ C.tilt(BODY_C, "X", p["pitch"]))
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN, -1.0)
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

    add("Body", g @ mb, _body, p)
    for side, s in (("L", 1), ("R", -1)):
        add("Brow" + side, g @ mb, _brow, s, p["lids"][side])
    retract, droop, swing = p["tongue"]
    add("Tongue", g @ mb @ Matrix.Translation((0.0, retract, 0.0)) @ C.tilt(TONGUE_C, "Z", swing)
        @ C.tilt(TONGUE_C, "X", droop), _tongue)
    add("Knob", g @ mb @ C.tilt(KNOB_C, "Y", p["knob"]), _knob)
    for side, s in (("L", 1), ("R", -1)):
        out, back = p["ears"][side]
        piv = Vector((s * EAR_PIV[0], EAR_PIV[1], EAR_PIV[2]))
        add("Ear" + side, g @ mb @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(s * out), 4, "Y")
            @ _rx(-back), _ear)
    d1, d2 = p["tail"]
    hint1 = (0.0, 0.0, 1.0) if abs(Vector(d1).normalized().z) < 0.9 else (1.0, 0.0, 0.0)
    m1 = _frame(TAIL_BASE, d1, hint1)
    add("Tail1", g @ mb @ m1, _tail1)
    add("Tail2", g @ mb @ _frame(m1 @ Vector((0.0, 0.0, TAIL_L1)), d2, (1.0, 0.0, 0.0)), _tail2)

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
    eye = tuple(g @ mb @ EYE_CAM)  # EyeCam между глаз, перед стеклом и языком
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Body",  # лицо на экране корпуса
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "BrowL": ("Body", "brow", ("in", 0.1, ("bbox", 0.5, 0.5, 0.5)), None),  # веки-шторки экрана
        "BrowR": ("Body", "brow", ("in", 0.1, ("bbox", 0.5, 0.5, 0.5)), None),
        "Tongue": ("Body", "tongue", ("local", lambda m: tuple(m.TONGUE_C)), None),
        "Knob": ("Body", "knob", ("local", lambda m: tuple(m.KNOB_C)), None),  # ручка каналов (ось y, clips_rig SPIN)
        "EarL": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # антенны-уши
        "EarR": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail1": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),  # провод от втулки
        "Tail2": ("Tail1", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),  # провод с вилкой
    },
}
