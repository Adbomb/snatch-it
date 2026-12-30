"""Просмотр окна магазина за Robux (D143) в браузере, без Roblox Studio.

Берёт дерево окна из scripts/lune/check_store_view.luau (настоящий код окна) и рисует его одной HTML-страницей: рамки,
заливки, картинки assets/store и шрифты установленного Roblox (Montserrat Black, RobloxEmoji) вшиты в неё (base64).
Раскладку движка повторяет приближённо — точный вид даёт только снимок в Studio.
Запуск из корня репозитория: python scripts/store/preview.py <папка> — папка получает index.html и снимки PNG, вдвое чётче
и с полем вокруг окна (scripts/store/shoot.mjs, установленный Chrome или Edge без окна). Шрифт не загрузился, текст вылез
или поле у подписи меню и у кнопок условий меньше 3 точек, числа таблицы шансов ближе 2.5 — ошибка, а не картинка.
Папка — вне репозитория: файлы шрифтов (и страницу с ними) в git не класть.
"""

import base64
import glob
import html
import json
import os
import subprocess
import sys

LINE = 1.219  # высота строки Montserrat в кеглях: TextSize в Roblox — высота строки (UITokensStore.FontLine)

out = os.path.abspath(sys.argv[1])
if out.startswith(os.getcwd() + os.sep):
    sys.exit("папка просмотра — вне репозитория: в странице вшиты шрифты Roblox")
os.makedirs(out, exist_ok=True)
tree = os.path.join(out, "tree.json")
subprocess.run(["lune", "run", "scripts/lune/check_store_view.luau", tree], check=True)


def data(path, kind):
    with open(path, "rb") as f:
        return f"data:{kind};base64,{base64.b64encode(f.read()).decode()}"


images = {os.path.basename(f)[:-4]: data(f, "image/png") for f in sorted(glob.glob("assets/store/*.png"))}
found = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\*\content\fonts\Montserrat-Black.ttf"))
if not found:
    sys.exit("нет шрифтов: Roblox не установлен")
folder = os.path.dirname(max(found, key=os.path.getmtime))
fonts = {
    "Montserrat Black": data(os.path.join(folder, "Montserrat-Black.ttf"), "font/ttf"),
    "RobloxEmoji": data(os.path.join(folder, "RobloxEmoji.ttf"), "font/ttf"),
}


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
    # доля от родителя, который сам растёт по содержимому, в браузере считается нулём вместе с точками рядом
    wide = f"calc({sx * 100}% + {sw}px)" if sx else f"{sw}px"
    st.append("width:max-content" if auto else f"width:{wide}")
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
            look += f"font-size:{size / LINE}px;white-space:pre"
            text = f'<span style="{look}">{html.escape(node["text"])}</span>'
        else:
            most, least = limit["max"] / scale / LINE, limit["min"] / scale / LINE
            text = f'<span class="fit" data-max="{most}" data-min="{least}" style="{look}">{html.escape(node["text"])}</span>'
    elif stroke:
        st.append(f"box-shadow:0 0 0 {stroke['width']}px {rgba(stroke['color'], stroke['fade'])}")
    if node["class"] == "ImageLabel" and node.get("image"):
        url = f"var(--{node['image']})"
        ox, oy, rw, rh = node["rect"]
        if node["fit"] == "Slice":
            a, b, c, d, k = node["slice"]
            st.append(f"border-style:solid;border-width:{a * k}px;border-image:{url} {a} fill;box-sizing:border-box")
        elif node["fit"] == "Tile":
            st.append(f"background:{url} 0 0/{node['tile']}px {node['tile']}px")
        elif rw:
            st.append(f"background:{url} {-ox / rw * 100}% 0")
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


faces = "".join(f'@font-face{{font-family:"{name}";src:url({url})}}' for name, url in fonts.items())
vars_ = "".join(f"--{name}:url({url});" for name, url in images.items())
PAD = 34  # точек вокруг окна: свечение 24, ярлык «NEW!» 9
page = [
    f"""<!doctype html><meta charset=utf-8><title>Магазин D143 — просмотр</title><style>
{faces}:root{{{vars_}}}
*{{margin:0;box-sizing:content-box}}body{{background:#23303a;font-family:"Montserrat Black","RobloxEmoji";line-height:{LINE}}}
span{{paint-order:stroke fill}}.fit{{white-space:pre-line}}.shot{{position:relative;overflow:hidden;width:max-content;margin-bottom:16px;
background:linear-gradient(#5d8fb8,#8d7a63 46%,#5b6f4c 72%,#3f7a45)}}
body.wait .shot{{visibility:hidden}}#bad{{font:700 28px sans-serif;color:#fff;background:#b00020;padding:24px;white-space:pre-wrap}}
</style><body class="wait">"""
]
made = json.load(open(tree, encoding="utf-8"))
for one in made["shots"]:
    k = one["scale"]
    pad = PAD * k
    page.append(
        f'<div class="shot" id="{one["name"]}" data-k="{k}" style="padding:{pad}px"><div style="position:relative;'
        f'width:{one["w"] * k}px;height:{one["h"] * k}px"><div style="position:absolute;left:0;top:0;width:{one["w"]}px;'
        f'height:{one["h"]}px;transform:scale({k});transform-origin:0 0">{draw(one["tree"], one.get("text", k))}</div></div></div>'
    )
page.append(f'<script>const ODDS={json.dumps(made["odds"], ensure_ascii=False)};</script>')
page.append(
    """<script>
const NAMES=["Montserrat Black","RobloxEmoji"],PROBE={"Montserrat Black":"Shop Магазин 0123","RobloxEmoji":"\\ue002"};
// Шрифты вшиты; не разобрались — ошибка. check() говорит «да» и про незнакомое имя, поэтому сверяется и сам шрифт, и ширина.
async function fonts(){const bad=[];for(const n of NAMES){const f=`20px "${n}"`;
 await document.fonts.load(f,PROBE[n]).catch(()=>{});
 const have=[...document.fonts].some(x=>x.family.replace(/"/g,"")===n&&x.status==="loaded");
 const c=document.createElement("canvas").getContext("2d"),w=t=>{c.font=t;return c.measureText(PROBE[n]).width};
 if(!have||!document.fonts.check(f,PROBE[n])||w(`20px "${n}",monospace`)===w("20px monospace"))bad.push(n)}
 return bad}
const pen=document.createElement("canvas").getContext("2d");
// строки текста: что в строке, её край слева и справа, базовая линия (точки окна)
function lines(s,k){const t=s.firstChild,all=[];if(!t)return all;const b=s.parentElement.getBoundingClientRect();
 for(let i=0;i<t.length;i++){const r=document.createRange();r.setStart(t,i);r.setEnd(t,i+1);const q=r.getClientRects()[0];
  if(!q||!q.width)continue;let l=all.find(l=>Math.abs(l.y-q.top)<2);if(!l)all.push(l={y:q.top,text:"",x0:1e9,x1:-1e9});
  l.text+=t.data[i];if(t.data[i]!==" "){l.x0=Math.min(l.x0,q.left);l.x1=Math.max(l.x1,q.right)}l.h=q.height}
 const px=parseFloat(s.style.fontSize);pen.font=`${px}px "Montserrat Black"`;
 for(const l of all){const m=pen.measureText(l.text);const base=(l.y-b.top)/k+0.968*px+(l.h/k-1.219*px)/2;
  l.top=base-m.actualBoundingBoxAscent;l.low=base+m.actualBoundingBoxDescent;l.left=(l.x0-b.left)/k;l.right=(l.x1-b.left)/k}
 return all}
window.ready=(async()=>{const problems=[],notes=[];const bad=await fonts();
 if(bad.length){document.body.innerHTML='<div id="bad"></div>';document.getElementById("bad").textContent=
  "Шрифт не загрузился: "+bad.join(", ")+". Просмотр не показан.";document.body.className="";return{fonts:bad,problems,notes}}
 const css=getComputedStyle(document.documentElement),pics=[...document.styleSheets[0].cssRules].find(r=>r.selectorText===":root").style;
 await Promise.all([...pics].map(async n=>{const i=new Image();i.src=pics.getPropertyValue(n).trim().slice(4,-1).replace(/"/g,"");
  await i.decode().catch(()=>problems.push("картинка "+n))}));
 for(const d of document.querySelectorAll("[data-rays]")){const [x,y,w,h]=d.dataset.rays.split(",").map(Number);
  const W=d.clientWidth,H=d.clientHeight;d.style.backgroundSize=512*W/w+"px "+512*H/h+"px";
  d.style.backgroundPosition=-x*W/w+"px "+-y*H/h+"px";d.style.backgroundRepeat="no-repeat"}
 const grown=[...document.querySelectorAll("[style*='rotate(']")];
 for(const s of document.querySelectorAll(".fit")){const b=s.parentElement;let n=+s.dataset.max;const low=+s.dataset.min;
  for(;;n-=.25){n=Math.max(n,low);s.style.fontSize=n+"px";
   if(n<=low||(s.scrollWidth<=b.clientWidth+.5&&s.offsetWidth<=b.clientWidth+.5&&s.offsetHeight<=b.clientHeight+.5))break}
  const shot=s.closest(".shot").id,where=shot+": «"+s.textContent+"»";
  if(s.scrollWidth>b.clientWidth+1||s.offsetHeight>b.clientHeight+1)problems.push(where+" не помещается: "+s.scrollWidth+"×"+s.offsetHeight+" в "+b.clientWidth+"×"+b.clientHeight);
  else if(n<+s.dataset.max-.3)notes.push(where+" ужат: "+n.toFixed(1)+" вместо "+(+s.dataset.max).toFixed(1))}
 // поля: от обводки текста до внутреннего края рамки кнопки, точек
 const edge=(s,most)=>{const face=s.parentElement.parentElement,shot=s.closest(".shot");
  let k=+shot.dataset.k;const r=face.getBoundingClientRect();k=r.width/face.clientWidth;
  const st=parseFloat(s.style.webkitTextStrokeWidth)/2,b=s.parentElement.getBoundingClientRect(),dx=(b.left-r.left)/k,dy=(b.top-r.top)/k;
  const all=lines(s,k);return{n:all.length,x:Math.min(...all.map(l=>Math.min(l.left+dx,face.clientWidth-l.right-dx)))-st,
   top:Math.min(...all.map(l=>l.top+dy))-st,low:face.clientHeight-Math.max(...all.map(l=>l.low+dy))-st}};
 const least={};const keep=(name,v,text)=>{if(!least[name]||v<least[name][0])least[name]=[+v.toFixed(2),text]};
 for(const s of document.querySelectorAll("[title^='Nav_'] .fit")){if(s.closest("[title=New]"))continue;const e=edge(s);
  const w=s.closest(".shot").id+": меню «"+s.textContent+"»";keep("меню, сбоку",e.x,w);if(e.x<3)problems.push(w+" — до края "+e.x.toFixed(2))}
 for(const s of document.querySelectorAll("[title=Odds] [title=Chip] .fit")){const e=edge(s);const w=s.closest(".shot").id+": кнопка «"+s.textContent+"»";
  if(e.n>1){keep("две строки, сверху",e.top,w);keep("две строки, снизу",e.low,w)}
  if(e.n>2||(e.n>1&&Math.min(e.top,e.low)<3)||e.x<1)problems.push(w+` — строк ${e.n}, сверху ${e.top.toFixed(2)}, снизу ${e.low.toFixed(2)}, сбоку ${e.x.toFixed(2)}`)}
 // таблица шансов на телефоне: зазор между обводками соседних столбцов у всех строк, какие бывают
 pen.font=`${ODDS.text}px "Montserrat Black"`;const TIGHT=2.5;
 for(const row of ODDS.rows){let x=ODDS.widths[0],end=pen.measureText(row[0]).width+ODDS.stroke;
  if(row.length!==ODDS.widths.length)problems.push("таблица шансов: столбцов "+row.length);
  row.slice(1).forEach((t,i)=>{const w=pen.measureText(t).width,c=x+ODDS.widths[i+1]/2,gap=c-w/2-ODDS.stroke-end;
   keep("столбцы шансов",gap,row.join(" | "));if(gap<TIGHT)problems.push("столбцы шансов: "+gap.toFixed(2)+" — "+row.join(" | "));
   end=c+w/2+ODDS.stroke;x+=ODDS.widths[i+1]})}
 notes.push("строк таблицы шансов проверено: "+ODDS.rows.length);
 document.body.className="";return{fonts:[],problems,notes,least}})();
</script>"""
)
index = os.path.join(out, "index.html")
open(index, "w", encoding="utf-8").write("\n".join(page))
print(index)
sys.exit(subprocess.run(["node", "scripts/store/shoot.mjs", index, out]).returncode)
