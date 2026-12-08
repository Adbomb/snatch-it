"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Сердце из неона» (NeonHeart, Epic) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «яркое сердце-энергия в рамке с молниями»): неоновая вывеска-сердце с Барахолки ожила — пухлое
розовое сердце шагает на двух ножках-трубках, молнии на макушке стали ушами, сетевой шнур со штепселем — хвостом.
Признак Epic (D91, D95) — одна хромовая деталь: рамка-контур вокруг сердца (рецепт хрома Свалки). Сами «неоновые»
трубки — светлый пластик, свечения нет.
Гэг «тук-тук!»: сердце подпрыгивает дважды, молнии-уши вскинуты, рот нараспашку, шнур взлетает — вокруг разлетаются
сердечки-искорки (объект Fx, эффект игры, в модель не идёт).
Части: Body (сердце с рамкой), Jaw, Lids, BoltL, BoltR, Tail + ноги 2 × 3 = 12.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "NeonHeart"
NAME_RU = "Сердце из неона"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): неоновая вывеска-сердце с Барахолки сама стала существом — сердце с мордой на двух "
    "ножках-трубках. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: пухлое розовое сердце в хромовой рамке-контуре, на макушке две жёлтые молнии-уши, сзади свисает "
    "сетевой шнур со штепселем.",
    "Морда и эмоция: влюблённо-радостная — большие глаза, веки — часть Lids; рот-улыбка (Jaw) с языком, зубов нет; "
    "щёки румяные.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot, колено вперёд: светло-розовые трубки с тёмными "
    "держателями, ступни — круглые фиолетовые башмачки.",
    "Бег: подпрыгивает, молнии покачиваются, шнур волочится. run_a — контакт, run_b — перенос.",
    "Гэг «тук-тук!» (поза gag; движутся Jaw, Lids, BoltL, BoltR, Tail): сердце подпрыгивает, молнии вскинуты, рот "
    "нараспашку — сердечки-искорки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: ярко-розовое сердце с кольцами D39, светлая «трубка» по краю, молнии жёлтые, шнур тёмно-фиолетовый. "
    "Признак Epic — одна хромовая деталь: рамка-контур. Свечения нет.",
    "Модерация и оригинальность: надписей и логотипов нет; сердце — общий образ, без анатомии. Свой: вывеска на "
    "ножках, молнии-уши, шнур-хвост.",
    "Части и родители: Body ← Root; Jaw, Lids, BoltL, BoltR, Tail ← Body; ThighL/R ← Body, ShinL/R ← Thigh, "
    "FootL/R ← Shin. Всего 12 (в пределе 10–25).",
]
PALETTE = {
    "pink": "FF2E7E",  # сердце (цвет прежней находки, кольца D39)
    "pinkL": "FF8EBD",  # «неоновая трубка» по краю
    "pinkD": "C41E5E",
    "chrome": "AEB9C9",  # рамка — признак Epic
    "chromeD": "667286",
    "chromeL": "F7FAFD",
    "bolt": "FFD12E",  # молнии
    "boltD": "E0A41A",
    "tube": "FFB3D3",  # ножки-трубки
    "holder": "3A2770",  # держатели, башмачки
    "cord": "3A2770",
    "plug": "4A5160",
    "inside": "3A1C22",
    "tongue": "F07A9A",
    "cheek": "FFC2DA",
    "white": "FFFFFF",
    "dark": "1B1426",
    "glint": "FFFFFF",
    "fx": "FF5FA8",  # сердечки (эффект)
    "fx2": "FFD12E",
    "fx3": "FFFFFF",
}
RINGS = {"pink"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.05
BODY_C = Vector((0.0, 0.0, 1.6))
LOBE_X, LOBE_Z, LOBE_R = 0.36, 1.92, 0.44
TIP_Z = 1.0  # нижний кончик сердца
TH = 0.3  # полутолщина сердца
EYE_DX, EYE_Z, EYE_R = 0.24, 1.78, 0.16
JAW_HINGE = Vector((0.0, -TH - 0.02, 1.5))
# круг 2: молнии на макушке читались рожками — теперь по бокам, торчат наружу
BOLT_P = {1: Vector((0.74, 0.0, LOBE_Z - 0.02)), -1: Vector((-0.74, 0.0, LOBE_Z - 0.02))}
TAIL_P = Vector((0.0, TH - 0.04, 1.2))
EYE_CAM = (0.0, -TH - 0.12, EYE_Z + 0.02)
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.2, 0.0, 1.1), thigh=0.44, shin=0.42,
                 sole=[(-0.18, -0.14), (0.18, -0.14)], toe=(-0.18, -0.1), toe_yaw=8.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, jaw°, lids — доля закрытия, bolts° — молнии наружу, tail — (подъём°, вбок°),
# look — взгляд, fx — сердечки, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "jaw": 8.0, "lids": 0.1, "bolts": 0.0, "tail": (0.0, 0.0),
             "look": (0.0, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 7.0, "roll": 6.0, "jaw": 12.0, "lids": 0.1, "bolts": -10.0,
              "tail": (12.0, 10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.38, LEGS.ank + 0.03, 16.0), "L": (0.36, 0.28, -36.0)}},
    "run_b": {"lift": 0.1, "pitch": 4.0, "roll": -6.0, "jaw": 16.0, "lids": 0.1, "bolts": 10.0,
              "tail": (20.0, -10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.24, 0.44, 12.0)}},
    # гэг: подпрыгнуло, молнии вскинуты, рот нараспашку — сердечки
    "gag": {"lift": 0.14, "pitch": -4.0, "roll": 0.0, "jaw": 34.0, "lids": 0.0, "bolts": 24.0, "tail": (46.0, 20.0),
            "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


def _heart(t, k):
    """Точка контура сердца (параметрическая кривая) в плоскости xz, масштаб k (1 — край сердца)."""
    x = 16 * math.sin(t) ** 3
    z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
    return x * 0.05 * k, BODY_C.z + 0.28 + z * 0.0545 * k


# ── Сердце ────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    for s in (1, -1):
        C.blob(a, "pink", (s * LOBE_X, 0.0, LOBE_Z), LOBE_R, TH, LOBE_R, n=6)
    a.prism("pink", [(-0.78, LOBE_Z - 0.04), (0.78, LOBE_Z - 0.04), (0.0, TIP_Z + 0.02)], -TH + 0.03, TH - 0.03,
            axis="y")
    a.prism("pink", [(-0.6, LOBE_Z), (0.6, LOBE_Z), (0.0, TIP_Z + 0.2)], -TH - 0.02, TH + 0.02, axis="y")
    # «неоновая трубка» спереди по краю и хромовая рамка-контур — признак Epic
    pts_t = [_heart(math.radians(d), 0.86) for d in range(0, 361, 15)]
    for i in range(len(pts_t) - 1):
        (x0, z0), (x1, z1) = pts_t[i], pts_t[i + 1]
        C.bar(a, "pinkL", (x0, -TH - 0.02, z0), (x1, -TH - 0.02, z1), 0.07, 0.07, bevel=0)
    pts = [_heart(math.radians(d), 1.04) for d in range(0, 361, 12)]  # круг 2: рамка висела в стороне
    for i in range(len(pts) - 1):
        (x0, z0), (x1, z1) = pts[i], pts[i + 1]
        C.bar(a, "chrome", (x0, 0.0, z0), (x1, 0.0, z1), 0.12, 0.1, bevel=0)
        if 2 <= i <= 6 or 24 <= i <= 27:  # блики сверху на дугах
            C.bar(a, "chromeL", (x0, -0.065, z0), (x1, -0.065, z1), 0.03, 0.03, bevel=0)
    # морда: глаза, щёки, рот
    yf = -TH - 0.03
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, yf, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.1 - 0.06, x + s * 0.1 + 0.06, yf - 0.0, yf + 0.03, EYE_Z - 0.26, EYE_Z - 0.21,
              bevel=0)
    a.box("inside", -0.18, 0.18, yf - 0.01, yf + 0.14, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.06, bevel=0)


def _jaw(a):
    """Нижняя губа-улыбка в осях шарнира: розовая губа и язык."""
    a.box("inside", -0.17, 0.17, -0.02, 0.14, -0.06, 0.02, bevel=0)
    a.box("pinkD", -0.2, 0.2, -0.1, 0.02, -0.12, -0.05, bevel=0)
    a.box("tongue", -0.1, 0.1, -0.08, 0.06, -0.06, -0.035, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): розовые полоски сверху глаз; k — доля закрытия."""
    yf = -TH - 0.03
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("pink", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.08, yf - 0.03, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.09, yf - 0.07, top - h - 0.02, top - h, bevel=0)


def _bolt(a, s):
    """Молния-ухо в осях основания: зигзаг вверх и наружу."""
    pts = [(0.0, -0.08), (s * 0.18, 0.04), (s * 0.16, -0.06), (s * 0.5, 0.06), (s * 0.24, 0.12), (s * 0.26, 0.2),
           (0.0, 0.08)]
    a.prism("bolt", pts if s > 0 else list(reversed(pts)), -0.06, 0.06, axis="y", bevel=0)
    a.prism("boltD", [(s * 0.04, -0.02), (s * 0.14, 0.02), (s * 0.04, 0.06)], -0.075, -0.055, axis="y", bevel=0)


def _tail(a):
    """Шнур в осях выхода: дуга назад-вниз и штепсель."""
    pts = [(0.0, -0.06, 0.0), (0.0, 0.22, -0.2), (0.08, 0.52, -0.28), (0.14, 0.82, -0.12), (0.14, 0.98, 0.08)]
    for i in range(len(pts) - 1):
        C.bar(a, "cord", pts[i], pts[i + 1], 0.08, 0.08, bevel=0)
    end = Vector(pts[-1])
    a.box("plug", end.x - 0.1, end.x + 0.1, end.y - 0.08, end.y + 0.08, end.z - 0.02, end.z + 0.16, bevel=0)
    for dx in (-0.05, 0.05):
        a.box("chromeD", end.x + dx - 0.015, end.x + dx + 0.015, end.y - 0.015, end.y + 0.015, end.z + 0.16,
              end.z + 0.28, bevel=0)


# ── Ножки-трубки ──────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.ball(a, "holder", (0.0, 0.0, -0.06), 0.12, n=2)
    a.prism("tube", S.octagon(-0.075, 0.075, -0.075, 0.075, 0.02), -length + 0.04, -0.1, bevel=0)


def _shin(a, length, s):
    a.prism("holder", S.octagon(-0.095, 0.095, -0.095, 0.095, 0.025), -0.07, 0.07, bevel=0)
    a.prism("tube", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.018), -length + 0.04, -0.05, bevel=0)


def _foot(a, s):
    """Круглый башмачок; низ — на z = −0.14."""
    C.blob(a, "holder", (0.0, -0.04, -0.06), 0.16, 0.2, 0.1, n=4, z0=-0.14)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Сердечки-искорки вокруг (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(10):
        ang = math.radians(i * 36 + 10)
        r = 1.0 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, BODY_C.z + 0.3 + math.sin(ang) * r * 0.7
        w = 0.09 if i % 2 else 0.065
        a.prism(keys[i % 3], [(x - w, z + w * 0.4), (x, z + w * 0.1), (x + w, z + w * 0.4), (x, z - w)], -0.78,
                -0.72, axis="y", bevel=0)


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

    add("Body", g @ mb, _body, p)
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mb, _lids, p["lids"])
    for s, name in ((1, "BoltL"), (-1, "BoltR")):
        add(name, g @ mb @ Matrix.Translation(BOLT_P[s]) @ Matrix.Rotation(math.radians(-s * p["bolts"]), 4, "Y"),
            _bolt, s)
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(up),
        _tail)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mb, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Головы нет: морда на сердце (eye_part Body), молнии — уши.
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Body", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "BoltL": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "BoltR": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
    "hinge": {"BoltL": (0.0, 0.0, 1.0), "BoltR": (0.0, 0.0, 1.0)},
}
