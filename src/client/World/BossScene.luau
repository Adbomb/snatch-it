--!strict
-- Новая сцена поимки босса «Гроза босса» (D138, docs/BOSS_SCENE_PLAN.md), пробная — только Junkyard Dog: гигантский пёс
-- прыгает из грозы, рычит, упирается, носится, пойман в прыжке и втягивается в Ловибум. Показ у бросающего: исход решил
-- сервер, метки и длина — те же, что у прежней сцены (Shared/CaptureScene).
-- Всё считается от времени сцены s.t (место, поза, камера, гроза, лучи), без TweenService, os.clock и накопления по
-- кадрам: любой миг можно остановить и снять. Разовые дела (звук, надписи) — список EVENTS: каждое один раз, когда
-- время до него дошло.
-- Пса ведёт прямая кинематика: части закреплены и ставятся каждый кадр по Shared/BossSceneMotion — корень и суставы
-- меняются в один кадр (Motor6D отстал бы от корня на кадр, на склейках это видно).
-- Когда сцена включена — Wanted (Config/Throw, Show.BossScene): пока владелец не принял, только в Studio;
-- workspace.BossSceneOld = true — старая; workspace.BossSceneBare = true — новая без эффектов (листы движения).
-- Функции показа (звук, надписи, руки, Ловибум) даёт ThrowController таблицей Api: в нём нет места новым именам.
-- Зависит от Shared/BossSceneMotion, Config/BossLooks, Config/BossScene, Config/Throw, World/BossSceneFx (плиты, обломки, молния,
-- рисованный удар), World/CaptureFx (луч), World/CaptureVfx,
-- Controllers/ZoneAtmosphereController (гроза — он один хозяин света).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local BossLooks = require(Shared:WaitForChild("Config"):WaitForChild("BossLooks"))
local Config = require(Shared:WaitForChild("Config"):WaitForChild("BossScene"))
local FlightPath = require(Shared:WaitForChild("FlightPath"))
local Motion = require(Shared:WaitForChild("BossSceneMotion"))
local Throw = require(Shared:WaitForChild("Config"):WaitForChild("Throw"))
local VfxConfig = require(Shared:WaitForChild("Config"):WaitForChild("CaptureVfx"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local BossSceneFx = require(Client:WaitForChild("World"):WaitForChild("BossSceneFx"))
local CaptureFx = require(Client:WaitForChild("World"):WaitForChild("CaptureFx"))
local CaptureVfx = require(Client:WaitForChild("World"):WaitForChild("CaptureVfx"))
local ZoneAtmosphere = require(Client:WaitForChild("Controllers"):WaitForChild("ZoneAtmosphereController"))

local Show = Throw.Show
local MARKS = Motion.Marks
local AMBER = UITokens.Throw.BossGlow
local BLACK = Color3.new(0, 0, 0)

local BossScene = {}

export type Api = {
	folder: Folder, -- временные детали показа: снимаются вместе с показом
	model: Model, -- копия босса (ThrowController.makeBoss)
	character: Model?,
	root: BasePart?, -- корень игрока
	pose: any, -- World/FlightPose
	feet: Vector3, -- ступни игрока
	body: number, -- рост аватара к обычному
	ballColor: Color3,
	beamTexture: any,
	core: () -> Vector3, -- центр Ловибума в ладонях
	ball: (cf: CFrame, open: number, glow: number) -> (),
	pop: () -> (), -- босс внутри: хлопок
	wobble: (after: number) -> number, -- качания и щелчок, наклон
	sound: (key: string) -> (),
	soundLater: (key: string, steps: number) -> (), -- позже на steps × CaptureShow.Stagger
	startLoop: (key: string) -> (),
	rumble: (on: boolean) -> (),
	title: (final: boolean) -> (), -- «ZONE BOSS», имя, «1 in …»
	clearTitle: () -> (),
	music: () -> (), -- музыка лобби
	later: (step: (number) -> boolean) -> (), -- отдать шаг эффекта показу: зовёт сам, пока не вернёт false
	group: SoundGroup, -- звуки показа
	grade: any, -- World/CaptureGrade
	cues: any, -- World/CaptureCues
	hud: any, -- UI/ThrowHud
}

type Piece = { part: BasePart, joint: string, offset: CFrame, size: Vector3 }
type State = {
	api: Api,
	k: number, -- множитель точек (большой аватар)
	feet: Vector3,
	stand: Vector3, -- корень игрока
	facing: Vector3, -- куда смотрел до сцены
	pieces: { Piece },
	eyes: {
		{
			part: BasePart,
			glow: ImageLabel?,
			joint: string,
			offset: CFrame,
			size: Vector3,
			cheek: CFrame, -- место и размер на рисованном ударе
			slit: Vector3,
		}
	},
	outline: Highlight,
	shadow: BasePart,
	shadowDecal: Decal,
	beams: { CaptureFx.Beam },
	cracks: any,
	event: number, -- следующее дело EVENTS
	slowed: boolean,
	fx: BossSceneFx.Handle?, -- nil — не собрались или упали: сцена идёт без них
}

local state: State? = nil

-- Включена ли новая сцена для босса зоны boss.
function BossScene.Wanted(boss: number): boolean
	local cfg = Show.BossScene
	if not cfg.Bosses[boss] or BossLooks.IsNew(boss) then
		return false -- движения этой сцены — под прежнее тело (D142)
	end
	if RunService:IsStudio() then
		return workspace:GetAttribute("BossSceneOld") ~= true
	end
	return cfg.Live
end

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

-- Точка сцены (k = 1, от ступней) → мир.
local function world(st: State, p: Vector3): Vector3
	return st.feet + p * st.k
end

local function placed(st: State, cf: CFrame): CFrame
	return cf.Rotation + world(st, cf.Position)
end

local HIDDEN = CFrame.new(0, -300, 0) -- выше границы, за которой Roblox удаляет детали

-- ── подготовка: всё создаётся до первого действия и прячется ───────────────────────────────────────────────────────
-- Разобрать пса на части: масштаб, суставы и сварки сняты, части закреплены и спрятаны под картой. Модель после этого без
-- суставов — звать на своей копии. Зовёт и бой D139 (World/BossFight).
function BossScene.TakeDog(model: Model, scale: number): { Piece }
	model:ScaleTo(scale)
	local pieces = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and d.Part1 then
			table.insert(pieces, { part = d.Part1, joint = d.Name, offset = d.C1:Inverse(), size = d.Part1.Size })
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CFrame = HIDDEN
		end
	end
	return pieces
end

local function makeEyes(api: Api, k: number): any
	local E = Config.Dog.Eyes
	local scale = Motion.Scale * k
	local out = {}
	for _, side in { 1, -1 } do
		local part = Instance.new("Part")
		part.Name = "BossEye"
		part.Material = Enum.Material.Neon
		part.Color = AMBER
		ghost(part)
		part.CFrame = HIDDEN
		part.Parent = api.folder
		local glow: ImageLabel? = nil
		if CaptureVfx.Has("Glow") then
			local board = Instance.new("BillboardGui")
			board.LightInfluence = 0
			board.Size = UDim2.fromScale(E.Glow * scale, E.Glow * scale)
			board.Parent = part
			local image = Instance.new("ImageLabel")
			image.BackgroundTransparency = 1
			image.Size = UDim2.fromScale(1, 1)
			image.Image = CaptureVfx.Texture("Glow") :: string
			image.ImageColor3 = AMBER
			image.Parent = board
			glow = image
		end
		table.insert(out, {
			part = part,
			glow = glow,
			joint = "Head",
			offset = CFrame.new(Vector3.new(E.At[1] * side, E.At[3], E.At[2]) * scale)
				* CFrame.Angles(0, 0, math.rad(E.Turn * side)),
			size = Vector3.new(E.Size[1], E.Size[2], E.Size[3]) * scale,
			cheek = CFrame.new(Vector3.new(E.Side.At[1] * side, E.Side.At[3], E.Side.At[2]) * scale)
				* CFrame.Angles(math.rad(E.Side.Slant), 0, 0),
			slit = Vector3.new(E.Side.Size[1], E.Side.Size[2], E.Side.Size[3]) * scale,
		})
	end
	return out
end

-- Мягкая тень под псом: белое свечение набора, окрашенное в чёрный.
local function makeShadow(api: Api): (BasePart, Decal)
	local part = Instance.new("Part")
	part.Name = "BossShadow"
	part.Transparency = 1
	ghost(part)
	part.CFrame = HIDDEN
	part.Parent = api.folder
	local decal = Instance.new("Decal")
	decal.Texture = CaptureVfx.Texture("Glow") or ""
	decal.Color3 = BLACK
	decal.Face = Enum.NormalId.Top
	decal.Parent = part
	return part, decal
end

function BossScene.Begin(api: Api)
	BossScene.Clear()
	local k = math.clamp(api.body, Config.Body.Min, Config.Body.Max)
	Motion.Fit(k)
	local pieces = BossScene.TakeDog(api.model, Motion.Scale * k)
	local outline = Instance.new("Highlight")
	outline.Name = "BossOutline"
	outline.FillColor = BLACK
	outline.FillTransparency = 1
	outline.OutlineColor = BLACK
	outline.DepthMode = Enum.HighlightDepthMode.Occluded
	outline.Adornee = api.model
	outline.Parent = api.folder
	local shadow, decal = makeShadow(api)
	local beams = {}
	for _ = 1, #Config.Beams.Aim do
		local beam = CaptureFx.Beam(api.folder, api.ballColor, api.beamTexture)
		beam:Hide()
		table.insert(beams, beam)
	end
	local root = api.root
	state = {
		api = api,
		k = k,
		feet = api.feet,
		stand = if root then root.Position else api.feet,
		facing = if root then root.CFrame.LookVector else -Vector3.zAxis,
		pieces = pieces,
		eyes = makeEyes(api, k),
		outline = outline,
		shadow = shadow,
		shadowDecal = decal,
		beams = beams,
		cracks = if CaptureVfx.Has("Cracks") then CaptureVfx.Cracks(api.folder, Color3.fromRGB(255, 240, 170)) else nil,
		event = 1,
		slowed = false,
		fx = nil,
	}
	local bare = RunService:IsStudio() and workspace:GetAttribute("BossSceneBare") == true
	local built, fx = pcall(if bare then function() end else BossSceneFx.New, {
		folder = api.folder,
		feet = api.feet,
		k = k,
		low = CaptureVfx.Low(),
		grade = api.grade,
		hud = api.hud,
		color = AMBER,
		character = api.character,
		outline = outline,
		group = api.group,
		later = api.later,
	})
	if built then
		(state :: State).fx = fx
	else
		warn("[BossScene] эффекты не собрались: " .. tostring(fx))
	end
	api.grade.Begin("Boss", AMBER, "BossStorm")
	CaptureVfx.Focus(nil)
	api.hud.BossSide(true)
end

-- Обрыв или конец: свет зоны, надписи — на место (временные детали снимает хозяин показа). Можно звать всегда.
function BossScene.Clear()
	local st = state
	state = nil
	ZoneAtmosphere.Storm(0)
	if st then
		st.api.hud.BossSide(false)
		if st.fx then
			st.fx:Destroy()
		end
	end
end

-- ── разовые дела ───────────────────────────────────────────────────────────────────────────────────────────────────
-- Прежние вызовы звука — на прежних метках: удары играет дорожка ShowBoss, вызовы пишут журнал синхрона.
type Event = { at: number, run: (State) -> () }

local function snapped(st: State) -- луч лопнул
	local api = st.api
	api.grade.Flash("Break") -- нет в плане вспышек — слабый импульс
	api.sound("BeamSnap")
	api.soundLater("Crack", 1)
	api.soundLater("Roar", 2)
	if st.cracks then
		st.cracks:Add(2)
	end
end

local HUD = Config.Hud
local EVENTS: { Event } = {
	{
		at = 0,
		run = function(st)
			st.api.rumble(true)
		end,
	},
	{
		at = 0.3,
		run = function(st)
			st.api.sound("Heartbeat")
		end,
	},
	{
		at = HUD.Banner[1],
		run = function(st)
			st.api.hud.Banner(true, UITokens.Throw.Boss)
		end,
	},
	{
		at = 1.7,
		run = function(st)
			st.api.sound("Heartbeat")
		end,
	},
	{
		at = HUD.Banner[2],
		run = function(st)
			st.api.hud.Banner(false)
		end,
	},
	{
		at = MARKS.Thud,
		run = function(st)
			st.api.sound("Land")
			st.api.soundLater("StingBoss", 2)
			st.api.rumble(false)
		end,
	},
	{
		at = MARKS.Thud + 0.18,
		run = function(st)
			st.api.sound("Roar")
		end,
	},
	{
		at = HUD.Title[1],
		run = function(st)
			st.api.title(false)
		end,
	},
	{
		at = MARKS.Fight,
		run = function(st)
			st.api.startLoop("Beam")
		end,
	},
	{
		at = HUD.Title[2],
		run = function(st)
			st.api.clearTitle()
		end,
	},
	{ at = Config.Break[1], run = snapped },
	{ at = Config.Break[2], run = snapped },
	{
		at = MARKS.Try3,
		run = function(st)
			st.api.sound("Crack")
			if st.cracks then
				st.cracks:Add(4)
			end
		end,
	},
	{
		at = MARKS.Yank,
		run = function(st)
			st.api.sound("Yank")
		end,
	},
	{
		at = MARKS.Caught,
		run = function(st)
			local api = st.api
			api.pop()
			if st.cracks then
				st.cracks:Destroy()
				st.cracks = nil
			end
			api.grade.Flash("Caught") -- нет в плане — импульс, белого экрана нет
			api.hud.Caught(true)
			api.soundLater("StingCaught", 1)
			api.cues.Mark("Caught")
		end,
	},
}

-- ── каждый кадр ────────────────────────────────────────────────────────────────────────────────────────────────────
-- Тело пса: joints — точки вращения (k = 1), size — множитель размера; stretch — вытянуть вдоль along вокруг centre.
local function placeDog(st: State, dog: Motion.Dog, joints: { [string]: CFrame })
	local parts, cfs = {}, {}
	local stretch, along, centre = 1, Vector3.zAxis, Vector3.zero
	if dog.fly then
		-- влёт: вытягивает вдоль пути к Ловибуму
		centre = joints.Torso.Position
		local to = (st.api.core() - st.feet) / st.k - centre
		along = if to.Magnitude > 0.1 then to.Unit else along
		stretch = 1 + Config.Dog.Drawn.Fly.Stretch * math.sin(math.pi * math.min(1, dog.fly * 0.8 + 0.1))
	end
	local side = 1 / math.sqrt(stretch)
	for _, piece in st.pieces do
		local cf = joints[piece.joint] :: CFrame?
		if cf then
			local offset = piece.offset
			local whole = placed(st, cf) * (offset.Rotation + offset.Position * dog.size)
			local size = piece.size * dog.size
			if stretch ~= 1 then
				local from = world(st, centre)
				local d = whole.Position - from
				local forward = along * d:Dot(along)
				whole = whole.Rotation + from + forward * stretch + (d - forward) * side
				local function long(axis: Vector3): number
					local c = math.abs(axis:Dot(along))
					return side + (stretch - side) * c * c
				end
				size *= Vector3.new(long(whole.XVector), long(whole.YVector), long(whole.ZVector))
			end
			if (piece.part.Size - size).Magnitude > 1e-3 then
				piece.part.Size = size
			end
			table.insert(parts, piece.part)
			table.insert(cfs, whole)
		end
	end
	workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
end

local function hideDog(st: State)
	for _, piece in st.pieces do
		piece.part.CFrame = HIDDEN
	end
end

local function stepEyes(st: State, dog: Motion.Dog, joints: { [string]: CFrame }, on: number, side: boolean)
	for _, eye in st.eyes do
		local offset, size = if side then eye.cheek else eye.offset, if side then eye.slit else eye.size
		if on <= 0.01 then
			eye.part.CFrame = HIDDEN
		else
			eye.part.Size = size * dog.size * Vector3.new(1, math.max(0.1, math.min(1, on)), 1)
			eye.part.CFrame = placed(st, joints[eye.joint]) * (offset.Rotation + offset.Position * dog.size)
			if eye.glow then
				eye.glow.ImageTransparency = 1 - 0.55 * math.min(1, on)
			end
		end
	end
end

local function stepShadow(st: State, t: number, seen: boolean)
	local D = Config.Dog.Shadow
	if not seen or t >= Config.Dog.Drawn.At then
		st.shadow.CFrame = HIDDEN
		return
	end
	local at, high = Motion.Under(t)
	local far = math.clamp(high / D.High, 0, 1)
	local wide = D.Near[1] + (D.Far[1] - D.Near[1]) * far
	local long = D.Near[2] + (D.Far[2] - D.Near[2]) * far
	local yaw = Motion.Dog(t, Vector3.zero).root.Rotation
	st.shadow.Size = Vector3.new(wide * st.k, 0.05, long * st.k)
	st.shadow.CFrame = yaw + world(st, at) + Vector3.new(0, D.Lift, 0)
	st.shadowDecal.Transparency = 1 - (D.Dark + (D.Pale - D.Dark) * far)
end

local function stepBeams(st: State, t: number, dog: Motion.Dog?, joints: { [string]: CFrame }?)
	local count, width, reach = 0, 0, 0
	for _, b in Config.Beams.List do
		if t >= b[1] and t < b[2] then
			count, width = b[3], b[4]
			reach = math.clamp((t - b[1]) / Config.Beams.Reach, 0.05, 1)
		end
	end
	local core = st.api.core()
	for i, beam in st.beams do
		if i <= count and dog and joints then
			local aim = world(st, Motion.Aim(joints, dog.size, if dog.fly then 1 else i))
			beam:Set(core, core:Lerp(aim, reach), width * st.k, 0, t)
		else
			beam:Hide()
		end
	end
end

local function stepPlayer(st: State, t: number)
	local api = st.api
	if api.pose then
		api.pose:Act(Motion.Value("Shield", t), Motion.Value("Raise", t), Motion.Value("Crouch", t))
	end
	local root = api.root
	if root and root.Parent then
		root.CFrame = CFrame.lookAt(st.stand, st.stand + Motion.Facing(t, st.facing))
		root.AssemblyLinearVelocity = Vector3.zero
		root.AssemblyAngularVelocity = Vector3.zero
	end
end

local function stepBall(st: State, s: any, t: number)
	local tilt, hop = 0, 0
	local open, glow = Motion.Value("Open", t), Motion.Value("Glow", t)
	if s.popped then
		local after = t - s.poppedAt
		tilt = st.api.wobble(after)
		hop = math.abs(math.sin(math.min(1, after / 0.35) * math.pi)) * 0.6
		open, glow = 0, 0
	end
	-- отдача лопнувшего луча — к игроку
	local back = -Motion.Facing(t, st.facing) * Motion.Value("Knock", t)
	local cf = CFrame.new(s.rest + Vector3.new(0, hop, 0) + back) * CFrame.Angles(0, math.pi, tilt)
	st.api.ball(cf, open, glow)
	if st.cracks then
		local centre, cam = st.api.core(), workspace.CurrentCamera.CFrame.Position
		st.cracks:Place(CFrame.lookAt(centre, centre * 2 - cam), s.half, 0.4 + 0.6 * glow)
	end
end

local function stepCamera(st: State, t: number)
	local camera = workspace.CurrentCamera
	local eye, look, fov, roll = Motion.Camera(t)
	local from, to = world(st, eye), world(st, look)
	local edge = FlightPath.Edge()
	if edge then -- у начала трассы камера не заходит в обрыв
		from = Vector3.new(from.X, from.Y, math.min(from.Z, edge.z0 - Config.Room.Back))
	end
	local calm = st.api.grade.ShakeScale()
	local x, y, turn = Motion.Shake(t)
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.lookAt(from, to)
		* CFrame.Angles(0, 0, math.rad(roll + turn * calm))
		* CFrame.new(x * calm, y * calm, 0)
		* st.api.grade.ShakeCFrame()
	camera.Focus = CFrame.new(to)
	camera.FieldOfView = fov
end

-- Эффекты: скачок яркости мира, доля дымки, идёт ли рисованный удар. Ошибка в них сцену не роняет.
local function stepFx(st: State, t: number): (number, number)
	local fx = st.fx
	if not fx then
		return 0, 1
	end
	local ok, light, air = pcall(fx.Step, fx, t, st.api.core(), workspace.CurrentCamera.CFrame)
	if ok then
		return light, air
	end
	warn("[BossScene] эффекты сняты: " .. tostring(light))
	st.fx = nil
	pcall(fx.Destroy, fx)
	return 0, 1
end

-- Рисованный удар запрещён («меньше вспышек», бюджет вспышек): пёс держит первую позу и к влёту подтягивается к её
-- последнему кадру.
local function heldDog(t: number, target: Vector3): Motion.Dog
	local P = Config.Dog.Drawn
	local from = Motion.Dog(P.At, target)
	local to = Motion.Dog(P.Fly.From - 1e-3, target)
	local k = math.clamp((t - (P.Fly.From - P.Step)) / P.Step, 0, 1)
	from.root = from.root:Lerp(to.root, k * k)
	from.size += (to.size - from.size) * k * k
	return from
end

-- Шаг сцены: s — запись сцены ThrowController (t, rest, half — радиус Ловибума, popped, poppedAt, clicked). true —
-- сцена кончилась.
function BossScene.Step(s: any): boolean
	local st = state
	if not st then
		return true
	end
	local t: number = s.t
	local api = st.api
	while EVENTS[st.event] and t >= EVENTS[st.event].at do
		local event = EVENTS[st.event]
		st.event += 1 -- до дела: ошибка в нём не повторится каждый кадр
		event.run(st)
	end
	if not st.slowed and t >= MARKS.Hold then
		st.slowed = true
		api.grade.Slow(VfxConfig.Grade.BossStorm.SlowScale, Show.Scene.Tiers.Boss.Slow.Time)
	end

	stepPlayer(st, t)
	stepBall(st, s, t)
	stepCamera(st, t)
	local light, air = stepFx(st, t)
	local P = Config.Dog.Drawn
	local flat = t >= P.At and t < P.Fly.From -- три картинки: рисованные или поза с контуром
	local drawn = flat and st.fx ~= nil and st.fx:Drawn()

	-- пёс
	local seen = t >= Config.Dog.Seen and t < MARKS.Caught and not s.popped
	local dog: Motion.Dog? = nil
	local joints: { [string]: CFrame }? = nil
	if seen then
		local target = (api.core() - st.feet) / st.k
		local d = if flat and not drawn then heldDog(t, target) else Motion.Dog(t, target)
		local j = Motion.Joints(d)
		placeDog(st, d, j)
		stepEyes(st, d, j, if flat and not drawn then 0 else Motion.Value("Eyes", t), drawn)
		dog, joints = d, j
		local fill = if flat and not drawn then 0 else Motion.Value("Fill", t)
		st.outline.FillTransparency = 1 - fill
	else
		if not s.popped then
			hideDog(st)
		end
		for _, eye in st.eyes do
			eye.part.CFrame = HIDDEN
		end
	end
	stepShadow(st, t, seen)
	stepBeams(st, t, if drawn then nil else dog, joints)

	local storm = Motion.Storm(t)
	ZoneAtmosphere.Storm(storm, light, air)
	api.grade.Mood(if drawn then 0 else storm)

	-- карточка: после щелчка
	if s.clicked and not s.final then
		s.final = true
		s.finalAt = t
		api.hud.Caught(false)
		api.title(true)
		if not api.cues.Holding() then
			api.music()
		end
	end
	if s.final and t - s.finalAt >= Show.BossAct.Card and not api.cues.Holding() then
		api.music()
		return true
	end
	return false
end

return BossScene
