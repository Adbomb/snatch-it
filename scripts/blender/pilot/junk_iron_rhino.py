"""Концепт Э3, зона 1 «Свалка», пачка 3 (D78): «Утюг-носорог» (JunkIronRhino, Rare) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1): «Утюг-носорог, пар из ноздрей». Тело — старый паровой утюг
голубой эмали на хромированной подошве: острый нос подошвы — носорожья морда, носик-распылитель — рог, паровые
отверстия — ноздри; корпус — клин утюга ярусами D39 от кончика морды к плоской спине (v2), глаза на скате лба, сверху —
деревянная ручка утюга дугой, под ней — круглый регулятор нагрева со стрелкой; сзади у угла — резиновая втулка и
короткий тканевый шнур с вилкой — хвостик. Нижняя челюсть — передний клин хромированной подошвы (откидывается вниз, во рту розовый язык).
Гэг «разводит пары» (такт тишины, поза gag): носорог опускает голову рогом вперёд, левой передней лапой роет землю,
регулятор щёлкает на максимум, уши прижаты, взгляд с прищуром и бровями вниз — «сейчас разгонюсь», — из ноздрей
двумя струями вбок вырываются клубы пара, хвост-шнур торчком. Пар — гэг-эффект (часть Steam, как Splash у
Верблюжонка-фляги и Water у Скорпиона-лейки): в модель существа не входит, в игре — частицы.

Ноги — шаблон D78 четвероногого (как у Тостера-бульдога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад), ноги-тумбы носорога — толстые, почти прямые, три копытца-ногтя спереди, подошва всегда
плоская. Колени опорных ног — двухзвенная IK от бедра к лодыжке в наклонённой плоскости ноги, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Jaw, Brow, EarL, EarR, Dial, Tail + 12 частей ног = 19;
Steam — гэг-эффект (только в run_a и gag), не часть модели.
Масштаб K = 1.3: рост в покое ≈ 2.7, длина ≈ 3.2, ширина ≈ 2.0.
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
# совсем (pilot_prod/build.py выключает их, рельеф — в запечённых нормалях), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkIronRhino"
NAME_RU = "Утюг-носорог"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — носорог, у которого тело — старый паровой утюг голубой эмали на хромированной подошве. "
    "Острый нос подошвы — морда, носик-распылитель — рог, паровые отверстия — ноздри, ручка утюга — дуга на спине, "
    "регулятор нагрева — под ручкой, шнур с вилкой — хвостик. Читается с одного взгляда: утюг на ногах-тумбах с рогом.",
    "Силуэт (v2, круг 2): сбоку — клин утюга: от низкого кончика морды с рогом ярусы D39 ступенями поднимаются к "
    "плоской спине, над ней — открытая деревянная дуга ручки, снизу по всей длине — хромированная подошва с острым "
    "носом, ноги-тумбы. Спереди — скат лба с глазами, рог по центру перед ним, ноздри у кончика морды, ушки по краям "
    "спины. Шнур-хвост выходит сзади у левого угла (как у настоящего утюга). v1 (лоб стеной, короб загривка) "
    "читался коробкой; полосы-складки по бокам читались «II», ноздри с ободками — «OO», круглая вилка по центру "
    "сзади — «O»: убраны.",
    "v3 (дизайнер, D89): ручка ниже, дальше назад и шире рога — спереди не продолжает рог вверх, сзади торец — "
    "широкая плашка; ноздри — горизонтальные прорези; в гэге землю роет левая передняя (ближняя к камере) с большим "
    "махом назад.",
    "Морда и эмоция: в покое — добродушный и любопытный: крупные круглые глаза с белком и бликом на скате лба "
    "(наклон 30°, смотрят вперёд и чуть вверх), брови с чуть поднятыми внутренними концами, румянец на ступени под "
    "глазами, рот приоткрыт (подошва-челюсть опущена на 7°, видно розовый язык и хромированную «улыбку» подошвы).",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* + "
    "FootB* (сгиб назад); толстые серые тумбы, колени и лодыжки — шары темнее, на каждой лапе три кремовых "
    "копытца-ногтя. Ноги ≈ 0.27 роста.",
    "Бег: тяжёлая рысь по диагоналям (FR+BL, затем FL+BR). run_a — контакт: корпус ниже и клюёт носом, уши назад, "
    "хвост-шнур вверх, из ноздрей пыхают два маленьких облачка (эффект); run_b — перенос: корпус выше, маховые "
    "поджаты, хвост вниз, рот приоткрыт.",
    "Гэг (такт тишины перед раскрытием, поза gag): «разводит пары» — опускает голову рогом вперёд, левой передней "
    "лапой роет землю, регулятор щёлкает на максимум (стрелка поворачивается), уши прижаты, прищур и брови вниз "
    "(озорная решимость, не злость: румянец и язык видны), хвост-шнур торчком; из ноздрей двумя струями вбок — "
    "клубы пара. Пар — гэг-эффект (часть Steam), в модель не входит; в игре — частицы и шипение.",
    "Вид глазами (pov = run_a): камера EyeCam перед кончиком морды, впереди рога; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Jaw, Brow, EarL, EarR, Dial, Tail + ноги 4 × 3 = 19 (в пределе 10–25). "
    "SPECS для build.py: Jaw ← Body (jaw_hinge), EarL/EarR ← Body (ear_pivot), Dial ← Body (dial_pivot), "
    "Tail ← Body (tail_pivot). Steam — эффект, не часть.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, цифр и логотипов нет (на регуляторе — только "
    "стрелка, без делений); рог — тупой хромированный носик утюга; зубов нет. Не похож на известных персонажей: "
    "утюг-носорог из ярусов D39, ручка дугой, шнур с вилкой.",
]
PALETTE = {
    "shell": "5B9BD5",  # эмаль корпуса (кольца D39)
    "shellD": "3C73AA",  # тыльная сторона ушей
    "steel": "C9D1DC",  # хром: подошва, рог, регулятор, ободки ноздрей
    "steelD": "8A94A6",  # челюсть-подошва снизу, втулка регулятора
    "handle": "8A5A36",  # ручка утюга (дерево; v2: не тёмная — тёмный брусок над рогом читался «!»)
    "pointer": "E8413C",  # стрелка регулятора
    "vent": "2B2530",  # паровые отверстия-ноздри
    "rubber": "3A3540",  # втулка шнура
    "cord": "D9573F",  # тканевый шнур
    "plug": "F2E6CC",  # вилка шнура
    "skin": "8C96A6",  # ноги носорога (кольца D39)
    "skinD": "6B7486",  # колени, лодыжки
    "nail": "F3E9D2",  # копытца-ногти
    "earIn": "F4A6B8",  # ухо внутри
    "brow": "2F4F7A",  # брови
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки
    "glint": "FFFFFF",  # блики
    "mouth": "5A2433",  # рот
    "tongue": "FF8FA3",  # язык
    "cheek": "FF9CB0",  # румянец
    "steam": "F2F6FB",  # пар (гэг-эффект)
}
RINGS = {"shell", "skin"}  # кольца D39 — на корпусе и ногах

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.3
ZB = 0.55  # низ подошвы в покое
SOLE_T = 0.12  # толщина подошвы
# Подошва утюга (план x–y): плоский зад, острый нос впереди (−y)
SOLE = [(-0.6, 0.95), (0.6, 0.95), (0.72, 0.83), (0.72, -0.2), (0.2, -1.2), (-0.2, -1.2), (-0.72, -0.2),
        (-0.72, 0.83)]
JAW_Y = -0.55  # шов подошвы: впереди — челюсть, сзади — корпус
SNOUT = [(-0.56, 0.9), (0.56, 0.9), (0.67, 0.79), (0.67, -0.2), (0.18, -1.14), (-0.18, -1.14), (-0.67, -0.2),
         (-0.67, 0.79)]  # нижний ярус: кончик морды и бока
# v2 (круг 2): корпус — клин утюга ярусами D39 (лоб стеной и короб загривка читались коробкой): ярус k — (низ, верх,
# сдвиг внутрь от SNOUT, передний срез y); от кончика морды ступени поднимаются к спине, сверху — плоская спина утюга
TIERS = ((ZB + SOLE_T + 0.01, ZB + 0.36, 0.0, -2.0), (ZB + 0.34, ZB + 0.54, 0.02, -0.98),
         (ZB + 0.52, ZB + 0.72, 0.04, -0.8), (ZB + 0.7, ZB + 0.88, 0.06, -0.62), (ZB + 0.86, ZB + 1.0, 0.09, -0.44))
TOP = ZB + 1.0  # плоская спина утюга
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.27, -0.76, ZB + 0.79, 0.17
EYE_TILT = 30.0  # глаза на скате лба смотрят вперёд и чуть вверх
NOSTRIL_X, NOSTRIL_Z, NOSTRIL_Y = 0.08, ZB + 0.25, -1.14
HORN_Y, HORN_Z = -0.9, ZB + 0.54
HANDLE_W = 0.2  # полуширина ручки (v3: шире рога в основании)
BODY_C = Vector((0.0, 0.0, ZB + 0.5))  # точка наклона корпуса
JAW_HINGE = Vector((0.0, JAW_Y, ZB + SOLE_T))  # клин подошвы откидывается вниз вокруг оси x
EAR_PIVOT = Vector((0.42, -0.28, TOP))
DIAL_C = Vector((0.0, 0.2, TOP))
# оси детали регулятора: локальная x — вверх (ось вращения), локальная z — вперёд-назад (−z → −y мира)
DIAL_FRAME = Matrix.Translation(DIAL_C) @ Matrix.Rotation(math.radians(-90.0), 4, "Y")
# v2: шнур выходит сзади у угла (как у настоящего утюга), не посередине — сзади по центру нет «O» и «!»
TAIL_PIVOT = Vector((0.34, 0.88, ZB + 0.62))
EYE_CAM = (0.0, -1.3, ZB + 0.72)  # перед кончиком морды, впереди рога
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.5, -0.3, 0.34, 0.32, True),
    "FR": (-0.5, -0.3, 0.34, 0.32, True),
    "BL": (0.5, 0.58, 0.36, 0.32, False),
    "BR": (-0.5, 0.58, 0.36, 0.32, False),
}
HIP_Z = ZB + 0.16
SPLAY = 8.0  # ноги-тумбы почти прямые
FOOT_YAW = 6.0
FOOT_SOLE = [(0.13, -0.16), (-0.24, -0.16), (-0.28, -0.14)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.26, -0.11)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), jaw (° вниз), look, brow (подъём), lid (прищур), tail (° вверх), ears — (наружу°, назад°),
# dial (° стрелки), steam (None / "small" / "big"); legs — как у Тостера-бульдога: ("ik", y лодыжки, φ [, z, отведение])
# / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "jaw": 7.0, "look": (0.0, -0.2), "brow": 0.0, "lid": 0.0, "tail": 0.0,
        "ears": (18.0, 0.0), "dial": 40.0, "steam": None,
        "legs": {"FL": ("ik", -0.32, 0.0), "FR": ("ik", -0.32, 0.0), "BL": ("ik", 0.6, 0.0),
                 "BR": ("ik", 0.6, 0.0)},
    },
    "run_a": {
        "lift": -0.05, "pitch": 5.0, "jaw": 10.0, "look": (0.0, -0.1), "brow": 0.02, "lid": 0.0, "tail": 35.0,
        "ears": (24.0, -25.0), "dial": 40.0, "steam": "small",
        "legs": {"FR": ("ik", -0.66, 14.0), "BL": ("ik", 0.36, 6.0), "FL": ("ik", -0.04, -28.0),
                 "BR": ("ik", 0.88, -30.0)},
    },
    "run_b": {
        "lift": 0.05, "pitch": -2.0, "jaw": 4.0, "look": (0.0, -0.1), "brow": 0.02, "lid": 0.0, "tail": -12.0,
        "ears": (12.0, 10.0), "dial": 40.0, "steam": None,
        "legs": {"FR": ("ik", -0.32, 0.0), "BL": ("ik", 0.58, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «разводит пары»: голова вниз рогом вперёд, правая передняя роет землю (отведена назад), регулятор на максимум,
    # уши прижаты, прищур, хвост-шнур торчком, из ноздрей — клубы пара (эффект)
    "gag": {
        "lift": -0.04, "pitch": 7.0, "jaw": 5.0, "look": (0.0, 0.1), "brow": -0.05, "lid": 0.32, "tail": 80.0,
        "ears": (8.0, -55.0), "dial": 300.0, "steam": "big",
        # v3 (дизайнер, D89): роет землю ЛЕВАЯ передняя (ближняя к камере сбоку и в 3/4) с большим махом назад
        "legs": {"FR": ("ik", -0.4, 0.0), "FL": ("fk", -50.0, -88.0, 70.0), "BL": ("ik", 0.66, 0.0),
                 "BR": ("ik", 0.66, 0.0)},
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


def jaw_hinge(pose="idle"):
    return body_point(JAW_HINGE, pose)


def tail_pivot(pose="idle"):
    return body_point(TAIL_PIVOT, pose)


def dial_pivot(pose="idle"):
    return body_point(DIAL_C, pose)


def ear_pivot(s, pose="idle"):
    return body_point((s * EAR_PIVOT.x, EAR_PIVOT.y, EAR_PIVOT.z), pose)


# ── Ноги-тумбы ────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    m = 0.22 if hind else 0.2
    a.prism("skin", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.07), -0.26, 0.08)  # мышца ярусом у бедра
    a.prism("skin", S.octagon(-0.16, 0.16, -0.16, 0.16, 0.05), -length + 0.04, -0.22)
    C.disc(a, "skinD", -length, 0.0, 0.16, -0.17, 0.17, n=8, axis="x")  # колено


def _lower(a, length):
    a.prism("skin", S.octagon(-0.14, 0.14, -0.14, 0.14, 0.045), -length + 0.05, 0.03)


def _foot(a):
    """Нога-тумба: сустав-шар, широкая подушка ярусом, три кремовых копытца-ногтя спереди."""
    C.disc(a, "skinD", 0.0, 0.0, 0.12, -0.13, 0.13, n=8, axis="x")  # лодыжка
    a.prism("skin", S.octagon(-0.19, 0.19, -0.24, 0.13, 0.08), -0.16, -0.05)
    a.prism("skin", S.octagon(-0.15, 0.15, -0.17, 0.09, 0.06), -0.06, 0.03)
    for k in (-1, 0, 1):
        a.box("nail", k * 0.11 - 0.045, k * 0.11 + 0.045, -0.29, -0.2, -0.16, -0.07, bevel=0)


# ── Корпус-утюг и морда ───────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    # подошва (задняя часть; передний клин — челюсть) и клин корпуса ярусами от кончика морды к спине
    a.prism("steel", _clip(SOLE, JAW_Y, 2.0), ZB, ZB + SOLE_T)
    for z0, z1, inset, y_front in TIERS:
        a.prism("shell", _clip(S._inset(SNOUT, inset) if inset else SNOUT, y_front, 2.0), z0, z1)
    # ручка утюга (дерево): открытая дуга. v3 (дизайнер, D89): ниже, дальше назад и шире рога — спереди стойка не
    # продолжает рог вверх («единорог»), сзади торец — широкая плашка, а не палочка над корпусом
    a.box("handle", -HANDLE_W, HANDLE_W, 0.56, 0.8, TOP - 0.02, ZB + 1.4, bevel=0.03)  # задняя стойка
    C.bar(a, "handle", (0.0, 0.74, ZB + 1.36), (0.0, 0.0, ZB + 1.3), 2 * HANDLE_W, 0.15, bevel=0.03)  # хват
    a.box("handle", -HANDLE_W, HANDLE_W, -0.02, 0.12, TOP - 0.02, ZB + 1.34, bevel=0.03)  # передняя стойка
    C.disc(a, "steelD", DIAL_C.x, DIAL_C.y, 0.17, TOP - 0.01, TOP + 0.03, n=10)  # втулка регулятора
    _face(a, p)


def _tilted(a, c, fn):
    """Детали fn() в наклоне EYE_TILT вокруг оси x через точку c (лицевая сторона −y смотрит вперёд-вверх)."""
    base = a.transform
    a.transform = base @ C.tilt(c, "X", -EYE_TILT)
    try:
        fn()
    finally:
        a.transform = base


def _face(a, p):
    # рог — носик-распылитель: хромированные ярусы, наклон вперёд
    mh = C.tilt((0.0, HORN_Y, HORN_Z), "X", 12.0)
    for r, z0, z1 in ((0.14, 0.0, 0.14), (0.105, 0.13, 0.28), (0.07, 0.27, 0.4), (0.04, 0.39, 0.48)):
        a.prism("steel", S.octagon(-r, r, HORN_Y - r, HORN_Y + r, r * 0.4), HORN_Z - 0.02 + z0, HORN_Z + z1,
                matrix=mh)
    # ноздри — паровые прорези у кончика морды (v3, дизайнер D89: горизонтальные прорези, не точки-пятачок)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.025, s * 0.14))
        a.box("vent", x0, x1, NOSTRIL_Y - 0.02, NOSTRIL_Y + 0.02, NOSTRIL_Z - 0.018, NOSTRIL_Z + 0.018, bevel=0)
    # глаза на скате лба (наклон EYE_TILT), гнездо глаза уходит в корпус; румянец на ступени под глазами
    for s in (1, -1):
        c = (s * EYE_X, EYE_Y, EYE_Z)

        def eye(c=c):
            C.disc(a, "shell", c[0], c[2], EYE_R + 0.035, c[1] - 0.02, c[1] + 0.24, axis="y")  # гнездо
            C.round_eye(a, (c[0], c[1] - 0.02, c[2]), EYE_R, look=p["look"], pupil=0.55, depth=0.06, lid=p["lid"],
                        lid_key="shell")

        _tilted(a, c, eye)
        x0, x1 = sorted((s * 0.33, s * 0.44))
        a.box("cheek", x0, x1, -0.78, -0.68, TIERS[2][1] - 0.005, TIERS[2][1] + 0.012, bevel=0)


def _brow(a, b, frown):
    """Брови (часть Brow) над глазами в наклоне ската: в покое внутренние концы чуть выше — любопытный; в гэге —
    ниже и ровнее (решимость)."""
    for s in (1, -1):
        c = (s * EYE_X, EYE_Y, EYE_Z)
        z = EYE_Z + EYE_R + 0.07 + b
        dz = -0.03 if frown else 0.04

        def bar(s=s, z=z, dz=dz):
            # брусок глубокий (0.4): задним краем уходит в скат лба — бровь не висит над корпусом (build: «летающая деталь»)
            C.bar(a, "brow", (s * 0.47, EYE_Y + 0.12, z), (s * 0.1, EYE_Y + 0.12, z + dz), 0.4, 0.07)

        _tilted(a, c, bar)


def _jaw(a):
    """Нижняя челюсть — передний клин хромированной подошвы; рот и язык на его верхней грани."""
    a.prism("steel", _clip(SOLE, -2.0, JAW_Y), ZB, ZB + SOLE_T)
    a.box("steelD", -0.3, 0.3, -0.95, JAW_Y + 0.02, ZB - 0.015, ZB + 0.005, bevel=0)  # прорезь снизу (тень)
    mouth = _clip(S._inset(SNOUT, 0.07), -2.0, JAW_Y - 0.02)
    a.prism("mouth", mouth, ZB + SOLE_T, ZB + SOLE_T + 0.012, bevel=0)
    a.box("tongue", -0.13, 0.13, -0.92, JAW_Y - 0.08, ZB + SOLE_T + 0.01, ZB + SOLE_T + 0.04, bevel=0)


def _ear(a, s):
    """Ушко носорога: трубочкой ярусами, внутри розовое."""
    x = s * EAR_PIVOT.x
    a.box("shell", x - 0.08, x + 0.08, EAR_PIVOT.y - 0.05, EAR_PIVOT.y + 0.08, TOP - 0.02, TOP + 0.24)
    a.box("shellD", x - 0.055, x + 0.055, EAR_PIVOT.y - 0.03, EAR_PIVOT.y + 0.07, TOP + 0.23, TOP + 0.33)
    a.box("earIn", x - 0.045, x + 0.045, EAR_PIVOT.y - 0.065, EAR_PIVOT.y - 0.04, TOP + 0.05, TOP + 0.27, bevel=0)


def _dial(a):
    """Регулятор нагрева: хромированная ручка-шайба и красная стрелка-гребень (без делений и цифр). Деталь строится в
    осях, где локальная x — вертикаль (DIAL_FRAME): роль wheel в clips_rig вращает часть вокруг её оси x."""
    C.disc(a, "steel", 0.0, 0.0, 0.13, 0.02, 0.09, n=10, axis="x")  # axis="x": точки — (z, y) → здесь (y', z')
    a.box("pointer", 0.08, 0.12, -0.14, 0.02, -0.025, 0.025, bevel=0)


def _tail(a):
    """Хвостик (v2): шнур выходит сзади у левого угла — резиновая втулка, короткий тканевый шнур наружу-вниз и вилка
    брусочком (сзади по центру ничего нет: круглая вилка посередине читалась «O»)."""
    c = TAIL_PIVOT
    C.bar(a, "rubber", (c.x, c.y - 0.02, c.z), (c.x + 0.1, c.y + 0.14, c.z - 0.04), 0.13, 0.13, bevel=0)
    C.bar(a, "cord", (c.x + 0.08, c.y + 0.12, c.z - 0.04), (c.x + 0.24, c.y + 0.26, c.z - 0.24), 0.07, 0.07, bevel=0)
    C.bar(a, "plug", (c.x + 0.22, c.y + 0.24, c.z - 0.2), (c.x + 0.31, c.y + 0.32, c.z - 0.38), 0.15, 0.13, bevel=0)


def _steam(a, kind):
    """Гэг-эффект: клубы пара из ноздрей вбок-вперёд (в игре — частицы); small — на бегу, big — в гэге."""
    if kind == "small":
        puffs = ((0.27, -1.24, NOSTRIL_Z + 0.0, 0.08), (0.44, -1.17, NOSTRIL_Z + 0.12, 0.11))
    else:
        puffs = ((0.24, -1.26, NOSTRIL_Z - 0.04, 0.1), (0.46, -1.33, NOSTRIL_Z + 0.02, 0.14),
                 (0.72, -1.34, NOSTRIL_Z + 0.14, 0.18), (0.98, -1.27, NOSTRIL_Z + 0.32, 0.15))
    for s in (1, -1):
        for x, y, z, r in puffs:
            C.blob(a, "steam", (s * x, y, z), r, r * 0.9, r * 0.8, n=3)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали); брови и уши —
# «in» (ось утоплена в корпус). Регулятор — роль wheel: clips_rig вращает его вокруг оси x детали, а она у Dial
# вертикальна (DIAL_FRAME). Steam — гэг-эффект, в позе idle его нет, в модель не идёт.
PROD_SPEC = {
    "eye_part": "Body",  # морда — передний скат корпуса-утюга
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # передний клин подошвы
        "Brow": ("Body", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
        "EarL": ("Body", "ear", ("in", 0.08, ("local", lambda m: tuple(m.EAR_PIVOT))), None),
        "EarR": ("Body", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_PIVOT.x, m.EAR_PIVOT.y, m.EAR_PIVOT.z))),
                 None),
        "Dial": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # регулятор нагрева крутится (гэг)
        "Tail": ("Body", "tail", ("local", lambda m: tuple(m.TAIL_PIVOT)), "tail"),  # шнур с вилкой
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
    mb, chains, g = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body, p)
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Brow", g @ mb, _brow, p["brow"], pose == "gag")
    out, back = p["ears"]
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_PIVOT.x, EAR_PIVOT.y, EAR_PIVOT.z))
        add("Ear" + side, g @ mb @ C.tilt(piv, "Y", s * out) @ C.tilt(piv, "X", back), _ear, s)
    add("Dial", g @ mb @ C.tilt(DIAL_C, "Z", -p["dial"]) @ DIAL_FRAME, _dial)
    add("Tail", g @ mb @ C.tilt(TAIL_PIVOT, "X", p["tail"]), _tail)
    model_parts = len(arts) + 12
    if p["steam"]:
        add("Steam", g @ mb, _steam, p["steam"])  # гэг-эффект, не часть модели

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
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Steam"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}
