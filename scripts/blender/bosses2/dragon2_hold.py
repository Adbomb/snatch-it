"""Мягкая кожа Дракона (босс 10, D142 п. 17–18): за какие части держатся вершины запечённой части — доли из assets/models/Boss10Dragon2.solid.json.

Берут dragon2_motion_show.py (показ) и dragon2_export.py, шаг skin (меши с костями для игры). Зависит только от numpy.
"""

import numpy as np


def lumps(me):
    """Связные куски меша: номера вершин."""
    up = list(range(len(me.vertices)))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    for e in me.edges:
        up[top(e.vertices[0])] = top(e.vertices[1])
    out = {}
    for i in range(len(up)):
        out.setdefault(top(i), []).append(i)
    return list(out.values())


def shares(me, co, part):
    """Доли вершин меша me: [[часть, доля] …] на вершину. co — их места от точки вращения в осях Roblox, part — запись части в solid.json."""
    there, rows = np.array(part["v"]), [None] * len(co)
    far = np.linalg.norm(there[None] - co[:, None], axis=2)  # вершина меша × вершина solid.json
    for lump in lumps(me):  # у соседних кусков вершины бывают в одном месте, а доли разные: сперва ищется кусок целиком
        ids = min((q for _, q in part["pieces"]), key=lambda q: float(far[np.ix_(lump, q)].min(1).max()))
        ids = ids if far[np.ix_(lump, ids)].min(1).max() < 0.01 else range(len(there))
        for i in lump:
            k = min(ids, key=lambda q: far[i, q])
            assert far[i, k] < 0.01, (i, far[i, k], "solid.json от другой модели: шаг draft")
            rows[i] = part["hold"][k]
    return rows
