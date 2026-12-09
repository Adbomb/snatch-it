"""Концепт D99, зона 1 «Свалка», образец Legendary: «Царь-магнит» (D99TsarMagnit) — лев-чудище с магнитной гривой.

Что делает: строит в текущей сцене Blender черновую модель монстра в стиле D39 в одной из поз (idle, run_a, run_b,
pov и gag) и отдаёт суставы ног и точку EyeCam. Идея (D99, список v2 Свалка №30): огромный лев-чудище цвета
синеватой стали — грива из железных опилок (три кольца тёмных игл с серебряными кончиками, как силовые линии
магнита), над головой парит корона из золотых гаек, хвост с кисточкой из опилок. Морда
благородная и добрая: янтарные глаза, тяжёлые брови, светлая морда-выступ, открытая пасть с языком (без клыков).
Ноги (D98): львиные — мощное плечо и бедро толще у тела и выпирают, ступенчатое сужение, круглые лапы с четырьмя
пальцами и светлыми когтями; передний локоть назад, заднее колено вперёд.
Гэг «магнитная буря»: тряхнул гривой — иглы встают дыбом во все стороны, корона из гаек поднимается и расходится.
Части — Body, Tail, Head, Mane, Crown + ноги 4 × 3 = 17. Tail ← Body, Head ← Body (NECK), Mane и Crown ← Head.
Не финальная модель. Договор модуля — scripts/blender/pilot/run.py. Legendary — рост до 7 (D99).
Зависит от Blender, scripts/blender/pilot/d99_kit.py, d39_limbs.py и concepts510/ck.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import d39_limbs as L  # noqa: E402
import d99_kit as D  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = D.C
S = D.S

ID = "D99TsarMagnit"
NAME_RU = "Царь-магнит"
RARITY = "Legendary"
ZONE = 1
NOTES = [
    "Идея (D99): Legendary Свалки — огромный лев-чудище, которого намагнитило в сердце свалки: грива из "
    "железных опилок, корона из парящих гаек. Уровень наших боссов, рост около 6,5.",
    "Силуэт: сбоку — мощная грудь и плечи, узкая талия, высокий круп, хвост вверх с кисточкой; спереди — "
    "огромная игольчатая грива кругом, над ней кольцо гаек; сзади — круп и хвост с кисточкой.",
    "Цвета: синеватая сталь (тело, кольца D39), светлая сталь (морда, брюхо), тёмные опилки с серебряными кончиками "
    "(грива), золото (гайки-корона).",
    "Морда: благородная и добрая — янтарные глаза, тяжёлые брови, светлая морда, открытая пасть с языком, "
    "клыков нет, голова чуть набок.",
    "Ноги (D98): львиные — плечо и бедро толще у тела и выпирают, ступени сужения, круглые лапы с четырьмя "
    "пальцами и светлыми когтями; передний локоть назад, заднее колено вперёд.",
    "Гэг (поза gag): «магнитная буря» — грива встаёт дыбом, корона поднимается и расходится шире. Весь мелкий "
    "лом вокруг тянется к нему — эффект игры.",
    "Сходство: металлическая игольчатая грива и корона из гаек — не Luxray и не Pyroar; не Король Лев.",
]
PALETTE = {
    "steel": "4E5A72",
    "steelL": "9AA5B8",
    "filings": "2B303B",
    "tip": "C3CCD8",
    "gold": "E8B540",
    "dark": "1A1C24",
    "white": "FFFDF4",
    "glint": "FFFFFF",
    "iris": "FFB52E",
    "mouth": "3A0F22",
    "tongue": "FF8FA8",
    "claw": "F2EEE6",
}
RINGS = {"steel"}

K = 1.55
CHEST = ((0.0, -0.45, 2.0), (1.0, 0.9, 0.95))
WAIST = ((0.0, 0.3, 2.08), (0.72, 0.6, 0.7))
HIPS = ((0.0, 0.9, 2.12), (0.85, 0.58, 0.82))
BODY_C = Vector((0.0, 0.2, 2.05))
NECK = Vector((0.0, -0.95, 2.5))
HC = Vector((0.0, -1.5, 2.7))
HR, HN = (0.7, 0.62, 0.66), 6
MUZ = (Vector((0.0, -2.08, 2.48)), (0.4, 0.3, 0.28))
EYE_X, EYE_Z, EYE_R = 0.29, 2.86, 0.16
EYE_CAM = (0.0, -2.5, 2.6)
POV_PITCH = 10.0
POV_LENS = 16.0
TAIL_ROOT = Vector((0.0, 1.35, 2.45))

LEGS = {
    "FL": (0.66, -0.55, 1.65, 0.75, 0.68, True),
    "FR": (-0.66, -0.55, 1.65, 0.75, 0.68, True),
    "BL": (0.68, 0.95, 1.75, 0.8, 0.72, False),
    "BR": (-0.68, 0.95, 1.75, 0.8, 0.72, False),
}
YAW = 6.0
ANK = 0.26
SOLE = [(-0.6, -0.24), (0.18, -0.24)]
SOLES = {n: SOLE for n in LEGS}

_STAND = {"FL": (-0.12, ANK, 0.0), "FR": (-0.04, ANK, 0.0), "BL": (0.12, ANK, 0.0), "BR": (0.04, ANK, 0.0)}
# mane — длина игл гривы (1 — спокойно), spread — подъём и раздвиг короны, tail — взмах хвоста °
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-8.0, 4.0, 6.0), "look": (0.15, -0.05), "mouth": "open",
             "mane": 1.0, "crown": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.08, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.1), "mouth": "open",
              "mane": 1.0, "crown": 0.0, "tail": -15.0,
              "legs": {"FR": (-0.7, ANK, 12.0), "BL": (-0.5, ANK, 8.0), "FL": (0.55, ANK + 0.1, -30.0),
                       "BR": (0.7, ANK + 0.12, -34.0)}},
    "run_b": {"lift": 0.12, "pitch": -2.0, "head": (0.0, 0.0, 0.0), "look": (0.0, -0.1), "mouth": "open",
              "mane": 1.0, "crown": 0.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.06, ANK, 0.0), "FL": (-0.3, 0.95, 25.0),
                       "BR": (0.3, 0.9, -25.0)}},
    "gag": {"lift": 0.0, "pitch": -4.0, "head": (0.0, -12.0, -10.0), "look": (0.0, 0.4), "mouth": "o",
            "mane": 1.25, "crown": 1.0, "tail": 25.0,
            "legs": {"FL": (-0.2, ANK, 0.0), "FR": (-0.1, ANK, 0.0), "BL": (0.16, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]
part = D.part_factory(ID, PALETTE, RINGS)


def _aim(origin, direction):
    """Матрица: начало в origin, локальная +z смотрит по direction."""
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(direction).normalized())
    return Matrix.Translation(origin) @ q.to_matrix().to_4x4()


def _spike(a, origin, direction, length, base, key="filings", tip_key="tip"):
    """Игла гривы: тёмная усечённая пирамида и серебряный кончик."""
    m = _aim(origin, direction)
    b, t = base / 2, base * 0.18
    a.frustum(key, (-b, b, -b, b), (-t * 1.4, t * 1.4, -t * 1.4, t * 1.4), 0.0, length * 0.78, bevel=0, matrix=m)
    a.frustum(tip_key, (-t * 1.5, t * 1.5, -t * 1.5, t * 1.5), (0.0, 0.0, 0.0, 0.0), length * 0.74, length,
              bevel=0, matrix=m)


# ── Тело ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    for c, r in (CHEST, WAIST, HIPS):
        C.blob(a, "steel", c, *r, n=6, cut=0.45)
    # светлое брюхо и грудь снизу
    C.blob(a, "steelL", (0.0, -0.5, 1.34), 0.66, 0.62, 0.32, n=3, cut=0.45)
    C.blob(a, "steelL", (0.0, 0.3, 1.5), 0.48, 0.52, 0.2, n=2, cut=0.45)


def _tail(a, swing):
    """Хвост: ступенчатые звенья вверх-назад, кисточка из опилок на конце."""
    pts = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.22, 0.35)), Vector((0.0, 0.3, 0.8)), Vector((0.0, 0.24, 1.2))]
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        C.bar(a, "steel", p0, p1, 0.3 - i * 0.05, bevel=0)
    end = pts[-1]
    for k in range(7):
        ang = 2 * math.pi * k / 7
        d = Vector((math.cos(ang) * 0.7, 0.25, 0.9 + math.sin(ang) * 0.5))
        _spike(a, end, d, 0.42, 0.16)
    _spike(a, end, (0.0, 0.2, 1.0), 0.5, 0.18)


# ── Голова, грива, корона ─────────────────────────────────────────────────────────────────────────────────────


def _head(a, look, mouth):
    C.blob(a, "steel", tuple(HC), *HR, n=HN, cut=0.45)
    mc, mr = MUZ
    C.blob(a, "steelL", tuple(mc), *mr, n=4, cut=0.45)
    yf = mc.y - mr[1] * 0.92
    a.prism("dark", S.octagon(-0.15, 0.15, mc.z + 0.06, mc.z + 0.2, 0.05), yf - 0.08, yf + 0.06, axis="y")  # нос
    a.box("glint", -0.1, -0.04, yf - 0.09, yf - 0.075, mc.z + 0.15, mc.z + 0.18, bevel=0)
    if mouth == "o":
        C.disc(a, "mouth", 0.0, mc.z - 0.2, 0.1, yf - 0.02, yf + 0.06, n=8, axis="y", bevel=0)
    else:  # открытая пасть: тёмный рот, язык, нижняя челюсть светлая
        a.prism("mouth", S.octagon(-0.24, 0.24, mc.z - 0.36, mc.z - 0.1, 0.08), yf + 0.02, yf + 0.12, axis="y",
                bevel=0)
        a.prism("tongue", S.octagon(-0.14, 0.14, mc.z - 0.35, mc.z - 0.24, 0.04), yf + 0.0, yf + 0.1, axis="y",
                bevel=0)
        a.box("steelL", -0.22, 0.22, yf + 0.04, yf + 0.36, mc.z - 0.5, mc.z - 0.34, bevel=0.03)
    ye = D.blob_front(HC, HR, HN, EYE_Z)
    for s in (1, -1):
        C.round_eye(a, (s * EYE_X, ye - 0.02, EYE_Z), EYE_R, look=look, pupil=0.62, depth=0.05, iris="iris")
        C.bar(a, "filings", (s * 0.42, ye - 0.05, EYE_Z + 0.17), (s * 0.1, ye - 0.05, EYE_Z + 0.2), 0.09, 0.08,
              bevel=0)
    # ушки в гриве
    for s in (1, -1):
        C.disc(a, "steel", s * 0.48, HC.z + 0.56, 0.17, HC.y + 0.05, HC.y + 0.2, n=8, axis="y")
        C.disc(a, "steelL", s * 0.48, HC.z + 0.55, 0.09, HC.y + 0.02, HC.y + 0.05, n=8, axis="y", bevel=0)


def _mane(a, grow):
    """Грива из железных опилок: три кольца игл вокруг головы, как силовые линии; grow — длина (гэг: дыбом)."""
    rings = [  # (сдвиг кольца по y от центра головы, радиус, игл, длина, отклонение назад °)
        (0.2, 0.72, 12, 0.7, 22.0),
        (0.5, 0.8, 12, 0.95, 38.0),
        (0.85, 0.7, 12, 0.85, 60.0),
        (1.1, 0.6, 10, 0.7, 78.0),
    ]
    for i, (dy, r, n, ln, back) in enumerate(rings):
        back = back * (1.0 - 0.6 * (grow - 1.0) / 0.3) if grow > 1.0 else back
        for k in range(n):
            ang = 2 * math.pi * (k + 0.5 * (i % 2)) / n
            rad = Vector((math.cos(ang), 0.0, math.sin(ang)))
            origin = Vector((0.0, HC.y + dy, HC.z - 0.05)) + rad * r
            d = rad * math.cos(math.radians(back)) + Vector((0.0, math.sin(math.radians(back)), 0.0))
            sq = 0.75 if rad.z < -0.5 else 1.0  # снизу под подбородком иглы короче — морда видна
            _spike(a, origin, d, ln * grow * sq, 0.4)


def _crown(a, spread):
    """Корона: семь золотых гаек парят кольцом над головой; spread — подъём и раздвиг (гэг)."""
    r = 0.58 + 0.3 * spread
    z = HC.z + 1.18 + 0.12 * spread
    for k in range(7):
        ang = 2 * math.pi * k / 7
        c = Vector((math.cos(ang) * r, HC.y + 0.3 + math.sin(ang) * r * 0.7, z))
        m = Matrix.Translation(c) @ D.rz(math.degrees(ang) + 90.0) @ D.rx(90.0)  # гайка стоит ребром, смотрит наружу
        C.disc(a, "gold", 0.0, 0.0, 0.2, -0.07, 0.07, n=6, bevel=0.015, matrix=m)
        C.disc(a, "dark", 0.0, 0.0, 0.08, -0.09, 0.09, n=6, bevel=0, matrix=m)


# ── Ноги (D98: львиные) ───────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    L.limb(a, "steel", length, 0.54, 0.33, tiers=3, front=0.12 if front else 0.0, back=0.0 if front else 0.16,
           sx=0.88)


def _lower(a, length, front):
    L.limb(a, "steel", length, 0.33, 0.27, tiers=2, cap=0.7, tail=0.0, back=0.0 if front else 0.05, sx=0.92)


def _paw(a):
    L.paw(a, "steel", 0.7, 0.6, 0.24, toes=4, spread=5.0, claw_key="claw", claw=0.1, heel=0.04)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = D.legs(LEGS, p["legs"], mb, YAW)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -D.ground(chains, SOLES)))
    yaw, nod, roll = p["head"]
    mh = mb @ C.tilt(NECK, "Z", yaw) @ C.tilt(NECK, "X", nod) @ C.tilt(NECK, "Y", roll)
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -2.1, 2.7)))


FACE_AT = _face_at()


def build(pose="idle"):
    """Строит Царя-магнита в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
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
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ D.rx(p["tail"]), _tail, p["tail"])
    add("Head", g @ mh, _head, p["look"], p["mouth"])
    add("Mane", g @ mh, _mane, p["mane"])
    add("Crown", g @ mh, _crown, p["crown"])
    joints = []
    for name, (hip, knee, ankle, foot) in chains.items():
        _, _, _, l1, l2, front = LEGS[name]
        top, low, end = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ D.seg(hip, knee), _upper, l1, front)
        add(low + name, g @ D.seg(knee, ankle), _lower, l2, front)
        add(end + name, g @ foot, _paw)
        toe = foot @ Vector((0.0, -0.6, -0.12))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
        "Mane": ("Head", "mane", ("in", 0.1, ("local", lambda m: m.HC)), None),
        "Crown": ("Head", "crown", ("in", 0.1, ("local", lambda m: m.HC)), None),
    },
}
