-- Музей Б «Двор» (D101): собирает здание по Config/MuseumSet — корпус из деталей Part (столкновения, LegoSquaresSoft),
-- отделку мешами набора World/MuseumBKit (без столкновений), пандусы (левый — полый, под ним лестница в хранилище; пока
-- оно закрыто, GameConfig.Museum.Vault.Closed, — в двери глухая стенка),
-- хранилище под задним корпусом (пол, стены, ступени, пульты, свет), люстры, прожекторы, фонари, кадки, скамейки,
-- табличку «Музей монстров» с именем владельца и каменные статуи у крыльца (Цератопс-пагода и Цветущий кирин цвета стен с
-- тёмной обводкой Highlight, D113). Места музея — отдельно (DressPlace): пустое и закрытое — постамент Обычного, занятое —
-- постамент по редкости особи, верх по теме монстра, полоса редкости; главный пьедестал — верх по теме, без темы и
-- пустой — бархат. Место гуляющего монстра — загон (D123, Shared/PenRules): пол — сама деталь места, здесь — бортики
-- цвета редкости. Золото — гладкий Metal (Foil вблизи рябит, владелец 2026-12-11), у люстр — Foil.
-- Тумба Легендарного у входа (D117 п. 2–4, только если есть Layout.Plinth): камень с золотым поясом сбоку от крыльца,
-- место — у каждого участка своё (RoofSlots.PlinthX), спереди вывеска с именем хозяина (музей свободен — «MONSTER
-- MUSEUM»); на тумбе — статуя этой стороны крыльца, а где тумба дальше каменного постамента, — вторая такая же.
-- ShowPlinthStatue прячет её, пока на тумбе живой монстр. Board — отдельная доска с надписью в том же виде.
-- Меши грузятся один раз (AssetService) и дальше клонируются. Монстров сюда не ставит: экспонаты — MuseumService.
-- Зависит от AssetService, Config/GameConfig, Config/MuseumSet, Config/UITokens, Shared/PenRules, Shared/RoofSlots, World/MuseumBKit,
-- Util/ItemFactory (статуи).

local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MuseumBKit = require(ServerScriptService.Server.World.MuseumBKit)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local PenRules = require(ReplicatedStorage.Shared.PenRules)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local UITokens = require(ReplicatedStorage.Shared.Config.UITokens)

local L = MuseumSet.Layout -- раскладка музея по набору (D117)
local F, F2 = L.Size.Floor, L.Size.Floor2

local function hex(code: string): Color3
	return Color3.fromHex(code)
end

-- Палитра — тёплый песок по картинке владельца (замер ref_muzey.jpg, отчёт 2026-12-11_1515_d101_muzey_b_otdelka2).
local ROLE = {
	Floor = hex("DDC6A0"),
	Porch = hex("A88A62"),
	Wall = hex("CFAE7E"),
	Pillar = hex("EBDAB6"),
	Slab = hex("D9C29C"),
	Roof = hex("B4643E"),
	Platform = hex("D8BC8C"),
	Step = hex("EBDAB6"),
	Ramp = hex("D8BC8C"),
	VaultFloor = hex("8D6D4D"),
	VaultWall = hex("BB966B"),
	Desk = hex("5D3A26"),
}
for role, color in L.Colors do
	ROLE[role] = color
end
local GOLD = Color3.fromRGB(236, 178, 58)
local STATUE = hex("CFAE7E") -- песчаник стен
local OUTLINE = hex("5D3A26") -- тёмная обводка (как под золотыми кромками)
local SIGN = hex("6B2A1A")
local SIGN_TEXT = { title = hex("FFD45A"), owner = hex("FFF4D6"), stroke = hex("3A1408"), thick = 5 } -- надписи табличек
local TITLE = "MONSTER MUSEUM"
local SCREEN = { Terminal = hex("47C9E6"), Security = hex("F0A43A") }
local SOFT = "LegoSquaresSoft"
local PANEL_INSET = 0.1 -- глухая стенка хранилища глубже косяка двери: совпадающих граней нет
-- Цвет ламп; дальность, яркость и угол — L.Lights.
local LIGHT_COLOR = {
	Chandelier = Color3.fromRGB(255, 214, 150),
	Lantern = Color3.fromRGB(255, 200, 120),
	Spot = Color3.fromRGB(255, 244, 226), -- D112 п. 2: было (255, 236, 200)
	Vault = Color3.fromRGB(255, 226, 168),
}
local FONT = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)
export type PlaceState = { kind: "free" | "locked" | "taken", rarity: string?, itemId: string?, theme: string? }
export type Exhibit = { rarity: string, theme: string?, name: string?, color: Color3? }
-- plot — номер участка (Map.Plots набора): место тумбы у входа; пусто — как у первого
export type Options = { owner: string?, plot: number?, exhibits: { [number]: Exhibit }? }

local templates: { [string]: MeshPart } = {}
local loaded = false

local MuseumB = {}

local function loadMesh(name: string, id: string)
	local ok, part = pcall(function()
		return AssetService:CreateMeshPartAsync(id, {
			CollisionFidelity = Enum.CollisionFidelity.Box,
			RenderFidelity = if table.find(L.Precise, name)
				then Enum.RenderFidelity.Precise
				else Enum.RenderFidelity.Automatic,
		})
	end)
	if ok and part then
		part.Name = name
		templates[name] = part
	else
		warn("[MuseumB] меш не загрузился:", name, part)
	end
end

-- Загружает меши набора (параллельно, один раз). Меш, который не загрузился, пропускается.
function MuseumB.Preload()
	if loaded then
		return
	end
	loaded = true
	local left = 0
	local function spawnLoad(name: string, id: string)
		left += 1
		task.spawn(function()
			loadMesh(name, id)
			left -= 1
		end)
	end
	for name, m in MuseumBKit.Meshes do
		spawnLoad(name, m.mesh)
	end
	while left > 0 do
		task.wait()
	end
end

local function brick(parent: Instance, cf: CFrame, size: Vector3, color: Color3, name: string): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = Enum.Material.Plastic
	p.MaterialVariant = SOFT
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- Кирпич по углам (оси музея) в рамке origin.
local function box(parent: Instance, origin: CFrame, lo: Vector3, hi: Vector3, color: Color3, name: string): Part
	return brick(parent, origin * CFrame.new((lo + hi) / 2), hi - lo, color, name)
end

-- Деталь только для вида: без столкновений и запросов.
local function ghost(p: BasePart)
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
end

-- Меш набора: cf — рамка (для неподвижной отделки — начало музея), деталь встаёт в свой центр из набора;
-- scale — размер от начала меша (люстры, постаменты); пусто — L.MeshScale.
local function mesh(parent: Instance, name: string, cf: CFrame, scale: (number | Vector3)?): MeshPart?
	local t = templates[name]
	local info = MuseumBKit.Meshes[name]
	if not t or not info then
		return nil
	end
	local p = t:Clone()
	p.Anchored = true
	ghost(p)
	p.Color = L.MeshColors[name] or Color3.new(1, 1, 1)
	if name == "ChandGold" then
		p.Material = Enum.Material.Foil
		p.Color = GOLD
	elseif string.find(name, "Gold") then
		p.Material = Enum.Material.Metal
		p.Color = GOLD
	elseif name == "Glass" or name == "ChandGlass" then
		p.Material = Enum.Material.Glass
		p.Transparency = 0.15
	elseif name == "GlassOut" or name == "Mosaic" or name == "Lantern" then
		p.Material = Enum.Material.Plastic
	else
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = SOFT
	end
	local k = scale or L.MeshScale[name] or L.MeshScale.Default
	p.Size = info.size * k
	p.CFrame = cf * CFrame.new(info.center * k)
	p.Parent = parent
	return p
end

local function light(parent: Instance, kind: string, name: string)
	local spec: any = L.Lights[name]
	local l = Instance.new(kind) :: any
	l.Color = LIGHT_COLOR[name]
	l.Range = spec.range
	l.Brightness = spec.brightness
	l.Shadows = false
	if kind == "SpotLight" then
		l.Face = Enum.NormalId.Front
		l.Angle = spec.angle
	end
	l.Parent = parent
end

local function label(gui: SurfaceGui, text: string, y: number, h: number, color: Color3, stroke: Color3, thick: number)
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Size = UDim2.fromScale(0.94, h)
	t.Position = UDim2.fromScale(0.03, y)
	t.FontFace = FONT
	t.TextScaled = true
	t.Text = text
	t.TextColor3 = color
	t.Parent = gui
	local s = Instance.new("UIStroke")
	s.Thickness = thick
	s.Color = stroke
	s.Parent = t
	return t
end

local function surface(part: BasePart, ppu: number): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = ppu
	gui.Parent = part
	return gui
end

-- Цвет пола загона (сам пол — деталь места, Util/PartBuilder).
MuseumB.PenColor = if (L :: any).Pen then ROLE[(L :: any).Pen.Role] else nil

-- Тема верха постамента для монстра itemId (nil — без темы).
function MuseumB.ThemeOf(itemId: string?): string?
	return if itemId then L.Themes[itemId] else nil
end

-- Вид места: прежний вид (папка Dress в holder) заменяется. base — основание постамента (центр на полу места, лицо —
-- куда смотрит постамент). Возвращает папку вида.
function MuseumB.DressPlace(holder: Instance, base: CFrame, place: MuseumSet.Place, state: PlaceState): Folder
	MuseumB.Preload()
	local old = holder:FindFirstChild("Dress")
	if old then
		old:Destroy()
	end
	local dress = Instance.new("Folder")
	dress.Name = "Dress"
	local taken = state.kind == "taken"
	local form = PenRules.Form(place, if taken then state.itemId else nil, if taken then state.rarity else nil)
	if form.pen then
		local color = (UITokens.Rarity[state.rarity] or UITokens.Rarity.Common).bottom
		for _, rim in PenRules.Rims(form.size) do
			ghost(brick(dress, base * CFrame.new(rim.at), rim.size, color, "Rim"))
		end
	elseif place.zone == "Center" then
		local k = L.PedestalScale.Center
		mesh(dress, "CentralStone", base, k)
		mesh(dress, "CentralGold", base, k)
		local theme = if taken and state.theme then state.theme else "Velvet"
		local top = base * CFrame.new(0, L.Central.Height, 0)
		mesh(dress, "TopCentral" .. theme, top, k)
		if theme == "Velvet" then
			mesh(dress, "TopCentralVelvetGold", top, k)
		end
	else
		local rarity = if taken then state.rarity or "Common" else "Common"
		local size = form.size
		local k = L.PedestalScale[rarity]
		mesh(dress, "Ped" .. rarity, base, k)
		if rarity ~= "Common" then
			mesh(dress, "Ped" .. rarity .. "Gold", base, k)
		end
		if taken and state.theme then
			mesh(dress, "Top" .. state.theme .. rarity, base * CFrame.new(0, size.Y, 0), k)
		end
		if taken then
			local g = UITokens.Rarity[rarity] or UITokens.Rarity.Common
			local s = L.Stripe
			local stripe = brick(
				dress,
				base * CFrame.new(0, size.Y * s.At, -size.X / 2 - s.Thick / 4),
				Vector3.new(size.X * s.Width, s.Height, s.Thick),
				g.bottom,
				"Stripe"
			)
			ghost(stripe)
		end
	end
	dress.Parent = holder
	return dress
end

-- Полый пандус в осях музея: наклонная плита (заходит в стену корпуса), боковая стенка-клин на 0.3 ниже верха
-- плиты, торец с дверью в хранилище (проём L.Ramp.Door).
local function hollowRamp(parent: Instance, origin: CFrame, r)
	local R = L.Ramp
	local sx = if r.center.X < 0 then -1 else 1
	local run, rise = R.Z1 - R.Z0, F2 - F
	local len = math.sqrt(run * run + rise * rise)
	local up = Vector3.new(0, run, rise) / len -- нормаль плиты (вверх и к +z)
	local xi, xo = sx * R.X0, sx * (R.X1 + R.Side.Into)
	local mid = Vector3.new((xi + xo) / 2 - sx * 0.05, (F + F2) / 2, (R.Z0 + R.Z1) / 2) - up * (R.Slab / 2)
	local slab = CFrame.fromMatrix(mid, Vector3.new(1, 0, 0), up)
	brick(parent, origin * slab, Vector3.new(math.abs(xo - xi) + 0.1, R.Slab, len), ROLE.Ramp, "Ramp")
	local side = Instance.new("WedgePart")
	side.Anchored = true
	side.Material = Enum.Material.Plastic
	side.MaterialVariant = SOFT
	side.Color = ROLE.Wall
	side.Size = Vector3.new(R.Side.Thick, rise, run) -- x −28.25…−27.75: грани пола и косяка двери — внутри
	side.CFrame = origin
		* CFrame.new(sx * (R.X0 + R.Side.Inset), F + rise / 2 - R.Side.Drop, (R.Z0 + R.Z1) / 2)
		* CFrame.Angles(0, math.pi, 0)
	side.Name = "RampSide"
	side.Parent = parent
	local d = R.Door
	local top = F2 - R.Side.Lintel
	local wall = -L.Size.InnerX
	box(parent, origin, Vector3.new(wall, F, d.Z0), Vector3.new(d.X0, top, d.Z1), ROLE.Pillar, "VaultDoor")
	box(parent, origin, Vector3.new(d.X1, F, d.Z0), Vector3.new(-R.X0, top, d.Z1), ROLE.Pillar, "VaultDoor")
	box(parent, origin, Vector3.new(d.X0, F + d.Height, d.Z0), Vector3.new(d.X1, top, d.Z1), ROLE.Pillar, "VaultDoor")
	if GameConfig.Museum.Vault.Closed then
		local lo = Vector3.new(d.X0, F, d.Z0 + PANEL_INSET)
		box(parent, origin, lo, Vector3.new(d.X1, F + d.Height, d.Z1 - PANEL_INSET), ROLE.Wall, "VaultPanel")
	end
end

-- Хранилище под задним корпусом (оси участка из L.Plot → оси музея: + F по y).
local function vault(parent: Instance, origin: CFrame)
	local v, st = L.Plot.Vault, L.Plot.Stair
	local lift = Vector3.new(0, F, 0)
	local function pbox(lo: Vector3, hi: Vector3, color: Color3, name: string): Part
		return box(parent, origin, lo + lift, hi + lift, color, name)
	end
	local w = v.Wall
	pbox(
		Vector3.new(v.X0 - w, v.Floor - w, v.Z0 - w),
		Vector3.new(v.X1 + w, v.Floor, v.Z1 + w),
		ROLE.VaultFloor,
		"VaultFloor"
	)
	pbox(Vector3.new(v.X0 - w, v.Floor, v.Z0 - w), Vector3.new(v.X0, v.Ceiling, v.Z1 + w), ROLE.VaultWall, "VaultWall")
	pbox(Vector3.new(v.X1, v.Floor, v.Z0 - w), Vector3.new(v.X1 + w, v.Ceiling, v.Z1 + w), ROLE.VaultWall, "VaultWall")
	pbox(Vector3.new(v.X0, v.Floor, v.Z0 - w), Vector3.new(v.X1, v.Ceiling, v.Z0), ROLE.VaultWall, "VaultWall")
	pbox(Vector3.new(v.X0, v.Floor, v.Z1), Vector3.new(v.X1, v.Ceiling, v.Z1 + w), ROLE.VaultWall, "VaultWall")
	for k = 1, st.Steps do
		pbox(Vector3.new(st.X0, v.Floor, st.Z0 + k - 1), Vector3.new(st.X1, -k, st.Z0 + k), ROLE.Step, "VaultStep")
	end
	-- пульты: терминал инвентаря и центр безопасности (стол и светящийся экран)
	for kind, at in { Terminal = L.Plot.VaultTerminal, Security = L.Plot.VaultSecurity } do
		local p = at + lift
		box(
			parent,
			origin,
			Vector3.new(p.X - 2.2, F + v.Floor, p.Z - 0.7),
			Vector3.new(p.X + 2.2, p.Y - 0.3, p.Z + 0.7),
			ROLE.Desk,
			kind
		)
		local screen = brick(
			parent,
			origin * CFrame.new(p.X, p.Y + 0.9, p.Z + 0.35) * CFrame.Angles(math.rad(-15), 0, 0),
			Vector3.new(3.6, 1.8, 0.2),
			SCREEN[kind],
			kind .. "Screen"
		)
		screen.Material = Enum.Material.Neon
		screen.MaterialVariant = ""
		ghost(screen)
	end
	for i, at in L.Plot.VaultLights do
		local holder = brick(parent, origin * CFrame.new(at + lift), Vector3.one * 0.4, ROLE.Desk, "VaultLight" .. i)
		holder.Transparency = 1
		ghost(holder)
		light(holder, "PointLight", "Vault")
	end
end

-- Доска таблички с надписями на лице (−z): тёмно-красная, без квадратиков. Возвращает SurfaceGui.
local function signBoard(parent: Instance, cf: CFrame, size: Vector3, pixels: number, name: string): SurfaceGui
	local board = brick(parent, cf, size, SIGN, name)
	board.Material = Enum.Material.SmoothPlastic
	board.MaterialVariant = ""
	return surface(board, pixels)
end

-- Доска с одной надписью на обеих сторонах, без столкновений (RoofAccessService: лестница на крышу и места крыши).
function MuseumB.Board(
	parent: Instance,
	name: string,
	cf: CFrame,
	size: Vector3,
	pixels: number,
	text: string
): BasePart
	local front = signBoard(parent, cf, size, pixels, name)
	local board = front.Parent :: BasePart
	local back = surface(board, pixels)
	back.Face = Enum.NormalId.Back
	for _, gui in { front, back } do
		gui.LightInfluence = 0 -- читается и ночью
		label(gui, text, 0.1, 0.8, SIGN_TEXT.title, SIGN_TEXT.stroke, SIGN_TEXT.thick)
	end
	ghost(board)
	return board
end

-- Золото из деталей — как у мешей отделки: гладкий Metal.
local function gild(p: Part)
	p.Color = GOLD
	p.Material = Enum.Material.Metal
	p.MaterialVariant = ""
end

-- Надпись вывески тумбы: имя хозяина, у свободного музея («») — название.
local function writePlinth(building: Instance, name: string)
	local sign = building:FindFirstChild("PlinthSign")
	local text = sign and sign:FindFirstChild("Owner", true)
	if text and text:IsA("TextLabel") then
		text.AutoLocalize = name == "" or name == NeighborRules.Name -- название переводится, ник — нет (D105)
		text.Text = if name == "" then TITLE else name
	end
end

-- Тумба Легендарного у входа (оси музея, x — её середина): слои Layout.Plinth.Layers и вывеска в золотой рамке.
local function plinth(model: Instance, origin: CFrame, x0: number, owner: string)
	local T = L.Plinth
	if not T then
		return
	end
	local at = origin * CFrame.new(x0, 0, T.Z)
	local x, z = T.Size.X / 2, T.Size.Z / 2
	for _, layer in T.Layers do
		local half = x - layer.inset
		local lo = Vector3.new(-half, layer.y0, layer.inset - z)
		local color = ROLE[layer.role or "Pillar"]
		local part = box(model, at, lo, Vector3.new(half, layer.y1, z - layer.back), color, layer.name)
		if layer.gold then
			gild(part)
		end
	end
	local sign = T.Sign
	gild(brick(model, at * CFrame.new(sign.Frame.Center), sign.Frame.Size, GOLD, "PlinthFrame"))
	local gui = signBoard(model, at * CFrame.new(sign.Center), sign.Size, sign.Pixels, "PlinthSign")
	local text = label(gui, "", (1 - sign.Text) / 2, sign.Text, SIGN_TEXT.owner, SIGN_TEXT.stroke, SIGN_TEXT.thick)
	text.Name = "Owner"
	writePlinth(model, owner)
end

-- Имя владельца на табличке над воротами и на вывеске тумбы («» — музей свободен).
function MuseumB.SetOwner(building: Instance, name: string)
	local sign = building:FindFirstChild("Sign")
	local owner = sign and sign:FindFirstChild("Owner", true)
	if owner and owner:IsA("TextLabel") then
		owner.AutoLocalize = name == NeighborRules.Name -- ник не переводится (D105), «Robo Museum» — да (D136)
		owner.Text = name
	end
	writePlinth(building, name)
end

-- Здание музея без мест: модель Building в parent; origin — начало музея (середина фасада на земле, вход в −z).
function MuseumB.BuildBuilding(origin: CFrame, parent: Instance, options: Options?): Model
	MuseumB.Preload()
	local opts = options or {}
	local model = Instance.new("Model")
	model.Name = "Building"
	for _, s in L.Shell do
		box(model, origin, s.lo, s.hi, ROLE[s.role], s.role)
	end
	for _, r in L.Ramps do
		if r.hollow then
			hollowRamp(model, origin, r)
		else
			local w = Instance.new("WedgePart")
			w.Anchored = true
			w.Material = Enum.Material.Plastic
			w.MaterialVariant = SOFT
			w.Color = ROLE.Ramp
			w.Size = L.Ramp.Size
			w.CFrame = origin * CFrame.new(r.center) * CFrame.Angles(0, math.pi, 0)
			w.Name = "Ramp"
			w.Parent = model
		end
	end
	vault(model, origin)
	for _, n in L.StaticMeshes do
		mesh(model, n, origin)
	end
	for _, hp in L.Chandeliers do
		local cf = origin * CFrame.new(hp)
		mesh(model, "ChandGold", cf, L.ChandelierScale)
		local glass = mesh(model, "ChandGlass", cf, L.ChandelierScale)
		if glass then
			light(glass, "PointLight", "Chandelier")
		end
	end
	for _, sp in L.Spots do
		local holder = brick(
			model,
			CFrame.lookAt((origin * CFrame.new(sp)).Position, (origin * CFrame.new(L.SpotTarget)).Position),
			Vector3.new(0.3, 0.3, 0.3),
			ROLE.Desk,
			"SpotHolder"
		)
		holder.Transparency = 1
		ghost(holder)
		light(holder, "SpotLight", "Spot")
	end
	for _, lp in L.Lanterns do
		local m = mesh(model, "Lantern", origin * CFrame.new(lp))
		if m then
			local a = Instance.new("Attachment")
			a.Position = Vector3.new(0, L.Lights.Lantern.y, 0)
				- MuseumBKit.Meshes.Lantern.center * (L.MeshScale.Lantern or L.MeshScale.Default)
			a.Parent = m
			light(a, "PointLight", "Lantern")
		end
	end
	for _, pp in L.Planters do
		mesh(model, "Planter", origin * CFrame.new(pp))
	end
	for _, bn in L.Benches do
		local at = origin * CFrame.new(bn.center)
		mesh(model, "Bench", CFrame.lookAt(at.Position, at.Position + origin:VectorToWorldSpace(bn.face)))
	end
	local owner = opts.owner or ""
	local gui = signBoard(model, origin * CFrame.new(L.Sign.Center), L.Sign.Size, L.Sign.Pixels, "Sign")
	label(gui, TITLE, 0.08, 0.5, SIGN_TEXT.title, SIGN_TEXT.stroke, SIGN_TEXT.thick)
	label(gui, owner, 0.6, 0.32, SIGN_TEXT.owner, SIGN_TEXT.stroke, SIGN_TEXT.thick).Name = "Owner"
	plinth(model, origin, RoofSlots.PlinthX(opts.plot or 1), owner)
	model.Parent = parent
	return model
end

-- Модель статуи в камне: все видимые детали — песчаник стен с плиткой D36, карты, подписи, свет и частицы сняты.
local function petrify(model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("SurfaceAppearance") or d:IsA("BillboardGui") or d:IsA("Light") or d:IsA("ParticleEmitter") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = model.PrimaryPart == nil or d == model.PrimaryPart
			ghost(d)
			if d.Transparency < 1 then
				d.Color = STATUE
				d.Material = Enum.Material.Plastic
				d.MaterialVariant = SOFT
			end
		end
	end
end

-- Статуя вида itemId (Config/Items) лицом в −z у начала координат или nil, если модели нет.
local function statueModel(kind: string, itemId: string): Model?
	local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory) :: any
	local ok, root = pcall(ItemFactory.Create, itemId)
	if not ok or not root then
		return nil
	end
	for name in root:GetAttributes() do
		root:SetAttribute(name, nil)
	end
	local model = Instance.new("Model")
	root.CFrame = CFrame.identity
	root.Parent = model
	model.PrimaryPart = root
	model.Name = "Statue" .. kind
	petrify(model)
	return model
end

-- Габарит видимых деталей модели в осях frame: наименьший и наибольший угол.
local function extents(model: Model, frame: CFrame): (Vector3, Vector3)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 1 then
			local h = d.Size / 2
			for _, c in
				{
					Vector3.new(-1, -1, -1),
					Vector3.new(-1, -1, 1),
					Vector3.new(-1, 1, -1),
					Vector3.new(-1, 1, 1),
					Vector3.new(1, -1, -1),
					Vector3.new(1, -1, 1),
					Vector3.new(1, 1, -1),
					Vector3.new(1, 1, 1),
				}
			do
				local p = frame:PointToObjectSpace(d.CFrame * (h * c))
				lo, hi = lo:Min(p), hi:Max(p)
			end
		end
	end
	return lo, hi
end

-- Каменная статуя на тумбе у входа: shown = false — спрятана (детали и обводка), пока там стоит живой монстр; true —
-- снова видна. Модель не удаляется. Состояние помнит атрибут PlinthStatueHidden здания: статуя, поставленная позже, —
-- тоже по нему. Тумбы нет — ничего не делает.
function MuseumB.ShowPlinthStatue(building: Instance, shown: boolean)
	if not L.Plinth then
		return
	end
	building:SetAttribute("PlinthStatueHidden", if shown then nil else true)
	for _, statue in building:GetChildren() do
		for _, d in if statue:GetAttribute("OnPlinth") then statue:GetDescendants() else {} do
			if d:IsA("Highlight") then
				d.Enabled = shown
			elseif d:IsA("BasePart") then
				local own = d:GetAttribute("OwnTransparency") -- своя прозрачность детали, пока статуя спрятана
				if shown and own then
					d.Transparency = own
					d:SetAttribute("OwnTransparency", nil)
				elseif not shown and not own then
					d:SetAttribute("OwnTransparency", d.Transparency)
					d.Transparency = 1
				end
			end
		end
	end
end

type StatueLimit = { length: number, width: number, height: number }

-- Поставить статую вида spec в building под именем name: низ — в точке at, лицом по face (оси музея), длина вдоль взгляда,
-- ширина и рост — не больше limit.
local function placeStatue(
	building: Instance,
	origin: CFrame,
	spec: { kind: string, item: string },
	name: string,
	at: Vector3,
	face: Vector3,
	limit: StatueLimit
): Model?
	local model = statueModel(spec.kind, spec.item)
	if not model then
		return nil
	end
	model.Name = name
	local top = origin * CFrame.new(at)
	local frame = CFrame.lookAt(top.Position, top.Position + origin:VectorToWorldSpace(face))
	model:PivotTo(frame)
	local lo, hi = extents(model, frame)
	local size = hi - lo
	local k = math.min(limit.length / size.Z, limit.width / size.X, limit.height / size.Y)
	model:ScaleTo(model:GetScale() * k)
	lo, hi = extents(model, frame)
	local mid = (lo + hi) / 2
	model:PivotTo(frame * CFrame.new(-mid.X, -lo.Y, -mid.Z) * frame:ToObjectSpace(model:GetPivot()))
	local outline = Instance.new("Highlight")
	outline.Name = "Outline"
	outline.FillTransparency = 1
	outline.OutlineColor = OUTLINE
	outline.OutlineTransparency = 0
	outline.DepthMode = Enum.HighlightDepthMode.Occluded
	outline.Adornee = model
	outline.Parent = model
	model.Parent = building
	return model
end

-- Каменные статуи у крыльца музея участка plot (после загрузки мешей предметов): прежние в building заменяются. Модель —
-- лицом к оси ворот, на своём постаменте, пределы — L.Statues. Есть тумба — на ней стоит статуя с её стороны, лицом к
-- площади (Layout.Plinth.Statue): постамент закрыт тумбой — та же самая, открыт (тумба дальше) — вторая такая же, а
-- статуя крыльца остаётся на месте.
function MuseumB.BuildStatues(building: Instance, origin: CFrame, plot: number)
	MuseumB.Preload()
	local T = L.Plinth
	local x = if T then RoofSlots.PlinthX(plot) else 0
	for _, spec in L.Statues do
		local own, second = "Statue" .. spec.kind, "PlinthStatue" .. spec.kind
		for _, name in { own, second } do
			local old = building:FindFirstChild(name)
			if old then
				old:Destroy()
			end
		end
		local here = T ~= nil and spec.top.X * x > 0 -- тумба с этой стороны крыльца
		local covered = T and here and math.abs(x) - T.Size.X / 2 <= math.abs(spec.top.X) - T.Stone
		if not covered then
			placeStatue(building, origin, spec, own, spec.top, spec.face, spec)
		end
		if T and here then
			local at, face = Vector3.new(x, T.Size.Y, T.Stand), Vector3.new(0, 0, -1)
			local model = placeStatue(building, origin, spec, if covered then own else second, at, face, T.Statue)
			if model then
				model:SetAttribute("OnPlinth", true)
			end
		end
	end
	if building:GetAttribute("PlinthStatueHidden") then
		MuseumB.ShowPlinthStatue(building, false)
	end
end

-- Собирает музей целиком в parent (предпросмотр и тесты): здание, места (exhibits — без моделей монстров), статуи.
-- Возвращает модель MuseumB.
function MuseumB.Build(origin: CFrame, parent: Instance, options: Options?): Model
	local opts = options or {}
	local model = Instance.new("Model")
	model.Name = "MuseumB"
	local building = MuseumB.BuildBuilding(origin, model, opts)
	MuseumB.BuildStatues(building, origin, opts.plot or 1)
	local exhibits = opts.exhibits or {}
	local places = Instance.new("Folder")
	places.Name = "Places"
	places.Parent = model
	for _, p in L.Places do
		local ex = exhibits[p.slot]
		local at = origin * CFrame.new(p.center)
		local base = CFrame.lookAt(at.Position, at.Position + origin:VectorToWorldSpace(p.face))
		local holder = Instance.new("Folder")
		holder.Name = "Place_" .. p.slot
		holder.Parent = places
		MuseumB.DressPlace(holder, base, p, {
			kind = if ex then "taken" else "free",
			rarity = ex and ex.rarity,
			theme = ex and ex.theme,
		})
	end
	model.Parent = parent
	return model
end

-- Число деталей музея (Part и MeshPart) — для бюджета D101 (≤ 450).
function MuseumB.CountParts(model: Instance): number
	local n = 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			n += 1
		end
	end
	return n
end

return MuseumB
