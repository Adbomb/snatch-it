"""Дракон (D142 п. 18): номера загруженной модели и карт → Config/BossModels[110] и шаблоны карт Looks/Boss110_*.

Запуск после загрузки (одной, 13 файлов):  python scripts/bosses2/dragon_ids.py <номер модели> <дата загрузки>
Берёт assets/models/Boss10Dragon2_import.json — вывод scripts/studio/boss10_collect.luau по вставленной модели: {часть: {mesh, size, bones: {кость: 12 чисел
CFrame от меша}}} — и assets/textures/art/Boss10Dragon2_maps.json {группа: {color, normal, glow}}. Сверяет размеры мешей со скелетом, а кости мягкой кожи — с
точками вращения и поворотом BoneTurn (Config/Boss10Dragon2Rig): кость не на месте — кожу порвёт. Шаблоны пишет scripts/make_looks.py. Повторный запуск заменяет запись, а не дублирует её.
Потом: scripts/lune/check_boss10_dragon2.luau, scripts/check_project.py, строка в assets/textures/art/IDS.md.
Без номеров: --files — список файлов к загрузке."""

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME, LOOK, OLD = "Boss10Dragon2", 110, 10
GROUPS, KINDS = ("Head", "Body", "Wings", "Limbs"), ("color", "normal", "glow")
MODELS = os.path.join(ROOT, "src", "shared", "Config", "BossModels.luau")
START, END = "-- Новый Дракон (D142 п. 18): MeshId", "local function ids("


def files():
    out = [f"assets/models/{NAME}.fbx"] + [f"assets/textures/art/{NAME}/{NAME}_{g}_{k}.png" for g in GROUPS for k in KINDS]
    lost = [f for f in out if not os.path.isfile(os.path.join(ROOT, f))]
    assert not lost, f"нет файлов: {lost}"
    return out


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return json.load(f)


def bones(rig, got):
    """Кости из импорта: место — точка вращения сустава, поворот у всех один — BoneTurn скелета. Меш в игре повёрнут на 180° (turn)."""
    import numpy as np

    with open(os.path.join(ROOT, "src", "shared", "Config", f"{NAME}Rig.luau"), encoding="utf-8") as f:
        want = [float(q) for q in re.search(r"BoneTurn = CFrame\.new\(0, 0, 0, ([^)]+)\)", f.read()).group(1).split(",")]
    back, far, seen = np.diag([-1.0, 1.0, -1.0]), 0.0, set()
    for part, q in got.items():
        at = np.array(rig[part]["pivot"]) + rig[part]["center"]
        for name, c in q["bones"].items():
            joint = name.removesuffix("Bone")
            spot, turn = at + back @ np.array(c[:3]), (back @ np.array(c[3:]).reshape(3, 3)).round(3)
            far = max(far, float(np.linalg.norm(spot - rig[joint]["pivot"])))
            seen.add(tuple((turn + 0.0).ravel()))
    print("кости: от точек вращения не дальше", round(far, 4), "поворот", seen)
    assert far < 0.02 and seen == {tuple(want)}, "кости не там: BONE в dragon_game.py взять отсюда"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--files"]:
        for i, f in enumerate(files(), 1):
            print(f"{i:2}. {f} — {os.path.getsize(os.path.join(ROOT, f)) / 1024:.0f} КБ")
        return
    model, date = sys.argv[1:3]
    got, maps = read("assets", "models", f"{NAME}_import.json"), read("assets", "textures", "art", f"{NAME}_maps.json")
    parts = read("assets", "models", f"{NAME}.rig.json")["parts"]
    meshes = {n: int(q["mesh"]) for n, q in got.items()}
    assert sorted(meshes) == sorted(parts), f"части не те: {sorted(set(meshes) ^ set(parts))}"
    assert set(maps) == set(GROUPS) and all(set(maps[g]) == set(KINDS) for g in GROUPS), "карты не те"
    every = [*meshes.values(), *(maps[g][k] for g in GROUPS for k in KINDS)]
    assert all(isinstance(i, int) and i > 10**8 for i in every) and len(set(every)) == len(every), "номер пустой или повторяется"
    wrong = {n: (q["size"], parts[n]["size"]) for n, q in got.items() if any(abs(a - b) > 0.02 for a, b in zip(q["size"], parts[n]["size"]))}
    assert not wrong, f"размеры не те: {wrong}"
    bones(parts, got)
    with open(os.path.join(ROOT, "assets", "models", f"{NAME}_meshids.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meshes, f, indent=1)

    with open(MODELS, encoding="utf-8", newline="") as f:
        text = f.read()
    text = re.sub(re.escape(START) + r".*?\n}\n\n", "", text, flags=re.S)
    text = re.sub(rf"\t\[{LOOK}\] = {{\n.*?\n\t}} :: BossModel,\n", "", text, flags=re.S)
    name = re.search(rf'\n\t\[{OLD}\] = {{\n\t\tname = "([^"]+)"', text).group(1)
    table = (f"{START} {len(meshes)} частей из {NAME}.fbx (загружен {date}, модель {model};\n-- assets/models/{NAME}_meshids.json; "
             f"карты — assets/textures/art/{NAME}_maps.json).\nlocal DRAGON2_MESHES: {{ [string]: number }} = {{\n"
             + "".join(f"\t{p} = {meshes[p]},\n" for p in sorted(meshes)) + "}\n\n")
    assert text.count(END) == 1
    text = text.replace(END, table + END)
    looks = "".join(f"\t\t\t{g} = {{\n" + "".join(f'\t\t\t\t{k} = "rbxassetid://{maps[g][k]}",\n' for k in KINDS) + "\t\t\t},\n" for g in GROUPS)
    entry = f'\t[{LOOK}] = {{\n\t\tname = "{name}",\n\t\tmaps = {{\n{looks}\t\t}},\n\t\tmeshes = ids(DRAGON2_MESHES),\n\t\tturn = 180,\n\t}} :: BossModel,\n'
    # по порядку номеров: соседние записи добавляют и другие чаты
    later = [m for m in re.finditer(r"\n\t\[(\d+)\] = {", text) if int(m.group(1)) > LOOK]
    at = later[0].start() + 1 if later else text.rindex("})")
    with open(MODELS, "w", encoding="utf-8", newline="") as f:
        f.write(text[:at] + entry + text[at:])
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "scripts", "make_looks.py")], check=True)
    print(f"BossModels[{LOOK}] «{name}»: мешей {len(meshes)}, карт {len(GROUPS) * len(KINDS)}")


if __name__ == "__main__":
    main()
