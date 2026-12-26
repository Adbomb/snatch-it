"""Счёт вспышек по записи MP4 (план D79 §1 п.5, CAPTURE_SCENE_PLAN.md): правило безопасности экрана сцены поимки.

По каждому кадру — средняя относительная яркость (линейный sRGB, веса Rec.709) всего вида, его середины (центральные
50 % по ширине и высоте) и каждой из 9 клеток 3×3. Скачок — яркость ушла больше чем на 10 % от последнего минимума или
максимума (не дальше 0.5 с назад): так видна и молния, которая гаснет плавно за несколько кадров (D138); медленная
смена света — не скачок. Вспышка — пара противоположных скачков (вверх и вниз) не дальше 0.5 с. Полноэкранная — когда
скачок есть и в середине вида; иначе — по краям (цветные края, краевая вспышка). Затемнение — вспышка, которая
начинается скачком вниз (переход через чёрное: Fade сцены, ImpactFrame).
Клетки — та же норма «не больше 3 в секунду» для каждой: мигание в одной части экрана средняя яркость прячет.
Насыщенный красный — доля точек вида, где R/(R+G+B) ≥ 0.8 в линейном цвете: печатается наибольшая и число красных
вспышек (доля скакнула больше чем на 10 % вида и вернулась) — их тоже не больше 3 в секунду.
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
PAIR = 0.5  # вспышка — противоположные скачки не дальше стольких секунд; скачок быстрее этого же
GRID = 3  # клеток по стороне
RED = 0.8  # доля красного в сумме каналов (линейный цвет) — насыщенный красный
RED_DARK = 0.02  # темнее — цвет не виден, не считается
PER_SECOND = 3
FULL_PER_SECOND = 1


def linear(rgb):
    c = rgb.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def series(path, box, t0, t1):
    """Рамка вида, времена и ряды по кадрам: яркость вида, середины, клеток (кадр × 9), доля насыщенного красного."""
    times, whole, middle, cells, red = [], [], [], [], []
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
            lin = linear(frame.to_ndarray(format="rgb24")[y0 : y1 + 1, x0 : x1 + 1][::2, ::2])
            lum = lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722
            h, w = lum.shape
            times.append(t)
            whole.append(float(lum.mean()))
            middle.append(float(lum[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4].mean()))
            cells.append(
                [
                    float(lum[h * r // GRID : h * (r + 1) // GRID, w * c // GRID : w * (c + 1) // GRID].mean())
                    for r in range(GRID)
                    for c in range(GRID)
                ]
            )
            total = lin.sum(axis=-1)
            red.append(float(((lin[..., 0] >= RED * total) & (total > RED_DARK)).mean()))
    return found, np.array(times), np.array(whole), np.array(middle), np.array(cells), np.array(red)


def jumps(times, values):
    """Скачки: яркость ушла больше чем на JUMP от крайнего значения за последние PAIR с (после прошлого скачка — от его
    вершины). t — миг, когда порог пройден; size — весь ход до следующего поворота."""
    out = []
    start = 0  # раньше этого кадра крайнее значение не ищется
    for i in range(1, len(values)):
        while times[i] - times[start] > PAIR:
            start += 1
        window = values[start : i + 1]
        low, high = start + int(np.argmin(window)), start + int(np.argmax(window))
        up, down = values[i] - values[low], values[high] - values[i]
        if max(up, down) <= JUMP:
            continue
        sign, origin = (1, low) if up >= down else (-1, high)
        if out and out[-1]["sign"] == sign and origin <= out[-1]["last"]:
            out[-1]["size"] = max(out[-1]["size"], float(max(up, down)))
            out[-1]["last"] = i
            continue
        out.append({"t": float(times[i]), "sign": sign, "last": i, "size": float(max(up, down))})
        start = max(start, origin)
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
    rect, times, whole, middle, cells, red = series(a.video, box, a.t0, a.t1)
    if len(times) < 2:
        print("нет кадров вида игры (рамка Studio не найдена — задайте --box)")
        return 1
    js = jumps(times, whole)
    fl = flashes(js, jumps(times, middle))
    n, at = worst(fl)
    bright = [f for f in fl if not f["dark"]]
    nf, atf = worst(bright, "full")
    # клетки: худшая по числу вспышек в секунду
    cell_n, cell_at, cell = 0, None, None
    for c in range(cells.shape[1]):
        cj = jumps(times, cells[:, c])
        k, at_c = worst(flashes(cj, cj))
        if k > cell_n:
            cell_n, cell_at, cell = k, at_c, (c // GRID + 1, c % GRID + 1)
    rj = jumps(times, red)
    red_n, red_at = worst(flashes(rj, rj))
    red_max = int(np.argmax(red))
    ok = n <= PER_SECOND and nf <= FULL_PER_SECOND and cell_n <= PER_SECOND and red_n <= PER_SECOND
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
        "cell_max_per_second": cell_n,
        "cell_max_per_second_at": cell_at,
        "cell": cell,
        "red_share_max": round(float(red[red_max]), 4),
        "red_share_max_at": round(float(times[red_max]), 2),
        "red_max_per_second": red_n,
        "red_max_per_second_at": red_at,
        "ok": ok,
    }
    print(
        f"{report['video']}: кадров {report['frames']} ({report['fps']} к/с), скачков {len(js)}, вспышек {len(fl)} "
        f"(полноэкранных светлых {sum(f['full'] for f in bright)}, затемнений {len(fl) - len(bright)}); в худшую секунду "
        f"{n} (с {(at or 0):.2f}), полноэкранных светлых {nf} — "
        + ("НОРМА" if ok else "НАРУШЕНИЕ")
    )
    print(
        f"  клетки 3×3: в худшую секунду {cell_n}"
        + (f" (с {cell_at:.2f}, ряд {cell[0]}, столбец {cell[1]})" if cell else "")
        + f"; насыщенный красный: не больше {red[red_max] * 100:.1f} % вида (на {times[red_max]:.2f} с), "
        f"красных вспышек в секунду {red_n}"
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
