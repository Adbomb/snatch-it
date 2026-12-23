-- D107: примерка в НАСТОЯЩЕЙ зоне до загрузки (Edit, через MCP execute_luau; вставить текст целиком). Временный пол
-- d107_preview.luau врёт — он только для замеров, владельцу его не показывать (владелец, 2026-12-23).
-- MODE = "on" — собрать карту (workspace.__Preview), поставить свет и небо зоны ZONE из Config/ZoneAtmosphere, графику 21
-- и прожектор MonsterLight у каждой модели из MODELS: LOOK = "Scene" (сцена поимки) или "Carry" (в руках); ZONE = nil —
-- музей: свет места и лампа NicheLight над ближайшим к модели постаментом. "off" — убрать всё, вернуть свет, небо, графику 1.
-- Модели ставит вызывающий: d107_preview.luau с ORIGIN на полу зоны (или на постаменте) и без Floor; рядом — принятый вид.
-- Чего нет: частиц зоны и лучей редкости. Зона совпадает с игрой; музей в Edit светлее и холоднее, чем в Play, —
-- тёплый свет музея окончательно смотреть в Play. Прежний свет — в workspace.__ZoneLightSave.
-- Зависит от World/Preview, ZoneAtmosphere, GameConfig.MonsterLight, client World/MonsterLight, PartBuilder (NicheLight).
local MODE = "on"
local ZONE: number? = 8
local LOOK = "Scene"
local MODELS = { "__D107Preview" } -- имена в workspace: у каждой детали верхнего уровня — свой прожектор
local EYE = Vector3.new(-7, -8, -1056) -- откуда смотрит камера кадра: прожектор стоит между ней и монстром

local Lighting = game:GetService("Lighting")
local Shared = game:GetService("ReplicatedStorage").Shared
local World = game:GetService("ServerScriptService").Server.World
local fresh = require(World.FreshRequire) :: any
local FACES = { "SkyboxBk", "SkyboxDn", "SkyboxFt", "SkyboxLf", "SkyboxRt", "SkyboxUp" }
local KEYS = {
	{
		Lighting,
		{ "Ambient", "OutdoorAmbient", "ExposureCompensation", "Brightness", "ClockTime", "GeographicLatitude" },
	},
	{ Lighting, { "EnvironmentDiffuseScale", "EnvironmentSpecularScale", "ColorShift_Top" } },
	{ Lighting:FindFirstChildOfClass("Atmosphere"), { "Color", "Decay", "Density", "Offset", "Haze", "Glare" } },
	{ Lighting:FindFirstChild("ColorCorrection"), { "TintColor", "Brightness", "Contrast", "Saturation" } },
	{ Lighting:FindFirstChildOfClass("BloomEffect"), { "Intensity", "Size", "Threshold" } },
}

local function clear()
	local lamps = workspace:FindFirstChild("__ZoneLamps")
	if lamps then
		lamps:Destroy()
	end
	local save = workspace:FindFirstChild("__ZoneLightSave")
	if not save then
		return
	end
	for i, entry in KEYS do
		for _, key in entry[2] do
			if entry[1] then
				entry[1][key] = save:GetAttribute(`{i}_{key}`)
			end
		end
	end
	local own = Lighting:FindFirstChild("__ZoneSky")
	if own then
		own:Destroy()
	end
	for _, sky in save:GetChildren() do
		sky.Parent = Lighting
	end
	save:Destroy()
end

clear()
if MODE == "off" then
	fresh(World.Preview).Clear()
	settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level01
	return "off"
end

if not workspace:FindFirstChild("__Preview") then
	fresh(World.Preview).Build()
	workspace.__Preview.ArtSlots:Destroy() -- жёлтые метки точек: в игре их нет
end
-- сохраняется вместе с местом нарочно: в нём лежит небо места, потерять его нельзя
local save = Instance.new("Configuration")
save.Name = "__ZoneLightSave"
for i, entry in KEYS do
	for _, key in entry[2] do
		if entry[1] then
			save:SetAttribute(`{i}_{key}`, entry[1][key])
		end
	end
end
save.Parent = workspace
settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21

local config = fresh(Shared.Config.GameConfig)
local profile = ZONE and fresh(Shared.Config.ZoneAtmosphere).Profiles[ZONE]
if profile then
	local groups = { profile, profile, profile.Atmosphere, profile.ColorCorrection, profile.Bloom }
	for i, entry in KEYS do
		for _, key in entry[2] do
			local value = groups[i] and groups[i][key]
			if entry[1] and value ~= nil then
				entry[1][key] = value
			end
		end
	end
	if profile.Sun then -- солнце профиля: ближайшее по сетке, как sunFor в ZoneAtmosphereController
		local best, time, lat = -2, Lighting.ClockTime, Lighting.GeographicLatitude
		for t = 0, 23.75, 0.25 do
			for l = -90, 90, 2.5 do
				Lighting.ClockTime, Lighting.GeographicLatitude = t, l
				local d = Lighting:GetSunDirection():Dot(profile.Sun.dir.Unit)
				if d > best then
					best, time, lat = d, t, l
				end
			end
		end
		Lighting.ClockTime, Lighting.GeographicLatitude = time, lat
	end
	local faces = profile.Sky and profile.Sky.skybox
	if faces and (faces.SkyboxBk or "") ~= "" then
		for _, sky in Lighting:GetChildren() do
			if sky:IsA("Sky") then
				sky.Parent = save
			end
		end
		local sky = Instance.new("Sky") :: any
		sky.Name, sky.Archivable = "__ZoneSky", false
		for _, face in FACES do
			sky[face] = faces[face]
		end
		for key, value in profile.Sky.celestial or {} do
			sky[key] = value
		end
		sky.Parent = Lighting
	end
end

local MonsterLight = fresh(game:GetService("StarterPlayer").StarterPlayerScripts.Client.World.MonsterLight)
local lamps = Instance.new("Folder")
lamps.Name, lamps.Archivable = "__ZoneLamps", false
lamps.Parent = workspace
local count = 0
-- лампа музея: отметить ближайший постамент занятым — верх и лампу меняет PartBuilder (refreshPlace), как в игре
local function niche(centre: Vector3)
	local best, near = nil, math.huge
	for _, light in workspace.__Preview.Plots:GetDescendants() do
		if light.Name == "NicheLight" then
			local far = (light.Parent.WorldPosition - centre).Magnitude
			if far < near then
				best, near = light, far
			end
		end
	end
	if best and near < best.Range then
		local showcase = best.Parent.Parent
		showcase:SetAttribute("Open", true)
		showcase:SetAttribute("Occupied", true)
		count += 1
	end
end
local dark = MonsterLight.Dark(ZONE)
local look = config.MonsterLight[LOOK]
local power = if LOOK == "Scene" then MonsterLight.Power(ZONE) else MonsterLight.CarryPower(ZONE)
for _, name in MODELS do
	for _, item in (workspace:FindFirstChild(name) or lamps):GetChildren() do
		local centre, size
		if item:IsA("Model") then
			local box, whole = item:GetBoundingBox()
			centre, size = box.Position, whole
		elseif item:IsA("BasePart") and item.Name ~= "Floor" then
			centre, size = item.Position, item.Size
		end
		if centre and dark then
			MonsterLight.New(lamps, look, power):Place(centre, size, EYE)
			count += 1
		elseif centre and not ZONE then
			niche(centre)
		end
	end
end
return `зона {ZONE or "нет, музей"}, Ambient {Lighting.Ambient:ToHex()}, OutdoorAmbient {Lighting.OutdoorAmbient:ToHex()}, `
	.. `ламп {count} ({if ZONE then LOOK else "NicheLight"})`
