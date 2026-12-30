"""Барахольщик (D142 п. 15) для игры: клипы brute_moves.py → Config/Boss2Brute2Rig.luau и Config/Boss2Brute2Clips/.

Файлы в src писать только этим скриптом, руками не править. Клип — суставы (Transform) по кадрам, формат Shared/BossClips.
Кадров в секунду — чтобы модуль влез в предел (200 000 знаков): удары — 60, сон — 20, остальное — 30.
Рост на крыше — по макушке (Crown), место на крыше (Room) — по всем позам, в которых он там бывает.
Запуск: python scripts/bosses2/brute_game.py [готовые_кадры.json] — без файла клипы считаются заново (около минуты).
Зависит от: brute_moves.py, brute_body.py, boss4_to_luau.py (запись Luau).
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from boss4_to_luau import LIMIT, lua_str, num, vec, write  # noqa: E402
from brute_body import FPS, ROOT, Brute, quat  # noqa: E402
from brute_moves import ATTACK, ENDS, LOOPS, make  # noqa: E402
from fist_rig import mat  # noqa: E402

NAME, HERE = "Boss2Brute2", "scripts/bosses2/brute_game.py"
TITLE = "босса 2 «Барахольщик» (новая модель, D142 п. 15)"
COLOR = "4F3021"  # пока карты не загрузились
RATE = {"sleep_idle": 20, "hook": 60, "slam": 60, "hit": 60}  # остальные — 30; удары — все кадры: на 30 кулак в миг удара отстаёт на полстада
DEEDS = ("idle_heave", "idle_sly", "idle_knock", "idle_sigh")
SKIP = ("roar",)  # в игре рычать негде: у победы свой клип
ROOF = ("sleep_idle", "wake", "combat_idle", "victory", "fall_asleep", *DEEDS)  # что он делает на крыше
# в показе поимки суставы босса качаются на 5–19° (CaptureFx.Joints) — этим нельзя: веки лягут на щёки, рюкзак пройдёт сквозь спину
STILL = ("BrowL", "BrowR", "Lids", "PadL", "PadR", "Sack", "SkirtF", "SkirtB", "Fingers", "GearArm", "GearSack", "Hook")
TEETH = {"GearArm": 40}  # 9 зубьев (brute2_armr.big_gear)
DOUBLE = ("Pelvis", "SkirtB", "ArmLowerR")  # лучи по 25 позам: в щели видна изнанка только у них (до 0.1 % кадра)
HEAD = ("Neck", "Head", "Jaw", "BrowL", "BrowR", "Lids")
GEAR = 24.0  # большая шестерня рюкзака, градусов в секунду


def short(v, digits):
    """Число покороче: без нуля перед точкой."""
    s = num(v, digits)
    return s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) else s


def thin(js, rate):
    """60 к/с → rate, края на месте."""
    n = int(round((len(js) - 1) * rate / FPS))
    at = [round(i * (len(js) - 1) / n) for i in range(n + 1)]
    return [js[i] for i in at], n


def pose12(rig, j):
    return {n: [*p, *m.reshape(9)] for n, (p, m) in rig.joints(j).items()}


def reach(rig, js):
    pts = [p + rig.hull[n] @ m.T for j in js for n, (p, m) in j.items()]
    return np.min([q.min(0) for q in pts], 0), np.max([q.max(0) for q in pts], 0)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Brute()
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
        full = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
        titles, events = data["titles"], data["events"]
    else:
        _, full, _, clips = make()
        titles, events = {n: c.title for n, c in clips.items()}, {n: c.events for n, c in clips.items()}
    parts, order = rig.data["parts"], rig.order
    names = [n for n in full if n not in SKIP]
    keys = {"combat": full["combat_idle"][0], "stand": full["combat_idle"][0], "sleep": full["sleep_idle"][0]}
    lo, hi = reach(rig, [j for n in ROOF for j in full[n]])
    lo[1] = 0.0
    p, m = keys["combat"]["Head"]
    crown = float((rig.hull["Head"] @ m.T + p)[:, 1].max())
    long = {n: (len(full[n]) - 1) / FPS for n in names}

    config = os.path.join(ROOT, "src", "shared", "Config")
    out = [
        f"-- Скелет {TITLE} для Motor6D: части, точки вращения, габариты, позы и клипы.",
        f"-- Сгенерировано {HERE} — руками не править. Оси Roblox, стады; лицо смотрит в +Z модели. pivot — точка",
        "-- вращения в покое (подошвы на y = 0), center и size — габарит меша от неё. AttackClips — вид выпада → клип;",
        "-- HeadParts — вздрагивают при ударе поверх выпада; Spin — крутится само: ось, градусов в секунду; Still — в показе поимки не качаются (World/CaptureFx);",
        "-- Teeth — шестерня: градусов между зубьями, дело гаснет до ближайшего зуба (Shared/BossClips); DoubleSided — части, у которых видна изнанка (Services/BossService); Room — сколько места занимает на крыше музея, Crown — рост",
        f"-- по макушке в стойке: рюкзак выше головы (Config/RoofBossRules). Зависит только от Config/{NAME}Clips.",
        "",
        "return {",
        f"\tScale = {num(rig.size, 4)},",
        "\tOrder = { " + ", ".join(lua_str(n) for n in order) + " },",
        "\tParts = {",
    ]
    for n in order:
        q = parts[n]
        up = lua_str(q["parent"]) if q["parent"] else "nil"
        out.append(f"\t\t{n} = {{ parent = {up}, pivot = {vec(q['pivot'])}, center = {vec(q['center'])}, size = {vec(q['size'])}, map = {lua_str(q['map'])}, color = {lua_str(q.get('color', COLOR))} }},")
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
        f"\tSpin = {{ GearSack = {{ Axis = {vec(rig.gear_sack)}, Speed = {num(GEAR, 2)} }} }},",
        "\tTeeth = { " + ", ".join(f"{n} = {v}" for n, v in TEETH.items()) + " },",
        "\tStill = { " + ", ".join(lua_str(n) for n in STILL) + " },",
        "\tDoubleSided = { " + ", ".join(f"{n} = true" for n in DOUBLE) + " },",
        f"\tRoom = {{ Min = {vec(lo)}, Max = {vec(hi)} }},",
        f"\tCrown = {num(crown, 3)},",
        "\t-- случайные дела в стойке: раз в Every ± Spread секунд, у всех игроков одни и те же (Shared/BossClips)",
        "\tIdle = { Every = 9, Spread = 2, Clips = { " + ", ".join(lua_str(k) for k in DEEDS) + " } },",
        "\t-- дела босса, живущего на крыше музея (Shared/RoofBossLife): клип и сколько секунд; Room — и по ним, низ — подошвы",
        "\tRoof = { " + ", ".join(f"{{ {lua_str(k)}, {num(long[k], 3)} }}" for k in DEEDS) + " },",
        "}",
    ]
    write(os.path.join(config, NAME + "Rig.luau"), "\n".join(out) + "\n")

    folder = os.path.join(config, NAME + "Clips")
    os.makedirs(folder, exist_ok=True)
    modules, total = {}, 0
    for n in names:
        js, count = thin(full[n], RATE.get(n, 30))
        loop = n in LOOPS
        rows = [rig.joints(j) for j in (js[:-1] if loop else js)]
        moved = [k for k in order if any(np.abs(r[k][0]).max() > 5e-4 for r in rows)]
        data = []
        for r in rows:
            line = []
            for k in order:
                line += [short(v, 4) for v in quat(r[k][1])]
                if k in moved:
                    line += [short(v, 3) for v in r[k][0]]
            data.append("\t\t" + ",".join(line) + ",")
        a, b = (("sleep" if n == "sleep_idle" else "combat",) * 2) if loop else ENDS.get(n, ("combat", "combat"))
        modules[n] = "".join(w.capitalize() for w in n.split("_"))
        text = "\n".join([
            f"-- Клип «{titles[n]}» {TITLE}. Сгенерировано {HERE} — руками не править.",
            "-- data: по кадрам, в каждом — части по Order: кватернион qx, qy, qz, qw, а у частей из moved ещё сдвиг x, y, z —",
            "-- Transform сустава. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "", "return {",
            f"\tname = {lua_str(n)},", f"\ttitle = {lua_str(titles[n])},", f"\tduration = {num(long[n], 5)},",
            f"\tloop = {'true' if loop else 'false'},", f"\tfps = {num(count / long[n], 4)},", f"\tframes = {len(rows)},",
            f"\tstartPose = {lua_str(a.replace('stand', 'combat'))},", f"\tendPose = {lua_str(b.replace('stand', 'combat'))},",
            "\tevents = { " + ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in events[n].items()) + " },",
            "\tmoved = { " + ", ".join(lua_str(k) for k in moved) + " },", "\tdata = {", *data, "\t},", "}", ""])
        assert len(text) < LIMIT, (n, len(text))
        total += len(text)
        write(os.path.join(folder, modules[n] + ".luau"), text)
        print(f"BRUTE_GAME {n:12s} {long[n]:.3f} с · кадров {len(rows):3d} · сдвигается частей {len(moved):2d} · знаков {len(text)}")
    write(os.path.join(folder, "init.luau"), "\n".join([
        f"-- Клипы {TITLE}: имя → данные клипа (модуль загружается при первом обращении).",
        f"-- Сгенерировано {HERE} — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "",
        "local loaders = {", *[f"\t{k} = function()\n\t\treturn require(script.{v})\n\tend," for k, v in modules.items()], "}", "",
        "local Clips = {}", "", "Clips.Names = { " + ", ".join(lua_str(k) for k in modules) + " }", "",
        "-- Данные клипа name (nil — такого клипа нет).", "function Clips.Load(name: string): any",
        "\tlocal load = loaders[name]", "\treturn if load then load() else nil", "end", "", "return Clips", ""]))
    print(f"BRUTE_GAME клипов {len(modules)}, знаков {total}; макушка {crown:.2f}; место на крыше {np.round(lo, 2)} … {np.round(hi, 2)}")


if __name__ == "__main__":
    main()
