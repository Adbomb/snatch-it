--!nocheck
-- Проверка Робо-музея (D136) без Studio: Shared/NeighborRules и числа GameConfig.Neighbor — когда робот нужен, приходит и
-- уходит, для кого он, какие у него монстры и защита, есть ли у игрока воры; фото и имя — в check_config и тестах.
-- Запуск: lune run scripts/lune/check_neighbor.luau. Код 0 — ошибок нет.

local fs = require("@lune/fs")
local process = require("@lune/process")
local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local MuseumRules = Env.Require("ReplicatedStorage.Shared.MuseumRules")
local NeighborRules = Env.Require("ReplicatedStorage.Shared.NeighborRules")
local RoofSlots = Env.Require("ReplicatedStorage.Shared.RoofSlots")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

local cfg = GameConfig.Neighbor
local errors, checks = 0, 0
local function check(condition, message)
	checks += 1
	if not condition then
		errors += 1
		print("ОШИБКА " .. message)
	end
end

-- Числа решения (D136) вписаны сюда нарочно: разойдутся с конфигом — проверка упадёт.
check(
	cfg.Enabled == true
		and cfg.CheckSeconds == 5
		and cfg.FreePlots == 2
		and cfg.IdleSeconds == 60
		and cfg.LevelMin == 2
		and cfg.LevelMax == 5
		and cfg.TrapLevel == 4
		and table.concat(cfg.Monsters, " ") == "Epic Rare Rare Common",
	"числа GameConfig.Neighbor — не из D136"
)

-- Метка хозяина
check(NeighborRules.Is({ IsNeighbor = true }), "робот не узнан")
check(
	not NeighborRules.Is({ IsTestPlayer = true })
		and not NeighborRules.Is({ IsNeighbor = 1 })
		and not NeighborRules.Is(nil)
		and not NeighborRules.Is(newproxy(true)),
	"не робот принят за робота"
)

-- Воры глазами игрока 7: свой, свободный и участок робота — не в счёт
local ME = 7
local function plot(owner, neighbor)
	return { owner = owner, neighbor = neighbor == true }
end
check(not NeighborRules.Thieves({}, ME), "участков нет — воров нет")
check(
	not NeighborRules.Thieves({ plot(ME), plot(0), plot(-1001, true) }, ME),
	"один с роботом — воров нет"
)
check(NeighborRules.Thieves({ plot(ME), plot(-1001, true), plot(9) }, ME), "второй игрок — вор")
check(
	NeighborRules.Thieves({ plot(-1002), plot(ME) }, ME),
	"тестовый игрок (номер меньше нуля) — вор"
)

-- Нужен ли: есть кому красть, а грабить некого
local function museum(victim, thief)
	return { victim = victim, thief = thief }
end
for _, case in
	{
		{ false, {}, "никого" },
		{ false, { museum(false, false) }, "один ученик" },
		{ false, { museum(true, false) }, "один ученик с монстрами" },
		{ true, { museum(true, true) }, "один игрок" },
		{ true, { museum(false, true) }, "один игрок, музей пуст" },
		{ true, { museum(false, true), museum(false, true) }, "двое, грабить обоих нельзя" },
		{
			true,
			{ museum(true, true), museum(false, false) },
			"игрок и ученик: ученик не крадёт, а у ученика нельзя",
		},
		{ false, { museum(false, true), museum(true, true) }, "двое, одного можно грабить" },
		{
			false,
			{ museum(false, true), museum(true, false) },
			"у второго можно украсть, хотя он не вор",
		},
	}
do
	check(NeighborRules.Needed(case[2]) == case[1], case[3])
end

-- Может ли прийти к ночи (RaidNobody): ученик успеет доучиться; место — или он уже здесь
check(NeighborRules.MayCome(cfg, 1, false, 4), "один игрок — робот прийти может")
check(NeighborRules.MayCome(cfg, 3, false, 2), "свободно два — может")
check(not NeighborRules.MayCome(cfg, 4, false, 1), "свободен один — не может")
check(NeighborRules.MayCome(cfg, 4, true, 0), "уже здесь — место не нужно")
check(not NeighborRules.MayCome(cfg, 0, false, 5), "игроков нет — не придёт")
local off = table.clone(cfg)
off.Enabled = false
check(not NeighborRules.MayCome(off, 1, false, 4), "выключен — не придёт")

-- Приход и уход
local function step(present, idle, over, with)
	local f = { phase = "Day", needed = true, free = 4, busy = false }
	for key, value in over do
		f[key] = value
	end
	return NeighborRules.Step(with or cfg, present, idle, cfg.CheckSeconds, f)
end
for _, phase in { "Day", "Night", "Preparation", "DoomNight" } do
	local action = step(false, 0, { phase = phase })
	check(action == (if phase == "DoomNight" then nil else "Enter"), "вход: " .. phase)
	action = step(true, cfg.IdleSeconds, { phase = phase, needed = false })
	check(action == (if phase == "Day" or phase == "Night" then "Leave" else nil), "уход: " .. phase)
end
check(step(false, 0, { needed = false }) == nil, "не нужен — вошёл")
check(step(false, 0, { free = 1 }) == nil, "занял последний участок")
check(step(false, 0, { free = 2 }) == "Enter", "свободно два — не вошёл")
check(step(false, 0, {}, off) == nil, "выключен — вошёл")
check(step(true, cfg.IdleSeconds, {}, off) == "Leave", "выключили — не уходит")
check(
	step(true, cfg.IdleSeconds, { needed = false, busy = true }) == nil,
	"ушёл в окно доставки или пока у него крадут"
)
do -- 60 секунд подряд: понадобился снова — счёт сначала
	local idle, action, seconds = 0, nil, 0
	while not action and seconds < 1000 do
		action, idle = step(true, idle, { needed = false })
		seconds += cfg.CheckSeconds
	end
	check(seconds == cfg.IdleSeconds, "ушёл через " .. seconds .. " с")
	action, idle = step(true, cfg.IdleSeconds - 1, {})
	check(action == nil and idle == 0, "понадобился снова, а счёт не сброшен")
	-- в подготовку терпение копится, но уходит он только утром
	action, idle = step(true, 500, { needed = false, phase = "DoomNight" })
	check(action == nil and idle == 505, "в Судную ночь счёт не идёт")
end

-- Для кого: самый слабый из тех, кто может красть
local function one(name, strength, thief)
	return { player = name, strength = strength, thief = thief }
end
check(NeighborRules.Weakest({}) == nil, "никого, а робот для кого-то")
check(NeighborRules.Weakest({ one("ученик", 0, false) }) == nil, "робот для ученика")
check(
	NeighborRules.Weakest({ one("A", 500, true), one("ученик", 0, false), one("B", 90, true), one("C", 91, true) })
		== "B",
	"робот — не для самого слабого вора"
)

-- Уровень и защита
for level = 1, MuseumRules.MaxLevel(GameConfig) do
	check(NeighborRules.Level(cfg, level) == math.max(2, math.min(5, level)), "уровень музея " .. level)
end
for level = 2, 5 do
	check(#NeighborRules.Guard(cfg, level, 0) == 0, "дверь до первой кражи, уровень " .. level)
	check(
		table.concat(NeighborRules.Guard(cfg, level, 1), " ") == (if level >= 4 then "Door Trap" else "Door"),
		"защита после первой кражи, уровень " .. level
	)
end
check(#NeighborRules.Guard(cfg, 5, nil) == 0, "счёта краж нет — защита есть")

-- Монстры: четыре разных вида из зоны, каждый встаёт на постамент; доход Эпического — по зоне, а не по родине вида
for zone = 1, ThrowRules.Zones do
	local pool = ThrowRules.Pool(zone)
	for try = 0, 40 do
		local taken, kinds = {}, 0
		for slot, rarity in cfg.Monsters do
			local id = NeighborRules.Pick(pool, taken, (try * 0.37 + slot * 0.23) % 1)
			check(id ~= nil and Items[id] ~= nil, ("зона %d: вида нет"):format(zone))
			check(
				RoofSlots.Allowed(id, rarity, slot),
				("зона %d: %s не встаёт на место %d"):format(zone, id, slot)
			)
			kinds += if taken[id] then 0 else 1
			taken[id] = true
		end
		check(
			kinds == math.min(#cfg.Monsters, #pool),
			("зона %d: разных видов %d из %d"):format(zone, kinds, #pool)
		)
	end
	check(#pool >= #cfg.Monsters, ("зона %d: видов меньше четырёх — %d"):format(zone, #pool))
end
check(
	ThrowRules.ItemIncome(ThrowRules.Pool(12)[1].id, "Epic", 12)
		== math.floor(ThrowRules.RarityIncome(12, "Epic") + 0.5),
	"доход Эпического зоны 12"
)
check(NeighborRules.Pick({}, {}, 0.5) == nil, "пустая зона — вид есть")
check(
	NeighborRules.Pick({ { id = "a", weight = 1 } }, { a = true }, 0.9) == "a",
	"один вид — второй раз не дан"
)
do -- доли видов сохраняются
	local pool = { { id = "a", weight = 0.7 }, { id = "b", weight = 0.2 }, { id = "c", weight = 0.1 } }
	local count = { a = 0, b = 0, c = 0 }
	for i = 0, 999 do
		count[NeighborRules.Pick(pool, {}, i / 1000)] += 1
	end
	check(math.abs(count.a - 700) <= 2 and math.abs(count.b - 200) <= 2, "доли видов сбились") -- края — дробные
	check(NeighborRules.Pick(pool, { a = true }, 0) == "b", "занятый вид выбран")
end

-- Место ловушки — во дворе музея у ворот, дверь — на входе; тексты есть в таблице
check(cfg.Spots.Door == "Entrance" and cfg.Spots.Trap ~= nil, "места защиты")
local csv = fs.readFile("src/localization/Game.csv")
for _, text in
	{
		NeighborRules.Name,
		"Raid Night in 2 minutes! Get ready to snatch!",
		"Get ready to snatch",
		"Raid Night! Go snatch a monster!",
		"Snatch a monster from the Robo Museum!",
	}
do
	check(string.find(csv, "\n," .. text .. ",,,", 1, true) ~= nil, "нет перевода: " .. text)
end
check(GameTime.Names ~= nil, "GameTime")

print(("check_neighbor: проверок %d, ошибок %d"):format(checks, errors))
process.exit(if errors > 0 then 1 else 0)
