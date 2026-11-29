--!strict
-- Плита этажа на экране выпадения (владелец 2026-11-28: показать сам ЭТАЖ — это главный приз, D74): круглая плита
-- из материала редкости этажа, на ней стоит существо; плита светится цветом редкости. Как этажи башни: доски
-- (Деревянный), каменные блоки по краю (Каменный), белый мрамор с прожилками (Мраморный), золото Foil с сияющим
-- пояском (Золотой), фиолетовый камень с кристаллами (Мифический), алмаз — гранёный венец из стекла, блеск и искры
-- (Алмазный). Neon — только у Золотого и выше и только как сигнал (D74). Детали без столкновений, ≤ 24 штук.
-- Палитра — Config/FloorRarity.Signal, цвет свечения — UITokens.Throw.FloorColors. Только показ.
-- Блики Золотого и выше — набор «Поимка» (World/CaptureVfx), пока он не загружен — встроенные искры.
-- Зависит от Config/FloorRarity, Config/UITokens, World/CaptureVfx.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local FloorRarity = require(Config:WaitForChild("FloorRarity"))
local CaptureVfx = require(script.Parent:WaitForChild("CaptureVfx"))
local UITokens = require(Config:WaitForChild("UITokens"))

local FloorPlate = {}

FloorPlate.Height = 0.7 -- высота плиты, стадов: на столько поднято существо

local SPARKLES = "rbxasset://textures/particles/sparkles_main.dds" -- встроенная текстура Roblox

local function hex(s: string?, fallback: string): Color3
	return Color3.fromHex(s or fallback)
end

-- Деталь плиты: shape — Block | Cylinder | Wedge; cf — от центра низа плиты.
local function piece(model: Model, shape: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?)
	local part: BasePart
	if shape == "Wedge" then
		part = Instance.new("WedgePart")
	else
		local p = Instance.new("Part")
		p.Shape = if shape == "Cylinder" then Enum.PartType.Cylinder else Enum.PartType.Block
		part = p
	end
	part.Size = size
	part.Color = color
	part.Material = material or Enum.Material.Plastic
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part:SetAttribute("Local", cf) -- место от центра низа плиты (Place ставит заново)
	part.Parent = model
	return part
end

-- Диск (цилиндр лёжа): радиус r, толщина h, низ на высоте y.
local function disc(model: Model, r: number, h: number, y: number, color: Color3, material: Enum.Material?)
	return piece(
		model,
		"Cylinder",
		Vector3.new(h, r * 2, r * 2),
		CFrame.new(0, y + h / 2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		color,
		material
	)
end

-- Собрать плиту этажа floor радиуса r (стадов). Модель вне мира — родителя ставит вызывающий.
function FloorPlate.Build(floor: string, r: number): Model
	local model = Instance.new("Model")
	model.Name = "FloorPlate"
	local sig: any = FloorRarity.Signal[floor] or FloorRarity.Signal.Wood
	local frame, cap, slab = hex(sig.frame, "7A5E44"), hex(sig.cap, "5E4631"), hex(sig.slab, "33291F")
	local glow = UITokens.Throw.FloorColors[floor] or Color3.new(1, 1, 1)
	local H = FloorPlate.Height
	local metal = if sig.foil then Enum.Material.Foil else Enum.Material.Plastic
	-- основание и верх: верх уже основания (не совпадают грани), выступает на 0.1
	disc(model, r, H - 0.2, 0, slab, metal)
	local top = disc(model, r - 0.25, 0.3, H - 0.3, frame, metal)
	if floor == "Wood" then
		-- доски: тёмные швы поперёк верха
		for i = -2, 2 do
			local x = i * r * 0.36
			local chord = 2 * math.sqrt(math.max(0, (r - 0.3) ^ 2 - x * x))
			piece(model, "Block", Vector3.new(0.09, 0.06, chord), CFrame.new(x, H + 0.02, 0), cap)
		end
	elseif floor == "Stone" then
		-- каменные блоки по краю
		for i = 0, 7 do
			local a = i / 8 * math.pi * 2
			piece(
				model,
				"Block",
				Vector3.new(r * 0.62, H * 0.75, 0.5),
				CFrame.Angles(0, a, 0) * CFrame.new(0, H * 0.4, -(r - 0.1)),
				if i % 2 == 0 then cap else frame
			)
		end
	elseif floor == "Marble" then
		-- прожилки и тонкий тёмный поясок
		for i, spec in { { -0.3, 18, 0.9 }, { 0.15, -24, 0.7 }, { 0.45, 32, 0.5 } } do
			local len = 2 * (r - 0.4) * spec[3]
			piece(
				model,
				"Block",
				Vector3.new(0.07, 0.05, len),
				CFrame.new(spec[1] * r, H + 0.02, (i - 2) * 0.2 * r) * CFrame.Angles(0, math.rad(spec[2]), 0),
				cap
			)
		end
		disc(model, r + 0.05, 0.12, H * 0.35, cap)
	elseif floor == "Gold" then
		disc(model, r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon) -- сияющий поясок у основания
	elseif floor == "Mythic" then
		disc(model, r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon)
		for i = 0, 5 do -- кристаллы по краю
			local a = i / 6 * math.pi * 2 + 0.3
			local h = 0.9 + (i % 2) * 0.5
			piece(
				model,
				"Block",
				Vector3.new(0.32, h, 0.32),
				CFrame.Angles(0, a, 0)
					* CFrame.new(0, H + h / 2 - 0.15, -(r - 0.35))
					* CFrame.Angles(math.rad(-14), math.rad(45), 0),
				glow,
				Enum.Material.Neon
			)
		end
	elseif floor == "Diamond" then
		disc(model, r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon)
		top.Material = Enum.Material.Glass
		top.Color = hex(sig.slab, "7FC4EC")
		top.Transparency = 0.15
		-- гранёный венец: клинья по кругу, наклонены к центру
		for i = 0, 9 do
			local a = i / 10 * math.pi * 2
			piece(
				model,
				"Wedge",
				Vector3.new(r * 0.55, 0.5, 0.55),
				CFrame.Angles(0, a, 0) * CFrame.new(0, H + 0.2, -(r - 0.32)) * CFrame.Angles(0, math.pi, 0),
				if i % 2 == 0 then frame else hex(sig.cap, "BFE9FF"),
				Enum.Material.Glass
			)
		end
	end
	-- свечение цветом редкости: у Золотого и выше — ярче
	local light = Instance.new("PointLight")
	light.Color = glow
	light.Range = r * 2 + 3
	light.Brightness = if sig.glow then 1.3 else 0.6 -- светит плита, существо не засвечивает
	light.Shadows = false
	light.Parent = top
	if CaptureVfx.Has("Glint") or CaptureVfx.Has("Shimmer") then
		CaptureVfx.PlateGlints(top, floor, glow)
	elseif floor == "Diamond" or floor == "Mythic" then
		local sparkles = Instance.new("ParticleEmitter")
		sparkles.Texture = SPARKLES
		sparkles.Color = ColorSequence.new(Color3.new(1, 1, 1), glow)
		sparkles.LightEmission = 1
		sparkles.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
		sparkles.Lifetime = NumberRange.new(0.6, 1.2)
		sparkles.Rate = if floor == "Diamond" then 14 else 7
		sparkles.Speed = NumberRange.new(0.5, 1.5)
		sparkles.SpreadAngle = Vector2.new(25, 25)
		sparkles.Rotation = NumberRange.new(0, 360)
		sparkles.EmissionDirection = Enum.NormalId.Right -- у лежачего цилиндра «вверх» — его ось X
		sparkles.Parent = top
	end
	return model
end

-- Поставить плиту: центр низа — в точке at (на полу), масштаб scale (1 — как собрана).
function FloorPlate.Place(model: Model, at: Vector3, scale: number?)
	local k = scale or 1
	local base = CFrame.new(at)
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			local cf = part:GetAttribute("Local") :: CFrame
			if cf then
				if part:GetAttribute("Size") == nil then
					part:SetAttribute("Size", part.Size)
				end
				part.Size = (part:GetAttribute("Size") :: Vector3) * k
				part.CFrame = base * (cf - cf.Position + cf.Position * k)
			end
		end
	end
end

return FloorPlate
