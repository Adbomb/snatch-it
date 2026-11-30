"""Кадры видео-образца в моменты звуков (scripts/audio/sample_events.json) — листы для таблицы «что на экране».

Каждый звук — кадр через 0.05 с после начала, уменьшенный, с подписью «№ время гр.N слово». Листы по 30 кадров
(6 × 5). Кадры чужой игры — только в snatch-it-review и во временную папку, не в репозиторий игры.
Запуск (окружение инструментов): python scripts/audio/sample_frames.py <видео.mp4> <папка для листов>
"""

import json
import os
import sys

import av
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVENTS = json.load(open(os.path.join(ROOT, "scripts", "audio", "sample_events.json"), encoding="utf-8"))
W, H, COLS, ROWS = 420, 236, 6, 5


def main():
    video, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    events = [e for e in EVENTS if e["sfx"]]
    want = sorted((e["t"] + 0.05, e) for e in events)
    shots = []
    with av.open(video) as c:
        stream = c.streams.video[0]
        stream.thread_type = "AUTO"
        k = 0
        for fr in c.decode(stream):
            while k < len(want) and fr.time >= want[k][0]:
                shots.append((want[k][1], fr.to_image().resize((W, H))))
                k += 1
            if k >= len(want):
                break
    try:
        font = ImageFont.truetype("arialbd.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    per = COLS * ROWS
    for s in range(0, len(shots), per):
        sheet = Image.new("RGB", (COLS * W, ROWS * H), "black")
        for i, (e, img) in enumerate(shots[s : s + per]):
            x, y = (i % COLS) * W, (i // COLS) * H
            sheet.paste(img, (x, y))
            d = ImageDraw.Draw(sheet)
            label = f"#{e['n']} {e['t']:.2f}s g{e['group']} {e['label']}"
            d.rectangle([x, y, x + W, y + 24], fill=(0, 0, 0))
            d.text((x + 6, y + 3), label, fill=(255, 230, 90), font=font)
        path = os.path.join(out, f"sample_sheet_{s // per + 1}.jpg")
        sheet.save(path, quality=85)
        print(path)


if __name__ == "__main__":
    main()
