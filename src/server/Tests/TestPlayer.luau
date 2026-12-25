-- Тестовый игрок для серверных тестов (только Studio) и робот — хозяин Робо-музея в игре (Services/NeighborService,
-- D136; нести предметы он не может — ItemRegistry пускает такого носителя только в Studio): таблица с полями и
-- методами Player, которые нужны сервисам (UserId < 0, Name, DisplayName, Parent, Character, атрибуты, Kick), и настоящий
-- персонаж-манекен в workspace (HumanoidRootPart + Humanoid), чтобы работали проверки расстояния. События клиенту
-- (Remotes.FireClient) складываются в журнал Sent. Это не замена настоящему клиенту: подсказки, интерфейс, сеть
-- и физику персонажа он не проверяет. Зависит от Shared/Loc (текст уведомлений).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loc = require(ReplicatedStorage.Shared.Loc)

local FOLDER_NAME = "__TestCharacters"

local TestPlayer = {}
TestPlayer.__index = TestPlayer

export type TestPlayer = typeof(setmetatable(
	{} :: {
		IsTestPlayer: boolean,
		IsNeighbor: boolean?, -- робот (NeighborRules.Is)
		UserId: number,
		Name: string,
		DisplayName: string,
		Parent: Instance?,
		Character: Model,
		Sent: { { name: string, args: { [number]: any, n: number } } },
		attributes: { [string]: any },
		kicked: string?,
	},
	TestPlayer
))

local counter = 0

local function folder(): Folder
	local existing = workspace:FindFirstChild(FOLDER_NAME)
	if existing then
		return existing :: Folder
	end
	local created = Instance.new("Folder")
	created.Name = FOLDER_NAME
	created.Archivable = false
	created.Parent = workspace
	return created
end

-- Новый тестовый игрок с персонажем в точке position (по умолчанию — высоко над картой, вдали от всего).
function TestPlayer.new(name: string, position: Vector3?): TestPlayer
	counter += 1
	local model = Instance.new("Model")
	model.Name = "TestCharacter_" .. name
	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2, 2, 1)
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.Transparency = 0.5
	root.CFrame = CFrame.new(position or Vector3.new(0, 500, -2000 - counter * 10))
	root.Parent = model
	local humanoid = Instance.new("Humanoid")
	humanoid.RequiresNeck = false -- у манекена нет головы и шеи: без этого Humanoid считал бы его погибшим
	humanoid.Parent = model
	model.PrimaryPart = root
	model.Parent = folder()
	local self = {
		IsTestPlayer = true,
		UserId = -1000 - counter,
		Name = name,
		DisplayName = name,
		Parent = Players,
		Character = model,
		Sent = {},
		attributes = {},
		kicked = nil,
	}
	return setmetatable(self, TestPlayer)
end

function TestPlayer.GetAttribute(self: TestPlayer, key: string): any
	return self.attributes[key]
end

function TestPlayer.SetAttribute(self: TestPlayer, key: string, value: any)
	self.attributes[key] = value
end

function TestPlayer.Kick(self: TestPlayer, message: string?)
	self.kicked = message or ""
	self.Parent = nil
end

-- Ставит персонажа в точку (мгновенно, без физики).
function TestPlayer.MoveTo(self: TestPlayer, position: Vector3)
	(self.Character.PrimaryPart :: BasePart).CFrame = CFrame.new(position)
end

-- Тексты уведомлений Notify, полученные с начала теста (или после ClearSent): английский текст (сообщение Loc.Msg —
-- собранным по шаблону таблицы Game).
function TestPlayer.Notices(self: TestPlayer): { string }
	local texts = {}
	for _, event in self.Sent do
		if event.name == "Notify" then
			table.insert(texts, Loc.English(event.args[1]))
		end
	end
	return texts
end

-- Ключи сообщений Loc.Msg среди уведомлений.
function TestPlayer.NoticeKeys(self: TestPlayer): { string }
	local keys = {}
	for _, event in self.Sent do
		if event.name == "Notify" and Loc.IsMsg(event.args[1]) then
			table.insert(keys, event.args[1].key)
		end
	end
	return keys
end

-- Было ли уведомление, содержащее text (английский текст или Loc.Msg), или сообщение с ключом text.
function TestPlayer.WasNotified(self: TestPlayer, value: string | { [string]: any }): boolean
	local text = Loc.English(value :: any)
	for _, notice in self:Notices() do
		if string.find(notice, text, 1, true) then
			return true
		end
	end
	return table.find(self:NoticeKeys(), text) ~= nil
end

function TestPlayer.ClearSent(self: TestPlayer)
	table.clear(self.Sent)
end

-- Игрок «вышел»: персонаж убран.
function TestPlayer.Destroy(self: TestPlayer)
	self.Parent = nil
	self.Character:Destroy()
end

return TestPlayer
