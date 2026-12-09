"""Сборка четвероногого монстра D99 на «наборе босса» (boss_kit.py): поза, ноги, морда, веки, брови.

Что делает: общая сборка для модулей монстров пачек D99 (d99_*.py, начиная с пачки Свалки 1): по описанию модуля
ставит тело и голову в позу, считает ноги (d99_kit.legs, IK в плоскости y–z), приземляет позу, рисует морду из
набора (глаза, нос, рот, щёки — на голове; веки и брови — отдельными частями для мимики) и собирает части в
коллекции Concept. Своё у монстра — тело, голова, хвост и украшения (функции модуля), звенья и стопы ног (тоже
функции модуля, стопы — из набора). Договор результата — scripts/blender/pilot/run.py.

Что модуль задаёт (имена в модуле):
  ID, PALETTE, RINGS, K (масштаб до стадов), DROP, BODY_C, NECK, HEAD_P, HEAD_S, HEAD_OFF (необязательно: вынос
  головы на шее, в осях тела), LEGS, YAW, SOLES, POSES, EYE_CAM,
  FACE (boss_kit.FaceLayout), FACE_STYLE {eye_h, cut, round, nose, nose_key, cheek, cheek_key, lid_key, brow_len,
  brow_thick, iris_key, white_key, mouth (False — рта из набора нет: у монстра своя пасть)};
  body(a, p), head(a, p), upper(a, length, front), lower(a, length, front), foot(a, front, name);
  extra(add, g, mb, mh, p) — по желанию (хвост, гребень, корона…); TOE — носок стопы в осях стопы.
Поза p: lift, pitch, head (yaw, nod, roll), look, cover (веко 0…1), brow (настроение или пара L/R), mouth, legs.
Зависит от Blender, d99_kit.py, boss_kit.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d99_kit as D  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = D.C


def rig(M, p):
    """Матрицы позы: mb — тело, chains — ноги, g — приземление и масштаб, mh — голова."""
    mb = Matrix.Translation((0.0, 0.0, p["lift"] - M.DROP)) @ C.tilt(M.BODY_C, "X", p["pitch"])
    chains = D.legs(M.LEGS, p["legs"], mb, M.YAW)
    g = Matrix.Scale(M.K, 4) @ Matrix.Translation((0.0, 0.0, -D.ground(chains, M.SOLES)))
    yaw, nod, roll = p["head"]
    off = Matrix.Translation(getattr(M, "HEAD_OFF", (0.0, 0.0, 0.0)))  # голова вынесена на шее (в осях тела)
    mh = mb @ off @ C.tilt(M.NECK, "Z", yaw) @ C.tilt(M.NECK, "X", nod) @ C.tilt(M.NECK, "Y", roll)
    hs = getattr(M, "HEAD_S", 1.0)
    if hs != 1.0:
        mh = mh @ Matrix.Translation(M.HEAD_P) @ Matrix.Scale(hs, 4) @ Matrix.Translation(-M.HEAD_P)
    return mb, chains, g, mh


def face(a, M, p):
    """Глаза, щёки, нос и рот из набора на голове (раскладка M.FACE, стиль M.FACE_STYLE)."""
    F, st = M.FACE, M.FACE_STYLE
    for s in (1, -1):
        BK.eye(a, p["look"], h=st.get("eye_h", 0.7), cut=st.get("cut", 0.0), round_iris=st.get("round", False),
               iris=st.get("iris_key", "iris"), white=st.get("white_key", "white"), m=F.eye(s))
        if st.get("cheek"):
            BK.cheek(a, s, st["cheek"], key=st.get("cheek_key", "blush"), m=F.cheek(s))
    if st.get("nose"):
        BK.nose(a, st["nose"], key=st.get("nose_key", "nose"), m=F.nose())
    if st.get("mouth", True):
        BK.mouth(a, p["mouth"], m=F.mouth())


def _mood(p, s):
    b = p["brow"]
    return b if isinstance(b, str) else (b[0] if s == 1 else b[1])


def dome(a, keys, c, rx, ry, rz, n=6, z0=None, cut=0.38, matrix=None):
    """Купол ступенями D39 (как C.blob), но цвет — по ярусам: keys — ключ или список ключей снизу вверх (короче n —
    последний повторяется). Радужная плёнка, светлое брюхо, тёмный низ — без накладок."""
    lo = -rz if z0 is None else max(-rz, z0 - c[2])
    for k in range(n):
        a0 = lo + (rz - lo) * k / n
        a1 = lo + (rz - lo) * (k + 1) / n
        f = max(math.sqrt(max(1 - (((a0 + a1) / 2) / rz) ** 2, 0.0)), 0.42)
        wx, wy = rx * f, ry * f
        key = keys if isinstance(keys, str) else keys[min(k, len(keys) - 1)]
        a.prism(key, BK.S.octagon(c[0] - wx, c[0] + wx, c[1] - wy, c[1] + wy, min(wx, wy) * cut),
                c[2] + a0 - (0.008 if k else 0), c[2] + a1 + 0.008, axis="z", matrix=matrix)


def chunk(a, key, c, rx, ry, rz, cut=0.24, step=0.0, z0=None, matrix=None):
    """Крупная чистая форма (дизайнер v4: «немного крупных блоков, не куча пластин»): одна масса — восьмигранник в
    плане (срезанные вертикальные рёбра, cut — доля меньшей полуоси); step > 0 — по краю сверху и снизу один узкий
    ярус высотой rz·step (изгиб только по краю); z0 — обрезать снизу."""
    lo = c[2] - rz if z0 is None else max(c[2] - rz, z0)
    hi = c[2] + rz
    h = rz * step

    def oct_(k):
        return BK.S.octagon(c[0] - rx * k, c[0] + rx * k, c[1] - ry * k, c[1] + ry * k, min(rx, ry) * k * cut)

    a.prism(key, oct_(1.0), lo + h, hi - h, axis="z", matrix=matrix)
    if step:
        a.prism(key, oct_(0.84), hi - h - 0.01, hi, axis="z", matrix=matrix)
        if z0 is None:
            a.prism(key, oct_(0.84), lo, lo + h + 0.01, axis="z", matrix=matrix)


def crystal(a, key, key_l, w=0.3, h=0.7, m=None):
    """Кристалл (лёд, аметист): квадратный столбик с острой четырёхгранной вершиной и светлой гранью-бликом;
    основание — z = 0, ось — z. Острия нет у основания: стоит на поверхности, не втыкается."""
    with BK.placed(a, m):
        a.box(key, -w / 2, w / 2, -w / 2, w / 2, 0.0, h * 0.62, bevel=0)
        a.frustum(key, (-w / 2, w / 2, -w / 2, w / 2), (0.0, 0.0, 0.0, 0.0), h * 0.62, h, bevel=0)
        a.box(key_l, -w / 2 - 0.01, -w / 2 + 0.08 * w / 0.3, -w / 2 - 0.01, -w * 0.1, h * 0.08, h * 0.56, bevel=0)


def stepped_top(c, rx, ry, rz, n, z0, y_from, y_to):
    """Верхний контур (y, z) ступенчатого купола C.blob по середине (x = 0) на участке y_from…y_to: по нему кладут
    полосы и гребни, чтобы они шли по ступеням, а не висели над ними."""
    lo = max(-rz, z0 - c[2])
    tiers = []
    for k in range(n):
        a0 = lo + (rz - lo) * k / n
        a1 = lo + (rz - lo) * (k + 1) / n
        f = max(math.sqrt(max(1 - (((a0 + a1) / 2) / rz) ** 2, 0.0)), 0.42)
        tiers.append((c[1] - ry * f, c[1] + ry * f, c[2] + a1))
    pts = []
    for y in [y_from + (y_to - y_from) * i / 60 for i in range(61)]:
        z = max((t for y0, y1, t in tiers if y0 <= y <= y1), default=c[2] + lo)
        if pts and abs(pts[-1][1] - z) > 1e-6:
            pts.append((y, pts[-1][1]))
        if not pts or abs(pts[-1][1] - z) > 1e-6 or y == y_to:
            pts.append((y, z))
    return pts


def face_at(M, point):
    """Точка морды в позе покоя (для кадра face)."""
    _, _, g, mh = rig(M, M.POSES["idle"])
    return tuple(g @ mh @ Vector(point))


def build(M, pose):
    """Строит монстра модуля M в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return D.lean(lambda ps: _build(M, ps), pose)


def _build(M, pose):
    if pose not in M.POSES:
        raise ValueError(f"{M.ID}: неизвестная поза {pose!r}")
    p = M.POSES[pose]
    col = D.collection()
    mb, chains, g, mh = rig(M, p)
    part = D.part_factory(M.ID, M.PALETTE, M.RINGS, getattr(M, "BLOCKS", None))
    arts = []

    def add(name, transform, fn, *args):
        a = part(name, transform)
        fn(a, *args)
        arts.append(a)
        return a

    st = M.FACE_STYLE
    add("Body", g @ mb, M.body, p)
    add("Head", g @ mh, lambda a: (M.head(a, p), face(a, M, p)))
    for side, s in (("L", 1), ("R", -1)):
        add("Eyelid" + side, g @ mh, lambda a, s=s: BK.lid(a, s, st.get("eye_h", 0.7), p["cover"],
                                                           key=st.get("lid_key", "mainS"), m=M.FACE.eye(s)))
        add("Brow" + side, g @ mh, lambda a, s=s: BK.brow(a, s, _mood(p, s), length=st.get("brow_len", 1.5),
                                                          thick=st.get("brow_thick", 0.33), m=M.FACE.brow(s)))
    if hasattr(M, "extra"):
        M.extra(add, g, mb, mh, p)
    joints = []
    toe_pt = Vector(getattr(M, "TOE", (0.0, -0.6, -0.12)))
    for name, (hip, knee, ankle, foot) in chains.items():
        _, _, _, l1, l2, front = M.LEGS[name]
        top, low, end = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        add(top + name, g @ D.seg(hip, knee), M.upper, l1, front)
        add(low + name, g @ D.seg(knee, ankle), M.lower, l2, front)
        add(end + name, g @ foot, M.foot, front, name)
        toe = foot @ toe_pt
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(M.EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


def prod_spec(extra=None):
    """PROD_SPEC для производства: тело, голова, веки, брови + части модуля extra {имя: (родитель, роль, якорь,
    кость)}."""
    parts = {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.NECK + Vector(getattr(m, "HEAD_OFF", (0.0, 0.0, 0.0)))),
                 "neck"),
        "EyelidL": ("Head", "lid", ("bbox", 0.5, 1.0, 0.35), None),
        "EyelidR": ("Head", "lid", ("bbox", 0.5, 1.0, 0.35), None),
        "BrowL": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
        "BrowR": ("Head", "brow", ("in", 0.15, ("bbox", 0.5, 0.5, 0.5)), None),
    }
    parts.update(extra or {})
    return {"eye_part": "Head", "parts": parts}
