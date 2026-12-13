-- Объявления: пойманный босс — всем на сервере (тост Notify) и на все серверы (MessagingService, тема
-- Rarities.BossAnnounce.Topic). Частота: сервер публикует не чаще раза в PublishGap секунд, чужие объявления
-- показывает не чаще раза в ShowGap секунд (лишние пропускаются). В Studio без доступа к API публикация молча не
-- проходит — свой сервер объявление получает всегда. Объявления о редком этаже (D74) сняты вместе с этажами (D101 шаг 4).
-- AnnounceService.Audience — подмена списка получателей, AnnounceService.Publish — подмена публикации (тесты).
-- Своё объявление, вернувшееся с MessagingService, узнаётся по метке сервера SERVER_ID (GUID при запуске), а не по
-- JobId: в Studio JobId пустой — объявление показывалось дважды (владелец 2026-11-29).
-- Пойманная особь (D100): Легендарный — строкой вверху у всех на своём сервере (Remotes.Announce, шаблон
-- Config/Rarities.Announce), Эпический и ниже — без объявления; пойманный босс — BossWon, на все серверы.
-- Тексты — сообщения Loc.Msg (D105): клиент собирает их на языке игрока.
-- Зависит от Config/Rarities, Config/GameConfig, Config/Items, Loc, Remotes, Util/Notify, Util/Log.

local HttpService = game:GetService("HttpService")
local MessagingService = game:GetService("MessagingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)

local AnnounceService = {}

AnnounceService.Audience = nil :: (() -> { any })?
AnnounceService.Publish = nil :: ((payload: { [string]: any }) -> ())?

local CFG = Rarities.BossAnnounce
local NAME_MAX = 40 -- длиннее имён Roblox не бывает: защита от мусора в чужом сообщении
local lastPublish, lastShow = -math.huge, -math.huge
local SERVER_ID = HttpService:GenerateGUID(false)

-- Текст объявления о боссе (Loc.Msg).
function AnnounceService.BossText(name: string, biome: number): Loc.Msg
	local def = GameConfig.Biomes[biome]
	return Loc.Msg(
		"Announce.BossCaught",
		name,
		if def and def.boss then Loc.Name(def.boss) else Loc.Msg("Announce.ZoneBoss", biome)
	)
end

local function everyone(): { any }
	local hook = AnnounceService.Audience
	return if hook then hook() else Players:GetPlayers()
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
function AnnounceService.RarityText(name: string, rarity: string, itemId: string): Loc.Msg?
	local key = Rarities.Announce[rarity]
	local def = Items[itemId]
	if not key or not def then
		return nil
	end
	return Loc.Msg(key, name, Loc.Name(def.displayName))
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
	return false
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
