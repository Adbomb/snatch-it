--!strict
-- Надписи и звук боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, раздел 7): «SOMETHING ELSE…», имя и шанс на рёве,
-- «CAUGHT!», карточка в конце, линии скорости, запасные звуки в миги ударов и глаза пса в кристалле Ловибума (2.5).
-- Тексты даёт ThrowController (api.title), рисует UI/ThrowHud; здесь — только время. Своего баланса нет.
-- Зависит от Shared/BossFightClip (время), Config/BossFight, Config/BossFightBody, Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Body = require(Shared:WaitForChild("Config"):WaitForChild("BossFightBody"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))

local BossFightText = {}
BossFightText.__index = BossFightText

local S = Data.DogScale
local BANNER = { 1.38, 4.33 }
local TITLE = { 7.78, 10.15 }
local TITLE_IN, TITLE_GROW, TITLE_OUT = 0.28, 0.4, 9.84 -- появление, полёт имени, начало угасания
-- конец (D140): «CAUGHT!» — на ударе, карточка — следом, обе гаснут, пока камера уходит в тучи
local CAUGHT = { 46.277, 47.75 }
local CAUGHT_OUT = 47.55
local CARD, CARD_IN = { 47.75, 49.75 }, 0.2
local CARD_OUT = 49.35
-- линии скорости: окно и куда сходятся
local SPEED = {
	{ 4.88, 6.17, "look" },
	{ 7.78, 9.31, "jaw" },
	{ 13.79, 14.53, "look" },
	{ 15.68, 16.55, "look" },
	{ 26.90, 27.80, "look" },
	{ 37.943, 39.61, "ball" },
}
local SPEED_MAX, SPEED_RAMP = 0.24, 0.15
-- удары: при дорожке — только метка для замера, без неё — запасной звук
local SOUNDS = {
	{ 6.234, "Land" },
	{ 7.779, "Roar" },
	{ 12.349, "Land" },
	{ 13.22, "Yank" },
	{ 13.52, "Crack" },
	{ 19.428, "Land" },
	{ 22.856, "Crack" },
	{ 23.158, "Roar" },
	{ 27.804, "Land" },
	{ 36.277, "Yank" },
	{ 37.943, "Yank" },
	{ 39.61, "Crack" },
	{ 46.277, "StingCaught" },
	{ 51.277, "Crack" },
}
-- глаза пса в кристалле: окна, моргания, место в осях Ловибума, размеры в стадах
local EYES = { { 40.7, 48.5 } }
local BLINKS = { 41.05, 41.277, 42.3, 42.943, 43.9, 44.61, 45.7, 45.85, 46.277, 47.6 }
local EYE_AT = Vector3.new(0, 0.52, 0.62)
local EYE_BOX, EYE_GAP = Vector2.new(0.9, 0.42), 0.205
local EYE_DARK, EYE_AMBER = Vector2.new(0.37, 0.25), Vector2.new(0.29, 0.185)

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / (b - a), 0, 1)
end

local function plate(parent: Instance, side: number, size: Vector2, color: Color3, layer: number): Frame
	local own = Instance.new("Frame")
	own.BorderSizePixel = 0
	own.BackgroundColor3 = color
	own.AnchorPoint = Vector2.new(0.5, 0.5)
	own.Position = UDim2.fromScale(0.5 + side * EYE_GAP / EYE_BOX.X, 0.5)
	own.Size = UDim2.fromScale(size.X / EYE_BOX.X, size.Y / EYE_BOX.Y)
	own.Rotation = -side * math.deg(0.22)
	own.ZIndex = layer
	own.Parent = parent
	return own
end

function BossFightText.New(context: any): any
	local self: any = setmetatable({
		api = context.api,
		hud = context.api.hud,
		feet = context.feet,
	}, BossFightText)
	-- глаза — на экране, а не BillboardGui: в показе тот не рисуется
	local gui = Instance.new("ScreenGui")
	gui.Name = "BossFightEyes"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = -2
	gui.Enabled = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local box = Instance.new("Frame")
	box.BackgroundTransparency = 1
	box.AnchorPoint = Vector2.new(0.5, 0.5)
	box.Parent = gui
	self.eyes = { gui = gui, box = box, plates = {} }
	for _, side in { -1, 1 } do
		table.insert(
			self.eyes.plates,
			{ frame = plate(box, side, EYE_DARK, Color3.fromHex("3A1C08"), 1), size = EYE_DARK }
		)
		table.insert(
			self.eyes.plates,
			{ frame = plate(box, side, EYE_AMBER, Color3.fromHex("FFB52E"), 2), size = EYE_AMBER }
		)
	end
	return self
end

function BossFightText.Destroy(self: any)
	self.eyes.gui:Destroy()
	self.hud.Banner(false)
	self.hud.Caught(false)
	self.hud.FightCard(nil)
	self.hud.Speed(0)
end

-- Точка сцены → доли экрана.
local function onScreen(frame: any, p: Vector3): Vector2
	local at = frame.cam:PointToObjectSpace(p)
	local view = workspace.CurrentCamera.ViewportSize
	local k = 0.5 / (math.max(0.5, -at.Z) * math.tan(math.rad(frame.fov / 2)))
	return Vector2.new(0.5 + at.X * k * view.Y / math.max(1, view.X), 0.5 - at.Y * k)
end

local function speed(self: any, t: number, frame: any)
	for _, own in SPEED :: { any } do
		if t >= own[1] and t < own[2] then
			local p = if own[3] == "jaw"
				then frame.dog.Head * (Body.Speed * S)
				elseif own[3] == "ball" then frame.ball.Position
				else frame.pose.look
			local k = math.min(ramp(t, own[1], own[1] + SPEED_RAMP), 1 - ramp(t, own[2] - SPEED_RAMP, own[2]))
			self.hud.Speed(SPEED_MAX * k, onScreen(frame, p))
			return
		end
	end
	self.hud.Speed(0)
end

local function eyes(self: any, t: number, frame: any)
	local shown = 0
	for _, own in EYES do
		shown = math.max(shown, math.min(ramp(t, own[1], own[1] + 0.1), 1 - ramp(t, own[2], own[2] + 0.1)))
	end
	self.eyes.gui.Enabled = shown > 0.01
	if shown <= 0.01 then
		return
	end
	local open = 1
	for _, at in BLINKS do
		open = math.min(open, math.max(0.12, math.abs(t - at) / 0.06))
	end
	local p = frame.ball * (EYE_AT * frame.pose.ballScale)
	local at = onScreen(frame, p)
	local deep = math.max(0.5, -frame.cam:PointToObjectSpace(p).Z)
	local px = workspace.CurrentCamera.ViewportSize.Y / (2 * deep * math.tan(math.rad(frame.fov / 2))) -- точек в стаде
	self.eyes.box.Position = UDim2.fromScale(at.X, at.Y)
	self.eyes.box.Size = UDim2.fromOffset(EYE_BOX.X * px, EYE_BOX.Y * px)
	for _, own in self.eyes.plates do
		own.frame.Size = UDim2.fromScale(own.size.X / EYE_BOX.X, own.size.Y / EYE_BOX.Y * open)
		own.frame.BackgroundTransparency = 1 - shown
	end
end

-- Надпись включается один раз на входе в своё окно.
local function window(self: any, key: string, on: boolean, show: (boolean) -> ())
	if (self[key] == true) ~= on then
		self[key] = on
		show(on)
	end
end

function BossFightText.Step(self: any, frame: any)
	local t = frame.t
	local T = UITokens.Throw
	window(self, "banner", t >= BANNER[1] and t < BANNER[2], function(on)
		self.hud.Banner(on, nil, if on then T.BannerFight else nil)
	end)
	window(self, "title", t >= TITLE[1] and t < TITLE[2], function(on)
		if on then
			self.api.title(false)
		else
			self.hud.FightCard(nil)
		end
	end)
	if self.title then
		local late = 1 - ramp(t, TITLE[1], TITLE[1] + TITLE_GROW)
		self.hud.FightFade(
			ramp(t, TITLE[1], TITLE[1] + TITLE_IN) * (1 - ramp(t, TITLE_OUT, TITLE[2])),
			1 + 0.5 * late * late
		)
	end
	window(self, "caught", t >= CAUGHT[1] and t < CAUGHT[2], function(on)
		self.hud.Caught(on, if on then T.CaughtFight else nil)
	end)
	if self.caught then
		self.hud.CaughtFade(1 - ramp(t, CAUGHT_OUT, CAUGHT[2]))
	end
	window(self, "card", t >= CARD[1] and t < CARD[2], function(on)
		if on then
			self.api.title(true)
		else
			self.hud.FightCard(nil)
		end
	end)
	if self.card then
		self.hud.FightFade(ramp(t, CARD[1], CARD[1] + CARD_IN) * (1 - ramp(t, CARD_OUT, CARD[2])), 1)
	end
	speed(self, t, frame)
	eyes(self, t, frame)
	-- время переставили (стоп-кадр Studio) — пропущенное не доигрывать
	if t - frame.was < 0.5 then
		for _, hit in SOUNDS :: { any } do
			if hit[1] > frame.was and hit[1] <= t then
				self.api.sound(hit[2])
			end
		end
	end
end

return BossFightText
