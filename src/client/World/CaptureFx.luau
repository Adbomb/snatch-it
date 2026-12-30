--!strict
-- Средства сцены поимки (D75, «эпичное втягивание в Ловибум», решение владельца 2026-11-28): луч из Ловибума к
-- существу (дрожит, мигает, перехватывает), позы существа через суставы (у живых существ — роли CreatureAnim, у
-- остальных и у боссов — общая «борьба» по всем Motor6D) и сплющивание-вытягивание (squash & stretch): модель
-- «запекается» — части закрепляются, суставы снимаются, и каждый кадр части ставятся заново с неравным масштабом по
-- осям. Исход решает сервер заранее — здесь только показ. Ни крови, ни жестокости.
-- Моргание и живинки (D114) — в спокойной позе и на ходу; во время жеста сцена их выключает (Joints.lively = false).
-- Зависит от Shared/CreatureAnim, Shared/CreatureLife, Config/CreatureRigs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CreatureAnim = require(Shared:WaitForChild("CreatureAnim"))
local CreatureLife = require(Shared:WaitForChild("CreatureLife"))
local CreatureRigs = require(Shared:WaitForChild("Config"):WaitForChild("CreatureRigs"))

local CaptureFx = {}

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

-- ── луч ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
export type Beam = {
	Set: (self: Beam, from: Vector3, to: Vector3, width: number, alpha: number, at: number?) -> (),
	Hide: (self: Beam) -> (),
	Destroy: (self: Beam) -> (),
}

-- Луч из Ловибума: две полосы (широкая мягкая и узкая яркая) между двумя точками, к камере лицом, с бегущей
-- волной (CurveSize) — «тянет». width — толщина узкой полосы, alpha — прозрачность (1 — не видно); at — время волны (сцена
-- по своему времени, D138), без него — часы. Hide — спрятать до следующего Set.
function CaptureFx.Beam(parent: Instance, color: Color3, texture: any?): Beam
	local carrier = Instance.new("Part")
	carrier.Name = "CaptureBeam"
	carrier.Transparency = 1
	carrier.Size = Vector3.new(0.2, 0.2, 0.2)
	ghost(carrier)
	carrier.Parent = parent
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Parent, a1.Parent = carrier, carrier
	local beams: { { beam: Beam, k: number, base: number } } = {} :: any
	for _, spec in { { 1.5, 0.82 }, { 0.6, 0.2 } } do
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = a0, a1
		beam.FaceCamera = true
		beam.LightEmission = 1
		beam.LightInfluence = 0
		beam.Segments = 16
		beam.Color = ColorSequence.new(color, Color3.new(1, 1, 1))
		if texture and spec[1] < 1 then -- узкая яркая полоса — лента энергии, бежит к Ловибуму (к Attachment0)
			beam.Texture = texture.id
			beam.TextureMode = Enum.TextureMode.Wrap
			beam.TextureLength = texture.length
			beam.TextureSpeed = -texture.speed
		end
		beam.Parent = carrier
		table.insert(beams, { beam = beam :: any, k = spec[1], base = spec[2] })
	end
	local handle = {}
	function handle.Set(_self: Beam, from: Vector3, to: Vector3, width: number, alpha: number, at: number?)
		carrier.CFrame = CFrame.new(from)
		a0.WorldPosition = from
		a1.WorldPosition = to
		local now = at or os.clock()
		for i, b in beams do
			local beam = b.beam :: any
			beam.Enabled = true
			beam.Width0 = width * b.k * 1.25
			beam.Width1 = width * b.k * 0.7
			-- у самого существа луч гаснет: не засвечивает его
			local fade = math.clamp(b.base + (1 - b.base) * alpha, 0, 1)
			beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, fade),
				NumberSequenceKeypoint.new(0.6, fade),
				NumberSequenceKeypoint.new(1, math.max(fade, 0.97)),
			})
			-- лёгкая волна вдоль луча: изгиб меняет сторону — «тянет и дрожит»
			beam.CurveSize0 = math.sin(now * 9 + i) * width * 0.6
			beam.CurveSize1 = -math.sin(now * 11 + i) * width * 0.6
		end
	end
	function handle.Hide(_self: Beam)
		for _, b in beams do
			(b.beam :: any).Enabled = false
		end
	end
	function handle.Destroy(_self: Beam)
		carrier:Destroy()
	end
	return handle :: any
end

-- ── позы через суставы ──────────────────────────────────────────────────────────────────────────────────────────────
export type Joints = {
	Pose: (self: Joints, t: number, effort: number) -> (),
	Run: (self: Joints, t: number, dt: number, speed: number, rate: number?) -> (),
	Rest: (self: Joints) -> (),
	lively: boolean, -- моргание и живинки разрешены (на время жеста сцена ставит false)
	gait: any?, -- походка монстров D78 (веса и часы клипов) — для шагов CapturePov; у прочих nil
}

-- Позы существа: effort 0…1 — сила «борьбы» (0 — спокойно, 1 — рвётся изо всех сил). У монстров со
-- скелетом CreatureRigs — клипы CreatureAnim (режим Held: «трепыхание»), у боссов — суставы качаются с размахом по
-- силе, у каждого своя фаза; корневые суставы (от корня модели) не качаются и кручение вокруг оси слабое — тело не
-- вертится куклой (дизайнер 2026-11-29).
function CaptureFx.Joints(model: Model, itemId: string?): Joints
	local motors: { [string]: Motor6D } = {}
	local all: { Motor6D } = {}
	local hold: { [Motor6D]: CFrame } = {} -- своя поза сустава в показе (атрибут Show — скелет босса, rig.Show); у прочих — покой
	local driven: { [Instance]: boolean } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") then
			motors[d.Name] = d
			table.insert(all, d)
			hold[d] = d:GetAttribute("Show") :: CFrame?
			if d.Part1 then
				driven[d.Part1] = true
			end
		end
	end
	-- качаются только суставы, чья опора сама на суставе (не корневые) и кому можно (Still — скелет босса запретил)
	local list: { Motor6D } = {}
	for _, motor in all do
		if motor.Part0 and driven[motor.Part0] and not motor:GetAttribute("Still") then
			table.insert(list, motor)
		end
	end
	local rig = if itemId then (CreatureRigs :: any)[itemId] else nil
	local out: { [string]: CFrame } = {}
	local seed = 0
	for i = 1, #(itemId or "") do
		seed += string.byte(itemId :: string, i) * i
	end
	local handle = { lively = true }
	-- живость (D114): своё начало расписания в каждой сцене — моргает и двигается не в одно и то же время
	local life = if itemId then CreatureLife.New(itemId, rig, seed + math.random(1, 9000)) else nil
	if life then
		for _, motor in all do
			CreatureLife.Adopt(life, rig, motor)
		end
	end
	-- монстры D78 со своими клипами: сопротивление (struggle) с темпом по силе борьбы, спокойно — покой; размах клипа
	-- не раздувается (колени не выходят за пределы D78), сдвиги — в масштабе модели (сцена поимки её увеличивает)
	local gait = if rig and rig.Clips then CreatureAnim.NewGait(seed) else nil
	local lastT: number? = nil
	function handle.Pose(_self: Joints, t: number, effort: number)
		local e = math.clamp(effort, 0, 1.4)
		if rig and gait then
			local dt = if lastT then math.clamp(t - lastT, 0, 0.1) else 0
			lastT = t
			local mode = if e > 0.3 then "Held" else "Calm"
			-- сопротивление — темп 1 + e по силе борьбы (покой — темп 1)
			CreatureAnim.StepGait(gait, rig, mode, false, 0, dt, if mode == "Held" then 1 + e else nil)
			gait.scale = model:GetScale()
			CreatureAnim.Transforms(rig, seed, t, mode, false, out, gait)
			if life then
				local on = handle.lively and mode == "Calm"
				CreatureLife.Step(life, t, dt, on, on, out, gait.scale)
			end
			for name, cf in out do
				local motor = motors[name]
				if motor then
					motor.Transform = cf
				end
			end
			return
		end
		for i, motor in list do
			local f = 5 + (i % 4) * 1.7
			local a = math.rad(5 + 11 * e) * (motor:GetAttribute("Sway") or 1) -- своя доля у сустава (rig.Sway): голова Йети
			motor.Transform = CFrame.Angles(
				math.sin(t * f + i * 1.3) * a,
				math.sin(t * f * 0.7 + i * 2.1) * a * 0.25,
				math.sin(t * f * 1.3 + i * 0.7) * a * 0.5
			)
		end
	end
	-- Бег (добегание на виде сбоку, D79): speed — стад/с по земле (0 — стоит: клип бега гаснет в покой за
	-- CreatureAnim CLIP.Blend); rate — темп клипа бега (шаги в такт образца, CapturePov.RunRate). У боссов —
	-- качание суставов, как при выходе монстра (Pose с силой 0.6).
	function handle.Run(self: Joints, t: number, dt: number, speed: number, rate: number?)
		local moving = speed > 0
		if rig and gait then
			lastT = t
			CreatureAnim.StepGait(
				gait,
				rig,
				"Flee",
				moving,
				speed,
				math.clamp(dt, 0, 0.25),
				if moving then rate else nil
			)
			gait.scale = model:GetScale()
			CreatureAnim.Transforms(rig, seed, t, "Flee", moving, out, gait)
			if life then -- на бегу только моргает
				CreatureLife.Step(life, t, math.clamp(dt, 0, 0.25), handle.lively, false, out, gait.scale)
			end
			for name, cf in out do
				local motor = motors[name]
				if motor then
					motor.Transform = cf
				end
			end
			return
		end
		self:Pose(t, if moving then 0.6 else 0.15)
	end
	function handle.Rest(_self: Joints)
		if life then
			CreatureLife.Open(life)
		end
		for _, motor in all do
			motor.Transform = hold[motor] or CFrame.identity
		end
	end
	handle.gait = gait
	return handle :: any
end

-- ── сплющивание-вытягивание ─────────────────────────────────────────────────────────────────────────────────────────
export type Baked = {
	Apply: (self: Baked, pivot: CFrame, scale: Vector3) -> (),
}

-- «Запечь» модель для неравного масштаба: части закрепляются там, где стоят сейчас, суставы и сварки снимаются;
-- запоминается место и размер каждой части в осях pivot. Apply(pivot, scale) ставит части заново: scale — множители
-- по осям pivot (X, Y, Z). Размер части меняется по проекциям её осей (у блочных существ оси почти совпадают).
function CaptureFx.Bake(model: Model, pivot: CFrame): Baked
	local parts: { { part: BasePart, offset: CFrame, size: Vector3 } } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			table.insert(parts, { part = d, offset = pivot:ToObjectSpace(d.CFrame), size = d.Size })
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			d:Destroy()
		end
	end
	local handle = {}
	function handle.Apply(_self: Baked, at: CFrame, scale: Vector3)
		for _, p in parts do
			local o = p.offset
			local position = o.Position * scale
			local r = o.Rotation
			-- длина каждой оси части после масштаба по осям pivot
			local function along(axis: Vector3): number
				local v = r:VectorToWorldSpace(axis) * scale
				return v.Magnitude
			end
			p.part.Size = Vector3.new(
				p.size.X * along(Vector3.xAxis),
				p.size.Y * along(Vector3.yAxis),
				p.size.Z * along(Vector3.zAxis)
			)
			p.part.CFrame = at * CFrame.new(position) * r
		end
	end
	return handle :: any
end

-- Объём сохраняется: вытягивание по одной оси сжимает две другие (stretch > 1 — вытянуть, < 1 — сплющить).
function CaptureFx.Squash(stretch: number): (number, number)
	local s = math.max(0.05, stretch)
	return s, 1 / math.sqrt(s)
end

-- ── подсветка ───────────────────────────────────────────────────────────────────────────────────────────────────────
-- Цветной контур вокруг существа, заливка почти прозрачна (владелец 2026-11-28: цвета существа не гасить; белая
-- вспышка — только в момент хлопка).
function CaptureFx.Outline(model: Model, color: Color3): Highlight
	local h = Instance.new("Highlight")
	h.Name = "CaptureOutline"
	h.FillColor = color
	h.FillTransparency = 1 -- без заливки: заливка смешивает цвета существа с цветом контура
	h.OutlineColor = color
	h.OutlineTransparency = 0
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Adornee = model
	h.Parent = model
	return h
end

-- ── трещины на Ловибуме ─────────────────────────────────────────────────────────────────────────────────────────────
export type Cracks = {
	Add: (self: Cracks, count: number) -> (),
	Place: (self: Cracks, centre: CFrame, radius: number, glow: number) -> (),
	Destroy: (self: Cracks) -> (),
}

-- Светящиеся трещины-зигзаги на стороне Ловибума, обращённой к камере (+Z шара в осях centre). Add — ещё трещин;
-- Place — каждый кадр: centre — центр и оси шара, radius — его радиус, glow 0…1 — яркость.
function CaptureFx.Cracks(parent: Instance, color: Color3): Cracks
	local folder = Instance.new("Folder")
	folder.Name = "Cracks"
	folder.Parent = parent
	local segments: { { part: BasePart, a: Vector3, b: Vector3 } } = {}
	local rng = Random.new(7)
	local handle = {}
	function handle.Add(_self: Cracks, count: number)
		for _ = 1, count do
			-- начало трещины — на передней половине шара, зигзаг из трёх отрезков по поверхности
			local yaw = rng:NextNumber(-0.9, 0.9)
			local pitch = rng:NextNumber(-0.6, 0.7)
			local points = {}
			for i = 0, 3 do
				local y = yaw + i * rng:NextNumber(-0.22, 0.22)
				local p = pitch + i * rng:NextNumber(0.12, 0.25) * (if pitch > 0 then -1 else 1)
				table.insert(points, Vector3.new(math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)))
			end
			for i = 1, 3 do
				local part = Instance.new("Part")
				part.Name = "Crack"
				part.Material = Enum.Material.Neon
				part.Color = color
				ghost(part)
				part.Parent = folder
				table.insert(segments, { part = part, a = points[i], b = points[i + 1] })
			end
		end
	end
	function handle.Place(_self: Cracks, centre: CFrame, radius: number, glow: number)
		local r = radius * 1.02 -- чуть над поверхностью
		for _, s in segments do
			local a = centre:PointToWorldSpace(s.a * r)
			local b = centre:PointToWorldSpace(s.b * r)
			local length = (b - a).Magnitude
			s.part.Size = Vector3.new(0.09 * radius, 0.09 * radius, length + 0.05)
			s.part.CFrame = CFrame.lookAt((a + b) / 2, b)
			s.part.Transparency = 1 - math.clamp(glow, 0, 1)
		end
	end
	function handle.Destroy(_self: Cracks)
		folder:Destroy()
	end
	return handle :: any
end

-- ── борозды от когтей ───────────────────────────────────────────────────────────────────────────────────────────────
export type Furrows = {
	Grow: (self: Furrows, from: Vector3, to: Vector3) -> (),
	Destroy: (self: Furrows) -> (),
}

-- Борозды на полу за упирающимся существом: две группы по три тёмные полосы на расстоянии spread друг от друга,
-- тянутся от места, где оно стояло, туда, куда его утащило (Grow каждый кадр).
function CaptureFx.Furrows(parent: Instance, spread: number, color: Color3): Furrows
	local folder = Instance.new("Folder")
	folder.Name = "Furrows"
	folder.Parent = parent
	local lines: { { part: BasePart, side: number } } = {}
	for _, group in { -1, 1 } do
		for i = -1, 1 do
			local part = Instance.new("Part")
			part.Name = "Furrow"
			part.Color = color
			ghost(part)
			part.Parent = folder
			table.insert(lines, { part = part, side = group * spread / 2 + i * 0.28 })
		end
	end
	local handle = {}
	function handle.Grow(_self: Furrows, from: Vector3, to: Vector3)
		local flat = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
		local length = flat.Magnitude
		local dir = if length > 1e-3 then flat.Unit else Vector3.zAxis
		local side = dir:Cross(Vector3.yAxis)
		for _, line in lines do
			local a = from + side * line.side
			line.part.Size = Vector3.new(0.14, 0.08, math.max(0.05, length))
			line.part.CFrame = CFrame.lookAt(
				a + dir * length / 2 + Vector3.new(0, 0.03, 0),
				a + dir * length + Vector3.new(0, 0.03, 0)
			)
		end
	end
	function handle.Destroy(_self: Furrows)
		folder:Destroy()
	end
	return handle :: any
end

-- ── позы через суставы: рёв и «держится за край» ────────────────────────────────────────────────────────────────────
export type Gesture = { arms: number?, head: number?, jaw: number?, legs: number? }

-- Добавка к позе (поверх Joints:Pose): поворот рук, головы и челюсти вокруг оси «вправо» самой модели, градусы.
-- arms > 0 — руки (передние лапы) вперёд и вверх (150 — над головой); head > 0 — голова назад (смотрит вверх);
-- jaw > 0 — пасть открыта; legs > 0 — ноги (лапы) вперёд: упирается, < 0 — назад. Суставы боссов и существ (ArmL/ArmR,
-- Leg…). Ось берётся в мире и переводится в оси сустава — работает при любых C0 у скелетов боссов. Сустав с атрибутом Still
-- (скелет босса, rig.Still) жесту не отвечает: рука Крысиного короля держит посох, на 150° он прошёл бы через весь кадр.
-- Атрибут Nod (rig.Nod) — доля жеста вверх у сустава: закинутая длинная морда закрывала бы Королю глаза, а у сгорбленного Йети они
-- уходили бы за нос.
function CaptureFx.Gesture(model: Model, g: Gesture, frontPlusZ: boolean?)
	-- у скелетов боссов «вперёд» — +Z: ось «вправо» у них обратная
	local right = model:GetPivot().RightVector * (if frontPlusZ then -1 else 1)
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and not d:GetAttribute("Still") then
			local name = d.Name
			local angle = 0
			if
				string.match(name, "^ArmUpper")
				or string.match(name, "^UpperArm")
				or string.match(name, "^FUpper")
				or string.match(name, "^Arm[LR]$")
			then
				angle = g.arms or 0
			elseif string.match(name, "^Leg") then
				angle = g.legs or 0
			elseif name == "Head" or name == "Neck1" then
				angle = g.head or 0
			elseif name == "Jaw" then
				angle = -(g.jaw or 0)
			end
			if angle > 0 then
				angle *= d:GetAttribute("Nod") or 1
			end
			if angle ~= 0 then
				local frame = (d.Part0 :: BasePart).CFrame * d.C0
				local axis = frame:VectorToObjectSpace(right)
				d.Transform = d.Transform * CFrame.fromAxisAngle(axis, math.rad(angle))
			end
		end
	end
end

return CaptureFx
