# Набор текстур «Поимка» (D75, решение владельца 2026-11-29): свои VFX поимки и показа вместо встроенных текстур
# Roblox. Путь — как у ауры Короля-дракона (scripts/blender/boss10_aura_textures.py): процедурные шейдеры Blender,
# рендер Cycles с прозрачным фоном, кадры флипбуков склеивает сам Blender. Текстуры БЕЛЫЕ (только яркость и
# прозрачность) — цвет под редкость задаёт игра (ParticleEmitter.Color, Beam.Color, ImageColor3). Только абстрактные
# формы: ленты, вихри, звёзды, кольца, пыль, трещины, свечение, полосы, блики.
# Запуск (без интерфейса):
#   "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup \
#       -P scripts/blender/capture_vfx_textures.py -- assets/textures/vfx/capture
# Файлы: beam_strip (лента энергии луча, бесшовная), swirl_4x4 (вихрь-спираль, 16 кадров), spark (искра-звёздочка),
# shock_ring (ударная волна), dust_4x4 (клубы пыли, 16 кадров), cracks_3x1 (трещины, 3 стадии), glow (мягкое
# свечение), speed_lines (полосы скорости, экранная накладка), plate_glint (блик алмазной грани), plate_shimmer_2x2
# (мифическое сияние, 4 вида).

import math
import os
import sys
import tempfile

import bpy

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "capture"
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)
FRAMES = tempfile.mkdtemp(prefix="capture_frames_")

# ── сцена: ортокамера на плоскость, только излучение ─────────────────────────────────────────────────────────────
scene = bpy.context.scene
for obj in list(bpy.data.objects):
	bpy.data.objects.remove(obj, do_unlink=True)
try:
	scene.render.engine = "CYCLES"
except TypeError as err:
	print("движок:", err)
scene.cycles.samples = 24
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.render.filter_size = 1.0

bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
plane = bpy.context.active_object
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, 0, 5)
scene.camera = cam

mat = bpy.data.materials.new("CaptureFx")
plane.data.materials.append(mat)
nt = mat.node_tree


# ── маленький построитель выражений из нод ──────────────────────────────────────────────────────────────────────
class G:
	def __init__(self):
		nt.nodes.clear()
		self.uv = None

	def node(self, kind, **props):
		n = nt.nodes.new(kind)
		for k, v in props.items():
			setattr(n, k, v)
		return n

	def val(self, x):
		if isinstance(x, (int, float)):
			n = self.node("ShaderNodeValue")
			n.outputs[0].default_value = float(x)
			return n.outputs[0]
		return x

	def m(self, op, a, b=0.0, clamp=False):
		n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
		nt.links.new(self.val(a), n.inputs[0])
		if op not in ("ABSOLUTE", "SQRT", "COSINE", "SINE", "EXPONENT"):
			nt.links.new(self.val(b), n.inputs[1])
		return n.outputs[0]

	def add(self, a, b):
		return self.m("ADD", a, b)

	def sub(self, a, b):
		return self.m("SUBTRACT", a, b)

	def mul(self, a, b):
		return self.m("MULTIPLY", a, b)

	def smooth(self, x, lo, hi, to_lo=0.0, to_hi=1.0):
		n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
		nt.links.new(self.val(x), n.inputs["Value"])
		n.inputs["From Min"].default_value = lo
		n.inputs["From Max"].default_value = hi
		n.inputs["To Min"].default_value = to_lo
		n.inputs["To Max"].default_value = to_hi
		return n.outputs[0]

	def coords(self):
		tc = self.node("ShaderNodeTexCoord")
		sep = self.node("ShaderNodeSeparateXYZ")
		nt.links.new(tc.outputs["UV"], sep.inputs[0])
		return sep.outputs[0], sep.outputs[1]

	def vec(self, x, y, z):
		n = self.node("ShaderNodeCombineXYZ")
		nt.links.new(self.val(x), n.inputs[0])
		nt.links.new(self.val(y), n.inputs[1])
		nt.links.new(self.val(z), n.inputs[2])
		return n.outputs[0]

	def noise(self, vector, w=0.0, scale=1.0, detail=2.0, rough=0.5, kind="FBM", dims="4D"):
		n = self.node("ShaderNodeTexNoise")
		n.noise_dimensions = dims
		try:
			n.noise_type = kind
		except Exception:
			pass
		nt.links.new(vector, n.inputs["Vector"])
		if dims == "4D":
			nt.links.new(self.val(w), n.inputs["W"])
		n.inputs["Scale"].default_value = scale
		n.inputs["Detail"].default_value = detail
		n.inputs["Roughness"].default_value = rough
		return n.outputs["Fac"]

	# периодическая по u (0…1) точка для шума: (cos 2πu, sin 2πu)·r — лента без шва
	def ring(self, u, r, z):
		a = self.mul(u, 2 * math.pi)
		return self.vec(self.mul(self.m("COSINE", a), r), self.mul(self.m("SINE", a), r), z)

	def output(self, intensity, stops):
		# intensity 0…1 → цвет и альфа по stops [(pos, (r,g,b,a)), …]
		ramp = self.node("ShaderNodeValToRGB")
		els = ramp.color_ramp.elements
		while len(els) > 1:
			els.remove(els[-1])
		els[0].position = stops[0][0]
		els[0].color = stops[0][1]
		for pos, col in stops[1:]:
			e = els.new(pos)
			e.color = col
		nt.links.new(self.val(intensity), ramp.inputs[0])
		emit = self.node("ShaderNodeEmission")
		nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
		emit.inputs["Strength"].default_value = 1.0
		transp = self.node("ShaderNodeBsdfTransparent")
		mix = self.node("ShaderNodeMixShader")
		nt.links.new(ramp.outputs["Alpha"], mix.inputs[0])
		nt.links.new(transp.outputs[0], mix.inputs[1])
		nt.links.new(emit.outputs[0], mix.inputs[2])
		out = self.node("ShaderNodeOutputMaterial")
		nt.links.new(mix.outputs[0], out.inputs["Surface"])


def hexc(h, a=1.0):
	h = h.lstrip("#")
	srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
	# цвет ноды — линейный; «Standard» вернёт sRGB как задано
	lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
	return (lin[0], lin[1], lin[2], a)



def hexc(h, a=1.0):
	h = h.lstrip("#")
	srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
	lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
	return (lin[0], lin[1], lin[2], a)


# Белая палитра: яркость → прозрачность (цвет — в игре); пыль — светло-серая и мягче
WHITE = [
	(0.0, hexc("ffffff", 0.0)),
	(0.2, hexc("ffffff", 0.25)),
	(0.55, hexc("ffffff", 0.7)),
	(1.0, hexc("ffffff", 1.0)),
]
DUST = [
	(0.0, hexc("e8e8e8", 0.0)),
	(0.3, hexc("eeeeee", 0.3)),
	(0.7, hexc("f6f6f6", 0.62)),
	(1.0, hexc("ffffff", 0.8)),
]


def frame_size(w, h):
	scene.render.resolution_x = w
	scene.render.resolution_y = h
	scene.render.resolution_percentage = 100
	aspect = h / w
	plane.scale = (1, aspect, 1)
	cam_data.ortho_scale = 2.0


def render(path):
	scene.render.filepath = path
	bpy.ops.render.render(write_still=True)


def grid(name, files, cols, rows, cell):
	# склеивает кадры (сверху слева, по строкам) в одну картинку — порядок флипбука Roblox
	W, H = cols * cell, rows * cell
	out = bpy.data.images.new(name, W, H, alpha=True)
	px = [0.0] * (W * H * 4)
	for i, f in enumerate(files):
		img = bpy.data.images.load(f)
		src = list(img.pixels)
		cx, cy = i % cols, i // cols
		oy = (rows - 1 - cy) * cell  # пиксели Blender — снизу вверх
		for y in range(cell):
			row = (oy + y) * W + cx * cell
			s = y * cell * 4
			px[row * 4 : (row + cell) * 4] = src[s : s + cell * 4]
		bpy.data.images.remove(img)
	out.pixels = px
	out.filepath_raw = os.path.join(OUT, name + ".png")
	out.file_format = "PNG"
	out.save()


def polar(g):
	u, v = g.coords()
	x, y = g.sub(u, 0.5), g.sub(v, 0.5)
	r = g.m("SQRT", g.add(g.mul(x, x), g.mul(y, y)))
	a = g.m("ARCTAN2", y, x)
	return x, y, r, a



# ── 1. Лента энергии луча: яркое ядро, бегущие клинья-импульсы и рваная дымка по краям; бесшовна по длине ──────
def beam_strip():
	g = G()
	u, v = g.coords()
	d = g.m("ABSOLUTE", g.sub(v, 0.5))
	core = g.smooth(d, 0.05, 0.0)
	# импульсы: 4 сгустка по длине, клином вдоль бега (TextureSpeed ведёт их к Ловибуму)
	bulge = g.m("POWER", g.add(g.mul(g.m("COSINE", g.mul(u, 2 * math.pi * 4)), 0.5), 0.5), 3.0)
	width = g.add(0.12, g.mul(bulge, 0.22))  # сгусток толще ядра
	pulse = g.mul(g.mul(bulge, g.smooth(g.m("DIVIDE", d, width), 1.0, 0.0)), 0.85)
	n = g.noise(g.ring(u, 1.6, g.mul(v, 3.0)), scale=1.4, detail=4.0, rough=0.6, dims="3D")
	haze = g.mul(g.mul(g.smooth(n, 0.4, 0.75), g.smooth(d, 0.48, 0.1)), 0.5)
	glow = g.mul(g.smooth(d, 0.25, 0.0), 0.55)
	total = g.m("MAXIMUM", g.m("MAXIMUM", core, glow), g.m("MAXIMUM", pulse, haze))
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(512, 128)
	render(os.path.join(OUT, "beam_strip.png"))


# ── 2. Вихрь-спираль: рукава закручиваются к центру и тают, 16 кадров ─────────────────────────────────────────
def swirl(t, path):
	g = G()
	x, y, r, a = polar(g)
	shrink = 1.15 - 0.45 * t  # затягивает внутрь
	rr = g.mul(r, 1 / shrink)
	spin = 2 * math.pi * 1.2 * t
	phase = g.add(g.add(g.mul(a, 3.0), g.mul(rr, -18.0)), spin)
	arms = g.m("POWER", g.add(g.mul(g.m("COSINE", phase), 0.5), 0.5), 4.0)
	breakup = g.noise(g.vec(g.mul(x, 5), g.mul(y, 5), 0.0), w=t * 2.0, scale=2.0, detail=3.0)
	band = g.mul(g.smooth(rr, 0.03, 0.12), g.smooth(rr, 0.48, 0.3))
	env = math.sin(math.pi * (0.06 + 0.94 * t)) ** 0.7
	total = g.mul(g.mul(arms, g.add(0.45, g.mul(breakup, 0.65))), g.mul(band, env))
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	render(path)


# ── 3. Искра-звёздочка: четыре длинных луча, четыре коротких, яркое ядро ──────────────────────────────────────
def spark():
	g = G()
	x, y, r, a = polar(g)
	ax, ay = g.m("ABSOLUTE", x), g.m("ABSOLUTE", y)
	long_x = g.mul(g.smooth(ay, 0.018, 0.0), g.smooth(ax, 0.5, 0.0))
	long_y = g.mul(g.smooth(ax, 0.018, 0.0), g.smooth(ay, 0.5, 0.0))
	d1 = g.m("ABSOLUTE", g.sub(ax, ay))
	diag = g.mul(g.mul(g.smooth(d1, 0.02, 0.0), g.smooth(r, 0.24, 0.0)), 0.7)
	core = g.m("POWER", g.smooth(r, 0.14, 0.0), 1.5)
	halo = g.mul(g.m("POWER", g.smooth(r, 0.45, 0.0), 3.0), 0.45)
	total = g.m("MAXIMUM", g.m("MAXIMUM", long_x, long_y), g.m("MAXIMUM", g.m("MAXIMUM", diag, core), halo))
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(256, 256)
	render(os.path.join(OUT, "spark.png"))


# ── 4. Ударная волна: яркий край кольца, мягкий шлейф внутрь, рваный шумом ────────────────────────────────────
def shock_ring():
	g = G()
	x, y, r, a = polar(g)
	edge = g.m("ABSOLUTE", g.sub(r, 0.42))
	rim = g.smooth(edge, 0.03, 0.0)
	trail = g.mul(g.mul(g.smooth(r, 0.3, 0.42), g.smooth(r, 0.47, 0.42)), 0.35)
	n = g.noise(g.vec(g.mul(x, 6), g.mul(y, 6), 0.0), w=1.0, scale=1.8, detail=3.0)
	total = g.mul(g.m("MAXIMUM", rim, trail), g.add(0.65, g.mul(n, 0.5)))
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(512, 512)
	render(os.path.join(OUT, "shock_ring.png"))


# ── 5. Клубы пыли: облачко растёт, клубится и тает, 16 кадров ─────────────────────────────────────────────────
def dust(t, path):
	g = G()
	x, y, r, a = polar(g)
	grow = 0.75 + 0.3 * t
	rr = g.mul(r, 1 / grow)
	p = g.vec(g.mul(x, 2.4 / grow), g.mul(y, 2.4 / grow), 0.0)
	cloud = g.noise(p, w=1.7 + t * 0.8, scale=1.3, detail=4.0, rough=0.5)
	lumps = g.smooth(cloud, 0.3, 0.62)
	fall = g.smooth(rr, 0.49, 0.18)
	env = min(1.0, (t + 0.05) / 0.15) * (1.0 - t) ** 1.0
	total = g.mul(g.mul(lumps, fall), env * 1.6)
	g.output(g.m("MINIMUM", total, 1.0), DUST)
	render(path)


# ── 6. Трещины: светящиеся ломаные линии от центра, 3 стадии (больше и длиннее) ──────────────────────────────
def cracks(stage, path):
	g = G()
	x, y, r, a = polar(g)
	# лучи от центра: изолинии угла с ломкой шумом — 5, 8 и 12 трещин
	count = [5, 8, 12][stage]
	jag = g.noise(g.vec(g.mul(x, 9), g.mul(y, 9), 0.0), w=5.0, scale=1.0, detail=3.0, rough=0.7)
	ang = g.add(g.mul(a, count / (2 * math.pi)), g.mul(g.sub(jag, 0.5), 1.7))
	d = g.m("ABSOLUTE", g.sub(g.m("FRACT", ang), 0.5))
	line = g.add(g.smooth(d, 0.035, 0.0), g.mul(g.smooth(d, 0.1, 0.0), 0.3))
	reach = [0.26, 0.37, 0.48][stage]
	# у каждой трещины своя длина (шум по углу)
	length = g.noise(g.vec(g.m("COSINE", a), g.m("SINE", a), 0.0), w=3.0 + stage, scale=1.6, detail=1.0)
	limit = g.mul(g.add(0.45, g.mul(length, 0.9)), reach)
	spread = g.mul(g.smooth(g.m("DIVIDE", r, limit), 1.0, 0.55), g.smooth(r, 0.0, 0.04))
	total = g.mul(line, spread)
	g.output(g.m("MINIMUM", g.mul(total, 1.4), 1.0), WHITE)
	render(path)


# ── 7. Мягкое свечение ────────────────────────────────────────────────────────────────────────────────────────
def glow():
	g = G()
	x, y, r, a = polar(g)
	total = g.m("POWER", g.smooth(r, 0.5, 0.0), 2.4)
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(256, 256)
	render(os.path.join(OUT, "glow.png"))


# ── 8. Полосы скорости: экранная накладка — тонкие лучи от центра к краям, середина пустая ─────────────────────
def speed_lines():
	g = G()
	u, v = g.coords()
	x = g.mul(g.sub(u, 0.5), 2.0)
	y = g.mul(g.sub(v, 0.5), 1.0)
	r = g.m("SQRT", g.add(g.mul(x, x), g.mul(y, y)))
	a = g.m("ARCTAN2", y, x)
	ray = g.vec(g.mul(g.m("COSINE", a), 40.0), g.mul(g.m("SINE", a), 40.0), 0.0)
	n = g.noise(ray, scale=1.0, detail=1.0, dims="3D")
	streak = g.smooth(n, 0.55, 0.68)
	fade = g.smooth(r, 0.35, 0.95)
	total = g.mul(streak, fade)
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(1024, 512)
	render(os.path.join(OUT, "speed_lines.png"))


# ── 9а. Блик алмазной грани: тонкий острый крест с шестигранным бликом ─────────────────────────────────────────
def plate_glint():
	g = G()
	x, y, r, a = polar(g)
	ax, ay = g.m("ABSOLUTE", x), g.m("ABSOLUTE", y)
	thin_x = g.mul(g.smooth(ay, 0.008, 0.0), g.smooth(ax, 0.5, 0.0))
	thin_y = g.mul(g.smooth(ax, 0.008, 0.0), g.smooth(ay, 0.5, 0.0))
	hexa = g.m("POWER", g.add(g.mul(g.m("COSINE", g.mul(a, 6.0)), 0.5), 0.5), 8.0)
	facet = g.mul(g.mul(hexa, g.smooth(r, 0.2, 0.04)), 0.6)
	core = g.smooth(r, 0.06, 0.0)
	total = g.m("MAXIMUM", g.m("MAXIMUM", thin_x, thin_y), g.m("MAXIMUM", facet, core))
	g.output(g.m("MINIMUM", total, 1.0), WHITE)
	frame_size(256, 256)
	render(os.path.join(OUT, "plate_glint.png"))


# ── 9б. Мифическое сияние: поднимающиеся мягкие языки света, 4 вида (Random) ──────────────────────────────────
def shimmer(seed, path):
	g = G()
	u, v = g.coords()
	x = g.sub(u, 0.5)
	n = g.noise(g.vec(g.mul(x, 4.0), g.mul(v, 1.2), 0.0), w=seed, scale=1.6, detail=3.0)
	wisp = g.m("POWER", g.sub(1.0, g.mul(g.m("ABSOLUTE", g.sub(n, 0.5)), 2.0)), 12.0)
	side = g.smooth(g.m("ABSOLUTE", x), 0.42, 0.1)
	rise = g.mul(g.smooth(v, 0.0, 0.25), g.smooth(v, 1.0, 0.55))
	total = g.mul(g.mul(wisp, side), rise)
	g.output(g.m("MINIMUM", g.mul(total, 1.3), 1.0), WHITE)
	render(path)


def flipbook(name, fn, count, cols, cell, args):
	frame_size(cell, cell)
	files = []
	for i in range(count):
		f = os.path.join(FRAMES, f"{name}_{i:02d}.png")
		fn(args(i), f)
		files.append(f)
	grid(name, files, cols, count // cols, cell)



beam_strip()
spark()
shock_ring()
glow()
speed_lines()
plate_glint()
flipbook("swirl_4x4", swirl, 16, 4, 256, lambda i: i / 15)
flipbook("dust_4x4", dust, 16, 4, 256, lambda i: i / 15)
flipbook("cracks_3x1", cracks, 3, 3, 256, lambda i: i)
flipbook("plate_shimmer_2x2", shimmer, 4, 2, 256, lambda i: 2.3 * i + 0.4)
print("ГОТОВО", OUT)
