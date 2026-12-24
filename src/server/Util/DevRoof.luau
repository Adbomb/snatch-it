-- Показ крыши музея (D112 п. 5–6) — только Studio, для кадров и приёмки: команда DevTools «RoofShow <участок 1…5> [биом
-- босса] [id1 id2 id3 id4]» ставит на крышу участка босса и четырёх Легендарных теми же правилами, что игра
-- (Shared/RoofSlots, Shared/RoofBossRules, MonsterSize «Roof»), но без владельца, профиля и реестра. У музея с тумбой у
-- входа (D117, набор X3) первый Легендарный встаёт на неё, а каменная статуя тумбы прячется (атрибут участка PlinthShow,
-- MuseumService.RefreshPlinth). Место, где уже стоит настоящий экспонат, пропускается. «RoofShow <участок> off» всё убирает
-- и возвращает статую. Монстры и босс живые, как в игре (атрибут LifeSeed, тег RoofBoss), но не предметы:
-- ни ItemUid, ни Slot у них нет, поэтому кража, доход и реестр их не видят. «MuseumFill <участок…|all> [off]» — то же для
-- замера: все 20 мест музея, крыша и босс (виды по кругу). «RoofRaid host [@2] <вид…>» — тестовый хозяин на свободном участке
-- (@2 — на участке 2) с настоящими Легендарными на крыше («вид:редкость» — на постаменте); «RoofRaid guard Door:Entrance
-- Trap:-42,48 …» — его защита (в подготовку); «RoofRaid steal <userId> [номер]» — игрок крадёт с его крыши теми же
-- обработчиками, что подсказка «Украсть»; «RoofRaid off» — хозяин выходит. Возвращает размеры поставленного.
-- Таблица роста — scripts/lune/roof_heights.luau.
-- Зависит от BossService, MuseumService, PlotService, RoofBossService, Util/ItemFactory, Util/PartBuilder,
-- Shared/RoofSlots, Shared/MonsterSize, Config/MuseumSet, World/MapLayout.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local BossService = require(Server.Services.BossService)
local MuseumService = require(Server.Services.MuseumService)
local PlotService = require(Server.Services.PlotService)
local RoofBossService = require(Server.Services.RoofBossService)
local ItemFactory = require(Server.Util.ItemFactory)
local PartBuilder = require(Server.Util.PartBuilder)
local MapLayout = require(Server.World.MapLayout)

local NAME = "RoofShow"
local FILL = "MuseumFill"
local DEFAULT = { "Z8CloudWhale", "Z12GeodeBasilisk", "Z1DaisywingDragonfly", "Z3PagodaCeratops" }

local DevRoof = {}

-- Монстр для показа встал на тумбу у входа или ушёл с неё: статую прячет и возвращает MuseumService.
local function markPlinth(plot: PlotService.Plot, taken: boolean)
	plot.model:SetAttribute("PlinthShow", if taken then true else nil)
	MuseumService.RefreshPlinth(plot)
end

local seeds = 0 -- у каждого монстра для показа своё зерно: моргают не в такт

local function lively(itemId: string, rarity: string, where: string): BasePart
	local part = ItemFactory.Create(itemId, rarity, where)
	seeds += 1
	part:SetAttribute("LifeSeed", 7919 * seeds % 1000003)
	part.Anchored = true
	part.CanCollide = false
	return part
end

local function monster(folder: Instance, plot: PlotService.Plot, index: number, itemId: string): string
	if not Items[itemId] then
		return "нет вида " .. itemId
	end
	local slot = RoofSlots.Slot(index)
	if plot.roofSpots[slot]:GetAttribute("Occupied") then
		return ("место %d занято экспонатом"):format(slot)
	end
	local part = lively(itemId, "Legendary", "Roof")
	part.CFrame = RoofSlots.Place(slot, plot.floorOrigin, part.Size.Y, plot.side, plot.index, false)
	local atPlinth = RoofSlots.AtPlinth(slot, false)
	if atPlinth then
		markPlinth(plot, true)
	end
	part.Parent = folder
	-- на место встал настоящий экспонат — монстр для показа уходит (подписка кончается вместе с папкой показа)
	local taken = plot.roofSpots[slot]:GetAttributeChangedSignal("Occupied"):Connect(function()
		if part.Parent and plot.roofSpots[slot]:GetAttribute("Occupied") then
			part:Destroy()
			if atPlinth then
				markPlinth(plot, false)
			end
		end
	end)
	part.Destroying:Once(function()
		taken:Disconnect()
	end)
	return ("%s %.1f × %.1f × %.1f"):format(itemId, part.Size.X, part.Size.Y, part.Size.Z)
end

local function boss(folder: Instance, plot: PlotService.Plot, zone: number): string
	local source = BossService.Preview(zone)
	if not source then
		return "босса биома " .. zone .. " нет"
	end
	local model = RoofBossService.Copy(plot, zone, source)
	if not model then
		return "босс биома " .. zone .. " не встал"
	end
	local _, full = source:GetBoundingBox()
	local _, size = model:GetBoundingBox()
	model.Parent = folder
	CollectionService:AddTag(model, RoofBossService.Tag)
	local tall = Layout.Boss.Height
	return ("%s %.1f × %.1f × %.1f (при росте %g — %.1f × %.1f)"):format(
		model.Name,
		size.X,
		size.Y,
		size.Z,
		tall,
		full.X * tall / full.Y,
		full.Z * tall / full.Y
	)
end

local host: any = nil
local places: { [number]: number } = {} -- номер вида в команде host → место

function DevRoof.Raid(words: { string }): string
	local DataService = require(Server.Services.DataService)
	local InventoryService = require(Server.Services.InventoryService)
	local ItemRegistry = require(Server.Services.ItemRegistry)
	local PlayerSession = require(Server.Services.PlayerSession)
	local TheftService = require(Server.Services.TheftService)
	local action = words[2]
	if action == "host" or action == "off" then
		if host then
			host.Parent = nil
			PlayerSession.Leave(host)
			host.Character:Destroy()
			host = nil
		end
		if action == "off" then
			return "хозяин вышел"
		end
		host = require(Server.Tests.TestPlayer).new("Хозяин")
		-- «@2» первым словом — на участке 2 (если он свободен): кража к соседу и к дальнему музею
		local wanted = tonumber(string.match(words[3] or "", "^@(%d)$"))
		local usual = MapLayout.PlotOrder
		if wanted then
			table.remove(words, 3)
			MapLayout.PlotOrder = table.move(usual, 1, #usual, 2, { wanted })
		end
		local ok, joined = pcall(PlayerSession.Join, host, { mock = true, veteran = true })
		MapLayout.PlotOrder = usual
		if not ok or not joined then
			return "хозяин не вошёл"
		end
		for index = 1, RoofSlots.Count do
			-- «вид» — Легендарный на крышу, «вид:редкость» — экспонат на постамент с тем же номером
			local itemId, rarity = table.unpack(string.split(words[2 + index] or "", ":"))
			places[index] = if rarity then index else RoofSlots.Slot(index)
			if itemId and Items[itemId] then
				local uid = "raid-" .. index .. "-" .. math.floor(os.clock() * 1000)
				DataService.AddItem(host, uid, {
					id = itemId,
					mods = {},
					place = "storage",
					rot = 0,
					acquiredAt = os.time(),
					source = "map",
					rarity = rarity or "Legendary",
				})
				ItemRegistry.Restore(uid, itemId, host.UserId, "storage", nil, nil, rarity or "Legendary")
				InventoryService.Handlers.Action(host, "Display", uid, places[index])
				task.wait(0.4)
			end
		end
		local plot = PlotService.GetPlotOf(host)
		return "хозяин на участке " .. plot.model.Name
	elseif action == "steal" and host then
		local thief = game:GetService("Players"):GetPlayerByUserId(tonumber(words[3]) or 0)
		local plot, slot = PlotService.GetPlotOf(host), places[tonumber(words[4]) or 1]
		TheftService.Handlers.Begin(thief, plot, slot)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		TheftService.Handlers.Complete(thief, plot, slot)
		return if ItemRegistry.GetCarriedBy(thief) then "украдено" else "не вышло"
	elseif action == "guard" and host then
		-- защита хозяина теми же обработчиками, что окно «Защита» (только в подготовку): музей — 10-го уровня
		local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
		local DefenseService = require(Server.Services.DefenseService)
		local plot, done = PlotService.GetPlotOf(host), {}
		DataService.GetData(host).museumLevel = 10
		PlotService.ShowLevel(plot, 10)
		for index = 3, #words do
			local kind, place = table.unpack(string.split(words[index], ":"))
			if DefenseRules.IsType(kind) then
				local x, z = string.match(place or "", "^(%-?[%d%.]+),(%-?[%d%.]+)$")
				local spot: any = if x then Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number) else place
				DefenseRules.Add(DataService.Defense(host).owned, kind, 10, 1)
				DefenseService.Handlers.Action(host, "Install", kind, spot)
				local installed = DefenseService.Handlers.Museum(host.UserId).installed[kind]
				table.insert(done, kind .. (if installed then " стоит" else " — отказ"))
				task.wait(0.4)
			end
		end
		return table.concat(done, ", ") .. "; " .. table.concat(host:Notices(), "; ")
	end
	return "RoofRaid host | guard | steal | off"
end

-- Заполнить музей участка plot: по монстру на каждое из 20 мест (постамент — по редкости), крыша и босс.
local function fill(plot: PlotService.Plot): number
	local folder = Instance.new("Folder")
	folder.Name = FILL
	local kinds = {}
	for id, def in Items do
		if not def.noDrop and MonsterSize.Pedestal(id, "Epic") then
			table.insert(kinds, id)
		end
	end
	table.sort(kinds)
	local rarities = { "Common", "Rare", "Epic" }
	local count = 0
	for _, showcase in plot.model:FindFirstChild("Showcases"):GetChildren() do
		local slot = showcase:GetAttribute("Slot")
		if slot and not showcase:GetAttribute("Occupied") then
			local rarity = if showcase:GetAttribute("Zone") == "Center" then "Epic" else rarities[slot % 3 + 1]
			local itemId = kinds[(slot + plot.index * 7) % #kinds + 1]
			PartBuilder.ShowPlace(showcase, itemId, rarity)
			local part = lively(itemId, rarity, "Pedestal")
			local top = showcase.Size.Y / 2 + PartBuilder.TopLift(showcase, itemId)
			part.CFrame = showcase.CFrame * CFrame.new(0, top + part.Size.Y / 2, 0)
			part.Parent = folder
			count += 1
			task.wait()
		end
	end
	for index = 1, RoofSlots.Count do
		monster(folder, plot, index, DEFAULT[(index + plot.index) % #DEFAULT + 1])
		count += 1
	end
	boss(folder, plot, ({ 2, 4, 10, 3, 5 })[plot.index] or 5)
	folder.Parent = plot.model
	return count
end

function DevRoof.Fill(words: { string }): string
	local total = 0
	for index, plot in PlotService.GetPlots() do
		if words[2] == "all" or table.find(words, tostring(index), 2) then
			for _, name in { FILL, NAME } do
				local old = plot.model:FindFirstChild(name)
				if old then
					old:Destroy()
				end
			end
			markPlinth(plot, false)
			PartBuilder.SetLevel(plot, plot.model:GetAttribute("MuseumLevel") or 1) -- постаменты — снова по экспонатам
			if words[#words] ~= "off" then
				total += fill(plot)
			end
		end
	end
	return ("монстров %d"):format(total)
end

function DevRoof.Run(words: { string }): string
	local plot = PlotService.GetPlots()[tonumber(words[2]) or 0]
	if not plot then
		return "нет участка " .. tostring(words[2])
	end
	for _, name in { FILL, NAME } do
		local old = plot.model:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	markPlinth(plot, false)
	PartBuilder.SetLevel(plot, plot.model:GetAttribute("MuseumLevel") or 1)
	if words[3] == "off" then
		return "крыша убрана"
	end
	local folder = Instance.new("Folder")
	folder.Name = NAME
	local out = {}
	for index = 1, RoofSlots.Count do
		local itemId = words[3 + index] or DEFAULT[index]
		if itemId ~= "-" then
			table.insert(out, monster(folder, plot, index, itemId))
		end
	end
	table.insert(out, boss(folder, plot, tonumber(words[3]) or 5))
	folder.Parent = plot.model
	return table.concat(out, "; ")
end

return DevRoof
