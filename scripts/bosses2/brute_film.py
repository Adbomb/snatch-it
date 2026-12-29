"""Ролик и листы кадров движений Барахольщика (D142 п. 14): порядок показа, переходы между клипами как в игре, камера, герой, подписи.

Камера — на высоте глаз игрока, в три четверти; каждый удар — дважды: спереди и сбоку. Кадры рисует
scripts/blender/bosses2/brute2_motion_show.py, здесь — сцена (json) и сборка: ролик MP4 без звука или лист кадров.
Запуск: python scripts/bosses2/brute_film.py scene <клипы.json> <сцена.json>            — клипы из brute_moves.py --show
        python scripts/bosses2/brute_film.py film <сцена.json> <папка кадров> <ролик.mp4>
        python scripts/bosses2/brute_film.py sheet <сцена.json> <папка кадров> <лист.jpg> <отрывок…>
Зависит от: brute_body.py, brute_clip.py; av (PyAV), numpy, Pillow.
"""

import json
import math
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brute_body import Brute, about, exp, log, pack, smooth  # noqa: E402
from fist_rig import mat  # noqa: E402

RATE = 30
FADE = 0.18  # переход между клипами, с — как BossAnim
GEAR = 24.0  # большая шестерня, градусов в секунду
HEAD_Y = 10.2  # на что смотрит камера, стады
# имя отрывка, клип, секунд до него в стойке, сколько после, ракурс, подпись
PLAN = [
    ("idle", None, 3.6, 0, "n", "Стойка: дышит, переваливается, косится по сторонам"),
    ("heave", "idle_heave", 0, 0.25, "n", "Дело 1: подкинул рюкзак спиной"),
    ("sly", "idle_sly", 0.15, 0.25, "n", "Дело 2: хитро огляделся"),
    ("knock", "idle_knock", 0.15, 0.25, "r", "Дело 3: стукнул крюком по железной руке — шестерня провернулась"),
    ("sigh", "idle_sigh", 0.15, 0.25, "z", "Дело 4: тяжело вздохнул, видна топка"),
    ("walk", "walk", 0.4, 0.5, "w", "Шаг вразвалку: рюкзак тянет назад и в стороны"),
    ("hookF", "hook", 0.35, 0.35, "f", "Удар 1, крюк: спереди"),
    ("hookS", "hook", 0.35, 0.35, "s", "Удар 1, крюк: сбоку"),
    ("slamF", "slam", 0.35, 0.35, "f", "Удар 2, железный кулак в землю: спереди"),
    ("slamS", "slam", 0.35, 0.35, "sr", "Удар 2, железный кулак в землю: сбоку"),
    ("hit", "hit", 0.3, 0.6, "q", "Получил удар"),
    ("roar", "roar", 0.2, 0.4, "f", "Рык"),
    ("victory", "victory", 0.2, 0.3, "v", "Победа"),
    ("defeat", "defeat", 0.2, 0.4, "q", "Поражение"),
    ("doze", "fall_asleep", 0.2, 0, "q", "Засыпает"),
    ("sleep", "sleep_idle", 0, 0, "l", "Сон"),
    ("wake", "wake", 0, 0.9, "q", "Просыпается и встаёт"),
]
WALK, SLEEP = 4.3, 4.2  # сколько показывать шаг и сон, с
# ракурс: угол от лица (плюс — к левому боку), даль, угол зрения, на что смотрит по высоте
VIEWS = {"l": (30, 31, 32, 6.4), "n": (32, 35, 34, 9.4), "z": (12, 33, 34, 9.4), "v": (28, 41, 35, 11.0), "q": (32, 40, 34, HEAD_Y), "r": (-34, 34, 34, 9.4), "f": (10, 40, 35, HEAD_Y), "s": (88, 43, 35, 11.4), "sr": (-88, 41, 35, HEAD_Y), "w": (38, 40, 34, HEAD_Y)}
EYE = 5.0  # высота глаз игрока


def scene(src, dst):
    rig = Brute()
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    clips = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    joints = {n: [rig.joints(j) for j in js] for n, js in clips.items()}
    stand, sleep = joints["combat_idle"], joints["sleep_idle"]
    frames, marks, clock = [], [], 0
    state = {"last": None, "from": None, "since": 0.0, "idle": 0.0, "z": 0.0}

    def push(t, clip, view, lead=0.0):
        """Кадр: суставы t; смена клипа — плавный переход от того, что было на экране."""
        nonlocal clock
        if clip != state["last"]:
            state["from"], state["since"], state["last"] = state.get("shown"), 0.0, clip
        w = smooth(state["since"] / FADE) if state["from"] else 1.0
        if w < 1:
            t = {k: (state["from"][k][0] * (1 - w) + p * w, exp(log(m @ state["from"][k][1].T) * w) @ state["from"][k][1]) for k, (p, m) in t.items()}
        state["shown"], state["since"] = t, state["since"] + 1 / RATE
        j = rig.back(t)
        p, m = j["GearSack"]
        j["GearSack"] = (p, m @ about(rig.gear_sack, GEAR * clock / RATE))
        off = np.array([0, 0, state["z"]])
        j = {k: (p + off, m) for k, (p, m) in j.items()}
        yaw, far, fov, high = VIEWS[view]
        a = math.radians(yaw)
        mid = np.array([0, high, state["z"] + lead])
        eye = np.array([math.sin(a) * far, EYE, math.cos(a) * far + mid[2]])
        spot = {"q": (-9.5, 0, 5.5), "n": (-8.6, 0, 5.0), "z": (-7.6, 0, 5.0), "v": (-9.5, 0, 5.5), "l": (-7.8, 0, 5.6), "w": (-10.5, 0, 6.0), "f": (-9.0, 0, 7.0), "s": (3.0, 0, 12.5), "sr": (-3.0, 0, 12.5), "r": (8.6, 0, 5.0)}[view]
        spot = np.array(spot) + (0, 0, state["z"])
        way = np.array([0, 0, state["z"]]) - spot
        frames.append({"parts": pack(j), "cam": [round(float(v), 3) for v in (*eye, *mid, fov)], "hero": [[round(float(v), 3) for v in spot], round(math.degrees(math.atan2(way[0], way[2])), 1)]})
        clock += 1

    def idle(seconds, view):
        for _ in range(int(round(seconds * RATE))):
            push(stand[int(round(state["idle"] * 60)) % (len(stand) - 1)], "combat_idle", view)
            state["idle"] += 1 / RATE

    for key, clip, before, after, view, title in PLAN:
        state["z"] = 0.0
        a = len(frames)
        idle(before, view)
        at = len(frames)
        if clip in ("walk", "sleep_idle"):
            rows, lead = joints[clip], WALK if clip == "walk" else SLEEP
            n = int(lead * RATE)
            for i in range(n):
                if clip == "walk":
                    state["z"] += data["walk"] / RATE * smooth((i + 1) / 6) * smooth((n - i) / 6)
                push(rows[(i * 2) % (len(rows) - 1)], clip, view)
        elif clip:
            for j in joints[clip][::2]:
                push(j, clip, view)
        end = len(frames)
        state["idle"] = 0.0 if clip else state["idle"]
        idle(after, view)
        marks.append({"key": key, "clip": clip, "from": a, "start": at, "end": end, "to": len(frames), "title": title})
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"fps": RATE, "frames": frames, "marks": marks}, f, ensure_ascii=False)
    print("BRUTE_FILM", dst, "кадров", len(frames), "секунд", round(len(frames) / RATE, 2))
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
        n = len([1 for _ in range(m["start"], m["end"], 3)])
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
