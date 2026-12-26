# Доводка текстур комикса: 2048 → 1024, края развёртки растянуты в пустоту (иначе на швах видна дыра), 64 цвета.
import glob, os
import numpy as np
from PIL import Image

for f in sorted(glob.glob('comic_tex/_*.png')):
    im = Image.open(f).convert('RGBA')
    a = np.asarray(im).astype(float)
    k = a[..., 3:] / 255
    # усреднение 2×2 с весом по непрозрачности
    s = lambda x: x.reshape(1024, 2, 1024, 2, -1).sum((1, 3))
    w = s(k)
    rgb, on = s(a[..., :3] * k) / np.maximum(w, 1e-6), w[..., 0] > 0
    for _ in range(12):
        n, c = np.zeros_like(rgb), np.zeros(on.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            r, o = np.roll(rgb, (dy, dx), (0, 1)), np.roll(on, (dy, dx), (0, 1))
            n += r * o[..., None]
            c += o
        new = ~on & (c > 0)
        rgb[new] = n[new] / c[new][:, None]
        on = on | new
    rgb[~on] = rgb[on].mean(0)
    p = Image.fromarray(rgb.round().astype('uint8'), 'RGB').quantize(64, dither=Image.Dither.NONE)
    out = f.replace('/_', '/')
    p.save(out, optimize=True)
    os.remove(f)
    print(out, p.size, os.path.getsize(out), 'байт')
