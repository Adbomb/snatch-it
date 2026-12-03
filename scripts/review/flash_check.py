"""Счёт вспышек по записи MP4 (план D79 §1 п.5, CAPTURE_SCENE_PLAN.md): правило безопасности экрана сцены поимки.

По каждому кадру — средняя относительная яркость (линейный sRGB, веса Rec.709) всего вида и его середины (центральные
50 % по ширине и высоте). Скачок — изменение средней яркости больше чем на 10 % от предыдущего кадра (подряд идущие
скачки одного знака склеиваются в один). Вспышка — пара противоположных скачков (вверх и вниз) не дальше 0.5 с.
Полноэкранная — когда скачок есть и в середине вида; иначе — по краям (цветные края, краевая вспышка). Затемнение —
вспышка, которая начинается скачком вниз (переход через чёрное: Fade сцены, ImpactFrame).
Норма D79: не больше 3 вспышек любого рода в любую секунду (как WCAG 2.3.1), полноэкранных светлых — не больше 1 в
секунду (бюджет CaptureGrade); затемнения в бюджет светлых не входят, но считаются в общем.

Вид игры вырезается по синей рамке Studio по первому кадру, где она найдена;
--box x0,y0,x1,y1 — задать вручную. Использование:
  python scripts/review/flash_check.py <запись.mp4> [--box x0,y0,x1,y1] [--from 0] [--to 0] [--json итог.json]
Код выхода 0 — норма соблюдена, 1 — нарушена. Зависит от PyAV, numpy, Pillow (окружение инструментов).
"""

import argparse
import json
import os
import sys

import av
import numpy as np



def _blue(p):
    r, g, b = p[:3]
    return b >= 130 and b - r >= 60 and b - g >= 30


def viewport(im):
    """Вид игры внутри синей рамки Studio (1–2 px): (x0, y0, x1, y1) или None."""
    im = im.convert("RGB")
    w, h = im.size
    my, mx = h // 2, w // 2
    left = next((x for x in range(0, w // 4) if _blue(im.getpixel((x, my)))), None)
    top = next((y for y in range(h // 8, h // 2) if _blue(im.getpixel((mx, y)))), None)
    if left is None or top is None:
        return None
    bottom = my
    while bottom + 1 < h and (_blue(im.getpixel((left, bottom + 1))) or _blue(im.getpixel((left + 1, bottom + 1)))):
        bottom += 1
    right = mx
    while right + 1 < w and (_blue(im.getpixel((right + 1, top))) or _blue(im.getpixel((right + 1, top + 1)))):
        right += 1
    if right - left < 200 or bottom - top < 150:
        return None
    return (left + 3, top + 3, right - 2, bottom - 3)

JUMP = 0.10  # скачок средней яркости, доля шкалы 0…1
PAIR = 0.5  # вспышка — противоположные скачки не дальше стольких секунд
PER_SECOND = 3
FULL_PER_SECOND = 1


def luminance(rgb):
    c = rgb.astype(np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def series(path, box, t0, t1):
    times, whole, middle = [], [], []
    found = box
    with av.open(path) as f:
        for frame in f.decode(video=0):
            t = float(frame.time or 0)
            if t < t0 or (t1 and t > t1):
                continue
            if found is None:
                rect = viewport(frame.to_image())
                if rect is None:
                    continue
                found = rect
            x0, y0, x1, y1 = found
            img = frame.to_ndarray(format="rgb24")[y0 : y1 + 1, x0 : x1 + 1]
            lum = luminance(img[::2, ::2])
            h, w = lum.shape
            times.append(t)
            whole.append(float(lum.mean()))
            middle.append(float(lum[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4].mean()))
    return found, np.array(times), np.array(whole), np.array(middle)


def jumps(times, values):
    out = []
    for i in range(1, len(values)):
        d = values[i] - values[i - 1]
        if abs(d) <= JUMP:
            continue
        sign = 1 if d > 0 else -1
        if out and out[-1]["sign"] == sign and i - out[-1]["last"] <= 1:
            out[-1]["last"] = i
            out[-1]["size"] += abs(d)
            continue
        out.append({"t": float(times[i]), "sign": sign, "last": i, "size": abs(d)})
    return out


def flashes(js, middle_js):
    mids = [m["t"] for m in middle_js]
    out, i = [], 0
    while i < len(js) - 1:
        a, b = js[i], js[i + 1]
        if a["sign"] != b["sign"] and b["t"] - a["t"] <= PAIR:
            full = any(abs(m - a["t"]) <= 0.1 for m in mids) or any(abs(m - b["t"]) <= 0.1 for m in mids)
            out.append({"t": a["t"], "full": full, "dark": a["sign"] < 0, "size": round(max(a["size"], b["size"]), 3)})
            i += 2
        else:
            i += 1
    return out


def worst(items, key=None):
    best, at = 0, None
    for a in items:
        n = sum(1 for b in items if a["t"] <= b["t"] < a["t"] + 1 and (key is None or b[key]))
        if n > best:
            best, at = n, a["t"]
    return best, at


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--box")
    ap.add_argument("--from", dest="t0", type=float, default=0)
    ap.add_argument("--to", dest="t1", type=float, default=0)
    ap.add_argument("--json")
    a = ap.parse_args()
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None
    rect, times, whole, middle = series(a.video, box, a.t0, a.t1)
    if len(times) < 2:
        print("нет кадров вида игры (рамка Studio не найдена — задайте --box)")
        return 1
    js = jumps(times, whole)
    fl = flashes(js, jumps(times, middle))
    n, at = worst(fl)
    bright = [f for f in fl if not f["dark"]]
    nf, atf = worst(bright, "full")
    ok = n <= PER_SECOND and nf <= FULL_PER_SECOND
    report = {
        "video": os.path.basename(a.video),
        "box": rect,
        "frames": len(times),
        "fps": round((len(times) - 1) / max(1e-6, times[-1] - times[0]), 1),
        "jumps": len(js),
        "flashes": fl,
        "max_per_second": n,
        "max_per_second_at": at,
        "max_full_per_second": nf,
        "max_full_per_second_at": atf,
        "ok": ok,
    }
    print(
        f"{report['video']}: кадров {report['frames']} ({report['fps']} к/с), скачков {len(js)}, вспышек {len(fl)} "
        f"(полноэкранных светлых {sum(f['full'] for f in bright)}, затемнений {len(fl) - len(bright)}); в худшую секунду "
        f"{n} (с {(at or 0):.2f}), полноэкранных светлых {nf} — "
        + ("НОРМА" if ok else "НАРУШЕНИЕ")
    )
    for f in fl:
        kind = "полный экран" if f["full"] else "края"
        print(f"  {f['t']:7.2f} с  {kind}{', затемнение' if f['dark'] else ''}  скачок {f['size']}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as out:
            json.dump(report, out, ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
