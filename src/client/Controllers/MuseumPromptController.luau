-- Показывает подсказки музея только там, где действие имеет смысл: в своём музее, по состоянию витрины, рукам и
-- инвентарю. Только внешний вид: каждое действие всё равно проверяет сервер. «Выставить из инвентаря» открывает окно
-- выбора предмета. Подсказок хозяину на занятом постаменте нет (D104): поворот, перестановка и «Снять» — в окне.
-- «Украсть» — только когда игрок внутри этого музея (зал или открытая галерея, Shared/MuseumSpace — то же правило, что
-- на сервере, D52): снаружи сквозь стену подсказки нет; в Судную ночь проверяется 4 раза в секунду, во время удержания
-- подсказка не прячется (иначе удержание сорвалось бы). Видимость экспоната проверяет сервер.
-- «Replace» («Смысл игры», ч. 4) — единственная подсказка хозяину на занятом месте: только со своей ношей, которой на это
-- место можно, и без замка экспонатов; в ней доход нынешнего и ноши. У тумбы входа — только с Легендарным, от её края.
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
local holding: { [ProximityPrompt]: boolean } = {} -- «Украсть», которую сейчас держат

local MuseumPromptController = {}

local STEAL_CHECK = 0.25 -- секунд между проверками «внутри музея» в Судную ночь и «Replace», пока несут монстра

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

-- Встанет ли своя ноша на место holder сейчас. Точка у тумбы входа (Attachment) заодно переезжает к ближайшему к игроку
-- краю: тумба большая, подсказка — рядом с ним.
local function fits(holder: Instance): boolean
	local itemId = player:GetAttribute("CarryingItemId") :: any
	if
		GameTime.ExhibitLock(GameTime.Now())
		or not RoofSlots.Allowed(itemId, player:GetAttribute("CarryingRarity"), holder:GetAttribute("Slot") :: any)
	then
		return false
	end
	if not holder:IsA("Attachment") then
		return true
	end
	local box = holder.Parent :: BasePart
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return false
	end
	holder.WorldPosition = RoofSlots.Edge(box.CFrame, box.Size, root.Position)
	return (holder.WorldPosition - root.Position).Magnitude <= GameConfig.Museum.PlinthDistance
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
		-- Взлом усиленной двери (D37): чужая дверь, Судная ночь, есть устройство взлома. Уровень проверяет сервер.
		local owner = nil
		local node = holder
		while node and owner == nil do
			owner = node:GetAttribute("OwnerUserId")
			node = node.Parent
		end
		return owner ~= nil
			and owner ~= player.UserId
			and ReplicatedStorage:GetAttribute("Phase") == "DoomNight"
			and (player:GetAttribute("HackDevices") or 0) > 0
			and player:GetAttribute("Knocked") ~= true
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
		return not occupied and carrying and (not holder:IsA("Attachment") or fits(holder))
	elseif action == "Replace" then
		return occupied and player:GetAttribute("CarryingUid") ~= nil and fits(holder)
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
	if prompt:GetAttribute("Action") == "Steal" then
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
	player:GetAttributeChangedSignal("InCannon"):Connect(refreshAll)
	player:GetAttributeChangedSignal("DumbbellLevel"):Connect(refreshAll)
	player:GetAttributeChangedSignal("Knocked"):Connect(refreshAll)
	player:GetAttributeChangedSignal("HackDevices"):Connect(refreshAll)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(refreshAll)
	-- «Украсть» зависит от того, где стоит игрок: в Судную ночь — проверять по ходу; «Replace» и тумба входа — тоже
	task.spawn(function()
		while true do
			task.wait(STEAL_CHECK)
			if player:GetAttribute("CarryingUid") ~= nil then
				for prompt in prompts do
					if
						prompt:GetAttribute("Action") == "Replace"
						or (prompt.Parent and prompt.Parent:IsA("Attachment"))
					then
						refresh(prompt)
					end
				end
			end
			if ReplicatedStorage:GetAttribute("Phase") == "DoomNight" then
				for prompt in prompts do
					if prompt:GetAttribute("Action") == "Steal" then
						prompt.Enabled = shouldShow(prompt)
					end
				end
			end
		end
	end)
end

return MuseumPromptController
