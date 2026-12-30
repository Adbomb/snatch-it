-- Пар из пасти босса и свет его карт (D142 п. 18, новый Йети): сколько — каналы клипов «levels» (Shared/BossClips.Level).
--   New(модель, скелет, масштаб) — у босса зоны и на крыше (Controllers/BossAnimController): Step(вход позы) каждый кадр — пар по
--     каналу «Breath» и сила свечения карт по каналам групп rig.Glow (трещины груди и рук, глаза и пасть); Rest() — его не видно.
--   Steam(модель, масштаб) — только пар: второй акт показа (Controllers/ThrowController), Show(0…1).
-- Пар — частицы на точке «Breath» (ставит BossService по rig.Breath: место в пасти и направление), текстура встроенная: ничего не
-- загружаем. Свойства меняются ступенями, а не каждый кадр. Зависит от Shared/BossClips.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BossClips = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("BossClips"))

local POINT = "Breath"
local TEXTURE = "rbxasset://textures/particles/smoke_main.dds" -- встроенная текстура Roblox
local COLOR = ColorSequence.new(Color3.fromHex("D8EEF8"), Color3.fromHex("A8D4E8")) -- морозный: белый с голубым
-- размеры — в стадах босса зоны (масштаб 1), как в ролике движений (scripts/bosses2/yeti_film.py)
local SIZE = { { 0, 0.9 }, { 0.35, 2.9 }, { 1, 5 } }
-- прозрачность за жизнь клуба: гуще всего у самой пасти. Плотнее нельзя — днём на крыше струя выгорала в белое пятно (подобрано в Studio)
local FADE = { { 0, 0.5 }, { 0.15, 0.62 }, { 0.5, 0.8 }, { 1, 1 } }
local RATE, LIFE = 34, NumberRange.new(0.8, 1.2) -- клубов в секунду в полную силу
local SPEED, SPREAD, DRAG, RISE = NumberRange.new(10, 14), 9, 1.7, 1.2
local STEP = 0.1 -- ступень силы пара и света

export type Steam = { Show: (self: Steam, level: number) -> () }
export type Breath = { Step: (self: Breath, input: any) -> (), Rest: (self: Breath) -> () }

local BossBreath = {}

local function sequence(rows: { { number } }, k: number): NumberSequence
	local keys = {}
	for _, row in rows do
		table.insert(keys, NumberSequenceKeypoint.new(row[1], row[2] * k))
	end
	return NumberSequence.new(keys)
end

local function step(value: number): number
	return math.floor(value / STEP + 0.5) * STEP
end

-- Пар модели; nil — у этого босса его нет.
function BossBreath.Steam(model: Instance, scale: number): Steam?
	local point = model:FindFirstChild(POINT, true)
	if not point or not point:IsA("Attachment") then
		return nil
	end
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Steam"
	emitter.Texture = TEXTURE
	emitter.Color = COLOR
	emitter.LightEmission = 0 -- сам не светится: свет зоны и так яркий
	emitter.LightInfluence = 1
	emitter.EmissionDirection = Enum.NormalId.Front
	emitter.SpreadAngle = Vector2.new(SPREAD, SPREAD)
	emitter.Size = sequence(SIZE, scale)
	emitter.Transparency = sequence(FADE, 1)
	emitter.Lifetime = LIFE
	emitter.Speed = NumberRange.new(SPEED.Min * scale, SPEED.Max * scale)
	emitter.Acceleration = Vector3.new(0, RISE * scale, 0)
	emitter.Drag = DRAG
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.RotSpeed = NumberRange.new(-25, 25)
	emitter.Rate = 0
	emitter.Enabled = false
	emitter.Parent = point
	local shown = 0
	local self = {}
	function self.Show(_self: Steam, level: number)
		local now = step(math.clamp(level, 0, 1))
		if now == shown then
			return
		end
		shown = now
		emitter.Rate = RATE * now
		emitter.Enabled = now > 0
	end
	return self
end

-- Пар и свет босса со скелетом rig; nil — у скелета нет ни того, ни другого.
function BossBreath.New(model: Instance, rig: any, scale: number): Breath?
	if not rig.Breath and not rig.Glow then
		return nil
	end
	local steam: Steam? = nil
	if rig.Breath then
		local part = model:WaitForChild(rig.Breath.Part, 10)
		if part and part:WaitForChild(POINT, 10) then
			steam = BossBreath.Steam(part, scale)
		end
	end
	-- карты группы и их своя сила свечения (Looks, scripts/make_looks.py)
	local glow: { [string]: { cards: { [any]: number }, shown: number } } = {}
	for _, group in rig.Glow or {} do
		local cards = {}
		for name, info in rig.Parts do
			local part = info.map == group and model:FindFirstChild(name)
			local card = part and part:FindFirstChildOfClass("SurfaceAppearance")
			if card then
				cards[card] = card.EmissiveStrength
			end
		end
		glow[group] = { cards = cards, shown = 1 }
	end
	local self = {}
	function self.Step(_self: Breath, input: any)
		if steam then
			steam:Show(BossClips.Level(rig, input, POINT, 0))
		end
		for group, entry in glow do
			local now = step(BossClips.Level(rig, input, group, 1))
			if now ~= entry.shown then
				entry.shown = now
				for card, own in entry.cards do
					card.EmissiveStrength = own * now
				end
			end
		end
	end
	function self.Rest(_self: Breath)
		if steam then
			steam:Show(0)
		end
	end
	return self
end

return BossBreath
