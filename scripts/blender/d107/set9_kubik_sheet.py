"""Сверка кубического мамонта с листом владельца (2026-12-15): скелет и модель поверх видов листа, сравнение с ручным.

Что делает (PIL, без Blender), по рендерам d107_render (`assets/concepts/monsters/d107/<slug>/color/`):
- skel — скелет `set9_skeleton_kubik` поверх видов спереди, сбоку и сзади листа (суставы и кости);
- model — наш вид спереди, сбоку и сзади полупрозрачно поверх листа в одном масштабе (1 пиксель листа = 0.05 стада)
  и 3/4 листа рядом с нашим 3/4;
- trio — главный кадр отчёта: лист | новый мамонт | ручной мамонт D39 — сбоку и в 3/4, одной камерой набора D107,
  одной высоты (как в игре при одной редкости).
Масштаб рендера — по двум суставам вида сбоку из info.json (голова и бедро): ортокамеры видов спереди, сбоку и сзади
у набора D107 одни (масштаб и высота центра), поэтому тот же масштаб и та же высота годятся для всех трёх видов.
Запуск: python scripts/blender/d107/set9_kubik_sheet.py <skel|model|trio> <папка вывода>
Зависит от: Pillow, set9_skeleton_kubik.py.
"""

import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import set9_skeleton_kubik as SK  # noqa: E402

D107 = os.path.join(ROOT, "assets", "concepts", "monsters", "d107")
BG = (27, 36, 51)
UP = 3  # увеличение листа на кадрах сверки


def sheet():
    return Image.open(os.path.join(ROOT, SK.SHEET)).convert("RGB")


def to_sheet(view, p):
    """Точка модели (x, y, z) → пиксель листа на виде view."""
    cfg = SK.MAMMOTH["views"][view]
    x, y, z = p
    h = {"side": y, "front": x, "back": -x}[view]
    return cfg["cx"] + h / SK.K, cfg["ground"] - z / SK.K


def render(slug, view):
    o = Image.open(os.path.join(D107, slug, "color", view + ".png")).convert("RGBA")
    return o


def info(slug):
    with open(os.path.join(D107, slug, "color", "info.json"), encoding="utf-8") as f:
        return json.load(f)


def cam_map(slug, neck, hip):
    """Масштаб (пикселей рендера на стад) и пиксель шеи на рендере сбоку: по суставам «голова» (шея) и «бедро»."""
    js = info(slug)["joints_side"]
    (hx, hy), (bx, by) = js["голова"], js["бедро"]
    s = (bx - hx) / (hip[1] - neck[1])
    return s, (hx, hy)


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


def skel(out):
    sh = sheet()
    J = SK.resolved()
    tiles = []
    for view in ("front", "side", "back"):
        x0, y0, x1, y1 = SK.MAMMOTH["views"][view]["box"]
        im = sh.crop((x0, y0, x1, y1)).resize(((x1 - x0) * UP, (y1 - y0) * UP), Image.LANCZOS)
        d = ImageDraw.Draw(im)

        def P(name):
            u, v = to_sheet(view, J[name])
            return (u - x0) * UP, (v - y0) * UP

        for a, b, kind in SK.bones():
            col = {"spine": (255, 200, 40), "limb": (255, 90, 90), "tusk": (90, 220, 255), "trunk": (190, 255, 120),
                   "ear": (255, 140, 230), "tail": (255, 170, 60)}.get(kind, (200, 200, 200))
            d.line([P(a), P(b)], fill=col, width=4)
        for name in J:
            u, v = P(name)
            d.ellipse((u - 6, v - 6, u + 6, v + 6), fill=(255, 255, 255), outline=(0, 0, 0))
        tiles.append(im)
    row(tiles, 1000).save(os.path.join(out, "skelet_na_vidah.png"))


def model(out, slug="set9_mammoth_kubik"):
    sh = sheet()
    J = SK.resolved()
    s, (hx, hy) = cam_map(slug, J["neck"], J["hip_L"])
    f = UP / SK.K / s  # рендер → пиксели листа × UP
    tiles = []
    for view in ("front", "side", "back"):
        x0, y0, x1, y1 = SK.MAMMOTH["views"][view]["box"]
        base = sh.crop((x0, y0, x1, y1)).resize(((x1 - x0) * UP, (y1 - y0) * UP), Image.LANCZOS)
        o = render(slug, view)
        o = o.resize((int(o.width * f), int(o.height * f)), Image.LANCZOS)
        # опорная точка рендера: шея (сбоку — пиксель сустава; спереди и сзади — центр кадра по горизонтали)
        u_s, v_s = to_sheet(view, J["neck"])
        ox, oy = (hx * f if view == "side" else o.width / 2), hy * f  # спереди и сзади ось зверя — центр кадра
        canvas = Image.new("RGBA", base.size, (0, 0, 0, 0))
        canvas.paste(o, (int((u_s - x0) * UP - ox), int((v_s - y0) * UP - oy)), o)
        ours = Image.new("RGB", base.size, BG)
        ours.paste(canvas.convert("RGB"), (0, 0), canvas)
        tiles.append(Image.blend(base, ours, 0.5))
    row(tiles, 1000).save(os.path.join(out, "nalozhenie_na_vidy.png"))
    x0, y0, x1, y1 = SK.MAMMOTH["views"]["q34"]["box"]
    row([sh.crop((x0, y0, x1, y1)), on_bg(crop_alpha(render(slug, "q34")))], 800).save(
        os.path.join(out, "q34_list_i_nash.png"))


def trio(out):
    """Лист | новый | ручной D39 — сбоку и 3/4, одной камерой набора D107; все трое — одной высоты, как в игре при одной
    редкости (рост по редкости, D100)."""
    sh = sheet()
    H = 640
    rows = []
    for view, box in (("side", (287, 228, 721, 575)), ("q34", (972, 226, 1312, 592))):
        rows.append(row([sh.crop(box), on_bg(crop_alpha(render("set9_mammoth_kubik", view), 6)),
                         on_bg(crop_alpha(render("set9_mammoth", view), 6))], H))
    w = max(r.width for r in rows)
    outim = Image.new("RGB", (w, H * 2 + 16), (16, 18, 24))
    outim.paste(rows[0], (0, 0))
    outim.paste(rows[1], (0, H + 16))
    outim.save(os.path.join(out, "list_novyj_ruchnoj.png"))


def pair(out, slug="set9_mammoth_kubik"):
    """Лист | наш — сбоку и 3/4 одной камерой набора D107, одной высоты (отчёт круга 3)."""
    sh = sheet()
    H = 720
    rows = [row([sh.crop(box), on_bg(crop_alpha(render(slug, view), 6))], H)
            for view, box in (("side", (287, 228, 721, 575)), ("q34", (972, 226, 1312, 592)))]
    w = max(r.width for r in rows)
    outim = Image.new("RGB", (w, H * 2 + 16), (16, 18, 24))
    outim.paste(rows[0], (0, 0))
    outim.paste(rows[1], (0, H + 16))
    outim.save(os.path.join(out, "list_i_nash.png"))


if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    {"skel": skel, "model": model, "trio": trio, "pair": pair}[mode](out)
    print("SHEET_OK", mode, out)
