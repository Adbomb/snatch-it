-- Вылупление (D130): пока срок монстра (атрибут HatchAt) не прошёл, вместо него стоит закрытый Ловибум — модель «Hatch»
-- внутри корня монстра, на его низе (едет вместе с ним, камера музея делает её прозрачной), над ней имя цветом редкости и
-- «2:41» (подпись «Label», её разводит с соседними ItemLabelController). За Soon секунд до срока шар качается сильнее,
-- раскрывается, монстр выскакивает с пылью. Монстра прячет и показывает CreatureController — от него и список закрытых
-- (Closed); всё остальное — функция времени сервера, сети не нужно.
-- Раскрытие — только если этот клиент видел монстра закрытым: срок прошёл под завесой, без игрока или до появления
-- монстра у клиента — он сразу обычный. Показ редкого гостя (прожектор, имя, подъём, D130 3в) — в миг вылупления, если он
-- стоит на месте не дальше Presentation.ViewerRadius и у игрока не идёт сцена броска.
-- За Soon секунд до срока карты монстра собираются заранее (World/MonsterWarm), иначе он выскочил бы серым.
-- Рисуются не дальше Throw.Hatch.Far стадов от камеры; Легендарный на крыше и тумбе — всегда: статуя под ним спрятана.
-- Зависит от CreatureController, PresentationController, ThrowController, World/LovibumModel, MonsterWarm,
-- Shared/HatchRules, CaptureScene (Rock), GameTime, ItemLabel, Loc, MonsterSize, RoofSlots, Config/GameConfig, Items,
-- MuseumSet, Rarities, Throw, UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local CaptureScene = require(Shared:WaitForChild("CaptureScene"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local HatchRules = require(Shared:WaitForChild("HatchRules"))
local ItemLabel = require(Shared:WaitForChild("ItemLabel"))
local Items = require(Config:WaitForChild("Items"))
local Loc = require(Shared:WaitForChild("Loc"))
local MonsterSize = require(Shared:WaitForChild("MonsterSize"))
local MuseumSet = require(Config:WaitForChild("MuseumSet"))
local Rarities = require(Config:WaitForChild("Rarities"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local Throw = require(Config:WaitForChild("Throw"))
local UITokens = require(Config:WaitForChild("UITokens"))
local LovibumModel = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("LovibumModel"))
local MonsterWarm = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("MonsterWarm"))
local CreatureController = require(script.Parent:WaitForChild("CreatureController"))
local PresentationController = require(script.Parent:WaitForChild("PresentationController"))
local ThrowController = require(script.Parent:WaitForChild("ThrowController"))

local H = Throw.Hatch
local HALF_TURN = CFrame.Angles(0, math.pi, 0) -- Ловибум смотрит в +Z, монстр — в −Z

type Shell = {
	root: BasePart,
	hatchAt: number,
	hatched: boolean,
	-- нарисованное: модель, подпись, строка времени; nil — далеко
	model: Model?,
	gui: BillboardGui?,
	clock: TextLabel?,
	size: Vector3, -- размер корня, под который построено (в руках и на месте рост разный, D111)
	scale: number,
	at: CFrame?, -- последнее положение и раскрытие: не изменились — не двигаем
	open: number,
	warm: boolean, -- карты монстра уже собираются (World/MonsterWarm)
}

local HatchController = {}

local shells: { [BasePart]: Shell } = {}

local function undraw(shell: Shell)
	if shell.model then
		shell.model:Destroy() -- подпись внутри
	end
	shell.model, shell.gui, shell.clock, shell.at = nil, nil, nil, nil
end

local function draw(shell: Shell)
	local root = shell.root
	local kind = HatchRules.Ball(root:GetAttribute("HatchBall"))
	local height = HatchRules.Height(root.Size.Y)
	local model = LovibumModel.Build(kind)
	model.Name = HatchRules.Model
	shell.scale = height / LovibumModel.Bounds(kind).Y
	shell.size, shell.model = root.Size, model

	local def = Items[root:GetAttribute("ItemId")]
	local lift = height - root.Size.Y / 2 + UITokens.ItemLabel.Gap
	local gui, name, info = ItemLabel.New(if def then Loc.Tr(def.displayName) else "", lift)
	name.AutoLocalize = false -- уже на языке игрока
	info.AutoLocalize = false
	name.TextColor3 = UITokens.RarityColor(Rarities.Normalize(root:GetAttribute("Rarity") or (def and def.rarity)))
	gui.Adornee = root
	gui.Parent = model
	shell.gui, shell.clock = gui, info
end

-- Дальность надписи — как у той, которую она заменяет: доход на месте и на тумбе у входа, подпись в руках и на полу.
local function reach(root: BasePart): number
	if root:GetAttribute("AtPlinth") then
		return MuseumSet.See.IncomePlinth
	elseif root:GetAttribute("Slot") ~= nil and root.Anchored then
		return MuseumSet.See.Income
	end
	return UITokens.ItemLabel.MaxDistance
end

-- Поза шара за left секунд до вылупления: наклон, рад, и раскрытие 0…1.
local function pose(left: number): (number, number)
	if left <= H.Open then
		return 0, math.clamp(1 - left / H.Open, 0, 1)
	end
	local hurry = left <= H.Soon
	local beat = if hurry then H.Hurry else H.Calm
	-- спокойное качание — от срока назад: у шаров с разным сроком оно вразнобой
	local after = if hurry then H.Soon - left else H.Max - left % H.Max
	local n, q = CaptureScene.Rock(after, math.huge, beat.Pause, beat.Rock)
	return if n > 0 then math.rad(beat.Tilt) * math.sin(q * math.pi * 2) else 0, 0
end

local function place(shell: Shell, tilt: number, open: number)
	local root = shell.root
	local at = root.CFrame * CFrame.new(0, -root.Size.Y / 2, 0) * CFrame.Angles(0, 0, tilt) * HALF_TURN
	if at ~= shell.at or open ~= shell.open then
		shell.at, shell.open = at, open
		LovibumModel.Place(shell.model :: Model, at, open, shell.scale)
	end
end

-- Кадр закрытого: шар и время. always — Легендарный на крыше или тумбе.
local function closed(shell: Shell, left: number, eye: Vector3)
	local root = shell.root
	local slot = root:GetAttribute("Slot")
	local always = type(slot) == "number" and (RoofSlots.Is(slot) or root:GetAttribute("AtPlinth") == true)
	if not always and (root.Position - eye).Magnitude > H.Far then
		undraw(shell)
		return
	end
	if shell.model and shell.size ~= root.Size then
		undraw(shell)
	end
	if not shell.model then
		draw(shell);
		(shell.model :: Model).Parent = root
	end
	-- спрятанный монстр карт не грузит и выскочил бы серым — собрать их заранее, если не идёт показ броска: копия одна
	if left <= H.Soon and not shell.warm and not ThrowController.Busy() then
		shell.warm = true
		local itemId, rarity = root:GetAttribute("ItemId"), root:GetAttribute("Rarity")
		MonsterWarm.Begin(MonsterSize.Preview(itemId, rarity), workspace.CurrentCamera)
	end
	place(shell, pose(left))
	local text = GameTime.Clock(left)
	local clock, gui = shell.clock :: TextLabel, shell.gui :: BillboardGui
	if clock.Text ~= text then
		clock.Text = text
		gui.MaxDistance = reach(root)
	end
end

-- Вылупился: пыль и прыжок на место — если шар был виден; показ редкого гостя — если стоит на месте недалеко.
local function hatch(shell: Shell)
	local root = shell.root
	local slot = root:GetAttribute("Slot")
	local standing = root.Anchored and slot ~= nil
	if shell.model then
		PresentationController.Drop(root, root.Size.Y)
	end
	if not standing or ThrowController.Busy() then
		return
	end
	local body = Players.LocalPlayer.Character and Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
	if
		body
		and body:IsA("BasePart")
		and (body.Position - root.Position).Magnitude <= GameConfig.Presentation.ViewerRadius
	then
		task.delay(GameConfig.MonsterWalk.Drop.Seconds, function()
			if root:IsDescendantOf(workspace) and root.Anchored and root:GetAttribute("Slot") == slot then
				PresentationController.Hatched(root)
			end
		end)
	end
end

local function step()
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local now = workspace:GetServerTimeNow()
	local eye = camera.CFrame.Position
	for root, hatchAt in CreatureController.Closed do
		if not shells[root] then
			shells[root] = {
				root = root,
				hatchAt = hatchAt,
				hatched = false,
				size = root.Size,
				scale = 1,
				open = 0,
				warm = false,
			}
		end
	end
	for root, shell in shells do
		local left = shell.hatchAt - now
		if not root:IsDescendantOf(workspace) or (left > 0 and not CreatureController.Closed[root]) then
			undraw(shell)
			shells[root] = nil
		elseif left > 0 then
			closed(shell, left, eye)
		else
			if not shell.hatched then
				shell.hatched = true
				hatch(shell)
			end
			-- раскрытый шар тает на месте, где вылупился монстр
			if shell.model and -left < H.Fade then
				LovibumModel.SetTransparency(shell.model, -left / H.Fade)
				if shell.gui then
					shell.gui:Destroy()
					shell.gui, shell.clock = nil, nil
				end
			else
				if shell.warm and not ThrowController.Busy() then
					MonsterWarm.Stop()
				end
				undraw(shell)
				shells[root] = nil
			end
		end
	end
end

function HatchController.Init()
	RunService.RenderStepped:Connect(step)
end

return HatchController
