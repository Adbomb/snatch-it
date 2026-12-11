-- Объявления о редком этаже (D74, сигнал редкости; владелец 2026-11-27): «<имя> выбил <редкость> этаж!».
-- Мифический — всем на сервере (тост Notify); Алмазный — ещё и на все серверы (MessagingService, тема
-- FloorRarity.Announce.Topic). Частота: сервер публикует не чаще раза в PublishGap секунд, чужие объявления
-- показывает не чаще раза в ShowGap секунд (лишние пропускаются). Кому объявлять — Config/FloorRarity.Signal
-- (announce = "Server" | "Global"). В Studio без доступа к API публикация молча не проходит — свой сервер объявление
-- получает всегда.
-- AnnounceService.Audience — подмена списка получателей, AnnounceService.Publish — подмена публикации (тесты).
-- Своё объявление, вернувшееся с MessagingService, узнаётся по метке сервера SERVER_ID (GUID при запуске), а не по
-- JobId: в Studio JobId пустой — объявление показывалось дважды (владелец 2026-11-29, «выбил Алмазный этаж!» ×2).
-- Пойманная особь (D100): Легендарный — строкой вверху у всех на своём сервере (Remotes.Announce, шаблон
-- Config/Rarities.Announce), Эпический и ниже — без объявления; пойманный босс — BossWon, на все серверы.
-- Зависит от Config/FloorRarity, Config/Rarities, Config/Items, Remotes, Util/Notify, Util/Log.

local HttpService = game:GetService("HttpService")
local MessagingService = game:GetService("MessagingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local FloorRarity = require(ReplicatedStorage.Shared.Config.FloorRarity)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)

local AnnounceService = {}

AnnounceService.Audience = nil :: (() -> { any })?
AnnounceService.Publish = nil :: ((payload: { [string]: any }) -> ())?

local CFG = FloorRarity.Announce
local NAME_MAX = 40 -- длиннее имён Roblox не бывает: защита от мусора в чужом сообщении
local lastPublish, lastShow = -math.huge, -math.huge
local SERVER_ID = HttpService:GenerateGUID(false)

-- Текст объявления.
function AnnounceService.Text(name: string, key: string): string
	return ("%s выбил %s этаж!"):format(name, FloorRarity.Names[key])
end

-- Текст объявления о боссе.
function AnnounceService.BossText(name: string, biome: number): string
	local def = GameConfig.Biomes[biome]
	return ("%s выбил БОССА: %s!"):format(
		name,
		if def and def.boss then def.boss else "босс биома " .. biome
	)
end

local function everyone(): { any }
	local hook = AnnounceService.Audience
	return if hook then hook() else Players:GetPlayers()
end

local function show(name: string, key: string)
	local text = AnnounceService.Text(name, key)
	for _, player in everyone() do
		Notify.Send(player, text, "Go")
	end
end

-- Игрок player выбил босса зоны zone (D75): всем на сервере и на все серверы (с тем же ограничением частоты).
function AnnounceService.BossWon(player: any, zone: number)
	local name = player.DisplayName or player.Name
	local text = AnnounceService.BossText(name, zone)
	for _, other in everyone() do
		Notify.Send(other, text, "Go")
	end
	local now = os.clock()
	if now - lastPublish < CFG.PublishGap then
		return
	end
	lastPublish = now
	local payload = { name = name, boss = zone, job = SERVER_ID }
	local hook = AnnounceService.Publish
	if hook then
		hook(payload)
		return
	end
	task.spawn(function()
		local ok, err = pcall(MessagingService.PublishAsync, MessagingService, CFG.Topic, payload)
		if not ok then
			Log.Debug(
				"AnnounceService",
				"объявление о боссе на другие серверы не ушло: " .. tostring(err)
			)
		end
	end)
end

-- Текст объявления о пойманной особи редкости rarity (D100) или nil — такую редкость не объявляют.
function AnnounceService.RarityText(name: string, rarity: string, itemId: string): string?
	local template = Rarities.Announce[rarity]
	local def = Items[itemId]
	if not template or not def then
		return nil
	end
	return template:format(name, def.displayName)
end

-- Игрок player поймал особь редкости rarity (D100): Легендарный — строкой вверху у всех на своём сервере
-- (Remotes.Announce, клиент — AnnounceController); Эпический и ниже — без объявления. На другие серверы не уходит.
function AnnounceService.RarityWon(player: any, rarity: string, itemId: string): boolean
	local text = AnnounceService.RarityText(player.DisplayName or player.Name, rarity, itemId)
	if not text then
		return false
	end
	for _, other in everyone() do
		Remotes.FireClient(Remotes.Names.Announce, other, text, rarity)
	end
	return true
end

-- Игрок player выбил этаж редкости key: объявление по правилу его редкости (у частых редкостей объявления нет).
function AnnounceService.FloorWon(player: any, key: string)
	local signal = FloorRarity.Signal[key]
	local scope = signal and signal.announce
	if not scope then
		return
	end
	local name = player.DisplayName or player.Name
	show(name, key)
	if scope ~= "Global" then
		return
	end
	local now = os.clock()
	if now - lastPublish < CFG.PublishGap then
		return -- слишком часто: на другие серверы не уходит
	end
	lastPublish = now
	local payload = { name = name, rarity = key, job = SERVER_ID }
	local hook = AnnounceService.Publish
	if hook then
		hook(payload)
		return
	end
	task.spawn(function()
		local ok, err = pcall(MessagingService.PublishAsync, MessagingService, CFG.Topic, payload)
		if not ok then
			Log.Debug(
				"AnnounceService",
				"объявление на другие серверы не ушло: " .. tostring(err)
			)
		end
	end)
end

-- Объявление с другого сервера: проверка содержимого и частоты. Возвращает, показано ли оно.
function AnnounceService.Receive(data: any): boolean
	if type(data) ~= "table" or type(data.name) ~= "string" or #data.name == 0 or #data.name > NAME_MAX then
		return false
	end
	if type(data.boss) == "number" and data.boss == math.floor(data.boss) and data.boss >= 1 and data.boss <= 10 then
		if data.job == SERVER_ID then
			return false
		end
		local t = os.clock()
		if t - lastShow < CFG.ShowGap then
			return false
		end
		lastShow = t
		local text = AnnounceService.BossText(data.name, data.boss)
		for _, other in everyone() do
			Notify.Send(other, text, "Go")
		end
		return true
	end
	if type(data.rarity) ~= "string" then
		return false
	end
	local signal = FloorRarity.Signal[data.rarity]
	if not signal or signal.announce ~= "Global" or #data.name == 0 or #data.name > NAME_MAX then
		return false
	end
	if data.job == SERVER_ID then
		return false -- своё объявление этот сервер уже показал
	end
	local now = os.clock()
	if now - lastShow < CFG.ShowGap then
		return false
	end
	lastShow = now
	show(data.name, data.rarity)
	return true
end

-- Метка этого сервера в объявлениях (тесты: своё объявление не показывается второй раз).
function AnnounceService.ServerId(): string
	return SERVER_ID
end

-- Сброс счётчиков частоты (тесты).
function AnnounceService.Reset()
	lastPublish, lastShow = -math.huge, -math.huge
end

function AnnounceService.Init()
	task.spawn(function()
		local ok, err = pcall(function()
			MessagingService:SubscribeAsync(CFG.Topic, function(message)
				AnnounceService.Receive(message.Data)
			end)
		end)
		if not ok then
			Log.Debug(
				"AnnounceService",
				"подписка на объявления не удалась: " .. tostring(err)
			)
		end
	end)
end

return AnnounceService
