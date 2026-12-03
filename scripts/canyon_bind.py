"""Привязка мешей стен каньонов зон 1–4 (LEVELS_VIDEO_SPEC §8): манифест Blender (assets/models/canyon/canyon_walls.json:
роль, цвет, вариант материала, центр габарита) + загруженные MeshId (assets/models/canyon/canyon_ids.json) →
таблица CanyonMeshes.Walls в src/server/World/CanyonMeshes.luau (между метками «-- walls:begin» и «-- walls:end»).
Центр манифеста — от входа в зону (z 0 … −48); у CanyonMeshes начало — середина зоны, поэтому z + 24.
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


def main():
    text = open(LUAU, encoding="utf-8").read()
    new = re.sub(r"-- walls:begin.*?-- walls:end", lambda _: table(), text, flags=re.S)
    # формат — как у StyLua (иначе --check расходился бы после форматирования файла)
    new = subprocess.run(["stylua", "-"], input=new, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    if new == text and "-- walls:begin" not in text:
        raise SystemExit("в CanyonMeshes.luau нет меток walls:begin / walls:end")
    if "--check" in sys.argv:
        print("совпадает" if new == text else "расходится")
        return 0 if new == text else 1
    open(LUAU, "w", encoding="utf-8", newline="\n").write(new)
    print("CanyonMeshes.Walls: записано")
    return 0


if __name__ == "__main__":
    sys.exit(main())
