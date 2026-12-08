"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Золотой трон» (GoldenThrone, Legendary) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «смешной царский трон: золото, бархат, огромные камни»): трон с Барахолки ожил — шагает на четырёх
гнутых золотых ножках, высокая спинка с красным бархатом стала головой с мордой, подлокотники хлопают, как уши.
Признак Legendary (D91, D95) — золото и хром: золотой трон и хромовые шары-навершия и заклёпки.
Гэг «трон-трон!» (важничает): спинка запрокинута, подлокотники вскинуты, рот нараспашку — вокруг разлетаются
блёстки-камушки (объект Fx, эффект игры, в модель не идёт).
Части: Body (сиденье с подушкой), Head (спинка), Jaw, Lids, ArmL, ArmR + ноги 4 × 3 = 18.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "GoldenThrone"
NAME_RU = "Золотой трон"
RARITY = "Legendary"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): царский трон с Барахолки сам стал существом — сиденье шагает на гнутых ножках, "
    "спинка — голова с мордой. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: широкое золотое сиденье с красной подушкой, высокая спинка с аркой и тремя огромными камнями, по бокам "
    "подлокотники с хромовыми шарами; четыре гнутые золотые ножки.",
    "Морда и эмоция: важная, но смешная — глаза на бархате спинки, веки — часть Lids; широкий рот (Jaw), зубов нет; "
    "щёки румяные.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): гнутые золотые ножки с кольцами, ступни — золотые шары.",
    "Бег: семенит вперевалку, спинка покачивается, подлокотники хлопают. run_a — контакт, run_b — перенос.",
    "Гэг «трон-трон!» (поза gag; движутся Head, Jaw, Lids, ArmL, ArmR): спинка запрокинута, подлокотники вскинуты, рот "
    "нараспашку — блёстки-камушки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами на спинке. POV_PITCH 10°, POV_LENS 14 мм.",
    "Цвет: золото с кольцами D39 и светлыми бликами, бархат красный, камни — рубин, изумруд, сапфир. Признак Legendary "
    "— золото и хром (шары-навершия, заклёпки). Свечения нет.",
    "Модерация и оригинальность: надписей, гербов и символики нет; трон — общий образ. Свой: трон-зверёк с мордой на "
    "спинке и ушами-подлокотниками.",
    "Части и родители: Body ← Root; Head (спинка) ← Body; Jaw, Lids ← Head; ArmL, ArmR ← Body; UpperFL/FR, ThighBL/BR ← "
    "Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 18 (в пределе 10–25).",
]
PALETTE = {
    "gold": "F2C230",  # трон (цвет прежней находки, кольца D39)
    "goldD": "C8921E",
    "goldL": "FFF1A6",
    "chrome": "AEB9C9",  # навершия, заклёпки — хром Legendary
    "chromeD": "667286",
    "chromeL": "F7FAFD",
    "velvet": "C41E3A",  # бархат
    "velvetD": "8E1228",
    "ruby": "E53950",
    "emerald": "2ECC71",
    "sapphire": "2F6BFF",
    "inside": "3A1C22",
    "tongue": "F07A9A",
    "cheek": "F49AB5",
    "white": "FFFFFF",
    "dark": "1B1426",
    "glint": "FFFFFF",
    "fx": "FFD12E",  # блёстки (эффект)
    "fx2": "E53950",
    "fx3": "2F6BFF",
}
RINGS = {"gold"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
XW = 0.6
YF, YR = -0.5, 0.46
ZB, ZS = 0.72, 1.12  # низ и верх сиденья
BODY_C = Vector((0.0, 0.0, 0.92))
HEAD_P = Vector((0.0, 0.38, ZS))  # низ спинки
BY0, BY1 = 0.28, 0.48  # спинка: перед и зад
BZ1 = 2.5  # верх спинки (без арки)
PY = BY0 - 0.03  # перед бархатной панели
EYE_DX, EYE_Z, EYE_R = 0.2, 2.0, 0.16
JAW_HINGE = Vector((0.0, PY - 0.02, 1.62))
ARM_P = {1: Vector((XW - 0.04, 0.3, ZS + 0.04)), -1: Vector((-XW + 0.04, 0.3, ZS + 0.04))}
EYE_CAM = (0.0, PY - 0.12, EYE_Z + 0.02)  # в осях спинки
POV_PITCH = 10.0
POV_LENS = 14.0

LEGS = KIT.Quad({"FL": (0.44, -0.36, 0.37, 0.345, True), "FR": (-0.44, -0.36, 0.37, 0.345, True),
                 "BL": (0.44, 0.34, 0.37, 0.345, False), "BR": (-0.44, 0.34, 0.37, 0.345, False)},
                hip_z=ZB + 0.04, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=14.0, foot_yaw=8.0)
_STAND = LEGS.stand(-0.4, 0.4)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw°, lids — доля закрытия, arms° — подлокотники
# вверх, look — взгляд, fx — блёстки, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 6.0, "lids": 0.25, "arms": 0.0,
             "look": (0.0, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 4.0, "head": (4.0, 4.0), "jaw": 8.0, "lids": 0.25, "arms": 14.0,
              "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.66, 14.0), "BL": ("ik", 0.12, 6.0), "FL": ("ik", -0.12, -26.0),
                       "BR": ("ik", 0.66, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -4.0, "head": (-2.0, -4.0), "jaw": 10.0, "lids": 0.25,
              "arms": 24.0, "look": (0.0, -0.3), "fx": False,
              "legs": {"FR": ("ik", -0.4, 0.0), "BL": ("ik", 0.4, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: спинка запрокинута, подлокотники вскинуты, рот нараспашку — блёстки
    "gag": {"lift": 0.05, "pitch": -3.0, "roll": 0.0, "head": (-10.0, 0.0), "jaw": 30.0, "lids": 0.0, "arms": 40.0,
            "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Сиденье ───────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    a.prism("goldD", S.octagon(-XW, XW, YF, YR, 0.1), ZB, ZB + 0.08)
    a.prism("gold", S.octagon(-XW + 0.02, XW - 0.02, YF + 0.02, YR - 0.02, 0.1), ZB + 0.06, ZS - 0.06)
    a.prism("goldD", S.octagon(-XW - 0.03, XW + 0.03, YF - 0.03, YR + 0.03, 0.12), ZS - 0.08, ZS)
    # фартук спереди: светлая филёнка и рубин
    a.box("goldL", -XW + 0.14, XW - 0.14, YF - 0.02, YF + 0.02, ZB + 0.14, ZS - 0.14, bevel=0)
    C.gem(a, "ruby", (0.0, YF - 0.05, (ZB + ZS) / 2), 0.09)
    # хромовые заклёпки по углам фартука
    for sx in (1, -1):
        for z in (ZB + 0.11, ZS - 0.11):
            C.ball(a, "chrome", (sx * (XW - 0.08), YF - 0.03, z), 0.04, n=2)
    # бархатная подушка
    C.blob(a, "velvet", (0.0, -0.08, ZS + 0.06), XW - 0.08, 0.38, 0.1, n=4, z0=ZS - 0.02)
    for sx in (1, -1):  # пуговки
        C.ball(a, "goldD", (sx * 0.2, -0.14, ZS + 0.15), 0.035, n=2)


def _arm(a, s):
    """Подлокотник в осях шарнира (у спинки): золотой брус вперёд, хромовый шар-навершие на конце."""
    a.box("gold", -0.09, 0.09, -0.72, 0.04, 0.0, 0.14)
    a.box("goldD", -0.07, 0.07, -0.68, -0.6, -0.3, 0.02, bevel=0)  # стойка
    a.box("velvet", -0.07, 0.07, -0.6, 0.0, 0.13, 0.18, bevel=0)
    C.ball(a, "chrome", (0.0, -0.72, 0.12), 0.12, n=3)
    a.box("chromeL", -0.03, 0.03, -0.84, -0.82, 0.14, 0.2, bevel=0)


# ── Спинка-голова ─────────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    a.box("gold", -XW + 0.02, XW - 0.02, BY0, BY1, ZS - 0.04, BZ1)
    a.box("velvet", -0.44, 0.44, PY, BY0 + 0.02, ZS + 0.18, BZ1 - 0.14, bevel=0)  # бархатная панель
    a.box("velvetD", -0.44, 0.44, PY - 0.01, PY + 0.02, ZS + 0.16, ZS + 0.2, bevel=0)
    # арка-гребень сверху и три огромных камня
    a.prism("gold", [(-XW + 0.02, BZ1 - 0.02), (XW - 0.02, BZ1 - 0.02), (0.3, BZ1 + 0.2), (0.0, BZ1 + 0.32),
                     (-0.3, BZ1 + 0.2)], BY0 + 0.02, BY1 - 0.02, axis="y")
    # круг 2: камни были мелкими — «огромные камни» каталога
    for x, z, key, r in ((0.0, BZ1 + 0.1, "ruby", 0.19), (-0.33, BZ1 - 0.04, "emerald", 0.14),
                         (0.33, BZ1 - 0.04, "sapphire", 0.14)):
        a.prism("goldD", C.ngon(x, z, r + 0.04, 8), BY0 - 0.02, BY0 + 0.04, axis="y", bevel=0)
        C.gem(a, key, (x, BY0 - 0.06, z), r)
    # хромовые шары-навершия по верхним углам спинки
    for s in (1, -1):
        C.ball(a, "chrome", (s * (XW - 0.04), (BY0 + BY1) / 2, BZ1 + 0.06), 0.11, n=3)
        a.box("chromeL", s * (XW - 0.04) - 0.03, s * (XW - 0.04) + 0.03, BY0 + 0.02, BY0 + 0.05, BZ1 + 0.1,
              BZ1 + 0.15, bevel=0)
    # морда на бархате: глаза, щёки, рот (круг 2: золотые «усы» читались злыми бровями — убраны)
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, PY - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.1 - 0.06, x + s * 0.1 + 0.06, PY - 0.02, PY + 0.01, EYE_Z - 0.26, EYE_Z - 0.21,
              bevel=0)
    a.box("inside", -0.22, 0.22, PY - 0.01, PY + 0.04, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.06, bevel=0)


def _jaw(a):
    """Нижняя губа в осях шарнира: бархатная губа и язык."""
    a.box("inside", -0.21, 0.21, -0.1, 0.12, -0.12, 0.06, bevel=0)  # глубина рта до шарнира и за него
    a.box("velvetD", -0.25, 0.25, -0.1, 0.02, -0.12, -0.05, bevel=0)
    a.box("tongue", -0.11, 0.11, -0.08, 0.04, -0.06, -0.035, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): бархатные полоски сверху глаз; k — доля закрытия (важный прищур — 0.25)."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("velvet", x - EYE_R - 0.03, x + EYE_R + 0.03, PY - 0.09, PY - 0.03, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, PY - 0.1, PY - 0.08, top - h - 0.02, top - h, bevel=0)


# ── Гнутые ножки ──────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    a.prism("goldD", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.04), -0.12, 0.06, bevel=0)
    a.prism("gold", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.03), -length + 0.04, -0.1, bevel=0)
    a.prism("goldL", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.035), -length * 0.55, -length * 0.45, bevel=0)
    C.disc(a, "goldD", -length, 0.0, 0.1, -0.1, 0.1, n=8, axis="x", bevel=0)


def _lower(a, length, front):
    a.prism("gold", S.octagon(-0.075, 0.075, -0.075, 0.075, 0.025), -length + 0.06, 0.02, bevel=0)


def _ball_foot(a, front):
    """Ступня — золотой шар; низ — на z = −0.14."""
    C.ball(a, "goldD", (0.0, -0.02, -0.02), 0.13, n=3)
    a.prism("goldD", S.octagon(-0.09, 0.09, -0.11, 0.07, 0.03), -0.14, -0.1, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Блёстки-камушки вокруг спинки (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(12):
        ang = math.radians(i * 30 + 8)
        r = 0.95 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, 2.1 + math.sin(ang) * r * 0.7
        w = 0.07 if i % 2 else 0.05
        a.box(keys[i % 3], x - w, x + w, -0.6, -0.54, z - w, z + w, bevel=0, matrix=C.tilt((x, -0.57, z), "Y", 45))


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
    mh = mb @ C.tilt(HEAD_P, "Z", yaw) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mh, _lids, p["lids"])
    for s, name in ((1, "ArmL"), (-1, "ArmR")):
        add(name, g @ mb @ Matrix.Translation(ARM_P[s]) @ KIT.rx(-p["arms"]), _arm, s)  # брус вдоль −y: минус — вверх
    joints = LEGS.add(add, g, chains, _upper, _lower, _ball_foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Подлокотники — уши, поднимаются вверх вокруг оси x (шарнир у спинки).
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "ArmL": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "ArmR": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
    "hinge": {"ArmL": (1.0, 0.0, 0.0), "ArmR": (1.0, 0.0, 0.0)},
}
