"""Концепт Э3, зона 1 «Свалка», пачка 3 (D78): «Кресло-бегемот» (JunkArmchairHippo, Rare) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1): бегемот, у которого тело — старое бирюзовое плюшевое кресло со
свалки. Сиденье — спина бегемота, подлокотники-валики — его бока, спинка кресла — круп; на сиденье обивка порвана —
из дыры торчат две пружины и клочья ваты, ещё одна пружинка вылезла из левого подлокотника. Спереди — большая
бегемотья голова в той же обивке: розовая широкая морда с ноздрями сверху, глаза на буграх, маленькие уши. Ноги —
ножки кресла: плюшевое бедро, точёная деревянная голень, круглая «булочка»-ножка с тремя ноготками.
Гэг «Пора вздремнуть» (такт тишины, поза gag): бегемот оседает крупом, задирает голову и широко зевает (зубов нет:
внутри розовое нёбо и язык-подушечка), глаза закрыты, уши прижаты, а две пружины на спине с «бойн» выстреливают
вверх выше спинки. Звук пружин и пылинки — эффекты игры, в модели их нет.

Ноги — шаблон D78 четвероногого (как у Тостера-бульдога): передние Upper + Lower + Paw (сгиб вперёд), задние
Thigh + Shin + Foot (сгиб назад); колени опорных ног — двухзвенная IK от бедра к лодыжке, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Head, Jaw, Lids, EarL, EarR, Tail, SpringL, SpringR + 12 частей
ног = 21. Масштаб K = 1.0: рост в покое ≈ 2.7, ширина ≈ 2.5, длина ≈ 3.2.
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

# Фаски в концепте — только на крупных деталях (как у Тостера-бульдога): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkArmchairHippo"
NAME_RU = "Кресло-бегемот"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — бегемот, у которого тело — старое бирюзовое плюшевое кресло: сиденье — спина, "
    "валики подлокотников — бока, высокая спинка — круп; обивка на сиденье порвана, из дыры торчат пружины и вата. "
    "Спереди — бегемотья голова в той же обивке с широкой розовой мордой. Читается с одного взгляда: кресло на ножках, "
    "из которого выросла голова бегемота.",
    "Силуэт: сбоку — низкая голова-«чемодан» спереди, ровная спина-сиденье с двумя пружинами, высокая скруглённая "
    "спинка сзади, четыре ножки по углам; спереди — широкая морда на фоне спинки кресла с валиками по бокам; "
    "сзади — скруглённый прямоугольник спинки с хвостиком-кисточкой посередине высоты.",
    "Голова крупнее ×1.12 (D89), нижний пояс обивки сзади — в цвет корпуса (D89). Морда и эмоция: довольный лентяй — крупные глаза с белком на буграх лба, веки чуть опущены (часть Lids), "
    "уголки рта спереди приподняты в улыбку; ноздри — две подушечки сверху на морде, маленькие уши с розовым нутром.",
    "Хлам: на правом боку — горчичная заплатка без стежков; пружины на спине (SpringL, SpringR) — отдельные части, "
    "качаются на бегу. v2: пуговиц стяжки нет (спереди над головой три точки читались мини-лицом), пружинки с ватой "
    "на боку нет (сбоку читалась значком).",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF*, задние ThighB* + ShinB* + FootB*; бедро "
    "плюшевое, голень — точёная ножка кресла из ореха с бусиной, лапа — круглая ножка-«булочка» с тремя кремовыми "
    "ноготками бегемота. Ноги ≈ 0.27 роста, стоят по углам кресла.",
    "Бег: тяжёлая рысь по диагоналям (FR+BL, затем FL+BR). run_a — контакт: корпус ниже, клюёт носом, пружины "
    "вытягиваются и отклоняются назад; run_b — перенос: корпус выше, пружины сжаты, рот чуть приоткрыт.",
    "Гэг (такт тишины перед раскрытием, поза gag): «Пора вздремнуть» — бегемот оседает крупом, задирает голову и "
    "зевает (пасть ≤ 30°, D89; зубов нет: розовое нёбо и язык-подушечка), глаза закрыты, уши прижаты назад, хвостик вверх, а "
    "пружины на спине с «бойн» выстреливают выше спинки кресла. Звук и пылинки — эффекты игры. Рост в гэге ≤ 4.5.",
    "Вид глазами (pov = run_a): камера EyeCam перед мордой на высоте глаз; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Head, Jaw, Lids, EarL, EarR, Tail, SpringL, SpringR + ноги 4 × 3 = 21 "
    "(в пределе 10–25). Head ← Body (head_pivot), Jaw ← Head (jaw_hinge), Lids/EarL/EarR ← Head, "
    "Tail ← Body (tail_pivot), SpringL/SpringR ← Body (spring_base).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей и логотипов нет; зубов и клыков нет; морда "
    "коробом (v2: шестигранная морда спереди читалась пухлыми губами). Не похож на известных мультяшных бегемотов: тело — "
    "кресло на ножках, а не круглое пузо; одежды и бантов нет.",
]
PALETTE = {
    "fabric": "3E9A96",  # обивка: голова, корпус, спинка, бёдра (кольца D39)
    "cushion": "57B3AC",  # подушка сиденья и спинки — светлее
    "snout": "EFA3A0",  # морда бегемота
    "snoutD": "D98482",  # подушечки ноздрей, подбородок
    "nostril": "5A2A33",  # ноздри
    "mouth": "4A1E2A",  # линия рта, уголки
    "mouthIn": "C8506A",  # нёбо и дно рта
    "tongue": "FF9AAE",  # язык-подушечка
    "earIn": "F2A9B4",  # нутро ушей
    "wood": "7A4A2A",  # ножки кресла, планка основания (кольца D39)
    "woodL": "B07A45",  # бусины на ножках
    "nail": "FFF1D6",  # ноготки
    "steel": "C3CBD6",  # пружины
    "steelS": "6E7A8E",  # дальняя половина витка
    "rip": "23363A",  # дыра в обивке
    "fluff": "FFF6E4",  # вата
    "patch": "E3B23C",  # заплатка
    "fringe": "E3B23C",  # кисточка хвоста
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, ресницы
    "glint": "FFFFFF",  # блики
}
RINGS = {"fabric", "wood"}  # кольца D39 — на обивке и дереве

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
ZB = 0.66  # низ кресла в покое
SEAT = ZB + 1.04  # верх подушки сиденья
Y_FRONT, Y_BACK = -0.74, 1.02  # перед и зад кресла
ARM_X0, ARM_X1 = 0.74, 1.14  # подлокотник по x (полуширина изнутри и снаружи)
BODY_C = Vector((0.0, 0.15, ZB + 0.6))  # точка наклона корпуса
BACK_C = Vector((0.0, 0.8, ZB + 0.5))  # спинка откинута назад вокруг этой точки
BACK_TILT = 7.0
HEAD_PIV = Vector((0.0, -0.7, ZB + 0.62))  # голова кивает вокруг оси x
HEAD_SCALE = 1.12  # D89: голова крупнее — сбоку не теряется рядом со спинкой
JAW_HINGE = Vector((0.0, -1.12, ZB + 0.46))  # нижняя челюсть
EAR_PIV = (0.56, -0.86, ZB + 1.0)  # ось уха внутри головы, под основанием
TAIL_PIVOT = Vector((0.0, 1.04, ZB + 0.92))
SPRING_BASE = ((0.22, 0.12), (-0.2, 0.32))  # (x, y) основания пружин L, R на сиденье
SPRING_R, SPRING_W, SPRING_N = 0.14, 0.06, 2.5  # v2: крупнее — пружины читаются издали
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.34, -1.08, ZB + 1.32, 0.19
EYE_CAM = (0.0, -1.98, EYE_Z)  # перед мордой на высоте глаз
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.84, -0.45, 0.4, 0.38, True),
    "FR": (-0.84, -0.45, 0.4, 0.38, True),
    "BL": (0.84, 0.74, 0.42, 0.38, False),
    "BR": (-0.84, 0.74, 0.42, 0.38, False),
}
HIP_Z = ZB + 0.1
SPLAY = 10.0
FOOT_YAW = 8.0
FOOT_SOLE = [(0.14, -0.15), (-0.26, -0.15), (-0.29, -0.13)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.3, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), head (° кивка, − вверх), jaw (° вниз от головы), look, lid (доля века), ears (° назад),
# tail (° вверх), springs — ((длина, наклон вбок°, наклон назад°) для L, R); legs — ("ik", y лодыжки, φ [, z]) /
# ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "head": 0.0, "jaw": 0.0, "look": (0.0, 0.1), "lid": 0.28, "ears": 0.0,
        "tail": 0.0, "springs": ((0.58, 10.0, -4.0), (0.48, -14.0, 6.0)),
        "legs": {"FL": ("ik", -0.5, 0.0), "FR": ("ik", -0.5, 0.0), "BL": ("ik", 0.78, 0.0),
                 "BR": ("ik", 0.78, 0.0)},
    },
    "run_a": {
        "lift": -0.06, "pitch": 4.0, "head": 4.0, "jaw": 4.0, "look": (0.0, -0.1), "lid": 0.25, "ears": 18.0,
        "tail": 20.0, "springs": ((0.66, 6.0, 22.0), (0.56, -8.0, 26.0)),
        "legs": {"FR": ("ik", -0.86, 14.0), "BL": ("ik", 0.5, 6.0), "FL": ("ik", -0.2, -28.0),
                 "BR": ("ik", 1.08, -30.0)},
    },
    "run_b": {
        "lift": 0.05, "pitch": -2.0, "head": -3.0, "jaw": 10.0, "look": (0.0, -0.1), "lid": 0.25, "ears": 4.0,
        "tail": -8.0, "springs": ((0.46, 12.0, -10.0), (0.4, -16.0, -6.0)),
        "legs": {"FR": ("ik", -0.5, 0.0), "BL": ("ik", 0.76, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «Пора вздремнуть»: круп оседает, голова вверх, широкий зевок, глаза закрыты, пружины выстреливают
    "gag": {
        "lift": -0.04, "pitch": -5.0, "head": -14.0, "jaw": 30.0, "look": (0.0, 0.0), "lid": 1.0, "ears": 28.0,
        "tail": 30.0, "springs": ((1.4, 14.0, -6.0), (1.22, -18.0, 4.0)),
        "legs": {"FL": ("ik", -0.5, 0.0), "FR": ("ik", -0.5, 0.0), "BL": ("ik", 0.8, 0.0),
                 "BR": ("ik", 0.8, 0.0)},
    },
}
POSES["pov"] = POSES["run_a"]

# Таблица производства для scripts/blender/pilot_prod/build.py (формат SPECS): (родитель, роль, точка вращения, предел).
# Шарниры — точки модуля («local», через Art.transform детали в покое); веки и уши — «in» (ось внутри головы).
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед мордой — едет с головой
    # пружины — винт из тонких брусков: это форма, а не накладка (иначе фильтр накладок уберёт их в карты)
    "keep_geometry": ("SpringL", "SpringR"),
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.HEAD_PIV), "neck"),  # голова кивает у переда кресла
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # нижняя челюсть (зевок гэга ≤ 30°)
        "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
        "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: m.EAR_PIV)), None),
        "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_PIV[0], *m.EAR_PIV[1:]))), None),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_PIVOT), "tail"),  # хвостик с кисточкой на спинке
        # пружины из дыры сиденья: качаются (sway) вокруг основания под обивкой
        "SpringL": ("Body", "sway", ("local", lambda m: (*m.SPRING_BASE[0], m.SEAT - 0.06)), None),
        "SpringR": ("Body", "sway", ("local", lambda m: (*m.SPRING_BASE[1], m.SEAT - 0.06)), None),
    },
}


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
        splay = SPLAY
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


def head_pivot(pose="idle"):
    return body_point(HEAD_PIV, pose)


def _head_m(deg):
    """Голова в корпусе: кивок deg вокруг HEAD_PIV и масштаб HEAD_SCALE от той же точки (D89)."""
    sc = Matrix.Translation(HEAD_PIV) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-HEAD_PIV)
    return C.tilt(HEAD_PIV, "X", deg) @ sc


def jaw_hinge(pose="idle"):
    mb, _, g = _rig(POSES[pose])
    return tuple(g @ mb @ _head_m(POSES[pose]["head"]) @ JAW_HINGE)


def tail_pivot(pose="idle"):
    return body_point(TAIL_PIVOT, pose)


def spring_base(i, pose="idle"):
    x, y = SPRING_BASE[i]
    return body_point((x, y, SEAT - 0.06), pose)


# ── Ноги: плюшевое бедро, точёная ножка кресла, ножка-«булочка» с ноготками ───────────────────────────────────


def _upper(a, length, hind):
    m = 0.22 if hind else 0.2
    a.prism("fabric", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.07), -0.26, 0.06)  # плюшевая «юбка» у бедра
    # бедро кончается внутри бусины колена, бусина шире бедра (иначе плюш торчал сквозь бусину — бирюзовые пятна
    # на колене в запечённой карте)
    a.prism("fabric", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -length + 0.08, -0.22)
    C.disc(a, "woodL", -length, 0.0, 0.16, -0.16, 0.16, n=8, axis="x")  # колено — точёная бусина


def _lower(a, length):
    a.prism("wood", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.035), -length + 0.04, 0.03)
    a.prism("woodL", S.octagon(-0.145, 0.145, -0.145, 0.145, 0.045), -length * 0.55, -length * 0.4)  # бусина


def _foot(a):
    """Ножка-«булочка»: сустав, круглая подошва ярусом, три кремовых ноготка спереди."""
    C.disc(a, "wood", 0.0, 0.0, 0.1, -0.11, 0.11, n=8, axis="x")  # лодыжка
    a.prism("wood", S.octagon(-0.19, 0.19, -0.27, 0.15, 0.09), -0.15, -0.04)
    a.prism("woodL", S.octagon(-0.14, 0.14, -0.2, 0.09, 0.06), -0.06, 0.03)
    for x in (-0.11, 0.0, 0.11):
        a.box("nail", x - 0.04, x + 0.04, -0.3, -0.2, -0.14, -0.06, bevel=0.01)


# ── Корпус-кресло ─────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    zb = ZB
    # планка основания (дерево) и нижний пояс обивки между подлокотниками
    a.prism("wood", S.octagon(-1.12, 1.12, Y_FRONT - 0.02, Y_BACK + 0.02, 0.12), zb, zb + 0.14)
    a.prism("fabric", S.octagon(-ARM_X0 - 0.04, ARM_X0 + 0.04, zb + 0.12, zb + 0.8, 0.08), Y_FRONT + 0.02,
            Y_BACK - 0.06, axis="y")
    for s in (1, -1):
        # подлокотник: стенка и валик сверху (валик выступает наружу и вперёд — «свиток» кресла)
        x0, x1 = sorted((s * ARM_X0, s * ARM_X1))
        a.prism("fabric", S.octagon(x0, x1, zb + 0.1, zb + 0.98, 0.06), Y_FRONT, Y_BACK - 0.04, axis="y")
        r0, r1 = sorted((s * (ARM_X0 - 0.04), s * (ARM_X1 + 0.08)))
        a.prism("fabric", S.octagon(r0, r1, zb + 0.84, zb + 1.28, 0.15), Y_FRONT - 0.07, Y_BACK - 0.02, axis="y")
    # подушка сиденья (спина бегемота)
    a.prism("cushion", S.octagon(-ARM_X0 + 0.02, ARM_X0 - 0.02, zb + 0.76, SEAT, 0.1), Y_FRONT - 0.04, 0.7,
            axis="y")
    _rip(a)
    _back(a)
    _side_junk(a)


def _rip(a):
    """Дыра в подушке сиденья: тёмный рваный край (неровный, не зубцами) и клочья ваты вокруг пружин."""
    z = SEAT
    hole = [(-0.4, -0.06), (-0.12, -0.16), (0.28, -0.1), (0.44, 0.08), (0.36, 0.42), (0.02, 0.5), (-0.34, 0.4),
            (-0.46, 0.16)]
    a.extrude("rip", hole, z - 0.02, z + 0.012, axis="z")
    C.blob(a, "fluff", (-0.38, 0.06, z + 0.02), 0.13, 0.11, 0.07, n=3)
    C.blob(a, "fluff", (0.34, 0.36, z + 0.02), 0.11, 0.12, 0.07, n=3)
    C.blob(a, "fluff", (0.06, -0.12, z + 0.015), 0.12, 0.08, 0.06, n=3)


def _back(a):
    """Спинка кресла (круп): откинута назад, скруглённый верх, мягкая вставка."""
    m = C.tilt(BACK_C, "X", -BACK_TILT)
    zb = ZB
    a.prism("fabric", S.octagon(-1.16, 1.16, zb + 0.5, zb + 2.0, 0.42), 0.64, Y_BACK, axis="y", matrix=m)
    a.prism("cushion", S.octagon(-0.72, 0.72, zb + 1.0, zb + 1.82, 0.24), 0.52, 0.66, axis="y", matrix=m)
    # v2: пуговиц стяжки нет — спереди три точки над головой складывались в мини-лицо


def _side_junk(a):
    """Правый бок: горчичная заплатка без стежков (v2: пружинки с ватой на левом боку нет — сбоку читалась значком)."""
    zb = ZB
    a.box("patch", -ARM_X1 - 0.025, -ARM_X1 + 0.02, -0.2, 0.16, zb + 0.34, zb + 0.66, bevel=0.01)


def _axis_m(p0, p1):
    """Оси отрезка: начало в p0, локальная z — к p1."""
    d = Vector(p1) - Vector(p0)
    return Matrix.Translation(p0) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()


def _coils(a, p0, p1, r, n, w=0.05, segs=6):
    """Пружина от p0 к p1 (как у Пружины-кузнечика): проволока по винту, n витков по segs брусков; дальняя
    половина витка темнее — винт читается без тени."""
    p0, p1 = Vector(p0), Vector(p1)
    m = _axis_m(p0, p1)
    pitch = (p1 - p0).length / n
    w = min(w, pitch / 2.0)
    pts = [m @ Vector((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), pitch * i / segs))
           for i in range(round(n * segs) + 1)]
    for i, (q0, q1) in enumerate(zip(pts, pts[1:])):
        d = (q1 - q0).normalized() * w * 0.45
        far = math.sin(2 * math.pi * (i + 0.5) / segs) < 0
        C.bar(a, "steelS" if far else "steel", q0 - d, q1 + d, w, w, bevel=0)


def _spring(a, i, length):
    """Пружина из дыры сиденья (часть SpringL / SpringR): от основания под обивкой вверх на length."""
    x, y = SPRING_BASE[i]
    base = Vector((x, y, SEAT - 0.06))
    n = SPRING_N * max(1.0, length / 0.55) ** 0.5  # вытянутая пружина — витки реже, но их чуть больше
    _coils(a, base, base + Vector((0.0, 0.0, length)), SPRING_R, n, w=SPRING_W)


# ── Голова бегемота ───────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    zb = ZB
    # затылок и лоб в обивке; верхняя морда — широкий розовый «чемодан» с подушечками ноздрей сверху
    a.prism("fabric", S.octagon(-0.62, 0.62, zb + 0.4, zb + 1.22, 0.22), -1.3, -0.58, axis="y")
    a.prism("fabric", S.octagon(-0.72, 0.72, zb + 0.48, zb + 1.04, 0.22), -1.42, -1.06, axis="y")  # переход ярусом
    # v2: срез углов 0.1 (было 0.24 — шестигранная морда спереди читалась пухлыми губами), морда выше
    a.prism("snout", S.octagon(-0.82, 0.82, zb + 0.48, zb + 1.04, 0.1), -1.9, -1.2, axis="y")
    a.box("mouthIn", -0.66, 0.66, -1.78, -1.22, zb + 0.478, zb + 0.49, bevel=0)  # нёбо (видно в зевке)
    for s in (1, -1):
        # v2: подушечки ноздрей — бугры над мордой у переднего края, видны спереди
        C.disc(a, "snoutD", s * 0.36, -1.7, 0.16, zb + 1.0, zb + 1.16, n=8)
        a.box("nostril", s * 0.36 - 0.08, s * 0.36 + 0.08, -1.75, -1.66, zb + 1.15, zb + 1.17, bevel=0)
        # улыбка спереди: уголки рта вверх от линии рта
        C.bar(a, "mouth", (s * 0.5, -1.915, zb + 0.47), (s * 0.74, -1.915, zb + 0.6), 0.05, 0.035, bevel=0)
        # бугор глаза и глаз
        C.blob(a, "fabric", (s * EYE_X, EYE_Y, EYE_Z - 0.02), 0.25, 0.22, 0.24, n=4)
        C.round_eye(a, (s * EYE_X, EYE_Y - 0.2, EYE_Z), EYE_R, look=p["look"], pupil=0.55, depth=0.05)
        # уголок рта — улыбка: короткая тёмная черта на боку морды, вверх-назад
        C.bar(a, "mouth", (s * 0.825, -1.36, zb + 0.47), (s * 0.835, -1.22, zb + 0.58), 0.035, 0.035, bevel=0)


def _lids(a, lid):
    """Веки (часть Lids): опущены на долю lid; закрытые (lid = 1) — с тёмной линией ресниц внизу."""
    for s in (1, -1):
        x, y, z, r = s * EYE_X, EYE_Y - 0.2, EYE_Z, EYE_R
        z0 = z + r - 2 * r * lid
        a.box("fabric", x - r - 0.01, x + r + 0.01, y - 0.11, y + 0.03, z0, z + r + 0.05, bevel=0.012)
        if lid >= 0.95:
            a.box("dark", x - r + 0.02, x + r - 0.02, y - 0.125, y - 0.1, z0 + 0.02, z0 + 0.06, bevel=0)


def _jaw(a, jaw):
    """Нижняя челюсть: розовая, ярусом к подбородку; сверху — дно рта и язык-подушечка (зубов нет)."""
    zb = ZB
    a.prism("snout", S.octagon(-0.76, 0.76, zb + 0.22, zb + 0.44, 0.07), -1.86, -1.1, axis="y")
    a.prism("snoutD", S.octagon(-0.6, 0.6, zb + 0.12, zb + 0.3, 0.1), -1.7, -1.2, axis="y")
    a.box("mouth", -0.72, 0.72, -1.83, -1.13, zb + 0.44, zb + 0.47, bevel=0)  # линия рта / дно
    a.box("mouthIn", -0.6, 0.6, -1.76, -1.16, zb + 0.465, zb + 0.475, bevel=0)
    if jaw >= 15:  # язык-подушечка — только в открытом рту (закрытый рот — тёмная линия)
        a.box("tongue", -0.34, 0.34, -1.62, -1.2, zb + 0.46, zb + 0.56, bevel=0.03)


def _ear(a, s):
    x0, y0, z0 = EAR_PIV
    x0, z0 = x0 * s, z0 + 0.16  # основание уха — на 0.16 выше оси
    xa, xb = sorted((x0 - s * 0.15, x0 + s * 0.15))
    # основание уха утоплено в голову на 0.2 (сустав не раскрывается — joint_check)
    a.prism("fabric", S.octagon(xa, xb, z0 - 0.2, z0 + 0.34, 0.09), y0 - 0.07, y0 + 0.07, axis="y")
    a.box("earIn", xa + 0.06, xb - 0.06, y0 - 0.09, y0 - 0.06, z0 + 0.04, z0 + 0.26, bevel=0)


def _tail(a):
    """Хвостик-обрубок с горчичной кисточкой-бахромой (кисточка кресла) посередине высоты спинки."""
    c = TAIL_PIVOT
    C.bar(a, "fabric", (0.0, c.y - 0.04, c.z), (0.0, c.y + 0.2, c.z - 0.08), 0.13, 0.13, bevel=0)
    a.frustum("fringe", (-0.07, 0.07, c.y + 0.16, c.y + 0.28), (-0.11, 0.11, c.y + 0.18, c.y + 0.32),
              c.z - 0.08, c.z - 0.3, bevel=0.01)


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

    mh = g @ mb @ _head_m(p["head"])
    add("Body", g @ mb, _body)
    add("Head", mh, _head, p)
    add("Jaw", mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw, p["jaw"])
    add("Lids", mh, _lids, p["lid"])
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_PIV[0], EAR_PIV[1], EAR_PIV[2]))
        add("Ear" + side, mh @ C.tilt(piv, "X", -p["ears"]), _ear, s)
    add("Tail", g @ mb @ C.tilt(TAIL_PIVOT, "X", p["tail"]), _tail)
    for i, side in enumerate(("L", "R")):
        length, side_deg, back_deg = p["springs"][i]
        x, y = SPRING_BASE[i]
        base = Vector((x, y, SEAT - 0.06))
        m = C.tilt(base, "Y", side_deg) @ C.tilt(base, "X", -back_deg)
        add("Spring" + side, g @ mb @ m, _spring, i, length)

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
    eye = tuple(g @ mb @ _head_m(0.0) @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}
