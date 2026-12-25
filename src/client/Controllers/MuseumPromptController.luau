-- Показывает подсказки музея только там, где действие имеет смысл: в своём музее, по состоянию витрины, рукам и
-- инвентарю. Только внешний вид: каждое действие всё равно проверяет сервер. «Выставить из инвентаря» открывает окно
-- выбора предмета. Подсказок хозяину на занятом постаменте нет (D104): поворот, перестановка и «Снять» — в окне.
-- «Украсть» — только когда игрок внутри этого музея (зал или открытая галерея, Shared/MuseumSpace — то же правило, что
-- на сервере, D52): снаружи сквозь стену подсказки нет; в Судную ночь проверяется 4 раза в секунду, во время удержания
-- подсказка не прячется (иначе удержание сорвалось бы). Видимость экспоната проверяет сервер.
-- «Replace» («Смысл игры», ч. 4) — единственная подсказка хозяину на занятом месте: только со своей ношей, которой на это
-- место можно, и без замка экспонатов; в ней доход нынешнего и ноши. У тумбы входа — только с Легендарным, от её края.
-- «Display» (D125): у постамента — только с ношей, которая на нём стоит (Легендарного — нет), и под замком тоже: сервер
-- скажет, куда деть монстра; у тумбы входа — от её края, у мест крыши 22–24 — стоя на крыше, оба — без замка.
-- Чужая Стальная дверь (D126): есть отмычка её уровня или выше — «Hack», нет — «Break» и дольше; посреди удержания вид не
-- меняется (сервер помнит свой с его начала). С полными руками и у музея, который грабить нельзя (знак RaidSign),
-- подсказки нет: сервер отказал бы; начатое удержание не прячется (D127).
-- Пушка (D101): «В пушку» / «Выйти» — только у своей.
-- Зависит от тега MuseumPrompt, атрибутов, InventoryController, Loc, Shared/MuseumSpace, GameTime, NumberFormat, RoofSlots.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))
local GameTime = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameTime"))
local Loc = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Loc"))
local MuseumSpace = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("MuseumSpace"))
local NumberFormat = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("NumberFormat"))
local RoofSlots = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("RoofSlots"))
local InventoryController = require(script.Parent:WaitForChild("InventoryController"))

local PROMPT_TAG = "MuseumPrompt"

local player = Players.LocalPlayer
local prompts: { [ProximityPrompt]: true } = {}
-- слабые ключи: витрины и двери защиты уничтожаются (конец ночи, выход владельца) — таблица их не держит
local watched: { [Instance]: true } = setmetatable({}, { __mode = "k" }) :: any
local holding: { [ProximityPrompt]: boolean } = {} -- «Украсть» или дверь, которую сейчас держат

local MuseumPromptController = {}

local CLOSED = { Safe = true, Robbed = true, Empty = true } -- знаки RaidSign: грабить нельзя, дверь ломать незачем
local STEAL_CHECK = 0.25 -- секунд между проверками «внутри музея» в Судную ночь и, пока несут монстра, — «Replace», тумбы и крыши

-- Игрок там, откуда крадут с места slot: внутри музея участка plot или, у места крыши, на крыше (D52, D112).
local function insideOf(plot: Model, slot: any): boolean
	local origin = plot:GetAttribute("FloorOrigin")
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if typeof(origin) ~= "CFrame" or not root or not root:IsA("BasePart") then
		return false
	end
	local space = { model = plot, floorOrigin = origin, level = plot:GetAttribute("MuseumLevel") or 1 }
	return MuseumSpace.CanStealFrom(space, root.Position, slot)
end

-- Можно ли особи в руках на место holder: Легендарному — только на тумбу входа и крышу, остальным — только на постаменты.
local function allowed(holder: Instance): boolean
	local itemId = player:GetAttribute("CarryingItemId") :: any
	return RoofSlots.Allowed(itemId, player:GetAttribute("CarryingRarity"), holder:GetAttribute("Slot") :: any)
end

-- Встанет ли своя ноша на место holder музея plot сейчас. Точка у тумбы входа (Attachment) заодно переезжает к
-- ближайшему к игроку краю: тумба большая, подсказка — рядом с ним.
local function fits(holder: Instance, plot: Model): boolean
	if GameTime.ExhibitLock(GameTime.Now()) or not allowed(holder) then
		return false
	end
	if not holder:IsA("Attachment") then
		local slot = holder:GetAttribute("Slot")
		return not RoofSlots.Is(slot) or insideOf(plot, slot) -- место крыши — только с крыши (D125)
	end
	local box = holder.Parent :: BasePart
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return false
	end
	holder.WorldPosition = RoofSlots.Edge(box.CFrame, box.Size, root.Position)
	return (holder.WorldPosition - root.Position).Magnitude <= GameConfig.Museum.PlinthDistance
end

-- Участок с хозяином, в котором стоит holder.
local function ownedPlot(holder: Instance?): Instance?
	local node = holder
	while node and node:GetAttribute("OwnerUserId") == nil do
		node = node.Parent
	end
	return node
end

local function shouldShow(prompt: ProximityPrompt): boolean
	local holder = prompt.Parent
	local plot = holder and holder:FindFirstAncestorWhichIsA("Model")
	local action = prompt:GetAttribute("Action")
	if action == "SellShop" then
		return true -- лавка SELL: общая
	end
	if holder and holder:GetAttribute("Open") == false then
		return false -- место музея ещё закрыто (D48-C: откроется на уровне UnlockLevel)
	end
	if action == "Hack" then
		-- Взлом Стальной двери: чужая дверь, Судная ночь, руки свободны, музей грабить можно.
		local owned = ownedPlot(holder)
		return owned ~= nil
			and owned:GetAttribute("OwnerUserId") ~= player.UserId
			and ReplicatedStorage:GetAttribute("Phase") == "DoomNight"
			and player:GetAttribute("Knocked") ~= true
			and (
				holding[prompt]
				or (player:GetAttribute("CarryingItemId") == nil and not CLOSED[owned:GetAttribute("RaidSign")])
			)
	end
	if action == "Steal" then
		-- Судная ночь (D46): чужой выставленный экспонат, руки свободны, вор не оглушён. Остальное решает сервер.
		local owner = plot and plot:GetAttribute("OwnerUserId")
		return holder ~= nil
			and owner ~= nil
			and owner ~= player.UserId
			and holder:GetAttribute("Occupied") == true
			and ReplicatedStorage:GetAttribute("Phase") == "DoomNight"
			and player:GetAttribute("CarryingItemId") == nil
			and player:GetAttribute("Knocked") ~= true
			and (holding[prompt] or insideOf(plot :: Model, holder:GetAttribute("Slot")))
	end
	if not holder or not plot or plot:GetAttribute("OwnerUserId") ~= player.UserId then
		return false
	end
	local carrying = player:GetAttribute("CarryingItemId") ~= nil
	local stored = player:GetAttribute("StorageCount") or 0
	local occupied = holder:GetAttribute("Occupied") == true

	if action == "VaultInventory" or action == "VaultDefense" then
		return true -- своё хранилище (D48-C); окно откроет сервер после проверки
	elseif action == "Display" then
		if occupied or not carrying then
			return false
		end
		return if RoofSlots.Is(holder:GetAttribute("Slot")) then fits(holder, plot) else allowed(holder)
	elseif action == "Replace" then
		return occupied and player:GetAttribute("CarryingUid") ~= nil and fits(holder, plot)
	elseif action == "FromStorage" then
		return not occupied and not carrying and stored > 0
	elseif action == "ChestStore" then
		return carrying -- D46: несомое — в инвентарь в любой момент
	elseif action == "Upgrade" then
		-- Табличка «Улучшение» своего двора (D34): пока гантель не максимальная и руки пустые.
		return not carrying and (player:GetAttribute("DumbbellLevel") or 1) < GameConfig.Progression.Dumbbell.MaxLevel
	end
	return false
end

local function refresh(prompt: ProximityPrompt)
	local show = shouldShow(prompt)
	if show and prompt:GetAttribute("Action") == "Replace" then
		local holder = prompt.Parent :: Instance
		local old = InventoryController.IncomeOnSlot(holder:GetAttribute("Slot") :: any)
		local new = player:GetAttribute("CarryingIncome") :: any
		if holder:IsA("Attachment") then -- собранный текст — уже на языке игрока: автоперевод выключен
			prompt.AutoLocalize = false
			prompt.ObjectText = Loc.Tr("Entrance")
		end
		prompt.ActionText =
			Loc.Text(Loc.Msg("Museum.ReplaceFor", NumberFormat.Short(old), NumberFormat.Short(new or 0)))
	end
	if show and prompt:GetAttribute("Action") == "Hack" and not holding[prompt] then
		local level = (ownedPlot(prompt.Parent) :: Instance):GetAttribute("MuseumLevel") or 1
		local pick = (player:GetAttribute("HackLevel") or 0) >= level
		prompt.ActionText = if pick then "Hack" else "Break"
		prompt.HoldDuration = if pick then GameConfig.Defense.HackSeconds else GameConfig.Defense.BreakSeconds
	end
	prompt.Enabled = show
end

local function refreshAll()
	for prompt in prompts do
		refresh(prompt)
	end
end

local function watch(instance: Instance?, attribute: string)
	if instance and not watched[instance] then
		watched[instance] = true
		instance:GetAttributeChangedSignal(attribute):Connect(refreshAll)
	end
end

local function track(prompt: Instance)
	if not prompt:IsA("ProximityPrompt") then
		return
	end
	prompts[prompt] = true
	local holder = prompt.Parent
	watch(holder, "Occupied")
	watch(holder and holder:FindFirstAncestorWhichIsA("Model"), "OwnerUserId")
	if prompt:GetAttribute("Action") == "Steal" or prompt:GetAttribute("Action") == "Hack" then
		prompt.PromptButtonHoldBegan:Connect(function()
			holding[prompt] = true
		end)
		prompt.PromptButtonHoldEnded:Connect(function()
			holding[prompt] = nil
		end)
	end
	if prompt:GetAttribute("Action") == "FromStorage" then
		prompt.Triggered:Connect(function()
			local slot = holder and holder:GetAttribute("Slot")
			if type(slot) == "number" then
				InventoryController.OpenForSlot(slot)
			end
		end)
	end
	refresh(prompt)
end

function MuseumPromptController.Init()
	CollectionService:GetInstanceAddedSignal(PROMPT_TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(PROMPT_TAG):Connect(function(prompt)
		prompts[prompt :: ProximityPrompt] = nil
		holding[prompt :: ProximityPrompt] = nil
	end)
	for _, prompt in CollectionService:GetTagged(PROMPT_TAG) do
		track(prompt)
	end
	player:GetAttributeChangedSignal("CarryingItemId"):Connect(refreshAll)
	player:GetAttributeChangedSignal("CarryingUid"):Connect(refreshAll) -- снимается после CarryingItemId: «Replace»
	player:GetAttributeChangedSignal("StorageCount"):Connect(refreshAll)
	player:GetAttributeChangedSignal("MuseumSlots"):Connect(refreshAll) -- куплен уровень: места открылись
	player:GetAttributeChangedSignal("InCannon"):Connect(refreshAll)
	player:GetAttributeChangedSignal("DumbbellLevel"):Connect(refreshAll)
	player:GetAttributeChangedSignal("Knocked"):Connect(refreshAll)
	player:GetAttributeChangedSignal("HackLevel"):Connect(refreshAll)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(refreshAll)
	-- «Украсть» зависит от того, где стоит игрок, а вид двери — и от уровня музея: в Судную ночь — проверять по ходу;
	-- «Replace», тумба и крыша — тоже
	task.spawn(function()
		while true do
			task.wait(STEAL_CHECK)
			if player:GetAttribute("CarryingUid") ~= nil then
				for prompt in prompts do
					local action, holder = prompt:GetAttribute("Action"), prompt.Parent
					if
						action == "Replace"
						or (action == "Display" and holder and RoofSlots.Is(holder:GetAttribute("Slot")))
					then
						refresh(prompt)
					end
				end
			end
			if ReplicatedStorage:GetAttribute("Phase") == "DoomNight" then
				for prompt in prompts do
					if prompt:GetAttribute("Action") == "Steal" or prompt:GetAttribute("Action") == "Hack" then
						refresh(prompt)
					end
				end
			end
		end
	end)
end

return MuseumPromptController
