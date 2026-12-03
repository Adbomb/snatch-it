-- Линия взгляда камеры сцены поимки (D80 п. 3, владелец 2026-12-03): после разброса точки падения Ловибум часто лежит
-- у стены каньона — перед кадром вида сбоку (и один раз перед кадрами раскрытия) камера проверяет лучами путь до
-- центра монстра и до центра Ловибума. Мешает стена, дерево или другое непрозрачное — камера уходит на другую
-- сторону; не помогает — выше (шагами до предела) на менее закрытой стороне; на крайний случай — ближе по лучу,
-- сразу перед первой помехой (кадр тогда шире по FOV, чтобы всё осталось в кадре). Числа — Throw.Show.Scene.Sight.
--   Choose(build, first, exclude) — выбор один раз на кадр: build(sign, raise) → виды { eye, look, fov, targets } для
--                                   стороны sign (1 — своя, −1 — другая) и подъёма raise (добавка к вертикали
--                                   направления взгляда; кадр по габаритам считает build); first — с какой стороны
--                                   начинать. Возвращает sign, raise и виды (крайний случай — eye ближе, fov шире,
--                                   reach — предел вылета камеры от точки взгляда);
--   Blocked(view, exclude)        — сколько лучей вида закрыто (от каждой цели к глазу: глаз внутри стены — тоже);
--   Pull(view, exclude)           — крайний случай: глаз ближе по лучу — за Margin до первой помехи, не ближе MinArm;
--   Fit(eye, look, fov, reach)    — глаз не дальше reach от точки взгляда, FOV шире настолько, чтобы кадр остался
--                                   (не больше FovMax);
--   Mirror(v, normal)             — вектор, отражённый в вертикальной плоскости с нормалью normal (другая сторона).
-- Hooks.cast(from, to, exclude) → расстояние от from до первой непрозрачной помехи на пути к to или nil (Lune-проверка
-- подменяет своим миром). exclude — что не мешает (сцена показа, персонажи).
-- Только показ у бросающего: ничего не решает и не шлёт серверу.
-- Зависит от Config/GameConfig (Throw.Show.Scene.Sight).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))

local Sight = GameConfig.Throw.Show.Scene.Sight

local CaptureSight = {}

export type View = {
	eye: Vector3,
	look: Vector3,
	fov: number,
	targets: { Vector3 },
	reach: number?,
	key: string?,
}

-- Первая непрозрачная помеха на отрезке from → to (шар радиуса Sight.Radius; 0 — луч): прозрачное (Transparency ≥
-- Opaque: стекло, невидимые границы) пропускается, не больше Skips раз. Части без CanQuery лучи не видят — поэтому
-- невидимый брусок столкновений (CanCollide, Transparency 1) — помеха: за ним стоит видимая стена-меш без CanQuery
-- (каньон с мешами стен, World/CanyonMeshes — «CanyonCollide»).
local function cast(from: Vector3, to: Vector3, exclude: { Instance }): number?
	local delta = to - from
	if delta.Magnitude < 1e-3 then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = exclude
	params.IgnoreWater = true
	for _ = 1, Sight.Skips do
		local hit = if Sight.Radius > 0
			then workspace:Spherecast(from, Sight.Radius, delta, params)
			else workspace:Raycast(from, delta, params)
		if not hit then
			return nil
		end
		local part = hit.Instance
		if
			not part:IsA("BasePart")
			or part:IsA("Terrain")
			or part.Transparency < Sight.Opaque
			or (part.CanCollide and part.Transparency >= 1)
		then
			return hit.Distance
		end
		params:AddToFilter(part)
	end
	return nil
end

CaptureSight.Hooks = { cast = cast }

-- Вектор, отражённый в вертикальной плоскости с нормалью normal (горизонтальной, единичной).
function CaptureSight.Mirror(v: Vector3, normal: Vector3): Vector3
	return v - normal * (2 * v:Dot(normal))
end

-- Сколько лучей вида закрыто: от каждой цели к глазу (луч от цели: глаз внутри стены или дерева тоже закрыт).
function CaptureSight.Blocked(view: View, exclude: { Instance }): number
	local n = 0
	for _, target in view.targets do
		if CaptureSight.Hooks.cast(target, view.eye, exclude) then
			n += 1
		end
	end
	return n
end

-- Глаз не дальше reach от точки взгляда; FOV шире настолько, чтобы то, что было в кадре на расстоянии точки взгляда,
-- осталось в кадре (не больше FovMax). reach nil — без изменений.
function CaptureSight.Fit(eye: Vector3, look: Vector3, fov: number, reach: number?): (Vector3, number)
	local arm = eye - look
	local length = arm.Magnitude
	if not reach or length <= reach or length < 1e-3 then
		return eye, fov
	end
	local wide = math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) * length / reach))
	return look + arm / length * reach, math.max(fov, math.min(wide, Sight.FovMax))
end

-- Крайний случай: глаз ближе по лучу от точки взгляда — за Margin до первой помехи (на луче взгляда или на лучах от
-- целей), но не ближе MinArm. Меняет view (eye, fov, reach).
function CaptureSight.Pull(view: View, exclude: { Instance })
	local arm = view.eye - view.look
	local length = arm.Magnitude
	if length < 1e-3 then
		return
	end
	local dir = arm / length
	local reach = length
	for _, from in { view.look, table.unpack(view.targets) } do
		local hit = CaptureSight.Hooks.cast(from, view.eye, exclude)
		if hit then
			local along = (from + (view.eye - from).Unit * hit - view.look):Dot(dir)
			if along > 0 then -- помеха между точкой взгляда и камерой (за целью — не поможет)
				reach = math.min(reach, along - Sight.Margin)
			end
		end
	end
	reach = math.max(reach, Sight.MinArm)
	if reach < length then
		view.eye, view.fov = CaptureSight.Fit(view.eye, view.look, view.fov, reach)
		view.reach = reach
	end
end

local function score(views: { View }, exclude: { Instance }): number
	local n = 0
	for _, v in views do
		n += CaptureSight.Blocked(v, exclude)
	end
	return n
end

-- Выбор стороны и высоты камеры (один раз на кадр): своя сторона → другая → выше на менее закрытой (меньше закрытых
-- лучей; поровну — ниже) → крайний случай: самый открытый из проверенных подъёмов и ближе по лучу.
function CaptureSight.Choose(
	build: (number, number) -> { View },
	first: number?,
	exclude: { Instance }
): (number, number, { View })
	local own = if first == -1 then -1 else 1
	local views = build(own, 0)
	local blocked = score(views, exclude)
	if blocked == 0 then
		return own, 0, views
	end
	local other = build(-own, 0)
	local otherBlocked = score(other, exclude)
	if otherBlocked == 0 then
		return -own, 0, other
	end
	local sign = own
	if otherBlocked < blocked then
		sign, views, blocked = -own, other, otherBlocked
	end
	local raise = 0
	local steps = math.floor(Sight.RaiseMax / Sight.RaiseStep + 1e-6)
	for i = 1, steps do
		local lifted = build(sign, i * Sight.RaiseStep)
		local n = score(lifted, exclude)
		if n == 0 then
			return sign, i * Sight.RaiseStep, lifted
		end
		if n < blocked then
			raise, views, blocked = i * Sight.RaiseStep, lifted, n
		end
	end
	for _, v in views do
		CaptureSight.Pull(v, exclude)
	end
	return sign, raise, views
end

return CaptureSight
