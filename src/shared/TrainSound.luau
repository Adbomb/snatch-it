-- Звук подхода с гантелью (docs/LOGIC_PLAN.md ч. 7): когда он звучит и какой. Чистые правила — проверяет
-- scripts/lune/check_train_sound.luau, играет Controllers/TrainingController.
-- Подход — рука вверху, в тот же миг, что «+N»: общее серверное время перешло в новый такт (по нему же сервер начисляет
-- силу, GymService). Звук — случайный из набора, но не прошлый; тон ± Pitch набора; после FullReps подходов тише, к
-- QuietReps — QuietShare громкости; ResetAfter секунд вне поля — счёт заново, громкость снова полная.
--   New()                              — счёт подходов игрока;
--   Step(state, now, period, training) — каждый кадр: серверное время, такт (с), идёт ли тренировка; true — подход;
--   Pick(state, count, random, pitch)  — что играть из count звуков: номер, доля громкости, скорость 1 ± pitch;
--                                        random() — 0…1.
-- Зависит от Config/GameConfig (Sounds.TrainingRules).

local GameConfig = require(script.Parent.Config.GameConfig)

local Rules = GameConfig.Sounds.TrainingRules

export type State = {
	beat: number?, -- номер такта прошлого кадра
	trainedAt: number?, -- серверное время последнего кадра тренировки
	reps: number, -- подходов подряд
	last: number?, -- номер прошлого звука
}

local TrainSound = {}

function TrainSound.New(): State
	return { beat = nil, trainedAt = nil, reps = 0, last = nil }
end

function TrainSound.Step(state: State, now: number, period: number, training: boolean): boolean
	local beat = math.floor(now / period)
	local last = state.beat
	local crossed = last ~= nil and beat > last
	-- серверное время уточняется: шаг назад через границу такта — не новый подход, а перевод часов — новый счёт тактов
	if last == nil or beat ~= last - 1 then
		state.beat = beat
	end
	if not training then
		return false
	end
	if state.trainedAt and now - state.trainedAt >= Rules.ResetAfter then
		state.reps = 0
	end
	state.trainedAt = now
	if crossed then
		state.reps += 1
	end
	return crossed
end

function TrainSound.Pick(state: State, count: number, random: () -> number, pitch: number): (number, number, number)
	local last = state.last
	local index
	if last and last <= count and count > 1 then
		index = math.min(count - 1, 1 + math.floor(random() * (count - 1)))
		if index >= last then
			index += 1 -- прошлый звук пропущен
		end
	else
		index = math.min(count, 1 + math.floor(random() * count))
	end
	state.last = index
	local quiet = math.clamp((state.reps - Rules.FullReps) / (Rules.QuietReps - Rules.FullReps), 0, 1)
	local share = 1 + (Rules.QuietShare - 1) * quiet
	return index, share, 1 + (2 * random() - 1) * pitch
end

return TrainSound
