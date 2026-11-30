"""Клипы видео-образца по событиям звука (проверка, что вырезан тот звук; владелец 2026-11-30).

Каждый звук показа (library_match.SEGMENTS, первый отрезок) — клип 1.5 с: от начала звука −0.5 с до +1.0 с, картинка и
звук образца. 1280 × 720, 30 к/с, H.264 CRF 28, AAC 128k. Видео чужой игры — только в snatch-it-review.
Запуск (окружение инструментов): python scripts/audio/sample_clips.py <видео образца> <папка отчёта>
"""

import os
import sys
from fractions import Fraction

import av
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from library_match import SEGMENTS  # noqa: E402

BEFORE, AFTER = 0.5, 1.0


def clip(src, dst, t0, t1):
    with av.open(src) as inp, av.open(dst, "w") as out:
        vin, ain = inp.streams.video[0], inp.streams.audio[0]
        vout = out.add_stream("libx264", rate=30)
        vout.width, vout.height, vout.pix_fmt = 1280, 720, "yuv420p"
        vout.options = {"crf": "28", "preset": "veryfast"}
        aout = out.add_stream("aac", rate=48000)
        aout.layout = "stereo"
        aout.bit_rate = 128000
        res = av.AudioResampler(format="fltp", layout="stereo", rate=48000)
        inp.seek(int(max(0, t0 - 1.0) / vin.time_base), stream=vin)
        n_v = 0
        samples = []
        for packet in inp.demux(vin, ain):
            for fr in packet.decode():
                t = float(fr.time) if fr.time is not None else 0.0
                if isinstance(fr, av.VideoFrame):
                    if t0 <= t < t1:
                        img = fr.reformat(width=1280, height=720, format="yuv420p")
                        img.pts = n_v
                        img.time_base = Fraction(1, 30)
                        for p in vout.encode(img):
                            out.mux(p)
                        n_v += 1
                elif t0 - 0.1 <= t < t1:
                    for r in res.resample(fr):
                        a = r.to_ndarray()
                        # обрезка по началу и концу окна
                        s = int(max(0.0, t0 - t) * 48000)
                        samples.append(a[:, s:])
            if n_v and fr is not None and float(fr.time or 0) > t1 + 0.2:
                break
        audio = np.concatenate(samples, axis=1)[:, : int((t1 - t0) * 48000)] if samples else np.zeros((2, 1))
        audio = np.ascontiguousarray(audio.astype(np.float32))
        for i in range(0, audio.shape[1], 1024):
            chunk = np.ascontiguousarray(audio[:, i : i + 1024])
            af = av.AudioFrame.from_ndarray(chunk, format="fltp", layout="stereo")
            af.sample_rate = 48000
            af.pts = i
            af.time_base = Fraction(1, 48000)
            for p in aout.encode(af):
                out.mux(p)
        for p in vout.encode():
            out.mux(p)
        for p in aout.encode():
            out.mux(p)
    return n_v


def main():
    src, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for i, (ev, segs) in enumerate(SEGMENTS.items(), 1):
        a = segs[0][0]
        dst = os.path.join(out_dir, f"{i:02d}_{ev}_obrazets.mp4")
        n = clip(src, dst, a - BEFORE, a + AFTER)
        print(os.path.basename(dst), "кадров", n, "звук с", a)


if __name__ == "__main__":
    main()
