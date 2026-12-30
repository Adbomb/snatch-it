"""Ролик и листы кадров движений Сфинкса (D142 п. 14): порядок показа, переходы между клипами как в игре, камера, герой, подписи.

Камера — на высоте глаз игрока, в три четверти; каждый удар — дважды: спереди и сбоку. Кадры рисует
scripts/blender/bosses2/sphinx2_motion_show.py, здесь — сцена (json) и сборка: ролик MP4 без звука или лист кадров.
Запуск: python scripts/bosses2/sphinx_film.py scene <клипы.json> <сцена.json> [fixed]    — клипы из sphinx_moves.py --show; fixed — короткий показ
        python scripts/bosses2/sphinx_film.py film <сцена.json> <папка кадров> <ролик.mp4>
        python scripts/bosses2/sphinx_film.py sheet <сцена.json> <папка кадров> <лист.jpg> <отрывок…>
Устройство — по образцу brute_film.py (копия: чужой файл правит другой чат).
Зависит от: sphinx_body.py; av (PyAV), numpy, Pillow.
"""

import json
import math
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sphinx_body import Sphinx, exp, log, pack, smooth  # noqa: E402
from fist_rig import mat  # noqa: E402
from sphinx_moves import DOWN_AT  # noqa: E402

RATE = 30
FADE = 0.18  # переход между клипами, с — как BossAnim
HEAD_Y = 10.0  # на что смотрит камера, стады
# имя отрывка, клип, секунд до него в стойке, сколько после, ракурс, подпись
PLAN = [
    ("idle", None, 3.4, 0, "n", "Стойка: дышит, переносит вес, обводит взглядом"),
    ("yawn", "idle_yawn", 0, 0.1, "n", "Дело 1: зевнул"),
    ("stretch", "idle_stretch", 0.1, 0.1, "t", "Дело 2: потянулся по-кошачьи"),
    ("wings", "idle_wings", 0.1, 0.1, "f", "Дело 3: встряхнул крыльями"),
    ("tail", "idle_tail", 0.1, 0.1, "h", "Дело 4: лениво махнул хвостом и повёл головой"),
    ("walk", "walk", 0.4, 0.5, "w", "Шаг: тяжёлая большая кошка"),
    ("back", "walk", 1.7, 0.2, "z", "Новая спина: стойка и шаг, вид сзади"),
    ("pawF", "heavy_paw", 0.3, 0.3, "f", "Удар 1, тяжёлая лапа: спереди"),
    ("pawS", "heavy_paw", 0.3, 0.3, "sr", "Удар 1, тяжёлая лапа: сбоку"),
    ("tailF", "tail_strike", 0.3, 0.3, "ft", "Удар 2, хвост: спереди"),
    ("tailS", "tail_strike", 0.3, 0.3, "s", "Удар 2, хвост: сбоку"),
    ("hit", "hit", 0.25, 0.5, "q", "Получил удар"),
    ("roar", "roar", 0.2, 0.3, "f", "Рык"),
    ("victory", "victory", 0.2, 0.3, "q", "Победа"),
    ("defeat", "defeat", 0.2, 0.3, "q", "Поражение"),
    ("doze", "fall_asleep", 0.2, 0, "q", "Засыпает"),
    ("sleep", "sleep_idle", 0, 0, "l", "Сон"),
    ("wake", "wake", 0, 0.7, "q", "Просыпается и встаёт"),
]
# короткий показ крыльев, до 25 с: крыло — одно целое, кость впереди, перья назад
FIXED = [
    ("walk", "walk", 0, 0.1, "v", "Шаг: перья смотрят назад, вдоль тела"),
    ("wings", "idle_wings", 0, 0, "v", "Встряхнул крыльями: раскрываются целиком от плеча"),
    ("roar", "roar", 0, 0, "v", "Рык"),
    ("doze", "fall_asleep", 0.2, 0, "u", "Засыпает: складывает крылья как птица"),
    ("sleep", "sleep_idle", 0, 0, "u", "Сон: крылья лежат вдоль спины и бёдер"),
    ("wake", "wake", 0, 0.2, "u", "Просыпается и встаёт"),
    ("pawS", "heavy_paw", 0.1, 0.1, "sr", "Удар: тяжёлая лапа"),
    ("tailS", "tail_strike", 0.1, 0.1, "s", "Удар хвостом"),
    ("victory", "victory", 0.1, 0.1, "q", "Победа"),
    ("defeat", "defeat", 0.1, 0.1, "v", "Поражение: крылья обвисли"),
]
LONG = {"walk": 4.4, "back": 2.4, "sleep": 4.2}  # сколько показывать шаг и сон, с
# ракурс: угол от лица (плюс — к левому боку), даль, угол зрения, на что смотрит по высоте, высота камеры (иначе EYE: спину с высоты глаз не видно)
VIEWS = {"v": (58, 40, 38, 11.5, 10.0), "u": (100, 40, 38, 8.5, 17.0), "l": (38, 38, 34, 7.0), "n": (32, 39, 36, 9.6), "t": (58, 42, 37, 9.0), "h": (24, 42, 37, HEAD_Y), "q": (34, 45, 38, HEAD_Y), "f": (12, 46, 39, HEAD_Y), "ft": (22, 44, 38, 9.4), "s": (80, 44, 38, 9.6), "sr": (-84, 44, 38, 9.6), "w": (42, 45, 38, HEAD_Y), "z": (156, 40, 28, 8.6, 25.0)}
SPOTS = {"v": (-9.5, 0, 7.5), "u": (7.0, 0, 14.0), "q": (-9.5, 0, 6.5), "n": (-9.0, 0, 6.5), "t": (-7.5, 0, 9.0), "h": (-9.0, 0, 7.0), "l": (-8.4, 0, 8.6), "w": (-10.5, 0, 6.0), "f": (-10.0, 0, 7.5), "ft": (12.0, 0, 10.5), "s": (8.0, 0, 13.5), "sr": (-4.5, 0, 13.0), "z": (-7.5, 0, -9.0)}  # где стоит герой
EYE = 5.0  # высота глаз игрока


def scene(src, dst, plan="all"):
    """plan: all — весь ролик, fixed — только крылья (шаг и сон короче)."""
    rig = Sphinx()
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    clips = {n: [{k: (np.array(v[:3]), mat(v[3:])) for k, v in j.items()} for j in js] for n, js in data["clips"].items()}
    joints = {n: [rig.joints(j) for j in js] for n, js in clips.items()}
    stand, sleep = joints["combat_idle"], joints["sleep_idle"]
    frames, marks = [], []
    state = {"last": None, "from": None, "since": 0.0, "idle": 0.0, "z": 0.0}

    def push(t, clip, view, lead=0.0):
        """Кадр: суставы t; смена клипа — плавный переход от того, что было на экране."""
        if clip != state["last"]:
            state["from"], state["since"], state["last"] = state.get("shown"), 0.0, clip
        w = smooth(state["since"] / FADE) if state["from"] else 1.0
        if w < 1:
            t = {k: (state["from"][k][0] * (1 - w) + p * w, exp(log(m @ state["from"][k][1].T) * w) @ state["from"][k][1]) for k, (p, m) in t.items()}
        state["shown"], state["since"] = t, state["since"] + 1 / RATE
        j = rig.back(t)
        off = np.array([0, 0, state["z"]])
        j = {k: (p + off, m) for k, (p, m) in j.items()}
        yaw, far, fov, high, *up = VIEWS[view]
        a = math.radians(yaw)
        mid = np.array([0, high, state["z"] + lead])
        eye = np.array([math.sin(a) * far, up[0] if up else EYE, math.cos(a) * far + mid[2]])
        spot = SPOTS[view]
        spot = np.array(spot) + (0, 0, state["z"])
        way = np.array([0, 0, state["z"]]) - spot
        frames.append({"parts": pack(j), "cam": [round(float(v), 3) for v in (*eye, *mid, fov)], "hero": [[round(float(v), 3) for v in spot], round(math.degrees(math.atan2(way[0], way[2])), 1)]})

    def idle(seconds, view):
        for _ in range(int(round(seconds * RATE))):
            push(stand[int(round(state["idle"] * 60)) % (len(stand) - 1)], "combat_idle", view)
            state["idle"] += 1 / RATE

    mix = lambda a, b, w: {k: (a[k][0] * (1 - w) + p * w, exp(log(m @ a[k][1].T) * w) @ a[k][1]) for k, (p, m) in b.items()}  # noqa: E731
    long = {**LONG, "walk": 2.4, "sleep": 2.6} if plan == "fixed" else LONG
    down = int(round(DOWN_AT * 60))
    for key, clip, before, after, view, title in FIXED if plan == "fixed" else PLAN:
        state["z"] = 0.0
        a = len(frames)
        idle(before, view)
        at = len(frames)
        if clip in ("walk", "sleep_idle"):
            rows, n = joints[clip], int(long[key] * RATE)
            for i in range(n):
                if clip == "walk":
                    state["z"] += data["walk"] / RATE * smooth((i + 1) / 6) * smooth((n - i) / 6)
                row = rows[(i * 2) % (len(rows) - 1)]
                if clip == "sleep_idle" and down + i * 2 < len(joints["fall_asleep"]):  # как будет в игре: хвостик засыпания гаснет в сон
                    row, state["from"], state["last"] = mix(joints["fall_asleep"][down + i * 2], row, smooth(i * 2 / (len(joints["fall_asleep"]) - 1 - down))), None, clip
                push(row, clip, view)
        elif clip:
            for j in joints[clip][: down + 1 if clip == "fall_asleep" else None : 2]:
                push(j, clip, view)
        state["idle"] = 0.0 if clip else state["idle"]
        idle(after, view)
        marks.append({"key": key, "clip": clip, "from": a, "start": at, "to": len(frames), "title": title})
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"fps": RATE, "frames": frames, "marks": marks}, f, ensure_ascii=False)
    print("SPHINX_FILM", dst, "кадров", len(frames), "секунд", round(len(frames) / RATE, 2))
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
