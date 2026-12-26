--!strict
-- Эпичные эффекты показа (владелец 2026-11-29: «не эпично, не качественно»): объёмные лучи-прожекторы за существом,
-- кадр-удар (один кадр контрастного силуэта), конфетти цвета редкости, молнии цвета босса, трещины, расползающиеся по
-- полу на прибытии босса, камешки при ударе. Эффект — шаг fx(dt) → false, когда кончился (ведёт ThrowController в
-- своём списке fx), трещины — объект с Grow / Destroy. На низкой графике деталей меньше. Только у бросающего.
-- Зависит от World/CaptureVfx (текстуры, низкая графика).

local Lighting = game:GetService("Lighting")

local CaptureVfx = require(script.Parent:WaitForChild("CaptureVfx"))

local CaptureEpic = {}

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

local function anchorAt(parent: Instance, at: Vector3, name: string): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Transparency = 1
	p.Size = Vector3.new(0.2, 0.2, 0.2)
	p.CFrame = CFrame.new(at)
	ghost(p)
	p.Parent = parent
	return p
end

local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end

-- ── лучи-прожекторы ─────────────────────────────────────────────────────────────────────────────────────────────────
-- Веер из count лучей из-под существа вверх и назад (away — от камеры): каждый луч — два перекрещенных Beam (объём с
-- любого угла), раскрывается конусом и тает к концу, медленно качается; появляется за 0.15 с, гаснет за
-- последние 0.4 с. Цвет — редкости. spin — медленное вращение веера вокруг вертикали, °/с (D79: у эпичной ступени;
-- nil или 0 — без вращения).
function CaptureEpic.Spotlights(
	parent: Instance,
	base: Vector3,
	away: Vector3,
	color: Color3,
	count: number,
	height: number,
	seconds: number,
	spin: number?
): (number) -> boolean
	if CaptureVfx.Low() then
		count = math.max(2, math.floor(count / 2))
	end
	local anchor = anchorAt(parent, base, "Spotlights")
	local back = Vector3.new(away.X, 0, away.Z)
	back = if back.Magnitude > 1e-3 then back.Unit else Vector3.new(0, 0, -1)
	local side = back:Cross(Vector3.yAxis).Unit
	local lights = {}
	for i = 1, count do
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		local b0, b1 = Instance.new("Attachment"), Instance.new("Attachment")
		for _, a in { a0, a1, b0, b1 } do
			a.Parent = anchor
		end
		local beams = {}
		for k, pair in { { a0, a1 }, { b0, b1 } } do
			local beam = Instance.new("Beam")
			beam.Attachment0, beam.Attachment1 = pair[1], pair[2]
			beam.Width0, beam.Width1 = 0.9, height * 0.38
			beam.FaceCamera = false
			beam.Segments = 6
			beam.LightEmission = 1
			beam.LightInfluence = 0
			beam.Color = ColorSequence.new(Color3.new(1, 1, 1):Lerp(color, 0.55), color)
			beam.Name = "Spot" .. i .. "_" .. k
			beam.Parent = anchor
			table.insert(beams, beam)
		end
		-- угол веера: от −50° до +50° вбок, наклон назад 15–35°
		local u = if count == 1 then 0 else (i - 1) / (count - 1) * 2 - 1
		table.insert(lights, { a0 = a0, a1 = a1, b0 = b0, b1 = b1, beams = beams, fan = u * 50, phase = i * 1.7 })
	end
	local t = 0
	return function(dt: number): boolean
		t += dt
		if not anchor.Parent then
			return false
		end
		local appear = smooth(t / 0.15)
		local fade = 1 - smooth((t - (seconds - 0.4)) / 0.4)
		local alpha = appear * fade
		-- вращение веера вокруг вертикали (spin °/с)
		local turn = CFrame.Angles(0, math.rad((spin or 0) * t), 0)
		local backNow, sideNow = turn:VectorToWorldSpace(back), turn:VectorToWorldSpace(side)
		for _, L in lights do
			local swing = math.sin(t * 0.9 + L.phase) * 8
			local fan = math.rad(L.fan + swing)
			local tiltBack = math.rad(25 + 10 * math.sin(t * 0.6 + L.phase))
			local dir = (Vector3.yAxis * math.cos(tiltBack) + backNow * math.sin(tiltBack))
			dir = (dir * math.cos(fan) + sideNow * math.sin(fan)).Unit
			local top = base + dir * height
			local look = CFrame.lookAt(base, top)
			-- ширина ленты лежит вдоль оси X вложения: вторая пара повёрнута на 90° вокруг луча
			L.a0.WorldCFrame = look * CFrame.Angles(0, math.rad(90), 0)
			L.a1.WorldCFrame = (look + (top - base)) * CFrame.Angles(0, math.rad(90), 0)
			L.b0.WorldCFrame = L.a0.WorldCFrame * CFrame.Angles(math.rad(90), 0, 0)
			L.b1.WorldCFrame = L.a1.WorldCFrame * CFrame.Angles(math.rad(90), 0, 0)
			local tr = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1 - 0.8 * alpha),
				NumberSequenceKeypoint.new(0.5, 1 - 0.55 * alpha),
				NumberSequenceKeypoint.new(1, 1),
			})
			for _, beam in L.beams do
				beam.Transparency = tr
			end
		end
		if t >= seconds then
			anchor:Destroy()
			return false
		end
		return true
	end
end

-- ── кадр-удар ──────────────────────────────────────────────────────────────────────────────────────────────────────
-- Один-два кадра контрастного силуэта (захлоп Ловибума): сцена — тёмная, без цвета, с тоном color; дальше как было.
function CaptureEpic.ImpactFrame(color: Color3): (number) -> boolean
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Name = "ImpactFrame"
	cc.Brightness = -0.35
	cc.Contrast = 2.2
	cc.Saturation = -1
	cc.TintColor = Color3.new(1, 1, 1):Lerp(color, 0.5)
	cc.Parent = Lighting
	local frames = 0
	return function(_dt: number): boolean
		frames += 1
		if frames >= 2 then
			cc:Destroy()
			return false
		end
		return true
	end
end

-- ── конфетти ───────────────────────────────────────────────────────────────────────────────────────────────────────
-- Пластинки цветов colors вылетают вверх-в стороны, крутятся, падают и тают; на пол не проваливаются (floorY).
function CaptureEpic.Confetti(
	parent: Instance,
	at: Vector3,
	colors: { Color3 },
	n: number,
	floorY: number
): (number) -> boolean
	if CaptureVfx.Low() then
		n = math.floor(n / 2)
	end
	local rng = Random.new()
	local bits = {}
	for i = 1, n do
		local p = Instance.new("Part")
		p.Name = "Confetti"
		p.Size = Vector3.new(0.22, 0.04, 0.14)
		p.Color = colors[(i - 1) % #colors + 1]
		p.Material = Enum.Material.Plastic
		ghost(p)
		p.CFrame = CFrame.new(at)
		p.Parent = parent
		local yaw = rng:NextNumber(0, math.pi * 2)
		table.insert(bits, {
			part = p,
			pos = at,
			vel = Vector3.new(
				math.cos(yaw) * rng:NextNumber(2, 6),
				rng:NextNumber(7, 12),
				math.sin(yaw) * rng:NextNumber(2, 6)
			),
			spin = Vector3.new(rng:NextNumber(-12, 12), rng:NextNumber(-12, 12), rng:NextNumber(-12, 12)),
			rot = CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0),
		})
	end
	local t, life = 0, 1.8
	return function(dt: number): boolean
		t += dt
		for _, b in bits do
			b.vel = b.vel + Vector3.new(0, -22 * dt, 0)
			b.vel = Vector3.new(b.vel.X * (1 - 1.2 * dt), math.max(b.vel.Y, -4), b.vel.Z * (1 - 1.2 * dt)) -- парят
			b.pos = b.pos + b.vel * dt
			if b.pos.Y < floorY + 0.05 then
				b.pos = Vector3.new(b.pos.X, floorY + 0.05, b.pos.Z)
				b.vel = Vector3.zero
			end
			b.rot = b.rot * CFrame.Angles(b.spin.X * dt, b.spin.Y * dt, b.spin.Z * dt)
			b.part.CFrame = CFrame.new(b.pos) * b.rot
			b.part.Transparency = smooth((t - (life - 0.4)) / 0.4)
		end
		if t >= life then
			for _, b in bits do
				b.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- ── молния ─────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Ломаная из неоновых отрезков от from к to; каждые 0.06 с ломается заново (мерцает), гаснет за seconds.
function CaptureEpic.Lightning(
	parent: Instance,
	from: Vector3,
	to: Vector3,
	color: Color3,
	seconds: number
): (number) -> boolean
	local rng = Random.new()
	local n = 8
	local segs = {}
	for _ = 1, n do
		local p = Instance.new("Part")
		p.Name = "Bolt"
		p.Material = Enum.Material.Neon
		p.Color = color
		ghost(p)
		p.Parent = parent
		table.insert(segs, p)
	end
	local len = (to - from).Magnitude
	local function rebuild()
		local dir = (to - from).Unit
		local side = dir:Cross(Vector3.yAxis)
		side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
		local up = side:Cross(dir).Unit
		local prev = from
		for i = 1, n do
			local k = i / n
			local nxt = if i == n
				then to
				else from:Lerp(to, k)
					+ side * rng:NextNumber(-1, 1) * len * 0.08
					+ up * rng:NextNumber(-1, 1) * len * 0.05
			local mid = (prev + nxt) / 2
			local d = (nxt - prev).Magnitude
			segs[i].Size = Vector3.new(0.14, 0.14, d + 0.05)
			segs[i].CFrame = CFrame.lookAt(mid, nxt)
			prev = nxt
		end
	end
	rebuild()
	local t, last = 0, 0
	return function(dt: number): boolean
		t += dt
		if t - last >= 0.06 then
			last = t
			rebuild()
		end
		local a = smooth(t / seconds)
		for _, p in segs do
			p.Transparency = a
		end
		if t >= seconds then
			for _, p in segs do
				p:Destroy()
			end
			return false
		end
		return true
	end
end

-- ── трещины по полу ────────────────────────────────────────────────────────────────────────────────────────────────
export type FloorCracks = { Grow: (self: any, k: number) -> (), Destroy: (self: any) -> () }

-- Трещины расползаются от center по полу (floorY): тёмные борозды с тонкой светящейся сердцевиной цвета color.
-- Grow(k): 0…1 — длина. Поверх пола на 0.03 (не в плоскости). count — веток (по умолчанию 10, на низкой графике 6).
function CaptureEpic.FloorCracks(
	parent: Instance,
	center: Vector3,
	color: Color3,
	radius: number,
	count: number?
): FloorCracks
	local rng = Random.new(7)
	local branches = count or if CaptureVfx.Low() then 6 else 10
	local folder = Instance.new("Folder")
	folder.Name = "FloorCracks"
	folder.Parent = parent
	local segs = {}
	for b = 1, branches do
		local ang = (b / branches) * math.pi * 2 + rng:NextNumber(-0.2, 0.2)
		local pos = Vector3.new(center.X, center.Y, center.Z)
		local steps = 4
		for s = 1, steps do
			ang += rng:NextNumber(-0.45, 0.45)
			local l = radius / steps * rng:NextNumber(0.7, 1.2)
			local nxt = pos + Vector3.new(math.cos(ang), 0, math.sin(ang)) * l
			for layer = 1, 2 do
				local p = Instance.new("Part")
				p.Name = "Crack"
				p.Material = if layer == 1 then Enum.Material.Plastic else Enum.Material.Neon
				p.Color = if layer == 1 then Color3.fromRGB(28, 22, 20) else color
				ghost(p)
				p.Transparency = 1
				p.Parent = folder
				table.insert(segs, {
					part = p,
					from = pos,
					to = nxt,
					order = (s - 1) / steps,
					w = if layer == 1 then 0.26 - 0.04 * s else 0.08,
					h = if layer == 1 then 0.03 else 0.045,
				})
			end
			pos = nxt
		end
	end
	local cracks = {}
	function cracks.Grow(_: any, k: number)
		for _, s in segs do
			local local_k = math.clamp((k - s.order) * 4, 0, 1)
			if local_k <= 0 then
				s.part.Transparency = 1
			else
				local to = s.from:Lerp(s.to, local_k)
				local mid = (s.from + to) / 2 + Vector3.new(0, s.h / 2 + 0.03, 0)
				s.part.Size = Vector3.new(s.w, s.h, math.max(0.05, (to - s.from).Magnitude))
				s.part.CFrame = CFrame.lookAt(mid, Vector3.new(to.X, mid.Y, to.Z))
				s.part.Transparency = 0
			end
		end
	end
	function cracks.Destroy(_: any)
		folder:Destroy()
	end
	return cracks :: any
end

-- ── камешки ────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Мелкие камешки разлетаются от удара по дуге, подскакивают по полу (floorY) и тают.
function CaptureEpic.Pebbles(
	parent: Instance,
	at: Vector3,
	n: number,
	color: Color3,
	floorY: number
): (number) -> boolean
	if CaptureVfx.Low() then
		n = math.floor(n / 2)
	end
	local rng = Random.new()
	local rocks = {}
	for _ = 1, n do
		local p = Instance.new("Part")
		p.Name = "Pebble"
		local s = rng:NextNumber(0.15, 0.4)
		p.Size = Vector3.new(s, s * 0.8, s)
		p.Color = color:Lerp(Color3.new(0, 0, 0), rng:NextNumber(0, 0.35))
		p.Material = Enum.Material.Plastic
		ghost(p)
		p.Parent = parent
		local yaw = rng:NextNumber(0, math.pi * 2)
		local speed = rng:NextNumber(6, 14)
		table.insert(rocks, {
			part = p,
			pos = at + Vector3.new(0, 0.3, 0),
			vel = Vector3.new(math.cos(yaw) * speed, rng:NextNumber(6, 12), math.sin(yaw) * speed),
			rot = CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0),
			spin = rng:NextNumber(-10, 10),
			half = s * 0.4,
		})
	end
	local t, life = 0, 1.6
	return function(dt: number): boolean
		t += dt
		for _, r in rocks do
			r.vel = r.vel + Vector3.new(0, -40 * dt, 0)
			r.pos = r.pos + r.vel * dt
			if r.pos.Y < floorY + r.half then
				r.pos = Vector3.new(r.pos.X, floorY + r.half, r.pos.Z)
				r.vel = Vector3.new(r.vel.X * 0.5, -r.vel.Y * 0.3, r.vel.Z * 0.5)
			end
			r.rot = r.rot * CFrame.Angles(r.spin * dt, 0, r.spin * 0.6 * dt)
			r.part.CFrame = CFrame.new(r.pos) * r.rot
			r.part.Transparency = smooth((t - (life - 0.4)) / 0.4)
		end
		if t >= life then
			for _, r in rocks do
				r.part:Destroy()
			end
			return false
		end
		return true
	end
end

return CaptureEpic
