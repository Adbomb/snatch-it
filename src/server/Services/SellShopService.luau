-- Лавка SELL («Смысл игры», ч. 4): подсказка E у прилавка. Со своей ношей — просьба клиенту продать её (Remotes.OpenWindow
-- «Sell»): спросить или сразу, решает он (CarryController, UI/SellAsk), продаёт ThrowService.SellCarried, как кнопкой «Sell».
-- С пустыми руками — окно «Инвентарь», но не сразу после продажи из рук (ThrowService.JustSold, D125): второе нажатие E его
-- не открывает. Краденое и на шагах обучения 1–3 (GuideRules.Learning) не продаётся.
-- Работает в любую фазу. Вид лавки — World/Models/Shops, место — World/MapLayout.Shops.
-- Зависит от DataService, ItemRegistry, ThrowService, MapLayout, GameConfig, Shared/GuideRules, Remotes, Util/Notify,
-- PartBuilder, Prompts, RateLimiter, Validate.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local ThrowService = require(Server.Services.ThrowService)
local Notify = require(Server.Util.Notify)
local PartBuilder = require(Server.Util.PartBuilder)
local Prompts = require(Server.Util.Prompts)
local RateLimiter = require(Server.Util.RateLimiter)
local Validate = require(Server.Util.Validate)
local MapLayout = require(Server.World.MapLayout)

local CFG = GameConfig.Sell
local limiter = RateLimiter.new(GameConfig.RateLimits.Storage)

local SellShopService = {}

-- Точка подсказки у прилавка лавки, которая стоит в position.
local function counterAt(position: Vector3): Vector3
	return (MapLayout.ShopFrame(position) * CFrame.new(CFG.Counter)).Position
end

local function use(player: any, counter: Vector3)
	if not limiter:Allow(player) or not Validate.IsNear(player, counter, CFG.Distance) then
		return
	end
	local uid = ItemRegistry.GetCarriedBy(player)
	local entry = uid and ItemRegistry.Get(uid)
	if not entry then
		if not ThrowService.JustSold(player) then
			Remotes.FireClient(Remotes.Names.OpenWindow, player, "Inventory")
		end
	elseif entry.state ~= "Carried" then
		Notify.Send(player, "Stolen loot can't be sold — carry it to your chest", "Stop")
	elseif GuideRules.Learning(GuideRules.StepOf(DataService.GetData(player))) then
		Notify.Send(player, GuideRules.Texts.NoSell, "Stop")
	else
		Remotes.FireClient(Remotes.Names.OpenWindow, player, "Sell")
	end
end

function SellShopService.Init(world: Instance)
	for _, shop in MapLayout.Shops do
		if shop.kind == "Sell" then
			local counter = counterAt(shop.position)
			local point = PartBuilder.MakePart({
				name = "SellCounter",
				size = Vector3.one,
				cframe = CFrame.new(counter),
				color = Color3.new(1, 1, 1),
				transparency = 1,
				canCollide = false,
				parent = world,
			})
			Prompts.Create(point, "SellShop", "Monster shop", CFG.Distance).Triggered:Connect(function(player)
				use(player, counter)
			end)
		end
	end
end

-- Обработчики для серверных тестов (Server/Tests).
SellShopService.Handlers = { Use = use, CounterAt = counterAt }

return SellShopService
