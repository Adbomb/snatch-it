"""Концепт Э3, зона 2 «Барахолка», пачка 1 (D94): «Карманный сейф» (PocketSafe, Common) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (D94, docs/MONSTER_PLAN.md §4, Барахолка №29): находка ожила — это не хомяк в костюме сейфа, а сам сейф:
толстый синий корпус — тело, дверца — лицо (глаза, рот-щель с купюрой-языком), кодовое колесо с рисками — нос, на
боках у дверцы — раздутые щёки-кармашки, набитые монетами и купюрами, петли на крыше — круглые уши, ключ в спине —
хвостик, золотые ножки сейфа — четыре короткие лапы. Жадный и щекастый, как хомяк.
Гэг «код подобран» (такт тишины, поза gag): нос-колесо проворачивается — щёлк, дверца-лицо распахивается на петле,
внутри видна заначка (стопки монет и пачка купюр на полке), щёки-кармашки подпрыгивают, брови вверх, глаза косятся
на свою заначку. Вылетающие монеты и купюра — эффект игры (объект Fx, в модель не идёт).

Ноги — шаблон D78 четвероногого (как у Тостера-бульдога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад), лапы короткие и толстые, чуть враскоряку (SPLAY), подошва всегда плоская. Колени опорных
ног — двухзвенная IK от бедра к лодыжке в наклонённой плоскости ноги, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Door, Dial, Brow, CheekL, CheekR, Tail + 12 частей ног = 19.
Масштаб K = 1.15: рост в покое ≈ 2.9, ширина ≈ 3.1, длина ≈ 2.6.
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

# Фаски в концепте — только на крупных деталях (размер ≥ BEVEL_MIN), как у Тостера-бульдога: в модели фасок нет совсем
# (pilot_prod/build.py выключает их, рельеф — в запечённых нормалях), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "PocketSafe"
NAME_RU = "Карманный сейф"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея (D94): находка ожила — сам сейф стал монстром, а не зверь надел сейф. Толстый синий корпус — тело, "
    "дверца — лицо, кодовое колесо с рисками — нос, по бокам от дверцы — раздутые щёки-кармашки с монетами и "
    "купюрами (жадина-хомяк), петли на крыше — круглые уши, ключ в спине — хвостик, золотые ножки — лапы. Читается "
    "с одного взгляда: щекастый сейф на коротких лапах.",
    "Силуэт: спереди — толстый квадрат с двумя круглыми ушами-петлями на углах крыши и двумя шарами-щеками по бокам "
    "внизу (груша хомяка), из щёк торчат монеты и уголки купюр; внизу — короткие золотые лапы. Сбоку — тёмная "
    "рама двери спереди, щека-кармашек на углу, нос-колесо выступает вперёд, сзади — ключ-хвостик с круглой "
    "головкой. Сзади — рамка, панель с кольцами D39, золотая накладка и ключ в верхней трети.",
    "Лицо и эмоция: подозрительный жадина — крупные круглые глаза с белком и бликом косятся вбок, брови чуть "
    "сведены (не злые), нос — светлое кодовое колесо с рисками (без цифр) и розовой кнопкой посередине, под ним "
    "рот-щель с улыбкой, из уголка рта свисает купюра-язык (зелёный листок с рамкой, без знаков). Метка колеса — "
    "золотой квадратик в ряду рисок (v2: розовая полоска над розовой кнопкой читалась «!»).",
    "Щёки-кармашки (части CheekL, CheekR): пухлые ступенчатые шары на углах корпуса, сверху — золотой ободок и "
    "тёмная щель кармана, из неё торчат две монеты (жёлтые кружки) и купюра; спереди на каждой — розовый румянец "
    "(v2: с ним шары по бокам читаются щеками). На бегу подпрыгивают по очереди.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* "
    "+ FootB* (сгиб назад); короткие, толстые, расставлены наружу на 18°; золотые ножки сейфа, колени — тёмно-"
    "золотые шары, ступни с бороздками пальцев. Ноги ≈ 0.25 роста.",
    "Бег: вперевалку рысью по диагоналям (FR+BL, затем FL+BR). run_a — контакт: правая передняя тянется вперёд, "
    "левая задняя под телом, корпус ниже и клюёт носом, щёки подскакивают, дверца дребезжит (приоткрыта на 5°), "
    "ключ-хвостик проворачивается; run_b — перенос: опорные под телом, маховые поджаты, корпус выше, щёки "
    "проваливаются, дверца закрыта.",
    "Гэг (такт тишины перед раскрытием, поза gag): «код подобран» — нос-колесо проворачивается на треть оборота, "
    "щёлк — дверца-лицо распахивается на петле на 50°, внутри видна заначка: стопки монет и пачка купюр на полке; "
    "щёки-кармашки подпрыгивают и расходятся, брови вверх, глаза косятся на заначку. Звон, вылетающие монеты и "
    "купюра — эффекты игры (объект Fx, в модель не идёт). Рост в гэге ≤ 4.5.",
    "Вид глазами (pov = run_a): камера EyeCam между глаз перед носом-колесом; тело в кадр не попадает (D79: экран "
    "чистый). Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Door, Dial, Brow, CheekL, CheekR, Tail + ноги 4 × 3 = 19 (в пределе "
    "10–25). Родители: Door ← Body (door_hinge, ось z), Dial ← Door (dial_pivot, ось вперёд), Brow ← Door, "
    "CheekL/CheekR ← Body (cheek_pivot), Tail ← Body (tail_pivot, ось назад); уши-петли и заначка — в Body.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, цифр и логотипов нет; на колесе — только риски, "
    "купюры — зелёные листки с рамкой и кружком, монеты — жёлтые кружки без знаков валют; зубов нет. Common: без "
    "свечения, неона и ауры. Не копилка-свинья (босс 7) и не сундук-мимик (Rare Барахолки): нет пасти и щели для "
    "монет сверху.",
]
PALETTE = {
    "steel": "3E6B9E",  # корпус сейфа (кольца D39)
    "frame": "2B4C7E",  # рама двери, задняя рамка, основание колеса
    "door": "5C8FC4",  # дверца-лицо
    "doorD": "3F6FA6",  # гнёзда глаз
    "cheek": "6FA3D8",  # щёки-кармашки
    "dial": "D6DCE6",  # кодовое колесо-нос, изнанка дверцы
    "tick": "2B2B33",  # риски колеса
    "nose": "E8607A",  # кнопка колеса — кончик носа
    "steelD": "8A94A6",  # ригели дверцы
    "gold": "F2C230",  # ножки, уши-петли, монеты, ключ
    "gold2": "C9921A",  # колени, ободки кармашков, второй цвет монет
    "money": "4CAF50",  # купюры
    "money2": "A5D6A7",  # рамка купюры
    "brow": "1E2A3A",  # брови
    "mouth": "1E2A3A",  # рот-щель
    "dark": "1B2230",  # зрачки, нутро сейфа, щели кармашков
    "white": "FFFDF4",  # белки глаз
    "glint": "FFFFFF",  # блики
    "blush": "FF9C9C",  # румянец на щеках-кармашках
}
RINGS = {"steel"}  # кольца D39 — на корпусе

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.15
ZB = 0.55  # низ корпуса в покое
TW, TD, TH = 0.9, 0.7, 1.6  # полуширина (x), полуглубина (y), высота корпуса
TOP = ZB + TH
FD = 0.4  # глубина рамы двери (ниша с заначкой)
OPEN_X = 0.7  # полуширина проёма
OPEN_Z0, OPEN_Z1 = ZB + 0.12, TOP - 0.12
DW = 0.66  # полуширина дверцы
DZ0, DZ1 = ZB + 0.16, TOP - 0.16
YF = -TD - 0.08  # лицевая грань дверцы
DOOR_HINGE = Vector((DW, -TD - 0.02, ZB + TH / 2))  # петля дверцы — на левом боку существа (+x), ось z
BODY_C = Vector((0.0, 0.0, ZB + 0.7))  # точка наклона корпуса
EYE_X, EYE_Z, EYE_R = 0.36, ZB + 1.0, 0.2
DIAL_Z, DIAL_R = ZB + 0.58, 0.235
DIAL_PIVOT = Vector((0.0, YF, DIAL_Z))
MOUTH_Z = ZB + 0.24
CHEEK_X, CHEEK_Y, CHEEK_Z = 1.02, -TD + 0.2, ZB + 0.5  # центр щеки-кармашка
CHEEK_TOP = ZB + 0.74  # срез щеки — щель кармана
EAR_X, EAR_Y = 0.6, -0.12
TAIL_PIVOT = Vector((0.0, TD + 0.1, ZB + 1.12))  # ключ-хвостик — в верхней трети спины
EYE_CAM = (0.0, -TD - 0.34, EYE_Z + 0.02)  # между глаз перед носом-колесом
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.58, -0.42, 0.36, 0.34, True),
    "FR": (-0.58, -0.42, 0.36, 0.34, True),
    "BL": (0.6, 0.42, 0.38, 0.34, False),
    "BR": (-0.6, 0.42, 0.38, 0.34, False),
}
HIP_Z = ZB + 0.12
SPLAY = 18.0
FOOT_YAW = 12.0
FOOT_SOLE = [(0.08, -0.15), (-0.3, -0.15), (-0.33, -0.13)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.3, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), door (° дверца открыта), dial (° поворот колеса), look, brow (подъём), frown (внутренние
# концы бровей: − вниз, + вверх), cheeks — (подскок L, подскок R, разлёт°), tail (° поворот ключа), fx (эффект гэга);
# legs — ("ik", y лодыжки, φ [, z, отведение]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "door": 0.0, "dial": 0.0, "look": (0.45, -0.15), "brow": 0.0, "frown": -0.025,
        "cheeks": (0.0, 0.0, 0.0), "tail": 35.0, "fx": False,
        "legs": {"FL": ("ik", -0.48, 0.0), "FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.46, 0.0),
                 "BR": ("ik", 0.46, 0.0)},
    },
    "run_a": {
        "lift": -0.06, "pitch": 5.0, "door": 5.0, "dial": 25.0, "look": (0.0, -0.15), "brow": 0.02, "frown": -0.03,
        "cheeks": (0.09, 0.03, 7.0), "tail": 80.0, "fx": False,
        "legs": {"FR": ("ik", -0.8, 14.0), "BL": ("ik", 0.2, 6.0), "FL": ("ik", -0.18, -28.0),
                 "BR": ("ik", 0.74, -30.0)},
    },
    "run_b": {
        "lift": 0.04, "pitch": -2.0, "door": 0.0, "dial": -20.0, "look": (0.0, -0.15), "brow": 0.02, "frown": -0.03,
        "cheeks": (-0.03, 0.05, 2.0), "tail": -20.0, "fx": False,
        "legs": {"FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.44, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «код подобран»: колесо-нос провернулось, дверца-лицо распахнулась, щёки подпрыгнули, брови вверх
    "gag": {
        "lift": 0.03, "pitch": -3.0, "door": 50.0, "dial": 120.0, "look": (-0.75, -0.3), "brow": 0.06, "frown": 0.04,
        "cheeks": (0.1, 0.07, 10.0), "tail": 100.0, "fx": True,
        "legs": {"FL": ("ik", -0.48, 0.0), "FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.46, 0.0),
                 "BR": ("ik", 0.46, 0.0)},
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


# ── Кинематика ноги (как у Тостера-бульдога) ──────────────────────────────────────────────────────────────────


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


def door_hinge(pose="idle"):
    return body_point(DOOR_HINGE, pose)


def dial_pivot(pose="idle"):
    return body_point(DIAL_PIVOT, pose)


def tail_pivot(pose="idle"):
    return body_point(TAIL_PIVOT, pose)


def cheek_pivot(s, pose="idle"):
    return body_point((s * TW, CHEEK_Y, CHEEK_Z), pose)


# ── Ноги: золотые ножки сейфа ─────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    m = 0.19 if hind else 0.17
    a.prism("gold", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.06), -0.24, 0.06)  # ярус у бедра
    a.prism("gold", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -length + 0.04, -0.2)
    C.disc(a, "gold2", -length, 0.0, 0.14, -0.15, 0.15, n=8, axis="x")  # колено


def _lower(a, length):
    a.prism("gold", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.035), -length + 0.05, 0.03)


def _foot(a):
    """Ножка сейфа: сустав-шар, ступня ярусом, две бороздки пальцев спереди."""
    C.disc(a, "gold2", 0.0, 0.0, 0.1, -0.11, 0.11, n=8, axis="x")  # лодыжка
    a.prism("gold", S.octagon(-0.16, 0.16, -0.31, 0.1, 0.07), -0.15, -0.05)
    a.prism("gold", S.octagon(-0.12, 0.12, -0.2, 0.06, 0.05), -0.06, 0.02)
    for k in (-1, 1):
        a.box("gold2", k * 0.055 - 0.012, k * 0.055 + 0.012, -0.325, -0.22, -0.13, -0.06, bevel=0)


# ── Корпус сейфа ──────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    y1 = -TD + FD
    a.box("steel", -TW, TW, y1, TD, ZB, TOP)  # корпус с кольцами D39
    # рама двери — тёмный «воротник» вокруг ниши, выступает на 0.03
    a.box("frame", -TW - 0.03, TW + 0.03, -TD, y1, ZB - 0.02, OPEN_Z0)
    a.box("frame", -TW - 0.03, TW + 0.03, -TD, y1, OPEN_Z1, TOP + 0.03)
    for s in (1, -1):
        x0, x1 = sorted((s * OPEN_X, s * (TW + 0.03)))
        a.box("frame", x0, x1, -TD, y1, OPEN_Z0, OPEN_Z1)
    # ниша: тёмная задняя стенка, полка, заначка — стопки монет на дне и пачка купюр на полке (видны в гэге)
    a.box("dark", -OPEN_X, OPEN_X, y1 - 0.012, y1 + 0.005, OPEN_Z0, OPEN_Z1, bevel=0)
    shelf = ZB + 0.8
    a.box("frame", -OPEN_X, OPEN_X, -TD + 0.1, y1, shelf - 0.05, shelf, bevel=0)
    for x, n in ((-0.5, 2), (-0.22, 3), (0.08, 1)):
        for k in range(n):
            C.disc(a, "gold" if k % 2 == 0 else "gold2", x + 0.015 * (k % 2), -TD + 0.24, 0.13,
                   OPEN_Z0 + 0.12 * k, OPEN_Z0 + 0.12 * (k + 1), n=8, bevel=0)
    a.box("money", -0.6, -0.2, -TD + 0.12, -TD + 0.36, shelf, shelf + 0.13, bevel=0)
    a.box("money2", -0.45, -0.35, -TD + 0.11, -TD + 0.37, shelf - 0.002, shelf + 0.14, bevel=0)  # бандероль пачки
    # спина: рамка, панель с кольцами, золотая накладка замка под ключ-хвостик (в верхней трети)
    a.box("frame", -TW - 0.03, TW + 0.03, TD - 0.06, TD + 0.05, ZB - 0.02, TOP + 0.03)
    a.box("steel", -0.64, 0.64, TD + 0.04, TD + 0.09, ZB + 0.2, TOP - 0.2)
    c = TAIL_PIVOT
    a.prism("gold2", S.octagon(-0.13, 0.13, c.z - 0.17, c.z + 0.17, 0.05), TD + 0.08, TD + 0.115, axis="y")
    # уши-петли на углах крыши: круглый шарнир на золотой накладке
    for s in (1, -1):
        x = s * EAR_X
        a.box("gold2", x - 0.19, x + 0.19, EAR_Y - 0.15, EAR_Y + 0.15, TOP + 0.02, TOP + 0.07, bevel=0.01)
        C.disc(a, "gold", x, TOP + 0.2, 0.22, EAR_Y - 0.08, EAR_Y + 0.08, n=8, axis="y")
        C.disc(a, "gold2", x, TOP + 0.2, 0.12, EAR_Y - 0.095, EAR_Y - 0.075, n=8, axis="y", bevel=0)


def _door(a, p):
    """Дверца-лицо (часть Door, петля на +x): глаза, основание колеса, рот-щель с купюрой-языком;
    с изнанки — светлая пластина и два ригеля у свободного края."""
    a.box("door", -DW, DW, YF, -TD + 0.03, DZ0, DZ1)
    a.box("dial", -DW + 0.1, DW - 0.1, -TD + 0.03, -TD + 0.05, DZ0 + 0.1, DZ1 - 0.1, bevel=0)
    for z in (DZ0 + 0.36, DZ1 - 0.36):
        a.box("steelD", -DW - 0.035, -DW + 0.14, -TD - 0.01, -TD + 0.075, z - 0.06, z + 0.06, bevel=0)
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "doorD", x, EYE_Z, EYE_R + 0.045, YF - 0.025, YF + 0.01, axis="y")  # гнездо глаза
        C.round_eye(a, (x, YF - 0.025, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.06)
    C.disc(a, "frame", 0.0, DIAL_Z, DIAL_R + 0.04, YF - 0.035, YF + 0.01, n=10, axis="y")  # основание колеса
    # рот-щель с уголками вверх, из левого уголка свисает купюра-язык: листок с рамкой и кружком, без знаков
    mz = MOUTH_Z
    a.box("mouth", -0.2, 0.2, YF - 0.012, YF + 0.005, mz - 0.035, mz + 0.035, bevel=0)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.19, s * 0.26))
        a.box("mouth", x0, x1, YF - 0.012, YF + 0.005, mz, mz + 0.075, bevel=0)
    a.box("money", -0.17, 0.03, YF - 0.05, YF - 0.012, mz - 0.28, mz + 0.01, bevel=0)
    a.box("money2", -0.145, 0.005, YF - 0.058, YF - 0.05, mz - 0.255, mz - 0.045, bevel=0)
    C.disc(a, "money", -0.07, mz - 0.15, 0.045, YF - 0.064, YF - 0.058, n=8, axis="y", bevel=0)


def _dial(a):
    """Нос — кодовое колесо (часть Dial): светлый диск с рисками (без цифр), розовая кнопка-кончик носа."""
    C.disc(a, "dial", 0.0, DIAL_Z, DIAL_R, YF - 0.12, YF - 0.03, n=10, axis="y")
    for i in range(8):
        m = Matrix.Translation((0.0, 0.0, DIAL_Z)) @ Matrix.Rotation(i * math.pi / 4, 4, "Y")
        if i == 0:  # метка — золотой квадратик в ряду рисок (v2: розовая полоска над розовой кнопкой читалась «!»)
            a.box("gold", -0.03, 0.03, YF - 0.134, YF - 0.115, 0.155, 0.215, bevel=0, matrix=m)
        else:
            a.box("tick", -0.018, 0.018, YF - 0.132, YF - 0.115, 0.155, 0.21, bevel=0, matrix=m)
    C.disc(a, "nose", 0.0, DIAL_Z, 0.1, YF - 0.2, YF - 0.115, n=8, axis="y")
    a.box("glint", -0.06, -0.02, YF - 0.212, YF - 0.198, DIAL_Z + 0.015, DIAL_Z + 0.055, bevel=0)


def _brow(a, b, frown):
    """Брови (часть Brow): короткие бруски над глазами; frown < 0 — внутренние концы ниже (жадина), > 0 — выше."""
    y = YF - 0.03
    z = EYE_Z + EYE_R + 0.085 + b
    for s in (1, -1):
        C.bar(a, "brow", (s * 0.56, y, z - frown * 0.6), (s * 0.2, y, z + frown), 0.08, 0.07, bevel=0)


def _cheek(a, s):
    """Щека-кармашек: пухлый ступенчатый шар, срезанный сверху; золотой ободок, тёмная щель, монеты и купюра."""
    cx, cy, z1 = s * CHEEK_X, CHEEK_Y, CHEEK_TOP
    C.blob(a, "cheek", (cx, cy, CHEEK_Z), 0.33, 0.42, 0.42, n=5, z1=z1)
    a.prism("gold2", S.octagon(cx - 0.27, cx + 0.27, cy - 0.34, cy + 0.34, 0.1), z1 - 0.01, z1 + 0.04, bevel=0)
    a.prism("dark", S.octagon(cx - 0.2, cx + 0.2, cy - 0.27, cy + 0.27, 0.08), z1 + 0.035, z1 + 0.05, bevel=0)
    C.disc(a, "gold", cx - s * 0.05, z1 + 0.1, 0.15, cy - 0.17, cy - 0.11, n=8, axis="y", bevel=0)
    C.disc(a, "gold2", cx + s * 0.07, z1 + 0.06, 0.13, cy - 0.05, cy + 0.01, n=8, axis="y", bevel=0)
    # v2: румянец — на передней грани щеки (с ним шары по бокам читаются щеками, а не кулаками)
    bx = cx - s * 0.04
    a.box("blush", bx - 0.1, bx + 0.1, cy - 0.432, cy - 0.4, CHEEK_Z - 0.07, CHEEK_Z + 0.05, bevel=0)
    m = C.tilt((cx, cy + 0.14, z1), "Y", s * 14.0)
    a.box("money", cx - 0.12, cx + 0.12, cy + 0.12, cy + 0.16, z1 - 0.02, z1 + 0.3, bevel=0, matrix=m)
    a.box("money2", cx - 0.085, cx + 0.085, cy + 0.112, cy + 0.12, z1 + 0.09, z1 + 0.265, bevel=0, matrix=m)


def _tail(a):
    """Ключ-хвостик: стержень из накладки в спине и круглая головка с «отверстием» (ребром назад)."""
    c = TAIL_PIVOT
    C.bar(a, "gold", (0.0, c.y, c.z), (0.0, c.y + 0.26, c.z), 0.08, 0.08, bevel=0)
    C.disc(a, "gold", c.z, c.y + 0.38, 0.17, -0.04, 0.04, n=8, axis="x")
    C.disc(a, "gold2", c.z, c.y + 0.38, 0.075, -0.052, 0.052, n=8, axis="x", bevel=0)


def _fx(a):
    """Эффект гэга (не часть модели): монеты вылетают из ниши дугой и катятся по полу, одна купюра в воздухе."""
    coins = (((-0.5, -1.0, 1.12), 25.0, 70.0), ((-0.72, -1.3, 0.8), -30.0, 40.0), ((-0.42, -1.5, 0.48), 60.0, 80.0),
             ((-0.85, -1.62, 0.2), 10.0, 20.0), ((-0.3, -1.72, 0.12), 0.0, 90.0))
    for i, (c, yaw, roll) in enumerate(coins):
        m = (Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
             @ Matrix.Rotation(math.radians(roll), 4, "X"))
        C.disc(a, "gold" if i % 2 == 0 else "gold2", 0.0, 0.0, 0.11, -0.025, 0.025, n=8, bevel=0, matrix=m)
    m = (Matrix.Translation((-1.0, -1.5, 1.25)) @ Matrix.Rotation(math.radians(35.0), 4, "Z")
         @ Matrix.Rotation(math.radians(-25.0), 4, "Y"))
    a.box("money", -0.15, 0.15, -0.015, 0.015, -0.09, 0.09, bevel=0, matrix=m)
    a.box("money2", -0.115, 0.115, -0.022, 0.022, -0.055, 0.055, bevel=0, matrix=m)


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

    md = mb @ C.tilt(DOOR_HINGE, "Z", p["door"])
    add("Body", g @ mb, _body)
    add("Door", g @ md, _door, p)
    add("Dial", g @ md @ C.tilt(DIAL_PIVOT, "Y", p["dial"]), _dial)
    add("Brow", g @ md, _brow, p["brow"], p["frown"])
    hop_l, hop_r, spread = p["cheeks"]
    for side, s, hop in (("L", 1, hop_l), ("R", -1, hop_r)):
        piv = Vector((s * TW, CHEEK_Y, CHEEK_Z))
        m = Matrix.Translation((0.0, 0.0, hop)) @ C.tilt(piv, "Y", s * spread)
        add("Cheek" + side, g @ mb @ m, _cheek, s)
    add("Tail", g @ mb @ C.tilt(TAIL_PIVOT, "Y", p["tail"]), _tail)
    model_parts = len(arts) + 12
    if p["fx"]:
        add("Fx", g, _fx)  # гэг-эффект, не часть модели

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
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        # дверца-лицо на петле: в клипах неподвижна (роль без движения), распахивается только жестом в игре
        "Door": ("Body", "door", ("local", lambda m: tuple(m.DOOR_HINGE)), None),
        "Dial": ("Door", "dial", ("local", lambda m: tuple(m.DIAL_PIVOT)), None),  # нос-колесо (ось y, SPIN)
        "Brow": ("Door", "brow", ("in", 0.08, ("bbox", 0.5, 0.5, 0.5)), None),
        "CheekL": ("Body", "pocket", ("contact",), None),  # карманы-ящички с монетами — без своего движения
        "CheekR": ("Body", "pocket", ("contact",), None),
        "Tail": ("Body", "wheel", ("local", lambda m: tuple(m.TAIL_PIVOT)), None),  # заводной ключ-хвостик (ось y)
    },
}
