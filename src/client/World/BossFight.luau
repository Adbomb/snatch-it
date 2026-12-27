--!strict
-- Бой с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md) — второй акт показа вместо «Грозы босса» (World/BossScene). Играть ли его,
-- решает сервер (поле bossFight в ThrowResult), исход броска тоже решён до показа: здесь только картинка у бросившего.
-- Движения, камера, склейки и время ударов — из клипа (Shared/BossFightClip); дерётся копия персонажа (World/BossFightHero).
-- После комикса (35,273 с) кадр ведёт Shared/BossFightEnd (D140): один план до камеры за спиной игрока у его музея.
-- Всё считается от времени боя s.t: любой миг можно остановить и снять. Эффекты — отдельные модули (Parts): упал один —
-- снят, бой идёт дальше. Begin вернул false или упал — ThrowController ведёт прежний второй акт.
-- Зависит от Shared/BossFightClip, Shared/BossFightEnd, Shared/FlightPath, Shared/BossAnim, Config/BossFightBody (какой пёс), Config/BossFightFx, World/BossScene
-- (TakeDog), World/BossFightHero, World/BossFightDraw, World/BossFightHide, World/CaptureVfx (лёгкая версия),
-- Config/GameConfig (Throw.Show.BossFight.Length), Controllers/ZoneAtmosphereController.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local World = Client:WaitForChild("World")
local BossAnim = require(Shared:WaitForChild("BossAnim"))
local BossFightComic = require(World:WaitForChild("BossFightComic"))
local BossFightDraw = require(World:WaitForChild("BossFightDraw"))
local BossFightFinale = require(World:WaitForChild("BossFightFinale"))
local BossFightHero = require(World:WaitForChild("BossFightHero"))
local BossFightHide = require(World:WaitForChild("BossFightHide"))
local BossFightHits = require(World:WaitForChild("BossFightHits"))
local BossFightPower = require(World:WaitForChild("BossFightPower"))
local BossFightStorm = require(World:WaitForChild("BossFightStorm"))
local BossFightText = require(World:WaitForChild("BossFightText"))
local BossScene = require(World:WaitForChild("BossScene"))
local BossFightEnd = require(Shared:WaitForChild("BossFightEnd"))
local CaptureVfx = require(World:WaitForChild("CaptureVfx"))
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local FlightPath = require(Shared:WaitForChild("FlightPath"))
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local Rig = require(Shared:WaitForChild("Config"):WaitForChild("BossFightBody")).Rig
local ZoneAtmosphere = require(Client:WaitForChild("Controllers"):WaitForChild("ZoneAtmosphereController"))

local BossFight = {}

local MARKS = Clip.Marks
local SCALE = Data.DogScale
local FREE = MARKS.ink[5] -- комикс кончился: дальше — Shared/BossFightEnd
local LENGTH = GameConfig.Throw.Show.BossFight.Length
-- Точка боя не ближе к краю обрыва: камера отъезжает от ступней на 86.5, а в комиксе передняя стена каньона должна остаться за
-- щитом с рисунком (окно до 2.48 : 1), иначе торчит сквозь него.
local BACK = 102
local WIDE = 16 / 9
local MAX_FOV = 120
local SOFT = 0.12 -- «меньше тряски»: камера сглажена за это время, но не через склейку
local HIDDEN = CFrame.new(0, -300, 0)
local OPEN, SHUT = BossAnim.Pose(Rig, "stand"), BossAnim.Pose(Rig, "sleep")

export type Api = {
	folder: Folder, -- временные детали показа: снимаются вместе с показом
	model: Model, -- копия босса (ThrowController.makeBoss)
	character: Model?,
	pose: any,
	feet: Vector3, -- ступни игрока
	ball: (cf: CFrame, open: number, scale: number) -> (), -- низ Ловибума в мире
	light: (range: number, brightness: number) -> (),
	sound: (key: string) -> (),
	track: () -> Sound?, -- дорожка боя (nil — своей нет)
	title: (final: boolean) -> (),
	place: () -> (CFrame?, CFrame?, Vector3?), -- музей игрока, камера за его спиной (когда он уже там), верх крыши — в мире
	leave: (strikeAt: number) -> (), -- экран закрыт тучами: просьба о переносе; strikeAt — удар в крышу, часы сервера
	arrive: () -> (), -- камера ушла к музею: поза и Ловибум показа больше не нужны
	grade: any, -- World/CaptureGrade
	hud: any, -- UI/ThrowHud
}

type Piece = { part: BasePart, joint: string, offset: CFrame, size: Vector3 }

-- Кадр боя: то, что нужно модулям эффектов. Точки — в осях сцены.
export type Frame = {
	t: number, -- время боя
	dt: number,
	was: number, -- время боя в прошлом кадре
	clock: number, -- часы мира
	speed: number, -- их скорость
	pose: any, -- Clip.Pose
	world: { [string]: number }, -- Clip.Fx("World")
	dog: { [string]: CFrame }, -- точки вращения частей пса
	seen: boolean, -- пёс виден
	ball: CFrame, -- низ Ловибума с поправкой на ладонь
	cam: CFrame,
	fov: number,
	now: number, -- настоящее время, с
	ink: number, -- номер рисунка комикса, 0 — не комикс
	flat: boolean, -- бойцы перекрашены, свет ровный
	plain: boolean, -- комикса в этом бою нет («меньше вспышек»)
	final: any, -- конец боя (World/BossFightEnd.At), nil — ещё идёт клип
}

type Part = { Step: (self: any, frame: Frame) -> (), Destroy: (self: any) -> () }

type State = {
	api: Api,
	feet: Vector3,
	low: boolean,
	hero: BossFightHero.Hero,
	dog: Model,
	pieces: { Piece },
	draw: BossFightDraw.Draw,
	parts: { { name: string, part: Part } },
	parts2: { BasePart },
	frames: { CFrame },
	dogShown: boolean,
	now: number,
	size: number,
	plain: boolean?, -- комикс решено не показывать («меньше вспышек»)
	left: boolean?, -- просьба о переносе ушла
	away: boolean?, -- камера у музея, трасса прибрана
}

local state: State? = nil

-- ── пёс ────────────────────────────────────────────────────────────────────────────────────────────────────────────
local function dogJoints(pose: any): { [string]: CFrame }
	local out: { [string]: CFrame } = {}
	for _, name in Rig.Order do
		local info = Rig.Parts[name]
		if not info.parent then
			out[name] = pose.torso
			continue
		end
		local turn = pose.dog[name]
		if not turn then -- веко: в клипе одно число
			turn = (SHUT[name] :: CFrame):Lerp(OPEN[name], 1 - pose.lid)
			turn = turn.Rotation + turn.Position * SCALE * pose.size
		end
		out[name] = out[info.parent]
			* CFrame.new((info.pivot - Rig.Parts[info.parent].pivot) * SCALE * pose.size)
			* turn
	end
	return out
end

-- Модули эффектов: имя → New(контекст).
local PARTS: { { name: string, new: (any) -> Part } } = {
	{ name = "Storm", new = BossFightStorm.New },
	{ name = "Hits", new = BossFightHits.New },
	{ name = "Power", new = BossFightPower.New },
	{ name = "Comic", new = BossFightComic.New },
	{ name = "Finale", new = BossFightFinale.New },
	{ name = "Text", new = BossFightText.New },
}

function BossFight.Preload()
	Clip.Prepare()
	BossFightDraw.Preload()
end

-- Где бой: на оси трассы и не ближе BACK к краю обрыва (k = 1: рост подгоняется у копии).
local function spot(feet: Vector3): Vector3
	local edge = FlightPath.Edge()
	return Vector3.new(0, feet.Y, if edge then math.min(feet.Z, edge.z0 - BACK) else feet.Z)
end

function BossFight.Begin(api: Api): boolean
	BossFight.Clear()
	local character = api.character
	if not character or not character.Parent then
		return false
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.RigType ~= Enum.HumanoidRigType.R15 then
		return false
	end
	local feet = spot(api.feet)
	local low = CaptureVfx.Low()
	-- всё своё — в одной папке: уборка — одним удалением, api.model до конца сборки не тронута
	local folder = Instance.new("Folder")
	folder.Name = "BossFight"
	folder.Parent = api.folder
	local built, made = pcall(function(): State
		local hero = BossFightHero.New(character, folder)
		local clone = api.model:Clone()
		clone.Name = "BossFightDog"
		local pieces = BossScene.TakeDog(clone, SCALE)
		clone.Parent = folder
		local draw = BossFightDraw.New(folder, feet, low)
		return {
			api = api,
			feet = feet,
			low = low,
			hero = hero,
			dog = clone,
			pieces = pieces,
			draw = draw,
			parts = {},
			parts2 = {},
			frames = {},
			dogShown = false,
			now = 0,
			size = 1,
		}
	end)
	if not built then
		folder:Destroy()
		error(made, 0)
	end
	local st = made :: State
	state = st
	for _, part in PARTS do
		local ok, own = pcall(part.new, {
			api = api,
			state = st,
			folder = folder,
			low = low,
			draw = st.draw,
			feet = feet,
			joints = dogJoints,
		})
		if ok then
			table.insert(st.parts, { name = part.name, part = own })
		else
			warn(("[BossFight] %s не собрался: %s"):format(part.name, tostring(own)))
		end
	end
	-- собралось: прежний пёс и настоящий персонаж — с глаз
	api.model.Parent = nil
	BossFightHide.Begin(feet)
	BossFightHero.Veil(st.hero, 0)
	CaptureVfx.Focus(nil)
	api.grade.Begin("Boss", nil, "BossFight")
	return true
end

-- Обрыв, ошибка или конец: своё убрать, спрятанное вернуть. Можно звать всегда.
function BossFight.Clear()
	local st = state
	state = nil
	BossFightHide.Clear()
	ZoneAtmosphere.Storm(0)
	if not st then
		return
	end
	for _, own in st.parts do
		local ok, why = pcall(own.part.Destroy, own.part)
		if not ok then
			warn(("[BossFight] %s: уборка: %s"):format(own.name, tostring(why)))
		end
	end
	BossFightHero.Clear(st.hero)
	local folder = st.dog.Parent
	if folder then
		folder:Destroy()
	end
	if st.api.model.Parent == nil then
		st.api.model:Destroy()
	end
end

-- ── пёс на месте ────────────────────────────────────────────────────────────────────────────────────────────────────
local function placeDog(st: State, joints: { [string]: CFrame }, size: number, seen: boolean)
	if not seen and not st.dogShown then
		return
	end
	local resize = seen and math.abs(size - st.size) > 0.002
	if resize then
		st.size = size
	end
	for i, piece in st.pieces do
		if resize then
			piece.part.Size = piece.size * size
		end
		st.parts2[i] = piece.part
		local at = joints[piece.joint]
		st.frames[i] = if seen and at
			then CFrame.new(st.feet) * at * (piece.offset.Rotation + piece.offset.Position * size)
			else HIDDEN
	end
	st.dogShown = seen
	workspace:BulkMoveTo(st.parts2, st.frames, Enum.BulkMoveMode.FireCFrameChanged)
end

-- ── камера ─────────────────────────────────────────────────────────────────────────────────────────────────────────
-- План, в котором идёт миг t: от склейки до склейки.
local function shot(t: number): (number, number)
	local from, to = 0, FREE
	for _, frame in Data.Cuts do
		local at = frame / Data.Fps
		if at <= t + 1e-4 then
			from = at
		else
			to = at
			break
		end
	end
	return from, to
end

-- «Меньше тряски»: тряска запечена в клип — в её окнах камера сглажена.
local function calm(t: number, pose: any): (Vector3, Vector3)
	local eye, look = pose.eye, pose.look
	local near = 0
	for _, shake in Data.Shakes do
		if t >= shake[1] - 0.05 and t <= shake[1] + shake[3] + 0.1 then
			near = 1
		end
	end
	if near == 0 then
		return eye, look
	end
	local from, to = shot(t)
	local n = 1
	for _, d in { -SOFT, -SOFT / 2, SOFT / 2, SOFT } do
		local p = Clip.Pose(math.clamp(t + d, from + 0.001, to - 1 / 60 - 0.001))
		eye += p.eye
		look += p.look
		n += 1
	end
	return eye / n, look / n
end

local function placeCamera(st: State, t: number, pose: any): (CFrame, number)
	local eye, look = pose.eye, pose.look
	if t < FREE and st.api.grade.ShakeScale() < 1 then
		eye, look = calm(t, pose)
	end
	local cam = CFrame.lookAt(eye, look) * CFrame.Angles(0, 0, math.rad(pose.roll))
	local camera = workspace.CurrentCamera
	local view = camera.ViewportSize
	local fov = pose.fov
	local wide = if view.Y > 0 then view.X / view.Y else WIDE
	if wide < WIDE then -- узкое окно: ширина кадра — как у 16:9
		fov = math.min(MAX_FOV, math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) * WIDE / wide)))
	end
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.new(st.feet) * cam
	camera.FieldOfView = fov
	return cam, fov
end

-- ── часы ───────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Время боя идёт за дорожкой: расходятся меньше чем на полсекунды — догоняем плавно, больше — переставляем звук.
local function advance(st: State, t: number, dt: number): number
	local track = st.api.track()
	if dt <= 0 or not track or not track.IsPlaying or not track.IsLoaded then
		return t + dt
	end
	local apart = track.TimePosition - t
	if math.abs(apart) >= 0.5 then
		track.TimePosition = t + dt
		return t + dt
	end
	return t + dt * math.clamp(1 + apart * 2, 0.95, 1.05)
end

-- Конец боя (D140): кадр миг за мигом считает Shared/BossFightEnd; отсюда — где музей и когда туда переехать.
local function finale(st: State, t: number): any
	local museum, home, roof = st.api.place()
	local origin = CFrame.new(-st.feet)
	local final = BossFightEnd.At(t, {
		origin = if museum then origin * museum else nil,
		home = if home then origin * home else nil,
		roof = if roof then origin * roof else nil,
		shake = st.api.grade.ShakeScale(),
	})
	if final.cover >= 1 and not st.left then
		st.left = true
		st.api.leave(workspace:GetServerTimeNow() + BossFightEnd.Marks.roof - t)
	end
	if final.away and not st.away then
		st.away = true
		BossFightHide.Clear()
		BossFightHero.Clear(st.hero)
		st.api.arrive()
	end
	return final
end

-- Шаг боя: s.t — его время. true — показ окончен.
function BossFight.Step(s: any, dt: number): boolean
	local st = state
	if not st then
		return true
	end
	st.now += math.max(dt, 1 / 240)
	local was = s.t
	s.t = math.min(advance(st, s.t, dt), LENGTH)
	local t = s.t
	local final = if t >= FREE then finale(st, t) else nil
	local pose = if final then final.pose else Clip.Pose(t)
	local world = if final then final.world else Clip.Fx("World", t) or {}
	local seen = if final then final.seen else t >= MARKS.dogShown[1]
	local joints = dogJoints(pose)
	placeDog(st, joints, pose.size, seen)
	local ball = pose.ball
	if not st.away then
		ball += BossFightHero.Step(st.hero, if final then final.src else t, pose, st.feet)
		BossFightHero.Veil(st.hero, os.clock())
		st.api.ball(CFrame.new(st.feet) * ball, pose.open, pose.ballScale)
	end
	local cam, fov = placeCamera(st, t, pose)
	st.draw:Start(cam, if dt > 0 then world.speed or 1 else 0, fov)
	-- комикс: решение одно на весь отрезок; «меньше вспышек» — его нет, остаётся ночная сцена
	local ink = 0
	if t >= MARKS.ink[1] and t < MARKS.ink[5] then
		if st.plain == nil then
			st.plain = not st.api.grade.Allow(true)
		end
		if not st.plain then
			ink = if t < MARKS.ink[2] then 1 elseif t < MARKS.ink[4] then 2 else 3
		end
	end
	local flat = ink > 0 and t >= MARKS.ink[1] + 0.18
	-- на выходе стены ждут, пока дыра в рисунке дорастёт до них
	local alone = flat or (st.plain == false and t >= MARKS.ink[5] and t < MARKS.ink[5] + 0.34)
	if not st.away then
		BossFightHide.Step(st.feet + cam.Position, t, os.clock(), alone)
	end
	local frame: Frame = {
		t = t,
		dt = dt,
		was = was,
		clock = world.clock or t,
		speed = world.speed or 1,
		pose = pose,
		world = world,
		dog = joints,
		seen = seen,
		ball = ball,
		cam = cam,
		fov = fov,
		now = os.clock(),
		ink = ink,
		flat = flat,
		plain = st.plain == true,
		final = final,
	}
	local i = 1
	while i <= #st.parts do
		local own = st.parts[i]
		local ok, why = pcall(own.part.Step, own.part, frame)
		if not ok then
			warn(("[BossFight] %s снят: %s"):format(own.name, tostring(why)))
			st.plain = st.plain or own.name == "Comic" -- без щита ровный свет комикса ни к чему
			table.remove(st.parts, i)
			pcall(own.part.Destroy, own.part)
		else
			i += 1
		end
	end
	st.draw:Finish()
	return t >= LENGTH
end

return BossFight
