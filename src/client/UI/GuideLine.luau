-- Линия-подсказка от игрока к цели (D119 п. 3 и 5, вид — D55): жёлтый луч и стрелка «▼» над целью, видны только этому
-- игроку. Линий может быть несколько (обучение, вор к своему сундуку) — у каждой своё имя. После возрождения линия
-- сама строится от нового персонажа. Числа — UITokens.Tutorial. Зависит от Shared/StudUI, Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))

local T = UITokens.Tutorial
local player = Players.LocalPlayer

local GuideLine = {}
GuideLine.__index = GuideLine

export type Line = typeof(setmetatable(
	{} :: { name: string, layer: Instance, target: BasePart?, parts: { Instance } },
	GuideLine
))

-- Новая линия: name — имя её частей, layer — слой интерфейса для стрелки.
function GuideLine.new(name: string, layer: Instance): Line
	local self = setmetatable({ name = name, layer = layer, target = nil, parts = {} }, GuideLine) :: any
	player.CharacterAdded:Connect(function(character)
		if character:WaitForChild("HumanoidRootPart", 10) and player.Character == character then
			self:Set(self.target)
		end
	end)
	return self
end

local function drop(self: Line)
	for _, part in self.parts do
		part:Destroy()
	end
	table.clear(self.parts)
end

-- Вести к target; nil — убрать. Та же цель — ничего не меняется.
function GuideLine.Set(self: Line, target: BasePart?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local first = self.parts[1]
	if target and target == self.target and first and first.Parent == root and root then
		return
	end
	self.target = target
	drop(self)
	if not target or not target.Parent or not root then
		return
	end
	local from = Instance.new("Attachment")
	from.Name = self.name .. "From"
	from.Parent = root
	local to = Instance.new("Attachment")
	to.Name = self.name .. "To"
	to.Position = Vector3.new(0, target.Size.Y / 2 + 0.5, 0)
	to.Parent = target
	local beam = Instance.new("Beam")
	beam.Name = self.name .. "Guide"
	beam.Attachment0 = from
	beam.Attachment1 = to
	beam.Color = ColorSequence.new(T.Guide)
	beam.Width0, beam.Width1 = T.GuideWidth, T.GuideWidth
	beam.FaceCamera = true
	beam.LightEmission = 0.6
	beam.Transparency = NumberSequence.new(T.GuideTransparency)
	beam.Segments = 1
	beam.Parent = to
	local marker = Instance.new("BillboardGui")
	marker.Name = self.name .. "Marker"
	marker.Size = UDim2.fromOffset(T.Marker, T.Marker)
	marker.StudsOffsetWorldSpace = Vector3.new(0, target.Size.Y / 2 + 2.5, 0)
	marker.AlwaysOnTop = true
	marker.Adornee = target
	UI.Text(marker, "▼", { Name = "Fleche", TextSize = T.Marker - 8, Color = T.Guide })
	marker.Parent = self.layer
	self.parts = { from, to, beam, marker }
end

function GuideLine.Clear(self: Line)
	self.target = nil
	drop(self)
end

return GuideLine
