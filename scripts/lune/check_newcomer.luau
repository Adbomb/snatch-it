--!nocheck
-- Проверка первой Судной ночи новичка без Roblox Studio (D119 п. 5, Shared/NewcomerRules): кто новичок, испорченные записи,
-- защита не дольше одной Судной ночи при любых заходах (случайные сессии на 60 кругов), какая подсказка когда, цена двери в
-- строке, перевод строк, «мест нет — не продаётся». Запуск: lune run scripts/lune/check_newcomer.luau [Old | X3].

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local NewcomerRules = Env.Require("ReplicatedStorage.Shared.NewcomerRules")
local DefenseRules = Env.Require("ReplicatedStorage.Shared.DefenseRules")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local ProfileTemplate = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")

local cfg = GameConfig.Newcomer
local need = cfg.HintSeconds
local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
	end
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
end

print("Запись")
check(
	ProfileTemplate.newcomer == nil,
	"в шаблоне профиля поля нет: старые профили — не новички"
)
check(not NewcomerRules.Protected({}, 5, need), "нет записи — защиты нет")
local data = {}
NewcomerRules.Start(data)
check(
	data.newcomer.hint == 0 and data.newcomer.night == nil,
	"новая запись: 0 секунд, ночь не потрачена"
)
data.newcomer.hint = 12
NewcomerRules.Start(data)
check(data.newcomer.hint == 12, "повторная загрузка запись не меняет")
for i, bad in { "x", 5, {}, { hint = "много" }, { hint = 0 / 0 } } do
	local broken = { newcomer = bad }
	NewcomerRules.Normalize(broken, need)
	check(
		broken.newcomer == nil,
		"испорченная запись " .. i .. " — не новичок, защиты нет"
	)
end
local odd = { newcomer = { hint = 1e9, night = "a", shown = { Hit = true, Alien = true, Closed = 1 } } }
NewcomerRules.Normalize(odd, need)
check(
	odd.newcomer.hint == need and odd.newcomer.night == nil,
	"лишние секунды срезаны, не номер ночи — убран"
)
check(
	odd.newcomer.shown.Hit == true and odd.newcomer.shown.Alien == nil and odd.newcomer.shown.Closed == nil,
	"показанные подсказки: только известные"
)

print("Защита")
local r = { hint = 0, shown = {} }
check(NewcomerRules.Protected({ newcomer = r }, 7, need), "не видел подсказку — защищён")
check(not NewcomerRules.Protected({ newcomer = r }, nil, need), "вне Судной ночи признака нет")
check(NewcomerRules.SpendNight(r, 7, need) and r.night == 7, "ночь 7 записана")
check(
	not NewcomerRules.SpendNight(r, 7, need),
	"вторая запись той же ночи — ничего не меняет"
)
check(
	NewcomerRules.Protected({ newcomer = r }, 7, need),
	"всю ночь 7 — защищён, в том числе после выхода и входа"
)
check(
	not NewcomerRules.Protected({ newcomer = r }, 8, need),
	"ночь 8 — уже нет, хотя подсказку он так и не видел"
)
local seen = { hint = 0, shown = {} }
local ticks, reached = 0, 0
while seen.hint < need do
	ticks += 1
	if NewcomerRules.See(seen, cfg.Tick, need) then
		reached += 1
	end
end
check(
	math.abs(ticks * cfg.Tick - need) < cfg.Tick and reached == 1,
	"подсказка видна " .. need .. " с — порог один раз"
)
check(
	not NewcomerRules.Protected({ newcomer = seen }, 7, need),
	"видел подсказку " .. need .. " с — защиты нет"
)
check(not NewcomerRules.SpendNight(seen, 7, need), "и ночь ему не записывается")
NewcomerRules.See(seen, -100, need)
check(seen.hint == need, "время назад не идёт")

-- Случайные заходы: 60 кругов, в каждом игрок то есть, то нет, с монстром и без. Защищённых ночей с монстром — не больше одной.
local rng = 7
local function chance(): number
	rng = (rng * 1103515245 + 12345) % 2147483648
	return rng / 2147483648
end
local worst, some = 0, 0
for _ = 1, 400 do
	local profile = {}
	NewcomerRules.Start(profile)
	local nights = 0
	for cycle = 1, 60 do
		if chance() < 0.4 then -- был в подготовку: видел подсказку сколько-то секунд
			NewcomerRules.See(profile.newcomer, chance() * 25, need)
		end
		local guarded = false
		for _ = 1, 4 do -- четыре захода в одну Судную ночь
			NewcomerRules.Normalize(profile, need) -- вход
			if chance() < 0.5 then
				NewcomerRules.SpendNight(profile.newcomer, cycle, need)
				guarded = guarded or NewcomerRules.Protected(profile, cycle, need)
			end
		end
		nights += if guarded then 1 else 0
	end
	worst = math.max(worst, nights)
	some += nights
end
check(
	worst == 1 and some > 0,
	"400 профилей × 60 кругов со входами: защищённых ночей не больше одной"
)
local t = GameConfig.Time
local cycle = GameTime.CycleLength()
local ids = {}
for i = 0, 3 do
	local start = GameTime.NextDoomAt(t.Epoch + i * cycle + 1)
	ids[i] = GameTime.DoomEventId(start + 1)
	check(
		GameTime.DoomEventId(start + t.DoomNightLength - 1) == ids[i]
			and GameTime.DoomEventId(start + t.DoomNightLength + 1) == ids[i]
			and (i == 0 or ids[i] ~= ids[i - 1]),
		"номер ночи " .. i .. " один до конца доставки и у каждой ночи свой"
	)
end

print("Какая подсказка когда")
local function pick(record: any, m: any): string
	local moment = {
		phase = "Preparation",
		monster = true,
		door = false,
		room = true,
		stock = 0,
		coins = 500,
		price = 200,
		victims = false,
	}
	for k, v in m do
		moment[k] = v
	end
	return NewcomerRules.Pick(record, moment, need) or "—"
end
local new = { hint = 0, shown = {} }
check(pick(new, {}) == "Buy", "подготовка, монеты есть — купи дверь")
check(pick(new, { coins = 199 }) == "Save", "199 монет — накопи")
check(pick(new, { coins = 200 }) == "Buy", "200 монет — купи")
check(pick(new, { stock = 1, coins = 0 }) == "Place", "дверь куплена — поставь у входа")
check(
	pick(new, { door = true, room = false }) == "Closed",
	"дверь стоит — «закрыта, жди ночи»"
)
check(pick({ hint = 0, shown = { Closed = true } }, { door = true }) == "—", "«закрыта» — один раз")
check(pick(new, { monster = false }) == "—", "музей пуст — подсказки нет")
check(
	pick(new, { room = false }) == "—",
	"место занято другим устройством — подсказки нет"
)
check(pick(seen, {}) == "—", "подсказку уже видел " .. need .. " с — не повторяется")
check(
	pick(seen, { guiding = true }) == "Buy",
	"но начатая — стоит до конца подготовки"
)
check(
	pick(new, { phase = "Day" }) == "—" and pick(new, { phase = "Night" }) == "—",
	"днём и обычной ночью — ничего"
)
check(pick(new, { phase = "DoomNight" }) == "Hit", "Судная ночь без двери — бей воров")
check(pick({ hint = 0, shown = { Hit = true } }, { phase = "DoomNight" }) == "—", "один раз")
check(
	pick(new, { phase = "DoomNight", safe = true }) == "—" and new.shown.Hit == nil,
	"этой ночью его грабить нельзя — «бей воров» нет и показанной не считается (D127)"
)
check(
	pick(new, { phase = "DoomNight", safe = false }) == "Hit",
	"следующей ночью грабить можно — подсказка приходит"
)
check(
	pick(new, { phase = "DoomNight", safe = true, door = true, victims = true }) == "Snatch",
	"грабить нельзя, дверь стоит — «иди укради» остаётся"
)
check(
	pick(new, { phase = "DoomNight", door = true }) == "—",
	"дверь стоит, красть не у кого — ничего"
)
check(
	pick(new, { phase = "DoomNight", door = true, victims = true }) == "Snatch",
	"есть у кого — иди укради"
)
check(
	pick(new, { phase = "DoomNight", monster = false }) == "—",
	"Судная ночь, музей пуст — ничего"
)
for _, key in { "Closed", "Hit", "Snatch", "Morning" } do
	local one = { hint = 0, shown = {} }
	check(
		NewcomerRules.IsOnce(key) and NewcomerRules.Once(one, key) and not NewcomerRules.Once(one, key),
		key .. ": первый раз — да, второй — нет"
	)
end

print("Окно «Защита»")
local D = GameConfig.Defense
check(
	DefenseRules.Types[1] == "Door" and #DefenseRules.Types - #DefenseRules.Paid == 5,
	"усиленная дверь — первой, видов за монеты пять"
)
check(DefenseRules.Price(D, "Door", 1) == 200, "цена двери прежняя: 200 на уровне 1")
check(
	DefenseRules.CanBuyDefense(D, "Door", "Preparation", 200, 1) == nil,
	"без числа занятых мест — прежнее правило"
)
check(
	DefenseRules.CanBuyDefense(D, "Door", "Preparation", 200, 1, 0) == nil,
	"место есть — продаётся"
)
check(
	type(DefenseRules.CanBuyDefense(D, "Trap", "Preparation", 1e6, 1, 1)) == "table",
	"уровень 1, место занято — второе не продаётся"
)
check(
	DefenseRules.CanBuyDefense(D, "Trap", "Preparation", 1e6, 2, 1) == nil,
	"уровень 2, занято одно — второе продаётся"
)
check(
	type(DefenseRules.CanBuyDefense(D, "Trap", "Preparation", 1e6, 10, 5)) == "table",
	"уровень 10, заняты пять — шестое нет"
)

print("Строки")
local csv = fs.readFile("src/localization/Game.csv")
local rows = 0
local source = fs.readFile("src/server/Services/RaidGuideService.luau")
local list = source:match("local TEXTS = (%b{})")
for text in list:gmatch('= "([^"]+)"') do
	rows += 1
	check(
		csv:find("\n," .. text .. ",,,", 1, true) ~= nil or csv:find('"' .. text .. '"', 1, true) ~= nil,
		"перевод: " .. text
	)
end
check(rows == 6, "строк найдено: " .. rows)
check(
	csv:find("Newcomer.Save,Save {1} coins", 1, true) ~= nil,
	"«Save N coins…» — с ценой двери этого музея"
)

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed > 0 then 1 else 0)
