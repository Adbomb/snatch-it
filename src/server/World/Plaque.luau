-- Табличка и голограмма места музея (D50, по концепту D48 v2 05_place_empty / 06_place_filled): тёмная плашка на
-- лицевой грани постамента, выступает на Thick (совпадающих граней нет). Свободное место — «СВОБОДНО» бирюзовым и
-- «место N · для экспоната», над стеклом медленно вращается и плавает голограмма-куб (теги Spin и Bob — анимирует
-- клиент, Controllers/ZoneController). Занятое — название экспоната и одной строкой доход особи «+X/сек» зелёным и
-- «Zone N» цветом зоны, где она поймана (D121), буквы одного роста. Закрытое — «МЕСТО N» и «откроется на ур. N» серым.
-- Полоса сверху — цвет состояния. Плашка — часть постамента: сквозь стены не видна.
-- Только вид, без логики. Тексты — Loc (D105). Заголовок крупный: имя экспоната читается с обычной камеры; длинное
-- клиент переносит на 2 строки по пробелу или после дефиса (атрибут BreakBox — рамка заголовка в px SurfaceGui,
-- Controllers/LocLabelController + Shared/TextBreak). Зависит от Config/GameConfig, Config/Items, Config/MuseumSet,
-- Shared/Loc, Shared/NumberFormat, Shared/ThrowRules.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Loc = require(ReplicatedStorage.Shared.Loc)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)

local FREE_CUBE = MuseumSet.Layout.FreeCube
local SIZE = Vector3.new(4.2, 1.7, 0.14) -- плашка, стадов
local THICK = 0.07 -- половина толщины: на столько центр вынесен за грань постамента
local DROP = 0.3 -- ниже середины лицевой грани
local PLATE = Color3.fromHex("1A2440")
local PIXELS_PER_STUD = 80
local HEAVY = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)
local BOLD = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Bold)
local COLORS = {
	free = Color3.fromHex("6FE3F2"),
	taken = Color3.fromHex("E9B43C"),
	locked = Color3.fromHex("8A96AA"),
	text = Color3.fromHex("FFFFFF"),
	income = Color3.fromHex("5BEA72"),
	sub = Color3.fromHex("B8C3D6"),
	stroke = Color3.fromHex("0B1020"),
}
local CUBE = { color = Color3.fromHex("7FE0F0"), transparency = 0.2, spin = 0.9, bob = 0.25 }

-- rarity и zone — особи на месте (D100, D122): по ним доход на табличке, как над экспонатом; «Zone N» — её зона (пусто —
-- родная зона вида).
export type State = {
	kind: "free" | "taken" | "locked",
	slot: number,
	itemId: string?,
	rarity: string?,
	zone: number?,
	unlock: number?,
}
-- Своё место таблички (музей Б, D101: пюпитр перед постаментом): CFrame в мире и размер; цвет плашки — по желанию.
-- pixels — точек на стад у текста (пусто — PIXELS_PER_STUD). Голограмма — MuseumSet.Layout.FreeCube.
-- pen — табличка загона: доска меньше, поэтому доход крупнее, а имя ниже (D125 п. 3в).
export type Layout = { cframe: CFrame, size: Vector3, color: Color3?, pixels: number?, pen: boolean? }

local Plaque = {}

-- Плашка и голограмма в осях постамента размера showcaseSize (их же считает scripts/lune/check_museum_layout).
function Plaque.Parts(
	showcaseSize: Vector3
): { plate: { size: Vector3, offset: CFrame }, cube: { size: Vector3, offset: CFrame } }
	return {
		plate = { size = SIZE, offset = CFrame.new(0, -DROP, -(showcaseSize.Z / 2 + THICK)) },
		cube = {
			size = Vector3.one * FREE_CUBE.Size,
			offset = CFrame.new(0, showcaseSize.Y / 2 + FREE_CUBE.Lift, 0)
				* CFrame.Angles(math.rad(35), 0, math.rad(35)),
		},
	}
end

local SIDE = 0.04 -- поле слева и справа, доля ширины
local BAR = 0.07 -- полоса цвета состояния сверху, доля высоты
-- строки: заголовок (имя) — главное на табличке; доход и «Zone N» или место (доход крупно — ещё и над экспонатом)
local STAND = { title = { y = 0.1, h = 0.66 }, sub = { y = 0.77, h = 0.2 } }
local PEN = { title = { y = 0.1, h = 0.42 }, sub = { y = 0.54, h = 0.4 } }
local GAP = 0.025 -- доход и «Zone N» — от середины таблички в стороны на столько, доля ширины

-- side — половина строки: Left — левая, Right — правая, текст прижат к середине таблички; пусто — вся строка.
local function text(
	parent: Instance,
	name: string,
	value: Loc.Text,
	font: Font,
	color: Color3,
	y: number,
	h: number,
	side: ("Left" | "Right")?
)
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(if side == "Right" then 0.5 + GAP else SIDE, y)
	label.Size = UDim2.fromScale(if side then 0.5 - GAP - SIDE else 1 - 2 * SIDE, h)
	if side then
		label.TextXAlignment = if side == "Left" then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left
	end
	label.FontFace = font
	label.TextScaled = true
	label.TextColor3 = color
	Loc.Set(label, value) -- D105: со вставками клиент соберёт на своём языке
	local stroke = Instance.new("UIStroke")
	stroke.Color = COLORS.stroke
	stroke.Thickness = 3
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	stroke.Parent = label
	label.Parent = parent
	return label
end

-- Тексты таблички по состоянию: заголовок, его цвет, вторая строка, её цвет, цвет полосы и зона экспоната (если есть
-- доход).
local function lines(state: State): (Loc.Text, Color3, Loc.Text, Color3, Color3, number?)
	if state.kind == "free" then
		-- по ключу: такое же английское слово у знака над музеем переводится иначе — «ПУСТО» (D126)
		return Loc.Msg("Plaque.Free"),
			COLORS.free,
			Loc.Msg("Plaque.SpotForExhibit", state.slot),
			COLORS.sub,
			COLORS.free
	elseif state.kind == "taken" then
		local def = state.itemId and Items[state.itemId]
		local name = if def then Loc.Caps(Loc.Name(def.displayName)) else Loc.Msg("Plaque.SpotCaps", state.slot)
		local income = if state.itemId then ThrowRules.ItemIncome(state.itemId, state.rarity, state.zone) else 0
		if income <= 0 then
			return name, COLORS.text, Loc.Msg("Plaque.Spot", state.slot), COLORS.sub, COLORS.taken
		end
		local sub = Loc.Msg("Income.PerSec", NumberFormat.Short(income))
		local zone = state.zone or ThrowRules.NativeZone(state.itemId)
		return name, COLORS.text, sub, COLORS.income, COLORS.taken, zone
	end
	return Loc.Msg("Plaque.SpotCaps", state.slot),
		COLORS.locked,
		Loc.Msg("Plaque.UnlocksAt", state.unlock or 1),
		COLORS.sub,
		COLORS.locked
end

-- Табличка и голограмма места: прежние убираются, новые — по состоянию. layout — своё место таблички (иначе — на
-- лицевой грани постамента).
function Plaque.Write(showcase: BasePart, state: State, layout: Layout?)
	for _, name in { "Plaque", "FreeCube" } do
		local old = showcase:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	local parts = Plaque.Parts(showcase.Size)
	local plate = Instance.new("Part")
	plate.Name = "Plaque"
	plate.Anchored = true
	plate.CanCollide = false
	plate.CanQuery = false
	plate.CanTouch = false
	plate.CastShadow = false
	plate.Material = Enum.Material.SmoothPlastic -- табличка с текстом: без пупырышков (D36)
	plate.Color = if layout and layout.color then layout.color else PLATE
	plate.Size = if layout then layout.size else parts.plate.size
	plate.CFrame = if layout then layout.cframe else showcase.CFrame * parts.plate.offset
	plate.TopSurface = Enum.SurfaceType.Smooth
	plate.BottomSurface = Enum.SurfaceType.Smooth

	local gui = Instance.new("SurfaceGui")
	gui.Name = "Text"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = layout and layout.pixels or PIXELS_PER_STUD
	gui.LightInfluence = 0
	gui.Parent = plate
	local title, titleColor, sub, subColor, bar, zone = lines(state)
	local stripe = Instance.new("Frame")
	stripe.Name = "Bar"
	stripe.BorderSizePixel = 0
	stripe.BackgroundColor3 = bar
	stripe.Size = UDim2.fromScale(1, BAR)
	stripe.Parent = gui
	local rows = if layout and layout.pen then PEN else STAND
	local name, low = rows.title, rows.sub
	local head = text(gui, "Title", title, HEAVY, titleColor, name.y, name.h)
	head:SetAttribute("BreakBox", Vector2.new((1 - 2 * SIDE) * plate.Size.X, name.h * plate.Size.Y) * gui.PixelsPerStud)
	text(gui, "Sub", sub, BOLD, subColor, low.y, low.h, if zone then "Left" else nil)
	if zone then
		local place = GameConfig.Zones[zone]
		local color = if place then Color3.fromHex(place.color) else COLORS.sub
		text(gui, "Zone", Loc.Msg("Zone.Number", zone), BOLD, color, low.y, low.h, "Right")
	end
	plate.Parent = showcase

	if state.kind == "free" then
		local cube = Instance.new("Part")
		cube.Name = "FreeCube"
		cube.Anchored = true
		cube.CanCollide = false
		cube.CanQuery = false
		cube.CanTouch = false
		cube.CastShadow = false
		cube.Material = Enum.Material.Glass
		cube.Color = CUBE.color
		cube.Transparency = CUBE.transparency
		cube.Size = parts.cube.size
		cube.CFrame = showcase.CFrame * parts.cube.offset
		cube:SetAttribute("SpinSpeed", CUBE.spin)
		cube:SetAttribute("BobHeight", CUBE.bob)
		CollectionService:AddTag(cube, "Spin")
		CollectionService:AddTag(cube, "Bob")
		cube.Parent = showcase
	end
end

return Plaque
