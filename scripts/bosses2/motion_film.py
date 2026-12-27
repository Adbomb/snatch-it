"""Ролик «было — стало» для пробы движений босса (D142 п. 10): кадры Blender слева и справа, подписи, музыка боя. Ровно 30 к/с.

Кадры — папки <куда>/<кусок>/{old,new}/NNNNN.jpg из scripts/blender/bosses2/boss_motion_show.py, номер — кадр 1/60 с.
Куски боя (A, B) — под музыку боя с той же секунды T, что в игре; вне боя (L) — без звука, подпись — имя движения.
Запуск: python scripts/bosses2/motion_film.py <папка кадров> <life.json> <ролик.mp4> [ширина стороны]
Зависит от: av (PyAV), numpy, Pillow; assets/audio/tracks/ShowBossDog.ogg.
"""

import glob
import json
import os
import sys
from fractions import Fraction

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MUSIC = os.path.join(ROOT, "assets", "audio", "tracks", "ShowBossDog.ogg")
FPS, RATE, BAR = 30, 48000, 60
FADE = 0.12  # музыка куска плавно входит и выходит, с
PARTS = (("A", "Бой: галоп, прыжок, удар"), ("B", "Бой: луч под брюхо, падение, отряхивается, крупный план"))


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size)


def music():
    """Музыка боя целиком: 2 × N, −1…1, 48 кГц."""
    out, turn = [], av.AudioResampler(format="fltp", layout="stereo", rate=RATE)
    with av.open(MUSIC) as f:
        for frame in f.decode(audio=0):
            out += [r.to_ndarray() for r in turn.resample(frame)]
    return np.concatenate(out, axis=1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    src, life, dst = sys.argv[1:4]
    wide = int(sys.argv[4]) if len(sys.argv) > 4 else 960
    high = wide * 9 // 16
    with open(life, encoding="utf-8") as f:
        marks = json.load(f)["marks"]
    shots = []  # (старый кадр, новый кадр, подпись, приписка слева)
    song, track = music(), []
    for part, title in (*PARTS, ("L", None)):
        new = sorted(glob.glob(os.path.join(src, part, "new", "*.jpg")))
        old = [p.replace(os.sep + "new" + os.sep, os.sep + "old" + os.sep) for p in new]
        ids = [int(os.path.basename(p)[:5]) for p in new]
        assert ids and all(b - a == 2 for a, b in zip(ids, ids[1:])) and all(map(os.path.exists, old)), f"кусок {part}: не все кадры"
        for o, n, i in zip(old, new, ids):
            mark = None if title else [m for m in marks if m[0] <= i][-1]
            shots.append((o, n, title or "Вне боя: " + mark[1], "" if title else mark[2]))
        size = len(ids) * RATE // FPS
        if title:
            a = ids[0] * RATE // 60
            piece = song[:, a : a + size].copy()
            edge = np.minimum(1, np.minimum(np.arange(size), np.arange(size)[::-1]) / (FADE * RATE))
            track.append(piece * edge)
        else:
            track.append(np.zeros((2, size), np.float32))
    sound = np.concatenate(track, axis=1).astype(np.float32)

    big, small = font(wide // 32), font(wide // 40)
    with av.open(dst, "w", options={"movflags": "faststart"}) as out:
        v = out.add_stream("libx264", rate=FPS)
        v.width, v.height, v.pix_fmt = wide * 2, high + BAR, "yuv420p"
        v.options = {"crf": "19", "preset": "medium"}
        v.time_base = Fraction(1, FPS)
        a = out.add_stream("aac", rate=RATE)
        a.bit_rate, a.layout = 192000, "stereo"
        for i, (o, n, title, note) in enumerate(shots):
            im = Image.new("RGB", (wide * 2, high + BAR), (18, 20, 26))
            for k, p in enumerate((o, n)):
                with Image.open(p) as m:
                    im.paste(m if m.size == (wide, high) else m.resize((wide, high), Image.LANCZOS), (k * wide, BAR))
            d = ImageDraw.Draw(im)
            d.text((16, BAR // 2), "БЫЛО" + (f" — {note}" if note else ""), font=big, fill=(255, 150, 120), anchor="lm")
            d.text((wide * 2 - 16, BAR // 2), "СТАЛО", font=big, fill=(140, 235, 150), anchor="rm")
            d.text((wide, BAR // 2), title, font=small, fill=(235, 235, 235), anchor="mm")
            d.line((wide, BAR, wide, high + BAR), fill=(18, 20, 26), width=4)
            frame = av.VideoFrame.from_image(im)
            frame.pts, frame.time_base = i, Fraction(1, FPS)
            out.mux(v.encode(frame))
        out.mux(v.encode())
        for k in range(0, sound.shape[1], 1024):
            frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(sound[:, k : k + 1024]), format="fltp", layout="stereo")
            frame.sample_rate, frame.pts, frame.time_base = RATE, k, Fraction(1, RATE)
            out.mux(a.encode(frame))
        out.mux(a.encode())
    print("FILM", dst, "кадров", len(shots), "секунд", round(len(shots) / FPS, 2), "МБ", round(os.path.getsize(dst) / 1e6, 1))


if __name__ == "__main__":
    main()
