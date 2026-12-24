-- Полоски HP над бойцами Судной ночи (D124): удар — над обоими видна полоска, гаснет через UITokens.Pvp.Bar.Time секунд
-- после последнего удара. HP — атрибуты игрока PvpHP и PvpMaxHP (пишет PvpService), чисел на полоске нет. Стороны — двумя
-- цветами (Shared/PvpRules.Sides): своя всегда синяя, соперник красный. Видят все рядом и сквозь стены и ношу
-- (AlwaysOnTop). Полоска одна на бойца и живёт в его голове: персонаж исчез (выход, новый персонаж) — исчезла и она;
-- умер или ночь кончилась (атрибут пуст) — убирается сразу. По кадрам ничего не считается.
-- Зависит от Shared/PvpRules, Shared/StudUI, Config/GameConfig, Config/UITokens; зовёт PvpController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local PvpRules = require(Shared:WaitForChild("PvpRules"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local UITokens = require(Config:WaitForChild("UITokens"))

local T = UITokens.Pvp.Bar
local ROUND = UDim.new(0.5, 0) -- концы полоски круглые при любом размере

type Bar = {
	gui: BillboardGui,
	fill: Frame,
	paint: UIGradient,
	side: PvpRules.Side?,
	untilAt: number, -- os.clock, когда гаснет
	links: { RBXScriptConnection },
}

local bars: { [Player]: Bar } = {}

local HpBars = {}

-- Доля HP бойца; nil — не дерётся.
local function health(owner: Player): number?
	local hp, most = owner:GetAttribute("PvpHP"), owner:GetAttribute("PvpMaxHP")
	if type(hp) ~= "number" or type(most) ~= "number" or most <= 0 then
		return nil
	end
	return math.clamp(hp / most, 0, 1)
end

local function remove(owner: Player, bar: Bar)
	if bars[owner] ~= bar then
		return -- уже убрана или заменена полоской нового персонажа
	end
	bars[owner] = nil
	for _, link in bar.links do
		link:Disconnect()
	end
	bar.gui:Destroy()
end

local function rounded(parent: Instance, name: string, color: Color3): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = ROUND
	corner.Parent = frame
	frame.Parent = parent
	return frame
end

-- Полоска над головой живого бойца; nil — персонажа рядом нет.
local function build(owner: Player, value: number): Bar?
	local character = owner.Character
	local head = character and character:FindFirstChild("Head")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not head or not humanoid or humanoid.Health <= 0 then
		return nil
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "PvpHP"
	gui.Size = UDim2.new(T.Size.X, T.Extra.X, T.Size.Y, T.Extra.Y)
	gui.StudsOffset = Vector3.new(0, T.Lift, 0)
	gui.SizeOffset = Vector2.new(0, 0.5) -- Lift — до низа полоски: Extra растёт вверх, а не на звёзды и имя
	gui.MaxDistance = GameConfig.Pvp.EffectRadius
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	local edge = rounded(gui, "Fond", UI.Colors.StrokeDark)
	edge.Size = UDim2.fromScale(1, 1)
	local track = rounded(edge, "Piste", UI.Colors.BarBg)
	track.AnchorPoint = Vector2.new(0.5, 0.5)
	track.Position = UDim2.fromScale(0.5, 0.5)
	track.Size = UDim2.new(1, -2 * T.Edge, 1, -2 * T.Edge)
	local fill = rounded(track, "Barre", UI.Colors.White)
	fill.Size = UDim2.fromScale(value, 1)
	local paint = Instance.new("UIGradient")
	paint.Rotation = 90
	paint.Parent = fill
	gui.Parent = head

	local bar: Bar = { gui = gui, fill = fill, paint = paint, side = nil, untilAt = 0, links = {} }
	bars[owner] = bar
	local function gone()
		remove(owner, bar)
	end
	table.insert(bar.links, gui.Destroying:Connect(gone))
	table.insert(bar.links, gui.AncestryChanged:Connect(gone)) -- персонажа убрал сервер или стриминг
	table.insert(bar.links, humanoid.Died:Connect(gone))
	table.insert(
		bar.links,
		owner:GetAttributeChangedSignal("PvpHP"):Connect(function()
			local now = health(owner)
			if now then
				TweenService:Create(fill, TweenInfo.new(T.Slide), { Size = UDim2.fromScale(now, 1) }):Play()
			else
				gone()
			end
		end)
	)
	return bar
end

-- Погасить, когда выйдет время; новый удар его продлил — подождать остаток.
local function expire(owner: Player, bar: Bar)
	local left = bar.untilAt - os.clock()
	if left <= 0 then
		remove(owner, bar)
	elseif bars[owner] == bar then
		task.delay(left, expire, owner, bar)
	end
end

local function show(owner: Player, side: PvpRules.Side)
	local value = health(owner)
	local old = bars[owner]
	local bar = old or (value and build(owner, value))
	if not bar then
		return
	end
	bar.untilAt = os.clock() + T.Time
	if bar.side ~= side then
		bar.side = side
		bar.paint.Color = ColorSequence.new(T[side][1], T[side][2])
	end
	if not old then
		expire(owner, bar)
	end
end

-- Удар: attacker и target — UserId (PvpEffect); бьёт защита музея — attacker = target, полоска только у вора.
function HpBars.Hit(attacker: number, target: number)
	local hitter, hurt = Players:GetPlayerByUserId(attacker), Players:GetPlayerByUserId(target)
	local first, second = PvpRules.Sides(Players.LocalPlayer.UserId, attacker, target, function(userId: number)
		local owner = Players:GetPlayerByUserId(userId)
		local bar = owner and bars[owner]
		return bar and bar.side
	end)
	if hitter and hitter ~= hurt then
		show(hitter, first)
	end
	if hurt then
		show(hurt, second)
	end
end

return HpBars
