"""Привязка пилота П0 (D78): загруженные меши и карты трёх монстров → Config/ItemModels и шаблоны Server/Looks.

Вход — только assets/models/monsters/pilot/pilot_ids.json (ID Open Cloud: меши частей с размерами, карты цвета и
нормалей). Скелеты уже в Config/CreatureRigs (scripts/creature_rigs_to_luau.py — запускать раньше: размер model()
и проверка частей берутся оттуда и из Config/Items). Порядок:
  1) проверки: ни одного запрещённого ID (check_project.py), 60 MeshId разные и не совпадают с картами, части каждого
     монстра = видимые части скелета (у Скорпиона стороны L/R — как в клипах: меш части модели с другой буквой,
     creature_rigs_to_luau.model_name), размер меша = размер части скелета;
  2) карты → scripts/bind_maps.py (строка <id> = model(color, normal, V(размер)));
  3) из CREATURE_MESHES убираются ВСЕ прежние строки <id>_* этих монстров (старые части — LegFL, Cork, Tongue… —
     иначе остались бы и грузились при каждом старте сервера);
  4) меши частей → scripts/bind_meshes.py (без --creature-turn: поворот 180° у всех существ, как у этих мешей);
  5) scripts/make_looks.py — шаблоны Looks/<id>.
--dry-run — только проверки и что будет сделано. Запуск: python scripts/pilot_bind.py [--dry-run]
"""

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bind_meshes import creature_parts  # noqa: E402
from creature_rigs_to_luau import model_name  # noqa: E402

IDS = os.path.join(ROOT, "assets", "models", "monsters", "pilot", "pilot_ids.json")
RIGS = os.path.join(ROOT, "src", "shared", "Config", "CreatureRigs.luau")
MODELS = os.path.join(ROOT, "src", "shared", "Config", "ItemModels.luau")
SIZE_EPS = 0.002


def rig_sizes(item_id):
    """Размеры частей скелета <item_id> из Config/CreatureRigs: {часть: (x, y, z)}."""
    text = open(RIGS, encoding="utf-8").read()
    m = re.search(r"^\t%s = \{\n(.*?)^\t\},$" % item_id, text, re.S | re.M)
    if not m:
        raise SystemExit(f"{item_id}: нет скелета в CreatureRigs")
    out = {}
    for part, size in re.findall(r"^\t\t\t(\w+) = \{ .*?size = V\(([^)]*)\)", m.group(1), re.M):
        out[part] = tuple(float(c) for c in size.split(","))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dry = "--dry-run" in sys.argv
    data = json.load(open(IDS, encoding="utf-8"))
    check = open(os.path.join(ROOT, "scripts", "check_project.py"), encoding="utf-8").read()
    forbidden = set(re.findall(r'"(\d+)":', re.search(r"FORBIDDEN_IDS = \{([^}]*)\}", check).group(1)))
    meshes = [p["mesh"] for parts in data["meshes"].values() for p in parts.values()]
    maps = [m[k] for m in data["maps"].values() for k in ("color", "normal")]
    models = list(data["models"].values())
    bad = sorted(set(meshes + maps + models) & forbidden)
    if bad:
        raise SystemExit(f"запрещённые ID: {bad}")
    if len(set(meshes)) != len(meshes) or set(meshes) & set(maps):
        raise SystemExit("MeshId повторяются или совпадают с картами")
    visible = creature_parts()
    mesh_ids = {}
    for item_id, parts in data["meshes"].items():
        skeleton = visible.get(item_id)
        if not skeleton:
            raise SystemExit(f"{item_id}: нет видимых частей в CreatureRigs (сначала creature_rigs_to_luau.py)")
        if {model_name(item_id, p) for p in parts} != skeleton:
            raise SystemExit(f"{item_id}: части мешей ≠ части скелета")
        sizes = rig_sizes(item_id)
        for part, entry in parts.items():
            name = model_name(item_id, part)  # часть скелета, которой достаётся этот меш
            gap = max(abs(a - b) for a, b in zip(entry["size"], sizes[name]))
            if gap > SIZE_EPS:
                raise SystemExit(f"{item_id}.{name}: меш {entry['size']} ≠ часть {sizes[name]}")
            mesh_ids[f"Art_{item_id}_{name}"] = entry["mesh"]
    print(f"проверки: монстров {len(data['meshes'])}, мешей {len(mesh_ids)}, карт {len(maps)} — ок")

    text = open(MODELS, encoding="utf-8").read()
    pattern = re.compile(r"^\t(%s)_\w+ = \d+,\n" % "|".join(data["meshes"]), re.M)
    old = pattern.findall(text)
    print(f"прежних строк частей этих монстров в CREATURE_MESHES: {len(old)} — будут убраны")
    if dry:
        print("--dry-run: ничего не записано")
        return
    open(MODELS, "w", encoding="utf-8", newline="\n").write(pattern.sub("", text))

    with tempfile.TemporaryDirectory() as tmp:
        maps_json = os.path.join(tmp, "maps.json")
        meshes_json = os.path.join(tmp, "meshes.json")
        json.dump({i: {"color": m["color"], "normal": m["normal"]} for i, m in data["maps"].items()},
                  open(maps_json, "w", encoding="utf-8"))
        json.dump(mesh_ids, open(meshes_json, "w", encoding="utf-8"))
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        for args in (["bind_maps.py", maps_json], ["bind_meshes.py", meshes_json], ["make_looks.py"]):
            r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", args[0]), *args[1:]], env=env,
                               capture_output=True, text=True, encoding="utf-8")
            print(f"{args[0]}: {(r.stdout + r.stderr).strip()}")
            if r.returncode:
                raise SystemExit(f"{args[0]} упал")

    text = open(MODELS, encoding="utf-8").read()
    bound = set(re.findall(r"^\t((?:%s)_\w+) = \d+,$" % "|".join(data["meshes"]), text, re.M))
    want = {f"{k[4:]}" for k in mesh_ids}
    if bound != want:
        raise SystemExit(f"после привязки строки частей не совпали: лишние {sorted(bound - want)}, "
                         f"нет {sorted(want - bound)}")
    print(f"PILOT_BIND_OK: строк частей {len(bound)} (было {len(old)})")


if __name__ == "__main__":
    main()
