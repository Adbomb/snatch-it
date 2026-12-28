-- Свет по зонам (Config/ZoneAtmosphere): при входе игрока в зону с профилем плавно переводит Lighting, Atmosphere и
-- ColorCorrection к профилю, при выходе — к исходным настройкам места (запомнены при запуске). Только у этого клиента.
-- У зоны с Aurora — мягкое северное сияние: бледные полупрозрачные ленты высоко за ледником, медленно колышутся,
-- появляются и гаснут вместе со светом (лучи Beam без текстуры на невидимых опорах, только у клиента).
-- Зоны 1–4 (каньоны по видео, docs/LEVELS_VIDEO_SPEC.md §x.6): солнце по направлению профиля (ClockTime и
-- GeographicLatitude подбираются по Lighting:GetSunDirection и запоминаются), облака Terrain (Clouds), скайбокс
-- зоны (Sky «ZoneSky» вместо неба места — только когда ZoneAtmosphere.SkyboxEnabled и заданы все шесть id; со
-- свойствами Sky.celestial; у неба с нарисованными облаками, Sky.paintedClouds, облака Terrain не включаются; при
-- выходе из зоны и Hold(nil) — снова небо места), частицы (светящиеся шарики, лепестки, посыпка, светлячки — и
-- квадратные) и острова в небе — детали этого клиента в модели workspace.ZoneScene, только у текущей зоны; острова двигаются вместе
-- с камерой (без параллакса), частицы «camera» — вокруг камеры, «zone» — на месте над трассой зоны.
-- Hold(index, frame) — держать вид зоны index независимо от зоны под игроком (кадры сравнения DevCanyonController,
-- frame — вход зоны: длинная зона вне карты); Hold(nil) — снова по зоне под игроком.
-- Зона под игроком — ZoneController.Changed, координаты зоны — по её полу (ZoneController.Bounds).
-- Размытие дальнего плана (D84 п.4): свой DepthOfFieldEffect «ZoneDepth» в Lighting — у профиля с Depth плавно
-- к его FarIntensity, иначе к 0; на графике ниже ZoneAtmosphere.DepthMinQuality — выключен.
-- Storm(k, flash, air) — гроза сцены босса (D138) поверх профиля зоны: k 0…1 — сила, flash — прибавка к яркости (молния),
-- air 0…1 — сколько осталось дымки (0 — чистый воздух, частицы и острова зоны спрятаны). Зовётся каждый кадр сцены;
-- Storm(0) — снова ровно вид зоны. Пока гроза идёт, смена зоны меняет только то, к чему вернуться.
-- Зависит от Config/ZoneAtmosphere, Config/GameConfig (куски зоны D88), Controllers/ZoneController.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local ZoneAtmosphere =
	require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("ZoneAtmosphere"))
local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))
local ZoneController = require(script.Parent:WaitForChild("ZoneController"))

local ZoneAtmosphereController = {}

local LIGHT_KEYS = {
	"Ambient",
	"OutdoorAmbient",
	"ExposureCompensation",
	"Brightness",
	"ClockTime",
	"GeographicLatitude",
	"EnvironmentDiffuseScale",
	"EnvironmentSpecularScale",
	"ColorShift_Top",
}
local ATMOSPHERE_KEYS = { "Color", "Decay", "Density", "Offset", "Haze", "Glare" }
local CC_KEYS = { "TintColor", "Brightness", "Contrast", "Saturation" }
local BLOOM_KEYS = { "Intensity", "Size", "Threshold" }
local CLOUD_KEYS = { "Cover", "Density", "Color" }
local SKY_FACES = { "SkyboxBk", "SkyboxDn", "SkyboxFt", "SkyboxLf", "SkyboxRt", "SkyboxUp" }

local base: ZoneAtmosphere.Profile = {}
local atmosphere: Atmosphere? = nil
local correction: ColorCorrectionEffect? = nil
local bloom: BloomEffect? = nil
local depth: DepthOfFieldEffect? = nil -- свой эффект этого клиента (у места его нет)
local depthGoal = 0 -- FarIntensity по профилю текущей зоны (до проверки графики)
local clouds: Clouds? = nil
local baseClouds: { [string]: any }? = nil -- облака места (nil — своих не было: создаём выключенными)
local placeSky: Sky? = nil
local zoneSky: Sky? = nil
local tweens: { Tween } = {}

local current: number? = nil -- зона под игроком
local held: number? = nil
local heldFrame: CFrame? = nil

local aurora: Model? = nil
local auroraZone: number? = nil
local auroraShown = 0 -- 0…1: насколько сияние проявлено
local auroraTarget = 0

local function remember()
	atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	correction = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	bloom = Lighting:FindFirstChildOfClass("BloomEffect")
	placeSky = Lighting:FindFirstChildOfClass("Sky")
	for _, key in LIGHT_KEYS do
		(base :: any)[key] = (Lighting :: any)[key]
	end
	if atmosphere then
		local a = {}
		for _, key in ATMOSPHERE_KEYS do
			a[key] = (atmosphere :: any)[key]
		end
		base.Atmosphere = a
	end
	if correction then
		local c = {}
		for _, key in CC_KEYS do
			c[key] = (correction :: any)[key]
		end
		base.ColorCorrection = c
	end
	if bloom then
		local b = {}
		for _, key in BLOOM_KEYS do
			b[key] = (bloom :: any)[key]
		end
		base.Bloom = b
	end
	clouds = workspace.Terrain:FindFirstChildOfClass("Clouds")
	if clouds then
		local c: { [string]: any } = { Enabled = clouds.Enabled }
		for _, key in CLOUD_KEYS do
			c[key] = (clouds :: any)[key]
		end
		baseClouds = c
	end
end

-- ── Гроза (D138) ────────────────────────────────────────────────────────────────────────────────────────────────────
-- Свойства без грозы: goals[экземпляр] — к чему ведёт профиль зоны (последние цели tween), cloudsOn — включены ли облака.
local goals: { [Instance]: { [string]: any } } = {}
local cloudsOn: boolean? = nil
local storm, stormFlash, stormAir = 0, 0, 1
-- вид грозы: поля ZoneAtmosphere.Storm, Bloom — множитель свечения, BloomLook — свойства свечения, ColorCorrection и Sky — «Night» (тёмное небо без
-- картинок) или «Day» (небо места); nil — ZoneAtmosphere.Storm
local stormLook: any = nil
local stormSky: Sky? = nil -- тёмное небо боя
local skyShown: string? = nil -- какое небо стоит вместо неба зоны
local scenesAway = false -- бой D139: частиц и островов зоны не видно

local function stormy(target: Instance): boolean
	return target == Lighting
		or target == atmosphere
		or target == clouds
		or target == bloom
		or (target == correction and stormLook ~= nil and stormLook.ColorCorrection ~= nil)
end

-- Небо вместо неба зоны: «Night», «Day» или nil — вернуть.
local function swapSky(name: string?)
	if skyShown == name then
		return
	end
	skyShown = name
	if name == "Night" and not stormSky then
		local sky = Instance.new("Sky")
		sky.Name = "StormSky"
		-- картинки — свои: при пустых движок оставляет небо прошлой зоны и светит им на весь бой (D142 п. 12)
		for _, face in SKY_FACES do
			(sky :: any)[face] = if ZoneAtmosphere.SkyboxEnabled then ZoneAtmosphere.NightSky[face] else ""
		end
		sky.StarCount = 0
		sky.CelestialBodiesShown = false
		stormSky = sky
	end
	local own: Sky? = if name == "Night" then stormSky elseif name == "Day" then placeSky else (zoneSky or placeSky)
	for _, sky in { stormSky, zoneSky, placeSky } :: { Sky } do
		if sky ~= own and sky.Parent == Lighting then
			sky.Parent = nil
		end
	end
	if own and own.Parent ~= Lighting then
		own.Parent = Lighting
	end
end

local function mix(a: any, b: any, k: number): any
	return if typeof(a) == "Color3" then a:Lerp(b, k) else a + (b - a) * k
end

-- Свойства target: вид зоны (goals) → гроза (look) на долю storm. Своё у боя (stormLook.Own: ключ → доля от storm, их нет у
-- грозы сервера — солнце, отражения, оттенок) гаснет вместе с боем, а не с грозой.
local function stormPaint(target: Instance?, look: { [string]: any })
	if not target then
		return
	end
	local clean = goals[target] or {}
	goals[target] = clean
	local own = if stormLook then stormLook.Own else nil
	for key, value in look do
		if clean[key] == nil then
			clean[key] = (target :: any)[key]
		end
		(target :: any)[key] = mix(clean[key], value, storm * (if own and own[key] then own[key] else 1))
	end
end

-- Вернуть target к виду зоны.
local function stormClean(target: Instance?)
	for key, value in if target then goals[target] or {} else {} do
		(target :: any)[key] = value
	end
end

local function stormApply()
	local S = stormLook or ZoneAtmosphere.Storm
	stormPaint(Lighting, S.Lighting)
	Lighting.Brightness += stormFlash
	stormPaint(atmosphere, S.Atmosphere)
	if atmosphere then
		atmosphere.Density *= stormAir
		atmosphere.Haze *= stormAir
	end
	if clouds then
		stormPaint(clouds, S.Clouds)
		clouds.Enabled = true
	end
	if bloom then
		local clean = goals[bloom] or {}
		goals[bloom] = clean
		clean.Intensity = clean.Intensity or bloom.Intensity
		if S.BloomLook then -- свечение своё, одно на все зоны
			stormPaint(bloom, S.BloomLook)
			bloom.Intensity *= S.Bloom or 1
		else
			bloom.Intensity = clean.Intensity * (S.Bloom or 1)
		end
	end
	if S.ColorCorrection then
		stormPaint(correction, S.ColorCorrection)
	end
	swapSky(S.Sky)
end

-- Чего гроза не красит (солнце, оттенок), то и под ней — по зоне игрока. Экран закрыт боем — сразу: перехода никто не видит.
local function beyondStorm(target: Instance, goal: { [string]: any }): { [string]: any }
	local S = stormLook or ZoneAtmosphere.Storm
	local look: { [string]: any } = if target == Lighting
		then S.Lighting
		elseif target == atmosphere then S.Atmosphere
		elseif target == clouds then S.Clouds
		elseif target == bloom then S.BloomLook or { Intensity = true }
		else S.ColorCorrection or {}
	local rest = {}
	for key, value in goal do
		if look[key] == nil then
			if scenesAway then
				(target :: any)[key] = value
			else
				rest[key] = value
			end
		end
	end
	return rest
end

local function play(target: Instance, goal: { [string]: any }): Tween
	local t = TweenService:Create(target, TweenInfo.new(ZoneAtmosphere.Fade, Enum.EasingStyle.Sine), goal)
	table.insert(tweens, t)
	t:Play()
	return t
end

local function tween(target: Instance, goal: { [string]: any }): Tween?
	if next(goal) == nil then
		return nil
	end
	if stormy(target) or target == correction then
		local clean = goals[target] or {}
		goals[target] = clean
		for key, value in goal do
			clean[key] = value
		end
		if storm > 0 and stormy(target) then
			goal = beyondStorm(target, goal) -- вид зоны запомнен, на экране — гроза (Storm)
			if next(goal) == nil then
				return nil
			end
		end
	end
	return play(target, goal)
end

-- ── Солнце ──────────────────────────────────────────────────────────────────────────────────────────────────────────

local sunCache: { [number]: { number } } = {}

-- ClockTime и GeographicLatitude, при которых Lighting:GetSunDirection() ближе всего к dir: перебор по сетке, затем
-- уточнение рядом с лучшим (свойства Lighting ставятся на время подбора и возвращаются в том же кадре).
local function sunFor(index: number, dir: Vector3): (number, number)
	local cached = sunCache[index]
	if cached then
		return cached[1], cached[2]
	end
	local want = dir.Unit
	local saveTime, saveLat = Lighting.ClockTime, Lighting.GeographicLatitude
	local best, bestTime, bestLat = -2, saveTime, saveLat
	local function try(t: number, lat: number)
		t, lat = t % 24, math.clamp(lat, -90, 90)
		Lighting.ClockTime, Lighting.GeographicLatitude = t, lat
		local d = Lighting:GetSunDirection():Dot(want)
		if d > best then
			best, bestTime, bestLat = d, t, lat
		end
	end
	for t = 0, 23.5, 0.5 do
		for lat = -90, 90, 5 do
			try(t, lat)
		end
	end
	local t0, lat0 = bestTime, bestLat
	for dt = -0.5, 0.5, 0.05 do
		for dl = -5, 5, 0.5 do
			try(t0 + dt, lat0 + dl)
		end
	end
	Lighting.ClockTime, Lighting.GeographicLatitude = saveTime, saveLat
	sunCache[index] = { bestTime, bestLat }
	return bestTime, bestLat
end

-- ── Облака и небо ───────────────────────────────────────────────────────────────────────────────────────────────────

-- Облака Terrain по профилю; painted — облака уже нарисованы на скайбоксе зоны: Terrain — как у места.
local function applyClouds(profile: ZoneAtmosphere.Profile, painted: boolean)
	local want = if painted then nil else profile.Sky and profile.Sky.clouds
	if want then
		if not clouds then
			local c = Instance.new("Clouds")
			c.Cover = 0
			c.Enabled = false
			c.Parent = workspace.Terrain
			clouds = c
		end
		local c = clouds :: Clouds
		c.Enabled = true
		cloudsOn = true
		tween(c, { Cover = want.Cover, Density = want.Density, Color = want.Color })
	elseif clouds then
		local c = clouds :: Clouds
		cloudsOn = baseClouds ~= nil and baseClouds.Enabled == true
		if baseClouds then
			c.Enabled = baseClouds.Enabled
			tween(c, { Cover = baseClouds.Cover, Density = baseClouds.Density, Color = baseClouds.Color })
		elseif c.Enabled then
			local t = tween(c, { Cover = 0 })
			if t then
				t.Completed:Connect(function(state)
					if state == Enum.PlaybackState.Completed then
						c.Enabled = false
					end
				end)
			end
		end
	end
end

-- Грани скайбокса зоны, если он ставится: SkyboxEnabled и все шесть id; иначе nil (небо места).
local function skyFaces(profile: ZoneAtmosphere.Profile): { [string]: string }?
	local faces = profile.Sky and profile.Sky.skybox
	if not ZoneAtmosphere.SkyboxEnabled or not faces then
		return nil
	end
	for _, face in SKY_FACES do
		if (faces[face] or "") == "" then
			return nil
		end
	end
	return faces
end

-- Скайбокс зоны (faces из skyFaces) со свойствами celestial профиля; nil — небо места.
local function applySky(profile: ZoneAtmosphere.Profile, faces: { [string]: string }?)
	if zoneSky then
		zoneSky:Destroy()
		zoneSky = nil
	end
	if faces then
		local sky = Instance.new("Sky")
		sky.Name = "ZoneSky"
		for _, face in SKY_FACES do
			(sky :: any)[face] = faces[face]
		end
		local celestial = profile.Sky and profile.Sky.celestial
		if celestial then
			for key, value in celestial :: { [string]: any } do
				(sky :: any)[key] = value
			end
		end
		if placeSky then
			placeSky.Parent = nil
		end
		sky.Parent = Lighting
		zoneSky = sky
	elseif placeSky and placeSky.Parent ~= Lighting then
		placeSky.Parent = Lighting
	end
	-- под грозой стоит её небо: из двух сразу движок спустя секунду-другую взял бы новое, и цвет туч прыгнул бы
	local under = skyShown
	if under then
		skyShown = nil
		swapSky(under)
	end
end

-- Свет к профилю: заданные ключи — из профиля, остальные — исходные.
-- Графика игрока позволяет размытие: «Автоматически» или уровень не ниже DepthMinQuality. Только в Studio атрибут
-- workspace «DevDepthForce» = true включает его при любой графике (кадры сравнения: в Studio сохранён уровень 1, а
-- скрипт менять уровень графики не может).
local function depthAllowed(): boolean
	if RunService:IsStudio() and workspace:GetAttribute("DevDepthForce") == true then
		return true
	end
	local ok, level = pcall(function()
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel
	end)
	if not ok or level == Enum.SavedQualitySetting.Automatic then
		-- «Автоматически» на телефоне (сенсорный экран без клавиатуры) — не высокая графика (D138)
		return not (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled)
	end
	return level.Value >= ZoneAtmosphere.DepthMinQuality
end

local function applyDepth(d: { FocusDistance: number, InFocusRadius: number, FarIntensity: number }?)
	if not depth then
		local e = Instance.new("DepthOfFieldEffect")
		e.Name = "ZoneDepth"
		e.NearIntensity = 0
		e.FarIntensity = 0
		e.Parent = Lighting
		depth = e
	end
	local e = depth :: DepthOfFieldEffect
	depthGoal = if d then d.FarIntensity else 0
	if d then
		e.FocusDistance, e.InFocusRadius = d.FocusDistance, d.InFocusRadius
	end
	local far = if depthAllowed() then depthGoal else 0
	e.Enabled = far > 0 or e.FarIntensity > 0
	tween(e, { FarIntensity = far })
end

local function apply(index: number?, profile: ZoneAtmosphere.Profile?)
	for _, t in tweens do
		t:Cancel()
	end
	table.clear(tweens)
	local p = profile or {}
	local goal = {}
	for _, key in LIGHT_KEYS do
		goal[key] = (p :: any)[key] or (base :: any)[key]
	end
	if p.Sun and index then
		goal.ClockTime, goal.GeographicLatitude = sunFor(index, p.Sun.dir)
	end
	tween(Lighting, goal)
	if atmosphere and base.Atmosphere then
		local a, g = p.Atmosphere or {}, {}
		for _, key in ATMOSPHERE_KEYS do
			g[key] = (a :: any)[key] or (base.Atmosphere :: any)[key]
		end
		tween(atmosphere, g)
	end
	if correction and base.ColorCorrection then
		local c, g = p.ColorCorrection or {}, {}
		for _, key in CC_KEYS do
			g[key] = (c :: any)[key] or (base.ColorCorrection :: any)[key]
		end
		tween(correction, g)
	end
	if bloom and base.Bloom then
		local b, g = p.Bloom or {}, {}
		for _, key in BLOOM_KEYS do
			g[key] = (b :: any)[key] or (base.Bloom :: any)[key]
		end
		tween(bloom, g)
	end
	applyDepth(p.Depth)
	local faces = skyFaces(p)
	applyClouds(p, faces ~= nil and p.Sky ~= nil and p.Sky.paintedClouds == true)
	applySky(p, faces)
	if storm > 0 then
		stormApply()
	end
end

-- ── Сияние ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Прозрачность вдоль ленты: концы невидимы, середина — mid (с поправкой на проявленность shown).
local function fade(mid: number, shown: number): NumberSequence
	local m = 1 - (1 - mid) * shown
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.22, m + (1 - m) * 0.35),
		NumberSequenceKeypoint.new(0.5, m),
		NumberSequenceKeypoint.new(0.78, m + (1 - m) * 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
end

local function beam(
	a0: Attachment,
	a1: Attachment,
	width: number,
	color: Color3,
	color2: Color3,
	parent: Instance
): Beam
	local b = Instance.new("Beam")
	b.Attachment0, b.Attachment1 = a0, a1
	b.Width0, b.Width1 = width, width * 0.8
	b.Color = ColorSequence.new(color, color2)
	b.Transparency = NumberSequence.new(1)
	b.LightEmission = 1
	b.LightInfluence = 0
	b.FaceCamera = true
	b.Segments = 30
	b.Parent = parent
	return b
end

-- Ленты сияния над зоной index: координаты зоны → мир по полу зоны (вход — у большего z мира, зоны идут к −z).
-- Каждая лента — опорная деталь (невидимая) с двумя точками крепления и двумя лучами: ядро и ореол.
local function buildAurora(index: number)
	if aurora and auroraZone == index then
		return
	end
	if aurora then
		aurora:Destroy()
		aurora = nil
	end
	local min, max = ZoneController.Bounds(index)
	if not min or not max then
		return
	end
	local cfg = ZoneAtmosphere.Aurora
	local center = Vector3.new((min.X + max.X) / 2, min.Y, (min.Z + max.Z) / 2)
	local model = Instance.new("Model")
	model.Name = "Aurora"
	for r, ribbon in cfg.Ribbons do
		local anchor = Instance.new("Part")
		anchor.Name = "Ribbon" .. r
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanQuery = false
		anchor.CanTouch = false
		anchor.CastShadow = false
		anchor.Transparency = 1
		anchor.Size = Vector3.new(1, 1, 1)
		anchor.CFrame = CFrame.new(center.X - ribbon.x, center.Y + ribbon.y, center.Z - ribbon.z)
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Position = Vector3.new(ribbon.length / 2, -ribbon.rise / 2, 0)
		a1.Position = Vector3.new(-ribbon.length / 2, ribbon.rise / 2, 0)
		-- изгиб — вдоль осей точек крепления (обе наклонены вверх: у начала лента уходит вверх, у конца приходит
		-- снизу — S-волна)
		a0.Axis, a0.SecondaryAxis = Vector3.new(-1, 0.6, 0).Unit, Vector3.new(0, 0, 1)
		a1.Axis, a1.SecondaryAxis = Vector3.new(-1, 0.6, 0).Unit, Vector3.new(0, 0, 1)
		a0.Parent, a1.Parent = anchor, anchor
		local color2 = ribbon.color2 or ribbon.color
		local core = beam(a0, a1, ribbon.width, ribbon.color, color2, anchor)
		core.Name = "Core"
		local halo = beam(a0, a1, ribbon.width * cfg.HaloWidth, ribbon.color, color2, anchor)
		halo.Name = "Halo"
		anchor:SetAttribute("Phase", r * 1.7)
		anchor.Parent = model
	end
	model.Parent = workspace
	aurora, auroraZone = model, index
end

local function animateAurora(dt: number)
	if not aurora then
		return
	end
	local cfg = ZoneAtmosphere.Aurora
	auroraShown += math.clamp(auroraTarget - auroraShown, -dt / ZoneAtmosphere.Fade, dt / ZoneAtmosphere.Fade)
	local t = os.clock()
	for _, anchor in aurora:GetChildren() do
		local phase = anchor:GetAttribute("Phase") or 0
		local wave = math.sin(t / cfg.Period * 2 * math.pi + phase)
		local shimmer = 0.04 * math.sin(t * 0.7 + phase * 2)
		for _, b in anchor:GetChildren() do
			if b:IsA("Beam") then
				b.CurveSize0 = cfg.Curve + wave * cfg.Sway
				b.CurveSize1 = cfg.Curve - wave * cfg.Sway
				local mid = if b.Name == "Halo" then cfg.Halo else cfg.Core
				b.Transparency = fade(math.clamp(mid - shimmer, 0, 1), auroraShown)
			end
		end
	end
	if auroraShown <= 0 and auroraTarget <= 0 then
		aurora:Destroy()
		aurora, auroraZone = nil, nil
	end
end

-- ── Частицы и острова зоны ──────────────────────────────────────────────────────────────────────────────────────────

type Mote = { parts: { BasePart }, home: Vector3, phase: number, spin: number }
type IslandPiece = { part: BasePart, at: CFrame }
type IslandRig = { offset: Vector3, pieces: { IslandPiece } }
type Scene = {
	index: number,
	model: Model,
	cfg: ZoneAtmosphere.Particles?,
	motes: { Mote },
	islands: { IslandRig },
	visible: { { part: BasePart, alpha: number } }, -- прозрачность детали при полной проявленности
	shown: number,
	target: number,
}

local scenes: { Scene } = {}

local function placeScenes()
	local parent = if scenesAway or stormAir <= 0 then nil else workspace
	for _, scene in scenes do
		if scene.model.Parent ~= parent then
			scene.model.Parent = parent
		end
	end
end

local function piece(model: Model, shape: Enum.PartType, size: Vector3, color: Color3, neon: boolean?): Part
	local p = Instance.new("Part")
	p.Shape = shape
	p.Size = size
	p.Color = color
	p.Material = if neon then Enum.Material.Neon else Enum.Material.Plastic
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Parent = model
	return p
end

local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- ось цилиндра вертикально

-- Остров из ≤ 12 деталей: перевёрнутый конус (4 диска книзу уже), округлая скала (3 диска) или плоская плита (slab:
-- брусок, сверху светлые блоки top), верх травы и растение.
local function buildIsland(scene: Scene, isl: ZoneAtmosphere.Island)
	local W = 2 * isl.dist * math.tan(math.rad(isl.width) / 2)
	local H = W * isl.height
	local yaw, pitch = math.rad(isl.yaw), math.rad(isl.pitch)
	local dir = Vector3.new(math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
	local rig: IslandRig = { offset = dir * isl.dist, pieces = {} }
	local function add(shape: Enum.PartType, size: Vector3, at: CFrame, color: Color3)
		table.insert(rig.pieces, { part = piece(scene.model, shape, size, color), at = at })
	end
	local rock2 = isl.rock2 or isl.rock
	local slab = isl.kind == "slab"
	if slab then
		-- плита с плоским низом (зона 8): брусок W × H × 0.6 W, сверху два светлых блока
		add(Enum.PartType.Block, Vector3.new(W, H, W * 0.6), CFrame.new(0, -H / 2, 0), isl.rock)
		if isl.top then
			add(
				Enum.PartType.Block,
				Vector3.new(W * 0.45, H * 0.3, W * 0.4),
				CFrame.new(-W * 0.2, H * 0.15, 0),
				isl.top
			)
			add(
				Enum.PartType.Block,
				Vector3.new(W * 0.3, H * 0.2, W * 0.3),
				CFrame.new(W * 0.22, H * 0.1, W * 0.05),
				isl.top
			)
		end
	else
		local radii = if isl.kind == "round" then { 0.8, 1, 0.75 } else { 1, 0.74, 0.48, 0.22 }
		local h = H / #radii
		for k, r in radii do
			local y = -(k - 0.5) * h -- верх острова — у начала координат, диски вниз
			local d = W * r
			add(
				Enum.PartType.Cylinder,
				Vector3.new(h, d, d),
				CFrame.new(0, y, 0) * UPRIGHT,
				if k % 2 == 1 then rock2 else isl.rock
			)
		end
	end
	if isl.top and not slab then
		add(
			Enum.PartType.Cylinder,
			Vector3.new(H * 0.06, W * 1.02, W * 1.02),
			CFrame.new(0, H * 0.03, 0) * UPRIGHT,
			isl.top
		)
	end
	local colors = isl.plantColors or { isl.rock }
	local c1, c2 = colors[1], colors[#colors]
	local u = W * 0.1
	if isl.plant == "Palm" then
		add(Enum.PartType.Block, Vector3.new(u * 0.5, u * 3.2, u * 0.5), CFrame.new(u, u * 1.6, 0), c1)
		for k = 0, 3 do
			local a = k * math.pi / 2
			add(
				Enum.PartType.Block,
				Vector3.new(u * 2.4, u * 0.25, u * 0.7),
				CFrame.new(u, u * 3.2, 0)
					* CFrame.Angles(0, a, 0)
					* CFrame.new(u * 1.1, 0, 0)
					* CFrame.Angles(0, 0, -0.35),
				c2
			)
		end
	elseif isl.plant == "Mushroom" then
		add(Enum.PartType.Cylinder, Vector3.new(u * 1.6, u * 0.9, u * 0.9), CFrame.new(0, u * 0.8, 0) * UPRIGHT, c1)
		add(Enum.PartType.Cylinder, Vector3.new(u * 0.9, u * 3, u * 3), CFrame.new(0, u * 2, 0) * UPRIGHT, c2)
	elseif isl.plant == "Crystals" then
		add(
			Enum.PartType.Block,
			Vector3.new(u * 0.9, u * 3, u * 0.9),
			CFrame.new(-u, u * 1.4, 0) * CFrame.Angles(0, 0, 0.25),
			c1
		)
		add(
			Enum.PartType.Block,
			Vector3.new(u * 0.8, u * 2.2, u * 0.8),
			CFrame.new(u, u * 1, u * 0.5) * CFrame.Angles(0.2, 0, -0.3),
			c1
		)
	elseif isl.plant == "Tuft" then
		for k = -1, 1 do
			add(
				Enum.PartType.Block,
				Vector3.new(u * 0.5, u * (2 - math.abs(k) * 0.6), u * 0.5),
				CFrame.new(k * u * 0.7, u, 0) * CFrame.Angles(0, 0, -k * 0.35),
				c1
			)
		end
	end
	for _, pc in rig.pieces do
		table.insert(scene.visible, { part = pc.part, alpha = 0 })
	end
	table.insert(scene.islands, rig)
end

-- Частицы: «zone» — на своих местах над трассой зоны (frame — вход зоны на уровне пола, −Z — вглубь), «camera» —
-- смещения в коробке вокруг камеры.
local function buildMotes(scene: Scene, cfg: ZoneAtmosphere.Particles, frame: CFrame?)
	if cfg.space == "zone" and not (frame and cfg.area) then
		return -- вход зоны неизвестен: «zone»-частицы не ставятся (иначе повисли бы у начала координат)
	end
	local rng = Random.new(cfg.seed)
	-- D88: «zone»-частицы — в каждом куске зоны (area.l — от входа куска), в каждом по cfg.count
	local segments = if cfg.space == "zone" then GameConfig.World.ZoneSegments else 1
	for i = 1, cfg.count * segments do
		local segmentShift = ((i - 1) % segments) * GameConfig.World.ZoneSegment
		local color = cfg.colors[(i - 1) % #cfg.colors + 1]
		local size = rng:NextNumber(cfg.core[1], cfg.core[#cfg.core])
		local parts: { BasePart } = {}
		if cfg.kind == "Petals" then
			local p = piece(scene.model, Enum.PartType.Block, Vector3.new(size, 0.08, size), color)
			table.insert(parts, p)
			table.insert(scene.visible, { part = p, alpha = 0 })
		elseif cfg.kind == "Sprinkles" then
			-- посыпка (зона 5): плоская палочка длиной size, Plastic, не светится
			local p = piece(scene.model, Enum.PartType.Block, Vector3.new(size * 0.3, 0.12, size), color)
			table.insert(parts, p)
			table.insert(scene.visible, { part = p, alpha = 0 })
		else
			-- шарик или квадратный светлячок (shape "square", зона 10)
			local shape = if cfg.shape == "square" then Enum.PartType.Block else Enum.PartType.Ball
			local p = piece(scene.model, shape, Vector3.one * size, color, true)
			table.insert(parts, p)
			table.insert(scene.visible, { part = p, alpha = 0 })
			if cfg.halo then
				local glow = if cfg.glow then cfg.glow[(i - 1) % #cfg.glow + 1] else color
				local hs = rng:NextNumber(cfg.halo[1], cfg.halo[#cfg.halo])
				local haloAlpha = cfg.haloTransparency or 0.7
				-- soft (D87 п.5, «мягкие точки, не кольца»): оболочки между ядром и ореолом — свечение спадает к краю
				-- ступенями, последняя — сам ореол
				local shells = math.max(1, cfg.soft or 1)
				for j = 1, shells do
					local k = j / shells
					local s = if shells == 1 then hs else size + (hs - size) * k
					local alpha = if shells == 1 then haloAlpha else 0.6 + (haloAlpha - 0.6) * k
					local h = piece(scene.model, shape, Vector3.one * s, glow, true)
					table.insert(parts, h)
					table.insert(scene.visible, { part = h, alpha = alpha })
				end
			end
		end
		local home: Vector3
		if cfg.space == "zone" and frame and cfg.area then
			local a = cfg.area
			local local3 = Vector3.new(
				rng:NextNumber(a.x[1], a.x[2]),
				rng:NextNumber(a.y[1], a.y[2]),
				-rng:NextNumber(a.l[1], a.l[2]) - segmentShift
			)
			home = frame:PointToWorldSpace(local3)
		else
			local box = cfg.box or Vector3.new(80, 40, 80)
			home = Vector3.new(
				rng:NextNumber(-0.5, 0.5) * box.X,
				rng:NextNumber(-0.5, 0.5) * box.Y,
				rng:NextNumber(-0.5, 0.5) * box.Z
			)
		end
		table.insert(
			scene.motes,
			{ parts = parts, home = home, phase = rng:NextNumber(0, 2 * math.pi), spin = cfg.spin or 0 }
		)
	end
end

-- Вход зоны index (на уровне пола): из ZoneController.Bounds или кадра Hold.
local function zoneFrame(index: number): CFrame?
	if held == index and heldFrame then
		return heldFrame
	end
	local min, max = ZoneController.Bounds(index)
	if not min or not max then
		return nil
	end
	return CFrame.new((min.X + max.X) / 2, min.Y, max.Z)
end

local function buildScene(index: number, profile: ZoneAtmosphere.Profile)
	if not profile.Particles and not profile.Islands then
		return
	end
	local model = Instance.new("Model")
	model.Name = "ZoneScene"
	model.Archivable = false
	local scene: Scene = {
		index = index,
		model = model,
		cfg = profile.Particles,
		motes = {},
		islands = {},
		visible = {},
		shown = 0,
		target = 1,
	}
	if profile.Particles then
		buildMotes(scene, profile.Particles, zoneFrame(index))
	end
	for _, isl in profile.Islands or {} do
		buildIsland(scene, isl)
	end
	table.insert(scenes, scene)
	placeScenes()
end

-- Положение по смещению home в коробке box вокруг камеры (заворачивается: частицы всегда рядом).
local function wrap(v: Vector3, box: Vector3): Vector3
	local function w(x: number, s: number): number
		return (x + s / 2) % s - s / 2
	end
	return Vector3.new(w(v.X, box.X), w(v.Y, box.Y), w(v.Z, box.Z))
end

local function animateScenes(dt: number)
	if #scenes == 0 then
		return
	end
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	local t = os.clock()
	local parts: { BasePart } = {}
	local frames: { CFrame } = {}
	for i = #scenes, 1, -1 do
		local scene = scenes[i]
		local was = scene.shown
		scene.shown += math.clamp(scene.target - scene.shown, -dt / ZoneAtmosphere.Fade, dt / ZoneAtmosphere.Fade)
		if scene.shown ~= was then
			for _, v in scene.visible do
				v.part.Transparency = 1 - (1 - v.alpha) * scene.shown
			end
		end
		if scene.shown <= 0 and scene.target <= 0 then
			scene.model:Destroy()
			table.remove(scenes, i)
			continue
		end
		local cfg = scene.cfg
		for _, mote in scene.motes do
			local at: Vector3
			if cfg and cfg.space == "camera" then
				local drift = (cfg.drift or Vector3.zero) * t
				local sway = (cfg.wobble or 0)
					* Vector3.new(
						math.sin(t * 0.6 + mote.phase),
						math.sin(t * 0.45 + mote.phase * 1.3) * 0.5,
						math.cos(t * 0.5 + mote.phase)
					)
				at = eye + wrap(mote.home + drift + sway, cfg.box or Vector3.new(80, 40, 80))
			else
				at = mote.home
			end
			local turn = if mote.spin ~= 0
				then CFrame.Angles(t * mote.spin + mote.phase, t * mote.spin * 0.7, mote.phase)
				else CFrame.new()
			for _, part in mote.parts do
				table.insert(parts, part)
				table.insert(frames, CFrame.new(at) * turn)
			end
		end
		for _, rig in scene.islands do
			local root = CFrame.new(eye + rig.offset)
			for _, pc in rig.pieces do
				table.insert(parts, pc.part)
				table.insert(frames, root * pc.at)
			end
		end
	end
	if #parts > 0 then
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- ── Смена зоны ──────────────────────────────────────────────────────────────────────────────────────────────────────

local function show(index: number?)
	local profile = if index then ZoneAtmosphere.Profiles[index] else nil
	apply(index, profile)
	if profile and profile.Aurora and index then
		buildAurora(index)
		auroraTarget = 1
	else
		auroraTarget = 0
	end
	-- частицы и острова: прежняя сцена гаснет, новая проявляется
	for _, scene in scenes do
		if scene.index ~= index then
			scene.target = 0
		end
	end
	local has = false
	for _, scene in scenes do
		if scene.index == index and scene.target > 0 then
			has = true
		end
	end
	if profile and index and not has then
		buildScene(index, profile)
	end
end

local function onZone(index: number?)
	current = index
	if held == nil then
		show(index)
	end
end

-- Держать вид зоны index (кадры сравнения): frame — вход зоны на уровне пола (длинная зона вне карты); nil — снова
-- по зоне под игроком.
function ZoneAtmosphereController.Hold(index: number?, frame: CFrame?)
	if index == held and frame == heldFrame then
		return
	end
	-- сцена зоны строится заново: у длинной зоны частицы «zone» стоят над ней, а не над зоной карты
	for _, scene in scenes do
		scene.target = 0
		scene.index = -1
	end
	held, heldFrame = index, frame
	show(if index then index else current)
end

-- Спрятать частицы и острова зоны (бой D139): туман и свет зоны остаются.
function ZoneAtmosphereController.HideScenes(on: boolean)
	scenesAway = on
	placeScenes()
end

-- Переходы света зоны, начатые до грозы: что теперь красит гроза — снять, остальное доиграть.
local function settle()
	for i = #tweens, 1, -1 do
		local target = tweens[i].Instance
		if target and stormy(target) then
			tweens[i]:Cancel()
			table.remove(tweens, i)
			local rest = beyondStorm(target, goals[target] or {})
			if next(rest) ~= nil then
				play(target, rest) -- новый — в конец списка, цикл идёт к началу
			end
		end
	end
end

-- Красит ли вид и солнце (бой D139 — да, гроза сервера — нет).
local function sunny(look: any): boolean
	return look ~= nil and look.Lighting ~= nil and look.Lighting.ClockTime ~= nil
end

function ZoneAtmosphereController.Storm(k: number, flash: number?, air: number?, look: any?)
	k = math.clamp(k, 0, 1)
	if k <= 0 then
		if storm <= 0 then
			return
		end
		storm, stormFlash, stormAir = 0, 0, 1
		stormClean(Lighting)
		stormClean(atmosphere)
		stormClean(clouds)
		stormClean(bloom)
		if stormLook and stormLook.ColorCorrection then
			stormClean(correction)
		end
		swapSky(nil)
		stormLook = nil
		if clouds then
			clouds.Enabled = cloudsOn == true
		end
	else
		local more, less = sunny(look) and not sunny(stormLook), sunny(stormLook) and not sunny(look)
		stormLook = look
		if storm > 0 and more then
			settle() -- бой начался под грозой сервера
		elseif storm > 0 and less then
			-- бой кончился, гроза идёт: солнце, отражения и оттенок снова зоны
			stormClean(Lighting)
			stormClean(atmosphere)
			stormClean(correction)
		end
		if storm <= 0 then
			-- начало: переходы к профилю зоны — сразу к концу (сцена босса идёт спустя секунды после смены зоны)
			settle()
			if not clouds then
				local c = Instance.new("Clouds")
				c.Cover = 0
				c.Parent = workspace.Terrain
				clouds = c
				cloudsOn = false
			elseif cloudsOn == nil then
				cloudsOn = clouds.Enabled
			end
			if clouds and cloudsOn ~= true then
				-- облаков у зоны не было: гроза наползает с пустого неба
				local clean = goals[clouds] or {}
				clean.Cover = 0
				goals[clouds] = clean
			end
		end
		storm, stormFlash, stormAir = k, flash or 0, math.clamp(air or 1, 0, 1)
		stormApply()
	end
	placeScenes()
end

function ZoneAtmosphereController.Init()
	remember()
	ZoneController.Changed:Connect(onZone)
	RunService.Heartbeat:Connect(animateAurora)
	RunService.RenderStepped:Connect(animateScenes)
	-- игрок сменил графику (или в Studio — DevDepthForce): размытие сразу по новому уровню (без перехода)
	local function refreshDepth()
		if depth then
			local far = if depthAllowed() then depthGoal else 0
			depth.FarIntensity = far
			depth.Enabled = far > 0
		end
	end
	pcall(function()
		UserSettings()
			:GetService("UserGameSettings")
			:GetPropertyChangedSignal("SavedQualityLevel")
			:Connect(refreshDepth)
	end)
	workspace:GetAttributeChangedSignal("DevDepthForce"):Connect(refreshDepth)
end

return ZoneAtmosphereController
