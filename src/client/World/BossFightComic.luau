--!strict
-- Комикс боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, раздел 6; черновик — docs/boss_fight_draft/fx_komiks.js):
-- T 30,656–35,273, три рисованных кадра удара. Дальний щит (SurfaceGui поперёк камеры) — фон; пёс — копии с перекрашенной
-- текстурой; средний щит — звезда и брызги; ScreenGui — слово, капли, искры. Вход — растущая клякса, выход — дыра в щите.
-- Щит ведут точки кадра 960 × 540: высота холста всегда 540, ширина — по окну. Картинки — Fx.Textures (Ink…).
-- frame.ink — номер рисунка (0 — комикса нет: другой миг или «меньше вспышек», тогда показано только слово).
-- Зависит от Shared/BossFightClip, World/BossFightDraw, Config/BossFightBody (перекраски пса и где у него глаза), Config/BossFightFx,
-- Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local World = script.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Body = require(Shared:WaitForChild("Config"):WaitForChild("BossFightBody"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local Draw = require(World:WaitForChild("BossFightDraw"))
local Fx = require(Shared:WaitForChild("Config"):WaitForChild("BossFightFx"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))

local BossFightComic = {}
BossFightComic.__index = BossFightComic

local hex = Draw.Hex
local S = Data.DogScale
local M = Clip.Marks.ink
local INK = { M[1], M[2], M[4], M[5] } -- начала рисунков и конец комикса (M[3] — звук удара)
local HIT = 32.849 -- рисунок удара; звук — на 32,943
local ENTER, LEAVE = 0.36, 0.42
local FPS = 7 -- рисунок «дышит» семь раз в секунду
local HALF = 270 -- половина высоты холста
local EDGE = 1.04 -- щит шире кадра
local RIM = 2 -- точек: пустой край доски в углу с водой (corners)
local LETTER = 90
local HIDDEN = CFrame.new(0, -300, 0)
local H = Vector3.new(Data.HitPoint[1], Data.HitPoint[2], Data.HitPoint[3])
local TU, CY, AM = hex("0A0F2A"), hex("21C9FF"), hex("FFB021")
local WHITE = hex("FFFFFF")
local PAGE = { hex("05070F"), hex("F3F6FF"), hex("070D2E") }
local DOG_LINE = { hex("FFB52E"), hex("010104"), WHITE }
local HERO_LINE = { hex("8FF0FF"), hex("010104"), WHITE }
local SHARDS = { WHITE, hex("38C8FF"), hex("FFB52E"), hex("2F5FE0") }
local LETTERS: { [string]: number } = { B = 0.47, A = 0.5, M = 0.63, ["!"] = 0.27 } -- ширина букв Bangers в долях размера
local BOLTS = {
	{ 2.75, 430, 0, AM },
	{ 3.75, 400, 5, AM },
	{ -2.2, 330, 2, AM },
	{ -0.55, 420, 1, CY },
	{ 0.6, 400, 7, CY },
	{ 1.55, 280, 3, CY },
}

local function clamp(x: number): number
	return math.clamp(x, 0, 1)
end
local function lerp(a: number, b: number, k: number): number
	return a + (b - a) * k
end
local function sm(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end
local function h1(i: number): number
	local x = math.sin(i * 127.1 + 11.7) * 43758.5453
	return x - math.floor(x)
end

-- ── листы: ImageLabel берутся из запаса по порядку, лишние к концу кадра спрятаны ───────────────────────────────────
type Sheet = { root: GuiObject, list: { ImageLabel }, n: number, k: number, was: number }
local function sheet(root: GuiObject): Sheet
	return { root = root, list = {}, n = 0, k = 1, was = 0 }
end

type Pic = {
	roll: number?,
	o: number?,
	at: Vector2?, -- кусок картинки 1024 × 1024: угол и размер
	size: Vector2?,
}

-- Картинка: центр x, y и размер w × h — в точках холста от середины кадра.
local function pic(to: Sheet, tex: string, c: Color3, x: number, y: number, w: number, h: number, more: Pic?)
	local o = more and more.o or 1
	if o <= 0.01 or w <= 0.5 or h <= 0.5 then
		return
	end
	to.n += 1
	local image = to.list[to.n]
	if not image then
		image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.BorderSizePixel = 0
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.ZIndex = to.n
		image.Parent = to.root
		to.list[to.n] = image
	end
	local k = to.k
	image.Visible = true
	image.Image = Fx.Textures[tex]
	image.ImageColor3 = c
	image.ImageTransparency = 1 - math.min(1, o)
	image.Position = UDim2.new(0.5, x * k, 0.5, y * k)
	image.Size = UDim2.fromOffset(w * k, h * k)
	image.Rotation = math.deg(more and more.roll or 0)
	image.ImageRectOffset = more and more.at or Vector2.zero
	image.ImageRectSize = more and more.size or Vector2.zero
end

local function done(to: Sheet)
	for i = to.n + 1, to.was do
		to.list[i].Visible = false
	end
	to.was, to.n = to.n, 0
end

-- Четвертинка, повёрнутая четыре раза вокруг своего угла: r — радиус.
local function four(to: Sheet, tex: string, c: Color3, p: Vector2, r: number, roll: number, o: number?)
	for q = 0, 3 do
		local a = roll + q * math.pi / 2
		local cos, sin = math.cos(a), math.sin(a)
		local half = r / 2
		pic(to, tex, c, p.X + (cos - sin) * half, p.Y + (sin + cos) * half, r + 1, r + 1, { roll = a, o = o })
	end
end

-- Молния из корня p: контур и сердцевина; g — выросшая доля.
local function bolt(to: Sheet, p: Vector2, a: number, len: number, cell: number, g: number, edge: Color3, core: Color3)
	local h = len * 0.5
	local flip = bit32.band(cell, 4) ~= 0
	local row = bit32.band(cell, 3)
	local cut = clamp(g)
	local mid = len * cut / 2
	for i = 0, 1 do
		pic(
			to,
			"InkBolts",
			if i == 0 then edge else core,
			p.X + math.cos(a) * mid,
			p.Y + math.sin(a) * mid,
			len * cut,
			h,
			{
				roll = a,
				at = Vector2.new(i * 512, row * 256 + (if flip then 256 else 0)),
				size = Vector2.new(512 * cut, if flip then -256 else 256),
			}
		)
	end
end

-- Клетка листа туши: 0 — звезда, 1 — брызги, 2 — кольцо.
local function tush(to: Sheet, cell: number, c: Color3, p: Vector2, z: number, roll: number, o: number?)
	pic(to, "InkMarks", c, p.X, p.Y, z, z, {
		roll = roll,
		o = o,
		at = Vector2.new(cell % 2 * 512, cell // 2 * 512),
		size = Vector2.new(512, 512),
	})
end
local function star(to: Sheet, p: Vector2, z: number, roll: number, c: Color3, edge: Color3)
	tush(to, 0, edge, p, z * 1.22, roll)
	tush(to, 0, c, p, z, roll)
end
-- Один из четырёх штрихов правой нижней клетки.
local function dash(
	to: Sheet,
	q: number,
	c: Color3,
	x: number,
	y: number,
	w: number,
	h: number,
	roll: number,
	o: number?
)
	pic(to, "InkMarks", c, x, y, w, h, {
		roll = roll,
		o = o,
		at = Vector2.new(512, 512 + q % 4 * 128),
		size = Vector2.new(512, 128),
	})
end

-- ── сборка ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local function board(folder: Instance, name: string): (BasePart, SurfaceGui, Frame, Frame)
	local part = Instance.new("Part")
	part.Name = name
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Size = Vector3.new(1, 1, 0.05)
	part.CFrame = HIDDEN
	part.Parent = folder
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Back -- к камере
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.LightInfluence = 0
	gui.MaxDistance = 1000
	gui.ClipsDescendants = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Enabled = false
	gui.Parent = part
	local page = Instance.new("Frame")
	page.Name = "Page"
	page.BorderSizePixel = 0
	page.BackgroundTransparency = 1
	page.Size = UDim2.fromScale(1, 1)
	page.ZIndex = 0
	page.Parent = gui
	local root = Instance.new("Frame")
	root.Name = "Root"
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	root.Parent = gui
	return part, gui, page, root
end

local function highlight(folder: Instance, adornee: Instance): Highlight
	local line = Instance.new("Highlight")
	line.FillTransparency = 1
	line.OutlineTransparency = 0
	line.DepthMode = Enum.HighlightDepthMode.Occluded
	line.Enabled = false
	line.Adornee = adornee
	line.Parent = folder
	return line
end

function BossFightComic.New(context: any): any
	local folder: Instance = context.folder
	local low = context.low
	local self: any = setmetatable({
		draw = context.draw,
		low = low,
		feet = context.feet,
		state = context.state,
		dogs = {},
		on = false,
	}, BossFightComic)
	self.backPart, self.backGui, self.page, self.backRoot = board(folder, "InkBack")
	self.midPart, self.midGui, _, self.midRoot = board(folder, "InkMiddle")
	self.back, self.mid = sheet(self.backRoot), sheet(self.midRoot)
	-- углы с водой: у левой и у правой стены. Рисунок не доходит до края доски на RIM точек: край самой доски Roblox рисует
	-- тёмной линией
	self.corners = {}
	for side = 1, 2 do
		local part, gui, page, root = board(folder, "InkCorner" .. side)
		page.Position = UDim2.fromOffset(RIM, RIM)
		page.Size = UDim2.new(1, -2 * RIM, 1, -2 * RIM)
		page.ClipsDescendants = true
		root.Parent = page
		self.corners[side] = { part = part, gui = gui, page = page, root = root, sheet = sheet(root) }
	end

	-- три перекрашенных пса: текстуры в кадре не меняются
	local pieces = context.state.pieces
	for i, look in Body.Comic do
		local model = Instance.new("Model")
		model.Name = "InkDog" .. i
		local own = {}
		for q, piece in pieces do
			local copy = piece.part:Clone()
			for _, d in copy:GetChildren() do
				if not d:IsA("SpecialMesh") then
					d:Destroy()
				end
			end
			if copy:IsA("MeshPart") then
				copy.TextureID = look[Body.Rig.Parts[piece.joint].map]
				copy.Color = WHITE
			end
			copy.Material = Enum.Material.SmoothPlastic
			copy.CastShadow = false
			copy.CFrame = HIDDEN
			copy.Parent = model
			own[q] = copy
		end
		model.Parent = folder
		self.dogs[i] = { model = model, parts = own, frames = {}, size = 1, shown = false }
	end
	self.original = {}
	for q, piece in pieces do
		self.original[q] = piece.part
	end
	self.hiddenFrames = table.create(#pieces, HIDDEN)

	local lines = Instance.new("Folder")
	lines.Name = "InkLines"
	lines.Parent = folder
	self.dogLine = highlight(lines, self.dogs[1].model)
	self.heroLine = highlight(lines, context.state.hero.model)

	-- зажмуренные глаза пса: «> <»
	self.squint = {}
	for _, s in { 1, -1 } do
		for _, k in { 1, -1 } do
			local bar = Instance.new("Part")
			bar.Name = "InkEye"
			bar.Material = Enum.Material.SmoothPlastic
			bar.Color = hex("FFB62E")
			bar.Anchored = true
			bar.CanCollide = false
			bar.CanQuery = false
			bar.CanTouch = false
			bar.CastShadow = false
			bar.CFrame = HIDDEN
			bar.Parent = folder
			table.insert(self.squint, {
				part = bar,
				at = CFrame.new((Body.Squint.at * Vector3.new(s, 1, 1) + Vector3.new(0, k * Body.Squint.apart, 0)) * S)
					* CFrame.Angles(0, s * Body.Squint.yaw, 0)
					* CFrame.Angles(0, 0, s * k * Body.Squint.roll),
			})
		end
	end
	-- пол под низом щита
	local floor = Instance.new("Part")
	floor.Name = "InkFloor"
	floor.Material = Enum.Material.SmoothPlastic
	floor.Color = PAGE[3]
	floor.Size = Vector3.new(120, 0.1, 60)
	floor.Anchored = true
	floor.CanCollide = false
	floor.CanQuery = false
	floor.CanTouch = false
	floor.CastShadow = false
	floor.CFrame = HIDDEN
	floor.Parent = folder
	self.floor = floor

	-- Картинку Roblox готовит, когда она первый раз видна: в быстрой смене рисунков карты пса выходили мылом, а дыра на
	-- выходе не успевала появиться совсем. Двенадцать секунд до комикса все они лежат на экране в полный размер, почти
	-- прозрачные; карты дыры — ещё и на третьем, тёмном рисунке.
	local warm = Instance.new("ScreenGui")
	warm.Name = "BossFightWarm"
	warm.IgnoreGuiInset = true
	warm.ResetOnSpawn = false
	warm.DisplayOrder = -2
	warm.Enabled = false
	local function keep(id: string): ImageLabel
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.ImageTransparency = 0.996
		image.Image = id
		image.Size = UDim2.fromOffset(1024, 1024)
		image.Parent = warm
		return image
	end
	self.warm, self.early = warm, {}
	for _, look in Body.Comic do
		for _, id in look do
			table.insert(self.early, keep(id))
		end
	end
	for _, name in { "InkRush", "InkBurst", "InkDots", "InkBolts", "InkMarks", "InkBlot" } do
		table.insert(self.early, keep(Fx.Textures[name]))
	end
	keep(Fx.Textures.InkHole)
	warm.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	-- поверх всего: слово, капли, искры
	local screen = Instance.new("ScreenGui")
	screen.Name = "BossFightInk"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.AutoLocalize = false
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.DisplayOrder = -1
	screen.Enabled = false
	local root = Instance.new("Frame")
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	root.Parent = screen
	screen.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	self.screen, self.front = screen, sheet(root)
	self.word = {}
	local word = Instance.new("Frame")
	word.BackgroundTransparency = 1
	word.Size = UDim2.fromScale(1, 1)
	word.ZIndex = 1000
	word.Visible = false
	word.Parent = root
	self.wordRoot = word
	local text = Fx.ComicLook.Word
	for i = 1, #text do
		local letter = string.sub(text, i, i)
		local scales = {}
		local function label(c: Color3, edge: Color3, layer: number): (TextLabel, UIStroke)
			local own = Instance.new("TextLabel")
			own.BackgroundTransparency = 1
			own.AnchorPoint = Vector2.new(0.5, 0.5)
			own.FontFace = UITokens.Fonts.Comic
			own.Text = letter
			own.TextColor3 = c
			own.ZIndex = layer * 10 + i
			own.TextSize = LETTER -- крупнее 100 Roblox не рисует: дальше растит UIScale
			own.Size = UDim2.fromOffset(LETTER * 1.4, LETTER * 1.4)
			own.Parent = word
			local stroke = Instance.new("UIStroke")
			stroke.Color = edge
			stroke.LineJoinMode = Enum.LineJoinMode.Round
			stroke.Thickness = LETTER * (if layer == 1 then 0.17 else 0.1)
			stroke.Parent = own
			local scale = Instance.new("UIScale")
			scale.Parent = own
			table.insert(scales, scale)
			return own, stroke
		end
		local under, wide = label(WHITE, WHITE, 1)
		local mid = label(TU, TU, 2)
		local top, none = label(Fx.ComicLook.WordColor, TU, 3)
		none:Destroy()
		table.insert(self.word, {
			labels = { under, mid, top },
			wide = wide,
			scales = scales,
			w = LETTERS[letter] or 0.5,
		})
	end
	return self
end

-- ── точка сцены → холст (от середины кадра) ─────────────────────────────────────────────────────────────────────────
local function onPage(self: any, p: Vector3): Vector2
	local at = self.cam:PointToObjectSpace(p)
	local deep = math.max(0.5, -at.Z)
	local k = HALF / (deep * self.tan)
	return Vector2.new(at.X * k, -at.Y * k)
end

local function stand(self: any, part: BasePart, gui: SurfaceGui, far: number)
	local high = 2 * far * self.tan * EDGE
	part.Size = Vector3.new(high * self.wide, high, 0.05)
	part.CFrame = CFrame.new(self.feet) * self.cam * CFrame.new(0, 0, -far)
	gui.CanvasSize = Vector2.new(math.round(2 * HALF * EDGE * self.wide), math.round(2 * HALF * EDGE))
	gui.Enabled = true
end

-- ── фон рисунка: на лист to и цветом листа — на page ────────────────────────────────────────────────────────────────
local function backdrop(self: any, to: Sheet, page: Frame, ink: number, L: Vector2, hit: Vector2)
	local t, w = self.t, self.w
	local b = math.floor(t * FPS)
	local j = ({ 0, 0.013, -0.011 })[b % 3 + 1]
	local z = ({ 1, 1.02, 0.985 })[b % 3 + 1]
	local from = INK[ink]
	local u, d, l = clamp((t - from) / (INK[ink + 1] - from)), t - from, t - HIT
	page.BackgroundColor3 = PAGE[ink]
	page.BackgroundTransparency = 0
	if ink == 1 then
		-- тьма, вокруг Ловибума рваный ореол
		four(to, "InkRush", hex("0B1330"), L, 1250 * z, 0.3 + j - 0.05 * d)
		local g = 0.55 + 0.45 * sm(u * 1.3)
		four(to, "InkBurst", hex("0C1D55"), L, 620 * g * z, j + 0.06 * d)
		four(to, "InkBurst", hex("1440A8"), L, 380 * g * z, 0.7 - j - 0.08 * d)
		four(to, "InkBurst", hex("1FA6E8"), L, 215 * g * z, 1.3 + j + 0.1 * d)
		-- штрихи со всего кадра стягиваются к Ловибуму
		for q = 0, if self.low then 13 else 33 do
			local v = (w * 0.85 + h1(q)) % 1
			local a = h1(q + 50) * 6.283 + 0.15 * w
			local r = lerp(760, 120, v ^ 0.8)
			local s = math.sin(math.pi * v)
			dash(
				to,
				q,
				if q % 5 == 0 then hex("5FE0FF") else hex("E9F7FF"),
				L.X + math.cos(a) * r,
				L.Y + math.sin(a) * r,
				(90 + 190 * h1(q + 9)) * s,
				(26 + 40 * h1(q + 20)) * s,
				a + math.pi
			)
		end
	elseif ink == 2 then
		local e = if l > 0 then 1 - 0.9 * math.exp(-l * 10) + 0.05 * l else 0
		four(to, "InkDots", hex("C3D4FF"), hit, 620, 0.2)
		four(to, "InkRush", hex("A9C0FF"), hit, 860 * z, 0.42 - j - 0.03 * d)
		four(to, "InkRush", TU, hit, 800 * z * (1 + 0.12 * e), 0.1 + j + 0.04 * d)
		if e > 0 then
			four(to, "InkBurst", TU, hit, 470 * e * z, 0.5 + j)
			four(to, "InkBurst", hex("FFB52E"), hit + Vector2.new(-40, -20), 440 * e * z, 0.9 + j)
			four(to, "InkBurst", hex("25C8FF"), hit + Vector2.new(30, 14), 380 * e * z, 0.2 - j)
			four(to, "InkBurst", WHITE, hit, 270 * e * z, 1.2 + j)
		end
	else
		local e = 0.62 + 0.38 * (1 - math.exp(-d * 2.2)) + 0.05 * d
		four(to, "InkBurst", hex("10268F"), hit, 1060 * e * z, 0.3 + j + 0.03 * d)
		four(to, "InkBurst", hex("1B5FE0"), hit, 780 * e * z, 1 - j - 0.03 * d)
		four(to, "InkDots", hex("4FA0FF"), hit, 660 * e, 0.35)
		four(to, "InkBurst", hex("FF9D1E"), hit + Vector2.new(-130 * e, -30), 520 * e * z, 0.6 + j + 0.05 * d)
		four(to, "InkBurst", hex("2CC4FF"), hit + Vector2.new(30, 14), 500 * e * z, 0.1 - j + 0.05 * d)
		four(to, "InkBurst", WHITE, hit, 290 * e * z, 1.35 + j - 0.05 * d)
	end
	if ink == 1 or l <= 0 then
		return
	end
	-- кольца кистью и молнии от удара
	local dark = ink == 2
	for q = 0, 1 do
		local v = l * 0.5 - q * 0.32
		if v > 0 and v <= 0.9 then
			tush(to, 2, if dark then TU else WHITE, hit, 160 + 1150 * v, q * 2 + 0.2 * l, clamp((0.9 - v) * 4))
		end
	end
	local g = clamp(l / 0.5)
	for q, own in BOLTS :: { any } do
		local i = q - 1
		bolt(
			to,
			hit,
			own[1] + 0.05 * math.sin(b * 1.9 + i),
			own[2] * (if dark then 1 else 1.25) * (1 + 0.03 * math.sin(b * 2.3 + i)),
			own[3],
			sm(g * 1.2 - i * 0.03),
			own[4],
			if dark then TU else WHITE
		)
	end
end

-- ── углы с водой ────────────────────────────────────────────────────────────────────────────────────────────────────
-- Вода за стенами каньона ближе щита и лезет поверх рисунка в нижних углах. Щит к бойцам не придвинуть: сразу перед ним хвост
-- пса. Поэтому перед водой у каждой стены стоит маленькая доска с тем же куском фона; одна на обе стены закрыла бы пса. Где
-- вода в кадре — по сетке лучей GX × GY.
local GX, GY = 24, 12
type Seen = { i0: number, i1: number, j0: number, j1: number, near: number }
local function dry(self: any)
	for _, own in self.corners do
		own.gui.Enabled = false
		own.part.CFrame = HIDDEN
	end
end
local function corners(self: any, far: any, ink: number, L: Vector2, hit: Vector2)
	local cam, eye, wall = self.cam, self.feet + self.cam.Position, Fx.ComicLook.Water
	local high = self.tan * EDGE
	local seen: { [number]: Seen } = {}
	for i = 0, GX do
		for j = 0, GY do
			local ray =
				cam:VectorToWorldSpace(Vector3.new((2 * i / GX - 1) * high * self.wide, (1 - 2 * j / GY) * high, -1))
			local out = math.abs(ray.X)
			local d = if out > 1e-3 then (wall.X - eye.X * math.sign(ray.X)) / out else math.huge
			-- за стеной луч: сразу под водой или опустится в неё до щита
			if d < far.board and eye.Y + ray.Y * d > wall.Y then
				d = if ray.Y < -1e-3 then (wall.Y - eye.Y) / ray.Y else math.huge
			end
			if d < far.board then
				local side = if ray.X < 0 then 1 else 2
				local s = seen[side]
				if s then
					s.i0, s.i1, s.near = math.min(s.i0, i), math.max(s.i1, i), math.min(s.near, d)
					s.j0, s.j1 = math.min(s.j0, j), math.max(s.j1, j)
				else
					seen[side] = { i0 = i, i1 = i, j0 = j, j1 = j, near = d }
				end
			end
		end
	end
	local w, h = math.round(2 * HALF * EDGE * self.wide), math.round(2 * HALF * EDGE)
	for side, own in self.corners do
		local s = seen[side]
		if not s then
			own.gui.Enabled = false
			own.part.CFrame = HIDDEN
			continue
		end
		-- кусок холста щита в точках, с запасом в две клетки
		local x0, x1 = math.round(math.max(s.i0 - 2, 0) * w / GX), math.round(math.min(s.i1 + 2, GX) * w / GX)
		local y0, y1 = math.round(math.max(s.j0 - 2, 0) * h / GY), math.round(math.min(s.j1 + 2, GY) * h / GY)
		local deep = math.max(s.near - 1, far.middle + 0.2)
		local k = 2 * deep * high / h -- стадов в точке
		own.part.Size = Vector3.new((x1 - x0) * k, (y1 - y0) * k, 0.05)
		own.part.CFrame = CFrame.new(self.feet)
			* cam
			* CFrame.new(((x0 + x1) / 2 - w / 2) * k, (h / 2 - (y0 + y1) / 2) * k, -deep)
		own.gui.CanvasSize = Vector2.new(x1 - x0, y1 - y0)
		own.gui.Enabled = true
		own.root.Size = UDim2.fromOffset(w, h)
		own.root.Position = UDim2.fromOffset(-x0 - RIM, -y0 - RIM)
		backdrop(self, own.sheet, own.page, ink, L, hit)
		done(own.sheet)
	end
end

-- ── между псом и героем ─────────────────────────────────────────────────────────────────────────────────────────────
local function middle(self: any, ink: number, hit: Vector2)
	local t = self.t
	local l = t - HIT
	if ink > 1 and l > 0 then
		local b = math.floor(t * FPS)
		tush(self.mid, 1, if ink == 2 then TU else WHITE, hit, 280 + 420 * (1 - math.exp(-l * 1.4)), 0.3 + 0.1 * l)
		star(
			self.mid,
			hit,
			210 * (1 + 0.5 * math.exp(-l * 7)) * (1 + 0.05 * math.sin(b * 2.1)),
			0.35 * t,
			WHITE,
			if ink == 2 then TU else CY
		)
	end
	-- мазок руки
	local fade = if l > 0 then clamp(1 - l / 0.35) else 1
	if ink == 2 and fade > 0 then
		local points = {}
		for q = 10, 0, -1 do
			table.insert(points, (Clip.Pose(t - q * 0.05).ball * CFrame.new(0, 1.2, 0)).Position)
		end
		local px = 2 * math.max(1, (points[#points] - self.cam.Position).Magnitude) * self.tan / 540
		for i, own in { { 62, TU }, { 50, CY }, { 26, WHITE } } :: { any } do
			self.draw:Ribbon(
				"Solid",
				points,
				function(u)
					return own[1] * px * u * fade
				end,
				own[2],
				function()
					return 1
				end,
				false,
				-3 + i * 0.2
			)
		end
	end
end

-- ── перед бойцами ───────────────────────────────────────────────────────────────────────────────────────────────────
local function front(self: any, ink: number, frame: any, L: Vector2)
	local to, t, w = self.front, self.t, self.w
	local look = frame.pose.look
	local eye = self.cam.Position
	-- капли висят и плывут
	for q = 0, if self.low then 9 else 19 do
		local p = look
			+ Vector3.new(
				(h1(q) - 0.5) * 34,
				-13 + (h1(q + 70) * 26 - w * (5 + 3 * h1(q + 30))) % 26,
				(h1(q + 140) - 0.5) * 34
			)
		local d = (p - eye).Magnitude
		if d >= 9 and (p - eye):Dot(look - eye) > 0 then
			local at = onPage(self, p)
			local r = math.min(5, HALF / d / self.tan * (0.07 + 0.07 * h1(q + 200)))
			pic(to, "Rain", if ink == 1 then hex("0C1D55") else TU, at.X, at.Y - r * 2.2, r * 5, r * 13)
			pic(to, "Rain", if ink == 1 then hex("BFF2FF") else WHITE, at.X, at.Y - r * 2, r * 3, r * 9)
		end
	end
	if ink ~= 1 then
		return
	end
	local b = math.floor(t * FPS)
	local u = clamp((t - INK[1]) / (INK[2] - INK[1]))
	for q = 0, 4 do
		local k = math.floor(b * 0.5 + q * 0.4)
		bolt(
			to,
			L,
			q * 1.257 + 0.8 * h1(k + q * 9) + 0.2,
			(70 + 130 * u) * (0.7 + 0.6 * h1(q + k)),
			(q + k) % 8,
			0.55 + 0.45 * h1(k * 3 + q),
			CY,
			WHITE
		)
	end
	star(to, L, (70 + 60 * u) * (1 + 0.06 * math.sin(b * 2.1)), 0.2 * t, WHITE, CY)
	-- злая искра в глазу пса
	local e = onPage(self, self:Pushed(frame.dog.Head * (Body.Spark * S)))
	local z = 1 + 0.12 * math.sin(b * 1.7)
	dash(to, 1, AM, e.X, e.Y, 150 * z, 22, -0.35)
	star(to, e, 46 * z, 0.3 - 0.15 * t, hex("FFF3D0"), AM)
end

-- Слово: выскакивает с отскоком; plain — «меньше вспышек»: сразу на месте и без белой обводки.
local function word(self: any, plain: boolean)
	local t = self.t - HIT - 0.04
	local on = t > 0 and self.t < INK[3]
	self.wordRoot.Visible = on
	if not on then
		return
	end
	local K = self.scale
	local size = Fx.ComicLook.WordSize
	local k = if plain then 1 else 1 - math.exp(-t * 13) * math.cos(t * 21)
	local roll = Fx.ComicLook.WordRoll
	local n, all = #self.word, 0
	for _, own in self.word do
		all += own.w * size + 2
	end
	local x = HALF * self.wide - 208
	local y = math.max(102, UITokens.Hud.TopBar / K + size * 0.55) - HALF
	local at = -all / 2
	for i, own in self.word do
		local w = own.w * size + 2
		local even = i % 2 == 0
		local ox, oy = (at + w / 2) * k, (if even then -0.05 else 0.05) * size * k
		at += w
		local v = (1 + 0.1 * math.sin((i - 1) / math.max(1, n - 1) * math.pi)) * k * size * K
		for _, label in own.labels do
			label.Position = UDim2.new(
				0.5,
				(x + ox * math.cos(roll) - oy * math.sin(roll)) * K,
				0.5,
				(y + ox * math.sin(roll) + oy * math.cos(roll)) * K
			)
			label.Rotation = math.deg(roll + (if even then 0.06 else -0.06))
		end
		own.wide.Enabled = not plain
		for _, scale in own.scales do
			scale.Scale = math.max(0.01, v / LETTER)
		end
	end
end

-- ── пёс ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Точка пса, отодвинутая от камеры: на экране — там же.
function BossFightComic.Pushed(self: any, p: Vector3): Vector3
	local eye = self.cam.Position
	return eye + (p - eye) * self.push
end

local function placeDog(self: any, frame: any, parts: { BasePart }, own: any?)
	local size = frame.pose.size
	local push = self.push
	local origin = CFrame.new(self.feet)
	local resize = if own then math.abs(own.size - size * push) > 0.002 else true
	local frames = if own then own.frames else {}
	for q, piece in self.state.pieces do
		if resize then
			parts[q].Size = piece.size * size * push
		end
		local joint = frame.dog[piece.joint]
		if joint then
			local at = joint * (piece.offset.Rotation + piece.offset.Position * size)
			frames[q] = origin * (at.Rotation + self:Pushed(at.Position))
		else
			frames[q] = HIDDEN
		end
	end
	if own then
		own.size, own.shown = size * push, true
	end
	workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
end

-- Вода у стен протыкает щит и не прячется: в рисунке она цвета его фона, а углы с ней закрывают corners.
local WATER = { "WaterColor", "WaterTransparency", "WaterReflectance", "WaterWaveSize" }
local function water(self: any, page: Color3?)
	local terrain = workspace.Terrain :: any
	if page then
		if not self.water then
			self.water = {}
			for _, key in WATER do
				self.water[key] = terrain[key]
			end
			terrain.WaterTransparency, terrain.WaterReflectance, terrain.WaterWaveSize = 0, 0, 0
		end
		terrain.WaterColor = page
	elseif self.water then
		for key, value in self.water do
			terrain[key] = value
		end
		self.water = nil
	end
end

local function hideDogs(self: any, but: number?)
	for i, own in self.dogs do
		if own.shown and i ~= but then
			own.shown = false
			workspace:BulkMoveTo(own.parts, self.hiddenFrames, Enum.BulkMoveMode.FireCFrameChanged)
		end
	end
end

local function lines(self: any, ink: number, painted: boolean)
	self.dogLine.Enabled, self.heroLine.Enabled = painted, painted
	if painted then
		self.dogLine.Adornee = self.dogs[ink].model
		self.dogLine.OutlineColor = DOG_LINE[ink]
		self.heroLine.OutlineColor = HERO_LINE[ink]
	end
end

local function rest(self: any)
	if not self.on then
		return
	end
	self.on = false
	water(self, nil)
	self.backGui.Enabled, self.midGui.Enabled, self.screen.Enabled = false, false, false
	self.backPart.CFrame, self.midPart.CFrame, self.floor.CFrame = HIDDEN, HIDDEN, HIDDEN
	dry(self)
	hideDogs(self)
	lines(self, 1, false)
	for _, bar in self.squint do
		bar.part.CFrame = HIDDEN
	end
	-- обычному псу — обычный размер
	if self.push ~= 1 then
		for _, piece in self.state.pieces do
			piece.part.Size = piece.size * self.state.size
		end
		self.push = 1
	end
end

function BossFightComic.Destroy(self: any)
	pcall(rest, self)
	self.screen:Destroy()
	self.warm:Destroy()
end

function BossFightComic.Step(self: any, frame: any)
	local t = frame.t
	local early = t > INK[1] - 12 and t < INK[2]
	self.warm.Enabled = not frame.plain and (early or t >= INK[3] and t < INK[4])
	if self.warm.Enabled and self.earlyOn ~= early then
		self.earlyOn = early
		for _, image in self.early do
			image.Visible = early
		end
	end
	local plain = frame.plain and t >= INK[1] and t < INK[4]
	local leaving = not frame.plain and t >= INK[4] and t < INK[4] + LEAVE
	if frame.ink == 0 and not plain and not leaving then
		rest(self)
		return
	end
	self.on = true
	self.t, self.w = t, frame.clock
	self.cam = frame.cam
	self.tan = math.tan(math.rad(frame.fov / 2))
	local view = workspace.CurrentCamera.ViewportSize
	self.wide = if view.Y > 0 then view.X / view.Y else 16 / 9
	self.scale = view.Y / (2 * HALF)
	self.front.k = self.scale
	local ink = frame.ink
	local far = Clip.Fx("Comic", t) or { push = 1, board = 50, middle = 16, floor = 99, floorWide = 99 }
	self.push = if ink > 0 then far.push else 1
	local L = onPage(self, (frame.ball * CFrame.new(0, 1.5 * frame.pose.ballScale, 0)).Position)
	local hit = onPage(self, H)
	self.screen.Enabled = ink > 0 or plain
	word(self, plain)
	if plain then
		-- «меньше вспышек»: обычная ночь, вокруг удара — одно кольцо
		local l = t - HIT
		if l > 0 and t < INK[3] then
			self.draw:Card(
				"Shock",
				{ p = H, w = 6 + 24 * (1 - math.exp(-l * 3)), c = CY, o = 0.3 * clamp(1 - l / 0.85), add = true }
			)
		end
		done(self.front)
		return
	end
	stand(self, self.backPart, self.backGui, far.board)
	if leaving then
		-- выход: в щите растёт дыра, мир за ним уже обычный
		local u = (t - INK[4]) / LEAVE
		local z = 1200 * 6.5 ^ (0.6 * u * u + 0.4 * u)
		self.page.BackgroundTransparency = 1
		-- снизу вверх: у белого дыра меньше всех, у тёмного — больше
		four(self.back, "InkHole", WHITE, L, z * 0.9, 0.5)
		four(self.back, "InkHole", hex("2CC4FF"), L, z * 0.97, 0.1)
		four(self.back, "InkHole", hex("1B5FE0"), L, z * 1.12, 0.7)
		four(self.back, "InkHole", PAGE[3], L, z * 1.5, 0.3)
		done(self.back)
		done(self.mid)
		done(self.front)
		self.midGui.Enabled = false
		self.floor.CFrame = HIDDEN
		dry(self)
		hideDogs(self)
		lines(self, 1, false)
		for _, bar in self.squint do
			bar.part.CFrame = HIDDEN
		end
		return
	end
	stand(self, self.midPart, self.midGui, far.middle)
	-- бойцы: первые доли секунды обычные, потом перекрашены
	local painted = frame.flat
	if painted then
		water(self, PAGE[ink])
		workspace:BulkMoveTo(self.original, self.hiddenFrames, Enum.BulkMoveMode.FireCFrameChanged)
		hideDogs(self, ink)
		placeDog(self, frame, self.dogs[ink].parts, self.dogs[ink])
	else
		placeDog(self, frame, self.original, nil)
	end
	lines(self, ink, painted)
	local shut = painted and frame.pose.lid > 0.4
	for _, bar in self.squint do
		if shut then
			local at = frame.dog.Head * bar.at
			bar.part.Size = Body.Squint.size * S * self.push
			bar.part.CFrame = CFrame.new(self.feet) * (at.Rotation + self:Pushed(at.Position))
		else
			bar.part.CFrame = HIDDEN
		end
	end
	-- фон: на входе — кляксы из Ловибума, закрыли экран — рисунок
	local u = (t - INK[1]) / ENTER
	if u < 0.5 then
		local z = 160 + 3900 * math.max(0, u) ^ 1.7
		self.page.BackgroundTransparency = 1
		pic(self.back, "InkBlot", CY, L.X, L.Y, z * 1.17 + 30, z * 1.17 + 30, { roll = 0.35 })
		pic(self.back, "InkBlot", WHITE, L.X, L.Y, z * 1.06 + 14, z * 1.06 + 14, { roll = 0.5 })
		pic(self.back, "InkBlot", PAGE[1], L.X, L.Y, z, z, { roll = 0.5 })
	else
		backdrop(self, self.back, self.page, ink, L, hit)
		corners(self, far, ink, L, hit)
	end
	middle(self, ink, hit)
	if painted then
		front(self, ink, frame, L)
	end
	-- низ щита уходит под пол: полоса его цвета
	if painted and math.min(far.floor, far.floorWide) < far.board + 1 then
		local flat = Vector3.new(self.cam.LookVector.X, 0, self.cam.LookVector.Z).Unit
		local at = Vector3.new(self.cam.Position.X, 0.3, self.cam.Position.Z) + flat * far.board
		self.floor.CFrame = CFrame.new(self.feet) * CFrame.lookAt(at, at + flat)
	else
		self.floor.CFrame = HIDDEN
	end
	if ink == 3 then
		-- осколки медленно летят от удара
		local e = 1 - math.exp(-(t - INK[3]) * 0.55)
		for q = 0, if self.low then 9 else 25 do
			local a = h1(q + 5) * 6.283
			local r = 4 + (8 + 13 * h1(q + 45)) * e
			local z = 0.45 + 0.9 * h1(q + 65) ^ 2
			local p = H
				+ Vector3.new(math.cos(a) * r - 5 * h1(q + 9), (h1(q + 25) - 0.4) * 2 * r * 0.8, math.sin(a) * r)
			self.draw:Cube(
				"ink" .. q,
				CFrame.new(p) * CFrame.Angles(a + self.w * 1.6, q + self.w, a * 2),
				Vector3.one * z,
				SHARDS[q % 4 + 1]
			)
		end
	end
	done(self.back)
	done(self.mid)
	done(self.front)
end

return BossFightComic
