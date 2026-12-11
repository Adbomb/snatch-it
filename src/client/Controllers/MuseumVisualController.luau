-- Окна хранилища музея (клиент): по просьбе сервера (подсказки терминала и центра безопасности в хранилище под задним
-- корпусом музея Б, Remotes.OpenWindow) открывает окно «Инвентарь» или «Защита». Только вид: доступ проверяет сервер
-- (Services/VaultService). Обстановка хранилища D48 (шаблон VaultDecor, решётка, сканер) снята с музеем D48 (D101).
-- Зависит от Remotes, InventoryController, DefenseController.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local InventoryController = require(script.Parent:WaitForChild("InventoryController"))
local DefenseController = require(script.Parent:WaitForChild("DefenseController"))

local MuseumVisualController = {}

function MuseumVisualController.Init()
	Remotes.Get(Remotes.Names.OpenWindow).OnClientEvent:Connect(function(window)
		if window == "Inventory" then
			InventoryController.Open()
		elseif window == "Defense" then
			DefenseController.Open()
		end
	end)
end

return MuseumVisualController
