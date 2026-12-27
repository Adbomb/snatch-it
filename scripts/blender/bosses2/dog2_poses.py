"""Босс 1 «Сторожевой пёс», новый вид (D142) · проба поз: шесть поз и пары «старый — новый» из клипа боя (D139).

Пёс бегает и стоит на кулаках, как горилла, на две ноги встаёт для рёва и ударов. Стойка на кулаках — новая поза покоя
скелета. Корпус, голова, пасть, уши, хвост и веки берут повороты клипа (assets/models/Boss1_DogFight/clip.json) как есть:
имена 16 частей те же. Руки и ноги пересчитаны (Clip.fit): кулаки и ступни идут за старыми лапами. В игру ничего не пишет.

Запуск: blender --background --factory-startup --python dog2_poses.py -- <папка> <кадры через запятую> [old.blend]
Кадры: fists, roar, slam, sleep[:34|side|front][:big] — новый пёс; pair:<секунда>[:near][:back][:asis] — старый и новый с
камеры клипа (near — своя камера сбоку, back — камера клипа в 1,45 раза дальше, asis — без пересчёта рук и ног).
dump — принятые позы для клипов игры (assets/models/Boss1Dog2.poses.json).
Числа: check — суставы и броня в теле; ride — весь бой, кулаки и ступни у земли; smooth:<от>-<до> — рывки рук и ног.
old.blend нужен только для pair — старый пёс, 16 частей с началом в точке вращения: scripts/blender/boss1_dog.py до места
«Studio: меш каждой части», части вернуть в RIG·SCALE, pack_all и save_as_mainfile.
Зависит от: dog2.py, art_style.py, clip.json.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as D  # noqa: E402
from dog2 import KIT, RIG, S, SIDES, V, cycles, lid_open  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
FIST = {t: V(s * 236, 1466, 984) for t, s in SIDES}  # костяшки: конец второй фаланги
K = KIT.CFG["K"]
OLD_SCALE = 2.0325  # старый пёс в бою: доля от размера скелета (dogScale)
NEW_SCALE = OLD_SCALE * 1.15  # новый ниже на кулаках: крупнее в 1,15 раза — тот же рост в кадре
SOLE = {t: V(s * 95, 1700, 1060) for t, s in SIDES}


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок, z — вокруг вертикали."""
    return (Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X"))


def at(p, r):
    return Matrix.Translation(p) @ r.to_3x3().to_4x4()


def align(a, b):
    return a.rotation_difference(b).to_matrix().to_4x4()


def bend(j, hinge, up, low, target, pole, end):
    """Два звена к точке target: up, low — звенья, end — конец второго звена (в покое модели), pole — куда смотрит локоть."""
    root = j[RIG[up][0]] @ (PIVOT[up] - PIVOT[RIG[up][0]])
    r0 = j[RIG[up][0]].to_3x3().to_4x4() @ hinge
    a, b = r0 @ (PIVOT[low] - PIVOT[up]), r0 @ (end - PIVOT[low])
    way = target - root
    d = min(max(way.length, abs(a.length - b.length) + 1e-3), (a.length + b.length) * 0.999)
    way.normalize()
    side = (pole - way * pole.dot(way)).normalized()
    k = (a.length_squared - b.length_squared + d * d) / (2 * d)
    h = math.sqrt(max(a.length_squared - k * k, 0))
    elbow = root + way * k + side * h
    ru = align(a, elbow - root) @ r0
    rl = align(ru.to_3x3() @ (end - PIVOT[low]), root + way * d - elbow) @ ru
    j[up], j[low] = at(root, ru), at(elbow, rl)


def chain(j, name, r):
    """Часть от родителя: r — поворот относительно родителя."""
    parent = RIG[name][0]
    j[name] = at(j[parent] @ (PIVOT[name] - PIVOT[parent]), j[parent].to_3x3().to_4x4() @ r)


def hang(j, name, s, lay=0.0):
    """Цепь висит отвесно, но не дальше груди: назад, в живот, её не пускает корпус. lay — градусы от отвеса вперёд и
    наружу (во сне цепь лежит на крыше)."""
    body = j["Torso"].to_3x3()
    down = body.inverted() @ (Matrix.Rotation(math.radians(s * 55), 3, "Z") @ Matrix.Rotation(math.radians(-lay), 3, "X") @ Vector((0, 0, -1)))
    down.y = min(down.y, 0.0)
    chain(j, name, align(Vector((0, 0, -1)), down.normalized()))


def pose(torso, move=(0, 0, 0), head=rot(), jaw=0.0, tail=rot(), ears=(0, 0), lids=1.0, legs=None, arms=None):
    """Собрать позу. torso — поворот корпуса; move — сдвиг (студы); legs — (бедро, голень) — повороты в мире на сторону;
    arms — на сторону: (цель кулака, куда локоть) или пара поворотов (плечо, локоть). Возвращает {часть: место точки}."""
    j = {"Torso": at(PIVOT["Torso"] + Vector(move), torso)}
    chain(j, "Head", head)
    chain(j, "Jaw", rot(jaw))
    chain(j, "Tail", tail)
    for t, s in SIDES:
        chain(j, "Ear" + t, rot(ears[0], ears[1] * s))
        up, low = legs[t] if isinstance(legs, dict) else legs
        world = Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else Matrix.Identity(4)
        for name, r in (("BUpper" + t, up), ("BLower" + t, low)):
            r = world @ r @ world  # правая сторона — зеркало
            j[name] = at(j[RIG[name][0]] @ (PIVOT[name] - PIVOT[RIG[name][0]]), r)
        one = arms[t] if isinstance(arms, dict) else arms
        if isinstance(one[0], Matrix):
            chain(j, "FUpper" + t, world @ one[0] @ world)
            chain(j, "FLower" + t, world @ one[1] @ world)
        else:
            (x, y, z), (px, py, pz) = one[0], one[1]
            twist = one[2] if len(one) > 2 else rot()
            bend(j, world @ twist @ world, "FUpper" + t, "FLower" + t, Vector((s * x, y, z)), Vector((s * px, py, pz)), FIST[t])
        chain(j, "Eyelid" + t, rot())
        hang(j, "Chain" + t, s)
    j["lids"] = lids
    return j


def places(j, base=None):
    """Места точек → матрицы для вершин модели."""
    out = {n: j[n] @ Matrix.Translation(-PIVOT[n]) for n in RIG}
    for t, s in SIDES:
        out["Eyelid" + t] = out["Head"] @ lid_open(s, j["lids"])
    return out


class Dog:
    def __init__(self, col):
        self.art = D.build()
        self.obj = self.art.build(col)
        KIT.cull(self.obj, self.art)
        for i, key in enumerate(self.art.colors):
            if key in D.GLOW:
                nt = self.art.materials[i].node_tree
                next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = D.EMIT.get(key, 0.6)
        me = self.obj.data
        D.REST.update({v.index: v.co.copy() for v in me.vertices})
        self.of = {}
        for f, part in zip(me.polygons, self.art.face_groups):
            for i in f.vertices:
                self.of.setdefault(part, set()).add(i)
        freeze(me, self.art.materials)

    def put(self, mats, scale=1.0, move=Matrix.Identity(4)):
        me = self.obj.data
        for part, ids in self.of.items():
            m = move @ mats[part]
            for i in ids:
                me.vertices[i].co = m @ D.REST[i]
        me.update()

    def low(self, *parts):
        me = self.obj.data
        return min(me.vertices[i].co.z for p in parts for i in self.of[p])


def freeze(me, mats):
    """Рисунок красок — по позе покоя: место и нормаль покоя хранятся в вершинах и гранях, иначе пятна поплывут."""
    p = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    p.data.foreach_set("vector", [c for v in me.vertices for c in v.co])
    n = me.attributes.new("rest_n", "FLOAT_VECTOR", "FACE")
    n.data.foreach_set("vector", [c for f in me.polygons for c in f.normal])
    for mat in mats:
        nt = mat.node_tree
        for link in list(nt.links):
            a, sock = link.from_node, link.from_socket.name
            name = {("TEX_COORD", "Object"): "rest", ("NEW_GEOMETRY", "Position"): "rest", ("NEW_GEOMETRY", "True Normal"): "rest_n"}.get((a.type, sock))
            if not name or (name == "rest_n" and link.to_node.type == "VECT_MATH" and link.to_node.operation == "DOT_PRODUCT"):  # свет сверху — от нынешней нормали
                continue
            q = nt.nodes.new("ShaderNodeAttribute")
            q.attribute_name = name
            nt.links.new(q.outputs["Vector"], link.to_socket)


# ── позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
def grounded(dog, make, feet=("BLowerL", "BLowerR")):
    """Опустить позу так, чтобы ступни стояли на земле; make(z) строит позу с высотой корпуса z."""
    j = make(0.0)
    dog.put(places(j))
    j = make(-dog.low(*feet))
    return j


def on_fists(dog, make, reach, elbow, twist=rot()):
    """Опустить кулаки на землю: make(z, руки) строит позу; reach — куда ставить кулак (наружу, назад), elbow — куда локоть."""
    z = -1e9
    lift = 0.0
    for i in range(6):
        j = make(0.0 if i == 0 else z, ((*reach, lift), elbow, twist))
        dog.put(places(j))
        if i == 0:
            z = -dog.low("BLowerL", "BLowerR")
        else:
            lift -= dog.low("FLowerL")
    return j


def fists(dog):
    """Стойка на кулаках — новый покой скелета: корпус наклонён, ноги согнуты, кулаки под плечами."""
    def make(z, arms):
        return pose(rot(22), (0, 0.1, z), head=rot(-20), jaw=-8, tail=rot(18), legs=(rot(-14), rot(0)), arms=arms)
    return on_fists(dog, make, (3.85, -2.75), (1.0, 0.9, 0.1))


def roar(dog):
    """Рёв на двух ногах: корпус выпрямлен, морда вверх, руки в стороны, пасть настежь."""
    return grounded(dog, lambda z: pose(rot(-30), (0, 0.3, z), head=rot(-4), jaw=22, tail=rot(34), ears=(-30, 0), legs=(rot(-16, 0, 8), rot(0, 0, 6)),
                                        arms=(rot(30, -32, 0), rot(-48, 0, 0))))


def slam(dog):
    """Замах двумя кулаками: на двух ногах, плечи вперёд, предплечья подняты — кулаки над головой."""
    return grounded(dog, lambda z: pose(rot(-30), (0, 0.5, z), head=rot(16), jaw=14, tail=rot(34), ears=(-20, 0), legs=(rot(-20, 0, 8), rot(2, 0, 6)),
                                        arms=(rot(-62, -26, 0), rot(-82, 26, 0))))


NAP = {"torso": 27.0, "thigh": (-11.0, 22.0), "shin": (0.0, 4.0, 24.0), "reach": (3.1, -6.6), "elbow": (1.0, 0.6, -0.45), "tail": -36.0}


def sleep(dog, nap=NAP):
    """Сон на крыше: лежит на брюхе, ноги поджаты, морда между кулаков, веки закрыты, цепи лежат на крыше."""
    thigh = [-60.0]
    for _ in range(10):  # брюхо — на землю: чем сильнее согнуты бёдра, тем ниже корпус
        def make(z, arms):
            return pose(rot(nap["torso"]), (0, 0.3, z), head=rot(15 - nap["torso"]), jaw=-25, tail=rot(nap["tail"], 0, 26), ears=(12, 0), lids=0.0,
                        legs=(rot(thigh[0], *nap["thigh"]), rot(*nap["shin"])), arms=arms)
        j = grounded(dog, lambda z: make(z, (rot(), rot())))
        dog.put(places(j))
        thigh[0] = max(thigh[0] - dog.low("Torso") * 12, -115)
    j = on_fists(dog, make, nap["reach"], nap["elbow"])
    for t, s in SIDES:
        lay_down(dog, j, t, s)
    return j


def lay_down(dog, j, t, s):
    """Цепь длиннее, чем до крыши: лечь на неё, а не уйти сквозь."""
    lay = 0.0
    while lay < 90:
        hang(j, "Chain" + t, s, lay)
        dog.put(places(j))
        if dog.low("Chain" + t) > -0.02:
            break
        lay += 3.0


POSES = {"fists": fists, "roar": roar, "slam": slam, "sleep": sleep}


# ── клип боя ──────────────────────────────────────────────────────────────────────────────────────────────────
def pos(p):
    return Vector((p[0], -p[2], p[1]))


def quat(q):
    return Quaternion((q[3], q[0], -q[2], q[1])).to_matrix().to_4x4()


class Clip:
    """Клип боя: места суставов старого или нового пса в миг t (оси Blender)."""

    def __init__(self):
        with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json"), encoding="utf-8") as f:
            self.d = json.load(f)

    def row(self, t):
        return min(range(len(self.d["t"])), key=lambda i: abs(self.d["t"][i] - t * 60))

    def joints(self, i, pivots, scale):
        dog = self.d["dog"]
        t = dog["torso"][i]
        size = scale * dog["size"][i]
        j = {"Torso": Matrix.Translation(pos(t)) @ quat(t[3:])}
        for n, (parent, _) in RIG.items():
            if parent:
                turn = quat(dog["joints"][n][i]) if n in dog["joints"] else Matrix.Identity(4)
                j[n] = j[parent] @ Matrix.Translation((pivots[n] - pivots[parent]) * size) @ turn
        return j, size, 1 - dog["lids"][i]

    def new(self, i, rest):
        """Матрицы вершин нового пса: покой — стойка на кулаках rest, повороты клипа — как есть."""
        pivots = {n: rest[n].translation for n in RIG}
        j, size, lids = self.joints(i, pivots, NEW_SCALE)
        still = places({**rest, "lids": lids})
        return {n: j[n] @ Matrix.Scale(size, 4) @ Matrix.Translation(-pivots[n]) @ still[n] if not n.startswith("Eyelid")
                else j["Head"] @ Matrix.Scale(size, 4) @ Matrix.Translation(-pivots["Head"]) @ still[n] for n in RIG}

    def fit(self, i, rest, dog):
        """Подгонка: корпус, голова, хвост и веки — как в клипе; кулаки и ступни идут за старыми лапами: тот же сдвиг от
        стойки, локти и колени ставит bend2, ниже земли — никогда."""
        base = {n: rest[n].translation for n in RIG}
        j, size, lids = self.joints(i, base, NEW_SCALE)
        was, k, _ = self.joints(i, OLD_PIVOT, OLD_SCALE)
        still = places({**rest, "lids": lids})
        body = j["Torso"].to_3x3()
        for t, s in SIDES:
            for up, low, end, paw, pole, narrow in (("FUpper", "FLower", FIST[t], (s * 1.71, -2.3, 0.0), (s * 1.0, 0.9, 0.15), 1.0),
                                                    ("BUpper", "BLower", SOLE[t], (s * 1.8, 2.4, 0.0), (s * 0.25, -1.0, 0.1), 1.0)):
                up, low = up + t, low + t
                end0 = still[low] @ end  # конец звена в стойке
                old0 = Vector(paw)
                old = was[low] @ ((old0 - OLD_PIVOT[low]) * k)
                shift = body.inverted() @ (old - was["Torso"].translation) - (old0 - OLD_PIVOT["Torso"]) * k
                goal = j["Torso"].translation + body @ ((end0 - base["Torso"]) * size + shift)
                goal.z = max(goal.z, end0.z * size)
                # старая лапа на земле (нижний из четырёх углов подошвы) — новая тоже
                stands = min((was[low] @ ((old0 + Vector((x, y, 0)) - OLD_PIVOT[low]) * k)).z for x in (-0.5, 0.5) for y in (-0.6, 0.6)) < 0.45
                for _ in range(5):
                    self.bend2(j, base, up, low, end0, goal, body @ Vector(pole), size)
                    m = j[low] @ Matrix.Scale(size, 4) @ Matrix.Translation(-base[low]) @ still[low]
                    sunk = min((m @ D.REST[v]).z for v in dog.of[low])
                    if abs(sunk) < 0.03 or (sunk > 0 and not stands):
                        break
                    goal.z -= sunk
        return {n: (j["Head"] if n.startswith("Eyelid") else j[n]) @ Matrix.Scale(size, 4) @ Matrix.Translation(-base["Head" if n.startswith("Eyelid") else n]) @ still[n] for n in RIG}, j

    @staticmethod
    def bend2(j, base, up, low, end, goal, pole, size):
        root = j["Torso"] @ ((base[up] - base["Torso"]) * size)
        r0 = j["Torso"].to_3x3().to_4x4()
        a, b = r0 @ ((base[low] - base[up]) * size), r0 @ ((end - base[low]) * size)
        way = goal - root
        d = min(max(way.length, abs(a.length - b.length) + 1e-3), (a.length + b.length) * 0.999)
        way.normalize()
        side = (pole - way * pole.dot(way)).normalized()
        q = (a.length_squared - b.length_squared + d * d) / (2 * d)
        elbow = root + way * q + side * math.sqrt(max(a.length_squared - q * q, 0))
        ru = align(a, elbow - root) @ r0
        rl = align(ru.to_3x3() @ ((end - base[low]) * size), root + way * d - elbow) @ ru
        j[up], j[low] = at(root, ru), at(elbow, rl)

    def old(self, i, parts):
        j, size, lids = self.joints(i, OLD_PIVOT, OLD_SCALE)
        for n, o in parts.items():
            up = Matrix.Translation((0, 0, 0.765 * lids * size)) if n.startswith("Eyelid") else Matrix.Identity(4)
            o.matrix_world = j[n] @ up @ Matrix.Scale(size, 4)


OLD_PIVOT = {n: Vector(p) for n, p in {  # Config/Boss1DogRig в осях Blender
    "Torso": (0, 0.45, 3.9), "Head": (0, -3.15, 6.39), "Jaw": (0, -3.9, 6.12), "Tail": (0, 3.45, 4.74),
    **{k + t: (s * x, y, z) for t, s in SIDES for k, x, y, z in (("Eyelid", 0.735, -5.52, 7.485), ("Ear", 1.5, -3.75, 8.52), ("FUpper", 1.71, -2.1, 4.14),
                                                                 ("FLower", 1.71, -2.1, 2.34), ("BUpper", 1.8, 2.64, 4.26), ("BLower", 1.8, 2.7, 2.28))}}.items()}


def old_dog(path, col):
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("Boss1_Dog")]
    parts = {}
    for o in dst.objects:
        col.objects.link(o)
        part = o.name.split("_")[-1].split(".")[0]
        parts[part if part in RIG else part.replace("Boss1Dog", "")] = o
    missing = set(RIG) - set(parts)
    if missing:
        print("DOG2_ERROR нет частей старого пса:", missing, sorted(parts))
    return parts


def high(prev, k):
    """Лампы в k раз дальше и выше обычного: у низкой лампы плоскость резала бы пол светлым клином."""
    for light, loc in prev.lights:
        light.location = Vector((loc.x * k, loc.y * k, (loc.z + 5) * k))
        light.data.energy *= k * k * 1.35
        light.data.size *= k
        light.rotation_euler = (light.location - Vector((0, 0, 2.4 * k))).to_track_quat("Z", "Y").to_euler()


def arena(prev, k):
    """Свет и пол под размеры боя: лампы дальше в k раз, пол — ровная плоскость."""
    high(prev, k)
    floor = bpy.data.objects["Floor"]
    floor.scale = (6, 6, 1)
    me = floor.data
    for v in me.vertices:
        v.co = (v.co.x * 2, -200 if v.co.y < 0 else 200 if v.co.z < 1 else 200 + v.co.y, 0 if v.co.z < 1 else -1)


    nt = prev.scene.world.node_tree  # фон в кадре тёмный, а свет неба прежний
    back = next(n for n in nt.nodes if n.type == "BACKGROUND")
    dark, mix, path = (nt.nodes.new("ShaderNode" + k) for k in ("Background", "MixShader", "LightPath"))
    dark.inputs["Color"].default_value = (0.035, 0.05, 0.08, 1)
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(back.outputs[0], mix.inputs[1])
    nt.links.new(dark.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD").inputs["Surface"])


def camera(prev, eye, look, fov, roll, res):
    prev.cam_data.sensor_fit = "VERTICAL"
    prev.cam_data.angle = math.radians(fov)
    prev.cam.location = eye
    prev.cam.rotation_euler = ((eye - look).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    prev.scene.render.resolution_x, prev.scene.render.resolution_y = res


def pair(name, more, dog, rest, clip, parts, prev, out):
    """Старый и новый пёс в один миг клипа: сдвиг к середине сцены, камера клипа (или сбоку, near)."""
    t = float(more[0])
    i = clip.row(t)
    shift = -pos(clip.d["dog"]["torso"][i])
    shift.z = 0
    c = clip.d["camera"][i]
    move = Matrix.Translation(shift)
    if "near" in more:
        eye, look, fov, roll = Vector((-62, -26, 14)), Vector((0, 0, clip.d["dog"]["torso"][i][1] + 1.5)), 31, 0
    else:
        eye, look, fov, roll = pos(c[:3]) + shift, pos(c[3:6]) + shift, c[6], c[7]
        if "back" in more:  # та же точка взгляда, камера отодвинута
            far = look + (eye - look) * 1.45
            eye = Vector((far.x, far.y, eye.z))  # высота прежняя, иначе камера уйдёт под землю
    camera(prev, eye, look, fov, roll, (960, 540))
    asis, (fit, _) = clip.new(i, rest), clip.fit(i, rest, dog)
    dog.put(asis)
    sank = [round(dog.low(q), 1) for q in ("FLowerL", "FLowerR", "BLowerL", "BLowerR")]
    dog.put(fit)
    clip.old(i, parts)
    lows = [min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in (parts["FLowerL"], parts["FLowerR"], parts["BLowerL"], parts["BLowerR"])]
    print("DOG2_PAIR", t, "земля: старый", [round(q, 1) for q in lows], "новый как есть", sank, "с подгонкой", [round(dog.low(q), 1) for q in ("FLowerL", "FLowerR", "BLowerL", "BLowerR")])
    dog.put(fit, move=move)
    for o in parts.values():
        o.matrix_world = move @ o.matrix_world
    tag = f"{t:05.2f}" + "".join("_" + q for q in ("near", "back") if q in more)
    for who in ("old", "new", "asis") if "asis" in more else ("old", "new"):
        if who == "asis":
            dog.put(asis, move=move)
        dog.obj.hide_render = who == "old"
        for o in parts.values():
            o.hide_render = who != "old"
        prev.scene.render.filepath = os.path.join(out, f"pair_{tag}_{who}.png")
        bpy.ops.render.render(write_still=True)
    dog.obj.hide_render = False


# ── проверки ──────────────────────────────────────────────────────────────────────────────────────────────────
def depth(dog, solids, mats, part, keys, body, body_keys):
    """Насколько детали красок keys части part входят в body_keys части body, стады листа: (глубина, доля вершин)."""
    me, names = dog.obj.data, list(dog.art.colors)
    want = {names.index(k) for k in keys}
    ids = sorted({i for f, g in zip(me.polygons, dog.art.face_groups) if g == part and f.material_index in want for i in f.vertices})
    m = np.array(mats[body].inverted() @ mats[part])
    pts = np.array([D.REST[i] for i in ids]) @ m[:3, :3].T + m[:3, 3]
    best = np.zeros(len(pts))
    for key, group, inv, planes in solids:
        if group == body and key in body_keys:
            loc = pts @ inv[:3, :3].T + inv[:3, 3]
            best = np.maximum(best, np.min([d - loc @ n for n, d in planes], axis=0))
    return best.max(), (best > 0.12).mean()


STEELS = ("steel", "steelL", "steelD", "plate", "plateD", "band", "rivet", "iron", "ironL")
FURS = ("fur", "furB", "furD", "furL", "furH", "furT", "furG")


def check(dog, rest):
    """Сгибы: точка вращения сидит внутри обеих частей — щели нет ни при каком повороте. Броня: на сколько входит в тело."""
    solids = [(key, g, np.array(s.inv), [(np.array(n[:]), d) for n, d in s.planes]) for _, key, s, g in dog.art.parts if s is not None]
    for n, (parent, _) in RIG.items():
        if parent and not n.startswith("Eyelid"):
            row = []
            for part in (n, parent):
                q = np.array([*PIVOT[n]])
                row.append(max(min(d - (inv[:3, :3] @ q + inv[:3, 3]) @ v for v, d in planes) for _, g, inv, planes in solids if g == part))
            print("DOG2_JOINT", n, "в детали", round(row[0], 2), "в родителе", round(row[1], 2), "" if min(row) > 0 else "ЩЕЛЬ?")
    every = {"built": pose(rot(), legs=(rot(), rot()), arms=(rot(), rot())), **{k: f(dog) if k != "fists" else rest for k, f in POSES.items()}}
    rows = [("ChainL", "Torso"), ("FUpperL", "Torso"), ("FUpperL", "Head"), ("FLowerL", "Torso"), ("FLowerL", "Head"), ("FLowerL", "FUpperL"), ("BUpperL", "Torso"), ("BUpperL", "BLowerL"), ("Torso", "Head"), ("Torso", "FUpperL"), ("Tail", "Torso")]
    for part, body in rows:
        text = []
        for name, j in every.items():
            deep, share = depth(dog, solids, places(j), part, STEELS, body, FURS)
            text.append(f"{name} {deep:.2f}/{share * 100:.0f}%")
        print("DOG2_STEEL", part, "в", body, "|", " · ".join(text))


def ride(dog, rest):
    """Весь бой: достают ли кулаки и ступни до места старых лап и не уходят ли под землю."""
    clip = Clip()
    last, miss, sink, n = -99, {}, 0.0, 0
    for i, t in enumerate(clip.d["t"]):
        if t < 182 or t > 2187 or t - last < 15:
            continue
        last, n = t, n + 1
        was, k, _ = clip.joints(i, OLD_PIVOT, OLD_SCALE)
        mats, _ = clip.fit(i, rest, dog)
        dog.put(mats)
        for t_, s in SIDES:
            for part, paw in (("FLower" + t_, (s * 1.71, -2.3, 0)), ("BLower" + t_, (s * 1.8, 2.4, 0))):
                z = (was[part] @ ((Vector(paw) - OLD_PIVOT[part]) * k)).z
                low = dog.low(part)
                sink = min(sink, low)
                if z < 0.4:
                    miss.setdefault(part, []).append((low, round(t / 60, 2)))
    for part, row in miss.items():
        print("DOG2_RIDE", part, "старая лапа на земле в", len(row), "мигах из", n, "· новая выше земли на 0.3+:", sum(q > 0.3 for q, _ in row), "· больше всего", tuple(round(q, 2) for q in max(row)))
    print("DOG2_RIDE глубже всего под землёй", round(sink, 2))


def smooth(dog, rest, start, end):
    """Рывки подгонки: насколько за один кадр клипа поворачивается рука или нога, градусы в 1/60 с, у старого и нового."""
    clip, was, top, aside = Clip(), None, {}, {}
    for i, t in enumerate(clip.d["t"]):
        if not start * 60 <= t < end * 60:
            continue
        old, k, _ = clip.joints(i, OLD_PIVOT, OLD_SCALE)
        mats, j = clip.fit(i, rest, dog)
        dog.put(mats)
        now = {n: (old[n].to_quaternion(), j[n].to_quaternion()) for t_, _ in SIDES for n in ("FUpper" + t_, "FLower" + t_, "BUpper" + t_, "BLower" + t_)}
        if was and t - was[0] <= 3:
            for n, (a, b) in now.items():
                turn = [math.degrees(q.rotation_difference(p).angle) / (t - was[0]) for q, p in zip(was[1][n], (a, b))]
                top.setdefault(n[:-1], []).append((min(turn[1], 360 - turn[1]), min(turn[0], 360 - turn[0]), round(t / 60, 2)))
        was = (t, now)
        for t_, s in SIDES:  # где стоит кулак рядом со следом старой лапы
            paw = old["FLower" + t_] @ ((Vector((s * 1.71, -2.3, 0)) - OLD_PIVOT["FLower" + t_]) * k)
            if paw.z < 0.4:
                me = [mats["FLower" + t_] @ D.REST[v] for v in dog.of["FLower" + t_]]
                fist = min(me, key=lambda v: v.z)
                aside.setdefault("F" + t_, []).append((math.hypot(fist.x - paw.x, fist.y - paw.y), round(t / 60, 2)))
    for n, row in sorted(top.items()):
        print(f"DOG2_SMOOTH {start:g}-{end:g} {n}: быстрее всего новый/старый/когда", [tuple(round(q, 1) for q in w) for w in sorted(row, reverse=True)[:3]], "· старый быстрее всего", round(max(w[1] for w in row), 1))
    bad = sorted({w[2] for row in top.values() for w in row if w[0] > 25 and w[1] < 12})
    print(f"DOG2_JERK {start:g}-{end:g} кадров, где новый дёргается, а старый нет: {len(bad)} из {len(next(iter(top.values()))) // 2}")
    for n, row in aside.items():
        row.sort()
        print(f"DOG2_ASIDE {start:g}-{end:g} {n}: кулак от следа лапы, стадов: середина {row[len(row) // 2][0]:.1f}, больше всего {row[-1]}")


def dump(dog, rest, path):
    """Принятые позы для генератора клипов (scripts/bosses2/fist_rig.py): часть → место точки и поворот, оси Roblox, размер игры."""
    ax = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    out = {"tips": {**{"FLower" + t: [round(c, 4) for c in ax @ (FIST[t] - PIVOT["FLower" + t]) * D.SIZE] for t, _ in SIDES},
                    **{"BLower" + t: [round(c, 4) for c in ax @ (SOLE[t] - PIVOT["BLower" + t]) * D.SIZE] for t, _ in SIDES}},
           "lids": {}, "poses": {}}
    for t, s in SIDES:  # веко относительно головы: открыто на долю k
        out["lids"][t] = []
        for i in range(11):
            m = lid_open(s, i / 10)
            p, q = ax @ (m @ PIVOT["Eyelid" + t] - PIVOT["Eyelid" + t]) * D.SIZE, (ax @ m.to_3x3() @ ax.transposed()).to_quaternion()
            out["lids"][t].append([round(c, 5) for c in (*p, q.x, q.y, q.z, q.w)])
    for name, make in POSES.items():
        j = rest if name == "fists" else make(dog)
        out["poses"][name] = {n: [round(c, 5) for c in (*(ax @ j[n].translation * D.SIZE), *[v for row in ax @ j[n].to_3x3() @ ax.transposed() for v in row])] for n in RIG if not n.startswith("Eyelid")}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f)
    print("DOG2_DUMP", path)


def build_world(out, wide=60.0):
    col = bpy.data.collections.new("poses")
    bpy.context.scene.collection.children.link(col)
    dog = Dog(col)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    return col, dog, prev


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, names = os.path.abspath(argv[0]), argv[1].split(",")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, dog, prev = build_world(out)
    clip, parts = None, None
    rest = POSES["fists"](dog)
    if any(n.startswith("pair") for n in names):
        clip, parts = Clip(), old_dog(argv[2], col)
        arena(prev, 2.6)
    else:
        turn = KIT.turntable(prev)
        high(prev, 1.0)
    for name in names:
        what, *more = name.split(":")
        if what == "dump":
            dump(dog, rest, os.path.join(ROOT, "assets", "models", D.NAME + ".poses.json"))
        elif what == "check":
            check(dog, rest)
        elif what == "ride":
            ride(dog, rest)
        elif what == "smooth":
            smooth(dog, rest, *map(float, more[0].split("-")))
        elif what == "pair":
            pair(name, more, dog, rest, clip, parts, prev, out)
        elif what in POSES:
            j = rest if what == "fists" else POSES[what](dog)
            dog.put(places(j))
            print("DOG2_POSE", what, "ноги", round(dog.low("BLowerL"), 2), round(dog.low("BLowerR"), 2), "кулаки", round(dog.low("FLowerL"), 2), round(dog.low("FLowerR"), 2),
                  "низ корпуса", round(dog.low("Torso"), 2), "голова", round(dog.low("Head", "Jaw"), 2))
            for view, ang, up in (("34", -40, 0.14), ("side", -90, 0.05), ("front", 0, 0.05)):
                if set(more) & {"34", "side", "front"} and view not in more:
                    continue
                turn.rotation_euler = (0, 0, -math.radians(ang))
                prev.shot(os.path.join(out, f"{what}_{view}.png"), (0, -52, 5.2 + 52 * up), (0, 0, 5.2), 112, (1350, 1200) if "big" in more else (900, 800))


if __name__ == "__main__":
    main()
