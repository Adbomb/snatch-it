"""Привязка мешей каньонов зон 1–4 (LEVELS_VIDEO_SPEC §8) в src/server/World/CanyonMeshes.luau.
Стены: манифест Blender (assets/models/canyon/canyon_walls.json: роль, цвет, вариант материала, центр габарита) +
загруженные MeshId (assets/models/canyon/canyon_ids.json, «walls») → CanyonMeshes.Walls (метки «-- walls:begin/end»).
Центр манифеста — от входа в зону (z 0 … −48); у CanyonMeshes начало — середина зоны, поэтому z + 24.
Куски 1…2 зон 1–4 (D88 п.2, piece в манифесте) — CanyonMeshes.WallPieces (зона → кусок → роль → меш) в тех же метках.
Растения: canyon_plants.json (модели, части, place — расстановка по зонам) + MeshId частей («plants») →
CanyonMeshes.Plants (модель → роль → меш), PlantPlaces (зона → места) и PlantBricks (зона → построители Part-версии,
которые остаются блоками: у их моделей в манифесте preview — меша нет) — метки «-- plants:begin/end».
Куски зон 5–12 (D88 п.2): canyon_pieces.json (scripts/blender/canyon_pieces.py: меш на цвет куска, центр в координатах
куска; коробки столкновений растений) + MeshId («pieces») → CanyonMeshes.Pieces (зона → кусок 0…2 → роль → меш) и
PieceCollide (зона → кусок → коробки) — метки «-- pieces:begin/end». Без MeshId (до загрузки) id пустой: зона строится
Part-версией.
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
PIECES = os.path.join(ROOT, "assets", "models", "canyon", "canyon_pieces.json")
LUAU = os.path.join(ROOT, "src", "server", "World", "CanyonMeshes.luau")
HALF = 24  # половина длины зоны (MapLayout.ZoneSize 48)


def num(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def table():
    manifest = json.load(open(WALLS, encoding="utf-8"))["meshes"]
    ids = json.load(open(IDS, encoding="utf-8"))["walls"]
    zones = {}
    pieces = {}  # D88 п.2: куски 1…2 зоны — своя раскладка (до загрузки id пустой: кусок берёт меши куска 0)
    for m in manifest:
        k = m.get("piece", 0)
        ref = ids.get(m["name"])
        if not ref and k == 0:
            raise SystemExit(f"{m['name']}: нет MeshId в canyon_ids.json")
        x, y, z = m["center"]
        line = (
            f'{m["role"]} = {{ id = "{ref["mesh"] if ref else ""}", '
            f"center = Vector3.new({num(x)}, {num(y)}, {num(z + HALF)}), "
            f'color = "{m["color"]}", variant = "{m["variant"]}" }},'
        )
        if k == 0:
            zones.setdefault(m["zone"], []).append("\t\t" + line)
        else:
            pieces.setdefault(m["zone"], {}).setdefault(k, []).append("\t\t\t" + line)
    lines = ["-- walls:begin (scripts/canyon_bind.py — не править руками)", "CanyonMeshes.Walls = {"]
    for zone in sorted(zones):
        lines.append(f"\t[{zone}] = {{")
        lines += sorted(zones[zone])
        lines.append("\t},")
    lines.append("} :: { [number]: { [string]: MeshRef } }")
    lines.append("")
    lines.append("CanyonMeshes.WallPieces = {")
    for zone in sorted(pieces):
        lines.append(f"\t[{zone}] = {{")
        for k in sorted(pieces[zone]):
            lines.append(f"\t\t[{k}] = {{")
            lines += sorted(pieces[zone][k])
            lines.append("\t\t},")
        lines.append("\t},")
    lines.append("} :: { [number]: { [number]: { [string]: MeshRef } } }")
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


def v3(v):
    return f"Vector3.new({num(v[0])}, {num(v[1])}, {num(v[2])})"


def pieces_table():
    head = ["-- pieces:begin (scripts/canyon_bind.py — не править руками)", "CanyonMeshes.Pieces = {"]
    tail_pieces = "} :: { [number]: { [number]: { [string]: MeshRef } } }"
    tail_collide = "} :: { [number]: { [number]: { Box } } }"
    if not os.path.exists(PIECES):
        return "\n".join(head + [tail_pieces, "", "CanyonMeshes.PieceCollide = {", tail_collide, "-- pieces:end"])
    man = json.load(open(PIECES, encoding="utf-8"))
    ids = json.load(open(IDS, encoding="utf-8")).get("pieces", {})
    lines = list(head)
    zones = {}
    for m in man["meshes"]:
        zones.setdefault(m["zone"], {}).setdefault(m["piece"], []).append(m)
    for zone in sorted(zones):
        lines.append(f"\t[{zone}] = {{")
        for k in sorted(zones[zone]):
            lines.append(f"\t\t[{k}] = {{")
            for m in sorted(zones[zone][k], key=lambda m: m["role"]):
                ref = ids.get(m["name"], {}).get("mesh", "")
                variant = f', variant = "{m["variant"]}"' if m.get("variant") else ""
                material = f', material = "{m["material"]}"' if m.get("material", "Plastic") != "Plastic" else ""
                lines.append(
                    f'\t\t\t{m["role"]} = {{ id = "{ref}", center = {v3(m["center"])}, '
                    f'color = "{m["color"]}"{variant}{material} }},'
                )
            lines.append("\t\t},")
        lines.append("\t},")
    lines += [tail_pieces, "", "CanyonMeshes.PieceCollide = {"]
    by_zone = {}
    for key, boxes in man["collide"].items():
        zone, k = (int(x) for x in key.split("_"))
        by_zone.setdefault(zone, {})[k] = boxes
    for zone in sorted(by_zone):
        lines.append(f"\t[{zone}] = {{")
        for k in sorted(by_zone[zone]):
            lines.append(f"\t\t[{k}] = {{")
            for b in by_zone[zone][k]:
                lines.append(f'\t\t\t{{ center = {v3(b["center"])}, size = {v3(b["size"])} }},')
            lines.append("\t\t},")
        lines.append("\t},")
    lines += [tail_collide, "-- pieces:end"]
    return "\n".join(lines)


def main():
    text = open(LUAU, encoding="utf-8").read()
    new = re.sub(r"-- walls:begin.*?-- walls:end", lambda _: table(), text, flags=re.S)
    if "-- plants:begin" not in new:
        raise SystemExit("в CanyonMeshes.luau нет меток plants:begin / plants:end")
    new = re.sub(r"-- plants:begin.*?-- plants:end", lambda _: plants_table(), new, flags=re.S)
    if "-- pieces:begin" not in new:
        raise SystemExit("в CanyonMeshes.luau нет меток pieces:begin / pieces:end")
    new = re.sub(r"-- pieces:begin.*?-- pieces:end", lambda _: pieces_table(), new, flags=re.S)
    # формат — как у StyLua (иначе --check расходился бы после форматирования файла)
    new = subprocess.run(["stylua", "-"], input=new, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    if new == text and "-- walls:begin" not in text:
        raise SystemExit("в CanyonMeshes.luau нет меток walls:begin / walls:end")
    if "--check" in sys.argv:
        print("совпадает" if new == text else "расходится")
        return 0 if new == text else 1
    open(LUAU, "w", encoding="utf-8", newline="\n").write(new)
    print("CanyonMeshes.Walls, Plants и Pieces: записано")
    return 0


if __name__ == "__main__":
    sys.exit(main())
