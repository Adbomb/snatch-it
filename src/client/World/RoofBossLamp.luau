-- Лампа босса на крыше в грозу (D142 п. 10): тёмный мех сливался с тучами. Мягкий прожектор без тени спереди и сверху и
-- вместе с ним подсветка меха (карта свечения, у кого она есть — Lamp.Glow): с площади до крыши 330 стадов, на низкой графике
-- свет оттуда не виден. Горит вместе с грозой (доля — World/ServerStorm.Now.share), в обычную погоду выключена.
-- Числа — Config/BossStorm.Lamp. Ставит и гасит Controllers/BossAnimController. Зависит от Config/BossStorm.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local L = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("BossStorm")).Lamp

export type Lamp = { Show: (self: Lamp, share: number) -> () }

local RoofBossLamp = {}

-- centre, size — габарит босса в мире (лицо — +Z его осей); look — номер вида (Config/BossLooks.Id).
function RoofBossLamp.New(model: Model, centre: CFrame, size: Vector3, look: number): Lamp
	local part = Instance.new("Part")
	part.Name = "StormLamp"
	part.Size = Vector3.one * 0.1
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	local tall = math.max(size.X, size.Y, size.Z)
	local at = centre * Vector3.new(0, tall * L.Above, tall * L.Ahead)
	part.CFrame = CFrame.lookAt(at, centre.Position)
	local light = Instance.new("SpotLight")
	light.Face = Enum.NormalId.Front
	light.Angle = L.Angle
	light.Color = L.Color
	light.Range = math.min(tall * L.Range, 120)
	light.Brightness = 0
	light.Shadows = false
	light.Enabled = false
	light.Parent = part
	part.Parent = model

	local shown, glow = 0, L.Glow[look]
	local own: { [any]: number } = {} -- своя сила свечения карты
	local self = {}
	function self.Show(_self: Lamp, share: number)
		local now = math.floor(share * 50 + 0.5) / 50 -- шаг 2 %: без записи в каждом кадре
		if now == shown then
			return
		end
		shown = now
		light.Brightness = L.Brightness * now
		light.Enabled = now > 0
		if not glow then
			return
		end
		for _, d in model:GetDescendants() do
			if d:IsA("SurfaceAppearance") then
				own[d] = own[d] or d.EmissiveStrength
				d.EmissiveStrength = own[d] * (1 + (glow - 1) * now)
			end
		end
	end
	return self
end

return RoofBossLamp
