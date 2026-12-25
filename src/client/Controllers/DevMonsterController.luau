-- Пробные монстры D107 (только Studio с GameConfig.DevMode; их ставит DevTools «Monster», Server/Util/DevMonsters).
-- Стоит (Walk = false) — как на постаменте двора: клип «Покой» вида (Config/CreatureRigs, CreatureAnim) с дыханием,
-- моргание и живинки D114 (Shared/CreatureLife; веки — Rigs[лицо].Lids). Атрибут workspace.DevLifeMax = 0 — без живости.
-- Идёт (Walk = true) — простая проверочная походка по скелету Config/DevMonsters: каждая часть поворачивается вокруг своей
-- точки в пределах сустава, корень идёт по дорожке (два прямых участка и два разворота) вокруг Home, глаза моргают. Цель
-- походки — увидеть, что двигаются все части и что в ходьбе и повороте нет щелей; это не анимация игры. Оси скелета:
-- лицо +Z, левый бок +X. Атрибуты модели: Rig, Home, Walk, Phase. Числа — GameConfig.DevMonster.
-- Config/DevMonsters (221 КБ) грузится в Init и только в Studio: у игроков его нет (D127).
-- Зависит от Config/DevMonsters, Config/CreatureRigs, Config/GameConfig, Shared/CreatureAnim, Shared/CreatureLife.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local CreatureAnim = require(Shared:WaitForChild("CreatureAnim"))
local CreatureLife = require(Shared:WaitForChild("CreatureLife"))
local CreatureRigs = require(Config:WaitForChild("CreatureRigs")) :: any
local GameConfig = require(Config:WaitForChild("GameConfig"))

local Monsters: any = nil -- Config/DevMonsters: ставит Init

local S = GameConfig.DevMonster
local G = S.Gait
local TAU = 2 * math.pi

local DevMonsterController = {}

type Entry = {
	root: BasePart,
	rig: any,
	motors: { [string]: Motor6D },
	lap: number,
	home: CFrame,
	phase: number,
	seed: number,
	anim: any?, -- скелет вида в игре (с клипами) — покой, как на постаменте
	gait: CreatureAnim.Gait?,
	life: CreatureLife.Life?,
	out: { [string]: CFrame },
}
local tracked: { [Model]: Entry } = {}
local count = 0 -- зерно особи: у каждой своё, чтобы моргали не в такт

-- Ноги, которые шагают первыми (остальные — в противофазе): диагональ у четвероногих, тройка через одну у краба;
-- у двуногих (ThighL, ShinL) — левая.
local FIRST = { Quad = { FL = true, BR = true }, Crab = { FL = true, MR = true, BL = true } }

local function legPhase(name: string): number
	local crab = string.find(name, "^Femur") or string.find(name, "^Tibia")
	local first = if crab then FIRST.Crab else FIRST.Quad
	local leg = string.sub(name, -2)
	if not string.find(leg, "^[FMB][LR]$") then
		return if string.sub(leg, -1) == "L" then 0 else math.pi
	end
	return if first[leg] then 0 else math.pi
end

-- Поворот части name в шаге p (радианы цикла), t — время, walk — 0 (стоит) … 1 (идёт).
local function pose(name: string, spec: any, p: number, t: number, walk: number): CFrame
	local side = if spec.pivot.X < 0 then -1 else 1
	local rad = math.rad
	if name == "Perch" or spec.limit == "ankle" then
		return CFrame.identity -- постамент горгульи стоит, стопа идёт за голенью
	elseif name == "Jaw" then
		return CFrame.Angles(rad(G.Jaw) * math.max(0, math.sin(t * G.JawRate)), 0, 0)
	elseif string.find(name, "^Femur") then
		local q = p + legPhase(name)
		local lift = math.max(0, math.cos(q)) * walk
		return CFrame.Angles(0, -side * rad(G.CrabSwing) * math.sin(q) * walk, 0)
			* CFrame.Angles(0, 0, side * rad(G.CrabLift) * lift)
	elseif string.find(name, "^Tibia") then
		local lift = math.max(0, math.cos(p + legPhase(name))) * walk
		return CFrame.Angles(0, 0, -side * rad(G.CrabKnee) * lift)
	elseif string.find(name, "^Arm") or string.find(name, "^Claw") then
		local a = rad(if string.find(name, "^Arm") then G.Arm else G.Claw)
		-- Наружу — на весь размах, внутрь — на G.ClawIn: дальше клешни краба сходятся и входят друг в друга.
		local swing = math.sin(t * G.ClawRate)
		return CFrame.Angles(a * math.sin(t * G.ClawRate + side), side * a * math.max(swing, G.ClawIn * swing), 0)
	elseif spec.limit == "hip" then
		return CFrame.Angles(-rad(G.Hip) * math.sin(p + legPhase(name)) * walk, 0, 0)
	elseif spec.limit == "knee" then
		local lift = math.max(0, math.cos(p + legPhase(name))) * walk
		return CFrame.Angles((if spec.bend == "forward" then -1 else 1) * rad(G.Knee) * lift, 0, 0)
	elseif spec.role == "body" then
		return CFrame.new(0, G.Bob * math.abs(math.sin(p)) * walk, 0)
			* CFrame.Angles(0, 0, rad(G.Body) * math.sin(p) * walk)
	elseif spec.role == "head" then
		return CFrame.Angles(rad(G.Head) * 0.4 * math.sin(2 * p), rad(G.Head) * math.sin(t * G.HeadRate), 0)
	elseif spec.role == "tail" then
		return CFrame.Angles(0, rad(G.Tail) * math.sin(p), 0)
	elseif spec.role == "wing" then
		return CFrame.Angles(0, 0, side * rad(G.Wing) * math.sin(t * G.WingRate))
	elseif string.find(name, "^Lamp") then
		return CFrame.Angles(rad(G.Lamp) * math.sin(t * G.LampRate), 0, rad(G.Lamp) * math.sin(t * G.LampRate * 0.7))
	end
	return CFrame.Angles(rad(G.Sway) * math.sin(p * 0.5), 0, rad(G.Sway) * math.sin(p))
end

-- Точка дорожки: d стадов от начала; прямой участок, разворот по полукругу, обратно.
local function track(home: CFrame, d: number): CFrame
	local line, r = S.Line, S.Radius
	local arc = math.pi * r
	d %= 2 * (line + arc)
	local back = d >= line + arc
	if back then
		d -= line + arc
	end
	local cf
	if d < line then
		cf = CFrame.new(-r, 0, line / 2 - d) -- лицо корня — −Z
	else
		local a = (d - line) / r
		cf = CFrame.new(0, 0, -line / 2) * CFrame.Angles(0, -a, 0) * CFrame.new(-r, 0, 0)
	end
	return home * (if back then CFrame.Angles(0, math.pi, 0) else CFrame.identity) * cf
end

local function step(dt: number)
	local now = workspace:GetServerTimeNow()
	local t = now % 3600
	local lively = workspace:GetAttribute("DevLifeMax") ~= 0
	for model, e in tracked do
		if not model.Parent then
			tracked[model] = nil
			continue
		end
		local walking = model:GetAttribute("Walk") == true
		local d = t * S.Speed + e.phase * e.lap
		local p = TAU * (if walking then d / S.Stride else 0)
		e.root.CFrame = (if walking then track(e.home, d) else e.home) * CFrame.new(0, e.root.Size.Y / 2, 0)
		local out = e.out
		local gait = e.gait
		local scale = e.root:GetAttribute("RigScale") or 1
		if gait and not walking then
			gait.scale = scale
			CreatureAnim.StepGait(gait, e.anim, "Calm", false, 0, dt)
			CreatureAnim.Transforms(e.anim, e.seed, now, "Calm", false, out, gait)
		else
			for name in e.motors do
				out[name] = pose(name, e.rig.Parts[name], p, t + e.phase * 10, if walking then 1 else 0)
			end
		end
		local life = e.life
		if life then
			CreatureLife.Step(life, now, dt, lively, lively and not walking, out, scale)
		end
		for name, motor in e.motors do
			local cf = out[name]
			if cf then
				motor.Transform = cf
			end
		end
	end
end

local function add(model: Instance)
	local face = model:GetAttribute("Rig")
	local rig = Monsters.Rigs[face]
	local root = model:WaitForChild("Root", 10)
	if not rig or not root or not model:IsA("Model") then
		return
	end
	-- вид — имя лица без Stern: клипы и живинки у обоих лиц общие, веки — у каждого свои (rig.Lids)
	local species = string.gsub(face, "Stern$", "")
	local anim = CreatureRigs[species]
	count += 1
	local seed = 1009 + count * 7919
	local e: Entry = {
		root = root :: BasePart,
		rig = rig,
		motors = {},
		lap = 2 * (S.Line + math.pi * S.Radius),
		home = model:GetAttribute("Home"),
		phase = model:GetAttribute("Phase") or 0,
		seed = seed,
		anim = if anim and anim.Clips then anim else nil,
		gait = if anim and anim.Clips then CreatureAnim.NewGait(seed) else nil,
		life = CreatureLife.New(species, rig, seed),
		out = {},
	}
	local function adopt(d: Instance)
		if not d:IsA("Motor6D") then
			return
		end
		local lid = e.life ~= nil and CreatureLife.Adopt(e.life, rig, d)
		if not lid and rig.Parts[d.Name] then
			e.motors[d.Name] = d
		end
	end
	for _, d in root:GetDescendants() do
		adopt(d)
	end
	root.DescendantAdded:Connect(adopt)
	tracked[model] = e
end

function DevMonsterController.Init()
	if not RunService:IsStudio() or not GameConfig.DevMode then
		return
	end
	Monsters = require(Config:WaitForChild("DevMonsters"))
	CollectionService:GetInstanceAddedSignal(S.Tag):Connect(add)
	for _, model in CollectionService:GetTagged(S.Tag) do
		task.spawn(add, model)
	end
	RunService.PreSimulation:Connect(step)
end

return DevMonsterController
