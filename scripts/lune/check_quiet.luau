--!nocheck
-- Проверка тихой ночи (D126 п. 12, D129) без Studio: Shared/GameTime (громкий и тихий круг посекундно, ближайшая Судная ночь и
-- подготовка, окно доставки, номер ночи, о чём подпись таймера — D127) и Shared/QuietRules (кого грабить, когда решать).
-- Запуск: lune run scripts/lune/check_quiet.luau. Код 0 — ошибок нет.

local process = require("@lune/process")
local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local QuietRules = Env.Require("ReplicatedStorage.Shared.QuietRules")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")

local errors, checks = 0, 0
local function check(condition, message)
	checks += 1
	if not condition then
		errors += 1
		print("ОШИБКА " .. message)
	end
end

-- Числа расписания (D126 п. 11) вписаны сюда нарочно: разойдутся с конфигом — проверка упадёт.
local DAY, NIGHT, PREP, DOOM, GRACE = 270, 60, 120, 90, 10
local CLOCK = 300 -- D119: меньше стольких секунд до Судной ночи — красные часы
local days = GameConfig.Time.DoomEvery -- сколько дней в круге, проверке всё равно
local LAST = (days - 1) * (DAY + NIGHT) -- начало последнего дня
local LENGTH = LAST + DAY + DOOM
local CYCLE = 123
local BASE = GameConfig.Time.Epoch + CYCLE * LENGTH

-- Фаза, её начало и конец на секунде x круга.
local function want(x, quiet)
	if x < LAST then
		local start = x // (DAY + NIGHT) * (DAY + NIGHT)
		if x - start < DAY then
			return "Day", start, start + DAY
		end
		return "Night", start + DAY, start + DAY + NIGHT
	end
	local prep, night = LAST + DAY - PREP, LAST + DAY
	if x >= night then
		return if quiet then "Night" else "DoomNight", night, LENGTH
	elseif quiet then
		return "Day", LAST, night
	elseif x >= prep then
		return "Preparation", prep, night
	end
	return "Day", LAST, prep
end

-- Три круга подряд посекундно и чуть раньше каждой секунды; quiet — тихий ли средний.
local function walk(quiet, nobody)
	local name = (if quiet then "тихий круг" else "громкий круг")
		.. (if nobody then ", грабить некого" else "")
	Env.Attributes.RaidNobody = nobody
	Env.Attributes.RaidQuiet = if quiet then CYCLE else nil
	local bad = 0
	local function expect(ok, x, what)
		if not ok then
			bad += 1
			if bad <= 5 then
				check(false, ("%s, %.1f с: %s"):format(name, x, what))
			end
		end
	end
	for second = -LENGTH, 2 * LENGTH - 1 do
		for _, x in { second, second + 0.9 } do
			local t, turn = BASE + x, x // LENGTH
			local here = quiet and turn == 0
			local phase, from, to = want(x % LENGTH, here)
			local start = BASE + turn * LENGTH
			local state = GameTime.At(t)
			expect(
				state.phase == phase
					and state.cycle == CYCLE + turn
					and state.day == math.min((x % LENGTH) // (DAY + NIGHT) + 1, days)
					and state.startsAt == start + from
					and state.endsAt == start + to,
				x,
				("%s %s…%s, день %d"):format(state.phase, state.startsAt - start, state.endsAt - start, state.day)
			)
			-- ближайшие ночь и подготовка — первые впереди из тех, что будут
			local doom, prep = nil, nil
			for n = 0, 3 do
				local night = start + n * LENGTH + LAST + DAY
				if not (quiet and turn + n == 0) then
					doom = doom or (night > t and night or nil)
					prep = prep or (night - PREP > t and night - PREP or nil)
				end
			end
			expect(GameTime.NextDoomAt(t) == doom, x, "NextDoomAt")
			expect(GameTime.NextPrepAt(t) == prep, x, "NextPrepAt")
			expect(
				GameTime.MinutesToDoom(t) == math.max(1, math.ceil((doom - t) / 60)),
				x,
				"минуты до ночи"
			)
			-- подпись таймера (D127): в последний день тихого круга — «грабить некого», а не часы и не минуты
			local caption = if phase == "DoomNight" or phase == "Preparation"
				then phase
				elseif here and phase == "Day" and x >= LAST then "Quiet"
				elseif phase == "Night" then "Luck"
				elseif nobody then "Nobody"
				elseif doom - t <= CLOCK then "Clock"
				else "Minutes"
			local got = GameTime.Caption(state, t, CLOCK)
			expect(got == caption, x, ("подпись таймера %s, а не %s"):format(got, caption))
			expect(GameTime.QuietDay(state) == (caption == "Quiet"), x, "последний день тихого круга")
			-- окно доставки и номер ночи: только у громкой
			local window = x % LENGTH < GRACE and not (quiet and turn == 1)
			expect(
				GameTime.DeliveryWindowEnd(t) == (if window then start + GRACE else nil),
				x,
				"окно доставки"
			)
			local event = if phase == "DoomNight" then CYCLE + turn elseif window then CYCLE + turn - 1 else nil
			expect(GameTime.DoomEventId(t) == event, x, "номер ночи")
			local locked = phase == "Preparation" or phase == "DoomNight" or window
			expect((GameTime.ExhibitLock(t) ~= nil) == locked, x, "замок экспонатов")
			local reason, opens = GameTime.UpgradeLock(t)
			expect((reason ~= nil) == locked and (opens ~= nil) == locked, x, "замок уровня музея")
			expect(
				GameTime.Plan(t).phase == want(x % LENGTH, false),
				x,
				"расписание зависит от тихого круга"
			)
		end
	end
	check(bad == 0, ("%s: расхождений %d"):format(name, bad))
end

print("· громкий и тихий круг посекундно")
check(GameTime.CycleLength() == LENGTH, "длина круга " .. GameTime.CycleLength())
walk(false)
walk(true)
walk(false, true)
walk(true, true)
Env.Attributes.RaidQuiet, Env.Attributes.RaidNobody = nil, nil

print("· один игрок: часов и минут нет, вошёл второй — часы вернулись (D137)")
do
	-- два круга, как их ведёт QuietNightService: раз в секунду — есть ли кого грабить, перед подготовкой — тихий ли круг
	local LEFT = 200 -- за столько секунд до Судной ночи второго круга входит второй
	local enter = LENGTH + LAST + DAY - LEFT
	local promises, back, clocks, done = 0, nil, 0, nil
	for x = 0, 2 * LENGTH - 1 do
		local players = if x < enter then 1 else 2
		local list = table.create(players, { victim = true, thief = true })
		local quiet = QuietRules.Quiet(list)
		Env.Attributes.RaidNobody = if quiet then true else nil
		local due = QuietRules.Due(BASE + x + 0.5, GameConfig.Time.QuietLead, done)
		if due then
			done = due
			if quiet then
				Env.Attributes.RaidQuiet = due.cycle
			end
		end
		local t = BASE + x
		local caption = GameTime.Caption(GameTime.At(t), t, CLOCK)
		if players == 1 then
			promises += if caption == "Clock" or caption == "Minutes" then 1 else 0
		elseif caption == "Clock" then
			back = back or x
			clocks += 1
		end
	end
	check(promises == 0, "одному обещали Судную ночь, секунд: " .. promises)
	check(back == enter and clocks == LEFT - PREP, ("часы вернулись на %s, секунд %d"):format(tostring(back), clocks))
	Env.Attributes.RaidQuiet, Env.Attributes.RaidNobody = nil, nil
end

print("· названия и подписи")
check(UITokens.TimeHud.Clock == CLOCK, "красные часы — с " .. UITokens.TimeHud.Clock)
for phase, name in GameTime.Names do
	check(UITokens.TimeHud.Titles[phase] == name, "название фазы у таймера и в GameTime разное: " .. phase)
end
check(GameTime.Names.Night == "Moon Night", "обычная ночь — " .. GameTime.Names.Night)
for _, case in
	{
		{ DAY + 1, false, "Luck" }, -- обычная ночь
		{ LAST - 1, false, "Luck" }, -- её конец: до Судной ночи меньше пяти минут, но удача важнее часов
		{ LAST, false, "Clock" }, -- утро последнего дня: «4:30»
		{ LAST + DAY - PREP - 1, false, "Clock" }, -- круг ещё громкий: «2:01»
		{ LAST + DAY - PREP - 1, true, "Quiet" }, -- решили: грабить некого
		{ LAST + DAY - 1, true, "Quiet" }, -- и до самой ночи
		{ LAST + DAY + 1, true, "Luck" }, -- лунная вместо Судной
		{ LENGTH + 1, true, "Minutes" }, -- следующий круг
	}
do
	Env.Attributes.RaidQuiet = if case[2] then CYCLE else nil
	local t = BASE + case[1]
	local got = GameTime.Caption(GameTime.At(t), t, CLOCK)
	check(
		got == case[3],
		("%d с, тихий %s: %s, а не %s"):format(case[1], tostring(case[2]), got, case[3])
	)
end
Env.Attributes.RaidQuiet = nil

print("· кого грабить")
local function museum(victim, thief)
	return { victim = victim, thief = thief }
end
check(QuietRules.Quiet({}), "пустой сервер — тихая")
check(QuietRules.Quiet({ museum(true, true) }), "один на сервере — тихая")
check(not QuietRules.Quiet({ museum(true, true), museum(true, true) }), "двое — громкая")
check(
	not QuietRules.Quiet({ museum(true, true), museum(false, true) }),
	"одного грабить можно — громкая"
)
check(
	QuietRules.Quiet({ museum(false, true), museum(false, true), museum(false, true) }),
	"у всех запрет — тихая"
)
check(
	QuietRules.Quiet({ museum(true, true), museum(false, false) }),
	"другой красть не может — тихая"
)
check(
	not QuietRules.Quiet({ museum(true, false), museum(false, true) }),
	"вор и жертва — разные игроки: громкая"
)

print("· когда решать")
local lead = GameConfig.Time.QuietLead
check(
	lead >= 1 and lead > GameConfig.Time.TickSeconds and lead <= 2,
	"решение — за секунду-другую до подготовки"
)
for _, scale in { 1, 40 } do -- и с ускорением Studio, когда такт длиннее lead
	local done, log = nil, {}
	for i = 0, math.ceil(2 * LENGTH / (GameConfig.Time.TickSeconds * scale)) - 1 do
		local x = i * GameConfig.Time.TickSeconds * scale
		local due = QuietRules.Due(BASE + x, lead, done)
		if due then
			done = due
			local start = (due.cycle - CYCLE) * LENGTH + LAST + DAY - PREP
			table.insert(log, due.phase .. due.cycle - CYCLE)
			check(
				x >= start - lead and x <= start - lead + GameConfig.Time.TickSeconds * scale,
				("×%d: %s решается на %.2f с, а не у %d"):format(scale, due.phase, x, start)
			)
			-- объявление днём (D127, RaidNightController): решение одно, перед подготовкой, и строка — сразу
			Env.Attributes.RaidQuiet = due.cycle
			local state = GameTime.At(BASE + x)
			check(
				GameTime.QuietDay(state) and state.endsAt - (BASE + x) > UITokens.Announce.QuietLeft,
				("×%d: круг стал тихим, а строки днём нет"):format(scale)
			)
			Env.Attributes.RaidQuiet = nil
		end
	end
	check(
		table.concat(log, " ") == "Preparation0 Preparation1",
		("×%d: решений — %s"):format(scale, table.concat(log, " "))
	)
end

print("· объявили подготовку — Судная ночь будет (D129)")
do
	local prep = LAST + DAY - PREP
	local again = 0
	local done = QuietRules.Due(BASE + prep - lead, lead, nil)
	check(done ~= nil and done.phase == "Preparation", "перед подготовкой не решали")
	for x = prep - lead, LENGTH, GameConfig.Time.TickSeconds do
		again += if QuietRules.Due(BASE + x, lead, done) then 1 else 0
	end
	check(again == 0, "после объявления подготовки решали ещё " .. again .. " раз")
	for x = LAST + DAY, LENGTH - 1 do -- и сервер, у которого решения не было вовсе
		check(QuietRules.Due(BASE + x, lead, nil) == nil, "решают посреди Судной ночи, " .. x)
	end
	local state = GameTime.At(BASE + LAST + DAY + 1)
	check(
		state.phase == "DoomNight" and state.endsAt - state.startsAt == DOOM,
		"Судная ночь идёт не все " .. DOOM .. " секунд"
	)
end

print(("Проверок %d, ошибок %d"):format(checks, errors))
process.exit(if errors == 0 then 0 else 1)
