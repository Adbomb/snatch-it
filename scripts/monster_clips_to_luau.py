"""Клипы монстров D78 (пилот П0, Свалка) → src/shared/Config/MonsterClips/<ID>/ (init.luau + модуль на клип).

Вход — assets/models/monsters/<набор>/<ID>.anim.json (наборы SETS: pilot, junk; модели папки, у которых есть строка
в Config/Items — остальные ещё не в игре и пропускаются; scripts/blender/pilot_prod/clips.py): idle / run / walk / struggle,
кадры [x, y, z, qx, qy, qz, qw] — Transform Motor6D в осях Roblox, система сустава в покое без поворота в точке
rest.pivots. Формат модулей — как у клипов боссов (Config/Boss5YetiClips): data по кадрам, части по Order, кватернион
и сдвиг у частей из moved; разбирает Shared/BossClips.Get. Order и точки вращения скелета (Config/CreatureRigs) берёт
scripts/creature_rigs_to_luau.py из того же anim.json — данные клипов не пересчитываются.
Зависит от scripts/boss4_to_luau.py (num, quat_canon, lua_str, write, LIMIT).
Запуск: python scripts/monster_clips_to_luau.py
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss4_to_luau import LIMIT, lua_str, num, quat_canon, write  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONSTERS_DIR = os.path.join(ROOT, "assets", "models", "monsters")
OUT = os.path.join(ROOT, "src", "shared", "Config", "MonsterClips")
ITEMS = os.path.join(ROOT, "src", "shared", "Config", "Items.luau")  # есть строка "<ID>" — существо в игре
SETS = ("pilot", "junk", "flea", "d99", "d107")  # наборы монстров: пилот П0, Свалка, Барахолка (Э3), D99, D107 — папки assets/models/monsters/<набор>/
MODULE = {"idle": "Idle", "run": "Run", "walk": "Walk", "struggle": "Struggle"}
MOVED_EPS = 5e-4  # сдвиг меньше — часть только поворачивается


def monsters():
    """[(набор, ID)] — <ID>.anim.json наборов SETS (ID по алфавиту внутри набора), только существа со строкой в
    Config/Items: модель следующей пачки без чисел дохода в игру не входит, и клипов без скелета CreatureRigs нет."""
    items = open(ITEMS, encoding="utf-8").read()
    out = []
    for kit in SETS:
        folder = os.path.join(MONSTERS_DIR, kit)
        ids = sorted(f[: -len(".anim.json")] for f in os.listdir(folder) if f.endswith(".anim.json"))
        assert ids, f"{kit}: нет ни одного .anim.json в {folder}"
        skipped = [cid for cid in ids if not re.search(r'"%s"' % re.escape(cid), items)]
        if skipped:
            print(f"{kit}: без строки Items (не в игре) — пропущены: {', '.join(skipped)}")
        out += [(kit, cid) for cid in ids if cid not in skipped]
    return out


def clip_module(kit, cid, name, clip, order, fps):
    frames = clip["frames"]
    assert clip["loop"], f"{cid}/{name}: ожидался цикл"
    assert len(frames) == round(clip["duration"] * fps), f"{cid}/{name}: кадров {len(frames)} ≠ длительность × {fps}"
    assert all(len(f) == len(order) for f in frames), f"{cid}/{name}: частей в кадре ≠ order"
    moved = [p for i, p in enumerate(order) if any(max(abs(c) for c in f[i][:3]) > MOVED_EPS for f in frames)]
    data = []
    for f in frames:
        for i, part in enumerate(order):
            x, y, z, qx, qy, qz, qw = f[i]
            data += [num(c, 4) for c in quat_canon((qx, qy, qz, qw))]
            if part in moved:
                data += [num(x, 3), num(y, 3), num(z, 3)]
    per = len(order) * 4 + len(moved) * 3
    rows = ["\t\t" + ", ".join(data[i:i + per]) + "," for i in range(0, len(data), per)]
    events = ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in clip["events"].items())
    speed = clip.get("ground_speed")
    text = "\n".join([
        f"-- Клип «{clip['title']}» монстра {cid} (D78, Config/CreatureRigs). Сгенерировано scripts/monster_clips_to_luau.py",
        f"-- из assets/models/monsters/{kit}/{cid}.anim.json — руками не править. data: по кадрам, в каждом — части по",
        "-- Order: кватернион qx, qy, qz, qw, а у частей из moved ещё сдвиг x, y, z — Transform сустава; groundSpeed —",
        "-- скорость опоры клипа, стад/с (у шага и бега; стопы не скользят при этой скорости). Ни от чего не зависит.",
        "",
        "return {",
        f"\tname = {lua_str(name)},",
        f"\ttitle = {lua_str(clip['title'])},",
        f"\tduration = {num(clip['duration'], 4)},",
        "\tloop = true,",
        f"\tfps = {num(fps, 3)},",
        f"\tframes = {len(frames)},",
        f"\tgroundSpeed = {num(speed, 4) if speed else 'nil'},",
        f"\tevents = {{ {events} }},",
        "\tmoved = { " + ", ".join(lua_str(p) for p in moved) + " },",
        "\tdata = {",
        *rows,
        "\t},",
        "}",
        "",
    ])
    assert len(text) < LIMIT, f"{cid}/{name}: {len(text)} знаков — больше предела модуля"
    return text, moved


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for kit, cid in monsters():
        anim = json.load(open(os.path.join(MONSTERS_DIR, kit, f"{cid}.anim.json"), encoding="utf-8"))
        order, fps = anim["order"], anim["fps"]
        assert set(anim["clips"]) == set(MODULE), f"{cid}: клипы {sorted(anim['clips'])}"
        seen = set()
        for part in order:  # родитель раньше ребёнка (ItemFactory.buildCreature собирает по Order)
            parent = anim["parents"][part]
            assert parent is None or parent in seen, f"{cid}: {part} раньше родителя {parent}"
            seen.add(part)
        folder = os.path.join(OUT, cid)
        os.makedirs(folder, exist_ok=True)
        for name, mod in MODULE.items():
            text, moved = clip_module(kit, cid, name, anim["clips"][name], order, fps)
            write(os.path.join(folder, mod + ".luau"), text)
            print(f"{cid:18s} {name:9s} кадров {len(anim['clips'][name]['frames']):3d}, со сдвигом {len(moved):2d}, "
                  f"{len(text):6d} знаков")
        loaders = "\n".join(f"\t{n} = function()\n\t\treturn require(script.{m})\n\tend," for n, m in MODULE.items())
        write(os.path.join(folder, "init.luau"), "\n".join([
            f"-- Клипы монстра {cid} (D78): имя → данные клипа (модуль загружается при первом обращении). Сгенерировано",
            "-- scripts/monster_clips_to_luau.py — руками не править. Проигрыватель — Shared/BossClips (через CreatureAnim).",
            "-- Ни от чего не зависит.",
            "",
            "local loaders = {",
            loaders,
            "}",
            "",
            "local Clips = {}",
            "",
            "Clips.Names = { " + ", ".join(lua_str(n) for n in MODULE) + " }",
            "",
            "-- Данные клипа name (nil — такого клипа нет).",
            "function Clips.Load(name: string): any",
            "\tlocal load = loaders[name]",
            "\treturn if load then load() else nil",
            "end",
            "",
            "return Clips",
            "",
        ]))
    print("MONSTER_CLIPS_OK")


if __name__ == "__main__":
    main()
