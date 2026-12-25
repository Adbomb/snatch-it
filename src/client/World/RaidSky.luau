-- Синее небо Судной ночи (D119 п. 4), вполсилы — лунной (D126 п. 11): свой ColorCorrectionEffect поверх зонного света
-- (его не трогает, как CaptureGrade). Кадр темнее и синее, но всё видно. Включают по имени причины — Hold("Night", 1),
-- 0 — выключить: настоящая ночь и учебная (п. 6) не мешают друг другу; небо — по самой сильной причине. Повторные
-- вызовы безвредны. Числа — UITokens.RaidSky.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))

local T = UITokens.RaidSky

local RaidSky = {}

local reasons: { [string]: number } = {}
local effect: ColorCorrectionEffect? = nil -- появляется при первом включении: ZoneAtmosphereController берёт первый в Lighting

-- share — доля синевы: 1 — Судная ночь, 0 — причины больше нет.
function RaidSky.Hold(reason: string, share: number)
	reasons[reason] = if share > 0 then share else nil
	local blue = 0
	for _, other in reasons do
		blue = math.max(blue, other)
	end
	if not effect then
		if blue <= 0 then
			return
		end
		local made = Instance.new("ColorCorrectionEffect")
		made.Name = "RaidSky"
		made.Parent = Lighting
		effect = made
	end
	TweenService:Create(effect :: ColorCorrectionEffect, TweenInfo.new(T.Fade), {
		TintColor = Color3.new(1, 1, 1):Lerp(T.Tint, blue),
		Brightness = T.Brightness * blue,
		Contrast = T.Contrast * blue,
		Saturation = T.Saturation * blue,
	}):Play()
end

return RaidSky
