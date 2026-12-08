"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D94, D96): «Мир в бутылке» (WorldInBottle, Rare) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «бутылка на боку, внутри остров с пальмой и маяком»): сувенирная бутылка с Барахолки ожила —
лежит на деревянной подставке-люльке, а люлька шагает на четырёх точёных ножках. Горлышко — рот, пробка — «соска»,
глаза-пузыри сидят на горлышке. Стекло — без прозрачности (D39): голубые рёбра-грани с бликами, между ними видно
остров с пальмой и маяком, воду и песок.
Гэг «земля!»: пробка выстреливает вперёд, пальма качается, глаза настежь — из горлышка брызги воды (объект Fx,
эффект игры, в модель не идёт).
Части: Body (люлька, стекло, остров), Head (плечо и горлышко с глазами), Lids, Cork, Palm + ноги 4 × 3 = 17.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "WorldInBottle"
NAME_RU = "Мир в бутылке"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): сувенирная бутылка с островом внутри сама стала существом — лежит в деревянной "
    "люльке, люлька шагает. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: длинная голубая бутылка на боку горлышком вперёд, в люльке из тёмного дерева на четырёх ножках; внутри "
    "сквозь рёбра стекла — песчаный остров, пальма и красно-белый маяк.",
    "Морда и эмоция: любопытная — глаза-пузыри на горлышке, веки — часть Lids; горлышко — рот, пробка (Cork) — "
    "«соска»; щёки на плече бутылки. Пальма (Palm) качается внутри.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): точёные ножки люльки с верёвочным кольцом, ступни — розовые ракушки.",
    "Бег: семенит, вода внутри плещется, пальма раскачивается, пробка подпрыгивает. run_a — контакт, run_b — перенос.",
    "Гэг «земля!» (поза gag; движутся Head, Cork, Palm, Lids): пробка выстреливает вперёд, пальма кланяется, глаза "
    "настежь — из горлышка брызги воды (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами над горлышком. POV_PITCH 10°, POV_LENS 14 мм.",
    "Цвет: голубое стекло (цвет прежней находки), синяя вода, жёлтый песок, зелёная пальма, маяк красно-белый, "
    "люлька — тёмное дерево с кольцами D39, пробка — светлое дерево. Свечения нет (маяк не горит).",
    "Модерация и оригинальность: надписей, логотипов, флагов и записок с текстом нет. Корабль в бутылке — общий образ "
    "сувениров; свой: остров с маяком и бутылка-существо на ножках люльки.",
    "Части и родители: Body ← Root; Head (плечо и горлышко) ← Body; Lids ← Head; Cork ← Head; Palm ← Body; "
    "UpperFL/FR, ThighBL/BR ← Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 17 (в пределе 10–25).",
]
PALETTE = {
    "glass": "A8E6F0",  # рёбра стекла — цвет прежней находки
    "glassD": "6FC2DC",  # дно и плечо (толстое стекло)
    "glassL": "F2FCFF",  # блики на рёбрах
    "water": "2F8FD8",  # вода внутри
    "waterL": "6CC6F0",  # гребни волн
    "sand": "F2D48A",  # остров
    "sandD": "D9B060",  # тень песка
    "trunk": "9A6A3A",  # ствол пальмы
    "leaf": "3FBF5A",  # листья
    "leafD": "2E8F45",  # прожилки листьев
    "lhW": "FFFFFF",  # маяк — белые полосы
    "lhR": "E53935",  # маяк — красные полосы и крыша
    "cork": "C08A50",  # пробка
    "corkD": "8A5A30",  # торец пробки
    "wood": "6B4226",  # люлька и ножки (кольца D39)
    "woodD": "4A2C18",  # щели, низ люльки
    "rope": "E0C890",  # верёвочные кольца
    "shell": "F49AB5",  # ракушки-ступни
    "shellD": "D9708F",  # рёбра ракушек
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "6CC6F0",  # брызги (эффект)
    "fx2": "FFFFFF",  # пена (эффект)
}
RINGS = {"wood"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
R = 0.8  # радиус бутылки (12-гранник; круг 1: восьмигранник читался холодильником)
BC = 1.74  # ось бутылки по высоте (круг 2: выше — рост 2.5+)
YF, YR = -0.42, 1.18  # перед корпуса (начало плеча) и дно
BODY_C = Vector((0.0, 0.28, BC))
HEAD_P = Vector((0.0, -0.36, BC))  # плечо: кивок горлышка
NECK_R = 0.24
NECK_Y0, NECK_Y1 = -0.86, -1.36  # горлышко (круг 1: длиннее и тоньше, пробка меньше)
CORK_P = Vector((0.0, NECK_Y1 + 0.02, BC))  # пробка сидит в горлышке
EYE_DX, EYE_Y, EYE_Z, EYE_R = 0.37, -0.81, BC + 0.3, 0.18  # круг 2: глаза на плече по бокам горлышка-носа
PALM_P = Vector((0.0, 0.3, BC - 0.12))  # верх острова
EYE_CAM = (0.0, EYE_Y - 0.14, EYE_Z + 0.02)  # в осях головы (= корпуса в покое)
POV_PITCH = 10.0
POV_LENS = 14.0
KEEL_Z = BC - R - 0.08  # низ стекла чуть утоплен в люльку

LEGS = KIT.Quad({"FL": (0.54, -0.14, 0.56, 0.52, True), "FR": (-0.54, -0.14, 0.56, 0.52, True),
                 "BL": (0.54, 0.9, 0.56, 0.52, False), "BR": (-0.54, 0.9, 0.56, 0.52, False)},
                hip_z=KEEL_Z - 0.06, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.14, -0.1), splay=10.0,
                foot_yaw=8.0)
_STAND = LEGS.stand(-0.18, 0.94)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head° — кивок горлышка вниз, cork — (выход вперёд, подъём, наклон°), palm — (наклон
# вперёд°, вбок°), lids — доля закрытия, look — взгляд, fx — брызги, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": 0.0, "cork": (0.0, 0.0, 0.0), "palm": (0.0, 6.0),
             "lids": 0.12, "look": (0.0, -0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 2.0, "head": 2.0, "cork": (0.03, 0.02, 8.0), "palm": (-14.0, 4.0),
              "lids": 0.12, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.66, 14.0), "BL": ("ik", 1.04, 6.0), "FL": ("ik", 0.12, -26.0),
                       "BR": ("ik", 1.4, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -2.0, "head": -2.0, "cork": (0.06, 0.04, -6.0),
              "palm": (10.0, -6.0), "lids": 0.12, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.18, 0.0), "BL": ("ik", 0.94, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: пробка выстрелила, горлышко чуть вверх, пальма кланяется, глаза настежь — брызги из горлышка
    "gag": {"lift": 0.04, "pitch": -3.0, "roll": 0.0, "head": -10.0, "cork": (0.42, 0.16, 30.0), "palm": (16.0, 8.0),
            "lids": 0.0, "look": (0.0, 0.1), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


def _oct(r, cx=0.0, cz=BC):
    return C.ngon(cx, cz, r, 12)


def _below(pts, zw):
    """Часть многоугольника ниже z = zw (вода в нижней половине бутылки)."""
    out = []
    for i in range(len(pts)):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % len(pts)]
        if z0 <= zw:
            out.append((x0, z0))
        if (z0 - zw) * (z1 - zw) < 0:
            t = (zw - z0) / (z1 - z0)
            out.append((x0 + t * (x1 - x0), zw))
    return out


# ── Корпус: люлька, стекло, остров ────────────────────────────────────────────────────────────────────────────


def _body(a):
    # люлька: два седла поперёк и брус вдоль
    for y in (-0.14, 0.9):
        a.prism("wood", [(-0.62, KEEL_Z - 0.1), (0.62, KEEL_Z - 0.1), (0.66, KEEL_Z + 0.22), (0.42, KEEL_Z + 0.12),
                         (-0.42, KEEL_Z + 0.12), (-0.66, KEEL_Z + 0.22)], y - 0.12, y + 0.12, axis="y")
        a.box("rope", -0.64, 0.64, y - 0.13, y + 0.13, KEEL_Z - 0.02, KEEL_Z + 0.02, bevel=0)
    a.box("woodD", -0.16, 0.16, -0.26, 1.02, KEEL_Z - 0.1, KEEL_Z - 0.02, bevel=0)
    # вода и песок внутри (их видно между рёбрами)
    zw = BC - 0.2  # уровень воды
    a.prism("water", _below(_oct(R - 0.06), zw), YF + 0.04, YR - 0.04, axis="y")
    for y in (-0.1, 0.36, 0.82):  # гребни волн
        a.box("waterL", -R + 0.14, R - 0.14, y, y + 0.14, zw - 0.02, zw + 0.03, bevel=0)
    C.blob(a, "sand", (0.0, 0.44, zw), 0.5, 0.56, 0.2, n=4, z0=zw - 0.04)
    C.blob(a, "sandD", (0.2, 0.8, zw), 0.26, 0.24, 0.12, n=3, z0=zw - 0.04)
    # маяк: красно-белые ярусы и крыша (сзади справа)
    lx, ly = -0.24, 0.78
    for i in range(4):
        z0, z1 = zw + 0.08 + 0.13 * i, zw + 0.21 + 0.13 * i
        a.prism("lhR" if i % 2 == 0 else "lhW", C.ngon(lx, ly, 0.11 - 0.012 * i, 8), z0, z1, bevel=0)
    zt = zw + 0.6
    a.prism("lhW", C.ngon(lx, ly, 0.07, 8), zt, zt + 0.08, bevel=0)
    a.prism("lhR", C.ngon(lx, ly, 0.095, 8), zt + 0.08, zt + 0.12, bevel=0)
    a.prism("lhR", C.ngon(lx, ly, 0.05, 8), zt + 0.12, zt + 0.19, bevel=0)
    # толстое дно и пробка-плечо спереди (горлышко крепится к нему)
    a.prism("glassD", _oct(R), YR - 0.05, YR + 0.03, axis="y")
    a.prism("glass", _oct(R - 0.26), YR + 0.02, YR + 0.06, axis="y")  # «пунт» дна
    a.prism("glassD", _oct(R - 0.02), YF - 0.04, YF + 0.06, axis="y")
    # рёбра стекла: шесть вдоль (через вершину) и три кольца поперёк — между ними видно остров
    pts = _oct(R)
    for x, z in pts[::2]:
        C.bar(a, "glass", (x, YF, z), (x, YR, z), 0.05, 0.05, bevel=0)
    for y in (0.38,):
        for i in range(len(pts)):
            (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % len(pts)]
            C.bar(a, "glass", (x0, y, z0), (x1, y, z1), 0.05, 0.05, bevel=0)
    # блики: полосы на верхних рёбрах
    for x, z in pts[::2]:
        if z > BC + 0.3:
            C.bar(a, "glassL", (x, YF + 0.2, z + 0.03), (x, YF + 0.9, z + 0.03), 0.035, 0.02, bevel=0)


# ── Плечо и горлышко, веки, пробка, пальма ────────────────────────────────────────────────────────────────────


def _head(a, p):
    # плечо сужается к горлышку (толстое стекло, сплошное)
    for i, r in enumerate((R - 0.06, R - 0.18, R - 0.32, R - 0.46)):  # плечо — ступенями к горлышку
        y1 = YF + 0.02 - 0.11 * i
        a.prism("glassD" if i == 0 else "glass", _oct(r), y1 - 0.13, y1, axis="y")
    a.prism("glass", _oct(NECK_R), NECK_Y1, NECK_Y0 + 0.04, axis="y")
    a.prism("glassD", _oct(NECK_R + 0.05), NECK_Y1 - 0.02, NECK_Y1 + 0.08, axis="y")  # венчик
    a.prism("dark", _oct(NECK_R - 0.08), NECK_Y1 - 0.03, NECK_Y1 + 0.1, axis="y")  # глубина рта
    C.bar(a, "glassL", (NECK_R - 0.04, NECK_Y0, BC + NECK_R - 0.02), (NECK_R - 0.04, NECK_Y1 + 0.1,
                                                                        BC + NECK_R - 0.02), 0.04, 0.02, bevel=0)
    # глаза на плече по бокам горлышка
    for s in (1, -1):
        x = s * EYE_DX
        C.disc(a, "dark", x, EYE_Z, EYE_R + 0.035, EYE_Y + 0.02, EYE_Y + 0.05, n=12, axis="y", bevel=0)  # обводка
        C.round_eye(a, (x, EYE_Y, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.12 - 0.07, x + s * 0.12 + 0.07, EYE_Y - 0.04, EYE_Y + 0.0, EYE_Z - EYE_R - 0.08,
              EYE_Z - EYE_R - 0.03, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): голубые стеклянные полоски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("glassD", x - EYE_R - 0.03, x + EYE_R + 0.03, EYE_Y - 0.1, EYE_Y - 0.04, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, EYE_Y - 0.11, EYE_Y - 0.08, top - h - 0.02, top - h,
              bevel=0)


def _cork(a):
    """Пробка в осях горлышка: хвостик в горлышке, шляпка торчит вперёд по −y."""
    a.prism("cork", C.ngon(0.0, 0.0, NECK_R - 0.07, 8), 0.0, 0.14, axis="y", bevel=0)
    a.prism("cork", C.ngon(0.0, 0.0, NECK_R - 0.03, 8), -0.14, 0.0, axis="y")
    a.prism("corkD", C.ngon(0.0, 0.0, NECK_R - 0.1, 8), -0.17, -0.13, axis="y", bevel=0)


def _palm(a):
    """Пальма в осях верха острова: изогнутый ствол и шесть листьев-лопастей."""
    pts = [(0.0, 0.0, -0.06), (0.06, 0.0, 0.28), (0.14, 0.0, 0.6)]  # круг 2: пальма крупнее
    for i in range(len(pts) - 1):
        C.bar(a, "trunk", pts[i], pts[i + 1], 0.09 - 0.01 * i, 0.09 - 0.01 * i, bevel=0)
        a.box("sandD", pts[i + 1][0] - 0.055, pts[i + 1][0] + 0.055, -0.055, 0.055, pts[i + 1][2] - 0.02,
              pts[i + 1][2] + 0.02, bevel=0)
    top = Vector((0.14, 0.0, 0.62))
    C.ball(a, "trunk", tuple(top), 0.06, n=2)
    for i in range(6):
        ang = math.radians(i * 60 + 15)
        m = Matrix.Translation(top) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(22), 4, "Y")
        a.prism("leaf", [(0.0, -0.07), (0.24, -0.11), (0.56, -0.04), (0.24, 0.06)], -0.025, 0.025, axis="y",
                bevel=0, matrix=m)
        a.box("leafD", 0.02, 0.5, -0.03, 0.03, -0.055, -0.02, bevel=0, matrix=m)
    for s in (1, -1):
        C.ball(a, "trunk", (0.14 + s * 0.05, -0.04, 0.55), 0.045, n=2)  # кокосы


# ── Ножки люльки ──────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("woodD", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.05), -0.13, 0.06, bevel=0)
    a.prism("wood", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.035), -length + 0.04, -0.11, bevel=0)
    a.prism("rope", S.octagon(-0.115, 0.115, -0.115, 0.115, 0.04), -length * 0.55, -length * 0.42, bevel=0)
    C.disc(a, "woodD", -length, 0.0, 0.11, -0.11, 0.11, n=8, axis="x", bevel=0)  # колено: сгиб не раскрывается


def _lower(a, length, front):
    a.prism("wood", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.03), -length + 0.06, 0.02, bevel=0)


def _shell_foot(a, front):
    """Ступня — розовая ракушка-гребешок; низ — на z = −0.14."""
    C.ball(a, "shellD", (0.0, 0.0, 0.0), 0.08, n=2)
    a.prism("shell", [(-0.14, 0.1), (0.14, 0.1), (0.18, -0.06), (0.1, -0.2), (-0.1, -0.2), (-0.18, -0.06)],
            -0.14, -0.06)
    for x in (-0.08, 0.0, 0.08):
        a.box("shellD", x - 0.015, x + 0.015, -0.2, 0.08, -0.065, -0.045, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Брызги воды из горлышка (не часть модели)."""
    for i in range(9):
        ang = math.radians(i * 40 + 10)
        x = math.cos(ang) * (0.3 + 0.08 * (i % 3))
        z = BC + 0.2 + math.sin(ang) * 0.35 + 0.1 * (i % 2)
        y = -1.8 - 0.12 * (i % 3)
        w = 0.06 if i % 2 else 0.045
        a.box("fx" if i % 3 else "fx2", x - w, x + w, y - w, y + w, z - w, z + w, bevel=0,
              matrix=C.tilt((x, y, z), "Y", 45))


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
    mh = mb @ C.tilt(HEAD_P, "X", p["head"])
    add("Head", g @ mh, _head, p)
    add("Lids", g @ mh, _lids, p["lids"])
    out, up, ang = p["cork"]
    add("Cork", g @ mh @ Matrix.Translation(CORK_P + Vector((0.0, -out, up))) @ KIT.rx(-ang), _cork)
    fwd, side = p["palm"]
    add("Palm", g @ mb @ Matrix.Translation(PALM_P) @ Matrix.Rotation(math.radians(side), 4, "Y")
        @ KIT.rx(-fwd), _palm)
    joints = LEGS.add(add, g, chains, _upper, _lower, _shell_foot)
    if p["fx"]:
        add("Fx", g @ mb, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Горлышко — голова (кивок); пробка выскакивает (sway: в жесте — сдвиг вперёд); пальма качается (sway).
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Cork": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Palm": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
