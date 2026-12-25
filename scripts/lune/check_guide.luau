--!nocheck
-- Проверка обучения новичка без Roblox Studio (D119 п. 3, Shared/GuideRules, Shared/GameTime): кому назначается (новый
-- профиль без монстров — шаг 1; с монстрами или после выстрела — 0; назначенное не меняется), старые записи (1–5, 0) и
-- испорченные, вход с сохранённым шагом, переходы по событиям (вперёд, назад 2 → 1 и 3 → 1, новые события — только на
-- своём шаге), первый монстр в любую фазу, продажа закрыта на шагах 1–3, 6 шагов и тексты владельца, минуты до Судной
-- ночи в любой момент круга, перевод каждой строки. Запуск: lune run scripts/lune/check_guide.luau.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local GuideRules = Env.Require("ReplicatedStorage.Shared.GuideRules")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local Loc = Env.Require("ReplicatedStorage.Shared.Loc")
local ProfileTemplate = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local function fresh(): any
	local data = {}
	for k, v in ProfileTemplate do
		data[k] = if type(v) == "table" then table.clone(v) else v
	end
	return data
end

print("Кому назначается")
local new = fresh()
check(
	new.guide == nil,
	"в шаблоне профиля записи нет (назначается при загрузке)"
)
check(GuideRules.Start(new) and new.guide.step == 1, "новый профиль без монстров — шаг 1")
check(
	not GuideRules.Start(new) and new.guide.step == 1,
	"повторная загрузка — запись не меняется"
)
local veteran = fresh()
veteran.items = { u1 = { id = "Z3BonsaiCrab", place = "slot", slot = 1 } }
check(GuideRules.Start(veteran) and veteran.guide.step == 0, "с монстром — сразу пройдено")
local pending = fresh()
pending.items = { u2 = { id = "Z3BonsaiCrab", place = "storage", pending = "t1" } }
check(
	GuideRules.Start(pending) and pending.guide.step == 0,
	"с монстром «передаётся» — пройдено"
)
local shooter = fresh()
shooter.throw.record = 37
check(GuideRules.Start(shooter) and shooter.guide.step == 0, "уже стрелял — пройдено")
local noThrow = fresh()
noThrow.throw = nil
check(GuideRules.Start(noThrow) and noThrow.guide.step == 1, "без записи throw — как новый")
local broken = { guide = { step = 9 } }
GuideRules.Normalize(broken)
check(broken.guide.step == 0, "испорченный шаг — пройдено")
local junk = { guide = "x" }
GuideRules.Normalize(junk)
check(junk.guide.step == 0, "запись не таблица — пройдено")

print("Старые профили и вход с сохранённым шагом")
for step = 0, 6 do
	local data = { guide = { step = step } }
	GuideRules.Normalize(data)
	check(
		data.guide.step == step and not GuideRules.Start(data),
		("сохранённый шаг %d принят как есть"):format(step)
	)
end
for _, bad in { -1, 7, 1.5, 0 / 0, math.huge, "3", false } :: { any } do
	local data = { guide = { step = bad } }
	GuideRules.Normalize(data)
	check(data.guide.step == 0, ("испорченный шаг %s — пройдено"):format(tostring(bad)))
end
local R = GuideRules.Resume
check(
	R(2, false) == 1 and R(2, true) == 1,
	"вошёл с шагом 2: в пушке его уже нет — снова полоса"
)
check(
	R(3, false) == 1 and R(3, true) == 3,
	"с шагом 3: без монстра — полоса, с монстром в хранилище — постамент"
)
check(
	R(0, false) == 0 and R(1, false) == 1 and R(4, false) == 4 and R(5, false) == 5 and R(6, false) == 6,
	"остальные шаги при входе не меняются"
)

print("Переходы")
local A = GuideRules.Advance
check(A(1, "Board") == 2, "1 полоса → 2 выстрел")
check(A(2, "Shot") == 3, "2 выстрел → 3 постамент")
check(A(3, "Displayed") == 4, "3 постамент → 4 доход")
check(A(4, "Earned") == 5, "4 доход → 5 Судная ночь")
check(A(5, "RaidSeen") == 6, "5 карточка закрыта → 6 качалка")
check(A(6, "Trained") == 0, "6 качалка → пройдено")
check(A(6, "Shot") == 0, "выстрел на шаге 6 — пройдено")
check(A(2, "Left") == 1, "вышел из пушки — снова шаг 1")
check(A(3, "Lost") == 1, "монстр пропал или продан — снова шаг 1")
for step = 1, 6 do
	check(
		step == 2 or A(step, "Left") == step,
		("выход из пушки на шаге %d — без изменений"):format(step)
	)
	check(
		step == 3 or A(step, "Lost") == step,
		("пропажа на шаге %d — без изменений"):format(step)
	)
	check(
		step == 4 or A(step, "Earned") == step,
		("доход на шаге %d — без изменений"):format(step)
	)
	check(
		step == 5 or A(step, "RaidSeen") == step,
		("карточка на шаге %d — без изменений"):format(step)
	)
	check(
		step == 6 or A(step, "Trained") == step,
		("качалка на шаге %d — без изменений"):format(step)
	)
	check(A(step, "Unknown") == step, ("неизвестное событие на шаге %d"):format(step))
end
check(A(1, "Shot") == 3, "выстрел без шага 1 — сразу 3")
check(A(1, "Displayed") == 4, "постамент раньше — сразу 4")
check(A(3, "Board") == 3 and A(5, "Shot") == 5, "пушка на шагах 3 и 5 — без изменений")
check(A(4, "Displayed") == 4, "ещё один монстр на шаге 4 — без изменений")
check(A(1, "Held") == 3, "поднял монстра на шаге 1 — сразу 3")
for step = 2, 6 do
	check(
		A(step, "Held") == step,
		("поднял монстра на шаге %d — без изменений"):format(step)
	)
end
check(A(0, "Held") == 0, "поднял монстра после обучения — ничего")
for _, event in { "Board", "Shot", "Displayed", "Earned", "RaidSeen", "Trained", "Left", "Lost" } do
	check(A(0, event) == 0, "после пройденного ничего: " .. event)
end

print("Первый монстр — в любую фазу")
local F = GuideRules.FirstMonster
check(F(fresh()), "новый профиль — можно")
check(
	not F({ items = { a = {} }, stats = { delivered = 0 } }),
	"есть монстр — по общим правилам"
)
check(
	not F({ items = {}, stats = { delivered = 1 } }),
	"одного уже ставил и продал — по общим правилам"
)
check(
	not F(nil) and not F({}) and not F({ items = {} }),
	"профиля нет или он испорчен — нельзя"
)

print("Продажа — не на шагах 1–3")
for step = 0, 6 do
	check(
		GuideRules.Learning(step) == (step >= 1 and step <= 3),
		("шаг %d: %s"):format(step, if step >= 1 and step <= 3 then "нельзя" else "можно")
	)
end
check(
	not GuideRules.Learning(nil),
	"профиль ещё не загружен — кнопка не прячется"
)

print("Шаги и тексты")
check(#GuideRules.Steps == 6, "шагов 6")
check(GuideRules.Events.Displayed == 3 and GuideRules.Steps[3] == "Display", "шаг 3 — постамент")
local csv = fs.readFile("src/localization/Game.csv")
local function translated(text: string): boolean
	local cell = if text:find(",") then '"' .. text .. '"' else text
	return csv:find("\n," .. cell .. ",,,", 1, true) ~= nil
end
for name, text in GuideRules.Texts do
	check(translated(text), ("«%s» (%s) — есть перевод"):format(text, name))
end
for name, text in GuideRules.Card do
	check(translated(text), ("«%s» (карточка, %s) — есть перевод"):format(text, name))
end
for _, key in
	{
		"Guide.Earn.One",
		"Guide.Earn.Few",
		"Guide.Earn.Many",
		"Guide.RaidIn",
		"Guide.Night",
		"Guide.Locked",
		"Guide.Skipped",
	}
do
	check(csv:find("\n" .. key .. ",", 1, true) ~= nil, key .. " — есть в таблице")
end
for n, form in
	{
		[1] = "One",
		[2] = "Few",
		[5] = "Many",
		[11] = "Many",
		[14] = "Many",
		[21] = "One",
		[44] = "Few",
		[112] = "Many",
		[174] = "Few",
	}
do
	check(Loc.Form(n) == form, ("%d — форма %s"):format(n, form))
end

print("Закрытие окон не возвращает панель (п. 1а)")
-- StudMotion при закрытии окна включает слои, которые спрятал. Панель не вернётся, пока хозяин прячет только рамку
-- (Visible), а Enabled своего слоя не трогает; само поведение проверяется в Play.
for _, file in
	{
		"Controllers/TutorialController",
		"Controllers/RaidHintController",
		"Controllers/PracticeController",
		"UI/GuidePanel",
		"UI/RaidCard",
	}
do
	local source = fs.readFile("src/client/" .. file .. ".luau"):gsub("%-%-[^\n]*", "")
	local touched = false
	for name in source:gmatch("([%w_]+)%.Enabled%s*=[^=]") do
		touched = touched or name:lower():find("gui") ~= nil or name:lower():find("layer") ~= nil
	end
	check(not touched, file .. " — слой панели не включает и не выключает")
end
check(
	fs.readFile("src/client/UI/GuidePanel.luau"):find("frame.Visible = false", 1, true) ~= nil,
	"GuidePanel прячет рамку, а не слой"
)

print("Минуты до Судной ночи")
local time = GameConfig.Time
local length = GameTime.CycleLength()
local wrong = 0
for t = 0, 2 * length - 1, 7 do
	local at = GameTime.NextDoomAt(t)
	local left = at - t
	local minutes = GameTime.MinutesToDoom(t)
	if
		left <= 0
		or left > length
		or GameTime.At(at).phase ~= "DoomNight"
		or GameTime.At(at - 0.01).phase ~= "Preparation"
		or minutes < 1
		or math.abs(minutes - left / 60) >= 1
	then
		wrong += 1
	end
end
check(
	wrong == 0,
	("весь круг, шаг 7 с: ночь — впереди, минуты верные (ошибок %d)"):format(
		wrong
	)
)
local doom = length - time.DoomNightLength
check(
	GameTime.MinutesToDoom(doom - time.PreparationLength) == 2,
	"начало подготовки — 2 минуты"
)
check(
	GameTime.MinutesToDoom(doom + 1) == math.ceil((length - 1) / 60),
	"в саму Судную ночь — до следующей"
)
check(
	GameTime.Clock(299) == "4:59" and GameTime.Clock(12) == "0:12" and GameTime.Clock(-3) == "0:00",
	"часы «4:59», «0:12», «0:00»"
)

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
