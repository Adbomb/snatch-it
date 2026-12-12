-- Цирковая пушка D101 (шаг 7; превью и набор — scripts/blender/cannon_preview.py, принято владельцем 2026-12-11):
-- каменная плита, ступенчатый лафет, колёса, ствол с золотыми кольцами, манометр, фитиль с искрой, заводной ключ.
-- Корпус (плита, ложе, щёки) — детали Part с LegoSquares и столкновением; отделка — 5 мешей набора без столкновений:
-- Plastic с LegoSquares (цвет — в цветах вершин), золото — гладкий Metal (как у музея Б), искра — Neon. Ствол —
-- отдельная модель «Barrel»: её WorldPivot — на оси цапф, повёрнута на наклон ствола (LookVector — вдоль ствола к
-- дулу), шаг 8 поднимает ствол поворотом вокруг этой оси. Начало пушки — середина плиты на земле, дуло — в −z.
-- Табличка «Sign» (D101 шаг 8) — тёмная плашка на плите за лафетом, лицом к площади: имя владельца участка или
-- «Свободно» (SetOwner); на ней же подсказка «В пушку» (ThrowService). Места игрока: Seat — в стволе у казны
-- (лёжа головой к дулу), Muzzle — срез дула, Exit — рядом с пушкой со стороны площади. Манометр (шаг 9) — свои
-- детали ствола поверх запечённого: циферблат, шкала и стрелка «Needle», которую клиент ведёт со шкалой заряда.
-- Зависит от World/CannonKit, Config/Throw (Cannon).

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local ServerScriptService = game:GetService("ServerScriptService")

local CannonKit = require(ServerScriptService.Server.World.CannonKit)
local Throw = require(game:GetService("ReplicatedStorage").Shared.Config.Throw)

local VARIANT = "LegoSquares"
local TAG = "Cannon"
-- Табличка: плашка на верхе плиты (0.9) встык, за лафетом (задние щёки — до z 6), шрифт и цвета — как у табличек мест
local SIGN = { lo = Vector3.new(-3, 0.9, 7.1), hi = Vector3.new(3, 2.7, 7.4), plate = "1A2440", stroke = "0B1020" }
local SIGN_TEXT = { free = "6FE3F2", taken = "FFFFFF" }
-- Манометр (D101 шаг 9): в наборе стрелка запечена в меш — поверх лицевой стороны циферблата ставится своя (детали
-- ствола, двигаются с ним): белый диск (закрывает запечённые шкалу и стрелку), красная и зелёная шкала, стрелка
-- «Needle» и вложение «Dial» — ось стрелки (клиент вращает её со шкалой заряда). Центр циферблата — по превью:
-- на стволе (v 1.8, w −3 в рамке ствола) и на шейке 1.65 вверх; лицом к площади (+z). Слои по z от центра — встык.
local DIAL = {
	on = Vector3.new(0, 1.8, 3), -- в осях ствола (BarrelFrame): сверху задней ступени
	neck = 1.65,
	face = { z0 = 0.34, z1 = 0.52, radius = 1.03, color = "F4F1E6" },
	scales = {
		{ lo = Vector3.new(-0.76, 0.05, 0.52), hi = Vector3.new(-0.12, 0.5, 0.58), color = "E8413C" },
		{ lo = Vector3.new(0.12, 0.05, 0.52), hi = Vector3.new(0.76, 0.5, 0.58), color = "36C35A" },
	},
	needle = { size = Vector3.new(0.14, 0.88, 0.06), at = Vector3.new(0, 0.32, 0.61), color = "1E2233" },
	rest = 70, -- в покое стрелка у низа шкалы (влево), градусы; клиент ведёт её от +Needle к −Needle
}
local HEAVY = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)

local templates: { [string]: MeshPart } = {}
local loaded = false

local Cannon = {}

Cannon.Tag = TAG

-- Загружает 5 мешей набора (параллельно, один раз). Меш, который не загрузился, пропускается — корпус останется.
function Cannon.Preload()
	if loaded then
		return
	end
	loaded = true
	local left = 0
	for name, m in CannonKit.Meshes do
		left += 1
		task.spawn(function()
			local ok, part = pcall(function()
				return AssetService:CreateMeshPartAsync(Content.fromUri(m.mesh), {
					CollisionFidelity = Enum.CollisionFidelity.Box,
					RenderFidelity = Enum.RenderFidelity.Automatic,
				})
			end)
			if ok and part then
				part.Name = name
				templates[name] = part
			else
				warn("[Cannon] меш не загрузился:", name, part)
			end
			left -= 1
		end)
	end
	while left > 0 do
		task.wait()
	end
end

-- Рамка ствола в осях пушки: на оси цапф, наклон Elev (LookVector — к дулу, вверх и в −z).
function Cannon.BarrelFrame(): CFrame
	return CFrame.new(CannonKit.Pivot) * CFrame.Angles(math.rad(CannonKit.Elev), 0, 0)
end

local function mesh(name: string, info: CannonKit.Mesh, cf: CFrame, parent: Instance)
	local t = templates[name]
	if not t then
		return
	end
	local p = t:Clone()
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = info.size
	p.CFrame = cf * CFrame.new(info.center)
	if info.material == "Gold" then
		p.Material = Enum.Material.Metal
		p.Color = Color3.fromHex(CannonKit.Gold)
	elseif info.material == "Neon" then
		p.Material = Enum.Material.Neon
		p.Color = Color3.fromHex(CannonKit.Spark)
		p.CastShadow = false
	else
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = VARIANT
		p.Color = Color3.new(1, 1, 1)
	end
	p.Parent = parent
end

local function dialPart(name: string, size: Vector3, cf: CFrame, color: string, parent: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = size
	p.CFrame = cf
	p.Color = Color3.fromHex(color)
	p.Material = Enum.Material.Plastic
	p.MaterialVariant = VARIANT
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- Циферблат манометра поверх запечённого: рамка dial — центр, x вправо, y вверх, z к площади (+z пушки).
local function buildDial(cf: CFrame, barrel: Model)
	local center = (Cannon.BarrelFrame() * DIAL.on) + Vector3.new(0, DIAL.neck, 0)
	local dial = cf * CFrame.new(center)
	local f = DIAL.face
	local face = dialPart(
		"DialFace",
		Vector3.new(f.z1 - f.z0, f.radius * 2, f.radius * 2),
		dial * CFrame.new(0, 0, (f.z0 + f.z1) / 2) * CFrame.Angles(0, math.pi / 2, 0), -- ось цилиндра (x) — вдоль z
		f.color,
		barrel
	)
	face.Shape = Enum.PartType.Cylinder
	for i, sc in DIAL.scales do
		dialPart("DialScale" .. i, sc.hi - sc.lo, dial * CFrame.new((sc.lo + sc.hi) / 2), sc.color, barrel)
	end
	local n = DIAL.needle
	dialPart("Needle", n.size, dial * CFrame.Angles(0, 0, math.rad(DIAL.rest)) * CFrame.new(n.at), n.color, barrel)
	local axis = Instance.new("Attachment")
	axis.Name = "Dial"
	axis.CFrame = face.CFrame:ToObjectSpace(dial)
	axis.Parent = face
	barrel:SetAttribute("NeedleAt", n.at) -- центр стрелки от оси (клиент ставит её по углу)
end

-- Места игрока в мире для пушки в рамке cf (начало пушки): в стволе у казны (корень лёжа, голова к дулу), срез дула
-- (откуда вылет) и выход рядом с пушкой (точка на земле).
function Cannon.SeatFrame(cf: CFrame): CFrame
	return cf * Cannon.BarrelFrame() * CFrame.new(0, 0, Throw.Cannon.Seat) * CFrame.Angles(-math.pi / 2, 0, 0)
end

function Cannon.MuzzlePoint(cf: CFrame): Vector3
	return (cf * Cannon.BarrelFrame() * CFrame.new(0, 0, -CannonKit.Muzzle)).Position
end

function Cannon.ExitPoint(cf: CFrame): Vector3
	return (cf * CFrame.new(Throw.Cannon.Exit)).Position
end

-- Табличка пушки: имя владельца участка или «Свободно» (name nil или пустое).
function Cannon.SetOwner(model: Model, name: string?)
	local sign = model:FindFirstChild("Sign")
	local label = sign and sign:FindFirstChild("Gui") and sign.Gui:FindFirstChild("Owner")
	if not label then
		return
	end
	local taken = type(name) == "string" and name ~= ""
	label.Text = if taken then name :: string else "Свободно"
	label.TextColor3 = Color3.fromHex(if taken then SIGN_TEXT.taken else SIGN_TEXT.free)
end

local function buildSign(cf: CFrame, parent: Instance)
	local sign = Instance.new("Part")
	sign.Name = "Sign"
	sign.Anchored = true
	sign.Size = SIGN.hi - SIGN.lo
	sign.CFrame = cf * CFrame.new((SIGN.lo + SIGN.hi) / 2)
	sign.Color = Color3.fromHex(SIGN.plate)
	sign.Material = Enum.Material.SmoothPlastic -- табличка с текстом (исключение из Plastic + LegoSquares)
	sign.TopSurface = Enum.SurfaceType.Smooth
	sign.BottomSurface = Enum.SurfaceType.Smooth
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Gui"
	gui.Face = Enum.NormalId.Back -- +z: к площади
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 60
	gui.LightInfluence = 0
	gui.MaxDistance = 160
	gui.Parent = sign
	local label = Instance.new("TextLabel")
	label.Name = "Owner"
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(0.06, 0.12)
	label.Size = UDim2.fromScale(0.88, 0.76)
	label.FontFace = HEAVY
	label.TextScaled = true
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromHex(SIGN.stroke)
	stroke.Thickness = 3
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	stroke.Parent = label
	sign.Parent = parent
	return sign
end

-- Пушка index в рамке cf (начало — середина плиты на земле, −z — к обрыву).
function Cannon.Build(cf: CFrame, parent: Instance, index: number): Model
	Cannon.Preload()
	local model = Instance.new("Model")
	model.Name = "Cannon_" .. index
	for i, box in CannonKit.Parts do
		local p = Instance.new("Part")
		p.Name = "Body" .. i
		p.Anchored = true
		p.Size = box.hi - box.lo
		p.CFrame = cf * CFrame.new((box.lo + box.hi) / 2)
		p.Color = Color3.fromHex(box.color)
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = VARIANT
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		p.Parent = model
	end
	local barrel = Instance.new("Model")
	barrel.Name = "Barrel"
	for name, info in CannonKit.Meshes do
		mesh(name, info, cf, if info.barrel then barrel else model)
	end
	buildDial(cf, barrel)
	barrel.WorldPivot = cf * Cannon.BarrelFrame()
	barrel.Parent = model
	buildSign(cf, model)
	Cannon.SetOwner(model, nil)
	model.WorldPivot = cf
	model:SetAttribute("Index", index)
	model:SetAttribute("Bore", CannonKit.Bore * 2) -- просвет дула между гранями
	CollectionService:AddTag(model, TAG)
	model.Parent = parent
	return model
end

return Cannon
