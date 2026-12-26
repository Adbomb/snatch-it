--!strict
-- Эффекты новой сцены босса «Гроза босса» (D138, часть 3 docs/BOSS_SCENE_PLAN.md): волна плит, обломки, вихрь, молния со
-- скачком света, рисованный удар, трещины, пыль, дождь, линии скорости, звук новых событий, кольцо «CAUGHT!».
-- Детали создаются один раз в начале сцены и прячутся (создание посреди сцены — рывок кадра); каждый кадр их место —
-- функция времени сцены t: без часов, накопления и твинов (частицы Roblox — единственное исключение: им ставится
-- TimeScale). Лёгкая версия — вторые числа пар Config/BossScene.Fx.
-- Вспышки — только через журнал CaptureGrade.Allow: нельзя — молния без скачка света, вместо рисованного удара — поза и
-- контур.
-- Зависит от Config/BossScene (Fx), Shared/BossSceneMotion (где пёс), World/CaptureVfx (текстуры, пыль, бюджет), World/CaptureEpic (трещины).

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"):WaitForChild("BossScene"))
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local Motion = require(Shared:WaitForChild("BossSceneMotion"))
local CaptureEpic = require(Client:WaitForChild("World"):WaitForChild("CaptureEpic"))
local CaptureVfx = require(Client:WaitForChild("World"):WaitForChild("CaptureVfx"))

local Fx = Config.Fx
local WHITE, BLACK = Color3.new(1, 1, 1), Color3.new(0, 0, 0)
local HIDDEN = CFrame.new(0, -300, 0) -- выше границы, за которой Roblox удаляет детали
local FLOOR_FROM = 30 -- луч вниз за цветом пола — с такой высоты

local BossSceneFx = {}

export type Setup = {
	folder: Folder,
	feet: Vector3, -- ступни игрока
	k: number, -- множитель точек (большой аватар)
	low: boolean,
	grade: any, -- World/CaptureGrade
	hud: any, -- UI/ThrowHud
	color: Color3, -- цвет босса (кольцо, трещины)
	character: Model?,
	outline: Highlight, -- контур пса
	group: SoundGroup?,
	later: ((number) -> boolean) -> (), -- отдать шаг эффекта в список показа (кольцо)
}

type Slab = {
	part: BasePart,
	home: Vector3, -- верх плиты на земле (k = 1)
	far: { number }, -- до каждого удара
	lane: boolean, -- перед лапами: после волны ложится ровно
	turn: number,
	lean: Vector3, -- ось наклона
	seed: number,
	orbit: { angle: number, radius: number, high: number, delay: number, spin: Vector3 }?, -- есть у плит вихря
}
type Cube = {
	part: BasePart,
	flights: { any }, -- вылеты: удар и прыжок
	orbit: { angle: number, radius: number, high: number, delay: number, spin: Vector3 },
}

export type Handle = {
	Step: (self: Handle, t: number, core: Vector3, camera: CFrame) -> (number, number),
	Drawn: (self: Handle) -> boolean,
	Destroy: (self: Handle) -> (),
}

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

local function pick(pair: { any }, low: boolean): any
	return pair[if low then 2 else 1]
end

local function smooth(x: number): number
	local u = math.clamp(x, 0, 1)
	return u * u * (3 - 2 * u)
end

local function point(p: { number }): Vector3
	return Vector3.new(p[1], p[3] or 0, -p[2])
end

local function turned(v: Vector3): CFrame
	return CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
end

-- Пол карты под точкой at: деталь клетки или nil (куст, камень, ничего).
local function floorAt(at: Vector3, params: RaycastParams): BasePart?
	local hit = workspace:Raycast(at + Vector3.new(0, FLOOR_FROM, 0), Vector3.new(0, -FLOOR_FROM - 3, 0), params)
	if hit and hit.Instance:IsA("BasePart") and math.abs(hit.Position.Y - at.Y) < 0.6 then
		return hit.Instance
	end
	return nil
end

-- ── плиты ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local function makeSlabs(set: Setup, rng: Random): ({ Slab }, Color3)
	local S, V = Fx.Slabs, Fx.Storm
	local count, size = pick(S.Count, set.low), pick(S.Size, set.low)
	local step = size[1]
	local hit = Motion.Spot(Fx.Hits[1].Where, Fx.Hits[1].At)
	local spots = {}
	local n = math.ceil(S.Reach / step) + 1
	for i = -n, n do
		for j = -n, n do
			local at = hit + Vector3.new(i * step, 0, j * step)
			local r = (at - hit).Magnitude
			-- дальше кустов не ставим: плита прошла бы сквозь них
			if
				at.Magnitude >= S.Clear
				and r <= S.Reach + step / 2
				and (math.abs(at.X) + step / 2) * set.k <= Config.Room.Free
			then
				table.insert(spots, { at = at, r = r })
			end
		end
	end
	table.sort(spots, function(a, b)
		return a.r < b.r
	end)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local map = workspace:FindFirstChild("World")
	params.FilterDescendantsInstances = if map then { map } else {}
	local folder = Instance.new("Folder")
	folder.Name = "BossSlabs"
	local out: { Slab } = {}
	local near: { Slab } = {}
	local ground = Color3.new(0.5, 0.5, 0.45)
	for i = 1, math.min(count, #spots) do
		local at = spots[i].at
		local cell = floorAt(set.feet + at * set.k, params)
		if cell then
			local part = Instance.new("Part")
			part.Name = "BossSlab"
			ghost(part)
			local tone = rng:NextNumber(S.Tone[1], S.Tone[2])
			part.Color = cell.Color:Lerp(if tone < 0 then BLACK else WHITE, math.abs(tone))
			part.Material = cell.Material
			part.MaterialVariant = cell.MaterialVariant
			part.Size = Vector3.new(size[1] - 0.06, size[2], size[3] - 0.06) * set.k
			part.CFrame = HIDDEN
			part.Parent = folder
			if #out == 0 then
				ground = cell.Color
			end
			local far = {}
			for _, h in Fx.Hits do
				table.insert(far, (at - Motion.Spot(h.Where, h.At)).Magnitude)
			end
			local out_ = at - hit
			out_ = if out_.Magnitude > 0.1 then out_.Unit else Vector3.xAxis
			table.insert(out, {
				part = part,
				home = at,
				far = far,
				lane = at.Z - hit.Z > 2 and math.abs(at.X - hit.X) < S.Lane,
				turn = rng:NextNumber(-6, 6),
				lean = Vector3.new(0, 1, 0):Cross(out_),
				seed = rng:NextNumber(),
				orbit = nil,
			})
			if (at - hit).Magnitude <= V.Take then
				table.insert(near, out[#out])
			end
		end
	end
	-- в вихрь — каждая n-я из ближних, винтом: ровно по кругу и по высоте
	local whirled = math.min(pick(V.Slabs, set.low), #near)
	for i = 1, whirled do
		local slab = near[math.floor((i - 0.5) * #near / whirled) + 1]
		local along = (i - 0.5) / whirled
		slab.orbit = {
			angle = along * V.Coils * math.pi * 2 + rng:NextNumber(-0.2, 0.2),
			radius = rng:NextNumber(V.Radius[1], V.Radius[2]),
			high = V.High[1] + (V.High[2] - V.High[1]) * along,
			delay = rng:NextNumber(0, 0.35),
			spin = Vector3.new(rng:NextNumber(-80, 80), rng:NextNumber(-60, 60), rng:NextNumber(-80, 80)),
		}
	end
	folder.Parent = set.folder
	return out, ground
end

-- Плита на земле в миг t: подъём верха, наклон ° от центра, видна ли.
local function slabGround(slab: Slab, t: number): (number, number, boolean)
	local S = Fx.Slabs
	local up, tilt, seen = 0, 0, false
	for i, hit in Fx.Hits do
		if t >= hit.At then
			local r = slab.far[i]
			local u = (t - hit.At - math.max(0, r - S.Core) / S.Speed) / S.Time
			local fade = 1 - smooth((r - S.Core) / (S.Reach - S.Core))
			local rise = S.Rise * hit.Power * (if r < S.Core then 0.12 else fade) * (0.75 + 0.5 * slab.seed)
			if u > 0 then
				-- вверх быстро, вниз с тяжестью и малым подскоком
				local wave = if u < 0.35
					then math.sin(u / 0.35 * math.pi / 2)
					elseif u < 1 then 1 - ((u - 0.35) / 0.65) ^ 2
					elseif u < 1.35 then 0.1 * math.sin((u - 1) / 0.35 * math.pi)
					else 0
				up = math.max(up, rise * wave)
				tilt += S.Tilt * hit.Power * fade * wave * 2.2
				-- в кольце вокруг лап плиты остаются сдвинутыми, у самых лап — снова пол
				local ring = if slab.lane or r < S.Broken[1]
					then 0
					else 1 - smooth((r - S.Broken[1]) / (S.Broken[2] - S.Broken[1]))
				local broken = hit.Power * ring * smooth(u)
				up = math.max(up, S.Lift * broken * (0.3 + slab.seed))
				tilt = math.max(tilt, S.Tilt * broken * (0.4 + slab.seed))
				seen = seen or broken > 0.02 or u < 1.35
			end
		end
	end
	return up, tilt, seen
end

-- Второе значение — видна ли: лежащая вровень с полом спрятана.
local function slabPose(slab: Slab, t: number, k: number): (CFrame, boolean)
	local up, tilt, seen = slabGround(slab, t)
	local S = Fx.Slabs
	local half = slab.part.Size.Y / 2 / k
	local cf = CFrame.new(slab.home + Vector3.new(0, S.Above + up, 0))
		* CFrame.fromAxisAngle(slab.lean, -math.rad(tilt))
		* CFrame.Angles(0, math.rad(slab.turn * math.min(1, tilt / S.Tilt)), 0)
		* CFrame.new(0, -half, 0)
	return cf, seen
end

-- ── борозды ────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Когти пашут пол: по Claws полос за каждой передней лапой. Grow(t) — до мига t, nil — спрятать.
local function makeFurrows(set: Setup, folder: Instance): any
	local G = Fx.Furrows
	local lines = {}
	for _, joint in { "FLowerL", "FLowerR" } do
		local start = Motion.Dragged(G.At)[joint]
		if start then
			for i = 1, G.Claws do
				local part = Instance.new("Part")
				part.Name = "BossFurrow"
				part.Color = Color3.fromHex(G.Color)
				ghost(part)
				part.CFrame = HIDDEN
				part.Parent = folder
				table.insert(
					lines,
					{ part = part, joint = joint, from = start, side = (i - (G.Claws + 1) / 2) * G.Gap }
				)
			end
		end
	end
	local furrows = {}
	function furrows.Grow(_: any, t: number?)
		local now = if t then Motion.Dragged(t) else {}
		for _, line in lines do
			local at = now[line.joint]
			if at then
				local way = Vector3.new(at.X - line.from.X, 0, at.Z - line.from.Z)
				local dir = if way.Magnitude > 0.05 then way.Unit else Vector3.zAxis
				local long = way.Magnitude + G.Tail * smooth(((t :: number) - G.At) / 0.5)
				local side = dir:Cross(Vector3.new(0, 1, 0)) * line.side
				local mid = Vector3.new(at.X, 0, at.Z) + side - dir * long / 2
				line.part.Size = Vector3.new(G.Width, 0.08, math.max(0.1, long)) * set.k
				line.part.CFrame = CFrame.lookAt(set.feet + mid * set.k, set.feet + (mid + dir) * set.k)
			else
				line.part.CFrame = HIDDEN
			end
		end
	end
	return furrows
end

-- ── вихрь ──────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Место в вихре: из from (на земле) — вверх и по кругу вокруг пса. centre — пёс. k = 1.
local function whirl(orbit: any, from: CFrame, t: number, centre: Vector3, free: number): CFrame
	local V = Fx.Storm
	local run = math.max(0, math.min(t, V.To) - V.From - orbit.delay)
	local w = smooth(run / V.Rise)
	-- разгон: первые Rise секунд угол растёт квадратично
	local angle = orbit.angle + math.rad(V.Turn) * (if run < V.Rise then run * run / (2 * V.Rise) else run - V.Rise / 2)
	-- перед псом куски проносятся быстрее, за ним и по бокам их больше
	angle -= V.Thin * math.cos(angle)
	local dir = Vector3.new(math.cos(angle), 0, math.sin(angle))
	-- перед псом (к игроку, +Z) — низко: морда открыта; по бокам — в полную высоту
	local front = smooth((dir.Z - 0.2) / 0.45)
	local high = orbit.high + (math.min(orbit.high, V.Front) - orbit.high) * front
	-- круг сплюснут там, где тесно: к игроку и к кустам (free — сколько свободно от оси)
	local wide = math.min(orbit.radius, free - math.abs(centre.X))
	local deep = if dir.Z > 0 then math.min(orbit.radius, V.Near) else orbit.radius
	local at = centre + Vector3.new(dir.X * wide, high * w, dir.Z * deep)
	return CFrame.new(from.Position:Lerp(at, w)) * from.Rotation * turned(orbit.spin * run * w)
end

-- ── кубики ─────────────────────────────────────────────────────────────────────────────────────────────────────────
type Flight = { at: number, from: Vector3, v: Vector3, spin: Vector3, half: number, warp: any }

-- Где кубик через s секунд после вылета: дуга, один отскок, лежит.
local function flying(f: Flight, s: number): CFrame
	local C = Fx.Cubes
	local g = C.Gravity
	local h0 = f.from.Y - f.half
	local land = (f.v.Y + math.sqrt(f.v.Y * f.v.Y + 2 * g * h0)) / g
	local flat = Vector3.new(f.v.X, 0, f.v.Z)
	if s < land then
		local at = f.from + f.v * s - Vector3.new(0, g * s * s / 2, 0)
		return CFrame.new(at) * turned(f.spin * s)
	end
	local rest = f.from + flat * land
	rest = Vector3.new(rest.X, f.half, rest.Z)
	local up = (g * land - f.v.Y) * C.Bounce
	local hop = 2 * up / g
	local u = math.min(s - land, hop)
	local at = rest + flat * C.Bounce * u + Vector3.new(0, up * u - g * u * u / 2, 0)
	-- к концу подскока ложится на грань
	local spin = turned(f.spin * (land + u * 0.6))
	local yaw = CFrame.Angles(0, math.rad(f.spin.Y), 0)
	return CFrame.new(at) * spin:Lerp(yaw, smooth(u / math.max(hop, 1e-3)))
end

-- Кубик не летит мимо игрока ближе Clear и не залетает в кусты: такому вылету убавляется ход вбок.
local function tame(f: Flight, size: number, k: number): Flight
	local C = Fx.Cubes
	for _ = 1, 10 do
		local ok = true
		for i = 0, 15 do
			local p = flying(f, i * 0.1).Position
			if
				Vector3.new(p.X, 0, p.Z).Magnitude < C.Clear + size / 2
				or (math.abs(p.X) + size) * k > Config.Room.Free
			then
				ok = false
				break
			end
		end
		if ok then
			break
		end
		f.v = Vector3.new(f.v.X * 0.75, f.v.Y, f.v.Z * 0.75)
	end
	return f
end

local function makeCubes(set: Setup, rng: Random, ground: Color3): { Cube }
	local C, V = Fx.Cubes, Fx.Storm
	local count = pick(C.Count, set.low)
	local folder = Instance.new("Folder")
	folder.Name = "BossCubes"
	local hit = Motion.Spot(Fx.Hits[1].Where, Fx.Hits[1].At)
	local dark = Color3.fromHex(Fx.Cube)
	local out: { Cube } = {}
	for i = 1, count do
		local part = Instance.new("Part")
		part.Name = "BossCube"
		ghost(part)
		part.Material = Enum.Material.Plastic
		part.Color = ground:Lerp(dark, Fx.CubeMix * rng:NextNumber(0.7, 1.6))
		-- мелких больше, чем крупных
		local size = C.Size[1] + (C.Size[2] - C.Size[1]) * rng:NextNumber() ^ 1.8
		part.Size = Vector3.new(size, size * rng:NextNumber(0.75, 1), size * rng:NextNumber(0.8, 1.1)) * set.k
		part.CFrame = HIDDEN
		part.Parent = folder
		local half = size * 0.42
		local ring = (i - 1) % C.Rings
		local angle = (i / count) * math.pi * 2 * C.Rings + rng:NextNumber(-0.3, 0.3)
		local dir = Vector3.new(math.cos(angle), 0, math.sin(angle))
		local heavy = 1 - 0.35 * (size - C.Size[1]) / (C.Size[2] - C.Size[1])
		local v = dir * rng:NextNumber(C.Out[1], C.Out[2]) * heavy
			+ Vector3.new(0, rng:NextNumber(C.Up[1], C.Up[2]) * heavy, 0)
		local start = hit + dir * rng:NextNumber(C.From[1], C.From[2]) + Vector3.new(0, half, 0)
		local spin = Vector3.new(rng:NextNumber(-500, 500), rng:NextNumber(-180, 180), rng:NextNumber(-500, 500))
		local first: Flight =
			{ at = Fx.Hits[1].At + ring * C.Shift, from = start, v = v, spin = spin, half = half, warp = nil }
		local flights = { tame(first, size, set.k) }
		-- часть кубиков срывает с земли прыжок 7.2: летят за псом к игроку
		local L = Fx.Leap
		if i % 5 < C.Air * 5 then
			local way = point(L.Way).Unit
			local jump: Flight = {
				at = L.At,
				from = Motion.Spot(L.Where, L.At) + Vector3.new(rng:NextNumber(-6, 6), half, rng:NextNumber(-3, 5)),
				v = way * -rng:NextNumber(L.Out[1], L.Out[2])
					+ Vector3.new(rng:NextNumber(-L.Wide, L.Wide), rng:NextNumber(L.Up[1], L.Up[2]), 0),
				spin = spin * 0.7,
				half = half,
				warp = L,
			}
			table.insert(flights, tame(jump, size, set.k))
		end
		table.insert(out, {
			part = part,
			flights = flights,
			orbit = {
				angle = angle * 1.7,
				radius = rng:NextNumber(V.Radius[1] - 1, V.Radius[2]),
				high = rng:NextNumber(V.High[1], V.High[2] + 3),
				delay = rng:NextNumber(0, 0.35),
				spin = spin * 0.5,
			},
		})
	end
	folder.Parent = set.folder
	return out
end

-- Сколько «прожил» вылет к мигу t: у прыжка 7.2 время почти стоит, пока пёс висит в луче.
local function lived(f: Flight, t: number): number
	local s = t - f.at
	local W = f.warp
	if not W then
		return s
	end
	local slow = math.clamp(t - W.From, 0, W.To - W.From)
	return s - slow * (1 - W.Slow)
end

local function cubeGround(cube: Cube, t: number): CFrame?
	for i = #cube.flights, 1, -1 do
		local f: Flight = cube.flights[i]
		-- до своего прыжка кубик спрятан со склейки: переносится, пока его не видно
		if i > 1 and t >= Config.Cuts[3] and t < f.at then
			return nil
		end
		if t >= f.at then
			return flying(f, lived(f, t))
		end
	end
	return nil
end

-- ── молния ─────────────────────────────────────────────────────────────────────────────────────────────────────────
type Segment = { white: Beam, blue: Beam, a: Attachment, b: Attachment, k: number }
type Bolt = { segments: { Segment } }

local function makeBolt(folder: Instance, carrier: BasePart, low: boolean): Bolt
	local L = Fx.Lightning
	local edge = Color3.fromHex(L.Edge)
	local list: { Segment } = {}
	local function strand(color: Color3, a: Attachment, b: Attachment, alpha: number, lift: number): Beam
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = a, b
		beam.Color = ColorSequence.new(color)
		beam.LightEmission = 1
		beam.LightInfluence = 0
		beam.FaceCamera = true
		beam.Segments = 1
		beam.Transparency = NumberSequence.new(alpha)
		beam.ZOffset = lift
		beam.Enabled = false
		beam.Parent = folder
		return beam
	end
	local branches = pick(L.Branches, low)
	for i = 1, L.Trunk + branches * 4 do
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = carrier, carrier
		table.insert(list, {
			white = strand(WHITE, a, b, 0, 0.6), -- белая — поверх голубого края
			blue = strand(edge, a, b, 0.45, 0),
			a = a,
			b = b,
			k = if i <= L.Trunk then 1 else 0.5,
		})
	end
	return { segments = list }
end

-- Излом ствола и веток: seed — номер перестройки.
local function drawBolt(set: Setup, bolt: Bolt, from: Vector3, to: Vector3, width: number, seed: number, alpha: number)
	local L = Fx.Lightning
	local rng = Random.new(seed)
	local dir = to - from
	local side = Vector3.new(1, 0, 0)
	local points = { from }
	local bend = L.Bend * dir.Magnitude / 60
	for i = 1, L.Trunk do
		local u = i / L.Trunk
		local off = if i == L.Trunk then 0 else rng:NextNumber(-bend, bend)
		table.insert(points, from + dir * u + side * off + Vector3.new(0, 0, rng:NextNumber(-bend, bend) * 0.4))
	end
	local function put(segment: Segment, a: Vector3, b: Vector3, w0: number, w1: number)
		segment.a.WorldPosition = set.feet + a * set.k
		segment.b.WorldPosition = set.feet + b * set.k
		local k = set.k
		segment.white.Width0, segment.white.Width1 = w0 * k, w1 * k
		segment.blue.Width0, segment.blue.Width1 = w0 * k * 3, w1 * k * 3
		segment.white.Transparency = NumberSequence.new(1 - alpha)
		segment.blue.Transparency = NumberSequence.new(1 - alpha * 0.5)
		segment.white.Enabled, segment.blue.Enabled = true, true
	end
	for i = 1, L.Trunk do
		local w0, w1 = width * (1 - 0.5 * (i - 1) / L.Trunk), width * (1 - 0.5 * i / L.Trunk)
		put(bolt.segments[i], points[i], points[i + 1], w0, w1)
	end
	local index = L.Trunk
	local n = math.floor((#bolt.segments - L.Trunk) / 4)
	for b = 1, n do
		local at = points[1 + math.floor(L.Trunk * (0.2 + 0.6 * b / n))]
		local way = Vector3.new((if b % 2 == 0 then 1 else -1) * rng:NextNumber(0.6, 1.1), -0.9, 0).Unit
		local len = dir.Magnitude * rng:NextNumber(0.05, 0.08)
		for s = 1, 4 do
			index += 1
			local nxt = at + way * len + side * rng:NextNumber(-bend, bend) * 0.4
			put(bolt.segments[index], at, nxt, width * 0.45 * (1 - s / 6), width * 0.45 * (1 - (s + 1) / 6))
			at = nxt
		end
	end
end

local function hideBolt(bolt: Bolt)
	for _, s in bolt.segments do
		if s.white.Enabled then
			s.white.Enabled, s.blue.Enabled = false, false
		end
	end
end

-- ── рисованный удар ────────────────────────────────────────────────────────────────────────────────────────────────
local function makeDrawn(set: Setup): any
	local D = Fx.Drawn
	local folder = Instance.new("Folder")
	folder.Name = "BossDrawn"
	local function board(name: string): BasePart
		local part = Instance.new("Part")
		part.Name = name
		part.Material = Enum.Material.Neon -- чёрный неон не ловит ни света, ни тумана грозы
		part.Color = BLACK
		ghost(part)
		part.CFrame = HIDDEN
		part.Parent = folder
		return part
	end
	local boards = { back = board("Back"), left = board("Left"), right = board("Right"), floor = board("Floor") }
	boards.back.Size = Vector3.new(160, 260, 0.4)
	boards.left.Size = Vector3.new(0.4, 260, 200)
	boards.right.Size = boards.left.Size
	boards.floor.Size = Vector3.new(D.Side * 2, 0.2, 200)
	local carrier = board("Rays")
	carrier.Transparency = 1
	carrier.Size = Vector3.new(0.2, 0.2, 0.2)
	local rays = {}
	local rng = Random.new(11)
	local count = pick(D.Rays, set.low)
	for i = 1, count do
		-- луч — до трёх отрезков: задний щит, боковой, пол
		local beams, ends = {}, {}
		for n = 1, 4 do
			local a = Instance.new("Attachment")
			a.Parent = carrier
			table.insert(ends, a)
			if n > 1 then
				local beam = Instance.new("Beam")
				beam.Attachment0, beam.Attachment1 = ends[n - 1], a
				beam.Color = ColorSequence.new(WHITE)
				beam.Transparency = NumberSequence.new(0)
				beam.LightEmission = 1
				beam.LightInfluence = 0
				beam.FaceCamera = true
				beam.Segments = 1
				beam.Enabled = false
				beam.Parent = folder
				table.insert(beams, beam)
			end
		end
		table.insert(rays, {
			beams = beams,
			ends = ends,
			angle = (i + rng:NextNumber(-0.35, 0.35)) / count * math.pi * 2,
			width = D.Width * rng:NextNumber(0.45, 1.35) * 32 / count,
			gap = rng:NextNumber(0.05, 0.14), -- начинается не у самого центра
		})
	end
	-- звезда и голубые ветки у Ловибума
	-- (поверх всего: Ловибум в руках, иначе их закрыли бы ладони)
	local function flare(key: string, size: number, color: Color3): (BasePart, BillboardGui?, ImageLabel?)
		local part = board("Flare" .. key)
		part.Transparency = 1
		part.Size = Vector3.new(0.2, 0.2, 0.2)
		if not CaptureVfx.Has(key) then
			return part, nil, nil
		end
		local gui = Instance.new("BillboardGui")
		gui.LightInfluence = 0
		gui.AlwaysOnTop = true
		gui.ClipsDescendants = true
		gui.Size = UDim2.fromScale(size * set.k, size * set.k)
		gui.Enabled = false
		gui.Parent = part
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.Size = UDim2.fromScale(1, 1)
		image.Image = CaptureVfx.Texture(key) :: string
		image.ImageColor3 = color
		image.Parent = gui
		return part, gui, image
	end
	local star, starGui = flare("Spark", D.Star, WHITE)
	local branch, branchGui, branchImage = flare("Cracks", D.Branch, Color3.fromHex(D.Blue))
	-- картинки выключенного билборда Roblox не грузит, а показ длится 0.3 с: просим заранее, за 10 с до удара
	local early = {}
	for _, gui in { starGui, branchGui } do
		table.insert(early, (gui :: BillboardGui):FindFirstChildOfClass("ImageLabel"))
	end
	task.spawn(function()
		pcall(ContentProvider.PreloadAsync, ContentProvider, early)
	end)
	if branchGui and branchImage then
		-- третья стадия из трёх в ряд — самая ветвистая; долями, а не ImageRect: Roblox ужимает картинку до 1024
		branchImage.Size = UDim2.fromScale(3, 1)
		branchImage.Position = UDim2.fromScale(-2, 0)
		-- ветки растут из точки (0.22, 0.72) картинки: она — на Ловибуме, ветки уходят вправо и вверх, к псу
		branchGui.SizeOffset = Vector2.new(0.5 - 0.22, 0.72 - 0.5)
	end
	-- игрок — такая же чёрная фигура со светлым контуром
	local figure: Highlight? = nil
	if set.character then
		local h = Instance.new("Highlight")
		h.Name = "BossDrawnPlayer"
		h.FillColor = BLACK
		h.FillTransparency = 0
		h.OutlineColor = Color3.fromHex(D.Line)
		h.DepthMode = Enum.HighlightDepthMode.Occluded
		h.Enabled = false
		h.Adornee = set.character
		h.Parent = folder
		figure = h
	end
	folder.Parent = set.folder
	return {
		boards = boards,
		carrier = carrier,
		rays = rays,
		star = star,
		starGui = starGui,
		branch = branch,
		branchGui = branchGui,
		figure = figure,
		on = false,
	}
end

-- Куда из eye приходит взгляд way (вперёд — на 1): ближайший щит — сколько вперёд и какой. planes — {нормаль, место}.
local function cast(eye: Vector3, way: Vector3, planes: { { any } }): (number, number)
	local best, which = 400, 0
	for i, plane in planes do
		local toward = way:Dot(plane[1])
		if toward > 1e-4 then
			local far = (plane[2] - eye):Dot(plane[1]) / toward
			if far > 0 and far < best then
				best, which = far, i
			end
		end
	end
	return best * 0.985, which -- чуть перед щитом
end

local function stepDrawn(set: Setup, drawn: any, n: number, core: Vector3, camera: CFrame)
	local D = Fx.Drawn
	local on = n > 0
	if drawn.on ~= on then
		drawn.on = on
		for _, gui in { drawn.starGui, drawn.branchGui } do
			gui.Enabled = on
		end
		if drawn.figure then
			drawn.figure.Enabled = on
		end
		set.outline.OutlineColor = if on then Color3.fromHex(D.Line) else BLACK
		if not on then
			for _, part in drawn.boards do
				part.CFrame = HIDDEN
			end
			for _, ray in drawn.rays do
				for _, beam in ray.beams do
					beam.Enabled = false
				end
			end
		end
	end
	if not on then
		return
	end
	local k = set.k
	local eye, look = camera.Position, camera.LookVector
	local flat = Vector3.new(look.X, 0, look.Z).Unit
	local ground = set.feet.Y + 0.25
	local back = Vector3.new(eye.X, ground, eye.Z) + flat * D.Back * k
	local boards = drawn.boards
	boards.back.CFrame = CFrame.lookAt(back, back - flat)
	boards.left.CFrame = CFrame.new(-D.Side - 0.2, ground, eye.Z)
	boards.right.CFrame = CFrame.new(D.Side + 0.2, ground, eye.Z)
	boards.floor.CFrame = CFrame.new(0, ground - 0.1, eye.Z)
	local planes = {
		{ flat, back },
		{ -Vector3.xAxis, Vector3.new(-D.Side, 0, 0) },
		{ Vector3.xAxis, Vector3.new(D.Side, 0, 0) },
		{ -Vector3.yAxis, Vector3.new(0, ground, 0) },
	}
	-- лучи расходятся на экране от Ловибума и лежат на щитах: и пёс, и игрок — поверх них
	drawn.carrier.CFrame = CFrame.new(eye)
	local toCore = core - eye
	local hub = toCore / math.max(0.1, toCore:Dot(look))
	local right, up = camera.RightVector, camera.UpVector
	local grow = D.Grow[n]
	for _, ray in drawn.rays do
		local dir = right * math.cos(ray.angle) + up * math.sin(ray.angle)
		local index = 0
		local function node(s: number, far: number)
			index += 1
			ray.ends[index].WorldPosition = eye + (hub + dir * s) * far
			local width = ray.width * grow * s * far
			if index > 1 then
				ray.beams[index - 1].Width1 = width
				ray.beams[index - 1].Enabled = true
			end
			if index <= #ray.beams then
				ray.beams[index].Width0 = width
			end
		end
		local s = ray.gap
		local far, which = cast(eye, hub + dir * s, planes)
		node(s, far)
		local step = (D.Far - s) / 24
		for i = 1, 24 do
			local nxt = s + step
			local _, there = cast(eye, hub + dir * nxt, planes)
			if there ~= which and index < #ray.ends - 1 then
				-- ребро между щитами — делением пополам
				local a, b = s, nxt
				for _ = 1, 8 do
					local m = (a + b) / 2
					local _, at = cast(eye, hub + dir * m, planes)
					if at == which then
						a = m
					else
						b = m
					end
				end
				node(a, (cast(eye, hub + dir * a, planes)))
			end
			which = there
			s = nxt
			if i == 24 then
				node(s, (cast(eye, hub + dir * s, planes)))
			end
		end
		for i = index, #ray.beams do
			ray.beams[i].Enabled = false
		end
	end
	drawn.star.CFrame = CFrame.new(core - look * 1.2 * k)
	drawn.branch.CFrame = CFrame.new(core - look * 1.1 * k)
end

-- Дождь: капли — мягкое свечение, вытянутое вдоль падения; живут в пространстве детали, а она ездит за камерой.
local function makeRain(set: Setup): BasePart?
	local R = Fx.Rain
	if set.low or not CaptureVfx.Has("Glow") then
		return nil
	end
	local part = Instance.new("Part")
	part.Name = "BossRain"
	part.Transparency = 1
	part.Size = R.Wide
	ghost(part)
	part.CFrame = HIDDEN
	for _, layer in R.Layers do
		local count = CaptureVfx.Reserve(layer[4], R.To)
		if count > 0 then
			local e = Instance.new("ParticleEmitter")
			e.Texture = CaptureVfx.Texture("Glow") :: string
			e.Color = ColorSequence.new(Color3.fromHex(R.Color))
			e.LightEmission = 0.4
			e.LightInfluence = 0
			e.Transparency = NumberSequence.new(1 - layer[3])
			e.Size = NumberSequence.new(layer[1])
			e.Squash = NumberSequence.new(-layer[2]) -- минус — вытянуть вдоль полёта, плюс — поперёк
			e.Orientation = Enum.ParticleOrientation.VelocityParallel
			e.EmissionDirection = Enum.NormalId.Bottom
			e.SpreadAngle = Vector2.zero
			e.Speed = NumberRange.new(R.Speed)
			e.Lifetime = NumberRange.new(R.Life)
			e.Rate = count / R.Life
			e.LockedToPart = true
			e.Enabled = false
			e.Parent = part
		end
	end
	part.Parent = set.folder
	return part
end

-- ── сборка ─────────────────────────────────────────────────────────────────────────────────────────────────────────
function BossSceneFx.New(setup: Setup): Handle
	local rng = Random.new(20)
	local set = table.clone(setup)
	set.folder = Instance.new("Folder")
	set.folder.Name = "BossFx"
	local slabs, ground = makeSlabs(set, rng)
	local cubes = makeCubes(set, rng, ground)
	local hit = set.feet + Motion.Spot(Fx.Hits[1].Where, Fx.Hits[1].At) * set.k
	local cracks =
		CaptureEpic.FloorCracks(set.folder, hit, set.color, Fx.Cracks.Radius * set.k, pick(Fx.Cracks.Branches, set.low))
	local bolts: { Bolt } = {}
	local boltFolder = Instance.new("Folder")
	boltFolder.Name = "BossLightning"
	local carrier = Instance.new("Part")
	carrier.Name = "Bolts"
	carrier.Transparency = 1
	carrier.Size = Vector3.new(0.2, 0.2, 0.2)
	ghost(carrier)
	carrier.CFrame = CFrame.new(set.feet)
	carrier.Parent = boltFolder
	local most = 0
	for _, strike in Fx.Lightning.Strikes do
		most = math.max(most, #strike.Bolts)
	end
	for _ = 1, most do
		table.insert(bolts, makeBolt(boltFolder, carrier, set.low))
	end
	boltFolder.Parent = set.folder
	local drawn = makeDrawn(set)
	local rain, raining = makeRain(set), false
	local furrows, furrowed = makeFurrows(set, set.folder), false
	-- звук новых событий: заранее, отдельными Sound в группе «Показ»
	local sounds = {}
	for _, s in Fx.Sounds do
		local id = (GameConfig.Sounds.Capture :: any)[s[2]]
		if type(id) == "string" and id ~= "" then
			local sound = Instance.new("Sound")
			sound.Name = "BossScene" .. s[2]
			sound.SoundId = id
			sound.Volume = s[3]
			sound.SoundGroup = set.group
			sound.Parent = set.folder
			table.insert(sounds, { at = s[1], sound = sound, played = false })
		end
	end

	local lights: { [number]: number } = {} -- удар молнии → сила света (0 — вспышка запрещена)
	local rebuilt: { [number]: number } = {}
	local drawnOk: boolean? = nil
	local dustAt, ringed = 1, false
	local scale, grown = 1, -1
	local centre = Motion.Spot(Fx.Hits[1].Where, Fx.Storm.From)
	local V = Fx.Storm
	local free = Config.Room.Free / set.k - 2.5 -- 2.5 — половина плиты с запасом
	set.folder.Parent = setup.folder

	local handle = {} :: any

	-- Разрешён ли рисованный удар (решается один раз, когда до него дошло).
	function handle:Drawn(): boolean
		return drawnOk == true
	end

	-- Шаг: t — время сцены, core — Ловибум, camera — камера этого кадра. Возвращает скачок яркости мира и долю дымки
	-- (0 — без дымки: рисованный удар).
	function handle:Step(t: number, core: Vector3, camera: CFrame): (number, number)
		local parts: { BasePart }, cfs: { CFrame } = {}, {}
		local function put(part: BasePart, cf: CFrame?)
			table.insert(parts, part)
			table.insert(cfs, if cf then cf.Rotation + set.feet + cf.Position * set.k else HIDDEN)
		end
		local P = Config.Dog.Drawn
		-- рисованный удар: весь мир спрятан за чёрным
		if t >= P.At and drawnOk == nil then
			drawnOk = set.grade.Allow(true)
		end
		local n = 0
		if t >= P.At and t < P.Fly.From and drawnOk then
			n = math.clamp(math.floor((t - P.At) / P.Step + 1e-6) + 1, 1, #P.Frames)
		end
		stepDrawn(set, drawn, n, core, camera)
		-- морда крупно: камера внутри круга вихря — видны только те, что за псом
		local face = Config.Camera.Face
		local close = t >= face.From and t < face.To
		local flat = t >= P.At and t < P.Fly.From -- рисованный удар: на картинках только пёс и игрок
		-- Кусок в вихре: from — место на земле, seen — видно ли его там, stays — остаётся лежать, когда упал.
		local function storm(orbit: any, from: CFrame, seen: boolean, stays: boolean): CFrame?
			if flat then
				return nil
			elseif t < V.From + orbit.delay then
				return if seen then from else nil
			elseif t >= V.To then
				-- «CAUGHT!»: всё, что кружило, падает
				local u = math.min(1, (t - V.To) / V.Fall)
				local sink = if stays then 0 else (t - V.To - V.Fall) / V.Sink
				if sink >= 1 then
					return nil
				end
				local high = whirl(orbit, from, V.To, centre, free)
				local p = high.Position
				-- в стороны и вглубь, к игроку — нет; в кусты не залетают
				local away = Vector3.new(p.X - centre.X, 0, math.min(0, p.Z - centre.Z))
				away = if away.Magnitude > 0.1 then away.Unit * V.Burst * u else Vector3.zero
				local low = from.Position.Y - 1.2 * smooth(sink)
				local x = math.clamp(p.X + away.X, -free, free)
				return CFrame.new(x, low + (p.Y - low) * (1 - u * u), p.Z + away.Z)
					* high.Rotation:Lerp(from.Rotation, u)
			end
			local cf = whirl(orbit, from, t, centre, free)
			if close and cf.Position.Z > centre.Z - 4 then
				return nil
			end
			return cf
		end
		if t >= Fx.Hits[1].At - 0.02 then
			local settled = math.min(t, V.From)
			for _, slab in slabs do
				local from, seen = slabPose(slab, settled, set.k)
				if slab.orbit then
					put(slab.part, storm(slab.orbit, from, seen, false))
				else
					put(slab.part, if seen and t < P.At then from else nil)
				end
			end
			for _, cube in cubes do
				local from = cubeGround(cube, settled)
				put(cube.part, if from then storm(cube.orbit, from, true, true) else nil)
			end
			workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
		end
		-- борозды тянутся за упёршимися лапами
		local G = Fx.Furrows
		if t >= G.At and t < G.End then
			furrows:Grow(math.min(t, G.To))
		elseif furrowed then
			furrows:Grow(nil)
		end
		furrowed = t >= G.At and t < G.End
		local grow = if t < P.At then smooth((t - Fx.Hits[1].At) / 0.18) else 0
		if grow ~= grown then
			grown = grow
			cracks:Grow(grow)
		end

		-- молния
		local L = Fx.Lightning
		local light = 0
		local shown = 0
		for i, strike in L.Strikes do
			local u = t - strike.At
			if u >= 0 then
				if not lights[i] then
					lights[i] = if set.grade.Allow(true) then L.Light else 0
				end
				if u < L.Fade then
					light = math.max(light, lights[i] * (1 - u / L.Fade) ^ 2)
				end
				if u < L.Life and n == 0 then
					local seed = i * 100 + math.floor(u / L.Rebuild)
					shown = #strike.Bolts
					for b, ends in strike.Bolts do
						if rebuilt[b] ~= seed then
							rebuilt[b] = seed
							local alpha = 1 - smooth((u - L.Life * 0.5) / (L.Life * 0.5))
							drawBolt(set, bolts[b], point(ends[1]), point(ends[2]), strike.Width, seed + b * 7, alpha)
						end
					end
				end
			end
		end
		for b = shown + 1, #bolts do
			hideBolt(bolts[b])
			rebuilt[b] = nil :: any
		end

		-- пыль, звук, кольцо, линии скорости
		while Fx.Dust[dustAt] and t >= Fx.Dust[dustAt][2] do
			local d = Fx.Dust[dustAt] :: any
			dustAt += 1
			local spot = set.feet + Motion.Spot(d[3], d[2]) * set.k + Vector3.new(0, d[7] or 0.5, 0)
			-- пыль, что повиснет вместе с псом, живёт дольше на то, сколько время стояло
			local W = Fx.Leap
			local hold = if d[2] < W.To and d[2] + 1.5 > W.From then (W.To - W.From) * (1 - W.Slow) else 0
			-- кругом: под самим псом пыли не видно
			for i = 1, d[5] or 1 do
				local a = (i - 0.5) / (d[5] or 1) * math.pi * 2
				local at = spot + Vector3.new(math.cos(a), 0, math.sin(a)) * (d[6] or 0) * set.k
				local step = CaptureVfx.Event(set.folder, d[1], at, set.color, d[4] * set.k, hold)
				if step then
					set.later(step)
				end
			end
		end
		for _, s in sounds do
			if not s.played and t >= s.at then
				s.played = true
				s.sound:Play()
			end
		end
		if not ringed and t >= Fx.Ring[1] then
			ringed = true
			local at = Vector3.new(core.X, set.feet.Y + 0.1, core.Z)
			set.later(CaptureVfx.Ring(set.folder, at, WHITE, Fx.Ring[2], Fx.Ring[3] * set.k, Fx.Ring[4]))
		end
		local speed = 0
		for _, s in Fx.Speed do
			if t >= s[1] and t < s[2] then
				speed = s[3] * (1 - smooth((t - s[1]) / (s[2] - s[1])))
			end
		end
		set.hud.Speed(if n > 0 then 0 else speed)

		-- дождь
		if rain then
			local R = Fx.Rain
			local on = t >= R.From and t < R.To
			if on ~= raining then
				raining = on
				for _, e in rain:GetChildren() do
					(e :: ParticleEmitter).Enabled = on
				end
			end
			if n > 0 or t < R.From then
				rain.CFrame = HIDDEN -- на рисованном ударе — только пёс и игрок
			else
				local look = camera.LookVector
				local ahead = Vector3.new(look.X, 0, look.Z)
				ahead = if ahead.Magnitude > 0.01 then ahead.Unit else Vector3.zAxis
				local above = camera.Position + ahead * R.Ahead + Vector3.new(0, R.High, 0)
				rain.CFrame = CFrame.lookAlong(above, ahead) * CFrame.Angles(0, 0, math.rad(R.Tilt))
			end
		end

		-- время замирает — частицы тоже
		local W = Fx.Leap
		local want = if t >= W.From and t < W.To then W.Slow else 1
		if want ~= scale then
			scale = want
			for _, d in set.folder:GetDescendants() do
				if d:IsA("ParticleEmitter") then
					d.TimeScale = scale
				end
			end
		end
		return light, if n > 0 then 0 else 1
	end

	-- Конец сцены или ошибка посреди неё: всё своё убрано сразу.
	function handle:Destroy()
		set.hud.Speed(0)
		set.outline.OutlineColor = BLACK
		set.folder:Destroy()
	end
	return handle :: Handle
end

return BossSceneFx
