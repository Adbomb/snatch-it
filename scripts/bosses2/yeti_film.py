"""Ролик и листы кадров движений Йети (D142 п. 16): порядок показа, переходы между клипами как в игре, камера, герой, морозный пар, подписи.

Камера — на высоте глаз игрока, в три четверти; каждый удар — дважды: спереди и сбоку. Кадры рисует
scripts/blender/bosses2/yeti2_motion_show.py, здесь — сцена (json) и сборка: ролик MP4 без звука или лист кадров.
Запуск: python scripts/bosses2/yeti_film.py scene <клипы.json> <сцена.json> [draft]    — клипы из yeti_moves.py --show; draft — все клипы подряд, по разу
        python scripts/bosses2/yeti_film.py film <сцена.json> <папка кадров> <ролик.mp4>
        python scripts/bosses2/yeti_film.py sheet <сцена.json> <папка кадров> <лист.jpg> <отрывок…>
Устройство — по образцу dragon_film.py (копия: чужой файл правит другой чат).
Зависит от: yeti_body.py; av (PyAV), numpy, Pillow.
"""

import json
import math
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yeti_body import Yeti, exp, log, pack, smooth  # noqa: E402
from fist_rig import mat  # noqa: E402

RATE = 30
FADE, SOFT = 0.18, 0.32  # переход между клипами, с — как BossAnim; в шаг и из него — мягче (в игре — число этапа 4)
HEAD_Y = 13.5  # на что смотрит камера, стады
# имя отрывка, клип, секунд до него в стойке, сколько после, ракурс, подпись
PLAN = [
    ("idle", None, 3.6, 0, "n", "Стойка: дышит, переминается, плечи и кулаки качаются следом"),
    ("frost", "idle_frost", 0, 0.1, "e", "Дело 1: вдохнул и выдохнул морозный пар"),
    ("chest", "idle_chest", 0.1, 0.1, "n", "Дело 2: ударил себя кулаками в грудь"),
    ("shake", "idle_shake", 0.1, 0.1, "h", "Дело 3: отряхнул мех волной от загривка до хвоста"),
    ("scratch", "idle_scratch", 0.1, 0.1, "r", "Дело 4: почесал бок"),
    ("walk", "walk", 0.3, 0.3, "w", "Шаг: кулаки по очереди упираются в землю"),
    ("smashF", "smash", 0.3, 0.3, "f", "Удар кулаками сверху: спереди"),
    ("smashS", "smash", 0.3, 0.3, "s", "Удар кулаками сверху: сбоку"),
    ("clapF", "ice_clap", 0.3, 0.3, "f", "Ледяной хлопок: спереди"),
    ("clapS", "ice_clap", 0.3, 0.3, "s", "Ледяной хлопок: сбоку"),
    ("hit", "hit", 0.25, 0.4, "q", "Получил удар"),
    ("roar", "roar", 0.2, 0.2, "v", "Рык"),
    ("victory", "victory", 0.2, 0.2, "v", "Победа"),
    ("defeat", "defeat", 0.2, 0.2, "q", "Поражение"),
    ("doze", "fall_asleep", 0.2, 0, "q", "Засыпает"),
    ("sleep", "sleep_idle", 0, 0, "l", "Сон"),
    ("wake", "wake", 0, 0.5, "q", "Просыпается и встаёт"),
]
LONG = {"walk": 4.2, "sleep_idle": 4.6}  # сколько показывать циклы, с
# ракурс: угол от лица (плюс — к левому боку), даль, угол зрения, на что смотрит по высоте
VIEWS = {"l": (18, 46, 38, 7.5), "n": (28, 52, 38, HEAD_Y), "h": (62, 52, 38, 12.5), "e": (24, 54, 36, 14.0), "q": (34, 56, 38, 13.0), "f": (8, 58, 40, 14.5), "s": (82, 62, 40, 14.0), "w": (42, 58, 38, 12.0), "b": (140, 56, 38, 12.5), "r": (-48, 52, 38, 12.5), "v": (14, 68, 40, 15.5)}
SPOTS = {"q": (-11, 0, 15), "n": (-11, 0, 14), "h": (9, 0, 16), "e": (-11, 0, 14), "l": (-11, 0, 15), "w": (-19, 0, 8), "f": (-12, 0, 15), "s": (0, 0, 18), "b": (12, 0, -8), "r": (9, 0, 12), "v": (-13, 0, 15)}  # где стоит герой
EYE = 5.0  # высота глаз игрока


STEAM = {"idle_frost": (1.42, 2.35, 15.0, 1.0), "roar": (0.85, 2.1, 17.0, 0.4), "victory": (0.45, 0.9, 15.0, 0.5)}  # клип → выдох с … по секунду, скорость пара (стадов/с), густота
PUFFS = []  # клубы: место, скорость, возраст, случайные числа


def breathe(j, t, clip):
    """Морозный пар этого кадра: клубы вылетают из пасти, тормозят, растут и тают. В игре — частицы."""
    dt = 1 / RATE
    a, b, speed, thick = STEAM.get(clip, (0, 0, 0, 0))
    if a <= t < b:
        p, m = j["Head"]
        for _ in range(2):
            u = np.array([math.sin(len(PUFFS) * 12.9 + t * 91), math.sin(len(PUFFS) * 7.3 + t * 57), math.sin(len(PUFFS) * 3.7 + t * 133)])
            PUFFS.append([p + m @ np.array([0.9 * u[0], -2.9 + 0.4 * u[1], 4.6]), m @ np.array([0.0, -0.42, 1.0]) * speed * (0.85 + 0.2 * u[2]) + u * 1.5, 0.0, thick * (0.8 + 0.2 * u[1])])
    rows = []
    for q in PUFFS:
        q[0], q[1], q[2] = q[0] + q[1] * dt, q[1] * (1 - 1.9 * dt) + np.array([0, 1.2 * dt, 0]), q[2] + dt
        k = q[2] / 1.15
        if k < 1:
            rows.append([*(round(float(v), 3) for v in q[0]), round(0.45 + 2.0 * k ** 0.7, 3), round(float(q[3] * 0.46 * min(q[2] / 0.12, 1) * (1 - k) ** 1.3), 3)])
    PUFFS[:] = [q for q in PUFFS if q[2] < 1.15]
    return rows


def scene(src, dst, draft=None):
    rig = Yeti()
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    clips = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    joints = {n: [rig.joints(j) for j in js] for n, js in clips.items()}
    stand, glows = joints["combat_idle"], data["glow"]
    plan = [q for q in PLAN if q[1] in (None, *clips)]
    if draft:
        seen = set()
        plan = [q for q in plan if q[1] and not (q[1] in seen or seen.add(q[1]))]
    frames, marks = [], []
    state = {"last": None, "from": None, "since": 0.0, "idle": 0.0, "z": 0.0}

    def push(t, clip, view, glow, t_clip=0.0):
        """Кадр: суставы t; смена клипа — плавный переход от того, что было на экране."""
        if clip != state["last"]:
            state["fade"] = SOFT if "walk" in (clip, state["last"]) else FADE
            state["from"], state["since"], state["last"] = state.get("shown"), 0.0, clip
        w = smooth(state["since"] / state["fade"]) if state["from"] else 1.0
        if w < 1:
            t = {k: (state["from"][k][0] * (1 - w) + p * w, exp(log(m @ state["from"][k][1].T) * w) @ state["from"][k][1]) for k, (p, m) in t.items()}
            glow = [a * (1 - w) + b * w for a, b in zip(state["light"], glow)]
        state["shown"], state["since"], state["light"] = t, state["since"] + 1 / RATE, glow
        j = rig.back(t)
        off = np.array([0, 0, state["z"]])
        j = {k: (p + off, m) for k, (p, m) in j.items()}
        yaw, far, fov, high = VIEWS[view]
        a = math.radians(yaw)
        mid = np.array([0, high, state["z"]])
        eye = np.array([math.sin(a) * far, EYE, math.cos(a) * far + mid[2]])
        spot = SPOTS[view]
        spot = np.array(spot) + (0, 0, state["z"])
        way = np.array([0, 0, state["z"]]) - spot
        frames.append({"parts": pack(j), "steam": breathe(j, t_clip, clip), "glow": [round(float(q), 3) for q in glow], "cam": [round(float(v), 3) for v in (*eye, *mid, fov)], "hero": [[round(float(v), 3) for v in spot], round(math.degrees(math.atan2(way[0], way[2])), 1)]})

    def idle(seconds, view):
        for _ in range(int(round(seconds * RATE))):
            k = int(round(state["idle"] * 60)) % (len(stand) - 1)
            push(stand[k], "combat_idle", view, glows["combat_idle"][k])
            state["idle"] += 1 / RATE

    for key, clip, before, after, view, title in plan:
        view = os.environ.get("VIEW", view)
        state["z"] = 0.0
        if draft:
            before = after = 0.0
        a = len(frames)
        idle(before, view)
        at = len(frames)
        if clip in LONG or (draft and clip == "combat_idle"):
            rows, n = joints[clip], int(round(LONG.get(clip, 3.6) * RATE))
            at_frame = 0.0
            for i in range(n):
                k = smooth((i + 1) / 9) * smooth((n - i) / 9) if clip == "walk" else 1.0  # разгон и остановка: клип и ход замедляются вместе, стопа не едет
                if clip == "walk":
                    state["z"] += data["walk"] / RATE * k
                q = int(round(at_frame)) % (len(rows) - 1)
                push(rows[q], clip, view, glows[clip][q])
                at_frame += 2 * k
        elif clip:
            for i in range(0, len(joints[clip]), 2):
                push(joints[clip][i], clip, view, glows[clip][i], i / 60)
        state["idle"] = 0.0 if clip else state["idle"]
        idle(after, view)
        marks.append({"key": key, "clip": clip, "from": a, "start": at, "to": len(frames), "title": title})
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"fps": RATE, "frames": frames, "marks": marks}, f, ensure_ascii=False)
    print("YETI_FILM", dst, "кадров", len(frames), "секунд", round(len(frames) / RATE, 2))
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
