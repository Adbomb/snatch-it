"""Скелеты и Part-версия монстров зон D107 → src/shared/Config/CreatureRigs.luau и их строки в
src/shared/Config/Items.luau (между метками «-- D107: …»).

Вход — таблица «## Монстры D107» в docs/CATALOG.md и assets/models/monsters/d107/<id>.rig.json, .anim.json, .colors.json.
Прежние коллекции (боссы 1–5, D78, D99) из игры убраны (D113); их исходники остались в assets и scripts/blender.
Оси Roblox; модель собирается в осях скелета (лицо к +Z, низ на y = 0), игра поворачивает её на 180°, чтобы лицо
смотрело вперёд (−Z). Lift — низ монстра, Size — его габариты в покое. Клипы — scripts/monster_clips_to_luau.py.
Запуск: python scripts/creature_rigs_to_luau.py
"""

import json
import math
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(REPO, "src", "shared", "Config", "CreatureRigs.luau")
ITEMS = os.path.join(REPO, "src", "shared", "Config", "Items.luau")
CATALOG = os.path.join(REPO, "docs", "CATALOG.md")


def num(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def v3(v):
    return f"Vector3.new({', '.join(num(c) for c in v)})"


BEGIN107 = "-- D107: новые монстры зон (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)"
END107 = "-- D107: конец списка"
STERN_GAP = 0.1  # стада: на столько габарит части сурового лица D107 может отличаться от спокойного (поле stern)
# …больше — там, где у сурового открыта пасть: у волка челюсть — часть головы (0.33), у вепря и носорога челюсть ниже;
# у пингвина сурового хохолок поднят — голова уже по ширине
STERN_GAPS = {("Z4SporeWolf", "Head"): 0.36, ("Z5PeppermintBoar", "Jaw"): 0.22, ("Z8FrosthornRhino", "Jaw"): 0.13,
              ("Z8FrostplumePenguin", "Head"): 0.24}
MONSTERS = os.path.join(REPO, "assets", "models", "monsters")
MONSTER_SETS = ("d107",)  # наборы монстров в игре (прежние — D113 — остались исходниками в assets)
# Скорпион-лейка: в модели (rig.json, меши) левая сторона — −X, в клипах — +X. Имена скелета — как в клипах, а деталь
# берётся у части модели с другой буквой стороны (ArmUpperL клипа ← ArmUpperR модели). Только здесь и в привязке мешей.
SIDE_SWAP = {"CanScorpion"}
PIVOT_GAP = 0.35  # стада: точка вращения клипа дальше от точки модели — ошибка данных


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


def lids_line(item_id):
    """Веки (D114, scripts/blender/d107/lids.py): детали сверх Parts — моргание (Shared/CreatureLife). part — часть с глазом
    (Head; у Светошара Body, у второй головы Head2), center — от точки вращения этой части, slide — сдвиг открытого века,
    clock — своё расписание морганий у второй головы; stern — то же у сурового лица."""
    path = os.path.join(MONSTERS, "d107", f"{item_id}_Lids.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        faces = json.load(f)["faces"]

    def spec(r):
        return ", ".join(f"{key} = V({', '.join(num(c) for c in r[key])})" for key in ("center", "size", "slide"))

    def clock(r):
        return f"clock = {r['clock']}, " if r.get("clock") else ""
    rows = [f'{n} = {{ part = "{r.get("part", "Head")}", {clock(r)}{spec(r)}, stern = {{ {spec(faces[item_id + "Stern"][n])} }} }}'
            for n, r in sorted(faces[item_id].items())]
    return "\t\tLids = {\n" + "".join(f"\t\t\t{r},\n" for r in rows) + "\t\t},"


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
    return size, max(volume, key=volume.get)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lines = [
        "-- Скелеты монстров зон D107. Сгенерировано scripts/creature_rigs_to_luau.py — руками не править. Оси Roblox,",
        "-- стады; модель в осях скелета: лицо к +Z, низ на y = 0 (игра поворачивает на 180°: лицо вперёд, −Z). Parts:",
        "-- parent — родитель, pivot — точка вращения, role — роль части (запасная анимация Shared/CreatureAnim), center / size —",
        "-- габарит меша части от pivot (импорт ставит MeshPart в его центр), blocks — блок Part-версии (если меша нет),",
        "-- stern — габарит меша той же части у сурового лица (Shared/MonsterSize.Face), если он другой. Size — габариты",
        "-- монстра, Lift — его низ над нулём, Clips — клипы, ClipSpeed — скорость опоры шага и бега (стад/с), EyeCam — точка",
        "-- глаз (часть, смещение от её точки вращения, наклон взгляда). Lids — веки (D114): детали на голове сверх Parts,",
        "-- закрытое положение и сдвиг slide открытого; у открытого глаза не видны (Shared/CreatureLife).",
        "-- Зависит от Config/MonsterClips.",
        "",
        "local V = Vector3.new",
        "",
        "return {",
    ]
    items_text = open(ITEMS, encoding="utf-8").read()
    items_text = d107_collection(lines, items_text)
    lines += ["}", ""]
    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    with open(ITEMS, "w", encoding="utf-8", newline="\n") as f:
        f.write(items_text)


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
                if gap > (STERN_GAPS.get((item_id, n), STERN_GAP) if key in ("center", "size") else 0.01):
                    raise SystemExit(f"{item_id}.{n}: у сурового лица другой {key}: {a} и {b}")
            if max(far.values(), default=0.0) > 0.001:  # брови сурового лица шире: у части свой габарит меша
                k = max(i for i, line in enumerate(lines) if line.startswith(f"\t\t\t{n} = {{ "))
                more = ", ".join(f"{key} = V({', '.join(num(c) for c in stern[n][key])})" for key in ("center", "size"))
                lines[k] = lines[k].removesuffix(" },") + f", stern = {{ {more} }} }},"
        lids = lids_line(item_id)
        if lids:
            lines.insert(max(i for i, line in enumerate(lines) if line.startswith("\t\tClips = ")), lids)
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
