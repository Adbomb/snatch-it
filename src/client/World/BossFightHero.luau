--!strict
-- Копия персонажа бросившего для боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, 2.4): дерётся она, а настоящий стоит, где
-- его поставил сервер, и не виден только у себя. Копию ведёт прямая кинематика от таза к концам — как пса, в том же кадре,
-- что и камера: суставы сняты, части закреплены. Поза — от времени боя, ничего не копится: любой миг можно остановить.
-- Ступни ставит на пол (рост аватаров разный), отдаёт поправку места Ловибума на настоящую ладонь.
-- Зависит от Shared/BossFightClip.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clip = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("BossFightClip"))

local BossFightHero = {}

local HIP = 2.5 -- таз игрока в клипе над полом, стадов
local SCALE = { 0.85, 1.25 } -- во сколько раз можно изменить копию
local THIGH, SHIN, HIP_SIDE = 1.15, 1.35, 0.5
local GROUND = { 0.4, 1.6 } -- ступня ниже — стоит на полу, выше — в воздухе
local RECHECK = 0.5 -- с: одежда персонажа догружается — спрятать и её
local HANDS = { { 38.06, 39.55 }, { 41.39, 43.13 } } -- Ловибум в двух руках
local TOSS = { 40.54, 41.36 } -- подброшен
local BLEND = 0.2

-- часть R15 → сустав клипа, который её поворачивает
local TURN: { [string]: string } = {
	UpperTorso = "Torso",
	Head = "Head",
	LeftUpperArm = "UArmL",
	LeftLowerArm = "FArmL",
	RightUpperArm = "UArmR",
	RightLowerArm = "FArmR",
	LeftUpperLeg = "ULegL",
	LeftLowerLeg = "LLegL",
	RightUpperLeg = "ULegR",
	RightLowerLeg = "LLegR",
}

type Bone = { part: BasePart, from: string, a: CFrame, b: CFrame, turn: string? }
type Extra = { part: BasePart, from: string, at: CFrame }

export type Hero = {
	model: Model,
	root: BasePart,
	hips: CFrame, -- таз клипа → LowerTorso
	bones: { Bone }, -- от таза к концам
	extras: { Extra }, -- аксессуары
	feet: { { name: string, half: Vector3 } },
	real: Model,
	faded: { [Instance]: number },
	checkAt: number,
	parts: { BasePart },
	frames: { CFrame },
	at: { [string]: CFrame },
}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function window(t: number, from: number, to: number): number
	return smooth((t - from) / BLEND + 0.5) * smooth((to - t) / BLEND + 0.5)
end

-- Суставы тела: у обычного R15 — Motor6D, у нового — AnimationConstraint между точками Attachment.
local function joints(model: Model): { { part0: BasePart, part1: BasePart, a: CFrame, b: CFrame } }
	local out = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and d.Part1 then
			table.insert(out, { part0 = d.Part0, part1 = d.Part1, a = d.C0, b = d.C1 })
		elseif d:IsA("AnimationConstraint") and d.Attachment0 and d.Attachment1 then
			local p0, p1 = d.Attachment0.Parent, d.Attachment1.Parent
			if p0 and p1 and p0:IsA("BasePart") and p1:IsA("BasePart") then
				table.insert(out, { part0 = p0, part1 = p1, a = d.Attachment0.CFrame, b = d.Attachment1.CFrame })
			end
		end
	end
	return out
end

-- Собрать копию персонажа character в папке folder. Ошибка — бой не начнётся (хозяин зовёт в pcall).
function BossFightHero.New(character: Model, folder: Instance): Hero
	local was = character.Archivable
	character.Archivable = true
	local copy = character:Clone()
	character.Archivable = was
	assert(copy, "персонаж не копируется")
	copy.Name = "BossFightHero"
	for _, d in copy:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("LayerCollector") or d:IsA("ForceField") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.LocalTransparencyModifier = 0
		elseif d:IsA("Decal") then
			d.LocalTransparencyModifier = 0
		end
	end
	local humanoid = copy:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.EvaluateStateMachine = false
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	end

	local function part(name: string): BasePart
		local found = copy:FindFirstChild(name)
		assert(found and found:IsA("BasePart"), "нет части " .. name)
		return found
	end
	-- рост: таз копии — на высоту таза клипа
	local function legs(): (number, Vector3)
		local by: { [BasePart]: any } = {}
		for _, j in joints(copy) do
			by[j.part1] = j
		end
		local length, middle = 0, Vector3.zero
		for _, side in { "Left", "Right" } do
			local upper, lower, foot =
				by[part(side .. "UpperLeg")], by[part(side .. "LowerLeg")], by[part(side .. "Foot")]
			assert(upper and lower and foot, "нет суставов ноги")
			middle += upper.a.Position / 2
			length += (upper.b.Y - lower.a.Y + lower.b.Y - foot.a.Y + foot.b.Y + foot.part1.Size.Y / 2) / 2
		end
		return length, middle
	end
	local length = legs()
	assert(length > 0.2, "ноги нулевой длины")
	copy:ScaleTo(copy:GetScale() * math.clamp(HIP / length, SCALE[1], SCALE[2]))
	local _, middle = legs()

	local root = part("LowerTorso")
	local bones: { Bone } = {}
	local known: { [Instance]: boolean } = { [root] = true }
	local rest: { [string]: CFrame } = { LowerTorso = CFrame.identity }
	local all = joints(copy)
	local grew = true
	while grew do
		grew = false
		for _, j in all do
			if
				known[j.part0]
				and not known[j.part1]
				and j.part1.Name ~= "HumanoidRootPart"
				and j.part1.Parent == copy
			then
				known[j.part1] = true
				table.insert(bones, {
					part = j.part1,
					from = j.part0.Name,
					a = j.a,
					b = j.b:Inverse(),
					turn = TURN[j.part1.Name],
				})
				rest[j.part1.Name] = rest[j.part0.Name] * j.a * j.b:Inverse()
				grew = true
			end
		end
	end
	assert(#bones >= 14, "суставов " .. #bones .. " из 14")
	-- аксессуары: постоянное место от своей части тела — по сваркам и точкам, а не по позе (копия снята в движении)
	local extras: { Extra } = {}
	for _, d in copy:GetDescendants() do
		if d:IsA("Accoutrement") then
			local handle = d:FindFirstChild("Handle")
			if handle and handle:IsA("BasePart") then
				local near: BasePart? = nil
				local at = CFrame.identity
				for _, w in handle:GetChildren() do
					if w:IsA("Weld") and w.Part0 and w.Part1 then
						local mine = w.Part0 == handle
						near = if mine then w.Part1 else w.Part0
						at = if mine then w.C1 * w.C0:Inverse() else w.C0 * w.C1:Inverse()
					elseif w:IsA("RigidConstraint") and w.Attachment0 and w.Attachment1 then
						local other = if w.Attachment0.Parent == handle then w.Attachment1 else w.Attachment0
						local own = if other == w.Attachment1 then w.Attachment0 else w.Attachment1
						if other.Parent and other.Parent:IsA("BasePart") then
							near, at = other.Parent, other.CFrame * own.CFrame:Inverse()
						end
					end
				end
				if near and rest[near.Name] then
					table.insert(extras, { part = handle, from = near.Name, at = at })
				else
					handle.Transparency = 1 -- не к чему прикрепить: лучше без него, чем в воздухе
				end
			end
		end
	end
	for _, d in copy:GetDescendants() do
		if d:IsA("JointInstance") or d:IsA("WeldConstraint") or d:IsA("Constraint") then
			d:Destroy()
		end
	end
	local core = copy:FindFirstChild("HumanoidRootPart")
	if core then
		core:Destroy()
	end
	local hero: Hero = {
		model = copy,
		root = root,
		hips = CFrame.new(-middle),
		bones = bones,
		extras = extras,
		feet = {
			{ name = "LeftFoot", half = part("LeftFoot").Size / 2 },
			{ name = "RightFoot", half = part("RightFoot").Size / 2 },
		},
		real = character,
		faded = {},
		checkAt = 0,
		parts = {},
		frames = {},
		at = {},
	}
	copy.Parent = folder
	return hero
end

-- Нижняя точка коробки half в месте cf.
local function lowest(cf: CFrame, half: Vector3): number
	return cf.Y
		- math.abs(cf.RightVector.Y) * half.X
		- math.abs(cf.UpVector.Y) * half.Y
		- math.abs(cf.LookVector.Y) * half.Z
end

-- Подошвы клипа: ниже которой из двух.
local function clipSole(pose: any): number
	local low = math.huge
	for _, side in { 1, -1 } do
		local L = if side > 0 then "R" else "L"
		local foot = pose.hips
			* CFrame.new(HIP_SIDE * side, 0, 0)
			* pose.hero["ULeg" .. L]
			* CFrame.new(0, -THIGH, 0)
			* pose.hero["LLeg" .. L]
			* Vector3.new(0, -SHIN, 0)
		low = math.min(low, foot.Y)
	end
	return low
end

-- Ладонь клипа (L — "L" или "R").
local function clipPalm(pose: any, L: string): Vector3
	local side = if L == "R" then 1 else -1
	return pose.hips
		* pose.hero.Torso
		* CFrame.new(1.5 * side, 1.7, 0)
		* pose.hero["UArm" .. L]
		* CFrame.new(0, -0.95, 0)
		* pose.hero["FArm" .. L]
		* Vector3.new(0, -1.2, 0)
end

-- Части копии в осях сцены: имя → место.
local function solve(hero: Hero, pose: any, at: { [string]: CFrame })
	at.LowerTorso = pose.hips * hero.hips
	for _, bone in hero.bones do
		local turn = if bone.turn then pose.hero[bone.turn] else nil
		at[bone.part.Name] = at[bone.from] * bone.a * (turn or CFrame.identity) * bone.b
	end
	-- ступни — на пол: у пола — вровень с подошвой клипа, в воздухе поправки нет
	local clip = clipSole(pose)
	local k = 1 - smooth((clip - GROUND[1]) / (GROUND[2] - GROUND[1]))
	if k > 0 then
		local low = math.huge
		for _, foot in hero.feet do
			low = math.min(low, lowest(at[foot.name], foot.half))
		end
		local shift = CFrame.new(0, (clip - low) * k, 0)
		for name, cf in at do
			at[name] = shift * cf
		end
	end
end

-- На сколько настоящая ладонь дальше ладони клипа.
local function handShift(hero: Hero, t: number, pose: any, at: { [string]: CFrame }): Vector3
	if t > TOSS[1] and t < TOSS[2] then
		t = TOSS[1]
		pose = Clip.Pose(t)
		at = {}
		solve(hero, pose, at)
	end
	local right = at.RightHand.Position - clipPalm(pose, "R")
	local two = 0
	for _, w in HANDS do
		two = math.max(two, window(t, w[1], w[2]))
	end
	if two <= 0 then
		return right
	end
	return right:Lerp((right + at.LeftHand.Position - clipPalm(pose, "L")) / 2, two)
end

-- Поза копии в миг t: ставит части (место сцены — feet) и отдаёт поправку места Ловибума.
function BossFightHero.Step(hero: Hero, t: number, pose: any, feet: Vector3): Vector3
	local at = hero.at
	solve(hero, pose, at)
	local origin = CFrame.new(feet)
	local n = 1
	hero.parts[1], hero.frames[1] = hero.root, origin * at.LowerTorso
	for _, bone in hero.bones do
		n += 1
		hero.parts[n], hero.frames[n] = bone.part, origin * at[bone.part.Name]
	end
	for _, extra in hero.extras do
		n += 1
		hero.parts[n], hero.frames[n] = extra.part, origin * at[extra.from] * extra.at
	end
	workspace:BulkMoveTo(hero.parts, hero.frames, Enum.BulkMoveMode.FireCFrameChanged)
	return handShift(hero, t, pose, at)
end

-- Место части копии (имя R15) в осях сцены — после Step.
function BossFightHero.Where(hero: Hero, name: string): CFrame
	return hero.at[name] or hero.at.LowerTorso
end

-- Настоящий персонаж не виден у себя: каждые RECHECK с — и то, что догрузилось.
function BossFightHero.Veil(hero: Hero, now: number)
	if now < hero.checkAt then
		return
	end
	hero.checkAt = now + RECHECK
	for _, d in hero.real:GetDescendants() do
		if (d:IsA("BasePart") or d:IsA("Decal")) and (d :: any).LocalTransparencyModifier < 1 then
			if hero.faded[d] == nil then
				hero.faded[d] = (d :: any).LocalTransparencyModifier
			end
			(d :: any).LocalTransparencyModifier = 1
		end
	end
end

function BossFightHero.Clear(hero: Hero)
	hero.model:Destroy()
	for d, was in hero.faded do
		(d :: any).LocalTransparencyModifier = was
	end
	table.clear(hero.faded)
end

return BossFightHero
