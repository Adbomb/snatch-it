"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D96): «Поющий граммофон» (SingingGramophone, Epic, новая находка) —
четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (D96: вместо «Портативного дракона», который уходит в Замок): старый граммофон с Барахолки ожил — деревянный
ящик шагает на четырёх гнутых ножках, пластинка крутится на крышке, а рупор-цветок стал головой: в раструбе —
морда, горло рупора — круглый рот «О». Признак Epic (D91, D95) — одна золотая деталь: рупор (жёлтое золото с
бликами); ящик — дерево, пластинка — чёрная, тонарм — серый.
id не Gramophone: он занят прежним предметом коллекции (art, legacy).
Гэг «ля-ля!»: рупор запрокинут, пластинка и ручка-завод крутятся, глаза блаженно прикрыты — вокруг разлетаются
искорки-ноты (объект Fx, эффект игры, в модель не идёт).
Части: Body (ящик), Head (рупор с мордой), Lids, Record, Tonearm, Crank + ноги 4 × 3 = 18.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "SingingGramophone"
NAME_RU = "Поющий граммофон"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D96, новая находка вместо Портативного дракона): старый граммофон с Барахолки сам стал существом — ящик "
    "шагает, рупор-цветок — голова. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: деревянный ящик на четырёх гнутых ножках, сверху чёрная пластинка, сзади поднимается золотой рупор и "
    "раскрывается вперёд цветком над пластинкой.",
    "Морда и эмоция: певец — глаза в раструбе рупора, веки — часть Lids; горло рупора — круглый рот «О» (поёт), "
    "зубов нет; щёки румяные. Пластинка (Record) и ручка-завод (Crank) крутятся, тонарм (Tonearm) качается.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): гнутые деревянные ножки с тёмным кольцом, ступни — деревянные шарики.",
    "Бег: топочет, рупор покачивается, пластинка крутится. run_a — контакт, run_b — перенос.",
    "Гэг «ля-ля!» (поза gag; движутся Head, Lids, Record, Crank, Tonearm): рупор запрокинут, пластинка и завод "
    "крутятся, глаза блаженно прикрыты — искорки-ноты (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam в раструбе между глазами. POV_PITCH 10°, POV_LENS 14 мм.",
    "Цвет: тёплое дерево с кольцами D39, тёмная окантовка, пластинка чёрная с красной серединкой без надписей, "
    "тонарм серый. Признак Epic — одна золотая деталь: рупор (жёлтое золото с бликами). Свечения нет.",
    "Модерация и оригинальность: надписей, марок, этикеток и собачек-логотипов нет; граммофон — общий образ, свой: "
    "рупор-голова с мордой в раструбе.",
    "Части и родители: Body ← Root; Head (рупор) ← Body; Lids ← Head; Record ← Body; Tonearm ← Body; Crank ← Body; "
    "UpperFL/FR, ThighBL/BR ← Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 18 (в пределе 10–25).",
]
PALETTE = {
    "wood": "8A5530",  # ящик (кольца D39)
    "woodL": "A86A3C",  # филёнки
    "woodD": "4A2C18",  # окантовка, ножки
    "gold": "F2C230",  # рупор — признак Epic
    "goldD": "C8921E",  # кольца рупора
    "goldL": "FFF1A6",  # раструб изнутри, блики
    "vinyl": "1B1426",  # пластинка
    "vinylL": "3A3448",  # бороздки
    "label": "E53935",  # серединка пластинки (без надписей)
    "steel": "8E96A3",  # тонарм, ручка-завод
    "steelD": "4A5160",
    "inside": "3A1C22",  # горло-рот
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FF5FA8",  # искорки-ноты (эффект)
    "fx2": "4FD8F0",
    "fx3": "FFD12E",
}
RINGS = {"wood"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
XW = 0.62  # половина ширины ящика
YF, YR = -0.5, 0.54
ZB, ZT = 0.7, 1.3  # низ и верх ящика
BODY_C = Vector((0.0, 0.0, 1.0))
HEAD_P = Vector((0.0, 0.4, ZT))  # основание рупора сзади на крышке
BELL_Z = 2.06  # ось раструба
HORN_YAW = -30.0  # D97 п.3: рупор повёрнут вбок (от камеры 3/4) — спереди читается рупором, а не медальоном
BELL_Y = -0.52  # передний край раструба
EYE_DX, EYE_Z, EYE_R = 0.21, BELL_Z + 0.15, 0.15
RECORD_P = Vector((0.0, 0.02, ZT + 0.02))
ARM_P = Vector((-0.42, 0.42, ZT + 0.02))
CRANK_P = Vector((XW + 0.02, 0.06, 1.02))
EYE_CAM = (0.0, BELL_Y - 0.16, EYE_Z + 0.02)  # в осях рупора
POV_PITCH = 10.0
POV_LENS = 14.0

LEGS = KIT.Quad({"FL": (0.46, -0.36, 0.34, 0.32, True), "FR": (-0.46, -0.36, 0.34, 0.32, True),
                 "BL": (0.46, 0.38, 0.34, 0.32, False), "BR": (-0.46, 0.38, 0.34, 0.32, False)},
                hip_z=ZB + 0.04, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=12.0, foot_yaw=8.0)
_STAND = LEGS.stand(-0.42, 0.44)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), lids — доля закрытия, spin° — пластинка,
# crank° — завод, arm° — тонарм, look — взгляд, fx — ноты, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "lids": 0.2, "spin": 0.0, "crank": 0.0,
             "arm": 0.0, "look": (0.0, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 3.0, "head": (4.0, 4.0), "lids": 0.2, "spin": 30.0, "crank": 40.0,
              "arm": 6.0, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.72, 14.0), "BL": ("ik", 0.14, 6.0), "FL": ("ik", -0.14, -26.0),
                       "BR": ("ik", 0.72, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -3.0, "head": (-2.0, -4.0), "lids": 0.2, "spin": 60.0,
              "crank": 80.0, "arm": -6.0, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.42, 0.0), "BL": ("ik", 0.44, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: рупор запрокинут, пластинка и завод крутятся, глаза блаженно прикрыты — ноты
    "gag": {"lift": 0.05, "pitch": -3.0, "roll": 0.0, "head": (-14.0, 0.0), "lids": 0.55, "spin": 120.0,
            "crank": 160.0, "arm": 10.0, "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Ящик ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    a.prism("woodD", S.octagon(-XW, XW, YF, YR, 0.06), ZB, ZB + 0.08)
    a.prism("wood", S.octagon(-XW + 0.02, XW - 0.02, YF + 0.02, YR - 0.02, 0.06), ZB + 0.06, ZT - 0.06)
    a.prism("woodD", S.octagon(-XW - 0.03, XW + 0.03, YF - 0.03, YR + 0.03, 0.08), ZT - 0.08, ZT)  # крышка
    # филёнки спереди и по бокам
    a.box("woodL", -XW + 0.14, XW - 0.14, YF - 0.02, YF + 0.02, ZB + 0.16, ZT - 0.16, bevel=0)
    for s in (1, -1):
        x0, x1 = sorted((s * (XW - 0.02), s * (XW + 0.02)))
        a.box("woodL", x0, x1, YF + 0.14, YR - 0.14, ZB + 0.16, ZT - 0.16, bevel=0)
    # диск под пластинкой
    a.prism("woodD", C.ngon(RECORD_P.x, RECORD_P.y, 0.48, 16), ZT - 0.01, ZT + 0.02)


def _record(a):
    """Пластинка в осях оси вращения: чёрный диск, бороздки, красная серединка без надписей."""
    a.prism("vinyl", C.ngon(0.0, 0.0, 0.46, 16), 0.0, 0.04)
    for r in (0.38, 0.3):
        a.prism("vinylL", C.ngon(0.0, 0.0, r, 16), 0.035, 0.045, bevel=0)
        a.prism("vinyl", C.ngon(0.0, 0.0, r - 0.025, 16), 0.04, 0.05, bevel=0)
    a.prism("label", C.ngon(0.0, 0.0, 0.14, 12), 0.04, 0.06, bevel=0)
    a.prism("steel", C.ngon(0.0, 0.0, 0.025, 6), 0.06, 0.12, bevel=0)
    a.box("label", 0.06, 0.12, -0.02, 0.02, 0.055, 0.065, bevel=0)  # метка — видно, что крутится


def _tonearm(a):
    """Тонарм в осях стойки: колонка, изогнутая трубка к пластинке, головка."""
    a.prism("steelD", C.ngon(0.0, 0.0, 0.07, 8), 0.0, 0.14, bevel=0)
    C.bar(a, "steel", (0.0, 0.0, 0.12), (0.18, -0.24, 0.12), 0.04, 0.04, bevel=0)
    C.bar(a, "steel", (0.18, -0.24, 0.12), (0.26, -0.44, 0.1), 0.04, 0.04, bevel=0)
    a.box("steelD", 0.21, 0.31, -0.52, -0.4, 0.06, 0.12, bevel=0)


def _crank(a):
    """Ручка-завод в осях втулки на боку: колено наружу и деревянная рукоятка."""
    C.disc(a, "steelD", 0.0, 0.0, 0.06, 0.0, 0.06, n=8, axis="x", bevel=0)
    C.bar(a, "steel", (0.04, 0.0, 0.0), (0.1, 0.0, 0.0), 0.05, 0.05, bevel=0)
    C.bar(a, "steel", (0.1, 0.0, 0.0), (0.1, 0.0, -0.22), 0.05, 0.05, bevel=0)
    a.box("woodD", 0.08, 0.24, -0.05, 0.05, -0.27, -0.17, bevel=0)


# ── Рупор-голова ──────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    # трубка: вверх от крышки, колено, вперёд к раструбу
    a.prism("goldD", C.ngon(HEAD_P.x, HEAD_P.y, 0.13, 10), ZT - 0.02, ZT + 0.06)
    a.prism("gold", C.ngon(HEAD_P.x, HEAD_P.y, 0.09, 10), ZT + 0.04, BELL_Z - 0.12)
    C.ball(a, "gold", (0.0, HEAD_P.y, BELL_Z - 0.1), 0.13, n=3)
    for i, (y0, y1, r) in enumerate(((HEAD_P.y, 0.14, 0.12), (0.16, -0.04, 0.17), (-0.02, -0.18, 0.25),
                                     (-0.16, -0.3, 0.36), (-0.28, -0.42, 0.48))):
        a.prism("gold" if i % 2 == 0 else "goldD", C.ngon(0.0, BELL_Z - 0.06 * (i == 0), r, 12), y1, y0, axis="y")
    # раструб: широкий золотой обод-кольцо (16 звеньев), внутри — тёмное кольцо глубины конуса
    for i in range(16):
        deg = i * 22.5
        ang = math.radians(deg)
        x, z = math.cos(ang) * 0.6, BELL_Z + math.sin(ang) * 0.6
        rot = C.tilt((x, BELL_Y, z), "Y", -deg)
        a.box("gold", x - 0.06, x + 0.06, BELL_Y, BELL_Y + 0.14, z - 0.13, z + 0.13, bevel=0, matrix=rot)
        if 2 <= i <= 6:  # блик сверху-слева
            a.box("goldL", x - 0.015, x + 0.015, BELL_Y - 0.01, BELL_Y + 0.02, z - 0.1, z + 0.1, bevel=0, matrix=rot)
    a.prism("goldD", C.ngon(0.0, BELL_Z, 0.57, 16), BELL_Y + 0.08, BELL_Y + 0.13, axis="y")
    # морда в раструбе: светлое «лицо», горло-рот «О», глаза, щёки
    a.prism("goldL", C.ngon(0.0, BELL_Z, 0.47, 16), BELL_Y + 0.06, BELL_Y + 0.11, axis="y")
    a.prism("inside", C.ngon(0.0, BELL_Z - 0.16, 0.15, 12), BELL_Y + 0.04, BELL_Y + 0.12, axis="y")
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, BELL_Y + 0.04, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.12 - 0.06, x + s * 0.12 + 0.06, BELL_Y + 0.03, BELL_Y + 0.06, EYE_Z - 0.24,
              EYE_Z - 0.19, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): золотые полоски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("gold", x - EYE_R - 0.03, x + EYE_R + 0.03, BELL_Y - 0.06, BELL_Y, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, BELL_Y - 0.07, BELL_Y - 0.04, top - h - 0.02, top - h,
              bevel=0)


# ── Гнутые ножки ──────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("woodD", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.04), -0.12, 0.06, bevel=0)
    a.prism("wood", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), -length + 0.04, -0.1, bevel=0)
    a.prism("woodD", S.octagon(-0.105, 0.105, -0.105, 0.105, 0.035), -length * 0.55, -length * 0.42, bevel=0)
    C.disc(a, "woodD", -length, 0.0, 0.1, -0.1, 0.1, n=8, axis="x", bevel=0)  # колено: сгиб не раскрывается


def _lower(a, length, front):
    a.prism("wood", S.octagon(-0.075, 0.075, -0.075, 0.075, 0.025), -length + 0.06, 0.02, bevel=0)


def _ball_foot(a, front):
    """Ступня — деревянный шарик; низ — на z = −0.14."""
    C.ball(a, "woodL", (0.0, -0.02, -0.02), 0.13, n=3)
    a.prism("woodD", S.octagon(-0.09, 0.09, -0.11, 0.07, 0.03), -0.14, -0.1, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Искорки-ноты вокруг рупора (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(11):
        ang = math.radians(i * 33 + 5)
        r = 0.95 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, BELL_Z + 0.3 + math.sin(ang) * r * 0.7
        w = 0.07 if i % 2 else 0.05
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
    nod, yaw = p["head"]
    mh = mb @ C.tilt(HEAD_P, "Z", yaw + HORN_YAW) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head, p)
    add("Lids", g @ mh, _lids, p["lids"])
    add("Record", g @ mb @ Matrix.Translation(RECORD_P) @ Matrix.Rotation(math.radians(p["spin"]), 4, "Z"), _record)
    add("Tonearm", g @ mb @ Matrix.Translation(ARM_P) @ Matrix.Rotation(math.radians(p["arm"]), 4, "Z"), _tonearm)
    add("Crank", g @ mb @ Matrix.Translation(CRANK_P) @ KIT.rx(p["crank"]), _crank)
    joints = LEGS.add(add, g, chains, _upper, _lower, _ball_foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Рупор — голова; пластинка и завод — колёса (ось — clips_rig SPIN «SingingGramophone.Record» / «.Crank»).
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Record": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tonearm": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Crank": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
