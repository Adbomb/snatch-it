-- Синее небо Судной ночи (D119 п. 4): свой ColorCorrectionEffect поверх зонного света (его не трогает, как CaptureGrade).
-- Кадр темнее и синее, но всё видно. Включают по имени причины — Hold("Night", true): настоящая Судная ночь и учебная
-- (п. 6) не мешают друг другу; пока есть хоть одна причина, небо синее. Повторные вызовы безвредны. Числа —
-- UITokens.RaidSky.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))

local T = UITokens.RaidSky

local RaidSky = {}

local reasons: { [string]: true } = {}
local effect: ColorCorrectionEffect? = nil -- появляется при первом включении: ZoneAtmosphereController берёт первый в Lighting

function RaidSky.Hold(reason: string, on: boolean)
	reasons[reason] = if on then true else nil
	local blue = next(reasons) ~= nil
	if not effect then
		if not blue then
			return
		end
		local made = Instance.new("ColorCorrectionEffect")
		made.Name = "RaidSky"
		made.Parent = Lighting
		effect = made
	end
	TweenService:Create(effect :: ColorCorrectionEffect, TweenInfo.new(T.Fade), {
		TintColor = if blue then T.Tint else Color3.new(1, 1, 1),
		Brightness = if blue then T.Brightness else 0,
		Contrast = if blue then T.Contrast else 0,
		Saturation = if blue then T.Saturation else 0,
	}):Play()
end

return RaidSky
