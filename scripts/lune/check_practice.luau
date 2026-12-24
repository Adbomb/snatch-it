--!nocheck
-- Проверка учебной Судной ночи без Roblox Studio (D119 п. 6, Shared/PracticeRules): сцена всегда кончается, как бы игрок ни
-- вёл себя (случайные прогоны), после конца ничего не включено (свет, щит, удар), начинается только вдали от настоящей
-- подготовки, строки переведены, места сцены — перед дверью и за ней. Запуск: lune run
-- scripts/lune/check_practice.luau (оба набора сразу).

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local PracticeRules = Env.Require("ReplicatedStorage.Shared.PracticeRules")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local Old = Env.Require("ReplicatedStorage.Shared.Config.MuseumSets.Old")
local X3 = Env.Require("ReplicatedStorage.Shared.Config.MuseumSets.X3")
local LAYOUTS = {
	Old = Env.Require("ReplicatedStorage.Shared.Config.MuseumLayoutB"),
	X3 = Env.Require("ReplicatedStorage.Shared.Config.MuseumLayoutX3"),
}

local cfg = GameConfig.Practice
local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
	end
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
end

local STAGES = { "Run", "Close", "Rush", "Hit", "Won" }
local KEYS = { "line", "sky", "shield", "guard", "thief", "door", "hit" }

print("Что включено")
local none = PracticeRules.Look(nil)
local off = none.text == nil
for _, key in KEYS do
	off = off and none[key] == false
end
check(
	off,
	"сцены нет — не включено ничего: свет, щит, удар, модели, линия"
)
local extra = 0
for _, stage in STAGES do
	for key, value in PracticeRules.Look(stage) do
		if key ~= "text" and value and not table.find(KEYS, key) then
			extra += 1
		end
	end
end
check(extra == 0, "лишних признаков на ступенях нет")
check(
	not PracticeRules.Look("Run").sky and PracticeRules.Look("Close").sky and not PracticeRules.Look("Won").sky,
	"небо синеет у ворот и светлеет, когда монстр спасён"
)
local guarded, pulsing = {}, {}
for _, stage in STAGES do
	local look = PracticeRules.Look(stage)
	table.insert(guarded, if look.guard then "+" else "-")
	table.insert(pulsing, if look.shield then "+" else "-")
end
check(
	table.concat(guarded) == "-++++",
	"щит меню принадлежит сцене от «Закрой дверь» до самого конца — окно «Защита» не откроется"
)
check(
	table.concat(pulsing) == "-+---",
	"пульсирует щит, только пока дверь не закрыта"
)

print("Ход")
local function run(input: (number, any) -> any, fps: number): (number, any, { string })
	local s = PracticeRules.New()
	local time, path = 0, { "Run" }
	while s.stage and time < 1000 do
		local dt = 1 / fps
		time += dt
		if PracticeRules.Step(cfg, s, dt, input(time, s)) then
			table.insert(path, s.stage or "-")
		end
	end
	return time, s, path
end
local function path(list)
	return table.concat(list, " ")
end
local idle, _, idlePath = run(function()
	return { near = false, pressed = false, hits = 0 }
end, 60)
check(
	path(idlePath) == "Run -" and math.abs(idle - cfg.GateWait) < 0.1,
	"не пошёл к воротам — конец через " .. cfg.GateWait .. " с"
)
local lazy, lazyState, lazyPath = run(function()
	return { near = true, pressed = false, hits = 0 }
end, 60)
check(
	path(lazyPath) == "Run Close Rush Hit Won -" and (cfg.Hits == 0 or lazyState.fled),
	string.format(
		"стоит у ворот и ничего не жмёт — дверь и вор сами, конец через %.0f с",
		lazy
	)
)
local _, good, goodPath = run(function(time)
	return { near = time > 3, pressed = time > 5, hits = math.floor(math.max(time - 8, 0)) }
end, 60)
check(
	path(goodPath) == "Run Close Rush Hit Won -" and not good.fled and good.hits >= cfg.Hits,
	"прошёл как надо — монстр спасён ударами"
)
math.randomseed(7)
local longest, worst, bad = PracticeRules.Longest(cfg), 0, 0
for _ = 1, 3000 do
	local near, pressed, hits = false, false, 0
	local a, b, c = math.random() ^ 3, math.random() ^ 3, math.random() ^ 3
	local fps = math.random(5, 144)
	local time, s = run(function()
		near = near or math.random() < a / fps
		pressed = pressed or math.random() < b / fps
		if s and math.random() < c * 2 / fps then
			hits += 1
		end
		return { near = near, pressed = pressed, hits = hits }
	end, fps)
	worst = math.max(worst, time)
	if s.stage ~= nil then
		bad += 1
	end
end
check(
	bad == 0 and worst <= longest + 1.2,
	string.format(
		"3000 случайных прогонов: все кончились, самый длинный %.0f с (предел %.0f с)",
		worst,
		longest
	)
)
local ended = PracticeRules.New()
ended.stage = nil
check(
	not PracticeRules.Step(cfg, ended, 1, { near = true, pressed = true, hits = 5 }),
	"после конца сцена сама не оживает"
)

print("Когда начинается")
local early, dark, days = 0, 0, 0
for t = 0, GameTime.CycleLength() - 1 do
	local info = GameTime.At(t)
	local can = PracticeRules.CanStart(cfg, t)
	if can then
		days += 1
		if info.phase == "Preparation" or info.phase == "DoomNight" then
			dark += 1
		end
		for ahead = 0, cfg.MinToPrep - 1 do
			if GameTime.At(t + ahead).phase == "Preparation" then
				early += 1
				break
			end
		end
	end
end
check(
	dark == 0 and early == 0,
	"не начинается в подготовку, Судную ночь и ближе "
		.. cfg.MinToPrep
		.. " с к подготовке"
)
check(
	days > GameTime.CycleLength() * 0.8,
	string.format(
		"остальное время — начинается (%.0f %% круга)",
		days / GameTime.CycleLength() * 100
	)
)
local switched = table.clone(cfg)
switched.Enabled = false
check(
	not PracticeRules.CanStart(switched, 10),
	"переключатель выключен — сцены нет, сразу карточка"
)

local PLAYER = 5 -- рост игрока, стадов
print("Места")
check(
	Env.Require("ReplicatedStorage.Shared.Config.MuseumSet").Practice ~= nil,
	"MuseumSet отдаёт места сцены клиенту"
)
for name, set in { Old = Old, X3 = X3 } do
	local p, door = set.Practice, LAYOUTS[name].Plot.Door
	local front, back = door.At.Z - door.Size.Z / 2, door.At.Z + door.Size.Z / 2
	check(
		p.Gate > back + 1 and p.Gate < set.Home.Inside.Z * 1.1,
		name .. ": бежать — внутрь, сразу за дверью (" .. p.Gate .. ")"
	)
	check(
		p.Stop < front and p.Stop > front - p.Height,
		name .. ": вор упирается в дверь снаружи (" .. p.Stop .. ")"
	)
	check(
		p.From < p.Near and p.Near < p.Stop,
		name .. ": появляется дальше, подкрадывается ближе"
	)
	-- «у ворот» — круг Reach вокруг Gate за дверью (PracticeController.step); вор у двери, его толчок от неё — самый дальний
	local far = 0
	for angle = 0, 359 do
		local x = math.sin(math.rad(angle)) * p.Reach
		local z = math.max(p.Gate + math.cos(math.rad(angle)) * p.Reach, door.At.Z + 1)
		local thief = p.Stop - cfg.Push.Depth * p.Height
		far = math.max(far, math.sqrt((x - p.Lane) ^ 2 + (z - thief) ^ 2))
	end
	check(
		p.Hit > far and p.Hit < far * 1.25,
		string.format(
			"%s: удар достаёт вора с дальнего края зоны ворот (%.1f из %d)",
			name,
			far,
			p.Hit
		)
	)
	check(
		p.Height >= PLAYER and p.Height < door.Size.Y / 2,
		name .. ": воришка не ниже игрока и вдвое ниже двери"
	)
end

print("Строки")
local csv = fs.readFile("src/localization/Game.csv")
for stage, text in PracticeRules.Texts do
	check(
		string.find(csv, "," .. text .. ",", 1, true) ~= nil,
		stage .. ": «" .. text .. "» — перевод есть"
	)
	check(#text <= 44, stage .. ": строка короткая")
end

print(string.format("Итог: %d проверок, ошибок %d", passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
