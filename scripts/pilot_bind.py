"""Привязка монстров D78 (пилот П0, Свалка…): загруженные меши и карты набора → Config/ItemModels и шаблоны
Server/Looks.

Вход — только assets/models/monsters/<набор>/<набор>_ids.json (--set pilot по умолчанию, --set junk — Свалка; ID Open
Cloud: меши частей с размерами, карты цвета и нормалей). Скелеты уже в Config/CreatureRigs
(scripts/creature_rigs_to_luau.py — запускать раньше: размер model() и проверка частей берутся оттуда и из
Config/Items). Порядок:
  1) проверки: ни одного запрещённого ID (check_project.py), MeshId разные и не совпадают с картами; монстр без
     скелета в CreatureRigs (нет строки Items — пачка ждёт чисел дохода) пропускается с сообщением; части каждого
     монстра = видимые части скелета (у Скорпиона стороны L/R — как в клипах: меш части модели с другой буквой,
     creature_rigs_to_luau.model_name), размер меша = размер части скелета;
  2) карты → scripts/bind_maps.py (строка <id> = model(color, normal, V(размер)));
  3) из CREATURE_MESHES убираются ВСЕ прежние строки <id>_* этих монстров (старые части — LegFL, Cork, Tongue… —
     иначе остались бы и грузились при каждом старте сервера);
  4) меши частей → scripts/bind_meshes.py (без --creature-turn: поворот 180° у всех существ, как у этих мешей);
  5) scripts/make_looks.py — шаблоны Looks/<id>.
--dry-run — только проверки и что будет сделано. Запуск: python scripts/pilot_bind.py [--set junk] [--dry-run]

Режим удаления (D81: 20 чудес света уходят из игры): python scripts/pilot_bind.py --remove <ID ...> [--dry-run] —
убирает из Config/ItemModels строки <ID> = model(…) (карты), <ID> = … в MESHES и <ID>_<Часть> в CREATURE_MESHES и
удаляет файлы src/server/Looks/<ID>.model.json по одному (папку не трогает: её держит Rojo). Предмет сначала убирается
из Config/Items — иначе отказ (без модели он стал бы заготовкой).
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

MONSTERS = os.path.join(ROOT, "assets", "models", "monsters")
ITEMS = os.path.join(ROOT, "src", "shared", "Config", "Items.luau")
LOOKS = os.path.join(ROOT, "src", "server", "Looks")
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


def remove(ids, dry):
    """Режим --remove: убрать предметы ids из Config/ItemModels и их шаблоны Looks (файлы по одному)."""
    items = open(ITEMS, encoding="utf-8").read()
    still = [i for i in ids if re.search(r'"%s"' % re.escape(i), items)]
    if still:
        raise SystemExit(f"сначала убрать из Config/Items: {still}")
    text = open(MODELS, encoding="utf-8").read()
    names = "|".join(re.escape(i) for i in ids)
    patterns = {
        "карты model()": re.compile(r"^\t(%s) = model\([^\n]*\),\n" % names, re.M),
        "MESHES": re.compile(r"^\t(%s) = \d+,\n" % names, re.M),
        "CREATURE_MESHES": re.compile(r"^\t(%s)_\w+ = \d+,\n" % names, re.M),
    }
    for what, pattern in patterns.items():
        found = pattern.findall(text)
        print(f"{what}: строк {len(found)}")
        text = pattern.sub("", text)
    looks = [os.path.join(LOOKS, f"{i}.model.json") for i in ids]
    looks = [path for path in looks if os.path.exists(path)]
    print(f"Looks: файлов {len(looks)}")
    left = re.findall(r"\b(%s)\b" % names, text)
    if left:
        raise SystemExit(f"в ItemModels остались упоминания: {sorted(set(left))}")
    if dry:
        print("--dry-run: ничего не записано")
        return
    open(MODELS, "w", encoding="utf-8", newline="\n").write(text)
    for path in looks:  # по одному файлу: папку Looks держит Rojo
        os.remove(path)
    print(f"REMOVE_OK: убрано предметов {len(ids)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dry = "--dry-run" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    if args and args[0] == "--remove":
        if len(args) < 2:
            raise SystemExit("--remove: нужен хотя бы один ID")
        remove(args[1:], dry)
        return
    kit = args[args.index("--set") + 1] if "--set" in args else "pilot"
    ids_path = os.path.join(MONSTERS, kit, f"{kit}_ids.json")
    if not os.path.exists(ids_path):
        raise SystemExit(f"нет {ids_path}")
    data = json.load(open(ids_path, encoding="utf-8"))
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
    # загружено, но скелета в CreatureRigs нет (нет строки Items — следующая пачка ждёт чисел дохода): не привязывается
    skipped = sorted(i for i in data["meshes"] if not visible.get(i))
    if skipped:
        print(f"без скелета в CreatureRigs (нет строки Items) — пропущены: {', '.join(skipped)}")
        data["meshes"] = {i: v for i, v in data["meshes"].items() if i not in skipped}
        data["maps"] = {i: v for i, v in data["maps"].items() if i not in skipped}
    if not data["meshes"]:
        raise SystemExit("ни одного монстра со скелетом в CreatureRigs (сначала creature_rigs_to_luau.py)")
    mesh_ids = {}
    for item_id, parts in data["meshes"].items():
        skeleton = visible[item_id]
        if {model_name(item_id, p) for p in parts} != skeleton:
            raise SystemExit(f"{item_id}: части мешей ≠ части скелета")
        sizes = rig_sizes(item_id)
        for part, entry in parts.items():
            name = model_name(item_id, part)  # часть скелета, которой достаётся этот меш
            gap = max(abs(a - b) for a, b in zip(entry["size"], sizes[name]))
            if gap > SIZE_EPS:
                raise SystemExit(f"{item_id}.{name}: меш {entry['size']} ≠ часть {sizes[name]}")
            mesh_ids[f"Art_{item_id}_{name}"] = entry["mesh"]
    print(f"проверки: монстров {len(data['meshes'])}, мешей {len(mesh_ids)}, карт {2 * len(data['maps'])} — ок")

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
    print(f"PILOT_BIND_OK ({kit}): строк частей {len(bound)} (было {len(old)})")


if __name__ == "__main__":
    main()
