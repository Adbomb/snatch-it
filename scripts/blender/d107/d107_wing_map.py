"""D107 · ромашковая стрекоза: квадраты D39 на лепестках крыльев — только в карте цвета, сетка и развёртка не меняются.

Зачем: лепесток — большая ровная пластина лицом к солнцу. В светлой зоне 1 она ярче порога Bloom (0.75), сияние
добивает её до чистого белого, а рисунка на ней нет (краска wing без колец). Поэтому белое чуть ниже порога, и по
лепестку идут квадраты: 2 поперёк, ряды от корня к кончику, в двух близких тонах, с бороздкой-контуром.
Что делает: берёт меш из FBX, находит плоскости лепестков (8 больших граней: 4 крыла, верх и низ), считает место точки
карты на лепестке (поперёк и вдоль) и умножает запечённый цвет на рисунок. Золото — те же квадраты своими цветами.
Запуск — сам, из d107_boss_export.py: после bake (цвет) и после золота; повторно — с чистых карт из
assets/concepts/…/clean (отметка wing_map в meta.json): python scripts/blender/d107/d107_wing_map.py [color|gold]
Зависит от: d107_studio_fixture.py (меш из FBX), scripts/make_gold_maps.py (золото тела), Pillow, numpy.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
MODELS = os.path.join(ROOT, "assets", "models", "monsters", "d107")
CLEAN = os.path.join(ROOT, "assets", "concepts", "monsters", "d107", "z1_dragonfly_boss", "clean")
UID = "Z1DaisywingDragonfly"
SIZE, SS = 1024, 3
COLS, ROWS = 2, 8  # квадратов поперёк и вдоль лепестка
LONG, WIDE = 3.0, (0.9, 1.05)  # студы: длина и ширина плоской грани лепестка
INSET, GROOVE, ROUND = 0.09, 0.07, 0.17  # доли клетки: отступ контура от края, ширина бороздки, скругление угла
PAPER = ((224, 228, 233), 26)  # белое крыла на запечённой карте и допуск: прожилки и сердцевину не трогаем
WHITE = {"a": (0.955, 0.955, 0.96), "b": (0.905, 0.91, 0.93), "line": (0.72, 0.77, 0.85), "rest": (0.92, 0.92, 0.925)}
YELLOW = {"a": (238, 190, 78), "b": (218, 163, 50), "line": (150, 92, 16), "rest": (226, 174, 62)}


def mesh(uid):
    import d107_render as R

    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, "mesh.json")
        subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python",
                        os.path.join(HERE, "d107_studio_fixture.py"), "--", "baked", uid, tmp],
                       check=True, stdout=subprocess.DEVNULL, timeout=120)
        with open(tmp, encoding="utf-8") as f:
            m = json.load(f)
    return np.array(m["v"], np.float64), np.array(m["t"])


def straight(v, tris, rough):
    """Точная ось лепестка: его остров лежит в развёртке ровно, вдоль u или v — берём ту ось, что ближе к главной."""
    a, b, c = v[max(tris, key=lambda q: np.linalg.norm(np.cross(v[q[1], :3] - v[q[0], :3], v[q[2], :3] - v[q[0], :3])))]
    edge = np.stack([(b - a)[:3], (c - a)[:3]], 1)  # 3 × 2
    to_uv = np.stack([(b - a)[6:8], (c - a)[6:8]], 1)
    axes = (edge @ np.linalg.inv(to_uv)).T  # куда в студах ведут u и v
    axes /= np.linalg.norm(axes, axis=1, keepdims=True)
    best = max(axes, key=lambda q: abs(q @ rough))
    return best if abs(best @ rough) > 0.97 else rough


def petals(v, t):
    """Плоскости лепестков: [(номера треугольников, начало, ось вдоль, ось поперёк, длина, полуширина)]."""
    groups = {}
    for i, tri in enumerate(t):
        n, p = v[tri[0], 3:6], v[tri[0], :3]
        key, d = tuple(np.round(n, 2)), float(n @ p)
        same = [k for k in groups if k[:3] == key and abs(k[3] - d) < 0.05]  # прожилки выступают на 0.02, пластина — 0.12
        groups.setdefault(same[0] if same else (*key, d), []).append(i)
    out = []
    for key, ids in groups.items():
        p = v[np.unique(t[ids]), :3]
        c = p.mean(0)
        ax = straight(v, t[ids], np.linalg.svd(p - c)[2][0])
        run = p @ ax
        if run.max() - run.min() < LONG or abs(p[:, 0]).max() < 2:  # не лепесток (хвост, бок тела)
            continue
        if abs(p[run.argmax(), 0]) < abs(p[run.argmin(), 0]):  # корень — у тела
            ax = -ax
        side = np.cross(np.array(key[:3]), ax)
        side /= np.linalg.norm(side)
        s, r = p @ side, p @ ax
        mid = (s.max() + s.min()) / 2
        if not WIDE[0] < s.max() - s.min() < WIDE[1]:  # торец пластины или не лепесток
            continue
        out.append((ids, r.min(), ax, side, r.max() - r.min(), mid, (s.max() - s.min()) / 2))
    return out


def coords(v, t, flat):
    """Каждой точке карты (с запасом SS): доля поперёк 0…1 и вдоль 0…1; nan — не лепесток."""
    n = SIZE * SS
    uv = v[:, 6:8] * n
    across, along = np.full((n, n), np.nan, np.float32), np.full((n, n), np.nan, np.float32)
    for ids, lo, ax, side, length, mid, half in flat:
        run, sid = (v[:, :3] @ ax - lo) / length, (v[:, :3] @ side - mid) / half / 2 + 0.5
        for a, b, c in t[ids]:
            p = uv[[a, b, c]]
            x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 4, 0)
            x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 5, n)
            det = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
            if abs(det) < 1e-9:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
            w0 = ((p[1, 1] - p[2, 1]) * (xx - p[2, 0]) + (p[2, 0] - p[1, 0]) * (yy - p[2, 1])) / det
            w1 = ((p[2, 1] - p[0, 1]) * (xx - p[2, 0]) + (p[0, 0] - p[2, 0]) * (yy - p[2, 1])) / det
            w2 = 1 - w0 - w1
            h = np.array([np.hypot(*(p[2] - p[1])), np.hypot(*(p[0] - p[2])), np.hypot(*(p[1] - p[0]))])
            pad = 3 * h / abs(det)  # запас 3 точки за край: кайма на швах развёртки
            ok = (w0 >= -pad[0]) & (w1 >= -pad[1]) & (w2 >= -pad[2])
            r, k = yy[ok].astype(int), xx[ok].astype(int)
            across[r, k] = w0[ok] * sid[a] + w1[ok] * sid[b] + w2[ok] * sid[c]
            along[r, k] = w0[ok] * run[a] + w1[ok] * run[b] + w2[ok] * run[c]
    return across, along


def pattern(across, along, tone):
    """Рисунок лепестка (n, n, 3): клетки двух тонов и бороздка скруглённым квадратом в каждой."""
    x, y = np.nan_to_num(across) * COLS, np.nan_to_num(along) * ROWS
    cx, cy = np.clip(np.floor(x), 0, COLS - 1), np.clip(np.floor(y), 0, ROWS - 1)
    qx, qy = np.abs(x - cx - 0.5), np.abs(y - cy - 0.5)
    edge = 0.5 - INSET - ROUND
    dist = np.hypot(np.maximum(qx - edge, 0), np.maximum(qy - edge, 0)) - ROUND
    line = np.abs(dist) < GROOVE / 2
    out = np.where(((cx + cy) % 2 == 0)[..., None], np.float32(tone["a"]), np.float32(tone["b"]))
    return np.where(line[..., None], np.float32(tone["line"]), out)


def small(a):
    return a.reshape(SIZE, SS, SIZE, SS, -1).mean((1, 3))


def paint(uid, what):
    v, t = mesh(uid)
    flat = petals(v, t)
    if len(flat) != 8:
        raise RuntimeError(f"{uid}: лепестковых граней {len(flat)}, ждали 8")
    across, along = coords(v, t, flat)
    on = small(np.isfinite(across).astype(np.float32))[..., 0]
    color, gold = os.path.join(TEX, f"{uid}_color.png"), os.path.join(GOLD, f"{uid}_gold.png")
    base = np.asarray(Image.open(os.path.join(CLEAN, f"{uid}_color.png")).convert("RGB"), np.float32)
    ref = np.float32(PAPER[0])
    light = base.mean(2) / ref.mean()  # тени у корня, запечённые bake
    tint = np.abs(base / np.maximum(base.mean(2, keepdims=True), 1) - ref / ref.mean()).max(2)
    paper = (tint < 0.05) & (base.mean(2) > 150) & (base.mean(2) < ref.mean() + 4)
    here = (on * paper)[..., None]
    if what == "color":
        art = base * small(pattern(across, along, WHITE))
        rest = base * np.float32(WHITE["rest"])  # торцы и изнанка ступеней
        out = np.where(paper[..., None], rest, base) * (1 - here) + art * here
        path = color
    else:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import make_gold_maps as M
        M.BALANCE = True  # рецепт v5, как в d107_boss_export.make_gold; источник — карта без квадратов
        M.make(uid, {"src": os.path.join(CLEAN, f"{uid}_color.png"), "emis": os.path.join(GOLD, f"{uid}_keep.png"), "size": None})
        base = np.asarray(Image.open(gold).convert("RGB"), np.float32)
        shade = np.clip(light, 0.8, 1)[..., None]
        out = np.where(paper[..., None], np.float32(YELLOW["rest"]) * shade, base) * (1 - here)
        out += small(pattern(across, along, YELLOW)) * shade * here
        path = gold
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(path)
    print("D107_WING_OK", uid, what, f"граней {len(flat)}, точек крыла {100 * float(here.mean()):.1f} % карты,",
          "средний цвет", (out * here).sum((0, 1)) // here.sum())


def one(uid, what):
    meta_path = os.path.join(MODELS, f"{uid}.meta.json")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    if not meta.get("wing_map"):  # свежий bake: чистая карта — в запас
        shutil.copyfile(os.path.join(TEX, f"{uid}_color.png"), os.path.join(CLEAN, f"{uid}_color.png"))
    if "color" in what:
        paint(uid, "color")
        meta["wing_map"] = "d107_wing_map.py"
        with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    if "gold" in what and uid.endswith("Stern"):
        paint(uid, "gold")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    what = sys.argv[1:] or ["color", "gold"]
    os.makedirs(CLEAN, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda uid: one(uid, what), (UID, UID + "Stern")))


if __name__ == "__main__":
    main()
