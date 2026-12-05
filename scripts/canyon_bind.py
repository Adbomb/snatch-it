"""Привязка мешей каньонов зон 1–4 (LEVELS_VIDEO_SPEC §8) в src/server/World/CanyonMeshes.luau.
Стены: манифест Blender (assets/models/canyon/canyon_walls.json: роль, цвет, вариант материала, центр габарита) +
загруженные MeshId (assets/models/canyon/canyon_ids.json, «walls») → CanyonMeshes.Walls (метки «-- walls:begin/end»).
Центр манифеста — от входа в зону (z 0 … −48); у CanyonMeshes начало — середина зоны, поэтому z + 24.
Растения: canyon_plants.json (модели, части, place — расстановка по зонам) + MeshId частей («plants») →
CanyonMeshes.Plants (модель → роль → меш), PlantPlaces (зона → места) и PlantBricks (зона → построители Part-версии,
которые остаются блоками: у их моделей в манифесте preview — меша нет) — метки «-- plants:begin/end».
Запуск: python scripts/canyon_bind.py [--check] (--check — только сравнить, без записи; код выхода 1 — расходится).
"""

import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WALLS = os.path.join(ROOT, "assets", "models", "canyon", "canyon_walls.json")
PLANTS = os.path.join(ROOT, "assets", "models", "canyon", "canyon_plants.json")
IDS = os.path.join(ROOT, "assets", "models", "canyon", "canyon_ids.json")
LUAU = os.path.join(ROOT, "src", "server", "World", "CanyonMeshes.luau")
HALF = 24  # половина длины зоны (MapLayout.ZoneSize 48)


def num(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def table():
    manifest = json.load(open(WALLS, encoding="utf-8"))["meshes"]
    ids = json.load(open(IDS, encoding="utf-8"))["walls"]
    zones = {}
    for m in manifest:
        ref = ids.get(m["name"])
        if not ref:
            raise SystemExit(f"{m['name']}: нет MeshId в canyon_ids.json")
        x, y, z = m["center"]
        zones.setdefault(m["zone"], []).append(
            f'\t\t{m["role"]} = {{ id = "{ref["mesh"]}", center = Vector3.new({num(x)}, {num(y)}, {num(z + HALF)}), '
            f'color = "{m["color"]}", variant = "{m["variant"]}" }},'
        )
    lines = ["-- walls:begin (scripts/canyon_bind.py — не править руками)", "CanyonMeshes.Walls = {"]
    for zone in sorted(zones):
        lines.append(f"\t[{zone}] = {{")
        lines += sorted(zones[zone])
        lines.append("\t},")
    lines.append("} :: { [number]: { [string]: MeshRef } }")
    lines.append("-- walls:end")
    return "\n".join(lines)


# Модели листа (preview, без меша) → построитель Part-версии (World/Models/CanyonPlants), который остаётся блоками.
PREVIEW_BUILDERS = {"MesaBig": "Mesa", "MesaSmall": "Mesa"}


def plants_table():
    man = json.load(open(PLANTS, encoding="utf-8"))
    ids = json.load(open(IDS, encoding="utf-8")).get("plants", {})
    lines = ["-- plants:begin (scripts/canyon_bind.py — не править руками)", "CanyonMeshes.Plants = {"]
    meshed = set()
    for m in sorted(man["models"], key=lambda m: m["model"]):
        if m["preview"]:
            continue
        lines.append(f'\t{m["model"]} = {{')
        for part in sorted(m["parts"], key=lambda p: p["role"]):
            ref = ids.get(part["name"])
            if not ref:
                raise SystemExit(f"{part['name']}: нет MeshId в canyon_ids.json (plants)")
            x, y, z = part["center"]
            h = part["size"][1]
            lines.append(
                f'\t\t{part["role"]} = {{ id = "{ref["mesh"]}", center = Vector3.new({num(x)}, {num(y)}, {num(z)}), '
                f'color = "{part["color"]}", variant = "{part["variant"]}", height = {num(h)} }},'
            )
        lines.append("\t},")
        meshed.add(m["model"])
    lines.append("} :: { [string]: { [string]: MeshRef } }")
    lines.append("")
    lines.append("CanyonMeshes.PlantPlaces = {")
    bricks = {}
    for zone in sorted(man["place"], key=int):
        lines.append(f"\t[{int(zone)}] = {{")
        for pl in man["place"][zone]:
            if pl["model"] in PREVIEW_BUILDERS:
                bricks.setdefault(int(zone), set()).add(PREVIEW_BUILDERS[pl["model"]])
                continue
            if pl["model"] not in meshed:
                raise SystemExit(f"зона {zone}: {pl['model']} — нет модели в манифесте")
            lines.append(
                f'\t\t{{ model = "{pl["model"]}", at = Vector3.new({num(pl["x"])}, {num(pl["y"])}, {num(pl["z"])}), '
                f'turn = {num(pl["turn"] % 360)}'
                + (f', scale = {num(pl["scale"])}' if pl.get("scale", 1) != 1 else "")
                + " },"
            )
        lines.append("\t},")
    lines.append("} :: { [number]: { PlantPlace } }")
    lines.append("")
    lines.append("CanyonMeshes.PlantBricks = {")
    for zone in sorted(bricks):
        lines.append(f"\t[{zone}] = {{ " + ", ".join(f"{b} = true" for b in sorted(bricks[zone])) + " },")
    lines.append("} :: { [number]: { [string]: boolean } }")
    lines.append("-- plants:end")
    return "\n".join(lines)


def main():
    text = open(LUAU, encoding="utf-8").read()
    new = re.sub(r"-- walls:begin.*?-- walls:end", lambda _: table(), text, flags=re.S)
    if "-- plants:begin" not in new:
        raise SystemExit("в CanyonMeshes.luau нет меток plants:begin / plants:end")
    new = re.sub(r"-- plants:begin.*?-- plants:end", lambda _: plants_table(), new, flags=re.S)
    # формат — как у StyLua (иначе --check расходился бы после форматирования файла)
    new = subprocess.run(["stylua", "-"], input=new, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    if new == text and "-- walls:begin" not in text:
        raise SystemExit("в CanyonMeshes.luau нет меток walls:begin / walls:end")
    if "--check" in sys.argv:
        print("совпадает" if new == text else "расходится")
        return 0 if new == text else 1
    open(LUAU, "w", encoding="utf-8", newline="\n").write(new)
    print("CanyonMeshes.Walls и Plants: записано")
    return 0


if __name__ == "__main__":
    sys.exit(main())
