"""Пробная привязка монстров D107 (владелец 2026-12-19: все виды, только для проверки) →
src/shared/Config/DevMonsters.luau и шаблоны Server/Looks.

Вход: assets/models/monsters/d107/d107_ids.json (ID Open Cloud: models — файлы, meshes — части с размерами, maps — карты,
gold — золотая карта цвета сурового лица, fill — свечение с ровной подсветкой тела, только видам тёмных зон) и
<ID>.rig.json. Проверки: все видимые части скелета есть среди мешей, размер меша = размер части, ID не повторяются и не
из запрещённых (check_project.FORBIDDEN_IDS). Виды ставит команда DevTools «Monster» (Server/Util/DevMonsters); у вида со
строкой в Config/Items (D110: подключён к игре, сначала Дискорог) меши обоих лиц ещё и в Config/ItemModels
(CREATURE_MESHES: <ID>_<Часть> и <ID>Stern_<Часть>) — из них его собирает ItemFactory.
Запуск: python scripts/d107_trial_bind.py
Зависит от Pillow и numpy.
"""

import json
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "models", "monsters", "d107")
DST = os.path.join(ROOT, "src", "shared", "Config", "DevMonsters.luau")
ITEMS = os.path.join(ROOT, "src", "shared", "Config", "Items.luau")
MODELS = os.path.join(ROOT, "src", "shared", "Config", "ItemModels.luau")
LOOKS = os.path.join(ROOT, "src", "server", "Looks")
# Сила свечения по его площади на карте (подобрано в игре 2026-12-19, зоны 3 и 4): мелкие огни (фонарь, глаза) — 3, иначе
# издалека их не видно; большие массы (шляпка гриба) и подсветка тела — 1.6, иначе Bloom топит ступени и зрачок, и
# спокойное лицо читается злым. GOLD_TINT — в светлых зонах золото выцветает до лимонного, тон делает его гуще; в тёмной
# зоне вместо тона — подсветка.
GLOW_SMALL, GLOW_LARGE, LARGE_SHARE = 3, 1.6, 0.02
# Поправки вида (Play 2026-12-19): площадь не отличает мелкие фонарики краба от одного крупного рога или кристалла — на 3
# рог кирина и фонарь цератопса выгорают до белого, на 1.6 у бегемота и кокатрикса пропадают грани и ореол глаз.
# В солнечной зоне 1 крупные белые массы (крылья стрекозы, брюхо пыхи, грудь оленя в зоне 7) на 1.6 тонут в Bloom.
# Пень и волк (Play, зона 4, 2026-12-20): на 1.6 камень, трещины и ножки грибов выгорают до белого, на 0.5 — гаснут.
# Вепрь и носорог (Play, зоны 5 и 8, 2026-12-21): 0.8 — грани гребня и рога целы; белый кончик рога — из карты цвета,
# он тот же и на 0.5, и на 1.2
# Пантера (примерка загруженных мешей в свете зоны 5, 2026-12-23; в Play ещё не смотрели): на 0.8 розовые глаза выгорают
# до белого, на 0.35 светлая часть уходит в сиреневый (328°), на 0.25 остаются розовыми (330–340°)
# Медведь и лев (Play, сцена поимки, 2026-12-25): у медведя на 2 выгорает до белого 35 % тела, на 1.2 — 3 % (грани бледные),
# на 0.6 — 2 % и грани видны; у льва на 1.5 белеют глаза доброго лица, на 0.9 — голубые
GLOW_FIX = {"Z3BlossomKirin": 1.2, "Z3PagodaCeratops": 1.8, "Z2CactusHippo": 1, "Z2CactusCockatrice": 1.2,
            "Z1CanopyJackalope": 1.2, "Z1BloomtailPeafowl": 1, "Z1Glowpuff": 0.35, "Z7CloudStag": 0.5,
            "Z1DaisywingDragonfly": 0.6, "Z1GlowringAmphisbaena": 1, "Z2SolarScarab": 0.6,
            "Z4StumpChomper": 0.8, "Z4SporeWolf": 0.8, "Z5PeppermintBoar": 0.8, "Z8FrosthornRhino": 0.8,
            "Z5LollipopPanther": 0.25, "Z8FrostplumePenguin": 1.5, "Z8FrostmaneBison": 2, "Z8IcespineBear": 0.6,
            "Z12CrystalLion": 0.9}
# Оттенок свечения (EmissiveTint) — виду, у которого середина глаза на карте цвета почти белая: без него она выгорает. Пингвин
# (загруженные меши в свете зоны 8, 2026-12-23; в Play ещё не смотрели): 3D9BFF — глаз голубой (насыщенность 0.6 против 0.5),
# теневые ноги ярче стены на 20. Бизон (так же, без Play): на 1.5 дальние ноги ярче стены на 14–20, на 2 — на 23–33; снег в маску не входит
GLOW_TINT = {"Z8FrostplumePenguin": "3D9BFF", "Z8FrostmaneBison": "3D9BFF"}
GOLD_TINT = [1, 0.93, 0.8]
# Золото с бликами (scripts/blender/d107/d107_gold_shine.py) — без тона: он делает песочный вид снова похожим на обычный.
# Белый пишется явно: убранное из файла свойство Rojo в открытом месте не сбрасывает.
GOLD_SHINE = {"Z2CactusHippo", "Z2SolarScarab"}
# Золото видов тёмных зон — без подсветки тела, только свои огни (D112, 2026-12-20): с ней на крыше днём оно светлее
# остальных (кит 187, василиск 170, сова 166 против 138) и выцветает; тёмное место подсвечивает World/MonsterLight.
# Тон подобран в Play с поля: яркость в пределах ±10 % от среднего кирина, бегемота, павлина и кокатрикса.
GOLD_DAY = {"Z8CloudWhale": [0.86, 0.78, 0.61], "Z12GeodeBasilisk": GOLD_TINT, "Z10OwlGargoyle": GOLD_TINT,
            "Z4StumpChomper": GOLD_TINT, "Z4SporeWolf": GOLD_TINT, "Z8FrosthornRhino": GOLD_TINT, "Z8FrostplumePenguin": GOLD_TINT, "Z8FrostmaneBison": GOLD_TINT,
            "Z8IcespineBear": GOLD_TINT, "Z12CrystalLion": GOLD_TINT}
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
SIZE_EPS = 0.01


def num(x):
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def vec(v):
    return "V(" + ", ".join(num(c) for c in v) + ")"


def strength(uid, maps):
    fix = GLOW_FIX.get(uid.removesuffix("Stern"))
    if fix:
        return fix
    if maps.get("fill"):
        return GLOW_LARGE
    share = (np.asarray(Image.open(os.path.join(TEX, f"{uid}_emis.png")).convert("L")) > 8).mean()
    return GLOW_LARGE if share > LARGE_SHARE else GLOW_SMALL


def look(path, uid, maps, color, power, tint=None):
    props = {"ColorMap": color, "NormalMap": maps["normal"], "RoughnessMap": maps["rough"]}
    if maps.get("metal"):
        props["MetalnessMap"] = maps["metal"]
    props = {k: f"rbxassetid://{v}" for k, v in props.items()}
    if tint:
        props["Color"] = tint
    glow = maps.get("fill") or maps.get("glow")
    if glow:
        props["EmissiveMaskContent"] = f"rbxassetid://{glow}"
        props["EmissiveStrength"] = power
        own = GLOW_TINT.get(uid.removesuffix("Stern"))
        if own:
            props["EmissiveTint"] = [round(int(own[i : i + 2], 16) / 255, 4) for i in (0, 2, 4)]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"ClassName": "SurfaceAppearance", "Properties": props}, indent="\t") + "\n")


def lids(ids, uid):
    """Веки вида (D114): меши лица uid из <ID>_Lids.fbx; размер — как в <ID>_Lids.json (scripts/blender/d107/lids.py)."""
    meshes = ids.get("lids", {}).get("meshes", {}).get(uid, {})
    if meshes:
        with open(os.path.join(SRC, f"{uid.removesuffix('Stern')}_Lids.json"), encoding="utf-8") as f:
            face = json.load(f)["faces"][uid]
        for n in set(face) | set(meshes):
            if n not in face or n not in meshes or max(abs(a - b) for a, b in zip(face[n]["size"], meshes[n]["size"])) > SIZE_EPS:
                raise SystemExit(f"{uid}/{n}: веко в игре и в {uid}_Lids.json разные")
    return meshes


def bind_items(ids):
    """Меши видов со строкой в Config/Items → CREATURE_MESHES (прежние строки этих видов заменяются, порядок — по имени)."""
    items = open(ITEMS, encoding="utf-8").read()
    live = [u for u in sorted(ids["meshes"]) if re.search(r'"%s"' % re.escape(u.removesuffix("Stern")), items)]
    text = open(MODELS, encoding="utf-8").read()
    head, rest = text.split("local CREATURE_MESHES: { [string]: number } = {\n")
    body, tail = rest.split("\n}\n", 1)
    rows = [r for r in body.split("\n") if not re.match(r"^\t(%s)_\w+ = " % "|".join(live or ["-"]), r)]
    rows += [f"\t{u}_{n} = {m['mesh']}," for u in live for n, m in sorted({**ids["meshes"][u], **lids(ids, u)}.items())]
    rows.sort(key=lambda r: r.split(" = ")[0])
    with open(MODELS, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "local CREATURE_MESHES: { [string]: number } = {\n" + "\n".join(rows) + "\n}\n" + tail)
    print("в игре (ItemModels):", ", ".join(live) or "нет")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(os.path.join(SRC, "d107_ids.json"), encoding="utf-8") as f:
        ids = json.load(f)
    banned = set(re.findall(r"\d{9,}", re.search(r"FORBIDDEN_IDS = \{(.*?)\}", open(
        os.path.join(ROOT, "scripts", "check_project.py"), encoding="utf-8").read(), re.S).group(1)))
    out, seen = [], {}
    for uid in sorted(ids["meshes"]):
        rig = json.load(open(os.path.join(SRC, f"{uid}.rig.json"), encoding="utf-8"))
        meshes, parts = ids["meshes"][uid], rig["parts"]
        order = [n for n in rig["order"] if not parts[n].get("hidden")]
        if set(order) != set(meshes):
            raise SystemExit(f"{uid}: части скелета и меши разные: {set(order) ^ set(meshes)}")
        lo, hi = [1e9] * 3, [-1e9] * 3
        rows = []
        for n in order:
            p, m = parts[n], meshes[n]
            k = ids.get("mesh_scale", {}).get(uid, 1)  # загруженный меш мельче скелета: игра растягивает его сама
            if max(abs(a - b * k) for a, b in zip(p["size"], m["size"])) > SIZE_EPS:
                raise SystemExit(f"{uid}/{n}: размер меша {m['size']} ≠ части {p['size']}")
            if seen.setdefault(m["mesh"], (uid, n)) != (uid, n):
                raise SystemExit(f"{uid}/{n}: меш {m['mesh']} уже у {seen[m['mesh']]}")
            for i in range(3):
                mid = p["pivot"][i] + p["center"][i]
                lo[i], hi[i] = min(lo[i], mid - p["size"][i] / 2), max(hi[i], mid + p["size"][i] / 2)
            parent = p["parent"] if p["parent"] in order else None
            bend = f', bend = "{p["bend"]}"' if p.get("bend") else ""
            limit = f', limit = "{p["limit"]}"' if p.get("limit") else ""
            rows.append(f'\t\t\t{n} = {{ parent = {json.dumps(parent) if parent else "nil"}, pivot = {vec(p["pivot"])}, '
                        f'role = "{p["role"]}"{limit}{bend}, center = {vec(p["center"])}, size = {vec(p["size"])}, '
                        f'blocks = {{}}, mesh = "rbxassetid://{m["mesh"]}" }},')
        maps = ids["maps"][uid]
        bad = [v for v in [m["mesh"] for m in meshes.values()] + list(maps.values()) if str(v) in banned]
        if bad:
            raise SystemExit(f"{uid}: запрещённые ID {bad}")
        size, mid = [h - l for l, h in zip(lo, hi)], [(h + l) / 2 for l, h in zip(lo, hi)]
        eye = rig["eye_cam"]
        lid = lids(ids, uid)
        lid_block = ""
        if lid:
            # веки этого лица (D114) — для «Monster», как в Config/CreatureRigs: часть, точка от неё, габарит, сдвиг
            face = json.load(open(os.path.join(SRC, f"{uid.removesuffix('Stern')}_Lids.json"), encoding="utf-8"))["faces"][uid]
            lid_block = "\t\tLids = {\n" + "".join(
                f'\t\t\t{n} = {{ part = "{face[n].get("part", "Head")}", '
                + (f'clock = {face[n]["clock"]}, ' if face[n].get("clock") else "")
                + f'center = {vec(face[n]["center"])}, '
                f'size = {vec(face[n]["size"])}, slide = {vec(face[n]["slide"])}, mesh = "rbxassetid://{lid[n]["mesh"]}" }},\n'
                for n in sorted(lid)) + "\t\t},\n"
        out.append(f"""\t{uid} = {{
\t\tSize = {vec(size)},
\t\tCenter = {vec([mid[0], 0, mid[2]])},
\t\tLift = {num(lo[1])},
\t\tOrder = {{ {", ".join(json.dumps(n) for n in order)} }},
\t\tParts = {{
""" + "\n".join(rows) + f"""
\t\t}},
{lid_block}\t\tEyeCam = {{ part = "{eye["part"]}", at = {vec(eye["offset"])}, pitch = {num(eye["pitch_deg"])} }},
\t}},""")
        look(os.path.join(LOOKS, f"{uid}.model.json"), uid, maps, maps["color"], strength(uid, maps))
        if maps.get("gold"):
            day = GOLD_DAY.get(uid.removesuffix("Stern"))
            own = {k: v for k, v in maps.items() if k != "fill"} if day else maps
            look(os.path.join(LOOKS, f"{uid}_Gold.model.json"), uid, own, maps["gold"], strength(uid, own),
                 day or (None if maps.get("fill") else [1, 1, 1] if uid.removesuffix("Stern") in GOLD_SHINE else GOLD_TINT))
    text = """-- Монстры D107 на пробу (владелец 2026-12-19): все виды, только для проверки в Studio командой
-- DevTools «Monster» (Server/Util/DevMonsters, Controllers/DevMonsterController). В Items, таблицы поимки и шансы не входят.
-- Rigs — скелеты и меши частей (формат Config/CreatureRigs, карты — Server/Looks/<имя>); Species — какой скелет у редкости:
-- обычное лицо, суровое, у Legendary — суровое с золотыми картами (<имя>_Gold).
-- Сгенерировано scripts/d107_trial_bind.py из assets/models/monsters/d107 — руками не править. Ни от чего не зависит.

local V = Vector3.new

local Rigs = {
""" + "\n".join(out) + "\n}\n\nlocal Species = {\n" + "\n".join(
        f'\t{u} = {{ Common = "{u}", Epic = "{u}Stern", Legendary = "{u}Stern" }},'
        for u in sorted(ids["meshes"]) if not u.endswith("Stern")) + "\n}\n\nreturn table.freeze({ Rigs = Rigs, Species = Species })\n"
    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    bind_items(ids)
    print("привязано:", ", ".join(sorted(ids["meshes"])), "| частей", {u: len(ids["meshes"][u]) for u in sorted(ids["meshes"])})


if __name__ == "__main__":
    main()
