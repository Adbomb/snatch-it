"""Йети (D142 п. 18) для игры: клипы yeti_moves.py → Config/Boss5Yeti2Rig.luau и Config/Boss5Yeti2Clips/.

Файлы в src писать только этим скриптом, руками не править. Клип — суставы (Transform) по кадрам, формат Shared/BossClips.
Кадров в секунду — чтобы модуль влез в предел (200 000 знаков): удары и шаг — 60, сон — 20, остальное — 30.
Кроме суставов в клипе каналы (levels): «Breath» — пар из пасти, 0…1 (BREATH ниже), «Torso», «Head», «Arms» — во сколько раз ярче
карта свечения этой группы (glow из yeti_moves.py, сведён к ломаной).
Рост на крыше — по рогам в самом высоком его деле там (Crown): выше предела крыши они не поднимаются никогда, в стойке он ниже.
Запуск: python scripts/bosses2/yeti_game.py [готовые_кадры.json] — без файла клипы считаются заново (около минуты).
Зависит от: yeti_moves.py, yeti_body.py, brute_game.py (short, thin, pose12, reach), boss4_to_luau.py (запись Luau).
"""

import json
import os
import sys

import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from boss4_to_luau import LIMIT, lua_str, num, vec, write  # noqa: E402
from brute_game import pose12, reach, short, thin  # noqa: E402
from fist_rig import mat, quat  # noqa: E402
from yeti_body import FPS, ROOT, Yeti  # noqa: E402
from yeti_moves import ENDS, LOOPS, MAKE, make  # noqa: E402

NAME, HERE = "Boss5Yeti2", "scripts/bosses2/yeti_game.py"
TITLE = "босса 5 «Йети» (новая модель, D142 п. 18)"
RATE = {"sleep_idle": 20, "walk": 60, "smash": 60, "ice_clap": 60, "hit": 60}  # остальные — 30
ATTACK = {"bite": "smash", "swipe": "ice_clap"}
DEEDS = ("idle_frost", "idle_chest", "idle_shake", "idle_scratch")
SKIP = ("roar",)  # в игре рычать негде: у победы свой клип
ROOF = ("sleep_idle", "wake", "combat_idle", "fall_asleep", *DEEDS)  # что он делает на крыше; рыка победы там нет — нет своей грозы
HEAD = ("Neck", "Head", "Jaw", "Beard", "BrowL", "BrowR", "LidL", "LidR", "EarL", "EarR")
# в показе поимки суставы босса качаются на 5–19° вокруг своих осей (CaptureFx.Joints) — этим нельзя: веки лягут на щёки, хвост и таз
# войдут в спину и бёдра, когти — в голени (проверено на модели, вход части в часть)
STILL = ("BrowL", "BrowR", "LidL", "LidR", "Neck", "Pelvis", "SkirtF", "TailA", "TailB", "LegUpperL", "LegUpperR", "FingersL", "FingersR", "ThumbL", "ThumbR")
NOD = {"Head": 0.3}  # рёв показа откидывает голову на 35°: у сгорбленного глаза уходят за нос, рога — в спину; ему — треть
INSIDE = ("Torso", "Head", "ArmUpperL", "ArmUpperR", "ArmLowerL", "ArmLowerR")  # в узкой щели между плитами луч проходит часть насквозь: без изнанки там светится небо
SWAY = {"Head": 0.35}  # и раскачка головы (до 18°) при запрокидывании открывала под бородой тёмный проём груди (видно в Studio): ему — треть
BODY = ("Torso", "Pelvis", "Neck", "Head", "LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "FootL", "FootR")  # контур тела для дальности удара: без рук
GLOW = ("Torso", "Head", "Arms")  # группы карт в порядке чисел glow: трещины груди, глаза и пасть, трещины рук
MOUTH = ((0.0, -2.9, 4.6), (0.0, -0.42, 1.0))  # откуда и куда пар, от точки вращения головы, стады
BREATH = {  # выдох в клипе: (секунда, сила)
    "combat_idle": ((1.4, 0), (1.7, 0.5), (2.3, 0.5), (2.6, 0)),
    "sleep_idle": ((1.1, 0), (1.4, 0.15), (2.1, 0.15), (2.4, 0), (4.3, 0), (4.6, 0.15), (5.3, 0.15), (5.6, 0)),
    "idle_frost": ((1.36, 0), (1.44, 1), (2.2, 1), (2.45, 0)),
    "smash": ((0.62, 0), (0.7, 0.6), (0.9, 0.6), (1.05, 0)),
    "ice_clap": ((0.67, 0), (0.75, 0.6), (0.95, 0.6), (1.1, 0)),
    "victory": ((0.4, 0), (0.5, 0.8), (0.85, 0.8), (1.0, 0)),
    "wake": ((1.85, 0), (2.0, 0.6), (2.2, 0.6), (2.4, 0)),
}


def load(path):
    """Готовые кадры yeti_moves.py --show: клипы, названия, события, свечение."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    full = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    assert set(full) == set(MAKE), "в файле не все клипы"
    return full, data["titles"], data["events"], data["glow"]


def world(rig, j, *names):
    return np.concatenate([rig.hull[n] @ j[n][1].T + j[n][0] for n in names])


def line(rows, most=0.03):
    """Дорожка чисел по кадрам → ломаная [(секунда, число)…] не дальше most от неё."""
    keep, todo = {0, len(rows) - 1}, [(0, len(rows) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        x = np.arange(a, b + 1)
        off = np.abs(np.interp(x, (a, b), (rows[a], rows[b])) - rows[a : b + 1])
        if off.max() > most:
            i = a + int(off.argmax())
            keep.add(i)
            todo += [(a, i), (i, b)]
    return [(i / FPS, rows[i]) for i in sorted(keep)]


def levels(name, glow):
    out = {"Breath": BREATH.get(name)}
    for i, group in enumerate(GLOW):
        out[group] = line(np.array([r[i] for r in glow]))
    return {k: v for k, v in out.items() if v}


def rig_text(rig, full, long):
    parts, order = rig.data["parts"], rig.order
    keys = {"combat": full["combat_idle"][0], "stand": full["combat_idle"][0], "sleep": full["sleep_idle"][0]}
    lo, hi = reach(rig, [j for n in ROOF for j in full[n]])
    lo[1] = 0.0
    horns = {n: max(float(world(rig, j, "Head")[:, 1].max()) for j in full[n]) for n in ROOF}
    crown, stand = max(horns.values()), float(world(rig, keys["combat"], "Head")[:, 1].max())
    assert hi[1] <= crown + 1e-6, "на крыше выше рогов поднимается ещё что-то"
    flat = world(rig, keys["combat"], *BODY)[:, [0, 2]]
    body = flat[ConvexHull(flat).vertices]
    out = [
        f"-- Скелет {TITLE} для Motor6D: части, точки вращения, габариты, позы и клипы.",
        f"-- Сгенерировано {HERE} — руками не править. Оси Roblox, стады; лицо смотрит в +Z модели. pivot — точка",
        "-- вращения в покое (подошвы на y = 0), center и size — габарит меша от неё. AttackClips — вид выпада → клип;",
        "-- HeadParts — вздрагивают при ударе поверх выпада; Still — в показе поимки не качаются, Nod — какую долю жеста головы вверх берёт",
        "-- сустав, Sway — какую долю раскачки, пока он рвётся (World/CaptureFx); DoubleSided — части, у которых в щели камня видна изнанка; Body — контур тела сверху (X, Z)",
        "-- для дальности ближнего боя (Battle.Bosses[5].BodyRange); Room — сколько места нужно на крыше музея на все его дела там;",
        "-- Crown — рога в самом высоком из них, «морозный пар» (Shared/RoofBossRules): выше предела крыши он не поднимается, в стойке",
        f"-- рога на {num(stand, 2)}; Breath — откуда и куда идёт пар, от точки вращения части (World/BossBreath); Glow — группы карт, свет которых",
        f"-- меняется по каналу клипа (Controllers/BossAnimController). Зависит только от Config/{NAME}Clips.",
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
        "\tNod = { " + ", ".join(f"{n} = {num(v, 2)}" for n, v in NOD.items()) + " },",
        "\tSway = { " + ", ".join(f"{n} = {num(v, 2)}" for n, v in SWAY.items()) + " },",
        "\tDoubleSided = { " + ", ".join(f"{n} = true" for n in INSIDE) + " },",
        "\tBody = { " + ", ".join(f"Vector2.new({num(x, 2)}, {num(z, 2)})" for x, z in body) + " },",
        f"\tRoom = {{ Min = {vec(lo)}, Max = {vec(hi)} }},",
        f"\tCrown = {num(crown, 3)},",
        f"\tBreath = {{ Part = \"Head\", At = {vec(MOUTH[0])}, Dir = {vec(MOUTH[1])} }},",
        "\tGlow = { " + ", ".join(lua_str(k) for k in GLOW) + " },",
        "\t-- случайные дела в стойке: раз в Every ± Spread секунд, у всех игроков одни и те же (Shared/BossClips)",
        "\tIdle = { Every = 9, Spread = 2, Clips = { " + ", ".join(lua_str(k) for k in DEEDS) + " } },",
        "\t-- дела босса, живущего на крыше музея (Shared/RoofBossLife): клип и сколько секунд; Room — и по ним, низ — подошвы",
        "\tRoof = { " + ", ".join(f"{{ {lua_str(k)}, {num(long[k], 3)} }}" for k in DEEDS) + " },",
        "}",
    ]
    print(f"YETI_GAME рога в стойке {stand:.2f}, выше всего {crown:.2f} ({max(horns, key=horns.get)}); место на крыше {np.round(lo, 2)} … {np.round(hi, 2)}; контур тела {np.round(body.min(0), 1)} … {np.round(body.max(0), 1)}, точек {len(body)}")
    for kind, name in ATTACK.items():
        t = {"smash": 0.7, "ice_clap": 0.75}[name]
        j = full[name][round(t * FPS)]
        q = world(rig, j, "HandL", "HandR", "FingersL", "FingersR")
        print(f"YETI_GAME {name} ({kind}): кулаки в миг касания x {np.round(q.min(0)[0], 1)}…{np.round(q.max(0)[0], 1)}, y {np.round(q.min(0)[1], 1)}…{np.round(q.max(0)[1], 1)}, z {np.round(q.min(0)[2], 1)}…{np.round(q.max(0)[2], 1)}")
    return "\n".join(out) + "\n"


def clip_text(rig, name, js, title, events, glow, long):
    js, count = thin(js, RATE.get(name, 30))
    loop = name in LOOPS
    rows = [rig.joints(j) for j in (js[:-1] if loop else js)]
    moved = [k for k in rig.order if any(np.abs(r[k][0]).max() > 5e-4 for r in rows)]
    data = []
    for r in rows:
        out = []
        for k in rig.order:
            out += [short(v, 4) for v in quat(r[k][1])]
            if k in moved:
                out += [short(v, 3) for v in r[k][0]]
        data.append("\t\t" + ",".join(out) + ",")
    a, b = (("sleep" if name == "sleep_idle" else "combat",) * 2) if loop else ENDS.get(name, ("combat", "combat"))
    own = levels(name, glow)
    text = "\n".join([
        f"-- Клип «{title}» {TITLE}. Сгенерировано {HERE} — руками не править.",
        "-- data: по кадрам, в каждом — части по Order: кватернион qx, qy, qz, qw, а у частей из moved ещё сдвиг x, y, z —",
        "-- Transform сустава; levels — каналы: время, число, … (пар из пасти 0…1 и яркость карт свечения).",
        "-- Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "", "return {",
        f"\tname = {lua_str(name)},", f"\ttitle = {lua_str(title)},", f"\tduration = {num(long, 5)},",
        f"\tloop = {'true' if loop else 'false'},", f"\tfps = {num(count / long, 4)},", f"\tframes = {len(rows)},",
        f"\tstartPose = {lua_str(a.replace('stand', 'combat'))},", f"\tendPose = {lua_str(b.replace('stand', 'combat'))},",
        "\tevents = { " + ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in events.items()) + " },",
        "\tlevels = {", *[f"\t\t{k} = {{ " + ", ".join(f"{num(t, 3)}, {num(v, 2)}" for t, v in q) + " }," for k, q in own.items()], "\t},",
        "\tmoved = { " + ", ".join(lua_str(k) for k in moved) + " },", "\tdata = {", *data, "\t},", "}", ""])
    assert len(text) < LIMIT, (name, len(text))
    print(f"YETI_GAME {name:12s} {long:.3f} с · кадров {len(rows):3d} · сдвигается частей {len(moved):2d} · знаков {len(text)} · каналов {len(own)}, точек {sum(map(len, own.values()))}")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Yeti()
    if len(sys.argv) > 1:
        full, titles, events, glow = load(sys.argv[1])
    else:
        _, full, _, clips, glow = make()
        titles, events = {n: c.title for n, c in clips.items()}, {n: c.events for n, c in clips.items()}
    names = [n for n in full if n not in SKIP]
    long = {n: (len(full[n]) - 1) / FPS for n in names}
    config = os.path.join(ROOT, "src", "shared", "Config")
    write(os.path.join(config, NAME + "Rig.luau"), rig_text(rig, full, long))
    folder = os.path.join(config, NAME + "Clips")
    os.makedirs(folder, exist_ok=True)
    modules = {n: "".join(w.capitalize() for w in n.split("_")) for n in names}
    for n in names:
        write(os.path.join(folder, modules[n] + ".luau"), clip_text(rig, n, full[n], titles[n], events[n], glow[n], long[n]))
    write(os.path.join(folder, "init.luau"), "\n".join([
        f"-- Клипы {TITLE}: имя → данные клипа (модуль загружается при первом обращении).",
        f"-- Сгенерировано {HERE} — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "",
        "local loaders = {", *[f"\t{k} = function()\n\t\treturn require(script.{v})\n\tend," for k, v in modules.items()], "}", "",
        "local Clips = {}", "", "Clips.Names = { " + ", ".join(lua_str(k) for k in modules) + " }", "",
        "-- Данные клипа name (nil — такого клипа нет).", "function Clips.Load(name: string): any",
        "\tlocal load = loaders[name]", "\treturn if load then load() else nil", "end", "", "return Clips", ""]))
    print(f"YETI_GAME клипов {len(modules)}")


if __name__ == "__main__":
    main()
