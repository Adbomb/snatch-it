"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Снежный шар» (SnowGlobe, Epic, новая находка) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (D96, владелец 2026-12-08: шестая находка вместо «ван Гога» — стеклянный шар со снегом и домиком внутри, без
гадания и мистики): снежный шар с Барахолки ожил — подставка шагает на четырёх коротких ножках, а живой — домик внутри
шара: окна — глаза, дверь — рот (Jaw). Рядом ёлочка (Tree). Стекло — прозрачное: светлые прутья-меридианы и блик.
Признак Epic (D91, D95) — одна золотая деталь: обод подставки (золото с бликами).
Гэг «снегопад!»: шар встряхивается, домик подпрыгивает, дверь распахнута — внутри и вокруг взлетает снег (объект Fx,
эффект игры, в модель не идёт).
Части: Body (подставка, стекло, снежная горка), Head (домик), Jaw (дверь), Lids, Tree + ноги 4 × 3 = 17.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "SnowGlobe"
NAME_RU = "Снежный шар"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D96, новая находка вместо «ван Гога»): снежный шар с Барахолки ожил — подставка шагает, а внутри шара живой "
    "домик с мордой. Без гадания и мистики: просто зимний сувенир.",
    "Силуэт: большой прозрачный шар (светлые прутья-меридианы, блик) на низкой тёмной подставке с золотым ободом и "
    "четырьмя короткими ножками; внутри — снежная горка, красный домик с белой крышей и ёлочка.",
    "Морда и эмоция: удивлённый — окна домика — глаза, веки — часть Lids; дверь — рот (Jaw) откидывается, зубов нет; "
    "щёки румяные.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): тёмные деревянные ножки, ступни — шарики.",
    "Бег: семенит, домик и ёлочка покачиваются в шаре. run_a — контакт, run_b — перенос.",
    "Гэг «снегопад!» (поза gag; движутся Head, Jaw, Lids, Tree): шар встряхивается, домик подпрыгивает, дверь "
    "распахнута — взлетает снег (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между окнами домика. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: подставка — тёмное дерево с кольцами D39, обод — золото (признак Epic), стекло — светло-голубые прутья, "
    "снег белый, домик красный, крыша белая, ёлочка зелёная. Свечения нет.",
    "Модерация и оригинальность: надписей, марок и символики нет; снежный шар — общий образ. Свой: домик с мордой "
    "в шаре на ножках.",
    "Части и родители: Body ← Root; Head (домик) ← Body; Jaw ← Head; Lids ← Head; Tree ← Body; UpperFL/FR, ThighBL/BR "
    "← Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 17 (в пределе 10–25).",
]
PALETTE = {
    "wood": "4A2C2A",  # подставка (кольца D39)
    "woodD": "2E1B1A",
    "gold": "F2C230",  # обод — признак Epic
    "goldD": "C8921E",
    "goldL": "FFF1A6",
    "glass": "E2F6FF",  # прутья стекла
    "glassL": "FFFFFF",  # блик
    "snow": "F4F8FC",  # снег
    "snowD": "D6E2EE",
    "house": "D8352A",  # домик
    "houseD": "9C1F1A",
    "roof": "FFFFFF",
    "door": "8A5530",
    "tree": "2E9E5B",
    "treeD": "1F7A44",
    "inside": "3A1C22",  # проём двери
    "cheek": "F49AB5",
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",
    "fx": "FFFFFF",  # снег (эффект)
    "fx2": "DDF2FF",
    "fx3": "BFE6FF",
}
RINGS = {"wood"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
ZB, ZT = 0.7, 1.12  # низ и верх подставки
BODY_C = Vector((0.0, 0.0, 1.0))
GC = Vector((0.0, 0.0, ZT + 0.66))  # центр шара
GR = 0.78  # радиус шара
GROUND = ZT + 0.16  # верх снежной горки
HEAD_P = Vector((0.0, 0.0, GROUND))  # домик стоит на горке
HX, HY0, HY1, HZ1 = 0.32, -0.22, 0.2, GROUND + 0.5  # домик: полуширина, перед, зад, верх стен
EYE_DX, EYE_Z, EYE_R = 0.15, GROUND + 0.33, 0.12
JAW_HINGE = Vector((0.0, HY0 - 0.02, GROUND + 0.02))
TREE_P = Vector((0.46, 0.12, GROUND))
EYE_CAM = (0.0, HY0 - 0.1, EYE_Z + 0.02)  # в осях домика
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Quad({"FL": (0.4, -0.34, 0.345, 0.32, True), "FR": (-0.4, -0.34, 0.345, 0.32, True),
                 "BL": (0.4, 0.34, 0.345, 0.32, False), "BR": (-0.4, 0.34, 0.345, 0.32, False)},
                hip_z=ZB + 0.04, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=14.0, foot_yaw=8.0)
_STAND = LEGS.stand(-0.4, 0.4)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (подскок, поворот°), jaw° — дверь, lids — доля закрытия, tree° — ёлочка,
# look — взгляд, fx — снег, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 4.0, "lids": 0.15, "tree": 0.0,
             "look": (0.0, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 4.0, "head": (0.0, 5.0), "jaw": 8.0, "lids": 0.15, "tree": 8.0,
              "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.66, 14.0), "BL": ("ik", 0.12, 6.0), "FL": ("ik", -0.12, -26.0),
                       "BR": ("ik", 0.66, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -4.0, "head": (0.03, -5.0), "jaw": 10.0, "lids": 0.15,
              "tree": -8.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.4, 0.0), "BL": ("ik", 0.4, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: шар встряхнулся, домик подпрыгнул, дверь распахнута — снегопад
    "gag": {"lift": 0.05, "pitch": -3.0, "roll": 8.0, "head": (0.12, 0.0), "jaw": 70.0, "lids": 0.0, "tree": 16.0,
            "look": (0.0, 0.4), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Подставка и стекло ────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    a.prism("woodD", S.octagon(-0.56, 0.56, -0.56, 0.56, 0.16), ZB - 0.02, ZB + 0.08)
    a.prism("wood", C.ngon(0.0, 0.0, 0.62, 12), ZB + 0.06, ZT - 0.1)
    # золотой обод — признак Epic: кольцо и блики спереди
    a.prism("goldD", C.ngon(0.0, 0.0, 0.66, 12), ZT - 0.12, ZT - 0.02)
    a.prism("gold", C.ngon(0.0, 0.0, 0.6, 12), ZT - 0.04, ZT + 0.06)
    for deg in (-40, -20, 0, 20, 40):
        ang = math.radians(deg - 90)
        x, y = math.cos(ang) * 0.665, math.sin(ang) * 0.665
        a.box("goldL", x - 0.05, x + 0.05, y - 0.012, y + 0.012, ZT - 0.1, ZT - 0.04, bevel=0,
              matrix=C.tilt((x, y, 0.0), "Z", deg))
    # снежная горка внутри шара
    a.prism("snowD", C.ngon(0.0, 0.0, 0.62, 16), ZT + 0.04, GROUND - 0.06)
    C.blob(a, "snow", (0.0, 0.0, GROUND - 0.06), 0.6, 0.6, 0.12, n=4, z0=GROUND - 0.06)
    # стекло: прутья-меридианы, обруч-экватор и блик слева сверху
    c, r = GC, GR

    def sph(theta, ph):
        return (c.x + math.sin(theta) * math.cos(ph) * r, c.y - math.cos(theta) * math.cos(ph) * r,
                c.z + math.sin(ph) * r)

    lo = -math.degrees(math.asin((c.z - ZT - 0.02) / r))
    # круг 2: толстые прутья читались клеткой — тоньше, светлее, блики крупнее, снега больше
    for deg in range(0, 360, 45):
        prev = None
        for k in range(8):
            pt = sph(math.radians(deg + 22.5), math.radians(lo + (90 - lo) * k / 7.5))
            if prev:
                C.bar(a, "glass", prev, pt, 0.02, 0.02, bevel=0)
            prev = pt
    for th0, ph0, n, w in ((-40, 6, 6, 0.07), (52, 30, 4, 0.05)):  # блики: дуга слева и короткая справа
        prev = None
        for k in range(n):
            pt = sph(math.radians(th0 + 3 * k), math.radians(ph0 + 10 * k))
            if prev:
                C.bar(a, "glassL", prev, pt, w, w, bevel=0)
            prev = pt
    # снежинки на стекле изнутри (прилипли к прутьям: висящие в воздухе детали модель не пропускает)
    for k, (deg, ph) in enumerate(((67.5, 20), (112.5, 44), (157.5, 16), (202.5, 38), (247.5, 22), (292.5, 48),
                                   (22.5, 58), (337.5, 62), (67.5, 52), (247.5, 54))):
        x, y, z = sph(math.radians(deg), math.radians(ph))
        x, y, z = c.x + (x - c.x) * 0.96, c.y + (y - c.y) * 0.96, c.z + (z - c.z) * 0.96
        a.box("snow", x - 0.04, x + 0.04, y - 0.04, y + 0.04, z - 0.04, z + 0.04, bevel=0,
              matrix=C.tilt((x, y, z), "Y", 45))


# ── Домик-голова ──────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    a.box("house", -HX, HX, HY0, HY1, GROUND - 0.02, HZ1)
    a.box("houseD", -HX - 0.02, HX + 0.02, HY0 - 0.02, HY1 + 0.02, GROUND - 0.04, GROUND + 0.04, bevel=0)
    # крыша — белая двускатная, свес вперёд и вбок
    a.prism("roof", [(-HX - 0.08, HZ1 - 0.02), (HX + 0.08, HZ1 - 0.02), (0.0, HZ1 + 0.34)], HY0 - 0.08, HY1 + 0.06,
            axis="y")
    a.prism("houseD", [(-HX - 0.02, HZ1 - 0.04), (HX + 0.02, HZ1 - 0.04), (0.0, HZ1 + 0.24)], HY0 - 0.04, HY0 + 0.0,
            axis="y", bevel=0)
    a.box("houseD", 0.12, 0.22, 0.0, 0.1, HZ1 + 0.08, HZ1 + 0.36, bevel=0)  # труба
    a.box("roof", 0.1, 0.24, -0.02, 0.12, HZ1 + 0.34, HZ1 + 0.4, bevel=0)  # снег на трубе
    # окна-глаза в белых рамах, щёки
    for s in (1, -1):
        x = s * EYE_DX
        a.prism("roof", C.ngon(x, EYE_Z, EYE_R + 0.03, 10), HY0 - 0.015, HY0 + 0.01, axis="y", bevel=0)
        C.round_eye(a, (x, HY0 - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.04)
        a.box("cheek", x + s * 0.06 - 0.04, x + s * 0.06 + 0.04, HY0 - 0.02, HY0 + 0.0, EYE_Z - 0.19, EYE_Z - 0.16,
              bevel=0)
    # проём двери (рот) за дверью
    a.box("inside", -0.09, 0.09, HY0 - 0.012, HY0 + 0.02, GROUND + 0.02, GROUND + 0.2, bevel=0)


def _jaw(a):
    """Дверь в осях шарнира (низ двери): деревянная створка и золотистая ручка-точка."""
    a.box("inside", -0.08, 0.08, -0.06, 0.16, -0.1, 0.08, bevel=0)  # проём за дверью до шарнира и за него
    a.box("door", -0.1, 0.1, -0.04, 0.0, 0.0, 0.2, bevel=0)
    a.box("houseD", -0.03, 0.03, -0.06, -0.035, 0.12, 0.15, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): красные полоски сверху окон; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.02
        h = max(2 * EYE_R * k, 0.03)
        a.box("house", x - EYE_R - 0.03, x + EYE_R + 0.03, HY0 - 0.07, HY0 + 0.02, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, HY0 - 0.08, HY0 - 0.06, top - h - 0.015, top - h, bevel=0)


def _tree(a):
    """Ёлочка в осях основания: ствол и три яруса с шапкой снега."""
    a.prism("door", C.ngon(0.0, 0.0, 0.04, 6), -0.02, 0.1, bevel=0)
    for i, (z0, z1, r) in enumerate(((0.08, 0.3, 0.17), (0.24, 0.44, 0.13), (0.38, 0.58, 0.09))):
        a.prism("tree" if i % 2 == 0 else "treeD", [(0.0, -r), (r * 0.87, r * 0.5), (-r * 0.87, r * 0.5)], z0, z1,
                bevel=0)
    a.prism("snow", C.ngon(0.0, 0.0, 0.035, 6), 0.56, 0.62, bevel=0)


# ── Ножки ─────────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("woodD", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.035), -0.1, 0.06, bevel=0)
    a.prism("wood", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.025), -length + 0.04, -0.08, bevel=0)
    C.disc(a, "woodD", -length, 0.0, 0.09, -0.09, 0.09, n=8, axis="x", bevel=0)


def _lower(a, length, front):
    a.prism("wood", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.022), -length + 0.06, 0.02, bevel=0)


def _ball_foot(a, front):
    """Ступня — тёмный шарик; низ — на z = −0.14."""
    C.ball(a, "woodD", (0.0, -0.02, -0.02), 0.12, n=3)
    a.prism("woodD", S.octagon(-0.08, 0.08, -0.1, 0.06, 0.03), -0.14, -0.1, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Снег, взлетевший вокруг шара (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(16):
        ang = math.radians(i * 23 + 7)
        r = 0.95 + 0.16 * (i % 3)
        x, z = math.cos(ang) * r, GC.z + 0.2 + math.sin(ang) * r * 0.8
        w = 0.06 if i % 2 else 0.045
        a.box(keys[i % 3], x - w, x + w, -0.9, -0.84, z - w, z + w, bevel=0, matrix=C.tilt((x, -0.87, z), "Y", 45))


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
    hop, yaw = p["head"]
    mh = mb @ Matrix.Translation((0.0, 0.0, hop)) @ C.tilt(HEAD_P, "Z", yaw)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mh, _lids, p["lids"])
    add("Tree", g @ mb @ Matrix.Translation(TREE_P) @ Matrix.Rotation(math.radians(p["tree"]), 4, "Y"), _tree)
    joints = LEGS.add(add, g, chains, _upper, _lower, _ball_foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Tree": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
