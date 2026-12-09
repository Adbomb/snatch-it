"""Концепт по референсу владельца (2026-12-09, v2 по замечаниям дизайнера), Epic: «Ледяной волк» (D99rIceWolf).

Что делает: строит в текущей сцене Blender ледяного волка по референсу владельца в стиле наших боссов (D39: ступени,
кольца, блоки 2–3 близких оттенков) в позах idle, run_a, run_b, pov и gag. Из набора босса (boss_kit.py) — только
глаза, веки и брови, подогнанные под волчью голову; сборка позы — kit_beast.py.
По референсу: серо-голубой белый мех, своя волчья голова — вытянутая морда с большим тёмным носом, тяжёлый лоб,
большие уши назад с голубым нутром, бакенбарды зубцами; грива из ледяных кристаллов-осколков вокруг шеи и на груди;
квадратные ледяные пластины на плечах и бёдрах; длинные лапы с голубым инеем ступенями и голубыми когтями; пушистый
хвост вверх с кристаллами.
Гэг «вой»: голова вверх, пасть открыта, хвост торчком.
Части (19): Body, Head, Jaw, Tail, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md.
Зависит от Blender, kit_beast.py, boss_kit.py, d39_limbs.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d39_limbs as L  # noqa: E402
import kit_beast as KB  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = KB.C

ID = "D99rIceWolf"
NAME_RU = "Ледяной волк"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39): анатомия, цвета и детали — с референса.",
    "Силуэт: сбоку — крепкое тело на прямых лапах, большая голова с мордой вперёд, уши торчком, хвост вверх с "
    "кристаллом; спереди — уши, бакенбарды и воротник из кристаллов; сзади — хвост-кристалл и шипы на холке.",
    "Цвета: белый мех (кольца D39), голубой лёд, светло-голубой, тёмно-синий нос, ледяные кристаллы с бликом.",
    "Набор: глаза с голубой радужкой, веки, сердитые брови; лапы с когтями; кристаллы.",
    "Гэг (поза gag): вой — голова вверх, пасть открыта, хвост торчком.",
    "Сходство: проверить — не Glalie / не Avalugg; волк на четырёх с ледяным воротником.",
]
PALETTE = BK.palette("junk_magnet", main="B6C8D4", pattern="7FB8D0", light="CCDCE6", dark="22304A",
                     metal="B9E4F7", gem="9FDBF5", iris="3B8FD0", ice="8EC4DA", iceL="D2EEF8", iceD="5E9CB8",
                     nose="2A3650", noseL="4A5878", claw="7FBCD8", tooth="F4FAFF", brow="7E93A6", lash="22304A",
                     mainL="C6D6E0", mainS="9EB2C2", mainD="8499AA", ear="7FB8D0")
RINGS = BK.RINGS
BLOCKS = {"cell": 0.3, "contrast": 0.1, "keys": {"ice", "iceD", "mainL", "mainS", "ear", "nose"}}
QUALITY = [
    ("силуэт как на референсе", True, "длинные лапы, вытянутая морда, уши назад, грива, пушистый хвост"),
    ("морда из набора", True, "глаза, веки, брови — по форме волчьей головы"),
    ("цвета референса, 6", True, "белый, голубой лёд, светло-голубой, тёмно-синий нос, блик"),
    ("узор и украшения (Epic)", True, "воротник и шипы из кристаллов, ледяные пластины, голубые носки"),
    ("гэг меняет силуэт", True, "вой: голова вверх, пасть открыта, хвост торчком"),
]

K = 1.05
DROP = 0.0
BODY_C = Vector((0.0, 0.15, 1.55))
NECK = Vector((0.0, -1.0, 2.1))
HEAD_P = Vector((0.0, -1.2, 2.3))
HEAD_S = 1.2
JAW_HINGE = Vector((0.0, -1.75, 2.22))
TAIL_ROOT = Vector((0.0, 1.62, 1.82))
HEAD_OFF = (0.0, -0.32, 0.08)  # голова вынесена вперёд на шее (дизайнер v3)
EYE_CAM = (0.0, -2.9, 2.85)
POV_PITCH = 10.0
POV_LENS = 16.0

class WolfFace(BK.FaceLayout):
    """Глаза узкие и раскосые: внешний угол выше (дизайнер v3)."""

    def eye(self, s):
        x, z = self.eye_xz
        return BK.at(s * x, self.front, z, k=self.w, roll=-s * 16.0)


FACE = WolfFace(front=-1.71, eye=(0.34, 2.84), eye_w=0.36, eye_h=0.32, brow=(0.02, 0.26), nose=(2.6, 0.3),
                     nose_y=-2.8, mouth=(2.2, 0.6), mouth_y=-2.7, cheek=(0.5, 2.4, 0.2), cheek_y=-1.9)
FACE_STYLE = {"eye_h": 0.32, "cut": 0.2, "round": False, "nose": None, "cheek": None, "lid_key": "mainS",
              "brow_len": 1.3, "brow_thick": 0.24, "mouth": False}

LEGS = {
    "FL": (0.54, -0.66, 1.4, 0.52, 0.5, True),  # ноги короче — тело ниже и длиннее (дизайнер v3)
    "FR": (-0.54, -0.66, 1.4, 0.52, 0.5, True),
    "BL": (0.58, 1.18, 1.42, 0.52, 0.52, False),
    "BR": (-0.58, 1.18, 1.42, 0.52, 0.52, False),
}
YAW = 8.0
PAW_K = 0.8
ANK = 0.29 * PAW_K
SOLE = [(-0.84 * PAW_K, -0.29 * PAW_K), (0.3 * PAW_K, -0.29 * PAW_K)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.75 * PAW_K, -0.2 * PAW_K)

_STAND = {"FL": (-0.06, ANK, 0.0), "FR": (-0.02, ANK, 0.0), "BL": (0.08, ANK, 0.0), "BR": (0.04, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.12, "pitch": 0.0, "head": (30.0, 0.0, 3.0), "look": (0.06, 0.0), "cover": 0.16,
             "brow": "angry", "mouth": "smile", "jaw": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": 0.07, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 8.0, "tail": -16.0,
              "legs": {"FR": (-0.5, ANK, 14.0), "BL": (-0.4, ANK, 8.0), "FL": (0.4, ANK + 0.1, -30.0),
                       "BR": (0.5, ANK + 0.1, -32.0)}},
    "run_b": {"lift": 0.22, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 8.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.05, ANK, 0.0), "FL": (-0.24, 0.7, 26.0),
                       "BR": (0.24, 0.66, -26.0)}},
    "gag": {"lift": 0.12, "pitch": -8.0, "head": (0.0, -34.0, 0.0), "look": (0.0, 0.16), "cover": 0.5,
            "brow": "kind", "mouth": "smile", "jaw": 30.0, "tail": 22.0,
            "legs": {"FL": (-0.12, ANK, 0.0), "FR": (-0.08, ANK, 0.0), "BL": (0.16, ANK, 0.0),
                     "BR": (0.1, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]


def _toward(pos, d, k=1.0, flat=1.0):
    """Матрица кристалла: основание в pos, ось z — по направлению d; flat < 1 — плоский осколок."""
    q = Vector(d).normalized().to_track_quat("Z", "Y")
    return (Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Scale(k, 4)
            @ Matrix.Diagonal((1.0, flat, 1.0, 1.0)))


def _crystal(a, pos, d, w, h, flat=1.0, key="ice"):
    KB.crystal(a, key, "iceL", w, h, m=_toward(pos, d, flat=flat))


# ── Тело: округлые массы, грива из осколков льда, квадратные ледяные пластины ──────────────────────────────────


def _mane(a):
    """Воротник: два кольца осколков вокруг основания шеи — наружу и чуть назад, по бокам и на груди (не борода)."""
    n = Vector((0.0, -0.62, 0.78)).normalized()  # ось шеи
    e1, e2 = Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)).cross(n)  # e2 — вниз-вперёд, к груди
    for t, (c, r, cnt, w, h, off) in enumerate(((Vector((0.0, -0.98, 2.02)), 0.56, 12, 0.4, 0.9, 0.0),
                                                (Vector((0.0, -0.8, 1.74)), 0.66, 12, 0.42, 0.86, 15.0))):
        for i in range(cnt):
            phi = math.radians(off + 360.0 * i / cnt)
            if t == 1 and math.cos(phi) > 0.6:  # нижнее кольцо — без осколков внизу: лапы видны
                continue
            out = e1 * math.sin(phi) + e2 * math.cos(phi)  # 0 — грудь, ±90 — бока, 180 — холка
            d = out - n * 0.45  # чуть назад, вдоль шеи
            key = "ice" if (i + t) % 3 else "iceD"
            hk = 0.62 if math.cos(phi) > 0.6 else 1.0  # на груди — короче
            _crystal(a, c + out * r, d - (n * 0.4 if math.cos(phi) > 0.6 else Vector()), w * hk ** 0.5, h * hk,
                     flat=0.5, key=key)


def body(a, p):
    C.blob(a, "main", (0.0, 0.36, 1.72), 0.62, 1.36, 0.5, n=4, cut=0.3)  # спина и брюхо — длинные
    C.blob(a, "main", (0.0, -0.72, 1.85), 0.7, 0.62, 0.62, n=4, cut=0.3)  # грудь
    C.blob(a, "main", (0.0, -1.0, 2.25), 0.5, 0.5, 0.5, n=3, cut=0.3)  # шея
    for s in (1, -1):
        C.blob(a, "main", (s * 0.52, -0.62, 1.8), 0.34, 0.46, 0.56, n=3, cut=0.3)  # плечо
        C.blob(a, "main", (s * 0.54, 1.18, 1.68), 0.38, 0.54, 0.5, n=3, cut=0.3)  # бедро
        for y, z, w in ((-0.62, 1.7, 0.86), (1.18, 1.74, 0.92)):  # квадратные ледяные пластины
            m = BK.at(s * w, y, z, yaw=s * 90.0)
            a.box("iceD", -0.2, 0.2, -0.02, 0.05, -0.2, 0.2, bevel=0, matrix=m)
            a.box("ice", -0.15, 0.15, -0.05, 0.0, -0.15, 0.15, bevel=0, matrix=m)
            a.box("iceL", -0.11, -0.03, -0.06, -0.045, 0.03, 0.11, bevel=0, matrix=m)
        for y in (-0.1, 0.5):  # иней на боках
            a.box("mainS", s * 0.6, s * 0.63, y - 0.14, y + 0.14, 1.5, 1.62, bevel=0)
    _mane(a)
    for d, pos, w, h in (((0.0, 0.3, 1.0), (0.0, -0.55, 2.3), 0.3, 0.7),
                         ((0.4, 0.4, 1.0), (0.22, -0.35, 2.24), 0.24, 0.5),
                         ((-0.4, 0.4, 1.0), (-0.22, -0.35, 2.24), 0.24, 0.5)):  # шипы на холке
        _crystal(a, pos, d, w, h, flat=0.6)


# ── Голова: волчий череп, вытянутая морда с большим носом, тяжёлый лоб, большие уши назад, бакенбарды ─────────


def head(a, p):
    a.box("main", -0.56, 0.56, -1.71, -0.9, 2.14, 3.02)  # череп
    a.box("main", -0.6, 0.6, -1.6, -1.0, 2.24, 2.84, bevel=0.03)  # скулы шире
    a.box("mainL", -0.6, 0.6, -1.78, -1.2, 2.96, 3.14)  # тяжёлый лоб над глазами
    a.box("mainS", -0.56, 0.56, -1.79, -1.74, 2.95, 2.99, bevel=0)  # тень под лбом
    # морда-клин: широкая у скул, сужается вперёд к носу (дизайнер v3: не коробка)
    a.prism("main", [(-0.44, -1.66), (0.44, -1.66), (0.18, -2.36), (-0.18, -2.36)], 2.24, 2.56, axis="z")
    a.prism("mainL", [(-0.3, -1.66), (0.3, -1.66), (0.12, -2.32), (-0.12, -2.32)], 2.54, 2.66, axis="z", bevel=0.02)
    a.prism("main", [(-0.24, -1.6), (0.24, -1.6), (0.14, -1.86), (-0.14, -1.86)], 2.64, 2.98, axis="z", bevel=0.02)
    a.prism("nose", [(-0.08, 2.48), (0.08, 2.48), (0.15, 2.62), (-0.15, 2.62)], -2.46, -2.3, axis="y")  # нос
    a.box("noseL", -0.1, 0.0, -2.47, -2.38, 2.58, 2.62, bevel=0)
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.03, 0.1), -2.48, -2.46, 2.5, 2.55, bevel=0)  # ноздри
        x = s * 0.15  # клыки вниз от края морды
        a.frustum("tooth", (x - 0.04, x + 0.04, -2.28, -2.2), (x, x, -2.24, -2.24), 2.27, 2.1, bevel=0)
        # ухо: большой треугольник ступенями, наклонён назад и наружу, голубое нутро
        ear = [(-0.3, 0.0), (0.3, 0.0), (0.16, 0.5), (0.02, 0.98), (-0.02, 0.98), (-0.16, 0.5)]  # острое
        m = BK.at(s * 0.36, -1.15, 3.0, roll=s * 10.0, pitch=10.0)
        a.prism("main", ear, -0.14, 0.14, axis="y", matrix=m)
        a.prism("ear", BK.scaled(ear, 0.62, 0.0, 0.12), -0.17, -0.12, axis="y", bevel=0, matrix=m)  # голубая середина
        # бакенбарды: зубцы меха назад-вбок, ступенями
        for k, (dz, ln) in enumerate(((0.12, 0.5), (-0.12, 0.6), (-0.34, 0.46))):
            z = 2.5 + dz
            a.prism("mainL" if k % 2 else "main", [(z - 0.13, -1.55), (z + 0.13, -1.55), (z - 0.06, -1.55 + ln)],
                    s * 0.56, s * 0.72, axis="x", bevel=0, matrix=C.tilt((s * 0.6, -1.4, z), "Z", s * 24.0))
    for d, pos, w, h in (((0.0, 0.2, 1.0), (0.0, -1.35, 3.12), 0.22, 0.48),
                         ((0.5, 0.3, 1.0), (0.14, -1.25, 3.1), 0.16, 0.34),
                         ((-0.5, 0.3, 1.0), (-0.14, -1.25, 3.1), 0.16, 0.34)):  # иней на макушке
        _crystal(a, pos, d, w, h, flat=0.6)


def jaw(a, p):
    """Нижняя челюсть: белая, тёмная пасть и язык (видны, когда пасть открыта)."""
    a.prism("main", [(-0.32, -1.72), (0.32, -1.72), (0.15, -2.26), (-0.15, -2.26)], 2.06, 2.27, axis="z")  # клин
    a.prism("dark", [(-0.28, -1.76), (0.28, -1.76), (0.12, -2.2), (-0.12, -2.2)], 2.26, 2.29, axis="z", bevel=0)
    a.box("pattern", -0.1, 0.1, -2.06, -1.88, 2.28, 2.32, bevel=0)


# ── Хвост: пушистый — ступенчатые массы дугой вверх-назад, кристаллы на конце и по верху ───────────────────────

TAIL = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.6, 0.06)), Vector((0.0, 1.14, 0.3)), Vector((0.0, 1.52, 0.74)),
        Vector((0.0, 1.66, 1.24))]  # дуга назад и вверх
TAIL_R = (0.3, 0.38, 0.4, 0.36, 0.28)


def tail(a, p):
    """Пушистый хвост из кристаллов: тонкая белая основа, вокруг каждого звена — пучок осколков наружу и назад."""
    for i, (q, r) in enumerate(zip(TAIL, TAIL_R)):
        C.blob(a, "main" if i % 2 == 0 else "mainL", tuple(q), r, r, r * 1.1, n=3, cut=0.3)
    for i in range(1, len(TAIL)):
        q, d = TAIL[i], (TAIL[i] - TAIL[i - 1]).normalized()
        side = Vector((1.0, 0.0, 0.0))
        up = d.cross(side).normalized()  # наружу от дуги (вверх-назад)
        for k, (u, w, h) in enumerate(((up, 0.26, 0.62), (up * 0.6 + side * 0.8, 0.22, 0.5),
                                       (up * 0.6 - side * 0.8, 0.22, 0.5), (-up * 0.3 + side, 0.18, 0.4),
                                       (-up * 0.3 - side, 0.18, 0.4))):
            _crystal(a, q + u.normalized() * TAIL_R[i] * 0.7, u + d * 0.7, w * (1.0 + 0.1 * i), h * (1.0 + 0.1 * i),
                     flat=0.55, key="iceD" if (i + k) % 3 == 0 else "ice")
    end, d = TAIL[-1], (TAIL[-1] - TAIL[-2]).normalized()
    _crystal(a, end + d * 0.12, d, 0.44, 1.1)  # кристалл на кончике


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), lambda a: tail(a, p))


# ── Ноги: белые блоки, голубые «носки» инея, лапа набора с голубыми когтями ─────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.42, 0.36, tiers=2, front=0.06 if front else 0.0, back=0.0 if front else 0.12,
           sx=0.9, cut=0.3)


def lower(a, length, front):
    L.limb(a, "main", length, 0.34, 0.32, tiers=2, cap=0.7, tail=0.0, sx=0.92, cut=0.3)
    # иней: голубой «носок» ступенями — нижний ряд сплошной, над ним зубцы разной высоты
    z0 = -length
    a.box("ice", -0.34, 0.34, -0.35, 0.35, z0, z0 + 0.18, bevel=0.01)
    for k, (x, h) in enumerate(((-0.24, 0.2), (-0.08, 0.32), (0.08, 0.14), (0.24, 0.26))):
        a.box("iceD" if k % 2 else "ice", x - 0.08, x + 0.08, -0.355, -0.3, z0 + 0.17, z0 + 0.17 + h, bevel=0)


def foot(a, front, name):
    BK.paw_cat(a, toes=4, claws=True, key="main", toe="mainS", groove="mainD", pad="iceD", claw="claw",
               m=BK.at(k=PAW_K))


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -2.5, 2.6))


def build(pose="idle"):
    """Строит ледяного волка в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
    "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
})
