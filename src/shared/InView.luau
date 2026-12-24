--!strict
-- Кого сейчас оживлять (D114, владелец 2026-12-24): виден ли монстр камере и какую долю высоты экрана он занимает, —
-- и как часто его обновлять. Монстр — шар по габариту, а не точка в центре: огромный не застывает у края экрана.
-- Чистые функции без сервисов: их зовут Controllers/CreatureController и Controllers/BossAnimController, проверяет
-- scripts/lune/check_monster_life.luau.
--   From(camera, fov, aspect) — камера этого кадра; кадр расширен на Margin своей ширины и высоты с каждой стороны;
--   Share(view, center, size) — доля высоты экрана, которую занимает наибольший размер монстра; nil — вне кадра. Ближе
--     Near наибольших размеров — в кадре всегда, даже за спиной;
--   Due(clock, dt, share) — пора ли обновить: прошедшее с прошлого обновления время или nil. Не реже Slowest в секунду,
--     если столько кадров вообще есть; часы у монстров со сдвигом — мелкие обновляются не все в одном кадре.
-- Числа — GameConfig.MonsterLife.

local L = require(script.Parent.Config.GameConfig).MonsterLife

export type View = {
	frame: CFrame,
	tan: number, -- тангенс половины угла обзора по высоте
	tanX: number, -- то же с запасом: по ширине и по высоте
	tanY: number,
	lenX: number,
	lenY: number,
}
export type Clock = {
	since: number, -- с: прошло с прошлого обновления
	due: number, -- с: осталось до следующего
	seen: boolean, -- был в кадре
	shift: number, -- 0…1: свой сдвиг
}

local InView = {}

function InView.From(camera: CFrame, fov: number, aspect: number): View
	local tan = math.tan(math.rad(fov / 2))
	local tanY = tan * (1 + 2 * L.Margin)
	local tanX = tanY * aspect
	return {
		frame = camera,
		tan = tan,
		tanX = tanX,
		tanY = tanY,
		lenX = math.sqrt(1 + tanX * tanX),
		lenY = math.sqrt(1 + tanY * tanY),
	}
end

function InView.Share(view: View, center: Vector3, size: Vector3): number?
	local at = view.frame:PointToObjectSpace(center)
	local largest = math.max(size.X, size.Y, size.Z)
	local distance = at.Magnitude
	if distance > largest * L.NearSizes then
		local radius = size.Magnitude / 2
		local ahead = -at.Z
		if
			ahead < -radius
			or math.abs(at.X) - ahead * view.tanX > radius * view.lenX
			or math.abs(at.Y) - ahead * view.tanY > radius * view.lenY
		then
			return nil
		end
	end
	return largest / (2 * math.max(distance, 1e-3) * view.tan)
end

function InView.Clock(seed: number): Clock
	return { since = 0, due = 0, seen = false, shift = (seed % 997) * 0.618 % 1 }
end

-- Монстр ушёл из кадра: накопленное время обнуляется. true — только что ушёл.
function InView.Leave(clock: Clock): boolean
	local was = clock.seen
	clock.seen, clock.since, clock.due = false, 0, 0
	return was
end

function InView.Every(share: number): number
	for _, rate in L.Rates do
		if share >= rate.Share then
			return 1 / rate.PerSecond
		end
	end
	return 1 / L.Slowest
end

function InView.Due(clock: Clock, dt: number, share: number): number?
	local every = InView.Every(share)
	clock.since += dt
	clock.due -= dt
	if clock.seen and clock.due > dt / 4 and clock.since + dt <= 1 / L.Slowest + 1e-4 then
		return nil
	end
	-- первый раз в кадре — сразу, а следующий — со своим сдвигом
	clock.due = if clock.seen then math.max(clock.due, -every) + every else every * clock.shift
	clock.seen = true
	local since = clock.since
	clock.since = 0
	return since
end

return InView
