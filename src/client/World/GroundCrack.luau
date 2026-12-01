--!strict
-- Треск земли при броске (владелец 2026-12-01, D77): из-под ног расходятся трещины, плитки пола раскалываются на
-- блоки (6…12 по силе нажатия), блоки взлетают и падают обратно, по полу — кольцо клубов пыли; к Restore + Back
-- секундам блоки встают на свои места, трещины гаснут — пол цел. Всё — свои детали на клиенте поверх пола (карта не
-- меняется). Блоки в стиле D39: Plastic (квадратные пупырышки LegoSquares), цвет — той плитки, из которой вылетел;
-- под блоком — тёмная ямка. Сила k: 0 (низ шкалы) … 1 («Идеально!») → число блоков, радиус, высота взлёта и пыль.
-- Полный — у бросающего; облегчённый (Light) — у остальных игроков: Light.Blocks блоков, пыли вдвое меньше, без тряски
-- камеры (тряску ведёт ThrowController). На низкой графике блоков, трещин и пыли вдвое меньше.
-- Сильный бросок (владелец 2026-12-01): плиты полосы целиком встают углом (Slabs) над светящимися ямками, трещины шире
-- и со светящейся сердцевиной (Neon, с GlowFrom), больше пыли и камешков (CaptureEpic.Pebbles).
-- Возвращает шаг fx(dt) → false, когда кончился; nil — под ногами нет пола.
-- Звук — слои ProSoundEffects по силе (GameConfig.Sounds.GroundCrack), в тот же кадр, что и разлом (GroundCrack.Sound).
-- Зависит от World/CaptureVfx (текстура дыма, низкая графика), CaptureEpic (камешки), Config/Throw (числа Crack),
-- Config/GameConfig (звук).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local CaptureVfx = require(script.Parent:WaitForChild("CaptureVfx"))
local CaptureEpic = require(script.Parent:WaitForChild("CaptureEpic"))
local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Throw = require(Config:WaitForChild("Throw"))
local GameConfig = require(Config:WaitForChild("GameConfig"))

local GroundCrack = {}

local CELL = 2 -- плитка полосы 4 × 4 стада делится на блоки 2 × 2
local GAP = 0.08 -- зазор между блоками, стадов
local LIFT = 0.06 -- верх блока над полом в покое (не в одной плоскости с плиткой)
local GRAVITY = 60

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end

local function mix(a: number, b: number, t: number): number
	return a + (b - a) * t
end

-- Пол под точкой: верх, цвет и деталь (луч вниз мимо персонажей и эффектов).
local function floorAt(at: Vector3, ignore: { Instance }): (number?, Color3?, BasePart?)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local hit = workspace:Raycast(at + Vector3.new(0, 3, 0), Vector3.new(0, -12, 0), params)
	if not hit or not hit.Instance:IsA("BasePart") then
		return nil, nil
	end
	return hit.Position.Y, (hit.Instance :: BasePart).Color, hit.Instance :: BasePart
end

local function easeOutBack(t: number): number
	local x = math.clamp(t, 0, 1) - 1
	return 1 + x * x * (2.6 * x + 1.6)
end

-- feet — точка у ног бросающего; k — сила 0…1; light — облегчённый (чужой бросок); ignore — что не считать полом
-- (персонажи, папка эффектов); axis — ось, по которой ходит камера бросающего (вдоль полосы: спереди на приседе,
-- сзади на выпуске): блоки и плиты — только по бокам от неё, чтобы не закрывать игрока ни с одной стороны.
function GroundCrack.Play(
	parent: Instance,
	feet: Vector3,
	k: number,
	light: boolean,
	ignore: { Instance },
	axis: Vector3?
): ((number) -> boolean)?
	local C = Throw.Crack
	k = math.clamp(k, 0, 1)
	local top, base = floorAt(feet, ignore)
	if not top or not base then
		return nil
	end
	local low = CaptureVfx.Low()
	local rng = Random.new()
	local folder = Instance.new("Folder")
	folder.Name = "GroundCrack"
	folder.Parent = parent
	local center = Vector3.new(feet.X, top, feet.Z)
	local radius = mix(C.Radius[1], C.Radius[2], k)

	-- ── блоки: ближайшие клетки 2 × 2 вокруг ног (под самими ногами — нет: там стоит персонаж) ──
	local want = math.floor(mix(C.Blocks[1], C.Blocks[2], k) + 0.5)
	if light then
		want = math.min(want, C.Light.Blocks)
	end
	if low then
		want = math.max(3, math.floor(want / 2))
	end
	local cells = {}
	local reach = math.ceil(radius / CELL)
	local cx, cz = math.floor(center.X / CELL), math.floor(center.Z / CELL)
	for i = cx - reach, cx + reach do
		for j = cz - reach, cz + reach do
			local p = Vector3.new((i + 0.5) * CELL, top, (j + 0.5) * CELL)
			local d = (p - center).Magnitude
			local front = not axis or math.abs((p - center):Dot(axis)) <= C.Side * d
			if d > C.Clear and d <= radius and front then
				table.insert(cells, { pos = p, key = d + rng:NextNumber(0, CELL) })
			end
		end
	end
	table.sort(cells, function(a, b)
		return a.key < b.key
	end)
	local blocks = {}
	local size = CELL - GAP
	for n = 1, math.min(want, #cells) do
		local home = cells[n].pos
		local _, color = floorAt(home, ignore)
		local tint = color or base
		local hole = Instance.new("Part")
		hole.Name = "Hole"
		hole.Size = Vector3.new(size, 0.05, size)
		hole.CFrame = CFrame.new(home + Vector3.new(0, 0.03, 0))
		hole.Color = tint:Lerp(Color3.new(0, 0, 0), 0.7)
		hole.Material = Enum.Material.Plastic
		ghost(hole)
		hole.Parent = folder
		local block = Instance.new("Part")
		block.Name = "Chunk"
		block.Size = Vector3.new(size, C.Thick, size)
		block.Color = tint
		block.Material = Enum.Material.Plastic
		ghost(block)
		local rest = home + Vector3.new(0, LIFT - C.Thick / 2, 0)
		block.CFrame = CFrame.new(rest)
		block.Parent = folder
		local out = Vector3.new(home.X - center.X, 0, home.Z - center.Z)
		out = if out.Magnitude > 1e-3 then out.Unit else Vector3.new(1, 0, 0)
		local up = mix(C.Rise[1], C.Rise[2], k) * rng:NextNumber(0.75, 1.15)
		table.insert(blocks, {
			part = block,
			hole = hole,
			rest = rest,
			pos = rest,
			vel = out * rng:NextNumber(1.5, 4) + Vector3.new(0, up, 0),
			rot = CFrame.identity,
			spin = Vector3.new(rng:NextNumber(-7, 7), rng:NextNumber(-3, 3), rng:NextNumber(-7, 7)),
			delay = (home - center).Magnitude / radius * C.Spread, -- от ног наружу
			landed = 0,
			from = nil :: CFrame?, -- где блок был к началу возврата
		})
	end

	-- ── плиты: целые плитки полосы 4 × 4 встают углом (шарнир — внешний край), под ними — ямка (светится у сильного) ──
	local slabs = {}
	local SL = C.Slabs
	local glow = k >= C.GlowFrom
	if k >= SL.From and not light then
		local q = (k - SL.From) / math.max(1e-3, 1 - SL.From)
		local count = math.floor(mix(SL.Count[1], SL.Count[2], q) + 0.5)
		if low then
			count = math.max(1, math.floor(count / 2))
		end
		local ring = mix(SL.Ring[1], SL.Ring[2], q)
		local used: { [BasePart]: boolean } = {}
		local tries = 0
		while #slabs < count and tries < 40 do
			tries += 1
			local ang = rng:NextNumber(0, math.pi * 2)
			local dir = Vector3.new(math.cos(ang), 0, math.sin(ang))
			if not axis or math.abs(dir:Dot(axis)) <= C.Side then
				local _, color, tile = floorAt(center + dir * ring, ignore)
				if tile and not used[tile] and math.abs(tile.Size.X - 4) < 0.2 and math.abs(tile.Size.Z - 4) < 0.2 then
					used[tile] = true
					local c = tile.Position
					local off = Vector3.new(c.X - center.X, 0, c.Z - center.Z)
					-- шарнир по оси плитки, дальней от ног
					local o = if math.abs(off.X) > math.abs(off.Z)
						then Vector3.new(math.sign(off.X), 0, 0)
						else Vector3.new(0, 0, math.sign(off.Z))
					local half = 2 - GAP / 2
					local ground = Vector3.new(c.X, top, c.Z)
					local hinge = CFrame.lookAt(ground + o * half, ground + o * 3)
					local tint = color or base
					local slab = Instance.new("Part")
					slab.Name = "Slab"
					slab.Size = Vector3.new(half * 2, C.Thick, half * 2)
					slab.Color = tint
					slab.Material = Enum.Material.Plastic
					ghost(slab)
					slab.CFrame = hinge * CFrame.new(0, LIFT - C.Thick / 2, half)
					slab.Parent = folder
					local pit = Instance.new("Part")
					pit.Name = "SlabPit"
					pit.Size = Vector3.new(half * 2, 0.05, half * 2)
					pit.CFrame = CFrame.new(ground + Vector3.new(0, 0.03, 0))
					pit.Material = if glow then Enum.Material.Neon else Enum.Material.Plastic
					pit.Color = if glow
						then C.Glow:Lerp(Color3.new(0, 0, 0), 0.08)
						else tint:Lerp(Color3.new(0, 0, 0), 0.7)
					ghost(pit)
					pit.Parent = folder
					table.insert(slabs, {
						part = slab,
						pit = pit,
						hinge = hinge,
						half = half,
						tilt = math.rad(mix(SL.Tilt[1], SL.Tilt[2], q) * rng:NextNumber(0.8, 1.15)),
						delay = off.Magnitude / (ring + 2) * C.Spread,
						wob = rng:NextNumber(0, math.pi * 2),
					})
				end
			end
		end
	end

	-- ── трещины: тёмные борозды от ног, растут за Spread с; у сильного — шире и со светящейся сердцевиной ──
	local width = mix(C.Width[1], C.Width[2], k)
	local branches = if low or light then 4 else 7
	local segs = {}
	for b = 1, branches do
		local ang = (b / branches) * math.pi * 2 + rng:NextNumber(-0.35, 0.35)
		local pos = center
		local steps = 3
		for s = 1, steps do
			ang += rng:NextNumber(-0.5, 0.5)
			local nxt = pos
				+ Vector3.new(math.cos(ang), 0, math.sin(ang)) * (radius + 1) / steps * rng:NextNumber(0.7, 1.2)
			local w = width * (1.15 - 0.2 * s)
			for layer = 1, if glow and not light then 2 else 1 do
				local p = Instance.new("Part")
				p.Name = "Crack"
				p.Material = if layer == 1 then Enum.Material.Plastic else Enum.Material.Neon
				p.Color = if layer == 1 then base:Lerp(Color3.new(0, 0, 0), 0.72) else C.Glow
				ghost(p)
				p.Transparency = 1
				p.Parent = folder
				table.insert(segs, {
					part = p,
					from = pos,
					to = nxt,
					order = (s - 1) / steps,
					w = if layer == 1 then w else w * 0.55,
					h = if layer == 1 then 0.05 else 0.07,
				})
			end
			pos = nxt
		end
	end

	-- ── пыль: кольцо клубов по полу от ног (встроенная или своя текстура дыма набора «Поимка») ──
	local anchor = Instance.new("Part")
	anchor.Name = "Dust"
	anchor.Transparency = 1
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	anchor.CFrame = CFrame.new(center + Vector3.new(0, 0.4, 0))
	ghost(anchor)
	anchor.Parent = folder
	local dust = Instance.new("ParticleEmitter")
	dust.Texture = CaptureVfx.Texture("Dust") or ""
	dust.Color = ColorSequence.new(C.DustColor)
	dust.LightEmission = 0
	dust.Enabled = false
	local puff = mix(0.75, 1.2, k)
	dust.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1.4 * puff),
		NumberSequenceKeypoint.new(1, 3.6 * puff),
	})
	dust.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.25),
		NumberSequenceKeypoint.new(0.6, 0.55),
		NumberSequenceKeypoint.new(1, 1),
	})
	dust.Lifetime = NumberRange.new(0.6, 1.1)
	dust.Speed = NumberRange.new(7 * puff, 12 * puff)
	dust.Drag = 5
	dust.EmissionDirection = Enum.NormalId.Top
	dust.SpreadAngle = Vector2.new(82, 82) -- почти по полу, во все стороны
	dust.Rotation = NumberRange.new(0, 360)
	dust.RotSpeed = NumberRange.new(-60, 60)
	dust.Parent = anchor
	local puffs = math.floor(mix(C.Dust[1], C.Dust[2], k) + 0.5)
	if light or low then
		puffs = math.max(4, math.floor(puffs / 2))
	end
	dust:Emit(puffs)
	-- камешки цвета плиток
	local debris = math.floor(mix(C.Debris[1], C.Debris[2], k) + 0.5)
	if light then
		debris = math.floor(debris / 3)
	end
	local pebbles = if debris > 0 then CaptureEpic.Pebbles(folder, center, debris, base, top) else nil

	local t = 0
	local restore, back, life = C.Restore, C.Back, C.Restore + C.Back
	return function(dt: number): boolean
		t += dt
		-- трещины
		local fade = smooth((t - restore) / back)
		for _, s in segs do
			local g = math.clamp((t / C.Spread - s.order) * 3, 0, 1)
			if g <= 0 or fade >= 1 then
				s.part.Transparency = 1
			else
				local to = s.from:Lerp(s.to, g)
				local mid = (s.from + to) / 2 + Vector3.new(0, 0.015 + s.h / 2, 0)
				s.part.Size = Vector3.new(s.w, s.h, math.max(0.05, (to - s.from).Magnitude))
				s.part.CFrame = CFrame.lookAt(mid, Vector3.new(to.X, mid.Y, to.Z))
				s.part.Transparency = fade
			end
		end
		-- блоки: взлёт, падение с отскоком, к Restore — обратно в свои ямки
		for _, b in blocks do
			local bt = t - b.delay
			if bt > 0 and t < restore then
				b.vel = b.vel + Vector3.new(0, -GRAVITY * dt, 0)
				b.pos = b.pos + b.vel * dt
				local floorY = top + C.Thick / 2
				if b.pos.Y < floorY and b.vel.Y < 0 then
					b.pos = Vector3.new(b.pos.X, floorY, b.pos.Z)
					b.landed += 1
					b.vel = if b.landed < 2
						then Vector3.new(b.vel.X * 0.4, -b.vel.Y * 0.3, b.vel.Z * 0.4)
						else Vector3.zero
					b.spin = b.spin * 0.3
				end
				if b.landed < 2 then
					b.rot = b.rot * CFrame.Angles(b.spin.X * dt, b.spin.Y * dt, b.spin.Z * dt)
				end
				b.part.CFrame = CFrame.new(b.pos) * b.rot
				b.from = b.part.CFrame
			elseif t >= restore then
				local q = smooth((t - restore) / back)
				local from = b.from or CFrame.new(b.rest)
				b.part.CFrame = from:Lerp(CFrame.new(b.rest), q)
				b.hole.Transparency = q
			end
		end
		-- плиты: встают углом с отскоком, чуть качаются, к Restore ложатся обратно, ямка гаснет
		for _, sl in slabs do
			local st = t - sl.delay
			local a = 0
			if st > 0 and t < restore then
				a = sl.tilt * easeOutBack(st / C.Slabs.Rise)
					+ math.rad(1.5) * math.sin(st * 9 + sl.wob) * math.exp(-st * 2)
			elseif t >= restore then
				a = sl.tilt * (1 - smooth((t - restore) / back))
				sl.pit.Transparency = smooth((t - restore) / back)
			end
			sl.part.CFrame = sl.hinge * CFrame.Angles(-a, 0, 0) * CFrame.new(0, LIFT - C.Thick / 2, sl.half)
		end
		if pebbles and not pebbles(dt) then
			pebbles = nil
		end
		if t >= life then
			folder:Destroy()
			return false
		end
		return true
	end
end

-- Звук разлома по силе k: слои Weak / Medium / Perfect (GameConfig.Sounds.GroundCrack). parent — SoundService (у
-- бросающего, group — группа микса) или точка в мире (у других, громкость × mul).
function GroundCrack.Sound(k: number, parent: Instance, mul: number, group: SoundGroup?)
	local S = GameConfig.Sounds.GroundCrack
	local layers = if k >= 1 then S.Perfect elseif k >= S.MediumFrom then S.Medium else S.Weak
	for _, layer in layers do
		local s = Instance.new("Sound")
		s.SoundId = layer.id
		s.Volume = layer.volume * mul
		s.SoundGroup = group
		s.RollOffMaxDistance = 90
		s.Parent = parent
		s:Play()
		local life = layer.length or 6
		if layer.length and layer.fade then
			task.delay(math.max(0, layer.length - layer.fade), function()
				TweenService:Create(s, TweenInfo.new(layer.fade), { Volume = 0 }):Play()
			end)
		end
		task.delay(life, function()
			s:Destroy()
		end)
	end
end

return GroundCrack
