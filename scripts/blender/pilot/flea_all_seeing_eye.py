"""Концепт Э3, зона 2 «Барахолка», пачка 3 (D94, D96): «Всевидящее око» (AllSeeingEye, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (docs/MONSTER_PLAN.md §4: «глаз-страус: огромный глаз — тело, 2 длинные ноги, без символики»): большой
игрушечный глаз-шар с Барахолки ожил — белый шар и есть тело, спереди жёлтая радужка с выпуклой «линзой», сверху
и снизу — сиреневые веки, над ними перистые брови. Сзади — веер страусиных перьев, на макушке — хохолок, внизу —
длинные страусиные ноги с двумя пальцами. Рта нет: эмоция — веками и бровями.
Гэг «вижу тебя!»: радужка уставилась прямо на игрока, веки распахнуты, брови взлетели, хохолок и хвост веером —
вокруг глаза мерцают жёлтые и сиреневые искорки (объект Fx, эффект игры, в модель не идёт).
Части: Body, Iris, Lids, Brow, Tuft, Tail + ноги 2 × 3 = 12.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "AllSeeingEye"
NAME_RU = "Всевидящее око"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): большой игрушечный глаз-шар с Барахолки сам стал существом — шар и есть тело, "
    "радужка спереди — взгляд; повадки страуса. Не человек: рук, рта, одежды нет.",
    "Силуэт: белый шар с жёлтой радужкой на длинных страусиных ногах, сзади веер перьев, на макушке хохолок; "
    "сиреневые веки сверху и снизу, над ними перистые брови.",
    "Морда и эмоция: любопытный и чуть ворчливый — без рта, всё веками (Lids), бровями (Brow) и взглядом радужки "
    "(Iris — оборачивается по шару, как голова).",
    "Ноги: двуногое по шаблону D78 — Thigh (в перьях) + Shin (голая длинная голень) + Foot (два пальца, как у "
    "страуса); колено вперёд; ноги ≈ 0.45 роста.",
    "Бег: длинный страусиный шаг, шар покачивается, хохолок и хвост болтаются, радужка смотрит вперёд. "
    "run_a — контакт, run_b — перенос.",
    "Гэг «вижу тебя!» (поза gag; движутся Iris, Lids, Brow, Tuft, Tail): радужка уставилась на игрока, веки "
    "распахнуты, брови взлетели, перья веером — искорки вокруг (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam перед линзой радужки. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: белый шар, жёлтая радужка — «золото» Rare (пластик, цвет прежней находки) с тёмным зрачком, сиреневые "
    "веки с кольцами D39, тёмно-фиолетовые перья, розовато-серые ноги. Свечения нет.",
    "Модерация и оригинальность: без символики — нет треугольника, пирамиды, лучей, знаков и надписей; глаз "
    "мультяшный, без крови и прожилок. Не зелёный, без рта и рук — не похож на известных одноглазых героев.",
    "Части и родители: Body ← Root; Iris, Lids, Brow, Tuft, Tail ← Body; ThighL/R ← Body, ShinL/R ← Thigh, "
    "FootL/R ← Shin. Всего 12 (в пределе 10–25).",
]
PALETTE = {
    "ball": "F4F1FA",  # белок-шар
    "ballD": "DAD3E8",  # тень белка
    "lid": "B98AE0",  # веки (кольца D39)
    "lidD": "8E5FC0",  # кромка век
    "iris": "F2C230",  # радужка — «золото» Rare (жёлтый пластик), цвет прежней находки
    "irisD": "D99A1C",  # кольцо радужки
    "pupil": "1B1426",  # зрачок
    "feather": "4A3266",  # перья
    "featherL": "7A58A0",  # кончики перьев
    "leg": "D8A8A0",  # ноги
    "legD": "A9787A",  # пальцы, колени
    "dark": "1B1426",  # кромки
    "glint": "FFFFFF",  # блик
    "fx": "F2C230",  # искорки (эффект)
    "fx2": "B98AE0",  # искорки (эффект)
}
RINGS = {"lid"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
R = 0.82  # радиус шара
BODY_C = Vector((0.0, 0.0, 2.02))  # центр шара (ниже 2.18: в покое колени чуть согнуты — ноге есть куда тянуться на бегу)
IRIS_R = 0.5
TUFT_P = Vector((0.0, 0.1, BODY_C.z + R - 0.06))
TAIL_P = Vector((0.0, R - 0.12, BODY_C.z - 0.1))
BROW_Z = BODY_C.z + 0.64
EYE_CAM = (0.0, -R - 0.2, BODY_C.z + 0.02)  # в осях радужки (= корпуса в покое)
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.3, 0.12, BODY_C.z - R + 0.1), thigh=0.6, shin=0.7,
                 sole=[(-0.36, -0.14), (0.14, -0.14)], toe=(-0.38, -0.1), toe_yaw=12.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, iris — (поворот°, кивок° вниз), lids — (верхнее веко: доля закрытия, нижнее),
# brow — подъём, tuft — (наклон назад°, раскрытие веера), tail — (подъём°, вбок°), fx — искорки, legs — Biped
# круг 2: веко пониже (0.34) — взгляд хитрый, не пустой
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "iris": (10.0, 4.0), "lids": (0.34, 0.12), "brow": 0.0,
             "tuft": (0.0, 0.0), "tail": (0.0, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.05, "pitch": 7.0, "roll": 0.0, "iris": (0.0, -6.0), "lids": (0.36, 0.12), "brow": -0.03,
              "tuft": (24.0, 0.0), "tail": (-14.0, 0.0), "fx": False,
              "legs": {"R": (-0.56, LEGS.ank + 0.03, 16.0), "L": (0.6, 0.34, -42.0)}},
    "run_b": {"lift": 0.12, "pitch": 4.0, "roll": 0.0, "iris": (0.0, -4.0), "lids": (0.34, 0.12), "brow": 0.0,
              "tuft": (8.0, 0.0), "tail": (8.0, -10.0), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.34, 0.62, 12.0)}},
    # гэг: радужка — прямо на игрока, веки настежь, брови взлетели, перья веером — искорки
    "gag": {"lift": 0.04, "pitch": -5.0, "roll": 0.0, "iris": (0.0, -4.0), "lids": (0.06, 0.06), "brow": 0.14,
            "tuft": (-10.0, 1.0), "tail": (30.0, 0.0), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


def _shell(a, key, r, z0, z1, y_back=0.22, n=4):
    """Веко-скорлупа только спереди шара: ярусы сферы радиуса r между z0 и z1 (в осях тела), сзади срезаны на
    y_back — круг 1: веко целым куполом читалось шапкой."""
    c = BODY_C
    for k in range(n):
        a0 = z0 + (z1 - z0) * k / n
        a1 = z0 + (z1 - z0) * (k + 1) / n
        zm = (a0 + a1) / 2 - c.z
        f = max(math.sqrt(max(1 - (zm / r) ** 2, 0.0)), 0.3)
        w = r * f
        a.prism(key, S.octagon(-w, w, -w, min(w, y_back), w * 0.36), a0 - (0.006 if k else 0), a1 + 0.006)


# ── Шар, нижнее веко, таз ─────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    c = tuple(BODY_C)
    C.blob(a, "ball", c, R, R, R, n=8, cut=0.36)
    # тень белка снизу-сзади (ступень)
    C.blob(a, "ballD", (c[0], c[1] + 0.06, c[2]), R * 0.98, R * 0.98, R * 0.98, n=3, z1=c[2] - R * 0.5)
    # нижнее веко — сиреневая чаша по низу шара, кромка поднимается на долю lids[1]
    z1 = c[2] - R + 2 * R * (0.12 + p["lids"][1] * 0.3)
    _shell(a, "lid", R + 0.04, c[2] - R - 0.02, z1, n=3)
    a.box("lidD", -R * 0.62, R * 0.62, -R - 0.06, -R * 0.5, z1 - 0.04, z1 + 0.01, bevel=0)
    # таз в перьях под шаром — гнёзда ног
    C.blob(a, "feather", (0.0, 0.12, c[2] - R + 0.08), 0.4, 0.36, 0.2, n=3)


def _iris(a):
    """Радужка в осях шара (смотрит в −y): жёлтая линза ступенями, кольцо, зрачок, блик."""
    c = BODY_C
    for i, (r, y0, y1) in enumerate(((IRIS_R + 0.04, -R + 0.1, -R + 0.02), (IRIS_R, -R + 0.04, -R - 0.04),
                                     (IRIS_R * 0.8, -R - 0.02, -R - 0.08))):
        C.disc(a, "irisD" if i == 0 else "iris", c.x, c.z, r, y1, y0, n=10, axis="y", bevel=0)
    C.disc(a, "pupil", c.x, c.z, IRIS_R * 0.46, -R - 0.12, -R - 0.06, n=10, axis="y", bevel=0)
    a.box("glint", c.x - 0.2, c.x - 0.1, -R - 0.14, -R - 0.1, c.z + 0.08, c.z + 0.18, bevel=0)
    a.box("glint", c.x + 0.12, c.x + 0.16, -R - 0.14, -R - 0.1, c.z - 0.16, c.z - 0.12, bevel=0)


def _lids(a, k):
    """Верхнее веко (часть Lids): сиреневый купол по верху шара; k — доля закрытия (0 — настежь)."""
    c = tuple(BODY_C)
    z0 = c[2] + R - 2 * R * (0.1 + k * 0.5)
    _shell(a, "lid", R + 0.05, z0, c[2] + R + 0.04, n=3)
    a.box("lidD", -R * 0.66, R * 0.66, -R - 0.07, -R * 0.4, z0 - 0.01, z0 + 0.04, bevel=0)
    # ресницы — три коротких бруска по кромке
    for x in (-0.36, 0.0, 0.36):
        C.bar(a, "dark", (x, -R * 0.86, z0 + 0.02), (x * 1.25, -R * 1.02, z0 - 0.06), 0.05, 0.04, bevel=0)


def _brow(a):
    """Перистые брови над веком (в осях тела, подъём — по z)."""
    for s in (1, -1):
        x = s * 0.34
        a.prism("feather", [(x - 0.26, BROW_Z - 0.03), (x + 0.26, BROW_Z - 0.03), (x + s * 0.28, BROW_Z + 0.1),
                            (x - s * 0.18, BROW_Z + 0.1)], -0.74, -0.5, axis="y", bevel=0)
        a.box("featherL", x - 0.22, x + 0.22, -0.76, -0.72, BROW_Z + 0.0, BROW_Z + 0.06, bevel=0)


# ── Хохолок, хвост ────────────────────────────────────────────────────────────────────────────────────────────


def _plume(a, base, tip, w):
    C.bar(a, "feather", base, tip, w, 0.06, bevel=0)
    t = Vector(tip)
    b = Vector(base)
    end = t + (t - b).normalized() * 0.12
    C.bar(a, "featherL", tip, tuple(end), w * 1.1, 0.09, bevel=0)
    C.ball(a, "featherL", tuple(end), w * 0.75, n=3)  # круг 1: перья-палочки — пушистый кончик


def _tuft(a, spread):
    """Хохолок в осях основания: три пера вверх-назад, spread раскрывает веер."""
    for i, ang in enumerate((-24.0, 0.0, 24.0)):
        t = math.radians(ang * (1.0 + spread))
        tip = (math.sin(t) * 0.38, 0.1, math.cos(t) * 0.42)
        _plume(a, (0.0, 0.0, 0.0), tip, 0.16 if i == 1 else 0.13)


def _tail(a):
    """Веер страусиных перьев в осях основания (назад-вверх)."""
    for ang in (-40.0, -14.0, 14.0, 40.0):
        t = math.radians(ang)
        tip = (math.sin(t) * 0.5, 0.5, 0.36 + math.cos(t) * 0.22)
        _plume(a, (0.0, 0.0, 0.0), tip, 0.18)


# ── Ноги страуса ──────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.blob(a, "feather", (0.0, 0.0, -0.12), 0.17, 0.17, 0.22, n=3)
    a.prism("leg", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.02), -length + 0.04, -0.2, bevel=0)


def _shin(a, length, s):
    a.prism("legD", S.octagon(-0.09, 0.09, -0.08, 0.08, 0.025), -0.06, 0.06, bevel=0)  # колено
    a.prism("leg", S.octagon(-0.06, 0.06, -0.055, 0.055, 0.018), -length + 0.04, -0.05, bevel=0)


def _foot(a, s):
    """Страусиная стопа: два толстых пальца вперёд, большой и малый; низ — на z = −0.14."""
    C.ball(a, "legD", (0.0, 0.0, 0.0), 0.08, n=3)
    a.prism("leg", S.octagon(-0.035, 0.115, -0.42, 0.06, 0.03), -0.14, -0.04, bevel=0)  # большой палец
    a.prism("leg", S.octagon(-0.13, -0.04, -0.3, 0.04, 0.025), -0.14, -0.06, bevel=0)  # малый
    a.box("legD", -0.0, 0.08, -0.46, -0.38, -0.14, -0.06, bevel=0)
    a.box("legD", -0.12, -0.05, -0.34, -0.27, -0.14, -0.07, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Жёлтые и сиреневые искорки вокруг глаза (не часть модели; без лучей)."""
    c = BODY_C
    for i in range(8):
        ang = math.radians(20 + i * 45)
        r = R + 0.34 + (0.1 if i % 2 else 0.0)
        x, z = math.cos(ang) * r, c.z + math.sin(ang) * r
        w = 0.07 if i % 2 else 0.05
        a.box("fx" if i % 2 else "fx2", x - w, x + w, -R - 0.05, -R + 0.01, z - w, z + w, bevel=0,
              matrix=C.tilt((x, -R, z), "Y", 45))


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
    yaw, nod = p["iris"]
    mi = mb @ C.tilt(BODY_C, "Z", yaw) @ C.tilt(BODY_C, "X", nod)
    add("Iris", g @ mi, _iris)
    add("Lids", g @ mb, _lids, p["lids"][0])
    add("Brow", g @ mb @ Matrix.Translation((0.0, 0.0, p["brow"])), _brow)
    back, spread = p["tuft"]
    add("Tuft", g @ mb @ Matrix.Translation(TUFT_P) @ KIT.rx(-back), _tuft, spread)
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(-up),
        _tail)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g @ mb, _fx)
    return KIT.finish(arts, col, EYE_CAM, mi, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Радужка — роль head вокруг центра шара (взгляд оборачивается, как голова); верхнее веко моргает (lid).
PROD_SPEC = {
    "eye_part": "Iris",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Iris": ("Body", "head", ("local", lambda m: tuple(m.BODY_C)), "neck"),
        "Lids": ("Body", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Brow": ("Body", "brow", ("local", lambda m: (0.0, 0.0, m.BROW_Z)), None),
        "Tuft": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
}
