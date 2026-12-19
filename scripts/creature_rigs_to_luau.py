"""Скелеты и Part-версия живых существ боссов 3 (D54, D55), 4 (D57, D58), 5 (D64) и монстров D78 (пилот П0, Свалка)
→ src/shared/Config/CreatureRigs.luau и строки коллекций для src/shared/Config/Items.luau (между метками
«-- D55: коллекция босса 3 (сгенерировано…)», «-- D57: коллекция босса 4 (сгенерировано…)», «-- D64: …» и
«-- D78: коллекция Свалки (сгенерировано…)»).

Босс 3: assets/models/art/Boss3Creatures.index.json (части, роли, пробные позы, поворот yaw, правила подставки D54),
<id>.rig.json, Boss3Creatures.parts.json (блоки, scripts/blender/creature_parts.py) и docs/CATALOG.md (названия,
редкости и доход); вес — по наибольшему габариту (> 3.2 — Heavy, > 2.2 — Medium, иначе Light).
Босс 4: то же из assets/models/art/boss4/ (Boss4Creatures.index.json — scripts/build_boss4_index.py,
Boss4Creatures.parts.json — creature_parts.py --boss 4); доход (D57) и вес (D58) — из каталога, вес не
пересчитывается; части упорядочены «родитель раньше детей» (ItemFactory.buildCreature идёт по Order).
Монстры D78: assets/models/monsters/<набор>/<id>.rig.json, .anim.json, .colors.json (наборы MONSTER_SETS: pilot —
существа боссов 3–4 с прежними ID, junk — Свалка, босс 1). Коллекция Свалки — по разделу «## Босс 1» каталога
(название, редкость, доход, вес D81), функция creature1 в Items; нет файла монстра из каталога — ошибка.
Оси Roblox; модель собирается в осях скелета (лицо к +Z, низ подставки на y = 0), игра поворачивает её на 180°,
чтобы лицо смотрело вперёд (−Z). Lift — низ живого существа (без скрытой подставки), Size — его габариты в покое.
Роль части (строка D54) → ключ анимации (Shared/CreatureAnim).
Запуск: python scripts/creature_rigs_to_luau.py
"""

import json
import math
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(REPO, "assets", "models", "art")
DST = os.path.join(REPO, "src", "shared", "Config", "CreatureRigs.luau")
ITEMS = os.path.join(REPO, "src", "shared", "Config", "Items.luau")
CATALOG = os.path.join(REPO, "docs", "CATALOG.md")
BEGIN = "-- D55: коллекция босса 3 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END = "-- D55: конец коллекции босса 3"
BEGIN4 = "-- D57: коллекция босса 4 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END4 = "-- D57: конец коллекции босса 4"
BEGIN5 = "-- D64: коллекция босса 5 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END5 = "-- D64: конец коллекции босса 5"

ROLES = [  # подстрока роли D54 → ключ анимации
    ("подставка", "stand"), ("нога", "leg"), ("рука или лапа", "arm"), ("лапка", "paw"), ("туловище", "body"),
    ("голова", "head"), ("глаз на стебельке", "eyestalk"), ("глаз", "eye"), ("ухо", "ear"), ("хвост", "tail"),
    ("нижний клюв", "jaw"), ("крышка-челюсть", "lid"), ("челюсть", "jaw"), ("колёса", "wheel"),
    ("стрелки часов", "hands"), ("плечо-шестерёнка", "spin"), ("парит и вращается", "float"), ("«рогатка»", "spin"),
    ("вращается", "spin"), ("крыло", "wing"), ("щупальце", "tentacle"), ("маленький жилец", "tenant"),
    ("головной убор", "hat"), ("крупная часть", "sway"), ("язычок банки", "tab"), ("язык", "tongue"),
    ("звонок", "bell"), ("брови", "brow"), ("бантик-усы", "whisker"), ("стрелки-усы", "whisker"),
    ("вылетают из пасти", "spit"), ("створка сейфа", "door"), ("штанга", "lift"), ("стекло фонаря", "glow"),
]
# главный цвет предмета (Items, интерфейс) вручную, если по объёму выходит не тот: у Короны хаоса больше всего хромовых
# зубцов, а находка — «тёмная», фиолетовая (бархатная подушка); у Автомата с призами — голубой купол, а главный —
# красный шкафчик (D97 п.2)
MAIN_COLOR = {"ChaosCrown": "6F2680", "PrizeMachine": "C23128"}
GLOW = {"MonsterTrain": "FFD34D"}  # цвет свечения частей с ролью glow (стёкла фонарей): Neon и PointLight в игре; тёплый жёлтый — днём видно, что горят


# Существа «особого внимания» (D54, правила владельца для анимации): своя роль у части вместо общей по строке D54.
SPECIAL_ROLES = {
    # три головы с разным характером: злая — резкие кивки «щёлк», сонная — «клюёт носом», глупая — болтается
    "ThreeHeadedRat": {"HeadL": "head_angry", "HeadC": "head_sleepy", "HeadR": "head_silly"},
    # тележки с рамой (не отдельные колёса): покачиваются вокруг оси, а не кувыркаются; челюсть — и вниз, и «кусь»
    "MonsterTrain": {"WheelF": "bogie", "WheelB": "bogie", "Jaw": "jaw_wide"},
    # створки на петлях захлопываются навстречу друг другу; стражи переминаются и поворачиваются к игроку
    "CheeseVaultHeart": {"DoorL": "vault_door", "DoorR": "vault_door", "GuardL": "guard", "GuardR": "guard"},
    # корона подпрыгивает с запаздыванием за головой
    "ThreeTailEmperor": {"Crown": "crown"},
}

# Ось вращения части (оси модели до поворота yaw), если её не задаёт пробная поза: пропеллер глупой головы наклонён
# вместе с ней на 26° (art_rats.py: tilt вокруг Y Blender → вокруг −Z Roblox), лопасть — поперёк этой оси.
SPECIAL_AXES = {
    "ThreeHeadedRat": {"Propeller": (math.sin(math.radians(26)), math.cos(math.radians(26)), 0.0)},
}


def role_key(text):
    for needle, key in ROLES:
        if needle in (text or ""):
            return key
    return "sway"


def spin_axes(item):
    """Оси вращения колёс: у колеса без пробной позы — как у парного с позой (колёса одной оси крутятся одинаково;
    без этого второе колесо вертелось вокруг оси роли x — поперёк своей оси)."""
    axes = dict(SPECIAL_AXES.get(item["id"], {}))
    wheels = [p for p in item["parts"] if role_key(p["role"]) == "wheel"]
    posed = [p for p in wheels if p.get("demo_rot_rbx_deg") and any(p["demo_rot_rbx_deg"])]
    if posed:
        d = posed[0]["demo_rot_rbx_deg"]
        length = math.sqrt(sum(c * c for c in d))
        for p in wheels:
            if p not in posed:
                axes[p["name"]] = tuple(c / length for c in d)
    return axes


def num(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def v3(v):
    return f"Vector3.new({', '.join(num(c) for c in v)})"


_names = None


def game_name(item_id, name):
    """Название для строки Items: английское, которое там уже есть (D105), иначе — из каталога (русское)."""
    global _names
    if _names is None:
        text = open(ITEMS, encoding="utf-8").read()
        _names = dict(re.findall(r'^\w+\(\s*"(\w+)",(?:\s*\d+,)*\s*"(?:Common|Rare|Epic|Legendary|Secret)",\s*"([^"]*)"', text, re.M))
    return _names.get(item_id, name)


def catalog(start="## Босс 3", end="## Босс 4"):
    text = open(CATALOG, encoding="utf-8").read()
    part = text[text.index(start):text.index(end)]
    out = {}
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) in (6, 7) and cells[0].isdigit():
            out[cells[3]] = {"n": int(cells[0]), "rarity": cells[1], "name": cells[2],
                             "income": float(cells[5].replace(" ", "")),
                             "weight": cells[6] if len(cells) == 7 else None}
    return out


def parents_first(order, parts):
    """Порядок частей «родитель раньше детей» с сохранением исходного порядка (у босса 3 он уже такой)."""
    done, out = set(), []
    while len(out) < len(order):
        for name in order:
            par = parts[name]["parent"]
            if name not in done and (par is None or par in done):
                done.add(name)
                out.append(name)
                break
    return out


BEGIN1 = "-- D78: коллекция Свалки (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END1 = "-- D78: конец коллекции Свалки"
BEGIN107 = "-- D107: новые монстры зон (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END107 = "-- D107: конец списка"
STERN_GAP = 0.1  # стада: на столько габарит части сурового лица D107 может отличаться от спокойного (поле stern)
MONSTERS = os.path.join(REPO, "assets", "models", "monsters")
MONSTER_SETS = ("pilot", "junk", "flea", "d99", "d107")  # наборы монстров D78: пилот П0 (ID боссов 3–4), Свалка (босс 1), Барахолка
# Скорпион-лейка: в модели (rig.json, меши) левая сторона — −X, в клипах — +X. Имена скелета — как в клипах, а деталь
# берётся у части модели с другой буквой стороны (ArmUpperL клипа ← ArmUpperR модели). Только здесь и в привязке мешей.
SIDE_SWAP = {"CanScorpion"}
PIVOT_GAP = 0.35  # стада: точка вращения клипа дальше от точки модели — ошибка данных
# Замены D99 (владелец 2026-12-10): новый монстр встаёт на место прежнего в коллекции босса (строка каталога — уже
# нового), прежний остаётся в CreatureRigs и Items как legacy (старые сохранения), у босса не выпадает.
REPLACED = {"ClockGolem": {"by": "D99tCrystalTurtle", "rarity": "Epic", "name": "Часовой голем", "income": 1250,
                           "weight": None}}


def model_name(item_id, name):
    """Имя части модели (rig.json, меш) для части скелета name (у SIDE_SWAP — с другой буквой стороны)."""
    if item_id not in SIDE_SWAP:
        return name
    m = re.match(r"^(.*?)([LR])(\d*)$", name)
    return f"{m.group(1)}{'R' if m.group(2) == 'L' else 'L'}{m.group(3)}" if m else name


def monster_files(item_id):
    """Пути rig / anim / colors монстра D78 в его наборе (папка, где лежит <id>.rig.json); None — монстра нет."""
    for kit in MONSTER_SETS:
        folder = os.path.join(MONSTERS, kit)
        if os.path.exists(os.path.join(folder, f"{item_id}.rig.json")):
            return {k: os.path.join(folder, f"{item_id}.{k}.json") for k in ("rig", "anim", "colors")}
    return None


def pilot_entry(item_id, lines, required=False):
    """Монстр D78 (пилот П0, Свалка): скелет из assets/models/monsters/<набор>/<id>.rig.json и .anim.json, клипы —
    Config/MonsterClips/<id> (scripts/monster_clips_to_luau.py). Order и родители — из клипов (без корня Root: Body
    крепится к корню предмета), точка вращения — покой клипов (rest.pivots), меш остаётся на месте (center = точка
    модели + её center − точка клипа). Part-версия — один блок на часть цветом части (<id>.colors.json,
    pilot_prod/part_colors.py). EyeCam — точка глаз (сцена поимки «глазами»), смещение от точки вращения части.
    Возвращает (size, main_color) для строки Items или None, если файлов монстра нет (required — тогда ошибка:
    у Свалки нет прежней модели, без colors.json существо пропало бы из коллекции молча)."""
    paths = monster_files(item_id)
    missing = [p for p in (paths or {}).values() if not os.path.exists(p)] if paths else [f"{item_id}.rig.json"]
    if missing:
        if required:
            raise SystemExit(f"{item_id}: нет файлов монстра D78: {', '.join(missing)}")
        return None
    rig, anim, colors = (json.load(open(paths[k], encoding="utf-8")) for k in ("rig", "anim", "colors"))
    order, parents, rest = anim["order"], anim["parents"], anim["rest"]["pivots"]
    model_parts = {n for n, r in rig["parts"].items() if n != "Root"}
    if {model_name(item_id, n) for n in order} != model_parts:
        raise SystemExit(f"{item_id}: части клипов и модели не совпадают")
    seen = set()
    for n in order:
        par = parents[n]
        if par is not None and par not in seen:
            raise SystemExit(f"{item_id}: {n} раньше родителя {par}")
        seen.add(n)
        mpar = rig["parts"][model_name(item_id, n)]["parent"]
        if (None if mpar == "Root" else model_name(item_id, mpar)) != par:
            raise SystemExit(f"{item_id}: родитель {n} в модели {mpar}, в клипах {par}")
    lo, hi = [1e9] * 3, [-1e9] * 3
    volume = {}
    parts = []
    for n in order:
        r = rig["parts"][model_name(item_id, n)]
        p, q = rest[n], r["pivot"]
        gap = max(abs(p[i] - q[i]) for i in range(3))
        if gap > PIVOT_GAP:
            raise SystemExit(f"{item_id}.{n}: точка вращения клипа дальше {PIVOT_GAP} от модели ({gap:.3f})")
        center = [q[i] + r["center"][i] - p[i] for i in range(3)]
        size = r["size"]
        for i in range(3):
            lo[i] = min(lo[i], p[i] + center[i] - size[i] / 2)
            hi[i] = max(hi[i], p[i] + center[i] + size[i] / 2)
        color = colors[model_name(item_id, n)]
        volume[color] = volume.get(color, 0) + size[0] * size[1] * size[2]
        role = "coil" if r["role"] == "wheel" else r["role"]  # спирали Автомата: не колесо (Locomotion, FloorDna)
        parts.append((n, p, role, center, size, color))
    size = [hi[i] - lo[i] for i in range(3)]
    eye = rig["eye_cam"]
    eye_part = model_name(item_id, eye["part"])  # часть скелета, где глаза (у SIDE_SWAP — та же сторона в клипах)
    at = [eye["position"][i] - rest[eye_part][i] for i in range(3)]
    clips = {c: anim["clips"][c].get("ground_speed") for c in ("walk", "run")}
    lines.append(f"	{item_id} = {{")
    lines.append(f"		Size = {v3(size)},")
    lines.append(f"		Center = {v3([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2])},")
    lines.append(f"		Lift = {num(lo[1])},")
    lines.append("		Yaw = 0,")
    lines.append('		Stand = "none",')
    lines.append("		Attention = false,")
    lines.append(f"		Order = {{ {', '.join(chr(34) + n + chr(34) for n in order)} }},")
    lines.append("		Parts = {")
    for n, p, role, center, psize, color in parts:
        fields = [f"parent = {chr(34) + parents[n] + chr(34) if parents[n] else 'nil'}",
                  f"pivot = V({', '.join(num(c) for c in p)})",
                  f'role = "{role}"',
                  f"center = V({', '.join(num(c) for c in center)})",
                  f"size = V({', '.join(num(c) for c in psize)})",
                  f"blocks = {{ {{ V({', '.join(num(c) for c in center)}), V({', '.join(num(c) for c in psize)}), "
                  f'"{color}" }} }}']
        lines.append(f"			{n} = {{ {', '.join(fields)} }},")
    lines.append("		},")
    lines.append(f"		Clips = require(script.Parent.MonsterClips.{item_id}),")
    lines.append(f"		ClipSpeed = {{ walk = {num(clips['walk'])}, run = {num(clips['run'])} }},")
    lines.append(f'		EyeCam = {{ part = "{eye_part}", at = V({", ".join(num(c) for c in at)}), '
                 f"pitch = {num(eye['pitch_deg'])} }},")
    lines.append("	},")
    print(f"CreatureRigs: {item_id} — монстр D78 ({len(order)} частей, клипы, EyeCam {eye_part})")
    return size, MAIN_COLOR.get(item_id) or max(volume, key=volume.get)


COLLECTIONS = [  # босс, папка моделей, раздел каталога, метки строк Items, функция каталога в Items
    (3, ART, ("## Босс 3", "## Босс 4"), (BEGIN, END), "creature"),
    (4, os.path.join(ART, "boss4"), ("## Босс 4", "## Боссы 5–10"), (BEGIN4, END4), "creature4"),
    (5, os.path.join(ART, "boss5"), None, (BEGIN5, END5), "creature5"),  # каталог — из индекса (build_boss5_index.py)
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lines = [
        "-- Живые существа боссов 3 «Крысиный король» (D55, данные D54), 4 «Сфинкс-лежебока» (D57, D58), 5",
        "-- «Йети-коллекционер» (D64; transparency — прозрачная часть, желе и купол) и монстры Свалки (босс 1, D78, D81):",
        "-- скелет, роли частей и Part-версия до импорта",
        "-- мешей. Сгенерировано scripts/creature_rigs_to_luau.py — руками не править. Оси Roblox, стады; модель в осях",
        "-- скелета: лицо к +Z, низ подставки на y = 0 (игра поворачивает на 180°: лицо вперёд, −Z). Parts: родитель,",
        "-- точка вращения (pivot), роль (ключ Shared/CreatureAnim), пробная поза D54 (demo — градусы XYZ в осях модели,",
        "-- shift — смещение), axis — ось вращения, если её не задаёт пробная поза (второе колесо, пропеллер), hidden —",
        "-- скрыта в игре (подставка stand_policy hide, D54), center / size — габарит меша D54 части от pivot (импорт ставит",
        "-- MeshPart в его центр), blocks — блоки Part-версии (центр от pivot, размер, цвет; резерв, если меша нет). Роли",
        "-- «особого внимания» (головы трёхголовой крысы, створки сейфа, корона императора…) — SPECIAL_ROLES генератора.",
        "-- Yaw — поворот корпуса к зрителю (D54: суставы анимировать в осях, повёрнутых на него).",
        "-- Lift — низ живого существа над низом подставки, Size — его габариты. Монстры D78 (пилот П0: Автомат-пожиратель,",
        "-- Верблюжонок-фляга, Скорпион-лейка; Свалка — в конце списка) — без подставки, со своими клипами: Clips",
        "-- (Config/MonsterClips), ClipSpeed —",
        "-- скорость опоры шага и бега (стад/с), EyeCam — точка глаз (часть, смещение от её точки вращения, наклон взгляда).",
        "-- stern — габарит меша той же части у сурового лица (D107, Shared/MonsterSize.Face), если он другой.",
        "-- Зависит от Config/MonsterClips.",
        "",
        "local V = Vector3.new",
        "",
        "return {",
    ]
    items_text = open(ITEMS, encoding="utf-8").read()
    total = 0
    for boss, art, cat_range, (begin, end), fn in COLLECTIONS:
        items_text = collection(boss, art, catalog(*cat_range) if cat_range else None, begin, end, fn, lines,
                                items_text)
        total += 1
    items_text = junk_collection(lines, items_text)
    items_text = flea_collection(lines, items_text)
    items_text = d107_collection(lines, items_text)
    lines += ["}", ""]
    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    with open(ITEMS, "w", encoding="utf-8", newline="\n") as f:
        f.write(items_text)


def collection(boss, art, cat, begin, end, fn, lines, items_text):
    index = json.load(open(os.path.join(art, f"Boss{boss}Creatures.index.json"), encoding="utf-8"))
    if cat is None:  # босс 5: название, редкость, доход и вес — в индексе
        cat = {it["id"]: {k: it[k] for k in ("rarity", "name", "income", "weight")} for it in index["items"]}
    blocks = json.load(open(os.path.join(art, f"Boss{boss}Creatures.parts.json"), encoding="utf-8"))
    item_lines = [begin]
    for item in index["items"]:
        item_id = item["id"]
        if item_id in REPLACED:  # новый монстр D99 на месте прежнего: строка каталога — его
            new_id = REPLACED[item_id]["by"]
            size, main_color = pilot_entry(new_id, lines, required=True)
            c = cat[new_id]
            weight = c["weight"] or ("Heavy" if max(size) > 3.2 else "Medium" if max(size) > 2.2 else "Light")
            item_lines.append(
                f"{fn}(\"{new_id}\", \"{c['rarity']}\", \"{game_name(new_id, c['name'])}\", \"{weight}\", {num(c['income'])}, "
                f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
        c = REPLACED[item_id] if item_id in REPLACED else cat[item_id]
        pilot = pilot_entry(item_id, lines)
        if pilot:
            size, main_color = pilot
            weight = c["weight"] or ("Heavy" if max(size) > 3.2 else "Medium" if max(size) > 2.2 else "Light")
            item_lines.append(
                f"{fn}(\"{item_id}\", \"{c['rarity']}\", \"{game_name(item_id, c['name'])}\", \"{weight}\", {num(c['income'])}, "
                f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
            continue
        rig = json.load(open(os.path.join(REPO, item.get("rig") or os.path.join(art, f"{item_id}.rig.json")),
                             encoding="utf-8"))
        if boss != 3:
            rig["order"] = parents_first(rig["order"], rig["parts"])
        parts_blocks = blocks[item_id]["parts"]
        hidden = set(item.get("hide_with_stand") or [])
        if item.get("stand_policy") != "keep":
            hidden.add("Stand")
        roles = {p["name"]: p for p in item["parts"]}
        special = SPECIAL_ROLES.get(item_id, {})
        axes = spin_axes(item)
        axes.update({p["name"]: tuple(p["axis"]) for p in item["parts"] if p.get("axis")})
        lo, hi = [1e9] * 3, [-1e9] * 3
        colors = {}
        for name, entries in parts_blocks.items():
            piv = rig["parts"][name]["pivot"]
            for e in entries:
                for i in range(3):
                    lo[i] = min(lo[i], piv[i] + e["c"][i] - e["s"][i] / 2)
                    hi[i] = max(hi[i], piv[i] + e["c"][i] + e["s"][i] / 2)
                vol = e["s"][0] * e["s"][1] * e["s"][2]
                colors[e["col"]] = colors.get(e["col"], 0) + vol
        main_color = max(colors, key=colors.get)
        size = [hi[i] - lo[i] for i in range(3)]
        lines.append(f"\t{item_id} = {{")
        lines.append(f"\t\tSize = {v3(size)},")
        lines.append(f"\t\tCenter = {v3([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2])},")
        lines.append(f"\t\tLift = {num(lo[1])},")
        lines.append(f"\t\tYaw = {num(item.get('yaw_deg') or 0)},")
        lines.append(f"\t\tStand = \"{item.get('stand_policy')}\",")
        lines.append(f"\t\tAttention = {'true' if item.get('attention') else 'false'},")
        lines.append(f"\t\tOrder = {{ {', '.join(chr(34) + n + chr(34) for n in rig['order'])} }},")
        lines.append("\t\tParts = {")
        for name in rig["order"]:
            r = rig["parts"][name]
            info = roles.get(name, {})
            fields = [f"parent = {chr(34) + r['parent'] + chr(34) if r['parent'] else 'nil'}",
                      f"pivot = V({', '.join(num(c) for c in r['pivot'])})",
                      f"role = \"{special.get(name) or role_key(info.get('role'))}\""]
            if info.get("demo_rot_rbx_deg"):
                fields.append(f"demo = V({', '.join(num(c) for c in info['demo_rot_rbx_deg'])})")
            if name in axes:
                fields.append(f"axis = V({', '.join(num(c) for c in axes[name])})")
            if info.get("demo_offset_rbx") and any(abs(c) > 1e-6 for c in info["demo_offset_rbx"]):
                fields.append(f"shift = V({', '.join(num(c) for c in info['demo_offset_rbx'])})")
            if name in hidden:
                fields.append("hidden = true")
            if info.get("transparency"):
                fields.append(f"transparency = {num(info['transparency'])}")  # желе, купол: внутренности видны
            if role_key(info.get("role")) == "glow":
                fields.append(f"glow = \"{GLOW.get(item_id, 'FFF1B8')}\"")  # стекло фонаря: Neon и свет
            # габарит меша D54 части от её pivot (rig.json): меш после импорта встаёт на тот же сустав
            fields.append(f"center = V({', '.join(num(c) for c in r['center'])})")
            fields.append(f"size = V({', '.join(num(c) for c in r['size'])})")
            bl = ", ".join(
                f"{{ V({', '.join(num(c) for c in e['c'])}), V({', '.join(num(c) for c in e['s'])}), \"{e['col']}\" }}"
                for e in parts_blocks.get(name, []))
            fields.append(f"blocks = {{ {bl} }}" if bl else "blocks = {}")
            lines.append(f"\t\t\t{name} = {{ {', '.join(fields)} }},")
        lines.append("\t\t},")
        lines.append("\t},")
        weight = c["weight"] or ("Heavy" if max(size) > 3.2 else "Medium" if max(size) > 2.2 else "Light")
        item_lines.append(
            f"{fn}(\"{item_id}\", \"{c['rarity']}\", \"{game_name(item_id, c['name'])}\", \"{weight}\", {num(c['income'])}, "
            f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
        if item_id in REPLACED:
            item_lines.append(f"Items.{item_id}.legacy = true -- заменён: {REPLACED[item_id]['by']} (D99)")
    item_lines.append(end)
    if begin not in items_text or end not in items_text:
        raise SystemExit(f"В Items.luau нет меток коллекции босса {boss}")
    print(f"CreatureRigs: босс {boss} — {len(index['items'])}")
    return items_text[:items_text.index(begin)] + "\n".join(item_lines) + items_text[items_text.index(end) + len(end):]

def junk_collection(lines, items_text):
    """Коллекция Свалки (босс 1, D78, D81): монстры раздела «## Босс 1» каталога по порядку номеров — скелет и клипы
    из assets/models/monsters/junk (pilot_entry, файлы обязательны), строки creature1 между метками BEGIN1 / END1."""
    cat = catalog("## Босс 1", "## Босс 2")
    if not cat:
        raise SystemExit("docs/CATALOG.md: в разделе «## Босс 1» нет строк коллекции Свалки")
    item_lines = [BEGIN1]
    for item_id, c in sorted(cat.items(), key=lambda kv: kv[1]["n"]):
        size, main_color = pilot_entry(item_id, lines, required=True)
        weight = c["weight"] or ("Heavy" if max(size) > 3.2 else "Medium" if max(size) > 2.2 else "Light")
        item_lines.append(
            f"creature1(\"{item_id}\", \"{c['rarity']}\", \"{game_name(item_id, c['name'])}\", \"{weight}\", {num(c['income'])}, "
            f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
    item_lines.append(END1)
    folder = os.path.join(MONSTERS, "junk")
    models = sorted(f[: -len(".rig.json")] for f in os.listdir(folder) if f.endswith(".rig.json"))
    extra = [i for i in models if i not in cat]
    if extra:  # модель готова, но в каталоге её ещё нет — в игру не входит (следующая пачка ждёт чисел D81)
        print(f"CreatureRigs: Свалка — модели без строки каталога пропущены: {', '.join(extra)}")
    if BEGIN1 not in items_text or END1 not in items_text:
        raise SystemExit("В Items.luau нет меток коллекции Свалки")
    print(f"CreatureRigs: Свалка (босс 1) — {len(cat)}")
    head, tail = items_text[:items_text.index(BEGIN1)], items_text[items_text.index(END1) + len(END1):]
    return head + "\n".join(item_lines) + tail



# Строка находки Барахолки в Items: find(...) — прежняя статичная, creature2(...) — уже живая (D94, D95)
FLEA_ROW = (r'(?:find|creature2)\(\s*"{id}",\s*"(\w+)",\s*"([^"]*)",\s*(?:"(?:Artifact|Sculpture|Jewel|Instrument|Painting|'
            r'Creature)",\s*)?"(Light|Medium|Heavy)",\s*([\d.]+),\s*"\w+",\s*V\([^)]*\)(?:,\s*"[^"]*")?,?\s*\)')


def flea_collection(lines, items_text):
    """Живые находки Барахолки (босс 2, D94, D95): у кого есть модель в assets/models/monsters/flea — скелет и клипы
    (pilot_entry), а их строка find(...) в Items становится creature2(...) с тем же названием, редкостью, весом и
    доходом (цвет и размер — модели). Строки без модели не трогаются (статичная находка до своей пачки)."""
    folder = os.path.join(MONSTERS, "flea")
    if not os.path.isdir(folder):
        return items_text
    done = []
    for item_id in sorted(f[: -len(".rig.json")] for f in os.listdir(folder) if f.endswith(".rig.json")):
        found = list(re.finditer(FLEA_ROW.format(id=item_id), items_text))
        if len(found) != 1:
            raise SystemExit(f"{item_id}: строк находки в Items.luau {len(found)} (нужна одна find/creature2)")
        m = found[0]
        size, main_color = pilot_entry(item_id, lines, required=True)
        row = (f"creature2(\"{item_id}\", \"{m.group(1)}\", \"{m.group(2)}\", \"{m.group(3)}\", {m.group(4)}, "
               f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
        items_text = items_text[:m.start()] + row + items_text[m.end():]
        done.append(item_id)
    print(f"CreatureRigs: Барахолка (босс 2) — живых {len(done)}: {', '.join(done)}")
    return items_text


def d107_collection(lines, items_text):
    """Новые монстры зон (D107, D110): строки таблицы «## Монстры D107» каталога — скелет и клипы из
    assets/models/monsters/d107 (pilot_entry), строка creature107 в Items. Суровое лицо (<ID>Stern) — другие меши
    частей на том же скелете: точки вращения частей двух лиц обязаны совпасть, габарит — до STERN_GAP."""
    text = open(CATALOG, encoding="utf-8").read()
    start = text.index("## Монстры D107")
    end = text.find("\n## ", start + 5)
    rows = []
    for line in text[start:end if end > 0 else None].splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[2].isdigit():
            rows.append(cells)
    item_lines = [BEGIN107]
    for name, item_id, biome, stage, income, switched in rows:
        size, main_color = pilot_entry(item_id, lines, required=True)
        face, stern = (json.load(open(os.path.join(MONSTERS, "d107", f"{i}.rig.json"), encoding="utf-8"))["parts"]
                       for i in (item_id, item_id + "Stern"))
        for n in face:
            far = {}
            for key in ("parent", "pivot", "center", "size"):
                a, b = face[n].get(key), stern.get(n, {}).get(key)
                if a == b:
                    continue
                gap = 9.0 if isinstance(a, str) or b is None else max(abs(x - y) for x, y in zip(a, b))
                far[key] = gap
                if gap > (STERN_GAP if key in ("center", "size") else 0.01):
                    raise SystemExit(f"{item_id}.{n}: у сурового лица другой {key}: {a} и {b}")
            if max(far.values(), default=0.0) > 0.001:  # брови сурового лица шире: у части свой габарит меша
                k = max(i for i, line in enumerate(lines) if line.startswith(f"\t\t\t{n} = {{ "))
                more = ", ".join(f"{key} = V({', '.join(num(c) for c in stern[n][key])})" for key in ("center", "size"))
                lines[k] = lines[k].removesuffix(" },") + f", stern = {{ {more} }} }},"
        item_lines.append(f"creature107(\"{item_id}\", {biome}, {stage}, \"{name}\", {num(float(income))}, "
                          f"\"{main_color}\", V({', '.join(num(v) for v in size)}))")
        if switched != "да":  # биом ещё не переключён (D110 п. 3): не выпадает, шансов и среднего дохода не меняет
            item_lines.append(f"Items.{item_id}.noDrop = true")
    item_lines.append(END107)
    if BEGIN107 not in items_text or END107 not in items_text:
        raise SystemExit("В Items.luau нет меток монстров D107")
    print(f"CreatureRigs: D107 — {len(rows)}")
    return items_text[:items_text.index(BEGIN107)] + "\n".join(item_lines) + items_text[items_text.index(END107) + len(END107):]


if __name__ == "__main__":
    main()
