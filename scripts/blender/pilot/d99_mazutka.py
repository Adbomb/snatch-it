"""Концепт D99, зона 1 «Свалка», образец Common: «Мазутка» (D99Mazutka) — капля мазута, ожившая в луже.

Что делает: строит в текущей сцене Blender черновую модель монстра в стиле D39 в одной из поз (idle, run_a, run_b,
pov и gag — фирменный жест) и отдаёт суставы ног для разметки скелета и точку EyeCam. Идея (D99, список v2 №1):
мазутный слизень — плоское широкое тело ступенями, тёмное, как мазут, на спине радужная плёнка (кольца-разводы
четырёх цветов), на голове гребешок, по бокам стекают капли; спереди — голова-лоб с большими глазами и открытой
улыбкой. Ходит на четырёх коротких лапках-ложноножках: толще у тела, сужаются, на конце три пальчика с радужными
кончиками (D98). Гэг «поскользнулась»: лапки разъехались, Мазутка едет на пузе, рот «о».
Части — Body, Head + ноги 4 × 3 = 14. Head ← Body (NECK).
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

ID = "D99Mazutka"
NAME_RU = "Мазутка"
RARITY = "Common"
ZONE = 1
NOTES = [
    "Идея (D99): монстр Свалки — капля мазута, ожившая в луже. Не вещь и не зверь: слизень на лапках.",
    "Силуэт: низкое широкое тело-лепёшка ступенями D39, спереди голова-лоб с гребешком; сбоку — длинная капля на "
    "четырёх коротких лапках; сзади — радужная плёнка на спине и капли по бокам.",
    "Цвета: мазут тёмно-синий в два тона (тело и брюхо), радужная плёнка — четыре чистых цвета кольцами, без шума.",
    "Морда: большие глаза с бликом, открытая улыбка с языком, румянец, голова набок.",
    "Ноги (D98): четыре лапки-ложноножки — толще у тела, сужаются, лапа с тремя пальчиками, кончики радужные; "
    "передний локоть назад, заднее колено вперёд; в покое чуть согнуты.",
    "Гэг (поза gag): поскользнулась на своём следе — лапки разъехались, едет на пузе, рот «о», глаза вверх. "
    "Радужная лужа под ней — эффект игры.",
    "Сходство: не капля с макушкой (Dragon Quest), не фиолетовый Grimer — чёрно-синяя с радугой, на лапах.",
]
PALETTE = {
    "mazut": "2A2C44",  # тело (кольца D39)
    "mazutD": "1C1D2E",  # брюхо, нижний ярус, лапы снизу
    "filmV": "8A5CFF",  # радужная плёнка
    "filmT": "36D6C8",
    "filmY": "D8F25A",
    "filmP": "FF7BC5",
    "white": "FFFDF4",
    "dark": "14141F",
    "glint": "FFFFFF",
    "mouth": "3A0F22",
    "tongue": "FF8FA8",
    "cheek": "FF7BC5",
}
RINGS = {"mazut"}
FILM = ("filmV", "filmT", "filmY", "filmP")

K = 1.08
BC, BR, BN = (0.0, 0.2, 1.25), (1.2, 1.4, 0.78), 8  # тело: центр, полуоси, ярусы
Z_BELLY = 0.62  # низ тела (срез)
HC, HR, HN = (0.0, -0.95, 1.55), (1.0, 0.75, 0.68), 6  # голова-лоб
NECK = Vector((0.0, -0.55, 1.3))
EYE_X, EYE_Z, EYE_R = 0.42, 1.84, 0.25
EYE_CAM = (0.0, -1.9, 1.65)
POV_PITCH = 8.0
POV_LENS = 16.0

LEGS = {
    "FL": (0.92, -0.5, 0.82, 0.38, 0.34, True),
    "FR": (-0.92, -0.5, 0.82, 0.38, 0.34, True),
    "BL": (0.95, 0.85, 0.82, 0.4, 0.35, False),
    "BR": (-0.95, 0.85, 0.82, 0.4, 0.35, False),
}
YAW = 12.0
ANK = 0.14
SOLE = [(-0.33, -0.12), (0.09, -0.12)]
SOLES = {n: SOLE for n in LEGS}

_STAND = {"FL": (-0.06, ANK, 0.0), "FR": (-0.06, ANK, 0.0), "BL": (0.06, ANK, 0.0), "BR": (0.06, ANK, 0.0)}
# lift, pitch, roll (крен тела), head (поворот, кивок, наклон набок), look, mouth (open / o)
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (-8.0, 4.0, 10.0), "look": (0.2, -0.05),
             "mouth": "open", "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 5.0, "roll": 3.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.1),
              "mouth": "open",
              "legs": {"FR": (-0.26, ANK, 12.0), "BL": (-0.18, ANK, 8.0), "FL": (0.2, ANK + 0.05, -28.0),
                       "BR": (0.26, ANK + 0.06, -30.0)}},
    "run_b": {"lift": 0.08, "pitch": -2.0, "roll": -3.0, "head": (0.0, 0.0, 0.0), "look": (0.0, -0.1),
              "mouth": "open",
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.12, 0.42, 22.0),
                       "BR": (0.12, 0.4, -22.0)}},
    # поскользнулась: тело на брюхе, лапки разъехались вперёд и назад
    "gag": {"lift": -0.3, "pitch": -6.0, "roll": 10.0, "head": (10.0, -14.0, -8.0), "look": (-0.1, 0.8),
            "mouth": "o",
            "legs": {"FL": (-0.55, ANK + 0.05, 35.0), "FR": (-0.5, ANK + 0.08, 30.0), "BL": (0.55, ANK + 0.05, -40.0),
                     "BR": (0.6, ANK + 0.06, -45.0)}},
}
POSES["pov"] = POSES["run_a"]
part = D.part_factory(ID, PALETTE, RINGS)


# ── Тело ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    C.blob(a, "mazut", BC, *BR, n=BN, cut=0.5, z0=Z_BELLY)
    # брюхо — тёмный нижний ярус чуть шире (лепёшка расплылась)
    a.prism("mazutD", S.octagon(-0.95, 0.95, -0.9, 1.3, 0.4), Z_BELLY - 0.06, Z_BELLY + 0.1)
    # радужная плёнка на спине: разводы-кольца со сдвигом, каждый выше прошлого
    top = BC[2] + BR[2]
    rings = [(0.0, 0.4, 0.62, 0.74), (0.08, 0.34, 0.47, 0.56), (-0.04, 0.46, 0.31, 0.37), (0.05, 0.4, 0.15, 0.18)]
    for i, (cx, cy, wx, wy) in enumerate(rings):
        a.prism(FILM[i], S.octagon(cx - wx, cx + wx, cy - wy, cy + wy, min(wx, wy) * 0.45), top - 0.04,
                top + 0.03 + 0.03 * i, bevel=0.01)
    # капли по бокам: потёк и капля внизу
    for s in (1, -1):
        for y, z, r in ((-0.15, 0.88, 0.13), (0.5, 0.84, 0.15), (1.0, 0.92, 0.11)):
            x = s * (BR[0] * 0.95)
            a.box("mazut", x - 0.07, x + 0.07, y - 0.06, y + 0.06, z, z + 0.3, bevel=0.02)
            C.blob(a, "mazut", (x, y, z - r * 0.4), r, r, r * 1.1, n=3)


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, look, mouth):
    C.blob(a, "mazut", HC, *HR, n=HN, cut=0.5)
    # гребешок: три плавника по макушке, радужные
    top = HC[2] + HR[2]
    for y, h, key in ((-1.18, 0.2, "filmT"), (-0.95, 0.3, "filmV"), (-0.7, 0.22, "filmP")):
        # плавник: широкий у основания, кончик откинут назад (волна, не столбик)
        a.frustum(key, (-0.07, 0.07, y - 0.13, y + 0.13), (-0.035, 0.035, y + 0.06, y + 0.14), top - 0.12, top + h,
                  bevel=0)
    ye = D.blob_front(HC, HR, HN, EYE_Z)
    for s in (1, -1):
        C.round_eye(a, (s * EYE_X, ye - 0.02, EYE_Z), EYE_R, look=look, pupil=0.55, depth=0.06)
    for s in (1, -1):  # брови домиком — удивлённо-радостная
        x0 = s * (EYE_X - 0.2)
        x1 = s * (EYE_X + 0.2)
        zb = EYE_Z + EYE_R + 0.08
        yb = D.blob_front(HC, HR, HN, zb) - 0.02
        C.bar(a, "dark", (x0, yb, zb + 0.05), (x1, yb, zb - 0.01), 0.07, 0.06, bevel=0)
    zc = 1.56
    yc = D.blob_front(HC, HR, HN, zc)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.58, s * 0.74))
        a.box("cheek", x0, x1, yc - 0.012, yc + 0.03, zc - 0.03, zc + 0.03, bevel=0)
    zm = 1.3
    ym = D.blob_front(HC, HR, HN, zm)
    if mouth == "o":
        C.disc(a, "mouth", 0.0, zm, 0.12, ym - 0.03, ym + 0.04, n=8, axis="y", bevel=0)
    else:  # открытая улыбка с языком
        a.prism("mouth", S.octagon(-0.32, 0.32, zm - 0.16, zm + 0.08, 0.1), ym - 0.03, ym + 0.04, axis="y", bevel=0)
        a.prism("tongue", S.octagon(-0.17, 0.17, zm - 0.15, zm - 0.04, 0.05), ym - 0.045, ym + 0.02, axis="y",
                bevel=0)


# ── Ноги-ложноножки (D98: толще у тела, сужаются, пальчики) ───────────────────────────────────────────────────────


def _upper(a, length, front):
    L.limb(a, "mazut", length, 0.3, 0.22, tiers=2, front=0.04 if front else 0.0, back=0.0 if front else 0.05,
           sx=0.95)


def _lower(a, length):
    L.limb(a, "mazutD", length, 0.21, 0.18, tiers=2, cap=0.7, tail=0.0)


def _paw(a, s):
    L.paw(a, "mazut", 0.38, 0.34, 0.12, toes=3, spread=12.0, claw_key=FILM[(s + 1) // 2 + 1], claw=0.05)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BC, "X", p["pitch"]) @ C.tilt(BC, "Y", p["roll"])
    chains = D.legs(LEGS, p["legs"], mb, YAW)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -D.ground(chains, SOLES)))
    yaw, nod, roll = p["head"]
    mh = mb @ C.tilt(NECK, "Z", yaw) @ C.tilt(NECK, "X", nod) @ C.tilt(NECK, "Y", roll)
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -1.4, 1.4)))


FACE_AT = _face_at()


def build(pose="idle"):
    """Строит Мазутку в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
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
    add("Head", g @ mh, _head, p["look"], p["mouth"])
    joints = []
    for name, (hip, knee, ankle, foot) in chains.items():
        _, _, _, l1, l2, front = LEGS[name]
        top, low, end = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ D.seg(hip, knee), _upper, l1, front)
        add(low + name, g @ D.seg(knee, ankle), _lower, l2)
        add(end + name, g @ foot, _paw, 1 if LEGS[name][0] > 0 else -1)
        toe = foot @ Vector((0.0, -0.33, -0.06))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: Vector(m.BC)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
    },
}
