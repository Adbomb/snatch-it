"""Бой с Junkyard Dog: clip.json черновика → модули Luau для игры.

Читает assets/models/Boss1_DogFight/clip.json (данные черновика, окончательные). Пишет в src/shared/Config/BossFight/:
  init.luau — склейки, метки, события, порядок столбцов и их масштабы; Part1…N.luau — ключи движения и дорожки эффектов:
  строки int16 (младший байт первым) в base64, не больше LIMIT знаков на модуль. Читает их Shared/BossFightClip.
Число в строке = int16 × масштаб столбца. Время ключа — кадр 1/60 с. Руками модули не править.
Запуск из корня репозитория, не во время Play: python scripts/boss_fight_to_luau.py [clip.json] [папка]
Модули переписываются на месте, удаляются только лишние Part: при работающем Rojo модуль не исчезает. Вид — как у StyLua.
"""

import base64
import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "src", "shared", "Config", "BossFight")
LIMIT = 190_000
WIDTH = 120  # ширина строки StyLua, табуляция — 4
SPACE = 0.005  # стадов в единице: ±163.8
TURN = 1 / 32767  # кватернион
DEGREE = 0.01
SHARE = 1 / 10_000
FX_EVERY = 4  # дорожки эффектов — каждые 4 кадра (15 в секунду), оба кадра склейки…
FX_ERROR = 0.02  # …и там, где ровный переход ошибся бы больше чем на 2% размаха столбца (начало вспышки, удар)

DOG = ["Head", "Jaw", "EarL", "EarR", "Tail", "FUpperL", "FLowerL", "FUpperR", "FLowerR",
       "BUpperL", "BLowerL", "BUpperR", "BLowerR"]
WORDS = {"and", "break", "do", "else", "elseif", "end", "false", "for", "function", "if", "in", "local", "nil", "not", "or",
         "repeat", "return", "then", "true", "until", "while"}
HERO = ["Torso", "Head", "UArmL", "FArmL", "UArmR", "FArmR", "ULegL", "LLegL", "ULegR", "LLegR"]


def field(k):
    return k if re.fullmatch(r"[A-Za-z_]\w*", k) and k not in WORDS else f"[{json.dumps(k)}]"


def lua(v):
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{field(k)} = {lua(x)}" for k, x in v.items()) + " }"
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua(x) for x in v) + " }"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return f"{v:.6g}" if isinstance(v, float) else str(v)


def entry(name, v, depth):
    """Строка таблицы «name = v,»: не влезла в WIDTH — каждый член с новой строки, как делает StyLua."""
    head = "\t" * depth + (f"{field(name)} = " if name else "")
    line = head + lua(v) + ","
    if len(line) + 3 * depth <= WIDTH or not isinstance(v, (dict, list, tuple)):
        return line + "\n"
    items = v.items() if isinstance(v, dict) else [(None, x) for x in v]
    return head + "{\n" + "".join(entry(k, x, depth + 1) for k, x in items) + "\t" * depth + "},\n"


def pack(rows, scales):
    out = bytearray()
    for row in rows:
        assert len(row) == len(scales), (len(row), len(scales))
        for x, k in zip(row, scales):
            n = round(x / k)
            assert -32768 <= n <= 32767, f"{x} не помещается: масштаб {k}"
            out += struct.pack("<h", n)
    return bytes(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    c = json.load(open(SRC, encoding="utf-8"))
    t = c["t"]
    # ── движение
    columns, scales = [], []

    def col(name, size, *kinds):
        columns.append([name, len(scales), size])
        scales.extend(kinds)

    col("time", 1, 1)
    col("torso", 7, *[SPACE] * 3, *[TURN] * 4)
    for n in DOG:
        col("dog" + n, 3, *[TURN] * 3)
    col("size", 1, SHARE)
    col("lid", 1, SHARE)
    col("hips", 7, *[SPACE] * 3, *[TURN] * 4)
    for n in HERO:
        col("hero" + n, 3, *[TURN] * 3)
    col("ball", 9, *[SPACE] * 3, *[TURN] * 4, SHARE, SHARE)
    col("camera", 8, *[SPACE] * 6, DEGREE, DEGREE)
    rows = []
    for i in range(len(t)):
        r = [t[i], *c["dog"]["torso"][i]]
        for n in DOG:
            r += c["dog"]["joints"][n][i][:3]
        r += [c["dog"]["size"][i], c["dog"]["lids"][i], *c["player"]["hips"][i]]
        for n in HERO:
            r += c["player"]["joints"][n][i][:3]
        rows.append(r + c["lovibum"][i] + c["camera"][i])
    blocks = {"Move": (pack(rows, scales), scales, [[k, a, n] for k, a, n in columns], len(rows))}
    # ── дорожки эффектов
    fx, cut = c["fx"], set()
    for k in c["cuts"] + c["jumps"]:
        cut |= {k, k - 1}

    def thin(ts, keys):
        last = len(ts) - 1

        def edge(i):  # край отрезка, где дорожка есть
            return i in (0, last) or ts[i + 1] - ts[i] > 2 or ts[i] - ts[i - 1] > 2

        kept = [i for i, a in enumerate(ts) if a % FX_EVERY == 0 or a in cut or edge(i)]
        limit = [max(abs(k[j]) for k in keys) * FX_ERROR for j in range(len(keys[0]))]
        out = [kept[0]]
        for b in kept[1:]:
            for i in range(out[-1] + 1, b):
                a = out[-1]
                u = (ts[i] - ts[a]) / (ts[b] - ts[a])
                if any(abs(keys[a][j] + (keys[b][j] - keys[a][j]) * u - keys[i][j]) > m for j, m in enumerate(limit)):
                    out.append(i)
            out.append(b)
        return [[ts[i], *keys[i]] for i in out]

    def rgb(h):
        return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]

    colors = {}
    sky = {n: [k[i] for k in fx["sky"]] for i, n in enumerate(fx["skyNames"])}  # hemi, sun — ход света сцены, bloom — доля свечения
    tracks = {"World": (["storm", "flash", "clock", "speed", "bloom", "hemi", "sun"], thin(fx["t"], list(
        zip(fx["storm"], fx["flash"], fx["clock"], fx["speed"], sky["bloom"], sky["hemi"], sky["sun"]))))}
    tracks["Vortex"] = (fx["vortexNames"], thin(fx["vortex"]["t"], fx["vortex"]["keys"]))
    tracks["Power"] = (fx["powerNames"], thin(fx["power"]["t"], fx["power"]["keys"]))
    tracks["Comic"] = (fx["comicNames"], thin(fx["comic"]["t"], fx["comic"]["keys"]))
    for n, tr in fx["lights"].items():
        tints = {k[4] for k in tr["keys"]}
        if len(tints) == 1:
            colors[n] = tints.pop()
            keys, names = [k[:4] + k[5:] for k in tr["keys"]], ["x", "y", "z", "power", "toX", "toY", "toZ"]
        else:
            keys, names = [k[:4] + rgb(k[4]) + k[5:] for k in tr["keys"]], ["x", "y", "z", "power", "r", "g", "b", "toX", "toY", "toZ"]
        tracks["Light" + n[0].upper() + n[1:]] = (names[:len(keys[0])], thin(tr["t"], keys))
    for n, (names, keys) in tracks.items():
        sc = [1] + [max(1e-6, max(abs(k[j]) for k in keys)) / 32700 for j in range(1, len(names) + 1)]
        blocks[n] = (pack(keys, sc), sc, [["time", 0, 1]] + [[a, i + 1, 1] for i, a in enumerate(names)], len(keys))
    # ── модули
    os.makedirs(OUT, exist_ok=True)
    whole, index = b"", {}
    for n, (data, sc, cols, count) in blocks.items():
        index[n] = {"At": len(whole), "Count": count, "Width": len(sc), "Columns": {k: [a, m] for k, a, m in cols}, "Scale": sc}
        whole += data
    text = base64.b64encode(whole).decode()
    parts = [text[i:i + LIMIT // 4 * 4] for i in range(0, len(text), LIMIT // 4 * 4)]
    for i, p in enumerate(parts, 1):
        with open(os.path.join(OUT, f"Part{i}.luau"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f"-- Сделано scripts/boss_fight_to_luau.py — руками не править.\nreturn \"{p}\"\n")
    for f in os.listdir(OUT):  # остались от прежней, более длинной выгрузки
        m = re.fullmatch(r"Part(\d+)\.luau", f)
        if m and int(m[1]) > len(parts):
            os.remove(os.path.join(OUT, f))
    ev = {k: e["T"] for k, e in sorted(c["events"].items(), key=lambda x: x[1]["T"])}
    with open(os.path.join(OUT, "init.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write("--!strict\n-- Бой с Junkyard Dog: ключи и дорожки (D139). Сделано scripts/boss_fight_to_luau.py — руками не править.\n"
                "-- Читает Shared/BossFightClip. Время — секунды показа, ключи — кадры 1/60 с. Ни от чего не зависит.\n\nreturn {\n")
        for k, v in {
            "Source": c["source"], "Fps": c["fps"], "Duration": c["duration"], "DogScale": c["dogScale"],
            "Cuts": c["cuts"], "Jumps": c["jumps"], "Marks": c["marks"], "Holds": c["holds"], "Shakes": c["shakes"],
            "Flashes": c["flashes"], "Beams": c["beams"], "Events": ev, "HitPoint": fx["hitPoint"], "LightColors": colors,
            "Dog": DOG, "DogParents": c["dog"]["parents"], "Hero": HERO, "HeroParents": c["player"]["parents"],
        }.items():
            f.write(entry(k, v, 1))
        f.write("\tBlocks = {\n")
        for n, b in index.items():
            f.write(entry(n, b, 2))
        f.write(f"\t}},\n\tBytes = {len(whole)},\n\tParts = {{\n")
        f.write("".join(f"\t\trequire(script.Part{i + 1}),\n" for i in range(len(parts))) + "\t} :: { string },\n}\n")
    print("байт", len(whole), "base64", len(text), "модулей", len(parts), {n: b["Count"] for n, b in index.items()}, "init", os.path.getsize(os.path.join(OUT, "init.luau")))


main()
