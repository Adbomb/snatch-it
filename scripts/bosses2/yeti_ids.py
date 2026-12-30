"""Йети (D142 п. 18): номера загруженной модели и карт → Config/BossModels[105] и шаблоны карт Looks/Boss105_*.

Запуск после загрузки (одной, 8 файлов):  python scripts/bosses2/yeti_ids.py <номер модели> <дата загрузки>
Берёт assets/models/Boss5Yeti2_meshids.json {часть: номер меша} и assets/textures/art/Boss5Yeti2_maps.json
{группа: {color, glow}} — у Limbs только color: свечение ног почти пустое, рельеф у всех ровный (D142 п. 18); шаблоны пишет scripts/make_looks.py. Повторный запуск заменяет запись, а не дублирует её.
Потом: scripts/lune/check_boss5_yeti2.luau, scripts/check_project.py, строка в assets/textures/art/IDS.md.
Без номеров: --files — список файлов к загрузке."""

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME, LOOK, OLD = "Boss5Yeti2", 105, 5
GROUPS = {"Head": ("color", "glow"), "Torso": ("color", "glow"), "Limbs": ("color",), "Arms": ("color", "glow")}
EMPTY = "rbxassetid://0"  # карты рельефа нет: make_looks.py её пропускает
MODELS = os.path.join(ROOT, "src", "shared", "Config", "BossModels.luau")
START, END = "-- Новый Йети (D142 п. 18): MeshId", "local function ids("


def files():
    out = [f"assets/models/{NAME}.fbx"] + [f"assets/textures/art/{NAME}/{NAME}_{g}_{k}.png" for g, kinds in GROUPS.items() for k in kinds]
    lost = [f for f in out if not os.path.isfile(os.path.join(ROOT, f))]
    assert not lost, f"нет файлов: {lost}"
    return out


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return json.load(f)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--files"]:
        for i, f in enumerate(files(), 1):
            print(f"{i:2}. {f} — {os.path.getsize(os.path.join(ROOT, f)) / 1024:.0f} КБ")
        return
    model, date = sys.argv[1:3]
    meshes, maps = read("assets", "models", f"{NAME}_meshids.json"), read("assets", "textures", "art", f"{NAME}_maps.json")
    parts = [q["name"] if isinstance(q, dict) else q for q in read("assets", "models", f"{NAME}.rig.json")["parts"]]
    assert sorted(meshes) == sorted(parts), f"части не те: {sorted(set(meshes) ^ set(parts))}"
    assert set(maps) == set(GROUPS) and all(set(maps[g]) == set(kinds) for g, kinds in GROUPS.items()), "карты не те"
    every = [*meshes.values(), *(i for g in maps.values() for i in g.values())]
    assert all(isinstance(i, int) and i > 10**8 for i in every) and len(set(every)) == len(every), "номер пустой или повторяется"

    with open(MODELS, encoding="utf-8", newline="") as f:
        text = f.read()
    text = re.sub(re.escape(START) + r".*?\n}\n\n", "", text, flags=re.S)
    text = re.sub(rf"\t\[{LOOK}\] = {{\n.*?\n\t}} :: BossModel,\n", "", text, flags=re.S)
    name = re.search(rf'\n\t\[{OLD}\] = {{\n\t\tname = "([^"]+)"', text).group(1)
    table = (f"{START} {len(meshes)} частей из {NAME}.fbx (загружен {date}, модель {model};\n-- assets/models/{NAME}_meshids.json; "
             f"карты — assets/textures/art/{NAME}_maps.json).\nlocal YETI2_MESHES: {{ [string]: number }} = {{\n"
             + "".join(f"\t{p} = {meshes[p]},\n" for p in sorted(meshes)) + "}\n\n")
    assert text.count(END) == 1
    text = text.replace(END, table + END)
    rows = {g: {"color": f"rbxassetid://{maps[g]['color']}", "normal": EMPTY, **({"glow": f"rbxassetid://{maps[g]['glow']}"} if "glow" in kinds else {})} for g, kinds in GROUPS.items()}
    looks = "".join(f"\t\t\t{g} = {{\n" + "".join(f'\t\t\t\t{k} = "{v}",\n' for k, v in row.items()) + "\t\t\t},\n" if len(row) > 2 else f'\t\t\t{g} = {{ color = "{row["color"]}", normal = "{EMPTY}" }},\n' for g, row in rows.items())
    entry = f'\t[{LOOK}] = {{\n\t\tname = "{name}",\n\t\tmaps = {{\n{looks}\t\t}},\n\t\tmeshes = ids(YETI2_MESHES),\n\t\tturn = 180,\n\t}} :: BossModel,\n'
    # по порядку номеров: соседние записи добавляют и другие чаты
    later = [m for m in re.finditer(r"\n\t\[(\d+)\] = {", text) if int(m.group(1)) > LOOK]
    at = later[0].start() + 1 if later else text.rindex("})")
    with open(MODELS, "w", encoding="utf-8", newline="") as f:
        f.write(text[:at] + entry + text[at:])
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "scripts", "make_looks.py")], check=True)
    print(f"BossModels[{LOOK}] «{name}»: мешей {len(meshes)}, карт {sum(map(len, GROUPS.values()))}")


if __name__ == "__main__":
    main()
