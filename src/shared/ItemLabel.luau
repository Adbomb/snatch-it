--!strict
-- Подпись над предметом (D45): BillboardGui «Label» со строками Name (название) и Info. Её ставят сервер — над монстром
-- (Util/ItemFactory) — и клиент — над закрытым Ловибумом (HatchController, D130); раскладку на экране делает
-- ItemLabelController по имени «Label» и атрибутам BaseWidth, BaseHeight, BaseLift — исходным размеру и подъёму.
-- Цвета и текст ставит вызывающий. Зависит от Config/UITokens.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local UITokens = require(ReplicatedStorage.Shared.Config.UITokens)

local ItemLabel = {}

-- Строка подписи: размер текста в пределах limits (мин., макс.), белая обводка цвета Ink.
local function line(name: string, size: UDim2, position: UDim2, limits: Vector2, parent: Instance): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Size = size
	label.Position = position
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.FontFace = UITokens.BodyFont()
	label.Parent = parent
	local constraint = Instance.new("UITextSizeConstraint")
	constraint.MinTextSize = limits.X
	constraint.MaxTextSize = limits.Y
	constraint.Parent = label
	local stroke = Instance.new("UIStroke")
	stroke.Color = UITokens.Colors.Ink
	stroke.Thickness = UITokens.Stroke.Text
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	stroke.Parent = label
	return label
end

-- Новая подпись (без Parent): text — название, от его длины ширина; lift — подъём над серединой предмета, стадов.
-- Возвращает подпись, строку названия и строку под ней.
function ItemLabel.New(text: string, lift: number): (BillboardGui, TextLabel, TextLabel)
	local cfg = UITokens.ItemLabel
	local width = math.clamp((utf8.len(text) or 0) * cfg.CharWidth + cfg.Padding, cfg.MinWidth, cfg.MaxWidth)
	local billboard = Instance.new("BillboardGui")
	billboard.Name = "Label"
	billboard.Size = UDim2.fromOffset(width, cfg.Height)
	billboard.StudsOffset = Vector3.new(0, lift, 0)
	billboard.MaxDistance = cfg.MaxDistance
	billboard:SetAttribute("BaseWidth", width)
	billboard:SetAttribute("BaseHeight", cfg.Height)
	billboard:SetAttribute("BaseLift", lift)

	local share = cfg.NameShare
	local name = line("Name", UDim2.fromScale(1, share), UDim2.new(), cfg.NameTextSize, billboard)
	name.Text = text
	local info = line("Info", UDim2.fromScale(1, 1 - share), UDim2.fromScale(0, share), cfg.InfoTextSize, billboard)
	info.TextColor3 = UITokens.Colors.TextOnColor
	return billboard, name, info
end

return ItemLabel
