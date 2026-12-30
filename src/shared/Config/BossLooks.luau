-- Какая модель у босса зоны — прежняя или новая (D142). Одно слово включает новую сразу везде: в зоне, на крыше музея, в бою,
-- в конце боя, в комиксе и на значках. Прежние модель, скелет, клип и картинки на месте: откат — вернуть false и опубликовать.
--   Id(зона)    — номер вида: у прежнего — номер зоны, у нового — 100 + зона. По нему — Config/BossModels, карты Looks/Boss<N>_…
--                 и скелет.
--   IsNew(зона) — включён ли новый вид.
-- В Studio вид можно выбрать без правки файла: атрибут NewBoss<зона> (true или false) у Workspace до запуска Play (в игре он
-- не действует). Выбирается один раз; сервер и клиент берут одно и то же. Зависит только от RunService.

local RunService = game:GetService("RunService")

local NEW: { [number]: boolean } = {
	[1] = true, -- новый Junkyard Dog (D142 п. 11): проверки пройдены 2026-12-28; в опубликованной 1175 — ещё прежний
	[2] = true, -- новый Bargain Brute (D142 п. 15): проверки пройдены 2026-12-30; в опубликованной 1225 — ещё прежний
	[3] = true, -- новый Крысиный король (D142 п. 18): проверки пройдены 2026-12-30; в опубликованной 1225 — ещё прежний
	[10] = true, -- новый Дракон (D142 п. 18): проверки пройдены 2026-12-31; в опубликованной 1225 — ещё прежний
	[4] = true, -- новый Сфинкс-лежебока (D142 п. 17): проверки пройдены 2026-12-30; в опубликованной 1225 — ещё прежний
	[5] = true, -- новый Йети (D142 п. 18): проверки пройдены 2026-12-30; в опубликованной 1225 — ещё прежний
}
local FIRST = 100

local function pick(zone: number, on: boolean): boolean
	if RunService:IsStudio() then
		local own = workspace:GetAttribute("NewBoss" .. zone)
		if type(own) == "boolean" then
			return own
		end
	end
	return on
end

local BossLooks = {}

local new: { [number]: boolean } = {}
for zone, on in NEW do
	new[zone] = pick(zone, on)
end

function BossLooks.IsNew(zone: number): boolean
	return new[zone] == true
end

function BossLooks.Id(zone: number): number
	return if new[zone] then FIRST + zone else zone
end

return BossLooks
