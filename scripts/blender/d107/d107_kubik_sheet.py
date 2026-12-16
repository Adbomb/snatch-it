"""Сверка вида D107 с кубическим листом владельца: скелет и модель поверх видов листа, «лист | наш» (любой вид).

Обобщение `set9_kubik_sheet.py` (мамонт) на все виды по кубическим листам (зона 1 «зелёный лес» и дальше).
Модуль скелета вида (`<slug>_skel.py` рядом) отдаёт:
    SHEET = "assets/concepts/refs_d107/<лист>"   # путь от корня репозитория
    K = 0.05                                      # стадов модели на пиксель листа
    CR = {"views": {"front": {"box": (x0, y0, x1, y1), "cx": ось, "ground": земля},
                    "side": {...}, "back": {...}, "q34": {"box": (...)}},
          "joints": {...}, "mirror": (...), "chains": [...]}  # как MAMMOTH в set9_skeleton_kubik.py
    def resolved(): ...; def bones(): ...          # как в set9_skeleton_kubik.py
Оси модели (D107): −y — морда, +x — левый бок, z — вверх. Лист: сбоку видна левая сторона (морда слева, x листа → y
модели), спереди правая половина кадра — левый бок зверя (x модели), сзади — наоборот.

Что делает (PIL, без Blender), по рендерам d107_render (`assets/concepts/monsters/d107/<slug>/color/`, info.json с
lo / hi / ortho — d107_kit с 2026-12-15):
- skel — скелет поверх видов листа спереди, сбоку и сзади → skelet_na_vidah.png;
- model — наш вид спереди, сбоку и сзади полупрозрачно поверх листа в одном масштабе → nalozhenie_na_vidy.png,
  и 3/4 листа рядом с нашим 3/4 → q34_list_i_nash.png;
- pair — главный кадр отчёта: лист | наш — сбоку и в 3/4 одной камерой набора D107, одной высоты → list_i_nash.png.
Привязка рендера к листу — по габаритам модели (lo, hi) и орто-масштабу: центр кадра вида — центр габаритов, пикселей на
стад = ширина кадра / ortho. Скелет на это не влияет: если модель уехала от листа — это видно на наложении.

Запуск: python scripts/blender/d107/d107_kubik_sheet.py <slug скелета (модуль без .py)> <slug модели> <skel|model|pair>
<папка вывода>
Зависит от: Pillow, модуль скелета вида.
"""

import importlib
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)

D107 = os.path.join(ROOT, "assets", "concepts", "monsters", "d107")
BG = (27, 36, 51)
UP = 2  # увеличение листа на кадрах сверки (листы зоны 1 крупнее листа мамонта)
COLORS = {"spine": (255, 200, 40), "limb": (255, 90, 90), "tusk": (90, 220, 255), "trunk": (190, 255, 120),
          "ear": (255, 140, 230), "tail": (255, 170, 60), "wing": (120, 200, 255), "fin": (120, 200, 255),
          "neck": (255, 220, 120), "horn": (200, 160, 255)}


class Sheet:
    def __init__(self, skel_mod):
        self.SK = importlib.import_module(skel_mod)
        self.CR = getattr(self.SK, "CR", None) or getattr(self.SK, "MAMMOTH")
        self.K = self.SK.K
        self.img = Image.open(os.path.join(ROOT, self.SK.SHEET)).convert("RGB")

    def box(self, view):
        return self.CR["views"][view]["box"]

    def to_sheet(self, view, p):
        """Точка модели (x, y, z) → пиксель листа на виде view."""
        cfg = self.CR["views"][view]
        x, y, z = p
        h = {"side": y, "front": x, "back": -x}[view]
        return cfg["cx"] + h / self.K, cfg["ground"] - z / self.K

    def crop_up(self, view, up=UP):
        x0, y0, x1, y1 = self.box(view)
        return self.img.crop((x0, y0, x1, y1)).resize(((x1 - x0) * up, (y1 - y0) * up), Image.LANCZOS)


SUB = os.environ.get("D107_SHEET_SUB", "color")  # папка рендеров: color, а для этапа 1 — stage1 (урок 11)


def render(slug, view, sub=None):
    sub = sub or SUB
    return Image.open(os.path.join(D107, slug, sub, view + ".png")).convert("RGBA")


def info(slug, sub=None):
    sub = sub or SUB
    with open(os.path.join(D107, slug, sub, "info.json"), encoding="utf-8") as f:
        return json.load(f)


def on_bg(o):
    bg = Image.new("RGBA", o.size, BG + (255,))
    bg.alpha_composite(o)
    return bg.convert("RGB")


def crop_alpha(o, pad=20):
    bb = o.getbbox()
    return o.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(o.width, bb[2] + pad), min(o.height, bb[3] + pad)))


def row(ims, H, gap=12):
    ims = [i.resize((max(1, i.width * H // i.height), H), Image.LANCZOS) for i in ims]
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), H), (16, 18, 24))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def stack(rows, gap=16):
    w = max(r.width for r in rows)
    out = Image.new("RGB", (w, sum(r.height for r in rows) + gap * (len(rows) - 1)), (16, 18, 24))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + gap
    return out


def skel(sh, slug, out):
    J = sh.SK.resolved()
    tiles = []
    for view in ("front", "side", "back"):
        x0, y0, _, _ = sh.box(view)
        im = sh.crop_up(view)
        d = ImageDraw.Draw(im)

        def P(name):
            u, v = sh.to_sheet(view, J[name])
            return (u - x0) * UP, (v - y0) * UP

        for a, b, kind in sh.SK.bones():
            d.line([P(a), P(b)], fill=COLORS.get(kind, (200, 200, 200)), width=4)
        for name in J:
            u, v = P(name)
            d.ellipse((u - 5, v - 5, u + 5, v + 5), fill=(255, 255, 255), outline=(0, 0, 0))
        tiles.append(im)
    row(tiles, 900).save(os.path.join(out, "skelet_na_vidah.png"))


def model(sh, slug, out):
    inf = info(slug)
    lo, hi = inf["lo"], inf["hi"]
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    rw, rh = inf.get("res", (1200, 900))
    ppu = rw / inf["ortho"]  # пикселей рендера на стад (орто-масштаб — по ширине кадра)
    f = 1.0 / (sh.K * ppu)  # пиксель рендера → пиксели листа
    tiles = []
    for view in ("front", "side", "back"):
        x0, y0, _, _ = sh.box(view)
        base = sh.crop_up(view)
        o = render(slug, view)
        o = o.resize((max(1, int(o.width * f * UP)), max(1, int(o.height * f * UP))), Image.LANCZOS)
        # центр кадра рендера — центр габаритов модели; на листе это точка to_sheet(c)
        u_c, v_c = sh.to_sheet(view, c)
        ox, oy = int((u_c - x0) * UP - o.width / 2), int((v_c - y0) * UP - o.height / 2)
        canvas = Image.new("RGBA", base.size, (0, 0, 0, 0))
        canvas.paste(o, (ox, oy), o)
        ours = Image.new("RGB", base.size, BG)
        ours.paste(canvas.convert("RGB"), (0, 0), canvas)
        tiles.append(Image.blend(base, ours, 0.5))
    row(tiles, 900).save(os.path.join(out, "nalozhenie_na_vidy.png"))
    x0, y0, x1, y1 = sh.box("q34")
    row([sh.img.crop((x0, y0, x1, y1)), on_bg(crop_alpha(render(slug, "q34")))], 800).save(
        os.path.join(out, "q34_list_i_nash.png"))


def pair(sh, slug, out, H=720):
    """Лист | наш — сбоку и 3/4 одной камерой набора D107, одной высоты (главный кадр отчёта)."""
    rows = [row([sh.img.crop(sh.box(view)), on_bg(crop_alpha(render(slug, view), 6))], H) for view in ("side", "q34")]
    stack(rows).save(os.path.join(out, "list_i_nash.png"))


if __name__ == "__main__":
    skel_mod, slug, mode, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    sh = Sheet(skel_mod)
    {"skel": skel, "model": model, "pair": pair}[mode](sh, slug, out)
    print("SHEET_OK", mode, out)
