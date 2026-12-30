"""Просмотр окна магазина за Robux (D143) в браузере, без Roblox Studio.

Берёт дерево окна из scripts/lune/check_store_view.luau (настоящий код окна) и рисует его HTML-страницей: рамки, заливки,
картинки assets/store, текст шрифтами установленного Roblox. Раскладку движка повторяет приближённо — точный вид даёт
только снимок в Studio.
Запуск из корня репозитория: python scripts/store/preview.py <папка> — папка получает index.html, картинки и шрифты.
"""

import glob
import html
import json
import os
import shutil
import subprocess
import sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
tree = os.path.join(out, "tree.json")
subprocess.run(["lune", "run", "scripts/lune/check_store_view.luau", tree], check=True)
for f in glob.glob("assets/store/*.png"):
    shutil.copy(f, out)
fonts = sorted(glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\*\content\fonts\Montserrat-Black.ttf")))
for name in ("Montserrat-Black.ttf", "RobloxEmoji.ttf"):
    shutil.copy(os.path.join(os.path.dirname(fonts[-1]), name), out)


def rgba(color, alpha):
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha:.3f})"


def draw(node, scale, row=False):
    kids = {}
    for k in node["kids"]:
        kids.setdefault(k["class"], []).append(k)
    st = []
    (px, pw, py, ph) = node["pos"]
    (sx, sw, sy, sh) = node["size"]
    ax, ay = node["anchor"]
    move = f"translate({-ax * 100}%,{-ay * 100}%)" if not row else ""
    if row:
        st.append(f"position:relative;flex-shrink:0;order:{node['order']}")
    else:
        st.append(f"position:absolute;left:calc({px * 100}% + {pw}px);top:calc({py * 100}% + {ph}px)")
    auto = node["auto"] in ("X", "XY")
    st.append("width:max-content" if auto else f"width:calc({sx * 100}% + {sw}px)")
    st.append(f"height:calc({sy * 100}% + {sh}px);z-index:{node['z']};isolation:isolate")
    grow = kids["UIScale"][0]["scale"] if "UIScale" in kids else 1
    st.append(f"transform:{move} rotate({node['rot']}deg) scale({grow});transform-origin:{ax * 100}% {ay * 100}%")
    if node["rot"]:
        st[-1] = f"transform:{move} rotate({node['rot']}deg);transform-origin:50% 50%"
    if not node["show"]:
        st.append("display:none")
    if node["clip"] or node["class"] == "ScrollingFrame":
        st.append("overflow:hidden")
    if "UICorner" in kids:
        st.append(f"border-radius:{kids['UICorner'][0]['radius']}px")
    if node["alpha"] > 0:
        if "UIGradient" in kids:
            g = kids["UIGradient"][0]
            stops = ",".join(f"{rgba(c, node['alpha'])} {t * 100:.2f}%" for t, c in g["stops"])
            st.append(f"background:linear-gradient({g['rot'] + 90}deg,{stops})")
        else:
            st.append(f"background:{rgba(node['bg'], node['alpha'])}")
    text = ""
    stroke = kids.get("UIStroke", [None])[0]
    if node["class"] == "TextLabel":
        size = node.get("px")
        limit = kids.get("UITextSizeConstraint", [None])[0]
        side = {"Left": "flex-start", "Center": "center", "Right": "flex-end"}[node["ax"]]
        down = {"Top": "flex-start", "Center": "center", "Bottom": "flex-end"}[node["ay"]]
        st.append(f"display:flex;justify-content:{side};align-items:{down};text-align:{node['ax'].lower()}")
        look = f"color:{rgba(node['color'], node['fade'])};"
        if stroke:
            look += f"-webkit-text-stroke:{2 * stroke['width']}px {rgba(stroke['color'], stroke['fade'] * node['fade'])};"
        if size:
            look += f"font-size:{size}px;white-space:nowrap"
            text = f'<span style="{look}">{html.escape(node["text"])}</span>'
        else:
            most, least = limit["max"] / scale, limit["min"] / scale
            text = f'<span class="fit" data-max="{most}" data-min="{least}" style="{look}">{html.escape(node["text"])}</span>'
    elif stroke:
        st.append(f"box-shadow:0 0 0 {stroke['width']}px {rgba(stroke['color'], stroke['fade'])}")
    if node["class"] == "ImageLabel" and node.get("image"):
        url = f"url({node['image']}.png)"
        ox, oy, rw, rh = node["rect"]
        if node["fit"] == "Slice":
            a, b, c, d, k = node["slice"]
            st.append(f"border-style:solid;border-width:{a * k}px;border-image:{url} {a} fill;box-sizing:border-box")
        elif node["fit"] == "Tile":
            st.append(f"background:{url} 0 0/{node['tile']}px {node['tile']}px")
        elif rw:
            st.append(f"background:{url} {-ox / rw * 100}% 0;--rays:{ox},{oy},{rw},{rh}")
        else:
            fit = {"Fit": "contain", "Crop": "cover", "Stretch": "100% 100%"}[node["fit"]]
            st.append(f"background:{url} center/{fit} no-repeat")
        if node["tint"] != "#ffffff":
            st.append("filter:brightness(0)")
        st.append(f"opacity:{node['fade']}")
    inner = ""
    layout = "UIListLayout" in kids
    if layout:
        st.append(f"display:flex;align-items:center;justify-content:center;gap:{kids['UIListLayout'][0]['gap']}px")
    if "UIPadding" in kids:
        p = kids["UIPadding"][0]
        st.append(f"display:flex;padding:0 {p['right']}px 0 {p['left']}px")
    for k in node["kids"]:
        if "pos" in k:
            inner += draw(k, scale, layout or "UIPadding" in kids)
    rays = ' data-rays="%s"' % ",".join(map(str, node["rect"])) if node.get("rect") and node["rect"][2] else ""
    return f'<div title="{html.escape(node["name"])}"{rays} style="{";".join(st)}">{text}{inner}</div>'


page = [
    """<!doctype html><meta charset=utf-8><style>
@font-face{font-family:M;src:url(Montserrat-Black.ttf)}@font-face{font-family:E;src:url(RobloxEmoji.ttf)}
*{margin:0;box-sizing:content-box}body{background:#47704f;font-family:M,E;line-height:1.05;padding:20px}
span{paint-order:stroke fill}.shot{position:relative;margin:26px 24px 40px;display:inline-block;vertical-align:top}
h2{font:700 16px sans-serif;color:#fff;position:absolute;top:-24px;left:0;white-space:nowrap}</style>"""
]
for i, one in enumerate(json.load(open(tree, encoding="utf-8"))):
    k = one["scale"]
    page.append(
        f'<div class="shot" id="s{i}" style="width:{one["w"] * k}px;height:{one["h"] * k}px"><h2>{one["name"]}</h2>'
        f'<div style="position:absolute;left:0;top:0;width:{one["w"]}px;height:{one["h"]}px;transform:scale({k});'
        f'transform-origin:0 0">{draw(one["tree"], k)}</div></div>'
    )
page.append(
    """<script>
window.ready=Promise.all([...new Set([...document.querySelectorAll('[style*=url]')].map(d=>(/url\(([^)]+)\)/.exec(d.getAttribute('style'))||[])[1]))]
 .map(u=>{const i=new Image();i.src=u;(window.keep=window.keep||[]).push(i);return i.decode().catch(()=>u)}));
for(const d of document.querySelectorAll('[data-rays]')){const [x,y,w,h]=d.dataset.rays.split(',').map(Number);
 const W=d.clientWidth,H=d.clientHeight;d.style.backgroundSize=512*W/w+'px '+512*H/h+'px';
 d.style.backgroundPosition=-x*W/w+'px '+-y*H/h+'px';d.style.backgroundRepeat='no-repeat'}
document.fonts.ready.then(()=>{window.small=[];for(const s of document.querySelectorAll('.fit')){const b=s.parentElement;
 let n=+s.dataset.max;const low=+s.dataset.min;for(;;n-=.25){s.style.fontSize=n+'px';
 if(n<=low||(s.offsetWidth<=b.clientWidth+.5&&s.offsetHeight<=b.clientHeight+1&&s.scrollWidth<=b.clientWidth+.5))break}
 const bad=s.scrollWidth>b.clientWidth+1||s.offsetHeight>b.clientHeight+3;
 if(bad){window.small.push(b.closest('.shot').querySelector('h2').textContent+': '+s.textContent);s.dataset.bad=1}
 s.dataset.size=n}})
</script>"""
)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write("\n".join(page))
print(os.path.join(out, "index.html"))
