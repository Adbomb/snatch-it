"""Производственная модель пилота П0 (D78): концепт → части Motor6D ≤ 3 500 треугольников → карты → FBX и rig.json.

Запуск (из корня репозитория, Blender в фоне; тяжёлое — по одному существу за раз):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/pilot_prod/build.py -- <репо> <модуль> [ключи]
  <модуль> — файл scripts/blender/pilot/<модуль>.py без .py (devourer_vending, canteen_camel, can_scorpion,
  junk_tire_turtle…).
Ключи: set=pilot — папка набора в assets/models/monsters/ и assets/textures/monsters/ (у модулей junk_* по умолчанию
  junk — Свалка, Э3); tex=1024 — размер карт; ss=2 — запас запекания цвета и нормалей (карта tex·ss, потом
  усреднение до tex; 4 — как D39 v2, памяти в 4 раза больше); budget=3500 — предел треугольников; quick — без
  развёртки, запекания и FBX (части, счёт, rig.json — быстро проверить бюджет и точки вращения); nodecals — мелкие
  накладки остаются геометрией; cage=0.1 — вынос клетки запекания (меньше — без полос на ступенях морды, но
  накладка выше клетки теряет верх); fixcage=0.02 — клетка второго запекания для текселей, где луч основной клетки
  попал в изнанку соседней детали (0 — выключить); noao — без окклюзии в цвете; keepfx — оставить гэг-эффекты
  (Splash, Candy, Water); blend — сохранить .blend модели.

Как делает (docs/MONSTER_PIPELINE.md):
1. Концепт build("idle") как есть (фаски 0.012, накладки, кольца D39 в материалах) — «высокая» модель, источник карт.
2. Тот же build("idle") ещё раз с подменами — «низкая» модель: фаски выключены (art_style._bevel), тонкие и мелкие
   накладки на деталях (зрачки, блики, знаки, заклёпки) не строятся — они уходят в карты; скрытые внутри части грани
   убирает сам Art.build и creature_kit.drop_enclosed; плоские стыки сливаются (dissolve_limit 1°), всё в треугольники.
   Если больше бюджета — по шагам: многоугольники дисков ≤ 8 сторон, слияние до 5°, и только потом «слепое» упрощение
   COLLAPSE (с предупреждением — смотреть силуэт на листе compare).
3. Части — по объектам концепта (одна часть = один меш = один Motor6D); точки вращения — суставы из joints, середина
   касания с родителем или точка рамки (таблица SPECS), ноги и руки — сами по именам (Thigh/Shin/Foot, Upper/Lower/Paw,
   Femur/Tibia, ArmUpper/ArmLower/Fist|Claw).
4. Все части — один меш: развёртка (Smart UV 66°, выравнивание островов, упаковка 0.003 — как D39 v2), части разнесены
   по x (окклюзия и лучи только своей части), запекание «с высокой на низкую» (Cycles, selected to active): цвет
   (EMIT, ×ss), окклюзия (×1), нормали (касательные, OpenGL, ×ss);
   цвет = цвет × (0.72 + 0.28 × окклюзия), как в art_style.
5. Меш режется обратно на части с началом координат в точке вращения → FBX (как art_style.export_fbx), rig.json в осях
   Roblox (родитель, pivot, center, size, роль CreatureAnim, предел сустава D78, EyeCam), проверка joint_check.

Пишет: assets/models/monsters/<набор>/<ID>.fbx (объекты Art_<ID>_<Часть>), <ID>.rig.json;
  assets/textures/monsters/<набор>/<ID>_color.png, <ID>_normal.png (у Common ещё *_512.png — D64: Common 512²).
Печатает строки «[prod] …» и в конце «DONE <ID>» (ошибка — «FAIL <ID>», код 1). Ничего не загружает.
Зависит от Blender 5.2 (bpy, bmesh, numpy), scripts/blender/art_style.py, concepts510/ck.py, creature_kit.py,
joint_check.py и модуля концепта scripts/blender/pilot/<модуль>.py (договор — pilot/run.py).
"""

import importlib
import json
import math
import os
import re
import sys
import time
import traceback
from types import SimpleNamespace

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.dirname(HERE)  # scripts/blender
for _p in (os.path.join(BL, "pilot"), os.path.join(BL, "concepts510"), BL):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import art_style as S  # noqa: E402
import ck  # noqa: E402
import creature_kit as CK  # noqa: E402
from joint_check import check_bends, check_joints  # noqa: E402

T0 = time.perf_counter()


def log(*args):
    print("[prod]", *args, flush=True)


# ── Аргументы ─────────────────────────────────────────────────────────────────────────────────────────────────

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    log("использование: blender --background --factory-startup --python scripts/blender/pilot_prod/build.py -- "
        "<репо> <модуль> [set=pilot] [tex=1024] [ss=2] [budget=3500] [quick] [nodecals] [noao] [keepfx] [blend]")
    sys.exit(2)
REPO = os.path.abspath(argv[0])
MODNAME = os.path.splitext(os.path.basename(argv[1]))[0]
OPTS = {k: v for k, _, v in (a.partition("=") for a in argv[2:])}
TEX = int(OPTS.get("tex") or 1024)
SS = max(1, int(OPTS.get("ss") or 2))
BUDGET = int(OPTS.get("budget") or 3500)
QUICK = "quick" in OPTS
DECALS = "nodecals" not in OPTS
USE_AO = "noao" not in OPTS
KEEP_FX = "keepfx" in OPTS
SAVE_BLEND = "blend" in OPTS

SET = OPTS.get("set") or {"junk_": "junk", "flea_": "flea"}.get(MODNAME[:5], "pilot")  # набор: пилот П0, Свалка (Э3)…
MODELS = os.path.join(REPO, "assets", "models", "monsters", SET)
TEXDIR = os.path.join(REPO, "assets", "textures", "monsters", SET)

# ── Числа конвейера ───────────────────────────────────────────────────────────────────────────────────────────

FX_PARTS = {"Splash", "Candy", "Water"}  # летящие капли и батончики гэга — не части скелета (эффект в игре — вопрос)
DECAL_T = 0.06  # накладка тоньше этого (стады) — в карты
DECAL_SMALL = 0.1  # деталь, у которой все размеры меньше этого, — в карты
DECAL_REACH = 0.09  # …если все её вершины ближе этого к оставшейся геометрии своей части (лежит на детали)
DECAL_SIDE = 0.015  # …и над поверхностью, а не сбоку от края (реснички под веком остаются геометрией)
DECAL_TOUCH = 0.01  # детали касаются (вершина ближе этого к другой или внутри неё) — граф опор накладок
CAGE = 0.1  # вынос «клетки» низкой модели при запекании: выше самой высокой накладки (ключ cage=, SPECS "cage")
RAY = 0.3  # дальность луча от клетки к высокой модели
# клетка второго запекания — для текселей, где луч основной клетки попал в изнанку соседней детали (ключ fixcage=)
FIX_CAGE = float(OPTS.get("fixcage") or 0.02)
FIX_DOT = 0.3  # …найденная грань повёрнута к своей меньше этого косинуса (изнанка, бок соседней детали)
BAKEFIX = {}  # итог исправления изнанки → rig.json maps
CONTACT = 0.08  # вершины части ближе этого к родителю — место крепления (точка вращения «contact»)
NGON_CAP = 8  # шаг 2 лесенки бюджета: многоугольники дисков и труб ≤ 8 сторон
PROJECT_ANGLE, PACK_MARGIN = 66, 0.003  # развёртка как у D39 v2 (creature_kit.D39V2)
SAMPLES = {"color": 4, "ao": 64, "normal": 8}
COMMON_TEX = 512  # D64 / MONSTER_PLAN §2: Common 512², Rare и выше 1024²

# Пределы суставов D78 (MONSTER_PLAN §2, правка дизайнера 2026-11-30), градусы.
# Остальным суставам (плечо, локоть, челюсть, веки…) D78 предела не задаёт — в rig.json null.
LIMITS = {"hip": (-50, 60), "knee": (0, 130), "ankle": (-40, 40), "spine": (-15, 15), "neck": (-30, 30),
          "tail": (-35, 35)}
CLIPS = {"required": ["idle", "run", "walk", "struggle"], "optional": ["pounce"], "run_cycle_s": 0.5}

# Ноги и руки по именам частей: приставка → (семейство, уровень 0 верх / 1 середина / 2 стопа-кисть)
LIMB_PREFIX = (("ArmUpper", "arm", 0), ("ArmLower", "arm", 1), ("Upper", "leg", 0), ("Lower", "leg", 1),
               ("Thigh", "leg", 0), ("Shin", "leg", 1), ("Femur", "leg", 0), ("Tibia", "leg", 1), ("Foot", "leg", 2),
               ("Paw", "leg", 2), ("Hoof", "leg", 2), ("Fist", "arm", 2), ("Claw", "arm", 2), ("Hand", "arm", 2))
JOINT_WORDS = {"leg": ("hip", "knee", "ankle"), "arm": ("shoulder", "elbow", "wrist")}
LIMB_ROLES = {"leg": ("leg", "leg", "paw"), "arm": ("arm", "arm", "paw")}
LIMB_LIMITS = {"leg": ("hip", "knee", "ankle"), "arm": (None, None, None)}


def _devourer_hinge(m):
    """Ось лотка-челюсти Автомата (в модуле — локальная hinge в build): нижний край пасти в координатах корпуса."""
    return m.body_point(m.rig_pose("idle"), (m.MOUTH_X, -0.97, 1.15))


# Части кроме ног и рук: имя → (родитель, роль CreatureAnim, точка вращения, предел D78 или None).
# Точка вращения: ("joint", имя) | ("joints_mid", (имена…)) | ("bbox", fx, fy, fz) — доли рамки части (y: 0 — морда,
# 1 — зад; z: 0 — низ) | ("contact",) — середина касания с родителем | ("call", f(модуль) → (x, y, z) в сцене) |
# ("local", f(модуль) → точка в осях детали) — через матрицу Art.transform самой части в позе idle (модуль ставит
# деталь этой матрицей: шарнир, вокруг которого он её поворачивает, — точно на месте; числа модуля не повторяются) |
# ("local_of", часть, f(модуль)) — то же в осях другой части (основание шеи в осях корпуса) |
# ("in", глубина, точка) — любая точка выше, утопленная на глубину в родителя (к середине его рамки): брови, веки и
# уши лежат на голове — ось внутри головы, сгиб не раскрывается (joint_check.check_bends).
SPECS = {
    "CanteenCamel": {
        "eye_part": "Head",
        "parts": {
            "Body": ("Root", "body", ("bbox", 0.5, 0.5, 0.5), "spine"),
            "Neck": ("Body", "sway", ("contact",), "neck"),
            "Head": ("Neck", "head", ("contact",), "neck"),
            "Lids": ("Head", "lid", ("bbox", 0.5, 1.0, 0.35), None),  # внутри головы (веки выше её верха — 2026-12-01)
            "Jaw": ("Head", "jaw", ("bbox", 0.5, 1.0, 1.0), None),
            "Canteen": ("Body", "sway", ("contact",), None),
            "Cap": ("Canteen", "lid", ("bbox", 0.5, 1.0, 0.0), None),  # винтовая крышка (правка 2026-12-01)
            "Cork": ("Canteen", "lid", ("bbox", 0.5, 1.0, 0.0), None),  # прежнее имя пробки
            "Tail": ("Body", "tail", ("contact",), "tail"),
        },
    },
    "DevourerVending": {
        "eye_part": "Body",
        "keep_geometry": ("Coil",),  # спирали за стеклом — тонкие бруски, но это форма, а не накладка
        "parts": {
            "Body": ("Root", "body", ("joints_mid", ("hip_L", "hip_R")), "spine"),
            "BrowL": ("Body", "brow", ("bbox", 0.5, 0.5, 0.5), None),
            "BrowR": ("Body", "brow", ("bbox", 0.5, 0.5, 0.5), None),
            "Jaw": ("Body", "jaw", ("call", _devourer_hinge), None),
            "Coil": ("Body", "wheel", ("bbox", 0.5, 0.5, 0.5), None),
            "Tail": ("Body", "tail", ("contact",), "tail"),
        },
    },
    "CanScorpion": {
        "eye_part": "Body",
        "parts": {
            "Body": ("Root", "body", ("call", lambda m: m.CENTER), "spine"),
            "Tail1": ("Body", "tail", ("call", lambda m: m.TAIL[0]), "tail"),
            "Tail2": ("Tail1", "tail", ("call", lambda m: m.TAIL[2]), "tail"),
            "Can": ("Tail2", "sway", ("contact",), None),
        },
    },

    # Свалка, пачка 1 (Э3, D80): шарниры — точки, вокруг которых модуль сам поворачивает деталь («local»)
    "JunkTireTurtle": {
        "eye_part": "Head",
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Hub": ("Body", "wheel", ("local", lambda m: m.HUB_PIVOT), None),  # колёсный диск-спиннер (гэг)
            "Neck": ("Body", "sway", ("local_of", "Body", lambda m: m.NECK_BASE), "neck"),
            "Head": ("Neck", "head", ("local", lambda m: m.NECK_TOP), "neck"),
            "BrowL": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
            "BrowR": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
            "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_PIVOT), "tail"),
        },
    },
    "JunkCanCrab": {
        "eye_part": "Body",
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.CENTER), "spine"),
            "Jaw": ("Body", "jaw", ("local", lambda m: m.HINGE), None),  # крышка банки — рот на шарнире сверху
            "Key": ("Body", "wheel", ("local", lambda m: m.KEY_C), None),  # заводной ключ на дне (гэг)
        },
    },
    "JunkBucketHedgehog": {
        "eye_part": "Head",
        "cage": 0.08,  # при 0.1 луч со ступеней морды попадает в соседний ярус — серые полосы; блики глаз целы
        # улыбка-уголок лежит поперёк ступеней морды — в карте рвётся пунктиром; тёмное (улыбка, зрачки) — геометрией
        "keep_keys": ("dark",),
        "parts": {
            "Body": ("Root", "body", ("bbox", 0.5, 0.5, 0.5), "spine"),
            "Handle": ("Body", "sway", ("call", lambda m: m.pivot("Handle")), None),  # дужка ведра брякает
            "Sock": ("Body", "sway", ("call", lambda m: m.pivot("Sock")), None),  # носок на прищепке (гэг)
            "Head": ("Body", "head", ("local", lambda m: (0.0, 0.3, -0.05)), "neck"),  # затылок под краем ведра
            "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
            "Jaw": ("Head", "jaw", ("in", 0.08, ("call", lambda m: m.pivot("Jaw"))), None),
        },
    },
    "JunkKettlePlatypus": {
        "eye_part": "Body",
        "parts": {
            "Body": ("Root", "body", ("call", lambda m: m.body_point(m.BODY_C)), "spine"),
            "Jaw": ("Body", "jaw", ("call", lambda m: m.jaw_hinge()), None),  # нижняя пластина клюва
            "Lids": ("Body", "lid", ("bbox", 0.5, 1.0, 0.2), None),
            "Cap": ("Body", "lid", ("call", lambda m: m.cap_pivot()), None),  # крышка-шапочка подпрыгивает (гэг)
            "Tail": ("Body", "tail", ("call", lambda m: m.tail_pivot()), "tail"),  # ручка-весло
        },
    },
    "JunkPotToad": {
        "eye_part": "Body",  # концепт: крышка хлопает на 12–28° — камера глаз на Head дёргалась бы (ревью 2026-12-03)
        "cage": 0.08,  # при 0.1 серое пятно у основания глаз-бугров (луч уходит в соседнюю деталь)
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            # крышка с глазами — верхняя челюсть на петле; HINGE ±28° концепта в пределе шеи D78 ±30°
            "Head": ("Body", "lid", ("local", lambda m: m.HINGE), "neck"),
            "Lids": ("Head", "lid", ("bbox", 0.5, 1.0, 0.2), None),
            "Tongue": ("Body", "tongue", ("local", lambda m: m.TONGUE_PIVOT), None),  # язык-половник (гэг)
        },
    },
    "JunkBootDachshund": {
        "eye_part": "Head",
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Head": ("Body", "head", ("local", lambda m: m.P_HEAD), "neck"),
            "Jaw": ("Head", "jaw", ("local", lambda m: m.J_PIVOT), None),  # отставшая подошва «просит каши» (гэг)
            "BrowL": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
            "BrowR": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
            "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: m.EAR_TOP)), None),
            "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_TOP[0], m.EAR_TOP[1], m.EAR_TOP[2]))),
                     None),
            "Tail": ("Body", "tail", ("local", lambda m: m.T_PIVOT), "tail"),  # носок-хвост
        },
    },

    # Свалка, пачка 2 (Э3, D83 п.8): так же — шарниры модуля («local»), веки, брови и уши — «in».
    # "pop": части, которые в клипах выскакивают вверх (тосты из щелей).
    # "wing_run": доля взмаха крыльев (роль wing) на бегу, по умолчанию 1 (створки-надкрылья жука — дребезг, D91).
# "hinge": часть → ось её поворота в клипах (clips_rig.py): буква — ось детали (Art.transform в покое: челюсть и
    # голова, повёрнутые в покое вбок), кортеж — ось сцены Blender (крылья: подъём вокруг y, отвод вокруг z)
    "JunkBoxCat": {
        "eye_part": "Head",
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Head": ("Body", "head", ("local", lambda m: m.P_HEAD), "neck"),  # шея-шар внутри груди
            "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
            # клапаны-уши на переднем верхнем ребре головы (гэг: складываются на морду крышкой коробки)
            "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: m.EAR_HINGE)), None),
            "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_HINGE[0], *m.EAR_HINGE[1:]))), None),
            "Tail": ("Body", "tail", ("local", lambda m: m.T_PIVOT), "tail"),  # картонная трубка
        },
    },
    "JunkBulbChick": {
        "eye_part": "Body",  # глаза на колбе-тельце (головы нет)
        "hinge": {"WingL": (0.0, 1.0, 0.0), "WingR": (0.0, 1.0, 0.0)},  # крылышки поднимаются вбок (концепт: Y)
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Jaw": ("Body", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # нижняя половина клюва
            "Lids": ("Body", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
            "Cap": ("Body", "lid", ("local", lambda m: m.CAP_C), None),  # цоколь подпрыгивает (гэг — откручен)
            # хохолок-пружинка с помпоном в покое внутри цоколя: едет с ним (clips_rig RIDE), выскакивает только в гэге
            "Tuft": ("Cap", "sway", ("in", 0.2, ("local", lambda m: m.TUFT_C)), None),
            "WingL": ("Body", "wing", ("local", lambda m: m.WING_PIVOT), None),
            "WingR": ("Body", "wing", ("local", lambda m: (-m.WING_PIVOT[0], *m.WING_PIVOT[1:])), None),
        },
    },
    "JunkForkHeron": {
        "eye_part": "Head",
        # голова в покое повёрнута на 50° вбок: клюв-вилка раскрывается и голова кивает вокруг своей оси x;
        # сложенные крылья отводятся от боков вокруг вертикали (концепт: Z)
        "hinge": {"Head": "x", "Jaw": "x", "Crest": "x", "WingL": (0.0, 0.0, 1.0), "WingR": (0.0, 0.0, 1.0)},
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Neck": ("Body", "sway", ("local", lambda m: m.NECK_BASE), "neck"),  # ручка вилки из груди
            "Head": ("Neck", "head", ("local", lambda m: m.HEAD_J), "neck"),
            "Jaw": ("Head", "jaw", ("local", lambda m: tuple(m._beak_m() @ m.JAW_HINGE)), None),  # нижние зубцы
            "Crest": ("Head", "ear", ("in", 0.1, ("local", lambda m: m.CREST_P)), None),  # перо-хохолок
            "WingL": ("Body", "wing", ("local", lambda m: m._wing_pivot(1)), None),
            "WingR": ("Body", "wing", ("local", lambda m: m._wing_pivot(-1)), None),
        },
    },
    "JunkSpringHopper": {
        "eye_part": "Head",
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
            "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
            # усики-пружинки: роль sway, в клипах качаются с запаздыванием (clips_rig — по имени Antenna)
            "AntennaL": ("Head", "sway", ("local", lambda m: m.ANT_ROOT), None),
            "AntennaR": ("Head", "sway", ("local", lambda m: (-m.ANT_ROOT[0], *m.ANT_ROOT[1:])), None),
            "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_C), "tail"),  # брюшко-конус (v18: торец плоский)
        },
    },
    "JunkToasterBulldog": {
        "eye_part": "Body",  # морда на передней грани корпуса
        "pop": ("EarL", "EarR"),  # тосты в клипах выскакивают из щелей (наклон вбок сводил их «домиком»; ревью 2026-12-05)
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Jaw": ("Body", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # лоток для крошек — нижняя челюсть
            "Brow": ("Body", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
            # тосты-уши в щелях: ось — середина щели на верху корпуса
            "EarL": ("Body", "ear", ("in", 0.08, ("local", lambda m: (m.EAR_X, 0.0, m.TOP))), None),
            "EarR": ("Body", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_X, 0.0, m.TOP))), None),
            "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_PIVOT), "tail"),  # рычажок-хвостик
        },
    },
    "JunkVacuumAnteater": {
        "eye_part": "Head",  # EyeCam впереди щётки — едет с головой
        "parts": {
            "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
            "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),  # гнездо шланга на носу баллона
            # тонкое колено телескопа — продолжение морды (clips_rig RIDE), щётка на его конце держится ровно над
            # полом (clips_rig LEVEL — как в концепте: только поворот головы вбок и свой наклон)
            "Wand": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
            "Brush": ("Wand", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
            "Lid": ("Body", "lid", ("local", lambda m: m.LID_HINGE), None),  # крышка пылесборника на петле
            "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_PIVOT), "tail"),  # шнур питания
        },
    },
}

WARN = []


def warn(msg):
    WARN.append(msg)
    log("предупреждение:", msg)


# ── Модуль концепта ───────────────────────────────────────────────────────────────────────────────────────────

MOD = importlib.import_module(MODNAME)
ID = str(getattr(MOD, "ID", MODNAME))
NAME_RU = getattr(MOD, "NAME_RU", ID)
RARITY = getattr(MOD, "RARITY", "Common")
# Пачка 3 и дальше (2026-12-06): таблица существа может жить в его модуле (PROD_SPEC = {...}, формат SPECS) — чтобы
# параллельные правки модулей не трогали общий build.py; запись в SPECS здесь важнее модульной.
if ID not in SPECS and isinstance(getattr(MOD, "PROD_SPEC", None), dict):
    SPECS[ID] = MOD.PROD_SPEC
SPEC = SPECS.get(ID, {"eye_part": "Head", "parts": {}})
if ID not in SPECS:
    warn(f"{ID}: нет таблицы SPECS — части кроме ног и рук получат родителя Body и точку касания")


def part_name(obj_name):
    for sep in ("_", "-"):  # модули называют объекты <ID>_<Часть> (верблюжонок, скорпион) или <ID>-<Часть> (автомат)
        if obj_name.startswith(ID + sep):
            return obj_name[len(ID) + 1:]
    return obj_name


def collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def remove_object(o):
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


XF = {}  # часть → матрица Art.transform (оси детали → сцена) высокой модели в позе idle (точки вращения «local»)


def build_parts(tag, col_name):
    """build("idle") модуля → {часть: объект} (объекты переименованы <tag>_<часть> и перенесены в коллекцию col_name);
    суставы и EyeCam из ответа build. Матрицы деталей запоминаются в XF."""
    before = set(bpy.data.objects)
    inner = S.Art.build

    def recording_build(self, col):
        XF[part_name(self.name)] = self.transform.copy() if self.transform is not None else Matrix.Identity(4)
        return inner(self, col)

    S.Art.build = recording_build
    try:
        res = MOD.build("idle")
    finally:
        S.Art.build = inner
    col = collection(col_name)
    parts, joints, eye = {}, [], None
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != "MESH":
            continue
        name = part_name(o.name)
        if name in FX_PARTS and not KEEP_FX:
            remove_object(o)
            continue
        if name in parts:
            k = 2
            while f"{name}_{k}" in parts:
                k += 1
            warn(f"{tag}: два объекта части {name} — второй стал {name}_{k}")
            name = f"{name}_{k}"
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        o.name = f"{tag}_{name}"
        parts[name] = o
    if isinstance(res, dict):
        raw = res.get("joints") or []
        for item in raw.items() if isinstance(raw, dict) else raw:
            joints.append((str(item[0]), Vector([float(c) for c in item[1]][:3])))
        if res.get("eye") is not None:
            eye = Vector([float(c) for c in res["eye"]][:3])
    return parts, joints, eye


# ── Подмены для низкой модели ─────────────────────────────────────────────────────────────────────────────────

ORIG = {"bevel": S._bevel, "build": S.Art.build, "ngon": ck.ngon}
LOWCFG = {"cap": None, "moved": 0, "restored": 0, "keep": set(SPEC.get("keep_geometry", ())),
          "keep_keys": set(SPEC.get("keep_keys", ()))}


def _no_bevel(bm, bevel):
    return None


def _capped_ngon(cx, cy, r, n=8, phase=None, sy=1.0):
    cap = LOWCFG["cap"]
    return ORIG["ngon"](cx, cy, r, min(n, cap) if cap else n, phase, sy)


def _width(bm):
    """Наименьшая толщина выпуклой детали: по нормалям её граней."""
    bm.normal_update()
    best = float("inf")
    for f in bm.faces:
        n = f.normal
        if n.length < 0.5:
            continue
        ds = [n.dot(v.co) for v in bm.verts]
        best = min(best, max(ds) - min(ds))
    return best


def _extent(bm):
    co = [v.co for v in bm.verts]
    return max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3))


def _filter_decals(art):
    """Тонкие и мелкие выпуклые детали, лежащие на других деталях своей части, не строятся (их рисунок и рельеф
    запекаются с высокой модели). Часть, где накладками оказалось бы всё, не трогается."""
    own = part_name(art.name)

    def group_of(group):
        return group if group else own

    cand = set()
    for i, (bm, key, solid, group) in enumerate(art.parts):
        if solid is None or not bm.verts or group_of(group) in LOWCFG["keep"] or key in LOWCFG["keep_keys"]:
            continue
        if _width(bm) <= DECAL_T or _extent(bm) <= DECAL_SMALL:
            cand.add(i)
    if not cand:
        return
    trees = {}
    for g in {group_of(e[3]) for e in art.parts}:
        verts, polys = [], []
        for i, (bm, _, _, group) in enumerate(art.parts):
            if i in cand or group_of(group) != g:
                continue
            base = len(verts)
            verts += [v.co.copy() for v in bm.verts]
            bm.verts.index_update()
            polys += [[base + v.index for v in f.verts] for f in bm.faces]
        if polys:
            trees[g] = BVHTree.FromPolygons(verts, polys)
    def lies_on(tree, co):
        """Точка над поверхностью детали (не свисает за край): ближайшая точка — по нормали, не сбоку."""
        loc, nrm, _, _ = tree.find_nearest(co, DECAL_REACH)
        if loc is None:
            return False
        d = co - loc
        return (d - nrm * d.dot(nrm)).length <= DECAL_SIDE

    def probe_points(bm):
        """Вершины и середины граней: длинный тонкий брусок (отрезок дужки) касается других деталей только концами —
        по одним вершинам он «лежит», по середине своих граней — висит в воздухе и остаётся геометрией (2026-12-03)."""
        return [v.co for v in bm.verts] + [f.calc_center_median() for f in bm.faces]

    removed = set()
    for i in cand:
        tree = trees.get(group_of(art.parts[i][3]))
        if tree is not None and all(lies_on(tree, co) for co in probe_points(art.parts[i][0])):
            removed.add(i)
    restored = _keep_supports(art, removed, group_of) if removed else 0
    keep, moved = [], 0
    for i, entry in enumerate(art.parts):
        if i in removed:
            entry[0].free()
            moved += 1
            continue
        keep.append(entry)
    art.parts = keep
    LOWCFG["moved"] += moved
    LOWCFG["restored"] += restored


def _keep_supports(art, removed, group_of):
    """Накладка, на которой держится оставшаяся деталь, — опора, а не накладка: без неё деталь повисает в воздухе
    (узелок шнурка Сапога-таксы лежал на язычке и люверсах — 2026-12-03). Граф касаний деталей одной части: оставшиеся
    детали, которые в полном графе связаны с главной (самой крупной оставшейся) деталью, а без убранных — нет,
    возвращают убранные детали, которых касаются (и так вниз, пока не дойдут до главной). Меняет removed; возвращает,
    сколько деталей вернулось."""
    n = len(art.parts)
    boxes, trees = [], []
    for bm, _, _, _ in art.parts:
        co = [v.co for v in bm.verts]
        if not co:
            boxes.append(None)
            trees.append(None)
            continue
        lo = Vector([min(c[k] for c in co) for k in range(3)])
        hi = Vector([max(c[k] for c in co) for k in range(3)])
        boxes.append((lo, hi))
        bm.normal_update()
        trees.append(BVHTree.FromBMesh(bm))

    def inside_or_near(tree, co):
        loc, nrm, _, dist = tree.find_nearest(co)
        return loc is not None and (dist <= DECAL_TOUCH or (co - loc).dot(nrm) < 0)  # детали выпуклые

    def touch(i, j):
        (lo_i, hi_i), (lo_j, hi_j) = boxes[i], boxes[j]
        if any(lo_i[k] > hi_j[k] + DECAL_TOUCH or lo_j[k] > hi_i[k] + DECAL_TOUCH for k in range(3)):
            return False
        return (any(inside_or_near(trees[j], v.co) for v in art.parts[i][0].verts)
                or any(inside_or_near(trees[i], v.co) for v in art.parts[j][0].verts))

    groups = {}
    for i in range(n):
        if boxes[i] is not None:
            groups.setdefault(group_of(art.parts[i][3]), []).append(i)
    restored = 0
    for idx in groups.values():
        if not any(i in removed for i in idx):
            continue
        nbr = {i: [j for j in idx if j != i and touch(i, j)] for i in idx}

        def size(i):
            lo, hi = boxes[i]
            return (hi - lo).length

        seen = set()
        for start in idx:  # по компонентам полного графа
            if start in seen:
                continue
            comp, queue = {start}, [start]
            while queue:
                for j in nbr[queue.pop()]:
                    if j not in comp:
                        comp.add(j)
                        queue.append(j)
            seen |= comp
            kept = [i for i in comp if i not in removed]
            if not kept:
                continue
            reach = {max(kept, key=size)}
            while True:
                queue = list(reach)  # оставшиеся детали, связанные с главной без убранных
                while queue:
                    for j in nbr[queue.pop()]:
                        if j not in reach and j not in removed:
                            reach.add(j)
                            queue.append(j)
                stranded = [i for i in comp if i not in removed and i not in reach]
                if not stranded:
                    break
                # опоры висящих деталей возвращаются все сразу (узелок лежит на четырёх люверсах), затем — опоры опор
                back = {j for i in stranded for j in nbr[i] if j in removed}
                if not back:
                    break
                removed -= back
                restored += len(back)
    return restored


def _low_art_build(self, col):
    if DECALS:
        _filter_decals(self)
    return ORIG["build"](self, col)


def build_low(cap):
    LOWCFG["cap"], LOWCFG["moved"], LOWCFG["restored"] = cap, 0, 0
    S._bevel, S.Art.build, ck.ngon = _no_bevel, _low_art_build, _capped_ngon
    try:
        parts, _, _ = build_parts("LO", "Low")
    finally:
        S._bevel, S.Art.build, ck.ngon = ORIG["bevel"], ORIG["build"], ORIG["ngon"]
    return parts


def ntris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def total_tris(parts):
    return sum(ntris(o) for o in parts.values())


def drop_degenerate(o, eps=1e-9):
    """Убирает грани нулевой площади и повторы граней на тех же вершинах (импорт FBX их выбрасывает — иначе число
    треугольников в rig.json и в FBX расходится). Возвращает число убранных граней."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    seen, bad = set(), []
    for f in bm.faces:
        key = frozenset(v.index for v in f.verts)
        if f.calc_area() < eps or key in seen:
            bad.append(f)
        seen.add(key)
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()
    return len(bad)


def clean_low(parts, angle_deg, enclosed=True):
    """Невидимые ни в одной позе грани (creature_kit.drop_enclosed), слияние плоских стыков, треугольники."""
    dropped = CK.drop_enclosed(parts) if enclosed else 0
    for o in parts.values():
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(angle_deg), use_dissolve_boundaries=False,
                                 verts=bm.verts[:], edges=bm.edges[:], delimit=set())
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
    return dropped


def collapse(parts, budget):
    """Последний шаг лесенки: COLLAPSE у частей больше 40 треугольников до бюджета × 0.97 (симметрия по x у средних)."""
    big = [o for o in parts.values() if ntris(o) > 40]
    small = total_tris(parts) - sum(ntris(o) for o in big)
    ratio = max(0.2, min(1.0, (budget * 0.97 - small) / max(1, sum(ntris(o) for o in big))))
    for o in big:
        lo, hi = CK.world_bounds([o])
        mod = o.modifiers.new("ProdCollapse", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        if abs(lo.x + hi.x) < 0.1:
            mod.use_symmetry, mod.symmetry_axis = True, "X"
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        old = o.data
        o.modifiers.remove(mod)
        o.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
    return ratio


# ── Скелет: родители, роли, точки вращения ────────────────────────────────────────────────────────────────────


def limb_info(name):
    for prefix, fam, lvl in LIMB_PREFIX:
        if name.startswith(prefix) and len(name) > len(prefix):
            return fam, lvl, name[len(prefix):].lower()
    return None


def joint_index(joints):
    """Суставы по (семейство, уровень, метка стороны):
    hip_FL → (leg, 0, fl), HipL1 → (leg, 0, l1), shoulder_L → (arm, 0, l)."""
    out = {}
    for name, pos in joints:
        low = re.sub(r"[^0-9a-z]", "", name.lower())
        for fam, words in JOINT_WORDS.items():
            for lvl, w in enumerate(words):
                if low.startswith(w):
                    out[(fam, lvl, low[len(w):])] = pos
    return out


def bvh_world(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def contact_point(obj, parent_obj):
    """Середина места крепления: вершины части ближе CONTACT к родителю (или ближайшая десятая часть вершин)."""
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if parent_obj is None or not pts:
        lo, hi = CK.world_bounds([obj])
        return (lo + hi) / 2
    tree = bvh_world(parent_obj)
    dist = []
    for p in pts:
        hit = tree.find_nearest(p)
        dist.append((hit[3] if hit[0] is not None else 1e9, p))
    near = [p for d, p in dist if d <= CONTACT]
    if len(near) < 3:
        dist.sort(key=lambda t: t[0])
        near = [p for _, p in dist[:max(3, len(dist) // 10)]]
    return sum(near, Vector()) / len(near)


def make_rig(high, joints):
    """{часть: {parent, role, pivot (Vector, сцена Blender), limit, bend, joint}} и порядок «родитель раньше детей»."""
    jidx = joint_index(joints)
    jname = dict(joints)
    limbs = {n: limb_info(n) for n in high}
    by_key = {(i[0], i[1], i[2]): n for n, i in limbs.items() if i and n not in SPEC["parts"]}
    rig = {}
    for name, obj in high.items():
        spec = SPEC["parts"].get(name)
        info = limbs[name] if spec is None else None
        if spec is not None:
            parent, role, pivot, limit = spec
        elif info is not None:
            fam, lvl, tag = info
            parent = "Body" if lvl == 0 else by_key.get((fam, lvl - 1, tag))
            if parent is None:
                warn(f"{name}: нет верхнего сегмента {fam} {tag} — родитель Body")
                parent = "Body"
            role, limit = LIMB_ROLES[fam][lvl], LIMB_LIMITS[fam][lvl]
            key = (fam, lvl, tag)
            pivot = ("jpos", jidx[key]) if key in jidx else ("contact",)
            if key not in jidx:
                warn(f"{name}: нет сустава {JOINT_WORDS[fam][lvl]} {tag} в joints — точка касания")
        else:
            parent, role, pivot, limit = "Body", "sway", ("contact",), None
            if name != "Body":
                warn(f"{name}: часть не из таблицы и не нога/рука — родитель Body, роль sway, точка касания")
        if name == "Body":
            parent = "Root"
        rig[name] = {"parent": parent, "role": role, "pivot_kind": pivot, "limit": limit, "joint": None}
    if "Body" not in rig:
        raise RuntimeError(f"{ID}: нет части Body — не к чему крепить скелет")
    for name, r in rig.items():
        if r["parent"] not in rig and r["parent"] != "Root":
            warn(f"{name}: родителя {r['parent']} нет — родитель Body")
            r["parent"] = "Body"
    for name, r in rig.items():
        kind, depth = r["pivot_kind"], 0.0
        if kind[0] == "in":
            depth, kind = kind[1], kind[2]
        obj, parent_obj = high[name], high.get(r["parent"])
        try:
            if kind[0] == "jpos":
                p = kind[1]
            elif kind[0] == "joint":
                p = jname[kind[1]]
            elif kind[0] == "joints_mid":
                p = sum((jname[n] for n in kind[1]), Vector()) / len(kind[1])
            elif kind[0] == "bbox":
                lo, hi = CK.world_bounds([obj])
                p = Vector([lo[i] + (hi[i] - lo[i]) * kind[1 + i] for i in range(3)])
            elif kind[0] == "call":
                p = Vector(kind[1](MOD))
            elif kind[0] == "local":
                p = XF[name] @ Vector(kind[1](MOD))
            elif kind[0] == "local_of":
                p = XF[kind[1]] @ Vector(kind[2](MOD))
            else:
                p = contact_point(obj, parent_obj)
        except Exception as exc:  # модуль поменялся — точку берём по касанию и пишем предупреждение
            warn(f"{name}: точка вращения {kind[0]} не посчиталась ({exc}) — точка касания")
            p = contact_point(obj, parent_obj)
        if depth and parent_obj is not None:  # «in»: точка утоплена в родителя (к середине его рамки)
            lo, hi = CK.world_bounds([parent_obj])
            p = Vector(p) + ((lo + hi) / 2 - Vector(p)).normalized() * depth
        r["pivot"] = Vector(p)
        r["joint"] = (kind[0] if kind[0] != "jpos" else "joints") + ("+in" if depth else "")
        if r["limit"] == "knee":  # колено сгибается в одну сторону: вперёд (к морде, −y) или назад
            info = limbs[name]
            hip, ankle = jidx.get((info[0], 0, info[2])), jidx.get((info[0], 2, info[2]))
            if hip is not None and ankle is not None:
                d = ankle - hip
                t = max(0.0, min(1.0, (r["pivot"] - hip).dot(d) / max(d.length_squared, 1e-9)))
                r["bend"] = "forward" if r["pivot"].y < (hip + d * t).y else "back"
    order, queue = [], ["Body"]
    while queue:
        n = queue.pop(0)
        order.append(n)
        queue += [c for c, r in rig.items() if r["parent"] == n and c not in order and c not in queue]
    lost = [n for n in rig if n not in order]
    if lost:
        warn("части вне дерева скелета (цикл родителей): " + ", ".join(lost))
        order += lost
    return rig, order


# ── Один меш, развёртка, запекание ────────────────────────────────────────────────────────────────────────────


def join_low(low, order, col):
    """Все части в один меш (порядок граней = порядок частей); owner — часть у каждой грани."""
    whole, owner = bmesh.new(), []
    for name in order:
        tmp = bmesh.new()
        tmp.from_mesh(low[name].data)
        tmp.transform(low[name].matrix_world)
        for f in tmp.faces:
            f.material_index = 0
        me = bpy.data.meshes.new("_part")
        tmp.to_mesh(me)
        tmp.free()
        owner += [name] * len(me.polygons)
        whole.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(f"Art_{ID}")
    whole.to_mesh(me)
    whole.free()
    obj = bpy.data.objects.new(f"Art_{ID}", me)
    col.objects.link(obj)
    for o in list(low.values()):
        remove_object(o)
    return obj, owner


def unwrap(obj):
    S._select_only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(PROJECT_ANGLE), island_margin=0.0, area_weight=0.0,
                             scale_to_bounds=False)
    turned = S._align_islands(obj)
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=PACK_MARGIN,
                            shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    return turned


def explode_step(high):
    """Шаг разноса частей: шире всего существа на 1 стад и целое число шагов колец D39 (рисунок не сдвигается)."""
    lo, hi = CK.world_bounds(list(high.values()))
    return S.RING["step"] * math.ceil((hi.x - lo.x + 1.0) / S.RING["step"])


def explode(obj, owner, high, order, step):
    """Части разнесены по x (у низкой — вершины, у высокой — объект): лучи и окклюзия только внутри своей части.
    step < 0 — собрать обратно."""
    off = {n: i * step for i, n in enumerate(order)}
    me, done = obj.data, set()
    for poly in me.polygons:
        dx = off[owner[poly.index]]
        for v in poly.vertices:
            if v not in done:
                me.vertices[v].co.x += dx
                done.add(v)
    me.update()
    for n in order:
        high[n].location.x += off[n]
    bpy.context.view_layer.update()


def principled(mat):
    if mat is None or not mat.use_nodes:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def bake_maps(low, high):
    """Запекание с высокой (концепт) на низкую: цвет EMIT, окклюзия AO, нормали TANGENT → массивы TEX × TEX."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.world = scene.world or bpy.data.worlds.new("Bake")
    scene.world.light_settings.distance = 0.5
    mat = bpy.data.materials.new(f"Bake_{ID}")
    mat.use_nodes = True
    target = mat.node_tree.nodes.new("ShaderNodeTexImage")
    target.name = "BakeTarget"
    low.data.materials.clear()
    low.data.materials.append(mat)
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter",
                 "visible_shadow"):  # лучи окклюзии не должны упираться в саму низкую модель
        try:
            setattr(low, attr, False)
        except AttributeError:
            pass
    highs = list(high.values())
    mats = {m for o in highs for m in o.data.materials if m is not None}

    cage_main = float(OPTS.get("cage") or SPEC.get("cage") or CAGE)

    def run(kind, cage, space="TANGENT", selected=True):
        """Одно запекание → массив size × size × 3 (без усреднения; size = TEX × ss, у окклюзии TEX)."""
        k = 1 if kind == "ao" else SS
        size = TEX * k
        img = bpy.data.images.new(f"{ID}_{kind}", size, size, alpha=False, float_buffer=True)
        target.image = img
        mat.node_tree.nodes.active = target
        for m in mats:
            b = principled(m)
            if b is not None and "Emission Strength" in b.inputs:
                b.inputs["Emission Strength"].default_value = 1.0 if kind == "color" else 0.0
        scene.cycles.samples = SAMPLES[kind]
        bpy.ops.object.select_all(action="DESELECT")
        for o in highs if selected else ():
            o.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        kw = {"type": {"color": "EMIT", "ao": "AO", "normal": "NORMAL"}[kind], "use_selected_to_active": selected,
              "margin": 8 * k, "use_clear": True, "target": "IMAGE_TEXTURES"}
        if selected:
            kw.update(cage_extrusion=cage, max_ray_distance=RAY)
        if kind == "normal":
            kw["normal_space"] = space
        t = time.perf_counter()
        bpy.ops.object.bake(**kw)
        arr = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        log(f"запекание {kind}{'' if space == 'TANGENT' else ' ' + space.lower()}"
            f"{f', клетка {cage:g}' if selected else ', своя'}: {size}², {time.perf_counter() - t:.0f} с")
        return arr.reshape(size, size, 4)[::-1, :, :3].copy()

    def facing(hit, own):
        """Косинус между нормалью найденной лучом грани высокой модели и нормалью своей грани низкой (оси объекта)."""
        return np.sum((hit * 2 - 1) * (own * 2 - 1), axis=-1)

    maps = {"color": run("color", cage_main), "normal": run("normal", cage_main)}
    if USE_AO:
        maps["ao"] = run("ao", cage_main)
    share = 0.0
    if FIX_CAGE and FIX_CAGE < cage_main:
        # Луч от клетки, начатый внутри соседней детали той же части (глаз нависает над мордой ближе клетки), попадает
        # в её изнанку: серые полосы и пятна (Шина-черепаха, Ведро-ёж, Кастрюля-жаба — 2026-12-03). Такие тексели
        # видно по нормали: найденная грань смотрит не туда, куда своя. Там берётся запекание с малой клеткой.
        own = run("normal", cage_main, space="OBJECT", selected=False)
        f_main = facing(run("normal", cage_main, space="OBJECT"), own)
        f_fix = facing(run("normal", FIX_CAGE, space="OBJECT"), own)
        swap = (f_main < FIX_DOT) & (f_fix > f_main)
        del own, f_main, f_fix
        share = float(swap.mean())
        if share > 0:
            for kind in ("color", "normal"):
                fix = run(kind, FIX_CAGE)
                maps[kind][swap] = fix[swap]
                del fix
            if USE_AO:
                n = TEX
                swap_ao = swap.reshape(n, SS, n, SS).mean(axis=(1, 3)) >= 0.5
                fix = run("ao", FIX_CAGE)
                maps["ao"][swap_ao] = fix[swap_ao]
                del fix
        log(f"исправление изнанки: тексели с клеткой {FIX_CAGE:g} — {100 * share:.2f} %")
        del swap
    color = S._downsample(maps["color"], SS)
    normal = S._downsample(maps["normal"], SS, unit=True)
    ao = maps["ao"] if USE_AO else np.ones_like(color)
    BAKEFIX["cage_fix"], BAKEFIX["share"] = FIX_CAGE, round(share, 5)
    return S.to_srgb(color * (S.AO_MIX + (1 - S.AO_MIX) * ao[..., :1])), normal


def save_maps(color, normal):
    os.makedirs(TEXDIR, exist_ok=True)
    paths = {"color": os.path.join(TEXDIR, f"{ID}_color.png"), "normal": os.path.join(TEXDIR, f"{ID}_normal.png")}
    S._save_png(paths["color"], color)
    S._save_png(paths["normal"], normal)
    if RARITY == "Common" and TEX > COMMON_TEX and TEX % COMMON_TEX == 0:
        f = TEX // COMMON_TEX
        paths["color_512"] = os.path.join(TEXDIR, f"{ID}_color_{COMMON_TEX}.png")
        paths["normal_512"] = os.path.join(TEXDIR, f"{ID}_normal_{COMMON_TEX}.png")
        S._save_png(paths["color_512"], S._downsample(color, f))
        S._save_png(paths["normal_512"], S._downsample(normal, f, unit=True))
    return paths


def final_material(paths):
    """Материал для проверки в Blender (в FBX картинки не встраиваются, в игре — SurfaceAppearance)."""
    mat = bpy.data.materials.new(f"Art_{ID}")
    mat.use_nodes = True
    mat.use_backface_culling = True  # как в Roblox: вывернутая грань сразу видна дырой
    nt = mat.node_tree
    bsdf = principled(mat)
    bsdf.inputs["Roughness"].default_value = 0.5
    for kind in ("color", "normal"):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(paths[kind])
        t.image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        if kind == "normal":
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def uv_stats(obj):
    me = obj.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    uv_area = surf = 0.0
    inside = True
    for lt in me.loop_triangles:
        a, b, c = (Vector(uv[i].uv) for i in lt.loops)
        uv_area += abs((b - a).cross(c - a)) / 2
        surf += lt.area
        inside = inside and all(-1e-4 <= x <= 1 + 1e-4 for p in (a, b, c) for x in p)
    return {"uv_fill": round(uv_area, 3), "texels_per_stud": round(TEX * math.sqrt(uv_area / surf), 1) if surf else 0,
            "uv_in_0_1": inside}


# ── rig.json ──────────────────────────────────────────────────────────────────────────────────────────────────


def rbx(v):
    return [round(c, 4) for c in CK.TO_RBX @ Vector(v)]


def write_rig(rig, order, parts, eye, tris, extra):
    out = {"id": ID, "name_ru": NAME_RU, "rarity": RARITY, "set": SET, "module": f"scripts/blender/pilot/{MODNAME}.py",
           "made_by": "scripts/blender/pilot_prod/build.py",
           "axes": "Roblox: x, y вверх, z; лицо к +Z (игра поворачивает на 180°, как CreatureRigs); 1 = 1 стад",
           "root": "Root", "order": ["Root"] + order,
           "parts": {"Root": {"parent": None, "pivot": [0.0, 0.0, 0.0], "role": "root", "hidden": True,
                              "mesh": None}},
           "limits_deg": {k: list(v) for k, v in LIMITS.items()}, "clips": CLIPS,
           "tris": {"total": tris, "budget": BUDGET, "by_part": {n: ntris(parts[n]) for n in order}}}
    for n in order:
        r = rig[n]
        co = [CK.TO_RBX @ (parts[n].matrix_world @ v.co) for v in parts[n].data.vertices]
        lo = Vector([min(c[i] for c in co) for i in range(3)])
        hi = Vector([max(c[i] for c in co) for i in range(3)])
        p = CK.TO_RBX @ r["pivot"]
        out["parts"][n] = {"parent": r["parent"], "pivot": [round(c, 4) for c in p],
                           "center": [round(c, 4) for c in (lo + hi) / 2 - p], "size": [round(c, 4) for c in hi - lo],
                           "role": r["role"], "pivot_from": r["joint"], "limit": r["limit"],
                           "limit_deg": list(LIMITS[r["limit"]]) if r["limit"] else None, "bend": r.get("bend"),
                           "mesh": parts[n].name}
        if n in XF:  # оси детали в концепте (Art.transform, оси Roblox): ось вращения колёс и ключей для клипов
            m3 = XF[n].to_3x3()
            out["parts"][n]["axes"] = {a: rbx(m3.col[i].normalized()) for i, a in enumerate("xyz")}
        if n in SPEC.get("pop", ()):  # в клипах часть выскакивает вверх (clips_rig.py), а не качается по роли
            out["parts"][n]["pop"] = True
        hinge = SPEC.get("hinge", {}).get(n)  # ось поворота части в клипах (SPECS "hinge"; оси Roblox)
        if isinstance(hinge, str) and n in XF:
            out["parts"][n]["hinge"] = rbx(XF[n].to_3x3().col["xyz".index(hinge)].normalized())
        elif hinge is not None and not isinstance(hinge, str):
            out["parts"][n]["hinge"] = rbx(Vector(hinge).normalized())
    eye_part = SPEC.get("eye_part", "Head")
    if eye_part not in rig:
        eye_part = "Head" if "Head" in rig else "Body"
    if eye is not None:
        p = rig[eye_part]["pivot"]
        out["eye_cam"] = {"part": eye_part, "position": rbx(eye), "offset": rbx(eye - p), "pitch_deg": -15.0,
                          "note": "Attachment EyeCam: смещение от точки вращения части в осях модели; взгляд вперёд "
                                  "(+Z модели) и на 15° вниз, как кадр pov концепта"}
    else:
        warn("build не вернул eye — EyeCam не записан")
    if "wing_run" in SPEC:  # clips_rig.py: доля взмаха крыльев на бегу
        out["wing_run"] = SPEC["wing_run"]
    out.update(extra)
    out["warnings"] = WARN
    path = os.path.join(MODELS, f"{ID}.rig.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return path


def export_fbx(objs, path):
    """Как art_style.export_fbx (те же оси и масштаб, что у существ боссов 4–7), только меши, без анимации."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")


def rel(p):
    return os.path.relpath(p, REPO).replace("\\", "/")


# ── Запуск ────────────────────────────────────────────────────────────────────────────────────────────────────


def main():
    log(f"{ID} ({NAME_RU}, {RARITY}) — модуль {MODNAME}, набор {SET}; tex {TEX}, ss {SS}, бюджет {BUDGET}"
        + (", quick" if QUICK else "") + ("" if DECALS else ", без накладок в карты"))
    os.makedirs(MODELS, exist_ok=True)
    ck.reset_scene()

    high, joints, eye = build_parts("HI", "High")
    concept_tris = total_tris(high)
    log(f"концепт: частей {len(high)}, треугольников {concept_tris}, суставов {len(joints)}")
    rig, order = make_rig(high, joints)
    log("скелет: " + ", ".join(f"{n}←{rig[n]['parent']}" for n in order))

    ladder = []
    low = build_low(None)
    dropped = clean_low(low, 1.0)
    moved, restored = LOWCFG["moved"], LOWCFG["restored"]
    tris = total_tris(low)
    ladder.append({"step": "без фасок, накладки в карты, скрытые грани, плоские стыки 1°", "tris": tris})
    log(f"низкая модель: {tris} тр. (накладок в карты {moved}, опор возвращено {restored}, "
        f"невидимых граней {dropped})")
    if set(low) != set(high):
        raise RuntimeError(f"части низкой и высокой модели разные: {sorted(set(low) ^ set(high))}")
    if tris > BUDGET:
        for o in list(low.values()):
            remove_object(o)
        low = build_low(NGON_CAP)
        moved = LOWCFG["moved"]
        clean_low(low, 1.0)
        tris = total_tris(low)
        ladder.append({"step": f"многоугольники дисков ≤ {NGON_CAP} сторон", "tris": tris})
        log(f"лесенка: диски ≤ {NGON_CAP} сторон → {tris} тр.")
    if tris > BUDGET:
        clean_low(low, 5.0, enclosed=False)
        tris = total_tris(low)
        ladder.append({"step": "слияние почти плоских стыков до 5°", "tris": tris})
        log(f"лесенка: слияние до 5° → {tris} тр.")
    if tris > BUDGET:
        ratio = collapse(low, BUDGET)
        tris = total_tris(low)
        ladder.append({"step": f"COLLAPSE {ratio:.2f} у частей > 40 тр. (слепое упрощение)", "tris": tris})
        warn(f"бюджет взят слепым упрощением COLLAPSE {ratio:.2f} — сверить силуэт на листе compare")
    if tris > BUDGET:
        warn(f"бюджет не взят: {tris} > {BUDGET}")
    if RARITY == "Common" and tris > 2500:
        log(f"заметка: Common, {tris} тр. > ориентира 2 500 (MONSTER_PLAN §2)")
    by_part = {n: ntris(low[n]) for n in order}
    log("треугольники по частям: " + ", ".join(f"{n} {t}" for n, t in by_part.items()))

    col = collection("Model")
    obj, owner = join_low(low, order, col)
    extra = {"concept_tris": concept_tris, "ladder": ladder, "decals_to_maps": moved, "decal_supports_kept": restored,
             "hidden_faces_dropped": dropped,
             "joints": {n: rbx(p) for n, p in joints},  # суставы концепта (оси Roblox): опоры стоп для клипов
             "fx_removed": [] if KEEP_FX else sorted(FX_PARTS), "fbx": None, "maps": None}
    if QUICK:
        grey = bpy.data.materials.new("Quick")
        obj.data.materials.append(grey)
    else:
        turned = unwrap(obj)
        log(f"развёртка: островов повёрнуто {turned}")
        step = explode_step(high)
        explode(obj, owner, high, order, step)
        color, normal = bake_maps(obj, high)
        explode(obj, owner, high, order, -step)
        paths = save_maps(color, normal)
        del color, normal
        obj.data.materials.clear()
        obj.data.materials.append(final_material(paths))
        extra["uv"] = uv_stats(obj)
        extra["maps"] = {k: rel(p) for k, p in paths.items()}
        extra["maps"]["size"] = TEX
        extra["maps"]["cage"] = float(OPTS.get("cage") or SPEC.get("cage") or CAGE)
        extra["maps"]["cage_fix"], extra["maps"]["cage_fix_share"] = BAKEFIX.get("cage_fix"), BAKEFIX.get("share")
        log("карты: " + ", ".join(extra["maps"][k] for k in ("color", "normal")) + f"; развёртка {extra['uv']}")

    pivots = {n: rig[n]["pivot"] for n in order}
    parts = S.split_groups(obj, SimpleNamespace(face_groups=owner), pivots, col)
    bpy.context.view_layer.update()
    # одно число треугольников: итог — по готовым частям после чистки (те же сетки уходят в FBX)
    gone = {n: k for n, o in parts.items() if (k := drop_degenerate(o))}
    if gone:
        log("убраны вырожденные и повторные грани: " + ", ".join(f"{n} {k}" for n, k in gone.items()))
    final = total_tris(parts)
    if final != tris:
        ladder.append({"step": "части: убраны вырожденные и повторные грани", "tris": final})
        log(f"после разделения на части: {tris} → {final} тр.")
        tris = final
    rig_world = {n: (None if rig[n]["parent"] == "Root" else rig[n]["parent"], tuple(rig[n]["pivot"])) for n in order}
    issues = check_joints(parts, rig_world, gap=0.05) + check_bends(parts, rig_world)
    for it in issues:
        warn(f"сустав: {it}")
    extra["joint_issues"] = issues
    extra["materials_per_part"] = sorted({len(o.data.materials) for o in parts.values()})
    if not QUICK:
        fbx = os.path.join(MODELS, f"{ID}.fbx")
        export_fbx([parts[n] for n in order], fbx)
        extra["fbx"] = rel(fbx)
        log(f"FBX: {extra['fbx']} ({len(parts)} частей)")
    if SAVE_BLEND:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, f"{ID}.blend"), copy=True)
    extra["total_s"] = round(time.perf_counter() - T0, 1)
    path = write_rig(rig, order, parts, eye, tris, extra)
    log(f"rig.json: {rel(path)}; частей {len(order)} (+ Root), треугольников {tris} (концепт {concept_tris}), "
        f"предупреждений {len(WARN)}, {extra['total_s']} с")
    print("DONE", ID, flush=True)


try:
    main()
except Exception:
    traceback.print_exc()
    print("FAIL", ID, flush=True)
    sys.exit(1)
