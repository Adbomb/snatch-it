-- D107: нейтральный свет для сверки цвета с листом (Edit, через MCP execute_luau; вставить текст целиком).
-- MODE = "on" — запомнить свет места и включить нейтральный, график 21; "off" — вернуть всё как было, график 1.
-- Нейтральный = белые ambient и солнце, без дымки, цветокоррекции и Retro: серая карточка 808080 видна как 7F7F7F.
-- Прежние значения лежат в workspace.__NeutralSave (не сохраняется вместе с местом).
local MODE = "on"

local Lighting = game:GetService("Lighting")
local NEUTRAL = {
	[Lighting] = {
		Ambient = Color3.new(0.85, 0.85, 0.85),
		OutdoorAmbient = Color3.new(0.85, 0.85, 0.85),
		Brightness = 1.4,
		EnvironmentDiffuseScale = 0,
		EnvironmentSpecularScale = 0,
		ExposureCompensation = 0,
	},
	[Lighting.Atmosphere] = { Density = 0, Haze = 0 },
	[Lighting.ColorCorrection] = { Enabled = false },
	[Lighting.ColorGrading] = { Enabled = false },
	[Lighting.Bloom] = { Enabled = false },
	[Lighting.SunRays] = { Enabled = false },
}
local save = workspace:FindFirstChild("__NeutralSave")
if MODE == "on" and not save then
	save = Instance.new("Configuration")
	save.Name, save.Archivable = "__NeutralSave", false
	for obj, props in NEUTRAL do
		for key in props do
			save:SetAttribute(`{obj.Name}_{key}`, obj[key])
		end
	end
	save.Parent = workspace
end
assert(save, "прежний свет не запомнен")
for obj, props in NEUTRAL do
	for key, value in props do
		obj[key] = if MODE == "on" then value else save:GetAttribute(`{obj.Name}_{key}`)
	end
end
settings().Rendering.EditQualityLevel = if MODE == "on" then Enum.QualityLevel.Level21 else Enum.QualityLevel.Level01
if MODE == "off" then
	save:Destroy()
end
return MODE
