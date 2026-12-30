-- Мягкий свет у монстра в тёмной зоне (D110 п. 4): по месту, а не по виду — в сцене поимки (ThrowController) и у монстра
-- в руках (Controllers/MonsterLightController). Светлые зоны и музей его не включают. Источник — невидимая деталь этого
-- клиента без теней; стоит между монстром и камерой (свет изнутри тела его не освещает), место и дальность — от размера
-- монстра. В руках — PointLight чуть выше; в сцене поимки — узкий SpotLight на уровне груди (у вида есть Angle): смотрит
-- на тело, а на пол ложится вскользь — точечный выжигал светлый пол зоны 4 до белого.
-- Числа и тёмные зоны — GameConfig.MonsterLight. Зависит от Config/GameConfig, Config/BossLooks (свет у босса — по виду модели).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local BossLooks = require(Config:WaitForChild("BossLooks"))
local GameConfig = require(Config:WaitForChild("GameConfig"))

local L = GameConfig.MonsterLight

local MonsterLight = {}

-- Вид света (GameConfig.MonsterLight.Carry и .Scene): Ahead — вперёд к камере, Above — выше центра, Aim — куда смотрит
-- относительно центра (только прожектор), Range — дальность; всё в наибольших размерах монстра. Angle — угол прожектора.
export type Look = {
	Color: Color3,
	Brightness: number,
	Ahead: number,
	Above: number,
	Range: number,
	Angle: number?,
	Aim: number?,
}

export type Light = {
	Place: (self: Light, centre: Vector3, size: Vector3, eye: Vector3) -> (),
	Destroy: (self: Light) -> (),
}

-- Тёмная ли зона трассы zone (nil — вне зон).
function MonsterLight.Dark(zone: number?): boolean
	return zone ~= nil and L.Zones[zone] ~= nil
end

-- Доля яркости прожектора сцены поимки в зоне zone (GameConfig.MonsterLight.Zones).
function MonsterLight.Power(zone: number?): number
	return zone and L.Zones[zone] or 1
end

-- Доля яркости прожектора у босса boss второго акта в зоне zone (GameConfig.MonsterLight: Bosses — в любой зоне, DarkBosses — белый
-- босс, только в по-настоящему тёмной); nil — света у него нет.
function MonsterLight.Boss(boss: number?, zone: number?): number?
	if not boss then
		return nil
	end
	local look = BossLooks.Id(boss)
	local dark, power = L.DarkBosses[look], zone and L.Zones[zone] or 0
	return L.Bosses[look] or if dark and power >= 1 then dark * power else nil
end

-- Доля яркости света в руках в зоне zone: своё число зоны — GameConfig.MonsterLight.CarryZones.
function MonsterLight.CarryPower(zone: number?): number
	return (zone and L.CarryZones[zone] or L.Carry.Brightness) / L.Carry.Brightness
end

-- look — вид света: GameConfig.MonsterLight.Carry (в руках) или .Scene (сцена поимки); power — доля его яркости (1).
function MonsterLight.New(parent: Instance, look: Look, power: number?): Light
	local part = Instance.new("Part")
	part.Name = "MonsterLight"
	part.Size = Vector3.one * 0.1
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	local light: any = Instance.new(if look.Angle then "SpotLight" else "PointLight")
	if look.Angle then
		light.Angle = look.Angle
		light.Face = Enum.NormalId.Front
	end
	light.Color = look.Color
	light.Brightness = look.Brightness * (power or 1)
	light.Shadows = false
	light.Parent = part
	part.Parent = parent

	local self = {}
	function self.Place(_self: Light, centre: Vector3, size: Vector3, eye: Vector3)
		local flat = Vector3.new(eye.X - centre.X, 0, eye.Z - centre.Z)
		local toward = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.zAxis
		local tall = math.max(size.X, size.Y, size.Z)
		local at = centre + toward * (tall * look.Ahead) + Vector3.new(0, tall * look.Above, 0)
		part.CFrame = CFrame.lookAt(at, centre + Vector3.new(0, tall * (look.Aim or 0), 0))
		light.Range = math.min(tall * look.Range, 60)
	end
	function self.Destroy(_self: Light)
		part:Destroy()
	end
	return self
end

return MonsterLight
