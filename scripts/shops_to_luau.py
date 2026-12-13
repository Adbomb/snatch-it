"""Генерирует src/server/World/ShopKit.luau из набора лавок D106 (assets/models/shops/shops_kit.json — пишет
scripts/blender/shops_kit.py) и ID мешей (shops_kit.meshids.json — снимаются LoadAsset после загрузки FBX в Open Cloud).
Запуск: python scripts/shops_to_luau.py. Зависит только от стандартной библиотеки."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "models", "shops")
OUT = os.path.join(ROOT, "src", "server", "World", "ShopKit.luau")


def num(x):
    return "%g" % round(x, 4)


def v3(a):
    return "Vector3.new(%s)" % ", ".join(num(x) for x in a)


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    with open(os.path.join(DIR, "shops_kit.json"), encoding="utf-8") as f:
        man = json.load(f)
    with open(os.path.join(DIR, "shops_kit.meshids.json"), encoding="utf-8") as f:
        ids = json.load(f)
    L = [
        "-- СГЕНЕРИРОВАНО scripts/shops_to_luau.py из assets/models/shops/shops_kit.json и shops_kit.meshids.json —",
        "-- руками не править (правка — в scripts/blender/shops_kit.py, затем выгрузка, загрузка и пересборка).",
        "-- Набор лавок D106 «Продажа» и «Аура» в осях лавки (начало — середина основания на земле, лицо — в −z): меши",
        "-- (центр габарита, размер), таблички (центр, размер, английский текст — D105, его переводит Roblox), свет,",
        "-- столкновения (невидимые бруски) и вращающиеся детали (где стоят, наклон в градусах, скорость, покачивание).",
        "-- Собирает World/Models/Shops. Ни от чего не зависит.",
        "",
        "export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number }",
        "export type Label = { center: Vector3, size: Vector2, text: string, yaw: number }",
        "export type Light = { at: Vector3, color: string, range: number, brightness: number }",
        "export type Spin = { name: string, at: Vector3, tilt: Vector3, spin: number, bob: number }",
        "-- Фигурки (D106 п.7): body — покачивается, head — покачивается и иногда поворачивается вокруг pivot.",
        "export type Idle = { name: string, kind: string, pivot: Vector3? }",
        "export type Shop = {",
        "\tlabels: { [string]: Label },",
        "\tlights: { Light },",
        "\tcollide: { { lo: Vector3, hi: Vector3 } },",
        "\tspin: { Spin },",
        "\tidle: { Idle },",
        "}",
        "",
        "local ShopKit = {}",
        "",
        "ShopKit.Asset = %d" % ids["asset"],
        "",
        "ShopKit.Meshes = {",
    ]
    for name in sorted(man["meshes"]):
        m = man["meshes"][name]
        L += [
            "\t%s = {" % name,
            '\t\tmesh = "%s",' % ids[name],
            "\t\tcenter = %s," % v3(m["center"]),
            "\t\tsize = %s," % v3(m["size"]),
            "\t\ttris = %d," % m["tris"],
            "\t},",
        ]
    L.append("} :: { [string]: Mesh }")
    for shop in ("Sell", "Aura"):
        s = man[shop]
        L += ["", "ShopKit.%s = {" % shop, "\tlabels = {"]
        for name in sorted(s["labels"]):
            lab = s["labels"][name]
            L.append("\t\t%s = { center = %s, size = Vector2.new(%s, %s), text = %s, yaw = %s }," % (
                name, v3(lab["center"]), num(lab["size"][0]), num(lab["size"][1]), lua_str(lab["text"]),
                num(lab.get("yaw", 0))))
        L += ["\t},", "\tlights = {"]
        for li in s["lights"]:
            L.append('\t\t{ at = %s, color = "%s", range = %s, brightness = %s },' % (
                v3(li["at"]), li["color"], num(li["range"]), num(li["brightness"])))
        L += ["\t},", "\tcollide = {"]
        for c in s["collide"]:
            L.append("\t\t{ lo = %s, hi = %s }, -- %s" % (v3(c[0:3]), v3(c[3:6]), c[6]))
        L += ["\t},", "\tspin = {"]
        for sp in s["spin"]:
            L.append('\t\t{ name = "%s", at = %s, tilt = %s, spin = %s, bob = %s },' % (
                sp["name"], v3(sp["at"]), v3(sp["tilt"]), num(sp["spin"]), num(sp["bob"])))
        L += ["\t},", "\tidle = {"]
        for it in s["idle"]:
            pv = (", pivot = %s" % v3(it["pivot"])) if "pivot" in it else ""
            L.append('\t\t{ name = "%s", kind = "%s"%s },' % (it["name"], it["kind"], pv))
        L += ["\t},", "} :: Shop"]
    L += ["", "return ShopKit", ""]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    print("ShopKit:", len(man["meshes"]), "мешей ->", OUT)


if __name__ == "__main__":
    main()
