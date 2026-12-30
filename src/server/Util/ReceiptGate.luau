-- Приёмник чеков Roblox (D143) — ставится первой строкой Main, до карты и мешей. Пока у MarketplaceService нет
-- ProcessReceipt, Roblox закрывает пришедший чек сам: деньги списаны, товара нет, второй раз чек не придёт. А магазин
-- (StoreService) готов только через несколько секунд после старта сервера. Чек, пришедший раньше, ждёт здесь; игрок ушёл, не
-- дождавшись, — «ещё не обработано», Roblox пришлёт его при следующем входе.
-- Зависит только от служб Roblox: любой другой require его задержал бы.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")

local POLL = 0.25 -- секунд между взглядами, готов ли магазин

local ReceiptGate = {}

local handler: ((info: any) -> Enum.ProductPurchaseDecision)? = nil

-- Магазин готов: чеки — его функции (StoreService.Init).
function ReceiptGate.Open(process: (info: any) -> Enum.ProductPurchaseDecision)
	handler = process
end

MarketplaceService.ProcessReceipt = function(info: any): Enum.ProductPurchaseDecision
	while not handler do
		if not Players:GetPlayerByUserId(info.PlayerId) then
			return Enum.ProductPurchaseDecision.NotProcessedYet
		end
		task.wait(POLL)
	end
	return handler(info)
end

return ReceiptGate
