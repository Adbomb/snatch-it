--!nocheck
-- Проверка тихой ночи (D126 п. 12) без Studio: Shared/GameTime (громкий и тихий круг посекундно, ближайшая Судная ночь и
-- подготовка, окно доставки, номер ночи) и Shared/QuietRules (кого грабить, когда решать).
-- Запуск: lune run scripts/lune/check_quiet.luau. Код 0 — ошибок нет.

local process = require("@lune/process")
local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local QuietRules = Env.Require("ReplicatedStorage.Shared.QuietRules")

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
local function walk(quiet)
	local name = if quiet then "тихий круг" else "громкий круг"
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
check(lead > GameConfig.Time.TickSeconds and lead < 2, "решение — за такт-другой до фазы")
for _, scale in { 1, 40 } do -- и с ускорением Studio, когда такт длиннее lead
	local done, log = nil, {}
	for i = 0, math.ceil(2 * LENGTH / (GameConfig.Time.TickSeconds * scale)) - 1 do
		local x = i * GameConfig.Time.TickSeconds * scale
		local due = QuietRules.Due(BASE + x, lead, done)
		if due then
			done = due
			local start = (due.cycle - CYCLE) * LENGTH + LAST + DAY - (if due.phase == "Preparation" then PREP else 0)
			table.insert(log, due.phase .. due.cycle - CYCLE)
			check(
				x >= start - lead and x <= start - lead + GameConfig.Time.TickSeconds * scale,
				("×%d: %s решается на %.2f с, а не у %d"):format(scale, due.phase, x, start)
			)
		end
	end
	check(
		table.concat(log, " ") == "Preparation0 DoomNight0 Preparation1 DoomNight1",
		("×%d: решений — %s"):format(scale, table.concat(log, " "))
	)
end

print(("Проверок %d, ошибок %d"):format(checks, errors))
process.exit(if errors == 0 then 0 else 1)
