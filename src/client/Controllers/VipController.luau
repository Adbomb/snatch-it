-- Вид VIP (D143): золотое имя над головой и [VIP] в чате. Кто VIP — атрибут игрока VIP (сервер, PerkService: пропуск
-- подтвердил Roblox). Только вид: силы, денег и защиты VIP не даёт. Золотая табличка музея — OwnerTagController, золотой
-- след полёта — ThrowController и ThrowFlightController, цвета — Config/UITokensStore.Vip.
-- Обычное имя Roblox цвета не имеет: у VIP оно гаснет, вместо него — своя надпись той же высоты.
-- Зависит от Config/UITokens, Shared/StudUI.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))

local V = UITokens.Store.Vip
local TAG = "VipName"

local VipController = {}

local function unmark(character: Model)
	local head = character:FindFirstChild("Head")
	local gui = head and head:FindFirstChild(TAG)
	if gui then
		gui:Destroy()
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	end
end

local function mark(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", V.Wait) :: Humanoid?
	local head = character:WaitForChild("Head", V.Wait)
	if not humanoid or not head or head:FindFirstChild(TAG) or not player:GetAttribute("VIP") then
		return
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	if player == Players.LocalPlayer then
		return -- своё имя игрок над собой не видит — как и обычное
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = TAG
	gui.Size = UDim2.fromOffset(V.Size.X, V.Size.Y)
	gui.StudsOffset = Vector3.new(0, V.Up, 0)
	gui.MaxDistance = humanoid.NameDisplayDistance
	gui.LightInfluence = 0
	local label = UI.Text(gui, "", {
		Name = "Nick",
		Size = UDim2.fromScale(1, 1),
		TextSize = V.Text,
		Color = V.Gold,
	})
	label.FontFace = UITokens.Fonts.Translated -- ник: в нём бывает кириллица (D105)
	label.AutoLocalize = false
	label.Text = player.DisplayName
	gui.Parent = head
end

local function follow(player: Player)
	local function refresh()
		local character = player.Character
		if not character then
			return
		end
		if player:GetAttribute("VIP") then
			mark(player, character)
		else
			unmark(character)
		end
	end
	player:GetAttributeChangedSignal("VIP"):Connect(refresh)
	player.CharacterAdded:Connect(function(character)
		if player:GetAttribute("VIP") then
			mark(player, character)
		end
	end)
	if player:GetAttribute("VIP") then
		task.spawn(refresh)
	end
end

function VipController.Init()
	for _, player in Players:GetPlayers() do
		follow(player)
	end
	Players.PlayerAdded:Connect(follow)
	-- золотая метка перед именем в чате; текст сообщения не меняется
	TextChatService.OnIncomingMessage = function(message: TextChatMessage): TextChatMessageProperties?
		local source = message.TextSource
		local player = source and Players:GetPlayerByUserId(source.UserId)
		if not player or not player:GetAttribute("VIP") then
			return nil
		end
		local properties = Instance.new("TextChatMessageProperties")
		properties.PrefixText = ('<font color="#%s">[VIP]</font> %s'):format(V.Gold:ToHex(), message.PrefixText)
		return properties
	end
end

return VipController
