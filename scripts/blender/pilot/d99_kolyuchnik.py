"""Концепт D99, зона 1 «Свалка», Common: «Колючник» (D99Kolyuchnik) — пушистый чудик с иглами из мягкой проволоки.

Что делает: строит в текущей сцене Blender монстра на «наборе босса» (boss_kit.py: глаза, веки, брови, нос-пятачок,
рот, румянец, кошачьи лапы, палитра «Ржавчина») в позах idle, run_a, run_b, pov и gag; сборка позы и ног —
kit_beast.py. Своё — тело-шар ступенями, светлая маска морды, ушки и иглы-проволочки с бусинами. Пачка Свалки 1.
Замысел (D99, список v2 №7): шар рыжего меха, со спины и с боков торчат мягкие проволочки бирюзового цвета с
круглыми светлыми бусинами на концах (не шипы: кончики круглые); спереди — светлая маска, пятачок, большие глаза,
улыбка. Лапки короткие. Гэг «фантики»: наколол на иглы цветные фантики и гордо показывает — встал на задние лапки.
Части (18): Body, Head, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md (чек-лист D99).
Зависит от Blender, kit_beast.py, boss_kit.py, d99_kit.py, d39_limbs.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d39_limbs as L  # noqa: E402
import kit_beast as KB  # noqa: E402
from mathutils import Vector  # noqa: E402

C = KB.C

ID = "D99Kolyuchnik"
NAME_RU = "Колючник"
RARITY = "Common"
ZONE = 1
NOTES = [
    "Идея (D99): Common Свалки — пушистый чудик с иглами из мягкой проволоки. Пачка Свалки 1 на наборе босса.",
    "Силуэт: со всех сторон — шар с ореолом проволочек с круглыми бусинами; спереди — светлая маска с пятачком; "
    "сбоку — шар на коротких лапках, проволочки отогнуты назад; сзади — плотная «шапка» проволочек.",
    "Цвета (палитра «Ржавчина»): рыжий мех, бирюзовые проволочки, светлые бусины и маска, розовый пятачок.",
    "Набор: глаза, веки, брови «домиком», нос-пятачок, улыбка «W» (гэг — широкая улыбка), румянец; кошачьи лапки "
    "со светлыми пальцами. Украшений нет (Common): вместо них — проволочки-узор.",
    "Гэг (поза gag): наколол на проволочки цветные фантики — встал на задние лапки и показывает их, улыбка до ушей.",
    "Сходство: мордочка и мех, не железный шар — не Ferroseed; не ёжик Соник: круглый, без игл-шипов.",
]
PALETTE = BK.palette("junk_rust", wrapA="FF6FB5", wrapB="FFD23F", wrapC="5C7CFA")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт спереди / сбоку / сзади", True, "шар с ореолом проволочек; маска с пятачком; «шапка» сзади"),
    ("морда и лапы из набора", True, "глаза, веки, брови, пятачок, улыбка, румянец; кошачьи лапки"),
    ("палитра зоны, 6 цветов", True, "«Ржавчина»: рыжий, бирюза, светлый, тёмный, розовый; фантики — гэг"),
    ("узор (Common)", True, "бирюзовые проволочки с бусинами — узор и силуэт"),
    ("гэг меняет силуэт", True, "встал на задние лапки, на проволочках фантики"),
]

K = 1.0
DROP = 0.0
BALL_C, BALL_R = Vector((0.0, 0.15, 1.42)), (1.12, 1.08, 1.04)
BODY_C = BALL_C
NECK = Vector((0.0, -0.4, 1.3))
HEAD_P = NECK
EYE_CAM = (0.0, -1.1, 1.65)
POV_PITCH = 8.0
POV_LENS = 16.0

FACE = BK.FaceLayout(front=-1.02, eye=(0.38, 1.66), eye_w=0.5, eye_h=0.84, brow=(0.03, 0.38), nose=(1.3, 0.42),
                     nose_y=-1.08, mouth=(1.02, 0.56), mouth_y=-1.035, cheek=(0.62, 1.18, 0.24), cheek_y=-1.0)
FACE_STYLE = {"eye_h": 0.84, "cut": 0.22, "round": True, "nose": "pig", "nose_key": "pad", "cheek": "blush",
              "lid_key": "lightS", "brow_len": 1.2, "brow_thick": 0.26}

LEGS = {
    "FL": (0.62, -0.35, 0.62, 0.3, 0.28, True),
    "FR": (-0.62, -0.35, 0.62, 0.3, 0.28, True),
    "BL": (0.64, 0.72, 0.62, 0.3, 0.28, False),
    "BR": (-0.64, 0.72, 0.62, 0.3, 0.28, False),
}
YAW = 12.0
PAW_K = 0.55
ANK = 0.29 * PAW_K
SOLE = [(-0.84 * PAW_K, -0.29 * PAW_K), (0.3 * PAW_K, -0.29 * PAW_K)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.75 * PAW_K, -0.2 * PAW_K)

_STAND = {"FL": (-0.05, ANK, 0.0), "FR": (-0.02, ANK, 0.0), "BL": (0.05, ANK, 0.0), "BR": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (0.0, 0.0, 6.0), "look": (0.05, 0.02), "cover": 0.0,
             "brow": "kind", "mouth": "smile", "wrappers": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 4.0, "head": (0.0, 3.0, 0.0), "look": (0.0, -0.03), "cover": 0.12,
              "brow": "calm", "mouth": "open", "wrappers": False,
              "legs": {"FR": (-0.3, ANK, 12.0), "BL": (-0.24, ANK, 8.0), "FL": (0.26, ANK + 0.08, -28.0),
                       "BR": (0.3, ANK + 0.08, -30.0)}},
    "run_b": {"lift": 0.1, "pitch": -2.0, "head": (0.0, -2.0, 0.0), "look": (0.0, -0.03), "cover": 0.12,
              "brow": "calm", "mouth": "open", "wrappers": False,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.14, 0.4, 25.0),
                       "BR": (0.14, 0.38, -25.0)}},
    "gag": {"lift": 0.32, "pitch": -24.0, "head": (0.0, -6.0, -6.0), "look": (0.0, 0.08), "cover": 0.0,
            "brow": "surprised", "mouth": "grin", "wrappers": True,
            "legs": {"FL": (-0.1, 0.95, -30.0), "FR": (-0.05, 0.9, -30.0), "BL": (-0.2, ANK, 0.0),
                     "BR": (-0.2, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Тело: шар меха ступенями, светлое брюхо, проволочки с бусинами (со спины и с боков) ─────────────────────────


def _wires():
    """Точки и направления проволочек: равномерно по шару (спираль), кроме морды и низа."""
    out = []
    n = 96
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        t = i * math.pi * (3 - math.sqrt(5))
        d = Vector((r * math.cos(t), r * math.sin(t), z))
        if d.y < -0.3 or d.z < -0.2 or (d.y < 0.1 and d.z < 0.15):
            continue
        out.append(d)
    return out


WIRES = _wires()


def body(a, p):
    rx, ry, rz = BALL_R
    C.blob(a, "main", tuple(BALL_C), rx, ry, rz, n=7, z0=0.42)
    BK.oct_z(a, "light", -0.62, 0.62, -0.7, 0.6, 0.24, 0.4, 0.5)  # светлое брюхо снизу
    for i, d in enumerate(WIRES):
        base = BALL_C + Vector((d.x * rx, d.y * ry, d.z * rz)) * 0.9
        out = (d + Vector((0.0, 0.55, 0.15))).normalized()
        ln = 0.58 + 0.08 * ((i * 7) % 3)
        tip = base + out * (ln + 0.12)
        mid = base + out * (ln * 0.55)
        BK.bar(a, "pattern", base, tip, 0.1)
        C.disc(a, "light", tip.x, tip.y, 0.12, tip.z - 0.1, tip.z + 0.1, n=6, bevel=0)  # бусина
        if p.get("wrappers") and i % 3 == 1 and d.z > 0.0:  # гэг: фантики на проволочках сверху
            m = BK.at(*mid.lerp(tip, 0.45), yaw=math.degrees(math.atan2(out.x, -out.y)), roll=25.0)
            wrap = [(-0.24, -0.14), (0.24, -0.14), (0.32, 0.0), (0.24, 0.14), (-0.24, 0.14), (-0.32, 0.0)]
            a.prism(("wrapA", "wrapB", "wrapC")[i % 9 // 3], wrap, -0.025, 0.025, axis="y", bevel=0, matrix=m)
            a.prism("lightS", [(-0.06, -0.14), (0.06, -0.14), (0.06, 0.14), (-0.06, 0.14)], -0.03, 0.03, axis="y",
                    bevel=0, matrix=m)


# ── Голова: светлая маска морды на передней стороне шара, ушки ──────────────────────────────────────────────────


def head(a, p):
    BK.oct_y(a, "light", -0.86, 0.86, 0.78, 2.0, 0.34, -1.0, -0.55)  # маска морды
    BK.oct_y(a, "light", -0.7, 0.7, 0.86, 1.92, 0.28, -1.025, -0.95)
    for s in (1, -1):  # ушки: круглые, розовые внутри
        m = BK.at(s * 0.62, -0.25, 2.24, roll=s * 20.0)
        a.prism("main", BK.regular_oct(0.0, 0.0, 0.24), -0.12, 0.12, axis="y", matrix=m)
        a.prism("pad", BK.regular_oct(0.0, -0.02, 0.13), -0.145, -0.12, axis="y", bevel=0, matrix=m)


# ── Ноги: короткие, кошачья лапа набора ─────────────────────────────────────────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.25, 0.2, tiers=2, front=0.03 if front else 0.0, back=0.0 if front else 0.04,
           sx=0.85)


def lower(a, length, front):
    L.limb(a, "main", length, 0.2, 0.18, tiers=2, cap=0.7, tail=0.0, sx=0.9)


def foot(a, front, name):
    BK.paw_cat(a, toes=4, toe="light", groove="mainD", m=BK.at(k=PAW_K))


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -1.1, 1.45))


def build(pose="idle"):
    """Строит Колючника в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec()
