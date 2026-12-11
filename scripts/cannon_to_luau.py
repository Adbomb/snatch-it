"""Генерирует src/server/World/CannonKit.luau из набора цирковой пушки D101 (assets/models/cannon/cannon_kit.json —
пишет scripts/blender/cannon_preview.py, вид export) и ID мешей (cannon_kit.meshids.json — снимаются LoadAsset после
загрузки FBX в Open Cloud). Запуск: python scripts/cannon_to_luau.py. Зависит только от стандартной библиотеки."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "models", "cannon")
OUT = os.path.join(ROOT, "src", "server", "World", "CannonKit.luau")


def v3(a):
    return "Vector3.new(%s)" % ", ".join(("%g" % round(x, 4)) for x in a)


def main():
    with open(os.path.join(DIR, "cannon_kit.json"), encoding="utf-8") as f:
        man = json.load(f)
    with open(os.path.join(DIR, "cannon_kit.meshids.json"), encoding="utf-8") as f:
        ids = json.load(f)
    lines = [
        "-- СГЕНЕРИРОВАНО scripts/cannon_to_luau.py из assets/models/cannon/cannon_kit.json и cannon_kit.meshids.json —",
        "-- руками не править (правка — в scripts/blender/cannon_preview.py, затем выгрузка, загрузка и пересборка).",
        "-- Набор цирковой пушки D101 (шаг 7): детали Part корпуса (lo, hi, цвет) и меши отделки (центр, размер, материал,",
        "-- ствол ли) в осях пушки: начало — середина плиты на земле, дуло смотрит в −z. Ствол качается на оси цапф Pivot",
        "-- (ось x), наклон в покое — Elev градусов. Собирает World/Models/Cannon. Ни от чего не зависит.",
        "",
        "export type Box = { lo: Vector3, hi: Vector3, color: string }",
        "export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number, material: string, barrel: boolean }",
        "",
        "local CannonKit = {}",
        "",
        "CannonKit.Asset = %d" % ids["asset"],
        "CannonKit.Pivot = %s -- ось цапф" % v3(man["pivot"]),
        "CannonKit.Elev = %g -- наклон ствола в покое, градусы" % man["elev"],
        "CannonKit.Bore = %g -- апофема канала: просвет дула между гранями — 2 × Bore" % man["bore"],
        "CannonKit.Muzzle = %g -- срез дула по оси ствола от цапф" % man["muzzle"],
        'CannonKit.Gold = "%s"' % man["gold"],
        'CannonKit.Spark = "%s"' % man["spark"],
        "",
        "CannonKit.Parts = {",
    ]
    for p in man["parts"]:
        lines.append('\t{ lo = %s, hi = %s, color = "%s" },' % (v3(p["lo"]), v3(p["hi"]), p["color"]))
    lines += ["} :: { Box }", "", "CannonKit.Meshes = {"]
    for name in sorted(man["meshes"]):
        m = man["meshes"][name]
        lines.append(
            '\t%s = { mesh = "%s", center = %s, size = %s, tris = %d, material = "%s", barrel = %s },'
            % (name, ids["meshes"][name], v3(m["center"]), v3(m["size"]), m["tris"], m["material"],
               "true" if m["barrel"] else "false")
        )
    lines += ["} :: { [string]: Mesh }", "", "return CannonKit", ""]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("CannonKit.luau: Part %d, мешей %d" % (len(man["parts"]), len(man["meshes"])))


if __name__ == "__main__":
    main()
