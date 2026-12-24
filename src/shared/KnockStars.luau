-- Звёзды «★ ★ ★» над головой оглушённого: одна табличка для нокаута в Судную ночь (PvpService — видят все) и для воришки
-- учебной ночи (PracticeController — только свой экран, D119 п. 6). Крутит их клиент по тегу KnockStars (PvpController).
-- Числа — UITokens.Pvp. Зависит от Config/UITokens.

local CollectionService = game:GetService("CollectionService")

local UITokens = require(script.Parent.Config.UITokens)

local KnockStars = {}

KnockStars.Tag = "KnockStars"

-- Повесить звёзды на деталь part; lift — своя высота над ней, стадов; distance — дальше этого не видно.
function KnockStars.Add(part: BasePart, distance: number, lift: number?): BillboardGui
	local t = UITokens.Pvp
	local gui = Instance.new("BillboardGui")
	gui.Name = "Etoiles"
	gui.Size = UDim2.fromScale(t.Stars.X, t.Stars.Y)
	gui.StudsOffset = Vector3.new(0, lift or t.StarsLift, 0)
	gui.MaxDistance = distance
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Name = "Texte"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Text = "★ ★ ★"
	label.TextScaled = true
	label.FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Heavy)
	label.TextColor3 = t.StarColor
	label.TextStrokeTransparency = 0.2
	label.Parent = gui
	gui.Parent = part
	CollectionService:AddTag(gui, KnockStars.Tag)
	return gui
end

return KnockStars
