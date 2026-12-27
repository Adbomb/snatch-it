--!nocheck
-- Проверка строки цели без Roblox Studio (D123 п. 3е, D125 п. 2и, Shared/GoalRules): порядок целей по веткам — монстр в
-- руках, подготовка, Судная ночь (кто этой ночью уже украл, D127; у кого красть, D129; воров нет — Робо-музей, D136), пустые постаменты, что дешевле, — ночной запрет,
-- границы метров (0, 99, 100, 1099, 1100, 1199, 1200 и дальше), последний уровень гантели и музея, перевод каждой
-- строки; место и размеры строки на экранах (UI/GoalLine.Place, UITokens.Goal): вдвое ниже панели обучения, на экране,
-- вне столбика меню.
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
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local GoalLine = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.GoalLine")
local HurryLine = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.HurryLine")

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
	local s =
		{ filled = 6, spots = 6, coins = 0, strength = 0, locked = false, phase = "Day", room = true, thieves = true }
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
do -- монстры ждут в инвентаре (D137): зовём поставить их; с ношей и пока заперто — как раньше
	local place = GoalRules.Pick(state({ filled = 3, stored = 2, coins = rich }))
	check(
		place.kind == "Fill" and place.text.key == "Goal.Place" and place.text.args[1] == 3 and place.text.args[2] == 6,
		"в инвентаре есть кого поставить — «3/6» из инвентаря"
	)
	check(
		GoalRules.Pick(state({ filled = 3, stored = 0 })).text.key == "Goal.Fill"
			and GoalRules.Pick(state({ filled = 3, stored = 2, hands = "Own" })).text.key == "Goal.Fill",
		"инвентарь пуст или монстр в руках — прежняя строка"
	)
	check(
		GoalRules.Pick(state({ filled = 6, stored = 2 })).kind == "Train"
			and GoalRules.Pick(state({ filled = 3, stored = 2, phase = "Preparation", locked = true })).kind
				== "Defend",
		"мест нет или заперто — не про инвентарь"
	)
end
local museum = GoalRules.Pick(state({ coins = rich, museumPrice = 10000 }))
check(
	museum.kind == "Museum" and museum.text.args[1] == 1,
	"музей полон, хватает на оба, музей дешевле — музей"
)
check(
	museum.text.key == "Goal.Museum.One"
		and GoalRules.Pick(state({ coins = rich, museumPrice = 10000, museumSpots = 2 })).text.key
			== "Goal.Museum.Few",
	"форма слова — по числу мест"
)
local dumbbell = GoalRules.Pick(state({ coins = rich }))
check(
	dumbbell.kind == "Dumbbell" and dumbbell.text == "New dumbbell! Go to the “Upgrade” sign",
	"хватает на оба, гантель дешевле — гантель"
)
check(
	GoalRules.Pick(state({ coins = rich, museumPrice = 20000 })).kind == "Museum",
	"цены равны — музей"
)
check(
	GoalRules.Pick(state({ coins = 40000, dumbbellPrice = 40001 })).kind == "Museum",
	"монет ровно на музей, на гантель не хватает — музей"
)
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

print("Монстр в руках")
local PHASES = { { "Day", false }, { "Night", false }, { "Day", true }, { "Preparation", true }, { "DoomNight", true } }
for _, case in PHASES do
	local phase, locked = case[1], case[2]
	local where = phase .. (if locked then ", заперто" else "")
	local function pick(hands: string, filled: number)
		local s = { hands = hands, filled = filled, coins = rich, phase = phase, locked = locked }
		return GoalRules.Pick(state(s))
	end
	local own = pick("Own", 3)
	check(
		if locked then own == nil else own ~= nil and own.kind == "Fill" and own.text.args[1] == 3,
		("%s: свой — %s"):format(where, if locked then "строки нет" else "постаменты")
	)
	check(pick("Own", 6) == nil, where .. ": свой, а мест нет — строки нет")
	check(
		pick("Legendary", 3) == nil and pick("Stolen", 3) == nil,
		where .. ": Легендарный или краденый — строки нет"
	)
end

print("Подготовка и Судная ночь")
local function night(phase: string, over: { [string]: any }): any
	over.phase, over.locked = phase, true
	return GoalRules.Pick(state(over))
end
local defend = night("Preparation", { filled = 1, coins = rich })
check(
	defend.kind == "Defend" and defend.text == "Set up your defenses!" and defend.share == nil,
	"подготовка, есть место для устройства — защита, хотя монет хватает на всё"
)
check(
	night("Preparation", { room = false, coins = rich }).kind == "Dumbbell"
		and night("Preparation", { room = false }).kind == "Train",
	"подготовка, места для устройства нет — гантель или качаться, музей заперт"
)
check(
	night("Preparation", { filled = 0 }).kind == "Train",
	"подготовка, постаменты пусты — беречь некого"
)
local guard = night("DoomNight", { filled = 1, coins = rich, room = false, victims = true })
check(
	guard.kind == "Guard" and guard.text == "Guard your monsters or snatch one!",
	"Судная ночь — беречь или красть"
)
for _, victims in { false, "nil" } :: { any } do
	local alone = night("DoomNight", { filled = 1, coins = rich, room = false, victims = victims })
	check(
		alone.kind == "Guard" and alone.text == "Guard your monsters!",
		"красть не у кого — только беречь (D129): victims = " .. tostring(victims)
	)
end
check(
	night("DoomNight", { filled = 0, room = false, victims = true }).kind == "Train",
	"Судная ночь, постаменты пусты — беречь нечего"
)
-- номер ночи и последней своей кражи (D127): уже украл — только беречь; кража прошлой ночи этой не мешает
local function stole(over: { [string]: any }): any
	over.filled, over.room, over.victims = over.filled or 1, false, true
	return night("DoomNight", over)
end
check(
	stole({ night = 7, theftNight = 7 }).kind == "Guard"
		and stole({ night = 7, theftNight = 7 }).text == "Guard your monsters!",
	"этой ночью уже украл — только беречь"
)
check(
	stole({ night = 7, theftNight = 6 }).text == guard.text
		and stole({ night = 7 }).text == guard.text
		and stole({ theftNight = 6 }).text == guard.text,
	"украл прошлой ночью или ещё не крал — беречь или красть"
)

print("Воров нет — Робо-музей (D136)")
local function robo(over: { [string]: any }): any
	over.thieves = false
	return night(over.phase or "DoomNight", over)
end
for _, filled in { 0, 1, 6 } do
	local goal = robo({ filled = filled, victims = true, night = 7, theftNight = 6, coins = rich })
	check(
		goal.kind == "Robo" and goal.text == "Snatch a monster from the Robo Museum!" and goal.share == nil,
		("Судная ночь, на постаментах %d — украсть у робота, хотя монет хватает на всё"):format(
			filled
		)
	)
end
check(
	robo({ victims = true, night = 7, theftNight = 7, coins = rich }).kind == "Dumbbell"
		and robo({ victims = true, night = 7, theftNight = 7 }).kind == "Train",
	"этой ночью уже украл — следующая цель, а не «береги»"
)
check(
	robo({ victims = false }).kind == "Train" and robo({ victims = "nil" }).kind == "Train",
	"красть не у кого — следующая цель, а не «береги»"
)
check(
	robo({ phase = "Preparation", victims = true, room = true }).kind == "Train",
	"подготовка — защиту ставить не зовём"
)
check(
	robo({ victims = true, hands = "Stolen" }) == nil and robo({ victims = true, hands = "Legendary" }) == nil,
	"монстр в руках — строки нет"
)
check(
	GoalRules.Pick(state({ thieves = false, victims = true })).kind == "Train",
	"днём робот ни при чём"
)
check(
	stole({ night = 7, theftNight = 7, filled = 0 }).kind == "Train",
	"уже украл, а постаменты пусты — беречь некого"
)
check(
	night("DoomNight", { filled = 0, coins = rich }).kind == "Dumbbell"
		and night("DoomNight", { filled = 0 }).kind == "Train",
	"Судная ночь, постаменты пусты — гантель или качаться"
)
check(
	night("Day", { filled = 3, coins = rich }).kind == "Dumbbell" and night("Day", { filled = 3 }).kind == "Train",
	"днём сразу после ночи ещё заперто — постаменты и музей пропущены"
)
check(
	GoalRules.Pick(state({ filled = 3, phase = "Night" })).kind == "Fill",
	"обычная ночь — как день: постаменты"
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
check(csv:find("\nGoal.Fill,Catch and place monsters: {1}/{2},", 1, true) ~= nil, "Goal.Fill — новый текст")
for _, key in
	{
		"Goal.Fill",
		"Goal.Place",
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
for _, text in
	{
		"Set up your defenses!",
		"Guard your monsters or snatch one!",
		"Guard your monsters!",
		"New dumbbell! Go to the “Upgrade” sign",
		"Extra metres = more luck",
	}
do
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
	-- отсчёт вору (D141): на том же месте; на экране, вне столбика меню, выше ноши с кнопкой «Drop»
	local mid, hurryScale, hurry = HurryLine.Place(view, touch, layer)
	local h0, h1 = mid - hurry.Size.X * hurryScale / 2, mid + hurry.Size.X * hurryScale / 2
	local low = UITokens.Hud.TopBar + UITokens.Tutorial.Top + hurry.Size.Y * hurryScale
	local _, carryScale, carryBottom = HudMath.Carry(view, touch, layer, 0, 0)
	local dropTop = screen[3] - carryBottom - UITokens.CarryHud.Slot * carryScale
	local big = math.floor(hurry.Text * hurryScale)
	check(
		h0 >= left
			and h1 <= layer
			and low < dropTop
			and big >= UITokens.Hurry.MinText
			and big <= (hurry.Size.Y - 8) * hurryScale
			and big > letters,
		("%s: отсчёт вору %.0f–%.0f, низ %.0f (ноша с %.0f), буквы %d px"):format(
			name,
			h0,
			h1,
			low,
			dropTop,
			big
		)
	)
end

print("Отсчёт вору после Судной ночи (D141)")
do
	local grace = GameConfig.Time.DeliveryGrace
	local dawn = GameTime.NextDoomAt(GameConfig.Time.Epoch + 1e6) + GameConfig.Time.DoomNightLength
	check(GameTime.DeliveryLeft(dawn - 0.01) == nil, "ночь ещё идёт — отсчёта нет")
	check(GameTime.DeliveryLeft(dawn) == grace, "настал день — 10")
	check(
		GameTime.DeliveryLeft(dawn + 0.5) == grace and GameTime.DeliveryLeft(dawn + 1.5) == grace - 1,
		"дальше по секунде"
	)
	check(GameTime.DeliveryLeft(dawn + grace - 0.01) == 1, "последняя секунда — 1, нуля нет")
	check(GameTime.DeliveryLeft(dawn + grace) == nil, "время вышло — отсчёта нет")
	check(
		csv:find("\nTheft.Hurry,Hurry! {1} s to your chest!,,,Скорее к сундуку! {1} с\n", 1, true) ~= nil,
		"перевод строки"
	)
end

print("Плашка по тексту (D137)")
do
	local fit = UITokens.Goal.Fit
	check(HudMath.GoalWidth(250, 1, 432) == 250 + 2 * fit.Pad, "250 px текста — 274")
	check(HudMath.GoalWidth(60, 1, 432) == fit.Min, "короткая строка — не уже 200")
	check(HudMath.GoalWidth(900, 1, 432) == 432, "длинная — не шире прежней")
	check(HudMath.GoalWidth(500, 2, 482) == 250 + 2 * fit.Pad, "масштаб ПК учтён")
end

print("Кнопка «Музей» на телефоне")
local MenuRules = Env.Require("ReplicatedStorage.Shared.MenuRules")
check(
	MenuRules.Phone("Museum", 0, "Day", "Museum") == "Column" and MenuRules.Phone("Museum", 0, "Day") == "Row",
	"в столбике — только пока цель — музей"
)

print("Закрытие окон не возвращает строку")
for _, file in { "Controllers/GoalController", "UI/GoalLine", "UI/HurryLine" } do
	local source = fs.readFile("src/client/" .. file .. ".luau"):gsub("%-%-[^\n]*", "")
	check(source:find("%.Enabled%s*=") == nil, file .. " — слой не включает и не выключает")
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
