--!strict
-- Эффекты поимки и показа (D75, набор «Поимка», решение владельца 2026-11-29): слои частиц на событиях (ядро,
-- искры, дым — 2–3 эмиттера), ударная волна-кольцо по полу, вихрь вокруг существа, мягкое свечение, блики плиты
-- этажа, светящиеся трещины на Ловибуме (3 стадии) и пост-эффекты у бросающего (Bloom, «удар» насыщенности,
-- размытие фона, замедление). Текстуры белые — цвет задаёт событие. Нет своей текстуры (ID пуст) — встроенная.
-- Бюджет частиц и низкая графика — Config/CaptureVfx. Только показ, только у бросающего.
-- Зависит от Config/CaptureVfx.

local Debris = game:GetService("Debris")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("CaptureVfx"))

local CaptureVfx = {}

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
end

-- Своя текстура набора или встроенная запасная (или nil).
function CaptureVfx.Texture(key: string): string?
	local id = (Config.Textures :: any)[key]
	if type(id) == "string" and id ~= "" then
		return if string.find(id, "://") then id else "rbxassetid://" .. id
	end
	return (Config.Fallback :: any)[key]
end

-- Есть ли своя текстура (не запасная).
function CaptureVfx.Has(key: string): boolean
	local id = (Config.Textures :: any)[key]
	return type(id) == "string" and id ~= ""
end

-- Среднее время кадра (Stats.FrameTime), секунд: копится, пока игра идёт, — по нему решается лёгкая версия.
local frameTime = 0
local decided: boolean? = nil -- решение на всю сцену (Decide), nil — считать каждый раз

-- Лёгкая ли версия (D138), чистая логика: level — уровень графики игрока (0 — «Автоматически»), touch — сенсорный
-- экран без клавиатуры, frame — среднее время кадра, с. Уровень 1…Low.Level — лёгкая; «Автоматически» на телефоне —
-- тоже (раньше считалось высокой графикой); иначе — если кадр в среднем не короче Low.FrameTime.
function CaptureVfx.IsLow(level: number, touch: boolean, frame: number): boolean
	if level >= 1 and level <= Config.Low.Level then
		return true
	end
	return (level < 1 and touch) or frame >= Config.Low.FrameTime
end

-- Низкая графика. Только в Studio: атрибут workspace.VfxQuality «High» / «Low» подменяет решение для записей и сравнений
-- (Studio владельца стоит на графике 1, её не меняем — docs/memory/BUGS.md).
function CaptureVfx.Low(): boolean
	local forced = if RunService:IsStudio() then workspace:GetAttribute("VfxQuality") else nil
	if forced == "High" or forced == "Low" then
		return forced == "Low"
	end
	if decided ~= nil then
		return decided
	end
	local ok, level = pcall(function()
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	return CaptureVfx.IsLow(if ok and type(level) == "number" then level else 0, touch, frameTime)
end

-- Решить один раз на всю сцену (до Clear): посреди сцены версия не меняется.
function CaptureVfx.Decide()
	decided = nil
	decided = CaptureVfx.Low()
end

-- ── бюджет частиц ───────────────────────────────────────────────────────────────────────────────────────────────────
local live: { { n: number, untilAt: number } } = {}
local function budget(want: number, life: number): number
	local now = os.clock()
	local used = 0
	for i = #live, 1, -1 do
		if live[i].untilAt <= now then
			table.remove(live, i)
		else
			used += live[i].n
		end
	end
	local n = math.max(0, math.min(want, Config.Budget - used))
	if n > 0 then
		table.insert(live, { n = n, untilAt = now + life })
	end
	return n
end

-- Бюджет для частиц мимо набора (D138): просят want штук на life секунд — сколько можно (0…want).
function CaptureVfx.Reserve(want: number, life: number): number
	return budget(want, life)
end

-- ── слои событий ────────────────────────────────────────────────────────────────────────────────────────────────────
local function layerEmitter(anchor: BasePart, spec: any, color: Color3, scale: number): ParticleEmitter?
	local texture = CaptureVfx.Texture(spec.layer)
	if not texture then
		return nil
	end
	local e = Instance.new("ParticleEmitter")
	e.Texture = texture
	e.Rate = 0
	e.LightInfluence = 0
	local size = spec.size * scale
	if spec.layer == "Dust" then
		e.Color = ColorSequence.new(Color3.fromRGB(236, 228, 212))
		e.LightEmission = 0
		e.Transparency = if spec.hold -- плотная пыль: эту долю жизни непрозрачна
			then NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0),
				NumberSequenceKeypoint.new(spec.hold, 0),
				NumberSequenceKeypoint.new(1, 1),
			})
			else NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) })
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.6), NumberSequenceKeypoint.new(1, size) })
		e.Drag = 4
		e.Acceleration = Vector3.new(0, 2, 0)
		if CaptureVfx.Has("Dust") then
			e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
			e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		end
	elseif spec.layer == "Glow" then
		e.Color = ColorSequence.new(color)
		e.LightEmission = 1
		e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 1) })
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.5), NumberSequenceKeypoint.new(1, size) })
	else -- Spark
		e.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
		e.LightEmission = 1
		e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(1, 1) })
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size), NumberSequenceKeypoint.new(1, 0) })
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = NumberRange.new(-180, 180)
		e.Drag = 3
	end
	e.Lifetime = NumberRange.new(spec.life * 0.7, spec.life)
	e.Speed = NumberRange.new(spec.speed * 0.5, spec.speed)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Parent = anchor
	return e
end

-- Ударная волна-кольцо по полу: плоская деталь с текстурой кольца (или прежний диск), растёт и гаснет.
-- Возвращает шаг кадра (dt) → false, когда кончилась.
function CaptureVfx.Ring(
	parent: Instance,
	at: Vector3,
	color: Color3,
	from: number,
	to: number,
	seconds: number
): (number) -> boolean
	local part = Instance.new("Part")
	part.Name = "Shock"
	ghost(part)
	part.Parent = parent
	local decal: Decal? = nil
	if CaptureVfx.Has("Shock") then
		local d = Instance.new("Decal")
		d.Texture = CaptureVfx.Texture("Shock") :: string
		d.Face = Enum.NormalId.Top
		d.Color3 = color
		d.Parent = part
		decal = d
	else
		part.Shape = Enum.PartType.Cylinder
		part.Material = Enum.Material.SmoothPlastic
		part.Color = color
	end
	local t = 0
	return function(dt: number): boolean
		t += dt
		local k = math.clamp(t / seconds, 0, 1)
		local eased = 1 - (1 - k) ^ 3
		local d = (from + (to - from) * eased) * 2
		if decal then
			part.Size = Vector3.new(d, 0.05, d)
			part.CFrame = CFrame.new(at + Vector3.new(0, 0.15, 0))
			decal.Transparency = 0.05 + 0.95 * k
		else
			part.Size = Vector3.new(0.12, d, d)
			part.CFrame = CFrame.new(at + Vector3.new(0, 0.12, 0)) * CFrame.Angles(0, 0, math.rad(90))
			part.Transparency = 0.45 + 0.55 * k
		end
		if t >= seconds then
			part:Destroy()
			return false
		end
		return true
	end
end

-- Событие показа: слои частиц (ядро, искры, дым) в точке at; кольцо — шаг кадра (или nil). scale — размер события.
function CaptureVfx.Event(
	parent: Instance,
	kind: string,
	at: Vector3,
	color: Color3,
	scale: number?,
	hold: number? -- на столько секунд дольше живёт источник: частицы замедлены (TimeScale)
): ((number) -> boolean)?
	local spec = (Config.Events :: any)[kind]
	if not spec then
		return nil
	end
	local k = scale or 1
	local low = CaptureVfx.Low()
	local anchor = Instance.new("Part")
	anchor.Name = "Fx" .. kind
	anchor.Size = Vector3.new(0.4, 0.4, 0.4)
	anchor.CFrame = CFrame.new(at)
	ghost(anchor)
	anchor.Parent = parent
	local longest = 0
	for _, layer in spec.layers do
		if
			not (
				low
				and layer.layer == "Dust"
				and kind ~= "Dust"
				and kind ~= "Land"
				and kind ~= "Thud"
				and kind ~= "Paw"
			)
		then
			local count = math.ceil(layer.count * (if low then Config.Low.Particles else 1))
			count = budget(count, layer.life)
			local e = if count > 0 then layerEmitter(anchor, layer, color, k) else nil
			if e then
				e:Emit(count)
				longest = math.max(longest, layer.life)
			end
		end
	end
	Debris:AddItem(anchor, longest + 0.3 + (hold or 0))
	local r = spec.ring
	if r then
		return CaptureVfx.Ring(parent, at, color, r.from * k, r.to * k, r.time)
	end
	return nil
end

-- Вихрь-спираль вокруг существа (флипбук OneShot, лицом к камере): центр at, рост height.
function CaptureVfx.Swirl(parent: Instance, at: Vector3, height: number, color: Color3)
	if CaptureVfx.Low() or not CaptureVfx.Has("Swirl") then
		return
	end
	local anchor = Instance.new("Part")
	anchor.Name = "FxSwirl"
	anchor.Size = Vector3.new(0.4, 0.4, 0.4)
	anchor.CFrame = CFrame.new(at)
	ghost(anchor)
	anchor.Parent = parent
	local S = Config.Swirl
	local e = Instance.new("ParticleEmitter")
	e.Texture = CaptureVfx.Texture("Swirl") :: string
	e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
	e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	e.Color = ColorSequence.new(color)
	e.LightEmission = 1
	e.LightInfluence = 0
	e.Rate = 0
	e.Speed = NumberRange.new(0)
	e.Lifetime = NumberRange.new(S.Life)
	e.Size = NumberSequence.new(height * S.Size)
	e.Rotation = NumberRange.new(0, 360)
	e.Transparency = NumberSequence.new(0.1)
	e.Parent = anchor
	e:Emit(budget(S.Count, S.Life))
	Debris:AddItem(anchor, S.Life + 0.2)
end

-- Мягкое свечение (билборд за предметом): Set(at, size, alpha) каждый кадр, Destroy.
export type Glow = { Set: (self: Glow, at: Vector3, size: number, alpha: number) -> (), Destroy: (self: Glow) -> () }
function CaptureVfx.Glow(parent: Instance, color: Color3): Glow?
	local texture = if CaptureVfx.Has("Glow") then CaptureVfx.Texture("Glow") else nil
	if not texture then
		return nil
	end
	local anchor = Instance.new("Part")
	anchor.Name = "FxGlow"
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	ghost(anchor)
	anchor.Parent = parent
	local board = Instance.new("BillboardGui")
	board.LightInfluence = 0
	board.Parent = anchor
	local image = Instance.new("ImageLabel")
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = texture
	image.ImageColor3 = color
	image.Parent = board
	local handle = {}
	function handle.Set(_self: Glow, at: Vector3, size: number, alpha: number)
		anchor.CFrame = CFrame.new(at)
		board.Size = UDim2.fromScale(size, size)
		image.ImageTransparency = 1 - math.clamp(alpha, 0, 1) * (1 - Config.Glow.Alpha)
	end
	function handle.Destroy(_self: Glow)
		anchor:Destroy()
	end
	return handle :: any
end

-- Блики плиты этажа (Золотой и выше): эмиттер на верхней детали плиты top.
function CaptureVfx.PlateGlints(top: BasePart, floor: string, color: Color3)
	local spec = (Config.Plate :: any)[floor]
	if not spec or CaptureVfx.Low() or not CaptureVfx.Has(spec.texture) then
		return
	end
	local e = Instance.new("ParticleEmitter")
	e.Name = "PlateGlints"
	e.Texture = CaptureVfx.Texture(spec.texture) :: string
	e.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
	e.LightEmission = 1
	e.LightInfluence = 0
	e.Rate = spec.rate
	e.Shape = Enum.ParticleEmitterShape.Disc
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.EmissionDirection = Enum.NormalId.Right -- у лежачего цилиндра «вверх» — ось X
	if spec.texture == "Shimmer" then
		e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid2x2
		e.FlipbookMode = Enum.ParticleFlipbookMode.Random
		e.Speed = NumberRange.new(1, 2)
		e.Lifetime = NumberRange.new(1.2, 1.8)
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.3),
			NumberSequenceKeypoint.new(1, 1),
		})
	else
		e.Speed = NumberRange.new(0)
		e.Lifetime = NumberRange.new(0.4, 0.7)
		e.Rotation = NumberRange.new(-15, 15)
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.4, 0),
			NumberSequenceKeypoint.new(1, 1),
		})
	end
	e.Size = NumberSequence.new(spec.size)
	e.Parent = top -- на диске верхней детали плиты
end

-- ── трещины (по попыткам босса, 3 стадии) ──────────────────────────────────────────────────────────────────────────
-- Та же форма, что CaptureFx.Cracks: Add — следующая стадия, Place(centre, radius, glow) — каждый кадр.
function CaptureVfx.Cracks(parent: Instance, color: Color3): any
	local anchor = Instance.new("Part")
	anchor.Name = "FxCracks"
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	ghost(anchor)
	anchor.Parent = parent
	local board = Instance.new("BillboardGui")
	board.LightInfluence = 0
	board.Parent = anchor
	local image = Instance.new("ImageLabel")
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = CaptureVfx.Texture("Cracks") or ""
	image.ImageColor3 = color
	image.ImageRectSize = Vector2.new(512, 512) -- ячейка cracks_3x1
	image.Visible = false
	image.Parent = board
	-- вспышка света из трещин на каждой новой стадии
	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = 5 -- светит на Ловибум, а не на босса рядом (дизайнер 2026-11-29: босс пересвечивался)
	light.Brightness = 0
	light.Shadows = false
	light.Parent = anchor
	local stage = 0
	local flashAt = -10
	local handle = {}
	function handle.Add(_self: any, _count: number)
		stage = math.min(3, stage + 1)
		image.ImageRectOffset = Vector2.new(512 * (stage - 1), 0)
		image.Visible = true
		flashAt = os.clock()
	end
	function handle.Place(_self: any, centre: CFrame, radius: number, glow: number)
		-- чуть ближе к камере, чем центр шара: трещины на видимой стороне
		anchor.CFrame = centre * CFrame.new(0, 0, radius * 0.6)
		local flash = math.max(0, 1 - (os.clock() - flashAt) / 0.35)
		board.Size = UDim2.fromScale(radius * (1.9 + 0.3 * flash), radius * (1.9 + 0.3 * flash))
		image.ImageTransparency = 1 - math.clamp(math.max(glow, flash), 0, 1)
		light.Brightness = 3 * flash
	end
	function handle.Destroy(_self: any)
		anchor:Destroy()
	end
	return handle
end

-- ── пост-эффекты у бросающего ───────────────────────────────────────────────────────────────────────────────────────
local bloom: BloomEffect? = nil
local punch: ColorCorrectionEffect? = nil
local focus: DepthOfFieldEffect? = nil
local bloomUntil, punchUntil = 0, 0

-- Bloom на вспышке (держится Post.Bloom.Time).
function CaptureVfx.Bloom()
	if CaptureVfx.Low() then
		return
	end
	local B = Config.Post.Bloom
	if not bloom then
		local b = Instance.new("BloomEffect")
		b.Name = "ThrowBloom"
		b.Parent = Lighting
		bloom = b
	end
	(bloom :: BloomEffect).Intensity = B.Intensity;
	(bloom :: BloomEffect).Size = B.Size;
	(bloom :: BloomEffect).Threshold = B.Threshold
	bloomUntil = os.clock() + B.Time
end

-- «Удар»: насыщенность и контраст вверх на Post.Punch.Time.
function CaptureVfx.Punch()
	if not punch then
		local c = Instance.new("ColorCorrectionEffect")
		c.Name = "ThrowPunch"
		c.Parent = Lighting
		punch = c
	end
	punchUntil = os.clock() + Config.Post.Punch.Time
end

-- Размытие фона (босс): distance — до босса; nil — убрать.
function CaptureVfx.Focus(distance: number?)
	if not distance or CaptureVfx.Low() then
		if focus then
			focus:Destroy()
			focus = nil
		end
		return
	end
	if not focus then
		local f = Instance.new("DepthOfFieldEffect")
		f.Name = "ThrowFocus"
		f.FarIntensity = Config.Post.Focus.FarIntensity
		f.NearIntensity = Config.Post.Focus.NearIntensity
		f.InFocusRadius = Config.Post.Focus.InFocus
		f.Parent = Lighting
		focus = f
	end
	(focus :: DepthOfFieldEffect).FocusDistance = distance
end

-- Каждый кадр: гаснут Bloom и «удар», копится среднее время кадра.
function CaptureVfx.Update()
	local now = os.clock()
	local frame = Stats.FrameTime
	if frame > 0 and frame < 1 then
		frameTime = if frameTime > 0 then frameTime + (frame - frameTime) * Config.Low.FrameShare else frame
	end
	if bloom then
		local k = math.clamp((bloomUntil - now) / Config.Post.Bloom.Time, 0, 1)
		bloom.Intensity = Config.Post.Bloom.Intensity * k
		bloom.Enabled = k > 0
	end
	if punch then
		local P = Config.Post.Punch
		local k = math.clamp((punchUntil - now) / P.Time, 0, 1)
		punch.Saturation = P.Saturation * k
		punch.Contrast = P.Contrast * k
		punch.Enabled = k > 0
	end
end

-- Конец показа: пост-эффекты убраны.
function CaptureVfx.Clear()
	for _, e in { bloom, punch, focus } do
		if e then
			e:Destroy()
		end
	end
	bloom, punch, focus = nil, nil, nil
	decided = nil
	table.clear(live)
end

return CaptureVfx
