-- Что действует от покупок за Robux (D143): множитель силы (качание и приземление — GymService.Gain), множитель денег
-- экспонатов и крыши (IncomeService: пропуск, усиление и праздник прибавляют по одному, не больше ×4), срок вылупления
-- (ThrowService) и вид VIP (атрибут игрока VIP). Пропуска ставит StoreService — ответ Roblox, каждый вход заново; купленное
-- действует и при Store.Live = false.
-- Усиление — секунды в профиле (store.boost), идут только в игре. Праздник (Money Party) — очередь отрезков: покупатель и
-- сколько осталось. Остаток своих отрезков лежит и в профиле покупателя (store.party): сервер закрылся или упал — при
-- следующем входе он станет личным усилением (StoreRules.Normalize); ушёл сам, а сервер живёт — праздник идёт дальше без него.
-- Время двигает Tick — его зовёт такт дохода (IncomeService). Зависит от DataService, Shared/StoreRules.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local DataService = require(ServerScriptService.Server.Services.DataService)

local PerkService = {}

local passes: { [any]: StoreRules.Passes } = {}
local party: { { user: number, left: number } } = {} -- идёт первый отрезок, остальные ждут
local closing = false

-- ── Пропуска ─────────────────────────────────────────────────────────────────────────────────────────────────

-- Купленные пропуска игрока: ключ товара → true.
function PerkService.Passes(player: any): StoreRules.Passes
	return passes[player] or {}
end

function PerkService.SetPass(player: any, key: string, owned: boolean)
	local own = passes[player]
	if not own then
		own = {}
		passes[player] = own
	end
	own[key] = if owned then true else nil :: any
	if StoreRules.Config.Products[key].perk == "VIP" then
		player:SetAttribute("VIP", if owned then true else nil)
	end
end

local function has(player: any, perk: string): boolean
	for key in PerkService.Passes(player) do
		if StoreRules.Config.Products[key].perk == perk then
			return true
		end
	end
	return false
end

-- ── Множители ────────────────────────────────────────────────────────────────────────────────────────────────

function PerkService.Strength(player: any): number
	return StoreRules.Strength(PerkService.Passes(player))
end

function PerkService.Money(player: any): number
	local record = DataService.Store(player)
	return StoreRules.Money(has(player, "Money"), record ~= nil and record.boost > 0, #party > 0)
end

-- Доля срока вылупления.
function PerkService.Hatch(player: any): number
	return if has(player, "Hatch") then StoreRules.Config.HatchShare else 1
end

-- ── Праздник ─────────────────────────────────────────────────────────────────────────────────────────────────

-- Сколько секунд праздника осталось всего.
function PerkService.PartyLeft(): number
	local total = 0
	for _, part in party do
		total += part.left
	end
	return total
end

-- Начать праздник покупателя player на seconds: ещё один идёт — встаёт за ним.
function PerkService.StartParty(player: any, seconds: number)
	table.insert(party, { user = player.UserId, left = seconds })
	local record = DataService.Store(player)
	if record then
		record.party += seconds
	end
end

-- Профиль готов. Купил праздник, вышел и вернулся на тот же сервер, пока праздник идёт: остаток снова за ним.
function PerkService.OnPlayerLoaded(player: any)
	local record = DataService.Store(player)
	for _, part in if record then party else {} do
		if part.user == player.UserId then
			(record :: any).party += part.left
		end
	end
end

-- Прошло seconds секунд игры: праздник и усиления игроков players.
function PerkService.Tick(players: { any }, seconds: number)
	local now = party[1]
	for _, player in players do
		local record = DataService.Store(player)
		if record then
			record.boost = math.max(record.boost - seconds, 0)
			if now and now.user == player.UserId then
				record.party = math.max(record.party - math.min(seconds, now.left), 0)
			end
		end
	end
	if now then
		now.left -= seconds
		if now.left <= 0 then
			table.remove(party, 1)
		end
	end
end

-- ── Выход ────────────────────────────────────────────────────────────────────────────────────────────────────

-- Последняя запись профиля. keep — сервер закрывается: остаток праздника остаётся в профиле покупателя.
local function settle(player: any, keep: boolean)
	local record = DataService.Store(player)
	if record and not keep then
		record.party = 0
	end
end

-- Игрок ушёл сам. Последний на сервере — сервер закроется вслед за ним: остаток праздника — его.
function PerkService.OnPlayerLeaving(player: any)
	local alone = true
	for _, other in Players:GetPlayers() do
		if other ~= player then
			alone = false
		end
	end
	local keep = closing or alone
	settle(player, keep)
	if keep then -- вернётся на этот же сервер раньше, чем тот закроется, — второй раз не получит
		for i = #party, 1, -1 do
			if party[i].user == player.UserId then
				table.remove(party, i)
			end
		end
	end
	passes[player] = nil
end

function PerkService.Init()
	local before = DataService.OnClosing
	DataService.OnClosing = function(player, reason)
		if before then
			before(player, reason)
		end
		settle(player, reason == "Shutdown")
	end
	game:BindToClose(function()
		closing = true
	end)
end

-- Для серверных тестов.
PerkService.Handlers = {
	Settle = settle,
	ClearParty = function()
		table.clear(party)
	end,
}

return PerkService
