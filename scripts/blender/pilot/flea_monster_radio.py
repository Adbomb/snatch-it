"""Концепт Э3, зона 2 «Барахолка», пачка 1 (D94): «Монстр-радио» (MonsterRadio, Common) — ожившая вещь, четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (D94, docs/MONSTER_PLAN.md §4, №28): находка Барахолки ожила — это не зверь в костюме радио, а сам
красный ретро-приёмник (цвета и детали прежней находки art_flea.monster_radio): корпус — тело, два динамика — глаза,
шкала настройки со стрелкой — нос, решётка динамика внизу — рот без зубов, нижняя часть корпуса — тяжёлая челюсть
с прикусом (хлопает), ручка для переноски на боковых шарнирах откинута вперёд и лежит над глазами одной сплошной
бровью, телескопическая антенна сзади — хвост, золотые ручки настройки по бокам — уши, клавиши сверху, сзади —
задняя стенка с прорезями. От бульдога — только приземистая стойка враскоряку и тяжёлая челюсть: морды, носа-кнопки,
шерсти и ушей нет (в Свалке уже два бульдога — Тостер и Машинка).
Гэг «ловит волну» (поза gag): антенна-хвост щёлкает вверх стрункой, ручка-бровь откидывается вверх (удивление),
стрелка шкалы улетает в край, челюсть отваливается — из пасти звук. Кольца звука и ноты — отдельный объект Fx
(эффект игры), в модель и в счёт треугольников не идёт.

Ноги — шаблон D78 четвероногого (кинематика как у Тостера-бульдога): передние Upper + Lower + Paw (сгиб вперёд),
задние Thigh + Shin + Foot (сгиб назад); ножки консольного приёмника: красное бедро, колено — золотая ручка-кругляш,
кремовая голень, латунный башмак на резиновой подошве; расставлены враскоряку (SPLAY), подошва плоская.

Части — отдельные объекты (будущие Motor6D): Body, Jaw, Handle, Needle, Antenna + 12 частей ног = 17.
Масштаб K = 1.2: рост в покое ≈ 3.4 (корпус ≈ 2.5, выше — антенна), площадка ≈ 3.1 × 3.0; в гэге рост ≈ 3.9.
v2 (после 1-го рендера): зубы тупее (клинья читались акульими), бёдра не торчат из углов пояса, кольца звука
меньше пасти (большое кольцо закрывало челюсть).
v3 (D95, дизайнер): зубов и клыков нет — рот-решётка динамика между кремовыми губами, в покое приоткрыт («поёт»).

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
# (pilot_prod/build.py выключает их, рельеф — в запечённых нормалях), счёт треугольников листа близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "MonsterRadio"
NAME_RU = "Монстр-радио"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): красный ретро-приёмник с Барахолки ожил сам — корпус и есть тело, лицо прямо на "
    "передней стенке. Не зверь в костюме: морды, шерсти, носа-кнопки и звериных ушей нет. От бульдога — только "
    "приземистая стойка враскоряку и тяжёлая нижняя челюсть с прикусом.",
    "Силуэт: спереди — широкий низкий ящик со срезанными углами на четырёх коротких ножках враскоряку, по бокам "
    "торчат круглые ручки настройки (уши), над глазами — сплошная перекладина ручки (бровь), сзади-сверху наискось "
    "торчит антенна с шариком. Сбоку — ящик с выдвинутой вперёд челюстью, вдоль верха — рычаг ручки от бокового "
    "шарнира к перекладине перед лбом, антенна-хвост назад. Сзади — стенка с прорезями, антенна, ножки.",
    "Морда и эмоция: шумный певун-ворчун, смешной, не страшный. Глаза — два динамика: кремовый ободок, тёмный "
    "диффузор, крупный белок со зрачком и бликом. Нос — шкала настройки в золотой рамке: риски без цифр и красная "
    "стрелка (часть Needle — дёргается, как нос). Рот — тёмная решётка динамика с рейками и золотым «язычком»-"
    "динамиком в глубине между кремовыми губами; зубов нет (D95: оскал не делаем) — рот приоткрыт, приёмник «поёт».",
    "Ручка-бровь (часть Handle): ручка для переноски на шарнирах по бокам корпуса, как у ведра; в покое откинута "
    "вперёд и лежит тёмной перекладиной на верхнем крае глаз (хмурый ворчун), на бегу прижимается ниже и "
    "подпрыгивает, в гэге откидывается вверх — «брови на лоб» и сразу читается как ручка приёмника.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* "
    "+ FootB* (сгиб назад). Это ножки консольного приёмника: красное бедро из корпуса, колено — золотая ручка-"
    "кругляш, кремовая голень, латунный башмак на резиновой подошве; расставлены наружу на 22°. Ноги ≈ 0.25 роста "
    "корпуса.",
    "Бег: тяжёлой рысью по диагоналям (FR+BL, затем FL+BR). run_a — контакт: правая передняя тянется вперёд, левая "
    "задняя под телом, другие отталкиваются носком; корпус ниже и клюёт вперёд, бровь-ручка прижата, антенна "
    "стелется назад, челюсть прикрыта; run_b — перенос: опорные под телом, маховые поджаты, корпус выше, челюсть "
    "хлопает (открыта), ручка подлетает, антенна мотается.",
    "Гэг «ловит волну» (такт тишины, поза gag): 1) антенна-хвост щёлкает вверх стрункой, стрелка шкалы улетает в "
    "край; 2) ручка-бровь откидывается вверх, глаза вверх; 3) челюсть отваливается, корпус чуть запрокинут — из "
    "пасти вырывается звук. Кольца звука и две ноты — объект Fx (эффект игры), в модели их нет. Рост в гэге ≤ 4.5.",
    "Вид глазами (pov = run_a): камера EyeCam между глаз перед перекладиной ручки; тело в кадр не попадает (D79: "
    "экран чистый). Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Низкая модель (Common ≈ 2 500 тр.): рейки решётки, риски шкалы, прорези задней стенки и боковые жалюзи — "
    "запечь в текстуру; клавиши — геометрией.",
    "Модерация и оригинальность: людей, черепов, оружия, логотипов нет; на шкале только риски — без цифр, букв и "
    "названий станций; зубов нет, рот — решётка динамика. Не похож на известных персонажей: это не "
    "магнитофон-робот и не мультяшное радио с лицом на шкале — красный ящик на ножках с ручкой-бровью и челюстью-"
    "ящиком; от Тостера-бульдога Свалки отличают динамики-глаза, рот-решётка без зубов, ручка, антенна и ножки приёмника.",
    "Частей (суставов) в будущей модели: Body, Jaw, Handle, Needle, Antenna + ноги 4 × 3 = 17 (в пределе 10–25). "
    "Родители: Jaw ← Body (ось x, jaw_hinge), Handle ← Body (ось x через боковые шарниры, handle_hinge), Needle ← "
    "Body (ось y, needle_pivot), Antenna ← Body (antenna_pivot); UpperF*/ThighB* ← Body, LowerF*/ShinB* ← "
    "Upper/Thigh (колено), PawF*/FootB* ← Lower/Shin (лодыжка). Ручки-уши и клавиши — в Body (не суставы).",
]
PALETTE = {
    "red": "D8352A",  # корпус, челюсть, бёдра (кольца D39) — цвет прежней находки
    "redD": "9E2420",  # верхняя ступень корпуса, утопленная панель клавиш
    "trim": "F2E2C4",  # кремовый пояс основания, губа, ободки динамиков, голени, клавиши
    "trimD": "C9B48C",  # задняя стенка
    "speaker": "2B2B33",  # диффузоры динамиков-глаз, прорези, жалюзи
    "grille": "3A2418",  # решётка-пасть (ткань динамика)
    "grilleL": "6B4630",  # рейки решётки
    "mouth": "1E1210",  # дно пасти на челюсти
    "gold": "F2C230",  # ручки настройки (уши), колени, рамка шкалы, башмаки
    "goldD": "C4901C",  # гребни ручек, «язычок»-динамик
    "dial": "FFE9A8",  # шкала-нос
    "tick": "5A4630",  # риски шкалы (без цифр)
    "needle": "E53935",  # стрелка шкалы, шарик антенны
    "metal": "B8C2CC",  # ручка для переноски, антенна
    "metalD": "7F8998",  # шарниры ручки, гнездо антенны
    "grip": "2B2B33",  # накладка ручки (бровь), колено антенны
    "rubber": "34343E",  # подошвы
    "white": "FFFDF4",  # белки глаз
    "dark": "15161C",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FFD84A",  # гэг-эффект: кольца звука и ноты (не часть модели)
}
RINGS = {"red"}  # кольца D39 — на красном корпусе, челюсти и бёдрах

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.2
ZB = 0.55  # низ красного корпуса в покое
TW, TD, TH = 1.05, 0.66, 1.4  # полуширина (x), полуглубина (y), высота корпуса; глубина 0.63 ширины
TOP = ZB + TH
BODY_C = Vector((0.0, 0.0, ZB + 0.6))  # точка наклона корпуса
EYE_X, EYE_Z, EYE_R = 0.58, ZB + 1.0, 0.25  # динамики-глаза: центр и радиус белка
DIAL_W, DIAL_Z0, DIAL_Z1 = 0.18, ZB + 0.68, ZB + 0.88  # шкала-нос
NEEDLE_PIVOT = Vector((0.0, -TD - 0.1, DIAL_Z0 + 0.02))
JW = 0.7  # полуширина челюсти и пасти
LIP_Z = ZB + 0.55  # низ верхней губы — верх пасти
JAW_TOP = ZB + 0.25  # верх челюсти (закрыта): между ним и губой видна решётка-рот
JAW_HINGE = Vector((0.0, -TD + 0.3, ZB + 0.12))  # челюсть откидывается вниз вокруг оси x
# Ручка для переноски: шарниры по бокам корпуса, плечо L; угол 0° — рычаги горизонтально вперёд, 90° — вверх
HANDLE_HINGE = Vector((0.0, 0.12, ZB + 1.0))
HANDLE_L = 1.06
ANT_PIVOT = Vector((0.0, TD - 0.14, TOP))  # антенна-хвост: гнездо на крышке у задней кромки
EYE_CAM = (0.0, -TD - 0.4, EYE_Z - 0.02)  # между глаз, перед перекладиной ручки
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.84, -0.32, 0.36, 0.34, True),
    "FR": (-0.84, -0.32, 0.36, 0.34, True),
    "BL": (0.84, 0.34, 0.38, 0.34, False),
    "BR": (-0.84, 0.34, 0.38, 0.34, False),
}
HIP_Z = ZB + 0.12
SPLAY = 22.0  # ножки враскоряку
FOOT_YAW = 14.0
FOOT_SOLE = [(0.08, -0.15), (-0.3, -0.15), (-0.33, -0.13)]  # (y, z) нижних точек башмака от лодыжки
TOE = (-0.3, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), jaw (° вниз), look, handle (° ручки вверх от «вперёд»), needle (° стрелки), antenna —
# (наклон назад°, мах вбок°), fx — гэг-эффект; legs — ("ik", y лодыжки, φ [, z, отведение]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "jaw": 9.0, "look": (0.0, -0.2), "handle": 16.0, "needle": -18.0,
        "antenna": (48.0, 0.0), "fx": False,
        "legs": {"FL": ("ik", -0.38, 0.0), "FR": ("ik", -0.38, 0.0), "BL": ("ik", 0.38, 0.0),
                 "BR": ("ik", 0.38, 0.0)},
    },
    # контакт: FR вперёд, BL под телом, FL и BR толкаются носком; корпус ниже, бровь прижата, антенна стелется
    "run_a": {
        "lift": -0.06, "pitch": 5.0, "jaw": 5.0, "look": (0.0, -0.1), "handle": 11.0, "needle": 30.0,
        "antenna": (62.0, -6.0), "fx": False,
        "legs": {"FR": ("ik", -0.7, 14.0), "BL": ("ik", 0.1, 6.0), "FL": ("ik", -0.08, -28.0),
                 "BR": ("ik", 0.64, -30.0)},
    },
    # перенос: FR и BL опорные под телом, FL и BR поджаты; корпус выше, челюсть хлопает, ручка подлетает
    "run_b": {
        "lift": 0.04, "pitch": -2.0, "jaw": 17.0, "look": (0.0, -0.1), "handle": 34.0, "needle": -32.0,
        "antenna": (36.0, 8.0), "fx": False,
        "legs": {"FR": ("ik", -0.38, 0.0), "BL": ("ik", 0.36, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «ловит волну»: антенна стрункой вверх, стрелка в край, ручка-бровь вверх, челюсть отвалилась — звук
    "gag": {
        "lift": 0.03, "pitch": -6.0, "jaw": 27.0, "look": (0.0, 0.45), "handle": 96.0, "needle": 52.0,
        "antenna": (-3.0, 0.0), "fx": True,
        "legs": {"FL": ("ik", -0.38, 0.0), "FR": ("ik", -0.38, 0.0), "BL": ("ik", 0.38, 0.0),
                 "BR": ("ik", 0.38, 0.0)},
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


# ── Кинематика ноги (шаблон D78 четвероногого, как у Тостера-бульдога) ────────────────────────────────────────


def _dir(theta):
    t = math.radians(theta)
    return Vector((0.0, -math.sin(t), -math.cos(t)))


def _theta(v):
    return math.degrees(math.atan2(-v.y, -v.z))


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _seg(joint, theta, sp):
    return Matrix.Translation(joint) @ sp @ _rx(-theta)


def _foot_m(x, phi, splay):
    yaw = math.copysign(FOOT_YAW * splay / SPLAY, x)
    return Matrix.Rotation(math.radians(yaw), 4, "Z") @ _rx(-phi)


def _sole_drop(phi):
    m = _rx(-phi)
    return -min((m @ Vector((0.0, y, z))).z for y, z in FOOT_SOLE)


def _ik(v, l1, l2, knee_forward):
    d = min(max(v.length, 1e-4), (l1 + l2) * 0.9999)
    cos_g = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    g = math.degrees(math.acos(max(-1.0, min(1.0, cos_g))))
    t1 = _theta(v) + (g if knee_forward else -g)
    knee = l1 * _dir(t1)
    return t1, _theta(v.normalized() * d - knee)


def _leg_chain(name, spec, mb):
    x, y, l1, l2, front = LEGS[name]
    hip = mb @ Vector((x, y, HIP_Z))
    if spec[0] == "ik":
        ay, phi = spec[1], spec[2]
        az = spec[3] if len(spec) > 3 else _sole_drop(phi)
        splay = spec[4] if len(spec) > 4 else SPLAY
        dzw = az - hip.z
        local = Vector((0.0, ay - hip.y, dzw / math.cos(math.radians(splay))))
        t1, t2 = _ik(local, l1, l2, front)
        vz = dzw
    else:
        _, t1, t2, phi = spec
        splay = SPLAY
        vz = (l1 * _dir(t1) + l2 * _dir(t2)).z
    sp = Matrix.Rotation(math.radians(math.copysign(splay, x * vz)), 4, "Y")
    knee = hip + sp @ (l1 * _dir(t1))
    ankle = knee + sp @ (l2 * _dir(t2))
    return hip, knee, ankle, (t1, t2, phi), sp, splay


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {name: _leg_chain(name, p["legs"][name], mb) for name in LEGS}
    ground = min((ankle + _foot_m(LEGS[name][0], phi, splay) @ Vector((0.0, y, z))).z
                 for name, (_, _, ankle, (_, _, phi), _, splay) in chains.items() for y, z in FOOT_SOLE)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    return mb, chains, g


def body_point(local, pose="idle"):
    mb, _, g = _rig(POSES[pose])
    return tuple(g @ mb @ Vector(local))


def jaw_hinge(pose="idle"):
    return body_point(JAW_HINGE, pose)


def handle_hinge(pose="idle"):
    return body_point(HANDLE_HINGE, pose)


def needle_pivot(pose="idle"):
    return body_point(NEEDLE_PIVOT, pose)


def antenna_pivot(pose="idle"):
    return body_point(ANT_PIVOT, pose)


# ── Ноги: ножки консольного приёмника ─────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    # v2: ярус бедра уже и без запаса вверх — на развороте сбоку красные углы бёдер торчали из пояса основания
    m = 0.17 if hind else 0.16
    a.prism("red", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.06), -0.24, 0.0)  # бедро-ярус из корпуса
    a.prism("red", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -length + 0.04, -0.2)
    C.disc(a, "gold", -length, 0.0, 0.14, -0.16, 0.16, n=8, axis="x")  # колено — золотая ручка-кругляш


def _lower(a, length):
    a.prism("trim", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.035), -length + 0.05, 0.03)  # кремовая голень


def _foot(a):
    """Латунный башмак на резиновой подошве: лодыжка-шарнир, носок-ярус, подошва шире башмака."""
    C.disc(a, "gold", 0.0, 0.0, 0.1, -0.115, 0.115, n=8, axis="x")  # лодыжка
    a.prism("rubber", S.octagon(-0.16, 0.16, -0.32, 0.1, 0.07), -0.15, -0.09)  # подошва
    a.prism("gold", S.octagon(-0.13, 0.13, -0.28, 0.07, 0.06), -0.1, 0.0)  # башмак
    a.box("trim", -0.09, 0.09, -0.3, -0.2, -0.095, -0.03, bevel=0)  # кремовый носок


# ── Корпус-приёмник и лицо ────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    zb, top = ZB, TOP
    # кремовый пояс основания, красный корпус со срезанными углами, верхняя ступень с клавишами
    a.prism("trim", S.octagon(-TW - 0.05, TW + 0.05, -TD - 0.05, TD + 0.05, 0.1), zb - 0.04, zb + 0.14)
    a.prism("red", S.octagon(-TW, TW, -TD, TD, 0.1), zb + 0.1, top)
    a.prism("redD", S.octagon(-0.8, 0.8, -0.44, 0.34, 0.1), top - 0.02, top + 0.09)
    for k, x in enumerate((-0.48, -0.16, 0.16, 0.48)):  # клавиши: третья нажата
        z1 = top + (0.13 if k == 2 else 0.18)
        a.box("gold" if k == 0 else "trim", x - 0.12, x + 0.12, -0.38, -0.14, top + 0.07, z1, bevel=0)
    # гнездо антенны у задней кромки крышки
    a.box("metalD", -0.13, 0.13, ANT_PIVOT.y - 0.11, ANT_PIVOT.y + 0.11, top - 0.02, top + 0.045, bevel=0)
    for s in (1, -1):
        # ручки настройки — уши: кремовая шайба, золотая ручка, гребень-хват
        x0, x1 = sorted((s * (TW - 0.02), s * (TW + 0.05)))
        C.disc(a, "trim", zb + 0.6, -0.24, 0.25, x0, x1, n=8, axis="x")  # axis="x": точки (z, y)
        x0, x1 = sorted((s * (TW + 0.03), s * (TW + 0.19)))
        C.disc(a, "gold", zb + 0.6, -0.24, 0.19, x0, x1, n=8, axis="x")
        x0, x1 = sorted((s * (TW + 0.17), s * (TW + 0.23)))
        mk = Matrix.Translation((0.0, -0.24, zb + 0.6)) @ _rx(s * 25.0)
        a.box("goldD", x0, x1, -0.035, 0.035, -0.16, 0.16, bevel=0, matrix=mk)
        # шарнир ручки для переноски
        x0, x1 = sorted((s * (TW - 0.02), s * (TW + 0.045)))
        C.disc(a, "metalD", HANDLE_HINGE.z, HANDLE_HINGE.y, 0.13, x0, x1, n=8, axis="x")
        # боковые жалюзи сзади-снизу
        x0, x1 = sorted((s * (TW - 0.02), s * (TW + 0.03)))
        for z in (zb + 0.34, zb + 0.5, zb + 0.66):
            a.box("speaker", x0, x1, 0.22, 0.5, z - 0.045, z + 0.045, bevel=0)
    # задняя стенка с прорезями
    a.prism("trimD", S.octagon(-0.82, 0.82, zb + 0.3, zb + 1.22, 0.1), TD - 0.02, TD + 0.05, axis="y")
    for z in (zb + 0.52, zb + 0.72, zb + 0.92):
        a.box("speaker", -0.5, 0.5, TD + 0.03, TD + 0.07, z - 0.045, z + 0.045, bevel=0)
    _face(a, p)


def _face(a, p):
    zb, y0 = ZB, -TD
    for s in (1, -1):  # глаза-динамики: кремовый ободок, тёмный диффузор, белок со зрачком
        x = s * EYE_X
        C.disc(a, "trim", x, EYE_Z, EYE_R + 0.1, y0 - 0.05, y0 + 0.02, axis="y")
        C.disc(a, "speaker", x, EYE_Z, EYE_R + 0.05, y0 - 0.08, y0 - 0.03, axis="y", bevel=0)
        C.round_eye(a, (x, y0 - 0.08, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
    # шкала-нос в золотой рамке: риски без цифр (стрелка — часть Needle)
    w, z0, z1 = DIAL_W, DIAL_Z0, DIAL_Z1
    a.box("gold", -w - 0.035, w + 0.035, y0 - 0.085, y0 + 0.02, z0 - 0.035, z1 + 0.035, bevel=0)
    a.box("dial", -w, w, y0 - 0.1, y0 - 0.05, z0, z1, bevel=0)
    for k in range(-2, 3):
        h = 0.07 if k % 2 == 0 else 0.045
        a.box("tick", k * 0.065 - 0.009, k * 0.065 + 0.009, y0 - 0.108, y0 - 0.095, z1 - 0.02 - h, z1 - 0.02, bevel=0)
    # пасть: тёмная решётка динамика от низа корпуса до губы (под закрытой челюстью не видна), рейки, «язычок»
    a.box("grille", -JW + 0.02, JW - 0.02, y0 - 0.07, y0 + 0.02, zb - 0.03, LIP_Z + 0.01, bevel=0)
    for k in range(-4, 5):
        x = k * 0.15
        a.box("grilleL", x - 0.022, x + 0.022, y0 - 0.085, y0 - 0.06, JAW_TOP - 0.2, LIP_Z, bevel=0)
    C.disc(a, "goldD", 0.0, JAW_TOP + 0.1, 0.11, y0 - 0.1, y0 - 0.06, n=8, axis="y", bevel=0)
    # кремовая губа: сверху и по бокам пасти
    a.box("trim", -JW - 0.09, JW + 0.09, y0 - 0.1, y0 + 0.02, LIP_Z, LIP_Z + 0.08)
    for s in (1, -1):
        x0, x1 = sorted((s * (JW + 0.015), s * (JW + 0.09)))
        a.box("trim", x0, x1, y0 - 0.1, y0 + 0.02, zb + 0.14, LIP_Z + 0.005, bevel=0)
    # v3 (D95): зубов нет — рот и есть решётка динамика между кремовыми губами, «поёт»


def _jaw(a):
    """Челюсть — нижняя часть корпуса, чуть выдвинута: красный ящик с кремовым поясом, кремовая нижняя губа и тёмное
    дно пасти. v3 (D95): без зубов и клыков — рот-решётка, не оскал. Задняя половина спрятана в корпусе (JAW_HINGE)."""
    zb, y0 = ZB, -TD
    a.box("red", -JW, JW, y0 - 0.14, y0 + 0.3, zb - 0.02, JAW_TOP)
    a.box("trim", -JW - 0.03, JW + 0.03, y0 - 0.185, y0 - 0.1, zb - 0.035, zb + 0.1)  # пояс основания на челюсти
    a.box("trim", -JW + 0.02, JW - 0.02, y0 - 0.16, y0 - 0.02, JAW_TOP - 0.01, JAW_TOP + 0.06)  # нижняя губа
    a.box("mouth", -JW + 0.08, JW - 0.08, y0 - 0.02, y0 + 0.1, JAW_TOP + 0.05, JAW_TOP + 0.07, bevel=0)


def _handle(a):
    """Ручка для переноски (бровь), в осях корпуса при угле 0°: два рычага от боковых шарниров вперёд и
    перекладина с тёмной накладкой перед лбом."""
    hy, hz, ln = HANDLE_HINGE.y, HANDLE_HINGE.z, HANDLE_L
    for s in (1, -1):
        x0, x1 = sorted((s * (TW + 0.05), s * (TW + 0.13)))
        a.box("metal", x0, x1, hy - ln, hy + 0.07, hz - 0.05, hz + 0.05)
        x0, x1 = sorted((s * (TW + 0.12), s * (TW + 0.17)))
        C.disc(a, "metalD", hz, hy, 0.09, x0, x1, n=8, axis="x", bevel=0)  # заклёпка шарнира
    a.box("metal", -TW - 0.13, TW + 0.13, hy - ln - 0.05, hy - ln + 0.05, hz - 0.045, hz + 0.045)
    a.box("grip", -0.86, 0.86, hy - ln - 0.08, hy - ln + 0.08, hz - 0.075, hz + 0.075)  # накладка — бровь


def _needle(a):
    """Стрелка шкалы-носа: красная полоска вверх от оси, золотая заклёпка на оси."""
    c = NEEDLE_PIVOT
    a.box("needle", -0.02, 0.02, c.y - 0.035, c.y - 0.01, c.z - 0.01, c.z + 0.17, bevel=0)
    a.box("gold", -0.035, 0.035, c.y - 0.045, c.y - 0.015, c.z - 0.035, c.z + 0.035, bevel=0)


def _antenna(a):
    """Телескопическая антенна-хвост, в осях корпуса вертикально: колено, три звена тоньше и тоньше, шарик."""
    c = ANT_PIVOT
    C.disc(a, "grip", c.z + 0.03, c.y, 0.09, -0.075, 0.075, n=8, axis="x", bevel=0)
    z = c.z + 0.03
    for r, ln in ((0.055, 0.42), (0.04, 0.38), (0.027, 0.34)):
        a.prism("metal", S.octagon(-r, r, c.y - r, c.y + r, r * 0.4), z, z + ln, bevel=0)
        z += ln - 0.02
    C.ball(a, "needle", (0.0, c.y, z + 0.08), 0.09, n=3)


def _fx(a):
    """Гэг-эффект (не часть модели): три кольца звука из пасти и две ноты."""
    # v2: кольца меньше пасти и ближе к ней (в 3/4 большое кольцо закрывало челюсть — главный жест)
    zc = ZB + 0.28
    for r, y in ((0.13, -TD - 0.5), (0.2, -TD - 0.72), (0.27, -TD - 0.94)):
        a.frame("fx", C.ngon(0.0, zc, r, 8), 0.035, y - 0.02, y + 0.02, axis="y", bevel=0)
    for x, y, z, s in ((1.25, -0.9, ZB + 1.35, 1), (-1.3, -0.8, ZB + 0.95, -1)):
        C.ball(a, "fx", (x, y, z), 0.09, n=3)
        a.box("fx", x + 0.06, x + 0.1, y - 0.02, y + 0.02, z, z + 0.34, bevel=0)
        C.bar(a, "fx", (x + 0.08, y, z + 0.32), (x + 0.08 + s * 0.16, y, z + 0.24), 0.05, 0.07, bevel=0)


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
    mb, chains, g = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body, p)
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Handle", g @ mb @ C.tilt(HANDLE_HINGE, "X", -p["handle"]), _handle)
    add("Needle", g @ mb @ C.tilt(NEEDLE_PIVOT, "Y", p["needle"]), _needle)
    lean, wag = p["antenna"]
    add("Antenna", g @ mb @ C.tilt(ANT_PIVOT, "Y", wag) @ C.tilt(ANT_PIVOT, "X", -lean), _antenna)
    model_parts = len(arts) + 12
    if p["fx"]:
        add("Fx", g @ mb, _fx)  # гэг-эффект, не часть модели

    joints = []
    for name, (hip, knee, ankle, (t1, t2, phi), sp, splay) in chains.items():
        x, _, l1, l2, front = LEGS[name]
        top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        fm = _foot_m(x, phi, splay)
        add(top + name, g @ _seg(hip, t1, sp), _upper, l1, not front)
        add(low + name, g @ _seg(knee, t2, sp), _lower, l2)
        add(foot + name, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mb @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Fx"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: tuple(m.JAW_HINGE)), None),  # нижняя часть корпуса, рот-решётка
        "Handle": ("Body", "lid", ("local", lambda m: tuple(m.HANDLE_HINGE)), None),  # ручка-бровь на шарнирах
        "Needle": ("Body", "sway", ("local", lambda m: tuple(m.NEEDLE_PIVOT)), None),  # стрелка шкалы качается
        "Antenna": ("Body", "sway", ("local", lambda m: tuple(m.ANT_PIVOT)), None),  # антенна-хвост
    },
}
