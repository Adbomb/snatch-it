# Сравнение «видео → наш» для калибровки света каньонов: наш вид игры (crop_view.py) обрезается по середине до 16:9
# (вертикальный FOV камеры кадра равен видео), рядом — кадр видео; медианы цвета участков по долям кадра.
#   python scripts/studio/video_vs_ours.py <кадр видео> <наш вид> <выход.jpg> [имя:x0,y0,x1,y1 ...]
# Участок — доли кадра 0…1, общий «x0,y0,x1,y1» или свой у каждого «видео|наш» (ракурс чуть разный). Печатает медианы «видео / наш / разница». Зависит от Pillow, numpy.
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 576


def fit(path: str) -> Image.Image:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if abs(w / h - 16 / 9) > 0.01:
        cw = min(w, round(h * 16 / 9))
        ch = min(h, round(cw * 9 / 16))
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        im = im.crop((x0, y0, x0 + cw, y0 + ch))
    return im.resize((W, H), Image.LANCZOS)


def median(im: Image.Image, box) -> np.ndarray:
    x0, y0, x1, y1 = box
    a = np.asarray(im)[int(y0 * H) : int(y1 * H), int(x0 * W) : int(x1 * W)].reshape(-1, 3)
    return np.median(a, 0).astype(int)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    video, ours, out = fit(sys.argv[1]), fit(sys.argv[2]), sys.argv[3]
    regions = []
    for arg in sys.argv[4:]:
        name, nums = arg.split(":")
        boxes = [tuple(float(v) for v in part.split(",")) for part in nums.split("|")]
        regions.append((name, boxes[0], boxes[-1]))
    sheet = Image.new("RGB", (W * 2 + 8, H + 40), (24, 26, 32))
    sheet.paste(video, (0, 40))
    sheet.paste(ours, (W + 8, 40))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)
    except OSError:
        f = ImageFont.load_default()
    d.text((12, 6), "видео", fill="white", font=f)
    d.text((W + 20, 6), "наш (Studio Play)", fill="white", font=f)
    for name, vbox, obox in regions:
        a, b = median(video, vbox), median(ours, obox)
        diff = b - a
        print(f"{name:10s} видео {'%02X%02X%02X' % tuple(a)}  наш {'%02X%02X%02X' % tuple(b)}  разница {diff[0]:+d} {diff[1]:+d} {diff[2]:+d}")
        for ox, box in ((0, vbox), (W + 8, obox)):
            d.rectangle((ox + box[0] * W, 40 + box[1] * H, ox + box[2] * W, 40 + box[3] * H), outline=(255, 220, 0), width=2)
    sheet.save(out, quality=90)


if __name__ == "__main__":
    main()
