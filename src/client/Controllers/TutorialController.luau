-- Обучение новичка на клиенте (D119 п. 3): шаг присылает GuideService (GuideChanged) — крупная панель сверху по центру
-- (UI/GuidePanel), жёлтая линия к цели (UI/GuideLine); на шаге 4 камера один раз показывает монстра (World/MonsterShow);
-- на шаге 5 — учебная ночь (PracticeController) и карточка Судной ночи (UI/RaidCard; таймер в это время пульсирует,
-- закрывается кнопкой или сама). «Skip» убирает всё сразу, не дожидаясь сервера; потом сервер присылает одну последнюю
-- строку (note). Пока игрок в полёте, на экране поимки или под экраном загрузки, ничего не
-- видно; на шаге 5 — и в пушке: сцена и карточка ждут, пока он из неё выйдет. В Судную ночь на шагах пушки — отсчёт до
-- её открытия (обычной ночью она работает: GameTime.TrackClosed), на шаге постамента — до открытия постаментов, если
-- монстр их ждёт (locked). Время строк и карточки идёт, только пока слой виден (не под окном и не в сцене).
-- Место панели свободно — его занимает строка цели (Controllers/GoalController): Free и событие Changed.
-- Старое обучение D55 на клиенте убрано: оно выключено (Throw.OldLoop) и на сервере молчит.
-- Зависит от Loc, Remotes, Shared/GuideRules, Shared/GameTime, Config/GameConfig, UI/HudLayout, UI/GuidePanel,
-- UI/GuideLine, UI/RaidCard, World/MonsterShow, Controllers/PracticeController, PvpController, TimeController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local Loc = require(Shared:WaitForChild("Loc"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientUI = script.Parent.Parent:WaitForChild("UI")
local GuideLine = require(ClientUI:WaitForChild("GuideLine"))
local GuidePanel = require(ClientUI:WaitForChild("GuidePanel"))
local HudLayout = require(ClientUI:WaitForChild("HudLayout"))
local RaidCard = require(ClientUI:WaitForChild("RaidCard"))
local MonsterShow = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("MonsterShow"))
local PracticeController = require(script.Parent:WaitForChild("PracticeController"))
local PvpController = require(script.Parent:WaitForChild("PvpController"))
local TimeController = require(script.Parent:WaitForChild("TimeController"))

local player = Players.LocalPlayer
local cfg = GameConfig.Guide
local TICK = 0.2 -- секунд между проверками отсчётов
local LOADING = "Chargement" -- слой экрана загрузки (src/first/LoadingScreen) в PlayerGui

local TutorialController = {}

local gui: ScreenGui
local screens: PlayerGui
local line: GuideLine.Line
local current: any = nil -- шаг от сервера (GuideChanged) или nil
local skipped = false -- нажал «Skip»: ничего не показывать, пока сервер не ответит
local note: { text: Loc.Text, left: number }? = nil -- последняя строка и сколько ей ещё стоять
local practiced = false -- учебная ночь на этом шаге уже была (или её не будет)
local showed = false -- камера на этом шаге монстра уже показывала
local hint: { text: Loc.Text, left: number? }? = nil -- подсказка Судной ночи (RaidHintController); left — разовая строка
local card: { left: number, view: RaidCard.Card }? = nil
local yielded = false -- место панели занято строкой важнее (Yield)
local free = false -- последний ответ Free, о котором сообщили
local changed = Instance.new("BindableEvent")
TutorialController.Changed = changed.Event -- ответ Free сменился

-- Экран загрузки, экран поимки, полёт и показ добычи: интерфейса обучения нет. На шаге 5 — и в пушке: карточка закрыла бы
-- шкалу и съела нажатие, а сцена в стволе не начнётся.
local function blocked(): boolean
	if
		yielded
		or player:GetAttribute("Catching") ~= nil
		or gui:GetAttribute("HiddenByThrow") == true
		or screens:FindFirstChild(LOADING) ~= nil
	then
		return true
	end
	local raid = not note and not skipped and current ~= nil and current.step == "Raid"
	return raid and (player:GetAttribute("InCannon") == true or player:GetAttribute("InFlight") == true)
end

-- Свободно ли место панели: обучения, последней строки и подсказки нет, интерфейс не спрятан загрузкой или сценой броска.
function TutorialController.Free(): boolean
	return not (current or note or hint) and not blocked()
end

local function closeCard()
	if card then
		card.view.close()
		card = nil
		TimeController.Pulse(false)
	end
end

local function send(action: string)
	Remotes.Get(Remotes.Names.GuideAction):FireServer(action)
end

-- Строка шага: пушка закрыта (Судная ночь), постаменты заперты — отсчёт; «Tap» или «Click» — по устройству.
local function textOf(step: any): Loc.Text
	if step.step == "Strip" or step.step == "Shoot" then
		local state = GameTime.Current()
		if GameTime.TrackClosed(state.phase) then
			return Loc.Msg("Guide.Night", GameTime.Clock(state.endsAt - GameTime.Now()))
		end
	end
	if step.step == "Display" and step.locked then
		local now = GameTime.Now()
		local opens = GameTime.ExhibitOpensAt(now)
		if opens then
			return Loc.Msg("Guide.Locked", GameTime.Clock(opens - now))
		end
	end
	if step.step == "Shoot" then
		local _, touch = HudLayout.Screen()
		return if touch then GuideRules.Texts.Shoot else GuideRules.Texts.ShootMouse
	end
	return step.text
end

local refresh: () -> ()

local function skip()
	skipped = true -- панель, линия и карточка — сразу; ответ сервера только подтвердит
	PracticeController.Stop()
	refresh()
	send("Skip")
end

local function finishCard()
	closeCard()
	current = nil -- следующий шаг пришлёт сервер
	refresh()
	send("RaidSeen")
end

local function draw()
	local step = if skipped then nil else current
	if blocked() then
		MonsterShow.Stop()
		GuidePanel.Hide()
		line:Clear()
		if card then
			card.view.show(false)
			TimeController.Pulse(false)
		end
		return
	end
	if note or not step or step.step ~= "Earn" then
		MonsterShow.Leave()
	end
	if note then
		closeCard()
		line:Clear()
		GuidePanel.Show({ text = note.text })
		return
	end
	if not step then
		closeCard()
		line:Clear()
		if hint then
			GuidePanel.Show({ text = hint.text })
		else
			GuidePanel.Hide()
		end
		return
	end
	if step.step == "Raid" then
		if not practiced then
			practiced = true
			PracticeController.Start(refresh)
		end
		local scene = PracticeController.Current()
		if scene then
			GuidePanel.Show({ text = scene.text, at = step.index, total = step.total, onSkip = skip })
			line:Set(scene.target)
			return
		end
		GuidePanel.Hide()
		line:Clear()
		if card then
			card.view.show(true)
			TimeController.Pulse(true)
		else
			card = { left = cfg.CardHold, view = RaidCard.Show(step.index, step.total, finishCard) }
			TimeController.Pulse(true)
		end
		return
	end
	closeCard()
	GuidePanel.Show({ text = textOf(step), at = step.index, total = step.total, onSkip = skip })
	local target = if typeof(step.target) == "Instance" and step.target:IsA("BasePart") then step.target else nil
	-- показ один: под открытым окном его не видно — подождать, пока окно закроют (tick)
	if step.step == "Earn" and target and not showed and gui.Enabled then
		showed = true
		MonsterShow.Start(target, refresh)
	end
	line:Set(if MonsterShow.Active() then nil else target) -- в кадре монстра линия и метка лишние
end

refresh = function()
	draw()
	local now = TutorialController.Free()
	if now ~= free then
		free = now
		changed:Fire()
	end
end

-- Отсчёты: строка ночи, последняя строка и карточка. Время идёт, только пока слой виден.
local function tick(dt: number)
	if not (note or card or current or hint) or not gui.Enabled or blocked() then
		return
	end
	if note then
		note.left -= dt
		if note.left <= 0 then
			note = nil
			refresh()
		end
	elseif card then
		card.left -= dt
		if card.left <= 0 then
			finishCard()
		end
	elseif not current then
		local h = hint :: { text: Loc.Text, left: number? }
		if h.left then
			h.left -= dt
			if h.left <= 0 then
				hint = nil
				refresh()
			end
		end
	elseif not skipped then
		refresh() -- строка ночи меняется раз в секунду; одинаковую панель GuidePanel не трогает
	end
end

local function onGuide(payload: any)
	skipped = false
	local last = type(payload) == "table" and payload.note
	if type(last) == "string" or Loc.IsMsg(last) then
		current = nil
		note = { text = last, left = tonumber(payload.seconds) or cfg.NoteHold }
	else
		local ok = type(payload) == "table" and type(payload.step) == "string" and type(payload.index) == "number"
		current = if ok then payload else nil
		if current then
			note, hint = nil, nil -- обучение началось заново: прежние строки не нужны
		end
		if not current or current.step ~= "Earn" then
			showed = false
		end
		if not current or current.step ~= "Raid" then
			practiced = false
			PracticeController.Stop()
		end
	end
	refresh()
end

-- Подсказка Судной ночи (RaidHintController) на той же панели: видна, когда шагов обучения нет. seconds — разовая строка
-- (время идёт, только пока её видно); без него стоит, пока не сменят; nil — убрать.
function TutorialController.Hint(text: Loc.Text?, seconds: number?)
	hint = if text then { text = text, left = seconds } else nil
	refresh()
end

-- Уступить место сверху строке важнее (отсчёт вору, D141): панель, линия и карточка ждут, их время не идёт.
function TutorialController.Yield(on: boolean)
	if on ~= yielded then
		yielded = on
		refresh()
	end
end

function TutorialController.Init()
	gui = GuidePanel.Layer()
	GuidePanel.Init()
	line = GuideLine.new("Tutorial", gui)
	screens = player:WaitForChild("PlayerGui") :: PlayerGui
	gui:GetAttributeChangedSignal("HiddenByThrow"):Connect(refresh)
	for _, name in { "Catching", "InCannon", "InFlight" } do
		player:GetAttributeChangedSignal(name):Connect(refresh)
	end
	local function onScreen(child: Instance)
		if child.Name == LOADING then
			refresh()
		end
	end
	screens.ChildAdded:Connect(onScreen)
	screens.ChildRemoved:Connect(onScreen)
	Remotes.Get(Remotes.Names.GuideChanged).OnClientEvent:Connect(onGuide)
	if GameConfig.DevMode then -- проверка в Studio без мыши: DevGuide = "Skip", "Close", "Door" или "Hit"
		player:GetAttributeChangedSignal("DevGuide"):Connect(function()
			local press = player:GetAttribute("DevGuide")
			player:SetAttribute("DevGuide", nil)
			if press == "Skip" and current and not card then
				skip()
			elseif press == "Door" then
				PracticeController.Press()
			elseif press == "Hit" then
				PvpController.Press()
			elseif press == "Close" and card then
				finishCard()
			end
		end)
	end
	task.spawn(function()
		while true do
			tick(task.wait(TICK))
		end
	end)
end

return TutorialController
