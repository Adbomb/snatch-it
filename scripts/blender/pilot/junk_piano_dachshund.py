"""Концепт Э3, зона 1 «Свалка», пачка 4 (D78, D90): «Пианино-такса» (JunkPianoDachshund, Epic) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md, Epic Свалки): «Пианино-такса, клавиши-зубы». Тело — длинный корпус старого
кабинетного рояля из красного дерева: в плане — узнаваемый контур рояля (прямой левый бок, правый сужается к
скруглённому хвосту), сверху — крышка на петлях, под ней — бронзовая рама со струнами и красные войлочные
демпферы; под грудью — лира с тремя педалями. Голова на линии спины (v3, D91 — без высокой шеи): длинная морда таксы —
золотая крышка клавиатуры (признак Epic Свалки, одна главная золотая деталь), пасть — клавиатура (на нижней челюсти
ряд белых клавиш с чёрными между ними — «клавиши-зубы»), нос — эбеновая кнопка; уши — длинные висячие
дощечки-крышки на петельках. Ноги — точёные ножки рояля с бронзовыми кольцами-коленями и бронзовыми колёсными
чашками-лапами с клавишами-ноготками. Хвост — подпорка крышки
(деревянная палочка с бронзовым наконечником).
Гэг «Концертный выход» (такт тишины, поза gag): крышка рояля распахивается на 55° парусом, хвост-подпорка взлетает
и подпирает её, такса поворачивает голову к камере, задирает нос и раскрывает пасть-клавиатуру в улыбке, уши-крышки
взлетают в стороны. Две ноты — гэг-эффект (часть Notes): в модель не входят, в игре — частицы и аккорд.

Ноги — шаблон D78 четвероногого (как у Утюга-носорога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад); колени опорных ног — двухзвенная IK от бедра к лодыжке, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Head, Jaw, Lid, EarL, EarR, Tail + 12 частей ног = 19;
Notes — гэг-эффект (только в gag), не часть модели. Масштаб K = 1.0: рост ≈ 2.1 (D91: ниже 2.5 можно), длина ≈ 3.6.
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

# Фаски в концепте — только на крупных деталях (как у образцов пачки 3): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkPianoDachshund"
NAME_RU = "Пианино-такса"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — такса, у которой длинное тело — старый кабинетный рояль из красного дерева. В плане корпус "
    "— контур рояля (прямой левый бок, правый бок сужается к скруглённому хвосту); сверху крышка на петлях, под ней "
    "бронзовая рама со струнами и красные демпферы; под грудью — лира с тремя педалями. Голова на линии спины: длинная "
    "морда таксы — золотая крышка клавиатуры, пасть — клавиатура (клавиши-зубы на нижней челюсти), нос — эбеновая "
    "кнопка, уши — висячие дощечки-крышки на петельках, хвост — подпорка крышки.",
    "v3 (дизайнер, D91): голова опущена на линию спины, как у Сапога-таксы (высокой шеи нет, спереди не «колонна»), "
    "рост ≈ 2.1 < 2.5 допустим. Признак Epic Свалки — одна главная золотая деталь: морда-крышка клавиатуры (цветом в "
    "карте, без свечения); остальной металл — тусклая старая бронза.",
    "Силуэт: сбоку — длинный низкий ящик на коротких точёных ножках, впереди на линии спины — голова с длинной золотой "
    "мордой и полкой клавиш, уши свисают ниже пасти, сзади торчит хвост-палочка. Сверху и в 3/4 — контур рояля. "
    "Отличие от Сапога-таксы (Common): не жёлтый и не мягкий — тёмное красное дерево, золото и слоновая кость, контур "
    "рояля, хвост — прямая палочка, морда с клавиатурой.",
    "Морда и эмоция: самодовольный артист — крупные круглые глаза с бликом смотрят чуть вниз на игрока, брови "
    "дугой из эбена, румянец; пасть приоткрыта (10°), видна полка клавиш — «улыбка-клавиатура»; клавиши "
    "плоские прямоугольные, без клыков и острых краёв, губа над ними тёмная.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* + "
    "FootB* (сгиб назад); бедро — точёная «груша» ножки рояля, колено — бронзовое кольцо, голень — точёная ножка, "
    "лапа — бронзовая колёсная чашка с тремя клавишами-ноготками. Ноги ≈ 0.3 роста (такса).",
    "Бег: рысь по диагоналям (FR+BL, затем FL+BR). run_a — контакт: корпус ниже, нос вниз, уши-крышки отлетают "
    "в стороны, хвост назад; run_b — перенос: корпус выше, маховые поджаты, крышка подпрыгивает (8°), хвост торчком.",
    "Гэг (такт тишины перед раскрытием, поза gag): «Концертный выход» — 1) крышка рояля распахивается на 55° "
    "парусом (видны бронзовая рама, струны и демпферы), 2) хвост-подпорка взлетает и подпирает крышку, 3) такса "
    "поворачивает голову к камере, задирает нос и раскрывает пасть-клавиатуру (26°), уши-крышки взлетают. "
    "Две ноты — гэг-эффект (часть Notes), в модель не входят; в игре — частицы и аккорд.",
    "Эпик против Rare: золотая морда-крышка клавиатуры (D91), сложнее силуэт (контур рояля, хвост-подпорка), больше "
    "отделки (петли, кольца-колени, педали), гэг меняет силуэт целиком (раскрытый рояль). Свечения и неона нет.",
    "Вид глазами (pov = run_a): камера EyeCam перед кончиком носа на высоте глаз; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Head, Jaw, Lid, EarL, EarR, Tail + ноги 4 × 3 = 19 (в пределе "
    "10–25). Head ← Body (head_pivot), Jaw ← Head (jaw_hinge), EarL/EarR ← Head (ear_pivot), Lid ← Body "
    "(lid_hinge, ось вдоль корпуса по левому боку; в клипах неподвижна, открывает её жест), Tail ← Body "
    "(tail_pivot); ноги ← Body. Notes — эффект, не часть.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, логотипов и марок нет; ноты — только как эффект, "
    "без нотных листов и надписей. Клавиши-зубы — плоские, без оскала. Не похож на известных "
    "персонажей: рояль-такса из ярусов D39, хвост-подпорка, уши-крышки.",
]
PALETTE = {
    "wood": "9A3B2A",  # красное дерево: корпус, крышка, голова, ноги (кольца D39)
    "woodD": "5E2219",  # отделка: цоколь, обвязка, пояс, уши-панели, лира
    "woodL": "C9845A",  # изнанка крышки (видна в гэге)
    "gold": "F2C230",  # признак Epic Свалки (D91): золотая крышка клавиатуры — морда; одна главная деталь
    "brass": "8A6A3E",  # старая бронза: петли, кольца-колени, чашки-лапы, педали, рама (v3: не золото)
    "brassD": "6B5030",  # распорки рамы, ободки
    "string": "D9DEE6",  # струны
    "felt": "C8323C",  # войлок: демпферы, губа над клавишами
    "ivory": "FFF4DC",  # белые клавиши, ноготки
    "ebony": "1F1A22",  # чёрные клавиши, нос, наконечник хвоста
    "brow": "2A1E22",  # брови
    "mouth": "4A1420",  # глубина пасти
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки
    "glint": "FFFFFF",  # блики
    "cheek": "FF9CB0",  # румянец
    "note": "2A2433",  # ноты (гэг-эффект)
}
RINGS = {"wood"}  # кольца D39 — на красном дереве

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
ZB = 0.66  # низ корпуса в покое
TOP = ZB + 0.74  # верх обвязки корпуса — на нём лежит крышка
# Корпус рояля в плане (x, y), выпуклый: перед — −y, прямой левый бок −x (петли крышки), правый бок сужается к хвосту
PLAN = [(-0.64, -0.86), (0.64, -0.86), (0.64, 0.26), (0.52, 0.72), (0.3, 1.06), (0.0, 1.28), (-0.4, 1.34),
        (-0.6, 1.24), (-0.64, 1.02)]
LID_Y0 = -0.5  # крышка начинается за головой
BODY_C = Vector((0.0, 0.2, ZB + 0.4))  # точка наклона корпуса
LID_HINGE = Vector((-0.64, 0.0, TOP))  # ось петель крышки — вдоль y по левому (прямому) боку
# v3 (дизайнер, D91): голова ниже — на линии спины, как у Сапога-таксы, без высокой шеи. Голова строится в прежних
# числах и опускается на HEAD_DROP (сдвиг входит в матрицу части: шарниры модуля — в осях детали, PROD_SPEC «local»)
HEAD_DROP = 0.8
HEAD_PIV = Vector((0.0, -0.95, ZB + 1.19))  # голова кивает и поворачивается вокруг этой точки
HZ = ZB + 1.06  # низ черепа
JAW_HINGE = Vector((0.0, -1.22, ZB + 1.14))
JAW_TOP = ZB + 1.12  # верх нижней челюсти — на нём клавиши
EYE_X, EYE_Y, EYE_Z, EYE_R = 0.2, -1.3, ZB + 1.62, 0.16
EAR_PIV = (0.44, -1.02, ZB + 1.76)  # ось уха — у верхнего края бока черепа
TAIL_PIVOT = Vector((-0.15, 1.36, ZB + 0.46))
TAIL_L = 0.98
EYE_CAM = (0.0, -2.08, EYE_Z)  # перед кончиком носа на высоте глаз
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
# v3: сегменты длиннее при той же высоте бедра — в покое колено согнуто ≈ 75° (как у других четвероногих Свалки);
# почти прямые ноги (≈ 40°) давали в клипах недотяг IK и провал стопы под пол
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.5, -0.45, 0.4, 0.38, True),
    "FR": (-0.5, -0.45, 0.4, 0.38, True),
    "BL": (0.4, 0.9, 0.4, 0.38, False),
    "BR": (-0.4, 0.9, 0.4, 0.38, False),
}
HIP_Z = ZB + 0.1
SPLAY = 8.0
FOOT_YAW = 6.0
FOOT_SOLE = [(0.13, -0.14), (-0.22, -0.14), (-0.27, -0.13)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.25, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), head (° кивка, + вниз), turn (° поворота головы, + к левому боку / камере сбоку),
# jaw (° вниз), look, lid (° раскрытия крышки), tail (° от «назад» вверх), wag (° вбок), ears (° наружу), notes;
# legs — ("ik", y лодыжки, φ [, z, отведение]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "head": 0.0, "turn": 0.0, "jaw": 10.0, "look": (0.0, -0.2), "lid": 0.0,
        "tail": 78.0, "wag": 0.0, "ears": 6.0, "notes": False,
        "legs": {"FL": ("ik", -0.47, 0.0), "FR": ("ik", -0.47, 0.0), "BL": ("ik", 0.92, 0.0),
                 "BR": ("ik", 0.92, 0.0)},
    },
    "run_a": {
        "lift": -0.05, "pitch": 4.0, "head": 5.0, "turn": 0.0, "jaw": 14.0, "look": (0.0, -0.1), "lid": 0.0,
        "tail": 40.0, "wag": 0.0, "ears": 34.0, "notes": False,
        "legs": {"FR": ("ik", -0.72, 14.0), "BL": ("ik", 0.74, 6.0), "FL": ("ik", -0.24, -28.0),
                 "BR": ("ik", 1.14, -30.0)},
    },
    "run_b": {
        "lift": 0.02, "pitch": -2.0, "head": -3.0, "turn": 0.0, "jaw": 8.0, "look": (0.0, -0.1), "lid": 8.0,
        "tail": 88.0, "wag": 0.0, "ears": 14.0, "notes": False,
        "legs": {"FR": ("ik", -0.47, 0.0), "BL": ("ik", 0.92, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «Концертный выход»: крышка парусом на 55°, хвост-подпорка её подпирает, голова к камере, пасть-клавиатура
    # раскрыта, уши-крышки взлетают; ноты — эффект
    "gag": {
        "lift": 0.0, "pitch": -2.0, "head": -10.0, "turn": 24.0, "jaw": 26.0, "look": (0.0, 0.0), "lid": 55.0,
        "tail": 111.0, "wag": 0.0, "ears": 60.0, "notes": True,
        "legs": {"FL": ("ik", -0.47, 0.0), "FR": ("ik", -0.47, 0.0), "BL": ("ik", 0.92, 0.0),
                 "BR": ("ik", 0.92, 0.0)},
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


# ── Кинематика ноги (как у Утюга-носорога) ────────────────────────────────────────────────────────────────────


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


def _head_m(p):
    """Голова в корпусе: поворот turn вокруг вертикали и кивок head вокруг оси x через HEAD_PIV."""
    return Matrix.Translation((0.0, 0.0, -HEAD_DROP)) @ C.tilt(HEAD_PIV, "Z", p["turn"]) @ C.tilt(HEAD_PIV, "X",
                                                                                             p["head"])


def body_point(local, pose="idle"):
    mb, _, g = _rig(POSES[pose])
    return tuple(g @ mb @ Vector(local))


def head_pivot(pose="idle"):
    return body_point(HEAD_PIV, pose)


def jaw_hinge(pose="idle"):
    p = POSES[pose]
    mb, _, g = _rig(p)
    return tuple(g @ mb @ _head_m(p) @ JAW_HINGE)


def lid_hinge(pose="idle"):
    return body_point(LID_HINGE, pose)


def tail_pivot(pose="idle"):
    return body_point(TAIL_PIVOT, pose)


def ear_pivot(s, pose="idle"):
    p = POSES[pose]
    mb, _, g = _rig(p)
    return tuple(g @ mb @ _head_m(p) @ Vector((s * EAR_PIV[0], EAR_PIV[1], EAR_PIV[2])))


# ── Ноги рояля ────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    """Бедро — точёная «груша» ножки рояля, колено — бронзовое кольцо."""
    m = 0.18 if hind else 0.17
    a.prism("wood", S.octagon(-m, m, -m, m, 0.06), -0.24, 0.06)
    a.prism("wood", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.04), -length + 0.04, -0.22)
    C.disc(a, "brass", -length, 0.0, 0.14, -0.14, 0.14, n=8, axis="x")  # колено — бронзовое кольцо


def _lower(a, length):
    """Голень — точёная ножка с утолщением-бусиной внизу."""
    a.prism("wood", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.035), -length + 0.06, 0.03)
    a.prism("woodD", S.octagon(-0.125, 0.125, -0.125, 0.125, 0.04), -length + 0.04, -length + 0.12)


def _foot(a):
    """Лапа — бронзовая колёсная чашка с тремя клавишами-ноготками спереди; подошва плоская."""
    C.disc(a, "woodD", 0.0, 0.0, 0.1, -0.11, 0.11, n=8, axis="x")  # лодыжка
    a.prism("woodD", S.octagon(-0.12, 0.12, -0.15, 0.09, 0.04), -0.07, 0.02)
    a.prism("brass", S.octagon(-0.16, 0.16, -0.22, 0.13, 0.06), -0.14, -0.05)
    for k in (-1, 0, 1):
        a.box("ivory", k * 0.1 - 0.04, k * 0.1 + 0.04, -0.27, -0.2, -0.14, -0.08, bevel=0)


# ── Корпус-рояль ──────────────────────────────────────────────────────────────────────────────────────────────


def _rim(a, key, pts, z0, z1, w):
    """Обвязка корпуса: бруски вдоль сторон многоугольника pts."""
    for i, p0 in enumerate(pts):
        p1 = pts[(i + 1) % len(pts)]
        zc = (z0 + z1) / 2
        C.bar(a, key, (p0[0], p0[1], zc), (p1[0], p1[1], zc), w, z1 - z0, bevel=0)


def _body(a):
    # корпус сплошной до рамы, цоколь ярусом, тёмный пояс по боку
    a.prism("wood", PLAN, ZB + 0.06, TOP - 0.06)
    a.prism("woodD", S._inset(PLAN, -0.035), ZB, ZB + 0.12)  # цоколь
    a.prism("woodD", S._inset(PLAN, -0.012), TOP - 0.2, TOP - 0.17, bevel=0)  # тёмная полоса-пояс
    # обвязка (стенки над рамой) — брусками по контуру; спереди за головой — накрытие клавиатуры
    _rim(a, "wood", _clip(S._inset(PLAN, 0.025), LID_Y0 - 0.06, 2.0), TOP - 0.1, TOP, 0.07)
    a.box("woodD", -0.66, 0.66, -0.88, LID_Y0 - 0.02, TOP - 0.1, TOP + 0.06)
    # внутри: бронзовая рама, распорки, струны, демпферы (видны, когда крышка открыта)
    inner = _clip(S._inset(PLAN, 0.09), LID_Y0, 2.0)
    a.prism("brass", inner, TOP - 0.09, TOP - 0.05, bevel=0)
    C.bar(a, "brassD", (-0.5, -0.3, TOP - 0.04), (0.3, 0.95, TOP - 0.04), 0.07, 0.03, bevel=0)
    C.bar(a, "brassD", (0.4, -0.3, TOP - 0.04), (-0.35, 1.1, TOP - 0.04), 0.07, 0.03, bevel=0)
    for x, y1 in ((-0.46, 1.12), (-0.28, 1.17), (-0.1, 1.12), (0.08, 1.02), (0.26, 0.86), (0.44, 0.6)):
        C.bar(a, "string", (x, -0.34, TOP - 0.02), (x, y1, TOP - 0.02), 0.025, 0.02, bevel=0)
    a.box("felt", -0.55, 0.55, -0.46, -0.36, TOP - 0.05, TOP - 0.012, bevel=0)  # демпферы
    # петли крышки на левом боку
    for y in (-0.2, 0.75):
        a.box("brass", -0.69, -0.62, y - 0.07, y + 0.07, TOP - 0.06, TOP + 0.04, bevel=0)
    # лира с педалями под грудью
    for s in (1, -1):
        x0, x1 = sorted((s * 0.05, s * 0.11))
        a.box("woodD", x0, x1, -0.6, -0.52, ZB - 0.36, ZB + 0.02, bevel=0)
    a.box("woodD", -0.2, 0.2, -0.64, -0.48, ZB - 0.42, ZB - 0.34, bevel=0)
    for x in (-0.11, 0.0, 0.11):
        a.box("brass", x - 0.035, x + 0.035, -0.8, -0.62, ZB - 0.41, ZB - 0.37, bevel=0)
    # гнездо хвоста-подпорки сзади
    c = TAIL_PIVOT
    a.box("brass", c.x - 0.08, c.x + 0.08, c.y - 0.08, c.y + 0.04, c.z - 0.08, c.z + 0.08, bevel=0)


def _lid(a):
    """Крышка рояля: доска по контуру корпуса за головой, светлая изнанка (видна в гэге), бронзовая ручка-кант."""
    a.prism("wood", _clip(S._inset(PLAN, -0.025), LID_Y0, 2.0), TOP, TOP + 0.06)
    a.prism("woodL", _clip(S._inset(PLAN, 0.075), LID_Y0 + 0.04, 2.0), TOP - 0.008, TOP + 0.002, bevel=0)
    a.box("brass", 0.6, 0.68, -0.1, 0.1, TOP + 0.01, TOP + 0.05, bevel=0)  # ручка у свободного края


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    # череп ярусом и лоб; морда — длинный ящик клавиатуры (золотая крышка); нос — эбеновая кнопка
    a.prism("wood", S.octagon(-0.44, 0.44, HZ, ZB + 1.9, 0.14), -1.3, -0.78, axis="y")
    a.prism("wood", S.octagon(-0.36, 0.36, HZ + 0.06, ZB + 1.96, 0.12), -1.0, -0.7, axis="y")  # затылок ярусом
    # v3 (D91): морда — золотая крышка клавиатуры, главная деталь Epic (видна спереди и сбоку)
    a.prism("gold", S.octagon(-0.36, 0.36, ZB + 1.2, ZB + 1.44, 0.08), -1.9, -1.26, axis="y")  # морда
    a.prism("gold", S.octagon(-0.22, 0.22, ZB + 1.4, ZB + 1.47, 0.05), -1.64, -1.26, axis="y")  # переносица
    a.box("gold", -0.37, 0.37, -1.88, -1.26, ZB + 1.2, ZB + 1.24, bevel=0)  # кант крышки над клавишами
    a.box("woodD", -0.3, 0.3, -1.86, -1.28, ZB + 1.18, ZB + 1.205, bevel=0)  # губа (v2: не красная — читалась дёснами)
    a.prism("ebony", S.octagon(-0.12, 0.12, ZB + 1.3, ZB + 1.44, 0.04), -1.97, -1.88, axis="y")  # нос
    for s in (1, -1):
        C.disc(a, "wood", s * EYE_X, EYE_Z, EYE_R + 0.035, EYE_Y - 0.01, EYE_Y + 0.2, axis="y")  # гнездо глаза
        C.round_eye(a, (s * EYE_X, EYE_Y - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        # бровь дугой (эбен): внутренний конец чуть выше — довольный артист
        C.bar(a, "brow", (s * 0.36, EYE_Y - 0.02, EYE_Z + 0.21), (s * 0.08, EYE_Y - 0.02, EYE_Z + 0.25), 0.08, 0.06,
              bevel=0)
        x0, x1 = sorted((s * 0.3, s * 0.42))
        a.box("cheek", x0, x1, EYE_Y - 0.015, EYE_Y + 0.02, ZB + 1.49, ZB + 1.54, bevel=0)


def _jaw(a):
    """Нижняя челюсть — клавиатура: деревянная колодка выступает полкой впереди носа, сверху 8 белых клавиш и 5 чёрных
    (клавиши-зубы); v2: клавиш больше и они уже — читаются клавиатурой, а не крупными передними зубами."""
    a.prism("wood", S.octagon(-0.35, 0.35, ZB + 0.96, JAW_TOP, 0.06), -2.0, -1.2, axis="y")
    a.prism("woodD", S.octagon(-0.26, 0.26, ZB + 0.9, ZB + 1.0, 0.05), -1.86, -1.3, axis="y")  # подбородок
    a.box("brass", -0.36, 0.36, -2.02, -1.99, ZB + 1.01, ZB + 1.06, bevel=0)  # бронзовая планка под клавишами
    a.box("mouth", -0.31, 0.31, -1.56, -1.22, JAW_TOP - 0.01, JAW_TOP + 0.01, bevel=0)  # глубина пасти
    for i in range(8):
        x0 = -0.32 + 0.08 * i
        a.box("ivory", x0 + 0.004, x0 + 0.076, -2.03, -1.56, JAW_TOP - 0.005, JAW_TOP + 0.05, bevel=0)
    for i in (1, 2, 4, 5, 6):
        x = -0.32 + 0.08 * i
        a.box("ebony", x - 0.022, x + 0.022, -1.86, -1.56, JAW_TOP + 0.045, JAW_TOP + 0.11, bevel=0)


def _ear(a, s):
    """Ухо — длинная висячая дощечка-крышка: бронзовая петелька сверху, тёмная филёнка снаружи, бронзовый кант внизу."""
    x, y, z = s * EAR_PIV[0], EAR_PIV[1], EAR_PIV[2]
    xa, xb = sorted((x + s * 0.005, x + s * 0.065))
    a.prism("wood", S.octagon(z - 0.84, z + 0.04, y - 0.19, y + 0.17, 0.1), xa, xb, axis="x")
    xc, xd = sorted((x + s * 0.06, x + s * 0.075))
    a.prism("woodD", S.octagon(z - 0.7, z - 0.08, y - 0.12, y + 0.1, 0.06), xc, xd, axis="x", bevel=0)
    a.box("brass", min(xa, xb) - 0.005, max(xa, xb) + 0.005, y - 0.14, y + 0.12, z - 0.86, z - 0.8, bevel=0)
    C.disc(a, "brass", x + s * 0.035, z + 0.02, 0.05, y - 0.12, y + 0.1, n=8, axis="y")  # петелька


def _tail(a):
    """Хвост — подпорка крышки: деревянная палочка назад от гнезда, бронзовый наконечник, эбеновая пятка."""
    c = TAIL_PIVOT
    C.bar(a, "woodD", (c.x, c.y - 0.04, c.z), (c.x, c.y + TAIL_L - 0.14, c.z), 0.075, 0.075, bevel=0)
    C.bar(a, "brass", (c.x, c.y + TAIL_L - 0.16, c.z), (c.x, c.y + TAIL_L - 0.04, c.z), 0.1, 0.1, bevel=0)
    C.bar(a, "ebony", (c.x, c.y + TAIL_L - 0.05, c.z), (c.x, c.y + TAIL_L, c.z), 0.09, 0.09, bevel=0)


def _notes(a):
    """Гэг-эффект: две ноты над раскрытым роялем (в игре — частицы); головка, штиль, флажок — без надписей."""
    for (x, y, z), r in (((0.95, 0.1, TOP + 1.15), 0.11), ((1.2, 0.65, TOP + 1.5), 0.09)):
        C.blob(a, "note", (x, y, z), r * 1.25, r, r * 0.8, n=3)
        C.bar(a, "note", (x + r * 1.05, y, z), (x + r * 1.05, y, z + 0.42), 0.04, 0.04, bevel=0)
        C.bar(a, "note", (x + r * 1.05, y, z + 0.42), (x + r * 1.05 + 0.14, y, z + 0.28), 0.04, 0.06, bevel=0)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки модуля («local», в осях Art.transform детали: сдвиг головы HEAD_DROP уже в матрице); уши — «in».
# Крышка Lid — роль stand: в клипах неподвижна (своей петли вдоль y в clips_rig нет, роль jaw «жевала» бы вместе с
# пастью — POLISH.md); раскрывает её жест такта (CaptureVfx.Gag, ось hinge). Клавиши — геометрия (keep_geometry Jaw):
# плоские клавиши тоньше DECAL_T иначе ушли бы в карту, а спереди должны читаться рядом. Notes — эффект, не в модели.
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед носом — едет с головой
    "keep_geometry": ("Jaw",),
    "hinge": {"Lid": (0.0, -1.0, 0.0)},  # ось петель крышки: вдоль корпуса, свободный край (+x) поднимается
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.HEAD_PIV), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # нижняя челюсть-клавиатура
        "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: m.EAR_PIV)), None),
        "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_PIV[0], *m.EAR_PIV[1:]))), None),
        "Lid": ("Body", "stand", ("local", lambda m: m.LID_HINGE), None),  # крышка рояля (жест)
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_PIVOT), "tail"),  # хвост-подпорка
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

    mh = g @ mb @ _head_m(p)
    add("Body", g @ mb, _body)
    add("Lid", g @ mb @ C.tilt(LID_HINGE, "Y", -p["lid"]), _lid)
    add("Head", mh, _head, p)
    add("Jaw", mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_PIV[0], EAR_PIV[1], EAR_PIV[2]))
        add("Ear" + side, mh @ C.tilt(piv, "Y", -s * p["ears"]), _ear, s)
    add("Tail", g @ mb @ C.tilt(TAIL_PIVOT, "Z", p["wag"]) @ C.tilt(TAIL_PIVOT, "X", p["tail"]), _tail)
    model_parts = len(arts) + 12
    if p["notes"]:
        add("Notes", g @ mb, _notes)  # гэг-эффект, не часть модели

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
    eye = tuple(g @ mb @ _head_m(POSES["idle"]) @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Notes"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}
