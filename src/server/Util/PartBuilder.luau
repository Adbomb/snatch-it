-- Строит участки-музеи D101 (музей Б «Двор», Config/MuseumSet): здание целиком (World/Models/MuseumB — корпус,
-- отделка, пандусы, хранилище под задним корпусом, свет, табличка с именем владельца, у музея ×3 — тумба Легендарного у
-- входа со стороны side, D117) и постоянные части с механикой:
-- невидимая точка участка Floor (круглое фото владельца OwnerTag, D41), 20 мест Showcase_n (невидимая тумба —
-- столкновение и опора экспоната, у гуляющих монстров — видимый пол загона, форма — Shared/PenRules по месту, виду и
-- редкости особи, вид — меши места MuseumB.DressPlace; табличка
-- World/Plaque на пюпитре — «СВОБОДНО» с голограммой, название и доход экспоната или «откроется на ур. N», D50; верх-
-- индикатор свободного и закрытого места, точка лампы Lamp с прожектором презентации и подсветкой), сундук Chest,
-- поле качалки и табличка «Улучшение» (D34, D36). Здание от уровня не зависит (все крылья стоят сразу): SetLevel
-- решает, какие места открыты (GameConfig.Museum.SlotsByLevel); из закрытых в мире стоят LockedShown следующих — табличка
-- уровня и серый верх, как у D48, остальные места — без родителя.
-- Только геометрия, без логики. Карту строит World/WorldBuilder.
-- Зависит от GameConfig, Config/Items, Config/MuseumSet, Config/Rarities, Config/Textures, Shared/PenRules, World/MapLayout,
-- World/ModelBuilder, World/Models/MuseumB, World/Models/Museum, World/Models/Gym, World/Palette, World/Plaque.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Textures = require(ReplicatedStorage.Shared.Config.Textures)
local PenRules = require(ReplicatedStorage.Shared.PenRules)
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
	roofSpots: { [number]: BasePart }, -- невидимые точки «Украсть» и «Display» у мест крыши: номер места → деталь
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

local forms: { [BasePart]: PenRules.Form } = {} -- нынешняя форма мест (участки живут, пока жив сервер)

-- Насколько место шире Обычного (половина разницы ширин): на столько дальше от его центра работают подсказки и проверки
-- расстояния — у главного пьедестала центр далеко от края. action «Replace» — от края поля (Shared/PenRules).
function PartBuilder.Reach(showcase: BasePart, action: string?): number
	return PenRules.Reach(showcase, action)
end

-- Середина таблички места в осях его основания (центр на полу места, лицо в −z) — при нынешней форме.
function PartBuilder.PlaqueAt(showcase: BasePart): Vector3
	return forms[showcase].plaque.Position
end

-- Поставить экспонат part на место: на верх нынешней формы (на главном пьедестале без темы верха лежит бархат), поворот
-- rot — градусы. Гуляющему (загон) — где и с какого времени гулять: Walk — центр и поворот, WalkSize — сторона поля,
-- WalkFrom — общее время. Двигает его только клиент (CreatureController); для сервера монстр стоит в центре.
function PartBuilder.Stand(showcase: BasePart, part: BasePart, rot: number)
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	local form = forms[showcase]
	local velvet = not form.pen and place.zone == "Center" and not MuseumB.ThemeOf(part:GetAttribute("ItemId"))
	local lift = if velvet then L.Central.Velvet else 0
	local at = showcase.CFrame
		* CFrame.new(0, showcase.Size.Y / 2 + lift + part.Size.Y / 2, 0)
		* CFrame.Angles(0, math.rad(rot), 0)
	part.CFrame = at
	part:SetAttribute("Walk", if form.pen then at else nil)
	part:SetAttribute("WalkSize", if form.pen then form.size.X else nil)
	-- последним: по нему клиент узнаёт, что монстра поставили заново
	part:SetAttribute("WalkFrom", if form.pen then workspace:GetServerTimeNow() + GameConfig.MonsterWalk.Wait else nil)
end

-- Лампа места (NicheLight и прожектор показа PresentationLight) по редкости того, кто на нём: у музея ×3 — спереди, со
-- стороны зрителя, лицом к монстру (D135, L.Lights.Lamp.Front); на главном месте и в музее «Б» — сверху.
local function aimLamp(showcase: BasePart, place: MuseumSet.Place, rarity: string?)
	local lamp = showcase:FindFirstChild("Lamp") :: Attachment?
	if not lamp then
		return
	end
	local floor = -showcase.Size.Y / 2
	local front = if LAMP.Front and place.zone ~= "Center"
		then LAMP.Front[rarity or "Common"] or LAMP.Front.Epic
		else nil
	if not front then
		lamp.CFrame = CFrame.new(0, floor + LAMP.y, 0)
		return
	end
	lamp.CFrame = CFrame.lookAt(Vector3.new(0, floor + front.y, -front.ahead), Vector3.new(0, floor + front.aim, 0))
	for _, light in lamp:GetChildren() do
		if light:IsA("SpotLight") then
			light.Face = Enum.NormalId.Front
		end
	end
	local niche = lamp:FindFirstChild("NicheLight") :: SpotLight?
	if niche then
		niche.Range, niche.Angle, niche.Color = front.range, front.angle, LAMP.Color
		niche.Brightness = if place.center.Y > L.Size.Floor2 - 1 then LAMP.Bright.Balcony else LAMP.Bright.Floor
	end
end

-- Форма места под особь (без вида — пустое): размер, низ остаётся на полу места; лампа — aimLamp, верх-индикатор — на
-- верху тумбы; дальность подсказок — по форме; пол загона виден, тумба — нет (её вид — меши).
function PartBuilder.FitShowcase(showcase: BasePart, itemId: string?, rarity: string?)
	local place = placeBySlot[showcase:GetAttribute("Slot")]
	if not place then
		return
	end
	local form = PenRules.Form(place, itemId, rarity)
	local size = form.size
	forms[showcase] = form
	showcase:SetAttribute("Reach", form.reach)
	showcase:SetAttribute("ReplaceReach", form.replace)
	for _, prompt in showcase:GetChildren() do
		local base = prompt:GetAttribute("BaseDistance")
		if prompt:IsA("ProximityPrompt") and type(base) == "number" then
			prompt.MaxActivationDistance = base + PenRules.Reach(showcase, prompt:GetAttribute("Action"))
		end
	end
	showcase.Transparency = if form.pen then 0 else 1
	showcase.Color = if form.pen then MuseumB.PenColor else LOCKED
	local base = showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
	if showcase.Size ~= size then
		showcase.Size = size
		showcase.CFrame = base * CFrame.new(0, size.Y / 2, 0)
	end
	aimLamp(showcase, place, if itemId then rarity else nil)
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
	local itemId = if show then show.itemId else exhibit and exhibit:GetAttribute("ItemId")
	PartBuilder.FitShowcase(showcase, itemId, rarity)
	if not showcase.Parent then
		return -- места сейчас нет в мире (SetLevel): вид — когда появится
	end
	local base = showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
	local kind = if not open then "locked" elseif taken then "taken" else "free"
	if place then
		MuseumB.DressPlace(showcase, base, place, {
			kind = kind,
			rarity = rarity,
			itemId = itemId,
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
	local form = forms[showcase]
	Plaque.Write(showcase, {
		kind = kind,
		slot = showcase:GetAttribute("Slot"),
		itemId = itemId,
		rarity = rarity,
		zone = exhibit and exhibit:GetAttribute("CaughtZone"),
		unlock = showcase:GetAttribute("UnlockLevel"),
	}, { cframe = base * form.plaque, size = form.plaqueSize, color = PLAQUE, pixels = L.PlaquePixels, pen = form.pen })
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
	local size = PenRules.Form(place).size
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

	-- 20 мест музея Б: какие стоят и какие открыты — по уровню (SetLevel).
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

-- Перерисовать место по тому, кто на нём стоит. Нужно при обмене двух занятых мест: ни Occupied, ни папка Exhibits тогда
-- не меняются. Звать, когда на новых местах уже оба экспоната.
function PartBuilder.RefreshPlace(showcase: BasePart)
	refreshPlace(showcase)
end

-- Открытые места музея уровня level (1–10): первые SlotsByLevel[level] мест (порядок мест — по уровням открытия
-- Layout.Places). За ними стоят LockedShown закрытых, остальных в мире нет: деталь места остаётся только в
-- plot.showcases. Здание не меняется. Возвращает места, которые сейчас появились.
function PartBuilder.SetLevel(plot: LevelTarget, level: number): { BasePart }
	local model = plot.model
	model:SetAttribute("MuseumLevel", level)
	local slots = GameConfig.Museum.SlotsByLevel
	local open = slots[level] or slots[1]
	local folder = model:FindFirstChild("Showcases")
	local added = {}
	for slot, showcase in plot.showcases do
		showcase:SetAttribute("Open", slot <= open)
		local shown = slot <= open + GameConfig.Museum.LockedShown
		if shown and not showcase.Parent then
			table.insert(added, showcase)
		end
		showcase.Parent = if shown then folder else nil
		refreshPlace(showcase)
	end
	return added
end

return PartBuilder
