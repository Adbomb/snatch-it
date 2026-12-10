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

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import kit_beast as KB  # noqa: E402
import ref_dragon as RD  # noqa: E402
from mathutils import Matrix  # noqa: E402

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
PALETTE = BK.palette("junk_mazut", main="241D2E", mainL="30283C", mainD="16111F", mainS="1E1828", pattern="30283C",
                     light="6E5A86", lightD="584870", dark="16121E", metal="A866D0", gem="B070D8", gemL="EAD2FF",
                     spike="9A58C4", horn="A866D0", hornL="E2C2FF", hornD="7A44A0", frill="7E4AA8", membrane="5A2F7E",
                     membraneD="2E2242", claw="B07CD8", patch="4A3E5C", neonEye="E070FF", neonIris="FAD8FF",
                     neonIrisD="EBA8FF", pupil="FFFFFF", tooth="D4B4F2", neonMouth="C056F0", brow="1E1828",
                     lash="16121E", crystal="A866D0", crystalL="E2C2FF", rim="5A3478")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт как на референсе", True, "грудь, шея вверх, рога, крылья, хвост с кристаллом"),
    ("морда и лапы из набора", True, "глаза (светятся), веки, брови; лапы с когтями"),
    ("цвета референса, 6", True, "графит, фиолетовый, сиреневый, тёмный, аметист, свечение"),
    ("узор и украшения (Epic)", True, "чешуя рядами, щитки; кристаллы на плечах, бёдрах и хвосте"),
    ("гэг меняет силуэт", True, "крылья распахнуты, пасть открыта, голова вверх"),
]
FACE_STYLE = {"eye_h": 0.74, "cut": 0.2, "round": False, "nose": None, "cheek": None, "lid_key": "mainD",
              "brow_len": 1.7, "brow_thick": 0.36, "mouth": False, "white_key": "neonEye", "iris_key": "neonIris"}


def _crystal_tip(a, end, d):
    """Большой кристалл на конце хвоста по оси хвоста; у основания — три малых."""
    up = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation(end) @ up
    a.box("mainS", -0.2, 0.2, -0.2, 0.2, -0.1, 0.12, matrix=m)  # гнездо
    KB.crystal(a, "crystal", "crystalL", 0.46, 1.1, m=m @ BK.at(z=0.05))
    for k in range(3):
        KB.crystal(a, "crystal", "crystalL", 0.2, 0.46, m=m @ BK.at(yaw=k * 120.0) @ BK.at(0.0, -0.2, 0.0, pitch=30.0))


V = {"spike": "spike", "horn": "horn", "hornD": "hornD", "frill": "frill", "membrane": "membrane",
     "membraneD": "membraneD", "claw": "claw", "patch": "patch", "brow_gem": False, "body_gems": True,
     "tail_tip": _crystal_tip, "tooth": "tooth", "mouth": "neonMouth",
     "horn_crystal": True, "mouth_glow": True, "leg_glow": True}
POSES = copy.deepcopy(RD.POSES)  # пасть приоткрыта — видно свечение внутри
for _name, _jaw in (("idle", 14.0), ("run_a", 16.0), ("run_b", 16.0)):
    POSES[_name]["jaw"] = _jaw
POSES["pov"] = POSES["run_a"]
# v5: подобрано по наложению на свой референс (overlay_tune, tune/shadow_dragon.json)
POSES["idle"].update(head=(30.0, 6.0, 3.0), wing=(18.0, 4.0), wing_k=1.08, tail_k=(1.1, 0.85))
POSES["idle"]["legs"] = dict(POSES["idle"]["legs"], FR=(-0.55, RD.ANK, 0.0))
LEGS = dict(RD.LEGS, FR=(-0.55,) + RD.LEGS["FR"][1:])
HEAD_OFF = (0.0, 0.2, 0.95)
HEAD_S = 1.17
K = 0.78  # кристаллы рогов выше — чуть меньше масштаб
RD.install(sys.modules[__name__], V)
