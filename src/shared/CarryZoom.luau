--!strict
-- Камера с монстром в руках (D116 п. 2, D117 п. 14е): расстояние по его росту, плавный переход и возврат к расстоянию
-- игрока. Чистый расчёт без служб Roblox: его ведёт Controllers/MuseumCameraController, проверяет check_carry_zoom.
-- own — расстояние самого игрока; held — что он выбрал с монстром в руках (ближе или дальше, чем нужно монстру):
-- держится, пока руки не опустеют или не сменится монстр (HandsChanged). Потом камера возвращается к before — где игрок
-- был до ноши; отъехал с монстром дальше обычного — остаётся там, как и раньше. Вернулся к обычному расстоянию — выбора
-- больше нет. aim — к какому расстоянию ведём (или на каком стоим), low и cap — пределы: галерея, нокаут.
-- Что считается выбором. Дальше aim камеру может увести только игрок (стены и места лишь приближают её). Ближе — только
-- если сзади свободно (free) и расстояние не меняется Hold секунд: стена и камера, которая пружинит от неё назад, — не
-- выбор. На переходе и пока камера Roblox догоняет цель (Settle) выбор не читается. Приблизил у самой стены — выбор
-- прочтётся, когда сзади станет свободно; сменилось до этого нужное монстру расстояние — камера встанет по нему.

local CarryZoom = {}

export type Spec = { Near: number, Far: number, Per: number, Height: number }
export type State = {
	own: number,
	before: number,
	held: number?,
	aim: number,
	hands: boolean?, -- в руках стало другое: перейти к нужному, даже если камера уже там (её могла прижать стена)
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
	return { own = distance, before = distance, held = nil, aim = distance, move = nil, short = nil }
end

-- Взял монстра, бросил или в руках уже другой: выбор, сделанный с прежним, кончился. distance — где камера сейчас.
function CarryZoom.HandsChanged(state: State, distance: number)
	state.before, state.held = state.own, nil
	state.aim, state.short, state.hands = distance, nil, true
end

-- Галерея ли это для камеры с ношей: за стенами двора по x, от пола первого этажа и выше (хранилище под ней — нет).
-- at — точка в осях участка.
function CarryZoom.InGallery(at: Vector3, courtX: number): boolean
	return math.abs(at.X) > courtX and at.Y > 0
end

-- Пределы зума (low, cap) для Step: near и far — в галерее с ношей, knock — в нокауте не ближе (nil — не в нокауте).
function CarryZoom.Limits(gallery: boolean, near: number, far: number, knock: number?): (number, number)
	return math.max(if gallery then near else 0, knock or 0), if gallery then far else math.huge
end

-- Один кадр: distance — где камера сейчас, need — сколько нужно монстру (0 — руки пустые), low и cap — не ближе и не
-- дальше этого, free() — позади игрока до aim ничего нет. Возвращает расстояние, на котором держать камеру; nil — не
-- держать: игрок двигает её сам от low до cap.
function CarryZoom.Step(
	state: State,
	now: number,
	seconds: number,
	distance: number,
	need: number,
	low: number,
	cap: number,
	free: () -> boolean
): number?
	if not state.move then
		local chosen = distance > state.aim + EPS
		if distance < state.aim - EPS and distance > low - EPS then -- ближе low прижимает только стена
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
			-- где камера стояла бы с этим монстром без выбора игрока
			local usual = math.min(math.max(state.before, need, low), cap)
			state.held = if need > 0 and math.abs(distance - usual) > EPS then distance else nil
			state.own = if need <= 0 or distance > usual + EPS then distance else state.before
			state.aim, state.short = distance, nil
		end
	end
	local want = math.min(math.max(state.held or math.max(state.own, need), low), cap)
	if state.hands or math.abs(want - state.aim) > EPS then
		state.hands = nil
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
