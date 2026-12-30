"""Части Сфинкса как твёрдые тела (D142 п. 16): насколько одна часть заходит в другую — быстрый замер без Blender.

Объём каждой части — сетка расстояний до поверхности (внутри — плюс), её пишет scripts/blender/bosses2/sphinx2_motion_show.py solid.
depth — самая глубокая вершина части a внутри части b, стады; reach — то же, но до касания отдаёт и зазор (минус): по нему решатель поз
видит, куда отодвигать. Пары и вычет спокойной стойки — как в проверке «насквозь» в Blender.
Зависит от: assets/models/Boss4Sphinx2.solid.npz, numpy, scipy.
"""

import os

import numpy as np
from fist_rig import ROOT
from scipy.ndimage import map_coordinates

PATH = os.path.join(ROOT, "assets", "models", "Boss4Sphinx2.solid.npz")
LOOSE = ("WingL", "WingTipL", "WingR", "WingTipR", "Tail2", "Tail3", "Tassel", "NemesL", "NemesR", "Pendant", "Jaw", "Head", "FLowerL", "FLowerR", "FPawL", "FPawR", "BPawL", "BPawR", "BHockL", "BHockR")
BODY = ("Torso", "Pelvis", "Head", "FUpperL", "FLowerL", "FPawL", "FUpperR", "FLowerR", "FPawR", "BUpperL", "BLowerL", "BHockL", "BPawL", "BUpperR", "BLowerR", "BHockR", "BPawR", "Tail1", "WingL", "WingTipL", "WingR", "WingTipR")
NEAR = [{"BHock" + t, "BLower" + t} for t in "LR"] + [{"FLower" + t, "FUpper" + t} for t in "LR"] + [{"FPaw" + t, "FLower" + t} for t in "LR"] + [{"BPaw" + t, "BHock" + t} for t in "LR"] + [{"Wing" + t, "WingTip" + t} for t in "LR"] + [{"Jaw", "Head"}, {"Tail1", "Tail2"}, {"Tail1", "Pelvis"}]
PAIRS = [(a, b) for a in LOOSE for b in BODY if a != b and {a, b} not in NEAR]


class Solid:
    def __init__(self, path=PATH):
        with np.load(path) as f:
            data = {k: f[k] for k in f.files}
        self.points = {k[:-2]: v.astype(float) for k, v in data.items() if k.endswith(":v")}
        for n in ("NemesL", "NemesR", "Pendant"):  # верх пришит — считается свободный край
            p = self.points[n]
            self.points[n] = p[p[:, 1] < 0.35 * p[:, 1].min()]
        self.grid = {k[:-2]: v.astype(np.float32) / 50 for k, v in data.items() if k.endswith(":g")}
        self.place = {k[:-2]: (v[:3].astype(float), float(v[3])) for k, v in data.items() if k.endswith(":o")}
        self.ball = {n: (p.mean(0), float(np.linalg.norm(p - p.mean(0), axis=1).max())) for n, p in self.points.items()}

    def reach(self, j, a, b):
        """Глубина (плюс) или зазор (минус, не дальше −0,5) части a в части b, кадр j."""
        (pa, ma), (pb, mb) = j[a], j[b]
        m, off = mb.T @ ma, mb.T @ (pa - pb)
        lo, step = self.place[b]
        g = self.grid[b]
        c, r = self.ball[a]
        c = m @ c + off
        if ((c + r < lo) | (c - r > lo + step * (np.array(g.shape) - 1))).any():
            return -0.5
        q = (self.points[a] @ m.T + off - lo) / step
        q = q[((q >= 0) & (q <= np.array(g.shape) - 1)).all(1)]
        return max(float(map_coordinates(g, q.T, order=1).max()), -0.5) if len(q) else -0.5

    def depth(self, j, a, b):
        return max(self.reach(j, a, b), 0.0)

    def through(self, js, calm, step=1, most=0.12):
        """Клип: {(a, b): (глубина, секунда, в покое)} — самое глубокое сверх спокойной стойки больше чем на most."""
        out = {}
        for a, b in PAIRS:
            rest = self.depth(calm, a, b)
            d, i = max((self.depth(js[i], a, b), -i) for i in range(0, len(js), step))
            if d - rest > most:
                out[a, b] = (round(d, 2), round(-i / 60, 2), round(rest, 2))
        return dict(sorted(out.items(), key=lambda q: -q[1][0]))
