-- Цирковая пушка D101 (шаг 7; превью и набор — scripts/blender/cannon_preview.py, принято владельцем 2026-12-11):
-- каменная плита, ступенчатый лафет, колёса, ствол с золотыми кольцами, манометр, фитиль с искрой, заводной ключ.
-- Корпус (плита, ложе, щёки) — детали Part с LegoSquares и столкновением; отделка — 5 мешей набора без столкновений:
-- Plastic с LegoSquares (цвет — в цветах вершин), золото — гладкий Metal (как у музея Б), искра — Neon. Ствол —
-- отдельная модель «Barrel»: её WorldPivot — на оси цапф, повёрнута на наклон ствола (LookVector — вдоль ствола к
-- дулу), шаг 8 поднимает ствол поворотом вокруг этой оси. Начало пушки — середина плиты на земле, дуло — в −z.
-- Зависит от World/CannonKit.

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local ServerScriptService = game:GetService("ServerScriptService")

local CannonKit = require(ServerScriptService.Server.World.CannonKit)

local VARIANT = "LegoSquares"
local TAG = "Cannon"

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
	barrel.WorldPivot = cf * Cannon.BarrelFrame()
	barrel.Parent = model
	model.WorldPivot = cf
	model:SetAttribute("Index", index)
	model:SetAttribute("Bore", CannonKit.Bore * 2) -- просвет дула между гранями
	CollectionService:AddTag(model, TAG)
	model.Parent = parent
	return model
end

return Cannon
