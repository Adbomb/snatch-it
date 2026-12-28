--!strict
-- Гроза на весь сервер у этого игрока (D140): небо, дождь у камеры, воронка туч и молнии вдали. Когда и сколько — решает
-- Controllers/StormController: зовёт Paint (свет и небо) и Step (дождь, воронка, молния) каждый кадр, End — убрать всё.
-- ServerStorm.Now — вид грозы сейчас: бой с псом (World/BossFightStorm) переходит в него в конце показа без скачка; own — идёт
-- свой бой (share до показа крыши тогда 0: небо ведёт бой).
-- Свет ведёт ZoneAtmosphereController.Storm. Картинки — Config/BossFightFx (уже загружены боем), числа — Config/BossStorm.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Cfg = require(Config:WaitForChild("BossStorm"))
local Fx = require(Config:WaitForChild("BossFightFx"))
local ZoneAtmosphere = require(Client:WaitForChild("Controllers"):WaitForChild("ZoneAtmosphereController"))

local ServerStorm = {}

local CANVAS = 1024
local CHECK = 0.25 -- с: как часто искать крышу над камерой

ServerStorm.Now = { share = 0, look = nil :: any, own = false }

type Rain = { part: BasePart, emitter: ParticleEmitter, spec: any, rate: number }
type Scene = {
	folder: Folder,
	low: boolean,
	rains: { Rain },
	splash: Rain?,
	sky: BasePart?,
	gui: SurfaceGui?,
	layers: { ImageLabel },
	core: ImageLabel?,
	inner: { ImageLabel },
	beams: { { a: Attachment, b: Attachment, beam: Beam, glow: Beam } },
	bolt: { points: { Vector3 }, fork: { Vector3 }, at: number, power: number }?,
	open: number, -- 1 — небо над камерой, 0 — крыша
	covered: boolean,
	checkAt: number,
	painted: string,
}
local scene: Scene? = nil

local function times(c: Color3, k: number): Color3
	return Color3.new(math.min(1, c.R * k), math.min(1, c.G * k), math.min(1, c.B * k))
end

local function ghost(name: string, size: Vector3, parent: Instance): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Size = size
	part.Parent = parent
	return part
end

local function rainOf(folder: Folder, name: string, texture: string, spec: any, pick: number, splash: boolean): Rain?
	local count = spec.Count[pick]
	if count <= 0 then
		return nil
	end
	local speed = Cfg.Rain.Speed.Magnitude
	local life = if splash then 0.45 else spec.Box / speed
	local part = ghost(name, Vector3.new(spec.Box, if splash then 0.05 else spec.Box * 0.6, spec.Box), folder)
	local e = Instance.new("ParticleEmitter")
	e.Texture = texture
	e.EmissionDirection = Enum.NormalId.Top
	e.SpreadAngle = Vector2.zero
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.LightEmission = 1
	e.Color = ColorSequence.new(spec.Color)
	e.Rate = 0
	if splash then
		e.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
		e.Speed = NumberRange.new(0.02)
		e.Lifetime = NumberRange.new(life)
		e.Size = NumberSequence.new(0.3, 1.6)
		e.Transparency = NumberSequence.new(1 - spec.O, 1)
	else
		e.Orientation = Enum.ParticleOrientation.VelocityParallel
		e.Rotation = NumberRange.new(90) -- картинка капли нарисована по высоте (docs/memory/BUGS.md)
		e.Speed = NumberRange.new(speed * 0.8, speed * 1.2)
		e.Lifetime = NumberRange.new(life * 0.8, life)
		e.Size = NumberSequence.new(spec.Size)
		e.Squash = NumberSequence.new(spec.Squash)
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.15, 1 - spec.O),
			NumberSequenceKeypoint.new(0.8, 1 - spec.O),
			NumberSequenceKeypoint.new(1, 1),
		})
	end
	e.Parent = part
	return { part = part, emitter = e, spec = spec, rate = count / life }
end

local function vortexOf(folder: Folder, own: Scene)
	local sky = ghost("Vortex", Vector3.new(Cfg.Vortex.Side, 0.05, Cfg.Vortex.Side), folder)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Bottom
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(CANVAS, CANVAS)
	gui.LightInfluence = 0
	gui.Brightness = Fx.Vortex.Brightness
	gui.MaxDistance = 5000
	gui.Parent = sky
	local function layer(texture: string, z: number): ImageLabel
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Position = UDim2.fromScale(0.5, 0.5)
		image.Image = texture
		image.ImageTransparency = 1
		image.ZIndex = z
		image.Parent = gui
		return image
	end
	own.sky, own.gui = sky, gui
	own.layers = {
		layer(Fx.Textures.Vortex, 2),
		layer(Fx.Textures.Vortex, 5),
		layer(Fx.Textures.Vortex, 6),
	}
	own.core = layer(Fx.Textures.Glow, 4)
	for i = 1, 4 do
		own.inner[i] = layer(Fx.Textures.Glow, 4)
	end
end

local function build(low: boolean): Scene
	local folder = Instance.new("Folder")
	folder.Name = "ServerStorm"
	local pick = if low then 2 else 1
	local own: Scene = {
		folder = folder,
		low = low,
		rains = {},
		splash = nil,
		sky = nil,
		gui = nil,
		layers = {},
		core = nil,
		inner = {},
		beams = {},
		bolt = nil,
		open = 1,
		covered = false,
		checkAt = 0,
		painted = "",
	}
	local R = Cfg.Rain
	for _, made in
		{
			rainOf(folder, "FarRain", Fx.Textures.Rain, R.Far, pick, false),
			rainOf(folder, "NearRain", Fx.Textures.Streak, R.Near, pick, false),
		}
	do
		table.insert(own.rains, made)
	end
	own.splash = rainOf(folder, "Splash", Fx.Textures.Shock, R.Splash, pick, true)
	if not low then
		vortexOf(folder, own)
	end
	local carrier = ghost("Bolt", Vector3.one, folder)
	carrier.CFrame = CFrame.identity
	for i = 1, Cfg.Bolt.Steps + Cfg.Bolt.Fork.Steps do
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = carrier, carrier
		local function strip(color: Color3, z: number): Beam
			local beam = Instance.new("Beam")
			beam.Attachment0, beam.Attachment1 = a, b
			beam.FaceCamera = true
			beam.LightEmission = 1
			beam.LightInfluence = 0
			beam.Segments = 1
			beam.ZOffset = z
			beam.Color = ColorSequence.new(color)
			beam.Enabled = false
			beam.Parent = carrier
			return beam
		end
		local core, glow = strip(Color3.fromHex("F4FCFF"), 1), strip(Cfg.Bolt.Glow.Color, 0)
		glow.Texture = Fx.Textures.Streak -- мягкие края
		glow.TextureMode, glow.TextureLength, glow.TextureSpeed = Enum.TextureMode.Stretch, 1, 0
		own.beams[i] = { a = a, b = b, beam = core, glow = glow }
	end
	folder.Parent = workspace
	return own
end

function ServerStorm.Begin(low: boolean)
	if not scene then
		scene = build(low)
	end
end

function ServerStorm.End()
	if scene then
		scene.folder:Destroy()
		scene = nil
	end
	ServerStorm.Now.share, ServerStorm.Now.look = 0, nil
	ZoneAtmosphere.Storm(0)
end

-- Свет и небо: share — доля грозы, flash — вспышка на всё небо, clouds — свет в тучах. hold — небо сейчас ведёт бой с псом:
-- только запомнить вид в Now. Кадр без перемен ничего не пишет.
function ServerStorm.Paint(share: number, flash: number, clouds: number, hold: boolean)
	local F, base = Cfg.Flash, Cfg.Look :: any
	local look: any = table.clone(base)
	look.Lighting, look.Atmosphere, look.Clouds =
		table.clone(base.Lighting), table.clone(base.Atmosphere), table.clone(base.Clouds)
	look.Lighting.Brightness *= 1 + F.Sun * flash
	look.Lighting.Ambient = times(look.Lighting.Ambient, 1 + F.Ambient * flash)
	look.Lighting.OutdoorAmbient = times(look.Lighting.OutdoorAmbient, 1 + F.Ambient * flash)
	look.Atmosphere.Color = times(look.Atmosphere.Color, 1 + F.Haze * flash)
	look.Clouds.Color = times(look.Clouds.Color, 1 + F.Clouds * math.max(flash, clouds * 0.6))
	look.Sky = if share >= Cfg.SkyAt then base.Sky else nil
	ServerStorm.Now.share, ServerStorm.Now.look = share, look
	if not scene or hold then
		if scene then
			scene.painted = ""
		end
		return
	end
	local key = ("%.3f %.2f %.2f"):format(share, flash, clouds)
	if key ~= scene.painted then
		scene.painted = key
		ZoneAtmosphere.Storm(share, 0, 1, look)
	end
end

-- Куда бить, чтобы молнию увидели: сторона wanted (градусы от взгляда look), а закрыта — ближайшая открытая.
local function openSide(eye: Vector3, look: Vector3, wanted: number): Vector3
	local B = Cfg.Bolt
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { Players.LocalPlayer.Character :: any }
	local best, bestScore = look, -math.huge
	local function try(angle: number)
		local dir = CFrame.Angles(0, -math.rad(angle), 0):VectorToWorldSpace(look)
		local score = -math.abs(angle - wanted) / 100
		for _, u in B.See do
			local spot = Vector3.new(eye.X, B.Top + (B.Low - B.Top) * u, eye.Z) + dir * B.Far
			if not workspace:Raycast(eye, spot - eye, params) then
				score += 1
			end
		end
		if score > bestScore then
			best, bestScore = dir, score
		end
	end
	try(wanted)
	for _, angle in B.Sides do
		try(angle)
	end
	return best
end

-- Сильная молния: видна вдали, side — слева или справа от взгляда, как гром в дорожке.
function ServerStorm.Strike(cam: CFrame, side: number, power: number, seed: number)
	local own = scene
	if not own then
		return
	end
	local B = Cfg.Bolt
	local look = Vector3.new(cam.LookVector.X, 0, cam.LookVector.Z)
	look = if look.Magnitude > 0.01 then look.Unit else Vector3.new(0, 0, -1)
	local dir = openSide(cam.Position, look, B.Spread * side)
	local foot = Vector3.new(cam.X, 0, cam.Z) + dir * B.Far
	local rng = Random.new(seed)
	local across = dir:Cross(Vector3.yAxis)
	local fall = (B.Low - B.Top) / B.Steps
	local points = {}
	local drift = 0
	for i = 0, B.Steps do
		drift += (rng:NextNumber() - 0.5) * 2 * B.Jag
		table.insert(points, foot + across * drift + Vector3.yAxis * (B.Top + fall * i))
	end
	local fork = { points[B.Fork.From] }
	local away = if rng:NextNumber() < 0.5 then -1 else 1
	for i = 1, B.Fork.Steps do
		local out = away * B.Fork.Reach * (0.5 + rng:NextNumber())
		table.insert(fork, fork[i] + across * out + Vector3.yAxis * fall * (0.4 + 0.5 * rng:NextNumber()))
	end
	own.bolt = { points = points, fork = fork, at = os.clock(), power = power }
end

local function stepBolt(own: Scene)
	local bolt = own.bolt
	if not bolt then
		return
	end
	local B = Cfg.Bolt
	local d = os.clock() - bolt.at
	local k = bolt.power * (1 - math.clamp((d - B.Hold) / (B.Life - B.Hold), 0, 1)) ^ 2
	local grown = math.clamp(d / 0.05 + 0.2, 0, 1) * B.Steps
	for i, piece in own.beams do
		local branch = i - B.Steps -- звено ветки, если больше нуля
		local on = k > 0.02 and (if branch > 0 then B.Fork.From + branch else i) <= grown + 1
		piece.beam.Enabled, piece.glow.Enabled = on, on
		if on then
			local from, to, width
			if branch > 0 then
				from, to = bolt.fork[branch], bolt.fork[branch + 1]
				width = B.Width * B.Fork.Width * (1 - 0.6 * branch / B.Fork.Steps)
			else
				from, to = bolt.points[i], bolt.points[i + 1]
				width = B.Width * (1 - 0.6 * i / B.Steps)
			end
			piece.a.WorldPosition, piece.b.WorldPosition = from, to
			piece.beam.Width0, piece.beam.Width1 = width, width
			piece.beam.Transparency = NumberSequence.new(1 - k)
			piece.glow.Width0, piece.glow.Width1 = width * B.Glow.Width, width * B.Glow.Width
			piece.glow.Transparency = NumberSequence.new(1 - k * B.Glow.O)
		end
	end
	if k <= 0 then
		own.bolt = nil
	end
end

local function stepVortex(own: Scene, t: number, share: number, clouds: number, eye: Vector3)
	local gui, sky, core = own.gui, own.sky, own.core
	if not gui or not sky or not core then
		return
	end
	gui.Enabled = share > 0.01
	if not gui.Enabled then
		return
	end
	local V, F = Cfg.Vortex, Fx.Vortex
	sky.CFrame = CFrame.new(eye + V.At) * CFrame.Angles(math.rad(V.Tilt), 0, 0)
	local function size(image: ImageLabel, radius: number)
		local s = 2 * radius * V.Scale / V.Side
		image.Size = UDim2.fromScale(s, s)
	end
	for i, image in own.layers do
		size(image, V.Sizes[i])
		image.Rotation = math.deg(V.Turns[i] * t) % 360
		image.ImageTransparency = 1 - V.Shows[i] * share
		image.ImageColor3 = times(F.Colors[i], 1 + F.Flash[i] * clouds)
	end
	size(core, V.Core)
	core.ImageColor3 = F.Core[1]
	core.ImageTransparency = 1 - V.CoreShow * share
	for i, image in own.inner do
		-- свет молнии изнутри туч: каждый раз в другом месте
		local rng = Random.new(i * 131 + math.floor(t * 1.3 + i * 0.37))
		local a, r = rng:NextNumber() * 6.283, 200 + 260 * rng:NextNumber()
		r *= V.Scale / V.Side
		image.Position = UDim2.fromScale(0.5 + math.cos(a) * r, 0.5 + math.sin(a) * r)
		size(image, 90 + 130 * rng:NextNumber())
		image.ImageColor3 = F.Inner[i % 2 + 1]
		image.ImageTransparency = 1 - math.clamp(share * clouds * 0.8, 0, 0.9)
	end
end

-- Дождь, воронка и молния кадра. rain и vortex — доли 0…1.
function ServerStorm.Step(dt: number, t: number, cam: CFrame, rain: number, vortex: number, clouds: number)
	local own = scene
	if not own then
		return
	end
	stepBolt(own)
	stepVortex(own, t, vortex, clouds, cam.Position)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character :: any }
	own.checkAt -= dt
	if own.checkAt <= 0 then
		own.checkAt = CHECK
		own.covered = rain > 0 and workspace:Raycast(cam.Position, Vector3.new(0, Cfg.Rain.Roof, 0), params) ~= nil
		local splash = own.splash
		if splash and root then
			local ground = workspace:Raycast(root.Position, Vector3.new(0, -12, 0), params)
			splash.part.CFrame = CFrame.new(
				if ground then ground.Position + Vector3.new(0, 0.12, 0) else root.Position - Vector3.new(0, 60, 0)
			)
		end
	end
	own.open = math.clamp(own.open + (if own.covered then -dt else dt) / 0.4, 0, 1)
	local wet = rain * own.open
	local along = Cfg.Rain.Speed.Unit
	local side = along:Cross(Vector3.new(0, 0, 1)).Unit
	local turn = CFrame.fromMatrix(Vector3.zero, side, along)
	for _, drop in own.rains do
		drop.emitter.Rate = drop.rate * wet
		drop.part.CFrame = turn + cam.Position + cam.LookVector * drop.spec.Ahead - along * drop.spec.Box * 0.45
	end
	if own.splash then
		own.splash.emitter.Rate = own.splash.rate * wet
	end
end

-- Смешать виды неба: k = 0 — a, 1 — b (у боя и у грозы одинаковые поля).
function ServerStorm.Blend(a: any, b: any, k: number): any
	-- чего нет у вида a (солнце, отражения, оттенок боя) — с долей k: гаснет вместе с b
	local out: any = { Own = {} }
	for _, group in { "Lighting", "Atmosphere", "Clouds", "ColorCorrection", "BloomLook" } do
		local made: any = {}
		local from, to = a[group] or {}, b[group] or {}
		for key, value in from do
			local other = to[key]
			made[key] = if other == nil
				then value
				elseif typeof(value) == "Color3" then (value :: Color3):Lerp(other, k)
				else value + (other - value) * k
		end
		for key, value in to do
			if made[key] == nil then
				made[key] = value
				out.Own[key] = k
			end
		end
		out[group] = made
	end
	out.Bloom = (a.Bloom or 1) + ((b.Bloom or 1) - (a.Bloom or 1)) * k
	out.Sky = if k >= 0.5 then b.Sky or a.Sky else a.Sky or b.Sky
	return out
end

return ServerStorm
