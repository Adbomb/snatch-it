"""Золотые карты цвета Легендарного для всех видов (D100): для каждого шаблона карт src/server/Looks/<вид> находит
исходную карту цвета (*_color.png в assets/textures; если файлов с таким именем несколько — тот набор монстров, чья
карта в <набор>_ids.json совпадает с ColorMap шаблона) и делает золотую тем же рецептом, что scripts/d100_gold_map.py
(светотень на золотой лестнице, места свечения *_emis.png остаются цветными). Размер — как у загруженной карты
(size в <набор>_ids.json, иначе как у исходника). Пишет assets/textures/gold/<вид>_gold.png (в git не хранятся —
пересобираются) и assets/textures/gold/sources.json (вид → исходник, яркость, размер).
Запуск: python scripts/make_gold_maps.py [--balance] [вид …] (--balance — рецепт v5: масса тела — в середину лестницы) (без видов — все, у которых ещё нет золота в gold_maps.json).
Зависит от Pillow и numpy.
"""

import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = os.path.join(ROOT, "src", "server", "Looks")
TEX = os.path.join(ROOT, "assets", "textures")
OUT = os.path.join(TEX, "gold")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from d100_gold_map import gold  # noqa: E402


def kit_maps():
    """id цвета → (набор, размер) из assets/models/monsters/<набор>/<набор>_ids.json."""
    res = {}
    base = os.path.join(ROOT, "assets", "models", "monsters")
    for kit in os.listdir(base):
        p = os.path.join(base, kit, f"{kit}_ids.json")
        if os.path.exists(p):
            for item, m in (json.load(open(p, encoding="utf-8")).get("maps") or {}).items():
                if m.get("color"):
                    res[(item, str(m["color"]))] = (kit, m.get("size"))
    return res


def sources():
    pngs = {}
    for root, _, files in os.walk(TEX):
        if os.path.abspath(root).startswith(os.path.abspath(OUT)):
            continue
        for f in files:
            if f.endswith("_color.png"):
                pngs.setdefault(f[:-10], []).append(os.path.join(root, f))
    kits = kit_maps()
    res, bad = {}, []
    for f in sorted(os.listdir(LOOKS)):
        name = f[: -len(".model.json")]
        if name.startswith("Boss") or name.endswith("_Gold"):
            continue
        color = json.load(open(os.path.join(LOOKS, f), encoding="utf-8"))["Properties"]["ColorMap"].split("//")[-1]
        cands = pngs.get(name, [])
        kit, size = kits.get((name, color), (None, None))
        if kit:
            pick = [c for c in cands if os.sep + kit + os.sep in c]
        else:
            pick = [c for c in cands if os.sep + "monsters" + os.sep not in c] if len(cands) > 1 else cands
        if len(pick) != 1:
            bad.append((name, cands))
            continue
        emis = pick[0].replace("_color.png", "_emis.png")
        res[name] = {"src": pick[0], "emis": emis if os.path.exists(emis) else None, "size": size}
    return res, bad


def make(name, info):
    src = Image.open(info["src"]).convert("RGBA")
    rgb = np.asarray(src, np.float32)[..., :3] / 255.0
    alpha = np.asarray(src)[..., 3]
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    mean = float(lum[alpha > 0].mean())
    lo, hi = np.percentile(lum[alpha > 0], [2, 98])
    stretch = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1) ** 0.9
    if BALANCE:
        # v5 (проба 2026-12-11): у почти чёрного и почти белого вида основная масса тела уходила в тёмную бронзу или
        # в сливки. Половина — ранг пикселя (основная масса — в середину лестницы), половина — светотень; лестница
        # 0.22…0.9 — без самых тёмных и самых светлых ступеней.
        flat = lum[alpha > 0]
        order = np.sort(flat)
        rank = np.searchsorted(order, lum) / max(1, order.size)
        stretch = 0.22 + 0.68 * (0.5 * stretch + 0.5 * rank)
        # lift — поправка вида: сколько ступеней лестницы прибавить, если золото темнее остальных
        stretch = np.clip(stretch + info.get("lift", 0), 0, 0.97)
    out = gold(stretch)
    if info["emis"]:
        emis = np.asarray(Image.open(info["emis"]).convert("L").resize(src.size), np.float32) / 255.0
        keep = np.clip((emis - 0.15) / 0.35, 0, 1)[..., None]
        out = out * (1 - keep) + rgb * 255.0 * keep
    img = Image.fromarray(np.dstack([np.clip(out, 0, 255).astype(np.uint8), alpha]), "RGBA")
    if info["size"] and img.size[0] != info["size"]:
        img = img.resize((info["size"], info["size"]), Image.LANCZOS)
    path = os.path.join(OUT, f"{name}_gold.png")
    img.save(path)
    return path, mean


BALANCE = False


def main():
    global BALANCE
    sys.stdout.reconfigure(encoding="utf-8")
    if "--balance" in sys.argv:
        sys.argv.remove("--balance")
        BALANCE = True
    os.makedirs(OUT, exist_ok=True)
    found, bad = sources()
    for name, cands in bad:
        print("НЕТ ИСХОДНИКА", name, cands)
    done = json.load(open(os.path.join(TEX, "gold_maps.json"), encoding="utf-8"))
    want = sys.argv[1:] or [n for n in found if n not in done]
    report = {}
    for name in want:
        path, mean = make(name, found[name])
        report[name] = {"src": os.path.relpath(found[name]["src"], ROOT), "mean": round(mean, 3)}
        print("GOLD", name, os.path.relpath(path, ROOT), "яркость %.2f" % mean)
    with open(os.path.join(OUT, "sources.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("золотых карт:", len(want))


if __name__ == "__main__":
    main()
