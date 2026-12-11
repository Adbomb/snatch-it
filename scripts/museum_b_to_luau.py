"""Генерирует src/server/World/MuseumBKit.luau из манифеста набора отделки музея Б (museum_b_kit.json: центр, размер,
треугольники) и ID мешей (museum_b_kit.meshids.json — снимаются после загрузки модели в Studio).
Запуск: python scripts/museum_b_to_luau.py. Зависит только от стандартной библиотеки."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "models", "museum")


def v3(a):
    return "Vector3.new(%s)" % ", ".join(("%g" % round(x, 4)) for x in a)


def main():
    with open(os.path.join(DIR, "museum_b_kit.json"), encoding="utf-8") as f:
        man = json.load(f)
    with open(os.path.join(DIR, "museum_b_kit.meshids.json"), encoding="utf-8") as f:
        ids = json.load(f)
    lines = [
        "-- СГЕНЕРИРОВАНО scripts/museum_b_to_luau.py из assets/models/museum/museum_b_kit.json и",
        "-- museum_b_kit.meshids.json — руками не править.",
        "-- Набор отделки музея Б (D101, scripts/blender/museum_b_kit.py): меш, центр габарита и размер. Неподвижная",
        "-- отделка — в координатах музея (начало — середина фасада на земле, вход в −z); повторяемые детали — вокруг своего",
        "-- начала. Собирает World/Models/MuseumB. Ни от чего не зависит.",
        "",
        "export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number }",
        "",
        "local MuseumBKit = {}",
        "",
        "MuseumBKit.Asset = %d" % ids["asset"],
        "",
        "MuseumBKit.Meshes = {",
    ]
    for name in sorted(man):
        m = man[name]
        lines.append(
            '\t%s = { mesh = "%s", center = %s, size = %s, tris = %d },'
            % (name, ids["meshes"][name], v3(m["center"]), v3(m["size"]), m["tris"])
        )
    lines += ["} :: { [string]: Mesh }", "", "return MuseumBKit", ""]
    out = os.path.join(ROOT, "src", "server", "World", "MuseumBKit.luau")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("MuseumBKit:", len(man), "meshes")


main()
