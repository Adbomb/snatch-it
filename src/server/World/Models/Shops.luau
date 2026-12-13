-- Лавки безопасной зоны «Продажа» и «Аура» (D41; вид — D106, по картинкам владельца 2026-12-13): меши набора
-- World/ShopKit (scripts/blender/shops_kit.py), только оформление — механики здесь нет.
-- «Продажа» (SELL) — домик с бирюзовой черепичной крышей и фахверком: лента «MONSTER DROP-OFF», над коньком надпись
-- SELL и золотые «$», продавец за прилавком (весы, касса, книга, монеты), фонарь, табличка «SELL MONSTERS HERE»,
-- ящики, мешки, подушка «+ COINS», сундук с золотом, жёлоб для монет. «Аура» (AURA SHOP) — лавка волшебника:
-- ступенчатая крыша с рунами, вывеска «AURA SHOP», парящий кристалл с кольцами над крышей, вихрь вокруг лавки,
-- кристаллы, постаменты со сферами, чаши с огнём, прилавок с зельями.
-- Надписи — английский текст на SurfaceGui (D105: их переводит Roblox), не в мешах. Столкновение — невидимые бруски
-- набора. Детали набора: Plastic + LegoSquares (цвет в цветах вершин), золото — Metal, свечение — Neon, кристаллы —
-- цветное стекло. Вращающиеся детали получают теги Spin и Bob (анимирует ZoneController), фигурки продавцов — метку
-- ShopIdle (дыхание и поворот головы — ShopIdleController). Начало — середина основания на земле, лицо — сторона −Z.
-- Зависит от World/ShopKit.

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local ServerScriptService = game:GetService("ServerScriptService")

local ShopKit = require(ServerScriptService.Server.World.ShopKit)

export type Kind = "Sell" | "Aura"

local VARIANT = "LegoSquares"
local GOLD = Color3.fromRGB(236, 178, 58)
-- Цвет неоновых групп набора (меш белый в цветах вершин — цвет даёт деталь).
local NEON: { [string]: Color3 } = {
	SellGlow = Color3.fromHex("FFC46B"),
	AuraRune = Color3.fromHex("5FE6FF"),
	AuraFireV = Color3.fromHex("A45CFF"),
	AuraFireO = Color3.fromHex("FF9A3D"),
	AuraGlow = Color3.fromHex("8FF0FF"),
	AuraGem = Color3.fromHex("7FE3FF"),
	AuraRingA = Color3.fromHex("FF6BE0"),
	AuraRingB = Color3.fromHex("6FE8FF"),
	AuraOrbitA = Color3.fromHex("E77BFF"),
	AuraOrbitB = Color3.fromHex("7FD8FF"),
}
-- Кристаллы «Ауры» — цветное стекло (D106 п.4: неон засвечивался в белое, огранки не было видно).
local GLASS: { [string]: Color3 } = {
	AuraCrystalV = Color3.fromHex("D25CF0"),
	AuraCrystalC = Color3.fromHex("3FC8F0"),
}
local GLASS_TRANSPARENCY = 0.2
local ORBIT_TRANSPARENCY = 0.35 -- вихрь вокруг «Ауры» — полупрозрачный
local SPARKLES = "rbxasset://textures/particles/sparkles_main.dds" -- встроенная текстура Roblox
-- Шрифты с кириллицей и расширенной латиницей (D105, автоперевод): у LuckiestGuy и FredokaOne кириллицы нет — Roblox
-- подставлял тонкий запасной шрифт. Montserrat — шрифт Stud-UI.
local TITLE_FONT = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)
local SIGN_FONT = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold)

-- Вид табличек: шрифт, цвет текста и обводки (толщина обводки — доля высоты таблички в пикселях).
type LabelStyle = { font: Font, color: Color3, stroke: Color3?, ppu: number }
local LABEL: { [string]: LabelStyle } = {
	SellTitle = { font = TITLE_FONT, color = Color3.fromHex("FFD43B"), stroke = Color3.fromHex("6A3A10"), ppu = 24 },
	SellRibbon = { font = TITLE_FONT, color = Color3.fromHex("FFF4D6"), stroke = Color3.fromHex("6E1218"), ppu = 32 },
	SellBoard = { font = SIGN_FONT, color = Color3.fromHex("5A3418"), ppu = 48 },
	SellBoardSmall = { font = SIGN_FONT, color = Color3.fromHex("8A4A1C"), ppu = 48 },
	SellCushion = { font = TITLE_FONT, color = Color3.fromHex("FFD43B"), stroke = Color3.fromHex("10261A"), ppu = 48 },
	AuraTitle = { font = TITLE_FONT, color = Color3.fromHex("F4E9FF"), stroke = Color3.fromHex("3A1F70"), ppu = 28 },
	AuraBuy = { font = SIGN_FONT, color = Color3.fromHex("FFD43B"), stroke = Color3.fromHex("2A1A10"), ppu = 48 },
}

local templates: { [string]: MeshPart } = {}
local loaded = false

local Shops = {}

-- Загружает меши набора (параллельно, один раз). Меш, который не загрузился, пропускается.
function Shops.Preload()
	if loaded then
		return
	end
	loaded = true
	local left = 0
	for name, m in ShopKit.Meshes do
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
				warn("[Shops] меш не загрузился:", name, part)
			end
			left -= 1
		end)
	end
	while left > 0 do
		task.wait()
	end
end

-- Меш набора в рамке cf (для неподвижной отделки — начало лавки; деталь встаёт в свой центр из набора).
local function mesh(model: Model, name: string, cf: CFrame): MeshPart?
	local t = templates[name]
	local info = ShopKit.Meshes[name]
	if not t or not info then
		return nil
	end
	local p = t:Clone()
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = info.size
	p.CFrame = cf * CFrame.new(info.center)
	local glow = NEON[name]
	if glow then
		p.Material = Enum.Material.Neon
		p.Color = glow
		p.CastShadow = false
		if string.find(name, "Orbit") then
			p.Transparency = ORBIT_TRANSPARENCY
		end
	elseif GLASS[name] then
		p.Material = Enum.Material.Glass
		p.Color = GLASS[name]
		p.Transparency = GLASS_TRANSPARENCY
	elseif string.find(name, "Gold") then
		p.Material = Enum.Material.Metal
		p.Color = GOLD
	else
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = VARIANT
		p.Color = Color3.new(1, 1, 1)
	end
	p.Parent = model
	return p
end

-- Невидимая деталь (столкновение, источник света, табличка).
local function plain(model: Model, name: string, cf: CFrame, size: Vector3, collide: boolean): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Transparency = 1
	p.CanCollide = collide
	p.CanQuery = collide
	p.CanTouch = false
	p.CastShadow = false
	p.Size = size
	p.CFrame = cf
	p.Parent = model
	return p
end

-- Табличка: английский текст на лицевой стороне (−Z) невидимой пластины; переводит Roblox (AutoLocalize, D105).
local function label(model: Model, origin: CFrame, name: string, info: ShopKit.Label)
	local style = LABEL[name]
	local cf = origin * CFrame.new(info.center) * CFrame.Angles(0, math.rad(info.yaw), 0)
	local part = plain(model, name, cf, Vector3.new(info.size.X, info.size.Y, 0.1), false)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = style.ppu
	gui.LightInfluence = 0.2
	gui.AutoLocalize = true
	gui.Parent = part
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.TextScaled = true
	text.TextWrapped = true
	text.FontFace = style.font
	text.TextColor3 = style.color
	text.Text = info.text
	text.AutoLocalize = true
	text.Parent = gui
	if style.stroke then
		local stroke = Instance.new("UIStroke")
		stroke.Color = style.stroke
		stroke.Thickness = math.max(2, info.size.Y * style.ppu * 0.035)
		stroke.LineJoinMode = Enum.LineJoinMode.Round
		stroke.Parent = text
	end
end

-- Собирает лавку kind в рамке at (начало — середина основания на земле, лицо — −Z рамки) в parent.
function Shops.Build(kind: Kind, at: CFrame, parent: Instance): Model
	Shops.Preload()
	local shop = ShopKit[kind] :: ShopKit.Shop
	local model = Instance.new("Model")
	model.Name = if kind == "Sell" then "SellShop" else "AuraShop"
	local spinning: { [string]: boolean } = {}
	for _, s in shop.spin do
		spinning[s.name] = true
	end
	for name in ShopKit.Meshes do
		if string.sub(name, 1, #kind) == kind and not spinning[name] then
			mesh(model, name, at)
		end
	end
	for _, s in shop.spin do
		local tilt = CFrame.Angles(math.rad(s.tilt.X), math.rad(s.tilt.Y), math.rad(s.tilt.Z))
		local p = mesh(model, s.name, at * CFrame.new(s.at) * tilt)
		if p then
			CollectionService:AddTag(p, "Spin")
			p:SetAttribute("SpinSpeed", s.spin)
			if s.bob > 0 then
				CollectionService:AddTag(p, "Bob")
				p:SetAttribute("BobHeight", s.bob)
			end
			if s.name == "AuraGem" then
				local sparks = Instance.new("ParticleEmitter")
				sparks.Texture = SPARKLES
				sparks.Color = ColorSequence.new(Color3.fromHex("FFB8F0"), Color3.fromHex("9FE8FF"))
				sparks.LightEmission = 1
				sparks.Rate = 14
				sparks.Lifetime = NumberRange.new(1.2, 2)
				sparks.Speed = NumberRange.new(1, 2.5)
				sparks.SpreadAngle = Vector2.new(180, 180)
				sparks.Size =
					NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 0) })
				sparks.Parent = p
			end
		end
	end
	-- фигурки: метка ShopIdle — дыхание и поворот головы делает клиент (ShopIdleController, D106 п.7)
	for _, it in shop.idle do
		local p = model:FindFirstChild(it.name)
		if p then
			CollectionService:AddTag(p, "ShopIdle")
			p:SetAttribute("IdleKind", it.kind)
			p:SetAttribute("IdlePhase", if kind == "Sell" then 0 else 1.7) -- тело и голова — в одной фазе
			if it.pivot then
				p:SetAttribute("IdlePivot", (at * CFrame.new(it.pivot)).Position)
			end
		end
	end
	for i, c in shop.collide do
		plain(model, "Collider" .. i, at * CFrame.new((c.lo + c.hi) / 2), c.hi - c.lo, true)
	end
	for name, info in shop.labels do
		label(model, at, name, info)
	end
	for i, l in shop.lights do
		local holder = plain(model, "Light" .. i, at * CFrame.new(l.at), Vector3.one * 0.2, false)
		local light = Instance.new("PointLight")
		light.Color = Color3.fromHex(l.color)
		light.Range = l.range
		light.Brightness = l.brightness
		light.Shadows = false
		light.Parent = holder
	end
	model.WorldPivot = at
	model.Parent = parent
	return model
end

return Shops
