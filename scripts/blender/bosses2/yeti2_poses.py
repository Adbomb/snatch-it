"""Йети (босс 5, D142): шесть поз владельца, пробы сгибов и крупные планы. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг груди; руки и ноги ведутся к точке (reach — два звена). Точки и длины — в
точках листа, как у всех частей: (отступ, столбец сбоку, строка), земля — строка 1055. Модель — готовая расписанная сцена
(YETI_SAVE у yeti2_flex.py), поэтому группы кадров снимаются рядом и без пересборки.
Счёт поз (lay, reach, world, freeze) — короткая копия из dragon2_poses.py: файлы боссов друг от друга не зависят.

Запуск: tools/blend.sh yeti2_poses.py <сцена.blend> <папка> "<кадры через ;>"
Кадр: <поза>[:<вид>]; вид — front, 34, side, back, right, low, player или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно; touch — вместо
кадра счёт: какие части входят друг в друга в этой позе, чего нет в покое. FAST=1 — черновые кадры без красок; WIN=ширина,высота — одно окно всем позам.
Зависит от: yeti2_flex.py, d107_boss_kit.py.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yeti2_flex as F  # noqa: E402
from yeti2 import TUCK  # noqa: E402
from yeti2_forms import CY, KIT, KP, RIG, S, V  # noqa: E402

PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
SIDES = (("L", 1), ("R", -1))


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок (верхом к левому боку), z — вокруг вертикали (лицом к левому боку)."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def lay(turns, move=(0, 0, 0)):
    """Места всех частей: turns — {часть: поворот от родителя}, move — сдвиг груди (стады)."""
    j = {}
    for n, (parent, _) in RIG.items():
        r = turns.get(n, Matrix.Identity(4))
        j[n] = j[parent] @ Matrix.Translation(PIVOT[n] - PIVOT[parent]) @ r if parent else Matrix.Translation(PIVOT[n] + Vector(move)) @ r
    return j


def frame(d, side):
    """Оси звена: вдоль, в сторону сустава, поперёк — так звено не прокручивается вокруг себя."""
    d = d.normalized()
    side = (side - d * side.dot(d)).normalized()
    return Matrix((d, side, d.cross(side))).transposed()


def bend_of(a, b):
    """Куда в покое смотрит сустав, если глядеть вдоль звена a: в сторону, обратную второму звену."""
    a = a.normalized()
    return -(b - a * b.dot(a))


def reach(turns, move, up, low, end, goal, pole):
    """Два звена up, low к точке goal: end — конец второго звена в покое, pole — куда смотрит сустав. Пишет повороты в turns."""
    j = lay(turns, move)
    base = j[RIG[up][0]].to_3x3()
    root = j[RIG[up][0]] @ (PIVOT[up] - PIVOT[RIG[up][0]])
    a, b = PIVOT[low] - PIVOT[up], end - PIVOT[low]
    way = base.inverted() @ (goal - root)
    pole = base.inverted() @ Vector(pole)
    d = min(max(way.length, abs(a.length - b.length) + 1e-3), (a.length + b.length) * 0.999)
    if abs(d - way.length) > 0.05:
        print("YETI_REACH", up, "не достаёт:", round((way.length - d) / KP))
    way.normalize()
    side = (pole - way * pole.dot(way)).normalized()
    k = (a.length_squared - b.length_squared + d * d) / (2 * d)
    knee = way * k + side * math.sqrt(max(a.length_squared - k * k, 0))
    ru = frame(knee, side - knee.normalized() * side.dot(knee.normalized())) @ frame(a, bend_of(a, b)).inverted()
    rl = frame(way * d - knee, side) @ frame(b, bend_of(b, -a)).inverted()
    turns[up], turns[low] = ru.to_4x4(), (ru.inverted() @ rl).to_4x4()


def world(turns, move, name, r):
    """Поворот части name в мире, а не от родителя: ступня на земле, кисть по направлению."""
    j = lay({k: q for k, q in turns.items() if k != name}, move)
    turns[name] = j[RIG[name][0]].to_3x3().inverted().to_4x4() @ r


class Yeti:
    """Расписанная модель из сохранённой сцены: у каждой грани — своя подвижная часть (атрибут yeti_part)."""

    def __init__(self):
        self.obj = next(o for o in bpy.data.objects if o.type == "MESH" and "yeti_parts" in o)
        me, names = self.obj.data, json.loads(self.obj["yeti_parts"])
        self.groups = [names[d.value] for d in me.attributes["yeti_part"].data]
        self.rest = [v.co.copy() for v in me.vertices]
        self.of = {}
        for f, part in zip(me.polygons, self.groups):
            for i in f.vertices:
                self.of.setdefault(part, set()).add(i)
        freeze(me, me.materials)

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
        for f, part in zip(me.polygons, self.groups):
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

    def low(self, part):
        """Самая низкая точка части в точках листа под землёй (+ — ниже земли)."""
        me = self.obj.data
        return round(-min(me.vertices[i].co.z for i in self.of[part]) / KP)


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
OUT = {"L": Vector((1, 0.6, 0.1)), "R": Vector((-1, 0.6, 0.1))}  # локти — наружу и назад
KNEE = {"L": Vector((0.35, -1, 0.1)), "R": Vector((-0.35, -1, 0.1))}


def pose(torso=None, move=(0, 0, 0), feet=None, arms=None, lids=0.0, curl=0.0, **parts):
    """Собрать позу. torso, move — поворот и сдвиг груди (точки листа: вбок, назад, вниз); feet — {сторона: (щиколотка, поворот стопы в мире)};
    arms — {сторона: (запястье, куда локоть, поворот кисти в мире)}, кисть None — как продолжение руки; lids — насколько закрыты глаза; curl — насколько сжаты пальцы."""
    turns = {"Torso": torso or rot(), **parts}
    for t, s in SIDES:
        turns.setdefault("Fingers" + t, rot(0, 38 * curl * s))
        turns.setdefault("Thumb" + t, rot(0, -24 * curl * s))
        if lids:
            turns["Lid" + t] = Matrix.Translation((V(0, CY, 0) - V(TUCK[0] * s, CY + TUCK[1], TUCK[2])) * lids)
            turns["Brow" + t] = parts.get("Brow" + t, rot(10 * lids, -6 * lids * s))
    move = Vector((move[0], move[1], -move[2])) * KP
    for t, (ankle, foot) in (feet or {}).items():
        reach(turns, move, "LegUpper" + t, "LegLower" + t, PIVOT["Foot" + t], V(*ankle), KNEE[t])
        world(turns, move, "Foot" + t, foot)
    for t, (wrist, elbow, hand) in (arms or {}).items():
        reach(turns, move, "ArmUpper" + t, "ArmLower" + t, PIVOT["Hand" + t], V(*wrist), elbow or OUT[t])
        if hand:
            world(turns, move, "Hand" + t, hand)
    return turns, move


def built():
    return {}, (0, 0, 0)


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(10 * k, 4 * k, 10 * k), "Pelvis": rot(-16 * k, -6 * k, -14 * k), "Neck": rot(10 * k), "Head": rot(10 * k, 0, 18 * k), "Jaw": rot(-22 if k > 0 else 8), "Beard": rot(-10 * k),
           "SkirtF": rot(-34 if k > 0 else 8), "TailA": rot(18 * k, 0, 12 * k), "TailB": rot(18 * k, 0, 12 * k)}
    for t, s in SIDES:
        out["ArmUpper" + t] = rot(-60 if k > 0 else 35, -40 * s if k > 0 else 0)
        out["ArmLower" + t] = rot(-60 if k > 0 else 10)
        out["Hand" + t] = rot(35 * k)
        out["Fingers" + t], out["Thumb" + t] = rot(0, 35 * k * s), rot(0, -20 * k * s)
        out["LegUpper" + t] = rot((-70 if s > 0 else 20) if k > 0 else -40, -8 * s)
        out["LegLower" + t] = rot((85 if s > 0 else 15) if k > 0 else 60)
        out["Foot" + t] = rot(-25 * k)
    return out, (0, 0, 0)


def limb():
    """Сгибы одной левой стороны, чтобы суставы не закрывало тело: рука отведена в сторону, локоть и колено согнуты до упора."""
    return {"ArmUpperL": rot(-20, -62), "ArmLowerL": rot(-78), "HandL": rot(30), "LegUpperL": rot(-58, -22, 14), "LegLowerL": rot(80), "FootL": rot(-14)}, (0, 0, 0)


def hand(up, out=0.0, turn=0.0):
    """Кисть в мире: up — насколько поднята вперёд (0 — пальцы вниз, 90 — вперёд, 150 — вверх), out — наклон пальцев к левому боку, turn — вокруг вертикали."""
    return rot(-up, out, turn)


def stand():
    """Стойка: тяжело осел, навис над игроком, кулаки-лапы разведены, голова ниже плеч и повёрнута к зрителю."""
    return pose(rot(4, 0, 5), (2, -6, 14), {"L": ((122, 1616, 1008), rot(0, 0, 14)), "R": ((-118, 1690, 1008), rot(0, 0, -16))},
                {"L": ((246, 1448, 846), None, hand(14, 0, -8)), "R": ((-240, 1490, 862), None, hand(6, 0, 10))},
                Pelvis=rot(-5, 0, -4), Neck=rot(4, 0, -4), Head=rot(4, 0, -8), Jaw=rot(-6), SkirtF=rot(-3), TailA=rot(4, 0, 6), TailB=rot(4, 0, 8))


def step():
    """Шаг: правая нога далеко впереди, левая толкается носком, корпус навалился вперёд, руки вразмах, хвост поднят и отстаёт."""
    return pose(rot(9, 4, 11), (-6, -30, 30), {"R": ((-116, 1478, 1008), rot(0, 0, -6)), "L": ((118, 1768, 966), rot(36, 0, 8))},
                {"R": ((-262, 1600, 850), None, hand(-14, -6, 0)), "L": ((268, 1322, 760), None, hand(52, 0, -6))},
                Pelvis=rot(-6, -4, -10), Neck=rot(-4, 0, -4), Head=rot(-2, 0, -4), Jaw=rot(-8), SkirtF=rot(-20), TailA=rot(20, 0, 8), TailB=rot(10, 0, 10))


def swing():
    """Замах двумя руками: лапы сошлись в один кулак над рогами и заведены за голову, грудь выгнута, пасть открыта."""
    return pose(rot(-26), (0, 34, 34), {"L": ((134, 1560, 1008), rot(0, 0, 18)), "R": ((-132, 1716, 1008), rot(0, 0, -24))},
                {"L": ((38, 1650, 420), Vector((1, -0.5, -0.1)), hand(200, 14, 0)), "R": ((-38, 1650, 420), Vector((-1, -0.5, -0.1)), hand(200, -14, 0))},
                curl=1.7, Pelvis=rot(15), Neck=rot(8), Head=rot(16), Jaw=rot(8), SkirtF=rot(-10), TailA=rot(14), TailB=rot(8), BrowL=rot(0, 5), BrowR=rot(0, -5))


def clap():
    """Ледяной хлопок, как у старого Йети: руки вытянуты перед собой, ладони сошлись плашмя у груди, корпус наклонён вперёд, морда над руками."""
    return pose(rot(9), (0, -20, 30), {"L": ((126, 1560, 1008), rot(0, 0, 10)), "R": ((-122, 1716, 1008), rot(0, 0, -14))},
                {"L": ((42, 1322, 884), Vector((1, 0.1, 0.2)), rot(-94, 0, -27)), "R": ((-42, 1322, 884), Vector((-1, 0.1, 0.2)), rot(-94, 0, 27))},
                curl=-1.0, ThumbL=rot(0, -60), ThumbR=rot(0, 60), Pelvis=rot(-5), Neck=rot(-10), Head=rot(-14), Jaw=rot(2), SkirtF=rot(-14), TailA=rot(-12), TailB=rot(-6), BrowL=rot(0, 5), BrowR=rot(0, -5))


def roar():
    """Рык: грудь вперёд и вверх, лапы раскинуты и подняты когтями к зрителю, голова задрана, пасть до упора."""
    return pose(rot(-14), (0, 6, 12), {"L": ((134, 1610, 1008), rot(0, 0, 20)), "R": ((-134, 1670, 1008), rot(0, 0, -22))},
                {"L": ((322, 1404, 590), Vector((1, 0.5, -0.35)), hand(158, 16, 0)), "R": ((-322, 1396, 606), Vector((-1, 0.5, -0.35)), hand(158, -16, 0))},
                curl=-0.5, Pelvis=rot(11), Neck=rot(-2), Head=rot(-10, 0, -4), Jaw=rot(24), SkirtF=rot(-6), TailA=rot(16, 0, 6), TailB=rot(8, 0, 6), BrowL=rot(0, 7), BrowR=rot(0, -7))


def sleep():
    """Сон: осел на зад, лёг грудью на лапы, руки сложены на земле ладонями вниз, голова на них набок, пасть и глаза закрыты."""
    return pose(rot(30, 0, 4), (0, 20, 190), {"L": ((168, 1500, 1008), rot(-4, 0, 34)), "R": ((-168, 1510, 1008), rot(-4, 0, -38))},
                {"L": ((150, 1290, 1022), Vector((1, 0.5, 0.2)), rot(-88, -84, -4)), "R": ((-160, 1300, 1022), Vector((-1, 0.5, 0.2)), rot(-88, 84, 2))},
                1.0, -0.3, ThumbL=rot(0, -55), ThumbR=rot(0, 55), Pelvis=rot(-44), Neck=rot(-10, 0, 6), Head=rot(-14, 14, 16), Jaw=rot(-41), Beard=rot(-14), SkirtF=rot(-42), TailA=rot(30, 0, 14), TailB=rot(16, 0, 16))


POSES = {"built": built, "stand": stand, "step": step, "swing": swing, "clap": clap, "roar": roar, "sleep": sleep, "bend": bend, "limb": limb, "bend2": lambda: bend(-1)}


# ── кадры ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
VIEWS = {"34": (-34, 0.1), "side": (-86, 0.04), "front": (0, 0.05), "back": (180, 0.06), "right": (40, 0.08), "back34": (145, 0.16)}
PLAYER = {"player": (0, 16.0, 2.0, 54), "player34": (-30, 16.0, 2.0, 54), "low": (-24, 9.0, 0.7, 78), "eyes": (0, 16.0, 2.0, 15)}  # глазами игрока: угол, даль и высота камеры (стады модели: в игре ×2,4 — 38 и 4,8), поле зрения


def shoot(prev, turn, model, j, view, path):
    side = int(os.environ.get("PIX", 1100))
    if view in PLAYER:
        ang, far, z, fov = PLAYER[view]
        turn.rotation_euler = (0, 0, -math.radians(ang))
        look = Matrix.Rotation(math.radians(ang), 4, "Z") @ (j["Head"] @ (V(0, 1350, 620) - PIVOT["Head"]) if fov < 20 else Vector((0, 0, 5.6)))
        prev.shot(path, Vector((0, -far, z)), look, 18 / math.tan(math.radians(fov / 2)), (side, round(side * 0.75)))
        return
    if "@" in view:
        part, ang, wide, *more = view.split("@")
        ang, up, mid = float(ang), float(more[0]) if more else 0.05, j[part].translation.copy()
        wide = tall = float(wide) * KP
    else:
        ang, up = VIEWS[view]
        co = [v.co for v in model.obj.data.vertices]
        flat = Matrix.Rotation(math.radians(ang), 3, "Z")
        xs, zs = [(flat @ c).x for c in co], [c.z for c in co]
        mid = flat.inverted() @ Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
        wide, tall = (max(xs) - min(xs)) * 1.14, (max(zs) - min(zs)) * 1.14
        if "WIN" in os.environ:  # все позы в одном масштабе: окно в стадах модели, земля на одной строке
            wide, tall = (float(q) for q in os.environ["WIN"].split(","))
            mid.z = tall * 0.42
    turn.rotation_euler = (0, 0, -math.radians(ang))
    c, far, big = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid, 60.0, max(wide, tall)
    prev.shot(path, c + Vector((0, -far, far * up)), c, 36 * far / big, (round(side * wide / big), round(side * tall / big)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    scene, out, names = argv[0], os.path.abspath(argv[1]), argv[2].split(";")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=scene)
    prev = S.Preview.__new__(S.Preview)
    prev.scene = bpy.context.scene
    prev.cam = prev.scene.camera
    prev.cam_data = prev.cam.data
    prev.lights = [(o, o.location.copy()) for o in prev.scene.objects if o.type == "LIGHT"]
    F.light(prev)
    model = Yeti()
    if os.environ.get("FAST"):
        prev.scene.render.engine = "BLENDER_WORKBENCH"
        look = prev.scene.display.shading
        look.light, look.color_type, look.show_cavity, look.show_shadows = "STUDIO", "MATERIAL", True, True
        for mat, r in zip(model.obj.data.materials, F.P.KIND.values()):
            mat.diffuse_color = [int(F.P.RAMP[r][3][i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]
    turn = KIT.turntable(prev)
    calm = {}
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        model.put(j)
        print("YETI_POSE", what, "ниже земли (точки листа):", {p: model.low(p) for p in ("FootL", "FootR", "HandL", "HandR", "FingersL", "FingersR", "TailB", "Pelvis", "SkirtF", "LegUpperL", "LegLowerL")})
        if view == "touch":
            calm = calm or model.touch(lay({}))
            print("YETI_TOUCH", what, sorted(((n - calm.get(k, 0), *k) for k, n in model.touch(j).items() if n > calm.get(k, 0) + 6), reverse=True))
            continue
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, model, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
