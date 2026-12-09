"""Живые лапы в стиле D39 для концептов существ (стандарт D98, docs/CREATURE_QUALITY.md).

Что даёт (всё строится в осях звена: сустав в начале координат, звено идёт вниз по −z, перёд — −y):
  limb(a, key, length, r_top, r_bot, …) — звено ступенями: толстое у тела, сужается к суставу (2–3 яруса восьмигранника,
      ярусы разного размера, как у боссов); верх уходит внутрь соседнего звена — видимых шарниров-дисков нет;
      front/back — выпирающая мышца (плечо, бедро, икра) вперёд или назад.
  paw(a, …) — настоящая лапа в осях стопы (низ на z = −h, носок к −y): подушка-ладонь, отдельные пальцы-бруски
      со щелями, когти клиньями на концах (светлые или тёмные), подушечки снизу.
  frog_foot(a, …) — длинная лягушачья стопа: пальцы веером, перепонка между ними, круглые подушечки на концах.
Модуль не задаёт шаблон ног: длины, толщины, углы и число пальцев выбирает каждое существо (запрет D98 на один
шаблон для всех). Зависит от scripts/blender/art_style.py (через concepts510/ck.py).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import ck as C  # noqa: E402

S = C.S


def limb(a, key, length, r_top, r_bot, tiers=2, front=0.0, back=0.0, cap=0.55, tail=0.35, sx=1.0, cut=0.38,
         matrix=None):
    """Звено ступенями от r_top к r_bot. front/back — насколько верхний ярус выпирает вперёд/назад (мышца);
    cap — доля r_top, на которую звено уходит вверх внутрь родителя; tail — доля r_bot вниз внутрь следующего;
    sx — сплющить поперёк (x), чтобы звено читалось лапой, а не трубой."""
    z_top = r_top * cap
    z_bot = -length - r_bot * tail
    span = z_top - z_bot
    for i in range(tiers):
        t = i / max(1, tiers - 1)
        r = r_top + (r_bot - r_top) * t
        k = 1.0 - t  # выпуклость мышцы — только у верхних ярусов
        z1 = z_top - span * i / tiers + (0.0 if i == 0 else 0.02)
        z0 = z_top - span * (i + 1) / tiers
        a.prism(key, S.octagon(-r * sx, r * sx, -r - front * k, r + back * k, r * cut), z0, z1, axis="z",
                matrix=matrix)


def paw(a, key, w, l, h, toes=4, toe_key=None, toe_len=None, spread=6.0, claw_key=None, claw=0.0, pad_key=None,
        heel=0.0, matrix=None):
    """Лапа: ладонь w × l (от пятки +heel до −l·0.55), высота h; toes пальцев-брусков со щелью между ними; когти
    длиной claw на концах; подушечки pad_key снизу пальцев."""
    toe_key = toe_key or key
    a.box(key, -w / 2, w / 2, -l * 0.55, l * 0.25 + heel, -h, h * 0.2, matrix=matrix)
    a.box(key, -w * 0.42, w * 0.42, -l * 0.35, l * 0.15 + heel, h * 0.1, h * 0.55, matrix=matrix)  # подъём лапы
    tw = w / toes * 0.78  # щель между пальцами ≈ 22 % шага
    tl = toe_len or l * 0.42
    for i in range(toes):
        fx = -w / 2 + w * (i + 0.5) / toes
        k = i - (toes - 1) / 2
        m = C.tilt((fx, -l * 0.5, 0.0), "Z", -k * spread)
        if matrix is not None:
            m = matrix @ m
        dz = abs(k) * h * 0.08  # крайние пальцы чуть ниже и короче — лапа круглая
        a.box(toe_key, fx - tw / 2, fx + tw / 2, -l * 0.5 - tl + abs(k) * tl * 0.12, -l * 0.42, -h, h * 0.05 - dz,
              matrix=m)
        if claw:
            y0 = -l * 0.5 - tl + abs(k) * tl * 0.12
            a.box(claw_key or "claw", fx - tw * 0.28, fx + tw * 0.28, y0 - claw, y0 + 0.03, -h + 0.005,
                  -h + h * 0.45, matrix=m)
        if pad_key:
            a.box(pad_key, fx - tw * 0.36, fx + tw * 0.36, y0 if claw else -l * 0.5 - tl * 0.8, -l * 0.5,
                  -h - 0.02, -h + 0.03, bevel=0.01, matrix=m)


def frog_foot(a, key, web_key, pad_key, w, l, h, toes=4, fan=14.0, matrix=None):
    """Лягушачья стопа: подъём, пальцы веером (длинные, тонкие), перепонка между ними, круглые подушечки."""
    a.box(key, -w * 0.3, w * 0.3, -l * 0.35, l * 0.12, -h, h * 0.35, matrix=matrix)
    a.prism(web_key, S.octagon(-w * 0.62, w * 0.62, -l * 0.9, -l * 0.3, w * 0.28), -h * 0.8, -h * 0.5,
            bevel=0.008, matrix=matrix)
    for i in range(toes):
        k = i - (toes - 1) / 2
        fx = k * w * 0.38  # пальцы врозь: щель между ними видна
        m = C.tilt((fx * 0.4, -l * 0.3, 0.0), "Z", -k * fan)
        if matrix is not None:
            m = matrix @ m
        a.box(key, fx - 0.04, fx + 0.04, -l * 1.02 + abs(k) * 0.06, -l * 0.3, -h, -h * 0.3, matrix=m)
        C.disc(a, pad_key, fx, -l * 1.06 + abs(k) * 0.06, 0.055, -h - 0.005, -h * 0.25, n=6, matrix=m)
