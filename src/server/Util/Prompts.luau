-- Подсказки музея (ProximityPrompt) с атрибутом Action и тегом MuseumPrompt.
-- Клиент по тегу и Action решает, какие показать; сервер в каждом Triggered сам проверяет всё заново.
-- Клавиша E — действие; BindHold — удержание (кража, взлом). Поворот, перестановка и «Снять» — в окне «Инвентарь»
-- (D104); хозяину на занятом постаменте — только «Replace», и только с монстром в руках.
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, CollectionService, Config/GameConfig, Shared/PenRules.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Loc = require(ReplicatedStorage.Shared.Loc)
local PenRules = require(ReplicatedStorage.Shared.PenRules)

local Prompts = {}

Prompts.Tag = "MuseumPrompt"

type ActionSpec = { text: string, key: Enum.KeyCode, gamepadKey: Enum.KeyCode, offset: Vector2, hold: number? }

-- Подсказки на одной витрине разнесены по вертикали (UIOffset, px), чтобы не перекрывать друг друга.
Prompts.Actions = {
	Display = {
		text = "Display",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	FromStorage = {
		text = "Display from inventory",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	-- Замена с рук на занятом своём месте («Смысл игры», ч. 4): текст с доходами собирает клиент (MuseumPromptController)
	Replace = {
		text = "Replace",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
		hold = GameConfig.Museum.ReplaceHold,
	},
	-- Лавка SELL (SellShopService): с монстром — продажа, с пустыми руками — инвентарь
	SellShop = {
		text = "Sell",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	Upgrade = {
		text = "Upgrade dumbbell",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	ChestStore = {
		text = "To inventory",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	-- Судная ночь (D46): удержание (GameConfig.Theft.HoldSeconds ставит TheftService); на телефоне — экранная кнопка
	-- подсказки с тем же удержанием.
	-- Взлом Стальной двери (D126): «Break» — без отмычки; с отмычкой клиент сам ставит «Hack» и время короче
	-- (MuseumPromptController).
	-- Хранилище D48-C: терминал — окно «Инвентарь», центр безопасности — окно «Защита» (только владельцу).
	VaultInventory = {
		text = "Inventory",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	VaultDefense = {
		text = "Defense",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	Hack = {
		text = "Break",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
	Steal = {
		text = "Snatch",
		key = Enum.KeyCode.E,
		gamepadKey = Enum.KeyCode.ButtonX,
		offset = Vector2.zero,
	},
} :: { [string]: ActionSpec }

-- parent — деталь или точка (Attachment: тумба у входа).
function Prompts.Create(parent: Instance, action: string, objectText: Loc.Text, distance: number): ProximityPrompt
	local spec = Prompts.Actions[action]
	assert(spec, "Неизвестное действие подсказки: " .. tostring(action))
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = action .. "Prompt"
	prompt.ActionText = spec.text
	Loc.Set(prompt, objectText) -- D105: со вставкой — клиент соберёт на своём языке (LocLabelController)
	prompt.KeyboardKeyCode = spec.key
	prompt.GamepadKeyCode = spec.gamepadKey
	prompt.UIOffset = spec.offset
	prompt.HoldDuration = spec.hold or 0
	-- у места шире Обычного (D101) — дальше на лишнюю полуширину, «Replace» — от края поля (D123);
	-- PartBuilder.FitShowcase пересчитывает по BaseDistance при смене формы
	prompt.MaxActivationDistance = distance + PenRules.Reach(parent, action)
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("BaseDistance", distance)
	prompt:SetAttribute("Action", action)
	prompt.Parent = parent
	CollectionService:AddTag(prompt, Prompts.Tag)
	return prompt
end

-- Удержание: начало, отмена (отпустил или ушёл) и завершение. Roblox на сервере шлёт PromptButtonHoldEnded раньше
-- Triggered в том же кадре (проверено тремя клиентами 2026-11-05): немедленная отмена срывала каждую кражу и взлом.
-- Поэтому отмена ждёт GameConfig.HoldRelease.ReleaseGrace: пришёл Triggered — это завершение, отмены нет. Конец
-- удержания сразу после Triggered (обратный порядок) — тоже не отмена.
function Prompts.BindHold(
	prompt: ProximityPrompt,
	onBegin: (Player) -> (),
	onCancel: (Player) -> (),
	onComplete: (Player) -> ()
)
	local DONE = 0 -- только что завершено
	local pending: { [Player]: number } = {} -- номер отпускания, которое ждёт отмены, или DONE
	local count = 0
	local grace = GameConfig.HoldRelease.ReleaseGrace
	prompt.PromptButtonHoldBegan:Connect(function(player)
		-- отпустил и сразу нажал снова: прежнее удержание отменяется сейчас, иначе оно держит бронь и новое не начнётся
		local waiting = pending[player]
		pending[player] = nil
		if waiting and waiting ~= DONE then
			onCancel(player)
		end
		onBegin(player)
	end)
	prompt.PromptButtonHoldEnded:Connect(function(player)
		if pending[player] == DONE then
			pending[player] = nil
			return
		end
		count += 1
		local token = count
		pending[player] = token
		task.delay(grace, function()
			if pending[player] == token then
				pending[player] = nil
				onCancel(player)
			end
		end)
	end)
	prompt.Triggered:Connect(function(player)
		pending[player] = DONE
		onComplete(player)
		task.delay(grace, function()
			if pending[player] == DONE then
				pending[player] = nil
			end
		end)
	end)
end

return Prompts
