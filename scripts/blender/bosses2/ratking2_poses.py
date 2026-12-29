"""Крысиный король (босс 3 King Squeak, D142): шесть поз и крупные планы сгибов. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг груди; руки и ноги можно вести к точке (два звена). Точки и длины — в точках
листа, как у всех частей: (отступ, столбец сбоку, строка). Способ — из brute2_poses.py.

Запуск: tools/blend.sh scripts/blender/bosses2/ratking2_poses.py <папка> <кадры через «;»>
Кадр: <поза>[:<вид>]; поза — имя из POSES; вид — front, 34, side, back, right или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно;
touch — вместо кадра счёт: какие части входят друг в друга в этой позе, чего нет в покое. FAST=1 — черновые кадры без красок, за секунды.
Зависит от: ratking2_flex.py, d107_boss_kit.py.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ratking2_flex as F  # noqa: E402
from ratking2 import LID  # noqa: E402
from ratking2_flex import EMIT, GLOW, KIT, KP, RIG, S, V, cycles  # noqa: E402

SIDES = (("L", 1), ("R", -1))
PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
UP = 0.45  # какую долю поворота плеча повторяет наплечник
HANGS = ("Tassels",)  # висит отвесно в любой позе
OUT = {"L": Vector((1, 0.5, 0)), "R": Vector((-1, 0.5, 0))}  # локти — наружу и назад
KNEE = {"L": Vector((0.3, -1, 0)), "R": Vector((-0.3, -1, 0))}


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз (висящее — низом назад), y — верхом к левому боку, z — лицом к левому боку."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def lids(k):
    """Веки: 1 — открыты, как построены, 0 — закрыты."""
    return rot(LID * (1 - k))


def fist(k=1.0):
    """Пальцы левой лапы: 1 — сжаты, 0 — как построены, меньше нуля — растопырены."""
    return rot(0, 62 * k, 0)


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
    """Поворот части name в мире, а не от родителя: ступня на земле, посох по направлению."""
    j = lay({k: q for k, q in turns.items() if k != name}, move)
    turns[name] = j[RIG[name][0]].to_3x3().inverted().to_4x4() @ r


class King:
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

    def touch(self, j):
        """Пары частей, которые пересекаются в позе: {(а, б): сколько пар треугольников}."""
        me = self.obj.data
        faces, trees, hits = {}, {}, {}
        for f, part in zip(me.polygons, self.art.face_groups):
            faces.setdefault(part, []).append(tuple(f.vertices))
        for part, fs in faces.items():
            m = j[part] @ Matrix.Translation(-PIVOT[part])
            trees[part] = BVHTree.FromPolygons([m @ c for c in self.rest], fs)
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                n = len(trees[a].overlap(trees[b]))
                if n:
                    hits[a, b] = n
        return hits

    def low(self, *parts):
        """Самая низкая точка частей, в точках листа над землёй."""
        me = self.obj.data
        return min((me.vertices[i].co.z for p in parts for i in self.of.get(p, ())), default=0.0) / KP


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


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(12 * k, 5 * k, 10 * k), "Pelvis": rot(-20 * k, -8 * k, -14 * k), "Neck": rot(8 * k), "Head": rot(8 * k, 0, 20 * k), "Jaw": rot(26 if k > 0 else 0), "Eyelids": lids(0.5),
           "Skirt": rot(-34 if k > 0 else 8), "Chain": rot(-8 * k), "Cape": rot(10 * k), "Cape2": rot(22 * k), "CapeL": rot(30 * k, -8), "CapeR": rot(16 * k, 8), "FingersL": fist(0.8 * k),
           "Tail1": rot(14 * k, 0, 10 * k), "Tail2": rot(0, 0, 24 * k), "Tail3": rot(0, 0, 30 * k), "EarL": rot(0, 0, 20 * k), "EarR": rot(0, 0, 20 * k)}
    for t, s in SIDES:
        out["ArmUpper" + t] = rot(-50 if k > 0 else 35, -30 * s if k > 0 else -10 * s)
        out["Pad" + t] = rot(-18 if k > 0 else 10, -12 * s if k > 0 else 0)
        out["ArmLower" + t] = rot(-65 if k > 0 else 0)
        out["Hand" + t] = rot(35 * k)
        out["LegUpper" + t] = rot((-75 if s > 0 else 20) if k > 0 else -40, -8 * s)
        out["LegLower" + t] = rot((95 if s > 0 else 15) if k > 0 else 60)
        out["Foot" + t] = rot(-25 * k)
    return out, (0, 0, 0)


def pose(torso=None, move=(0, 0, 0), feet=None, arms=None, eyes=1.0, **parts):
    """Собрать позу. torso — поворот груди, move — её сдвиг (точки листа: вбок, назад, вниз); feet — {сторона: (щиколотка, поворот стопы в
    мире, куда колено)}; arms — {сторона: (запястье, куда локоть, поворот кисти в мире)}, наплечник идёт за плечом; eyes — открытость век;
    parts — повороты частей от родителя. Висящее (HANGS) висит отвесно, его повороты — отклонение от отвеса."""
    turns = {"Torso": torso or rot(), "Eyelids": lids(eyes)}
    swings = {n: parts.pop(n, rot()) for n in HANGS}
    turns.update(parts)
    move = Vector((move[0], move[1], -move[2])) * KP
    for t, (ankle, foot, knee) in (feet or {}).items():
        reach(turns, move, "LegUpper" + t, "LegLower" + t, PIVOT["Foot" + t], V(*ankle), knee)
        world(turns, move, "Foot" + t, foot)
    for t, (wrist, elbow, hand) in (arms or {}).items():
        reach(turns, move, "ArmUpper" + t, "ArmLower" + t, PIVOT["Hand" + t], V(*wrist), elbow)
        if hand:
            world(turns, move, "Hand" + t, hand)
        lift = Matrix.Identity(3).to_quaternion().slerp(turns["ArmUpper" + t].to_3x3().to_quaternion(), UP)
        turns["Pad" + t] = lift.to_matrix().to_4x4() @ turns.get("Pad" + t, rot())
    ahead = turns["Torso"].to_3x3() @ Vector((0, -1, 0))
    face = Matrix.Rotation(math.atan2(ahead.x, -ahead.y), 4, "Z")
    for n, r in swings.items():
        world(turns, move, n, face @ r)
    return turns, move


def stand():
    """Стойка: опёрся на посох, левая лапа наготове, голова чуть повёрнута и опущена — смотрит исподлобья."""
    return pose(rot(3, 0, 6), (4, 0, 9), {"L": ((118, 1586, 1184), rot(0, 0, 10), KNEE["L"]), "R": ((-110, 1646, 1184), rot(0, 0, -8), KNEE["R"])},
                {"L": ((250, 1580, 868), OUT["L"], rot(-14, -10, -16)), "R": ((-240, 1458, 770), OUT["R"], rot(0, 0, 0))},
                Pelvis=rot(-2, 0, -4), Neck=rot(3), Head=rot(2, 0, -13), FingersL=fist(0.12), Skirt=rot(-1), Cape2=rot(3), CapeL=rot(5), CapeR=rot(2), Tail2=rot(0, 0, 5), Tail3=rot(0, 0, -8))


def step():
    """Шаг: левая нога впереди, правая толкается носком, посох вынесен вперёд, плащ и хвост отстают."""
    return pose(rot(10, -4, 14), (10, -22, 24), {"L": ((104, 1470, 1174), rot(-14, 0, 4), KNEE["L"]), "R": ((-106, 1752, 1118), rot(38, 0, -8), KNEE["R"])},
                {"L": ((232, 1716, 838), OUT["L"], rot(24, -8, 6)), "R": ((-236, 1372, 742), OUT["R"], rot(-6, 0, 6))},
                Pelvis=rot(-8, 4, -14), Neck=rot(-3), Head=rot(-6, 3, -12), FingersL=fist(0.25), Skirt=rot(-20), Cape=rot(5), Cape2=rot(14), CapeL=rot(20), CapeR=rot(12),
                Tail1=rot(8, 0, -8), Tail2=rot(-4, 0, -14), Tail3=rot(0, 0, -16), Tassels=rot(12), EarL=rot(0, 0, 8), EarR=rot(0, 0, -8), Chain=rot(-3))


def swing():
    """Замах посохом из-за спины: правое плечо ушло назад, навершие за головой, левая лапа целится вперёд."""
    return pose(rot(-6, 6, -34), (-8, 12, 24), {"L": ((112, 1492, 1184), rot(0, 0, 6), KNEE["L"]), "R": ((-126, 1722, 1184), rot(0, 0, -34), KNEE["R"])},
                {"L": ((196, 1392, 700), Vector((1, 0.2, 0.4)), rot(-74, 0, -22)), "R": ((-286, 1700, 560), Vector((-1, -0.3, 0.2)), rot(-62, -14, -30))},
                Pelvis=rot(4, -4, 16), Neck=rot(4, 0, 8), Head=rot(4, -4, 22), Jaw=rot(12), FingersL=fist(-0.25), Skirt=rot(-8), Cape=rot(4), Cape2=rot(8), CapeL=rot(6), CapeR=rot(16),
                Tail1=rot(4, 0, 10), Tail2=rot(0, 0, 14), Tail3=rot(0, 0, 16), Tassels=rot(-14), EarL=rot(0, 0, -10), EarR=rot(0, 0, 10))


def slam():
    """Удар навершием посоха о землю перед собой: корпус упал вперёд, левая лапа отлетела назад, плащ взлетел."""
    return pose(rot(34, 8, 20), (6, -46, 72), {"L": ((124, 1470, 1184), rot(0, 0, 14), KNEE["L"]), "R": ((-124, 1712, 1176), rot(10, 0, -16), KNEE["R"])},
                {"L": ((300, 1712, 660), Vector((1, 0.2, -0.4)), rot(60, -40, 10)), "R": ((-112, 1330, 912), Vector((-1, 0.2, 0.1)), rot(116, 0, 4))},
                Pelvis=rot(-20, -6, -12), Neck=rot(-10), Head=rot(-18, -4, -8), Jaw=rot(22), FingersL=fist(-0.2), Skirt=rot(-26), Cape=rot(8), Cape2=rot(18), CapeL=rot(26, -6), CapeR=rot(22, 6),
                Tail1=rot(18, 0, 6), Tail2=rot(-14, 0, 12), Tail3=rot(0, 0, 18), Tassels=rot(-20), EarL=rot(0, 0, 16), EarR=rot(0, 0, -16), Chain=rot(-10))


def roar():
    """Рык: грудь вперёд, посох вскинут, лапа растопырена, пасть настежь, плащ развёрнут."""
    return pose(rot(-10, 0, -4), (0, 8, 20), {"L": ((142, 1572, 1184), rot(0, 0, 20), KNEE["L"]), "R": ((-140, 1622, 1184), rot(0, 0, -20), KNEE["R"])},
                {"L": ((352, 1486, 640), Vector((0.5, 0.6, 1)), rot(-150, 10, -30)), "R": ((-318, 1500, 640), Vector((-0.6, 0.6, 1)), rot(-8, -16, 0))},
                Pelvis=rot(8), Neck=rot(-4), Head=rot(-10, 0, -6), Jaw=rot(30), FingersL=fist(-0.35), Skirt=rot(-5), Cape=rot(4), Cape2=rot(10), CapeL=rot(14, -14), CapeR=rot(14, 14),
                Tail1=rot(8), Tail2=rot(0, 0, 18), Tail3=rot(0, 0, 20), Tassels=rot(6, 6), EarL=rot(0, 0, 14), EarR=rot(0, 0, -14), BrowL=rot(0, 6), BrowR=rot(0, -6))


def sleep():
    """Сон: сидит на земле, подбородок на груди, веки закрыты, посох привалился к плечу."""
    return pose(rot(14, 2, 5), (0, 40, 262), {"L": ((134, 1340, 1196), rot(-40, 0, 26), Vector((0.5, -0.4, 1))), "R": ((-140, 1380, 1186), rot(-10, 0, -24), Vector((-0.5, -0.5, 1)))},
                {"L": ((196, 1500, 1120), OUT["L"], rot(-50, 0, -20)), "R": ((-216, 1500, 1010), OUT["R"], rot(-26, -52, 0))},
                eyes=0.0, Pelvis=rot(-22), Neck=rot(10), Head=rot(20, 5, 8), Jaw=rot(3), FingersL=fist(0.2), Skirt=rot(-62), Cape=rot(-8), Cape2=rot(62), CapeL=rot(66), CapeR=rot(62),
                Tail1=rot(62), Tail2=rot(-52, 0, 20), Tail3=rot(0, 0, 30), Tassels=rot(4), EarL=rot(0, 0, 18), EarR=rot(0, 0, -18), BrowL=rot(0, -5), BrowR=rot(0, 5), Chain=rot(-4))


POSES = {"built": built, "stand": stand, "step": step, "swing": swing, "slam": slam, "roar": roar, "sleep": sleep, "bend": bend, "bend2": lambda: bend(-1)}


# ── кадры ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
VIEWS = {"34": (-34, 0.1), "side": (-86, 0.04), "front": (0, 0.05), "back": (180, 0.06), "right": (40, 0.08), "back34": (145, 0.12)}


def shoot(prev, turn, king, j, view, path):
    side = int(os.environ.get("PIX", 1100))
    if "@" in view:
        part, ang, wide, *more = view.split("@")
        ang, up, mid = float(ang), float(more[0]) if more else 0.05, j[part].translation.copy()
        wide = tall = float(wide) * KP
    else:
        ang, up = VIEWS[view]
        co = [v.co for v in king.obj.data.vertices]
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
    king = King(col)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    if os.environ.get("FAST"):
        prev.scene.render.engine = "BLENDER_WORKBENCH"
        look = prev.scene.display.shading
        look.light, look.color_type, look.show_cavity, look.show_shadows = "STUDIO", "MATERIAL", True, True
        for mat, code in zip(king.art.materials, king.art.colors.values()):
            mat.diffuse_color = [int(code[0][i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]
    turn = KIT.turntable(prev)
    calm = {}
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        king.put(j)
        print("KING_POSE", what, "над землёй", {p: round(king.low(p)) for p in ("FootL", "FootR", "HandL", "FingersL", "Scepter", "Pelvis", "Cape2", "CapeL", "CapeR", "Tail1", "Tail2", "Tail3")})
        if view == "touch":
            calm = calm or king.touch(lay({}))
            print("KING_TOUCH", what, sorted(((n - calm.get(k, 0), *k) for k, n in king.touch(j).items() if n > calm.get(k, 0) + 6), reverse=True))
            continue
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, king, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
