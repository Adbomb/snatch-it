"""Запись Studio в фоне (задача владельца 2026-12-01): картинка — только виртуальный монитор, где развёрнута Studio
(FFmpeg ddagrab по номеру выхода; запасной — gdigrab по области монитора), звук — только «CABLE Output» (VB-Audio
Virtual Cable, туда выведен звук Studio). Окно Studio на передний план не выводится, клавиши и мышь не трогаются.
Выход: MP4 (H.264 + AAC) и сводка: кадров записано, новых кадров (картинка изменилась) в секунду, громкость звука.
FFmpeg — из PyAV (окружение инструментов). Запуск:
  python scripts/studio/capture.py <выход.mp4> [--seconds 60] [--fps 60] [--output-idx 1] [--grab ddagrab|gdigrab]
"""

import argparse
import threading
import time
from fractions import Fraction

import av
import numpy as np

AUDIO = "audio=CABLE Output (VB-Audio Virtual Cable)"
RATE = 48000
BUFFERED = 0.02  # с: блок, которого не пришлось ждать, записан до начала видео
# На сколько секунд картинка приходит позже звука при такой частоте записи: замер 2026-12-25, Studio в фоне, вспышка со
# щелчком в один кадр (после поправки расхождение до 0.03 с). 60 к/с с активной Studio: дорожка ShowBoss против
# начала сцены — расхождение 0.01 с (2026-12-26).
LAG = {15: 0.30, 30: 0.15, 60: -0.10}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--output-idx", type=int, default=1)
    ap.add_argument("--grab", default="ddagrab")
    ap.add_argument("--lag", type=float, help="сдвиг звука, с; без него — из таблицы LAG")
    ap.add_argument("--region", default="2560,0,1920,1080", help="для gdigrab: x,y,ширина,высота монитора")
    a = ap.parse_args()
    lag = a.lag if a.lag is not None else LAG[min(LAG, key=lambda fps: abs(fps - a.fps))]

    if a.grab == "ddagrab":
        src = av.open(
            f"ddagrab=output_idx={a.output_idx}:framerate={a.fps}:draw_mouse=0,hwdownload,format=bgra",
            format="lavfi",
        )
    else:
        x, y, w, h = a.region.split(",")
        src = av.open(
            "desktop",
            format="gdigrab",
            options={"framerate": str(a.fps), "offset_x": x, "offset_y": y, "video_size": f"{w}x{h}", "draw_mouse": "0"},
        )
    mic = av.open(AUDIO, format="dshow", options={"sample_rate": str(RATE), "channels": "2"})

    out = av.open(a.out, "w")
    vs_in = src.streams.video[0]
    w, h = vs_in.codec_context.width, vs_in.codec_context.height
    vs = out.add_stream("libx264", rate=a.fps)
    vs.width, vs.height, vs.pix_fmt = w - w % 2, h - h % 2, "yuv420p"
    vs.options = {"crf": "23", "preset": "ultrafast"}
    aus = out.add_stream("aac", rate=RATE)
    aus.layout = "stereo"
    aus.bit_rate = 128000
    lock = threading.Lock()
    stop = time.time() + a.seconds
    audio_peaks = []

    def audio_loop():
        res = av.AudioResampler(format="fltp", layout="stereo", rate=RATE)
        n, before = None, time.time()
        for frame in mic.decode(audio=0):
            now = time.time()
            if now > stop:
                break
            if n is None and now - before < BUFFERED:  # лежал в буфере с открытия устройства: время прихода ложное
                before = now
                continue
            for r in res.resample(frame):
                if n is None:  # блок приходит, когда уже записан: его начало — на длину блока раньше
                    n = round((now - t0 + lag) * RATE) - r.samples
                start = n
                n += r.samples
                if start < 0:  # записано до начала видео
                    continue
                arr = r.to_ndarray()
                audio_peaks.append(float(np.abs(arr).max()) if arr.size else 0.0)
                r.pts, r.time_base = start, Fraction(1, RATE)
                with lock:
                    for p in aus.encode(r):
                        out.mux(p)

    t0 = time.time()  # общее начало картинки и звука — до запуска потока звука
    th = threading.Thread(target=audio_loop, daemon=True)
    th.start()
    frames, changed, last, pts = 0, 0, None, -1
    for frame in src.decode(video=0):
        if time.time() > stop:
            break
        img = frame.to_ndarray(format="bgr24")
        small = img[::16, ::16]
        if last is None or np.abs(small.astype(np.int16) - last).mean() > 0.5:
            changed += 1
        last = small.astype(np.int16)
        vf = av.VideoFrame.from_ndarray(img[: vs.height, : vs.width], format="bgr24").reformat(format="yuv420p")
        pts = max(pts + 1, round((time.time() - t0) * a.fps))  # по часам: пропущенный кадр не ускоряет запись
        vf.pts, vf.time_base = pts, Fraction(1, a.fps)
        frames += 1
        with lock:
            for p in vs.encode(vf):
                out.mux(p)
    took = time.time() - t0
    th.join(timeout=5)
    with lock:
        for p in vs.encode():
            out.mux(p)
        for p in aus.encode():
            out.mux(p)
    out.close()
    src.close()
    mic.close()
    peak = max(audio_peaks) if audio_peaks else 0.0
    print(f"начало записи (unix): {t0:.2f}")
    print(f"{a.grab}: {took:.1f} с, кадров {frames} ({frames / took:.1f}/с), новых кадров {changed / took:.1f}/с, "
          f"размер {w}x{h}; звук CABLE: пик {peak:.3f}, блоков {len(audio_peaks)}")


if __name__ == "__main__":
    main()
