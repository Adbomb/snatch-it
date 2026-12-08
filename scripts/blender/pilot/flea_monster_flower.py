"""Концепт Э3, зона 2 «Барахолка», пачка 3 (D94, D96): «Цветок-монстр» (MonsterFlower, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (docs/MONSTER_PLAN.md §4: «цветок в горшке, горшок — штаны, 2 ноги-корня»): комнатный тюльпан в
терракотовом горшке с Барахолки ожил — горшок и есть туловище-«штаны», из дна выросли две ноги-корня, на стебле —
пухлый малиновый бутон-голова с мордой, по бокам — два лепестка, на стебле — два листа.
Гэг «расцвёл!»: лепестки распахиваются, листья вскинуты, рот «О!» — из бутона пыхает жёлтое облачко пыльцы
(объект Fx, эффект игры, в модель не идёт).
Части: Body, Head, Jaw, Lids, PetalL, PetalR, LeafL, LeafR + ноги 2 × 3 = 14.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "MonsterFlower"
NAME_RU = "Цветок-монстр"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): комнатный тюльпан в горшке с Барахолки сам стал существом — горшок и есть "
    "туловище, бутон — голова, корни — ноги. Не человек и не зверь: рук, шерсти и одежды нет.",
    "Силуэт: терракотовый горшок-«штаны» с жёлтым ободком на двух ногах-корнях, из него — стебель с пухлым "
    "малиновым бутоном-тюльпаном; по бокам бутона — два лепестка, на стебле — два листа.",
    "Морда и эмоция: застенчивый мечтатель — глаза на бутоне, веки — часть Lids, маленький рот (Jaw — нижняя "
    "губа), розовые щёчки; лепестки прикрывают щёки, как ладошки.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot: узловатые корни, стопа — три растопыренных корешка; "
    "колено вперёд; ноги ≈ 0.3 роста.",
    "Бег: семенит, горшок качается, бутон кивает, листья машут. run_a — контакт, run_b — перенос.",
    "Гэг «расцвёл!» (поза gag; движутся Head, Jaw, Lids, PetalL/R, LeafL/R): лепестки распахнуты, листья вскинуты, "
    "рот «О!» — жёлтое облачко пыльцы (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam перед глазами на бутоне. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: малиновый бутон с кольцами D39 (цвет прежней находки), зелёные стебель и листья, терракотовый горшок "
    "с жёлтым ободком («золото» Rare — пластик), коричневые корни. Свечения нет.",
    "Модерация и оригинальность: зубов, шипов, черепов, надписей и логотипов нет. Не ромашка с лицом и не "
    "хищное растение с зубами и пятнами — закрытый бутон-тюльпан в горшке на корнях.",
    "Части и родители: Body (горшок и стебель) ← Root; Head ← Body; Jaw, Lids, PetalL, PetalR ← Head; LeafL, "
    "LeafR ← Body; ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin. Всего 14 (в пределе 10–25).",
]
PALETTE = {
    "bloom": "E040A0",  # бутон (кольца D39) — цвет прежней находки
    "bloomD": "B02A7C",  # лепестки снаружи, низ бутона
    "bloomL": "F59AD0",  # край лепестков
    "pot": "C8643C",  # горшок
    "potD": "9A4A2A",  # дно, ступени
    "rim": "F2C230",  # ободок — «золото» Rare (жёлтый пластик)
    "soil": "4A3020",  # земля
    "stem": "5FB34A",  # стебель
    "leaf": "4CA03C",  # листья
    "leafD": "36802C",  # жилки
    "root": "8A5A34",  # корни
    "rootD": "6A4024",  # узлы
    "mouth": "4A1838",  # рот
    "pollen": "FFD12E",  # тычинки
    "cheek": "FFB0D8",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FFE27A",  # пыльца (эффект)
}
RINGS = {"bloom"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
ZP0, ZP1 = 0.98, 1.86  # низ и верх горшка
BODY_C = Vector((0.0, 0.0, 1.42))
HEAD_P = Vector((0.0, 0.0, 2.3))  # верх стебля
HEAD_C = Vector((0.0, -0.02, 2.84))
HW, HD, HH = 0.44, 0.4, 0.62  # полуширина, полуглубина, полувысота бутона (круг 2: выше и уже — яйцо-тюльпан, не кубик)
EYE_DX, EYE_Z, EYE_R = 0.2, HEAD_C.z + 0.06, 0.13
JAW_HINGE = Vector((0.0, HEAD_C.y - HD * 0.86, HEAD_C.z - 0.22))
PETAL_P = {1: Vector((0.34, -0.02, 2.5)), -1: Vector((-0.34, -0.02, 2.5))}  # основание — в бутоне (щель в суставе)
LEAF_P = {1: Vector((0.08, 0.04, 2.08)), -1: Vector((-0.08, 0.04, 2.02))}
EYE_CAM = (0.0, HEAD_C.y - HD - 0.12, EYE_Z + 0.02)  # в осях головы
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.26, 0.04, ZP0 + 0.06), thigh=0.46, shin=0.46,
                 sole=[(-0.3, -0.14), (0.16, -0.14)], toe=(-0.32, -0.1), toe_yaw=14.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, наклон вбок°), jaw°, lids, petals° — раскрытие наружу,
# leaves° — подъём, look — взгляд, fx — пыльца, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (6.0, 6.0), "jaw": 4.0, "lids": 0.06, "petals": 12.0,
             "leaves": 0.0, "look": (0.15, -0.2), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 6.0, "roll": 4.0, "head": (-4.0, 0.0), "jaw": 6.0, "lids": 0.08,
              "petals": 20.0, "leaves": 16.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.4, LEGS.ank + 0.03, 16.0), "L": (0.38, 0.28, -38.0)}},
    "run_b": {"lift": 0.1, "pitch": 3.0, "roll": -4.0, "head": (4.0, 0.0), "jaw": 8.0, "lids": 0.08,
              "petals": 14.0, "leaves": -10.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.24, 0.48, 12.0)}},
    # гэг: лепестки распахнуты, листья вскинуты, рот «О!», глаза настежь — облачко пыльцы над бутоном
    "gag": {"lift": 0.04, "pitch": -4.0, "roll": 0.0, "head": (-8.0, 0.0), "jaw": 26.0, "lids": 0.0,
            "petals": 58.0, "leaves": 22.0, "look": (0.0, 0.2), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Горшок и стебель ──────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # горшок сужается книзу: три яруса
    for z0, z1, r, key in ((ZP0, ZP0 + 0.12, 0.42, "potD"), (ZP0 + 0.1, ZP0 + 0.44, 0.48, "pot"),
                           (ZP0 + 0.42, ZP1 - 0.16, 0.55, "pot")):
        a.prism(key, S.octagon(-r, r, -r, r, r * 0.34), z0, z1)
    # жёлтый ободок и земля
    a.prism("rim", S.octagon(-0.63, 0.63, -0.63, 0.63, 0.21), ZP1 - 0.18, ZP1)
    a.prism("soil", S.octagon(-0.52, 0.52, -0.52, 0.52, 0.17), ZP1 - 0.1, ZP1 + 0.02, bevel=0)
    # ступень-полоска по горшку
    a.prism("potD", S.octagon(-0.5, 0.5, -0.5, 0.5, 0.17), ZP0 + 0.4, ZP0 + 0.46, bevel=0)
    # стебель
    a.prism("stem", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), ZP1 - 0.02, HEAD_P.z + 0.12, bevel=0)


# ── Бутон-голова, рот, веки, лепестки ─────────────────────────────────────────────────────────────────────────


def _head(a, p):
    c = HEAD_C
    # чашечка под бутоном
    a.prism("stem", S.octagon(-0.2, 0.2, -0.2, 0.2, 0.07), HEAD_P.z + 0.06, HEAD_P.z + 0.2, bevel=0)
    C.blob(a, "bloom", tuple(c), HW, HD, HH, n=6, z1=c.z + HH * 0.66)
    # заострённая макушка тюльпана — три зубчика, между ними тычинки
    # круг 1: три высоких зубца спереди читались кошачьими ушами — низкий зубчатый край чашечки по кругу
    for i in range(6):
        t = math.radians(30 + 60 * i)
        x, y = math.cos(t) * 0.26, math.sin(t) * 0.23
        m = C.tilt((x, y, c.z), "Z", math.degrees(t) + 90)
        a.prism("bloomD" if i % 2 else "bloom", [(x - 0.12, c.z + HH * 0.62), (x + 0.12, c.z + HH * 0.62),
                                                  (x, c.z + HH * 0.62 + 0.14)], y - 0.05, y + 0.05, axis="y",
                bevel=0, matrix=m)
    for x in (-0.08, 0.08):
        C.ball(a, "pollen", (x, c.y, c.z + HH * 0.78), 0.06, n=2)
    yf = c.y - HD * 0.88
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, yf, EYE_Z), EYE_R, look=p["look"], pupil=0.6, depth=0.05)
        a.box("cheek", x + s * 0.1 - 0.07, x + s * 0.1 + 0.07, yf - 0.02, yf + 0.02, EYE_Z - 0.2, EYE_Z - 0.14,
              bevel=0)
    a.box("mouth", -0.08, 0.08, yf - 0.02, yf + 0.03, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.02, bevel=0)


def _jaw(a):
    """Нижняя губа бутона (шарнир сверху): тёмный рот и розовая губка."""
    a.box("mouth", -0.08, 0.08, -0.04, 0.02, -0.08, 0.0, bevel=0)
    a.box("mouth", -0.1, 0.1, -0.06, 0.16, -0.1, 0.08, bevel=0)  # глубина рта у шарнира: сгиб не раскрывается
    a.box("bloomL", -0.09, 0.09, -0.06, -0.02, -0.11, -0.07, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): малиновые полоски сверху глаз; k — доля закрытия."""
    yf = HEAD_C.y - HD * 0.88
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("bloom", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.1, yf - 0.04, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.11, yf - 0.08, top - h - 0.02, top - h, bevel=0)


def _petal(a, s):
    """Лепесток в осях основания (наружу — s·x): выпуклая лопасть вверх, светлая кромка."""
    x0, x1 = sorted((0.0, s * 0.12))
    a.prism("bloomD", [(-0.02, -0.26), (0.24, -0.3), (0.62, -0.18), (0.74, 0.0), (0.62, 0.2), (0.24, 0.3),
                       (-0.02, 0.26)], x0, x1, axis="x")
    x0, x1 = sorted((s * 0.1, s * 0.15))
    a.prism("bloomL", [(0.6, -0.14), (0.7, 0.0), (0.6, 0.16), (0.5, 0.0)], x0, x1, axis="x", bevel=0)


def _leaf(a, s):
    """Лист в осях основания на стебле: длинная лопасть наружу-вверх, жилка."""
    m = Matrix.Rotation(math.radians(-s * 30), 4, "Y")  # наружу и вверх
    a.prism("leaf", [(0.0, -0.08), (0.24, -0.16), (0.56, -0.12), (0.76, 0.0), (0.56, 0.12), (0.24, 0.16),
                     (0.0, 0.08)], -0.035, 0.035, axis="z",
            matrix=m @ (Matrix.Scale(-1, 4, Vector((1.0, 0.0, 0.0))) if s < 0 else Matrix.Identity(4)))
    a.box("leafD", 0.06 if s > 0 else -0.66, 0.66 if s > 0 else -0.06, -0.015, 0.015, 0.03, 0.05, bevel=0, matrix=m)


# ── Ноги-корни ────────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    a.prism("potD", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.04), -0.08, 0.06, bevel=0)  # выход из дна
    a.prism("root", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.025), -length + 0.04, -0.06, bevel=0)
    a.prism("rootD", S.octagon(-0.095, 0.095, -0.095, 0.095, 0.03), -length * 0.5 - 0.04, -length * 0.5 + 0.03,
            bevel=0)  # узелок


def _shin(a, length, s):
    a.prism("rootD", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.028), -0.06, 0.06, bevel=0)
    a.prism("root", S.octagon(-0.065, 0.065, -0.065, 0.065, 0.02), -length + 0.04, -0.05, bevel=0)


def _foot(a, s):
    """Стопа-корешки: три растопыренных корешка вперёд и вбок, пятка; низ — на z = −0.14."""
    C.ball(a, "rootD", (0.0, 0.0, -0.02), 0.08, n=3)
    for ang in (-28.0, 0.0, 28.0):
        t = math.radians(ang)
        C.bar(a, "root", (0.0, -0.04, -0.1), (math.sin(t) * 0.26, -0.04 - math.cos(t) * 0.28, -0.1), 0.08, 0.08,
              bevel=0)
    a.box("root", -0.06, 0.06, 0.0, 0.14, -0.14, -0.06, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Жёлтое облачко пыльцы над бутоном (не часть модели)."""
    top = HEAD_C.z + HH + 0.12
    for x, y, z, r in ((0.0, -0.1, top + 0.1, 0.2), (0.26, -0.2, top, 0.14), (-0.26, -0.16, top + 0.02, 0.15),
                       (0.12, -0.3, top + 0.32, 0.12), (-0.14, -0.04, top + 0.34, 0.1)):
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

    add("Body", g @ mb, _body)
    nod, side = p["head"]
    mh = mb @ C.tilt(HEAD_P, "Y", side) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mh, _lids, p["lids"])
    for nm, s in (("PetalL", 1), ("PetalR", -1)):
        # круг 1: знак — наружу (+s), иначе лепесток уходил внутрь бутона
        add(nm, g @ mh @ Matrix.Translation(PETAL_P[s]) @ Matrix.Rotation(math.radians(s * p["petals"]), 4, "Y"),
            _petal, s)
    for nm, s in (("LeafL", 1), ("LeafR", -1)):
        add(nm, g @ mb @ Matrix.Translation(LEAF_P[s]) @ Matrix.Rotation(math.radians(-s * p["leaves"]), 4, "Y"),
            _leaf, s)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g @ mh, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Лепестки — роль ear (раскрываются наружу), листья — роль wing (взмах вбок).
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.14, ("bbox", 0.5, 0.5, 0.5)), None),  # бутон узкий — ось глубже
        "PetalL": ("Head", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "PetalR": ("Head", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "LeafL": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "LeafR": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
