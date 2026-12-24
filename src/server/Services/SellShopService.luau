-- Лавка SELL («Смысл игры», ч. 4): подсказка E у прилавка. С монстром в руках — продажа, та же, что кнопкой «Sell»
-- (ThrowService.SellCarried): Обычный и Редкий — сразу, Эпический и Легендарный (GameConfig.Sell.Confirm) — клиент сначала
-- спрашивает (Remotes.OpenWindow «Sell», CarryController). С пустыми руками — окно «Инвентарь». Краденое не продаётся.
-- Работает в любую фазу. Вид лавки — World/Models/Shops, место — World/MapLayout.Shops.
-- Зависит от ItemRegistry, ThrowService, MapLayout, GameConfig, Remotes, Util/Notify, PartBuilder, Prompts, RateLimiter, Validate.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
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
		Remotes.FireClient(Remotes.Names.OpenWindow, player, "Inventory")
	elseif entry.state ~= "Carried" then
		Notify.Send(player, "Stolen loot can't be sold — carry it to your chest", "Stop")
	elseif CFG.Confirm[ItemRegistry.RarityOf(entry)] then
		Remotes.FireClient(Remotes.Names.OpenWindow, player, "Sell")
	else
		ThrowService.SellCarried(player)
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
