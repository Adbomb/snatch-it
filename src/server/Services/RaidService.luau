-- Можно ли грабить музей (D126 п. 1): факты о хозяине из профиля — в чистое правило Shared/RaidRules.
-- Зависит от DataService, Shared/RaidRules, Shared/NewcomerRules, GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local NewcomerRules = require(ReplicatedStorage.Shared.NewcomerRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)

local RaidService = {}

-- Сколько монстров на постаментах и крыше: по профилю, поэтому тот, что сейчас в руках у вора, ещё в счёте.
local function displayed(data: any): number
	local count = 0
	for _, record in if data then data.items else {} do
		if type(record) == "table" and record.place == "slot" then
			count += 1
		end
	end
	return count
end

-- Почему хозяина owner нельзя грабить в Судную ночь event (GameTime.DoomEventId); nil — можно.
function RaidService.Block(owner: any, event: number?): RaidRules.Reason?
	local data = DataService.GetData(owner)
	return RaidRules.Block({
		student = RaidRules.IsStudent(data),
		newcomer = NewcomerRules.Protected(data, event, GameConfig.Newcomer.HintSeconds),
		robbed = event ~= nil and DataService.GetStat(owner, "lossEvent") == event,
		displayed = displayed(data),
		items = DataService.CountItems(owner),
	})
end

-- То же для вора: строка отказа или nil.
function RaidService.Refusal(owner: any, event: number?): string?
	local reason = RaidService.Block(owner, event)
	return if reason then RaidRules.Texts[reason] else nil
end

return RaidService
