-- Музей Б «Двор» (D101): собирает здание по Config/MuseumLayoutB — корпус из деталей Part (столкновения, LegoSquaresSoft),
-- отделку мешами набора World/MuseumBKit (без столкновений), места (пустое — тёмная плита, занятое — постамент по
-- редкости, верх темы, полоса редкости и пюпитр с табличкой), главный пьедестал (верх по теме, пустой — бархат),
-- люстры, прожекторы, фонари, кадки, скамейки и табличку «Музей монстров» с именем владельца.
-- Меши грузятся один раз (AssetService) и дальше клонируются. Монстров и статуи сюда не ставит: это вид экспонатов.
-- Зависит от AssetService, Config/MuseumLayoutB, World/MuseumBKit.

local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local MuseumBKit = require(ServerScriptService.Server.World.MuseumBKit)
local MuseumLayoutB = require(ReplicatedStorage.Shared.Config.MuseumLayoutB)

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
	Parapet = hex("D8BC8C"),
	Step = hex("EBDAB6"),
	Ramp = hex("D8BC8C"),
	Empty = hex("8A6A48"),
}
local GOLD = Color3.fromRGB(236, 178, 58)
local SIGN = hex("6B2A1A")
local PLAQUE = hex("5D3A26")
local SOFT = "LegoSquaresSoft"
local CHAND_LIGHT = { color = Color3.fromRGB(255, 214, 150), range = 20, brightness = 1.3 }
local LANTERN_LIGHT = { color = Color3.fromRGB(255, 200, 120), range = 12, brightness = 0.9, y = 3.9 }
local SPOT = { color = Color3.fromRGB(255, 236, 200), range = 24, brightness = 2, angle = 50 }
local FONT = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)

export type Exhibit = { rarity: string, theme: string?, name: string?, color: Color3? }
export type Options = { owner: string?, exhibits: { [number]: Exhibit }?, level: number? }

local templates: { [string]: MeshPart } = {}
local loaded = false

local MuseumB = {}

-- Загружает меши набора (параллельно, один раз). Меш, который не загрузился, пропускается.
function MuseumB.Preload()
	if loaded then
		return
	end
	loaded = true
	local left = 0
	for name, m in MuseumBKit.Meshes do
		left += 1
		task.spawn(function()
			local ok, part = pcall(function()
				return AssetService:CreateMeshPartAsync(m.mesh, {
					CollisionFidelity = Enum.CollisionFidelity.Box,
					RenderFidelity = Enum.RenderFidelity.Automatic,
				})
			end)
			if ok and part then
				part.Name = name
				templates[name] = part
			else
				warn("[MuseumB] меш не загрузился:", name, part)
			end
			left -= 1
		end)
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

-- Меш набора: cf — рамка (для неподвижной отделки — начало музея), деталь встаёт в свой центр из набора.
local function mesh(parent: Instance, name: string, cf: CFrame): MeshPart?
	local t = templates[name]
	local info = MuseumBKit.Meshes[name]
	if not t or not info then
		return nil
	end
	local p = t:Clone()
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Color = Color3.new(1, 1, 1)
	if string.find(name, "Gold") then
		p.Material = Enum.Material.Foil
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
	p.Size = info.size
	p.CFrame = cf * CFrame.new(info.center)
	p.Parent = parent
	return p
end

local function light(parent: Instance, kind: string, spec)
	local l = Instance.new(kind) :: any
	l.Color = spec.color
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
end

local function surface(part: BasePart, ppu: number): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = ppu
	gui.Parent = part
	return gui
end

-- Место slot: пустое — плита 13 × 13; занятое — постамент, полоса редкости, верх темы, пюпитр с табличкой.
local function place(model: Model, origin: CFrame, p: MuseumLayoutB.Place, ex: Exhibit?)
	local base = origin * CFrame.new(p.center)
	local cf = CFrame.lookAt(base.Position, base.Position + origin:VectorToWorldSpace(p.face))
	if p.zone == "Center" then
		mesh(model, "CentralStone", cf)
		mesh(model, "CentralGold", cf)
		local theme = ex and ex.theme or "Velvet"
		local top = cf * CFrame.new(0, MuseumLayoutB.Central.Height, 0)
		mesh(model, "TopCentral" .. theme, top)
		if theme == "Velvet" then
			mesh(model, "TopCentralVelvetGold", top)
		end
		return
	end
	if not ex then
		local c = MuseumLayoutB.Cell
		brick(model, cf * CFrame.new(0, 0.125, 0), Vector3.new(c, 0.25, c), ROLE.Empty, "Empty" .. p.slot)
		return
	end
	local w, h = MuseumLayoutB.Pedestal[ex.rarity][1], MuseumLayoutB.Pedestal[ex.rarity][2]
	mesh(model, "Ped" .. ex.rarity, cf)
	if ex.rarity ~= "Common" then
		mesh(model, "Ped" .. ex.rarity .. "Gold", cf)
	end
	mesh(model, "Top" .. (ex.theme or "Crystal") .. ex.rarity, cf * CFrame.new(0, h, 0))
	local color = ex.color or Color3.new(1, 1, 1)
	local stripe =
		brick(model, cf * CFrame.new(0, h * 0.45, -w / 2 - 0.05), Vector3.new(w * 0.6, 0.4, 0.2), color, "Stripe")
	stripe.CanCollide = false
	local lec = MuseumLayoutB.Lectern
	local plate = brick(
		model,
		cf * CFrame.new(0, lec.Top, -(w / 2 + lec.Offset)) * CFrame.Angles(math.rad(lec.Tilt), 0, 0),
		lec.Size,
		PLAQUE,
		"Plaque"
	)
	plate.Material = Enum.Material.SmoothPlastic
	plate.MaterialVariant = ""
	plate.CanCollide = false
	label(surface(plate, 60), ex.name or "", 0.1, 0.8, color, hex("1E0F06"), 3)
end

-- Собирает музей в parent: origin — начало музея (середина фасада на земле, вход в −z). Возвращает модель.
function MuseumB.Build(origin: CFrame, parent: Instance, options: Options?): Model
	MuseumB.Preload()
	local opts = options or {}
	local model = Instance.new("Model")
	model.Name = "MuseumB"
	for _, s in MuseumLayoutB.Shell do
		local p = brick(model, origin * CFrame.new((s.lo + s.hi) / 2), s.hi - s.lo, ROLE[s.role], s.role)
		if s.role == "Roof" then
			p.Name = "Roof"
		end
	end
	for _, r in MuseumLayoutB.Ramps do
		local w = Instance.new("WedgePart")
		w.Anchored = true
		w.Material = Enum.Material.Plastic
		w.MaterialVariant = SOFT
		w.Color = ROLE.Ramp
		w.Size = Vector3.new(5, 16, 14)
		w.CFrame = origin * CFrame.new(r.center) * CFrame.Angles(0, math.pi, 0)
		w.Name = "Ramp"
		w.Parent = model
	end
	for _, n in MuseumLayoutB.StaticMeshes do
		mesh(model, n, origin)
	end
	local exhibits = opts.exhibits or {}
	for _, p in MuseumLayoutB.Places do
		place(model, origin, p, exhibits[p.slot])
	end
	for _, hp in MuseumLayoutB.Chandeliers do
		local cf = origin * CFrame.new(hp)
		mesh(model, "ChandGold", cf)
		local glass = mesh(model, "ChandGlass", cf)
		if glass then
			light(glass, "PointLight", CHAND_LIGHT)
		end
	end
	for _, sp in MuseumLayoutB.Spots do
		local holder = brick(
			model,
			CFrame.lookAt((origin * CFrame.new(sp)).Position, (origin * CFrame.new(MuseumLayoutB.SpotTarget)).Position),
			Vector3.new(0.3, 0.3, 0.3),
			ROLE.Empty,
			"SpotHolder"
		)
		holder.Transparency = 1
		holder.CanCollide = false
		holder.CanQuery = false
		light(holder, "SpotLight", SPOT)
	end
	for _, lp in MuseumLayoutB.Lanterns do
		local m = mesh(model, "Lantern", origin * CFrame.new(lp))
		if m then
			local a = Instance.new("Attachment")
			a.Position = Vector3.new(0, LANTERN_LIGHT.y, 0) - MuseumBKit.Meshes.Lantern.center
			a.Parent = m
			light(a, "PointLight", LANTERN_LIGHT)
		end
	end
	for _, pp in MuseumLayoutB.Planters do
		mesh(model, "Planter", origin * CFrame.new(pp))
	end
	for _, bn in MuseumLayoutB.Benches do
		local at = origin * CFrame.new(bn.center)
		mesh(model, "Bench", CFrame.lookAt(at.Position, at.Position + origin:VectorToWorldSpace(bn.face)))
	end
	local sign = brick(model, origin * CFrame.new(MuseumLayoutB.Sign.Center), MuseumLayoutB.Sign.Size, SIGN, "Sign")
	sign.Material = Enum.Material.SmoothPlastic
	sign.MaterialVariant = ""
	local gui = surface(sign, 40)
	label(gui, "МУЗЕЙ МОНСТРОВ", 0.08, 0.5, hex("FFD45A"), hex("3A1408"), 5)
	label(gui, opts.owner or "", 0.6, 0.32, hex("FFF4D6"), hex("3A1408"), 5)
	model.Parent = parent
	return model
end

-- Число деталей музея (Part и MeshPart) — для бюджета D101 (≤ 450).
function MuseumB.CountParts(model: Model): number
	local n = 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			n += 1
		end
	end
	return n
end

return MuseumB
