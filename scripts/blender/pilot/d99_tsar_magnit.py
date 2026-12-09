"""Концепт D99, зона 1 «Свалка», Legendary: «Царь-магнит» (D99TsarMagnit) — лев-чудище, рождённое магнитом свалки.

Что делает: строит в текущей сцене Blender модель монстра методами наших боссов (как boss4_sphinx.py: цветные зоны,
орнаменты, кольца D39, отдельные веки, брови и челюсть) в одной из поз (idle, run_a, run_b, pov, gag) и отдаёт
суставы ног и точку EyeCam. Версия 2 (2026-12-09): v1 на общем наборе отклонена — «это вообще не качество наших
боссов»; правила качества D99 — docs/CREATURE_QUALITY.md.

Замысел: лев, которого намагнитило в сердце свалки, — сам как большой магнит. Перед тела красный (полюс N), зад
синий (полюс S), между ними — золотой пояс с бирюзой; лапы — серебряные «полюса» с золотыми манжетами. Грива —
вихрь прядей из железных опилок (тёмный металл, бирюзовые кончики), закручена, как силовые линии. Корона — золотой
обруч с гайками, в каждой бирюзовый камень; на груди — золотой нагрудник с подвеской-подковой магнита. Морда —
по образцу Сфинкса: светлая морда двумя ступенями, нос с бликом, улыбка «W», большие янтарные глаза (белок,
радужка, зрачок, блик), отдельные веки и тяжёлые брови; характер — добрый и гордый царь.
Ноги (D98, общий набор d39_limbs — только ноги): львиные, плечо и бедро толще у тела, передний локоть назад,
заднее колено вперёд, круглые лапы с четырьмя пальцами и светлыми когтями.
Гэг «магнитная буря»: глаза распахнуты, брови вверх, пасть открыта, грива дыбом, гайки короны взлетают над обручем.
Части (22): Body, Tail, Head, Jaw, EyelidL/R, BrowL/R, Mane, Crown + ноги 4 × 3. Tail ← Body, Head ← Body (NECK),
Jaw, веки, брови, Mane, Crown ← Head. Договор модуля — scripts/blender/pilot/run.py. Legendary — рост до 7 (D99).
Зависит от Blender, scripts/blender/pilot/d99_kit.py (скелет, ноги), d39_limbs.py (звенья ног) и concepts510/ck.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import d39_limbs as L  # noqa: E402
import d99_kit as D  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = D.C
S = D.S

ID = "D99TsarMagnit"
NAME_RU = "Царь-магнит"
RARITY = "Legendary"
ZONE = 1
NOTES = [
    "Идея (D99): Legendary Свалки — лев-чудище, которого намагнитило в сердце свалки; сам как большой магнит: "
    "перед красный (N), зад синий (S), лапы — серебряные полюса. Уровень наших боссов.",
    "Силуэт: огромная закрученная грива вихрем, корона-обруч с гайками; сбоку — мощная грудь, золотой пояс, "
    "высокий круп, хвост вверх с кисточкой из опилок.",
    "Узор и зоны: красный перед и синий зад с тёмными полосами на боках, светлая морда и брюхо, золото "
    "украшений с бирюзовыми камнями, грива тёмного металла с бирюзовыми кончиками.",
    "Украшения: корона (обруч, 5 гаек с камнями), нагрудник с подвеской-подковой магнита, пояс с пряжкой, "
    "манжеты на лапах, кольцо на хвосте.",
    "Морда (как у Сфинкса): светлая морда двумя ступенями, нос с бликом, улыбка «W», янтарные глаза — белок, "
    "радужка, зрачок, блик; отдельные веки (полуприкрыты — гордый) и тяжёлые брови; клыков нет.",
    "Ноги (D98): львиные — плечо и бедро толще у тела, ступени сужения, круглые серебряные лапы с четырьмя "
    "пальцами и светлыми когтями, золотые манжеты; передний локоть назад, заднее колено вперёд.",
    "Гэг (поза gag): «магнитная буря» — глаза распахнуты, пасть открыта, грива дыбом, гайки короны взлетают.",
    "Сходство: красно-синий лев-магнит с гривой-вихрем — не Luxray, не Pyroar, не Король Лев; проверить.",
]
# Чек-лист качества D99 (docs/CREATURE_QUALITY.md) — на лист с галочками
QUALITY = [
    ("палитра 5–7 цветов", True, "красный, синий, светлый, серебро, тёмный металл, золото, бирюза"),
    ("узор / цветные зоны", True, "перед N и зад S, полосы на боках, светлые морда и брюхо, кончики гривы"),
    ("2–3 аксессуара", True, "корона, нагрудник с подковой, пояс с пряжкой, манжеты"),
    ("лицо: брови, веки, зрачки, блик", True, "веки и брови — отдельные части; белок, радужка, зрачок, блик"),
    ("мягкие формы тела", True, "слоёные профили груди, крупа, плеч и бёдер, без ящиков"),
    ("кольца D39", True, "на крупных поверхностях: тело, морда, лапы, золото"),
    ("метод босса, ноги — общие", True, "своя модель; d99_kit — только скелет и ноги"),
]
PALETTE = {
    # основные цвета (7)
    "red": "D9413F",  # полюс N: голова, грудь, передние лапы
    "blue": "2F6FD8",  # полюс S: круп, задние лапы, хвост
    "cream": "FFE0B0",  # морда, грудь, брюхо
    "steel": "C4CEDC",  # серебряные лапы-полюса
    "iron": "343A4A",  # грива из опилок
    "gold": "F8B21C",  # корона, нагрудник, пояс, манжеты
    "cyan": "35D6E8",  # камни, кончики гривы
    # оттенки
    "redD": "A82A35",
    "redS": "D9413F",
    "blueD": "1F4C9E",
    "steelL": "E4EAF2",
    "ironL": "566079",
    "goldS": "F8B21C",
    "rim": "B97A10",
    "cyanL": "B4F6FF",
    # лицо
    "white": "F7F5FF",
    "iris": "FFB52E",
    "irisD": "D97A12",
    "pupil": "2A1610",
    "glint": "FFFFFF",
    "lash": "2A1414",
    "brow": "2B2F3C",
    "nose": "4A1E2A",
    "noseL": "8A4656",
    "line": "6A1A2A",
    "mouth": "5A1626",
    "tongue": "F07A8C",
    "earin": "F2A0A0",
    "claw": "FFF4E0",
}
RINGS = {"red", "blue", "cream", "steel", "gold"}

K = 1.48  # масштаб до стадов: рост в покое ≈ 6,3, в гэге ≤ 7
DROP = 0.32  # тело и голова ниже: лапы короче и массивнее (как у Сфинкса)
HEAD_S, HEAD_P = 1.15, Vector((0.0, -1.6, 2.5))  # голова крупнее (у Сфинкса — 1,13), растёт от шеи
BODY_C = Vector((0.0, 0.2, 2.15))
NECK = Vector((0.0, -1.0, 2.6))
HC = Vector((0.0, -1.6, 3.0))  # центр головы и гривы
FY = -2.12  # передняя грань черепа
JAW_HINGE = Vector((0.0, -1.95, 2.5))
EYE_C = (0.38, 3.19)  # центр глаза: |x|, z
EYE_CAM = (0.0, -2.6, 3.0)
POV_PITCH = 10.0
POV_LENS = 16.0
TAIL_ROOT = Vector((0.0, 1.3, 2.55))

LEGS = {
    "FL": (0.62, -0.55, 1.72, 0.62, 0.58, True),
    "FR": (-0.62, -0.55, 1.72, 0.62, 0.58, True),
    "BL": (0.64, 0.95, 1.82, 0.66, 0.62, False),
    "BR": (-0.64, 0.95, 1.82, 0.66, 0.62, False),
}
YAW = 6.0
ANK = 0.26
SOLE = [(-0.6, -0.24), (0.18, -0.24)]
SOLES = {n: SOLE for n in LEGS}

_STAND = {"FL": (-0.12, ANK, 0.0), "FR": (-0.04, ANK, 0.0), "BL": (0.12, ANK, 0.0), "BR": (0.04, ANK, 0.0)}
# lid — сдвиг век по z (0 — полуприкрыты, + — распахнуты); brow — (подъём, наклон°); jaw — открытие пасти °;
# mane — длина прядей гривы (1 — спокойно); crown — взлёт гаек; tail — взмах хвоста °
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-8.0, 4.0, 5.0), "look": (0.04, 0.0), "lid": 0.0,
             "brow": (0.0, 0.0), "jaw": 0.0, "mane": 1.0, "crown": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.08, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.03), "lid": 0.06,
              "brow": (0.02, -6.0), "jaw": 10.0, "mane": 1.0, "crown": 0.0, "tail": -15.0,
              "legs": {"FR": (-0.7, ANK, 12.0), "BL": (-0.5, ANK, 8.0), "FL": (0.55, ANK + 0.1, -30.0),
                       "BR": (0.7, ANK + 0.12, -34.0)}},
    "run_b": {"lift": 0.12, "pitch": -2.0, "head": (0.0, 0.0, 0.0), "look": (0.0, -0.03), "lid": 0.06,
              "brow": (0.02, -6.0), "jaw": 10.0, "mane": 1.0, "crown": 0.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.06, ANK, 0.0), "FL": (-0.3, 0.95, 25.0),
                       "BR": (0.3, 0.9, -25.0)}},
    "gag": {"lift": 0.0, "pitch": -4.0, "head": (0.0, -10.0, -6.0), "look": (0.0, 0.05), "lid": 0.16,
            "brow": (0.08, 10.0), "jaw": 20.0, "mane": 1.25, "crown": 1.0, "tail": 25.0,
            "legs": {"FL": (-0.2, ANK, 0.0), "FR": (-0.1, ANK, 0.0), "BL": (0.16, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]
part = D.part_factory(ID, PALETTE, RINGS)


# ── Помощники форм (как у боссов: слоёные профили, восьмигранники) ───────────────────────────────────────────


def sx(s, u, v):
    return sorted((s * u, s * v))


def slab(a, key, prof, x0, x1):
    """Пластина: боковой профиль prof [(y, z)…], вытянутый по x от x0 до x1 (невыпуклый — можно)."""
    a.extrude(key, [(z, y) for y, z in prof], min(x0, x1), max(x0, x1), axis="x")


def layered(a, key, prof, layers, anchor):
    """Слоёная масса (как у Йети и дракона): layers = [(полуширина, масштаб y, масштаб z)…] от средней пластины
    к внешней; внешние — тот же профиль, уменьшенный к опорной точке: спереди форма скруглена ступенями."""
    ay, az = anchor
    for w, ky, kz in layers:
        slab(a, key, [(ay + (y - ay) * ky, az + (z - az) * kz) for y, z in prof], -w, w)


def oct_y(a, key, x0, x1, z0, z1, cut, y0, y1, matrix=None, bevel=S.BEVEL):
    """Восьмигранник в плоскости x–z, вытянутый вдоль y."""
    a.prism(key, S.octagon(x0, x1, z0, z1, cut), y0, y1, axis="y", matrix=matrix, bevel=bevel)


def oct_z(a, key, x0, x1, y0, y1, cut, z0, z1, matrix=None, bevel=S.BEVEL):
    """Восьмигранник в плоскости x–y, вытянутый вдоль z."""
    a.prism(key, S.octagon(x0, x1, y0, y1, cut), z0, z1, axis="z", matrix=matrix, bevel=bevel)


def regular_oct(cx, cz, r):
    return S.octagon(cx - r, cx + r, cz - r, cz + r, r * (2 - math.sqrt(2)))


def stone(a, x, y, z, r):
    """Камень спереди (грань к −y): бирюзовый восьмигранник с бликом."""
    a.prism("cyan", regular_oct(x, z, r), y - 0.035, y, axis="y", bevel=0)
    a.prism("cyanL", regular_oct(x - r * 0.3, z + r * 0.3, r * 0.32), y - 0.047, y - 0.035, axis="y", bevel=0)


# ── Тело: грудь-полюс N, круп-полюс S, плечи и бёдра, брюхо, пояс, нагрудник с подковой ────────────────────────

CHEST = [(-0.8, 1.42), (-1.12, 1.8), (-1.15, 2.25), (-0.95, 2.66), (-0.45, 2.94), (0.3, 2.84), (0.34, 1.55),
         (-0.3, 1.42)]
RUMP = [(0.15, 1.6), (0.15, 2.8), (0.6, 2.84), (1.05, 2.84), (1.36, 2.56), (1.4, 2.1), (1.22, 1.72), (0.7, 1.6)]
SHOULDER = [(-0.86, 1.75), (-0.98, 2.3), (-0.64, 2.62), (-0.2, 2.5), (-0.12, 1.88), (-0.45, 1.64)]
HAUNCH = [(0.52, 1.82), (0.58, 2.5), (1.0, 2.74), (1.36, 2.42), (1.3, 1.84), (0.92, 1.64)]


def _body(a):
    layered(a, "red", CHEST, [(0.62, 1.0, 1.0), (0.82, 0.93, 0.92), (0.92, 0.82, 0.8)], (-0.4, 2.15))
    layered(a, "blue", RUMP, [(0.6, 1.0, 1.0), (0.8, 0.94, 0.92), (0.88, 0.84, 0.8)], (0.75, 2.2))
    layered(a, "red", SHOULDER, [(0.96, 1.0, 1.0), (1.01, 0.8, 0.8)], (-0.5, 2.1))  # плечи над лапами
    layered(a, "blue", HAUNCH, [(0.94, 1.0, 1.0), (0.99, 0.82, 0.82)], (0.95, 2.2))  # бёдра
    # светлые грудь и брюхо
    slab(a, "cream", [(-1.0, 1.62), (-1.19, 1.95), (-1.2, 2.3), (-1.0, 2.5), (-0.7, 2.3), (-0.62, 1.5)], -0.5, 0.5)
    oct_z(a, "cream", -0.52, 0.52, -0.75, 1.0, 0.18, 1.36, 1.6)
    # тёмные полосы (узор, как у тигра): по две на плече и на бедре, чуть выступают из внешнего слоя
    for y, z0, z1, key, w in ((-0.66, 1.86, 2.46, "redD", 1.025), (-0.44, 1.84, 2.48, "redD", 1.025),
                              (0.84, 1.9, 2.52, "blueD", 1.005), (1.06, 1.92, 2.5, "blueD", 1.005)):
        a.box(key, -w, w, y - 0.055, y + 0.055, z0, z1, bevel=0)
    # золотой пояс между полюсами: кант, камни по бокам, пряжка на спине
    oct_y(a, "gold", -0.96, 0.96, 1.48, 2.92, 0.2, 0.12, 0.4)
    for y0, y1 in ((0.1, 0.15), (0.37, 0.42)):
        oct_y(a, "rim", -0.975, 0.975, 1.465, 2.935, 0.205, y0, y1, bevel=0)
    for s in (1, -1):
        for z in (1.9, 2.4):
            a.box("cyan", *sx(s, 0.955, 0.99), 0.19, 0.33, z - 0.08, z + 0.08, bevel=0)
            a.box("cyanL", *sx(s, 0.985, 0.998), 0.2, 0.25, z + 0.02, z + 0.07, bevel=0)
    oct_z(a, "goldS", -0.3, 0.3, 0.02, 0.5, 0.12, 2.86, 2.98)  # пряжка
    oct_z(a, "rim", -0.32, 0.32, 0.0, 0.52, 0.13, 2.84, 2.88, bevel=0)
    oct_z(a, "cyan", -0.17, 0.17, 0.11, 0.41, 0.07, 2.98, 3.03, bevel=0)
    oct_z(a, "cyanL", -0.09, 0.02, 0.15, 0.24, 0.03, 3.03, 3.045, bevel=0)
    # нагрудник: золотой щит с кантом и тремя камнями
    shield = [(-0.5, 2.2), (0.5, 2.2), (0.5, 1.86), (0.0, 1.56), (-0.5, 1.86)]
    a.prism("goldS", shield, -1.28, -0.9, axis="y")
    a.frame("rim", [(-0.54, 2.24), (0.54, 2.24), (0.54, 1.87), (0.0, 1.51), (-0.54, 1.87)], 0.06, -1.3, -1.25,
            axis="y", bevel=0)
    stone(a, 0.0, -1.3, 1.96, 0.11)
    for s in (1, -1):
        stone(a, s * 0.3, -1.29, 2.04, 0.07)
    # подвеска — подкова магнита (дуга вниз, серебряные полюса вверх) на колечке под нагрудником
    a.box("rim", -0.04, 0.04, -1.25, -1.19, 1.46, 1.6, bevel=0)
    for s in (1, -1):
        a.box("red", *sx(s, 0.08, 0.21), -1.34, -1.2, 1.26, 1.46, bevel=0.015)
        a.box("steelL", *sx(s, 0.07, 0.22), -1.35, -1.19, 1.46, 1.54, bevel=0.012)
    a.prism("red", [(-0.21, 1.31), (-0.21, 1.24), (-0.13, 1.17), (0.13, 1.17), (0.21, 1.24), (0.21, 1.31)],
            -1.34, -1.2, axis="y", bevel=0.012)


# ── Хвост: синие звенья вверх, золотое кольцо с камнями, кисть из опилок ──────────────────────────────────────

TAIL_PTS = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.3, 0.3)), Vector((0.0, 0.42, 0.75)), Vector((0.0, 0.36, 1.15))]


def _aim(origin, direction):
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(direction).normalized())
    return Matrix.Translation(origin) @ q.to_matrix().to_4x4()


def _spike(a, origin, direction, length, base):
    """Прядь опилок: тёмная пирамида с бирюзовым кончиком."""
    m = _aim(origin, direction)
    b, t = base / 2, base * 0.2
    a.frustum("iron", (-b, b, -b, b), (-t, t, -t, t), 0.0, length * 0.7, bevel=0, matrix=m)
    a.frustum("cyan", (-t * 1.15, t * 1.15, -t * 1.15, t * 1.15), (0.0, 0.0, 0.0, 0.0), length * 0.66, length,
              bevel=0, matrix=m)


def _tail(a):
    for i, (p0, p1) in enumerate(zip(TAIL_PTS, TAIL_PTS[1:])):
        w = 0.32 - i * 0.04
        C.bar(a, "blue", p0, p1, w, bevel=0)
        k = w / 2 + 0.02
        a.box("blue", -k, k, p0.y - k, p0.y + k, p0.z - k, p0.z + k, bevel=0)  # сустав
    end = TAIL_PTS[-1]
    oct_z(a, "goldS", -0.2, 0.2, end.y - 0.2, end.y + 0.2, 0.09, end.z - 0.3, end.z - 0.08)
    for k in range(4):
        ang = math.pi / 2 * k
        p = end + Vector((math.cos(ang) * 0.205, math.sin(ang) * 0.205, -0.19))
        a.box("cyan", p.x - 0.06, p.x + 0.06, p.y - 0.06, p.y + 0.06, p.z - 0.06, p.z + 0.06, bevel=0)
    for k in range(8):  # кисть: пряди-опилки веером вверх
        ang = 2 * math.pi * (k + 0.5) / 8
        d = Vector((math.cos(ang) * 0.55, math.sin(ang) * 0.55 + 0.15, 1.0))
        _spike(a, end + Vector((0.0, 0.0, -0.05)), d, 0.5, 0.2)
    _spike(a, end, (0.0, 0.12, 1.0), 0.62, 0.24)


# ── Голова: череп, щёки, морда двумя ступенями, нос, улыбка «W», глаза, надбровье, уши ──────────────────────


def _head(a, look):
    a.box("red", -0.72, 0.72, FY, -1.05, 2.5, 3.58)  # череп
    oct_y(a, "red", -0.86, 0.86, 2.36, 3.0, 0.2, -2.22, -1.35)  # щёки: низ лица шире
    a.box("red", -0.7, 0.7, -2.17, -1.9, 3.38, 3.56)  # надбровье: под него уходят поднятые веки
    # морда двумя ступенями и переносица
    oct_y(a, "cream", -0.56, 0.56, 2.42, 2.94, 0.16, -2.44, -2.15)
    oct_y(a, "cream", -0.44, 0.44, 2.5, 2.93, 0.12, -2.52, -2.42)
    a.prism("red", [(2.93, -2.42), (2.93, -2.15), (3.4, -2.15), (3.05, -2.42)], -0.17, 0.17, axis="x")
    a.prism("nose", [(-0.25, 3.04), (0.25, 3.04), (0.14, 2.8), (-0.14, 2.8)], -2.6, -2.44, axis="y")
    a.box("noseL", -0.14, 0.14, -2.615, -2.598, 2.96, 3.0, bevel=0)
    # улыбка «W»: желобок под носом, две дуги, уголки вверх
    a.box("line", -0.03, 0.03, -2.537, -2.515, 2.64, 2.8, bevel=0)
    for s in (1, -1):
        d = 0.003 * s
        C.bar(a, "line", (0.0, -2.528 + d, 2.66), (s * 0.2, -2.528 + d, 2.58), 0.035, 0.06, bevel=0)
        C.bar(a, "line", (s * 0.18, -2.524 + d, 2.58), (s * 0.4, -2.524 + d, 2.65), 0.035, 0.06, bevel=0)
        C.bar(a, "line", (s * 0.43, -2.452, 2.64), (s * 0.53, -2.452, 2.76), 0.035, 0.06, bevel=0)
    a.box("mouth", -0.36, 0.36, -2.42, -1.95, 2.44, 2.5, bevel=0)  # пасть изнутри — видна при открытой челюсти
    # глаза: белок, янтарная радужка с тёмным низом, зрачок, блик; нижняя черта
    ex, _ = EYE_C
    lx, lz = look
    for s in (1, -1):
        a.box("white", *sx(s, 0.14, 0.62), -2.19, -2.1, 3.02, 3.36, bevel=0.02)
        c = s * ex + lx
        a.box("iris", c - 0.15, c + 0.15, -2.205, -2.185, 3.04 + lz, 3.34 + lz, bevel=0)
        a.box("irisD", c - 0.15, c + 0.15, -2.207, -2.2, 3.04 + lz, 3.12 + lz, bevel=0)
        a.box("pupil", c - 0.075, c + 0.075, -2.222, -2.204, 3.08 + lz, 3.28 + lz, bevel=0)
        a.box("glint", c - 0.13, c - 0.06, -2.232, -2.218, 3.2 + lz, 3.27 + lz, bevel=0)
        a.box("lash", *sx(s, 0.14, 0.62), -2.235, -2.2, 2.99, 3.03, bevel=0)
    # уши: круглые, розовые внутри, наклонены наружу; стоят перед гривой
    for s in (1, -1):
        m = C.tilt((s * 0.66, -1.94, 3.62), "Y", s * 22)
        a.prism("red", regular_oct(s * 0.66, 3.66, 0.24), -2.02, -1.84, axis="y", matrix=m)
        a.prism("earin", regular_oct(s * 0.66, 3.64, 0.13), -2.045, -2.02, axis="y", bevel=0, matrix=m)


def _jaw(a):
    """Челюсть: светлый подбородок и язык (прячутся под мордой, пока пасть закрыта)."""
    oct_y(a, "cream", -0.4, 0.4, 2.3, 2.5, 0.1, -2.42, -1.95)
    a.box("tongue", -0.22, 0.22, -2.36, -2.0, 2.49, 2.53, bevel=0)


def _lid(a, s):
    """Верхнее веко с тёмной стрелкой: в покое чуть прикрывает верх глаза (спокойный добрый взгляд)."""
    a.box("redS", *sx(s, 0.12, 0.64), -2.27, -2.2, 3.29, 3.46, bevel=0)
    a.box("lash", *sx(s, 0.1, 0.66), -2.285, -2.265, 3.28, 3.33, bevel=0)
    a.box("lash", *sx(s, 0.6, 0.76), -2.288, -2.268, 3.31, 3.36, bevel=0,
          matrix=C.tilt((s * 0.64, -2.28, 3.33), "Y", -s * 26))


def _brow(a, s):
    """Тяжёлая бровь домиком: внутренний конец чуть выше, наружный опущен — добрый, не сердитый."""
    c = (s * 0.42, -2.28, 3.55)
    a.box("brow", *sx(s, 0.08, 0.46), -2.32, -2.24, 3.47, 3.63, bevel=0, matrix=C.tilt(c, "Y", s * 6))
    a.box("brow", *sx(s, 0.4, 0.78), -2.324, -2.244, 3.47, 3.63, bevel=0, matrix=C.tilt(c, "Y", s * 22))


# ── Грива: вихрь прядей из опилок в четыре кольца, тёмный металл и бирюзовые кончики ─────────────────────────

MANE = [  # (y0, y1, r0, длина, ширина, прядей, сдвиг, без низа °, отклонение назад °)
    (-1.9, -1.62, 0.8, 0.56, 0.42, 14, 0.0, 50.0, 8.0),
    (-1.66, -1.32, 0.9, 0.74, 0.5, 14, 0.5, 34.0, 26.0),
    (-1.36, -1.0, 0.84, 0.6, 0.5, 12, 0.0, 0.0, 48.0),
]
MANE_SQ = 0.86  # грива ниже, чем шире


def _lock(a, key, ang, r0, ln, w, y0, y1, back):
    """Прядь: изогнутый «язык» в плоскости x–z от радиуса r0 наружу на ln, отогнут назад на back° (грива —
    раструб, как у льва); кончик бирюзовый, завиток по ходу."""
    u = Vector((math.cos(ang), math.sin(ang) * MANE_SQ))
    v = Vector((-math.sin(ang), math.cos(ang) * MANE_SQ))
    c = Vector((HC.x, HC.z))

    def p(t, r):
        q = c + u * r + v * t
        return (q.x, q.y)

    body = [p(-w / 2, r0), p(w / 2, r0), p(w * 0.5, r0 + ln * 0.55), p(w * 0.32, r0 + ln * 0.78),
            p(w * 0.18, r0 + ln), p(-w * 0.1, r0 + ln * 0.74), p(-w * 0.46, r0 + ln * 0.5)]
    base = c + u * r0
    pivot = Vector((base.x, (y0 + y1) / 2, base.y))
    axis = Vector((-math.sin(ang), 0.0, math.cos(ang)))  # касательная: поворот вокруг неё уводит кончик в +y
    m = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(back), 4, axis) @ Matrix.Translation(-pivot)
    a.extrude(key, body, y0, y1, axis="y", matrix=m)
    tip = [p(w * 0.33, r0 + ln * 0.8), p(w * 0.18, r0 + ln), p(-w * 0.06, r0 + ln * 0.8)]  # кончик — пятая часть
    a.extrude("cyan", tip, y0 - 0.015, y1 + 0.015, axis="y", matrix=m)


def _mane(a, grow):
    rise = min(max((grow - 1.0) / 0.25, 0.0), 1.0)  # гэг: пряди встают дыбом — меньше отогнуты назад
    for i, (y0, y1, r0, ln, w, n, shift, gap, back) in enumerate(MANE):
        for k in range(n):
            ang = 2 * math.pi * (k + shift) / n + 0.12
            off = abs(math.degrees(math.atan2(math.sin(ang), math.cos(ang))) + 90.0)  # от низа, °
            off = min(off, 360.0 - off)
            if off < gap:
                continue  # под подбородком прядей нет: видны морда, нагрудник и подкова
            g = grow * (0.6 if off < 60.0 else 1.0)  # снизу пряди короче
            key = "iron" if (k + i) % 2 == 0 else "ironL"
            _lock(a, key, ang, r0, ln * g, w, y0, y1, back * (1.0 - 0.7 * rise))


# ── Корона: золотой обруч с кантом и пятью гайками, в каждой — бирюзовый камень ──────────────────────────────

NUTS = [(0.0, -2.06, 0.24), (0.36, -1.96, 0.18), (-0.36, -1.96, 0.18), (0.56, -1.6, 0.16), (-0.56, -1.6, 0.16)]


def _crown(a, spread):
    a.frame("goldS", S.octagon(-0.6, 0.6, -2.1, -1.14, 0.22), 0.13, 3.54, 3.72, axis="z")
    a.frame("rim", S.octagon(-0.62, 0.62, -2.12, -1.12, 0.225), 0.04, 3.56, 3.6, axis="z", bevel=0)
    for x, y, r in NUTS:
        rad = Vector((x, y + 1.62, 0.0))
        face = math.degrees(math.atan2(rad.x, -rad.y))
        lift = 0.24 * spread * (1.0 + abs(x))
        c = Vector((x, y, 3.72 + r * 0.92 + lift)) + rad.normalized() * 0.18 * spread
        m = Matrix.Translation(c) @ D.rz(face) @ D.rx(90.0)  # гайка стоит ребром, лицом наружу
        C.disc(a, "gold", 0.0, 0.0, r, -0.06, 0.06, n=6, bevel=0.012, matrix=m)
        C.disc(a, "rim", 0.0, 0.0, r * 0.55, -0.075, 0.075, n=6, bevel=0, matrix=m)
        C.disc(a, "cyan", 0.0, 0.0, r * 0.42, -0.09, 0.09, n=8, bevel=0, matrix=m)
        C.disc(a, "cyanL", -r * 0.12, r * 0.12, r * 0.14, 0.09, 0.1, n=6, bevel=0, matrix=m)


# ── Ноги (D98: львиные; полюса — серебряные лапы с золотыми манжетами) ───────────────────────────────────────


def _upper(a, key, length, front):
    L.limb(a, key, length, 0.52, 0.33, tiers=3, front=0.12 if front else 0.0, back=0.0 if front else 0.16, sx=0.88)


def _lower(a, key, length, front):
    L.limb(a, key, length, 0.33, 0.27, tiers=2, cap=0.7, tail=0.0, back=0.0 if front else 0.05, sx=0.92)


def _paw(a):
    L.paw(a, "steel", 0.72, 0.62, 0.24, toes=4, toe_key="steelL", spread=5.0, claw_key="claw", claw=0.1, heel=0.04)
    # манжета над лапой: золото, тёмный кант, бирюзовые заклёпки спереди и по бокам
    oct_z(a, "gold", -0.33, 0.33, -0.3, 0.24, 0.1, 0.06, 0.26)
    oct_z(a, "rim", -0.345, 0.345, -0.315, 0.255, 0.105, 0.08, 0.11, bevel=0)
    for x in (-0.17, 0.0, 0.17):
        a.box("cyan", x - 0.05, x + 0.05, -0.335, -0.3, 0.14, 0.23, bevel=0)
    for s in (1, -1):
        a.box("cyan", *sx(s, 0.33, 0.365), -0.08, 0.04, 0.14, 0.23, bevel=0)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"] - DROP)) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = D.legs(LEGS, p["legs"], mb, YAW)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -D.ground(chains, SOLES)))
    yaw, nod, roll = p["head"]
    mh = mb @ C.tilt(NECK, "Z", yaw) @ C.tilt(NECK, "X", nod) @ C.tilt(NECK, "Y", roll)
    mh = mh @ Matrix.Translation(HEAD_P) @ Matrix.Scale(HEAD_S, 4) @ Matrix.Translation(-HEAD_P)
    return mb, chains, g, mh


def _face_at():
    _, _, g, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, -2.3, 3.05)))


FACE_AT = _face_at()


def build(pose="idle"):
    """Строит Царя-магнита в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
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

    lift, tilt = p["brow"]
    add("Body", g @ mb, _body)
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ D.rx(p["tail"]), _tail)
    add("Head", g @ mh, _head, p["look"])
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    for side, s in (("L", 1), ("R", -1)):
        add("Eyelid" + side, g @ mh @ Matrix.Translation((0.0, 0.0, p["lid"])), _lid, s)
        brow_m = Matrix.Translation((0.0, 0.0, lift)) @ C.tilt((s * 0.42, -2.28, 3.55), "Y", s * tilt)
        add("Brow" + side, g @ mh @ brow_m, _brow, s)
    add("Mane", g @ mh, _mane, p["mane"])
    add("Crown", g @ mh, _crown, p["crown"])
    joints = []
    for name, (hip, knee, ankle, foot) in chains.items():
        _, _, _, l1, l2, front = LEGS[name]
        key = "red" if front else "blue"
        top, low, end = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ D.seg(hip, knee), _upper, key, l1, front)
        add(low + name, g @ D.seg(knee, ankle), _lower, key, l2, front)
        add(end + name, g @ foot, _paw)
        toe = foot @ Vector((0.0, -0.6, -0.12))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
        "EyelidL": ("Head", "lid", ("bbox", 0.5, 1.0, 0.35), None),
        "EyelidR": ("Head", "lid", ("bbox", 0.5, 1.0, 0.35), None),
        "BrowL": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
        "BrowR": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
        "Mane": ("Head", "mane", ("in", 0.1, ("local", lambda m: m.HC)), None),
        "Crown": ("Head", "crown", ("in", 0.1, ("local", lambda m: m.HC)), None),
    },
}
