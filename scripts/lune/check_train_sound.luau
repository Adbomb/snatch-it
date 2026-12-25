--!nocheck
-- Проверка звука гантели без Roblox Studio (docs/LOGIC_PLAN.md ч. 7; Shared/TrainSound, GameConfig.Sounds.Training):
-- подход — ровно один на такт и только во время тренировки, при любых кадрах и шаге серверного времени назад; без
-- повтора подряд, тон в пределах ± Pitch своего набора, громкость ≤ 0.25: 8 подходов полная, к 30-му — треть, 5 с вне
-- поля — снова полная; наборы — номера из плана. Запуск: lune run scripts/lune/check_train_sound.luau.

local process = require("@lune/process")

local Env = require("./env")

local TrainSound = Env.Require("ReplicatedStorage.Shared.TrainSound")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")

local Sounds = GameConfig.Sounds
local Rules = Sounds.TrainingRules
local PERIOD = GameConfig.Gym.TickSeconds
local FULL = Sounds.TrainingVolume.Rep

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end

print("Наборы")
local PLAN = {
	Iron = { 9126266458, 9126266882, 9126265362, 9126266369 },
	SoftWood = { 9120917438, 9120917609, 9120917604, 9120917605 },
	Mallet = { 9119976006, 9119976691, 9119976843 },
}
for name, ids in PLAN do
	local set = Sounds.Training.Sets[name]
	local same = set ~= nil and #set == #ids
	for i, id in ids do
		same = same and set[i] == "rbxassetid://" .. id
	end
	check(same, ("набор %s — номера из плана (%d)"):format(name, #ids))
end
check(Sounds.Training.Set == "Iron", "в игре — набор Iron")
check(Sounds.Training.Pop == nil, "прежнего звука подхода нет")
check(FULL <= 0.25, "громкость подхода не выше 0.25")

print("Когда звучит")
-- Тренировка с from по to секунд (кадры неровные): сколько подходов и попал ли каждый на первый кадр нового такта.
local function run(state, from: number, to: number, training: boolean, frame: () -> number): (number, boolean)
	local count, exact = 0, true
	local now, before = from, nil
	while now < to do
		if TrainSound.Step(state, now, PERIOD, training) then
			count += 1
			exact = exact and before ~= nil and math.floor(before / PERIOD) < math.floor(now / PERIOD)
		end
		before = now
		now += frame()
	end
	return count, exact
end
math.randomseed(7)
local FPS = {
	["60 к/с"] = function()
		return 1 / 60
	end,
	["15 к/с"] = function()
		return 1 / 15
	end,
	["неровные кадры"] = function()
		return 0.004 + math.random() * 0.3
	end,
}
for name, frame in FPS do
	local count, exact = run(TrainSound.New(), 1e9 + 0.4 * PERIOD, 1e9 + 20.4 * PERIOD, true, frame)
	check(
		count == 20 and exact,
		("%s: 20 тактов — 20 подходов, каждый на верхе (%d)"):format(name, count)
	)
end
check(
	run(TrainSound.New(), 100.4 * PERIOD, 110 * PERIOD, false, FPS["60 к/с"]) == 0,
	"без тренировки — тишина"
)
check(
	not TrainSound.Step(TrainSound.New(), 100 * PERIOD, PERIOD, true),
	"первый кадр игры — не подход"
)
local jitter, heard = TrainSound.New(), 0
for _, t in { 99.98, 100.01, 99.995, 100.002, 99.999, 100.03, 100.5 } do
	heard += if TrainSound.Step(jitter, t * PERIOD, PERIOD, true) then 1 else 0
end
check(heard == 1, "время шагнуло назад через границу такта — подход один")
local back = TrainSound.New()
TrainSound.Step(back, 5000.5 * PERIOD, PERIOD, true)
check(
	run(back, 100.4 * PERIOD, 110.4 * PERIOD, true, FPS["60 к/с"]) == 10,
	"часы переведены назад — подходы звучат дальше"
)

print("Какой звук")
-- Подходы подряд: номера звуков, громкости и скорости.
local function reps(state, first: number, count: number, sounds: number, pitch: number?): { any }
	local out = {}
	for beat = first, first + count - 1 do
		TrainSound.Step(state, (beat - 0.01) * PERIOD, PERIOD, true)
		if TrainSound.Step(state, (beat + 0.01) * PERIOD, PERIOD, true) then
			local index, share, speed = TrainSound.Pick(state, sounds, math.random, pitch or 0)
			table.insert(out, { index = index, volume = FULL * share, speed = speed })
		end
	end
	return out
end
for name, ids in PLAN do
	local pitch = Rules.Pitch[name]
	local list = reps(TrainSound.New(), 10, 3000, #ids, pitch)
	local repeats, used, low, high = 0, {}, math.huge, -math.huge
	local inside = #list == 3000
	for i, rep in list do
		repeats += if i > 1 and list[i - 1].index == rep.index then 1 else 0
		used[rep.index] = (used[rep.index] or 0) + 1
		inside = inside and rep.index >= 1 and rep.index <= #ids
		low, high = math.min(low, rep.speed), math.max(high, rep.speed)
	end
	local even = true
	for i = 1, #ids do
		even = even and (used[i] or 0) > 3000 / #ids * 0.8
	end
	check(
		inside and repeats == 0,
		("набор %s: 3000 подходов — без повтора подряд"):format(name)
	)
	check(even, ("набор %s: все звуки играют примерно поровну"):format(name))
	check(
		low >= 1 - pitch and high <= 1 + pitch and high - low > pitch,
		("набор %s: тон %.3f–%.3f"):format(name, low, high)
	)
end
check(
	near(Rules.Pitch.Iron, 0.04) and near(Rules.Pitch.SoftWood, 0.01) and near(Rules.Pitch.Mallet, 0.01),
	"тон: чугун ±4 %, дерево ±1 %"
)
local state = TrainSound.New()
reps(state, 10, 20, 4)
check(
	TrainSound.Pick(state, 1, math.random, 0) == 1,
	"набор из одного звука — он и играет"
)
state.last = 4
local fine = true
for _ = 1, 200 do
	state.last = 4
	local index = TrainSound.Pick(state, 3, math.random, 0)
	fine = fine and index >= 1 and index <= 3
end
check(fine, "набор сменили на короткий — номер в его пределах")

print("Громкость")
local tired = TrainSound.New()
local list = reps(tired, 10, 40, 4)
local full, down = true, true
for i, rep in list do
	full = full and (i > 8 or near(rep.volume, FULL))
	down = down and rep.volume <= FULL + 1e-9 and (i <= 8 or i > 30 or rep.volume < list[i - 1].volume)
end
check(full, "подходы 1–8 — полная")
check(down, "с 9-го по 30-й каждый тише прошлого")
check(
	near(list[30].volume, FULL / 3) and near(list[40].volume, FULL / 3),
	"30-й и дальше — треть полной"
)
-- отдых: время идёт дальше без тренировки
local function rest(seconds: number): number
	local s = TrainSound.New()
	reps(s, 10, 30, 4) -- последний кадр тренировки — 39.01 такта
	run(s, 39.01 * PERIOD + 0.01, 39.01 * PERIOD + seconds, false, FPS["60 к/с"])
	TrainSound.Step(s, 39.01 * PERIOD + seconds, PERIOD, true)
	local _, share = TrainSound.Pick(s, 4, math.random, 0)
	return FULL * share
end
check(near(rest(4.9), FULL / 3), "4.9 с вне поля — всё ещё треть")
check(near(rest(5.1), FULL), "5.1 с вне поля — снова полная")

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
