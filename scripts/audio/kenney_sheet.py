"""Итоговый лист «образец → наш» (решение владельца 2026-11-30): по каждому событию MP4 — клип образца 1.5 с (картинка
и звук), затем карточка с названием нашего звука и сам наш звук (наборы Kenney CC0, scripts/audio/kenney_fit.json).
Громкость выровнена: RMS звучащей части −20 dBFS у обеих частей. 1280 × 720, 30 к/с, H.264 CRF 28, AAC 128k.
Шаг шкалы — три шага на низкой, средней и высокой высоте (в игре высота растёт с заполнением шкалы).
Запуск (окружение инструментов): python scripts/audio/kenney_sheet.py <папка клипов образца> <папка отчёта>
"""

import json
import os
import sys
from fractions import Fraction

import av
import librosa
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIT = json.load(open(os.path.join(ROOT, "scripts", "audio", "kenney_fit.json"), encoding="utf-8"))
RATE = 48000
TITLES = {
    "10_meter_step": "шаг шкалы", "11_perfect": "«Идеально!»", "12_power_plus": "замах (бросок)",
    "13_throw": "вылет", "14_flight_loop": "полёт", "15_approach_tick": "подлёт (тиканье)",
    "16_land": "удар о землю", "17_ding_letters": "буква имени открылась", "18_riser": "нарастание",
    "19_reveal_hit": "удар раскрытия",
}


def level(a, rms_db=-20.0):
    m = np.abs(a).max() if a.size else 0
    loud = a[np.abs(a) > m * 0.05] if m > 0 else a
    r = float(np.sqrt(np.mean(loud**2))) if loud.size else 1e-6
    a = a * (10 ** (rms_db / 20) / max(r, 1e-6))
    return a * min(1.0, 0.89 / (np.abs(a).max() + 1e-9))


def read_clip(path):
    frames, audio = [], []
    with av.open(path) as c:
        for fr in c.decode(video=0):
            frames.append(fr.to_image())
    with av.open(path) as c:
        res = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
        for fr in c.decode(audio=0):
            for r in res.resample(fr):
                audio.append(r.to_ndarray()[0])
    return frames, (np.concatenate(audio) if audio else np.zeros(1, np.float32))


def our_audio(ev, info):
    y, sr = sf.read(os.path.join(ROOT, info["file"]), always_2d=True, dtype="float32")
    y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=RATE)
    if ev == "10_meter_step":
        gap = np.zeros(int(0.25 * RATE), np.float32)
        parts = []
        for speed in (0.8, 1.13, 1.46):
            parts += [librosa.resample(y, orig_sr=RATE, target_sr=int(RATE / speed)), gap]
        y = np.concatenate(parts)
    if ev == "14_flight_loop":
        y = y[: int(2.0 * RATE)]
    return y


def card(text1, text2):
    img = Image.new("RGB", (1280, 720), (18, 20, 34))
    d = ImageDraw.Draw(img)
    f1 = ImageFont.truetype("arialbd.ttf", 54)
    f2 = ImageFont.truetype("arial.ttf", 34)
    d.text((80, 260), text1, fill=(255, 220, 90), font=f1)
    d.text((80, 350), text2, fill=(230, 230, 240), font=f2)
    return img


def write(out_path, frames, audio):
    with av.open(out_path, "w") as out:
        vs = out.add_stream("libx264", rate=30)
        vs.width, vs.height, vs.pix_fmt = 1280, 720, "yuv420p"
        vs.options = {"crf": "28", "preset": "veryfast"}
        aus = out.add_stream("aac", rate=RATE)
        aus.layout = "mono"
        aus.bit_rate = 128000
        for i, img in enumerate(frames):
            vf = av.VideoFrame.from_image(img.resize((1280, 720))).reformat(format="yuv420p")
            vf.pts, vf.time_base = i, Fraction(1, 30)
            for p in vs.encode(vf):
                out.mux(p)
        a = np.ascontiguousarray(audio.astype(np.float32))[None, :]
        for i in range(0, a.shape[1], 1024):
            af = av.AudioFrame.from_ndarray(np.ascontiguousarray(a[:, i : i + 1024]), format="fltp", layout="mono")
            af.sample_rate, af.pts, af.time_base = RATE, i, Fraction(1, RATE)
            for p in aus.encode(af):
                out.mux(p)
        for p in vs.encode():
            out.mux(p)
        for p in aus.encode():
            out.mux(p)


def main():
    clips, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for i, (ev, info) in enumerate(FIT.items(), 1):
        frames, a1 = read_clip(os.path.join(clips, f"{i:02d}_{ev}_obrazets.mp4"))
        a2 = our_audio(ev, info)
        a1, a2 = level(a1), level(a2)
        gap = np.zeros(int(0.3 * RATE), np.float32)
        src = info["source"].split("\\")[-1].replace("Audio_", "").replace(".ogg", "")
        mark = "тот же из набора Kenney" if info["same"] else f"ближайший из Kenney, близость {info['score_pick']:.2f}"
        if ev == "15_approach_tick":
            mark += " — пары в игре нет, не встроен"
        c = card(f"НАШ: {TITLES[ev]}", f"{src} (CC0) — {mark}")
        n_card = int(np.ceil((len(gap) + len(a2)) / RATE * 30)) + 6
        audio = np.concatenate([a1[: int(len(frames) / 30 * RATE)], gap, a2])
        all_frames = frames + [c] * n_card
        audio = np.pad(audio, (0, max(0, int(len(all_frames) / 30 * RATE) - len(audio))))
        path = os.path.join(out_dir, f"{i:02d}_{ev}.mp4")
        write(path, all_frames, audio)
        print(os.path.basename(path), round(len(all_frames) / 30, 2), "с")


if __name__ == "__main__":
    main()
