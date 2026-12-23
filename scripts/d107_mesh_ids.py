"""Номера и размеры загруженных мешей D107 → assets/models/monsters/d107/d107_ids.json (разделы models, meshes, lids).

Вход — ответ scripts/studio/d107_mesh_ids.luau (Studio, Edit) целиком: файл или стандартный ввод. Ничего не угадывает:
любое расхождение — отказ, файл не трогается. Сверяет:
- контрольную сумму ответа (ошибка копирования);
- модель — есть <имя>.fbx в assets/models/monsters/d107; в модели тела — детали только этого лица (Art_<лицо>_<часть>);
- набор частей и размеры (до 0.01) — с <лицо>.rig.json, у век — с <ID>_Lids.json; лицо из двух файлов (<лицо>_body) —
  оба в одном ответе;
- номера — есть у каждой детали, не запрещённые (check_project.FORBIDDEN_IDS), один меш — у одной части;
- прежнюю запись: другая — отказ; заменить намеренно (перезаливка) — --replace.
Без --write только сверяет и говорит, что новое, а что совпадает. Дальше — scripts/d107_trial_bind.py.
Запуск: python scripts/d107_mesh_ids.py [ответ.txt] [--write] [--replace]
"""

import json
import os
import re
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "models", "monsters", "d107")
IDS = os.path.join(SRC, "d107_ids.json")
SIZE_EPS = 0.01
ROUND_EPS = 0.00015  # прежняя запись та же, если размер разошёлся не больше чем на 0.0001


def fail(text):
    raise SystemExit("ОТКАЗ: " + text)


def load(name):
    path = os.path.join(SRC, name)
    if not os.path.exists(path):
        fail(f"нет файла {name}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse(text):
    """Ответ Studio → {модель: (ID, [(лицо, часть, меш, размер)])}."""
    text = "\n".join(line.strip() for line in text.strip().splitlines())
    body, _, tail = text.rpartition("\nsum ")
    if not body or not tail.isdigit() or zlib.adler32(body.encode()) != int(tail):
        fail("сумма не сходится — ответ Studio скопирован не целиком или с ошибкой")
    models, rows = {}, None
    for line in body.split("\n"):
        w = line.split()
        if w[0] == "model":
            rows = []
            models[w[1]] = (int(w[2]), rows)
            continue
        m = re.fullmatch(r"Art_([A-Za-z0-9]+)_(\w+)", w[0])
        if not m or len(w) != 5 or not w[1].isdigit():
            fail(f"непонятная деталь: {line}")
        rows.append((m[1], m[2], int(w[1]), [round(float(v), 4) for v in w[2:]]))
    return models


def expected(face, is_lids):
    if is_lids:
        faces = load(f"{face.removesuffix('Stern')}_Lids.json")["faces"]
        return {n: p["size"] for n, p in faces.get(face, {}).items()}
    k = load("d107_ids.json").get("mesh_scale", {}).get(face, 1)  # загруженный меш мельче скелета: игра растягивает его сама
    return {n: [v / k for v in p["size"]] for n, p in load(f"{face}.rig.json")["parts"].items() if not p.get("hidden")}


def same(old, new):
    """Запись та же: номера равны, размеры — с точностью до округления."""
    if not isinstance(old, dict):
        return old == new
    return set(old) == set(new) and all(
        old[n]["mesh"] == new[n]["mesh"] and max(abs(a - b) for a, b in zip(old[n]["size"], new[n]["size"])) < ROUND_EPS
        for n in new)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    write, replace = "--write" in sys.argv, "--replace" in sys.argv
    text = open(files[0], encoding="utf-8").read() if files else sys.stdin.read()
    with open(os.path.join(ROOT, "scripts", "check_project.py"), encoding="utf-8") as f:
        banned = set(re.findall(r"\d{9,}", re.search(r"FORBIDDEN_IDS = \{(.*?)\}", f.read(), re.S).group(1)))
    with open(IDS, encoding="utf-8") as f:
        ids = json.load(f)

    news = {False: {}, True: {}}  # веки? → {лицо: {часть: {mesh, size}}}
    status, clash = {"новое": 0, "совпадает": 0}, []

    def put(where, key, value, label):
        old = where.get(key)
        if old and same(old, value):
            status["совпадает"] += 1
            return
        if old:
            diff = [n for n in value if old.get(n) != value[n]] if isinstance(value, dict) else [f"{old} → {value}"]
            clash.append(f"{label}: {', '.join(diff)}")
        status["новое"] += 1
        where[key] = value

    for name, (model, rows) in parse(text).items():
        is_lids = "_Lids" in name
        if not os.path.exists(os.path.join(SRC, f"{name}.fbx")):
            fail(f"нет файла {name}.fbx")
        if str(model) in banned:
            fail(f"{name}: запрещённый ID {model}")
        if not rows:
            fail(f"{name}: в модели {model} нет мешей")
        for face, part, mesh, size in rows:
            if not is_lids and face != name.removesuffix("_body"):
                fail(f"{name}: в модели {model} деталь чужого лица — {face}/{part}")
            if part in news[is_lids].setdefault(face, {}):
                fail(f"{face}/{part}: деталь встретилась дважды")
            news[is_lids][face][part] = {"mesh": mesh, "size": size}
        put(ids["lids"]["models"] if is_lids else ids["models"], name.removesuffix("_Lids"), model, f"модель {name}")

    for is_lids, faces in news.items():
        for face, parts in faces.items():
            want = expected(face, is_lids)
            if set(want) != set(parts):
                fail(f"{face}: части в модели и в скелете разные: {sorted(set(want) ^ set(parts))}")
            for part, m in parts.items():
                if max(abs(a - b) for a, b in zip(want[part], m["size"])) > SIZE_EPS:
                    fail(f"{face}/{part}: размер меша {m['size']}, а в скелете {want[part]}")
            put((ids["lids"] if is_lids else ids)["meshes"], face, dict(sorted(parts.items())), face)
            print(f"{face}: {'веки' if is_lids else 'части'} — {len(parts)}, набор и размеры сходятся")

    seen = {}
    for section, tag in ((ids["meshes"], ""), (ids["lids"]["meshes"], "веки ")):
        for face, parts in section.items():
            for part, m in parts.items():
                if str(m["mesh"]) in banned:
                    fail(f"{face}/{part}: запрещённый ID {m['mesh']}")
                if m["mesh"] in seen:
                    fail(f"{tag}{face}/{part}: меш {m['mesh']} уже у {seen[m['mesh']]}")
                seen[m["mesh"]] = f"{tag}{face}/{part}"
    if clash and not replace:
        fail("прежняя запись другая (намеренно — --replace):\n  " + "\n  ".join(clash))

    print(f"записей: новых {status['новое']}, совпадает {status['совпадает']}")
    if write:
        with open(IDS, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(ids, ensure_ascii=False, indent=1) + "\n")
        print("записано:", os.path.relpath(IDS, ROOT))
    else:
        print("только сверка; записать — --write")


if __name__ == "__main__":
    main()
