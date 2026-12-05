--!nocheck
-- Выгрузка кусков каньонов зон 5–12 для мешей Blender (D88 п.2): Canyon.Generate по WorldBuilder.CanyonOptions(зона, k)
-- — те же бруски, что строит Part-версия на карте. В JSON — всё, что станет мешем: стены (Walls), верхний слой (Layer),
-- накладки (Overlays), трава (Grass) и растения (у каждого — номер места). Пол и бруски столкновений остаются деталями:
-- только их число. Координаты — от начала куска (ось трассы, верх пола, середина куска по z), оси Roblox.
-- Запуск из корня репозитория: lune run scripts/lune/export_canyon_pieces.luau <папка> [зоны через пробел]
-- Пишет <папка>/zone<N>.json: { zone, pieces = { { k, origin, floor, collide, bricks } } }.
-- Зависит от env, World/Models/Canyon, World/WorldBuilder, World/MapLayout.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")

local roblox = Env.roblox
local CFrame = roblox.CFrame

local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local Canyon = Env.Require("ServerScriptService.Server.World.Models.Canyon")
local WorldBuilder = Env.Require("ServerScriptService.Server.World.WorldBuilder")
local CanyonMeshes = Env.Require("ServerScriptService.Server.World.CanyonMeshes")

-- Generate не смотрит на меши, но на всякий случай — Part-версия
CanyonMeshes.Walls = {}
CanyonMeshes.PlantPlaces = {}

local out = process.args[1] or "canyon_pieces"
local zones = {}
for i = 2, #process.args do
	table.insert(zones, tonumber(process.args[i]))
end
if #zones == 0 then
	zones = { 5, 6, 7, 8, 9, 10, 11, 12 }
end
if not fs.isDir(out) then
	fs.writeDir(out)
end

local function hex(c): string
	return string.format("%02X%02X%02X", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end

local function r4(v: number): number
	return math.round(v * 10000) / 10000
end

local function pack(brick, group: string, origin, place: number?)
	local cf = origin:Inverse() * brick.cframe
	local comps = { cf:GetComponents() }
	for i, v in comps do
		comps[i] = r4(v)
	end
	local material = if brick.material then tostring(brick.material):match("([^%.]+)$") else "Plastic"
	return {
		g = group,
		n = brick.name or "",
		s = { r4(brick.size.X), r4(brick.size.Y), r4(brick.size.Z) },
		c = comps,
		col = hex(brick.color),
		m = material,
		v = brick.variant,
		sh = brick.shape or "Block",
		t = brick.transparency or 0,
		cl = brick.collide,
		sd = brick.shadow,
		light = brick.light ~= nil or nil,
		p = place,
	}
end

for _, index in zones do
	local pieces = {}
	for k = 0, MapLayout.ZoneSegments - 1 do
		local opts = WorldBuilder.CanyonOptions(index, k)
		local L = opts.length or MapLayout.ZoneSegment
		local origin = CFrame.new(opts.originX or 0, opts.floorY, opts.start - L / 2)
		local res = Canyon.Generate(index, opts)
		local bricks = {}
		for _, group in { "Walls", "Layer", "Overlays", "Grass" } do
			for _, brick in res.groups[group] do
				table.insert(bricks, pack(brick, group, origin))
			end
		end
		for pi, placement in res.plants do
			for _, brick in placement.bricks do
				local b = pack(brick, "Plants", origin, pi)
				b.model = placement.model
				table.insert(bricks, b)
			end
		end
		local o = origin.Position
		table.insert(pieces, {
			k = k,
			origin = { o.X, o.Y, o.Z },
			floor = #res.groups.Floor,
			collide = #res.collide,
			plants = #res.plants,
			bricks = bricks,
		})
		print(
			("зона %d, кусок %d: брусков в меш %d, пол %d, столкновений %d, растений %d"):format(
				index,
				k,
				#bricks,
				#res.groups.Floor,
				#res.collide,
				#res.plants
			)
		)
	end
	fs.writeFile(out .. "/zone" .. index .. ".json", serde.encode("json", { zone = index, pieces = pieces }))
end
