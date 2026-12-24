--!nocheck
-- Слепок музея, карты и чисел набора (D117 п. 1) — чтобы доказать, что правки переключателя не изменили старый музей
-- ни на одну деталь. Строит в Lune карту (WorldBuilder.Build), пять участков (PartBuilder.BuildPlot: корпус, места,
-- таблички, лампы, меши — деталями размера набора), лестницы и бортики крыши (RoofAccessService) и пишет строку на каждую
-- деталь: путь, класс, размер, место, цвет, материал, свет, атрибуты. Отдельно — все числа модулей Config.
-- Запуск из корня репозитория: lune run scripts/lune/dump_museum.luau <файл> [Old|X3]. Сравнить два файла — обычным diff.
-- Зависит от env, World/WorldBuilder, Util/PartBuilder, Services/RoofAccessService.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local roblox = Env.roblox
local out, set = process.args[1], process.args[2]
assert(out, "Укажи файл: lune run scripts/lune/dump_museum.luau <файл> [Old|X3]")
if set and Env.UseSet then
	Env.UseSet(set)
end

-- Сигналы детей и меши: у @lune/roblox их нет.
local noSignal = {
	Connect = function()
		return { Disconnect = function() end }
	end,
}
for _, name in { "ChildAdded", "ChildRemoved" } do
	roblox.implementProperty("Instance", name, function()
		return noSignal
	end, function() end)
end
-- точки ламп и подписей: Position и WorldPosition у Attachment здесь не считаются — пишем их атрибутами
for _, name in { "Position", "WorldPosition" } do
	roblox.implementProperty("Attachment", name, function(self)
		return self:GetAttribute("Set" .. name) or roblox.Vector3.zero
	end, function(self, value)
		self:SetAttribute("Set" .. name, value)
	end)
end
local function pivotOf(model)
	local main = model.PrimaryPart
	return if main then main.CFrame else model.WorldPivot
end
roblox.implementMethod("Model", "GetPivot", pivotOf)
roblox.implementMethod("Model", "PivotTo", function(model, at)
	local move = at * pivotOf(model):Inverse()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CFrame = move * part.CFrame
		end
	end
	model.WorldPivot = at
end)
roblox.implementMethod("Model", "ScaleTo", function(model, k)
	model:SetAttribute("ScaledTo", k)
end)
Env.Globals.Content = {
	fromUri = function(uri)
		return uri
	end,
}
Env.services.AssetService = {
	CreateMeshPartAsync = function(_, id)
		local part = roblox.Instance.new("MeshPart")
		part:SetAttribute("Mesh", tostring(id))
		return part
	end,
}

local function num(v: number): string
	local s = string.format("%.4f", v)
	return if s == "-0.0000" then "0.0000" else s
end

local function text(v): string
	local kind = typeof(v)
	if kind == "number" then
		return num(v)
	elseif kind == "CFrame" then
		local list = {}
		for _, x in { v:GetComponents() } do
			table.insert(list, num(x))
		end
		return table.concat(list, ",")
	elseif kind == "Vector3" then
		return num(v.X) .. "," .. num(v.Y) .. "," .. num(v.Z)
	elseif kind == "Vector2" then
		return num(v.X) .. "," .. num(v.Y)
	elseif kind == "Color3" then
		return num(v.R) .. "," .. num(v.G) .. "," .. num(v.B)
	end
	return tostring(v)
end

local READ = {
	BasePart = {
		"Size",
		"CFrame",
		"Color",
		"Material",
		"MaterialVariant",
		"Transparency",
		"CanCollide",
		"CanQuery",
		"CanTouch",
		"CastShadow",
		"Anchored",
	},
	Light = { "Color", "Range", "Brightness", "Enabled" },
	SpotLight = { "Angle", "Face" },
	TextLabel = { "Text", "TextColor3", "Size", "Position" },
	SurfaceGui = { "PixelsPerStud", "CanvasSize", "Face" },
	BillboardGui = { "MaxDistance", "Size" },
	ProximityPrompt = { "MaxActivationDistance" },
}

local RARITIES = { "Common", "Rare", "Epic" }
local lines = {}
local function dump(root)
	local function walk(node, path)
		local row = { path, node.ClassName }
		for class, props in READ do
			if node:IsA(class) then
				for _, prop in props do
					local ok, value = pcall(function()
						return node[prop]
					end)
					table.insert(row, prop .. "=" .. (if ok then text(value) else "нет"))
				end
			end
		end
		local names = {}
		for name, value in node:GetAttributes() do
			table.insert(names, "@" .. name .. "=" .. text(value))
		end
		table.sort(names)
		table.insert(row, table.concat(names, ";"))
		table.insert(lines, table.concat(row, " "))
		for _, c in node:GetChildren() do
			walk(c, path .. "/" .. c.Name)
		end
	end
	walk(root, root.Name)
end

-- Модули Config: все числа, строки и векторы по пути (функции пропускаются).
local function config(name)
	local seen = {}
	local function walk(value, path)
		if type(value) == "table" then
			if seen[value] then
				table.insert(lines, path .. " = см. " .. seen[value])
				return
			end
			seen[value] = path
			local keys = {}
			for k in value do
				table.insert(keys, k)
			end
			table.sort(keys, function(a, b)
				return tostring(a) < tostring(b)
			end)
			for _, k in keys do
				walk(value[k], path .. "." .. tostring(k))
			end
		elseif type(value) ~= "function" then
			table.insert(lines, path .. " = " .. text(value))
		end
	end
	local ok, module = pcall(Env.Require, "ReplicatedStorage.Shared." .. name)
	if ok then
		walk(module, name)
	else
		table.insert(lines, name .. " — не загрузился: " .. tostring(module))
	end
end

for _, name in
	{
		"Config.GameConfig",
		"Config.Throw",
		"Config.UITokens",
		"Config.MuseumLayoutB",
		"Config.Catch",
		"Config.MonsterLife",
		"Config.CaptureVfx",
		"MuseumSpace",
		"RoofSlots",
		"RoofBossRules",
		"MonsterSize",
	}
do
	config(name)
end

local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local PartBuilder = Env.Require("ServerScriptService.Server.Util.PartBuilder")
local WorldBuilder = Env.Require("ServerScriptService.Server.World.WorldBuilder")
for key, value in MapLayout do
	if type(value) ~= "table" and type(value) ~= "function" then
		table.insert(lines, "MapLayout." .. key .. " = " .. text(value))
	end
end
for i = 1, 5 do
	table.insert(lines, ("MapLayout.PlotCFrame.%d = %s"):format(i, text(MapLayout.PlotCFrame(i))))
end
local configs = #lines

local world = roblox.Instance.new("Folder")
world.Name = "World"
WorldBuilder.Build(world)
local plots = roblox.Instance.new("Folder")
plots.Name = "Plots"
plots.Parent = world
local list = {}
for i = 1, 5 do
	local parts = PartBuilder.BuildPlot(i, MapLayout.PlotCFrame(i), plots)
	-- занятые места всех редкостей: постаменты, полосы, таблички, лампы
	for slot = 1, i * 4 do
		local exhibit = roblox.Instance.new("Part")
		exhibit.Name = "Exhibit"
		exhibit:SetAttribute("ItemId", "Z4SporeWolf")
		exhibit:SetAttribute("Rarity", RARITIES[(slot + i) % #RARITIES + 1])
		exhibit:SetAttribute("Slot", slot)
		exhibit.Parent = parts.exhibits
		parts.showcases[slot]:SetAttribute("Occupied", true)
	end
	PartBuilder.SetLevel(parts, i * 2)
	table.insert(list, parts)
end
-- лестница и бортики крыши: служба берёт участки у PlotService
Env.Require("ServerScriptService.Server.Services.PlotService").GetPlots = function()
	return list
end
Env.Require("ServerScriptService.Server.Services.TimeService").Current = function()
	return { phase = "Day" }
end
Env.Require("ServerScriptService.Server.Services.RoofAccessService").Init()
dump(world)
-- совпадающие грани и число деталей самих музеев
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
-- части Lune не знают Position — проверке отдаются их снимки (как в check_canyon)
local function fakeRoot(root)
	local shots = {}
	local map = world:FindFirstChild("Map")
	local zones = map and map:FindFirstChild("Zones") -- трассу проверяет check_canyon
	for _, part in root:GetDescendants() do
		-- меш здесь — коробка своего размера, а не форма; его грани смотрит FaceCheck в Studio
		if part:IsA("Part") and part.Name ~= "Exhibit" and not (zones and part:IsDescendantOf(zones)) then -- монстры здесь — заглушки в одной точке
			table.insert(shots, {
				Name = part.Name,
				Parent = part.Parent,
				Shape = part.Shape,
				Transparency = part.Transparency,
				CFrame = part.CFrame,
				Size = part.Size,
				Position = part.CFrame.Position,
				IsA = function(_, class)
					return part:IsA(class)
				end,
			})
		end
	end
	return {
		GetDescendants = function()
			return shots
		end,
	}
end
local function facePairs(): number
	local pairsAll = 0
	for name, scan in { ["по осям"] = FaceCheck.Scan, ["под углом"] = FaceCheck.ScanAny } do
		local count, groups = scan(fakeRoot(world))
		pairsAll += count
		for key, g in groups do
			print(("  грани %s: %s — %d, %s"):format(name, key, g.n, tostring(g.example)))
		end
	end
	return pairsAll
end
for i, parts in list do
	local n = 0
	for _, d in parts.model:GetDescendants() do
		n += if d:IsA("BasePart") and d.Name ~= "Exhibit" then 1 else 0
	end
	print(("  музей %d, уровень %d: деталей %d"):format(i, i * 2, n))
end
print("Совпадающих граней в музеях и на площади: " .. facePairs())
for _, group in { world.Map, plots } do
	for _, child in group:GetChildren() do
		local n = 0
		for _, d in child:GetDescendants() do
			n += if d:IsA("BasePart") and d.Name ~= "Exhibit" then 1 else 0
		end
		print(("  %s: деталей %d"):format(child.Name, n))
	end
end

table.sort(lines)
fs.writeFile(out, table.concat(lines, "\n") .. "\n")
print(("Слепок: %d строк чисел, %d строк мира → %s"):format(configs, #lines - configs, out))
