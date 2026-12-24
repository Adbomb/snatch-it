-- Лист в задней стене музея ×3 (владелец 2026-12-24, D117): на графике 1 Roblox не рисует деталь, до ближнего края которой
-- дальше 520–560 стадов, и в арках далёких музеев вместо задней стены видно небо. Внутри стены спрятан тонкий лист её
-- цвета и материала, склеенный с кубиком у самого фасада (Layout.FarWall): ближний край у них общий, поэтому издалека лист
-- рисуется и закрывает просвет, а вблизи его не видно — он в толще стены. Без столкновений, запросов и тени; у игрока
-- внутри музея лист этого музея спрятан (Controllers/FarWallController): стена там умеет становиться прозрачной.
-- Музеи одинаковые: лист склеивается один раз, у остальных — копии. Не склеился — играем без него.
-- У раскладки без Layout.FarWall (старый музей) ничего не делает.
-- Зависит от GeometryService, Config/MuseumSet, Util/Log.

local GeometryService = game:GetService("GeometryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout
local Log = require(ServerScriptService.Server.Util.Log)

export type Museum = { building: Instance, origin: CFrame } -- origin — начало музея (середина фасада на земле)

local FarWalls = {}
FarWalls.Name = "FarWall"

-- Склеить лист с кубиком у музея museum: цвет и материал — его стены; nil и причина — не вышло.
local function glue(museum: Museum): (PartOperation?, string?)
	local spec = Layout.FarWall
	local wall = museum.building:FindFirstChild("Wall")
	if not spec or not wall or not wall:IsA("BasePart") then
		return nil, "no wall"
	end
	local function piece(lo: Vector3, hi: Vector3): BasePart
		local part = wall:Clone()
		part.Size = hi - lo
		part.CFrame = museum.origin * CFrame.new((lo + hi) / 2)
		return part
	end
	local half = Vector3.one * spec.Cube / 2
	local sheet, cube = piece(spec.Lo, spec.Hi), piece(spec.Corner - half, spec.Corner + half)
	local ok, result = pcall(function()
		return GeometryService:UnionAsync(sheet, { cube }, {
			CollisionFidelity = Enum.CollisionFidelity.Box,
			RenderFidelity = Enum.RenderFidelity.Precise,
			SplitApart = false,
		})
	end)
	sheet:Destroy()
	cube:Destroy()
	local union = ok and type(result) == "table" and result[1]
	if not union then
		return nil, tostring(result)
	end
	return union, nil
end

-- Поставить листы всем музеям (ждёт склейку). Возвращает, у скольких получилось.
function FarWalls.Build(museums: { Museum }): number
	local first = museums[1]
	if not Layout.FarWall or not first then
		return 0
	end
	local union, reason = glue(first)
	if not union then
		Log.Warn("FarWalls", "Лист задней стены не склеился: " .. tostring(reason))
		return 0
	end
	local at = first.origin:ToObjectSpace(union.CFrame)
	union.Name = FarWalls.Name
	union.Anchored = true
	union.CanCollide = false
	union.CanQuery = false
	union.CanTouch = false
	union.CastShadow = false
	for i, museum in museums do
		local own = if i == 1 then union else union:Clone()
		own.CFrame = museum.origin * at
		own.Parent = museum.building
	end
	return #museums
end

return FarWalls
