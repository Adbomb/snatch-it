"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Тёмная корона хаоса» (ChaosCrown, Legendary) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «чёрно-фиолетовая корона с шипами и пылающим камнем на подушке»): корона с Барахолки ожила вместе с
подушкой — бархатная подушка шагает на четырёх ножках-кисточках, а корона на ней — голова: глаза и рот на обруче,
большой фиолетовый камень — во лбу. Признак Legendary (D91, D95) — золото и хром: золотой кант обруча и
хромовые шипы-зубцы. Камень не светится.
Гэг «бу-ха-ха!» (смешной злодей): корона подпрыгивает и раскачивается, рот нараспашку, брови-зубцы вскинуты, камень
провернулся — вокруг вихрь фиолетовых искр (объект Fx, эффект игры, в модель не идёт).
Части: Body (подушка), Head (корона), Jaw, Lids, Gem + ноги 4 × 3 = 17.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "ChaosCrown"
NAME_RU = "Тёмная корона хаоса"
RARITY = "Legendary"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): тёмная корона на бархатной подушке с Барахолки ожила — подушка шагает, корона — голова "
    "с мордой. Смешной злодей, не страшный: черепов, костей и оружия нет.",
    "Силуэт: широкая пурпурная подушка с золотыми кистями на четырёх ножках-кисточках, на ней высокая чёрно-"
    "фиолетовая корона с хромовыми шипами-зубцами и большим фиолетовым камнем во лбу.",
    "Морда и эмоция: хитрый смешной злодей — прищуренные глаза на обруче, веки — часть Lids; широкий рот (Jaw) с "
    "языком, зубов нет; брови-галочки.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): толстые витые шнуры, ступни — золотые кисточки.",
    "Бег: семенит, корона покачивается на подушке. run_a — контакт, run_b — перенос.",
    "Гэг «бу-ха-ха!» (поза gag; движутся Head, Jaw, Lids, Gem): корона подпрыгивает, рот нараспашку, камень "
    "проворачивается — вихрь фиолетовых искр (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами на обруче. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: корона чёрно-фиолетовая с кольцами D39, подушка пурпурный бархат, камень фиолетовый с бликами. Признак "
    "Legendary — золото (кант обруча, кисти) и хром (шипы-зубцы). Свечения нет.",
    "Модерация и оригинальность: надписей, гербов и символики нет; корона — общий образ. Свой: корона-голова на "
    "шагающей подушке.",
    "Части и родители: Body ← Root; Head (корона) ← Body; Jaw, Lids, Gem ← Head; UpperFL/FR, ThighBL/BR ← Body, "
    "Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 17 (в пределе 10–25).",
]
PALETTE = {
    "crown": "2A1F3D",  # чёрно-фиолетовая корона (цвет прежней находки, кольца D39)
    "crownL": "4A3A6A",
    "velvet": "7A2A8C",  # подушка
    "velvetD": "561C64",
    "gold": "F2C230",  # кант, кисти — золото Legendary
    "goldD": "C8921E",
    "goldL": "FFF1A6",
    "chrome": "9AA6B8",  # шипы — хром Legendary (чуть темнее: в кадре белели)
    "chromeD": "667286",
    "chromeL": "F7FAFD",
    "gem": "9B4DFF",  # камень
    "gemD": "6A22C8",
    "gemL": "E2C8FF",
    "inside": "3A1C22",
    "tongue": "F07A9A",
    "white": "FFFFFF",
    "dark": "1B1426",
    "glint": "FFFFFF",
    "fx": "9B4DFF",  # искры (эффект)
    "fx2": "E2C8FF",
    "fx3": "FFD12E",
}
RINGS = {"crown"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.18  # круг 2: рост 2.18 был ниже договора 2.5
ZB, ZT = 0.72, 1.12  # низ и верх подушки
BODY_C = Vector((0.0, 0.0, 0.92))
HEAD_P = Vector((0.0, 0.0, ZT - 0.04))
CR = 0.52  # радиус обруча
CZ0, CZ1 = ZT - 0.06, ZT + 0.56  # низ и верх обруча
EYE_DX, EYE_Z, EYE_R = 0.2, CZ0 + 0.4, 0.13
JAW_HINGE = Vector((0.0, -CR * 0.96 - 0.02, CZ0 + 0.16))
GEM_P = Vector((0.0, -CR * 0.96 - 0.04, CZ1 + 0.06))
EYE_CAM = (0.0, -CR - 0.14, EYE_Z + 0.02)  # в осях короны
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Quad({"FL": (0.5, -0.42, 0.39, 0.36, True), "FR": (-0.5, -0.42, 0.39, 0.36, True),
                 "BL": (0.5, 0.42, 0.39, 0.36, False), "BR": (-0.5, 0.42, 0.39, 0.36, False)},
                hip_z=ZB + 0.06, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=14.0, foot_yaw=8.0)
_STAND = LEGS.stand(-0.48, 0.48)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (подскок, наклон вбок°), jaw°, lids — доля закрытия, gem° — поворот камня,
# look — взгляд, fx — искры, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 6.0, "lids": 0.4, "gem": 0.0,
             "look": (0.15, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 3.0, "head": (0.0, 5.0), "jaw": 8.0, "lids": 0.4, "gem": 10.0,
              "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.74, 14.0), "BL": ("ik", 0.2, 6.0), "FL": ("ik", -0.2, -26.0),
                       "BR": ("ik", 0.74, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -3.0, "head": (0.04, -5.0), "jaw": 10.0, "lids": 0.4,
              "gem": -10.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.48, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: корона подпрыгнула и качнулась, рот нараспашку, камень провернулся — вихрь искр
    "gag": {"lift": 0.05, "pitch": -3.0, "roll": 0.0, "head": (0.16, 8.0), "jaw": 34.0, "lids": 0.0, "gem": 45.0,
            "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Подушка ───────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    a.prism("velvetD", S.octagon(-0.72, 0.72, -0.62, 0.62, 0.22), ZB, ZB + 0.1)
    C.blob(a, "velvet", (0.0, 0.0, (ZB + ZT) / 2 + 0.02), 0.78, 0.68, (ZT - ZB) / 2 + 0.04, n=6, z0=ZB + 0.04)
    # золотой шнур по краю и кисти на углах
    a.prism("goldD", S.octagon(-0.79, 0.79, -0.69, 0.69, 0.24), ZB + 0.12, ZB + 0.18)
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = sx * 0.74, sy * 0.64
            C.ball(a, "gold", (x, y, ZB + 0.12), 0.1, n=2)  # круг 2: столбики-кисти читались ножками стола — убраны


# ── Корона-голова ─────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    a.prism("crown", C.ngon(0.0, 0.0, CR, 12), CZ0, CZ1)
    a.prism("crownL", C.ngon(0.0, 0.0, CR - 0.06, 12), CZ1 - 0.02, CZ1 + 0.03)  # верх-донышко
    # золотой кант сверху и снизу обруча (золото Legendary)
    for z0, z1 in ((CZ0 - 0.02, CZ0 + 0.08), (CZ1 - 0.1, CZ1 + 0.0)):
        a.prism("gold", C.ngon(0.0, 0.0, CR + 0.04, 12), z0, z1)
    for deg in (-50, -25, 0, 25, 50):
        ang = math.radians(deg - 90)
        x, y = math.cos(ang) * (CR + 0.045), math.sin(ang) * (CR + 0.045)
        a.box("goldL", x - 0.05, x + 0.05, y - 0.012, y + 0.012, CZ1 - 0.08, CZ1 - 0.04, bevel=0,
              matrix=C.tilt((x, y, 0.0), "Z", deg))
    # хромовые шипы-зубцы (хром Legendary): 8 по кругу, передние — ниже (брови-галочки над глазами)
    for i in range(8):
        deg = i * 45 + 22.5
        ang = math.radians(deg - 90)
        x, y = math.cos(ang) * (CR - 0.04), math.sin(ang) * (CR - 0.04)
        h = 0.4 if i in (0, 7) else 0.58  # круг 2: шипы выше — читается корона, а не цилиндр
        a.prism("chrome", [(-0.13, 0.0), (0.13, 0.0), (0.0, h)], -0.06, 0.06, axis="y",
                matrix=Matrix.Translation((x, y, CZ1 - 0.02)) @ C.tilt((0.0, 0.0, 0.0), "Z", deg))
        a.prism("chromeL", [(-0.02, 0.06), (0.03, 0.06), (0.0, h - 0.08)], -0.075, -0.055, axis="y", bevel=0,
                matrix=Matrix.Translation((x, y, CZ1 - 0.02)) @ C.tilt((0.0, 0.0, 0.0), "Z", deg))
        C.ball(a, "chromeL", (x, y, CZ1 - 0.02 + h + 0.02), 0.05, n=2)
    # морда на обруче: глаза, брови-галочки, рот
    yf = -CR * 0.966 - 0.02
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, yf, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.04)
        a.box("dark", x - 0.15, x + 0.15, yf - 0.03, yf + 0.0, EYE_Z + EYE_R + 0.04, EYE_Z + EYE_R + 0.08, bevel=0,
              matrix=C.tilt((x, yf, EYE_Z + EYE_R + 0.06), "Y", s * 18))
    a.box("inside", -0.22, 0.22, yf - 0.01, yf + 0.12, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.06, bevel=0)


def _jaw(a):
    """Нижняя губа в осях шарнира: тёмная губа и язык."""
    a.box("inside", -0.21, 0.21, -0.1, 0.16, -0.12, 0.06, bevel=0)  # глубина рта до шарнира и за него
    a.box("crownL", -0.25, 0.25, -0.08, 0.02, -0.12, -0.05, bevel=0)
    a.box("tongue", -0.11, 0.11, -0.06, 0.06, -0.06, -0.035, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): тёмные полоски сверху глаз; k — доля закрытия (хитрый прищур — 0.4)."""
    yf = -CR * 0.966 - 0.02
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.02
        h = max(2 * EYE_R * k, 0.03)
        a.box("crown", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.07, yf - 0.02, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.08, yf - 0.06, top - h - 0.015, top - h, bevel=0)


def _gem(a):
    """Большой камень во лбу в осях оправы: золотая оправа и гранёный фиолетовый камень (без свечения)."""
    a.prism("goldD", C.ngon(0.0, 0.0, 0.17, 8), -0.0, 0.06, axis="y", bevel=0)
    C.gem(a, "gem", (0.0, -0.06, 0.0), 0.15)
    a.box("gemL", -0.07, -0.03, -0.17, -0.14, 0.03, 0.08, bevel=0)


# ── Ножки-шнуры ───────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("velvetD", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.035), -0.1, 0.06, bevel=0)
    a.prism("goldD", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.025), -length + 0.04, -0.08, bevel=0)
    for z in (-length * 0.3, -length * 0.65):  # витки шнура
        a.prism("gold", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), z - 0.03, z + 0.03, bevel=0)
    C.disc(a, "goldD", -length, 0.0, 0.09, -0.09, 0.09, n=8, axis="x", bevel=0)


def _lower(a, length, front):
    a.prism("goldD", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.022), -length + 0.06, 0.02, bevel=0)
    a.prism("gold", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.025), -length * 0.55, -length * 0.45, bevel=0)


def _tassel(a, front):
    """Ступня — золотая кисточка; низ — на z = −0.14."""
    C.ball(a, "gold", (0.0, 0.0, 0.0), 0.08, n=2)
    a.prism("goldD", S.octagon(-0.13, 0.13, -0.15, 0.11, 0.04), -0.14, -0.04)
    for dx in (-0.07, 0.0, 0.07):
        a.box("goldL", dx - 0.015, dx + 0.015, -0.16, -0.14, -0.12, -0.05, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Вихрь фиолетовых искр вокруг короны (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(14):
        ang = math.radians(i * 26 + 5)
        r = 0.9 + 0.12 * (i % 3)
        x, y = math.cos(ang) * r, math.sin(ang) * r * 0.7
        z = CZ0 + 0.2 + 0.05 * i
        w = 0.06 if i % 2 else 0.045
        a.box(keys[i % 3], x - w, x + w, y - w, y + w, z - w, z + w, bevel=0, matrix=C.tilt((x, y, z), "Y", 45))


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept текущей сцены."""
    return KIT.run(_build, pose)


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    col = KIT.collection()
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Y", p["roll"])
          @ C.tilt(BODY_C, "X", p["pitch"]))
    chains = LEGS.chains(mb, p["legs"])
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -LEGS.ground(chains)))
    arts = []

    def add(name, transform, fn, *args):
        a = part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    hop, tilt = p["head"]
    mh = mb @ Matrix.Translation((0.0, 0.0, hop)) @ C.tilt(HEAD_P, "Y", tilt)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mh, _lids, p["lids"])
    add("Gem", g @ mh @ Matrix.Translation(GEM_P) @ Matrix.Rotation(math.radians(p["gem"]), 4, "Y"), _gem)
    joints = LEGS.add(add, g, chains, _upper, _lower, _tassel)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Камень — колесо (ось — clips_rig SPIN «ChaosCrown.Gem» = y): в клипах стоит, проворачивается в жесте.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Gem": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
