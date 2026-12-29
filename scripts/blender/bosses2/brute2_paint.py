"""Барахольщик (босс 2, D142): краски и роспись. Здесь же масштаб модели и место очков — они нужны и формам, и краскам.

Расписано «от руки» узлами hand_*: большие спокойные тёмные плоскости, светлый верх и тёмный низ каждой детали, стёртая светлая кромка
сверху, немногие сколы только у кромок, ржавчина и копоть в стыках, отсвет очков и топки. Приставки красок: m_ — маска и челюсть,
c_ — ткань, b_ — плечи и грудь.
Порядок: colors(a) — до сборки, after(obj, a) — по готовому мешу (метки в вершинах и узлы); нужен и кадрам, и запеканию.
Зависит от: boss_parts2.py, d107_boss_kit.py, art_style.py.
"""

import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, V  # noqa: E402

KP = 0.0115  # студов в точке листа: рост с рюкзаком 902 точки — 10,4 стада
KIT.setup(KP, 1560, 1200)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 14000  # предел Барахольщика (владелец 2026-12-28), у остальных новых боссов — 10 000
EYE = ((29.5, 1361, 630), 21.8, 15.6)  # середина стекла (отступ, столбец, строка), радиус обода, радиус стекла
AIM = 0.2  # очки разведены наружу: сбоку видно горящий диск

RING = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.036, "dark": 0.2, "bump": 0.5}
# ткань и кожа: ключ: (основной, тёмный, светлый, None, мазки 0–1, грязь 0–1)
CLOTH = {"hood": ("853438", "3E141D", "A34A47", None, 0.12, 0.0), "hoodD": ("1E0B0A", "0E0504", "2C1210", None, 0.2, 0),
         "trim": ("7E4F39", "2E160F", "9E6A4C", None, 0.2, 0.1), "cord": ("9C7038", "553618", "C6994F", None, 0.2, 0),
         "scarf": ("9A6B43", "44290F", "C99B69", None, 0.14, 0.0), "scarfD": ("7A5130", "38220F", "9C6F45", None, 0.14, 0.0),
         "patch": ("6E4E3C", "3E281D", "8A6650", None, 0.25, 0.0), "leather": ("5E3020", "2A130C", "86492F", None, 0.25, 0.1),
         "c_rag": ("8C5F3B", "4A2E1B", "B58658", None, 0.2, 0.05), "c_fray": ("845A38", "42291A", "AC7E50", None, 0.2, 0.0), "c_deep": ("2A1C12", "1A110A", "38271A", None, 0.2, 0),
         "c_neck": ("A8504A", "6A2C2C", "C97A6A", None, 0.14, 0.0), "c_neckD": ("8A3F3C", "582424", "AC5F54", None, 0.14, 0.0),
         "b_vest": ("481B1A", "200B0C", "622724", None, 0.12, 0.0), "b_belly": ("6B4C2E", "2E1D12", "9A7448", None, 0.1, 0.05),
         "b_strap": ("5E3120", "2B140D", "864E33", None, 0.2, 0.1), "b_leather": ("3E2218", "1C0D08", "5E3726", None, 0.2, 0.1), "b_patch": ("654329", "3A2214", "87603C", None, 0.3, 0.1),
         "b_sleeve": ("5E4930", "2A1E13", "8C7048", None, 0.18, 0.1), "b_sleeveD": ("3C2B1D", "20160F", "54402B", None, 0.2, 0.1)}
# металл: ключ: (основной, тёмный, светлый, ржавчина 0–1, (ржавчина, тёмная ржавчина, разводы))
METAL = {"m_iron": ("7C6A54", "2C2016", "BCA686", 0.6, ("74421F", "38200F", "65432C")), "m_ironD": ("35291F", "1C140E", "4E3E30", 0.4, ("643820", "301C11", "4A3324")),
         "m_brow": ("34281F", "150E0A", "534433", 0.55, ("6E3C20", "331D11", "54361F")), "m_browL": ("7E705C", "463C30", "A09078", 0.2, ("7A5030", "4A3422", "6E5C48")),
         "m_cheek": ("3E3228", "17100B", "7C6A56", 0.5, ("6A3E22", "341E12", "4E3826")), "m_cheekL": ("6A5A48", "2C2219", "A8967C", 0.3, ("6A3E22", "341E12", "54402E")),
         "m_lid": ("5A4C3E", "231B15", "A09078", 0.35, ("66422A", "33231A", "4A3828")), "m_lidL": ("8A7A66", "3A2F26", "C8B898", 0.2, ("66422A", "33231A", "5E4A38")),
         "m_door": ("150D09", "080504", "2C2018", 0.2, ("2E180C", "160A05", "20130B")), "m_chin": ("74654F", "2A2016", "B8A482", 0.55, ("74472A", "3A2518", "5E4630")),
         "m_copper": ("723819", "280F07", "BC753A", 0.6, ("5E2A14", "2C1207", "7E3C1A")), "m_copperL": ("8A4E24", "3A1A0A", "E0A050", 0.05, ("7A4522", "40220F", "8E5428")),
         "m_copperD": ("5A2913", "200C05", "96532A", 0.45, ("562610", "241007", "5A2C14")), "m_brass": ("80592C", "2E1C0D", "CB9A50", 0.15, ("5A3C1C", "2C1C0E", "543A22")),
         "m_brassL": ("8E6636", "3A2310", "DCAE62", 0.2, ("6E4A24", "38220F", "583A20")), "m_brassD": ("7E5A2E", "2E1C0D", "CB9C52", 0.12, ("482C18", "24140B", "4A3018")),
         "b_steel": ("B08B5C", "3C2417", "EED7AC", 0.6, ("85502A", "452718", "8C6034")), "b_steelB": ("B08B5C", "3C2417", "EED7AC", 0.6, ("85502A", "452718", "8C6034")),
         "b_steelD": ("3E362F", "1E1813", "5A5046", 0.3, ("5A3620", "2C1C12", "463628")), "b_lame": ("74543A", "28170F", "D2B58A", 0.8, ("7E4822", "3E2414", "744A2A")),
         "b_rim": ("5E544A", "1E1814", "ACA090", 0.45, ("66422A", "33231A", "4A3828")), "b_lameR": ("564C42", "201914", "A09484", 0.45, ("66422A", "33231A", "4A3626")),
         "b_spike": ("5A5148", "1E1916", "B4A99B", 0.35, ("5E3E28", "30221A", "4C4036")), "b_spikeL": ("7A6F63", "2E2721", "CDC2B3", 0.3, ("6A4A34", "3A2A20", "5C4E42")),
         "b_stud": ("665B4F", "261F19", "A89B8A", 0.4, ("66422A", "33231A", "54402E")),
         "b_buckle": ("4C443B", "1C1713", "7A6F62", 0.35, ("66422A", "33231A", "4C392A")), "b_copper": ("8E4E2A", "4C2714", "B8703E", 0.15, ("5F3520", "2E1A12", "64321A")),
         "b_box": ("70442B", "2C1810", "B07C52", 0.8, ("84421E", "3C2010", "7A4322")),
         "b_gold": ("B5842F", "6A4616", "E6BC62", 0.05, ("7A5428", "4A331C", "94692F")), "b_goldD": ("A87A2A", "5E4216", "DCAE56", 0.05, ("5E4022", "33241A", "6E5028"))}
PLAIN = {"iron": "2A1C14", "ironD": "0D0705", "bar": "1C130D", "thread": "A0804E", "stitch": "220E0E", "lensL": "F2C670", "lensR": "EA6E14", "fireD": "F07A22", "socket": "140904",
         "m_rivet": "7E6F5B", "m_fire": "FF9A34", "m_blaze": "FFD884", "b_in": "2E211A", "b_rivet": "736652"}
FIRE = ("fireD", "m_fire")
GLOW = ["lensL", "lensR", "m_blaze", *FIRE]
EMIT = {**{key: 1.5 for key in GLOW}, "m_blaze": 2.0}  # кадр снят с экспозицией −0,58: 1,5 — цвет как в карте
VOID = ("ironD", "socket", "hoodD", "c_deep", "b_in")  # глубина: ровная тёплая тьма, без кромок
BARS = ("m_brow", "bar")  # из этих красок бывают прутья решётки
SPIKES = ("b_spike", "b_spikeL")
# поправки росписи: edge — цвет стёртой кромки, line — её ширина (стады), wear — сколько стёрто, shine — блик верха (cap — только на верхней
# трети), fall — перепад светлый верх → тёмный низ внутри детали, lift — свет на гранях, глядящих вверх, vary — размах пятен, brush — след
# кисти, luck — разнобой соседних деталей, side и under — во сколько раз темнее грани, глядящие вбок и вниз, sink — радиус глубокой тени
# (стады), glow — отсвет очков и топки, spec — отблеск света. Железо: chip — сколы у кромок, peel — крупные отслоения (thick — насколько краска цела, 0.5–0.65), foot — ржавчина
# понизу, joint — как далеко от стыка ржавчина (стады), grime — грязь вдоль канта и стыков, scratch — царапины. Ткань: bald — потёртости, grain — зерно, fold — складки меша,
# crease — рисованные волны (pleat — их частота на стад), wrinkle — заломы кожи, flow — мазки вдоль кольца (шарф), valley — глубокие
# складки: (столбец, строка) – (столбец, строка), ширина, глубина; dim — мягкая тень: точка листа, радиусы «полная» и «нет», сила, сжатие осей
HAND = {"m_iron": {"edge": "DCC49A", "wear": 0.85, "shine": 0.4, "sink": 0.95, "chip": 0.7, "grime": 0.4}, "m_ironD": {"edge": "9A8060", "wear": 0.5, "sink": 0.95, "chip": 0.0},
        "m_brow": {"edge": "B49C7A", "wear": 0.75, "shine": 0.2, "glow": 0.6, "chip": 0.5, "under": 0.3}, "m_browL": {"edge": "C8B898", "wear": 0.5, "shine": 0.1, "chip": 0.0},
        "m_cheek": {"edge": "B49C7A", "wear": 0.9, "shine": 0.25, "sink": 0.8, "chip": 0.5, "glow": 0.5, "scratch": 0.6}, "m_lid": {"edge": "C8B898", "wear": 0.9, "shine": 0.4, "glow": 0.0, "scratch": 0.6},
        "m_door": {"edge": "5E4430", "wear": 0.35, "shine": 0.0, "chip": 0.0, "glow": 0.5, "spec": 0.02},
        "m_chin": {"edge": "D8C296", "wear": 0.9, "shine": 0.4, "fall": 0.6, "vary": 1.3, "chip": 0.7, "foot": 0.4, "grime": 0.6}, "m_copper": {"edge": "FFC46C", "wear": 1.0, "shine": 0.28, "fall": 1.0, "side": 0.55, "under": 0.32, "chip": 0.8, "brush": 0.1, "grime": 0.7, "line": 0.05},
        "m_copperL": {"edge": "FFD68A", "wear": 1.0, "shine": 0.25, "lift": 0.4, "side": 0.6, "under": 0.3, "chip": 0.0, "brush": 0.1, "line": 0.05}, "m_copperD": {"edge": "F2B45E", "wear": 1.0, "shine": 0.2, "fall": 1.0, "chip": 0.7, "brush": 0.1, "line": 0.05, "grime": 0.6},
        "m_brass": {"edge": "F8D488", "wear": 1.0, "shine": 0.9, "cap": True, "glow": 0.25, "chip": 0.0, "line": 0.045, "fall": 0.7}, "m_brassL": {"edge": "FFE2A2", "wear": 1.0, "shine": 0.9, "cap": True, "fall": 0.9, "glow": 0.2, "chip": 0.0},
        "m_brassD": {"edge": "F8D488", "wear": 1.0, "shine": 0.9, "cap": True, "chip": 0.0, "line": 0.045, "fall": 0.9}, "m_rivet": {"edge": "D8CCB6", "wear": 0.7, "shine": 0.5, "rust": 0.0, "chip": 0.0, "fall": 0.5, "glow": 0.2},
        "b_steel": {"edge": "E0C69A", "wear": 0.7, "shine": 0.4, "fall": 0.75, "lift": 0.3, "luck": 0.0, "vary": 1.1, "chip": 0.8, "peel": 1.0, "foot": 0.9, "joint": 0.45, "grime": 1.6, "thick": 0.565}, "b_steelD": {"edge": "8A7E70", "wear": 0.4, "shine": 0.0, "chip": 0.0},
        "b_lame": {"edge": "D2B48A", "wear": 0.9, "shine": 0.35, "fall": 0.8, "luck": 0.1, "chip": 0.9, "peel": 1.0, "grime": 1.2, "lift": 0.25, "thick": 0.57}, "b_rim": {"edge": "F6EFE2", "line": 0.07, "wear": 1.0, "shine": 0.4, "lift": 0.3, "fall": 0.5, "under": 0.28, "side": 0.7, "chip": 0.6},
        "b_lameR": {"edge": "E6DCCB", "line": 0.06, "wear": 1.0, "shine": 0.3, "lift": 0.3, "under": 0.3, "chip": 0.4}, "b_spike": {"edge": "E6DED0", "wear": 0.9, "shine": 0.4, "fall": 0.2, "chip": 0.0, "brush": 0.5, "lift": 0.15},
        "b_stud": {"edge": "D8CCBA", "wear": 0.7, "shine": 0.4, "chip": 0.0, "fall": 0.5}, "b_buckle": {"edge": "CDC1AF", "wear": 0.8, "shine": 0.1, "under": 0.35, "chip": 0.3},
        "b_box": {"edge": "BE9068", "wear": 0.8, "shine": 0.3, "chip": 0.8, "peel": 0.7, "grime": 0.5, "thick": 0.58},
        "b_gold": {"edge": "FFE6A0", "wear": 0.7, "shine": 0.7, "chip": 0.0}, "b_goldD": {"edge": "C8A458", "wear": 0.5, "shine": 0.3, "chip": 0.0}, "bar": {"wear": 0.3, "shine": 0.0, "chip": 0.0},
        "iron": {"edge": "5A4230", "wear": 0.4, "chip": 0.0}, "thread": {"edge": "E4C88C", "shine": 0.2, "rust": 0.0, "chip": 0.0}, "stitch": {"edge": "4A2020", "wear": 0.3, "shine": 0.0, "rust": 0.0, "chip": 0.0},
        **{key: {"edge": "D99482", "sink": 0.1, "under": 1.0, "fall": 0.1, "lift": 0.1, "fold": 0.15, "vary": 0.4, "crease": 0.16, "pleat": (3.2, 3.2, 0.7), "wear": 0.4, "bald": 0.12} for key in ("c_neck", "c_neckD")},  # горло в глубине шарфа: своя тень уже темна
        "hood": {"edge": "CE8478", "fall": 0.3, "lift": 0.3, "fold": 0.2, "vary": 0.45, "sink": 0.75, "wear": 0.35, "grain": 0.12, "dim": (((0, 1512, 690), 30, 105, 0.6, (0.3, 1, 1)),),
                 "valley": (((1488, 548), (1450, 664), 17, 0.6), ((1506, 566), (1474, 662), 13, 0.55), ((1468, 542), (1512, 560), 12, 0.5))},
        "trim": {"edge": "DDB488", "wear": 0.8, "fall": 0.5, "under": 0.16, "luck": 0.07, "wrinkle": 0.35, "sink": 0.6}, "cord": {"edge": "ECCB86", "fall": 0.2, "luck": 0.05, "wear": 0.6},
        "scarf": {"edge": "D6B486", "fall": 0.28, "lift": 0.3, "fold": 0.26, "vary": 0.4, "flow": 1.0, "sink": 0.6, "wear": 0.38, "under": 0.62, "crease": 0.12, "grain": 0.1, "dim": (((0, 1400, 738), 8, 36, 0.4, (0.74, 0.5, 1.5)),)},
        "scarfD": {"edge": "9A744A", "fall": 0.4, "fold": 0.3, "vary": 0.4, "flow": 0.6, "wear": 0.3, "under": 0.6, "crease": 0.12, "grain": 0.1, "dim": (((0, 1400, 738), 8, 38, 0.35, (0.74, 0.5, 1.5)),)},
        "c_rag": {"edge": "CDA270", "fall": 0.25, "wear": 0.5, "vary": 0.4, "crease": 0.26, "pleat": (5, 5, 1.2), "grain": 0.1}, "patch": {"edge": "B08A6A", "fall": 0.35, "wear": 0.5, "vary": 0.4, "grain": 0.16},
        "leather": {"edge": "B87E54", "wear": 0.5, "wrinkle": 0.4}, "b_strap": {"edge": "C48C5C", "wear": 0.6, "fall": 0.25, "vary": 0.5, "wrinkle": 0.5, "under": 0.3},
        "c_fray": {"edge": "BE9462", "fall": 0.2, "lift": 0.3, "fold": 0.2, "vary": 0.2, "flow": 0.6, "sink": 0.8, "wear": 0.5, "crease": 0.05, "grain": 0.1},
        "b_vest": {"edge": "8E4238", "fall": 0.3, "sink": 0.9, "wear": 0.3, "vary": 0.4, "crease": 0.1, "pleat": (1.8, 1.8, 0.3), "grain": 0.1},
        "b_belly": {"bald": 0.06, "edge": "B08A5C", "fall": 0.0, "luck": 0.0, "wear": 0.3, "vary": 0.25, "crease": 0.16, "pleat": (1.6, 1.6, 0.7), "grain": 0.1}, "b_sleeve": {"edge": "BE9E70", "fall": 0.35, "wear": 0.4, "vary": 0.6, "crease": 0.24, "pleat": (1.4, 1.4, 2.6), "grain": 0.1}}


STEEL = ("4E4840", "9C9286", "F2ECE0")  # стёртая кромка железа: тень, свет, блик


def iron_trim(q, col, wide=0.15, chips=0.8, rust=("8E4420", "38190C"), dark="1C110B"):
    """Общая отделка железной пластины, одна на всём теле: по краю холодная стёртая сталь одной ширины, рваная, под ней тёмная линия, у края
    рыжие сколы с чётким контуром. Внутренние пологие рёбра не обводятся. wide — ширина кромки (стады), chips — сила сколов."""
    raw, sun = q.edge(wide, 8)
    near = q.add(raw, q.mid(q.noise(4.6, move=41, detail=2.0), 0.07))
    free = q.smooth(q.ao(0.07), 0.55, 0.85)
    if chips:
        broad, _ = q.edge(wide * 4, 8)
        zone = q.times(q.smooth(q.add(broad, q.mid(q.noise(2.2, move=43, detail=1.0), 0.12)), 0.08, 0.095), free)
        spot, line = q.flakes(7.0, 2.4, 0.55, move=47)
        col = q.mix(q.times(q.times(line, zone), chips), col, rust[1])
        col = q.mix(q.times(q.times(spot, zone), chips), col, q.mix(q.smooth(q.noise(6.0, move=49), 0.38, 0.6), rust[1], rust[0]))
    col = q.mix(q.times(q.times(q.smooth(near, 0.06, 0.075), free), 0.85), col, dark)
    steel = q.mix(q.smooth(sun, 0.1, 0.65), STEEL[0], STEEL[1])
    steel = q.mix(q.times(q.smooth(q.add(near, q.times(sun, 0.05)), 0.2, 0.26), q.smooth(sun, 0.35, 0.8)), steel, STEEL[2])
    return q.mix(q.times(q.smooth(near, 0.1, 0.115), q.smooth(q.ao(0.05), 0.5, 0.75)), col, steel)


OWN = {}  # своя роспись: ключ → функция (материал, ключ)


def add(cloth=None, metal=None, plain=None, hand=None, own=None, glow=()):
    """Краски частей (рюкзак, руки, ноги): таблицы — как здесь; own — своя роспись; glow — {светящийся ключ: сила в кадре}."""
    for table, more in ((CLOTH, cloth), (METAL, metal), (PLAIN, plain), (HAND, hand), (OWN, own)):
        same = set(table) & set(more or ())
        assert not same, f"краска уже есть: {same}"
        table.update(more or {})
    for key, power in dict(glow).items():
        GLOW.append(key)
        EMIT[key] = power


def manner(key):
    """Поправки росписи; у краски без своей строки — по родне (пусто — общие)."""
    kin = {"b_steelB": "b_steel", "b_spikeL": "b_spike", "b_rivet": "m_rivet", "b_patch": "patch", "b_sleeveD": "b_sleeve", "b_leather": "leather"}
    return HAND.get(key) or HAND.get(kin.get(key), {})


def colors(a):
    for key in (*CLOTH, *METAL, *PLAIN):
        code = (CLOTH.get(key) or METAL.get(key) or (PLAIN.get(key),))[0]
        a.paint(key, code, rings=None if key in GLOW or key in VOID else {**RING, "no_ring": True})  # rings — «краска с рисунком»: место на карте
    a.finish = {"skip": tuple(a.colors)}  # тени и кромки рисует after(): общую подкраску и вторую окклюзию при запекании не класть


def mul(code, k):
    return "%02X%02X%02X" % tuple(min(255, round(int(code[i:i + 2], 16) * k)) for i in (0, 2, 4))


def marks(obj, keys):
    """Метки росписи в вершинах, считаются один раз по позе покоя: hand = (высота внутри детали 0–1, складка −1 … 1, случай детали),
    flow = (радиус от оси кольца, вдоль оси, радиус 0–1), spot = (поперёк топки −1 … 1, высота в топке 0–1, прут решётки 1 или остриё
    шипа 0–1). Возвращает место жара перед решёткой или None."""
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    e = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    mat = np.zeros(n, int)
    for f in me.polygons:
        mat[list(f.vertices)] = f.material_index
    # куски одной пластины с общими углами (полоса носа, стойка челюсти) — одна деталь
    _, same = np.unique(np.column_stack((np.round(co / KP * 4), mat)), axis=0, return_inverse=True)
    order = np.argsort(same.ravel(), kind="stable")
    q = same.ravel()[order]
    twin = np.column_stack((order[:-1], order[1:]))[q[:-1] == q[1:]]
    link = np.concatenate((e, twin))
    isl = np.arange(n)
    while True:  # детали: номер связного куска — наименьший номер вершины
        old = isl.copy()
        np.minimum.at(isl, link[:, 0], old[link[:, 1]])
        np.minimum.at(isl, link[:, 1], old[link[:, 0]])
        isl = isl[isl]
        if (old == isl).all():
            break
    nor = np.zeros((n, 3))
    for f in me.polygons:
        nor[list(f.vertices)] += np.array(f.normal[:]) * f.area
    nor /= np.maximum(np.linalg.norm(nor, axis=1), 1e-9)[:, None]
    deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]

    def relax(x, times):
        for _ in range(times):
            s = np.zeros_like(x)
            np.add.at(s, e[:, 0], x[e[:, 1]])
            np.add.at(s, e[:, 1], x[e[:, 0]])
            x = 0.4 * x + 0.6 * s / deg
        return x
    ridge = ((co - relax(co, 7)) * nor).sum(1)[:, None]
    ridge = (ridge - relax(ridge, 9))[:, 0]  # без общей выпуклости: остаются гребни и впадины складок
    hand, flow = np.zeros((n, 3)), np.zeros((n, 3))
    hand[:, 0] = 0.5
    for i in np.unique(isl):
        m = isl == i
        p = co[m]
        lo, hi = p.min(0), p.max(0)
        if hi[2] - lo[2] > 1e-4:
            hand[m, 0] = (p[:, 2] - lo[2]) / (hi[2] - lo[2])
        c = p.mean(0)
        q = math.sin(c @ np.array((12.9898, 78.233, 37.719))) * 43758.5453
        hand[m, 2] = q - math.floor(q)
        flow[m] = np.column_stack((p[:, 0], p[:, 1], np.full(len(p), 0.5)))  # малые детали: мазки сверху вниз
        if m.sum() < 60:
            continue
        hand[m, 1] = np.clip(ridge[m] / max(np.percentile(np.abs(ridge[m]), 85), 1e-4), -1, 1)
        w, axes = np.linalg.eigh(np.cov((p - c).T))
        t = (p - c) @ axes[:, 0]
        r = np.linalg.norm(p - c - t[:, None] * axes[:, 0], axis=1)
        flow[m] = np.stack((r, t, np.clip((r - r.min()) / max(np.ptp(r), 1e-4), 0, 1)), 1)
    size = np.bincount(isl, minlength=n)[isl]
    soft = np.isin(mat, [i for i, key in enumerate(keys) if key in CLOTH])
    for i in np.unique(isl[(size < 60) & soft]):  # лохмотья края продолжают роспись своей ткани
        m = np.nonzero(isl == i)[0]
        big = np.nonzero((size >= 60) & np.isin(mat, mat[m]))[0]
        if len(big) and np.ptp(co[m], axis=0).max() < 32 * KP:
            d = np.linalg.norm(co[m][:, None] - co[big][None], axis=2)
            if d.min() < 9 * KP:
                k = big[d.argmin(1)]
                hand[m], flow[m] = hand[k], flow[k]
        elif len(big):  # свисающий конец шарфа темнее самого шарфа
            hand[m, 0] *= 0.35
    spot, mouth = np.zeros((n, 3)), None
    fire = np.isin(mat, [i for i, key in enumerate(keys) if key in FIRE])
    if fire.any():
        lo, hi = co[fire].min(0), co[fire].max(0)
        spot[:, 0] = (co[:, 0] - (lo[0] + hi[0]) / 2) / (hi[0] - lo[0]) * 2
        spot[:, 1] = (co[:, 2] - lo[2]) / (hi[2] - lo[2])
        for i in np.unique(isl[np.isin(mat, [i for i, key in enumerate(keys) if key in BARS])]):  # узкая стойка перед жаром — прут
            m = isl == i
            span, c = np.ptp(co[m], axis=0) / KP, co[m].mean(0)
            spot[m, 2] = span[0] < 9 and span[2] > 9 and (lo[0] <= c[0] <= hi[0]) and (lo[2] < c[2] < hi[2]) and abs(c[1] - lo[1]) < 12 * KP
        mouth = Vector(((lo[0] + hi[0]) / 2, lo[1] - 18 * KP, (lo[2] + hi[2]) / 2 - 3 * KP))
    for i in np.unique(isl[np.isin(mat, [i for i, key in enumerate(keys) if key in SPIKES])]):
        m = isl == i
        p = co[m] - co[m].mean(0)
        t = p @ p[np.linalg.norm(p, axis=1).argmax()]
        spot[m, 2] = (t - t.min()) / max(np.ptp(t), 1e-6)
    for name, x in (("hand", hand), ("flow", flow), ("spot", spot)):
        if name in me.attributes:
            me.attributes.remove(me.attributes[name])
        me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", x.ravel())
    return mouth


class Brush:
    """Короткая запись узлов одного материала; всё — от места, нормали, окклюзии и меток marks: годится и в кадр, и в запекание."""

    mouth = None  # место жара перед решёткой: ставит after

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.at = self.node("TexCoord").outputs["Object"]
        self.n = self.node("NewGeometry").outputs["True Normal"]
        self.high, self.fold, self.luck = self.split(self.attr("hand"))
        # у каждой детали свой узор: сдвиг места на случай детали
        self.own = self.vec("ADD", self.at, self.vec("SCALE", (13.7, 7.3, 9.1), scale=self.luck))

    def node(self, kind, **values):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for name, q in values.items():
            setattr(n, name, q)
        return n

    def put(self, sock, q):
        if isinstance(q, str):
            q = (*S.lin(q), 1)
        if isinstance(q, (int, float, tuple, Vector)):
            sock.default_value = q
        else:
            self.nt.links.new(q, sock)

    def math(self, op, *args):
        n = self.node("Math", operation=op)
        for i, q in enumerate(args):
            self.put(n.inputs[i], q)
        return n.outputs[0]

    def add(self, *args):
        out = args[0]
        for q in args[1:]:
            out = self.math("ADD", out, q)
        return out

    def times(self, a, b):
        return self.math("MULTIPLY", a, b)

    def mid(self, x, k):
        """(x − 0,5) · k"""
        return self.times(self.math("SUBTRACT", x, 0.5), k)

    def vec(self, op, a, b=None, scale=None):
        n = self.node("VectorMath", operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def attr(self, name):
        return self.node("Attribute", attribute_name=name).outputs["Vector"]

    def split(self, v):
        n = self.node("SeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def smooth(self, x, lo, hi):
        n = self.node("MapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], x)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    def mix(self, fac, a, b, kind="MIX"):
        n = self.node("MixRGB", blend_type=kind)
        for slot, q in (("Fac", fac), ("Color1", a), ("Color2", b)):
            self.put(n.inputs[slot], q)
        return n.outputs["Color"]

    def noise(self, scale, move=0.37, detail=2.0, src=None, warp=0.0):
        mp = self.node("Mapping")
        self.put(mp.inputs["Vector"], src or self.own)
        mp.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        mp.inputs["Location"].default_value = (move, move * 1.3, move * 0.7)
        n = self.node("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = 1.0, detail, warp
        self.put(n.inputs["Vector"], mp.outputs["Vector"])
        return n.outputs["Fac"]

    def ramp(self, x, *stops, way="EASE"):
        n = self.node("ValToRGB")
        self.put(n.inputs["Fac"], x)
        n.color_ramp.interpolation = way
        el = n.color_ramp.elements
        for i, k in ((0, 0), (1, -1)):
            el[i].position, el[i].color = stops[k][0], (*S.lin(stops[k][1]), 1)
        for q, code in stops[1:-1]:
            el.new(q).color = (*S.lin(code), 1)
        return n.outputs["Color"]

    def ao(self, reach, samples=8):
        n = self.node("AmbientOcclusion", only_local=True, samples=samples)
        n.inputs["Distance"].default_value = reach
        return n.outputs["AO"]

    def facing(self, *d):
        return self.vec("DOT_PRODUCT", self.n, tuple(Vector(d).normalized()))

    def edge(self, width, samples=6):
        """Близость ребра (0 вдали, около 0,3 на прямом угле) и свет на нём: ребро вверх и влево — 1, вбок и вниз — 0."""
        b = self.node("Bevel", samples=samples)
        b.inputs["Radius"].default_value = width
        n = self.node("VectorMath", operation="DOT_PRODUCT")
        self.put(n.inputs[0], b.outputs["Normal"])
        self.put(n.inputs[1], self.n)
        lit = self.vec("DOT_PRODUCT", b.outputs["Normal"], tuple(Vector((-0.3, -0.42, 0.86)).normalized()))
        return self.math("SUBTRACT", 1.0, n.outputs["Value"]), self.add(0.05, self.times(self.smooth(lit, -0.1, 0.72), 0.95))

    def flakes(self, cells, size, limit, move=5):
        """Сколы краски: гранёные пятна из клеток. Возвращает пятно и тёмную черту под ним."""
        out = []
        for shift in (0.0, 0.012):
            v = self.node("TexVoronoi")
            v.inputs["Scale"].default_value = cells
            self.put(v.inputs["Vector"], self.vec("ADD", self.own, (-shift * 0.5, 0.0, shift)))
            out.append(self.math("GREATER_THAN", self.noise(size, move=move, detail=0.0, src=v.outputs["Position"]), limit))
        return out[0], self.math("MAXIMUM", self.math("SUBTRACT", out[1], out[0]), 0.0)

    def valley(self, p, o, width):
        """Складка ткани на виде сбоку, на обоих боках сразу: от линии p – o тень мягко гаснет к загривку, перед линией — светлый гребень."""
        p, o = V(0, *p), V(0, *o)
        run = (o - p).normalized()
        back = Vector((0, abs(run.z), -run.y if run.z > 0 else run.y))
        d = self.vec("SUBTRACT", self.at, tuple(p))
        k = self.vec("DOT_PRODUCT", d, tuple(run / (o - p).length))
        s = self.add(self.vec("DOT_PRODUCT", d, tuple(back / (width * KP))), self.mid(self.noise(2.6, move=2, detail=1.0, src=self.at), 1.3))
        dark = self.times(self.smooth(s, -0.16, 0.08), self.smooth(s, 1.1, 0.05))
        ridge = self.times(self.smooth(s, -0.9, -0.16), self.smooth(s, 0.08, -0.16))
        ends = self.times(self.smooth(k, -0.08, 0.25), self.smooth(k, 1.06, 0.7))
        return self.times(ends, self.math("SUBTRACT", dark, self.times(ridge, 0.4)))

    def strokes(self, long, wide):
        """Мазки кисти по плоскости грани, наискось."""
        u, v, _ = S._face_coords(self.nt)
        c = self.node("CombineXYZ")
        self.put(c.inputs["X"], self.add(u, self.times(self.luck, 5.0)))
        self.put(c.inputs["Y"], v)
        r = self.node("VectorRotate", rotation_type="Z_AXIS")
        self.put(r.inputs["Vector"], c.outputs["Vector"])
        self.put(r.inputs["Angle"], self.add(0.5, self.times(self.luck, 0.9)))
        return self.noise((1 / wide, 1 / long, 1), detail=1.0, src=r.outputs["Vector"], warp=0.3)

    def scratches(self):
        """Царапины на железе: тонкие почти прямые линии по плоскости грани в две стороны, короткие и редкие. Свет и тень рядом.
        Разные стороны — на разных участках: крестиков из царапин нет."""
        u, v, _ = S._face_coords(self.nt)
        c = self.node("CombineXYZ")
        self.put(c.inputs["X"], self.add(u, self.times(self.luck, 5.0)))
        self.put(c.inputs["Y"], v)
        light = dark = 0.0
        place = self.noise((2.6, 2.6, 1), move=15, detail=0.0, src=c.outputs["Vector"])
        for turn, move, here in ((0.62, 3.0, self.smooth(place, 0.5, 0.54)), (-0.95, 8.0, self.smooth(place, 0.46, 0.42))):
            r = self.node("VectorRotate", rotation_type="Z_AXIS")
            self.put(r.inputs["Vector"], c.outputs["Vector"])
            self.put(r.inputs["Angle"], self.add(turn, self.mid(self.luck, 0.7)))
            n = self.math("SUBTRACT", self.noise((3.4, 0.3, 1), move=move, detail=1.0, src=r.outputs["Vector"]), 0.5)
            some = self.times(here, self.smooth(self.noise((4.0, 2.2, 1), move=move + 5, detail=0.0, src=r.outputs["Vector"]), 0.45, 0.5))
            light = self.math("MAXIMUM", light, self.times(some, self.times(self.smooth(n, -0.003, 0.002), self.smooth(n, 0.02, 0.013))))
            dark = self.math("MAXIMUM", dark, self.times(some, self.times(self.smooth(n, -0.022, -0.012), self.smooth(n, 0.0, -0.004))))
        return light, dark

    def glow(self, col, power=1.0):
        """Отсвет очков и топки рта на соседнем железе: по расстоянию и повороту грани к источнику."""
        (x, c, r), _, ri = EYE
        lamps = [(V(-x, c - 9, r), 1.0, ri + 1, ri + 17, "FFD27A", 0.5), (V(x, c - 9, r), 1.0, ri + 1, ri + 17, "FF8A24", 0.55)]
        if self.mouth:
            lamps.append((self.mouth, 0.45, 10, 32, "FF8E36", 0.16))
        for p, wide, near, far, code, k in lamps:
            d = self.vec("SUBTRACT", tuple(p), self.at)
            to = self.math("MAXIMUM", self.vec("DOT_PRODUCT", self.vec("NORMALIZE", d), self.n), 0.0)
            f = self.smooth(self.vec("LENGTH", self.vec("MULTIPLY", d, (wide, 1.0, 1.0))), far * KP, near * KP)
            hot = self.vec("ADD", self.vec("SCALE", self.mix(1.0, col, code, "MULTIPLY"), scale=2.8), tuple(c * 0.05 for c in S.lin(code)))
            col = self.mix(self.times(self.times(f, to), 1.5 * k * power), col, hot)
        return col

    def burn(self, col):
        """Горит само: своего цвета под чужим светом нет."""
        self.put(self.bsdf.inputs["Base Color"], "000000")
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value, self.bsdf.inputs["Specular IOR Level"].default_value = 1.0, 0.0

    def done(self, col, height=None, bump=0.25, rough=0.9, spec=0.05):
        self.put(self.bsdf.inputs["Base Color"], col)
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value = rough
        self.put(self.bsdf.inputs["Specular IOR Level"], spec)
        if height is not None:
            b = self.node("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.02
            self.put(b.inputs["Height"], height)
            self.put(self.bsdf.inputs["Normal"], b.outputs["Normal"])


def hand_metal(mat, code, dark, light, amount, rusts, o):
    """Старое железо, медь, латунь: спокойный тёмный тон, светлее кверху → блик → сколы у кромок → ржавчина и копоть в стыках → тень
    боков и низа → стёртая кромка."""
    q = Brush(mat)
    edge, wear, shine = o.get("edge", light), o.get("wear", 0.7), o.get("shine", 0.3)
    up = q.facing(0, -0.3, 1)
    wide, near = q.ao(o.get("joint", 0.3)), q.ao(0.07)
    special = q.split(q.attr("spot"))[2]
    tone = q.add(0.5, q.mid(q.noise(1.7, detail=2.0, warp=0.5), o.get("vary", 1.0)), q.mid(q.high, o.get("fall", 0.42)), q.times(up, o.get("lift", 0.17)),
                 q.mid(q.luck, o.get("luck", 0.14)), q.mid(q.strokes(0.3, 0.06), o.get("brush", 0.18)))
    if o.get("tip"):
        tone = q.add(tone, q.mid(special, 0.55))
    col = q.ramp(tone, (0.08, dark), (0.36, mul(code, 0.84)), (0.5, code), (0.62, code), (0.98, light))
    col = q.mix(q.times(q.smooth(q.noise(2.2, move=17, detail=3.0, warp=0.4), 0.52, 0.7), min(1.0, amount)), col, rusts[2])
    # блик: грани, глядящие вверх-влево, светлее к верху детали
    gloss = q.times(q.smooth(q.facing(-0.35, -0.62, 0.7), 0.72, 0.99), q.add(0.35, q.times(q.high, 0.65)))
    if o.get("cap"):
        gloss = q.times(q.smooth(q.facing(-0.3, -0.75, 0.6), 0.45, 0.95), q.smooth(q.high, 0.58, 0.95))
    col = q.mix(q.times(gloss, shine * 0.75), col, edge)
    (raw, sun), (broad, _) = q.edge(o.get("line", 0.036)), q.edge(0.08, 4)
    free = q.smooth(near, 0.78, 0.95)
    dent = 0.0
    if o.get("chip", 0.5):  # сколы: редкие, крупные, только полосой у кромок
        chip, under = q.flakes(9, 3.0, 0.52)
        strip = q.times(q.smooth(q.add(broad, q.mid(q.noise(8, move=8, detail=1.0), 0.05)), 0.012, 0.024), free)
        dent = q.times(chip, strip)
        col = q.mix(q.times(q.times(under, strip), 0.45), col, dark)
        col = q.mix(q.times(dent, 0.8 * o.get("chip", 0.5)), col, light)
    if o.get("foot"):
        col = q.mix(q.times(q.smooth(q.add(q.high, q.mid(q.noise(2.6, move=13, detail=2.0), 0.5)), 0.6, 0.12), o["foot"]), col, q.mix(0.45, rusts[0], rusts[1]))
    if o.get("peel"):  # два-три больших отслоения, ближе к канту и шипам
        chip, under = q.flakes(5.5, 2.4, q.add(o.get("thick", 0.65), q.times(q.smooth(wide, 0.95, 0.6), -0.1)))
        col = q.mix(q.times(chip, 0.6 * o["peel"]), col, rusts[0])
        col = q.mix(q.times(under, 0.9 * o["peel"]), col, dark)
    cut = o.get("scratch", 0.55 if wear >= 0.75 else 0.0)
    if cut:
        lit_, dark_ = q.scratches()
        col = q.mix(q.times(dark_, 0.75 * cut), col, mul(dark, 0.8))
        col = q.mix(q.times(lit_, cut), col, q.mix(0.5, light, edge))
        dent = q.add(dent, q.times(dark_, 0.6))
    # ржавчина: у стыков, вокруг заклёпок, снизу
    rust = q.add(q.times(q.math("SUBTRACT", 1.0, wide), 1.0), q.times(q.noise(4.0, move=11, detail=2.0), 0.7), q.times(q.high, -0.16))
    col = q.mix(q.times(q.smooth(rust, 0.42, 0.76), min(1.0, 1.4 * amount)), col, q.mix(q.smooth(q.noise(6, move=3), 0.4, 0.62), rusts[1], rusts[0]))
    if o.get("grime"):
        col = q.mix(q.times(q.smooth(q.add(wide, q.mid(q.noise(3.4, move=27, detail=2.0), 0.3)), 0.9, 0.5), o["grime"]), col, mul(rusts[1], 0.75))
    # тень: низ и бока граней, углы, черта в стыке
    k = o.get("under", 0.4)
    k = q.add(k, q.times(q.smooth(up, -0.75, 0.15), 1 - k))
    if o.get("side"):
        k = q.times(k, q.add(o["side"], q.times(q.smooth(q.facing(0, -1, 0.45), -0.05, 0.6), 1 - o["side"])))
    col = q.mix(1.0, col, q.mix(k, "4A2C1E", "FFFFFF"), "MULTIPLY")
    col = q.mix(q.math("SUBTRACT", 1.0, q.math("POWER", wide, 1.7)), col, q.mix(1.0, col, "5A2E22", "MULTIPLY"))
    if o.get("sink"):
        col = q.mix(q.smooth(q.ao(o["sink"]), 0.62, 0.12), col, q.mix(1.0, col, "4A2418", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(near, 0.72, 0.38), 0.85), col, "120804")
    # кромка: широкая мягкая и поверх — узкая яркая; только сверху и слева, местами стёрта до тёмного
    worn = q.add(0.45, q.times(q.smooth(q.noise(4.5, move=21, detail=2.0), 0.4, 0.55), 0.55))
    lit = q.times(q.times(free, sun), worn)
    if o.get("tip"):  # у шипа светлая кромка только к острию
        lit = q.times(lit, q.add(0.12, q.times(q.smooth(special, 0.4, 0.85), 0.88)))
    col = q.mix(q.times(q.times(q.smooth(broad, 0.008, 0.12), lit), 0.55 * wear), col, light)
    col = q.mix(q.times(q.times(q.smooth(raw, 0.022, 0.055), lit), min(1.0, wear)), col, edge)
    spec = o.get("spec", 0.12)
    if o.get("bar"):  # прутья решётки против жара почти чёрные
        col, spec = q.mix(q.times(special, 0.94), col, "0E0704"), q.times(q.math("SUBTRACT", 1.0, special), spec)
    q.done(q.glow(col, o.get("glow", 0.8)), q.times(dent, -0.5), rough=0.66, spec=spec)


def hand_cloth(mat, code, dark, light, brush, dirt, o):
    """Ткань и кожа: свет только на верхних гранях, глубокие тёмные складки, мазки вдоль ткани, мягкая стёртая кромка; сколов нет."""
    q = Brush(mat)
    edge, wear = o.get("edge", light), o.get("wear", 0.5)
    up = q.facing(0, -0.25, 1)
    wide, near = q.ao(o.get("sink", 0.5)), q.ao(0.08)
    big = q.noise(1.9, detail=2.0, warp=0.7)
    if o.get("flow"):  # шарф: мазки бегут вокруг шеи, у горла темнее
        r, t, inner = q.split(q.attr("flow"))
        c = q.node("CombineXYZ")
        q.put(c.inputs["X"], r)
        q.put(c.inputs["Y"], t)
        run = q.noise((9, 9, 1), detail=2.0, src=q.vec("ADD", c.outputs["Vector"], q.vec("SCALE", q.at, scale=0.05)))
        big = q.add(big, q.mid(inner, 0.22 * o["flow"]))
    else:
        run = q.noise((6.0, 6.0, 0.9), move=3.7, detail=2.0, warp=0.3)
    tone = q.add(0.5, q.mid(big, 1.25 * o.get("vary", 0.7)), q.times(q.fold, o.get("fold", 0.0)), q.mid(q.high, o.get("fall", 0.35)),
                 q.times(q.add(q.smooth(up, 0.2, 0.95), -0.3), o.get("lift", 0.15)), q.mid(q.luck, o.get("luck", 0.12)), q.mid(run, brush))
    if o.get("crease"):  # мягкие волны ткани
        n = q.noise((4.6, 4.6, 1), move=2.3, detail=1.0, src=c.outputs["Vector"]) if o.get("flow") else q.noise(o["pleat"], move=2.3, detail=0.0, warp=0.3)
        tone = q.add(tone, q.times(q.mid(q.smooth(n, 0.36, 0.64), 2.0), o["crease"]))
    if o.get("grain"):
        tone = q.add(tone, q.mid(q.noise(17, move=6, detail=3.0), o["grain"]))
    for p, e, width, k in o.get("valley", ()):
        tone = q.add(tone, q.times(q.valley(p, e, width), -k))
    for p, near_, far_, k, squash in o.get("dim", ()):
        d = q.vec("MULTIPLY", q.vec("SUBTRACT", q.at, tuple(V(*p))), squash)
        tone = q.add(tone, q.times(q.smooth(q.vec("LENGTH", d), far_ * KP, near_ * KP), -k))
    col = q.ramp(tone, (0.06, dark), (0.32, mul(code, 0.74)), (0.47, code), (0.62, code), (0.94, light))
    bald = o.get("bald", 0.3)
    if bald:  # потёртости: пятна вытертой ткани на выступах, с неровным краем
        n = q.add(q.noise(3.1, move=41, detail=3.0, warp=0.5), q.times(q.fold, 0.06), q.mid(q.high, 0.05))
        col = q.mix(q.times(q.smooth(n, 0.58, 0.66), bald), col, q.mix(0.35, light, edge))
    if dirt:
        col = q.mix(q.times(q.smooth(q.noise(2.2, move=21, detail=2.0, warp=0.3), 0.48, 0.75), 2.2 * dirt), col, mul(dark, 1.3))
    line = 0.0
    if o.get("wrinkle"):  # заломы кожи: редкие мягкие линии
        n = q.math("ABSOLUTE", q.math("SUBTRACT", q.noise(3.0, move=31, detail=1.0, warp=0.5), 0.5))
        line = q.times(q.smooth(n, 0.022, 0.0), q.smooth(q.noise(2.4, move=9, detail=0.0), 0.5, 0.62))
        col = q.mix(q.times(line, o["wrinkle"]), col, mul(dark, 0.8))
    raw, sun = q.edge(0.045)
    k = o.get("under", 0.4)
    k = q.add(k, q.times(q.smooth(up, -0.8, 0.1), 1 - k))
    col = q.mix(1.0, col, q.mix(k, "4E2A2A", "FFFFFF"), "MULTIPLY")
    col = q.mix(q.math("SUBTRACT", 1.0, q.math("POWER", wide, 1.5)), col, q.mix(1.0, col, "4C2620", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(near, 0.7, 0.35), 0.8), col, "120706")
    worn = q.add(0.3, q.times(q.smooth(q.noise(4.5, move=13, detail=2.0), 0.4, 0.58), 0.7))
    rub = q.times(q.smooth(raw, 0.012, 0.13), q.smooth(raw, 0.55, 0.32))  # острый край тонкой тряпки не светится проволокой
    col = q.mix(q.times(q.times(rub, q.times(q.times(q.smooth(near, 0.7, 0.92), sun), worn)), wear), col, edge)
    q.done(col, q.add(q.times(run, 0.3), q.times(line, -0.5)), rough=0.97, spec=0.02)


def hand_fire(mat, key):
    """Топка: тёплый ровный свет, жарче внизу у середины; красного нет — иначе решётка похожа на дёсны."""
    q = Brush(mat)
    x, high, _ = q.split(q.attr("spot"))
    x, high = q.times(x, 0.8), q.times(q.add(high, -0.28), 1.2)
    t = q.add(q.math("SQRT", q.add(q.times(x, x), q.times(high, high))), q.mid(q.noise(7, detail=1.0, src=q.at), 0.25))
    q.burn(q.ramp(t, (0.0, "FFB048"), (0.3, "FB922E"), (0.65, "F47E20"), (1.0, "E86C18"), way="B_SPLINE"))


def over(mat):
    """Кисть поверх готовой росписи: сама кисть, её цвет, место в точках листа — отступ, столбец, строка."""
    q = Brush(mat)
    x, c, z = q.split(q.at)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket, q.times(x, 1 / KP), q.add(q.times(c, 1 / KP), 1560), q.add(q.times(z, -1 / KP), 1200)


def lay(q, col):
    for name in ("Base Color", "Emission Color"):
        q.put(q.bsdf.inputs[name], col)


def oval(q, c, r, mid, a, b):
    """Овал на виде сбоку: расстояние до него в точках листа (внутри — минус) и место вдоль него."""
    x, y = q.add(c, -mid[0]), q.add(r, -mid[1])
    u, v = q.times(x, 1 / a), q.times(y, 1 / b)
    return q.times(q.add(q.math("SQRT", q.add(q.times(u, u), q.times(v, v))), -1.0), (a + b) / 2), q.times(q.math("ARCTAN2", y, x), (a + b) / 2)


# рубаха под жилетом: краска и поправки росписи; valley — косые складки от подмышки
SHIRT = (("6E5434", "2A1C10", "A08052", 0.12, 0.03),
         {"edge": "BE9E70", "fall": 0.1, "luck": 0.0, "wear": 0.3, "vary": 0.4, "crease": 0.12, "pleat": (1.4, 1.4, 2.6), "grain": 0.1,
          "valley": (((1494, 708), (1584, 748), 15, 0.62), ((1506, 748), (1596, 774), 13, 0.62), ((1704, 690), (1644, 742), 14, 0.55), ((1702, 752), (1640, 800), 14, 0.5))})
ARMHOLE = ((1592, 707), 90, 95)  # пройма жилета: середина, полуоси
SLING = ((1600, 700), 96, 108, 14)  # ремень рюкзака вокруг плеча: середина, полуоси, ширина


def vest(mat, key):
    """Верх тела: спереди бордовый жилет, от проймы назад — рубаха в косых складках; по пройме подгиб, тёмный шов и стежки, за рукой —
    ремень рюкзака, уходящий под жилет."""
    (code, dark, light, brush, dirt), o = SHIRT
    hand_cloth(mat, code, dark, light, brush, dirt, o)
    shirt = over(mat)[1]
    code, dark, light, _, brush, dirt = CLOTH[key]
    hand_cloth(mat, code, dark, light, brush, dirt, HAND[key])
    q, red, x, c, r = over(mat)
    d, _ = oval(q, c, r, *SLING[:3])
    wide = SLING[3] / 2
    far, back = q.math("ABSOLUTE", d), q.smooth(c, 1597, 1601)
    shirt = q.mix(q.times(q.times(q.smooth(far, wide + 6, wide), back), 0.8), shirt, "140A06")
    band = q.mix(q.smooth(q.add(far, q.mid(q.noise(3.0, move=9, detail=2.0), 3)), wide - 3.4, wide - 2.4), CLOTH["b_strap"][0], HAND["b_strap"]["edge"])
    shirt = q.mix(q.times(q.smooth(far, wide + 0.3, wide - 0.3), back), shirt, band)
    d, along = oval(q, c, r, *ARMHOLE)
    d = q.math("MINIMUM", d, q.math("MAXIMUM", q.add(q.times(c, -1.0), 1600), q.add(q.times(r, -1.0), 655)))
    corner = q.math("MINIMUM", q.add(124, q.times(q.math("ABSOLUTE", x), -1.0)), q.add(q.times(c, -1.0), 1560))
    d = q.math("SMOOTH_MAX", d, corner, 9.0)  # у плеча шов идёт по углу груди
    d = q.add(d, q.mid(q.noise(5.0, move=16, detail=1.0, src=q.at), 2.6))
    shirt = q.mix(q.times(q.smooth(d, -11, -1), 0.7), shirt, CLOTH["b_vest"][1])
    red = q.mix(q.times(q.times(q.smooth(d, 1.0, 2.0), q.smooth(d, 7.0, 6.0)), 0.55), red, HAND[key]["edge"])
    col = q.mix(q.smooth(d, -0.4, 0.4), shirt, red)
    col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", d), 1.7, 0.9), 0.95), col, "120605")
    t = q.times(q.add(along, q.times(d, 0.45)), 1 / 10)
    f = q.math("ABSOLUTE", q.times(q.add(q.math("FRACT", t), -0.5), 10))
    luck = q.math("FRACT", q.times(q.math("SINE", q.times(q.math("FLOOR", t), 12.99)), 437.58))  # стежки разной длины
    reach = q.add(q.math("ABSOLUTE", q.add(d, -0.8)), q.times(luck, 1.8))
    front = q.smooth(c, 1588, 1584)
    col = q.mix(q.times(q.times(q.smooth(f, 2.4, 1.7), q.smooth(reach, 5.8, 5.2)), front), col, "120605")
    lay(q, q.mix(q.times(q.times(q.smooth(f, 1.4, 0.8), q.smooth(reach, 4.8, 4.2)), front), col, PLAIN["thread"]))


def belly(mat, key):
    """Рубаха на животе — то же, что живот на тазу (brute2_legs): складки от места, бордовые лямки на тех же местах, застёжка; середина
    освещена, края в тени. Над перекрестьем ремней — ещё жилет."""
    code, dark, light, _, brush, dirt = CLOTH[key]
    hand_cloth(mat, code, dark, light, brush, dirt, HAND[key])
    q, col, x, c, r = over(mat)
    a, b = (q.noise((2.2, 2.2, 2.6), move=12, detail=0.0, warp=0.3, src=p) for p in (q.at, q.vec("ADD", q.at, (-0.08, 0, 0.08))))
    d = q.math("SUBTRACT", a, b)
    col = q.mix(q.times(q.smooth(d, -0.015, -0.12), 0.6), col, dark)
    col = q.mix(q.times(q.smooth(d, 0.03, 0.14), 0.42), col, light)
    away = q.math("ABSOLUTE", x)
    mid, left = q.smooth(away, 66, 30), q.smooth(x, 2, -2)  # освещённая середина; складки слева и справа — на разной высоте
    col = q.mix(q.times(mid, 0.32), col, light)
    e = q.add(r, q.times(away, -0.3), q.times(left, -7), q.mid(q.noise(2.6, move=33, detail=1.0, src=q.at), 12), -829)
    for up, k in ((0, 0.75), (15, q.times(left, 0.3)), (-16, q.math("SUBTRACT", 0.3, q.times(left, 0.3)))):
        d, k = q.add(e, up), q.times(mid, k)
        col = q.mix(q.times(q.times(q.smooth(d, -13, -2), q.smooth(d, 2, -1.5)), k), col, "B08056")
        col = q.mix(q.times(q.times(q.smooth(d, -1, 2), q.smooth(d, 11, 2)), q.times(k, 0.8)), col, dark)
    col = q.mix(q.times(q.smooth(away, 62, 112), 0.5), col, dark)
    front = q.smooth(q.split(q.n)[1], -0.2, -0.5)
    for x0, wide, code in ((-55, 17, "6A2E2A"), (55, 17, "6A2E2A"), (3, 8, "5A2824")):
        d = q.math("ABSOLUTE", q.add(x, -x0))
        col = q.mix(q.times(front, q.smooth(d, wide / 2 + 2.4, wide / 2 + 0.6)), col, "24110C")
        col = q.mix(q.times(front, q.smooth(d, wide / 2 + 0.3, wide / 2 - 0.3)), col, code)
    for wide, tall, code in ((7.4, 3.2, "24110C"), (6.2, 1.9, "C08C4E")):  # застёжка на средней лямке
        clasp = q.times(q.smooth(q.math("ABSOLUTE", q.add(x, -3)), wide + 0.3, wide - 0.3), q.smooth(q.math("ABSOLUTE", q.add(r, -843)), tall + 0.3, tall - 0.3))
        col = q.mix(q.times(front, clasp), col, code)
    above = q.smooth(q.add(r, q.times(away, -0.3)), 800.6, 800.0)  # середина ремней: строка 803 у ромба, 832 на боку
    lay(q, q.mix(q.times(above, q.smooth(c, 1601, 1597)), col, mul(CLOTH["b_vest"][0], 0.72)))


def frayed(mat, key):
    """Рваный край шарфа и его концы: по краю — светлая растрёпанная нитка, местами оборвана. Концы толстые, край подола острый — порог свой."""
    lo, hi = (0.12, 0.19) if key == "c_rag" else (0.22, 0.34)
    code, dark, light, _, brush, dirt = CLOTH[key]
    hand_cloth(mat, code, dark, light, brush, dirt, HAND[key])
    q, col, *_ = over(mat)
    raw, _ = q.edge(0.04)
    worn = q.add(0.3, q.times(q.smooth(q.noise(3.6, move=5, detail=1.0, src=q.at), 0.4, 0.54), 0.7))
    free = q.smooth(q.ao(0.07), 0.55, 0.85)  # у корня, под валом, нитки нет
    lay(q, q.mix(q.times(q.times(q.times(q.smooth(raw, lo, hi), worn), free), 0.85), col, HAND[key]["edge"]))


OWN.update(b_vest=vest, b_belly=belly, c_rag=frayed, c_fray=frayed)


def lens(obj):
    """Стекло очков: раскалённая середина мягко гаснет к рыжему краю; колец и искры нет. t = 1 — край стекла."""
    ramp = {"lensL": ((0.0, "FFFEF6"), (0.26, "FFFCEA"), (0.46, "FFF0BA"), (0.68, "FAD27A"), (0.87, "E69C3C"), (1.0, "A65A1A")),
            "lensR": ((0.0, "FFFBD2"), (0.2, "FFF09A"), (0.4, "FFC640"), (0.64, "F88A1E"), (0.85, "D45210"), (1.0, "8A2808"))}
    (x, c, r), _, ri = EYE
    for slot in obj.material_slots:
        key = slot.material.name.split("_")[-1]
        if key not in ramp:
            continue
        q = Brush(slot.material)
        far = q.vec("DISTANCE", q.at, tuple(V(-x if key == "lensL" else x, c - 2, r + 0.8)))  # жар чуть ниже середины
        q.burn(q.ramp(q.times(far, 1 / ((ri + 0.4) * KP)), *ramp[key], way="B_SPLINE"))


def after(obj, a):
    """Роспись по готовому мешу: метки в вершинах и узлы всех красок. Новые строки CLOTH, METAL и PLAIN красятся сами."""
    Brush.mouth = marks(obj, list(a.colors))
    for mat, key in zip(a.materials, a.colors):
        row = CLOTH.get(key) or METAL.get(key) or (0, 0, PLAIN.get(key, "808080"))
        o = {"edge": mul(row[2], 1.35), "tip": key in SPIKES, "bar": key in BARS, **manner(key)}  # без поправок: кромка — светлый тон, ещё светлее
        if key.startswith("lens"):
            continue
        if key in OWN:
            OWN[key](mat, key)
            continue
        if key == "m_blaze":  # топка за челюстью: белая середина, к железу — рыжее
            q = Brush(mat)
            d = q.vec("LENGTH", q.vec("MULTIPLY", q.vec("SUBTRACT", q.at, tuple(V(0, 1384, 706))), (0.75, 0.5, 1.0)))
            q.burn(q.ramp(q.add(q.times(d, 1 / (20 * KP)), q.mid(q.noise(7, detail=1.0, src=q.at), 0.2)), (0.0, "FFF0B8"), (0.3, "FFC95C"), (0.55, "F08A24"), (0.8, "A83E0C"), (1.0, "3A1206"), way="B_SPLINE"))
        elif key in GLOW:
            hand_fire(mat, key)
        elif key in VOID:  # без отблесков неба
            q = Brush(mat)
            q.bsdf.inputs["Roughness"].default_value, q.bsdf.inputs["Specular IOR Level"].default_value = 1.0, 0.0
        elif key in CLOTH:
            code, dark, light, _, brush, dirt = CLOTH[key]
            hand_cloth(mat, code, dark, light, brush, dirt, o)
        elif key in METAL:
            hand_metal(mat, *METAL[key], o)
        else:
            code = PLAIN.get(key) or a.colors[key][0]
            hand_metal(mat, code, mul(code, 0.45), mul(code, 1.4), o.get("rust", 0.3), ("7A3E1E", "3A1C0E", mul(code, 0.6)), {"fall": 0.3, **o})
    lens(obj)
