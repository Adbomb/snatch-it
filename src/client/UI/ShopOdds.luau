-- Таблица шансов в окне «Магазин» (D121, LOGIC_PLAN 3г): 4 строки — зоны одной ступени (1 · 5 · 9 … 4 · 8 · 12), столбцы
-- «Boom, Turbo» и «Mega», в каждом — Обычный, Редкий, Эпический, Легендарный в процентах для середины зоны.
-- Числа — только из ThrowRules (Chance и Luck), своих здесь нет. Rows — данные (их сверяет scripts/lune/check_shop.luau),
-- Build — вид.
-- Зависит от Shared/ThrowRules, Shared/StudUI, Config/GameConfig, Config/Rarities, Config/UITokens.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Rarities = require(Config:WaitForChild("Rarities"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))

local T = UITokens.Shop
local O = T.Odds

local BIOME = 1 -- шансы биомов карты (1–3) одинаковы: таблица — по первому
local MIDDLE = 0.5 -- глубина в зоне: середина

local ShopOdds = {}

-- Столбцы таблицы: виды Ловибума с одинаковыми шансами.
ShopOdds.Columns = {
	{ kinds = { "Boom", "Turbo" }, title = "Boom, Turbo" },
	{ kinds = { "Mega" }, title = "Mega" },
}

export type Row = { zones: { number }, odds: { { number } } }

-- Строки таблицы: зоны карты одной ступени и шансы, % (odds[столбец][редкость по Rarities.Order]).
function ShopOdds.Rows(): { Row }
	local rows: { Row } = {}
	for stage = 1, GameConfig.StagesPerBiome do
		local zones = {}
		for zone = stage, ThrowRules.Zones, GameConfig.StagesPerBiome do
			table.insert(zones, zone)
		end
		local luck = ThrowRules.Luck(MIDDLE, stage)
		local odds = {}
		for i, column in ShopOdds.Columns do
			odds[i] = {}
			for j, rarity in Rarities.Order do
				odds[i][j] = ThrowRules.Chance(BIOME, luck, column.kinds[1], rarity, stage) * 100
			end
		end
		table.insert(rows, { zones = zones, odds = odds })
	end
	return rows
end

-- Таблица размером width × height (px опорного экрана) в левом верхнем углу parent.
function ShopOdds.Build(parent: Instance, width: number, height: number): Frame
	local frame = Instance.new("Frame")
	frame.Name = "Chances"
	frame.BackgroundTransparency = 1
	frame.Size = UDim2.fromOffset(width, height)
	frame.ZIndex = 4

	local columns, order = ShopOdds.Columns, Rarities.Order
	local groupHead = math.min(O.GroupHead, math.floor(height * O.HeadShare))
	local rarityHead = math.min(O.RarityHead, math.floor(height * O.HeadShare))
	local head = groupHead + rarityHead
	local groupW = math.floor((width - O.Zones) / #columns) - O.Gap

	-- size — доля ширины группы
	local function cell(
		text: string,
		x: number,
		y: number,
		w: number,
		h: number,
		size: number,
		color: Color3
	): TextLabel
		return UI.Text(frame, text, {
			Name = "Case",
			Font = "Bold",
			Size = UDim2.fromOffset(w - 2 * O.CellPad, h),
			Position = UDim2.fromOffset(x + O.CellPad, y),
			AnchorPoint = Vector2.zero,
			TextSize = math.floor(groupW * size),
			Color = color,
			Thickness = 2,
			ZIndex = 6,
		})
	end

	local function groupX(i: number): number
		return O.Zones + O.Gap + (i - 1) * (groupW + O.Gap)
	end
	-- место столбца редкости j внутри группы: начало и ширина
	local function rarityX(j: number): (number, number)
		local from = 0
		for k = 1, j - 1 do
			from += O.Columns[k]
		end
		return math.floor(groupW * from), math.floor(groupW * O.Columns[j])
	end

	cell("Zones", 0, groupHead, O.Zones, rarityHead, O.RarityText, UI.Colors.White)
	for i, column in columns do
		cell(column.title, groupX(i), 0, groupW, groupHead, O.GroupText, T.KindColor[column.kinds[1]])
		for j, rarity in order do
			local x, w = rarityX(j)
			local color = UITokens.Rarity[rarity].top
			cell(Rarities.Names[rarity], groupX(i) + x, groupHead, w, rarityHead, O.RarityText, color)
		end
	end

	local rows = ShopOdds.Rows()
	local rowH = math.floor((height - head) / #rows)
	for r, row in rows do
		local y, h = head + (r - 1) * rowH, rowH - O.RowGap
		cell(table.concat(row.zones, " · "), 0, y, O.Zones, h, O.ZonesText, UI.Colors.White).AutoLocalize = false
		for i, odds in row.odds do
			UI.InsetBox(frame, {
				Name = "Ligne",
				Size = UDim2.fromOffset(groupW, h),
				Position = UDim2.fromOffset(groupX(i), y),
				ZIndex = 4,
			})
			for j, chance in odds do
				local x, w = rarityX(j)
				local color = UITokens.Rarity[order[j]].top
				cell(("%.1f%%"):format(chance), groupX(i) + x, y, w, h, O.NumberText, color).AutoLocalize = false
			end
		end
	end
	frame.Parent = parent
	return frame
end

return ShopOdds
