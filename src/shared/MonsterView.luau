-- Кадр «вот твой монстр» (D119, шаг 4 обучения): откуда смотреть, чтобы монстр был виден целиком, стоял ниже панели и был
-- крупным. Чистые функции без камеры и мира: клиент (Client/World/MonsterShow) только выбирает сторону без преград.
--   Frame(box, size, front, yaw, lens, cfg) — камера: монстр — коробка size с серединой box; front — к зрителю (от
--     постамента к табличке), yaw — поворот вбок, градусов; lens — экран: вертикальный угол обзора (градусы), отношение
--     сторон, top — доля высоты, занятая сверху (кнопки Roblox и панель). Коробка вписана в свободную часть экрана.
--   Points(box, size, seen) — точки монстра, которые должны быть видны: верх, середина и низ; seen — доля габарита.
--   Crosses(from, to, box, size) — проходит ли отрезок через коробку (табличка для лучей мира не видна).
--   Rect(camera, box, size, lens) — где коробка на экране: x0, y0, x1, y1 в долях экрана (0, 0 — левый верх).
--   Tall(camera, box, size, lens) — рост монстра в долях высоты экрана.
-- Числа — GameConfig.Guide.Show. Проверка — scripts/lune/check_monster_view.luau.

local MonsterView = {}

export type Lens = { fov: number, aspect: number, top: number }
export type Rect = { x0: number, y0: number, x1: number, y1: number }

local TRIES = 24 -- делений пополам: расстояние точнее сотой стада
local PASSES = 4 -- поправок наклона: середина коробки — в середину свободного места

local function project(camera: CFrame, at: Vector3, lens: Lens): (number, number, number)
	local p = camera:PointToObjectSpace(at)
	local depth = -p.Z
	local half = math.tan(math.rad(lens.fov) / 2) * math.max(depth, 1e-3)
	return 0.5 + p.X / (2 * half * lens.aspect), 0.5 - p.Y / (2 * half), depth
end

function MonsterView.Rect(camera: CFrame, box: CFrame, size: Vector3, lens: Lens): (Rect, number)
	local r = { x0 = math.huge, y0 = math.huge, x1 = -math.huge, y1 = -math.huge }
	local near = math.huge
	for _, sx in { -0.5, 0.5 } do
		for _, sy in { -0.5, 0.5 } do
			for _, sz in { -0.5, 0.5 } do
				local x, y, depth = project(camera, box * Vector3.new(sx * size.X, sy * size.Y, sz * size.Z), lens)
				r.x0, r.x1 = math.min(r.x0, x), math.max(r.x1, x)
				r.y0, r.y1 = math.min(r.y0, y), math.max(r.y1, y)
				near = math.min(near, depth)
			end
		end
	end
	return r, near
end

function MonsterView.Tall(camera: CFrame, box: CFrame, size: Vector3, lens: Lens): number
	local _, _, depth = project(camera, box.Position, lens)
	return size.Y / (2 * math.tan(math.rad(lens.fov) / 2) * math.max(depth, 1e-3))
end

function MonsterView.Points(box: CFrame, size: Vector3, seen: number): { Vector3 }
	local half = size / 2 * seen
	local points = { box.Position, box * Vector3.new(0, half.Y, 0) }
	for _, sx in { -1, 1 } do
		table.insert(points, box * Vector3.new(sx * half.X, 0, 0))
		for _, sz in { -1, 1 } do
			for _, sy in { -1, 1 } do
				table.insert(points, box * Vector3.new(sx * half.X, sy * half.Y, sz * half.Z))
			end
		end
	end
	return points
end

function MonsterView.Crosses(from: Vector3, to: Vector3, box: CFrame, size: Vector3): boolean
	local a, b = box:PointToObjectSpace(from), box:PointToObjectSpace(to)
	local enter, leave = 0, 1
	for _, axis in { "X", "Y", "Z" } do
		local at, way, half = (a :: any)[axis], (b :: any)[axis] - (a :: any)[axis], (size :: any)[axis] / 2
		if math.abs(way) < 1e-6 then
			if math.abs(at) > half then
				return false
			end
		else
			local one, two = (-half - at) / way, (half - at) / way
			enter, leave = math.max(enter, math.min(one, two)), math.min(leave, math.max(one, two))
		end
	end
	return enter <= leave
end

function MonsterView.Frame(box: CFrame, size: Vector3, front: Vector3, yaw: number, lens: Lens, cfg: any): CFrame
	local flat = Vector3.new(front.X, 0, front.Z).Unit
	local pitch = math.rad(cfg.Pitch)
	local side = CFrame.Angles(0, math.rad(yaw), 0) * flat
	local dir = side * math.cos(pitch) + Vector3.new(0, math.sin(pitch), 0)
	-- свободное место: под панелью и подписью «+N/сек», над нижним краем; монстр занимает долю Fill от него
	local top, low = lens.top + cfg.Gap, 1 - cfg.Low
	local middle, room = (top + low) / 2, (low - top) * cfg.Fill
	local wide = (1 - 2 * cfg.Side) * cfg.Fill
	local function place(distance: number, y: number): CFrame
		local up = math.atan((y - 0.5) * 2 * math.tan(math.rad(lens.fov) / 2))
		return CFrame.lookAt(box.Position + dir * distance, box.Position) * CFrame.Angles(up, 0, 0)
	end
	local y = middle
	local camera = place(size.Magnitude, y)
	for _ = 1, PASSES do
		local near, far = size.Magnitude / 2, size.Magnitude * 40
		for _ = 1, TRIES do
			local distance = (near + far) / 2
			local rect, depth = MonsterView.Rect(place(distance, y), box, size, lens)
			local fits = depth > cfg.Near and rect.y1 - rect.y0 <= room and rect.x1 - rect.x0 <= wide
			if fits then
				far = distance
			else
				near = distance
			end
		end
		camera = place(far, y)
		local rect = MonsterView.Rect(camera, box, size, lens)
		y += middle - (rect.y0 + rect.y1) / 2
	end
	return camera
end

return MonsterView
