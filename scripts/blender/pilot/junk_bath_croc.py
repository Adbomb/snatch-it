"""Концепт Э3, зона 1 «Свалка», пачка 3 (D78): «Ванна-крокодил» (JunkBathCroc, Rare) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1): крокодил, у которого тело — старая чугунная ванна на львиных
лапах: v3 (D89) — снаружи белая эмаль, по бокам зелёные скруглённые крокодильи гребни разной величины, сверху —
крупный завёрнутый бортик и голубая вода почти вровень с ним (в ванне никого нет); зелёные — голова, бёдра, хвост. Ноги — ножки ванны: бедро зелёное крокодилье, голень —
латунная гнутая ножка ванны, ступня — латунная львиная лапа. Спереди из ванны поднимается крокодилья голова: плоская
длинная морда уже черепа (v3: длиннее — спереди не лягушка), глаза-бугры с белком на макушке, бледная нижняя челюсть, улыбка уголком; ноздри — два хромированных
вентиля-барашка с красной и синей крышечкой (горячая и холодная). Сзади — хвост из двух частей с гребнем.
Гэг «Я просто ванна» (такт тишины, поза gag): крокодил замирает мебелью — ноги выпрямлены отвесно, как ножки ванны,
корпус приподнят и ровный, пасть плотно закрыта, хвост поджат к боку; один глаз зажмурен, второй подглядывает.
Капля из крана и плеск — эффекты игры, в модели их нет.

Ноги — шаблон D78 четвероногого (как у Тостера-бульдога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад); расставлены враскоряку (SPLAY), подошва всегда плоская. Колени опорных ног — двухзвенная
IK от бедра к лодыжке в наклонённой плоскости ноги, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Head, Jaw, Lids, Tail1, Tail2 + 12 частей ног = 18.
Масштаб K = 1.0: рост в покое ≈ 2.6, ширина ≈ 2.2, длина ≈ 3.5.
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

# Фаски в концепте — только на крупных деталях (размер ≥ BEVEL_MIN), как у Тостера-бульдога: в модели фасок нет
# совсем (pilot_prod/build.py выключает их), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkBathCroc"
NAME_RU = "Ванна-крокодил"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — крокодил, у которого тело — старая чугунная ванна на львиных лапах. Ножки ванны — его "
    "ноги: бедро крокодилье зелёное, голень — латунная гнутая ножка, ступня — латунная львиная лапа. Сверху — белый "
    "завёрнутый бортик и голубая вода; в ванне никого нет.",
    "v3 (D89, один круг): корпус ванны снаружи — белая эмаль; рот тёмный без полосы-«губ»; морда длиннее и уже, "
    "ноздри-вентили на кончике (спереди не лягушка); гребни на боку — скруглённые, разной величины; бортик крупнее, "
    "ванна налита «с горкой» — голубая вода над бортиком видна сбоку и в 3/4, корпус ниже; «туфелька» сзади убрана (читалась крылом); в гэге "
    "подглядывающий глаз открыт широко.",
    "Силуэт: сбоку — длинная низкая ванна ярусами (низ уже верха) на четырёх ножках, спереди поднята крокодилья "
    "голова с буграми глаз, сзади — хвост с гребнем, опущен и чуть вбок. Спереди — широкая ванна, над ней голова с "
    "двумя глазами, ноги враскоряку латунными лапами наружу.",
    "Морда и эмоция: довольный, разомлевший «как в тёплой ванне» — крупные глаза с белком и бликом на буграх "
    "макушки, веки (часть Lids) чуть прикрыты (на пятую часть; v2: на треть — читалось хмурым); зелёная верхняя морда, бледная нижняя челюсть, тёмная линия рта "
    "с уголком-улыбкой и румянцем у щеки. Зубов нет (рот без оскала). Ноздри — хромированные вентили с красной и "
    "синей крышечкой (горячая и холодная вода).",
    "Ванна (часть Body): три яруса восьмигранников белой эмали, расширяются вверх, кольца D39; по бокам ряд "
    "зелёных скруглённых бугров-гребней разной величины (v1 — квадратные плашки читались окнами, v2 — пирамидки "
    "читались стрелками); крупный завёрнутый бортик с напуском, ванна налита «с горкой»: голубая вода двумя ступеньками выше бортика на 0.03–0.07.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* + "
    "FootB* (сгиб назад); бёдра растут из углов дна ванны (там, где у ванны ножки), расставлены наружу на 28° "
    "(крокодилья стойка). Голень и лапа — латунь ножки ванны: манжета-завиток, гнутая ножка, львиная лапа с "
    "тремя пальцами. Ноги ≈ 0.3 роста.",
    "Бег: рысью по диагоналям (FR+BL, затем FL+BR). run_a — контакт: правая передняя тянется вперёд, левая задняя под "
    "телом; корпус ниже и клюёт носом, голова задрана, пасть приоткрыта, хвост машет в сторону; run_b — перенос: "
    "корпус выше, маховые поджаты, хвост в другую сторону. Вода в ванне — часть корпуса (плеск — эффект игры).",
    "Гэг (такт тишины перед раскрытием, поза gag): «Я просто ванна» — крокодил замирает мебелью: ноги выпрямлены "
    "отвесно, как ножки ванны, корпус приподнят и ровный, голова поднята и неподвижна, пасть плотно закрыта, хвост "
    "поджат к боку; левый глаз зажмурен (веко опущено, черта), правый широко открыт и подглядывает на зрителя. Капля из вентиля — "
    "эффект игры. Рост в гэге ≤ 4.5.",
    "Вид глазами (pov = run_a): камера EyeCam перед кончиком морды над вентилями; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Head, Jaw, Lids, Tail1, Tail2 + ноги 4 × 3 = 18 (в пределе 10–25). "
    "SPECS для build.py: Head ← Body (neck), Jaw ← Head (jaw_hinge), Lids ← Head, Tail1 ← Body (tail1_pivot), "
    "Tail2 ← Tail1 (tail2_pivot).",
    "Модерация и оригинальность: людей и купающихся нет, в ванне только вода; черепов, оружия, надписей и логотипов "
    "нет; зубов нет; ручек-крестов у вентилей нет (круглые барашки — не «+»). Не похож на известных мультяшных "
    "крокодилов: тело — ванна на латунных лапах, одежды и шляпы нет.",
]
PALETTE = {
    "green": "5FAE4E",  # ванна снаружи, голова, бёдра (кольца D39)
    "greenD": "3C7D3A",  # щитки, гребень хвоста, веки, колени
    "pale": "F2E7B4",  # нижняя челюсть
    "enamel": "FBFAF2",  # завёрнутый бортик ванны
    "water": "7CCBEA",  # вода
    "brass": "E0AC48",  # ножки ванны: голень, лапа
    "brassD": "A87A2C",  # манжета-завиток, лодыжка
    "chrome": "C9D1DC",  # вентили-ноздри
    "hot": "E8413C",  # крышечка горячей воды
    "cold": "3D8BEB",  # крышечка холодной воды
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, черта зажмуренного глаза
    "glint": "FFFFFF",  # блики
    "mouth": "2A1A20",  # рот (v3, D89: тёмный, без красно-бурой полосы-«губ»)
    "tub": "F4F1E6",  # v3 (D89): корпус ванны снаружи — белая эмаль (кольца D39)
    "tongue": "FF8FA3",  # язык
    "cheek": "FF9C9C",  # румянец
}
RINGS = {"green", "tub"}  # кольца D39 — на корпусе ванны, голове, бёдрах и хвосте

# Производство (pilot_prod/build.py, формат SPECS): шарниры — точки модуля в осях детали («local»), веки — «in»
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед кончиком морды — едет с головой
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),  # шея из переднего торца ванны
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # бледная нижняя челюсть
        "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),  # веки на буграх глаз
        "Tail1": ("Body", "tail", ("local", lambda m: m.TAIL1), "tail"),
        "Tail2": ("Tail1", "tail", ("local", lambda m: m.TAIL2), "tail"),
    },
}

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
ZB = 0.7  # дно ванны в покое
TOP = ZB + 0.95  # верх корпуса; v3: ниже (было 1.12) — бортик и вода под камерой разворота
RIM = (0.86, 1.08, 0.46)  # полуширина, полудлина, срез бортика
RIM_H = 0.2
RIM_IN = 0.16  # ширина бортика (внутрь)
WATER_Z = TOP + RIM_H + 0.07  # v3: ванна налита «с горкой» — голубая полоса над бортиком видна сбоку и в 3/4
# (камера разворота почти на высоте бортика: вода ниже его верха не видна ни в одном кадре)
TIERS = (  # (полуширина x, полудлина y, срез, z0, z1) — ванна расширяется вверх
    (0.56, 0.78, 0.3, ZB, ZB + 0.3),
    (0.68, 0.9, 0.36, ZB + 0.28, ZB + 0.65),
    (0.74, 0.96, 0.4, ZB + 0.63, TOP),
)
BODY_C = Vector((0.0, 0.0, ZB + 0.6))  # точка наклона корпуса
NECK = Vector((0.0, -0.92, ZB + 0.85))  # шея: голова кивает и поворачивается вокруг неё
JAW_HINGE = Vector((0.0, -1.02, 1.45))  # нижняя челюсть откидывается вниз вокруг оси x
TONGUE_JAW = 12.0  # с этого раскрытия (°) виден язык
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.27, -1.38, 2.23, 0.17  # глаза на передней грани бугров
LID_TOP = 2.5
TAIL1 = Vector((0.0, 0.9, 1.2))  # корень хвоста на заднем торце ванны
TAIL2 = Vector((0.0, 1.36, 1.15))  # сустав хвоста
EYE_CAM = (0.0, -2.08, 1.98)  # перед кончиком морды над вентилями (D79: тела в кадре нет)
FACE_LOCAL = (0.0, -1.5, 1.85)  # центр кадра «Морда» в осях головы
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x. Бёдра — в углах дна ванны (там, где у ванны ножки).
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.46, -0.56, 0.47, 0.49, True),
    "FR": (-0.46, -0.56, 0.47, 0.49, True),
    "BL": (0.46, 0.56, 0.47, 0.49, False),
    "BR": (-0.46, 0.56, 0.47, 0.49, False),
}
HIP_Z = ZB + 0.1
STAND = 0.08  # v2: ступни ниже на STAND — ванна выше над полом (рост ≥ 2.5)
SPLAY = 28.0  # крокодилья стойка враскоряку
FOOT_YAW = 16.0
FOOT_SOLE = [(0.12, -0.16), (-0.36, -0.16)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.34, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), head — (кивок°, + нос вниз; поворот°), jaw (° вниз), lids — (L, R: доля закрытия, 1 —
# зажмурен), look, tail — (поворот Tail1°, поворот Tail2°, опускание°); legs — ("ik", y лодыжки, φ [, z, отведение])
# / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "head": (0.0, 0.0), "jaw": 0.0, "lids": (0.2, 0.2), "look": (0.0, -0.15),
        "tail": (14.0, 18.0, 6.0),
        "legs": {"FL": ("ik", -0.6, 0.0), "FR": ("ik", -0.6, 0.0), "BL": ("ik", 0.6, 0.0),
                 "BR": ("ik", 0.6, 0.0)},
    },
    "run_a": {
        "lift": -0.05, "pitch": 4.0, "head": (-8.0, 0.0), "jaw": 10.0, "lids": (0.12, 0.12), "look": (0.0, -0.1),
        "tail": (-18.0, -16.0, 4.0),
        "legs": {"FR": ("ik", -0.92, 14.0), "BL": ("ik", 0.34, 6.0), "FL": ("ik", -0.3, -28.0),
                 "BR": ("ik", 0.9, -30.0)},
    },
    "run_b": {
        "lift": 0.05, "pitch": -2.0, "head": (3.0, 0.0), "jaw": 16.0, "lids": (0.15, 0.15), "look": (0.0, -0.1),
        "tail": (18.0, 16.0, 8.0),
        "legs": {"FR": ("ik", -0.6, 0.0), "BL": ("ik", 0.6, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «Я просто ванна»: ноги отвесно (отведение 8°), корпус выше и ровный, голова поднята, пасть закрыта,
    # хвост поджат к правому боку, левый глаз зажмурен, правый подглядывает
    "gag": {
        "lift": 0.2, "pitch": 0.0, "head": (-6.0, 0.0), "jaw": 0.0, "lids": (1.0, 0.06), "look": (0.2, -0.05),
        "tail": (55.0, 62.0, -4.0),
        "legs": {"FL": ("ik", -0.56, 0.0, None, 8.0), "FR": ("ik", -0.56, 0.0, None, 8.0),
                 "BL": ("ik", 0.56, 0.0, None, 8.0), "BR": ("ik", 0.56, 0.0, None, 8.0)},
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


def _rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def _seg(joint, theta, sp):
    return Matrix.Translation(joint) @ sp @ _rx(-theta)


def _foot_m(x, phi, splay):
    yaw = math.copysign(FOOT_YAW * splay / SPLAY, x)
    return _rz(yaw) @ _rx(-phi)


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
        az = spec[3] if len(spec) > 3 and spec[3] is not None else _sole_drop(phi) - STAND
        splay = spec[4] if len(spec) > 4 and spec[4] is not None else SPLAY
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
    """Матрицы позы: тело mb, ноги, приземление g (масштаб K), голова mh, хвост mt1 / mt2."""
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {name: _leg_chain(name, p["legs"][name], mb) for name in LEGS}
    ground = min((ankle + _foot_m(LEGS[name][0], phi, splay) @ Vector((0.0, y, z))).z
                 for name, (_, _, ankle, (_, _, phi), _, splay) in chains.items() for y, z in FOOT_SOLE)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    nod, yaw = p["head"]
    mh = mb @ Matrix.Translation(NECK) @ _rz(yaw) @ _rx(nod) @ Matrix.Translation(-NECK)
    y1, y2, droop = p["tail"]
    mt1 = mb @ Matrix.Translation(TAIL1) @ _rz(y1) @ _rx(-droop) @ Matrix.Translation(-TAIL1)
    mt2 = mt1 @ Matrix.Translation(TAIL2) @ _rz(y2) @ _rx(-droop * 0.5) @ Matrix.Translation(-TAIL2)
    return mb, chains, g, mh, mt1, mt2


def body_point(local, pose="idle"):
    mb, _, g, _, _, _ = _rig(POSES[pose])
    return tuple(g @ mb @ Vector(local))


def head_point(local, pose="idle"):
    _, _, g, mh, _, _ = _rig(POSES[pose])
    return tuple(g @ mh @ Vector(local))


def neck(pose="idle"):
    return body_point(NECK, pose)


def jaw_hinge(pose="idle"):
    return head_point(JAW_HINGE, pose)


def tail1_pivot(pose="idle"):
    return body_point(TAIL1, pose)


def tail2_pivot(pose="idle"):
    _, _, g, _, mt1, _ = _rig(POSES[pose])
    return tuple(g @ mt1 @ TAIL2)


FACE_AT = head_point(FACE_LOCAL)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    """Бедро — зелёное крокодилье: мышца ярусом у корня, щиток сверху, колено-шар."""
    m = 0.2 if hind else 0.18
    a.prism("green", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.07), -0.26, 0.06)
    a.prism("green", S.octagon(-0.14, 0.14, -0.13, 0.13, 0.045), -length + 0.04, -0.22)
    a.box("greenD", -0.07, 0.07, 0.09, 0.15, -0.2, -0.06, bevel=0.01)  # щиток на задней стороне мышцы
    C.disc(a, "greenD", -length, 0.0, 0.14, -0.15, 0.15, n=8, axis="x")  # колено


def _lower(a, length):
    """Голень — латунная гнутая ножка ванны: манжета-завиток у колена, ножка сужается ярусами к лодыжке."""
    a.prism("brassD", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.04), -0.14, 0.02)  # манжета
    a.prism("brass", S.octagon(-0.115, 0.115, -0.11, 0.11, 0.035), -length * 0.55, -0.12)
    a.prism("brass", S.octagon(-0.085, 0.085, -0.09, 0.07, 0.025), -length + 0.04, -length * 0.55 + 0.02)
    a.box("brass", -0.05, 0.05, -0.15, -0.08, -0.12, -0.04, bevel=0.01)  # завиток вперёд под манжетой


def _foot(a):
    """Латунная львиная лапа ножки ванны: лодыжка-шар, лапа ярусом, три пальца-подушки спереди."""
    C.disc(a, "brassD", 0.0, 0.0, 0.1, -0.11, 0.11, n=8, axis="x")  # лодыжка
    a.prism("brass", S.octagon(-0.17, 0.17, -0.24, 0.12, 0.07), -0.16, -0.06)
    a.prism("brass", S.octagon(-0.13, 0.13, -0.17, 0.08, 0.05), -0.07, 0.01)
    for k in (-1, 0, 1):
        a.box("brass", k * 0.1 - 0.045, k * 0.1 + 0.045, -0.34, -0.2, -0.16, -0.06, bevel=0.025)
        a.box("brassD", k * 0.1 - 0.025, k * 0.1 + 0.025, -0.36, -0.33, -0.16, -0.12, bevel=0.008)  # коготок


# ── Ванна ─────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # v3 (D89): корпус снаружи — белая эмаль, зелёные только голова, бёдра и хвост
    for hx, hy, cut, z0, z1 in TIERS:
        a.prism("tub", S.octagon(-hx, hx, -hy, hy, cut), z0, z1)
    # завёрнутый бортик (рамка, v3 крупнее и с напуском) и вода почти вровень с ним
    rx, ry, rc = RIM
    a.frame("enamel", S.octagon(-rx, rx, -ry, ry, rc), RIM_IN, TOP - 0.02, TOP + RIM_H, axis="z")
    wx, wy = rx - RIM_IN + 0.01, ry - RIM_IN + 0.01
    a.prism("water", S.octagon(-wx, wx, -wy, wy, rc - 0.07), TOP - 0.06, WATER_Z - 0.04, bevel=0)
    a.prism("water", S.octagon(-wx + 0.06, wx - 0.06, -wy + 0.06, wy - 0.06, rc - 0.1), WATER_Z - 0.05, WATER_Z,
            bevel=0)  # «горка» воды ступенькой D39
    # v3 (D89): крокодильи гребни на боку — скруглённые ступенчатые бугры разной величины (не стрелки), зелёные
    # (axis="x": точки (z, y)); v1 — квадратные плашки читались окнами, v2 — пирамидки стрелками
    for s in (1, -1):
        for y, dz, r, out in ((-0.4, -0.02, 0.085, 0.06), (-0.1, 0.02, 0.13, 0.1), (0.2, -0.01, 0.1, 0.075),
                              (0.46, 0.01, 0.07, 0.05)):
            zc = ZB + 0.8 + dz
            x0, x1 = sorted((s * 0.72, s * (0.74 + out * 0.6)))
            C.disc(a, "green", zc, y, r, x0, x1, n=8, axis="x")
            x0, x1 = sorted((s * 0.73, s * (0.74 + out)))
            C.disc(a, "green", zc, y, r * 0.6, x0, x1, n=8, axis="x")


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, look):
    # шея из переднего торца ванны, череп, морда двумя ярусами (axis="y": точки (x, z))
    a.prism("green", S.octagon(-0.42, 0.42, 1.3, 1.86, 0.15), -1.12, -0.85, axis="y")
    a.prism("green", S.octagon(-0.5, 0.5, 1.5, 2.06, 0.18), -1.42, -0.98, axis="y")
    # v3 (D89): морда длиннее и уже черепа (крокодилья, не лягушачья): два яруса до y −1.98, бугор ноздрей на кончике
    a.prism("green", S.octagon(-0.36, 0.36, 1.51, 1.84, 0.12), -1.68, -1.38, axis="y")
    a.prism("green", S.octagon(-0.3, 0.3, 1.51, 1.78, 0.1), -1.98, -1.64, axis="y")
    a.prism("greenD", S.octagon(-0.23, 0.23, -1.97, -1.75, 0.07), 1.76, 1.84)  # бугор ноздрей на кончике
    for s, cap in ((1, "hot"), (-1, "cold")):
        C.disc(a, "chrome", s * 0.11, -1.86, 0.06, 1.82, 1.9, n=8)  # вентиль-ноздря
        C.disc(a, "chrome", s * 0.11, -1.86, 0.075, 1.9, 1.94, n=8)  # барашек (круглый, без креста)
        C.disc(a, cap, s * 0.11, -1.86, 0.04, 1.94, 1.96, n=8, bevel=0)  # крышечка
    # рот: тёмная полоса между верхней мордой и челюстью (утоплена от боков на 0.03), уголки-улыбка на щеках
    a.box("mouth", -0.27, 0.27, -1.95, -1.62, 1.43, 1.52, bevel=0)
    a.box("mouth", -0.33, 0.33, -1.66, -1.4, 1.43, 1.52, bevel=0)
    a.box("mouth", -0.46, 0.46, -1.42, -1.03, 1.43, 1.52, bevel=0)
    for s in (1, -1):
        C.bar(a, "mouth", (s * 0.505, -1.18, 1.49), (s * 0.505, -1.06, 1.6), 0.05, 0.035, bevel=0)
        x0, x1 = sorted((s * 0.49, s * 0.515))
        a.box("cheek", x0, x1, -1.34, -1.2, 1.62, 1.72, bevel=0)  # румянец
    # бугры глаз на макушке, глаза с белком на передней грани
    for s in (1, -1):
        x = s * EYE_X
        a.prism("green", S.octagon(x - 0.21, x + 0.21, EYE_Y, EYE_Y + 0.4, 0.08), 1.98, 2.46)
        C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=look, pupil=0.55, depth=0.05)


def _lids(a, lids):
    """Веки (часть Lids): зелёный козырёк над глазом опускается на долю lid; 1 — зажмурен (черта поперёк)."""
    for s, lid in ((1, lids[0]), (-1, lids[1])):
        x = s * EYE_X
        z0 = EYE_Z + EYE_R - 2 * EYE_R * min(lid, 1.0) - (0.02 if lid >= 1.0 else 0.0)
        a.box("greenD", x - 0.22, x + 0.22, EYE_Y - 0.12, EYE_Y + 0.22, z0, LID_TOP, bevel=0.012)
        if lid >= 1.0:
            a.box("dark", x - 0.14, x + 0.14, EYE_Y - 0.14, EYE_Y - 0.11, EYE_Z - 0.03, EYE_Z + 0.01, bevel=0)


def _jaw(a, jaw):
    """Нижняя челюсть — бледная, под мордой; сверху рот и язык (виден при раскрытии)."""
    a.box("pale", -0.29, 0.29, -1.97, -1.62, 1.34, 1.45, bevel=0.02)
    a.box("pale", -0.34, 0.34, -1.66, -1.38, 1.32, 1.45, bevel=0.02)
    a.box("pale", -0.45, 0.45, -1.42, -1.0, 1.28, 1.45, bevel=0.02)
    a.box("mouth", -0.25, 0.25, -1.92, -1.06, 1.445, 1.46, bevel=0)
    if jaw >= TONGUE_JAW:
        a.box("tongue", -0.16, 0.16, -1.45, -1.1, 1.455, 1.49, bevel=0.01)


# ── Хвост ─────────────────────────────────────────────────────────────────────────────────────────────────────


def _tail1(a):
    a.prism("green", S.octagon(-0.3, 0.3, 0.98, 1.4, 0.1), 0.84, 1.16, axis="y")
    a.prism("green", S.octagon(-0.24, 0.24, 1.0, 1.33, 0.08), 1.14, 1.4, axis="y")
    for y, h in ((1.0, 0.12), (1.26, 0.1)):
        a.frustum("greenD", (-0.06, 0.06, y - 0.08, y + 0.08), (-0.015, 0.015, y - 0.03, y + 0.03),
                  1.38 if y < 1.1 else 1.31, (1.38 if y < 1.1 else 1.31) + h, bevel=0)


def _tail2(a):
    # v3: хвост короче на 0.15 — морда длиннее, площадка ≤ 3.7
    a.prism("green", S.octagon(-0.19, 0.19, 1.03, 1.28, 0.06), 1.32, 1.5, axis="y")
    a.prism("green", S.octagon(-0.12, 0.12, 1.07, 1.22, 0.04), 1.48, 1.63, axis="y")
    a.frustum("greenD", (-0.05, 0.05, 1.34, 1.46), (-0.012, 0.012, 1.38, 1.42), 1.26, 1.34, bevel=0)
    a.frustum("greenD", (-0.04, 0.04, 1.5, 1.6), (-0.01, 0.01, 1.53, 1.57), 1.2, 1.26, bevel=0)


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
    mb, chains, g, mh, mt1, mt2 = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Head", g @ mh, _head, p["look"])
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw, p["jaw"])
    add("Lids", g @ mh, _lids, p["lids"])
    add("Tail1", g @ mt1, _tail1)
    add("Tail2", g @ mt2, _tail2)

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
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}
