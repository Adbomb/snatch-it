-- Показ крыши музея (D112 п. 5–6) — только Studio, для кадров и приёмки: команда DevTools «RoofShow <участок 1…5> [биом
-- босса] [id1 id2 id3 id4]» ставит на крышу участка босса и четырёх Легендарных теми же правилами, что игра
-- (Shared/RoofSlots, Shared/RoofBossRules, MonsterSize «Roof»), но без владельца, профиля и реестра. У музея с тумбой у
-- входа (D117, набор X3) первый Легендарный встаёт на неё, а каменная статуя тумбы прячется. «RoofShow <участок> off»
-- всё убирает и возвращает статую. «RoofRaid host <вид…>» — тестовый хозяин на свободном участке с настоящими
-- Легендарными на крыше («вид:редкость» — на постаменте); «RoofRaid steal <userId> [номер]» — игрок крадёт с его крыши
-- теми же обработчиками, что подсказка «Украсть»; «RoofRaid off» — хозяин выходит. Возвращает размеры поставленного.
-- Таблица роста — scripts/lune/roof_heights.luau.
-- Зависит от BossService, PlotService, World/Models/MuseumB, Util/ItemFactory, Shared/RoofSlots, Shared/RoofBossRules,
-- Config/MuseumSet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)
local RoofBossRules = require(ReplicatedStorage.Shared.RoofBossRules)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local BossService = require(Server.Services.BossService)
local PlotService = require(Server.Services.PlotService)
local ItemFactory = require(Server.Util.ItemFactory)
local MuseumB = require(Server.World.Models.MuseumB)

local NAME = "RoofShow"
local DEFAULT = { "Z8CloudWhale", "Z12GeodeBasilisk", "Z1DaisywingDragonfly", "Z3PagodaCeratops" }

local DevRoof = {}

-- Статуя тумбы у входа: видна, пока на тумбе нет живого монстра (без тумбы — ничего).
local function showStatue(plot: PlotService.Plot, shown: boolean)
	local building = plot.model:FindFirstChild("Building")
	if building then
		MuseumB.ShowPlinthStatue(building, shown)
	end
end

local function monster(folder: Instance, plot: PlotService.Plot, index: number, itemId: string): string
	if not Items[itemId] then
		return "нет вида " .. itemId
	end
	local part = ItemFactory.Create(itemId, "Legendary", "Roof")
	part.Anchored = true
	part.CanCollide = false
	local height = part.Size.Y
	local onPlinth = if index == 1 then RoofSlots.Plinth(plot.floorOrigin, height, plot.index) else nil
	part.CFrame = onPlinth or RoofSlots.Frame(RoofSlots.Slot(index), plot.floorOrigin, height, plot.side)
	if onPlinth then
		showStatue(plot, false)
	end
	part.Parent = folder
	return ("%s %.1f × %.1f × %.1f"):format(itemId, part.Size.X, part.Size.Y, part.Size.Z)
end

local function boss(folder: Instance, plot: PlotService.Plot, zone: number): string
	local source = BossService.Preview(zone)
	if not source then
		return "босса биома " .. zone .. " нет"
	end
	local model = source:Clone()
	local _, full = model:GetBoundingBox()
	model:ScaleTo(RoofBossRules.Scale(full))
	local box, size = model:GetBoundingBox()
	local offset = model:GetPivot():ToObjectSpace(box)
	local origin = plot.floorOrigin * CFrame.new(0, -Layout.Size.Floor, 0)
	model:PivotTo(origin * RoofBossRules.BoxFrame(size) * offset:Inverse())
	model.Parent = folder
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
		if not PlayerSession.Join(host, { mock = true, veteran = true }) then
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
	end
	return "RoofRaid host | steal | off"
end

function DevRoof.Run(words: { string }): string
	local plot = PlotService.GetPlots()[tonumber(words[2]) or 0]
	if not plot then
		return "нет участка " .. tostring(words[2])
	end
	local old = plot.model:FindFirstChild(NAME)
	if old then
		old:Destroy()
	end
	showStatue(plot, true)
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
