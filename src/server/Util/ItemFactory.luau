-- Создаёт видимый предмет с подписью над ним (BillboardGui, D45): название цветом редкости и строка «Редкость ·
-- +доход/сек» (D100: редкость и доход особи — по атрибутам Rarity и Stage предмета, их ставит ItemRegistry; подпись
-- обновляется при их смене; без атрибута — редкость вида), ширина — по длине названия (UITokens.ItemLabel); раскладку на экране делает клиент
-- (ItemLabelController).
-- Корень предмета — всегда один Part: с ним работают реестр, перенос, витрины и сохранение.
-- Если для предмета загружен меш (Config/ItemModels), корень — невидимый хитбокс по габаритам модели, а модель из
-- Blender («Visual», MeshPart с SurfaceAppearance D39) приварена к нему внутри. Иначе корень — сам цветной Part
-- нужной формы (заготовка до импорта). Карты SurfaceAppearance игровой скрипт задать не может (права плагина) —
-- копируется шаблон из Server/Looks (его создаёт Rojo, scripts/make_looks.py). Только внешний вид, без логики.
-- Живое существо из частей (D55, Config/CreatureRigs — босс 3): корень — невидимый хитбокс, каждая видимая часть —
-- её меш D54 (MeshPart из ItemModels.Creatures с картами Looks/<id>, стоит в центре габарита меша, повёрнут на
-- ItemModels.CreatureTurn) или, если меша нет или он не загрузился, блоки Part-версии (резерв); сустав части —
-- меш или первый блок: Motor6D (имя = имя части) от сустава родителя (или от корня), остальные блоки приварены к
-- нему. Скрытые части (подставка D54) не строятся — их дети крепятся к ближайшему видимому предку. Лицо — вперёд
-- (−Z). Оживляет клиент (Transform моторов, Controllers/CreatureController) — одинаково для мешей и блоков.
-- Этап C.2: у стеклянных по дизайну предметов (Config/ItemGlass — банка, шлем, бутылка, колпак) к модели приварены
-- прозрачные стенки (ItemGlass.Style) между её светлыми рёбрами; они — часть модели и видны везде, где модель (мир, перенос,
-- постамент, предпросмотр); мигание D10 их тоже касается.
-- Светящиеся части существ (роль glow в Config/CreatureRigs — стёкла фонарей сороконожки, владелец 2026-11-29):
-- Neon цветом glow и мягкий PointLight (GameConfig.CreatureGlow).
-- Монстры D78 (rig.EyeCam): Attachment «EyeCam» в части глаз — точка и направление взгляда для камеры «глазами».
-- Новый монстр зоны (stage в Config/Items, D107, D110): Create(вид, редкость особи) сразу строит её лицо (меши и карты
-- лица — Shared/MonsterSize.Face) и рост; масштаб — в атрибуте RigScale корня (клиент умножает на него сдвиги клипов).
-- Копия для превью и сцены поимки — CreatePreview: то же лицо и золото в размере модели.
-- Тексты со вставками — Loc.Msg (D105).
-- Зависит от Loc, AssetService, Config/Items, Config/GameConfig, Config/ItemModels, Config/ItemGlass, Config/CreatureRigs, Config/Rarities,
-- Config/UITokens, Shared/MonsterSize, Shared/NumberFormat, Shared/ThrowRules, Server/Looks.

local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local CreatureRigs = require(ReplicatedStorage.Shared.Config.CreatureRigs)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local ItemModels = require(ReplicatedStorage.Shared.Config.ItemModels)
local ItemGlass = require(ReplicatedStorage.Shared.Config.ItemGlass)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local UITokens = require(ReplicatedStorage.Shared.Config.UITokens)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Looks = ServerScriptService.Server.Looks

local VISUAL_NAME = "Visual"
local GLASS_NAME = "Glass"
local BLOCK_NAME = "Blk" -- блок Part-версии существа (D55)
local FACE = CFrame.Angles(0, math.pi, 0) -- скелет D54 смотрит в +Z, предметы — вперёд (−Z)

local templates: { [string]: MeshPart } = {}
local creatureTemplates: { [string]: { [string]: MeshPart } } = {} -- [предмет][часть] — загруженные меши частей
local creatureOverrides: { [string]: { [string]: MeshPart } } = {} -- подстановка в Studio (тесты, предпросмотр)

-- Меши частей существа: подстановка Studio, иначе загруженные (nil — Part-версия целиком).
local function creatureMeshes(itemId: string): { [string]: MeshPart }?
	if ItemModels.ForceCreatureParts then
		return nil
	end
	return creatureOverrides[itemId] or creatureTemplates[itemId]
end

local ItemFactory = {}

-- Меш предмета с картами D39 по описанию из ItemModels (ждёт сеть). nil — меша нет или он не загрузился.
local function loadModel(itemId: string): MeshPart?
	local model = ItemModels.Models[itemId]
	if not model or not model.mesh then
		return nil
	end
	local ok, result = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(model.mesh :: string))
	end)
	if not ok or not result then
		warn(("[ItemFactory] Меш %s не загрузился: %s"):format(itemId, tostring(result)))
		return nil
	end
	local mesh = result :: MeshPart
	mesh.Name = VISUAL_NAME
	mesh.Size = model.size
	mesh.Material = Enum.Material.SmoothPlastic -- цвет, кольца и тени — в SurfaceAppearance
	mesh.Anchored = false
	mesh.Massless = true
	mesh.CanCollide = false
	mesh.CanQuery = false
	mesh.CanTouch = false
	local look = Looks:FindFirstChild(itemId)
	if look then
		look:Clone().Parent = mesh
	else
		warn(("[ItemFactory] Нет шаблона карт Looks/%s (scripts/make_looks.py)"):format(itemId))
	end
	mesh:SetAttribute("Turn", model.turn or 0)
	return mesh
end

-- Меш части существа (D55) с картами предмета: коробка столкновений (у частей CanCollide выключен), детализация —
-- автоматическая (на слабых телефонах Roblox упрощает меш сам). nil — не загрузился (часть останется блоками).
local function loadCreaturePart(itemId: string, partName: string, uri: string): MeshPart?
	local ok, result = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(uri), {
			CollisionFidelity = Enum.CollisionFidelity.Box,
			RenderFidelity = Enum.RenderFidelity.Automatic,
		})
	end)
	if not ok or not result then
		warn(("[ItemFactory] Меш %s/%s не загрузился: %s"):format(itemId, partName, tostring(result)))
		return nil
	end
	local mesh = result :: MeshPart
	mesh.Material = Enum.Material.SmoothPlastic -- цвет, кольца и тени — в SurfaceAppearance (D39)
	local look = Looks:FindFirstChild(itemId)
	if look then
		look:Clone().Parent = mesh
	else
		warn(("[ItemFactory] Нет шаблона карт Looks/%s (scripts/make_looks.py)"):format(itemId))
	end
	return mesh
end

-- Загружает меши всех предметов один раз при старте (параллельно, ждёт сеть), чтобы Create дальше работал без
-- задержек. Ошибка загрузки — предмет останется заготовкой.
function ItemFactory.Preload()
	local pending = 0
	for itemId in ItemModels.Models do
		pending += 1
		task.spawn(function()
			templates[itemId] = loadModel(itemId)
			pending -= 1
		end)
	end
	for itemId, parts in ItemModels.Creatures do
		creatureTemplates[itemId] = creatureTemplates[itemId] or {}
		for partName, uri in parts do
			pending += 1
			task.spawn(function()
				creatureTemplates[itemId][partName] = loadCreaturePart(itemId, partName, uri)
				pending -= 1
			end)
		end
	end
	while pending > 0 do
		task.wait()
	end
end

-- Только Studio (серверные тесты, предпросмотр мешей D54 без загрузки): подставить меши частей существа
-- ({ [часть] = MeshPart }) или снять подстановку (nil) — снова загруженные меши или Part-версия.
function ItemFactory.SetCreatureMeshes(itemId: string, parts: { [string]: MeshPart }?)
	creatureOverrides[itemId] = parts
end

-- Сколько частей существа строится мешами (0 — Part-версия целиком).
function ItemFactory.CreatureMeshCount(itemId: string): number
	local rig = CreatureRigs[itemId]
	local parts = creatureMeshes(itemId)
	if not rig or not parts then
		return 0
	end
	local count = 0
	for name, spec in rig.Parts do
		if not spec.hidden and parts[name] then
			count += 1
		end
	end
	return count
end

-- Есть ли у предмета загруженная модель (для тестов и проверок).
function ItemFactory.HasModel(itemId: string): boolean
	return templates[itemId] ~= nil
end

-- Строка подписи: размер текста в пределах limits (мин., макс.), белая обводка цвета Ink.
local function labelText(name: string, size: UDim2, position: UDim2, limits: Vector2, parent: Instance): TextLabel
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

-- Подпись над предметом: название (Name) и «Редкость · +доход/сек» (Info). Атрибуты BaseWidth, BaseHeight и BaseLift —
-- исходные размер и подъём: от них клиент считает масштаб под экран и подъём над соседними подписями.
local function addLabel(part: BasePart, def: Items.ItemDef)
	local cfg = UITokens.ItemLabel
	local width = math.clamp((utf8.len(def.displayName) or 0) * cfg.CharWidth + cfg.Padding, cfg.MinWidth, cfg.MaxWidth)
	local lift = part.Size.Y / 2 + cfg.Gap
	local billboard = Instance.new("BillboardGui")
	billboard.Name = "Label"
	billboard.Size = UDim2.fromOffset(width, cfg.Height)
	billboard.StudsOffset = Vector3.new(0, lift, 0)
	billboard.MaxDistance = cfg.MaxDistance
	billboard:SetAttribute("BaseWidth", width)
	billboard:SetAttribute("BaseHeight", cfg.Height)
	billboard:SetAttribute("BaseLift", lift)
	billboard.Parent = part

	local name = labelText("Name", UDim2.fromScale(1, cfg.NameShare), UDim2.new(), cfg.NameTextSize, billboard)
	name.Text = def.displayName
	local share = cfg.NameShare
	local infoSize, infoPosition = UDim2.fromScale(1, 1 - share), UDim2.fromScale(0, share)
	local info = labelText("Info", infoSize, infoPosition, cfg.InfoTextSize, billboard)
	info.TextColor3 = UITokens.Colors.TextOnColor
	info.RichText = true

	-- Цвет и строка «Редкость · +доход/сек» особи: редкость — атрибут Rarity (пусто — вида), доход — средний её
	-- редкости в биоме вида со ступенью Stage (как IncomeService.Of).
	local function refresh()
		local key = Rarities.Normalize(part:GetAttribute("Rarity") or def.rarity)
		local color = UITokens.RarityColor(key)
		name.TextColor3 = color
		local rarity = Loc.Msg("Item.RarityTag", color:ToHex(), Loc.Name(Rarities.Names[key] or key))
		local income = ThrowRules.ItemIncome(part:GetAttribute("ItemId"), key, part:GetAttribute("Stage"))
		-- D105: редкость и доход собирает клиент на своём языке (LocLabelController)
		Loc.Set(
			info,
			if income > 0
				then Loc.Msg("Item.RarityIncome", rarity, cfg.Income:ToHex(), NumberFormat.Short(income))
				else rarity
		)
	end
	refresh()
	part:GetAttributeChangedSignal("Rarity"):Connect(refresh)
	part:GetAttributeChangedSignal("Stage"):Connect(refresh)
end

-- Светящаяся часть существа: Neon цветом color (карты SurfaceAppearance снимаются — иначе цвет не виден) и свет.
local function glowPart(part: BasePart, color: string)
	for _, child in part:GetChildren() do
		if child:IsA("SurfaceAppearance") then
			child:Destroy()
		end
	end
	if part:IsA("MeshPart") then
		part.TextureID = ""
	end
	part.Material = Enum.Material.Neon
	part.Color = Color3.fromHex(color)
	part.CastShadow = false
	local light = Instance.new("PointLight")
	light.Color = part.Color
	light.Brightness = GameConfig.CreatureGlow.Brightness
	light.Range = GameConfig.CreatureGlow.Range
	light.Shadows = false
	light.Parent = part
end

-- Золото Легендарного (D100): у особи с атрибутом Rarity = Legendary карты Looks/<id> заменяются на Looks/<id>_Gold
-- (та же светотень, ColorMap золотая — scripts/d100_gold_map.py), у прочих — обычные. Нет золотого шаблона — вид
-- остаётся своим. Пустой Rarity — редкость вида (как в подписи). Меняются только карты этого предмета (у светящихся частей карт нет — их не трогает).
local function dressRarity(part: BasePart, itemId: string, speciesRarity: string?)
	local gold = Looks:FindFirstChild(itemId .. "_Gold")
	if not gold then
		return
	end
	local plain = Looks:FindFirstChild(itemId)
	local function apply()
		local legendary = Rarities.Normalize(part:GetAttribute("Rarity") or speciesRarity) == "Legendary"
		local want = if legendary then gold else plain
		if not want then
			return
		end
		for _, look in part:GetDescendants() do
			local ours = look.Name == itemId or look.Name == gold.Name
			if look:IsA("SurfaceAppearance") and ours and look.Name ~= want.Name then
				local fresh = want:Clone()
				fresh.Parent = look.Parent
				look:Destroy()
			end
		end
		part:SetAttribute("Gold", legendary)
	end
	apply()
	part:GetAttributeChangedSignal("Rarity"):Connect(apply)
end

local function block(size: Vector3, color: string): Part
	local b = Instance.new("Part")
	b.Name = BLOCK_NAME
	b.Size = size
	b.Color = Color3.fromHex(color)
	b.Material = Enum.Material.Plastic
	b.TopSurface = Enum.SurfaceType.Smooth
	b.BottomSurface = Enum.SurfaceType.Smooth
	b.Anchored = false
	b.Massless = true
	b.CanCollide = false
	b.CanQuery = false
	b.CanTouch = false
	return b
end

-- Существо из частей (D55) внутри корня root: у части — её меш (meshes[часть]) или блоки Part-версии; scale — масштаб
-- скелета (рост по редкости, D110; корень уже нужного размера); stern — суровое лицо: у части может быть свой габарит
-- меша (поле stern, брови шире). Возвращает число деталей.
local function buildCreature(
	root: Part,
	rig: any,
	meshes: { [string]: MeshPart }?,
	scale: number?,
	stern: boolean?
): number
	local k = scale or 1
	-- низ живого существа — на низ корня, середина — по центру, лицо вперёд
	local origin = FACE * CFrame.new(-rig.Center.X * k, -root.Size.Y / 2 - rig.Lift * k, -rig.Center.Z * k)
	local meshTurn = CFrame.Angles(0, math.rad(ItemModels.CreatureTurn), 0)
	local frames: { [string]: CFrame } = {} -- точка вращения части в осях корня (покой)
	-- сустав части: деталь (меш или первый блок) и её положение от точки вращения части
	local joints: { [string]: { part: BasePart, offset: CFrame } } = {}
	local count = 0
	-- ближайший предок с деталями (скрытая подставка не строится); nil — крепить к корню
	local function visibleAncestor(name: string?): string?
		while name and not joints[name] do
			name = rig.Parts[name].parent
		end
		return name
	end
	for _, name in rig.Order do
		local spec = rig.Parts[name]
		frames[name] = origin * CFrame.new(spec.pivot * k)
		local template = if spec.hidden then nil else meshes and meshes[name]
		if not template and #spec.blocks == 0 then
			continue
		end
		local joint: BasePart, offset: CFrame
		if template then
			-- меш D54: импорт ставит MeshPart в центр габарита меша части, повёрнутым на CreatureTurn
			local box = if stern and spec.stern then spec.stern else spec
			joint = template:Clone()
			joint.Size = box.size * k
			joint.Anchored = false
			joint.Massless = true
			joint.CanCollide = false
			joint.CanQuery = false
			joint.CanTouch = false
			if spec.transparency then
				-- прозрачная часть (желе, купол — босс 5): внутренности видны; мигание D10 считает от неё
				joint.Transparency = spec.transparency
				joint:SetAttribute("GlassTransparency", spec.transparency)
			end
			offset = CFrame.new(box.center * k) * meshTurn
		else
			local first = spec.blocks[1]
			joint = block(first[2] * k, first[3])
			offset = CFrame.new(first[1] * k)
		end
		joint.Name = name
		if spec.glow then
			glowPart(joint, spec.glow)
		end
		joint.CFrame = root.CFrame * frames[name] * offset
		local motor = Instance.new("Motor6D")
		motor.Name = name
		motor.Part1 = joint
		local ancestor = visibleAncestor(spec.parent)
		if ancestor then
			-- C0: точка вращения части в осях сустава предка (его покой — pivot предка + положение детали)
			local j = joints[ancestor]
			motor.Part0 = j.part
			motor.C0 = (frames[ancestor] * j.offset):Inverse() * frames[name]
		else
			motor.Part0 = root
			motor.C0 = frames[name]
		end
		motor.C1 = offset:Inverse() -- от точки вращения к детали
		motor.Parent = joint
		joint.Parent = root
		joints[name] = { part = joint, offset = offset }
		count += 1
		local eye = rig.EyeCam
		if eye and eye.part == name then
			-- глаза монстра D78 (камера «глазами» в сцене поимки): точка от точки вращения части, взгляд вперёд
			-- (+Z скелета) и вниз на pitch; offset — тот же, что у детали (меш или первый блок)
			local cam = Instance.new("Attachment")
			cam.Name = "EyeCam"
			cam.CFrame = offset:Inverse()
				* CFrame.new(eye.at * k)
				* CFrame.Angles(0, math.pi, 0)
				* CFrame.Angles(math.rad(eye.pitch), 0, 0)
			cam.Parent = joint
		end
		if template then
			continue
		end
		local first = spec.blocks[1][1]
		for i = 2, #spec.blocks do
			local entry = spec.blocks[i]
			local b = block(entry[2] * k, entry[3])
			b.CFrame = joint.CFrame * CFrame.new((entry[1] - first) * k)
			local weld = Instance.new("Weld")
			weld.Part0 = joint
			weld.Part1 = b
			weld.C0 = CFrame.new((entry[1] - first) * k)
			weld.Parent = b
			b.Parent = root
			count += 1
		end
	end
	root:SetAttribute("Creature", true)
	if k ~= 1 then
		root:SetAttribute("RigScale", k)
	end
	return count
end

-- Для пробных монстров D107 (только Studio, Util/DevMonsters): та же загрузка частей, сборка и золото, что у предметов.
ItemFactory.LoadCreaturePart = loadCreaturePart
ItemFactory.BuildCreature = buildCreature
ItemFactory.DressRarity = dressRarity

-- Стеклянные стенки (этап C.2) у модели visual: тонкие прозрачные детали на сварке к мешу, концы уходят в его рёбра и
-- кольца. Базовая прозрачность — в атрибуте GlassTransparency (мигание D10 считает от неё).
local function addGlass(visual: BasePart, itemId: string)
	local panes = ItemGlass.Items[itemId]
	if not panes then
		return
	end
	local style = ItemGlass.Style
	for _, p in panes do
		local pane = Instance.new("Part")
		pane.Name = GLASS_NAME
		pane.Size = p.size
		pane.Material = (Enum.Material :: any)[style.Material] or Enum.Material.SmoothPlastic
		pane.Color = Color3.fromHex(style.Color)
		pane.Transparency = style.Transparency
		pane.Reflectance = style.Reflectance
		pane.TopSurface = Enum.SurfaceType.Smooth
		pane.BottomSurface = Enum.SurfaceType.Smooth
		pane.CastShadow = false
		pane.Anchored = false
		pane.Massless = true
		pane.CanCollide = false
		pane.CanQuery = false
		pane.CanTouch = false
		pane:SetAttribute("GlassTransparency", style.Transparency)
		local offset = CFrame.fromMatrix(p.center, p.right, p.up, p.right:Cross(p.up))
		pane.CFrame = visual.CFrame * offset
		local weld = Instance.new("Weld")
		weld.Part0 = visual
		weld.Part1 = pane
		weld.C0 = offset
		weld.Parent = pane
		pane.Parent = visual
	end
end

-- Габарит корня предмета — тот же, что у Create (по загруженной модели или Config/Items): хитбокс экспоната башни.
function ItemFactory.SizeOf(itemId: string): Vector3
	local template = templates[itemId]
	if template then
		return template.Size
	end
	local def = Items[itemId]
	assert(def, "Нет предмета в Config/Items: " .. tostring(itemId))
	return def.size
end

-- rarity — редкость особи: у нового монстра зоны от неё лицо, рост и золото (пусто — редкость вида), у прочих — как
-- раньше (золото D100 — по атрибуту Rarity, его ставит ItemRegistry). place — куда особь: от места зависит рост (D111),
-- «Preview» — копия для интерфейса и сцены поимки: размер модели, без роста по редкости (сцена сама приводит всех к
-- одному росту).
local function create(itemId: string, rarity: string?, place: MonsterSize.Place | "Preview"): Part
	local def = Items[itemId]
	assert(def, "Нет предмета в Config/Items: " .. tostring(itemId))
	local template = templates[itemId]
	local face = MonsterSize.Face(itemId, rarity)
	local scale = if place == "Preview" then 1 else MonsterSize.Scale(itemId, rarity, place)

	local part = Instance.new("Part")
	part.Name = itemId
	part.Anchored = true
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part:SetAttribute("ItemId", itemId)
	local rig = CreatureRigs[itemId]
	if template then
		-- Невидимый хитбокс по размеру модели, модель приварена к нему.
		part.Size = template.Size
		part.Transparency = 1
		part.CastShadow = false
		local visual = template:Clone()
		local turn = CFrame.Angles(0, math.rad(template:GetAttribute("Turn") or 0), 0)
		visual.CFrame = part.CFrame * turn
		visual.Parent = part
		-- Weld (не WeldConstraint): жёстко держит модель в центре корня, даже когда закреплённый
		-- корень переставляют через CFrame (WeldConstraint в этом случае модель не тянул).
		local weld = Instance.new("Weld")
		weld.Part0 = part
		weld.Part1 = visual
		weld.C0 = turn
		weld.C1 = CFrame.identity
		weld.Parent = visual
		addGlass(visual, itemId)
	elseif rig then
		-- Живое существо из частей (D55): невидимый хитбокс по габаритам существа, блоки частей на суставах.
		part.Size = def.size * scale
		part.Transparency = 1
		part.CastShadow = false
		buildCreature(part, rig, creatureMeshes(face), scale, face ~= itemId)
	else
		part.Shape = (Enum.PartType :: any)[def.shape] or Enum.PartType.Block
		part.Size = def.size
		part.Color = def.color
		part.Material = def.material or Enum.Material.Plastic
	end
	addLabel(part, def)
	if rarity and MonsterSize.Has(itemId) then
		part:SetAttribute("Rarity", rarity) -- до записи в реестр: золото и подпись — сразу по особи
	end
	dressRarity(part, face, def.rarity)
	return part
end

-- place — рост для рук (по умолчанию) или для постамента двора (D111).
function ItemFactory.Create(itemId: string, rarity: string?, place: MonsterSize.Place?): Part
	return create(itemId, rarity, place or "Hand")
end

function ItemFactory.CreatePreview(itemId: string, rarity: string?): Part
	return create(itemId, rarity, "Preview")
end

local function scaled(cf: CFrame, f: number): CFrame
	return cf.Rotation + cf.Position * f
end

-- Рост готовой особи для нового места (D111: Эпический в руках 6.5, на постаменте 10.5): меняет размеры деталей, суставы
-- и подпись той же модели — подсказки, uid и атрибуты остаются. Прежние монстры меняют рост только в хранилище (D112).
-- Корень меняет размер: на место его ставит вызывающий — по новому part.Size (в руках — поправив сварку).
function ItemFactory.Resize(part: BasePart, place: MonsterSize.Place)
	ItemFactory.ScaleTo(part, MonsterSize.Scale(part:GetAttribute("ItemId"), part:GetAttribute("Rarity"), place))
end

-- То же по готовому множителю want к размеру модели (плавная смена роста ноши — CarryService.SetPlace).
function ItemFactory.ScaleTo(part: BasePart, want: number)
	local itemId = part:GetAttribute("ItemId")
	local f = want / (part:GetAttribute("RigScale") or 1)
	if math.abs(f - 1) < 1e-4 then
		return
	end
	local inWorld = part:IsDescendantOf(workspace)
	for _, d in part:GetDescendants() do
		if d:IsA("JointInstance") then
			d.C0, d.C1 = scaled(d.C0, f), scaled(d.C1, f)
		elseif d:IsA("Attachment") then
			d.Position *= f
		elseif d:IsA("BasePart") then
			d.Size *= f
			if not inWorld then -- вне мира суставы деталей не двигают
				d.CFrame = part.CFrame * scaled(part.CFrame:ToObjectSpace(d.CFrame), f)
			end
		end
	end
	local height = part.Size.Y
	part.Size = if MonsterSize.Has(itemId) then Items[itemId].size * want else part.Size * f
	part:SetAttribute("RigScale", want)
	local up = (part.Size.Y - height) / 2
	for _, gui in part:GetChildren() do
		if gui:IsA("BillboardGui") then -- подпись и доход остаются над верхом модели
			gui.StudsOffset += Vector3.new(0, up, 0)
			local lift = gui:GetAttribute("BaseLift")
			if lift then
				gui:SetAttribute("BaseLift", lift + up)
			end
		end
	end
end

-- Прозрачность видимого предмета (мигание D10): у модели — меш, у существа — его детали (блоки или меши), у Part — он.
function ItemFactory.SetVisualTransparency(part: BasePart, transparency: number)
	local visual = part:FindFirstChild(VISUAL_NAME)
	if visual and visual:IsA("BasePart") then
		visual.Transparency = transparency
		for _, pane in visual:GetChildren() do
			local base = pane:GetAttribute("GlassTransparency")
			if base and pane:IsA("BasePart") then
				pane.Transparency = 1 - (1 - base) * (1 - transparency)
			end
		end
	elseif part:GetAttribute("Creature") then
		for _, child in part:GetChildren() do
			if child:IsA("BasePart") then
				local base = child:GetAttribute("GlassTransparency") -- прозрачная часть существа (босс 5)
				child.Transparency = if base then 1 - (1 - base) * (1 - transparency) else transparency
			end
		end
	else
		part.Transparency = transparency
	end
end

return ItemFactory
