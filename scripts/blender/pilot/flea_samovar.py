"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D96): «Самовар» (Samovar, Epic, новая находка) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (D96: вместо «Космического шлема», который уходит в Космопорт): медный самовар с Барахолки ожил — пузатая
урна и есть тело с мордой на боку, краник — нос, ручки по бокам — уши, фарфоровый чайничек на конфорке — шапка,
четыре гнутые ножки шагают. Признак Epic (D91, D95) — одна золотая деталь: корона-конфорка (жёлтое золото с бликами),
остальное — медь, фарфор и дерево.
Гэг «чай готов!»: чайничек подпрыгивает, ручки-уши взлетают, рот раскрыт, глаза довольно щурятся — из трубы и
носика валит пар (объект Fx, эффект игры, в модель не идёт).
Части: Body (урна с мордой и краником), Head (труба с короной), Teapot, Lids, Jaw, HandleL/R + ноги 4 × 3 = 19.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "Samovar"
NAME_RU = "Самовар"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D96, новая находка вместо Космического шлема): медный самовар с Барахолки сам стал существом — урна и "
    "есть тело, морда на боку. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: пузатая медная урна на четырёх гнутых ножках, по бокам ручки-уши, сверху труба с золотой короной и "
    "белый чайничек в синий горошек.",
    "Морда и эмоция: радушная — глаза на плече урны, веки — часть Lids; краник — нос, под ним рот (Jaw) с розовым "
    "языком, зубов нет; щёки румяные.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): медные гнутые ножки с тёмным кольцом, ступни — медные шарики.",
    "Бег: переваливается, чайничек подпрыгивает, ручки-уши хлопают. run_a — контакт, run_b — перенос.",
    "Гэг «чай готов!» (поза gag; движутся Head, Teapot, Jaw, Lids, HandleL/R): чайничек подпрыгивает, ручки "
    "взлетают, глаза щурятся — пар из трубы и носика (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam на плече урны между глазами. POV_PITCH 10°, POV_LENS 14 мм.",
    "Цвет: медь с кольцами D39 и светлыми поясками, тёмное дерево ручек, фарфор белый в синий горошек. Признак "
    "Epic — одна золотая деталь: корона-конфорка (жёлтое золото с бликами). Свечения нет.",
    "Модерация и оригинальность: надписей, гербов, медалей и клейм нет; самовар — общий образ, свой: урна-существо "
    "с краником-носом и чайничком-шапкой.",
    "Части и родители: Body ← Root; Head (труба с короной) ← Body; Teapot ← Head; Lids ← Body; Jaw ← Body; "
    "HandleL/R ← Body; UpperFL/FR, ThighBL/BR ← Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 19.",
]
PALETTE = {
    "copper": "B85A32",  # урна — медь (кольца D39)
    "copperL": "D9824A",  # пояски, блики меди
    "copperD": "7A3418",  # тени, кран
    "gold": "F2C230",  # корона — признак Epic
    "goldD": "C8921E",  # грани короны
    "goldL": "FFF1A6",  # блики золота
    "porc": "F4F6FA",  # фарфор чайничка
    "blue": "2F5BD8",  # горошек
    "wood": "3A2418",  # ручки
    "inside": "3A1C22",  # рот
    "tongue": "F07A9A",  # язык
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FFFFFF",  # пар (эффект)
}
RINGS = {"copper"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
ZB = 0.62  # низ урны
# круг 1: была бочка — теперь силуэт самовара: ножка, пузо, плечо, горловина
TIERS = ((ZB + 0.06, ZB + 0.24, 0.3), (ZB + 0.22, ZB + 0.42, 0.56), (ZB + 0.4, ZB + 0.96, 0.76),
         (ZB + 0.94, ZB + 1.14, 0.64), (ZB + 1.12, ZB + 1.28, 0.46), (ZB + 1.26, ZB + 1.4, 0.32))
BELLY = 2  # ярус пуза (на нём морда)
ZT = ZB + 1.4  # верх урны
BODY_C = Vector((0.0, 0.0, ZB + 0.7))
HEAD_P = Vector((0.0, 0.0, ZT - 0.04))  # основание трубы
CROWN_Z = ZT + 0.06
TEA_P = Vector((0.0, 0.0, CROWN_Z + 0.04))  # чайничек сидит в короне (зубцы вокруг)
EYE_DX, EYE_Z, EYE_R = 0.28, ZB + 0.8, 0.16
NOSE_Z = ZB + 0.6
JAW_HINGE = Vector((0.0, -0.66, ZB + 0.46))
HANDLE_P = {1: Vector((0.62, 0.0, ZB + 1.04)), -1: Vector((-0.62, 0.0, ZB + 1.04))}
EYE_CAM = (0.0, -0.86, EYE_Z + 0.02)  # в осях корпуса
POV_PITCH = 10.0
POV_LENS = 14.0


def _front(r):
    """Передняя грань яруса (12-гранник): внутренний радиус."""
    return -r * math.cos(math.radians(15))


LEGS = KIT.Quad({"FL": (0.36, -0.32, 0.32, 0.3, True), "FR": (-0.36, -0.32, 0.32, 0.3, True),
                 "BL": (0.36, 0.32, 0.32, 0.3, False), "BR": (-0.36, 0.32, 0.32, 0.3, False)},
                hip_z=ZB + 0.04, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=14.0, foot_yaw=10.0)
_STAND = LEGS.stand(-0.38, 0.38)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head° — кивок трубы, tea — (подскок, наклон°), jaw°, lids — доля закрытия,
# handles° — ручки вверх, look — взгляд, fx — пар, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": 0.0, "tea": (0.0, 4.0), "jaw": 6.0, "lids": 0.15,
             "handles": 0.0, "look": (0.0, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 3.0, "head": 3.0, "tea": (0.04, -8.0), "jaw": 10.0, "lids": 0.15,
              "handles": 16.0, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.66, 14.0), "BL": ("ik", 0.1, 6.0), "FL": ("ik", -0.12, -26.0),
                       "BR": ("ik", 0.64, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -3.0, "head": -2.0, "tea": (0.1, 8.0), "jaw": 14.0, "lids": 0.15,
              "handles": 26.0, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.38, 0.0), "BL": ("ik", 0.38, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: чайничек подпрыгнул, ручки взлетели, рот раскрыт, глаза щурятся — пар
    "gag": {"lift": 0.05, "pitch": -3.0, "roll": 0.0, "head": -4.0, "tea": (0.3, -10.0), "jaw": 30.0, "lids": 0.5,
            "handles": 44.0, "look": (0.0, 0.2), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Урна ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    a.prism("copperD", S.octagon(-0.5, 0.5, -0.5, 0.5, 0.14), ZB - 0.02, ZB + 0.08)  # поддон
    for i, (z0, z1, r) in enumerate(TIERS):
        a.prism("copper", C.ngon(0.0, 0.0, r, 12), z0, z1)
    for z, r in ((ZB + 0.41, 0.77), (ZB + 0.95, 0.77), (ZB + 1.13, 0.65)):  # светлые пояски
        a.prism("copperL", C.ngon(0.0, 0.0, r, 12), z - 0.025, z + 0.025)
    # круг 2: медь читалась глиной — вертикальные блики по бокам пуза и плеча (морда спереди свободна)
    z0, z1, r = TIERS[BELLY]
    for deg in (60, 95, 130, 230, 265, 300):
        ang = math.radians(deg - 90)
        rr = r * math.cos(math.radians(15)) + 0.012
        x, y = math.sin(ang + math.pi / 2) * rr, -math.cos(ang + math.pi / 2) * rr
        a.box("copperL", x - 0.035, x + 0.035, y - 0.035, y + 0.035, z0 + 0.08, z1 - 0.08, bevel=0,
              matrix=C.tilt((x, y, 0.0), "Z", deg))
    # морда на пузе: глаза, щёки
    yf = _front(TIERS[BELLY][2])
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, yf - 0.03, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        # щёки — на косой грани 12-гранника (прямо — висели над ней)
        cx = x + s * 0.14
        cy = yf + (abs(cx) - TIERS[BELLY][2] * math.sin(math.radians(15))) * math.tan(math.radians(30))
        a.box("cheek", cx - 0.07, cx + 0.07, cy - 0.03, cy + 0.02, EYE_Z - 0.26, EYE_Z - 0.21, bevel=0,
              matrix=C.tilt((cx, cy, EYE_Z), "Z", s * 30))
    # краник-нос: трубка вперёд и вниз, вентиль сверху
    yb = yf
    C.bar(a, "copperD", (0.0, yb + 0.06, NOSE_Z), (0.0, yb - 0.3, NOSE_Z - 0.02), 0.14, 0.14, bevel=0)
    C.bar(a, "copperD", (0.0, yb - 0.28, NOSE_Z), (0.0, yb - 0.34, NOSE_Z - 0.16), 0.12, 0.12, bevel=0)
    a.box("copperL", -0.12, 0.12, yb - 0.24, yb - 0.14, NOSE_Z + 0.08, NOSE_Z + 0.13, bevel=0)  # вентиль-«бабочка»
    a.box("copperD", -0.025, 0.025, yb - 0.21, yb - 0.17, NOSE_Z + 0.03, NOSE_Z + 0.09, bevel=0)
    # рот под краником
    a.box("inside", -0.17, 0.17, yb - 0.03, yb + 0.14, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.06, bevel=0)
    # гнёзда ручек по бокам
    for s in (1, -1):
        x0, x1 = sorted((s * 0.56, s * 0.7))
        a.box("copperD", x0, x1, -0.1, 0.1, ZB + 0.98, ZB + 1.1, bevel=0)


def _head(a):
    """Труба с золотой короной-конфоркой в осях корпуса."""
    a.prism("copperD", C.ngon(0.0, 0.0, 0.34, 12), ZT - 0.06, ZT + 0.0)
    # корона-конфорка (круг 1: ниже и тоньше — спереди читалась жёлтой головой): обод, восемь зубцов, блики
    a.prism("goldD", C.ngon(0.0, 0.0, 0.38, 12), CROWN_Z - 0.06, CROWN_Z + 0.0)
    a.prism("gold", C.ngon(0.0, 0.0, 0.36, 12), CROWN_Z, CROWN_Z + 0.06)
    for i in range(8):
        ang = math.radians(i * 45 + 22.5)
        x, y = math.cos(ang) * 0.34, math.sin(ang) * 0.34
        a.prism("gold", C.ngon(x, y, 0.05, 6), CROWN_Z + 0.04, CROWN_Z + 0.14, bevel=0)
        C.ball(a, "goldL", (x, y, CROWN_Z + 0.16), 0.04, n=2)
    a.box("goldL", -0.26, 0.26, -0.37, -0.35, CROWN_Z + 0.02, CROWN_Z + 0.04, bevel=0)


def _teapot(a):
    """Фарфоровый чайничек в синий горошек в осях донца (носик вперёд)."""
    C.blob(a, "porc", (0.0, 0.0, 0.2), 0.3, 0.3, 0.22, n=4, z0=0.0)
    a.prism("porc", C.ngon(0.0, 0.0, 0.18, 10), 0.36, 0.42)
    C.ball(a, "blue", (0.0, 0.0, 0.47), 0.06, n=2)  # шишечка крышки
    C.bar(a, "porc", (0.0, -0.24, 0.16), (0.0, -0.44, 0.32), 0.08, 0.08, bevel=0)  # носик
    C.bar(a, "porc", (0.0, 0.26, 0.3), (0.0, 0.4, 0.22), 0.06, 0.06, bevel=0)  # ручка
    C.bar(a, "porc", (0.0, 0.4, 0.22), (0.0, 0.26, 0.1), 0.06, 0.06, bevel=0)
    for i in range(8):
        ang = math.radians(i * 45 + 20)
        z = 0.14 + 0.1 * (i % 2)
        r = 0.29 if i % 2 == 0 else 0.27
        C.ball(a, "blue", (math.cos(ang) * r, math.sin(ang) * r, z), 0.04, n=2)


def _lids(a, k):
    """Веки (часть Lids): медные полоски сверху глаз; k — доля закрытия."""
    yf = _front(TIERS[3][2]) - 0.03
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("copperL", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.08, yf - 0.02, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.09, yf - 0.06, top - h - 0.02, top - h, bevel=0)


def _jaw(a):
    """Нижняя губа в осях шарнира: медная пластина и розовый язык."""
    a.box("inside", -0.15, 0.15, -0.06, 0.12, -0.04, 0.04, bevel=0)  # глубина рта до шарнира
    a.box("copperL", -0.19, 0.19, -0.14, 0.06, -0.12, -0.04, bevel=0)
    a.box("tongue", -0.11, 0.11, -0.1, 0.04, -0.05, -0.02, bevel=0)


def _handle(a, s):
    """Ручка-ухо в осях гнезда: медная скоба наружу и вниз, тёмная деревянная рукоять."""
    pts = [(0.0, 0.0, 0.0), (s * 0.3, 0.0, 0.06), (s * 0.44, 0.0, -0.1), (s * 0.44, 0.0, -0.4),
           (s * 0.26, 0.0, -0.52)]
    for i in range(len(pts) - 1):
        C.bar(a, "copperD", pts[i], pts[i + 1], 0.07, 0.07, bevel=0)
    x0, x1 = sorted((s * 0.38, s * 0.5))
    a.box("wood", x0, x1, -0.08, 0.08, -0.38, -0.1, bevel=0)


# ── Гнутые ножки ──────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("copperD", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.04), -0.12, 0.06, bevel=0)
    a.prism("copper", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), -length + 0.04, -0.1, bevel=0)
    a.prism("wood", S.octagon(-0.105, 0.105, -0.105, 0.105, 0.035), -length * 0.55, -length * 0.42, bevel=0)
    C.disc(a, "copperD", -length, 0.0, 0.1, -0.1, 0.1, n=8, axis="x", bevel=0)  # колено: сгиб не раскрывается


def _lower(a, length, front):
    a.prism("copper", S.octagon(-0.075, 0.075, -0.075, 0.075, 0.025), -length + 0.06, 0.02, bevel=0)


def _ball_foot(a, front):
    """Ступня — медный шарик с завитком-пяткой; низ — на z = −0.14."""
    C.ball(a, "copperL", (0.0, -0.02, -0.02), 0.13, n=3)
    a.prism("copperD", S.octagon(-0.09, 0.09, -0.11, 0.07, 0.03), -0.14, -0.1, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Клубы пара над чайничком и у носика (не часть модели)."""
    for x, y, z, r in ((0.0, 0.0, 3.05, 0.22), (0.24, 0.1, 3.3, 0.17), (-0.2, 0.06, 3.42, 0.14),
                       (-0.62, 0.0, 2.72, 0.16), (-0.78, 0.0, 2.92, 0.12)):
        C.ball(a, "fx", (x, y, z), r, n=3)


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
    mh = mb @ C.tilt(HEAD_P, "X", p["head"])
    add("Head", g @ mh, _head)
    hop, tilt = p["tea"]
    add("Teapot", g @ mh @ Matrix.Translation(TEA_P + Vector((0.0, 0.0, hop))) @ Matrix.Rotation(
        math.radians(tilt), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "Z"), _teapot)  # носик вбок
    add("Lids", g @ mb, _lids, p["lids"])
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    for nm, s in (("HandleL", 1), ("HandleR", -1)):
        add(nm, g @ mb @ Matrix.Translation(HANDLE_P[s]) @ Matrix.Rotation(math.radians(-s * p["handles"]), 4, "Y"),
            _handle, s)
    joints = LEGS.add(add, g, chains, _upper, _lower, _ball_foot)
    if p["fx"]:
        add("Fx", g @ mb, _fx)
    return KIT.finish(arts, col, EYE_CAM, mb, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Глаза на урне (eye_part Body); труба — голова (кивок); чайничек качается (sway); ручки — уши (ось — вперёд).
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Teapot": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Body", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Jaw": ("Body", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "HandleL": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "HandleR": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
    "hinge": {"HandleL": (0.0, 0.0, 1.0), "HandleR": (0.0, 0.0, 1.0)},
}
