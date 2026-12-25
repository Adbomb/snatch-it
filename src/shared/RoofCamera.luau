-- Камера игрока на крыше музея и у Легендарного на тумбе — чистый расчёт (набор ×3, D118 п. 9), без сервисов Roblox и
-- состояния. Ведёт Controllers/MuseumCameraController, проверяет scripts/lune/check_roof_camera.luau.
--   Crosses(o, d, half, pad) — отрезок o → o + d в осях коробки задевает её (half — половина размера, pad — запас);
--   FadeInto(view, thing, out) — какие детали монстра или босса закрывают игрока: их добавляет в out. Сначала — шар по
--   габариту, потом коробки деталей: деталь на отрезке «камера → фокус» или «камера → корень» с запасом view.pad либо
--   ближе view.near к камере. Детали одной группы (голова и веки) гаснут вместе. near 0 — ничего не считается (Old);
--   Groups(parts, headOf) — детали по группам: веки и глаза (имя с Lid или Eye) — в группе своей головы headOf(деталь);
--   Facing(cf, half, at, look, pad) — игрок at стоит вплотную к монстру внизу, в зале, и тот перед ним по взгляду камеры:
--   гасить не нужно (D125 п. 3б);
--   Radius(size) — радиус грубого шара по размеру монстра: размер меняется (в руках — меньше, на крыше — больше);
--   FloorHit(focus, eye, gap) — доля отрезка «фокус → камера», на которой камеру остановить, чтобы она не ушла под
--   плиту крыши (плоскость — на gap выше плиты); nil — не мешает: над двором и за краем крыши правила нет. Точки —
--   в осях участка (от пола первого этажа).
-- Зависит от Config/MuseumSet, Config/UITokens.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Layout = require(Config:WaitForChild("MuseumSet")).Layout -- раскладка музея по набору (D117)

local T = require(Config:WaitForChild("UITokens")).MuseumCamera

local R = Layout.Roof
local MARGIN = Layout.RoofAccess.Zone.Margin -- запас к контуру крыши — как у MuseumSpace.OnRoofLocal
local TOP = R.Top - Layout.Size.Floor -- верх плиты крыши (Platform)
local PAD = TOP + R.Pad -- верх плит мест: по ним ходят
local HIDDEN = 0.95 -- деталь прозрачнее никого не закрывает (открытое веко)

export type Thing = {
	center: Vector3,
	radius: number, -- шар по габариту
	groups: { { any } }, -- детали (CFrame, Size, Transparency); группа гаснет целиком
}
export type View = { eye: Vector3, focus: Vector3, root: Vector3, pad: number, near: number }

local RoofCamera = {}

-- Одна ось теста плит: сужает [t0, t1]; nil — мимо.
local function slab(o: number, d: number, h: number, t0: number, t1: number): (number?, number)
	if math.abs(d) < 1e-6 then
		if o < -h or o > h then
			return nil, t1
		end
		return t0, t1
	end
	local u, v = (-h - o) / d, (h - o) / d
	if u > v then
		u, v = v, u
	end
	t0, t1 = math.max(t0, u), math.min(t1, v)
	if t0 > t1 then
		return nil, t1
	end
	return t0, t1
end

-- Второе значение — где отрезок входит в коробку (доля его длины).
function RoofCamera.Crosses(o: Vector3, d: Vector3, half: Vector3, pad: number): (boolean, number)
	local t0: number?, t1 = slab(o.X, d.X, half.X + pad, 0, 1)
	if t0 then
		t0, t1 = slab(o.Y, d.Y, half.Y + pad, t0, t1)
	end
	if t0 then
		t0, t1 = slab(o.Z, d.Z, half.Z + pad, t0, t1)
	end
	return t0 ~= nil, t0 or 1
end

-- Расстояние от точки до отрезка a → b.
local function toSegment(at: Vector3, a: Vector3, b: Vector3): number
	local ab = b - a
	local len2 = ab:Dot(ab)
	local t = if len2 > 1e-6 then math.clamp((at - a):Dot(ab) / len2, 0, 1) else 0
	return (a + ab * t - at).Magnitude
end

local function blocks(view: View, cf: CFrame, half: Vector3): boolean
	local eye = cf:PointToObjectSpace(view.eye)
	local gap = Vector3.new(
		math.max(math.abs(eye.X) - half.X, 0),
		math.max(math.abs(eye.Y) - half.Y, 0),
		math.max(math.abs(eye.Z) - half.Z, 0)
	)
	return gap.Magnitude < view.near
		or (RoofCamera.Crosses(eye, cf:PointToObjectSpace(view.focus) - eye, half, view.pad))
		or (RoofCamera.Crosses(eye, cf:PointToObjectSpace(view.root) - eye, half, view.pad))
end

-- cf и half — коробка монстра. В плане игрок внутри неё (с запасом pad — толщиной отрезка камеры), а её середина впереди
-- по взгляду look не меньше чем на четверть размера коробки вдоль взгляда (D127 п. 8: сбоку это ширина, а не длина), но
-- не больше четверти длины. Зашёл глубже — монстр уже вокруг камеры: гаснет, как прежде. Выше или ниже больше чем на
-- рост монстра — это другой этаж.
function RoofCamera.Facing(cf: CFrame, half: Vector3, at: Vector3, look: Vector3, pad: number): boolean
	local own = cf:PointToObjectSpace(at)
	if math.abs(own.X) > half.X + pad or math.abs(own.Z) > half.Z + pad or math.abs(own.Y) > half.Y * 2 then
		return false
	end
	local flat = math.sqrt(look.X * look.X + look.Z * look.Z)
	local center = cf.Position
	local ahead = (center.X - at.X) * look.X + (center.Z - at.Z) * look.Z
	local side = cf:VectorToObjectSpace(look)
	local along = math.abs(side.X) * half.X + math.abs(side.Z) * half.Z -- полразмера коробки вдоль взгляда
	return flat > 1e-3 and ahead >= math.min(flat * math.max(half.X, half.Z), along) / 2
end

function RoofCamera.Radius(size: Vector3): number
	return size.Magnitude / 2 * T.RoofSwell
end

function RoofCamera.Groups(parts: { any }, headOf: (any) -> any): { { any } }
	local groups: { [any]: { any } }, small = {}, {}
	for _, part in parts do
		if string.find(part.Name, "^Lid") or string.find(part.Name, "^Eye") then
			table.insert(small, part)
		elseif part.Transparency < HIDDEN then
			groups[part] = { part }
		end
	end
	for _, part in small do
		local head = headOf(part)
		local group = head and groups[head]
		if group then
			table.insert(group, part)
		else
			groups[part] = { part }
		end
	end
	local list = {}
	for _, group in groups do
		table.insert(list, group)
	end
	return list
end

function RoofCamera.FadeInto(view: View, thing: Thing, out: { [any]: boolean })
	if view.near <= 0 then
		return
	end
	local center, reach = thing.center, thing.radius + view.pad
	if
		(center - view.eye).Magnitude > thing.radius + view.near
		and toSegment(center, view.eye, view.focus) > reach
		and toSegment(center, view.eye, view.root) > reach
	then
		return
	end
	for _, group in thing.groups do
		for _, part in group do
			if part.Transparency < HIDDEN and blocks(view, part.CFrame, part.Size / 2) then
				for _, member in group do
					out[member] = true
				end
				break
			end
		end
	end
end

-- Контур крыши — тот же, что у MuseumSpace.OnRoofLocal: крылья и площадка босса. { x0, x1, z0, z1 }
local FOOT = {
	{ -R.Outer - MARGIN, -R.Inner + MARGIN, R.Front - MARGIN, R.Back + MARGIN },
	{ R.Inner - MARGIN, R.Outer + MARGIN, R.Front - MARGIN, R.Back + MARGIN },
	{ -R.Inner, R.Inner, R.BossFront - MARGIN, R.BossBack + MARGIN },
}

function RoofCamera.FloorHit(focus: Vector3, eye: Vector3, gap: number): number?
	local plane = PAD + gap
	if focus.Y <= plane or eye.Y >= plane then
		return nil
	end
	-- слой от верха плиты крыши до плоскости: в него сверху или, со стороны двора, сбоку под ковёр
	local y, half = (TOP + plane) / 2, (plane - TOP) / 2
	local best: number? = nil
	for _, f in FOOT do
		local center = Vector3.new((f[1] + f[2]) / 2, y, (f[3] + f[4]) / 2)
		local on, at =
			RoofCamera.Crosses(focus - center, eye - focus, Vector3.new((f[2] - f[1]) / 2, half, (f[4] - f[3]) / 2), 0)
		if on and (best == nil or at < best) then
			best = at
		end
	end
	return best
end

return RoofCamera
