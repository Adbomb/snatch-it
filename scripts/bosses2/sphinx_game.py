"""Сфинкс (D142 п. 17) для игры: клипы sphinx_moves.py → Config/Boss4Sphinx2Rig.luau и Config/Boss4Sphinx2Clips/.

Файлы в src писать только этим скриптом, руками не править. Клип — суставы (Transform) по кадрам, формат Shared/BossClips.
Кадров в секунду — чтобы модуль влез в предел (200 000 знаков): удары и шаг — 60, сон — 20, остальное — 30.
Место на крыше (Room) — по телу, лапам и хвосту во всех позах, в которых он там бывает; крылья не в счёт (решение владельца
2026-12-30): раскрытые выходят за край места. Рост — по макушке (Crown): сложенные крылья выше головы.
Запуск: python scripts/bosses2/sphinx_game.py [готовые_кадры.json] — без файла клипы считаются заново (две-четыре минуты).
Зависит от: sphinx_moves.py, sphinx_body.py, brute_game.py (short, thin, pose12, reach), boss4_to_luau.py (запись Luau).
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from boss4_to_luau import LIMIT, lua_str, num, vec, write  # noqa: E402
from brute_game import pose12, reach, short, thin  # noqa: E402
from fist_rig import mat, quat  # noqa: E402
from sphinx_body import FPS, ROOT, Sphinx  # noqa: E402
from sphinx_moves import ATTACK, ENDS, LOOPS, MAKE, make  # noqa: E402

NAME, HERE = "Boss4Sphinx2", "scripts/bosses2/sphinx_game.py"
TITLE = "босса 4 «Сфинкс-лежебока» (новая модель, D142 п. 17)"
RATE = {"sleep_idle": 20, "walk": 60, "heavy_paw": 60, "tail_strike": 60, "hit": 60}  # остальные — 30
DEEDS = ("idle_yawn", "idle_stretch", "idle_wings", "idle_tail")
ROOF_DEEDS = ("idle_yawn", "idle_stretch", "roof_wings", "idle_tail")  # на крыше крылья раскрываются выше и уже: рядом Легендарные
SKIP = ("roar",)  # в игре рычать негде: у победы свой клип
ROOF = ("sleep_idle", "wake", "combat_idle", "victory", "fall_asleep", *ROOF_DEEDS)  # что он делает на крыше
WINGS = ("WingL", "WingR", "WingTipL", "WingTipR")
# в показе поимки суставы босса качаются на 5–19° вокруг своих осей (CaptureFx.Joints) — этим нельзя: веки лягут на щёки, крыло
# разделится на два, концы платка войдут в грудь
STILL = ("BrowL", "BrowR", "EyelidL", "EyelidR", *WINGS, "NemesL", "NemesR")
DOUBLE = ("Torso", "Head", "FLowerL", "FLowerR")  # в щели видна изнанка только у них (0,07–0,09 % лучей)
HEAD = ("Neck", "Head", "Jaw", "BrowL", "BrowR", "EyelidL", "EyelidR", "EarL", "EarR", "NemesL", "NemesR")


def load(rig, path):
    """Готовые кадры sphinx_moves.py --show: клипы, названия, события."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    full = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    assert set(full) == set(MAKE), "в файле не все клипы"
    return full, data["titles"], data["events"]


def rig_text(rig, full, long):
    parts, order = rig.data["parts"], rig.order
    keys = {"combat": full["combat_idle"][0], "stand": full["combat_idle"][0], "sleep": full["sleep_idle"][0]}
    roof = [j for n in ROOF for j in full[n]]
    lo, hi = reach(rig, [{k: v for k, v in j.items() if k not in WINGS} for j in roof])
    lo[1] = 0.0
    wide = reach(rig, [{k: j[k] for k in WINGS} for j in roof])
    p, m = keys["combat"]["Head"]
    crown = float((rig.hull["Head"] @ m.T + p)[:, 1].max())
    out = [
        f"-- Скелет {TITLE} для Motor6D: части, точки вращения, габариты, позы и клипы.",
        f"-- Сгенерировано {HERE} — руками не править. Оси Roblox, стады; лицо смотрит в +Z модели. pivot — точка",
        "-- вращения в покое (подошвы на y = 0), center и size — габарит меша от неё. AttackClips — вид выпада → клип;",
        "-- HeadParts — вздрагивают при ударе поверх выпада; Still — в показе поимки не качаются (World/CaptureFx);",
        "-- DoubleSided — части, у которых видна изнанка (Services/BossService); Room — сколько места занимает на крыше музея по телу,",
        "-- лапам и хвосту (раскрытые крылья выходят за край — решение владельца, D142 п. 17), Wings — докуда крылья в тех же позах,",
        f"-- Crown — рост по макушке в стойке: крылья выше головы (Shared/RoofBossRules). Зависит только от Config/{NAME}Clips.",
        "",
        "return {",
        f"\tScale = {num(rig.size, 4)},",
        "\tOrder = { " + ", ".join(lua_str(n) for n in order) + " },",
        "\tParts = {",
    ]
    for n in order:
        q = parts[n]
        up = lua_str(q["parent"]) if q["parent"] else "nil"
        out.append(f"\t\t{n} = {{ parent = {up}, pivot = {vec(q['pivot'])}, center = {vec(q['center'])}, size = {vec(q['size'])}, map = {lua_str(q['map'])}, color = {lua_str(q['color'])} }},")
    out += ["\t},", "\tPoses = {"]
    for k, j in keys.items():
        rows = pose12(rig, j)
        out.append(f"\t\t{k} = {{")
        out += [f"\t\t\t{n} = {{ " + ", ".join(num(c, 4) for c in rows[n]) + " }," for n in order]
        out.append("\t\t},")
    out += [
        "\t},",
        f"\tClips = require(script.Parent.{NAME}Clips),",
        "\tAttackClips = { " + ", ".join(f"{k} = {lua_str(v)}" for k, v in ATTACK.items()) + " },",
        f"\tAttackDefault = {lua_str(ATTACK['bite'])},",
        "\tHeadParts = { " + ", ".join(lua_str(n) for n in HEAD) + " },",
        "\tStill = { " + ", ".join(lua_str(n) for n in STILL) + " },",
        "\tDoubleSided = { " + ", ".join(f"{n} = true" for n in DOUBLE) + " },",
        f"\tRoom = {{ Min = {vec(lo)}, Max = {vec(hi)} }},",
        f"\tWings = {{ Min = {vec(wide[0])}, Max = {vec(wide[1])} }},",
        f"\tCrown = {num(crown, 3)},",
        "\t-- случайные дела в стойке: раз в Every ± Spread секунд, у всех игроков одни и те же (Shared/BossClips)",
        "\tIdle = { Every = 9, Spread = 2, Clips = { " + ", ".join(lua_str(k) for k in DEEDS) + " } },",
        "\t-- дела босса, живущего на крыше музея (Shared/RoofBossLife): клип и сколько секунд; Room — и по ним, низ — подошвы;",
        "\t-- крылья там раскрывает выше и уже (roof_wings), чтобы не задеть соседних Легендарных",
        "\tRoof = { " + ", ".join(f"{{ {lua_str(k)}, {num(long[k], 3)} }}" for k in ROOF_DEEDS) + " },",
        "}",
    ]
    print(f"SPHINX_GAME макушка {crown:.2f}; место на крыше {np.round(lo, 2)} … {np.round(hi, 2)}; крылья {np.round(wide[0], 2)} … {np.round(wide[1], 2)}")
    return "\n".join(out) + "\n"


def clip_text(rig, name, js, title, events, long):
    js, count = thin(js, RATE.get(name, 30))
    loop = name in LOOPS
    rows = [rig.joints(j) for j in (js[:-1] if loop else js)]
    moved = [k for k in rig.order if any(np.abs(r[k][0]).max() > 5e-4 for r in rows)]
    data = []
    for r in rows:
        line = []
        for k in rig.order:
            line += [short(v, 4) for v in quat(r[k][1])]
            if k in moved:
                line += [short(v, 3) for v in r[k][0]]
        data.append("\t\t" + ",".join(line) + ",")
    a, b = (("sleep" if name == "sleep_idle" else "combat",) * 2) if loop else ENDS.get(name, ("combat", "combat"))
    text = "\n".join([
        f"-- Клип «{title}» {TITLE}. Сгенерировано {HERE} — руками не править.",
        "-- data: по кадрам, в каждом — части по Order: кватернион qx, qy, qz, qw, а у частей из moved ещё сдвиг x, y, z —",
        "-- Transform сустава. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "", "return {",
        f"\tname = {lua_str(name)},", f"\ttitle = {lua_str(title)},", f"\tduration = {num(long, 5)},",
        f"\tloop = {'true' if loop else 'false'},", f"\tfps = {num(count / long, 4)},", f"\tframes = {len(rows)},",
        f"\tstartPose = {lua_str(a.replace('stand', 'combat'))},", f"\tendPose = {lua_str(b.replace('stand', 'combat'))},",
        "\tevents = { " + ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in events.items()) + " },",
        "\tmoved = { " + ", ".join(lua_str(k) for k in moved) + " },", "\tdata = {", *data, "\t},", "}", ""])
    assert len(text) < LIMIT, (name, len(text))
    print(f"SPHINX_GAME {name:12s} {long:.3f} с · кадров {len(rows):3d} · сдвигается частей {len(moved):2d} · знаков {len(text)}")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Sphinx()
    if len(sys.argv) > 1:
        full, titles, events = load(rig, sys.argv[1])
    else:
        _, full, _, clips = make()
        titles, events = {n: c.title for n, c in clips.items()}, {n: c.events for n, c in clips.items()}
    names = [n for n in full if n not in SKIP]
    long = {n: (len(full[n]) - 1) / FPS for n in names}
    config = os.path.join(ROOT, "src", "shared", "Config")
    write(os.path.join(config, NAME + "Rig.luau"), rig_text(rig, full, long))
    folder = os.path.join(config, NAME + "Clips")
    os.makedirs(folder, exist_ok=True)
    modules = {n: "".join(w.capitalize() for w in n.split("_")) for n in names}
    for n in names:
        write(os.path.join(folder, modules[n] + ".luau"), clip_text(rig, n, full[n], titles[n], events[n], long[n]))
    write(os.path.join(folder, "init.luau"), "\n".join([
        f"-- Клипы {TITLE}: имя → данные клипа (модуль загружается при первом обращении).",
        f"-- Сгенерировано {HERE} — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "",
        "local loaders = {", *[f"\t{k} = function()\n\t\treturn require(script.{v})\n\tend," for k, v in modules.items()], "}", "",
        "local Clips = {}", "", "Clips.Names = { " + ", ".join(lua_str(k) for k in modules) + " }", "",
        "-- Данные клипа name (nil — такого клипа нет).", "function Clips.Load(name: string): any",
        "\tlocal load = loaders[name]", "\treturn if load then load() else nil", "end", "", "return Clips", ""]))
    print(f"SPHINX_GAME клипов {len(modules)}")


if __name__ == "__main__":
    main()
