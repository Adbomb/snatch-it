-- Пробные монстры D107 (владелец 2026-12-19) — только Studio с GameConfig.DevMode, команда DevTools «Monster»: ставит вид
-- из Config/DevMonsters выбранной редкости в зону карты. Сборка — та же, что у предметов игры (ItemFactory: меши частей,
-- карты Looks, Motor6D, золото Legendary), но без реестра, профиля, подписи и таблиц поимки: корень — свой Part без ItemUid,
-- папка workspace.__DevMonsters (в место не сохраняется). Ходьбу и покой показывает клиент (Controllers/DevMonsterController)
-- по атрибутам модели Home и Walk: stand — покой вида, как на постаменте (клип, дыхание, моргание и живинки D114), walk —
-- проверочная походка и моргание. Веки — из Rigs[лицо].Lids. «Sphinx» — копия босса 4 рядом, для сравнения размера и цвета.
--   «Monster <вид> <Common|Rare|Epic|Legendary> <зона> [x z] [walk|stand] [копий]» — x поперёк зоны, z вглубь от её центра;
--   «Monster near <редкость> [walk|stand] [виды…]» — ряды перед игроком, лицом к нему (без видов — все);
--   «Monster Sphinx - <зона> [x z]»; «Monster off» — убрать всё.
-- Рост всех видов — как в игре (Shared/MonsterSize, D111): на постаменте двора, Легендарный — как на крыше.
-- Зависит от Config/DevMonsters, Config/GameConfig, Server/Util/ItemFactory, Services/BossService, World/MapLayout.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local Monsters = require(ReplicatedStorage.Shared.Config.DevMonsters) :: any
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local BossService = require(ServerScriptService.Server.Services.BossService)
local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
local MapLayout = require(ServerScriptService.Server.World.MapLayout)

local S = GameConfig.DevMonster
local FOLDER = "__DevMonsters"
local SPHINX_ZONE = 4

local DevMonsters = {}

local loaded: { [string]: { [string]: MeshPart } } = {}

-- Меши частей скелета id (первый раз — загрузка, ждёт сеть); nil и список частей, которые не загрузились.
local function meshesOf(id: string): ({ [string]: MeshPart }?, string)
	if loaded[id] then
		return loaded[id], ""
	end
	local rig = Monsters.Rigs[id]
	local out, pending, failed = {}, 0, {}
	local function load(name: string, mesh: string)
		pending += 1
		task.spawn(function()
			out[name] = ItemFactory.LoadCreaturePart(id, name, mesh)
			if not out[name] then
				table.insert(failed, name)
			end
			pending -= 1
		end)
	end
	for name, spec in rig.Parts do
		load(name, spec.mesh)
	end
	-- веки (D114): ItemFactory ставит их на голову сверх скелета, моргает клиент (DevMonsterController)
	for name, spec in rig.Lids or {} do
		load(name, spec.mesh)
	end
	while pending > 0 do
		task.wait()
	end
	if #failed > 0 then
		return nil, table.concat(failed, ", ")
	end
	loaded[id] = out
	return out, ""
end

local function folder(): Folder
	local f = workspace:FindFirstChild(FOLDER)
	if not f then
		f = Instance.new("Folder")
		f.Name = FOLDER
		f.Archivable = false
		f.Parent = workspace
	end
	return f :: Folder
end

-- Точка at на полу под ней (поворот сохраняется).
local function ground(at: CFrame): CFrame
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder() }
	local hit = workspace:Raycast(at.Position + Vector3.new(0, 40, 0), Vector3.new(0, -80, 0), params)
	return at.Rotation + Vector3.new(at.X, if hit then hit.Position.Y else at.Y, at.Z)
end

-- Место на полу зоны: x поперёк, z вглубь от центра; лицом ко входу в зону.
local function spot(zone: number, x: number, z: number): CFrame
	return ground(MapLayout.ZoneCFrame(zone) * CFrame.new(x, 0, z))
end

local function place(id: string, rarity: string, home: CFrame, walk: boolean, phase: number): (Model, number)
	local rig = Monsters.Rigs[id]
	-- рост игры (D111): как на постаменте двора, у Легендарного — как на крыше; Сфинкс — своего размера
	local onRoof = GameConfig.MonsterSize.RoofOnly[rarity]
	local k = if GameConfig.MonsterSize.Height[rarity]
		then MonsterSize.Fit(rig.Size, rarity, if onRoof then "Roof" else "Pedestal")
		else 1
	local model = Instance.new("Model")
	model.Name = id .. "_" .. rarity
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = rig.Size * k
	root.Transparency = 1
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root.CastShadow = false
	root.Anchored = true
	root.CFrame = home * CFrame.new(0, rig.Size.Y * k / 2, 0)
	root:SetAttribute("Rarity", rarity)
	local count = ItemFactory.BuildCreature(root, rig, meshesOf(id) :: any, k)
	ItemFactory.DressRarity(root, id, rarity)
	root.Parent = model
	model.PrimaryPart = root
	model:SetAttribute("Rig", id)
	model:SetAttribute("Home", home)
	model:SetAttribute("Walk", walk)
	model:SetAttribute("Phase", phase)
	CollectionService:AddTag(model, S.Tag)
	model.Parent = folder()
	return model, count
end

-- Виды species рядами перед первым игроком, лицом к нему.
local function near(rarity: string, walk: boolean, species: { string }): string
	local player = Players:GetPlayers()[1]
	local body = player and player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not body then
		return "нет игрока"
	end
	if #species == 0 then
		for name in Monsters.Species do
			table.insert(species, name)
		end
		table.sort(species)
	end
	local look = (body :: BasePart).CFrame.LookVector
	local front = CFrame.lookAt(Vector3.zero, Vector3.new(look.X, 0, look.Z)) + (body :: BasePart).Position
	local n, N = 0, S.Near
	local wide = math.max(1, (GameConfig.MonsterSize.Height[rarity] or 0) / N.Height) -- крупные — реже и дальше
	for i, name in species do
		local id = Monsters.Species[name] and Monsters.Species[name][rarity]
		if not id then
			return "нет вида или редкости: " .. name .. " " .. rarity
		end
		local _, failed = meshesOf(id)
		if failed ~= "" then
			return "меши не загрузились: " .. failed
		end
		local col, row = (i - 1) % N.Row, (i - 1) // N.Row
		local at = front
			* CFrame.new((col - (N.Row - 1) / 2) * N.Step * wide, 0, -(N.Ahead + row * N.Depth) * wide)
			* CFrame.Angles(0, math.pi, 0)
		place(id, rarity, ground(at), walk, i / #species)
		n += 1
	end
	return ("%s возле игрока: %d"):format(rarity, n)
end

function DevMonsters.Run(words: { string }): string
	if not RunService:IsStudio() then
		return "только в Studio"
	end
	local species, rarity, zone = words[2] or "", words[3] or "Common", tonumber(words[4]) or 0
	if species == "off" then
		folder():Destroy()
		return "монстры убраны"
	end
	if species == "near" then
		return near(rarity, words[4] == "walk", table.move(words, 5, #words, 1, {}))
	end
	if zone < 1 or zone > GameConfig.MapZones then
		return "нет зоны " .. tostring(words[4])
	end
	local x, z = tonumber(words[5]) or 0, tonumber(words[6]) or 0
	if species == "Sphinx" then
		local preview = BossService.Preview(SPHINX_ZONE)
		if not preview then
			return "нет модели Сфинкса"
		end
		local boss = preview:Clone()
		local root = boss.PrimaryPart or boss:FindFirstChildWhichIsA("BasePart") :: BasePart
		local box, size = boss:GetBoundingBox()
		local at = spot(zone, x, z)
		-- низ габарита модели — на пол
		boss:PivotTo(at * CFrame.new(0, root.Position.Y - (box.Position.Y - size.Y / 2), 0))
		boss.Parent = folder()
		return ("Сфинкс: рост %.1f"):format(size.Y)
	end
	local looks = Monsters.Species[species]
	local id = looks and (looks[rarity] or (rarity == "Rare" and looks.Common)) -- у Редкого лицо и карты Обычного
	if not id then
		return "нет вида или редкости: " .. species .. " " .. rarity
	end
	local meshes, failed = meshesOf(id)
	if not meshes then
		return "меши не загрузились: " .. failed
	end
	local copies = math.clamp(math.floor(tonumber(words[8]) or 1), 1, S.MaxCopies)
	local parts = 0
	for i = 1, copies do
		-- копии — рядами по S.Row поперёк зоны, шаг — по габариту вида
		local col, row = (i - 1) % S.Row, math.floor((i - 1) / S.Row)
		local step = math.max(meshes.Body.Size.X, Monsters.Rigs[id].Size.X) + S.Gap
		local _, count = place(id, rarity, spot(zone, x + col * step, z + row * step), words[7] ~= "stand", i / copies)
		parts += count
	end
	return ("%s %s: %d шт., MeshPart %d (на одного %d)"):format(id, rarity, copies, parts, parts // copies)
end

return DevMonsters
