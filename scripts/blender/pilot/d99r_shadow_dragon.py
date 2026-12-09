"""Концепт по референсу владельца (2026-12-09), Epic: «Теневой дракон» (D99rShadowDragon).

Что делает: строит в текущей сцене Blender теневого дракона по референсу владельца в стиле наших боссов (D39) в
позах idle, run_a, run_b, pov и gag. Анатомия, крылья, хвост и ноги — общий каркас ref_dragon.py (как у огненного
дракона на референсе); морда и лапы — из набора босса (boss_kit.py); сборка позы — kit_beast.py.
По референсу: тёмное графитово-фиолетовое тело, сиреневые брюшные щитки, аметистовые рога, гребни и шипы,
светящиеся глаза и зубы, фиолетовая перепонка крыльев, кристаллы на плечах и бёдрах, большой кристалл на конце
хвоста, сиреневые когти.
Гэг «рык»: пасть открыта (светится), крылья распахнуты, голова вверх.
Части (21): Body, Head, Jaw, Tail, WingL/R, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md.
Зависит от Blender, ref_dragon.py, kit_beast.py, boss_kit.py.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import kit_beast as KB  # noqa: E402
import ref_dragon as RD  # noqa: E402

ID = "D99rShadowDragon"
NAME_RU = "Теневой дракон"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39): анатомия, цвета и детали — с референса.",
    "Силуэт: как у огненного дракона на референсе — грудь, шея вверх, большая голова с рогами, крылья, хвост дугой; "
    "своё — аметистовые рога и большой кристалл на конце хвоста, светящиеся глаза.",
    "Цвета: тёмное графитово-фиолетовое тело (кольца D39), сиреневые щитки, аметист (рога, шипы, кристаллы, "
    "перепонка), свечение глаз и пасти.",
    "Набор: глаза (светятся), веки, сердитые брови; лапы с когтями; кристаллы; чешуя рядами.",
    "Гэг (поза gag): рык — светящаяся пасть открыта, крылья распахнуты, голова вверх.",
    "Сходство: проверить — не Ender Dragon (не чёрный и длинный, а пухлый на четырёх с кристаллами).",
]
PALETTE = BK.palette("junk_mazut", main="3E3550", pattern="5E4A80", light="7A6498", dark="1E1A28", metal="B57BEA",
                     gem="B57BEA", spike="B57BEA", horn="C894F2", frill="9A6AD6", frillD="7A50B8",
                     membrane="8E5CC8", membraneD="B57BEA", claw="B57BEA", neonEye="E27CFF", neonIris="F7D6FF",
                     neonIrisD="E9A8FF", pupil="FFFFFF", neonTooth="F2A6FF", neonMouth="C860F0", brow="241E30",
                     lash="1E1A28", gemL="EAD2FF", crystal="B57BEA", crystalL="E6CCFF")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт как на референсе", True, "грудь, шея вверх, рога, крылья, хвост с кристаллом"),
    ("морда и лапы из набора", True, "глаза (светятся), веки, брови; лапы с когтями"),
    ("цвета референса, 6", True, "графит, фиолетовый, сиреневый, тёмный, аметист, свечение"),
    ("узор и украшения (Epic)", True, "чешуя рядами, щитки; кристаллы на плечах, бёдрах и хвосте"),
    ("гэг меняет силуэт", True, "крылья распахнуты, пасть открыта, голова вверх"),
]
FACE_STYLE = {"eye_h": 0.72, "cut": 0.14, "round": False, "nose": None, "cheek": None, "lid_key": "mainS",
              "brow_len": 1.5, "brow_thick": 0.3, "mouth": False, "white_key": "neonEye", "iris_key": "neonIris"}


def _crystal_tip(a, end):
    """Большой кристалл на конце хвоста, наклонён назад; у основания — два малых."""
    KB.crystal(a, "crystal", "crystalL", 0.42, 1.0, m=BK.at(end.x, end.y, end.z - 0.1, pitch=-18.0))
    for s in (1, -1):
        KB.crystal(a, "crystal", "crystalL", 0.2, 0.42, m=BK.at(s * 0.16, end.y + 0.05, end.z - 0.12, roll=s * 30.0))


V = {"spike": "spike", "horn": "horn", "frill": "frill", "membrane": "membrane", "membraneD": "membraneD",
     "claw": "claw", "brow_gem": False, "body_gems": True, "tail_tip": _crystal_tip, "tooth": "neonTooth",
     "mouth": "neonMouth", "mouth_line": "neonMouth"}
RD.install(sys.modules[__name__], V)
