"""Барахольщик (босс 2, D142): шесть поз владельца и крупные планы сгибов. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг груди; руки и ноги можно вести к точке (bend — два звена). Точки и длины —
в точках листа, как у всех частей: (отступ, столбец сбоку, строка).

Запуск: blender --background --factory-startup --python brute2_poses.py -- <папка> <кадры через «;»>
Кадр: <поза>[:<вид>]; поза — имя из POSES; вид — front, 34, side, back, right или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно;
touch — вместо кадра счёт: какие части входят друг в друга в этой позе, чего нет в покое. FAST=1 — черновые кадры без красок, за секунды.
Зависит от: brute2_flex.py, d107_boss_kit.py.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brute2_flex as F  # noqa: E402
from brute2 import LID_OPEN  # noqa: E402
from brute2_armr import FIST_TURN, HAND  # noqa: E402
from brute2_flex import EMIT, GLOW, KIT, RIG, S, SIDES, V, cycles  # noqa: E402
from brute2_paint import KP  # noqa: E402

PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок (верхом к левому боку), z — вокруг вертикали (лицом к левому боку)."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def spot(x, c, r):
    """Точка листа → место в стадах."""
    return V(x, c, r)


def lid(k):
    """Заслонки очков, обе разом: k — на сколько открыта (1 — как построена, 0 — закрыта)."""
    return Matrix.Rotation(math.radians(LID_OPEN * (1 - k)), 4, "X")


def fist(k=1.0):
    """Пальцы механической руки: 1 — кулак, 0 — как построены, меньше нуля — растопырены."""
    f = HAND.f
    return Matrix.Rotation(math.radians(FIST_TURN * k), 4, Vector((f[0], f[1], -f[2])).normalized())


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
    """Проба лица: челюсть открыта, заслонки прикрыты наполовину, брови врозь."""
    return {"Jaw": rot(30), "Lids": lid(0.45), "BrowL": rot(0, 10), "BrowR": rot(0, 10)}, (0, 0, 0)


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(12 * k, 5 * k, 10 * k), "Pelvis": rot(-20 * k, -8 * k, -14 * k), "Neck": rot(8 * k), "Head": rot(8 * k, 0, 20 * k), "Jaw": rot(26 if k > 0 else 0),
           "Sack": rot(-7 * k, 4 * k), "Pans": rot(18 * k, 12 * k), "Ladle": rot(18 * k, 12 * k), "ScarfTail": rot(-14 * k), "SkirtF": rot(-32 if k > 0 else 6), "SkirtB": rot(28 if k > 0 else -6),
           "LampL": rot(20 * k, 16 * k), "LampR": rot(20 * k, 16 * k), "GearSack": rot(0, 11), "Hook": rot(12 * k), "Chain": rot(20 * k), "Fingers": fist(1 if k > 0 else -0.2)}
    for t, s in SIDES:
        out["ArmUpper" + t] = rot(-50 if k > 0 else 35, -30 * s if k > 0 else -10 * s)
        out["Pad" + t] = rot(-18 if k > 0 else 10, -12 * s if k > 0 else 0)
        out["ArmLower" + t] = rot(-65 if k > 0 else 0)
        out["Hand" + t] = rot(35 * k, 0, 0)
        out["LegUpper" + t] = rot((-75 if s > 0 else 20) if k > 0 else -40, -8 * s)
        out["LegLower" + t] = rot((95 if s > 0 else 15) if k > 0 else 60)
        out["Foot" + t] = rot(-25 * k)
    return out, (0, 0, 0)


def pose(torso=None, move=(0, 0, 0), feet=None, arms=None, parts_pads=None, **parts):
    """Собрать позу. torso — поворот груди, move — её сдвиг (точки листа: вбок, назад, вниз); feet — {сторона: (щиколотка, поворот стопы в
    мире, куда колено)}; arms — {сторона: (запястье, куда локоть, поворот кисти в мире)}, наплечник идёт за плечом; parts — повороты частей от
    родителя, а
    Lids — насколько открыты заслонки. Ковш без своего поворота качается как сковорода. Висящее (HANGS) висит отвесно, его повороты — отклонение от отвеса."""
    turns = {"Torso": torso or rot()}
    lids = parts.pop("Lids", 1)
    parts.setdefault("Ladle", parts.get("Pans", rot()))
    swings = {n: parts.pop(n, rot()) for n in HANGS}
    turns.update(Lids=lid(lids), **parts)
    pads = parts_pads or {}
    move = Vector((move[0], move[1], -move[2])) * KP
    for t, (ankle, foot, knee) in (feet or {}).items():
        reach(turns, move, "LegUpper" + t, "LegLower" + t, PIVOT["Foot" + t], spot(*ankle), knee)
        world(turns, move, "Foot" + t, foot)
    for t, (wrist, elbow, hand) in (arms or {}).items():
        reach(turns, move, "ArmUpper" + t, "ArmLower" + t, PIVOT["Hand" + t], spot(*wrist), elbow)
        if callable(hand):
            hand = hand(lay(turns, move)["ArmLower" + t].to_3x3())
        if hand:
            world(turns, move, "Hand" + t, hand)
        lift = Matrix.Identity(3).to_quaternion().slerp(turns["ArmUpper" + t].to_3x3().to_quaternion(), pads.get(t, PAD))
        turns["Pad" + t] = lift.to_matrix().to_4x4() @ turns.get("Pad" + t, rot())
    ahead = turns["Torso"].to_3x3() @ Vector((0, -1, 0))
    face = Matrix.Rotation(math.atan2(ahead.x, -ahead.y), 4, "Z")
    for n, r in swings.items():
        world(turns, move, n, face @ r)
    held = lay(turns, move)["Hook"].to_3x3()  # петля цепи: вокруг рукояти, пока её низ не смотрит вниз; рукоять отвесно — как в покое
    axis, down, sag = ROD.normalized(), held.inverted() @ Vector((0, 0, -1)), Vector((0, 0, -1))
    sag, down = sag - axis * sag.dot(axis), down - axis * down.dot(axis)
    k = min(max((down.length - 0.2) / 0.3, 0), 1)
    turns["Loop"] = Matrix.Rotation(math.atan2(axis.dot(sag.cross(down)), sag.dot(down)) * k, 4, axis)
    return turns, move


PAD = 0.45  # какую долю поворота плеча повторяет наплечник


def grip(aim, lean=0):
    """Кисть с крюком на продолжении предплечья: повёрнута вокруг него так, чтобы крюк смотрел на aim (мир); lean — ещё столько градусов
    запястье доводит крюк к aim."""

    def hand(low):
        f = (low @ (PIVOT["HandL"] - PIVOT["ArmLowerL"])).normalized()
        h, to = low @ ROD, Vector(aim)
        h, to = (h - f * h.dot(f)).normalized(), (to - f * to.dot(f)).normalized()
        spin = Matrix.Rotation(math.atan2(f.dot(h.cross(to)), h.dot(to)), 3, f)
        bend = Matrix.Rotation(math.radians(lean if Vector(aim).dot(f) > 0 else -lean), 3, to.cross(f))
        return (bend @ spin @ low).to_4x4()

    return hand


ROD = Vector((0.13, -1, -0.47))  # куда в покое смотрит рукоять крюка от кулака
HANGS = ("LampL", "LampR", "Pans", "Ladle", "Chain")
OUT = {"L": Vector((1, 0.5, 0)), "R": Vector((-1, 0.5, 0))}  # локти — наружу и назад
KNEE = {"L": Vector((0.25, -1, 0)), "R": Vector((-0.25, -1, 0))}


def stand():
    """Стойка: тяжело осел, крюк наготове, железная рука чуть впереди, голова повёрнута к зрителю."""
    return pose(rot(5, 0, 6), (4, 0, 12), {"L": ((112, 1590, 1142), rot(0, 0, 10), KNEE["L"]), "R": ((-108, 1636, 1142), rot(0, 0, -12), KNEE["R"])},
                {"L": ((250, 1540, 906), OUT["L"], rot(-14, 0, -46)), "R": ((-256, 1540, 918), OUT["R"], rot(-8, 0, -6))},
                Pelvis=rot(-4, 0, -4), Neck=rot(2), Head=rot(-2, 0, -14), Fingers=fist(0.14), BrowL=rot(0, 5), SkirtF=rot(-3))


def step():
    """Шаг: левая нога далеко впереди и уже держит вес, правая толкается носком, корпус навалился вперёд, руки вразмах, груз сзади отстаёт."""
    return pose(rot(13, -5, -12), (14, -30, 34), {"L": ((108, 1452, 1140), rot(-3, 0, 4), KNEE["L"]), "R": ((-112, 1748, 1106), rot(27, 0, -8), KNEE["R"])},
                {"L": ((270, 1640, 868), OUT["L"], rot(-20, 0, -34)), "R": ((-256, 1420, 850), OUT["R"], rot(-34, 0, 8))},
                Pelvis=rot(-6, 5, 10), Neck=rot(-3), Head=rot(-6, 4, -4), Sack=rot(-4, 3), Fingers=fist(0.2), Chain=rot(8), Pans=rot(10), LampL=rot(10), LampR=rot(10),
                SkirtF=rot(-16), SkirtB=rot(14), ScarfTail=rot(-6))


def swing():
    """Замах крюком из-за спины: корпус скручен влево и откинут, локоть согнут, кулак за плечом у затылка, крюк занесён; железная рука вынесена
    вперёд для равновесия."""
    return pose(rot(-10, -8, 42), (14, 24, 34), {"L": ((132, 1716, 1142), rot(0, 0, 36), KNEE["L"]), "R": ((-116, 1480, 1142), rot(0, 0, -4), KNEE["R"])},
                {"L": ((262, 1790, 560), Vector((1, -0.6, 0.1)), grip((0.3, 0.6, 0.75), 20)), "R": ((-236, 1330, 790), Vector((-1, 0.2, -0.3)), rot(-62, 0, 14))},
                {"L": 0.75}, Pelvis=rot(6, 5, -24), Neck=rot(6, 0, -12), Head=rot(6, 4, -28), Jaw=rot(14), Sack=rot(3, 3), Fingers=fist(-0.1), Chain=rot(20), BrowL=rot(0, 7),
                BrowR=rot(0, -7), SkirtF=rot(-8, 0, -6), Pans=rot(-12), LampL=rot(-8, 8), LampR=rot(-8, 8))


def slam():
    """Удар механической рукой о землю: корпус упал вперёд за кулаком, кулак лёг костяшками далеко перед стопой, левая рука с крюком отлетела назад."""
    return pose(rot(41, -14, 32), (-16, -50, 92), {"L": ((122, 1710, 1142), rot(0, 0, 16), KNEE["L"]), "R": ((-128, 1510, 1142), rot(0, 0, -14), KNEE["R"])},
                {"L": ((330, 1790, 720), Vector((1, 0.2, -0.2)), grip((0.4, 0.5, 1), 15)), "R": ((-196, 1262, 1108), Vector((-1, 0.3, 0)), rot(6, 0, 0))},
                Pelvis=rot(-22, 7, -20), Neck=rot(-10), Head=rot(-18, 8, -18), Jaw=rot(20), Sack=rot(-14), Fingers=fist(), Chain=rot(-24), BrowL=rot(0, 8), BrowR=rot(0, -8),
                SkirtF=rot(-30), SkirtB=rot(12), Pans=rot(-14), LampL=rot(-16), LampR=rot(-16), ScarfTail=rot(-30))


def roar():
    """Рык: присел и подался вперёд, голова задрана, крюк вскинут над плечом, железная лапа растопырена внизу, челюсть до упора, за ней — топка."""
    return pose(rot(6, 0, -8), (0, -6, 46), {"L": ((150, 1580, 1142), rot(0, 0, 24), KNEE["L"]), "R": ((-148, 1560, 1142), rot(0, 0, -26), KNEE["R"])},
                {"L": ((322, 1590, 590), Vector((1, -0.5, -0.6)), grip((0.25, -0.1, 1), 0)), "R": ((-366, 1420, 830), Vector((-0.6, 0.6, 0.6)), rot(-130, 0, 30))},
                {"L": 0.6}, Pelvis=rot(-4), Neck=rot(-10), Head=rot(-20, 0, -4), Jaw=rot(34), Sack=rot(-5), Fingers=fist(-0.25), Chain=rot(14), BrowL=rot(0, 9), BrowR=rot(0, -9),
                SkirtF=rot(-10), Pans=rot(8), LampL=rot(0, -10), LampR=rot(0, 10), ScarfTail=rot(6))


def sleep():
    """Сон: сидит на земле, привалился спиной к рюкзаку, рюкзак стоит на земле, голова свесилась на грудь и набок, крюк лежит на коленях."""
    return pose(rot(-40, 3, 5), (0, 66, 177), {"L": ((128, 1360, 1102), rot(-44, 0, 24), Vector((0.5, -0.4, 1))), "R": ((-136, 1388, 1126), rot(-16, 0, -22), Vector((-0.4, -0.5, 1)))},
                {"L": ((196, 1500, 1050), OUT["L"], rot(-36, 0, -58)), "R": ((-272, 1560, 1112), OUT["R"], rot(-66, 0, -14))},
                Pelvis=rot(24), Neck=rot(20), Head=rot(38, 14, 10), Jaw=rot(8), Sack=rot(-20), Fingers=fist(0.1), Lids=0, BrowL=rot(0, -5), BrowR=rot(0, 5),
                SkirtF=rot(-30), SkirtB=rot(20), ScarfTail=rot(16))


POSES = {"built": built, "stand": stand, "step": step, "swing": swing, "slam": slam, "roar": roar, "sleep": sleep, "gape": gape, "bend": bend, "bend2": lambda: bend(-1)}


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
        wide, tall = (max(xs) - min(xs)) * 1.26, (max(zs) - min(zs)) * 1.2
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
    if os.environ.get("FAST"):
        prev.scene.render.engine = "BLENDER_WORKBENCH"
        look = prev.scene.display.shading
        look.light, look.color_type, look.show_cavity, look.show_shadows = "STUDIO", "MATERIAL", True, True
        for mat, code in zip(brute.art.materials, brute.art.colors.values()):
            mat.diffuse_color = [int(code[0][i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]
    turn = KIT.turntable(prev)
    calm = {}
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        brute.put(j)
        print("BRUTE_POSE", what, "низ", {p: round(brute.low(p), 2) for p in ("FootL", "FootR", "Fingers", "Hook", "Pelvis", "Sack")})
        if view == "touch":
            calm = calm or brute.touch(lay({}))
            print("BRUTE_TOUCH", what, sorted(((n - calm.get(k, 0), *k) for k, n in brute.touch(j).items() if n > calm.get(k, 0) + 6), reverse=True))
            continue
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, brute, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
