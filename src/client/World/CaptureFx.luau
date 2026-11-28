--!strict
-- Средства сцены поимки (D75, «эпичное втягивание в Ловибум», решение владельца 2026-11-28): луч из Ловибума к
-- существу (дрожит, мигает, перехватывает), позы существа через суставы (у живых существ — роли CreatureAnim, у
-- остальных и у боссов — общая «борьба» по всем Motor6D) и сплющивание-вытягивание (squash & stretch): модель
-- «запекается» — части закрепляются, суставы снимаются, и каждый кадр части ставятся заново с неравным масштабом по
-- осям. Исход решает сервер заранее — здесь только показ. Ни крови, ни жестокости.
-- Зависит от Shared/CreatureAnim, Config/CreatureRigs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CreatureAnim = require(Shared:WaitForChild("CreatureAnim"))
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
	Set: (self: Beam, from: Vector3, to: Vector3, width: number, alpha: number) -> (),
	Destroy: (self: Beam) -> (),
}

-- Луч из Ловибума: две полосы (широкая мягкая и узкая яркая) между двумя точками, к камере лицом, с бегущей
-- волной (CurveSize) — «тянет». width — толщина узкой полосы, alpha — прозрачность (1 — не видно).
function CaptureFx.Beam(parent: Instance, color: Color3): Beam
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
		beam.Parent = carrier
		table.insert(beams, { beam = beam :: any, k = spec[1], base = spec[2] })
	end
	local handle = {}
	function handle.Set(_self: Beam, from: Vector3, to: Vector3, width: number, alpha: number)
		carrier.CFrame = CFrame.new(from)
		a0.WorldPosition = from
		a1.WorldPosition = to
		local now = os.clock()
		for i, b in beams do
			local beam = b.beam :: any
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
	function handle.Destroy(_self: Beam)
		carrier:Destroy()
	end
	return handle :: any
end

-- ── позы через суставы ──────────────────────────────────────────────────────────────────────────────────────────────
export type Joints = {
	Pose: (self: Joints, t: number, effort: number, view: Vector3?) -> (),
	Rest: (self: Joints) -> (),
}

-- Позы существа: effort 0…1 — сила «борьбы» (0 — спокойно, 1 — рвётся изо всех сил). У существ со скелетом
-- CreatureRigs — роли CreatureAnim (режим Held: «трепыхание»), у прочих и у боссов — все Motor6D качаются с
-- размахом по силе, у каждого сустава своя фаза. view — к зрителю (оси модели), для ролей «смотрит на зрителя».
function CaptureFx.Joints(model: Model, itemId: string?): Joints
	local motors: { [string]: Motor6D } = {}
	local list: { Motor6D } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") then
			motors[d.Name] = d
			table.insert(list, d)
		end
	end
	local rig = if itemId then (CreatureRigs :: any)[itemId] else nil
	local out: { [string]: CFrame } = {}
	local seed = 0
	for i = 1, #(itemId or "") do
		seed += string.byte(itemId :: string, i) * i
	end
	local handle = {}
	function handle.Pose(_self: Joints, t: number, effort: number, view: Vector3?)
		local e = math.clamp(effort, 0, 1.4)
		if rig then
			CreatureAnim.Transforms(rig, seed, t * (1 + e), if e > 0.3 then "Held" else "Catch", e > 0.5, 0, out, view)
			for name, cf in out do
				local motor = motors[name]
				if motor then
					-- размах по силе борьбы: от спокойного покачивания до рывков
					local axis, angle = cf:ToAxisAngle()
					motor.Transform = CFrame.new(cf.Position * (0.5 + e))
						* CFrame.fromAxisAngle(axis, angle * (0.6 + e))
				end
			end
			return
		end
		for i, motor in list do
			local f = 5 + (i % 4) * 1.7
			local a = math.rad(6 + 16 * e)
			motor.Transform = CFrame.Angles(
				math.sin(t * f + i * 1.3) * a,
				math.sin(t * f * 0.7 + i * 2.1) * a * 0.6,
				math.sin(t * f * 1.3 + i * 0.7) * a * 0.5
			)
		end
	end
	function handle.Rest(_self: Joints)
		for _, motor in list do
			motor.Transform = CFrame.identity
		end
	end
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

return CaptureFx
