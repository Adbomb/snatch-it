"""Дракон (D142 п. 18) для игры: клипы dragon_moves.py → Config/Boss10Dragon2Rig.luau и Config/Boss10Dragon2Clips/.

Файлы в src писать только этим скриптом, руками не править. Клип — суставы (Transform) по кадрам, формат Shared/BossClips.
Кадров в секунду — чтобы модуль влез в предел (200 000 знаков): удары и шаг — 60, сон — 20, остальное — 30.
На крыше музея крылья в стойке уже и выше (владелец, D142 п. 18): клип roof_… — тот же клип, в файле только крылья, остальное берётся из него (base).
Место на крыше (Room) — по телу, лапам и хвосту во всех позах, в которых он там бывает, крылья не в счёт: раскрытые выходят за край. Рост —
по рогам (Crown). Свет огня — канал glow клипа: грудь, горло, пасть; ключи — где ломаная отходит от кадров меньше чем на GLOW.
Мягкая кожа — Soft: за какие суставы держатся вершины каждой мягкой части (доли — в самом меше, assets/models/Boss10Dragon2.solid.json).
Запуск: python scripts/bosses2/dragon_game.py [готовые_кадры.json] — без файла клипы считаются заново (около минуты).
Зависит от: dragon_moves.py, dragon_body.py, brute_game.py (short, thin, pose12), boss4_to_luau.py (запись Luau).
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from boss4_to_luau import LIMIT, lua_str, num, vec, write  # noqa: E402
from brute_game import pose12, short, thin  # noqa: E402
from dragon_body import FPS, HUNG, MODEL, ROOT, Dragon, Solid  # noqa: E402
from dragon_moves import ENDS, LOOPS, MAKE, RATE, ROOFED, make, plain  # noqa: E402
from fist_rig import mat, quat  # noqa: E402
from scipy.spatial import ConvexHull  # noqa: E402

NAME, HERE = "Boss10Dragon2", "scripts/bosses2/dragon_game.py"
TITLE = "босса 10 «Дракон» (новая модель, D142 п. 18)"
SPEED = {"sleep_idle": 20, "walk": 60, "claw_swipe": 60, "bite": 60, "wing_buffet": 60, "tail_strike": 60, "hit": 60}  # кадров в секунду, остальные — 30
ATTACK = {"claw": "claw_swipe", "bite": "bite", "tail": "tail_strike", "wings": "wing_buffet", "volley": "magic_volley"}
DEEDS = ("idle_growl", "idle_wings", "idle_scrape", "idle_tilt")
STATES = ("combat_idle", "wake", "fall_asleep", "victory")  # клипы состояний, у которых на крыше свой
SKIP = ("roar",)  # в игре рычать негде: у победы свой клип
WINGS = tuple(n for n in HUNG if n.startswith(("Wing", "Finger")))
# в показе поимки суставы босса качаются на 5–19° вокруг своих осей (CaptureFx.Joints) — этим нельзя: веки легли бы на щёки, наплечник вошёл бы в
# грудь, крыло перестало бы быть одной плоскостью; шея вместе с головой ходила бы на ±38°, и длинная морда закрывала бы глаза
STILL = ("Neck", "BrowL", "BrowR", "LidL", "LidR", "PadL", "PadR", *WINGS)
SHOW = {"Neck": (13, 0, 0)}  # как они там стоят, градусы: шея наклонена к низкой камере
NOD = {"Head": 0}  # какую долю жеста головы вверх берёт сустав: закинутая длинная морда закрыла бы глаза
SWAY = {"Torso": 0.35, "Head": 0.35}  # и долю качания, пока он рвётся: туловище и голова складывались, морда уходила вверх и прятала глаза (видно в Studio)
DOUBLE = ("WingArmL", "WingArmR", "WingForeL", "WingForeR", "PadL", "PadR", "FootL", "FootR")  # в щели видна изнанка только у них
HEAD = ("Neck", "Head", "Jaw", "BrowL", "BrowR", "LidL", "LidR")
FIRE = (("Torso", "Pelvis"), ("Neck",), ("Head", "Jaw"))  # свет огня: грудь, горло, пасть
GLOW = 0.03
MOUTH = (0, 1300, 662)  # середина раскрытой пасти, точка листа: отсюда летит залп
LOW = 14.0  # контур для ближнего боя — по тому, что ниже: морда, грудь и крылья бойцу не мешают
# кости мягкой кожи в покое: оси Roblox повёрнуты так, как их кладёт FBX из Blender (boss2_export: кость вдоль +Y); по импорту 2026-12-30, сверяет dragon_ids.py
BONE = (-1, 0, 0, 0, 0, -1, 0, -1, 0)


def load(path):
    """Готовые кадры dragon_moves.py --show: клипы, свет, названия, события."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    full = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    assert set(full) == {*MAKE, *("roof_" + n for n in ROOFED)}, "в файле не все клипы"
    return full, data["glow"], data["titles"], data["events"]


def around(solid, js, names, every=3):
    """Габарит частей names во всех кадрах — по самой коже."""
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for j in [*js[::every], js[-1]]:
        for n in names:
            v = solid.verts(j, n)
            lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
    return lo, hi


def keys_of(rows, step):
    """Дорожка из трёх чисел по кадрам → ключи (секунда, три числа): прямые между ними отходят от кадров меньше чем на GLOW."""
    v, keep = np.array(rows, float), {0, len(rows) - 1}

    def split(a, b):
        if b - a < 2:
            return
        w = np.linspace(0, 1, b - a + 1)[:, None]
        far = np.abs(v[a : b + 1] - (v[a] + (v[b] - v[a]) * w)).max(1)
        i = a + int(far.argmax())
        if far.max() > GLOW:
            keep.add(i)
            split(a, i)
            split(i, b)

    split(0, len(rows) - 1)
    return [(i * step, *v[i]) for i in sorted(keep)]


def rig_text(rig, full, long):
    parts, order, solid = rig.data["parts"], rig.order, Solid(rig)
    body = [n for n in order if n not in WINGS]
    stance = full["combat_idle"][0]
    keys = {"combat": stance, "stand": stance, "sleep": full["sleep_idle"][0]}
    roof = [j for n in ("sleep_idle", *("roof_" + n for n in ROOFED)) for j in full[n]]
    lo, hi = around(solid, roof, body)
    lo[1] = 0.0
    wide = around(solid, roof, WINGS)
    crown = float(solid.verts(stance, "Head")[:, 1].max())
    # контур тела сверху — по тому, что стоит на высоте бойца: лапы, ноги, начало хвоста
    low = np.concatenate([solid.verts(stance, n) for n in body if not n.startswith(("Tail3", "Tail4", "Club"))])
    low = low[low[:, 1] < LOW][:, [0, 2]]
    edge = low[ConvexHull(low).vertices]
    p, m = full["magic_volley"][int(round(1.95 * FPS))]["Head"]
    mouth = p + m @ (rig.at(MOUTH) - rig.pivot["Head"])
    with open(MODEL + ".solid.json", encoding="utf-8") as f:
        hold = {n: q["hold"] for n, q in json.load(f)["parts"].items()}
    soft = {n: sorted({b for row in hold[n] for b, _ in row}, key=order.index) for n in order}
    soft = {n: q for n, q in soft.items() if q != [n]}
    out = [
        f"-- Скелет {TITLE} для Motor6D: части, точки вращения, габариты, позы и клипы.",
        f"-- Сгенерировано {HERE} — руками не править. Оси Roblox, стады; лицо смотрит в +Z модели. pivot — точка",
        "-- вращения в покое (подошвы на y = 0), center и size — габарит меша от неё. AttackClips — вид выпада → клип; Turn — шаг на месте",
        "-- при повороте модели; Fade, CatchUpIn, Blend — мягкие переходы (Shared/PoseFade, Shared/BossClips): шаг и поворот набирают силу за Blend",
        "-- секунд; HeadParts — вздрагивают при ударе поверх выпада; Still — в показе поимки не качаются, Show — как они там стоят,",
        "-- Nod и Sway — какую долю жеста головы вверх и качания берёт сустав (World/CaptureFx); DoubleSided — части, у которых видна изнанка.",
        "-- Soft — мягкая кожа: за какие суставы держится меш части (кости, Services/BossService), BoneTurn — поворот костей в покое.",
        "-- Fire — чьё свечение ведёт канал glow клипа: грудь, горло, пасть (Controllers/BossAnimController).",
        "-- Body — контур тела сверху (X, Z) для дальности ближнего боя, VolleyOrigin — пасть в миг залпа, от корня модели.",
        "-- Room — сколько места занимает на крыше музея по телу, лапам и хвосту (раскрытые крылья выходят за край — решение владельца,",
        "-- D142 п. 17), Wings — докуда крылья в тех же позах, Crown — рост по рогам в стойке: крылья выше (Shared/RoofBossRules).",
        f"-- RoofClips — клипы состояний, которые на крыше свои: крылья уже и выше. Зависит только от Config/{NAME}Clips.",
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
    turn = lambda q: ", ".join(f"math.rad({a})" if a else "0" for a in q)  # noqa: E731
    out += [
        "\t},",
        f"\tClips = require(script.Parent.{NAME}Clips),",
        "\tAttackClips = { " + ", ".join(f"{k} = {lua_str(v)}" for k, v in ATTACK.items()) + " },",
        f"\tAttackDefault = {lua_str(ATTACK['claw'])},",
        f"\tTurn = {{ Rate = {num(RATE, 3)}, Left = \"turn_step_left\", Right = \"turn_step_right\", Degrees = {num(RATE * long['turn_step_left'], 3)} }},",
        "\tCatchUpIn = 0.25, -- с: выпад без плана набирает силу до попадания",
        "\tFade = { Time = 0.25, Jump = 12 }, -- с и градусов",
        "\tBlend = { Walk = 0.32, Turn = 0.32 }, -- с",
        "\tHeadParts = { " + ", ".join(lua_str(n) for n in HEAD) + " },",
        "\tStill = { " + ", ".join(lua_str(n) for n in STILL) + " },",
        "\tShow = { " + ", ".join(f"{n} = CFrame.Angles({turn(q)})" for n, q in SHOW.items()) + " },",
        "\tNod = { " + ", ".join(f"{n} = {v}" for n, v in NOD.items()) + " },",
        "\tSway = { " + ", ".join(f"{n} = {v}" for n, v in SWAY.items()) + " },",
        "\tDoubleSided = { " + ", ".join(f"{n} = true" for n in DOUBLE) + " },",
        "\tSoft = {",
        *[f"\t\t{n} = {{ " + ", ".join(lua_str(b) for b in q) + " }," for n, q in soft.items()],
        "\t},",
        "\tBoneTurn = CFrame.new(0, 0, 0, " + ", ".join(map(str, BONE)) + "),",
        "\tFire = { " + ", ".join("{ " + ", ".join(lua_str(n) for n in q) + " }" for q in FIRE) + " },",
        "\tBody = { " + ", ".join(f"Vector2.new({num(x, 2)}, {num(z, 2)})" for x, z in edge) + " },",
        f"\tVolleyOrigin = {vec(mouth)},",
        f"\tRoom = {{ Min = {vec(lo)}, Max = {vec(hi)} }},",
        f"\tWings = {{ Min = {vec(wide[0])}, Max = {vec(wide[1])} }},",
        f"\tCrown = {num(crown, 3)},",
        "\t-- случайные дела в стойке: раз в Every ± Spread секунд, у всех игроков одни и те же (Shared/BossClips)",
        "\tIdle = { Every = 9, Spread = 2, Clips = { " + ", ".join(lua_str(k) for k in DEEDS) + " } },",
        "\t-- дела босса, живущего на крыше музея (Shared/RoofBossLife): клип и сколько секунд; Room — и по ним, низ — подошвы",
        "\tRoof = { " + ", ".join(f"{{ {lua_str('roof_' + k)}, {num(long[k], 3)} }}" for k in DEEDS) + " },",
        "\tRoofClips = { " + ", ".join(f"{k} = {lua_str('roof_' + k)}" for k in STATES) + " },",
        "}",
    ]
    print(f"DRAGON_GAME рога {crown:.2f}; место на крыше {np.round(lo, 2)} … {np.round(hi, 2)}; крылья {np.round(wide[0], 2)} … {np.round(wide[1], 2)}; пасть в залпе {np.round(mouth, 2)}; "
          f"контур {len(edge)} точек: x {edge[:, 0].min():.1f}…{edge[:, 0].max():.1f}, z {edge[:, 1].min():.1f}…{edge[:, 1].max():.1f}; мягких частей {len(soft)}")
    return "\n".join(out) + "\n"


def clip_text(rig, name, js, fire, title, events, long):
    own = plain(name)
    js, count = thin(js, SPEED.get(own, 30))
    loop, only = own in LOOPS, own != name
    rows = [rig.joints(j) for j in (js[:-1] if loop else js)]
    order = [n for n in rig.order if not only or n in WINGS]
    moved = [k for k in order if any(np.abs(r[k][0]).max() > 5e-4 for r in rows)]
    data = []
    for r in rows:
        line = []
        for k in order:
            line += [short(v, 4) for v in quat(r[k][1])]
            if k in moved:
                line += [short(v, 3) for v in r[k][0]]
        data.append("\t\t" + ",".join(line) + ",")
    a, b = (("sleep" if own == "sleep_idle" else "combat",) * 2) if loop else ENDS.get(own, ("combat", "combat"))
    glow = keys_of(fire, long / (len(fire) - 1))
    text = "\n".join([
        f"-- Клип «{title}» {TITLE}. Сгенерировано {HERE} — руками не править.",
        "-- data: по кадрам, в каждом — части по Order (или только parts: остальные — как в клипе base): кватернион qx, qy, qz, qw, а у частей",
        "-- из moved ещё сдвиг x, y, z — Transform сустава. glow — свет огня: секунда, грудь, горло, пасть. Проигрыватель — Shared/BossClips.",
        "-- Ни от чего не зависит.", "", "return {",
        f"\tname = {lua_str(name)},", f"\ttitle = {lua_str(title)},", f"\tduration = {num(long, 5)},",
        f"\tloop = {'true' if loop else 'false'},", f"\tfps = {num(count / long, 4)},", f"\tframes = {len(rows)},",
        f"\tstartPose = {lua_str(a.replace('stand', 'combat'))},", f"\tendPose = {lua_str(b.replace('stand', 'combat'))},",
        *([f"\tbase = {lua_str(own)},", "\tparts = { " + ", ".join(lua_str(k) for k in order) + " },"] if only else []),
        "\tevents = { " + ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in events.items()) + " },",
        "\tglow = { " + ", ".join(", ".join((short(t, 3), short(x, 2), short(y, 2), short(z, 2))) for t, x, y, z in glow) + " },",
        "\tmoved = { " + ", ".join(lua_str(k) for k in moved) + " },", "\tdata = {", *data, "\t},", "}", ""])
    assert len(text) < LIMIT, (name, len(text))
    print(f"DRAGON_GAME {name:16s} {long:.3f} с · кадров {len(rows):3d} · сдвигается частей {len(moved):2d} · ключей света {len(glow):2d} · знаков {len(text)}")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Dragon()
    if len(sys.argv) > 1:
        full, fire, titles, events = load(sys.argv[1])
    else:
        _, full, _, clips, fire = make()
        titles, events = {n: c.title + (" (на крыше)" if n != plain(n) else "") for n, c in clips.items()}, {n: c.events for n, c in clips.items()}
    names = [n for n in full if n not in SKIP]
    long = {n: (len(full[n]) - 1) / FPS for n in names}
    for n in names:  # на крыше другие только крылья: тело берётся из основного клипа
        if n != plain(n):
            rest = [k for k in rig.order if k not in WINGS]
            far = max(float(max(np.abs(a[k][0] - b[k][0]).max(), np.abs(a[k][1] - b[k][1]).max())) for a, b in zip(full[n], full[plain(n)], strict=True) for k in rest)
            assert far < 1e-3, (n, far)
    config = os.path.join(ROOT, "src", "shared", "Config")
    write(os.path.join(config, NAME + "Rig.luau"), rig_text(rig, full, long))
    folder = os.path.join(config, NAME + "Clips")
    os.makedirs(folder, exist_ok=True)
    modules = {n: "".join(w.capitalize() for w in n.split("_")) for n in names}
    for n in names:
        write(os.path.join(folder, modules[n] + ".luau"), clip_text(rig, n, full[n], fire[n], titles[n], events[n], long[n]))
    write(os.path.join(folder, "init.luau"), "\n".join([
        f"-- Клипы {TITLE}: имя → данные клипа (модуль загружается при первом обращении).",
        f"-- Сгенерировано {HERE} — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "",
        "local loaders = {", *[f"\t{k} = function()\n\t\treturn require(script.{v})\n\tend," for k, v in modules.items()], "}", "",
        "local Clips = {}", "", "Clips.Names = { " + ", ".join(lua_str(k) for k in modules) + " }", "",
        "-- Данные клипа name (nil — такого клипа нет).", "function Clips.Load(name: string): any",
        "\tlocal load = loaders[name]", "\treturn if load then load() else nil", "end", "", "return Clips", ""]))
    print(f"DRAGON_GAME клипов {len(modules)}")


if __name__ == "__main__":
    main()
