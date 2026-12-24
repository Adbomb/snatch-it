--!nocheck
-- Проверка строки цели без Roblox Studio (D123 п. 3е, Shared/GoalRules): порядок целей, ночной запрет, границы метров
-- (0, 99, 100, 1099, 1100, 1199, 1200 и дальше), последний уровень гантели и музея, перевод каждой строки; место и размеры
-- строки на экранах (UI/GoalLine.Place, UITokens.Goal): вдвое ниже панели обучения, на экране, вне столбика меню.
-- Запуск: lune run scripts/lune/check_goal.luau.

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")

local Vector2 = (roblox :: any).Vector2

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GoalRules = Env.Require("ReplicatedStorage.Shared.GoalRules")
local HudMath = Env.Require("ReplicatedStorage.Shared.HudMath")
local Loc = Env.Require("ReplicatedStorage.Shared.Loc")
local MuseumRules = Env.Require("ReplicatedStorage.Shared.MuseumRules")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local GoalLine = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.GoalLine")

local Dumbbell = GameConfig.Progression.Dumbbell

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

-- Игрок, которому всё куплено и нечего ставить: цель — полоска. over — что поменять.
local function state(over: { [string]: any }?): any
	local s = { filled = 6, spots = 6, coins = 0, strength = 0, locked = false }
	s.museumPrice, s.museumSpots, s.dumbbellPrice = 40000, 1, 20000
	for key, value in over or {} do
		s[key] = if value == "nil" then nil else value
	end
	return s
end

-- Сила, которая бросает ровно на metres (обратно к ThrowRules.PowerMetres).
local function strengthFor(metres: number): number
	local low, high = 0, 1e12
	for _ = 1, 200 do
		local mid = (low + high) / 2
		if ThrowRules.PowerMetres(mid) < metres then
			low = mid
		else
			high = mid
		end
	end
	return high
end

print("Порядок целей")
local rich = 1e12
local all = GoalRules.Pick(state({ filled = 3, coins = rich }))
check(
	all.kind == "Fill" and all.text.key == "Goal.Fill" and all.text.args[1] == 3 and all.text.args[2] == 6,
	"есть пустые постаменты — «3/6», хотя монет хватает на всё"
)
check(all.share == nil and all.zone == nil, "у постаментов полоски нет")
local museum = GoalRules.Pick(state({ coins = rich }))
check(
	museum.kind == "Museum" and museum.text.args[1] == 1,
	"музей полон, монет хватает — музей"
)
check(
	museum.text.key == "Goal.Museum.One"
		and GoalRules.Pick(state({ coins = rich, museumSpots = 2 })).text.key == "Goal.Museum.Few",
	"форма слова — по числу мест"
)
check(GoalRules.Pick(state({ coins = 40000 })).kind == "Museum", "монет ровно на музей — музей")
check(
	GoalRules.Pick(state({ coins = 39999 })).kind == "Dumbbell",
	"на музей не хватает, на гантель хватает — гантель"
)
check(
	GoalRules.Pick(state({ coins = 20000 })).kind == "Dumbbell",
	"монет ровно на гантель — гантель"
)
check(
	GoalRules.Pick(state({ coins = 19999 })).kind == "Train",
	"ни на что не хватает — качаться"
)
check(
	GoalRules.Pick(state({ filled = 7 })).kind == "Train",
	"занято больше, чем открыто, — не постаменты"
)

print("Заперто ночью")
check(
	GoalRules.Pick(state({ filled = 3, coins = rich, locked = true })).kind == "Dumbbell",
	"постаменты и музей пропущены — гантель"
)
check(
	GoalRules.Pick(state({ filled = 3, coins = 0, locked = true })).kind == "Train",
	"и на гантель не хватает — качаться"
)

print("Границы метров")
for _, case in
	{
		{ 0, "Train", 0, 2, 100 },
		{ 99, "Train", 0.99, 2, 100 },
		{ 100, "Train", 0, 3, 200 },
		{ 230, "Train", 0.3, 4, 300 },
		{ 1099, "Train", 0.99, 12, 1100 },
		{ 1100, "End", 0, nil, 1200 },
		{ 1199, "End", 0.99, nil, 1200 },
		{ 1200, "Extra" },
		{ 1400, "Extra" },
	} :: { any }
do
	local metres, kind, share, zone, mark = case[1], case[2], case[3], case[4], case[5]
	local goal = GoalRules.Pick(state({ strength = strengthFor(metres) }))
	local args = if type(goal.text) == "table" then goal.text.args else {}
	local ok = goal.kind == kind and goal.zone == zone
	if share then
		ok = ok and math.abs(goal.share - share) < 1e-9 and args[1] == metres and args[#args] == mark
	else
		ok = ok and goal.share == nil
	end
	if zone then
		ok = ok and args[2].name == GameConfig.Zones[zone].name and ThrowRules.Mark(zone) == mark
	end
	check(ok, ("%d м — %s: %s"):format(metres, kind, Loc.English(goal.text)))
end
check(
	GoalRules.Pick(state({ strength = 0 / 0 })).kind == "Train",
	"испорченная сила — как 0, без ошибки"
)

print("Последние уровни")
check(
	GoalRules.Pick(state({ coins = rich, dumbbellPrice = "nil" })).kind == "Museum"
		and GoalRules.Pick(state({ coins = rich, museumPrice = "nil", museumSpots = "nil" })).kind == "Dumbbell"
		and GoalRules.Pick(state({ coins = rich, museumPrice = "nil", dumbbellPrice = "nil" })).kind == "Train",
	"последний уровень гантели или музея больше не предлагается"
)
check(
	Dumbbell.Prices[Dumbbell.MaxLevel - 1] ~= nil and Dumbbell.Prices[Dumbbell.MaxLevel] == nil,
	"цены гантели — до последнего уровня"
)
local top = MuseumRules.MaxLevel(GameConfig)
check(MuseumRules.Price(GameConfig, top) == nil, "у последнего уровня музея цены нет")
local grows = true
for level = 1, top - 1 do
	grows = grows and MuseumRules.Slots(GameConfig, level + 1) > MuseumRules.Slots(GameConfig, level)
end
check(grows, "каждый уровень музея добавляет места: «+0 spots» не бывает")

print("Перевод")
local csv = fs.readFile("src/localization/Game.csv")
for _, key in
	{
		"Goal.Fill",
		"Goal.Museum.One",
		"Goal.Museum.Few",
		"Goal.Museum.Many",
		"Goal.Train",
		"Goal.End",
		"Gym.MuseumBonus",
	}
do
	check(csv:find("\n" .. key .. ",", 1, true) ~= nil, key .. " — есть в таблице")
end
for _, text in { "Upgrade your dumbbell!", "Extra metres = more luck" } do
	check(csv:find("\n," .. text .. ",,,", 1, true) ~= nil, ("«%s» — есть перевод"):format(text))
end

print("Место на экране")
for _, screen in
	{
		{ "iPhone SE (1-го поколения)", 568, 320, true },
		{ "iPhone SE", 667, 375, true },
		{ "iPhone 14", 844, 390, true },
		{ "iPhone 14, вырез", 844, 390, true, 47 },
		{ "iPad", 1024, 768, true },
		{ "окно ПК 844 × 390", 844, 390, false },
		{ "ПК 1669 × 866", 1669, 866, false },
		{ "ПК 1920 × 1080", 1920, 1080, false },
	}
do
	local name, touch = screen[1], screen[4]
	local view = Vector2.new(screen[2], screen[3])
	local layer = screen[2] - 2 * (screen[5] or 0)
	local center, k, design = GoalLine.Place(view, touch, layer)
	local width, height = design.Size.X * k, design.Size.Y * k
	local x0, x1 = center - width / 2, center + width / 2
	local _, guideScale, guide = HudMath.GuidePanel(view, touch, layer, false)
	local left = if HudMath.Phone(view, touch) then HudMath.MenuRight(view, touch) else 0
	local letters = math.max(UITokens.Goal.MinText, math.floor(design.Text * k))
	check(
		x0 >= left and x1 <= layer and math.abs(height - guide.Size.Y * guideScale / 2) <= 1 and letters <= height - 8,
		("%s: %.0f–%.0f, высота %.0f px (панель обучения %.0f), буквы до %d px"):format(
			name,
			x0,
			x1,
			height,
			guide.Size.Y * guideScale,
			letters
		)
	)
end

print("Закрытие окон не возвращает строку")
for _, file in { "Controllers/GoalController", "UI/GoalLine" } do
	local source = fs.readFile("src/client/" .. file .. ".luau"):gsub("%-%-[^\n]*", "")
	check(source:find("%.Enabled%s*=") == nil, file .. " — слой не включает и не выключает")
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
