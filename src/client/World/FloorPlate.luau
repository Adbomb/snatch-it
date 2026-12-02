--!strict
-- Плита этажа на экране выпадения (владелец 2026-11-28: показать сам ЭТАЖ — это главный приз, D74): круглая плита
-- из материала редкости этажа, на ней стоит существо; плита светится цветом редкости. Как этажи башни: доски
-- (Деревянный), каменные блоки по краю (Каменный), белый мрамор с прожилками (Мраморный), золото Foil с сияющим
-- пояском (Золотой), фиолетовый камень с кристаллами (Мифический), алмаз — гранёный венец из стекла, блеск и искры
-- (Алмазный). Neon — только у Золотого и выше и только как сигнал (D74). Детали без столкновений, ≤ 24 штук.
-- Украшения — только по краю: на боковой стенке и поясах, верх не выше ступней существа (верх плиты Height), вне
-- площадки r − Inset; радиус — FloorPlate.Radius по следу ног (дизайнер 2026-12-02: кристаллы закрывали лапы).
-- Имена деталей: Body — основа и верхний диск, Ring — пояса, Rim — украшения края, Inlay — швы и прожилки чуть ниже
-- ступней (по ним — проверка check_capture_scene).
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
FloorPlate.Inset = 0.25 -- верхний диск уже основания: площадка под существом — r − Inset
FloorPlate.Margin = 0.15 -- зазор от следа ног до края площадки
FloorPlate.Below = 0.05 -- верх украшений края ниже ступней на столько
FloorPlate.Inlay = 0.05 -- швы и прожилки (Деревянный, Мраморный): верхний диск ниже на столько, швы — над ним
-- радиус: не меньше половины ширины + Pad (как прежде), след ног — с зазором; Min…Max
FloorPlate.Pad, FloorPlate.Min, FloorPlate.Max = 0.6, 1.6, 6

local SPARKLES = "rbxasset://textures/particles/sparkles_main.dds" -- встроенная текстура Roblox

local function hex(s: string?, fallback: string): Color3
	return Color3.fromHex(s or fallback)
end

-- Деталь плиты: kind — Body | Ring | Rim | Inlay (имя детали); shape — Block | Cylinder | Wedge; cf — от центра низа.
local function piece(
	model: Model,
	kind: string,
	shape: string,
	size: Vector3,
	cf: CFrame,
	color: Color3,
	material: Enum.Material?
)
	local part: BasePart
	if shape == "Wedge" then
		part = Instance.new("WedgePart")
	else
		local p = Instance.new("Part")
		p.Shape = if shape == "Cylinder" then Enum.PartType.Cylinder else Enum.PartType.Block
		part = p
	end
	part.Name = kind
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
local function disc(
	model: Model,
	kind: string,
	r: number,
	h: number,
	y: number,
	color: Color3,
	material: Enum.Material?
)
	return piece(
		model,
		kind,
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
	-- основание и верх: верх уже основания (не совпадают грани), выступает на 0.1; у швов вровень с верхом
	-- (Деревянный, Мраморный) верхний диск ниже на Inlay — швы выступают над ним, но не выше ступней
	local inlay = if floor == "Wood" or floor == "Marble" then FloorPlate.Inlay else 0
	disc(model, "Body", r, H - 0.2, 0, slab, metal)
	local top = disc(model, "Body", r - FloorPlate.Inset, 0.3, H - 0.3 - inlay, frame, metal)
	if floor == "Wood" then
		-- доски: тёмные швы поперёк верха, верх — чуть ниже ступней (Inlay / 5), над диском выступают
		for i = -2, 2 do
			local x = i * r * 0.36
			local chord = 2 * math.sqrt(math.max(0, (r - 0.3) ^ 2 - x * x))
			piece(
				model,
				"Inlay",
				"Block",
				Vector3.new(0.09, 0.06, chord),
				CFrame.new(x, H - FloorPlate.Inlay / 5 - 0.03, 0),
				cap
			)
		end
	elseif floor == "Stone" then
		-- каменные блоки по краю: внутренняя грань — у края площадки (r − Inset), верх ниже ступней
		for i = 0, 7 do
			local a = i / 8 * math.pi * 2
			piece(
				model,
				"Rim",
				"Block",
				Vector3.new(r * 0.62, H * 0.75, 0.5),
				CFrame.Angles(0, a, 0) * CFrame.new(0, H * 0.4, -r),
				if i % 2 == 0 then cap else frame
			)
		end
	elseif floor == "Marble" then
		-- прожилки и тонкий тёмный поясок; прожилка — хорда внутри верхнего диска (оба конца ≤ r − Inset − 0.1)
		local deck = r - FloorPlate.Inset - 0.1
		for i, spec in { { -0.3, 18, 0.9 }, { 0.15, -24, 0.7 }, { 0.45, 32, 0.5 } } do
			local cx, cz, a = spec[1] * r, (i - 2) * 0.2 * r, math.rad(spec[2])
			local along = math.abs(cx * math.sin(a) + cz * math.cos(a))
			local half = math.sqrt(math.max(0, along * along + deck * deck - cx * cx - cz * cz)) - along
			local len = math.min(2 * (r - 0.4) * spec[3], 2 * math.max(0, half))
			piece(
				model,
				"Inlay",
				"Block",
				Vector3.new(0.07, 0.05, len),
				CFrame.new(spec[1] * r, H - FloorPlate.Inlay / 5 - 0.025, (i - 2) * 0.2 * r)
					* CFrame.Angles(0, math.rad(spec[2]), 0),
				cap
			)
		end
		disc(model, "Ring", r + 0.05, 0.12, H * 0.35, cap)
	elseif floor == "Gold" then
		disc(model, "Ring", r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon) -- сияющий поясок у основания
	elseif floor == "Mythic" then
		disc(model, "Ring", r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon)
		for i = 0, 5 do -- кристаллы из боковой стенки, наклон наружу; верх ниже ступней
			local a = i / 6 * math.pi * 2 + 0.3
			local h = 0.4 + (i % 2) * 0.12
			local w = 0.3
			local rot = CFrame.Angles(math.rad(-18), math.rad(45), 0)
			local _, _, _, _, _, _, ra, rb, rc = rot:GetComponents()
			local up = (math.abs(ra) * w + math.abs(rb) * h + math.abs(rc) * w) / 2 -- полувысота повёрнутого кристалла
			piece(
				model,
				"Rim",
				"Block",
				Vector3.new(w, h, w),
				CFrame.Angles(0, a, 0) * CFrame.new(0, H - FloorPlate.Below - up, -(r + 0.15)) * rot,
				glow,
				Enum.Material.Neon
			)
		end
	elseif floor == "Diamond" then
		disc(model, "Ring", r + 0.15, 0.14, 0.12, glow, Enum.Material.Neon)
		top.Material = Enum.Material.Glass
		top.Color = hex(sig.slab, "7FC4EC")
		top.Transparency = 0.15
		-- гранёный венец: клинья по кругу, наклонены к центру
		for i = 0, 9 do
			local a = i / 10 * math.pi * 2
			piece(
				model,
				"Rim",
				"Wedge",
				Vector3.new(r * 0.5, 0.4, 0.3),
				CFrame.Angles(0, a, 0)
					* CFrame.new(0, H - FloorPlate.Below - 0.2, -(r + 0.05))
					* CFrame.Angles(0, math.pi, 0),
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

-- Радиус плиты под существом: width — ширина габарита, reach — вылет ног от центра (стадов показа).
function FloorPlate.Radius(width: number, reach: number): number
	local need = math.max(width / 2 + FloorPlate.Pad, reach + FloorPlate.Inset + FloorPlate.Margin)
	return math.clamp(need, FloorPlate.Min, FloorPlate.Max)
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
