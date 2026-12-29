"""Барахольщик (босс 2, D142): шесть поз владельца и крупные планы сгибов. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг груди; руки и ноги можно вести к точке (bend — два звена). Точки и длины —
в точках листа, как у всех частей: (отступ, столбец сбоку, строка).

Запуск: blender --background --factory-startup --python brute2_poses.py -- <папка> <кадры через «;»>
Кадр: <поза>[:<вид>]; поза — имя из POSES; вид — front, 34, side, back, right или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно.
Зависит от: brute2_flex.py, d107_boss_kit.py.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brute2_flex as F  # noqa: E402
from brute2 import LID_OPEN  # noqa: E402
from brute2_flex import EMIT, GLOW, KIT, RIG, S, SIDES, V, cycles  # noqa: E402
from brute2_paint import AIM, KP  # noqa: E402

PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
SOLE = {t: V(s * 104, 1612, 1200) for t, s in SIDES}
GRIP = {"L": V(*RIG["Hook"][1]), "R": V(-246, 1572, 1040)}  # кулак левой, пальцы правой: этим концом рука тянется к цели


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок (верхом к левому боку), z — вокруг вертикали (лицом к левому боку)."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def spot(x, c, r):
    """Точка листа → место в стадах."""
    return V(x, c, r)


def lid(s, k):
    """Заслонка очков: k — на сколько открыта (1 — как построена, 0 — закрыта)."""
    return Matrix.Rotation(math.radians(LID_OPEN * (1 - k)), 4, Vector((1, AIM * s, 0)).normalized())


def lay(turns, move=(0, 0, 0)):
    """Места всех частей: turns — {часть: поворот от родителя}, move — сдвиг груди (стады)."""
    j = {}
    for n, (parent, _) in RIG.items():
        r = turns.get(n, Matrix.Identity(4))
        if parent:
            j[n] = j[parent] @ Matrix.Translation(PIVOT[n] - PIVOT[parent]) @ r
        else:
            j[n] = Matrix.Translation(PIVOT[n] + Vector(move)) @ r
    return j


def reach(turns, move, up, low, end, goal, pole):
    """Два звена up, low к точке goal: end — конец второго звена в покое, pole — куда смотрит сустав. Пишет повороты в turns."""
    j = lay(turns, move)
    base = j[RIG[up][0]].to_3x3()
    root = j[RIG[up][0]] @ (PIVOT[up] - PIVOT[RIG[up][0]])
    a, b = PIVOT[low] - PIVOT[up], end - PIVOT[low]
    way = base.inverted() @ (goal - root)
    pole = base.inverted() @ Vector(pole)
    d = min(max(way.length, abs(a.length - b.length) + 1e-3), (a.length + b.length) * 0.999)
    way.normalize()
    side = (pole - way * pole.dot(way)).normalized()
    k = (a.length_squared - b.length_squared + d * d) / (2 * d)
    knee = way * k + side * math.sqrt(max(a.length_squared - k * k, 0))
    ru = a.rotation_difference(knee).to_matrix()
    rl = (ru @ b).rotation_difference(way * d - knee).to_matrix() @ ru
    turns[up], turns[low] = ru.to_4x4(), (ru.inverted() @ rl).to_4x4()


def world(turns, move, name, r):
    """Поворот части name в мире, а не от родителя: ступня на земле, кисть по направлению."""
    j = lay({k: q for k, q in turns.items() if k != name}, move)
    turns[name] = j[RIG[name][0]].to_3x3().inverted().to_4x4() @ r


class Brute:
    def __init__(self, col):
        self.art = F.build()
        self.obj = self.art.build(col)
        KIT.cull(self.obj, self.art)
        F.after(self.obj, self.art)
        for i, key in enumerate(self.art.colors):
            if key in GLOW:
                nt = self.art.materials[i].node_tree
                next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = EMIT.get(key, 0.6)
        me = self.obj.data
        self.rest = [v.co.copy() for v in me.vertices]
        self.of = {}
        for f, part in zip(me.polygons, self.art.face_groups):
            for i in f.vertices:
                self.of.setdefault(part, set()).add(i)
        freeze(me, self.art.materials)

    def put(self, j):
        me = self.obj.data
        for part, ids in self.of.items():
            m = j[part] @ Matrix.Translation(-PIVOT[part])
            for i in ids:
                me.vertices[i].co = m @ self.rest[i]
        me.update()

    def low(self, *parts):
        me = self.obj.data
        return min((me.vertices[i].co.z for p in parts for i in self.of.get(p, ())), default=0.0)


def freeze(me, mats):
    """Рисунок красок — по позе покоя: место и нормаль покоя хранятся в вершинах и гранях, иначе пятна поплывут."""
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for v in me.vertices for c in v.co])
    me.attributes.new("rest_n", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", [c for f in me.polygons for c in f.normal])
    for mat in mats:
        nt = mat.node_tree
        for link in list(nt.links):
            a, sock = link.from_node, link.from_socket.name
            name = {("TEX_COORD", "Object"): "rest", ("NEW_GEOMETRY", "Position"): "rest", ("NEW_GEOMETRY", "True Normal"): "rest_n"}.get((a.type, sock))
            if not name or link.to_node.type == "BEVEL" or (name == "rest_n" and any(q.type == "BEVEL" for q in (i.links[0].from_node for i in link.to_node.inputs if i.links))):
                continue  # кромка считается по нынешней форме: и фаска, и нормаль рядом с ней
            q = nt.nodes.new("ShaderNodeAttribute")
            q.attribute_name = name
            nt.links.new(q.outputs["Vector"], link.to_socket)


# ── позы: функция → (повороты, сдвиг) ─────────────────────────────────────────────────────────────────────────────────
def built():
    return {}, (0, 0, 0)


def gape():
    """Проба лица: челюсть открыта, заслонки наполовину, брови врозь."""
    return {"Jaw": rot(30), "LidL": lid(1, 0.45), "LidR": lid(-1, 0.0), "BrowL": rot(0, 10), "BrowR": rot(0, 10)}, (0, 0, 0)


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(12 * k, 5 * k, 10 * k), "Pelvis": rot(-20 * k, -8 * k, -14 * k), "Neck": rot(8 * k), "Head": rot(8 * k, 0, 20 * k), "Jaw": rot(26 if k > 0 else 0),
           "Sack": rot(-7 * k, 4 * k), "Pans": rot(18 * k, 12 * k), "ScarfTail": rot(-14 * k), "SkirtF": rot(-32 if k > 0 else 6), "SkirtB": rot(28 if k > 0 else -6),
           "LampL": rot(20 * k, 16 * k), "LampR": rot(20 * k, 16 * k), "GearSack": rot(0, 11), "Hook": rot(12 * k), "Chain": rot(20 * k), "Fingers": rot(-40 if k > 0 else 25)}
    for t, s in SIDES:
        out["ArmUpper" + t] = rot(-50 if k > 0 else 35, -30 * s if k > 0 else -10 * s)
        out["Pad" + t] = rot(-18 if k > 0 else 10, -12 * s if k > 0 else 0)
        out["ArmLower" + t] = rot(-65 if k > 0 else 0)
        out["Hand" + t] = rot(35 * k, 0, 0)
        out["LegUpper" + t] = rot((-75 if s > 0 else 20) if k > 0 else -40, -8 * s)
        out["LegLower" + t] = rot((95 if s > 0 else 15) if k > 0 else 60)
        out["Foot" + t] = rot(-25 * k)
    return out, (0, 0, 0)


POSES = {"built": built, "gape": gape, "bend": bend, "bend2": lambda: bend(-1)}


# ── кадры ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
VIEWS = {"34": (-34, 0.1), "side": (-86, 0.04), "front": (0, 0.05), "back": (180, 0.06), "right": (40, 0.08)}


def shoot(prev, turn, brute, j, view, path):
    side = int(os.environ.get("PIX", 1100))
    if "@" in view:
        part, ang, wide, *more = view.split("@")
        ang, up, mid = float(ang), float(more[0]) if more else 0.05, j[part].translation.copy()
        wide = tall = float(wide) * KP
    else:
        ang, up = VIEWS[view]
        co = [v.co for v in brute.obj.data.vertices]
        flat = Matrix.Rotation(math.radians(ang), 3, "Z")
        xs, zs = [(flat @ c).x for c in co], [c.z for c in co]
        mid = flat.inverted() @ Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
        wide, tall = (max(xs) - min(xs)) * 1.12, (max(zs) - min(zs)) * 1.12
    turn.rotation_euler = (0, 0, -math.radians(ang))
    c, far, big = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid, 34.0, max(wide, tall)
    prev.shot(path, c + Vector((0, -far, far * up)), c, 36 * far / big, (round(side * wide / big), round(side * tall / big)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, names = os.path.abspath(argv[0]), argv[1].split(";")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("poses")
    bpy.context.scene.collection.children.link(col)
    brute = Brute(col)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    turn = KIT.turntable(prev)
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        brute.put(j)
        print("BRUTE_POSE", what, "низ", {p: round(brute.low(p), 2) for p in ("FootL", "FootR", "Fingers", "Hook", "Pelvis", "Sack")})
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, brute, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
