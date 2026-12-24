-- Живые существа на клиенте (D55): все клиенты двигают их одинаково — поза существа у босса — функция общего времени
-- сервера и зерна uid (Shared/CreatureMotion), её же сервер считает при броске Ловибума. Сеть не нужна: сервер только
-- пишет атрибуты предмета — Home (место у босса, CFrame низа), Drop (высота места над землёй), CatchMode ("Catch" |
-- "Flee" | "Hidden"), CatchSince, CatchFace, CatchAnchor. У босса клиент ставит корень предмета в позу (локально, у
-- сервера он на месте); части существ из скелета (босс 3) — Transform моторов по ролям (Shared/CreatureAnim).
-- Части, которые смотрят на игрока (стражи сейфа), поворачиваются к камере этого клиента.
-- Экспонат на постаменте (атрибут Slot) — спокойно на месте: только
-- суставы и лёгкое покачивание меша (D55: без перемещения, корень не трогается — презентация и сервер двигают его
-- сами); в руках — «трепыхание». Пойманное (Hidden) спрятано до конца боя.
-- Кого и как часто считать: существ у боссов — ближе Catch.Creature.ViewRadius от камеры, дальше NEAR — через кадр; всех
-- остальных (постамент, крыша, тумба, руки) — на любом расстоянии, пока они в кадре, мелких на экране реже
-- (Shared/InView; владелец 2026-12-24).
-- У ближайших существ у боссов — тонкая светлая обводка (UITokens.CreatureOutline: силуэт не сливается с подушкой);
-- во время своей поимки обводок нет. Highlight на детали обводит только её саму, а блоки существа — дети невидимого
-- корня: на время обводки блоки у этого клиента лежат в модели «Outline» внутри корня (её и обводит Highlight), потом
-- возвращаются в корень — копия экспоната (PresentationController) и сервер видят прежнее устройство.
-- Монстры D78 с клипами (rig.Clips): у каждого своё состояние походки (CreatureAnim.Gait) — клип по режиму и скорости.
-- «Живые монстры» (D114): каждый, кого считаем, дышит (клип покоя), моргает и делает живинки (Shared/CreatureLife); ушёл из
-- кадра — глаза открыты. В руках — прежнее «трепыхание», поверх него моргание и дыхание, без живинок.
-- Капсула под завесой (атрибут Veiled, ThrowService: показ у бросавшего ещё идёт) не оживает: сервер сделал её детали
-- прозрачными, а веко при моргании красит клиент — оно одно и было бы видно.
-- Монстр для показа (атрибут LifeSeed вместо ItemUid, Util/DevRoof, только Studio) — такой же живой, но не предмет игры.
-- Зависит от Shared/CreatureMotion, Shared/CreatureAnim, Shared/CreatureLife, Shared/InView, Config/Items,
-- Shared/BossClips, Config/CreatureRigs, Config/GameConfig, Config/UITokens, Util/LifeMeter.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local BossClips = require(Shared:WaitForChild("BossClips"))
local CreatureAnim = require(Shared:WaitForChild("CreatureAnim"))
local CreatureLife = require(Shared:WaitForChild("CreatureLife"))
local CreatureMotion = require(Shared:WaitForChild("CreatureMotion"))
local CreatureRigs = require(Config:WaitForChild("CreatureRigs"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local InView = require(Shared:WaitForChild("InView"))
local Items = require(Config:WaitForChild("Items"))
local UITokens = require(Config:WaitForChild("UITokens"))
local LifeMeter = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("LifeMeter"))

local C = GameConfig.Catch.Creature
local OUTLINE = UITokens.CreatureOutline
local NEAR = 60 -- существо у босса ближе — каждый кадр, дальше — через кадр

local CreatureController = {}

type Entry = {
	root: BasePart,
	itemId: string,
	seed: number,
	rig: any?,
	motors: { [string]: Motor6D },
	out: { [string]: CFrame },
	params: CreatureMotion.Params,
	visualWeld: Weld?,
	visualC0: CFrame?,
	hidden: boolean,
	odd: boolean,
	outline: Highlight?,
	group: Model?, -- модель «Outline» с блоками на время обводки
	added: RBXScriptConnection?, -- дошедшие позже суставы и сварка меша (модель приходит на клиент по частям)
	gait: CreatureAnim.Gait?, -- монстры D78 с клипами: веса и часы клипов (у прочих nil)
	lastAt: number?, -- время прошлого обновления позы (скорость существа для темпа шага и бега)
	lastOffset: Vector3?,
	speed: number,
	life: CreatureLife.Life?, -- моргание и живинки (D114); nil — у вида их нет
	clock: InView.Clock, -- был ли в кадре и когда обновить
}

local tracked: { [BasePart]: Entry } = {}
local frame = 0
local sinceOutline = math.huge

-- Включить или снять обводку существа: Highlight только контуром на меше «Visual» или на модели «Outline», куда на это
-- время переложены блоки корня; снятие возвращает блоки в корень.
local function setOutline(entry: Entry, on: boolean)
	local root = entry.root
	if on and not entry.outline then
		local adornee: Instance
		local visual = root:FindFirstChild("Visual")
		if visual and visual:IsA("BasePart") then
			adornee = visual
		else
			local blocks = {}
			for _, child in root:GetChildren() do
				if child:IsA("BasePart") then
					table.insert(blocks, child)
				end
			end
			local group = Instance.new("Model")
			group.Name = "Outline"
			group.Archivable = false
			group.Parent = root
			for _, b in blocks do
				b.Parent = group
			end
			entry.group = group
			adornee = group
		end
		local h = Instance.new("Highlight")
		h.Name = "Outline"
		h.FillTransparency = 1
		h.OutlineColor = OUTLINE.Color
		h.OutlineTransparency = OUTLINE.Transparency
		h.DepthMode = Enum.HighlightDepthMode.Occluded
		h.Adornee = adornee
		h.Parent = root
		entry.outline = h
	elseif not on and entry.outline then
		entry.outline:Destroy()
		entry.outline = nil
		local group = entry.group
		entry.group = nil
		if group then
			for _, child in group:GetChildren() do
				child.Parent = root
			end
			group:Destroy()
		end
	end
end

-- Обводка у ближайших существ у боссов (не больше OUTLINE.Max в OUTLINE.Distance), кроме спрятанных и во время своей
-- поимки.
local function updateOutlines(eye: Vector3)
	local catching = Players.LocalPlayer:GetAttribute("Catching") ~= nil
	local near: { { entry: Entry, dist: number } } = {}
	if not catching then
		for root, entry in tracked do
			-- чужое учебное существо (TutorialOwner — другой ученик) у меня спрятано: без обводки
			local owner = root:GetAttribute("TutorialOwner")
			local foreign = owner ~= nil and owner ~= Players.LocalPlayer.UserId
			if
				root.Parent
				and root.Anchored
				and typeof(root:GetAttribute("Home")) == "CFrame"
				and not entry.hidden
				and not foreign
			then
				local dist = (root.Position - eye).Magnitude
				if dist < OUTLINE.Distance then
					table.insert(near, { entry = entry, dist = dist })
				end
			end
		end
		table.sort(near, function(a, b)
			return a.dist < b.dist
		end)
	end
	local on: { [Entry]: boolean } = {}
	for i = 1, math.min(#near, OUTLINE.Max) do
		on[near[i].entry] = true
	end
	for _, entry in tracked do
		setOutline(entry, on[entry] == true)
	end
end

-- Монстр больше не считается (вне кадра, далеко, под завесой): глаза открыть — иначе веко застынет полузакрытым.
local function rest(entry: Entry)
	if InView.Leave(entry.clock) and entry.life then
		CreatureLife.Open(entry.life)
	end
end

-- Зерно особи: у предмета — по ItemUid, у монстра для показа — LifeSeed; nil — не монстр.
local function seedOf(root: BasePart): number?
	local uid, show = root:GetAttribute("ItemUid"), root:GetAttribute("LifeSeed")
	if type(uid) == "string" then
		return CreatureMotion.SeedOf(uid)
	end
	return if type(show) == "number" then show else nil
end

-- Клип покоя вида разбирается при первом показе (1–3 мс): виды, которые есть в мире, — заранее, по одному за кадр, чтобы
-- поворот к полным музеям не разбирал все сразу.
local warmed: { [any]: boolean } = {}
local cold: { any } = {}
local function warm(rig: any)
	if warmed[rig] then
		return
	end
	warmed[rig] = true
	table.insert(cold, rig)
	if #cold > 1 then
		return
	end
	task.spawn(function()
		while cold[1] do
			task.wait()
			BossClips.Get(cold[1], "idle")
			table.remove(cold, 1)
		end
	end)
end

local function track(root: BasePart)
	if tracked[root] then
		return
	end
	local itemId = root:GetAttribute("ItemId")
	local def = type(itemId) == "string" and Items[itemId]
	local seed = if def then seedOf(root) else nil
	if not def or not seed then
		return
	end
	local entry: Entry = {
		root = root,
		itemId = itemId,
		seed = seed,
		rig = CreatureRigs[itemId],
		motors = {},
		out = {},
		params = {
			seed = seed,
			radius = CreatureMotion.WanderRadius(def.boss),
			scale = CreatureMotion.ScaleOf(def.size),
			mode = "Wander",
		},
		visualWeld = nil,
		visualC0 = nil,
		hidden = false,
		odd = seed % 2 == 1,
		gait = nil,
		speed = 0,
		life = CreatureLife.New(itemId, CreatureRigs[itemId], seed),
		clock = InView.Clock(seed),
	}
	if entry.rig and entry.rig.Clips then
		entry.gait = CreatureAnim.NewGait(seed)
		warm(entry.rig)
	end
	-- Сустав или сварка меша: модель приходит на клиент по частям, поэтому их собирают и сейчас, и по мере прихода
	-- (иначе у части существ навсегда двигались только ноги — те, что успели дойти к первому кадру).
	local function adopt(d: Instance)
		if entry.rig then
			if d:IsA("Motor6D") then
				local lid = entry.life ~= nil and CreatureLife.Adopt(entry.life, entry.rig, d)
				if not lid then
					entry.motors[d.Name] = d
				end
			end
		elseif not entry.visualWeld and d:IsA("Weld") and d.Parent and d.Parent.Name == "Visual" then
			entry.visualWeld = d
			entry.visualC0 = d.C0
		end
	end
	for _, d in root:GetDescendants() do
		adopt(d)
	end
	entry.added = root.DescendantAdded:Connect(adopt)
	tracked[root] = entry
end

local function setHidden(entry: Entry, hidden: boolean)
	if entry.hidden == hidden then
		return
	end
	entry.hidden = hidden
	for _, d in entry.root:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = if hidden then 1 else 0
		elseif d:IsA("BillboardGui") then
			d.Enabled = not hidden
		end
	end
end

local function attrNumber(root: BasePart, name: string): number?
	local v = root:GetAttribute(name)
	return if type(v) == "number" then v else nil
end

local function step(dt: number)
	frame += 1
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	local now = workspace:GetServerTimeNow()
	sinceOutline += dt
	if sinceOutline >= OUTLINE.Every then
		sinceOutline = 0
		updateOutlines(eye)
	end
	local viewport = camera.ViewportSize
	local view = InView.From(camera.CFrame, camera.FieldOfView, viewport.X / math.max(viewport.Y, 1))
	-- замер в Studio: атрибут DevLifeMax = 0 — никто не моргает
	local lively = not RunService:IsStudio() or workspace:GetAttribute("DevLifeMax") ~= 0
	for root, entry in tracked do
		-- не root.Parent: у предмета из убранной целиком папки родитель остаётся; вернётся в мир — его снова возьмёт
		-- DescendantAdded
		if not root:IsDescendantOf(workspace) then
			if entry.added then
				entry.added:Disconnect()
			end
			tracked[root] = nil
			continue
		end
		local home = root:GetAttribute("Home")
		local atBoss = typeof(home) == "CFrame" and root.Anchored
		local passed: number? -- сколько прошло с прошлого обновления
		if atBoss then
			local dist = (root.Position - eye).Magnitude
			if dist > C.ViewRadius then
				rest(entry)
				continue
			elseif dist > NEAR and (frame % 2 == 0) == entry.odd then
				continue
			end
			entry.clock.seen = true
			passed = dt * (if dist > NEAR then 2 else 1)
		else
			setHidden(entry, false)
			local share = InView.Share(view, root.Position, root.Size)
			if not share or root:GetAttribute("Veiled") then
				rest(entry)
				continue
			end
			passed = InView.Due(entry.clock, dt, share)
		end
		if not passed then
			continue
		end
		LifeMeter.Count("Creatures")
		local mode, moving, dodge = "Wander", false, 0
		if atBoss then
			-- у босса: поза — общая функция (сервер считает так же)
			local p = entry.params
			local catchMode = root:GetAttribute("CatchMode")
			setHidden(entry, catchMode == "Hidden")
			p.mode = if catchMode == "Catch" or catchMode == "Flee" then catchMode else "Wander"
			p.since = attrNumber(root, "CatchSince")
			p.face = attrNumber(root, "CatchFace")
			p.anchor = attrNumber(root, "CatchAnchor")
			p.drop = attrNumber(root, "Drop")
			local pose = CreatureMotion.Pose(p, now)
			root.CFrame = CreatureMotion.WorldCFrame(home, pose) * CFrame.new(0, root.Size.Y / 2, 0)
			mode, moving, dodge = p.mode, pose.moving, pose.dodge
			if entry.gait then
				-- скорость по земле — от прошлого обновления (дальние обновляются через кадр); скачки времени — мимо
				local last, lastAt = entry.lastOffset, entry.lastAt
				local gap = if lastAt then now - lastAt else 0
				if last and gap > 0 and gap < 0.5 then
					local d = pose.offset - last
					entry.speed = Vector3.new(d.X, 0, d.Z).Magnitude / gap
				end
				entry.lastOffset, entry.lastAt = pose.offset, now
			end
		else
			-- на постаменте или для показа
			local placed = root:GetAttribute("Slot") ~= nil or root:GetAttribute("LifeSeed") ~= nil
			mode = if root.Anchored and placed then "Calm" else "Held"
			entry.speed, entry.lastOffset, entry.lastAt = 0, nil, nil
		end
		if entry.rig then
			local gait = entry.gait
			if gait then
				local model = root.Parent
				gait.scale = (if model and model:IsA("Model") then model:GetScale() else 1)
					* (attrNumber(root, "RigScale") or 1)
				-- мини-игра: бег только на рывке уклонения (|dodge| ≈ 1 — рывок и пауза; замах и присед — до 0.5)
				local gaitMoving = if mode == "Catch" then math.abs(dodge) > 0.9 else moving
				CreatureAnim.StepGait(gait, entry.rig, mode, gaitMoving, entry.speed, passed)
			end
			CreatureAnim.Transforms(entry.rig, entry.seed, now, mode, moving, entry.out, gait)
			local life = entry.life
			if life and gait and mode == "Held" then
				CreatureAnim.Breathe(entry.rig, gait, entry.out) -- D114: в руках вырывается и дышит
			end
			if life and (lively or life.blink > 0 or life.move > 0) then
				local still = lively and mode == "Calm" -- в руках живинок нет
				local scale = if gait then gait.scale else 1
				CreatureLife.Step(life, now, passed, lively, still, entry.out, scale)
			end
			for name, cf in entry.out do
				local motor = entry.motors[name]
				if motor then
					motor.Transform = cf
				end
			end
		elseif entry.visualWeld and entry.visualC0 and mode ~= "Wander" and mode ~= "Catch" and mode ~= "Flee" then
			-- меш на постаменте и в руках: покачивание вокруг центра (корень не двигается)
			local p = table.clone(entry.params)
			p.mode = "Calm"
			local pose = CreatureMotion.Pose(p, if mode == "Held" then now * 3 else now)
			entry.visualWeld.C0 = entry.visualC0 * CFrame.Angles(pose.lean, pose.yaw * 0.5, pose.roll)
		end
	end
end

function CreatureController.Init()
	for _, d in workspace:GetDescendants() do
		if d:IsA("BasePart") then
			track(d)
		end
	end
	workspace.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") then
			-- атрибут ItemUid ставится сразу после создания: подождать кадр
			task.defer(function()
				if d.Parent then
					track(d)
				end
			end)
		end
	end)
	RunService.PreSimulation:Connect(LifeMeter.Wrap("Creatures", step))
end

return CreatureController
