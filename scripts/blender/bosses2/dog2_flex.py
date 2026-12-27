"""Босс 1 «Сторожевой пёс», новый вид, гибкое тело (владелец 2026-12-27: «как каменный»; DESIGN D142 п. 10) — ПРОБА, в игре нет.

Та же форма и краски, что в dog2.py, но подвижных частей 25, а не 18: таз отдельно от груди (шов под поясным ремнём), шея с
ошейником и цепями, кисти, стопы, конец хвоста. Грудь — по-прежнему Torso с той же точкой вращения: дорожка корпуса подходит.
Ноги и хвост крепятся к тазу. В каждом новом сгибе — меховой шар вокруг точки вращения: при любом повороте щели закрывает он.

Запуск — как у dog2.py; запекание — boss2_export.py -- dog2_flex bake <карта> [ss] | dog2_flex join.
Зависит от: dog2.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as D  # noqa: E402
from dog2 import *  # noqa: E402,F401,F403
from dog2 import G, H, KIT, M, MODEL, S, SIDES, SLIM, V, colors  # noqa: E402,F401

D.OWN.update(pelvis="Pelvis", neck="Neck", collar="Neck", hand="FHand", foot="BFoot", tip="TailTip")
NAME, POSES = "Boss1Dog2Flex", "dog2_poses"
WAIST = (0, 1655, 806)  # середина поясного ремня
WRIST = (229, 145, 1)  # в осях руки (dog2.G)
RIG = {"Torso": (None, D.RIG["Torso"][1]), "Pelvis": ("Torso", WAIST), "Neck": ("Torso", (0, 1503, 634)), "Head": ("Neck", (0, 1437, 607)),
       "Jaw": ("Head", D.RIG["Jaw"][1]), "Tail": ("Pelvis", D.RIG["Tail"][1]), "TailTip": ("Tail", (0, 1822, 905))}
for _t, _s in SIDES:
    for _n, _up in (("Eyelid", "Head"), ("Ear", "Head"), ("FUpper", "Torso"), ("FLower", "FUpper" + _t), ("BUpper", "Pelvis"), ("BLower", "BUpper" + _t), ("Chain", "Neck")):
        RIG[_n + _t] = (_up, D.RIG[_n + _t][1])
    D.SLIM["on"] = True
    _p = G(*WRIST)
    D.SLIM["on"] = False
    RIG["FHand" + _t] = ("FLower" + _t, (_s * (118 + (_p[0] - 118) * 0.9), _p[1], _p[2]))
    RIG["BFoot" + _t] = ("BLower" + _t, (_s * 88, 1724, 1026))
MAPS = {"Head": D.MAPS["Head"], "Body": ("Torso", "Pelvis", "Neck", "Tail", "TailTip", "ChainL", "ChainR"),
        "Limbs": (*D.MAPS["Limbs"], "FHandL", "FHandR", "BFootL", "BFootR")}


def ball(a, key, c, r, s=0, n=8, rings=(-0.92, -0.5, 0.0, 0.5, 0.92)):
    """Меховая вставка: гранёный шар c, полуоси r; s = 0 — на середине."""
    pts = [(c[0] + r[0] * z, c[1] + r[1] * math.cos(t) * math.sqrt(1 - z * z), c[2] + r[2] * math.sin(t) * math.sqrt(1 - z * z))
           for z in rings for t in (math.tau * (i + 0.5) / n for i in range(n))]
    H(a, key, pts, s or 1)


def joints(a):
    a.group = "Pelvis"
    ball(a, "furD", WAIST, (90, 103, 103), n=10)
    a.group = "TailTip"
    ball(a, "furT", (0, 1822, 903), (26, 27, 30), n=6)
    for t, s in SIDES:
        a.group = "FUpper" + t
        ball(a, "furD", (208, 1590, 780), (47, 43, 43), s)  # локоть: на сильном сгибе был виден срез плеча
        a.group = "FHand" + t
        SLIM["on"] = True
        ball(a, "furD", G(*WRIST), (32, 41, 41), s)
        SLIM["on"] = False
        a.group = "BFoot" + t
        ball(a, "furB", (86, 1724, 1024), (27, 31, 31), s)


def build():
    a = D.build()
    joints(a)
    return a


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "dog2_flex")
