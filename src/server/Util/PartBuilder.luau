-- Строит участки-музеи D101 (музей Б «Двор», Config/MuseumSet): здание целиком (World/Models/MuseumB — корпус,
-- отделка, пандусы, хранилище под задним корпусом, свет, табличка с именем владельца, у музея ×3 — тумба Легендарного у
-- входа со стороны side, D117) и постоянные части с механикой:
-- невидимая точка участка Floor (круглое фото владельца OwnerTag, D41), 20 мест Showcase_n (невидимая тумба —
-- столкновение и опора экспоната, размер — постамента по редкости особи, вид — меши места MuseumB.DressPlace; табличка
-- World/Plaque на пюпитре — «СВОБОДНО» с голограммой, название и доход экспоната или «откроется на ур. N», D50; верх-
-- индикатор свободного и закрытого места, точка лампы Lamp с прожектором презентации и подсветкой), сундук Chest,
-- поле качалки и табличка «Улучшение» (D34, D36). Здание от уровня не зависит (все крылья стоят сразу): SetLevel
-- решает, какие места открыты (GameConfig.Museum.SlotsByLevel); закрытые — табличка уровня и серый верх, как у D48.
-- Только геометрия, без логики. Карту строит World/WorldBuilder.
-- Зависит от GameConfig, Config/Items, Config/MuseumSet, Config/Rarities, Config/Textures, World/MapLayout,
-- World/ModelBuilder, World/Models/MuseumB, World/Models/Museum, World/Models/Gym, World/Palette, World/Plaque.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Textures = require(ReplicatedStorage.Shared.Config.Textures)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local MapLayout = require(ServerScriptService.Server.World.MapLayout)
local ModelBuilder = require(ServerScriptService.Server.World.ModelBuilder)
local Gym = require(ServerScriptService.Server.World.Models.Gym)
local Museum = require(ServerScriptService.Server.World.Models.Museum)
local MuseumB = require(ServerScriptService.Server.World.Models.MuseumB)
local Palette = require(ServerScriptService.Server.World.Palette)
local Plaque = require(ServerScriptService.Server.World.Plaque)

local L = MuseumSet.Layout -- раскладка музея по набору (D117)
local PartBuilder = {}

-- Верх пола участков (выше травы и дорог, см. MapLayout.Heights): пол первого этажа музея.
PartBuilder.FloorTop = MapLayout.Heights.Floor
assert(
	PartBuilder.FloorTop == L.Size.Floor,
	"PartBuilder: пол музея Б не совпадает с MapLayout.Heights.Floor"
)

-- Высота лампы места над полом места (там же прожектор презентации и подсветка занятого места).
local LAMP = L.Lights.Lamp
-- Верх-индикатор свободного (бледная бирюза, D50) и закрытого (серый) места на постаменте Обычного.
local TOP = { size = Vector3.new(L.FreeTop, 0.06, L.FreeTop), open = Color3.fromHex("9FE6F2") }
local LOCKED = Color3.fromHex("5E7186")
local PLAQUE = Color3.fromHex("3A2414") -- плашка на пюпитре: тёмное дерево под отделку
local CHEST = Color3.fromHex("7A4A2A")
local LAMP_COLOR = Color3.fromHex("FFE2B0")

local placeBySlot: { [number]: MuseumSet.Place } = {}
for _, place in L.Places do
	placeBySlot[place.slot] = place
end

export type PlotParts = {
	model: Model,
	showcases: { [number]: BasePart },
	exhibits: Folder,
	roofExhibits: Folder, -- Легендарные на крыше (D112): отдельно — камера и подсказки музея их не касаются
	roofSpots: { [number]: BasePart }, -- невидимые точки «Украсть» у мест крыши: номер места → деталь
	chest: BasePart,
	floorOrigin: CFrame, -- середина фасада на полу первого этажа, вход в -Z (оси участка, Layout.Plot)
	side: number, -- сторона тумбы Легендарного у входа (MuseumSet.Map.Plots): 1, -1 или 0 (тумбы нет)
	accent: Color3,
	fieldCFrame: CFrame, -- центр поля качалки на уровне двора
	signBoard: BasePart, -- табло таблички «Улучшение» (лицо — сторона -Z, к полю)
}

-- То, что нужно SetLevel (PlotService.Plot тоже подходит).
export type LevelTarget = {
	model: Model,
	showcases: { [number]: BasePart },
	chest: BasePart,
	floorOrigin: CFrame,
}

type PartProps = {
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	parent: Instance?,
	material: Enum.Material?,
	transparency: number?,
	canCollide: boolean?,
}

function PartBuilder.MakePart(props: PartProps): Part
	local part = Instance.new("Part")
	part.Name = props.name
	part.Anchored = true
	part.Size = props.size
	part.CFrame = props.cframe
	part.Color = props.color
	part.Material = props.material or Enum.Material.Plastic
	part.Transparency = props.transparency or 0
	part.CanCollide = if props.canCollide == nil then true else props.canCollide
	if not part.CanCollide then
		part.CanQuery = false
		part.CanTouch = false
	end
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = props.parent
	return part
end

function PartBuilder.CreateWorldFolder(): Folder
	local world = Instance.new("Folder")
	world.Name = "World"
	world.Parent = workspace
	return world
end

-- Экспонат на месте (папка Exhibits участка, атрибут Slot).
local function exhibitAt(showcase: BasePart): BasePart?
	local folders = showcase.Parent and showcase.Parent.Parent
	local exhibits = folders and folders:FindFirstChild("Exhibits")
	local slot = showcase:GetAttribute("Slot")
	for _, part in if exhibits then exhibits:GetChildren() else {} do
		if part:IsA("BasePart") and part:GetAttribute("Slot") == slot then
			return part
		end
	end
	return nil
end

-- Редкость особи экспоната (атрибут Rarity, D100; без него — редкость вида).
local function rarityOf(exhibit: BasePart?): string?
	if not exhibit then
		return nil
	end
	local def = Items[exhibit:GetAttribute("ItemId")]
	return Rarities.Normalize(exhibit:GetAttribute("Rarity") or (def and def.rarity))
end

-- Насколько постамент места шире Обычного (половина разницы ширин): на столько дальше от центра тумбы работают
-- подсказки и проверки расстояния (выставить, украсть) — у главного пьедестала 14 × 14 и Легендарного 11 × 11 центр
-- далеко от края.
function PartBuilder.Reach(showcase: BasePart): number
	return showcase:GetAttribute("Reach") or 0
end

-- Середина таблички места в осях основания тумбы (центр на полу места, лицо в −z) — при нынешней её ширине.
function PartBuilder.PlaqueAt(showcase: BasePart): Vector3
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	return MuseumB.PlaqueFrame(place, showcase.Size.X).Position
end

-- Насколько опора экспоната itemId выше верха тумбы: на главном пьедестале без темы верха лежит бархат.
function PartBuilder.TopLift(showcase: BasePart, itemId: string?): number
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	return if place and place.zone == "Center" and not MuseumB.ThemeOf(itemId) then L.Central.Velvet else 0
end

-- Тумба места под редкость rarity (nil — пустое место): размер постамента, низ остаётся на полу места; лампа и
-- верх-индикатор — на прежней высоте над полом и на верху постамента; Reach и дальность подсказок — по ширине.
function PartBuilder.FitShowcase(showcase: BasePart, rarity: string?)
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	if not place then
		return
	end
	local size = MuseumB.PedestalSize(place, rarity)
	local reach = math.max(0, (size.X - L.ReachBase) / 2)
	showcase:SetAttribute("Reach", reach)
	for _, prompt in showcase:GetChildren() do
		local base = prompt:GetAttribute("BaseDistance")
		if prompt:IsA("ProximityPrompt") and type(base) == "number" then
			prompt.MaxActivationDistance = base + reach
		end
	end
	local base = showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
	if showcase.Size ~= size then
		showcase.Size = size
		showcase.CFrame = base * CFrame.new(0, size.Y / 2, 0)
	end
	local lamp = showcase:FindFirstChild("Lamp") :: Attachment?
	if lamp then
		lamp.Position = Vector3.new(0, LAMP.y - size.Y / 2, 0)
	end
	local top = showcase:FindFirstChild("Top") :: BasePart?
	if top then
		top.CFrame = base * CFrame.new(0, size.Y + TOP.size.Y / 2, 0)
	end
end

-- Состояние места: открыто и свободно — постамент Обычного, бирюзовый верх и голограмма; занято — постамент по
-- редкости особи, верх по теме монстра и подсветка; закрыто — серый верх и «откроется на ур. N».
-- show — монстр только для показа (ShowPlace): место выглядит занятым, хотя экспоната в нём нет
local function refreshPlace(showcase: BasePart, show: { itemId: string, rarity: string }?)
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	local open = show ~= nil or showcase:GetAttribute("Open") == true
	local taken = show ~= nil or (open and showcase:GetAttribute("Occupied") == true)
	local exhibit = if taken and not show then exhibitAt(showcase) else nil
	local rarity = if show then show.rarity elseif taken then rarityOf(exhibit) else nil
	PartBuilder.FitShowcase(showcase, rarity)
	local base = showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
	local kind = if not open then "locked" elseif taken then "taken" else "free"
	local itemId = if show then show.itemId else exhibit and exhibit:GetAttribute("ItemId")
	if place then
		MuseumB.DressPlace(showcase, base, place, {
			kind = kind,
			rarity = rarity,
			theme = MuseumB.ThemeOf(itemId),
		})
	end
	local top = showcase:FindFirstChild("Top") :: BasePart?
	if top then
		top.Color = if open then TOP.open else LOCKED
		top.Transparency = if taken then 1 else 0
	end
	local lamp = showcase:FindFirstChild("Lamp")
	local light = lamp and lamp:FindFirstChild("NicheLight") :: SpotLight?
	if light then
		light.Enabled = taken
	end
	local frame, size = MuseumB.PlaqueFrame(place, showcase.Size.X, rarity)
	Plaque.Write(showcase, {
		kind = kind,
		slot = showcase:GetAttribute("Slot"),
		itemId = itemId,
		rarity = rarity,
		zone = exhibit and exhibit:GetAttribute("CaughtZone"),
		unlock = showcase:GetAttribute("UnlockLevel"),
	}, { cframe = base * frame, size = size, color = PLAQUE, pixels = L.PlaquePixels })
end

local function spot(name: string, parent: Instance, props: { [string]: any }): SpotLight
	local light = Instance.new("SpotLight")
	light.Name = name
	light.Face = Enum.NormalId.Bottom
	light.Shadows = false
	light.Enabled = false
	for key, value in props do
		(light :: any)[key] = value
	end
	light.Parent = parent
	return light
end

-- Тумба места place (оси музея, origin — начало музея на земле): невидимое столкновение и опора экспоната, лицом в
-- проход; вид — меши места (DressPlace), верх-индикатор — у мест галерей.
local function makeShowcase(place: MuseumSet.Place, origin: CFrame): BasePart
	local size = MuseumB.PedestalSize(place, nil)
	local at = origin * CFrame.new(place.center)
	local base = CFrame.lookAt(at.Position, at.Position + origin:VectorToWorldSpace(place.face))
	local showcase = PartBuilder.MakePart({
		name = "Showcase_" .. place.slot,
		size = size,
		cframe = base * CFrame.new(0, size.Y / 2, 0),
		color = LOCKED,
		transparency = 1,
	})
	showcase.CastShadow = false
	showcase.MaterialVariant = Textures.SquaresSoft.name
	showcase:SetAttribute("Slot", place.slot)
	showcase:SetAttribute("Occupied", false)
	showcase:SetAttribute("Open", false)
	showcase:SetAttribute("Zone", place.zone)
	showcase:SetAttribute("UnlockLevel", place.unlock)
	showcase:SetAttribute("Reach", math.max(0, (size.X - L.ReachBase) / 2))
	if place.zone ~= "Center" then
		local top = PartBuilder.MakePart({
			name = "Top",
			size = TOP.size,
			cframe = base * CFrame.new(0, size.Y + TOP.size.Y / 2, 0),
			color = LOCKED,
			canCollide = false,
			parent = showcase,
		})
		top.CastShadow = false
	end
	local lamp = Instance.new("Attachment")
	lamp.Name = "Lamp"
	lamp.Position = Vector3.new(0, LAMP.y - size.Y / 2, 0)
	lamp.Parent = showcase
	spot("PresentationLight", lamp, {}) -- прожектор презентации: включает PresentationController у зрителей
	spot("NicheLight", lamp, {
		Color = LAMP_COLOR,
		Range = LAMP.range,
		Angle = LAMP.angle,
		Brightness = LAMP.brightness,
	})
	showcase:GetAttributeChangedSignal("Occupied"):Connect(function()
		refreshPlace(showcase)
	end)
	return showcase
end

-- Участок index стоит по MapLayout (origin — начало музея: середина фасада на земле) и смотрит входом (сторона -Z)
-- на поле. Места уровня 1 открыты сразу (SetLevel).
function PartBuilder.BuildPlot(index: number, origin: CFrame, parent: Instance): PlotParts
	local accent = Museum.Accents[(index - 1) % #Museum.Accents + 1]
	local floorOrigin = origin * CFrame.new(0, PartBuilder.FloorTop, 0)
	local side = MuseumSet.Map.Plots[index].side

	local model = Instance.new("Model")
	model.Name = "Plot_" .. index
	model:SetAttribute("PlotIndex", index)
	model:SetAttribute("OwnerUserId", 0)

	-- Точка участка: невидимая, без столкновений; на ней фото владельца.
	local floor = PartBuilder.MakePart({
		name = "Floor",
		size = Vector3.new(1, 0.2, 1),
		cframe = floorOrigin,
		color = Palette.MuseumFloor,
		transparency = 1,
		canCollide = false,
		parent = model,
	})
	model.PrimaryPart = floor
	local tag = Instance.new("Attachment")
	tag.Name = "OwnerTag"
	tag.Parent = floor
	tag.WorldPosition = (floorOrigin * CFrame.new(L.OwnerTag)).Position

	-- Здание целиком (все крылья сразу); имя владельца на табличке и вывеске тумбы — по атрибуту участка OwnerName.
	local building = MuseumB.BuildBuilding(origin, model, { owner = "", plot = index })
	model:GetAttributeChangedSignal("OwnerName"):Connect(function()
		MuseumB.SetOwner(building, model:GetAttribute("OwnerName") or "")
	end)

	-- 20 мест музея Б: все стоят, открытые — по уровню (SetLevel).
	local showcaseFolder = Instance.new("Folder")
	showcaseFolder.Name = "Showcases"
	showcaseFolder.Parent = model
	local showcases = {}
	for _, place in L.Places do
		local showcase = makeShowcase(place, origin)
		showcase.Parent = showcaseFolder
		showcases[place.slot] = showcase
	end

	-- Сундук «В инвентарь» во дворе у ворот слева, замок смотрит на ковёр.
	local chestSize = GameConfig.Museum.ChestSize
	local chestAt = L.Plot.Chest.Center + Vector3.new(0, chestSize.Y / 2, 0)
	local chest = PartBuilder.MakePart({
		name = "Chest",
		size = chestSize,
		cframe = floorOrigin * CFrame.lookAt(chestAt, chestAt + L.Plot.Chest.Face),
		color = CHEST,
		parent = model,
	})
	chest.MaterialVariant = Textures.SquaresSoft.name

	-- Поле качалки и табличка «Улучшение» перед музеем, спереди слева (D34, D36).
	local yard = MapLayout.PlotYard(index)
	local yardOrigin = origin * CFrame.new(0, MapLayout.Heights.Ground, 0)
	local fieldCFrame = yardOrigin * CFrame.new(yard.field.X, 0, yard.field.Y)
	local fieldBricks = Gym.Field(GameConfig.Gym.FieldSize, Palette.Muted(accent))
	local field = ModelBuilder.Place(ModelBuilder.Build("GymField", fieldBricks), fieldCFrame, model)
	field:SetAttribute("GymField", true)
	local signCFrame = yardOrigin * CFrame.new(yard.sign.X, 0, yard.sign.Y)
	ModelBuilder.Place(ModelBuilder.Build("SignPost", Gym.SignPost()), signCFrame, model)
	local signBoard = PartBuilder.MakePart({
		name = "UpgradeBoard",
		size = Gym.SignBoard,
		cframe = signCFrame * CFrame.new(0, Gym.SignHeight, 0),
		color = Palette.SignBoard,
		material = Enum.Material.SmoothPlastic, -- табличка с текстом: без пупырышков
		parent = model,
	})

	local exhibits = Instance.new("Folder")
	exhibits.Name = "Exhibits"
	exhibits.Parent = model
	local roofExhibits = Instance.new("Folder")
	roofExhibits.Name = "RoofExhibits"
	roofExhibits.Parent = model
	local roofSpots = {}
	local spotFolder = Instance.new("Folder")
	spotFolder.Name = "RoofSpots"
	for index = 1, RoofSlots.Count do
		local slot = RoofSlots.Slot(index)
		local point = PartBuilder.MakePart({
			name = "RoofSpot_" .. index,
			size = Vector3.new(1, 1, 1),
			cframe = RoofSlots.Frame(slot, floorOrigin, 0, side) * CFrame.new(0, L.RoofAccess.Spot.Height, 0),
			color = Palette.MuseumFloor,
			transparency = 1,
			canCollide = false,
			parent = spotFolder,
		})
		point.CanQuery = false
		point:SetAttribute("Slot", slot)
		point:SetAttribute("Occupied", false)
		point:SetAttribute("Reach", L.RoofAccess.Spot.Reach)
		roofSpots[slot] = point
	end
	spotFolder.Parent = model
	-- замена экспоната на том же месте не меняет Occupied: место обновляет и сам экспонат (пришёл, ушёл)
	local function refreshSlot(part: Instance)
		local showcase = showcases[part:GetAttribute("Slot")]
		if showcase then
			refreshPlace(showcase)
		end
	end
	exhibits.ChildAdded:Connect(function(part)
		task.defer(refreshSlot, part)
	end)
	exhibits.ChildRemoved:Connect(refreshSlot)

	local parts: PlotParts = {
		model = model,
		showcases = showcases,
		exhibits = exhibits,
		roofExhibits = roofExhibits,
		roofSpots = roofSpots,
		chest = chest,
		floorOrigin = floorOrigin,
		side = side,
		accent = accent,
		fieldCFrame = fieldCFrame,
		signBoard = signBoard,
	}
	PartBuilder.SetLevel(parts, 1)
	model.Parent = parent
	return parts
end

-- Статуи у крыльца участка index (после загрузки мешей предметов: черепаха — модель существа, World/Models/MuseumB).
function PartBuilder.BuildStatues(model: Model, origin: CFrame, index: number)
	local building = model:FindFirstChild("Building")
	if building then
		MuseumB.BuildStatues(building, origin, index)
	end
end

-- Место с монстром для показа (Util/DevRoof, только Studio): постамент, лампа и табличка — как у занятого; экспоната,
-- дохода и подсказок нет. Прежний вид возвращает SetLevel.
function PartBuilder.ShowPlace(showcase: BasePart, itemId: string, rarity: string)
	refreshPlace(showcase, { itemId = itemId, rarity = rarity })
end

-- Открытые места музея уровня level (1–10): первые SlotsByLevel[level] мест (порядок мест — по уровням открытия
-- Layout.Places). Здание не меняется.
function PartBuilder.SetLevel(plot: LevelTarget, level: number)
	local model = plot.model
	model:SetAttribute("MuseumLevel", level)
	local slots = GameConfig.Museum.SlotsByLevel
	local open = slots[level] or slots[1]
	for slot, showcase in plot.showcases do
		showcase:SetAttribute("Open", slot <= open)
		refreshPlace(showcase)
	end
end

return PartBuilder
