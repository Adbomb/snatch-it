"""Шаблоны SurfaceAppearance для Rojo (D39, D40): src/server/Looks/<имя>.model.json.

Свойства карт SurfaceAppearance (ColorMap, NormalMap, RoughnessMap) игровой скрипт менять не может (нужны права
плагина), поэтому шаблоны создаёт Rojo, а игра только клонирует их на MeshPart. Источник ID — Config/ItemModels
(предметы) и Config/BossModels (карты частей каждого босса: Boss<N>_<группа>). У карты босса могут быть ещё metal
(MetalnessMap), rough (своя RoughnessMap вместо общей) и glow (маска свечения EmissiveMaskContent с силой
GLOW_STRENGTH) — у Короля-дракона, версия 3.1 (этап C.2). Монстры D78/D99: rough и glow карты предмета — из
assets/models/monsters/<набор>/<набор>_ids.json (maps.<id>.rough / .glow), если они там есть. Золото Легендарного (D100) —
шаблон <предмет>_Gold из assets/textures/gold_maps.json. Запуск после изменения карт:
python scripts/make_looks.py
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "src", "shared", "Config")
OUT = os.path.join(ROOT, "src", "server", "Looks")
GLOW_STRENGTH = 3  # сила свечения по маске glow (кристаллы дракона; подобрано на снимках Studio, этап C.1)
GLOW = {"Boss101": 1.5, "Boss102": 1.5, "Boss103": 1.5, "Boss104": 1.5, "Boss105": 1.5, "Boss110": 1.5}  # свои силы: новые пёс, Барахольщик, Крысиный король, Сфинкс, Йети и Дракон D142 — примерка в своих зонах и в грозу
# Золотые карты цвета Легендарного (D100): { предмет: id карты } — делает scripts/d100_gold_map.py, загружаем мы.
# Для каждого предмета отсюда пишется ещё шаблон <предмет>_Gold — те же карты, только ColorMap золотая.
GOLD = os.path.join(ROOT, "assets", "textures", "gold_maps.json")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    items = open(os.path.join(CONFIG, "ItemModels.luau"), encoding="utf-8").read()
    bosses = open(os.path.join(CONFIG, "BossModels.luau"), encoding="utf-8").read()
    rough = re.search(r'local ROUGHNESS = "(rbxassetid://\d+)"', items).group(1)
    looks = {}
    for name, color, normal in re.findall(r"^\t(\w+) = model\((\d+), (\d+),", items, re.M):
        looks[name] = {"color": f"rbxassetid://{color}", "normal": f"rbxassetid://{normal}"}
    # запись босса — от «[N] = {» до следующей; пустые maps = {} (у босса нет карт) пропускаются
    for boss in re.finditer(r"\n\t\[(\d+)\] = \{(.*?)(?=\n\t\[\d+\] = \{|\n\}\))", bosses, re.S):
        maps = re.search(r"maps = \{(.*?)\n\t\t\},", boss.group(2), re.S)
        if not maps:
            continue
        # группа = { color = "…", normal = "…"[, metal = "…", rough = "…", glow = "…"] } — в одну строку или в несколько
        for group, body in re.findall(r"(\w+) = \{([^{}]*)\}", maps.group(1)):
            fields = dict(re.findall(r'(\w+) = "(rbxassetid://\d+)"', body))
            if "color" in fields and "normal" in fields:
                looks[f"Boss{boss.group(1)}_{group}"] = fields
    # монстры D78/D99: своя карта шероховатости и маска свечения предмета (набор d99 — 2026-12-10)
    monsters = os.path.join(ROOT, "assets", "models", "monsters")
    for kit in sorted(os.listdir(monsters)):
        ids = os.path.join(monsters, kit, f"{kit}_ids.json")
        if not os.path.exists(ids):
            continue
        for item_id, m in (json.load(open(ids, encoding="utf-8")).get("maps") or {}).items():
            if item_id in looks:
                for k in ("rough", "glow"):
                    if m.get(k):
                        looks[item_id][k] = f"rbxassetid://{m[k]}"
    gold = json.load(open(GOLD, encoding="utf-8")) if os.path.exists(GOLD) else {}
    for item_id, color in gold.items():
        if item_id in looks:
            looks[f"{item_id}_Gold"] = dict(looks[item_id], color=f"rbxassetid://{color}")
    os.makedirs(OUT, exist_ok=True)
    for name, f in looks.items():
        props = {"ColorMap": f["color"]}
        if not f["normal"].endswith("//0"):  # 0 — карты нормалей нет (существа без нормалей)
            props["NormalMap"] = f["normal"]
        if "metal" in f:
            props["MetalnessMap"] = f["metal"]
        props["RoughnessMap"] = f.get("rough", rough)
        if "glow" in f:
            props["EmissiveMaskContent"] = f["glow"]
            props["EmissiveStrength"] = GLOW.get(name.split("_")[0], GLOW_STRENGTH)
        data = {"ClassName": "SurfaceAppearance", "Properties": props}
        with open(os.path.join(OUT, f"{name}.model.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent="\t")
            fh.write("\n")
    print(f"шаблонов: {len(looks)} → {OUT}")


if __name__ == "__main__":
    main()
