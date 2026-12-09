"""Концепт D99, зона 1 «Свалка», образец Rare: «Ломовик» (D99Lomovik) — голем из сплавленного металлолома.

Что делает: строит в текущей сцене Blender черновую модель монстра в стиле D39 в одной из поз (idle, run_a, run_b,
pov и gag) и отдаёт суставы ног и точку EyeCam. Идея (D99, список v2 Свалка №15): тяжёлый четвероногий голем —
бочкообразное тело из стальных листов с ржавыми обручами и заплатами на болтах, мох на спине, по хребту ржавые
пластины-шипы, низкая тяжёлая голова с бровью-плитой, рогами из гнутой арматуры и нижней челюстью вперёд
(бульдожий прикус, два квадратных зуба). Не человекоподобный: ходит на четырёх ногах-колоннах — толстое плечо и
бедро, ступенчатое сужение, ржавая муфта у колена, лапа с четырьмя пальцами-клёпками (D98).
Гэг: из спины выпала гайка — Ломовик смотрит на неё, подняв переднюю лапу (подобрать и вкрутить назад).
Части — Body, Head + ноги 4 × 3 = 14 (+ Nut только в позе gag). Head ← Body (NECK).
Не финальная модель. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender, scripts/blender/pilot/d99_kit.py, d39_limbs.py и concepts510/ck.py.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import d39_limbs as L  # noqa: E402
import d99_kit as D  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = D.C
S = D.S

ID = "D99Lomovik"
NAME_RU = "Ломовик"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея (D99): монстр Свалки — голем, которого сплавило из металлолома; Rare — крупнее, броня, рога, шипы.",
    "Силуэт: сбоку — низкая тяжёлая бочка на четырёх ногах-колоннах, голова ниже хребта, по хребту три пластины; "
    "спереди — широкая морда с прикусом и рогами-арматурой; сзади — торец бочки с болтом и мох.",
    "Цвета: сталь (корпус, кольца D39), ржавчина (обручи, заплаты, рога, пластины), тёмный (швы, рот), мох.",
    "Морда: добродушный увалень — брови домиком, круглые глаза, нижняя челюсть вперёд, два квадратных зуба.",
    "Ноги (D98): колонны тяжёлого зверя — плечо и бедро толще у тела, ступени сужения, ржавая муфта у колена, "
    "лапа с четырьмя пальцами и светлыми клёпками-когтями; передний локоть назад, заднее колено вперёд.",
    "Гэг (поза gag): гайка выпала из спины — смотрит на неё, подняв переднюю лапу.",
    "Сходство: четвероногий, не человекоподобный — не Golurk; голем без каменных глыб — не Golem.",
]
PALETTE = {
    "steel": "7D8794",
    "rust": "9C4F2A",
    "dark": "3A3F47",
    "moss": "6FA83A",
    "bolt": "D3D9E2",
    "white": "FFFDF4",
    "glint": "FFFFFF",
    "mouthD": "2A1A1E",
}
RINGS = {"steel"}

K = 1.12
BZ, BR = 1.75, 1.0  # ось бочки (z) и радиус
BY0, BY1 = -0.95, 1.0  # перёд и зад бочки
HC = Vector((0.0, -1.3, 1.95))  # центр головы
HR, HN = (0.64, 0.56, 0.52), 5
NECK = Vector((0.0, -0.85, 1.85))
EYE_X, EYE_Z, EYE_R = 0.27, 2.08, 0.15
EYE_CAM = (0.0, -2.1, 1.9)
POV_PITCH = 8.0
POV_LENS = 16.0

LEGS = {
    "FL": (0.82, -0.6, 1.3, 0.6, 0.55, True),
    "FR": (-0.82, -0.6, 1.3, 0.6, 0.55, True),
    "BL": (0.85, 0.65, 1.32, 0.62, 0.56, False),
    "BR": (-0.85, 0.65, 1.32, 0.62, 0.56, False),
}
YAW = 8.0
ANK = 0.2
SOLE = [(-0.5, -0.18), (0.15, -0.18)]
SOLES = {n: SOLE for n in LEGS}

_STAND = {"FL": (-0.08, ANK, 0.0), "FR": (-0.1, ANK, 0.0), "BL": (0.1, ANK, 0.0), "BR": (0.08, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-10.0, 6.0, 7.0), "look": (0.15, -0.1), "legs": _STAND},
    "run_a": {"lift": -0.05, "pitch": 3.0, "head": (0.0, 10.0, 0.0), "look": (0.0, -0.1),
              "legs": {"FR": (-0.4, ANK, 12.0), "BL": (-0.3, ANK, 8.0), "FL": (0.32, ANK + 0.06, -28.0),
                       "BR": (0.4, ANK + 0.07, -30.0)}},
    "run_b": {"lift": 0.07, "pitch": -2.0, "head": (0.0, 0.0, 0.0), "look": (0.0, -0.1),
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.06, ANK, 0.0), "FL": (-0.2, 0.62, 22.0),
                       "BR": (0.2, 0.58, -22.0)}},
    # гайка выпала: голова вниз-влево к гайке, левая передняя лапа поднята над ней
    "gag": {"lift": -0.04, "pitch": 4.0, "head": (24.0, 26.0, 10.0), "look": (0.5, -0.8), "nut": True,
            "legs": {"FL": (-0.3, 0.72, 18.0), "FR": (-0.08, ANK, 0.0), "BL": (0.1, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]
part = D.part_factory(ID, PALETTE, RINGS)


def _oct(r):
    """Сечение бочки (x, z): десятиугольник — круглее восьмигранника, не «ящик»."""
    return C.ngon(0.0, BZ, r, n=10)


def _bolt(a, x, y, z, normal, r=0.05):
    """Болт-клёпка на поверхности: шестигранник, ось — normal ("x", "y" или "z")."""
    if normal == "x":
        C.disc(a, "bolt", z, y, r, x - 0.02, x + 0.035 * (1 if x > 0 else -1) + 0.02, n=6, axis="x", bevel=0)
    elif normal == "y":
        C.disc(a, "bolt", x, z, r, y - 0.035, y + 0.02, n=6, axis="y", bevel=0)
    else:
        C.disc(a, "bolt", x, y, r, z - 0.02, z + 0.035, n=6, bevel=0)


# ── Тело-бочка ────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # бочка ступенями: середина толще, к торцам тоньше
    a.prism("steel", _oct(BR * 0.9), BY0, BY0 + 0.32, axis="y")
    a.prism("steel", _oct(BR), BY0 + 0.3, BY1 - 0.3, axis="y")
    a.prism("steel", _oct(BR * 0.9), BY1 - 0.32, BY1, axis="y")
    # ржавые обручи
    for y in (BY0 + 0.3, BY1 - 0.3):
        a.prism("rust", _oct(BR + 0.04), y - 0.05, y + 0.05, axis="y")
    # заплаты на болтах по бокам
    for s in (1, -1):
        x = s * (BR * 0.92)
        for y0, y1, z0, z1 in ((-0.55, -0.1, 1.45, 1.95), (0.3, 0.75, 1.3, 1.7)):
            a.box("rust", *sorted((x - s * 0.05, x + s * 0.09)), y0, y1, z0, z1, bevel=0.02)
            for yy in (y0 + 0.08, y1 - 0.08):
                _bolt(a, x + s * 0.09, yy, z1 - 0.08, "x")
    # хребет: три ржавые пластины-шипа
    top = BZ + BR
    for y, h in ((-0.5, 0.3), (0.05, 0.38), (0.6, 0.28)):
        a.frustum("rust", (-0.06, 0.06, y - 0.2, y + 0.2), (-0.035, 0.035, y + 0.02, y + 0.14), top - 0.08, top + h,
                  bevel=0)
    # мох пятнами по спине
    C.blob(a, "moss", (0.35, 0.35, top - 0.02), 0.36, 0.42, 0.1, n=2)
    C.blob(a, "moss", (-0.4, -0.25, top - 0.06), 0.3, 0.34, 0.1, n=2)
    # торец сзади: тёмная крышка с болтом
    a.prism("dark", _oct(BR * 0.62), BY1 - 0.02, BY1 + 0.05, axis="y", bevel=0.02)
    _bolt(a, 0.0, BY1 + 0.08, BZ, "y", r=0.1)


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, look):
    C.blob(a, "steel", tuple(HC), *HR, n=HN, cut=0.42)
    yf = D.blob_front(HC, HR, HN, HC.z)
    # нижняя челюсть вперёд (прикус), тёмный рот, два квадратных зуба
    a.box("steel", -0.5, 0.5, yf - 0.16, yf + 0.35, HC.z - 0.5, HC.z - 0.24, bevel=0.03)
    a.box("mouthD", -0.4, 0.4, yf - 0.06, yf + 0.2, HC.z - 0.27, HC.z - 0.1, bevel=0)
    for x in (-0.22, 0.22):
        a.box("bolt", x - 0.07, x + 0.07, yf - 0.13, yf - 0.03, HC.z - 0.26, HC.z - 0.13, bevel=0.01)
    # бровь-плита: ржавая, внутренние концы выше — добродушный увалень
    ye = D.blob_front(HC, HR, HN, EYE_Z)
    for s in (1, -1):
        C.round_eye(a, (s * EYE_X, ye - 0.02, EYE_Z), EYE_R, look=look, pupil=0.55, depth=0.05)
        C.bar(a, "rust", (s * 0.47, ye - 0.04, EYE_Z + 0.17), (s * 0.08, ye - 0.04, EYE_Z + 0.25), 0.1, 0.09,
              bevel=0)
    # рога из гнутой арматуры: три звена вверх и назад
    for s in (1, -1):
        pts = [(s * 0.38, HC.y + 0.05, HC.z + 0.38), (s * 0.62, HC.y + 0.12, HC.z + 0.66),
               (s * 0.64, HC.y + 0.36, HC.z + 0.9), (s * 0.55, HC.y + 0.6, HC.z + 0.98)]
        for p0, p1 in zip(pts, pts[1:]):
            C.bar(a, "rust", p0, p1, 0.12, bevel=0)
    # болты на щеках
    for s in (1, -1):
        _bolt(a, s * 0.62, HC.y + 0.05, HC.z - 0.05, "x", r=0.06)


# ── Ноги-колонны (D98) ────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    L.limb(a, "steel", length, 0.42, 0.31, tiers=3, front=0.08 if front else 0.0, back=0.0 if front else 0.1,
           sx=0.92)


def _lower(a, length):
    L.limb(a, "steel", length, 0.32, 0.3, tiers=2, cap=0.7, tail=0.0, sx=0.95)
    a.prism("rust", S.octagon(-0.36, 0.36, -0.36, 0.36, 0.14), -0.16, 0.04)  # ржавая муфта у колена


def _paw(a):
    L.paw(a, "steel", 0.62, 0.5, 0.18, toes=4, spread=4.0, toe_key="dark", claw_key="bolt", claw=0.06, heel=0.04)


def _nut(a):
    """Выпавшая гайка: шестигранник с дыркой (дырка — тёмная вставка), лежит на боку."""
    C.disc(a, "bolt", 0.0, 0.0, 0.2, -0.08, 0.08, n=6, axis="x", bevel=0.01)
    C.disc(a, "dark", 0.0, 0.0, 0.08, -0.1, 0.1, n=6, axis="x", bevel=0)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt((0.0, 0.0, BZ), "X", p["pitch"])
    chains = D.legs(LEGS, p["legs"], mb, YAW)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -D.ground(chains, SOLES)))
    yaw, nod, roll = p["head"]
    mh = mb @ C.tilt(NECK, "Z", yaw) @ C.tilt(NECK, "X", nod) @ C.tilt(NECK, "Y", roll)
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -1.7, 1.95)))


FACE_AT = _face_at()


def build(pose="idle"):
    """Строит Ломовика в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return D.lean(_build, pose)


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    col = D.collection()
    mb, chains, g, mh = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Head", g @ mh, _head, p["look"])
    joints = []
    for name, (hip, knee, ankle, foot) in chains.items():
        _, _, _, l1, l2, front = LEGS[name]
        top, low, end = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ D.seg(hip, knee), _upper, l1, front)
        add(low + name, g @ D.seg(knee, ankle), _lower, l2)
        add(end + name, g @ foot, _paw)
        toe = foot @ Vector((0.0, -0.5, -0.1))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
    if p.get("nut"):
        add("Nut", g @ Matrix.Translation((0.6, -1.8, 0.08)) @ D.rz(30.0) @ D.ry(90.0), _nut)  # лежит плашмя
    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: Vector((0.0, 0.0, m.BZ))), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
    },
}
