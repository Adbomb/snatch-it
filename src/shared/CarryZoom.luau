--!strict
-- Камера с монстром в руках (D116 п. 2): расстояние по его росту, плавный переход и возврат к расстоянию игрока.
-- Чистый расчёт без служб Roblox — его ведёт Controllers/MuseumCameraController, проверяет check_carry_zoom.luau.
-- own — расстояние, которое выбрал сам игрок; aim — к какому ведём (или на каком стоим). Дальше aim камеру может увести
-- только игрок (стены и места лишь приближают её) — это его выбор, его не трогаем. Ближе — его выбор, только если сзади
-- свободно (free) и расстояние не меняется Hold секунд: камера, которая пружинит назад от стены, — не выбор. На переходе
-- и пока камера Roblox догоняет цель (Settle) выбор не читается.

local CarryZoom = {}

export type Spec = { Near: number, Far: number, Per: number, Height: number }
export type State = {
	own: number,
	aim: number,
	move: { from: number, start: number }?,
	short: { at: number, since: number }?, -- ближе aim: с какого времени стоит здесь, и позади свободно
}

local EPS = 0.1 -- расстояния ближе этого — одно и то же (стадов)
CarryZoom.Hold = 0.25 -- столько камера стоит ближе — тогда это выбор игрока (секунд)
CarryZoom.Settle = 0.6 -- после перехода ждать камеру Roblox не дольше этого (секунд)

-- Расстояние камеры для монстра такого роста.
function CarryZoom.Distance(spec: Spec, height: number): number
	return math.clamp(spec.Near + spec.Per * (height - spec.Height), spec.Near, spec.Far)
end

function CarryZoom.New(distance: number): State
	return { own = distance, aim = distance, move = nil, short = nil }
end

-- Один кадр: distance — где камера сейчас, need — сколько нужно монстру (0 — руки пустые), cap — не дальше этого,
-- free() — позади игрока до aim ничего нет. Возвращает расстояние, на котором держать камеру; nil — не держать.
function CarryZoom.Step(
	state: State,
	now: number,
	seconds: number,
	distance: number,
	need: number,
	cap: number,
	free: () -> boolean
): number?
	if not state.move then
		local chosen = distance > state.aim + EPS
		if distance < state.aim - EPS and distance > need + EPS then
			local short = state.short
			if not short or math.abs(short.at - distance) > EPS or not free() then
				state.short = { at = distance, since = now }
			else
				chosen = now - short.since >= CarryZoom.Hold
			end
		else
			state.short = nil
		end
		if chosen then
			state.own, state.aim, state.short = distance, distance, nil
		end
	end
	local want = math.min(math.max(state.own, need), cap)
	if math.abs(want - state.aim) > EPS then
		state.move = { from = distance, start = now }
		state.short = nil
		state.aim = want
	end
	local move = state.move
	if not move then
		return nil
	end
	local passed = now - move.start
	if passed >= seconds and (math.abs(distance - state.aim) <= EPS or passed >= seconds + CarryZoom.Settle) then
		state.move = nil
	end
	local f = math.min(1, passed / seconds)
	return move.from + (state.aim - move.from) * f * f * (3 - 2 * f)
end

return CarryZoom
