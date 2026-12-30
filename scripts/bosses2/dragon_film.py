"""Ролик и листы кадров движений Дракона (D142 п. 14): порядок показа, переходы между клипами как в игре, камера, герой, подписи.

Камера — на высоте глаз игрока, в три четверти; каждый удар — дважды: спереди и сбоку. Кадры рисует
scripts/blender/bosses2/dragon2_motion_show.py, здесь — сцена (json) и сборка: ролик MP4 без звука или лист кадров.
Запуск: python scripts/bosses2/dragon_film.py scene <клипы.json> <сцена.json> [draft|fixes]    — клипы из dragon_moves.py --show; draft — все клипы подряд, по разу;
        fixes — короткий показ правок
        python scripts/bosses2/dragon_film.py film <сцена.json> <папка кадров> <ролик.mp4>
        python scripts/bosses2/dragon_film.py sheet <сцена.json> <папка кадров> <лист.jpg> <отрывок…>
Устройство — по образцу sphinx_film.py (копия: чужой файл правит другой чат).
Зависит от: dragon_body.py; av (PyAV), numpy, Pillow.
"""

import json
import math
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dragon_body import RY, Dragon, exp, log, pack, smooth  # noqa: E402
from fist_rig import mat  # noqa: E402

RATE = 30
FADE, SOFT = 0.18, 0.32  # переход между клипами в ролике, с; в шаг и поворот и из них — мягче (в игре — этап 4, docs/bosses2/BOSS10.md)
HEAD_Y = 19.0  # на что смотрит камера, стады
# имя отрывка, клип, секунд до него в стойке, сколько после, ракурс, подпись
PLAN = [
    ("idle", None, 3.6, 0, "n", "Стойка: дышит, переносит вес, хвост ходит волной"),
    ("growl", "idle_growl", 0, 0.1, "n", "Дело 1: тихо рыкнул, в пасти виден огонь"),
    ("wings", "idle_wings", 0.1, 0.1, "f", "Дело 2: расправил и сложил крылья"),
    ("scrape", "idle_scrape", 0.1, 0.1, "h", "Дело 3: поскрёб когтями землю"),
    ("tilt", "idle_tilt", 0.1, 0.1, "e", "Дело 4: наклонил голову к игроку и прищурился"),
    ("walk", "walk", 0.3, 0.3, "w", "Шаг"),
    ("turnL", "turn_step_left", 0.1, 0.1, "q", "Поворот на месте влево"),
    ("turnR", "turn_step_right", 0.1, 0.2, "q", "Поворот на месте вправо"),
    ("clawF", "claw_swipe", 0.3, 0.3, "f", "Удар лапой: спереди"),
    ("clawS", "claw_swipe", 0.3, 0.3, "sr", "Удар лапой: сбоку"),
    ("biteF", "bite", 0.3, 0.3, "f", "Укус: спереди"),
    ("biteS", "bite", 0.3, 0.3, "s", "Укус: сбоку"),
    ("windF", "wing_buffet", 0.3, 0.3, "f", "Удар крыльями: спереди"),
    ("windS", "wing_buffet", 0.3, 0.3, "s", "Удар крыльями: сбоку"),
    ("tailF", "tail_strike", 0.3, 0.3, "ft", "Удар хвостом: спереди"),
    ("tailS", "tail_strike", 0.3, 0.3, "s", "Удар хвостом: сбоку"),
    ("fireF", "magic_volley", 0.2, 0.2, "f", "Залп: вдох, огонь поднимается, выдох — спереди"),
    ("fireS", "magic_volley", 0.2, 0.2, "s", "Залп: вдох, огонь поднимается, выдох — сбоку"),
    ("hit", "hit", 0.25, 0.4, "q", "Получил удар"),
    ("roar", "roar", 0.2, 0.2, "f", "Рык"),
    ("victory", "victory", 0.2, 0.2, "f", "Победа"),
    ("defeat", "defeat", 0.2, 0.2, "q", "Поражение"),
    ("doze", "fall_asleep", 0.2, 0, "q", "Засыпает"),
    ("sleep", "sleep_idle", 0, 0, "l", "Сон"),
    ("wake", "wake", 0, 0.5, "q", "Просыпается и встаёт"),
]
# короткий показ правок D142 п. 16: только движения, где части заходили друг в друга или в землю
FIXES = [
    ("roar", "roar", 0.2, 0.1, "f", "Рык: челюсть не входит в шею"),
    ("fire", "magic_volley", 0.1, 0.1, "sn", "Залп: челюсть не входит в шею"),
    ("biteS", "bite", 0.1, 0.1, "sn", "Укус: крылья не задевают наплечники"),
    ("tail", "tail_strike", 0.1, 0.1, "ft", "Удар хвостом: челюсть не входит в грудь"),
    ("victory", "victory", 0.1, 0.1, "q", "Победа"),
    ("defeat", "defeat", 0.1, 0.2, "b", "Поражение: живот лежит на земле, крылья не режут бок"),
    ("doze", "fall_asleep", 0.2, 0, "q", "Засыпает: крылья сначала отходят от спины, потом ложатся"),
    ("sleep", "sleep_idle", 0, 0, "l", "Сон: живот, подбородок и хвост лежат на земле"),
    ("wake", "wake", 0, 0.3, "q", "Просыпается и встаёт"),
]
LONG = {"walk": 4.1, "sleep_idle": 4.4, "turn_step_left": 2.1, "turn_step_right": 2.1}  # сколько показывать циклы, с
SPIN = {"turn_step_left": 50.0, "turn_step_right": -50.0}  # градусов в секунду
# ракурс: угол от лица (плюс — к левому боку), даль, угол зрения, на что смотрит по высоте
VIEWS = {"l": (40, 68, 36, 9.5), "n": (30, 76, 39, HEAD_Y), "h": (-26, 66, 41, 16.5), "e": (12, 58, 34, 25.0), "q": (34, 84, 39, 19.0), "f": (10, 88, 40, 19.5), "ft": (28, 88, 39, 17.5), "s": (82, 104, 39, 23.0), "sr": (-82, 104, 39, 23.0), "sn": (62, 80, 40, 19.0), "b": (58, 78, 38, 14.0), "w": (42, 86, 38, 18.5)}
SPOTS = {"q": (-15, 0, 23), "n": (-13, 0, 25), "h": (12, 0, 24), "e": (-7.5, 0, 31), "l": (-13, 0, 27), "w": (-19, 0, 17), "f": (-15, 0, 26), "ft": (21, 0, 17), "s": (3, 0, 33), "sr": (-3, 0, 31), "sn": (-3, 0, 33), "b": (-9, 0, 30)}  # где стоит герой
EYE = 5.0  # высота глаз игрока


def scene(src, dst, draft=None):
    rig = Dragon()
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    clips = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    joints = {n: [rig.joints(j) for j in js] for n, js in clips.items()}
    stand, glows = joints["combat_idle"], data["glow"]
    plan = [q for q in (FIXES if draft == "fixes" else PLAN) if q[1] in (None, *clips)]
    long = {**LONG, **({"sleep_idle": 3.2} if draft == "fixes" else {})}
    if draft == "draft":
        seen = set()
        plan = [q for q in plan if q[1] and not (q[1] in seen or seen.add(q[1]))]
    frames, marks = [], []
    state = {"last": None, "from": None, "since": 0.0, "idle": 0.0, "z": 0.0, "yaw": 0.0}

    def push(t, clip, view, glow):
        """Кадр: суставы t; смена клипа — плавный переход от того, что было на экране."""
        if clip != state["last"]:
            state["fade"] = SOFT if {clip, state["last"]} & set(SPIN) | {clip, state["last"]} & {"walk"} else FADE
            state["from"], state["since"], state["last"] = state.get("shown"), 0.0, clip
        w = smooth(state["since"] / state["fade"]) if state["from"] else 1.0
        if w < 1:
            t = {k: (state["from"][k][0] * (1 - w) + p * w, exp(log(m @ state["from"][k][1].T) * w) @ state["from"][k][1]) for k, (p, m) in t.items()}
            glow = [a * (1 - w) + b * w for a, b in zip(state["light"], glow)]
        state["shown"], state["since"], state["light"] = t, state["since"] + 1 / RATE, glow
        j = rig.back(t)
        axis = np.array([0, 0, rig.at((0, 1706, 0))[2]])  # dragon_moves.AXIS: ось поворота — между стоп
        off = np.array([0, 0, state["z"]]) + axis
        r = RY(state["yaw"])
        j = {k: (r @ (p - axis) + off, r @ m) for k, (p, m) in j.items()}
        yaw, far, fov, high = VIEWS[view]
        a = math.radians(yaw)
        mid = np.array([0, high, state["z"]])
        eye = np.array([math.sin(a) * far, EYE, math.cos(a) * far + mid[2]])
        spot = SPOTS[view]
        spot = np.array(spot) + (0, 0, state["z"])
        way = np.array([0, 0, state["z"]]) - spot
        frames.append({"parts": pack(j), "glow": [round(float(q), 3) for q in glow], "cam": [round(float(v), 3) for v in (*eye, *mid, fov)], "hero": [[round(float(v), 3) for v in spot], round(math.degrees(math.atan2(way[0], way[2])), 1)]})

    def idle(seconds, view):
        for _ in range(int(round(seconds * RATE))):
            k = int(round(state["idle"] * 60)) % (len(stand) - 1)
            push(stand[k], "combat_idle", view, glows["combat_idle"][k])
            state["idle"] += 1 / RATE

    for key, clip, before, after, view, title in plan:
        state["z"] = state["yaw"] = 0.0
        if draft == "draft":
            before = after = 0.0
        a = len(frames)
        idle(before, view)
        at = len(frames)
        if clip in long or (draft and clip == "combat_idle"):
            rows, n = joints[clip], int(round(long.get(clip, 3.6) * RATE))
            at_frame = 0.0
            for i in range(n):
                k = smooth((i + 1) / 9) * smooth((n - i) / 9) if clip in SPIN or clip == "walk" else 1.0  # разгон и остановка: клип и ход замедляются вместе, стопа не едет
                if clip == "walk":
                    state["z"] += data["walk"] / RATE * k
                state["yaw"] += SPIN.get(clip, 0.0) / RATE * k
                q = int(round(at_frame)) % (len(rows) - 1)
                push(rows[q], clip, view, glows[clip][q])
                at_frame += 2 * k
        elif clip:
            for i in range(0, len(joints[clip]), 2):
                push(joints[clip][i], clip, view, glows[clip][i])
        state["idle"] = 0.0 if clip else state["idle"]
        idle(after, view)
        marks.append({"key": key, "clip": clip, "from": a, "start": at, "to": len(frames), "title": title})
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"fps": RATE, "frames": frames, "marks": marks}, f, ensure_ascii=False)
    print("DRAGON_FILM", dst, "кадров", len(frames), "секунд", round(len(frames) / RATE, 2))
    for m in marks:
        print(" ", m["key"], m["from"], m["start"], m["to"])


def font(size):
    from PIL import ImageFont
    return ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size)


def film(src, folder, dst):
    import av
    from PIL import Image, ImageDraw
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    marks, total = data["marks"], len(data["frames"])
    big = font(30)
    with av.open(dst, "w", options={"movflags": "faststart"}) as out:
        v = out.add_stream("libx264", rate=RATE)
        v.width, v.height, v.pix_fmt, v.time_base = 1280, 720, "yuv420p", Fraction(1, RATE)
        v.options = {"crf": "20", "preset": "slow"}
        for i in range(total):
            mark = [m for m in marks if m["from"] <= i][-1]
            with Image.open(os.path.join(folder, f"{i:05d}.jpg")) as im:
                im = im.convert("RGB")
            if im.size != (1280, 720):
                im = im.resize((1280, 720), Image.LANCZOS)
            d = ImageDraw.Draw(im, "RGBA")
            wide = d.textlength(mark["title"], font=big)
            d.rounded_rectangle((640 - wide / 2 - 18, 660, 640 + wide / 2 + 18, 706), 10, fill=(14, 16, 22, 190))
            d.text((640, 682), mark["title"], font=big, fill=(245, 240, 225), anchor="mm")
            frame = av.VideoFrame.from_image(im)
            frame.pts, frame.time_base = i, Fraction(1, RATE)
            out.mux(v.encode(frame))
        out.mux(v.encode())
    print("FILM", dst, "секунд", round(total / RATE, 2), "МБ", round(os.path.getsize(dst) / 1e6, 1))


def sheet(src, folder, dst, *keys):
    """Лист: по кадру каждые 0,1 с, отрывок за отрывком."""
    from PIL import Image, ImageDraw
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    rows, wide, high, cols = [], 506, 380, 5
    for key in keys:
        m = next(q for q in data["marks"] if q["key"] == key)
        n = len([1 for _ in range(m["start"], m["to"], 3)])
        for q in range(n):
            i = m["start"] + q * 3
            with Image.open(os.path.join(folder, f"{i:05d}.jpg")) as im:
                w, h = im.size
                side = int(h * wide / high)
                im = im.convert("RGB").crop(((w - side) // 2, 0, (w + side) // 2, h)).resize((wide, high), Image.LANCZOS)
            ImageDraw.Draw(im).text((10, 6), f"{q / 10:.1f} с", font=font(26), fill=(255, 250, 220), stroke_width=3, stroke_fill=(20, 20, 26))
            rows.append(im)
        while len(rows) % cols and key != keys[-1]:
            rows.append(Image.new("RGB", (wide, high), (24, 26, 32)))
    im = Image.new("RGB", (cols * wide, -(-len(rows) // cols) * high), (24, 26, 32))
    for k, r in enumerate(rows):
        im.paste(r, (k % cols * wide, k // cols * high))
    im.save(dst, quality=90)
    print("SHEET", dst, im.size)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"scene": scene, "film": film, "sheet": sheet}[sys.argv[1]](*sys.argv[2:])
