-- Мягкий свет у монстра в тёмной зоне (D110 п. 4): по месту, а не по виду — в сцене поимки (ThrowController) и у монстра
-- в руках (Controllers/MonsterLightController). Светлые зоны и музей его не включают. Источник — невидимая деталь этого
-- клиента с PointLight без теней; стоит между монстром и камерой, чуть выше (свет изнутри тела его не освещает), сила и
-- дальность — от размера монстра. Числа и тёмные зоны — GameConfig.MonsterLight. Зависит от Config/GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))

local L = GameConfig.MonsterLight

local MonsterLight = {}

export type Light = {
	Place: (self: Light, centre: Vector3, size: Vector3, eye: Vector3) -> (),
	Destroy: (self: Light) -> (),
}

-- Тёмная ли зона трассы zone (nil — вне зон).
function MonsterLight.Dark(zone: number?): boolean
	return zone ~= nil and L.Zones[zone] == true
end

-- look — вид света: GameConfig.MonsterLight.Carry (в руках) или .Scene (сцена поимки).
function MonsterLight.New(parent: Instance, look: { Color: Color3, Brightness: number }): Light
	local part = Instance.new("Part")
	part.Name = "MonsterLight"
	part.Size = Vector3.one * 0.1
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	local light = Instance.new("PointLight")
	light.Color = look.Color
	light.Brightness = look.Brightness
	light.Shadows = false
	light.Parent = part
	part.Parent = parent

	local self = {}
	function self.Place(_self: Light, centre: Vector3, size: Vector3, eye: Vector3)
		local flat = Vector3.new(eye.X - centre.X, 0, eye.Z - centre.Z)
		local toward = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.zAxis
		local tall = math.max(size.X, size.Y, size.Z)
		part.CFrame = CFrame.new(centre + toward * (tall * L.Ahead) + Vector3.new(0, tall * L.Above, 0))
		light.Range = math.min(tall * L.Range, 60)
	end
	function self.Destroy(_self: Light)
		part:Destroy()
	end
	return self
end

return MonsterLight
