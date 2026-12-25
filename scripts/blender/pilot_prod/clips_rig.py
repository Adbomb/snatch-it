"""Клипы монстров D78 по rig.json (без своего класса в clips.py): idle, run, walk, struggle → <ID>.anim.json.

Что делает: общий генератор клипов для существ, у которых нет ручного класса в clips.py (Свалка Э3 и дальше). Скелет
берётся из assets/models/monsters/<набор>/<ID>.rig.json, который пишет pilot_prod/build.py: части, родители, точки
вращения, роли CreatureAnim, суставы концепта (joints — опоры стоп), оси деталей (axes — ось колёс и ключей). Формат
выхода и проверки — как у clips.py (Creature.bake / export: frames[кадр][часть по order] = [x, y, z, qx, qy, qz, qw],
оси Roblox, стады, 30 к/с; покой — поза idle концепта, rest.pivots — точки rig.json).
  ноги — по именам частей (MONSTER_PIPELINE §4): четвероногие Upper/Thigh → Lower/Shin → Paw/Foot (стопа на земле:
    пятка и носок — по рамке части стопы), двуногие ThighL/R → ShinL/R → FootL/R (птицы Свалки: ноги в противофазе,
    корпус наклонён вперёд и переваливается с боку на бок), шести- и восьминогие Femur → Tibia (кончик голени —
    сустав Foot<сторона><№> концепта); колено — двухзвенная IK к цели стопы, плоскость сгиба — как в покое (полюс в
    осях корпуса); нога-пружина (Femur → Tibia → Foot<тег>, стопа — ребёнок голени: задние ноги Пружины-кузнечика) —
    как в концепте: бедро жёстко с корпусом, голень-пружина поворачивается у колена к цели, нижняя половина пружины
    (Foot) скользит вдоль её оси — сжимается и растягивается (растяжение ≤ SPRING_EXT[1]: половины заходят друг в
    друга на 0.16, щели нет);
  руки ArmUpper → ArmLower → Claw|Fist|Hand — прямой поворот (машут на бегу, рвутся при сопротивлении);
  остальное — по роли: body (подскок, наклон, крен), head / neck (поворот и кивок), jaw (открыть), lid (крышка —
    подскок и приоткрыть; веки Lids — опустить), brow, ear, tail, tongue, sway, wheel (вращение вокруг оси детали:
    SPIN — какая из осей axes), wing (взмах вокруг оси hinge), усики Antenna* (роль sway — качаются с запаздыванием);
    rig.json "pop" — выскакивают вверх (тосты Тостера-бульдога из щелей); RIDE — едут на родителе без своего движения (хохолок в цоколе, колено телескопа), LEVEL — держатся ровно, как
    корпус, и не уходят под пол (щётка пылесоса). Ось hinge части в rig.json (build.py SPECS "hinge") заменяет ось x
    у челюсти, кивка головы и уха — у головы, повёрнутой в покое вбок, челюсть раскрывается в своей плоскости.
  idle 3.2 с — дыхание, голова, моргание, хвост, гэг-деталь; run 0.5 с — рысь (четвероногие: FR+BL, затем FL+BR;
  двуногие — L, затем R; многоногие — две четвёрки (тройки) через одну); walk 1.0 с — то же медленнее и ниже;
  struggle 0.8 с — упирается, рывки.
  без ходьбы (MOVE) — летает, висит в воздухе, скользит: свои клипы (air_clips, slither_clips).
Пределы D78 (бедро −50…+60°, колено 0…130°, стопа ±40°, шея ±30°, хвост ±35°, спина ±15°) — ключами и проверкой
(отчёт в check и stdout, «!» — нарушение).

Запуск (из корня репозитория, venv Python, без Blender):
  C:\\Users\\uzhgb\\snatch-it-tools\\venv\\Scripts\\python.exe scripts/blender/pilot_prod/clips_rig.py [--set junk]
      [ID ...] [--check]
  Без ID — все rig.json набора, у которых нет ручного класса в clips.py. --check — только расчёт и отчёт.
Зависит от numpy и scripts/blender/pilot_prod/clips.py (общий расчёт клипа, IK, походка).
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clips as CL  # noqa: E402
from clips import LIMITS, R, T, V, app, bump, gait_speed, ik, interp, lerp, seg_frame, tilt, unit, wave  # noqa: E402

REPO = CL.REPO
LEG_TOP = {"Upper": ("Lower", "Paw"), "Thigh": ("Shin", "Foot")}  # верх → (середина, стопа) у четвероногих
ARM_PARTS = ("ArmUpper", "ArmLower")
HANDS = ("Claw", "Fist", "Hand")
HINGE_X = {"Handle"}  # детали sway на поперечной оси (дужка ведра)
POP = {"Cap"}  # детали lid, которые подпрыгивают (у остальных крышек — петля, только поворот)
SPIN = {"Hub": "z", "Key": "y"}  # ось вращения детали wheel — ось её детали в концепте (axes rig.json); иначе x
# …у существа: «ID.часть» важнее имени (ключ-хвост Сейфа крутится вокруг y своей детали). Катушки-глаза Кассеты,
# ручка ТВ и нос-колесо Сейфа в клипах стоят (роли reel, knob, dial — на них зрачки и лицо), крутятся только в жесте
SPIN.update({"PocketSafe.Tail": "y"})
# Барахолка, пачка 2: маховик Швейной машинки и объектив Фотоаппарата — вдоль y, катушка ниток — вокруг z
SPIN.update({"SewingMachine.Wheel": "y", "SewingMachine.Spool": "z", "BellowsCamera.Lens": "y"})
# Барахолка, пачка 3: воронка Зеркала-портала — вдоль y
SPIN.update({"PortalMirror.Swirl": "y"})
# Барахолка, пачка 4: пластинка Граммофона — вокруг z (ручки Граммофона и Автомата — по умолчанию x)
SPIN.update({"SingingGramophone.Record": "z"})
RIDE = {"Tuft", "Wand"}  # едут на родителе без своего движения (хохолок Лампочки в цоколе, колено телескопа Пылесоса)
LEVEL = {"Brush"}  # держатся ровно, как корпус, и не ниже покоя: голова приподнимает морду (щётка Пылесоса по полу)
POP_K = 2.0  # части rig.json "pop" подскакивают на POP_K × канал pop (тосты сидят в щелях на 0.3 глубже)
BIPED_ROLL = 1.6  # двуногие переваливаются с боку на бок сильнее (крен корпуса на бегу и шаге)
STRAIGHT = 0.95  # нога почти прямая в покое (расстояние бедро — стопа / длина): шаг назад от покоя, вперёд не тянется
SPRING_EXT = (-0.5, 0.12)  # нога-пружина: сжатие и растяжение нижней половины вдоль оси (стады; нахлёст половин 0.16)
IDLE, RUN, WALK, STRUGGLE = 3.2, 0.5, 1.0, 0.8
TILT_REF, TILT_DROP = 6.0, 0.1  # наклон 6° опускает крайнее бедро не больше чем на 0.1 длины ноги
ANKLE_MAX = 38.0  # стопа относительно голени (D78 ±40°, запас 2°)
PHI = {"run": (10.0, -24.0, -32.0), "walk": (5.0, -12.0, -16.0)}  # стопа: касание, толчок, перенос (как у Верблюжонка)
# подъём задних лап в переносе на бегу (доля общего h) — только у названных существ. Коробка-кот: задняя нога
# касается земли почти прямой (0.99 длины — далеко впереди бедра, зад поднят подскоком и наклоном), а в переносе колено
# сложено до 102°, чтобы поднять лапу на 0.28 ноги; за последние 4 кадра переноса колено разгибалось на 83°, у самого
# касания — 38° за кадр (рывок, «щелчок» голени). Ниже подъём — меньше сгиб и разгиб: рывок 28°
# Кран-жираф (D91): длинные задние ноги-опоры — рывок голени 49° → 0.45 подъёма → 34°.
# Лодка-утка (D93): двуногая (группа ног «leg») — рывок голени 37.6° на бегу; подъём ниже.
# Барахолка, пачка 5: Кристальный динозавр и Сердце из неона (двуногие) — рывок голени 36.5° и 41.2° → ниже подъём.
# D107: Островоспин (двуногий) — рывок голени 39.7° → ниже подъём.
HIND_LIFT = {"JunkBoxCat": 0.6, "JunkCraneGiraffe": 0.45, "JunkBoatDuck": 0.7, "MonsterFlower": 0.8, "SingingGramophone": 0.8,
             "CrystalDino": 0.75, "NeonHeart": 0.6, "Z1IslebackSaur": 0.64}
# D107: нога из двух частей, стопа слита с голенью (Upper → Lower, Thigh → Shin без Paw / Foot). Подошва — плоский низ
# рамки голени. В опоре она лежит плашмя; тело ушло дальше длины бедра — перекат на носок или на пятку (точка опоры
# стоит, стопа не скользит); тело чуть ниже (дыхание, рывок) — сустав колена расходится не больше SOLE_GAP (части внахлёст).
SOLE_GAP = 0.036
SOLE_SOFT = 0.35  # у таких ног корпус в покое и сопротивлении качается слабее: доля обычного
SOFT = {"Z8FrostmaneBison": 0.8, "Z8IcespineBear": 0.8}  # то же у вида с обычными ногами: перед тяжёлый, прямые ноги его не поднимут
# Скачок зайца вместо рыси (D110, Дискорог): задние толкаются вместе, передние ловят одна за другой. phase — доля цикла
# касания; у клипа: T — период, duty — доля опоры, reach — носок в касании впереди покоя и в толчке позади него (доли
# длины ноги), h — подъём носка; front / hind — высота плеч и таза над покоем (стады) по долям цикла, циклом.
HOP = {"Z1CanopyJackalope": {
    "phase": {"BL": 0.0, "BR": 0.03, "FL": 0.52, "FR": 0.60},
    "run": {"T": 0.5, "duty": 0.36, "reach": (0.06, 0.36), "h": 0.20,
            "hind": ((0.0, -0.01), (0.14, -0.04), (0.36, 0.22), (0.52, 0.30), (0.78, 0.16)),
            "front": ((0.0, 0.20), (0.18, 0.30), (0.36, 0.28), (0.52, 0.02), (0.70, -0.02), (0.90, 0.06))},
    "walk": {"T": 0.8, "duty": 0.5, "reach": (0.04, 0.16), "h": 0.09,
             "hind": ((0.0, 0.0), (0.2, -0.02), (0.5, 0.09), (0.75, 0.08)),
             "front": ((0.0, 0.06), (0.25, 0.10), (0.5, 0.01), (0.75, -0.01))}},
    # Жаба: толкается обеими задними, летит, ловит обеими передними — ниже и тяжелее зайца. Ноги — палочки (SLIDE):
    # плечи и таз идут по той же высоте, что их стопы
    "Z4MushroomToad": {
    "phase": {"BL": 0.0, "BR": 0.0, "FL": 0.74, "FR": 0.74},
    "run": {"T": 0.6, "duty": 0.42, "reach": (0.08, 0.28), "h": 0.19,
            "hind": ((0.0, -0.04), (0.14, -0.09), (0.40, 0.08), (0.56, 0.32), (0.72, 0.40), (0.88, 0.20)),
            "front": ((0.0, -0.02), (0.14, 0.06), (0.30, 0.30), (0.46, 0.42), (0.60, 0.28), (0.76, 0.0), (0.88, -0.08))},
    "walk": {"T": 0.9, "duty": 0.5, "reach": (0.05, 0.15), "h": 0.09,
             "hind": ((0.0, -0.02), (0.2, -0.05), (0.5, 0.03), (0.75, 0.17)),
             "front": ((0.0, -0.03), (0.2, 0.04), (0.5, 0.17), (0.75, 0.0), (0.88, -0.04))}}}

# D107 без обычной ходьбы (таблица жестов D110): fly — летит на бегу, в покое стоит на лапах (Ромашковая стрекоза);
# float — всегда висит в воздухе (Светошар); whale — плывёт в воздухе как кит: хвост вверх-вниз, плавники гребут; slither — ползёт: волна по частям тела Coil*
# от передней шеи к задней, шеи по очереди тянутся вперёд (Двуглав).
# run / walk — скорость по земле, стад/с (ног нет — скользить нечему, темп клипа считается от неё).
MOVE = {"Z1DaisywingDragonfly": {"kind": "fly", "run": 4.6, "walk": 1.5},
        "Z1Glowpuff": {"kind": "float", "run": 4.0, "walk": 1.2},
        "Z1GlowringAmphisbaena": {"kind": "slither", "run": 3.4, "walk": 1.0},
        "Z8CloudWhale": {"kind": "whale", "run": 4.4, "walk": 1.4}}
COIL_SHUT = 0.42  # стык частей тела змеи: на повороте часть заходит в предыдущую на столько × угол (половина толщины)
BIRD = {"Z1BloomtailPeafowl"}  # птица: шея кивает вперёд в каждый шаг, голова при этом смотрит ровно
# короткие прямые ноги-палочки со слитой длинной стопой (павлин): IK шага не даёт (бедро — 0.34 стада). Нога идёт целиком:
# стопа стоит на месте, верх бедра скользит внутри брюха (не дальше SLIDE["hip"], снаружи не видно), остальное — наклон
# с перекатом; в переносе колено сгибается до SLIDE["bend"]°. step — полу-шаг, h — подъём, доли длины ноги.
# Необязательные: knee — бедро в переносе поднимается вперёд на столько ° (кирин: высокий подъём колен), T — период бега.
# Пачка 2 (D107): короткое бедро и голень со стопой-столбом — IK в опоре вдавливал колено на 0.1–0.15, палочка стоит ровно.
SLIDE = {"Z1BloomtailPeafowl": {"hip": 0.24, "bend": 58.0, "step": 0.34, "h": 0.2},
         "Z3BlossomKirin": {"hip": 0.2, "bend": 64.0, "step": 0.32, "h": 0.26, "knee": 26.0},
         "Z3PagodaCeratops": {"hip": 0.22, "bend": 40.0, "step": 0.26, "h": 0.12, "knee": 6.0},
         "Z2CactusHippo": {"hip": 0.2, "bend": 34.0, "step": 0.16, "h": 0.09, "T": 0.4},
         "Z2CactusCockatrice": {"hip": 0.2, "bend": 52.0, "step": 0.34, "h": 0.19, "knee": 12.0},
         "Z4MushroomToad": {"hip": 0.25, "bend": 30.0, "step": 0.2, "h": 0.19},
         "Z4StumpChomper": {"hip": 0.25, "bend": 36.0, "step": 0.24, "h": 0.15, "knee": 8.0},
         "Z8FrostplumePenguin": {"hip": 0.22, "bend": 34.0, "step": 0.24, "h": 0.15, "knee": 6.0, "T": 0.4}}
RUN_T = {"Z3BonsaiCrab": 0.4, "Z9CandleWaxBeast": 0.6, "Z4StumpChomper": 0.6, "Z8FrosthornRhino": 0.6, "Z8FrostmaneBison": 0.6,
         "Z8IcespineBear": 0.6}  # краб семенит, тяжёлый восковой зверь бежит реже обычного
TRIPOD = {"FL": 0.0, "MR": 0.0, "BL": 0.0, "FR": 0.5, "ML": 0.5, "BR": 0.5}  # шесть ног F, M, B: по три сразу
CLAWS = {"Z3BonsaiCrab"}  # ArmL → ClawL — рука с клешнёй (роль leg в rig.json, но не нога): каналы arm и pinch
HEAVY = {"Tree": 0.35, "Cap": 0.5}  # большая ноша на спине (бонсай, шляпка гриба) качается на такую долю
TAILS = ("Tail1", "Tail2", "Tail3")  # хвост из трёх частей идёт волной: каждая следующая отстаёт (каналы tw)
TAIL3 = ("Tail", "Tail2", "Tail3")  # то же с другим именем корня (Жеодовый василиск)
# пачка 1 (D107): доля качания большой ноши — рога оленя, гребень и корона василиска, рог с солнцем; 0 — едет с телом
HEAVY.update({"Mane": 0.45})  # грива Волка-споровика с грибами — тяжёлая, отстаёт от шеи
HEAVY.update({"Antlers": 0.12, "Ridge": 0.0, "Crown": 0.22, "Sun": 0.22})
FLAME = 1.7  # огоньки свечей (Flame*) качаются сильнее и каждый в свою фазу, на бегу пламя ложится назад
# нога, поднятая в покое (Облачный олень: правая передняя): на бегу и шаге ставится как парная ей like; foot — на столько °
# повёрнуто в покое копыто относительно ровного, shin — голень
RAISED = {"Z7CloudStag": {"FR": {"like": "FL", "foot": 38.0, "shin": 18.0}}}
# почти прямые в покое ноги: на бегу, шаге и рывке корпус ниже на столько стадов — иначе стопа не достаёт
CROUCH = {"Z7CloudStag": 0.26, "Z12GeodeBasilisk": 0.2, "Z4SporeWolf": 0.36, "Z4StumpChomper": 0.05,
          "Z5PeppermintBoar": 0.26, "Z8FrosthornRhino": 0.3, "Z5LollipopPanther": 0.3, "Z8FrostmaneBison": 0.18,
          "Z12CrystalLion": 0.26, "Z8IcespineBear": 0.2}  # медведю 0.3 много: согнутое бедро выходит за −50°
# длинная стопа перекатывается с пятки на носок слабее: доля обычного на бегу и на шаге (иначе носок в переносе уходит под пол)
FOOT_ROLL = {"Z12CrystalLion": (0.4, 0.4), "Z8IcespineBear": (0.3, 0.6)}
# бедро, колено и стопа на одной вертикали: отступ колена — только вбок (0.02 стада), и локоть гнулся бы наружу — ведём его назад
ELBOW_BACK = {"Z8IcespineBear": ("FL", "FR")}
WALK_STEP = {"Z8FrostmaneBison": 0.13, "Z12CrystalLion": 0.16, "Z8IcespineBear": 0.12}  # полу-шаг на шаге, доля длины ноги (обычно 0.18): тяжёлый бизон переступает коротко
WALK_LIFT = {"Z12CrystalLion": 0.07, "Z8IcespineBear": 0.06}  # подъём стоп на шаге, доля длины ноги (обычно 0.12): выше бедро уходит за предел D78
BRACE = {"Z5PeppermintBoar": 0.21, "Z8FrostmaneBison": 0.14, "Z12CrystalLion": 0.2, "Z8IcespineBear": 0.16}  # сопротивление: на столько стадов ниже корпус, если обычного мало (стопа не достаёт)
# D114: дыхание заметнее — в покое корпус опускается и поднимается на столько стадов раз в IDLE (1–2 % роста 5 стадов),
# стопы стоят (ноги сгибаются по IK). Нет вида в таблице — прежнее, почти незаметное (0.24 % роста). У парящих — поверх их
# покачивания (у Кита покачивание само идёт раз в IDLE — отдельного нет); Двуглав оседает на землю и поднимается.
# Минус — вдох вверх: у коротких, сильно согнутых ног (Дискорог, Островоспин) вниз колено складывается за предел и рвёт.
BREATH = {"Z4SporeWolf": 0.075, "Z4StumpChomper": 0.075, "Z4MushroomToad": 0.075, "Z9CandleWaxBeast": 0.075,
          "Z1Glowpuff": 0.075, "Z1DaisywingDragonfly": 0.06, "Z1GlowringAmphisbaena": 0.06,
          "Z3PagodaCeratops": 0.075, "Z8FrosthornRhino": 0.075, "Z5PeppermintBoar": 0.075, "Z3BonsaiCrab": 0.075,
          "Z10OwlGargoyle": 0.055, "Z12GeodeBasilisk": 0.075, "Z2CactusCockatrice": 0.075,
          "Z3BlossomKirin": 0.075, "Z7CloudStag": 0.075, "Z1CanopyJackalope": -0.075, "Z1BloomtailPeafowl": 0.075,
          "Z1IslebackSaur": -0.075, "Z2CactusHippo": 0.075, "Z2SolarScarab": 0.075, "Z5LollipopPanther": 0.075,
          "Z8FrostplumePenguin": 0.075, "Z8FrostmaneBison": 0.075, "Z12CrystalLion": 0.075, "Z8IcespineBear": 0.075}
HEAD_LOW = {"Z4SporeWolf": 9.0, "Z5PeppermintBoar": 8.0, "Z8FrosthornRhino": 9.0, "Z5LollipopPanther": 9.0,
            "Z8FrostmaneBison": 5.0, "Z12CrystalLion": 5.0, "Z8IcespineBear": 5.0}  # крадётся: на бегу и шаге голова опущена на столько °, ниже холки
# громила на двух ногах с длинными руками (Пень-пожиратель): на бегу и шаге руки висят почти до земли — плечо опущено на
# drop °, корпус ссутулен на lean °; мах плеча swing °, предплечье отстаёт на четверть шага, кулак — на полшага (fist °)
BRUTE = {"Z4StumpChomper": {"drop": 27.0, "lean": 9.0, "swing": 15.0, "fore": 11.0, "fist": 13.0, "roll": 1.9, "yaw": 4.0}}
# вперевалку на двух коротких ногах (Морозный пингвин): крен roll ° одинаков на бегу и шаге; на бегу корпус наклонён ещё на
# lean °, крылья отведены назад на back °
WADDLE = {"Z8FrostplumePenguin": {"roll": 7.0, "lean": 7.0, "back": 24.0}}
# сидит на карнизе (Горгулья): высота, на которой стоят лапы в покое; на бегу и шаге тело ниже на неё, карниз (Perch) уходит
# под землю, корпус из посадки ложится вперёд на lean ° и приподнимается на rise, задние лапы — на носках (toe — носок в
# середине опоры впереди бедра), крылья складываются назад (fold: вокруг вертикали и наклон),
# хвост распрямляется (tail: доворот каждой части вверх)
PERCH = {"Z10OwlGargoyle": {"ledge": 0.94, "down": -1.3, "lean": 27.0, "rise": 0.32, "toe": 0.2, "fold": (36.0, 8.0),
                            "tail": {"Tail": 78.0, "Tail2": 48.0}}}
FREE = ("Isle", "Fry")  # части в воздухе рядом с телом: острова Островоспина, мальки Светошара — свой сдвиг (канал free)


def cycle(keys, u):
    """Гладкая кривая по кругу (Катмулл — Ром) через keys = ((доля цикла, значение), …)."""
    n, u = len(keys), u % 1.0
    k = max(i for i in range(n) if keys[i][0] <= u + 1e-9)
    at = lambda i: (keys[i % n][0] + i // n, keys[i % n][1])  # noqa: E731
    (t0, v0), (t1, v1), (t2, v2), (t3, v3) = at(k - 1), at(k), at(k + 1), at(k + 2)
    q = (u - t1) / (t2 - t1)
    return CL.hermite(v1, (v2 - v0) / (t2 - t0) * (t2 - t1), v2, (v3 - v1) / (t3 - t1) * (t2 - t1), q)


def to_bl(p):
    """Оси Roblox (x, y вверх, z — лицо) → Blender (x, y — назад, z вверх): обратное к clips.AX."""
    return V(p[0], -p[2], p[1])


def rot_axis(c, axis, deg):
    """Поворот на deg вокруг оси axis (вектор Blender) через точку c."""
    a = unit(V(axis))
    x, y, z = a
    th = math.radians(deg)
    cs, sn, k = math.cos(th), math.sin(th), 1 - math.cos(th)
    m = np.eye(4)
    m[:3, :3] = [[cs + x * x * k, x * y * k - z * sn, x * z * k + y * sn],
                 [y * x * k + z * sn, cs + y * y * k, y * z * k - x * sn],
                 [z * x * k - y * sn, z * y * k + x * sn, cs + z * z * k]]
    c = V(c)
    return T(c) @ m @ T(-c)


def limit_rel(base, rot, deg):
    """Поворот rot, но не дальше deg градусов от base (ось поворота base⁻¹·rot сохраняется)."""
    rel = base.T @ rot
    ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(rel) - 1) / 2))))
    if ang <= deg:
        return rot
    axis = unit(V(rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]))
    return base @ rot_axis((0.0, 0.0, 0.0), axis, deg)[:3, :3]


class RigCreature(CL.Creature):
    """Существо по rig.json: ноги — IK к цели стопы, остальное — повороты вокруг точек rig.json по ролям."""

    def __init__(self, rig_path):
        with open(rig_path, encoding="utf-8") as f:
            rig = json.load(f)
        self.rig = rig
        self.ID = rig["id"]
        self.K = 1.0  # rig.json — уже в стадах
        parts = rig["parts"]
        order = [n for n in rig["order"] if n != "Root"]
        self.ORDER = [(n, None if parts[n]["parent"] in (None, "Root") else parts[n]["parent"]) for n in order]
        self.P = {n: to_bl(parts[n]["pivot"]) for n in order}
        self.role = {n: parts[n]["role"] for n in order}
        self.parent = dict(self.ORDER)
        self.box = {}  # часть → (низ, верх) рамки в покое, оси Blender
        for n in order:
            c, s = to_bl(parts[n]["center"]), np.abs(to_bl(parts[n]["size"]))
            self.box[n] = (self.P[n] + c - s / 2, self.P[n] + c + s / 2)
        joints = {k.lower(): to_bl(v) for k, v in (rig.get("joints") or {}).items()}
        self.ROLE = {} if self.ID in PERCH else {"Body": "spine"}  # с карниза корпус ложится вперёд — это смена позы
        for n in order:
            if parts[n].get("limit") in ("neck", "tail"):
                self.ROLE[n] = parts[n]["limit"]
        eye = rig.get("eye_cam")
        self.EYE = (eye["part"], tuple(to_bl(eye["position"]))) if eye else ("Body", tuple(self.P["Body"]))

        self.brute = BRUTE.get(self.ID)
        # ноги: четвероногие (3 сегмента, стопа на земле) и многоногие (Femur → Tibia, кончик голени на земле)
        self.legs = {}
        for n in order:
            for top, (mid, foot) in LEG_TOP.items():
                if n.startswith(top) and len(n) > len(top):
                    tag = n[len(top):]
                    foot = foot if foot + tag in parts else "Foot"  # передняя стопа волка — FootFL, не PawFL
                    if top == "Upper" and ("ThighL" in parts or self.brute):  # двуногий ящер: UpperFL → LowerFL — короткие ручки
                        continue
                    if mid + tag not in parts and foot + tag in parts:  # бедро сразу в длинную стопу (Горгулья)
                        self.legs[tag] = {"top": n, "mid": foot + tag, "foot": None, "kind": "sole"}
                    if mid + tag in parts and foot + tag not in parts:
                        self.legs[tag] = {"top": n, "mid": mid + tag, "foot": None, "kind": "sole"}
                    if mid + tag in parts and foot + tag in parts:  # ThighL / ThighR — двуногие (птицы)
                        kind = "biped" if tag in ("L", "R") else "quad"
                        self.legs[tag] = {"top": n, "mid": mid + tag, "foot": foot + tag, "kind": kind}
            if n.startswith("Femur") and "Tibia" + n[5:] in parts:
                tag = n[5:]
                tip = joints.get(("foot" + tag).lower())
                if tip is None:  # кончика нет в суставах — самая дальняя от колена нижняя точка рамки голени
                    lo, hi = self.box["Tibia" + tag]
                    tip = V((lo[0] if self.P["Tibia" + tag][0] < 0 else hi[0]), (lo[1] + hi[1]) / 2, lo[2])
                spring = "Foot" + tag if parts.get("Foot" + tag, {}).get("parent") == "Tibia" + tag else None
                self.legs[tag] = {"top": n, "mid": "Tibia" + tag, "foot": None, "kind": "spring" if spring else "multi",
                                  "tip": tip, "spring": spring}
        self.tails = next((t for t in (TAILS, TAIL3) if all(n in parts for n in t)), ()) if self.ID.startswith("Z") else ()
        self.wavy = bool(self.tails)
        self.perch, self.raised = PERCH.get(self.ID), RAISED.get(self.ID, {})
        self.ledge = self.perch["ledge"] if self.perch else 0.0
        self.run_t = RUN_T.get(self.ID, SLIDE.get(self.ID, {}).get("T", RUN))
        self.move, self.slide = MOVE.get(self.ID, {}), SLIDE.get(self.ID)
        if not self.legs and self.move.get("kind") not in ("float", "slither", "whale"):
            raise RuntimeError(f"{self.ID}: в rig.json нет ног по именам MONSTER_PIPELINE §4")
        self.arms = {}
        for n in order:
            if n.startswith("ArmUpper"):
                s = n[len("ArmUpper"):]
                hand = next((h + s for h in HANDS if h + s in parts), None)
                self.arms[s] = ("ArmUpper" + s, "ArmLower" + s if "ArmLower" + s in parts else None, hand)
            if n.startswith("UpperF") and ("ThighL" in parts or self.brute):
                hand = "Hand" + n[-1]
                self.arms[n[-1]] = (n, "LowerF" + n[-1], hand if hand in parts else None)
        self.free = [n for n in order if n.startswith(FREE)]
        self.coils = [n for n in order if n.startswith("Coil")]  # части тела змеи за Body, по порядку

        self.limbs, self.idle_xy, self.pole = {}, {}, {}
        multi = [t for t, lg in self.legs.items() if lg["kind"] in ("multi", "spring")]
        multi.sort(key=lambda t: (t[0], t[1:]))
        for tag, lg in self.legs.items():
            hip, knee = self.P[lg["top"]], self.P[lg["mid"]]
            if lg["kind"] in ("quad", "biped"):
                ankle = self.P[lg["foot"]]
                lo, hi = self.box[lg["foot"]]
                like = self.raised.get(tag)
                if like:  # поднятая в покое нога: стопа на земле — как у парной
                    flat = self.P[LEG_TOP["Upper"][1] + like["like"]]
                    lo, hi = self.box[LEG_TOP["Upper"][1] + like["like"]]
                    heel, toe = (hi[1] - flat[1], -flat[2]), (lo[1] - flat[1], -flat[2])
                else:
                    drop = self.ledge - ankle[2]
                    heel, toe = (hi[1] - ankle[1], drop), (lo[1] - ankle[1], drop)  # подошва плоская, z = 0
                lg["len"] = (np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee))
                if lg["kind"] == "biped":  # двуногие: левая и правая в противофазе
                    phase, group = (0.0 if tag == "L" else 0.5), "leg"
                else:
                    phase = 0.0 if tag in ("FR", "BL") else 0.5
                    group = "front" if tag.startswith("F") else "hind"
            elif lg["kind"] == "sole":  # «лодыжка» — носок подошвы; пятка — сзади от него на длину подошвы
                lo, hi = self.box[lg["mid"]]
                x = float((lo[0] + hi[0]) / 2)
                ankle = V(x, lo[1], lo[2])
                lg["heel"] = V(x, hi[1], lo[2])
                heel = toe = (0.0, self.ledge - ankle[2])
                lg["len"] = (np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee))
                phase = 0.0 if tag in ("FR", "BL", "L") else 0.5
                group = "front" if tag.startswith("F") else "leg" if tag in ("L", "R") else "hind"
                phase = HOP.get(self.ID, {}).get("phase", {}).get(tag, phase)
            else:
                ankle = lg["tip"]
                heel = toe = (0.0, -ankle[2])  # кончик — точечная опора на своей высоте
                lg["len"] = (np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee))
                k = multi.index(tag)  # L1, L2… R1, R2…: через одну, правые со сдвигом — две четвёрки
                side, num = tag[0], int(tag[1:]) if tag[1:].isdigit() else k
                phase = 0.0 if (num + (0 if side == "L" else 1)) % 2 else 0.5
                phase = TRIPOD.get(tag, phase)
                group = "leg"
            lg["ankle"] = ankle
            self.limbs[tag] = CL.Limb(tag, float(ankle[0]), heel, toe, phase, group)
            self.idle_xy[tag] = (float(ankle[0]), float(ankle[1]))
            mid = hip + np.dot(knee - hip, unit(ankle - hip)) * unit(ankle - hip)
            self.pole[tag] = unit(knee - mid) if np.linalg.norm(knee - mid) > 1e-4 else V(0.0, -1.0, 0.0)
            if tag in ELBOW_BACK.get(self.ID, ()):
                self.pole[tag] = V(0.0, 1.0, 0.0)
            if lg["foot"] and tag not in self.raised:
                self.ROLE[lg["foot"]] = "foot"
        # длина шага — по обычным ногам (длинная нога-пружина кузнечика в неё не входит)
        plain = [sum(lg["len"]) for lg in self.legs.values() if lg["kind"] != "spring"]
        self.leg_len = float(np.mean(plain or [sum(lg["len"]) for lg in self.legs.values()] or [1.0]))
        # почти прямые ноги (передние кузнечика): дальше покоя не дотянутся — шагают от него назад, не упираются вперёд
        self.straight = {t for t, lg in self.legs.items() if lg["kind"] != "spring"
                         and np.linalg.norm(lg["ankle"] - self.P[lg["top"]]) > STRAIGHT * sum(lg["len"])}
        self.biped = all(lg["kind"] == "biped" or t in ("L", "R") for t, lg in self.legs.items())
        self.roll_k = self.brute["roll"] if self.brute else BIPED_ROLL if self.biped else 1.0
        # ось поворота части в клипах (build.py SPECS "hinge"): челюсть, кивок и ухо у головы, повёрнутой вбок; крылья
        self.hinge = {n: unit(to_bl(parts[n]["hinge"])) for n in order if parts[n].get("hinge")}
        self.pops = {n for n in order if parts[n].get("pop")}  # rig.json "pop": выскакивает вверх (тосты из щелей)
        # наклон и крен корпуса — не больше, чем выдержат ноги: бедро у края корпуса опускается не больше чем на
        # TILT_DROP длины ноги (длинная такса на коротких лапах кивает меньше, чем черепаха)
        hips = [self.P[lg["top"]] - self.P["Body"] for lg in self.legs.values()] or [V(1e-3, 1e-3, 0.0)]
        drop = TILT_DROP * self.leg_len
        self.k_pitch = min(1.0, drop / max(1e-6, max(abs(h[1]) for h in hips) * math.sin(math.radians(TILT_REF))))
        self.k_roll = min(1.0, drop / max(1e-6, max(abs(h[0]) for h in hips) * math.sin(math.radians(TILT_REF))))
        self.soft = SOFT.get(self.ID, SOLE_SOFT if any(lg["kind"] == "sole" for lg in self.legs.values()) else 1.0)
        self.rest = self.key()
        self.rest_dirs = {}
        self.f0 = None
        self.f0 = self.solve(self.rest, self.planted({}), dirs=True)[0]  # системы частей в покое

    # ── каналы ──
    def key(self, **kw):
        ch = {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "yaw": 0.0, "hyaw": 0.0, "hnod": 0.0, "hroll": 0.0,
              "jaw": 0.0, "lid": 0.0, "blink": 0.0, "brow": 0.0, "ear": 0.0, "earL": 0.0, "earR": 0.0, "tail": 0.0,
              "tside": 0.0, "tongue": 0.0, "sway": 0.0, "swayx": 0.0, "spin": 0.0, "pop": 0.0, "arm": 0.0,
              "armL": 0.0, "armR": 0.0, "drop": 0.0, "foreL": 0.0, "foreR": 0.0, "fistL": 0.0, "fistR": 0.0, "pinch": 0.0, "wing": 0.0, "ant": 0.0, "hop": 0.0,
              "perch": 0.0, "flame": 0.0, "fluke": 0.0, "bx": 0.0, "by": 0.0, "twist": 0.0, "peck": 0.0, "neck1": 0.0, "neck2": 0.0}
        ch.update({"tw:" + n: 0.0 for n in self.tails})
        ch.update({f"{a}:{n}": 0.0 for n in self.free for a in "xyz"})
        ch.update({f"{a}:{n}": 0.0 for n in self.coils for a in ("turn", "rise")})
        ch.update(kw)
        return ch

    def limit(self, ch):
        ch = dict(ch)
        lim = LIMITS["spine"] - 1
        for k in ("pitch", "roll", "yaw"):
            ch[k] = min(max(ch[k], -lim), lim)
        ch["tail"] = min(max(ch["tail"], -LIMITS["tail"] + 1), LIMITS["tail"] - 1)
        ch["tside"] = min(max(ch["tside"], -LIMITS["tail"] + 1), LIMITS["tail"] - 1)
        return ch

    def planted(self, where):
        """Стопы на земле ровно: where[нога] = (dx, dy) — сдвиг от места в покое."""
        out = {}
        for n, lb in self.limbs.items():
            dx, dy = where.get(n, (0.0, 0.0))
            x, y = self.idle_xy[n]
            if n in self.raised:  # поднятая нога в покое и остаётся поднятой
                out[n] = (self.legs[n]["ankle"] + V(dx, dy, 0.0), None, True)
                continue
            out[n] = (lb.ankle(x + dx, y + dy, 0.0) + V(0.0, 0.0, self.ledge), 0.0, True)
        return out

    def body(self, ch):
        c = self.P["Body"]
        return (T((ch["bx"], ch["by"], ch["lift"])) @ tilt(c, "X", self.k_pitch * ch["pitch"] + ch["hop"])
                @ tilt(c, "Y", self.k_roll * ch["roll"])
                @ tilt(c, "Z", ch["yaw"]))

    def axis_of(self, n, letter):
        ax = (self.rig["parts"][n].get("axes") or {}).get(letter)
        return to_bl(ax) if ax else {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[letter]

    def local(self, n, ch):
        """Поворот части n относительно родителя по её роли (вокруг своей точки покоя)."""
        p, role = self.P[n], self.role[n]
        side = 1.0 if n.endswith("L") else -1.0 if n.endswith("R") else 0.0
        hinge = self.hinge.get(n)

        def nod(deg):  # поворот «перед вниз»: вокруг оси hinge части, иначе вокруг x
            return rot_axis(p, hinge, deg) if hinge is not None else tilt(p, "X", deg)

        if self.perch and n in ("Perch", "WingL", "WingR", "Tail", "Tail2"):
            k = ch["perch"]  # 0 — сидит на карнизе, 1 — бежит
            if n == "Perch":
                return T((0.0, 0.0, self.perch["down"] * k))
            if n.startswith("Wing"):
                turn, lay = self.perch["fold"]
                return (tilt(p, "Z", side * turn * k) @ tilt(p, "X", -lay * k + 0.3 * ch["twist"])
                        @ rot_axis(p, V(0.0, 1.0, 0.0), -side * ch["wing"] * (1.0 - 0.75 * k)))
            return (tilt(p, "X", -self.perch["tail"][n] * k) @ tilt(p, "Z", ch["sway"] * (1.0 if n == "Tail" else 1.4))
                    @ tilt(p, "X", (0.2 + 0.3 * k) * ch["swayx"]))
        if self.move.get("kind") == "whale":
            return self.whale_part(n, p, side, ch)
        if n.startswith("Flame") and self.ID.startswith("Z"):
            i = int(n[5:] or 0)
            c, s = math.cos(1.3 * i), math.sin(1.3 * i)
            return (tilt(p, "Y", FLAME * (c * ch["sway"] + s * (ch["swayx"] - ch["flame"])))
                    @ tilt(p, "X", FLAME * (ch["flame"] + c * (ch["swayx"] - ch["flame"]) - s * ch["sway"])))
        if n in self.free:
            return T((ch["x:" + n], ch["y:" + n], ch["z:" + n]))
        if n in self.coils:  # поворот и подъём — относительно корпуса, сустав делает разницу с предыдущей частью
            prev = self.parent[n]
            m = np.linalg.inv(self.coil_turn(prev, ch)) @ self.coil_turn(n, ch)
            deg = math.degrees(math.acos(min(1.0, max(-1.0, (np.trace(m[:3, :3]) - 1) / 2))))
            shift = -COIL_SHUT * math.radians(deg) * self.coil_axis(prev)
            return T(p + shift) @ m @ T(-p)
        if n == "Neck2" and self.coils:  # задняя шея: поворот хвоста — с ней, подъём — гасит
            level = np.linalg.inv(self.coil_turn(self.coils[-1], ch)) @ tilt(V(0, 0, 0), "Z", ch["turn:" + self.coils[-1]])
            return T(p) @ level @ T(-p) @ self.slither_neck(n, p, ch)
        if self.move.get("kind") == "slither":
            return self.slither_neck(n, p, ch)
        if n in RIDE or n in LEVEL:  # LEVEL — в solve
            return np.eye(4)
        if n in self.pops:  # тост выскакивает из щели вдвое выше крышки-шапочки, чуть качаясь в своей плоскости
            return T((0.0, 0.0, POP_K * ch["pop"])) @ tilt(p, "Y", 0.5 * ch["sway"])
        if role in ("head", "sway") and n in ("Neck", "Head"):
            k = 0.4 if n == "Neck" and "Head" in self.P else 1.0
            if n == "Head" and self.parent.get("Head") == "Neck":
                k = 0.6
            peck = ch["peck"] * (1.0 if n == "Neck" else -1.0)
            return tilt(p, "Z", k * ch["hyaw"]) @ nod(k * ch["hnod"] + peck) @ tilt(p, "Y", k * ch["hroll"])
        if n == "Jaw" and self.ID.startswith("Z"):  # челюсть с ролью head в rig.json D107
            return nod(ch["jaw"])
        if role == "head":
            return tilt(p, "Z", ch["hyaw"]) @ nod(ch["hnod"]) @ tilt(p, "Y", ch["hroll"])
        if role == "jaw":
            return nod(ch["jaw"])  # +X: перед опускается — рот открывается
        if role == "wing":  # взмах: вокруг hinge (по умолчанию — ось вперёд-назад: крыло поднимается вбок)
            return rot_axis(p, hinge if hinge is not None else V(0.0, 1.0, 0.0), -side * ch["wing"]) @ tilt(p, "X", ch["twist"])
        if n.startswith("Antenna"):  # усик: вперёд-назад с запаздыванием и вбок
            return tilt(p, "X", ch["ant"]) @ tilt(p, "Y", side * 0.5 * ch["sway"])
        if role == "lid":
            if n == "Lids":  # веки: опустить на долю высоты (моргнуть)
                lo, hi = self.box[n]
                return T((0.0, 0.0, -ch["blink"] * 0.6 * (hi[2] - lo[2])))
            if n in POP:  # крышка-шапочка подпрыгивает и кренится
                return T((0.0, 0.0, ch["pop"])) @ tilt(p, "X", -ch["lid"]) @ tilt(p, "Y", 0.5 * ch["sway"])
            return tilt(p, "X", -ch["lid"])  # крышка на петле (рот жабы) только открывается
        if role == "brow":
            return T((0.0, 0.0, ch["brow"]))
        if role == "ear":
            return tilt(p, "Y", side * (ch["ear"] + ch.get("ear" + n[-1], 0.0))) @ nod(-0.5 * ch["ear"])
        if n in self.tails:  # хвост василиска лежит на земле: только вбок
            return tilt(p, "Z", ch["tw:" + n]) @ tilt(p, "X", 0.5 * ch["tail"] if self.tails is TAILS else 0.0)
        if self.ID in CLAWS and n.startswith(("Arm", "Claw")):
            if n.startswith("Arm"):  # рука прижата к груди и чуть ходит вперёд-назад
                return tilt(p, "Z", -side * 0.3 * ch["pinch"]) @ tilt(p, "X", -0.5 * (ch["arm"] + ch["arm" + n[-1]]))
            return tilt(p, "Z", -side * 0.5 * ch["pinch"]) @ tilt(p, "X", -0.4 * ch["arm" + n[-1]])
        if role == "tail":
            return tilt(p, "Z", ch["tside"]) @ tilt(p, "X", ch["tail"])
        if role == "tongue":
            return tilt(p, "X", ch["tongue"]) @ tilt(p, "Y", 0.5 * ch["sway"])
        if role == "wheel":
            return rot_axis(p, self.axis_of(n, SPIN.get(f"{self.ID}.{n}", SPIN.get(n, "x"))), ch["spin"])
        if role == "sway" and n in HINGE_X:  # дужка ведра висит в ушках: качается только вокруг их оси
            return tilt(p, "X", 0.5 * ch["swayx"])
        if role == "sway":
            k = HEAVY.get(n, 1.0) if self.ID.startswith("Z") else 1.0
            return tilt(p, "Y", k * ch["sway"]) @ tilt(p, "X", k * ch["swayx"])
        return np.eye(4)

    def slither_neck(self, n, p, ch):
        """Две шеи и две головы змеи: у каждой своя волна, голова держится ровнее шеи."""
        c, head = ch["neck2" if n.endswith("2") else "neck1"], n.startswith("Head")
        back = -1.0 if n.endswith("2") else 1.0  # вторая голова смотрит назад: её «вперёд» — в другую сторону
        return (tilt(p, "Z", (0.6 if head else 0.4) * back * ch["hyaw"])
                @ tilt(p, "X", (-0.75 if head else 1.0) * c + (back * ch["hnod"] if head else 0.0))
                @ tilt(p, "Y", (0.6 if head else 0.4) * ch["hroll"]))

    def solve(self, ch, tg, dirs=False):
        F, J = {}, {}
        mb = self.body(ch)
        F["Body"], J["Body"] = mb, app(mb, self.P["Body"])
        leg_parts = {n for lg in self.legs.values() for n in (lg["top"], lg["mid"], lg["foot"], lg.get("spring")) if n}
        arm_parts = {n for a in self.arms.values() for n in a if n}
        def place(n, parent, ch):
            F[n] = F[parent] @ self.local(n, ch)
            J[n] = app(F[parent], self.P[n])
            if n in LEVEL:  # ровно, как корпус, в точке крепления
                m = T(J[n])
                m[:3, :3] = mb[:3, :3]
                F[n] = m @ T(-self.P[n])

        def sink(n):  # на сколько низ рамки части ниже, чем в покое
            lo, hi = self.box[n]
            return lo[2] - min(app(F[n], (x, y, lo[2]))[2] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]))

        later = []  # части на ноге или руке (стопа задней ноги-пружины на голени) — после ног и рук
        for n, parent in self.ORDER[1:]:
            if n in leg_parts or n in arm_parts:
                continue
            if parent is None:  # карниз: стоит на земле сам
                F[n], J[n] = self.local(n, ch), self.P[n]
                continue
            if parent not in F:
                later.append((n, parent))
                continue
            place(n, parent, ch)
        for n in [n for n in LEVEL if n in F]:  # щётка ушла бы под пол — голова чуть поднимает морду
            head = n
            while head in self.parent and self.role.get(head) != "head":
                head = self.parent[head]
            hk = ch
            for _ in range(3):
                drop = sink(n)
                if drop <= 1e-4 or self.role.get(head) != "head":
                    break
                d = J[n] - J[head]
                hk = dict(hk, hnod=hk["hnod"] - math.degrees(drop / max(math.hypot(d[0], d[1]), 0.3)))
                for m, parent in self.ORDER:  # голова и всё, что на ней, заново
                    a = m
                    while a in self.parent and a != head:
                        a = self.parent[a]
                    if a == head and m not in leg_parts and m not in arm_parts:
                        place(m, parent, hk)
            drop = sink(n)
            if drop > 0:  # остаток — щётка скользит вверх по трубке телескопа
                F[n] = T((0.0, 0.0, drop)) @ F[n]
        # руки: прямой поворот (плечо вниз-вверх, локоть, кисть сжимается)
        for s, (up, low, hand) in self.arms.items():
            sg = 1.0 if s == "L" else -1.0
            a = ch["arm"] + ch["arm" + s]
            F[up] = mb @ tilt(self.P[up], "X", -a) @ tilt(self.P[up], "Y", sg * (0.4 * a + ch["drop"]))
            J[up] = app(mb, self.P[up])
            last = up
            if low:
                F[low] = F[up] @ tilt(self.P[low], "X", 0.5 * a - ch["fore" + s])
                J[low], last = app(F[up], self.P[low]), low
            if hand:
                F[hand] = F[last] @ tilt(self.P[hand], "X", -ch["fist" + s]) @ tilt(self.P[hand], "Z", sg * ch["pinch"])
                J[hand] = app(F[last], self.P[hand])
        miss, lowest, signed = 0.0, 9.0, {}
        rb = mb[:3, :3]
        for tag, lg in self.legs.items():
            target, phi, _ = tg[tag]
            hip = app(mb, self.P[lg["top"]])
            if lg["kind"] == "spring":  # бедро с корпусом, голень к цели, нижняя половина пружины скользит по оси
                knee, l2 = app(mb, self.P[lg["mid"]]), lg["len"][1]
                d0, d = unit(rb @ (lg["ankle"] - self.P[lg["mid"]])), unit(target - knee)
                axis = np.cross(d0, d)
                ang = math.degrees(math.atan2(np.linalg.norm(axis), float(np.dot(d0, d))))
                turn = rot_axis((0.0, 0.0, 0.0), axis, ang) if np.linalg.norm(axis) > 1e-9 else np.eye(4)
                rot = np.eye(4)
                rot[:3, :3] = rb
                dist = float(np.linalg.norm(target - knee))
                ext = min(max(dist - l2, SPRING_EXT[0]), SPRING_EXT[1])
                miss = max(miss, abs(dist - l2 - ext))
                F[lg["top"]], J[lg["top"]] = mb, hip
                F[lg["mid"]], J[lg["mid"]] = T(knee) @ turn @ rot @ T(-self.P[lg["mid"]]), knee
                F[lg["spring"]] = T(d * ext) @ F[lg["mid"]]
                J[lg["spring"]] = app(F[lg["mid"]], self.P[lg["spring"]])
                lowest = min(lowest, (knee + d * (l2 + ext))[2] + self.limbs[tag].heel[1])
                continue
            if self.slide and lg["kind"] == "sole":
                F[lg["top"]], F[lg["mid"]] = self.stick(lg, target, self.idle_xy[tag][1], tg[tag][2])
                J[lg["top"]], J[lg["mid"]] = hip, app(F[lg["top"]], self.P[lg["mid"]])
                lowest = min(lowest, *(app(F[lg["mid"]], lg[k])[2] for k in ("ankle", "heel")))
                continue
            pole = rb @ self.pole[tag]
            l1, l2 = lg["len"]
            if lg["kind"] == "sole":
                run = self.perch and ch["perch"] > 0.5  # Горгулья на бегу: задняя лапа на носке, пятка поднята
                if run:
                    pole = V(0.0, 1.0, 0.0)
                ftop, fmid, knee, ankle, m = self.sole(lg, hip, target, pole, rb, tg[tag][2] and not run)
                F[lg["top"]], F[lg["mid"]], J[lg["top"]], J[lg["mid"]] = ftop, fmid, hip, knee
                lowest = min(lowest, ankle[2], app(fmid, lg["heel"])[2])
            else:
                knee, ankle, m = ik(hip, target, l1, l2, pole)
            miss = max(miss, m)
            if lg["kind"] != "sole":
                hinge = unit(np.cross(target - hip, pole))
                F[lg["top"]], J[lg["top"]] = seg_frame(hip, knee, hinge), hip
                F[lg["mid"]], J[lg["mid"]] = seg_frame(knee, ankle, hinge), knee
            lb = self.limbs[tag]
            if lg["foot"]:
                up = self.raised.get(tag)
                rf = R("X", -(phi or 0.0))
                f0 = getattr(self, "f0", None)
                if up and phi is not None:  # голень и копыто считаются от ровно стоящей ноги, не от поднятой
                    dshin = (F[lg["mid"]] @ CL.inv(f0[lg["mid"]]) @ R("X", up["shin"]))[:3, :3]
                    rf[:3, :3] = limit_rel(dshin, rf[:3, :3], ANKLE_MAX) @ R("X", -up["foot"])[:3, :3]
                elif f0 is not None:  # стопа не дальше ANKLE_MAX от голени (D78 ±40°): в переносе — за голенью
                    dshin = (F[lg["mid"]] @ CL.inv(f0[lg["mid"]]))[:3, :3]
                    rf[:3, :3] = limit_rel(dshin, rf[:3, :3], ANKLE_MAX)
                mf = T(ankle) @ rf
                F[lg["foot"]], J[lg["foot"]] = mf @ T(-lg["ankle"]), ankle  # стопа ровно, как в покое
                for yy in () if up else (lb.heel[0], lb.toe[0]):
                    lowest = min(lowest, app(mf, (0.0, yy, lb.heel[1]))[2])
            elif lg["kind"] != "sole":
                lowest = min(lowest, ankle[2] + lb.heel[1])
            if self.perch and lg["kind"] == "sole":
                continue
            thigh = rb.T @ (knee - hip)
            if dirs:
                like = self.raised.get(tag)  # пределы бедра — от ровно стоящей ноги
                pair = self.legs[like["like"]] if like else None
                self.rest_dirs[tag] = unit(self.P[pair["mid"]] - self.P[pair["top"]]) if pair else unit(thigh)
            elif self.rest_dirs:
                d0, d1 = self.rest_dirs[tag], unit(thigh)
                ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(d0, d1))))))
                signed[f"hip:{tag}"] = ang if d1[1] <= d0[1] else -ang  # + вперёд (к морде, −y)
                a, b = unit(knee - hip), unit(ankle - knee)
                bend = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b))))))
                if np.dot(knee - (hip + ankle) / 2, pole) < -1e-4:
                    bend = -bend
                signed[f"knee:{tag}"] = bend
        for n, parent in later:  # едут на своей ноге или руке (роль — как у остальных частей)
            F[n] = F[parent] @ self.local(n, ch)
            J[n] = app(F[parent], self.P[n])
        return F, J, {"miss": miss, "lowest": lowest, "signed": signed}

    def stick(self, lg, target, y0, stand):
        """Нога-палочка (SLIDE): target — место носка, y0 — носок в покое. → системы бедра и голени."""
        hip0, toe0 = self.P[lg["top"]], lg["ankle"]
        d, tall = float(target[1] - y0), float(hip0[2] - toe0[2])
        top = max(-self.slide["hip"], min(self.slide["hip"], 0.5 * d))  # сдвиг верха бедра в брюхе
        lean = math.degrees(math.asin(max(-0.6, min(0.6, (d - top) / tall))))
        turn = tilt(toe0, "X", lean)
        z0 = float(toe0[2])
        low = min(app(turn, toe0)[2], app(turn, lg["heel"])[2]) - z0  # перекат: на земле носок или пятка
        ground = float(target[2]) if stand else z0 - self.ledge  # у сидящих на карнизе пол на бегу ниже, чем в покое
        up = float(target[2]) - z0
        thigh = T((0.0, d, up - low)) @ turn
        k = max(0.0, min(1.0, (float(target[2]) - ground) / (self.slide["h"] * self.leg_len)))
        bend = self.slide["bend"] * k
        if k > 0.0 and self.slide.get("knee"):  # бедро вперёд-вверх, голень под ним
            thigh = thigh @ tilt(hip0, "X", -self.slide["knee"] * k)
        shin = thigh @ tilt(self.P[lg["mid"]], "X", bend)
        sink = min(app(shin, toe0)[2], app(shin, lg["heel"])[2]) - ground
        if sink < 0.0:
            thigh, shin = T((0.0, 0.0, -sink)) @ thigh, T((0.0, 0.0, -sink)) @ shin
        return thigh, shin

    def sole(self, lg, hip, target, pole, rb, stand):
        """Нога со слитой стопой: target — место носка, stand — стоит на земле. → системы бедра и голени, колено,
        носок, недотяг (расхождение колена)."""
        l1, l2 = lg["len"]
        hip0, knee0, toe0, heel0 = self.P[lg["top"]], self.P[lg["mid"]], lg["ankle"], lg["heel"]
        lh = float(np.linalg.norm(heel0 - knee0))

        def frame(o0, e0, o, e):  # поворот отрезка o0 → e0 (покой) в o → e; бок части остаётся вбок от корпуса
            def basis(d, side):
                d = unit(d)
                x = unit(side - np.dot(side, d) * d)
                return np.column_stack([x, d, np.cross(x, d)])
            m = T(o)
            m[:3, :3] = basis(e - o, rb[:, 0]) @ basis(e0 - o0, V(1.0, 0.0, 0.0)).T
            return m @ T(-o0)

        if not stand:
            knee, toe, m = ik(hip, target, l1, l2, pole)
            shin = frame(knee0, toe0, knee, toe)
            if app(shin, heel0)[2] < 0.0:  # пятка задевает пол — подошва плашмя на той высоте, где достаёт бедро
                side = target - toe0 + knee0 - hip
                rise = math.sqrt(max(l1 * l1 - side[0] ** 2 - side[1] ** 2, 0.0))
                toe = V(target[0], target[1], max(0.0, hip[2] - rise - (knee0[2] - toe0[2])))
                shin = T(toe - toe0)
                knee = app(shin, knee0)
                m = abs(float(np.linalg.norm(knee - hip)) - l1)
            return frame(hip0, knee0, hip, knee), shin, knee, toe, m
        flat = T(target - toe0)
        knee = app(flat, knee0)
        gap = float(np.linalg.norm(knee - hip)) - l1
        best = (abs(gap), frame(hip0, knee0, hip, knee), flat, knee, target, abs(gap))
        if abs(gap) <= SOLE_GAP / 2:
            return best[1:]
        for end0, length in ((toe0, l2), (heel0, lh)):  # перекат: на носок или на пятку, колено в обе стороны
            for sg in (1.0, -1.0):
                end = target + (end0 - toe0)
                knee, e, m = ik(hip, end, l1, length, sg * (rb @ V(0.0, 1.0, 0.0)))
                shin = frame(knee0, end0, knee, e)
                toe, heel = app(shin, toe0), app(shin, heel0)
                ang = math.acos(max(-1.0, min(1.0, (np.trace(shin[:3, :3]) - 1) / 2)))
                cost = 3 * m + 3 * max(0.0, -toe[2], -heel[2]) + 0.1 * ang
                if cost < best[0]:
                    best = (cost, frame(hip0, knee0, hip, knee), shin, knee, toe, m)
        return best[1:]

    def hop(self, name, title, spec):
        """Скачок (HOP): высоты плеч и таза — по кривым, носки — по фазам; тело поднято и наклонено так, чтобы
        суставы ног оказались на этих высотах."""
        T_, duty, (ahead, behind), L = spec["T"], spec["duty"], spec["reach"], self.leg_len
        a = (ahead + behind) * L / 2
        g = {"T": T_, "duty": {"front": duty, "hind": duty}, "h": {"front": spec["h"] * L, "hind": spec["h"] * L},
             "phi": {"front": (0.0, 0.0, 0.0), "hind": (0.0, 0.0, 0.0)}, "xin": {},
             "a": {"front": a, "hind": a},
             "center": {n: self.idle_xy[n][1] - ahead * L + a for n in self.limbs}}  # касание впереди покоя (−y)
        front, hind = (self.P[k] - self.P["Body"] for k in ("UpperFL", "ThighBL"))

        def extra(t, ch):
            f, h = cycle(spec["front"], t / T_), cycle(spec["hind"], t / T_)
            pitch = math.asin(max(-0.24, min(0.24, (h - f) / (hind[1] - front[1]))))  # + : перед вниз
            ch["hop"] = math.degrees(pitch)
            ch["lift"] += f - front[1] * math.sin(pitch) - front[2] * (math.cos(pitch) - 1)
            ch["hnod"] += -0.7 * math.degrees(pitch) + 2.0 * math.sin(2 * math.pi * t / T_ + 0.6)
            ch["tail"] += 8.0 + 10.0 * math.sin(2 * math.pi * t / T_ + 1.2)
            ch["swayx"] += 8.0 * math.sin(2 * math.pi * t / T_ - 0.6)  # гриб на спине отстаёт от скачка

        return CL.Clip(name, title, T_, [self.rest], self.stepper(g), extra, gait=g, events=self.contacts(g))

    def breath(self, t, usual=0.0):
        """Дыхание D114: на сколько стадов корпус опущен в покое в момент t (минус — приподнят); usual — если вида нет в BREATH."""
        return BREATH[self.ID] * (1 - math.cos(2 * math.pi * t / IDLE)) / 2 if self.ID in BREATH else usual

    def settle(self, down):
        """Задняя нога без голени (сова на карнизе): корпус опустился на down — на столько он подаётся вперёд, чтобы стопа
        осталась на месте (длина бедра постоянна)."""
        d = np.asarray(self.P["ThighBL"]) - np.asarray(self.P["FootBL"])
        flat = math.sqrt(float(d @ d) - d[0] ** 2 - (d[2] - down) ** 2)
        return math.copysign(flat - abs(d[1]), d[1])

    # ── кит (MOVE whale) ──
    def whale_part(self, n, p, side, ch):
        """Кит: голова кивает против волны, хвост и лопасти бьют вверх-вниз (волна от головы), плавники гребут, удочка и
        фонарь отстают; облако на спине едет с телом и чуть дышит."""
        if n == "Head":
            return tilt(p, "Z", ch["hyaw"]) @ tilt(p, "X", ch["hnod"]) @ tilt(p, "Y", ch["hroll"])
        if n == "Tail":
            return tilt(p, "X", -ch["tail"]) @ tilt(p, "Z", ch["tside"])
        if n == "Fluke":
            return tilt(p, "X", -ch["fluke"]) @ tilt(p, "Z", 0.6 * ch["tside"])
        if n.startswith("Fin"):  # взмах вокруг оси вперёд-назад и гребок назад
            return rot_axis(p, V(0.0, 1.0, 0.0), -side * ch["wing"]) @ tilt(p, "X", ch["twist"])
        if n == "Cloud":
            return T((0.0, 0.0, ch["pop"]))
        if n == "Rod":
            return tilt(p, "X", ch["swayx"]) @ tilt(p, "Y", ch["sway"])
        return tilt(p, "X", ch["ant"]) @ tilt(p, "Y", -1.6 * ch["sway"])  # фонарь висит на крюке

    def whale_clips(self):
        """Кит висит в воздухе и плывёт: волна от головы к хвосту вверх-вниз, один удар хвоста за цикл."""
        rest, tau = self.rest, 2 * math.pi

        def swim(amp, hover, beats, dur):
            def extra(t, ch):
                u = tau * beats * t / dur
                ch["lift"] += hover + 0.14 * amp * math.sin(u)
                ch["pitch"] += 5.0 * amp * math.cos(u)
                ch["hnod"] += -6.0 * amp * math.cos(u - 0.5)
                ch["tail"] += 17.0 * amp * math.sin(u - 0.9) + 8.0 * amp
                ch["fluke"] += 24.0 * amp * math.sin(u - 1.9) + 6.0 * amp
                ch["wing"] += 6.0 * amp + 16.0 * amp * math.sin(u + 0.4)
                ch["twist"] += 12.0 * amp * math.cos(u + 0.4)
                ch["swayx"] += 6.0 * amp * math.sin(u - 1.3)
                ch["ant"] += -13.0 * amp + 15.0 * amp * math.sin(u - 2.1)
                ch["pop"] += 0.05 * amp * math.sin(u - 1.0)
            return extra

        def idle(t, ch):
            u = tau * t / IDLE
            swim(0.45, 0.16, 1, IDLE)(t, ch)
            ch["hyaw"] += 6.0 * math.sin(u + 0.6)
            ch["roll"] += 2.5 * math.sin(u + 1.8)
            ch["sway"] += 5.0 * math.sin(u + 0.2)

        def struggle(t, ch):
            u = tau * t / STRUGGLE
            swim(1.0, 0.3, 2, STRUGGLE)(t, ch)
            ch["hyaw"] += 14.0 * math.sin(u + 0.6)
            ch["yaw"] += 9.0 * math.sin(u)
            ch["roll"] += 10.0 * math.sin(u + 0.5)
            ch["tside"] += 14.0 * math.sin(u - 0.8)
            ch["sway"] += 14.0 * math.sin(u + 1.0)

        def clip(name, title, dur, extra, speed=None):
            return CL.Clip(name, title, dur, [rest], lambda t: {}, extra, gait=self.ride(speed, dur) if speed else None)

        return [clip("idle", "Покой (висит)", IDLE, idle),
                clip("run", "Плывёт", 0.8, swim(1.0, 0.25, 1, 0.8), self.move["run"]),
                clip("walk", "Плывёт медленно", 1.6, swim(0.7, 0.18, 1, 1.6), self.move["walk"]),
                clip("struggle", "Сопротивление (втягивание в Ловибум)", STRUGGLE, struggle)]

    # ── летают, плавают, ползают (MOVE) ──
    def tucked(self, ch, up, back, paddle=None):
        """Лапы в воздухе: едут с корпусом, кончики подтянуты на up вверх, на back назад и чуть к телу; paddle(нога) —
        добавка вверх (перебирает лапами)."""
        mb, out = self.body(self.limit(ch)), {}
        for n, lg in self.legs.items():
            a = lg["ankle"]
            more = paddle(n) if paddle else 0.0
            out[n] = (app(mb, (a[0] * 0.88, a[1] + back, a[2] + up + more)), 0.0, False)
        return out

    def tail_wave(self, ch, u, amp):
        """Хвост из трёх частей: боковая волна от корня к кончику."""
        if self.wavy:
            for i, n in enumerate(self.tails):
                ch["tw:" + n] += amp * (1.0 + 0.25 * i) * math.sin(u - 0.9 * i)

    def ride(self, speed, dur):
        """Поле gait клипа без опоры: только скорость по земле (темп клипа в игре)."""
        return {"T": dur, "duty": {"air": 0.5}, "a": {"air": speed * 0.5 * dur / 2}}

    def drift(self, t, dur, ch, amp, back, k=1):
        """Части рядом с телом (острова, мальки): плавают со сдвигом по фазе одна за другой, back — отстают на бегу."""
        for i, n in enumerate(self.free):
            u = 2 * math.pi * (k * t / dur) - 0.9 * i
            ch["z:" + n] += amp * (0.35 + math.sin(u))
            ch["y:" + n] += back * (1.0 + 0.35 * math.sin(u + 1.1))
            if n.startswith("Fry"):
                ch["x:" + n] += amp * 1.2 * math.cos(u)

    def air_clips(self):
        kind, rest = self.move["kind"], self.rest
        fly, tau = kind == "fly", 2 * math.pi

        def air(name, title, dur, extra, legs, speed=None):
            def sample(t, ch):
                extra(t, ch)
            def targets(t):
                if not self.legs:
                    return {}
                ch = dict(rest)
                extra(t, ch)
                return legs(t, ch)
            return CL.Clip(name, title, dur, [rest], targets, sample, gait=self.ride(speed, dur) if speed else None)

        def idle(t, ch):
            u = tau * t / IDLE
            ch["hyaw"] += 6.0 * math.sin(u)
            ch["hnod"] += 2.5 * math.sin(2 * u)
            if fly:  # стоит на шести лапах, складывает и раскрывает лепестки, хвост ведёт
                ch["lift"] -= self.breath(t, 0.02 * (1 - math.cos(2 * u)) / 2)
                ch["wing"] += 5.0 * math.sin(2 * u) + 16.0 * bump(t, 1.9, 2.3) + 16.0 * bump(t, 2.3, 2.7)
                ch["tside"] += 5.0 * math.sin(u + 0.6)
                ch["tail"] += 3.0 * math.sin(2 * u)
            else:  # висит и покачивается, подгребает плавниками; мальки кружат
                ch["lift"] += 0.42 + 0.16 * math.sin(2 * u) - self.breath(t)
                ch["pitch"] += 2.5 * math.sin(2 * u + 1.2)
                ch["roll"] += 2.0 * math.sin(u)
                ch["tside"] += 14.0 * math.sin(2 * u)
                ch["wing"] += 14.0 * math.sin(4 * u)
                ch["twist"] += 12.0 * math.cos(4 * u)
                self.drift(t, IDLE, ch, 0.22, 0.0, 2)

        def move(dur, amp, beats, hover):
            def extra(t, ch):
                u = tau * t / dur
                ch["lift"] += hover + amp * 0.12 * math.sin(2 * u)
                ch["hyaw"] += -amp * 3.0 * math.sin(u)
                if fly:
                    b = beats * u
                    ch["pitch"] += amp * (7.0 + 1.5 * math.sin(2 * u))
                    ch["roll"] += amp * 4.0 * math.sin(u)
                    ch["hnod"] += amp * -5.0
                    ch["wing"] += 4.0 + 23.0 * math.sin(b)
                    ch["twist"] += 8.0 * math.cos(b)
                    ch["tside"] += amp * 10.0 * math.sin(u + 2.2)
                    ch["tail"] += amp * (-4.0 + 5.0 * math.sin(2 * u + 2.4))
                    ch["lift"] -= 0.05 * math.sin(b + 0.5)
                else:  # плывёт: хвост бьёт вбок, корпус виляет навстречу, плавники гребут
                    ch["pitch"] += amp * (4.0 + 3.0 * math.sin(2 * u + 1.0))
                    ch["yaw"] += -amp * 7.0 * math.sin(u - 0.7)
                    ch["roll"] += amp * 4.0 * math.sin(u)
                    ch["tside"] += 29.0 * (0.4 + 0.6 * amp) * math.sin(u)
                    ch["wing"] += amp * (14.0 + 20.0 * math.sin(2 * u))
                    ch["twist"] += amp * 20.0 * math.cos(2 * u)
                    self.drift(t, dur, ch, 0.16, 0.4 * amp)
            return extra

        def struggle(t, ch):
            u = tau * t / STRUGGLE
            ch["hyaw"] += 16.0 * math.sin(u + 0.6)
            ch["pitch"] += -7.0 + 3.0 * math.sin(2 * u)
            ch["roll"] += 8.0 * math.sin(u)
            ch["yaw"] += 8.0 * math.sin(u + 0.4)
            ch["lift"] += 0.45 + 0.1 * math.sin(2 * u)
            ch["tside"] += 26.0 * math.sin(u)
            if fly:
                ch["wing"] += 4.0 + 25.0 * math.sin(4 * u)
                ch["twist"] += 8.0 * math.cos(4 * u)
                ch["tail"] += 10.0 + 6.0 * math.sin(2 * u)
            else:
                ch["wing"] += 12.0 + 24.0 * math.sin(3 * u)
                self.drift(t, STRUGGLE, ch, 0.3, 0.0)

        paddle = lambda t: lambda n: 0.2 * math.sin(tau * 2 * t / STRUGGLE + 2.1 * (sum(map(ord, n)) % 3))  # noqa: E731
        return [air("idle", "Покой", IDLE, idle, lambda t, ch: self.planted({})),
                air("run", "Полёт" if fly else "Плывёт", RUN, move(RUN, 1.0, 3, 0.95 if fly else 0.5),
                    lambda t, ch: self.tucked(ch, 1.0, 0.85), self.move["run"]),
                air("walk", "Медленный полёт" if fly else "Плывёт медленно", WALK, move(WALK, 0.45, 5, 0.6 if fly else 0.45),
                    lambda t, ch: self.tucked(ch, 0.7, 0.5), self.move["walk"]),
                air("struggle", "Сопротивление (втягивание в Ловибум)", STRUGGLE, struggle,
                    lambda t, ch: self.tucked(ch, 0.3, 0.1, paddle(t)))]

    def coil_axis(self, n):
        """Куда тянется часть тела змеи (Body, Coil*) в покое, по земле: от её точки к следующей."""
        chain = ["Neck", *self.coils, "Neck2"]  # Body начинается у передней шеи
        i = 0 if n == "Body" else chain.index(n)
        d = self.P[chain[i + 1]] - self.P[chain[i]]
        return unit(V(d[0], d[1], 0.0))

    def coil_turn(self, n, ch):
        """Поворот части тела змеи относительно корпуса: turn — вбок, rise — дальний конец вверх, градусы."""
        if n not in self.coils:
            return np.eye(4)
        a, zero = self.coil_axis(n), V(0.0, 0.0, 0.0)
        return tilt(zero, "Z", ch["turn:" + n]) @ rot_axis(zero, np.cross(a, V(0.0, 0.0, 1.0)), ch["rise:" + n])

    def wave(self, ch, u, side, lift, wide):
        """Змеиная волна в фазе u: бежит от передней шеи к задней. side — вбок, градусы; lift — высота горба, стады;
        wide — насколько кольцо раскрыто на каждом суставе, градусы."""
        chain, h0 = [*self.coils, "Neck2"], 0.0
        for i, part in enumerate(self.coils):
            ch["turn:" + part] += wide * (i + 1) + side * (math.sin(u - 1.5 * (i + 1)) - math.sin(u))
            last = i == len(self.coils) - 1
            h1 = lift * max(0.0, math.sin(u - 2.1 * (i + 1) + 0.9)) ** 1.5 * (0.6 if last else 1.0)
            long = np.linalg.norm((self.P[chain[i + 1]] - self.P[part])[:2])
            ch["rise:" + part] += math.degrees(math.asin(max(-0.6, min(0.6, (h1 - h0) / long))))
            h0 = h1

    def slither_clips(self):
        """Двуглав: змеиная волна по четырём частям тела (wave) от передней шеи к задней, корпус идёт S-дугой, кольцо
        на ходу раскрывается; шеи по очереди тянутся вперёд. В покое та же волна — медленно и слабо."""
        rest, tau = self.rest, 2 * math.pi

        def idle(t, ch):
            u = tau * t / IDLE
            self.wave(ch, u, 3.5, 0.05, 0.0)
            ch["lift"] -= self.breath(t)
            ch["neck1"] += 4.0 * math.sin(u)
            ch["neck2"] += 5.0 * math.sin(u + 2.2)
            ch["hyaw"] += 9.0 * math.sin(u + 0.5)
            ch["hnod"] += 3.0 * math.sin(2 * u)
            ch["hroll"] += 3.0 * math.sin(u + 1.0)

        def move(dur, amp):
            def extra(t, ch):
                u = tau * t / dur
                self.wave(ch, u, 11.0 * amp, 0.5 * amp, 17.0 * amp)
                ch["yaw"] += amp * 9.0 * math.cos(u)
                ch["bx"] += amp * 0.3 * math.sin(u)
                ch["by"] -= amp * 0.16 * math.sin(2 * u)
                ch["neck1"] += amp * (5.0 + 11.0 * math.sin(u))  # + : вперёд по ходу
                ch["neck2"] += amp * (5.0 - 11.0 * math.sin(u))
                ch["hyaw"] += -amp * 8.0 * math.cos(u - 0.5)
                ch["hroll"] += amp * 7.0 * math.sin(u)
            return extra

        def struggle(t, ch):
            u = tau * t / STRUGGLE
            self.wave(ch, 2 * u, 8.0, 0.16, 4.0)
            ch["yaw"] += 10.0 * math.sin(u)
            ch["bx"] += 0.12 * math.sin(2 * u)
            ch["neck1"] += -6.0 + 14.0 * math.sin(u)
            ch["neck2"] += 6.0 + 14.0 * math.sin(u + 2.4)
            ch["hyaw"] += 20.0 * math.sin(u + 0.8)
            ch["hroll"] += 12.0 * math.sin(2 * u)

        def clip(name, title, dur, extra, speed=None):
            return CL.Clip(name, title, dur, [rest], lambda t: {}, extra, gait=self.ride(speed, dur) if speed else None)

        return [clip("idle", "Покой", IDLE, idle),
                clip("run", "Скользит", RUN * 1.2, move(RUN * 1.2, 1.0), self.move["run"]),
                clip("walk", "Скользит медленно", WALK * 1.2, move(WALK * 1.2, 0.6), self.move["walk"]),
                clip("struggle", "Сопротивление (втягивание в Ловибум)", STRUGGLE, struggle)]

    # ── клипы ──
    def gait(self, period, duty, v, h, phi):
        groups = {lb.group for lb in self.limbs.values()}
        g = {"T": period, "duty": {gr: duty for gr in groups}, "h": {gr: h for gr in groups},
             "phi": {gr: phi for gr in groups}, "xin": {},
             "center": {n: self.idle_xy[self.raised[n]["like"] if n in self.raised else n][1] for n in self.limbs}}
        g = CL.gait_a(g, v)
        for n, lg in self.legs.items():
            if self.perch and lg["kind"] == "sole":
                g["center"][n] = float(self.P[lg["top"]][1]) - self.perch["toe"]
        for n in self.straight:  # почти прямая нога: опора от покоя назад (+y), вперёд дальше покоя не ставится
            g["center"][n] += g["a"][self.limbs[n].group]
        return g

    def reach_miss(self, g, dur, extra):
        """Наибольший недотяг IK, самая низкая точка стоп и выход бедра или колена за предел D78 за цикл походки g
        (каналы — покой + extra)."""
        worst, low, over = 0.0, 9.0, False
        for i in range(round(dur * CL.FPS)):
            t = i / CL.FPS
            ch = dict(self.rest)
            extra(t, ch)
            tg = {n: CL.gait_target(lb, t, g) for n, lb in self.limbs.items()}
            info = self.solve(self.limit(ch), tg)[2]
            worst, low = max(worst, info["miss"]), min(low, info["lowest"])
            for key, ang in info["signed"].items():  # бедро и колено в пределах D78 (запас 1°)
                a, b = LIMITS[key.split(":")[0]]
                over = over or ang < a + 1 or ang > b - 1
        return worst, low, over

    def contacts(self, g):
        return {f"{n} касается земли": round((lb.phase * g["T"]) % g["T"], 4) for n, lb in self.limbs.items()}

    def stepper(self, g):
        return lambda t, g=g: {n: CL.gait_target(lb, t, g) for n, lb in self.limbs.items()}

    def clips(self):
        if self.move:
            kinds = {"slither": self.slither_clips, "whale": self.whale_clips}
            return kinds.get(self.move["kind"], self.air_clips)()
        rest = self.rest
        L = self.leg_len
        out = []

        def idle_extra(t, ch):
            down = self.breath(t, 0.012 * (1 - math.cos(2 * math.pi * 2 * t / IDLE)) / 2)
            ch["lift"] -= down
            if self.perch and self.ID in BREATH:
                ch["by"] += self.settle(down)
            ch["pitch"] += self.soft * 0.5 * wave(t, IDLE, 1)
            ch["hyaw"] += 6.0 * wave(t, IDLE, 1)
            ch["hnod"] += 2.5 * wave(t, IDLE, 2, 1.0) - 2.5 * math.sin(1.0)
            ch["jaw"] += 4.0 * bump(t, 1.2, 1.7)
            ch["blink"] += bump(t, 2.45, 2.75)
            ch["brow"] += 0.03 * bump(t, 0.6, 1.3)
            ch["ear"] += 8.0 * bump(t, 0.9, 1.25)
            ch["earL"] += 10.0 * bump(t, 2.0, 2.3)
            ch["tail"] += 5.0 * wave(t, IDLE, 2)
            ch["tside"] += 12.0 * wave(t, IDLE, 1)
            ch["tongue"] += 3.0 * wave(t, IDLE, 2)
            ch["sway"] += 6.0 * wave(t, IDLE, 2)
            ch["swayx"] += 3.0 * wave(t, IDLE, 1, 0.7)
            ch["spin"] += 360.0 * t / IDLE  # колесо — оборот за цикл (цикл замыкается)
            ch["pop"] += 0.03 * bump(t, 0.3, 0.55) + 0.03 * bump(t, 0.6, 0.85)
            ch["lid"] += 6.0 * bump(t, 0.3, 0.85)
            ch["arm"] += 4.0 * wave(t, IDLE, 1)
            ch["pinch"] += 10.0 * bump(t, 1.6, 2.0)
            ch["wing"] += 4.0 * wave(t, IDLE, 2)
            ch["ant"] += 6.0 * wave(t, IDLE, 2, 0.6)
            self.drift(t, IDLE, ch, 0.09, 0.0)
            self.tail_wave(ch, 2 * math.pi * t / IDLE, 9.0)

        hop = HOP.get(self.ID)
        out.append(CL.Clip("idle", "Покой", IDLE, [rest], lambda t: self.planted({}), idle_extra))

        # бег: рысь с подскоком; шаг — по длине ноги (короткие лапы — короткий шаг)
        lift, pitch = 0.05 * L, 4.0

        run_t = self.run_t

        def run_extra(t, ch, dur=run_t, amp=1.0):
            u = 2 * math.pi * t / dur
            ch["lift"] += amp * lift * (0.5 + 0.5 * math.cos(2 * u)) - amp * lift * 0.5
            ch["pitch"] += amp * (pitch + 1.5 * math.sin(2 * u))
            ch["roll"] += amp * 2.5 * self.roll_k * math.sin(u)
            ch["yaw"] += amp * 2.0 * math.sin(u)
            ch["hnod"] += amp * (-3.0 - 3.0 * math.sin(2 * u + 0.6))
            ch["hyaw"] += -amp * 3.0 * math.sin(u)
            ch["jaw"] += amp * (6.0 + 4.0 * math.sin(2 * u))
            ch["ear"] += amp * (-14.0 + 6.0 * math.sin(2 * u + 1.0))
            ch["tail"] += amp * (8.0 + 6.0 * math.sin(2 * u + 1.2))
            ch["tside"] += amp * 14.0 * math.sin(u + 0.8)
            ch["tongue"] += amp * 8.0 * math.sin(2 * u)
            ch["sway"] += amp * 10.0 * math.sin(u + 1.0)
            ch["swayx"] += amp * (-12.0 + 6.0 * math.sin(2 * u + 1.0))  # гэг-деталь полощется назад
            ch["spin"] += 720.0 * t / dur  # колесо крутится на бегу (два оборота за цикл)
            ch["pop"] += amp * 0.04 * (0.5 + 0.5 * math.sin(2 * u + 0.5))  # крышка подпрыгивает «клац-клац»
            ch["lid"] += amp * 5.0 * (0.5 + 0.5 * math.sin(2 * u + 0.5))
            if self.brute:
                b, k = self.brute, 0.75 + 0.25 * amp  # шаг — почти те же махи: вразвалку он и ходит
                ch["drop"] += b["drop"]
                ch["pitch"] += b["lean"] - 0.6 * amp * pitch
                ch["yaw"] += b["yaw"] * k * math.sin(u)
                ch["roll"] += (0.8 - amp) * 2.5 * self.roll_k * math.sin(u) if amp < 0.8 else 0.0
                for side, sg in (("L", 1.0), ("R", -1.0)):
                    ch["arm" + side] += sg * k * b["swing"] * math.sin(u)
                    ch["fore" + side] += sg * k * b["fore"] * math.sin(u - math.pi / 4)
                    ch["fist" + side] += sg * k * b["fist"] * math.sin(u - math.pi / 2)
            else:
                ch["arm"] += amp * 8.0
                ch["armL"] += amp * 14.0 * math.sin(u)
                ch["armR"] -= amp * 14.0 * math.sin(u)
                ch["pinch"] += amp * 12.0 * (0.5 + 0.5 * math.sin(2 * u))
            ch["hnod"] += HEAD_LOW.get(self.ID, 0.0)
            w = WADDLE.get(self.ID)
            if w:  # вразвалку; голова держится ровнее корпуса
                ch["roll"] += (w["roll"] - amp * 2.5 * self.roll_k) * math.sin(u)
                ch["hroll"] -= 0.6 * w["roll"] * math.sin(u)
                back = max(0.0, amp - 0.4) / 0.6  # только на бегу
                ch["pitch"] += w["lean"] * back
                ch["hnod"] -= 0.7 * w["lean"] * back
                ch["twist"] += w["back"] * back
            # крылья отведены и машут в такт шагам; rig.json "wing_run" — доля (створки жука лишь дребезжат)
            ch["wing"] += amp * float(self.rig.get("wing_run", 1.0)) * (12.0 + 8.0 * math.sin(2 * u))
            ch["ant"] += amp * (-14.0 + 6.0 * math.sin(2 * u + 1.5))  # усики отклонены назад, дрожат с запаздыванием
            if self.ID in BIRD:
                ch["peck"] += amp * 11.0 * math.sin(2 * u + 0.3)
            self.drift(t, dur, ch, amp * 0.11, amp * 0.12, 2)
            self.tail_wave(ch, u + 0.8, amp * 13.0)
            ch["flame"] += -12.0 * amp  # пламя ложится назад
            ch["lift"] -= CROUCH.get(self.ID, 0.0) * (1.0 if amp == 1.0 else 0.8)
            if self.perch:  # соскочил с карниза: земля ниже, корпус вперёд
                ch["perch"] = 1.0
                ch["lift"] += self.perch["rise"] - self.ledge
                ch["hop"] += self.perch["lean"]
                ch["hnod"] -= 0.85 * self.perch["lean"]

        if hop:
            out.append(self.hop("run", "Бег (заячий скачок)", hop["run"]))
            out.append(self.hop("walk", "Шаг (короткие прыжки)", hop["walk"]))
        else:
            a_run, h_run, k_phi = 0.26 * L, 0.28 * L, FOOT_ROLL.get(self.ID, (1.0, 1.0))[0]
            if self.slide:
                a_run, h_run = self.slide["step"] * L, self.slide["h"] * L
            for _ in range(16):  # шаг короче и ниже, пока каждая стопа достаёт до цели (сложенные лапы жабы: колено ≤ 130°)
                v_run = 2 * a_run / (0.42 * run_t)
                g = self.gait(run_t, 0.42, v_run, h_run, tuple(k_phi * a for a in PHI["run"]))
                for gr in ("hind", "leg"):  # задние лапы (у двуногих — обе ноги) ниже (HIND_LIFT)
                    if gr in g["h"]:
                        g["h"][gr] *= HIND_LIFT.get(self.ID, 1.0)
                miss, low, over = self.reach_miss(g, run_t, run_extra)
                if miss > 0.01 or over:
                    a_run, h_run = a_run * 0.93, h_run * 0.85
                elif low < -0.015:  # носок длинной стопы в переносе ушёл под пол — стопа перекатывается меньше
                    k_phi *= 0.75
                else:
                    break
            out.append(CL.Clip("run", "Бег (рысь с подскоком)", run_t, [rest], self.stepper(g), run_extra, gait=g,
                               events=self.contacts(g)))

            def walk_extra(t, ch):
                run_extra(t, ch, WALK, 0.4)

            a_walk, h_walk, k_phi = WALK_STEP.get(self.ID, 0.18) * L, WALK_LIFT.get(self.ID, 0.12) * L, FOOT_ROLL.get(self.ID, (1.0, 1.0))[1]  # полу-шаг 0.18 ноги
            for _ in range(12):  # короче, только если стопа не достаёт (низкий крадущийся волк, пень на коротких ногах)
                gw = self.gait(WALK, 0.62, 2 * a_walk / (0.62 * WALK), h_walk, tuple(k_phi * a for a in PHI["walk"]))
                if self.reach_miss(gw, WALK, walk_extra)[0] <= 0.02:
                    break
                a_walk, h_walk, k_phi = a_walk * 0.93, h_walk * 0.9, k_phi * 0.85
            out.append(CL.Clip("walk", "Шаг", WALK, [rest], self.stepper(gw), walk_extra, gait=gw,
                               events=self.contacts(gw)))

        # сопротивление: передние упёрты вперёд, корпус откинут и рвётся то влево, то вправо
        where = {n: (0.0, -0.12 * L if n.startswith("F") or n[1:] in ("1", "2") or n == "L" else 0.1 * L)
                 for n in self.limbs}  # двуногие: левая упёрта вперёд, правая отставлена назад
        if self.brute:
            where["BL"] = (0.0, -0.12 * L)
        for n, lg in self.legs.items():
            if lg["kind"] == "spring" or n in self.straight or n in self.raised:  # нога-пружина и почти прямая нога упираются на месте
                where[n] = (0.0, 0.0)

        def struggle_extra(t, ch):
            u = 2 * math.pi * t / STRUGGLE
            k = self.soft
            ch["lift"] -= max(0.05 * L if k == 1.0 else 0.0, 0.6 * min(0.26, CROUCH.get(self.ID, 0.0)),
                              BRACE.get(self.ID, 0.0))
            ch["pitch"] += k * k * (-6.0 + 2.0 * math.sin(2 * u))
            ch["roll"] += k * k * 6.0 * math.sin(u)
            ch["yaw"] += k * 5.0 * math.sin(u + 0.4)
            ch["hyaw"] += 18.0 * math.sin(u + 0.6)
            ch["hnod"] += -6.0 + 4.0 * math.sin(2 * u)
            ch["hroll"] += -6.0 * math.sin(u)
            ch["jaw"] += 12.0 + 6.0 * math.sin(2 * u)
            ch["blink"] += 0.4
            ch["brow"] += 0.04
            ch["ear"] += -20.0 + 10.0 * math.sin(2 * u)
            ch["tail"] += 16.0 + 8.0 * math.sin(2 * u)
            ch["tside"] += 28.0 * math.sin(u)
            ch["tongue"] += 12.0 * math.sin(2 * u)
            ch["sway"] += 16.0 * math.sin(u + 1.0)
            ch["swayx"] += 10.0 * math.sin(2 * u)
            ch["spin"] += 360.0 * t / STRUGGLE
            ch["pop"] += 0.05 * (0.5 + 0.5 * math.sin(4 * u))
            ch["lid"] += 10.0 * (0.5 + 0.5 * math.sin(4 * u))
            ch["arm"] += 20.0
            ch["armL"] += 16.0 * math.sin(u)
            ch["armR"] -= 16.0 * math.sin(u)
            ch["pinch"] += 20.0 * (0.5 + 0.5 * math.sin(4 * u))
            ch["wing"] += 26.0 + 14.0 * math.sin(4 * u)  # хлопает крыльями
            ch["ant"] += 18.0 * math.sin(2 * u)
            self.drift(t, STRUGGLE, ch, 0.14, 0.0, 2)
            self.tail_wave(ch, u, 20.0)
            if self.ID in CLAWS:  # краб рвётся боком
                ch["bx"] += 0.1 * math.sin(u)

        def scrabble(t):  # заяц упирается передними и скребёт задними по очереди
            tg = self.planted({})
            for n, lb in self.limbs.items():
                w = (2 * t / STRUGGLE + (0.5 if n.endswith("R") else 0.0)) % 1.0
                if n.startswith("B") and w < 0.6:
                    up, (x, y) = math.sin(math.pi * w / 0.6), self.idle_xy[n]
                    tg[n] = (lb.ankle(x, y + 0.23 * L * up, 0.0) + V(0.0, 0.0, 0.05 * L * up), 0.0, False)
            return tg

        out.append(CL.Clip("struggle", "Сопротивление (втягивание в Ловибум)", STRUGGLE, [rest],
                           scrabble if hop else lambda t, w=where: self.planted(w), struggle_extra))
        return out


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = sys.argv[1:]
    write = "--check" not in args
    rig_set = "junk"
    if "--set" in args:
        rig_set = args[args.index("--set") + 1]
        args.remove(rig_set)
    ids = [a for a in args if not a.startswith("--")]
    folder = os.path.join(REPO, "assets", "models", "monsters", rig_set)
    if not ids:
        ids = sorted(f[: -len(".rig.json")] for f in os.listdir(folder) if f.endswith(".rig.json"))
        ids = [i for i in ids if i not in CL.CREATURES]
    CL.OUT = folder  # Creature.export пишет в clips.OUT
    ok = True
    for cid in ids:
        cr = RigCreature(os.path.join(folder, cid + ".rig.json"))
        print(f"{cid}: частей {len(cr.ORDER)}, ног {len(cr.legs)}, рук {len(cr.arms)}, длина ноги {cr.leg_len:.2f}",
              flush=True)
        ok = cr.export(write) and ok
    print("CLIPS_OK" if ok else "CLIPS_WARN: есть нарушения пределов — см. «!» выше", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
